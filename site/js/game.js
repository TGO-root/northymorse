// "Signal Drill": send words letter by letter with the telegraph key.
import { MORSE, TIMING } from "./morse.js";

const DECODE = Object.fromEntries(Object.entries(MORSE).map(([ch, code]) => [code, ch]));
const WORDS = ["SIGNAL", "MORSE", "HAND", "CODE", "GLOW", "TIMER", "LIGHT", "ORBIT", "PULSE", "ECHO"];

export class Game {
  constructor() {
    this.reset();
  }

  reset() {
    this.score = 0;
    this.lives = 3;
    this.combo = 0;
    this.down = false;
    this.t0 = 0;
    this.buffer = "";
    this.lastRelease = 0;
    this.closed = true;
    this.events = [];
    this.nextWord();
  }

  nextWord() {
    this.word = WORDS[Math.floor(Math.random() * WORDS.length)];
    this.index = 0;
  }

  get expected() {
    return this.word[this.index];
  }

  press(now) {
    if (this.down) return;
    this.down = true;
    this.t0 = now;
  }

  release(now) {
    if (!this.down) return;
    this.down = false;
    const held = now - this.t0;
    if (held < TIMING.minPress) return;
    this.buffer += held < TIMING.dot ? "." : "-";
    this.lastRelease = now;
    this.closed = false;
  }

  tick(now) {
    if (this.down || this.closed || !this.buffer) return;
    if (now - this.lastRelease < TIMING.letterGap) return;
    this.submit();
  }

  submit() {
    const code = this.buffer;
    const letter = DECODE[code];
    this.buffer = "";
    this.closed = true;

    if (letter === this.expected) {
      this.index++;
      this.combo++;
      this.score += 10 + Math.min(this.combo, 10) * 2;
      this.emit("ok", letter);
      if (this.index >= this.word.length) {
        this.score += 50;
        this.emit("word", this.word);
        this.nextWord();
      }
    } else {
      this.lives--;
      this.combo = 0;
      this.emit("miss", code);
      if (this.lives <= 0) {
        this.emit("over", "");
        this.score = 0;
        this.lives = 3;
        this.nextWord();
      }
    }
  }

  emit(type, data) {
    this.events.push({ type, data });
  }

  takeEvents() {
    const out = this.events;
    this.events = [];
    return out;
  }
}
