// A stylized 3D hand built from the 21 MediaPipe landmarks, the same topology as the desktop app.
import * as THREE from "three";

export const BONES = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16],
  [13, 17], [17, 18], [18, 19], [19, 20],
  [0, 17],
];

const RADII = [0.13, ...Array(5).fill([0.085, 0.075, 0.065, 0.055]).flat()];
const UP = new THREE.Vector3(0, 1, 0);

const FINGERS = [
  { start: 1, base: [-0.62, -0.42], angle: 2.2, lens: [0.2, 0.17, 0.15] },  // thumb
  { start: 5, base: [-0.36, -0.2], angle: 1.7, lens: [0.25, 0.18, 0.15] },  // index
  { start: 9, base: [-0.1, -0.14], angle: 1.6, lens: [0.28, 0.2, 0.16] },   // middle
  { start: 13, base: [0.14, -0.12], angle: 1.5, lens: [0.26, 0.19, 0.15] }, // ring
  { start: 17, base: [0.33, -0.04], angle: 1.4, lens: [0.22, 0.16, 0.13] }, // pinky
];

// Procedural pose. curl 0 = open hand, 1 = closed fist.
export function proceduralHand(curl = 0) {
  const out = new Array(21);
  out[0] = [0, -0.9, 0];
  for (const f of FINGERS) {
    let [x, y] = f.base;
    let z = 0;
    let a = f.angle;
    out[f.start] = [x, y, z];
    for (let k = 1; k <= 3; k++) {
      a += curl * 0.55;
      const L = f.lens[k - 1];
      x += Math.cos(a) * L;
      y += Math.sin(a) * L;
      z += curl * 0.12 * L;
      out[f.start + k] = [x, y, z];
    }
  }
  return out;
}

// MediaPipe normalized landmarks to scene coordinates, centred on the middle knuckle.
export function fromLandmarks(lm) {
  const pts = lm.map((p) => [(0.5 - p.x) * 2.2, (0.5 - p.y) * 2.2, -p.z * 3]);
  const c = pts[9];
  return pts.map(([x, y, z]) => [x - c[0], y - c[1], z - c[2]]);
}

export class Hand3D {
  constructor(canvas, { interactive = false, autoRotate = false } = {}) {
    this.canvas = canvas;
    this.autoRotate = autoRotate;
    this.visible = true;
    this.curl = 0;
    this.targetCurl = 0;
    this.override = null;
    this.rotX = -0.15;
    this.rotY = 0;
    this.dragging = false;

    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(40, 1, 0.1, 50);
    this.camera.position.set(0, 0, 4.6);

    this.scene.add(new THREE.HemisphereLight(0xfff3c4, 0x07070a, 1.2));
    const key = new THREE.DirectionalLight(0xffffff, 1.6);
    key.position.set(1.5, 2, 3);
    this.scene.add(key);
    const rim = new THREE.PointLight(0x6dff9a, 1.6, 8); // phosphor rim light
    rim.position.set(-2, 1, -1);
    this.scene.add(rim);

    this.material = new THREE.MeshStandardMaterial({
      color: 0xffe2a0, roughness: 0.38, metalness: 0.05,
      emissive: 0x3a2a05, emissiveIntensity: 0.7,
    });

    this.group = new THREE.Group();
    this.scene.add(this.group);

    const sphere = new THREE.SphereGeometry(1, 20, 14);
    this.joints = RADII.map((r) => {
      const m = new THREE.Mesh(sphere, this.material);
      m.scale.setScalar(r * 0.6);
      this.group.add(m);
      return m;
    });

    const cylinder = new THREE.CylinderGeometry(1, 1, 1, 12);
    this.bones = BONES.map(() => {
      const m = new THREE.Mesh(cylinder, this.material);
      this.group.add(m);
      return m;
    });

    this.resize = this.resize.bind(this);
    window.addEventListener("resize", this.resize);
    this.resize();
    if (interactive) this._bindDrag();
  }

  resize() {
    const r = this.canvas.getBoundingClientRect();
    if (!r.width || !r.height) return;
    this.renderer.setSize(r.width, r.height, false);
    this.camera.aspect = r.width / r.height;
    this.camera.updateProjectionMatrix();
  }

  setCurl(target) {
    this.override = null;
    this.targetCurl = target;
  }

  setPoints(points) {
    this.override = points;
  }

  render(time) {
    if (!this.visible) return;
    let pts = this.override;
    if (!pts) {
      this.curl += (this.targetCurl - this.curl) * 0.18;
      pts = proceduralHand(this.curl);
    }
    this._applyPoints(pts);
    if (this.autoRotate && !this.dragging) this.rotY = Math.sin(time * 0.4) * 0.5;
    this.group.rotation.set(this.rotX, this.rotY, 0);
    this.renderer.render(this.scene, this.camera);
  }

  _applyPoints(pts) {
    for (let i = 0; i < 21; i++) this.joints[i].position.set(...pts[i]);
    BONES.forEach(([a, b], i) => {
      const A = new THREE.Vector3(...pts[a]);
      const B = new THREE.Vector3(...pts[b]);
      const dir = B.clone().sub(A);
      const len = dir.length();
      const m = this.bones[i];
      if (len < 1e-4) { m.visible = false; return; }
      m.visible = true;
      m.position.copy(A).add(B).multiplyScalar(0.5);
      m.quaternion.setFromUnitVectors(UP, dir.normalize());
      m.scale.set(0.035, len, 0.035);
    });
  }

  _bindDrag() {
    this.canvas.style.touchAction = "none";
    let last = [0, 0];
    this.canvas.addEventListener("pointerdown", (e) => {
      this.dragging = true;
      last = [e.clientX, e.clientY];
      this.canvas.setPointerCapture(e.pointerId);
    });
    this.canvas.addEventListener("pointermove", (e) => {
      if (!this.dragging) return;
      this.rotY += (e.clientX - last[0]) * 0.008;
      this.rotX = Math.max(-1.2, Math.min(1.2, this.rotX + (e.clientY - last[1]) * 0.008));
      last = [e.clientX, e.clientY];
    });
    const end = () => { this.dragging = false; };
    this.canvas.addEventListener("pointerup", end);
    this.canvas.addEventListener("pointercancel", end);
  }
}
