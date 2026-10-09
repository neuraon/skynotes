from PyQt6.QtWidgets import (
    QGraphicsView, QGraphicsScene, QGraphicsProxyWidget,
    QFrame, QWidget
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QTransform, QWheelEvent,
    QMouseEvent, QResizeEvent, QBrush
)
from PyQt6.QtCore import Qt, QPoint, QPointF, QRectF, pyqtSignal
from app.config import config
from app.ui.style import get_tokens


class DocumentCanvasView(QGraphicsView):
    """Word-like document desk viewport supporting true display/viewport zoom transforms.
    
    The document model (font sizes, table dimensions, margin mm, paper dimensions)
    remains completely unchanged at 1:1 scale. Zoom is applied solely as a viewport
    render transform at the display layer.
    """

    zoom_in_requested = pyqtSignal(QPoint)
    zoom_out_requested = pyqtSignal(QPoint)
    zoom_changed = pyqtSignal(int)
    resized = pyqtSignal()

    def __init__(self, editor=None, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.grid_size = 22
        self.show_dots = config.get("show_canvas_dots", False)
        self._current_zoom = 100
        self._minimum_zoom = 25
        self._pan_origin = None
        self._pan_scroll_origin = None

        self._update_colors()

        # Configure graphics view properties
        self.setObjectName("documentCanvasView")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        # Keep a single page visually centered when it fits, and keep the top
        # edge stable while scrolling long, multi-page documents.
        self.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        # High quality rendering hints
        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        # Scene setup
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.proxy: QGraphicsProxyWidget = None

    def _update_colors(self):
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        tokens = get_tokens(theme)
        self.dot_color = QColor(tokens.canvas_dot)
        self.bg_color = QColor(tokens.bg_desk)
        self.setBackgroundBrush(QBrush(self.bg_color))
        self.setStyleSheet(f"background-color: {tokens.bg_desk}; border: none;")
        self.viewport().setStyleSheet(f"background-color: {tokens.bg_desk};")

    def set_theme(self, theme_name: str):
        self._current_theme = theme_name
        self._update_colors()
        self.viewport().update()

    def set_show_dots(self, show: bool):
        self.show_dots = show
        config.set("show_canvas_dots", show)
        self.viewport().update()

    def set_page_widget(self, widget: QWidget):
        if self.proxy is not None:
            self.scene.removeItem(self.proxy)
        self.proxy = self.scene.addWidget(widget)
        self.proxy.setPos(40, 20)
        self.update_scene_geometry(widget.width(), widget.height())

    def update_scene_geometry(self, w: int, h: int):
        if self.proxy is not None:
            self.proxy.setPos(40, 20)
        self.scene.setSceneRect(0, 0, w + 80, h + 80)

    def set_zoom(self, percent: int, anchor_viewport_pos: QPoint = None):
        if not isinstance(anchor_viewport_pos, QPoint):
            anchor_viewport_pos = None
        percent = max(self._minimum_zoom, min(200, percent))
        old_zoom = self._current_zoom
        if old_zoom == percent and anchor_viewport_pos is None:
            return

        # Determine anchor points to keep cursor position stable
        if anchor_viewport_pos is None:
            v = self.viewport()
            anchor_viewport_pos = QPoint(v.width() // 2, v.height() // 2)

        old_scene_pos = self.mapToScene(anchor_viewport_pos)

        self._current_zoom = percent
        scale = percent / 100.0

        # Viewport transformation ONLY (document properties untouched)
        self.setTransform(QTransform().scale(scale, scale))

        # Stabilize anchor point under cursor
        new_viewport_pos = self.mapFromScene(old_scene_pos)
        delta = new_viewport_pos - anchor_viewport_pos
        self.horizontalScrollBar().setValue(
            self.horizontalScrollBar().value() + delta.x()
        )
        self.verticalScrollBar().setValue(
            self.verticalScrollBar().value() + delta.y()
        )

        self.zoom_changed.emit(self._current_zoom)

    def zoom_percent(self) -> int:
        return self._current_zoom

    def fit_to_width(self, card_width: int):
        v_w = self.viewport().width()
        available_w = max(100, v_w - 80)
        target_pct = int(round((available_w / card_width) * 100))
        self.set_zoom(target_pct)

    def fit_to_page(self, card_width: int, single_page_height: int):
        v_w = self.viewport().width()
        v_h = self.viewport().height()
        available_w = max(100, v_w - 80)
        available_h = max(100, v_h - 80)
        scale_w = available_w / card_width
        scale_h = available_h / single_page_height
        target_pct = int(round(min(scale_w, scale_h) * 100))
        self.set_zoom(target_pct)
        self.verticalScrollBar().setValue(0)

    def drawBackground(self, painter: QPainter, rect: QRectF):
        # 1. Fill base desk background
        painter.fillRect(rect, self.bg_color)

        # 2. Draw subtle dot grid if enabled
        if self.show_dots:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self.dot_color)
            grid = self.grid_size
            start_x = int(rect.x() // grid) * grid
            start_y = int(rect.y() // grid) * grid
            end_x = int(rect.right()) + grid
            end_y = int(rect.bottom()) + grid

            for x in range(start_x, end_x, grid):
                for y in range(start_y, end_y, grid):
                    painter.drawEllipse(x, y, 2, 2)

    def wheelEvent(self, event: QWheelEvent):
        # Ctrl/Cmd + Wheel: true canvas zoom toward mouse cursor
        if event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            delta = event.angleDelta().y()
            if delta != 0:
                pos = event.position().toPoint()
                if delta > 0:
                    self.zoom_in_requested.emit(pos)
                else:
                    self.zoom_out_requested.emit(pos)
                event.accept()
                return

        # Normal wheel: scroll canvas vertically/horizontally
        super().wheelEvent(event)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan_origin = event.position().toPoint()
            self._pan_scroll_origin = (self.horizontalScrollBar().value(), self.verticalScrollBar().value())
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._pan_origin is not None and event.buttons() & Qt.MouseButton.MiddleButton:
            delta = event.position().toPoint() - self._pan_origin
            self.horizontalScrollBar().setValue(self._pan_scroll_origin[0] - delta.x())
            self.verticalScrollBar().setValue(self._pan_scroll_origin[1] - delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.MiddleButton and self._pan_origin is not None:
            self._pan_origin = None
            self._pan_scroll_origin = None
            self.unsetCursor()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def resizeEvent(self, event: QResizeEvent):
        super().resizeEvent(event)
        self.resized.emit()
