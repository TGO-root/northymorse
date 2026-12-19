"""Central configuration. Tune timing and camera behaviour here."""
import sys
from pathlib import Path

APP_NAME = "Northymorse"

CAMERA_INDEX = 0
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
SWAP_HAND_LABELS = False  # set True if MediaPipe reports Left/Right swapped

# Telegraph timing, in seconds
DOT_MAX = 0.35        # a press shorter than this is a dot
MIN_PRESS = 0.05      # shorter presses are treated as noise
MAX_PRESS = 2.5       # longest allowed key press before it is cancelled
LETTER_GAP = 0.55     # pause that closes a letter
WORD_GAP = 1.20       # pause that closes a word (GAP mode)
WORD_TIMEOUT = 2.5    # silence that closes a word (TIMER mode)
HOLD_SECONDS = 1.0    # how long a command gesture must be held
SYMBOL_FADE = 0.6     # seconds the large dot/dash stays visible

BLUR_RADIUS = 14      # background blur for the cheat sheet
MODES = ("MANUAL", "TIMER", "GAP")
DEFAULT_MODE = "TIMER"

TRANSCRIPT_FILE = Path.home() / ".northymorse" / "last_transcript.txt"


def resource_path(*parts):
    """Resolve a bundled resource in development and in a PyInstaller build."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


LOGO_PATH = resource_path("northymorse", "assets", "logo.svg")
