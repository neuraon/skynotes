from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QPen
from PyQt6.QtCore import Qt, QPoint
from app.config import config


class DottedCanvasWidget(QWidget):
    """High-DPI desk background canvas supporting clean solid or optional subtle dot matrix."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.grid_size = 22  # 22px spacing between dots
        self.show_dots = config.get("show_canvas_dots", False)
        self._update_colors()

    def _update_colors(self):
        theme = config.get("theme", "dark")
        if theme == "dark":
            self.dot_color = QColor(49, 52, 79, 160)   # Subtle slate/indigo dot
            self.bg_color = QColor(17, 17, 27)          # Clean dark desk (#11111b)
        else:
            self.dot_color = QColor(203, 213, 225, 200) # Soft neutral gray dot
            self.bg_color = QColor(241, 245, 249)       # Clean light desk (#f1f5f9)

    def set_theme(self, theme_name: str):
        self._update_colors()
        self.update()

    def set_show_dots(self, show: bool):
        self.show_dots = show
        config.set("show_canvas_dots", show)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 1. Fill base desk color (clean solid surface)
        painter.fillRect(self.rect(), self.bg_color)

        # 2. Draw dot matrix only if explicitly enabled
        if self.show_dots:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self.dot_color)

            rect = self.rect()
            start_x = (rect.x() // self.grid_size) * self.grid_size
            start_y = (rect.y() // self.grid_size) * self.grid_size

            for x in range(start_x, rect.width() + self.grid_size, self.grid_size):
                for y in range(start_y, rect.height() + self.grid_size, self.grid_size):
                    painter.drawEllipse(x, y, 2, 2)
