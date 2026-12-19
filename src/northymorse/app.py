"""Application entry point: camera check, Qt setup and window launch."""
import sys

import cv2
import PySide6.QtSvg  # noqa: F401  (loads the SVG icon plugin)
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import QApplication

from . import config as cfg
from .ui.main_window import MainWindow
from .ui.styles import make_font


def main():
    fmt = QSurfaceFormat()
    fmt.setDepthBufferSize(24)
    fmt.setSamples(4)
    QSurfaceFormat.setDefaultFormat(fmt)

    cap = cv2.VideoCapture(cfg.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.CAMERA_HEIGHT)
    if not cap.isOpened():
        print(f"Cannot open camera index {cfg.CAMERA_INDEX}", file=sys.stderr)
        return 1

    app = QApplication(sys.argv)
    app.setApplicationName(cfg.APP_NAME)
    app.setFont(make_font(11))
    window = MainWindow(cap)
    window.show()
    return app.exec()
