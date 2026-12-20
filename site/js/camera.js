// Optional live mode with MediaPipe Hands, running in the browser. Video never leaves the device.
import { FilesetResolver, HandLandmarker } from
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs";

const WASM = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm";
const MODEL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";

export async function startCamera(video) {
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { width: 640, height: 480, facingMode: "user" },
  });
  video.srcObject = stream;
  await video.play();

  const vision = await FilesetResolver.forVisionTasks(WASM);
  const landmarker = await HandLandmarker.createFromOptions(vision, {
    baseOptions: { modelAssetPath: MODEL, delegate: "GPU" },
    runningMode: "VIDEO",
    numHands: 1,
  });

  return {
    detect(timeMs) {
      const result = landmarker.detectForVideo(video, timeMs);
      return result.landmarks?.[0] ?? null;
    },
    stop() {
      stream.getTracks().forEach((t) => t.stop());
      landmarker.close();
    },
  };
}

// Same rule as the desktop app: a finger is extended when its tip is
// farther from the wrist than 1.2 times its PIP joint.
export function classify(lm) {
  const d = (a, b) => Math.hypot(lm[a].x - lm[b].x, lm[a].y - lm[b].y);
  const extended = (tip, pip) => d(tip, 0) > 1.2 * d(pip, 0);
  const up = [extended(8, 6), extended(12, 10), extended(16, 14), extended(20, 18)];
  const count = up.filter(Boolean).length;
  if (count === 4) return "open";
  if (count === 0) return "fist";
  return "other";
}
