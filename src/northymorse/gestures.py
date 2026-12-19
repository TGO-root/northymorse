"""Hand tracking (MediaPipe), finger classification and gesture holding."""
import math

import cv2
import mediapipe as mp

from . import config as cfg

HAND_BONES = list(mp.solutions.hands.HAND_CONNECTIONS)
FINGERS = (("index", 8, 6), ("middle", 12, 10), ("ring", 16, 14), ("pinky", 20, 18))

GESTURE_COMMANDS = {
    "peace": "confirm",
    "three": "mode",
    "rock": "preview",
    "shaka": "hand",
    "point": "expand",
    "cheat": "cheat",
}


class HandTracker:
    def __init__(self):
        self._hands = mp.solutions.hands.Hands(
            max_num_hands=2, min_detection_confidence=0.6, min_tracking_confidence=0.5)

    def close(self):
        self._hands.close()

    def detect(self, frame_bgr, side):
        """Return (selected_landmarks or None, [(label, landmarks), ...]).

        Each landmark is (x_px, y_px, z), where z is relative depth in pixels.
        """
        h, w = frame_bgr.shape[:2]
        result = self._hands.process(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        hands, selected = [], None
        for landmarks, handedness in zip(result.multi_hand_landmarks or [],
                                         result.multi_handedness or []):
            label = handedness.classification[0].label
            if cfg.SWAP_HAND_LABELS:
                label = "Left" if label == "Right" else "Right"
            pts = [(p.x * w, p.y * h, p.z * w) for p in landmarks.landmark]
            hands.append((label, pts))
            if selected is None and label == side:
                selected = pts
        return selected, hands


def _dist(p, a, b):
    """2D distance, used for finger extension checks."""
    return math.dist(p[a][:2], p[b][:2])


def finger_states(p):
    up = {name: _dist(p, tip, 0) > 1.2 * _dist(p, pip, 0) for name, tip, pip in FINGERS}
    up["thumb"] = _dist(p, 4, 17) > 1.2 * _dist(p, 3, 17)
    return up


def classify(up):
    f = (up["index"], up["middle"], up["ring"], up["pinky"])
    count = sum(f)
    if count == 4:
        return "open"
    if count == 0:
        return "fist"
    if f == (1, 0, 0, 0):
        return "cheat" if up["thumb"] else "point"
    if f == (1, 1, 0, 0):
        return "peace"
    if f == (1, 1, 1, 0):
        return "three"
    if f == (1, 0, 0, 1):
        return "rock"
    if f == (0, 0, 0, 1) and up["thumb"]:
        return "shaka"
    return "other"


class Holder:
    """Fires a command once its gesture has been held for HOLD_SECONDS."""

    def __init__(self):
        self.label = None
        self.t0 = 0.0
        self.fired = False

    def update(self, label, now):
        if label != self.label:
            self.label, self.t0, self.fired = label, now, False
            return None, 0.0
        if label is None or self.fired:
            return None, 0.0
        progress = min((now - self.t0) / cfg.HOLD_SECONDS, 1.0)
        if progress >= 1.0:
            self.fired = True
            return label, 1.0
        return None, progress
