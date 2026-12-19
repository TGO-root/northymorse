"""OpenCV drawing for the raw camera view."""
import cv2

from .gestures import HAND_BONES

SELECTED_COLOR = (60, 200, 255)  # BGR, which is gold in RGB
OTHER_COLOR = (150, 150, 150)


def draw_hands(img, hands, selected):
    """Draw the 2D skeleton of every detected hand; the selected hand is gold."""
    for _, pts in hands:
        color = SELECTED_COLOR if pts is selected else OTHER_COLOR
        xy = [(int(x), int(y)) for x, y, _ in pts]
        for a, b in HAND_BONES:
            cv2.line(img, xy[a], xy[b], color, 2, cv2.LINE_AA)
        for point in xy:
            cv2.circle(img, point, 5, (20, 20, 20), -1, cv2.LINE_AA)
            cv2.circle(img, point, 3, color, -1, cv2.LINE_AA)
