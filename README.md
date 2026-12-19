<p align="center">
  <img src="src/northymorse/assets/Logo-name.svg" width="280" alt="Northymorse logo" />
</p>

<h1 align="center">Northymorse</h1>

<p align="center">
  Tap out Morse code with your hand. Your fist is the telegraph key.
</p>

<p align="center">
  <a href="https://github.com/TGO-root/northymorse/releases"><img alt="Release" src="https://img.shields.io/badge/release-v0.1.0--preview-f7c948?style=flat-square"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.11-f7c948?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-f7c948?style=flat-square">
</p>

---

## Preview

<p align="center">
  <img src="docs/screenshots/camera.png" width="820" alt="Main camera view with skeleton and transcript" />
</p>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/island-expanded.png" width="100%" alt="Expanded dynamic island" /><br/>
      <sub>Dynamic island settings</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/mono-3d.png" width="100%" alt="MONO 3D hand with glow" /><br/>
      <sub>MONO 3D hand with golden glow</sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <img src="docs/screenshots/cheat-sheet.png" width="82%" alt="Morse cheat sheet popup with 3D hand" /><br/>
      <sub>Morse cheat sheet with the 3D hand</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/demo.gif" width="720" alt="Typing HELLO with Morse gestures" /><br/>
  <sub>Typing "HELLO" with gestures</sub>
</p>

## Overview

Northymorse watches your webcam, tracks your hand with MediaPipe, and turns open and close motions into dots and dashes. The Morse is decoded into text in a transcript bar below the camera, which you can edit by hand.

The interface is a glass-style design in the logo's gold and black. Settings live in a dynamic-island panel that you can open with the mouse or with a gesture. A MONO 3D mode shows your hand as a lit, glowing 3D model rendered with OpenGL, and the Morse cheat sheet pops up over a blurred camera feed with an optional 3D hand beside the table.

## Features

- **Morse input** with your hand: a fist presses the key, an open hand releases it.
- **Three word-confirmation modes:** `MANUAL` (confirm with a gesture or key), `TIMER` (confirm after silence), and `GAP` (confirm after a long pause).
- **Manual edit:** the transcript is read-only until you press **MANUAL EDIT**. While it is on, the keyboard goes to the text field and Morse input pauses. Press Enter or the button again to return to Morse input.
- **Gesture commands** with a one-second hold, so accidental poses do not fire.
- **Dynamic island** with mode, hand, view, and action controls, usable with mouse or gestures.
- **MONO 3D view:** your hand as a lit 3D model with a golden glow. Drag to rotate.
- **Morse cheat sheet** popup with a blurred background and an optional 3D hand.
- **Left or right hand** selection.
- **Installers** for Windows, macOS, and Linux.

## Gestures

| Gesture | Action |
|---|---|
| Fist (hold) | Press the Morse key |
| Open hand | Release the key, which records a dot or dash |
| Peace sign, held 1 s | Confirm the current word |
| Three fingers, held 1 s | Cycle the confirmation mode |
| Rock sign, held 1 s | Toggle MONO 3D view |
| Shaka, held 1 s | Switch the active hand |
| Point, held 1 s | Open or close the island |
| L (thumb and index), held 1 s | Open or close the cheat sheet |

## Keyboard shortcuts

| Key | Action |
|---|---|
| `Space` | Confirm word |
| `M` | Cycle mode |
| `H` | Switch hand |
| `P` | Toggle MONO 3D |
| `T` | Toggle cheat sheet |
| `I` | Toggle island |
| `C` | Clear transcript |
| `Y` | Copy transcript |
| `+` / `-` | Faster / slower keying |
| `Backspace` | Delete last symbol, letter, or word |
| `Esc` | Close cheat sheet, or quit |
| `Q` | Quit |

Keyboard input is ignored while you are typing in the transcript.

## Installation (end users)

Download the latest build from **Releases**:

- **Windows:** run `Northymorse-Setup-x.y.z.exe`.
- **macOS:** open `Northymorse-macOS.dmg` and drag the app to Applications. The first time, right-click the app and choose Open, because the build is not notarized. Allow camera access when prompted.
- **Linux:** extract `Northymorse-linux.tar.gz` and run `./Northymorse/Northymorse`.

## Running from source

Requirements: Python **3.11**, a webcam.

```bash
git clone https://github.com/TGO-root/northymorse.git
cd northymorse
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .
python -m northymorse
```

## Development setup

Interactive helpers are in `scripts/`. They check for Python 3.11, then ask whether you want a development environment or an installable build.

```bash
./scripts/setup.sh     # bash
./scripts/setup.zsh    # zsh
```

```powershell
.\scripts\setup.ps1    # Windows PowerShell
```

Option `[1]` creates `.venv`, installs the package in editable mode with dev tools, and runs the tests. Option `[2]` builds the app with PyInstaller and then creates the platform installer.

Run tests manually with:

```bash
pytest -q
```

## Building installers

Option `[2]` in the setup script covers all platforms. Manual steps:

```bash
pip install -e ".[build]"
pyinstaller packaging/northymorse.spec --noconfirm --clean
```

- **Windows:** install [Inno Setup 6](https://jrsoftware.org/isinfo.php), then run `ISCC installer\northymorse.iss`. The output is `dist/Northymorse-Setup-0.1.0.exe`.
- **macOS:** `hdiutil create -volname Northymorse -srcfolder dist/Northymorse.app -ov -format UDZO dist/Northymorse-macOS.dmg`
- **Linux:** `tar -czf dist/Northymorse-linux.tar.gz -C dist Northymorse`

To add an icon, create `packaging/icon.ico` (Windows) and `packaging/icon.icns` (macOS) from `src/northymorse/assets/logo.svg`. The build works without them.

## Project structure

```
src/northymorse/
  config.py        timing and camera settings, resource paths
  morse.py         Telegraph: symbol timing and text segmentation
  gestures.py      MediaPipe tracking, finger classification, gesture holder
  render.py        OpenCV skeleton drawing for the camera view
  app.py           entry point: camera check, Qt startup
  ui/
    styles.py      stylesheet, fonts, glow effects
    hand_gl.py     OpenGL 3D hand renderer
    widgets.py     video view, transcript, island, cheat sheet, stage
    main_window.py frame loop, command dispatch, keyboard handling
tests/             unit tests for decoding and gesture classification
packaging/         PyInstaller spec
installer/         Inno Setup script
scripts/           interactive setup helpers (bash, zsh, PowerShell)
```

## Technical notes

**Pipeline.** Each frame (about 66 per second, driven by a `QTimer`) goes through: capture, horizontal flip, MediaPipe Hands, finger classification, gesture holder, Morse decoder, then drawing. Everything runs on the Qt main thread, so there is no shared state between threads.

**Finger classification.** A finger counts as extended when its tip is more than 1.2 times as far from the wrist as its PIP joint. The thumb uses the same test against the pinky base. Distances use 2D landmark coordinates for stability.

**Morse timing.** A press shorter than `DOT_MAX` (0.35 s) is a dot, and a longer one is a dash. Presses under `MIN_PRESS` are ignored. A letter closes after `LETTER_GAP`. Word confirmation depends on the mode. All timings scale with the speed setting.

**3D rendering.** MediaPipe returns 21 landmarks with relative depth. The renderer centres and scales them, draws the palm as triangles with per-face normals, draws each bone as a cylinder, and draws each joint as a sphere with a radius that depends on the joint. The glow is three additive, unlit passes drawn behind the solid mesh with depth writes disabled. This is a stylized skeleton model, not a full hand mesh. A MANO-style parametric model would give a more realistic shape.

**Transcript editing.** The transcript is a `QLineEdit`, read-only by default. Enabling MANUAL EDIT pauses the decoder and gives the field focus. Closing the edit calls `Telegraph.set_text`, which splits the text on spaces. The last segment becomes the current word, so decoding continues from there.

**Storage.** Copying the transcript also writes it to `~/.northymorse/last_transcript.txt`.

## Troubleshooting

- **Camera does not open:** change `CAMERA_INDEX` in `config.py`, and check that no other app is using the camera.
- **Left and right are swapped:** set `SWAP_HAND_LABELS = True`.
- **Dots are read as dashes or the reverse:** adjust `DOT_MAX`, or use `+` and `-`.
- **Black 3D view:** update your graphics driver. OpenGL 3.x or newer is required.
- **Gestures misread:** improve the lighting and keep your hand flat and facing the camera.
- **macOS blocks the app:** right-click the app and choose Open. Allow camera access in System Settings.

## Roadmap

- Gesture-driven editing of individual letters
- Persian (RTL) text rendering
- Language model correction of decoded text
- Full parametric hand mesh for the 3D view
- CI builds for all three platforms

## Contributing

Issues and pull requests are welcome. Run `pytest -q` before opening a pull request.

## License

MIT. See [LICENSE](LICENSE).

---

Built by **TGO.lab**