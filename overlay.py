"""
overlay.py
Ventana transparente, siempre-encima y "click-through" (los clics pasan
a través de ella hacia las apps de abajo). Aquí vive:
  - La burbuja de mensajes (como un globo de chat)
  - Las formas/marcadores temporales (círculos, flechas, caminos, etc.)
"""

import math
import time
from typing import Any

from PyQt6.QtCore import QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QApplication, QWidget

ACCENT = QColor(80, 200, 255)


class Marker:
    """Un marcador temporal en pantalla (compatibilidad con el formato viejo)."""

    def __init__(self, x, y, label="", duration=2.5):
        self.x = x
        self.y = y
        self.label = label
        self.expires_at = time.time() + duration


class Shape:
    """Una forma dibujada sobre la pantalla, con expiración propia."""

    def __init__(self, data: dict[str, Any]):
        self.tipo = str(data.get("tipo", "circulo")).lower()
        self.data = data
        self.label = str(data.get("label", ""))
        self.expires_at = time.time() + float(data.get("duracion", 2.5))


class Overlay(QWidget):
    def __init__(self):
        super().__init__()

        virtual = QRect()
        for screen in QApplication.screens():
            virtual = virtual.united(screen.geometry())
        if virtual.isNull():
            virtual = QApplication.primaryScreen().geometry()
        self.setGeometry(virtual)

        # Área real que se está capturando (todos los monitores o uno solo).
        self.capture_rect = (
            virtual.x(),
            virtual.y(),
            virtual.width(),
            virtual.height(),
        )

        # Sin bordes, transparente, siempre visible encima de todo
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool  # no aparece en la barra de tareas
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # CLAVE: los clics/teclas pasan de largo hacia lo que hay debajo.
        # Esto es lo que garantiza que la IA nunca pueda "actuar por ti".
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.message = ""
        self.message_expires_at = 0
        self.shapes: list[Shape] = []
        self.markers: list[Marker] = []
        self.muted = False

        # Redibuja ~10 veces por segundo para animar fade-out y limpiar
        # formas vencidas.
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(100)

        self.show()

    # ---------- API pública ----------

    def say(self, text: str, duration: float = 6.0):
        """Muestra un mensaje tipo burbuja durante `duration` segundos."""
        if self.muted:
            return
        self.message = text
        self.message_expires_at = time.time() + duration
        self.update()

    def mark(self, x: int, y: int, label: str = "", duration: float = 2.5):
        """Dibuja un marcador temporal en (x, y) en píxeles."""
        if self.muted:
            return
        self.markers.append(Marker(x, y, label, duration))
        self.update()

    def draw_shapes(self, shapes: list[dict[str, Any]]):
        """Dibuja formas con coordenadas normalizadas (0-1)."""
        if self.muted or not shapes:
            return
        for data in shapes:
            if isinstance(data, dict):
                self.shapes.append(Shape(data))
        self.update()

    def set_muted(self, muted: bool):
        self.muted = muted
        if muted:
            self.message = ""
            self.markers.clear()
            self.shapes.clear()
            self.update()

    def set_capture_rect(self, left: int, top: int, width: int, height: int):
        """Indica qué zona de la pantalla se está capturando (multimonitor)."""
        if width > 0 and height > 0:
            self.capture_rect = (int(left), int(top), int(width), int(height))
            self.update()

    def toggle_visible(self):
        self.setVisible(not self.isVisible())

    # ---------- Internals ----------

    def _tick(self):
        now = time.time()
        changed = False

        if self.message and now > self.message_expires_at:
            self.message = ""
            changed = True

        alive_shapes = [s for s in self.shapes if s.expires_at > now]
        if len(alive_shapes) != len(self.shapes):
            self.shapes = alive_shapes
            changed = True

        alive = [m for m in self.markers if m.expires_at > now]
        if len(alive) != len(self.markers):
            self.markers = alive
            changed = True

        if changed or self.shapes or self.markers:
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        for shape in self.shapes:
            self._draw_shape(painter, shape)

        for m in self.markers:
            self._draw_marker(painter, m)

        if self.message:
            self._draw_bubble(painter, self.message)

    # ---------- Dibujo de formas ----------

    def _px(self, x: float, y: float) -> tuple[float, float]:
        left, top, width, height = self.capture_rect
        origin = self.geometry()
        px = left + float(x) * width - origin.x()
        py = top + float(y) * height - origin.y()
        return px, py

    def _draw_shape(self, painter: QPainter, shape: Shape):
        d = shape.data
        tipo = shape.tipo
        pen = QPen(ACCENT, 3)
        painter.setPen(pen)
        painter.setBrush(QColor(80, 200, 255, 45))

        try:
            if tipo == "circulo":
                cx, cy = self._px(d.get("x", 0.5), d.get("y", 0.5))
                r = float(d.get("r", 0.03)) * min(self.width(), self.height())
                painter.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))
                self._draw_label(painter, cx + r + 6, cy + 4, shape.label)

            elif tipo == "flecha":
                x1, y1 = self._px(*d.get("desde", [0.1, 0.1]))
                x2, y2 = self._px(*d.get("hasta", [0.5, 0.5]))
                painter.drawLine(int(x1), int(y1), int(x2), int(y2))
                self._draw_arrow_head(painter, x1, y1, x2, y2)
                self._draw_label(painter, x2 + 8, y2 + 4, shape.label)

            elif tipo == "camino":
                puntos = d.get("puntos") or []
                pts = [self._px(p[0], p[1]) for p in puntos if len(p) >= 2]
                for i in range(len(pts) - 1):
                    painter.drawLine(
                        int(pts[i][0]),
                        int(pts[i][1]),
                        int(pts[i + 1][0]),
                        int(pts[i + 1][1]),
                    )
                if len(pts) >= 2:
                    self._draw_arrow_head(painter, pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1])
                self._draw_label(painter, pts[-1][0] + 8, pts[-1][1] + 4, shape.label)

            elif tipo == "rect":
                x, y = self._px(d.get("x", 0.3), d.get("y", 0.3))
                w = float(d.get("w", 0.2)) * self.width()
                h = float(d.get("h", 0.1)) * self.height()
                painter.drawRect(int(x), int(y), int(w), int(h))
                self._draw_label(painter, x, y - 8, shape.label)

            elif tipo == "texto":
                x, y = self._px(d.get("x", 0.5), d.get("y", 0.5))
                self._draw_label(painter, x, y, shape.label, size=12)

        except Exception:
            # Una forma mal formada nunca debe romper el overlay
            pass

    def _draw_arrow_head(self, painter: QPainter, x1, y1, x2, y2):
        angle = math.atan2(y2 - y1, x2 - x1)
        size = 14
        for delta in (math.pi / 6, -math.pi / 6):
            hx = x2 - size * math.cos(angle - delta)
            hy = y2 - size * math.sin(angle - delta)
            painter.drawLine(int(x2), int(y2), int(hx), int(hy))

    def _draw_label(self, painter: QPainter, x, y, text, size=10):
        if not text:
            return
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Segoe UI", size, QFont.Weight.Bold))
        painter.drawText(int(x), int(y), text)

    def _draw_marker(self, painter: QPainter, m: Marker):
        # Círculo pulsante simple señalando un punto de la pantalla
        radius = 18
        painter.setPen(QPen(QColor(80, 200, 255, 220), 3))
        painter.setBrush(QColor(80, 200, 255, 60))
        painter.drawEllipse(int(m.x - radius), int(m.y - radius), radius * 2, radius * 2)
        self._draw_label(painter, m.x + radius + 6, m.y + 4, m.label)

    def _draw_bubble(self, painter: QPainter, text: str):
        font = QFont("Segoe UI", 11)
        painter.setFont(font)
        metrics = painter.fontMetrics()

        padding = 14
        max_width = 320
        text_rect = metrics.boundingRect(
            QRectF(0, 0, max_width, 1000).toRect(),
            Qt.TextFlag.TextWordWrap,
            text,
        )
        bubble_w = min(max_width, text_rect.width()) + padding * 2
        bubble_h = text_rect.height() + padding * 2

        # Esquina inferior derecha, como una notificación de chat
        margin = 24
        x = self.width() - bubble_w - margin
        y = self.height() - bubble_h - margin

        path = QPainterPath()
        path.addRoundedRect(QRectF(x, y, bubble_w, bubble_h), 16, 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(30, 30, 35, 235))
        painter.drawPath(path)

        painter.setPen(QColor(235, 235, 240))
        painter.drawText(
            QRectF(x + padding, y + padding, bubble_w - padding * 2, bubble_h - padding * 2),
            Qt.TextFlag.TextWordWrap,
            text,
        )
