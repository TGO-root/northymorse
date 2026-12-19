#!/usr/bin/env bash
# Northymorse setup helper (interactive). Requires Python 3.11.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON=""
for candidate in python3.11 python3; do
  if command -v "$candidate" >/dev/null 2>&1 &&
     "$candidate" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 11) else 1)'; then
    PYTHON="$candidate"
    break
  fi
done

if [ -z "$PYTHON" ]; then
  echo "Python 3.11 is required (mediapipe 0.10.18). Install it and run this script again." >&2
  exit 1
fi

ensure_venv() {
  if [ ! -x ".venv/bin/python" ]; then
    echo "Creating virtual environment in .venv ..."
    "$PYTHON" -m venv .venv
  fi
  .venv/bin/python -m pip install --upgrade pip >/dev/null
}

setup_dev() {
  ensure_venv
  .venv/bin/python -m pip install -e ".[dev]"
  echo "Running tests ..."
  .venv/bin/python -m pytest -q || echo "Some tests failed. Check the output above."
  echo
  echo "Done. Run the app with:  .venv/bin/python -m northymorse"
}

build_app() {
  ensure_venv
  .venv/bin/python -m pip install -e ".[build]"
  .venv/bin/python -m PyInstaller packaging/northymorse.spec --noconfirm --clean

  case "$(uname -s)" in
    Darwin)
      hdiutil create -volname Northymorse -srcfolder dist/Northymorse.app \
        -ov -format UDZO dist/Northymorse-macOS.dmg
      echo "Installer: dist/Northymorse-macOS.dmg"
      ;;
    Linux)
      tar -czf dist/Northymorse-linux.tar.gz -C dist Northymorse
      echo "Archive: dist/Northymorse-linux.tar.gz"
      ;;
    *)
      echo "Unknown OS. The build is in dist/."
      ;;
  esac
}

echo "Northymorse setup"
echo "  [1] Development environment (venv, editable install, tests)"
echo "  [2] Build installable app (PyInstaller + installer)"
echo "  [q] Quit"
read -r -p "Choose: " choice

case "$choice" in
  1) setup_dev ;;
  2) build_app ;;
  *) echo "Bye." ;;
esac
