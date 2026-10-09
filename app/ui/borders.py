from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QSpinBox,
    QPushButton, QFrame, QCheckBox, QColorDialog, QToolButton, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QFont

from app.config import config
from app.ui.style import get_tokens
from app.ui.icons import get_fa_icon


def _safe_border_color(value: str | None) -> str:
    color = QColor(value or "#000000")
    if not color.isValid():
        return "#000000"
    if isinstance(value, str) and value.startswith("#") and len(value) in (4, 7):
        return value
    return color.name()


class CustomMarginsDialog(QDialog):
    """Word-style Custom Margins dialog (Top, Bottom, Left, Right in mm)."""

    def __init__(self, top=25, bottom=25, left=25, right=25, parent=None, theme=None):
        super().__init__(parent)
        self.setWindowTitle("Page Margins Setup")
        self.setFixedWidth(340)
        self.top_mm = top
        self.bottom_mm = bottom
        self.left_mm = left
        self.right_mm = right
        self.theme = theme or config.get("theme", "dark")
        self._init_ui()

    def _init_ui(self):
        tokens = get_tokens(self.theme)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)
        self.lbl_icon = QLabel()
        self.lbl_icon.setPixmap(get_fa_icon("sliders", self.theme, 16).pixmap(16, 16))
        header_layout.addWidget(self.lbl_icon)

        self.lbl_title = QLabel("Custom Margins (mm)")
        self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {tokens.accent};")
        header_layout.addWidget(self.lbl_title)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        grid = QVBoxLayout()

        # Top
        r_top = QHBoxLayout()
        r_top.addWidget(QLabel("Top Margin:"))
        self.spin_top = QSpinBox()
        self.spin_top.setRange(5, 100)
        self.spin_top.setValue(self.top_mm)
        self.spin_top.setSuffix(" mm")
        r_top.addWidget(self.spin_top)
        grid.addLayout(r_top)

        # Bottom
        r_bottom = QHBoxLayout()
        r_bottom.addWidget(QLabel("Bottom Margin:"))
        self.spin_bottom = QSpinBox()
        self.spin_bottom.setRange(5, 100)
        self.spin_bottom.setValue(self.bottom_mm)
        self.spin_bottom.setSuffix(" mm")
        r_bottom.addWidget(self.spin_bottom)
        grid.addLayout(r_bottom)

        # Left
        r_left = QHBoxLayout()
        r_left.addWidget(QLabel("Left Margin:"))
        self.spin_left = QSpinBox()
        self.spin_left.setRange(5, 100)
        self.spin_left.setValue(self.left_mm)
        self.spin_left.setSuffix(" mm")
        r_left.addWidget(self.spin_left)
        grid.addLayout(r_left)

        # Right
        r_right = QHBoxLayout()
        r_right.addWidget(QLabel("Right Margin:"))
        self.spin_right = QSpinBox()
        self.spin_right.setRange(5, 100)
        self.spin_right.setValue(self.right_mm)
        self.spin_right.setSuffix(" mm")
        r_right.addWidget(self.spin_right)
        grid.addLayout(r_right)

        layout.addLayout(grid)

        # Buttons
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_apply = QPushButton("Apply Margins")
        btn_apply.setObjectName("primaryButton")
        btn_apply.clicked.connect(self.accept)
        btn_box.addWidget(btn_apply)

        layout.addLayout(btn_box)

    def apply_theme(self, theme: str):
        self.theme = theme
        tokens = get_tokens(theme)
        if hasattr(self, "lbl_title"):
            self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {tokens.accent};")
        if hasattr(self, "lbl_icon"):
            self.lbl_icon.setPixmap(get_fa_icon("sliders", self.theme, 16).pixmap(16, 16))

    def get_margins_mm(self):
        return (
            self.spin_top.value(),
            self.spin_bottom.value(),
            self.spin_left.value(),
            self.spin_right.value()
        )


class PatternSampleCard(QFrame):
    """Small selectable visual sample showing the actual rendered border pattern line and label."""
    clicked = pyqtSignal(str)

    def __init__(self, style_id: str, label_text: str, parent=None, theme="dark"):
        super().__init__(parent)
        self.style_id = style_id
        self.label_text = label_text
        self.is_selected = False
        self.sample_color = "#000000"
        self.theme = theme
        self.setFixedSize(74, 54)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"Border pattern {label_text}")

    def set_selected(self, selected: bool):
        self.is_selected = selected
        self.update()

    def set_sample_color(self, color_hex: str):
        self.sample_color = color_hex
        self.update()

    def set_theme(self, theme: str):
        self.theme = theme
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.style_id)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        tokens = get_tokens(self.theme)

        w = self.width()
        h = self.height()
        rect = QRectF(0.5, 0.5, w - 1, h - 1)

        if self.is_selected:
            painter.setPen(QPen(QColor(tokens.accent), 2))
            painter.setBrush(QColor(tokens.bg_surface_hover))
        else:
            painter.setPen(QPen(QColor(tokens.border_medium), 1))
            painter.setBrush(QColor(tokens.bg_surface))

        painter.drawRoundedRect(rect, 4, 4)

        # Draw line pattern sample
        line_color = QColor(self.sample_color)
        line_y = 18

        if self.style_id == "solid":
            pen = QPen(line_color, 2, Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            painter.drawLine(10, line_y, w - 10, line_y)
        elif self.style_id == "dotted":
            pen = QPen(line_color, 2, Qt.PenStyle.DotLine)
            painter.setPen(pen)
            painter.drawLine(10, line_y, w - 10, line_y)
        elif self.style_id == "dashed":
            pen = QPen(line_color, 2, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(10, line_y, w - 10, line_y)
        elif self.style_id == "double":
            pen = QPen(line_color, 1, Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            painter.drawLine(10, line_y - 2, w - 10, line_y - 2)
            painter.drawLine(10, line_y + 2, w - 10, line_y + 2)

        # Draw label
        painter.setPen(QColor(tokens.text_primary if self.is_selected else tokens.text_secondary))
        font = QFont("Segoe UI", 9)
        painter.setFont(font)
        text_rect = QRectF(0, 28, w, 20)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self.label_text)
        painter.end()


class PageBorderDialog(QDialog):
    """Compact document page border setup panel with live document preview."""

    preview_changed = pyqtSignal(object)  # Emitted with border dict or None
    reset_requested = pyqtSignal()

    def __init__(self, initial_border: dict | None = None, parent=None, theme=None):
        super().__init__(parent)
        self.setWindowTitle("Page Border Setup")
        self.setFixedWidth(350)
        self.theme = theme or config.get("theme", "dark")
        self.initial_border = initial_border.copy() if initial_border else None
        self.applied = False

        init = initial_border or {}
        self.style = init.get("style", "solid")
        self.color = _safe_border_color(init.get("color"))
        self.position = init.get("position", "page_edge")
        if self.position not in ("page_edge", "text_area"):
            self.position = "page_edge"
        default_dist = 10.0 if self.position == "page_edge" else 2.0
        self.distance_mm = float(init.get("distance_mm", default_dist))
        self.all_sides = init.get("all_sides", True)
        self.width_val = float(init.get("width", 1.5))

        self._pattern_cards: dict[str, PatternSampleCard] = {}
        self._palette_buttons: dict[str, QToolButton] = {}
        self._init_ui()

    def _init_ui(self):
        tokens = get_tokens(self.theme)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Header
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)
        self.lbl_icon = QLabel()
        self.lbl_icon.setPixmap(get_fa_icon("square", self.theme, 16).pixmap(16, 16))
        header_layout.addWidget(self.lbl_icon)

        self.lbl_title = QLabel("Document Page Border")
        self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {tokens.accent};")
        header_layout.addWidget(self.lbl_title)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # 1. Border Pattern Selection
        lbl_pattern = QLabel("Border Style")
        lbl_pattern.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        layout.addWidget(lbl_pattern)

        lbl_preview_hint = QLabel("Live preview appears on the document page.")
        lbl_preview_hint.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")
        layout.addWidget(lbl_preview_hint)

        pattern_row = QHBoxLayout()
        pattern_row.setSpacing(8)
        patterns = [
            ("solid", "Full line"),
            ("dotted", "Dots"),
            ("dashed", "Dashes"),
            ("double", "Double line"),
        ]
        for pid, plabel in patterns:
            card = PatternSampleCard(pid, plabel, parent=self, theme=self.theme)
            card.set_sample_color(self.color)
            card.set_selected(pid == self.style)
            card.clicked.connect(self._on_pattern_selected)
            self._pattern_cards[pid] = card
            pattern_row.addWidget(card)
        layout.addLayout(pattern_row)

        # 2. Border Color Selection
        lbl_color = QLabel("Border Color")
        lbl_color.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        layout.addWidget(lbl_color)

        color_row = QHBoxLayout()
        color_row.setSpacing(6)

        # Color palette buttons
        palette = [
            ("#000000", "Black (Default)"),
            ("#374151", "Charcoal"),
            ("#9CA3AF", "Gray"),
            ("#1E3A8A", "Navy"),
            ("#2563EB", "Blue"),
            ("#DC2626", "Crimson"),
        ]
        self._palette_buttons = {}
        for hex_code, name in palette:
            btn_pal = QToolButton()
            btn_pal.setFixedSize(26, 26)
            btn_pal.setToolTip(name)
            btn_pal.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_pal.clicked.connect(lambda checked=False, c=hex_code: self._set_color(c))
            self._palette_buttons[hex_code.upper()] = btn_pal
            color_row.addWidget(btn_pal)

        self.btn_custom_color = QPushButton("Custom…")
        self.btn_custom_color.setFixedHeight(26)
        self.btn_custom_color.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_custom_color.clicked.connect(self._pick_custom_color)
        color_row.addWidget(self.btn_custom_color)

        color_row.addStretch()
        layout.addLayout(color_row)
        self._update_palette_swatches()

        # 3. Position & Inset Distance Selection
        lbl_pos = QLabel("Border Position & Inset")
        lbl_pos.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        layout.addWidget(lbl_pos)

        pos_row = QHBoxLayout()
        pos_row.setSpacing(6)

        lbl_measure = QLabel("Measure from:")
        lbl_measure.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")
        pos_row.addWidget(lbl_measure)

        self.combo_position = QComboBox()
        self.combo_position.addItem("Page edge", "page_edge")
        self.combo_position.addItem("Text area", "text_area")
        self.combo_position.setCurrentIndex(0 if self.position == "page_edge" else 1)
        self.combo_position.currentIndexChanged.connect(self._on_position_changed)
        pos_row.addWidget(self.combo_position, 1)

        lbl_dist = QLabel("Distance:")
        lbl_dist.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")
        pos_row.addWidget(lbl_dist)

        self.spin_distance = QSpinBox()
        self.spin_distance.setRange(1, 50)
        self.spin_distance.setValue(int(round(self.distance_mm)))
        self.spin_distance.setSuffix(" mm")
        self.spin_distance.valueChanged.connect(self._on_distance_changed)
        pos_row.addWidget(self.spin_distance)

        layout.addLayout(pos_row)

        # 4. Page-Side Selection: Single checkbox "All four sides", enabled by default
        self.chk_all_sides = QCheckBox("All four sides")
        self.chk_all_sides.setStyleSheet(f"font-size: 12px; color: {tokens.text_primary};")
        self.chk_all_sides.setChecked(self.all_sides)
        self.chk_all_sides.toggled.connect(self._on_sides_toggled)
        layout.addWidget(self.chk_all_sides)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"background-color: {tokens.border_subtle}; margin-top: 4px; margin-bottom: 4px;")
        layout.addWidget(sep)

        # 4. Action Buttons: Reset, Cancel, Apply
        btn_box = QHBoxLayout()
        btn_box.setSpacing(8)

        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setToolTip("Remove page border and restore unbordered document")
        self.btn_reset.clicked.connect(self._on_reset)
        btn_box.addWidget(self.btn_reset)

        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("primaryButton")
        self.btn_apply.setToolTip("Apply border to document")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_box.addWidget(self.btn_apply)

        layout.addLayout(btn_box)

    def _update_palette_swatches(self):
        tokens = get_tokens(self.theme)
        current_upper = (self.color or "").upper()
        for hex_code, btn in getattr(self, "_palette_buttons", {}).items():
            is_active = (hex_code == current_upper)
            border_css = f"2px solid {tokens.accent}" if is_active else f"1px solid {tokens.border_medium}"
            btn.setStyleSheet(f"""
                QToolButton {{
                    background-color: {hex_code};
                    border: {border_css};
                    border-radius: 4px;
                }}
                QToolButton:hover {{
                    border: 2px solid {tokens.accent};
                }}
            """)

    def _on_pattern_selected(self, style_id: str):
        self.style = style_id
        for pid, card in self._pattern_cards.items():
            card.set_selected(pid == style_id)
        self._emit_preview()

    def _set_color(self, hex_code: str):
        self.color = _safe_border_color(hex_code)
        self._update_palette_swatches()
        for card in self._pattern_cards.values():
            card.set_sample_color(self.color)
        self._emit_preview()

    def _pick_custom_color(self):
        col = QColorDialog.getColor(QColor(self.color), self, "Select Border Color")
        if col.isValid():
            self._set_color(col.name())

    def _on_position_changed(self, index: int):
        new_pos = self.combo_position.currentData()
        if new_pos != self.position:
            self.position = new_pos
            if self.position == "text_area" and self.spin_distance.value() == 10:
                self.spin_distance.setValue(2)
            elif self.position == "page_edge" and self.spin_distance.value() == 2:
                self.spin_distance.setValue(10)
            self.distance_mm = float(self.spin_distance.value())
            self._emit_preview()

    def _on_distance_changed(self, val: int):
        self.distance_mm = float(val)
        self._emit_preview()

    def _on_sides_toggled(self, checked: bool):
        self.all_sides = checked
        self._emit_preview()

    def _emit_preview(self):
        cfg = self.get_border_config()
        self.preview_changed.emit(cfg)

    def _on_apply(self):
        self.applied = True
        self.accept()

    def _on_reset(self):
        self.applied = True
        self.reset_requested.emit()
        self.accept()

    def reject(self):
        if not self.applied:
            # Revert document to initial state before opening dialog
            self.preview_changed.emit(self.initial_border)
        super().reject()

    def get_border_config(self) -> dict | None:
        if not self.chk_all_sides.isChecked():
            return None
        return {
            "enabled": True,
            "style": self.style,
            "color": self.color,
            "position": self.position,
            "distance_mm": self.distance_mm,
            "all_sides": True,
            "width": self.width_val
        }

    def apply_theme(self, theme: str):
        self.theme = theme
        tokens = get_tokens(theme)
        if hasattr(self, "lbl_title"):
            self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {tokens.accent};")
        if hasattr(self, "lbl_icon"):
            self.lbl_icon.setPixmap(get_fa_icon("square", self.theme, 16).pixmap(16, 16))
        for card in self._pattern_cards.values():
            card.set_theme(theme)
        self._update_palette_swatches()

    _update_current_color_swatch = _update_palette_swatches
