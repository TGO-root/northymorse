"""Morse decoding: symbol timing, letter and word segmentation."""
import time

from . import config as cfg

MORSE = {
    ".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E", "..-.": "F",
    "--.": "G", "....": "H", "..": "I", ".---": "J", "-.-": "K", ".-..": "L",
    "--": "M", "-.": "N", "---": "O", ".--.": "P", "--.-": "Q", ".-.": "R",
    "...": "S", "-": "T", "..-": "U", "...-": "V", ".--": "W", "-..-": "X",
    "-.--": "Y", "--..": "Z", "-----": "0", ".----": "1", "..---": "2",
    "...--": "3", "....-": "4", ".....": "5", "-....": "6", "--...": "7",
    "---..": "8", "----.": "9", ".-.-.-": ".", "--..--": ",", "..--..": "?",
    ".--.-.": "@", "-....-": "-", "-..-.": "/",
}
CHEAT = {char: code for code, char in MORSE.items()}
CHEAT_ORDER = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + [str(d) for d in range(10)]


def code_to_glyphs(code):
    """Show dots and dashes as typographic glyphs."""
    return code.replace(".", "\u00b7").replace("-", "\u2014")


def _now(now):
    return time.monotonic() if now is None else now


class Telegraph:
    """Turns key presses (fist = down, open hand = up) into text.

    `words` are finished words, `letters` is the word being built,
    `symbols` is the letter being keyed in.
    """

    def __init__(self):
        self.tscale = 1.0
        self.symbols = ""
        self.letters = ""
        self.words = []
        self.press_t = None
        now = time.monotonic()
        self.last_release = now
        self.last_letter_t = now
        self.letter_closed = True
        self.word_closed = True

    @property
    def text(self):
        return " ".join(self.words + ([self.letters] if self.letters else []))

    @property
    def pending(self):
        return self.symbols

    @property
    def display(self):
        """Text as shown in the transcript, including the letter being keyed."""
        current = self.letters
        if self.symbols:
            glyphs = code_to_glyphs(self.symbols)
            current = f"{current} {glyphs}" if current else glyphs
        return " ".join(self.words + ([current] if current else []))

    def set_text(self, text):
        """Replace the committed text with text edited by the user."""
        parts = text.split(" ")
        self.words = [p for p in parts[:-1] if p]
        self.letters = parts[-1]
        self.last_letter_t = time.monotonic()

    def _flush_letter(self, now=None):
        if self.symbols:
            self.letters += MORSE.get(self.symbols, "#")
            self.symbols = ""
        self.last_letter_t = _now(now)

    def confirm_word(self, now=None):
        self._flush_letter(now)
        if self.letters:
            self.words.append(self.letters)
            self.letters = ""

    def final_text(self):
        self._flush_letter()
        return self.text

    def backspace(self):
        if self.symbols:
            self.symbols = self.symbols[:-1]
        elif self.letters:
            self.letters = self.letters[:-1]
        elif self.words:
            self.letters = self.words.pop()[:-1]

    def clear(self):
        self.symbols = ""
        self.letters = ""
        self.words = []

    def update(self, pattern, now, mode):
        """Advance the decoder. Returns '.' or '-' when a symbol completes."""
        if pattern == "fist":
            if self.press_t is None:
                self.press_t = now
            return None

        if self.press_t is not None:
            if pattern == "open":
                held = now - self.press_t
                self.press_t = None
                if held >= cfg.MIN_PRESS:
                    symbol = "." if held < cfg.DOT_MAX * self.tscale else "-"
                    self.symbols += symbol
                    self.last_release = now
                    self.letter_closed = self.word_closed = False
                    return symbol
            elif pattern == "none" or now - self.press_t > cfg.MAX_PRESS:
                self.press_t = None
            return None

        self._idle(now, mode)
        return None

    def _idle(self, now, mode):
        gap = now - self.last_release
        if not self.letter_closed and gap >= cfg.LETTER_GAP * self.tscale:
            self._flush_letter(now)
            self.letter_closed = True
        if mode == "GAP" and not self.word_closed and gap >= cfg.WORD_GAP * self.tscale:
            self.confirm_word(now)
            self.word_closed = True
        if (mode == "TIMER" and self.letters and not self.symbols
                and now - self.last_letter_t >= cfg.WORD_TIMEOUT * self.tscale):
            self.confirm_word(now)
