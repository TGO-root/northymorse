import { Hand3D, fromLandmarks } from "./hand3d.js";
import { Game } from "./game.js";
import { MORSE, toGlyph, encode, playMorse } from "./morse.js";
import { startCamera, classify } from "./camera.js";

const $ = (id) => document.getElementById(id);
const clock = () => performance.now() / 1000;
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---- Alphabet: click a letter to hear it -------------------------------
const alphabet = $("alphabet");
for (const [ch, code] of Object.entries(MORSE)) {
  if (!/^[A-Z0-9]$/.test(ch)) continue;
  const el = document.createElement("button");
  el.type = "button";
  el.className = "letter";
  el.innerHTML = `<b>${ch}</b><span>${toGlyph(code)}</span>`;
  el.setAttribute("aria-label", `${ch}, ${[...code].map((s) => (s === "." ? "dot" : "dash")).join(" ")}. Hear it`);
  el.addEventListener("click", () => playMorse(ch, { wpm: 12 }).catch(() => {}));
  alphabet.append(el);
}

// ---- Encoder: text to Morse, with playback ----------------------------
const encInput = $("enc-input");
const encOut = $("enc-out");
const encPlay = $("enc-play");
const encWpm = $("enc-wpm");
const renderEncoder = () => {
  encOut.textContent = encode(encInput.value) || "\u00a0";
  $("enc-wpm-label").textContent = `${encWpm.value} WPM`;
};
encInput.addEventListener("input", renderEncoder);
encWpm.addEventListener("input", renderEncoder);
encPlay.addEventListener("click", async () => {
  if (!encInput.value.trim()) return;
  encPlay.disabled = true;
  try {
    await playMorse(encInput.value, { wpm: Number(encWpm.value) });
  } catch {
    $("enc-note").textContent = "Audio is not available in this browser.";
  } finally {
    encPlay.disabled = false;
  }
});
renderEncoder();

// ---- 3D hands ---------------------------------------------------------
const game = new Game();
const heroHand = new Hand3D($("hero-hand"), { autoRotate: true });
const gameHand = new Hand3D($("game-hand"), { interactive: true });
const watched = new Map([[$("hero-hand"), heroHand], [$("game-hand"), gameHand]]);
const visibility = new IntersectionObserver((entries) => {
  for (const e of entries) watched.get(e.target).visible = e.isIntersecting;
});
watched.forEach((_, el) => visibility.observe(el));

// ---- Game controls ----------------------------------------------------
let hints = true;
let camera = null;

const keyBtn = $("key-btn");
const keyDown = (e) => {
  e.preventDefault();
  game.press(clock());
  keyBtn.classList.add("down");
};
const keyUp = () => {
  game.release(clock());
  keyBtn.classList.remove("down");
};
keyBtn.addEventListener("pointerdown", keyDown);
keyBtn.addEventListener("pointerup", keyUp);
keyBtn.addEventListener("pointerleave", keyUp);
keyBtn.addEventListener("pointercancel", keyUp);
window.addEventListener("keydown", (e) => {
  if (e.code === "Space" && !e.repeat && !e.target.closest?.("input, textarea")) {
    e.preventDefault();
    keyDown(e);
  }
});
window.addEventListener("keyup", (e) => {
  if (e.code === "Space") keyUp();
});

$("reset-btn").addEventListener("click", () => {
  game.reset();
  setFeedback("New game. Send the first letter.", "");
});

$("hint-btn").addEventListener("click", (e) => {
  hints = !hints;
  e.currentTarget.textContent = `Hints: ${hints ? "on" : "off"}`;
  e.currentTarget.setAttribute("aria-pressed", String(hints));
});

$("cam-btn").addEventListener("click", async (e) => {
  const btn = e.currentTarget;
  const video = $("cam-video");
  if (camera) {
    camera.stop();
    camera = null;
    video.hidden = true;
    btn.textContent = "Use camera";
    setFeedback("Camera off. Use the key or Space.", "");
    return;
  }
  btn.disabled = true;
  setFeedback("Loading the hand model...", "");
  try {
    camera = await startCamera(video);
    video.hidden = false;
    btn.textContent = "Stop camera";
    setFeedback("Camera on. Make a fist to key, open your hand to release.", "");
  } catch (err) {
    camera = null;
    setFeedback(`Camera unavailable: ${err.message}`, "miss");
  } finally {
    btn.disabled = false;
  }
});

function setFeedback(text, kind) {
  const el = $("feedback");
  el.textContent = text;
  el.className = `feedback ${kind}`;
}

function handleEvent({ type, data }) {
  if (type === "ok") setFeedback(`Locked: ${data}`, "ok");
  if (type === "word") setFeedback(`Word complete: ${data}`, "ok");
  if (type === "miss") setFeedback(`Wrong signal ${toGlyph(data)}`.trim(), "miss");
  if (type === "over") setFeedback("Signal lost. New game started.", "miss");
}

function renderHud() {
  $("word").textContent = game.word.split("").map((c, i) => (i < game.index ? c : "_")).join(" ");
  $("buffer").textContent = toGlyph(game.buffer) || "\u00a0";
  $("hint").textContent = hints ? toGlyph(MORSE[game.expected]) : "hidden";
  $("score").textContent = game.score;
  $("lives").textContent = "\u2665".repeat(game.lives) + "\u2661".repeat(3 - game.lives);
  $("keystate").textContent = game.down ? "KEYING" : "OPEN";
}

// ---- Main loop --------------------------------------------------------
function frame(ms) {
  const t = ms / 1000;
  let landmarks = null;

  if (camera) {
    landmarks = camera.detect(ms);
    const state = landmarks ? classify(landmarks) : "none";
    if (state === "fist") game.press(t);
    else if (state === "open") game.release(t);
  }

  game.tick(t);
  for (const ev of game.takeEvents()) handleEvent(ev);
  renderHud();

  if (landmarks) gameHand.setPoints(fromLandmarks(landmarks));
  else gameHand.setCurl(game.down ? 1 : 0);
  gameHand.render(t);

  heroHand.setCurl(0.5 + 0.5 * Math.sin(t * 1.3));
  heroHand.render(t);

  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

// ---- Code rain behind the hero (design reference: machine-vision art) -
const rain = $("rain");
if (rain && !reduceMotion) {
  const ctx = rain.getContext("2d");
  const glyphs = "\u00b7\u2014 01MORSE";
  let drops = [];
  let rainVisible = true;
  const fit = () => {
    const r = rain.getBoundingClientRect();
    rain.width = r.width;
    rain.height = r.height;
    drops = Array.from({ length: Math.ceil(r.width / 16) }, () => Math.random() * -40);
  };
  fit();
  window.addEventListener("resize", fit);
  new IntersectionObserver((entries) => { rainVisible = entries[0].isIntersecting; }).observe(rain);

  let last = 0;
  const drawRain = (ms) => {
    requestAnimationFrame(drawRain);
    if (!rainVisible || ms - last < 70) return;
    last = ms;
    ctx.fillStyle = "rgba(7, 7, 10, 0.2)";
    ctx.fillRect(0, 0, rain.width, rain.height);
    ctx.font = "14px ui-monospace, monospace";
    ctx.fillStyle = "#6dff9a";
    drops.forEach((row, i) => {
      ctx.fillText(glyphs[Math.floor(Math.random() * glyphs.length)], i * 16, row * 16);
      const reset = row * 16 > rain.height && Math.random() > 0.975;
      drops[i] = reset ? 0 : row + 1;
    });
  };
  requestAnimationFrame(drawRain);
}

// ---- Scroll reveal ----------------------------------------------------
if (reduceMotion) {
  document.querySelectorAll(".reveal").forEach((el) => el.classList.add("in"));
} else {
  const reveal = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (e.isIntersecting) {
        e.target.classList.add("in");
        reveal.unobserve(e.target);
      }
    }
  }, { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach((el) => reveal.observe(el));
}
