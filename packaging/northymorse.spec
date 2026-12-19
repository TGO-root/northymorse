# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec. Build with: pyinstaller packaging/northymorse.spec"""
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).resolve().parent
SRC = ROOT / "src"
ICON_FILE = ROOT / "packaging" / ("icon.icns" if sys.platform == "darwin" else "icon.ico")
ICON = str(ICON_FILE) if ICON_FILE.exists() else None

datas, binaries, hiddenimports = [], [], []
for package in ("mediapipe", "OpenGL"):
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    [str(SRC / "northymorse" / "__main__.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas + [(str(SRC / "northymorse" / "assets"), "northymorse/assets")],
    hiddenimports=hiddenimports,
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Northymorse",
    console=False,
    icon=ICON,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Northymorse")

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Northymorse.app",
        icon=ICON,
        bundle_identifier="io.github.northymorse",
        info_plist={"NSCameraUsageDescription": "Northymorse reads hand gestures from the camera."},
    )
