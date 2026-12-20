// International Morse code table and timing. Timing matches the desktop app defaults.
export const MORSE = {
  A: ".-", B: "-...", C: "-.-.", D: "-..", E: ".", F: "..-.",
  G: "--.", H: "....", I: "..", J: ".---", K: "-.-", L: ".-..",
  M: "--", N: "-.", O: "---", P: ".--.", Q: "--.-", R: ".-.",
  S: "...", T: "-", U: "..-", V: "...-", W: ".--", X: "-..-",
  Y: "-.--", Z: "--..",
  0: "-----", 1: ".----", 2: "..---", 3: "...--", 4: "....-",
  5: ".....", 6: "-....", 7: "--...", 8: "---..", 9: "----.",
  ".": ".-.-.-", ",": "--..--", "?": "..--..", "/": "-..-.",
  "-": "-....-", "@": ".--.-.",
};

export const TIMING = {
  dot: 0.35,       // desktop app: a press shorter than this is a dot (seconds)
  letterGap: 0.55, // silence that closes a letter
  minPress: 0.05,  // shorter presses are noise
};

export const toGlyph = (code) => code.replace(/\./g, "\u00b7").replace(/-/g, "\u2014");

// Text to Morse glyphs. Letters are separated by spaces, words by " / ".
export function encode(text) {
  return text
    .toUpperCase()
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => [...word].map((ch) => (MORSE[ch] ? toGlyph(MORSE[ch]) : "")).filter(Boolean).join(" "))
    .join("  /  ");
}

// Play text as a tone. Must be called from a user gesture (browser autoplay rules).
// Timing follows the standard: dot = 1 unit, dash = 3, intra-element gap = 1,
// letter gap = 3, word gap = 7. One unit = 1.2 / WPM seconds.
export function playMorse(text, { wpm = 15, freq = 660 } = {}) {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return Promise.reject(new Error("Web Audio is not available"));

  const ctx = new AC();
  const unit = 1.2 / wpm;
  let t = ctx.currentTime + 0.1;

  const tone = (dur) => {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0, t);
    gain.gain.linearRampToValueAtTime(0.22, t + 0.005);
    gain.gain.setValueAtTime(0.22, t + dur - 0.01);
    gain.gain.linearRampToValueAtTime(0, t + dur);
    osc.connect(gain).connect(ctx.destination);
    osc.start(t);
    osc.stop(t + dur + 0.02);
    t += dur;
  };

  for (const word of text.toUpperCase().split(/\s+/).filter(Boolean)) {
    for (const ch of word) {
      const code = MORSE[ch];
      if (!code) continue;
      for (const sym of code) {
        tone(sym === "." ? unit : 3 * unit);
        t += unit; // gap after each element
      }
      t += 2 * unit; // completes the 3-unit letter gap
    }
    t += 4 * unit; // completes the 7-unit word gap
  }

  const ms = (t - ctx.currentTime) * 1000;
  return new Promise((resolve) => {
    setTimeout(() => { ctx.close(); resolve(); }, ms + 150);
  });
}
