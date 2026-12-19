"""Main window: connects the camera, hand tracking, Morse decoder and UI."""
import time

import cv2
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget

from .. import config as cfg
from ..gestures import GESTURE_COMMANDS, HandTracker, Holder, classify, finger_states
from ..morse import Telegraph
from ..render import draw_hands
from .styles import STYLE
from .widgets import Stage, Transcript, to_qimage

KEY_COMMANDS = {
    " ": "confirm", "m": "mode", "h": "hand", "p": "preview", "t": "cheat",
    "c": "clear", "y": "copy", "i": "expand",
    "+": "speed:faster", "=": "speed:faster", "-": "speed:slower",
}


class MainWindow(QMainWindow):
    def __init__(self, cap):
        super().__init__()
        self.setWindowTitle(cfg.APP_NAME)
        self.setWindowIcon(QIcon(str(cfg.LOGO_PATH)))
        self.resize(1280, 880)
        self.setMinimumSize(900, 660)
        self.setStyleSheet(STYLE)

        self.cap = cap
        self.tracker = HandTracker()
        self.telegraph = Telegraph()
        self.holder = Holder()
        self.mode = cfg.DEFAULT_MODE
        self.hand = "Right"
        self.mono_on = False
        self.cheat_on = False

        self.stage = Stage()
        self.transcript = Transcript()
        self.transcript.text_edited.connect(self.telegraph.set_text)
        self.transcript.copy_requested.connect(self.copy_text)
        self.transcript.edit_toggled.connect(self._on_edit_toggled)
        self.stage.island.command.connect(self.handle_command)
        self.stage.cheat.closed.connect(lambda: self.handle_command("cheat"))

        central = QWidget()
        central.setObjectName("root")
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        layout.addWidget(self.stage, 1)
        layout.addWidget(self.transcript)
        self.setCentralWidget(central)

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()
        self.stage.apply_views(self.mono_on, self.cheat_on)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(15)

    def _on_edit_toggled(self, on):
        if on:
            self.telegraph.press_t = None  # drop any key press in progress
        else:
            self.telegraph.set_text(self.transcript.text())
            self.setFocus()  # hand the keyboard back to the app

    def tick(self):
        ok, frame = self.cap.read()
        if not ok:
            return
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        now = time.monotonic()

        selected, hands = self.tracker.detect(frame, self.hand)
        pattern = classify(finger_states(selected)) if selected else "none"

        command, progress = self.holder.update(GESTURE_COMMANDS.get(pattern), now)
        if command:
            self.telegraph.press_t = None
            self.handle_command(command)

        if self.transcript.is_editing():
            symbol = None  # Morse input is paused during manual edit
        else:
            symbol = self.telegraph.update(pattern, now, self.mode)
        if symbol:
            self.stage.overlay.show_symbol(symbol)

        if self.cheat_on:
            background = cv2.GaussianBlur(frame, (0, 0), cfg.BLUR_RADIUS)
            self.stage.video.set_frame(to_qimage(background))
            self.stage.cheat.set_hand(selected, w, h)
        elif self.mono_on:
            self.stage.hand3d.set_landmarks(selected, w, h)
        else:
            draw_hands(frame, hands, selected)
            self.stage.video.set_frame(to_qimage(frame))

        hold_text = ""
        if progress > 0 and self.holder.label:
            hold_text = f"HOLD {self.holder.label.upper()}  {int(progress * 100)}%"
        self.stage.island.sync(self.mode, self.hand, self.mono_on, self.cheat_on,
                               self.telegraph.tscale, pattern, hold_text)
        self.stage.overlay.update()  # keeps the dot/dash fading smoothly
        self.transcript.show_state(self.telegraph.display)

    def handle_command(self, command):
        name, _, arg = command.partition(":")
        island = self.stage.island
        if name == "confirm":
            self.telegraph.confirm_word()
            island.flash("WORD CONFIRMED")
        elif name == "mode":
            if arg in cfg.MODES:
                self.mode = arg
            else:
                self.mode = cfg.MODES[(cfg.MODES.index(self.mode) + 1) % len(cfg.MODES)]
            island.flash(f"MODE: {self.mode}")
        elif name == "hand":
            if arg in ("Left", "Right"):
                self.hand = arg
            else:
                self.hand = "Left" if self.hand == "Right" else "Right"
            island.flash(f"HAND: {self.hand.upper()}")
        elif name == "preview":
            self.mono_on = not self.mono_on
            island.flash(f"MONO 3D {'ON' if self.mono_on else 'OFF'}")
        elif name == "cheat":
            self.cheat_on = not self.cheat_on
            island.flash(f"CHEAT SHEET {'ON' if self.cheat_on else 'OFF'}")
        elif name == "speed":
            if arg == "faster":
                self.telegraph.tscale = max(0.4, self.telegraph.tscale - 0.1)
            else:
                self.telegraph.tscale = min(2.5, self.telegraph.tscale + 0.1)
        elif name == "expand":
            island.toggle()
        elif name == "copy":
            self.copy_text()
        elif name == "clear":
            self.telegraph.clear()
            island.flash("CLEARED")
        elif name == "backspace":
            self.telegraph.backspace()
        self.stage.apply_views(self.mono_on, self.cheat_on)

    def copy_text(self):
        text = self.telegraph.final_text()
        QApplication.clipboard().setText(text)
        self._save(text)
        self.stage.island.flash("COPIED TO CLIPBOARD")

    def _save(self, text):
        cfg.TRANSCRIPT_FILE.parent.mkdir(parents=True, exist_ok=True)
        cfg.TRANSCRIPT_FILE.write_text(text, encoding="utf-8")

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            if self.cheat_on:
                self.handle_command("cheat")
            else:
                self.close()
            return
        if e.text().lower() == "q":
            self.close()
            return
        if e.key() == Qt.Key.Key_Backspace:
            self.handle_command("backspace")
            return
        command = KEY_COMMANDS.get(e.text().lower())
        if command:
            self.handle_command(command)
        else:
            super().keyPressEvent(e)

    def closeEvent(self, e):
        self.timer.stop()
        self.cap.release()
        self.tracker.close()
        self._save(self.telegraph.final_text())
        super().closeEvent(e)
