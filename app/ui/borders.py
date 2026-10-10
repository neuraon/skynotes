from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QSpinBox,
    QPushButton, QFrame, QToolButton, QGridLayout, QWidget
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF, QLineF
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


class ToggleSwitch(QWidget):
    """Modern iOS-style toggle switch for enabling/disabling document page border."""
    toggled = pyqtSignal(bool)

    def __init__(self, checked=True, parent=None):
        super().__init__(parent)
        self._checked = checked
        self.setFixedSize(38, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Page Border Toggle")

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool):
        if self._checked != checked:
            self._checked = checked
            self.update()
            self.toggled.emit(self._checked)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.setChecked(not self._checked)
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        # Track background
        track_color = QColor("#2563EB") if self._checked else QColor("#374151")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(0, 1, 38, 20, 10, 10)

        # Thumb
        thumb_x = 20 if self._checked else 2
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(thumb_x, 3, 16, 16)
        painter.end()


class PatternSampleCard(QFrame):
    """Selectable visual sample card showing the line pattern sample and label."""
    clicked = pyqtSignal(str)

    def __init__(self, style_id: str, label_text: str, parent=None, theme="dark"):
        super().__init__(parent)
        self.style_id = style_id
        self.label_text = label_text
        self.is_selected = False
        self.sample_color = "#000000"
        self.theme = theme
        self.setFixedSize(148, 48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(f"Border pattern {label_text}")

    def set_selected(self, selected: bool):
        self.is_selected = selected
        self.update()

    def set_sample_color(self, color_hex: str):
        self.sample_color = color_hex
        # Line samples remain consistently white/light gray as required

    def set_theme(self, theme: str):
        self.theme = theme
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.style_id)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.clicked.emit(self.style_id)
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        w = self.width()
        h = self.height()
        rect = QRectF(0.5, 0.5, w - 1, h - 1)

        # Background and outline
        if self.is_selected:
            painter.setPen(QPen(QColor("#2563EB"), 1.5))
            painter.setBrush(QColor(37, 99, 235, 36))  # Subtle blue tint
        elif self.hasFocus():
            painter.setPen(QPen(QColor("#38BDF8"), 1.5))
            painter.setBrush(QColor("#161B22"))
        else:
            painter.setPen(QPen(QColor("#334155"), 1))
            painter.setBrush(QColor("#161B22"))

        painter.drawRoundedRect(rect, 6, 6)

        # Line pattern sample centered on top (consistently crisp white)
        line_color = QColor("#FFFFFF")
        line_x1 = 28
        line_x2 = w - 28
        line_y = 15

        if self.style_id == "solid":
            pen = QPen(line_color, 2, Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            painter.drawLine(line_x1, line_y, line_x2, line_y)
        elif self.style_id == "dotted":
            pen = QPen(line_color, 2, Qt.PenStyle.DotLine)
            painter.setPen(pen)
            painter.drawLine(line_x1, line_y, line_x2, line_y)
        elif self.style_id == "dashed":
            pen = QPen(line_color, 2, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(line_x1, line_y, line_x2, line_y)
        elif self.style_id == "double":
            pen = QPen(line_color, 1, Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            painter.drawLine(line_x1, line_y - 2, line_x2, line_y - 2)
            painter.drawLine(line_x1, line_y + 2, line_x2, line_y + 2)
        elif self.style_id in ("dash_dot", "dash-dot"):
            pen = QPen(line_color, 2, Qt.PenStyle.DashDotLine)
            painter.setPen(pen)
            painter.drawLine(line_x1, line_y, line_x2, line_y)

        # Short label centered at bottom
        painter.setPen(QColor("#FFFFFF" if self.is_selected else "#94A3B8"))
        font = QFont("Segoe UI", 9)
        painter.setFont(font)
        label_rect = QRectF(0, 26, w, 18)
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, self.label_text)

        painter.end()


class ColorSwatchButton(QToolButton):
    """Compact color swatch with selection outline and checkmark."""

    def __init__(self, color_hex: str, name: str, parent=None):
        super().__init__(parent)
        self.color_hex = color_hex
        self.color_name = name
        self.is_selected = False
        self.setFixedSize(26, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(name)
        self.setAccessibleName(f"Border color {name}")

    def set_selected(self, selected: bool):
        if self.is_selected != selected:
            self.is_selected = selected
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = QRectF(1, 1, 24, 24)
        swatch_color = QColor(self.color_hex)
        is_white = self.color_hex.upper() == "#FFFFFF"

        # Fill color swatch
        painter.setBrush(swatch_color)
        if self.is_selected:
            painter.setPen(QPen(QColor("#2563EB"), 2))
        elif is_white:
            painter.setPen(QPen(QColor("#475569"), 1))
        else:
            painter.setPen(Qt.PenStyle.NoPen)

        painter.drawRoundedRect(rect, 4, 4)

        # Draw checkmark when selected
        if self.is_selected:
            check_pen = QPen(QColor("#000000" if is_white else "#FFFFFF"), 2)
            check_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(check_pen)
            painter.drawLine(QLineF(7, 13, 10, 16))
            painter.drawLine(QLineF(10, 16, 17, 9))

        painter.end()


class PageBorderDialog(QDialog):
    """Refined compact production-ready Page Borders dialog."""

    preview_changed = pyqtSignal(object)  # Emitted on Apply/Cancel
    reset_requested = pyqtSignal()

    def __init__(self, initial_border: dict | None = None, parent=None, theme=None):
        super().__init__(parent)
        self.setWindowTitle("Page Borders")
        self.setFixedSize(480, 320)
        self.theme = theme or config.get("theme", "dark")
        self.initial_border = initial_border.copy() if initial_border else None
        self.applied = False

        init = initial_border or {}
        raw_style = init.get("style", "solid")
        self.style = raw_style.lower().replace("-", "_") if isinstance(raw_style, str) else "solid"
        if self.style not in ("solid", "dotted", "dashed", "double", "dash_dot"):
            self.style = "solid"

        self.color = _safe_border_color(init.get("color", "#000000"))

        # Determine enabled state
        if initial_border is None:
            self.is_enabled = True
        else:
            self.is_enabled = bool(init.get("enabled", True) and init.get("style", "solid") != "none")

        self._pattern_cards: dict[str, PatternSampleCard] = {}
        self._palette_buttons: dict[str, ColorSwatchButton] = {}

        self._init_ui()
        self._sync_ui_states()

    def _init_ui(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 8px;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 14, 18, 14)
        main_layout.setSpacing(10)

        # 1. Top Header: Icon, Title, and Close Button
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)

        lbl_icon = QLabel()
        lbl_icon.setPixmap(get_fa_icon("square", self.theme, 15).pixmap(15, 15))
        header_layout.addWidget(lbl_icon)

        self.lbl_title = QLabel("Page Borders")
        self.lbl_title.setStyleSheet("font-size: 15px; font-weight: 700; color: #FFFFFF;")
        header_layout.addWidget(self.lbl_title)

        header_layout.addStretch()

        self.btn_close = QToolButton(self)
        self.btn_close.setText("✕")
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setStyleSheet("""
            QToolButton {
                background: transparent;
                color: #94A3B8;
                border: none;
                font-size: 12px;
            }
            QToolButton:hover {
                color: #FFFFFF;
            }
        """)
        self.btn_close.clicked.connect(self.reject)
        header_layout.addWidget(self.btn_close)
        main_layout.addLayout(header_layout)

        # 2. Section Subheader: "Border Style" on left, "Page Border [toggle]" on right
        sub_header = QHBoxLayout()
        sub_header.setSpacing(8)

        lbl_style_title = QLabel("Border Style")
        lbl_style_title.setStyleSheet("font-size: 13px; font-weight: 600; color: #FFFFFF;")
        sub_header.addWidget(lbl_style_title)

        sub_header.addStretch()

        lbl_toggle = QLabel("Page Border")
        lbl_toggle.setStyleSheet("font-size: 12px; color: #94A3B8; font-weight: 500;")
        sub_header.addWidget(lbl_toggle)

        self.toggle_switch = ToggleSwitch(checked=self.is_enabled, parent=self)
        self.toggle_switch.toggled.connect(self._on_toggle_changed)
        sub_header.addWidget(self.toggle_switch)

        # Compatibility alias for existing tests
        self.chk_all_sides = self.toggle_switch

        main_layout.addLayout(sub_header)

        # 3. Main Body: Style Grid on Left + Vertical Color Palette on Right
        body_layout = QHBoxLayout()
        body_layout.setSpacing(12)

        # --- Left: Border Style Grid (2 columns, 3 rows) ---
        style_grid = QGridLayout()
        style_grid.setHorizontalSpacing(8)
        style_grid.setVerticalSpacing(6)
        style_grid.setContentsMargins(0, 0, 0, 0)

        # Exact layout matching visual mockup
        style_defs = [
            ("solid", "Solid", 0, 0),
            ("dotted", "Dotted", 0, 1),
            ("dashed", "Dashed", 1, 0),
            ("double", "Double", 1, 1),
            ("dash_dot", "Dash-dot", 2, 0),
        ]
        self._pattern_cards = {}
        for pid, plabel, r, c in style_defs:
            card = PatternSampleCard(pid, plabel, parent=self, theme=self.theme)
            card.set_selected(pid == self.style)
            card.clicked.connect(self._on_pattern_selected)
            self._pattern_cards[pid] = card
            style_grid.addWidget(card, r, c)

        body_layout.addLayout(style_grid, 1)

        # --- Right: Vertical Color Palette Container ---
        color_container = QFrame()
        color_container.setFixedWidth(56)
        color_container.setStyleSheet("""
            QFrame {
                background-color: #161B22;
                border: 1px solid #334155;
                border-radius: 6px;
            }
        """)
        color_vbox = QVBoxLayout(color_container)
        color_vbox.setContentsMargins(8, 8, 8, 8)
        color_vbox.setSpacing(6)
        color_vbox.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        lbl_color_title = QLabel("Color")
        lbl_color_title.setStyleSheet("font-size: 11px; color: #94A3B8; font-weight: 500; background: transparent; border: none;")
        lbl_color_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        color_vbox.addWidget(lbl_color_title)

        # Exactly six predefined colors
        predefined_colors = [
            ("#000000", "Black"),
            ("#64748B", "Gray"),
            ("#FFFFFF", "White"),
            ("#1E3A8A", "Dark Blue"),
            ("#2563EB", "Blue"),
            ("#EF4444", "Red"),
        ]
        self._palette_buttons = {}
        for hex_code, name in predefined_colors:
            btn = ColorSwatchButton(hex_code, name, parent=color_container)
            btn.clicked.connect(lambda checked=False, c=hex_code: self._set_color(c))
            self._palette_buttons[hex_code.upper()] = btn
            color_vbox.addWidget(btn)

        color_vbox.addStretch()
        body_layout.addWidget(color_container)

        main_layout.addLayout(body_layout, 1)

        # 4. Bottom Footer: Reset on left, Cancel and Apply on right
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, 4, 0, 0)
        footer_layout.setSpacing(8)

        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setFixedSize(68, 28)
        self.btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reset.setStyleSheet("""
            QPushButton {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 14px;
                color: #FFFFFF;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.btn_reset.clicked.connect(self._on_reset)
        footer_layout.addWidget(self.btn_reset)

        footer_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setFixedSize(72, 28)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 14px;
                color: #FFFFFF;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.btn_cancel.clicked.connect(self.reject)
        footer_layout.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setFixedSize(72, 28)
        self.btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply.setObjectName("primaryButton")
        self.btn_apply.setStyleSheet("""
            QPushButton {
                background-color: #FFFFFF;
                border: none;
                border-radius: 14px;
                color: #0F172A;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: #F1F5F9;
            }
        """)
        self.btn_apply.clicked.connect(self._on_apply)
        footer_layout.addWidget(self.btn_apply)

        main_layout.addLayout(footer_layout)

    def _sync_ui_states(self):
        for pid, card in self._pattern_cards.items():
            card.set_selected(pid == self.style)

        current_upper = (self.color or "").upper()
        # Fallback closest match if exact hex code differs
        matched = False
        for hex_code, btn in self._palette_buttons.items():
            is_active = (hex_code == current_upper)
            if is_active:
                matched = True
            btn.set_selected(is_active)
        if not matched and self._palette_buttons:
            # Match blue/red/gray if passed similar color
            for hex_code, btn in self._palette_buttons.items():
                if hex_code.startswith(current_upper[:4]):
                    btn.set_selected(True)
                    break

    def _on_pattern_selected(self, style_id: str):
        # Update pending style in dialog state without modifying document
        self.style = style_id
        for pid, card in self._pattern_cards.items():
            card.set_selected(pid == style_id)

    def _set_color(self, hex_code: str):
        # Update pending color in dialog state without modifying document or UI theme
        self.color = _safe_border_color(hex_code)
        current_upper = self.color.upper()
        for hex_c, btn in self._palette_buttons.items():
            btn.set_selected(hex_c == current_upper)

    def _on_toggle_changed(self, checked: bool):
        self.is_enabled = checked

    def _on_reset(self):
        # Restore intended defaults: Solid, Black, ON
        self.style = "solid"
        self.color = "#000000"
        self.is_enabled = True
        self.toggle_switch.setChecked(True)
        self._sync_ui_states()

    def _on_apply(self):
        self.applied = True
        self.accept()

    def reject(self):
        super().reject()

    def get_border_config(self) -> dict | None:
        """Returns the pending border configuration if ON, or None if OFF."""
        if not self.is_enabled:
            return None
        return {
            "enabled": True,
            "style": self.style,
            "color": self.color,
            "all_sides": True,
            "sides": {"top": True, "bottom": True, "left": True, "right": True},
            "width": 1.5,
            "position": "page_edge",
            "distance_mm": 10.0,
            "apply_to": "whole_document",
        }

    def apply_theme(self, theme: str):
        self.theme = theme
        for card in self._pattern_cards.values():
            card.set_theme(theme)
