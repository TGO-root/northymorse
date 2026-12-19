"""OpenGL renderer for the 3D hand (MONO view and cheat-sheet pane)."""
import math

import numpy as np
from OpenGL import GL as gl
from OpenGL import GLU as glu
from PySide6.QtCore import QPointF, Qt
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from ..gestures import HAND_BONES

# Joint radius per landmark: wrist first, then four joints per finger.
RADII = [0.13] + [r for _ in range(5) for r in (0.085, 0.075, 0.065, 0.055)]
GLOW_LAYERS = ((3.2, 0.05), (2.2, 0.09), (1.4, 0.16))
GOLD = (1.0, 0.78, 0.24)
SKIN = (1.0, 0.92, 0.70, 1.0)


class HandGL(QOpenGLWidget):
    """Lit 3D hand with an additive golden glow. Drag with the mouse to rotate."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.points = None
        self.rot_x, self.rot_y = -10.0, 20.0
        self._last = QPointF()
        self._quad = None
        self.setMinimumSize(320, 240)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def set_landmarks(self, pts, w, h):
        if pts is None:
            self.points = None
        else:
            a = np.asarray(pts, np.float64)
            P = np.empty_like(a)
            P[:, 0] = (a[:, 0] / w - 0.5) * 2 * (w / h)
            P[:, 1] = -(a[:, 1] / h - 0.5) * 2
            P[:, 2] = -a[:, 2] / w * 2  # closer to the camera points toward the viewer
            self.points = (P - P.mean(axis=0)) * 2.0
        self.update()

    def initializeGL(self):
        gl.glClearColor(0.03, 0.03, 0.05, 1.0)
        gl.glEnable(gl.GL_DEPTH_TEST)
        gl.glEnable(gl.GL_BLEND)
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        gl.glEnable(gl.GL_LIGHT0)
        gl.glLightfv(gl.GL_LIGHT0, gl.GL_POSITION, (0.6, 0.9, 1.0, 0.0))
        gl.glLightfv(gl.GL_LIGHT0, gl.GL_DIFFUSE, (1.0, 1.0, 1.0, 1.0))
        gl.glLightModelfv(gl.GL_LIGHT_MODEL_AMBIENT, (0.25, 0.22, 0.18, 1.0))
        gl.glLightModeli(gl.GL_LIGHT_MODEL_TWO_SIDE, gl.GL_TRUE)
        gl.glEnable(gl.GL_COLOR_MATERIAL)
        gl.glColorMaterial(gl.GL_FRONT_AND_BACK, gl.GL_AMBIENT_AND_DIFFUSE)
        gl.glEnable(gl.GL_NORMALIZE)
        self._quad = glu.gluNewQuadric()
        glu.gluQuadricNormals(self._quad, glu.GLU_SMOOTH)

    def paintGL(self):
        gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)
        if self.points is None:
            return
        w, h = max(self.width(), 1), max(self.height(), 1)

        gl.glMatrixMode(gl.GL_PROJECTION)
        gl.glLoadIdentity()
        glu.gluPerspective(40, w / h, 0.1, 50)
        gl.glMatrixMode(gl.GL_MODELVIEW)
        gl.glLoadIdentity()
        gl.glTranslatef(0.0, 0.0, -4.5)
        gl.glRotatef(self.rot_x, 1, 0, 0)
        gl.glRotatef(self.rot_y, 0, 1, 0)

        # Glow pass: additive, unlit, no depth writes.
        gl.glDisable(gl.GL_LIGHTING)
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE)
        gl.glDepthMask(gl.GL_FALSE)
        for scale, alpha in GLOW_LAYERS:
            gl.glColor4f(*GOLD, alpha)
            self._draw_hand(self.points, scale)

        # Solid pass: lit, normal blending.
        gl.glDepthMask(gl.GL_TRUE)
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        gl.glEnable(gl.GL_LIGHTING)
        gl.glColor4f(*SKIN)
        self._draw_hand(self.points, 1.0)

    def _draw_hand(self, P, scale):
        gl.glBegin(gl.GL_TRIANGLES)  # palm
        for a, b, c in ((0, 1, 5), (0, 5, 9), (0, 9, 13), (0, 13, 17)):
            n = np.cross(P[b] - P[a], P[c] - P[a])
            n = n / (np.linalg.norm(n) + 1e-9)
            gl.glNormal3f(*n)
            for i in (a, b, c):
                gl.glVertex3f(*P[i])
        gl.glEnd()

        for a, b in HAND_BONES:
            radius = scale * (RADII[a] + RADII[b]) / 2
            self._capsule(P[a], P[b], radius)

        for i in range(len(P)):
            gl.glPushMatrix()
            gl.glTranslatef(*P[i])
            glu.gluSphere(self._quad, scale * RADII[i], 14, 10)
            gl.glPopMatrix()

    def _capsule(self, a, b, r):
        d = b - a
        length = float(np.linalg.norm(d))
        if length < 1e-6:
            return
        d = d / length
        gl.glPushMatrix()
        gl.glTranslatef(*a)
        z = np.array([0.0, 0.0, 1.0])
        axis = np.cross(z, d)
        angle = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(z, d))))))
        if np.linalg.norm(axis) > 1e-6:
            gl.glRotatef(angle, *axis)
        elif d[2] < 0:
            gl.glRotatef(180, 1, 0, 0)
        glu.gluCylinder(self._quad, r, r, length, 14, 1)
        gl.glPopMatrix()

    def mousePressEvent(self, e):
        self._last = e.position()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton:
            d = e.position() - self._last
            self.rot_y += d.x() * 0.5
            self.rot_x = max(-89.0, min(89.0, self.rot_x + d.y() * 0.5))
            self._last = e.position()
            self.update()
