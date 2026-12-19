"""Qt widgets: camera view, transcript, island, cheat sheet and stage."""
import time

import cv2
import numpy as np
from PySide6.QtCore import (QAbstractAnimation, QEasingCurve, QPointF, QPropertyAnimation,
                            QRect, QRectF, Qt, Signal)
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import (QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QVBoxLayout, QWidget)

from .. import config as cfg
from ..morse import CHEAT, CHEAT_ORDER, code_to_glyphs
from .hand_gl import HandGL
from .styles import ACCENT, GOLD_LIGHT, add_glow, make_font

ISLAND_WIDTH = 680
COMPACT_H = 58
EXPANDED_H = 300


def to_qimage(bgr):
    rgb = np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    h, w, _ = rgb.shape
    return QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


def fit_rect(iw, ih, area):
    """Largest rectangle with the image's aspect ratio that fits inside area."""
    scale = min(area.width() / iw, area.height() / ih)
    w, h = iw * scale, ih * scale
    return QRectF((area.width() - w) / 2, (area.height() - h) / 2, w, h)


def make_button(text, on_click, checkable=False):
    button = QPushButton(text)
    button.setCheckable(checkable)
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(lambda checked=False: on_click(checked) if checkable else on_click())
    return button


def _shape(p, cx, cy, s, symbol):
    if symbol == ".":
        p.drawEllipse(QPointF(cx, cy), s, s)
    else:
        p.drawRoundedRect(QRectF(cx - 2.5 * s, cy - 0.6 * s, 5 * s, 1.2 * s), 0.6 * s, 0.6 * s)


class VideoView(QWidget):
    """Shows an image with its aspect ratio kept, and the flashing dot/dash."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image = None
        self._symbol = None
        self._symbol_t = 0.0
        self.setMinimumSize(320, 240)

    def set_frame(self, image):
        self._image = image
        self.update()

    def show_symbol(self, symbol):
        self._symbol = symbol
        self._symbol_t = time.monotonic()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.fillRect(self.rect(), QColor(8, 8, 12))
        if self._image is not None and not self._image.isNull():
            rect = fit_rect(self._image.width(), self._image.height(), self.rect())
            p.drawImage(rect, self._image)
            if self._symbol:
                self._draw_symbol(p, rect, time.monotonic() - self._symbol_t)
        p.end()

    def _draw_symbol(self, p, rect, age):
        alpha = max(0.0, 1.0 - age / cfg.SYMBOL_FADE)
        if alpha <= 0:
            return
        cx, cy = rect.center().x(), rect.center().y()
        s = min(rect.width(), rect.height()) * 0.08
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(12, 0, -1):
            glow = QColor(ACCENT)
            glow.setAlphaF(0.05 * alpha)
            p.setBrush(glow)
            _shape(p, cx, cy, s * (1 + i * 0.35), self._symbol)
        p.setBrush(QColor(255, 255, 255, int(255 * alpha)))
        _shape(p, cx, cy, s, self._symbol)


class CheatGrid(QWidget):
    """Paints the A-Z and 0-9 table with its Morse codes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._f_symbol = make_font(20, True)
        self._f_code = make_font(11)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        cols, rows = 6, 6
        cw, ch = self.width() / cols, self.height() / rows
        for i, symbol in enumerate(CHEAT_ORDER):
            col, row = i % cols, i // cols
            cell = QRectF(col * cw, row * ch, cw, ch)
            p.setFont(self._f_symbol)
            p.setPen(GOLD_LIGHT)
            p.drawText(cell.adjusted(0, 0, 0, -ch * 0.4), Qt.AlignmentFlag.AlignCenter, symbol)
            p.setFont(self._f_code)
            p.setPen(QColor(150, 150, 165))
            p.drawText(cell.adjusted(0, ch * 0.6, 0, 0),
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                       code_to_glyphs(CHEAT[symbol]))
        p.end()


class CheatSheet(QFrame):
    """Popup card with the Morse table and an optional 3D hand next to it."""
    closed = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("cheat")
        self.setVisible(False)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 14)
        root.setSpacing(10)

        head = QHBoxLayout()
        title = QLabel("MORSE CHEAT SHEET")
        title.setObjectName("title")
        self.toggle_3d = make_button("3D HAND", self._set_3d, checkable=True)
        self.toggle_3d.setChecked(True)
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(self.toggle_3d)
        head.addWidget(make_button("CLOSE", lambda: self.closed.emit()))
        root.addLayout(head)

        body = QHBoxLayout()
        self.grid = CheatGrid()
        self.hand = HandGL()
        body.addWidget(self.grid, 3)
        body.addWidget(self.hand, 2)
        root.addLayout(body, 1)

        hint = QLabel("L-gesture or T closes this sheet")
        hint.setObjectName("caption")
        root.addWidget(hint)
        add_glow(self, 48)

    def _set_3d(self, on):
        self.hand.setVisible(on)

    def set_hand(self, pts, w, h):
        if self.hand.isVisible():
            self.hand.set_landmarks(pts, w, h)


class Island(QFrame):
    """Dynamic-island settings panel. Click the header or use the point gesture."""
    command = Signal(str)

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("island")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.expanded = False
        self._flash = ""
        self._flash_until = 0.0
        self._last_status = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 10, 22, 12)
        root.setSpacing(8)

        head = QHBoxLayout()
        self.status = QLabel()
        self.status.setObjectName("status")
        self.status.setFont(make_font(12))
        self.hold = QLabel()
        self.hold.setObjectName("hold")
        head.addWidget(self.status, 1)
        head.addWidget(self.hold)
        root.addLayout(head)

        self.panel = QWidget()
        self.panel.setVisible(False)
        pl = QVBoxLayout(self.panel)
        pl.setContentsMargins(0, 6, 0, 0)
        pl.setSpacing(8)
        self.mode_btns = self._row(pl, "MODE", [(m, f"mode:{m}", True) for m in cfg.MODES],
                                   exclusive=True)
        self.hand_btns = self._row(pl, "HAND", [("Left", "hand:Left", True),
                                               ("Right", "hand:Right", True)], exclusive=True)
        self.view_btns = self._row(pl, "VIEW", [("MONO 3D", "preview", True),
                                               ("FASTER", "speed:faster", False),
                                               ("SLOWER", "speed:slower", False)])
        self.mono_btn = self.view_btns["MONO 3D"]
        self.action_btns = self._row(pl, "ACTION", [("CONFIRM", "confirm", False),
                                                   ("COPY", "copy", False),
                                                   ("CLEAR", "clear", False),
                                                   ("SHEET", "cheat", True)])
        self.cheat_btn = self.action_btns["SHEET"]

        hint = QLabel("Gestures: peace=confirm  three=mode  rock=MONO  shaka=hand  "
                      "point=island  L=cheat sheet")
        hint.setObjectName("caption")
        pl.addWidget(hint)
        root.addWidget(self.panel)

        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(240)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(lambda: self.panel.setVisible(self.expanded))
        add_glow(self)

    def _row(self, layout, title, specs, exclusive=False):
        row = QHBoxLayout()
        row.setSpacing(6)
        label = QLabel(title)
        label.setObjectName("row")
        label.setFixedWidth(70)
        row.addWidget(label)
        group = QButtonGroup(self)
        group.setExclusive(exclusive)
        buttons = {}
        for text, command, checkable in specs:
            button = make_button(text, lambda _=None, c=command: self.command.emit(c), checkable)
            if checkable and exclusive:
                group.addButton(button)
            row.addWidget(button)
            buttons[text] = button
        layout.addLayout(row)
        return buttons

    def animating(self):
        return self._anim.state() == QAbstractAnimation.State.Running

    def place(self, animate=False):
        parent = self.parentWidget()
        if parent is None:
            return
        pw = parent.width()
        w = min(ISLAND_WIDTH, pw - 32)
        h = EXPANDED_H if self.expanded else COMPACT_H
        target = QRect((pw - w) // 2, 16, w, h)
        if animate:
            self._anim.stop()
            self._anim.setStartValue(self.geometry())
            self._anim.setEndValue(target)
            self._anim.start()
        else:
            self.setGeometry(target)

    def toggle(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.panel.setVisible(True)
        self.place(animate=True)

    def flash(self, message, seconds=1.6):
        self._flash = message
        self._flash_until = time.monotonic() + seconds

    def sync(self, mode, hand, mono, cheat, tscale, pattern, hold_text):
        self.mode_btns[mode].setChecked(True)
        self.hand_btns[hand].setChecked(True)
        self.mono_btn.setChecked(mono)
        self.cheat_btn.setChecked(cheat)

        status = (f"{mode}  |  {hand.upper()} HAND  |  {'3D' if mono else 'CAMERA'}"
                  f"  |  x{tscale:.1f}  |  {pattern.upper()}")
        if status != self._last_status:
            self.status.setText(status)
            self._last_status = status
        shown = self._flash if time.monotonic() < self._flash_until else hold_text
        if shown != self.hold.text():
            self.hold.setText(shown)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and e.position().y() < COMPACT_H:
            self.toggle()
        super().mousePressEvent(e)


class Transcript(QFrame):
    """Transcript bar below the camera. Read-only unless MANUAL EDIT is on."""
    text_edited = Signal(str)
    copy_requested = Signal()
    edit_toggled = Signal(bool)

    def __init__(self):
        super().__init__()
        self.setObjectName("transcript")
        self.setFixedHeight(120)
        self._editing = False

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 12, 22, 12)
        root.setSpacing(6)

        top = QHBoxLayout()
        caption = QLabel("TRANSCRIPT")
        caption.setObjectName("caption")
        self.edit_btn = make_button("MANUAL EDIT", self.set_editing, checkable=True)
        top.addWidget(caption)
        top.addStretch(1)
        top.addWidget(self.edit_btn)
        top.addWidget(make_button("COPY", lambda: self.copy_requested.emit()))
        root.addLayout(top)

        self.edit = QLineEdit()
        self.edit.setFont(make_font(26))
        self.edit.setPlaceholderText("waiting for signal ...")
        self.edit.setReadOnly(True)
        self.edit.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.edit.textEdited.connect(self.text_edited.emit)
        self.edit.returnPressed.connect(lambda: self.set_editing(False))
        root.addWidget(self.edit)
        add_glow(self)

    def is_editing(self):
        return self._editing

    def text(self):
        return self.edit.text()

    def set_editing(self, on):
        if on == self._editing:
            self.edit_btn.setChecked(on)
            return
        self._editing = on
        self.edit_btn.setChecked(on)
        self.edit.setReadOnly(not on)
        self.edit.setFocusPolicy(Qt.FocusPolicy.StrongFocus if on else Qt.FocusPolicy.NoFocus)
        if on:
            self.edit.setFocus()
        else:
            self.edit.clearFocus()
        self.edit_toggled.emit(on)

    def show_state(self, display):
        # While editing, the field is the source of truth, so do not overwrite it.
        if not self._editing and self.edit.text() != display:
            self.edit.setText(display)


class SymbolOverlay(QWidget):
    """Large dot or dash drawn over the whole stage. Transparent to the mouse."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._symbol = None
        self._t = 0.0

    def show_symbol(self, symbol):
        self._symbol = symbol
        self._t = time.monotonic()

    def paintEvent(self, _event):
        if not self._symbol:
            return
        alpha = max(0.0, 1.0 - (time.monotonic() - self._t) / cfg.SYMBOL_FADE)
        if alpha <= 0:
            self._symbol = None
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        s = min(self.width(), self.height()) * 0.08
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(12, 0, -1):
            glow = QColor(ACCENT)
            glow.setAlphaF(0.05 * alpha)
            p.setBrush(glow)
            _shape(p, cx, cy, s * (1 + i * 0.35), self._symbol)
        p.setBrush(QColor(255, 255, 255, int(255 * alpha)))
        _shape(p, cx, cy, s, self._symbol)
        p.end()


class Stage(QWidget):
    """Camera, 3D MONO view, symbol overlay, cheat sheet and island, in that order."""

    def __init__(self):
        super().__init__()
        self.setMinimumSize(640, 360)
        self.video = VideoView(self)
        self.hand3d = HandGL(self)
        self.overlay = SymbolOverlay(self)
        self.cheat = CheatSheet(self)
        self.island = Island(self)
        self.hand3d.hide()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        r = self.rect()
        self.video.setGeometry(r)
        self.hand3d.setGeometry(r)
        self.overlay.setGeometry(r)
        cw = min(1040, r.width() - 40)
        ch = min(680, r.height() - 40)
        self.cheat.setGeometry((r.width() - cw) // 2, (r.height() - ch) // 2, cw, ch)
        if not self.island.animating():
            self.island.place()

    def apply_views(self, mono, cheat):
        show_3d = mono and not cheat
        self.hand3d.setVisible(show_3d)
        self.video.setVisible(not show_3d)
        self.cheat.setVisible(cheat)
        self.cheat.raise_()
        self.island.raise_()
