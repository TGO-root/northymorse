"""Colours, stylesheet and shared style helpers. Colours come from the logo."""
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QGraphicsDropShadowEffect

ACCENT = QColor(247, 201, 72)       # logo gold
GOLD_LIGHT = QColor(255, 243, 196)  # logo highlight

STYLE = """
QMainWindow, QWidget#root { background: #0d0c12; }
QFrame#island {
    background: rgba(20, 18, 28, 215);
    border: 1px solid rgba(247, 201, 72, 120);
    border-radius: 28px;
}
QFrame#transcript {
    background: rgba(20, 18, 28, 230);
    border: 1px solid rgba(255, 255, 255, 35);
    border-radius: 18px;
}
QFrame#cheat {
    background: rgba(12, 11, 18, 238);
    border: 1px solid rgba(247, 201, 72, 150);
    border-radius: 24px;
}
QLabel { color: #ece9f2; background: transparent; }
QLabel#status { color: #f4f1ff; font-size: 14px; }
QLabel#hold { color: #f7c948; font-size: 13px; font-weight: bold; }
QLabel#row { color: #9a96aa; font-size: 12px; }
QLabel#caption { color: #8c889c; font-size: 11px; }
QLabel#title { color: #f7c948; font-size: 15px; font-weight: bold; }
QLabel#pending { color: #f7c948; font-size: 18px; }
QLineEdit {
    color: #ffffff;
    background: transparent;
    border: none;
    selection-background-color: rgba(247, 201, 72, 140);
}
QPushButton {
    background: rgba(255, 255, 255, 18);
    border: 1px solid rgba(255, 255, 255, 45);
    border-radius: 10px;
    color: #eeeeee;
    padding: 6px 12px;
    font-size: 12px;
}
QPushButton:hover { background: rgba(255, 255, 255, 40); }
QPushButton:checked {
    background: rgba(247, 201, 72, 220);
    color: #111111;
    border-color: #ffe08a;
}
"""


def make_font(size, bold=False):
    font = QFont()
    font.setFamilies(["JetBrains Mono", "Cascadia Mono", "Consolas", "Courier New"])
    font.setStyleHint(QFont.StyleHint.Monospace)
    font.setPointSize(size)
    font.setBold(bold)
    return font


def add_glow(widget, radius=36):
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(radius)
    effect.setColor(QColor(247, 201, 72, 110))
    effect.setOffset(0, 0)
    widget.setGraphicsEffect(effect)
