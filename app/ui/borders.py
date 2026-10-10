from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QSpinBox,
    QPushButton, QFrame, QToolButton, QGridLayout, QWidget
)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF, QLineF
from PyQt6.QtGui import QPainter, QColor, QPen, QFont

from app.config import config
from app.ui.style import get_tokens, UI
from app.ui.icons import get_fa_icon


# Unified Design System Tokens for Page Borders
SPACE_XS = 4   # Tight spacing
SPACE_SM = 8   # Standard control spacing
SPACE_MD = 12  # Section spacing
SPACE_LG = 16  # Major section spacing
SPACE_XL = 20  # Dialog padding

STYLE_BTN_WIDTH = 92
STYLE_BTN_HEIGHT = 46
SWATCH_SIZE = 24
FOOTER_BTN_HEIGHT = 32
TOGGLE_WIDTH = 38
TOGGLE_HEIGHT = 22
CORNER_RADIUS = UI.RADIUS_MD  # 6 px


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
        layout.setContentsMargins(SPACE_XL, SPACE_XL, SPACE_XL, SPACE_XL)
        layout.setSpacing(SPACE_MD)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(SPACE_SM)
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
    """Standardized modern toggle switch for enabling/disabling document page border."""
    toggled = pyqtSignal(bool)

    def __init__(self, checked=True, parent=None, theme="dark"):
        super().__init__(parent)
        self._checked = checked
        self.theme = theme
        self.setFixedSize(TOGGLE_WIDTH, TOGGLE_HEIGHT)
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
        tokens = get_tokens(self.theme)

        # Track background
        track_color = QColor(tokens.accent) if self._checked else QColor("#374151")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track_color)
        painter.drawRoundedRect(0, 1, TOGGLE_WIDTH, TOGGLE_HEIGHT - 2, 10, 10)

        # Thumb
        thumb_x = TOGGLE_WIDTH - 18 if self._checked else 2
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(thumb_x, 3, 16, 16)
        painter.end()


class PatternSampleCard(QFrame):
    """Uniform selectable card for border styles in a 3-column grid."""
    clicked = pyqtSignal(str)

    def __init__(self, style_id: str, label_text: str, parent=None, theme="dark"):
        super().__init__(parent)
        self.style_id = style_id
        self.label_text = label_text
        self.is_selected = False
        self.sample_color = "#000000"
        self.theme = theme
        self.setFixedSize(STYLE_BTN_WIDTH, STYLE_BTN_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(f"Border pattern {label_text}")

    def set_selected(self, selected: bool):
        if self.is_selected != selected:
            self.is_selected = selected
            self.update()

    def set_sample_color(self, color_hex: str):
        self.sample_color = color_hex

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
        tokens = get_tokens(self.theme)

        w = self.width()
        h = self.height()
        rect = QRectF(0.5, 0.5, w - 1, h - 1)

        # Background and outline
        if self.is_selected:
            painter.setPen(QPen(QColor(tokens.accent), 1.5))
            painter.setBrush(QColor(37, 99, 235, 36))  # Subtle blue tint
        elif self.hasFocus():
            painter.setPen(QPen(QColor(tokens.border_focus), 1.5))
            painter.setBrush(QColor(tokens.bg_surface))
        else:
            painter.setPen(QPen(QColor(tokens.border_medium), 1))
            painter.setBrush(QColor(tokens.bg_surface))

        painter.drawRoundedRect(rect, CORNER_RADIUS, CORNER_RADIUS)

        # Line pattern sample centered on top (consistently crisp white)
        line_color = QColor("#FFFFFF")
        line_len = 50
        line_x1 = int((w - line_len) / 2)
        line_x2 = line_x1 + line_len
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
        painter.setPen(QColor(tokens.text_primary if self.is_selected else tokens.text_secondary))
        font = QFont("Segoe UI", 9)
        if self.is_selected:
            font.setBold(True)
        painter.setFont(font)
        label_rect = QRectF(0, 25, w, 18)
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, self.label_text)

        painter.end()


class ColorSwatchButton(QToolButton):
    """Standardized color swatch with inner selection outline and checkmark."""

    def __init__(self, color_hex: str, name: str, parent=None, theme="dark"):
        super().__init__(parent)
        self.color_hex = color_hex
        self.color_name = name
        self.is_selected = False
        self.theme = theme
        self.setFixedSize(SWATCH_SIZE, SWATCH_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip(name)
        self.setAccessibleName(f"Border color {name}")

    def set_selected(self, selected: bool):
        if self.is_selected != selected:
            self.is_selected = selected
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tokens = get_tokens(self.theme)

        # Inner swatch rect (fixed dimensions preventing any layout shift)
        rect = QRectF(1.5, 1.5, SWATCH_SIZE - 3, SWATCH_SIZE - 3)
        swatch_color = QColor(self.color_hex)
        is_white = self.color_hex.upper() == "#FFFFFF"

        # Fill color swatch
        painter.setBrush(swatch_color)
        if self.is_selected:
            painter.setPen(QPen(QColor(tokens.accent), 2))
        elif self.hasFocus():
            painter.setPen(QPen(QColor(tokens.border_focus), 1.5))
        elif is_white:
            painter.setPen(QPen(QColor(tokens.border_medium), 1))
        else:
            painter.setPen(Qt.PenStyle.NoPen)

        painter.drawRoundedRect(rect, 4, 4)

        # Draw checkmark when selected
        if self.is_selected:
            check_pen = QPen(QColor("#000000" if is_white else "#FFFFFF"), 2)
            check_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(check_pen)
            painter.drawLine(QLineF(6, 12, 9.5, 15.5))
            painter.drawLine(QLineF(9.5, 15.5, 16, 7.5))

        painter.end()


class PageBorderDialog(QDialog):
    """Production Page Borders dialog with standardized 3-column sizing and unified design system."""

    preview_changed = pyqtSignal(object)  # Emitted on Apply/Cancel
    reset_requested = pyqtSignal()

    def __init__(self, initial_border: dict | None = None, parent=None, theme=None):
        super().__init__(parent)
        # Keep single native window title-bar close button
        self.setWindowTitle("Page Borders")
        self.setFixedSize(400, 315)
        self.theme = theme or config.get("theme", "dark")
        self.initial_border = initial_border.copy() if initial_border else None
        self.applied = False

        init = initial_border or {}
        raw_style = init.get("style", "solid")
        self.style = raw_style.lower().replace("-", "_") if isinstance(raw_style, str) else "solid"
        if self.style not in ("solid", "dotted", "dashed", "double", "dash_dot"):
            self.style = "solid"

        self.color = _safe_border_color(init.get("color", "#000000"))

        if initial_border is None:
            self.is_enabled = True
        else:
            self.is_enabled = bool(init.get("enabled", True) and init.get("style", "solid") != "none")

        self._pattern_cards: dict[str, PatternSampleCard] = {}
        self._palette_buttons: dict[str, ColorSwatchButton] = {}

        self._init_ui()
        self._sync_ui_states()

    def _init_ui(self):
        tokens = get_tokens(self.theme)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {tokens.bg_surface};
                border: 1px solid {tokens.border_medium};
                border-radius: {CORNER_RADIUS}px;
            }}
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(SPACE_XL, SPACE_LG, SPACE_XL, SPACE_LG)
        main_layout.setSpacing(SPACE_MD)

        # 1. Header Bar: Identity on left, Page Border toggle on right (Single close button via native titlebar)
        header_layout = QHBoxLayout()
        header_layout.setSpacing(SPACE_SM)

        lbl_icon = QLabel()
        lbl_icon.setPixmap(get_fa_icon("square", self.theme, 16).pixmap(16, 16))
        header_layout.addWidget(lbl_icon)

        self.lbl_title = QLabel("Border Style")
        self.lbl_title.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {tokens.text_primary};")
        header_layout.addWidget(self.lbl_title)

        header_layout.addStretch()

        lbl_toggle = QLabel("Page Border")
        lbl_toggle.setStyleSheet(f"font-size: 12px; color: {tokens.text_secondary}; font-weight: 500;")
        header_layout.addWidget(lbl_toggle)

        self.toggle_switch = ToggleSwitch(checked=self.is_enabled, parent=self, theme=self.theme)
        self.toggle_switch.toggled.connect(self._on_toggle_changed)
        header_layout.addWidget(self.toggle_switch)

        # Compatibility alias for test suites
        self.chk_all_sides = self.toggle_switch
        main_layout.addLayout(header_layout)

        # 2. Body: Standardized 3-Column Style Grid on Left + Aligned Vertical Color Palette on Right
        body_layout = QHBoxLayout()
        body_layout.setSpacing(SPACE_LG)
        body_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # --- Left: Border Style Grid (3 columns, 2 rows, exactly 92x46 px each) ---
        style_grid = QGridLayout()
        style_grid.setHorizontalSpacing(SPACE_XS)
        style_grid.setVerticalSpacing(SPACE_XS)
        style_grid.setContentsMargins(0, 0, 0, 0)
        style_grid.setAlignment(Qt.AlignmentFlag.AlignTop)

        # 3 columns × 2 rows: final row aligns with first two columns
        style_defs = [
            ("solid", "Solid", 0, 0),
            ("dotted", "Dotted", 0, 1),
            ("dashed", "Dashed", 0, 2),
            ("double", "Double", 1, 0),
            ("dash_dot", "Dash-dot", 1, 1),
        ]
        self._pattern_cards = {}
        for pid, plabel, r, c in style_defs:
            card = PatternSampleCard(pid, plabel, parent=self, theme=self.theme)
            card.set_selected(pid == self.style)
            card.clicked.connect(self._on_pattern_selected)
            self._pattern_cards[pid] = card
            style_grid.addWidget(card, r, c)

        body_layout.addLayout(style_grid)

        # --- Right: Vertical Color Palette Container (Aligned to Style Grid) ---
        color_container = QFrame()
        color_container.setFixedWidth(46)
        color_container.setStyleSheet(f"""
            QFrame {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: {CORNER_RADIUS}px;
            }}
        """)
        color_vbox = QVBoxLayout(color_container)
        color_vbox.setContentsMargins(SPACE_XS + 2, SPACE_SM, SPACE_XS + 2, SPACE_SM)
        color_vbox.setSpacing(SPACE_SM)
        color_vbox.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        lbl_color_title = QLabel("Color")
        lbl_color_title.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary}; font-weight: 500; background: transparent; border: none;")
        lbl_color_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        color_vbox.addWidget(lbl_color_title)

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
            btn = ColorSwatchButton(hex_code, name, parent=color_container, theme=self.theme)
            btn.clicked.connect(lambda checked=False, c=hex_code: self._set_color(c))
            self._palette_buttons[hex_code.upper()] = btn
            color_vbox.addWidget(btn)

        body_layout.addWidget(color_container)
        main_layout.addLayout(body_layout)

        # 3. Footer: Reset on left, Cancel and Apply on right (Uniform 32px height)
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, SPACE_SM, 0, 0)
        footer_layout.setSpacing(SPACE_SM)

        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setObjectName("secondaryButton")
        self.btn_reset.setFixedHeight(FOOTER_BTN_HEIGHT)
        self.btn_reset.setMinimumWidth(72)
        self.btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reset.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.action_secondary_bg};
                color: {tokens.action_secondary_text};
                border: 1px solid {tokens.action_secondary_border};
                border-radius: {CORNER_RADIUS}px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 14px;
            }}
            QPushButton:hover {{
                background-color: {tokens.action_secondary_hover};
                border-color: {tokens.border_focus};
            }}
        """)
        self.btn_reset.clicked.connect(self._on_reset)
        footer_layout.addWidget(self.btn_reset)

        footer_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("secondaryButton")
        self.btn_cancel.setFixedHeight(FOOTER_BTN_HEIGHT)
        self.btn_cancel.setMinimumWidth(72)
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.action_secondary_bg};
                color: {tokens.action_secondary_text};
                border: 1px solid {tokens.action_secondary_border};
                border-radius: {CORNER_RADIUS}px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 14px;
            }}
            QPushButton:hover {{
                background-color: {tokens.action_secondary_hover};
                border-color: {tokens.border_focus};
            }}
        """)
        self.btn_cancel.clicked.connect(self.reject)
        footer_layout.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("primaryButton")
        self.btn_apply.setFixedHeight(FOOTER_BTN_HEIGHT)
        self.btn_apply.setMinimumWidth(80)
        self.btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.action_primary_bg};
                color: {tokens.action_primary_text};
                border: 1px solid {tokens.action_primary_border};
                border-radius: {CORNER_RADIUS}px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 18px;
            }}
            QPushButton:hover {{
                background-color: {tokens.action_primary_hover};
            }}
        """)
        self.btn_apply.clicked.connect(self._on_apply)
        footer_layout.addWidget(self.btn_apply)

        main_layout.addLayout(footer_layout)

    def _sync_ui_states(self):
        for pid, card in self._pattern_cards.items():
            card.set_selected(pid == self.style)

        current_upper = (self.color or "").upper()
        matched = False
        for hex_code, btn in self._palette_buttons.items():
            is_active = (hex_code == current_upper)
            if is_active:
                matched = True
            btn.set_selected(is_active)
        if not matched and self._palette_buttons:
            for hex_code, btn in self._palette_buttons.items():
                if hex_code.startswith(current_upper[:4]):
                    btn.set_selected(True)
                    break

    def _on_pattern_selected(self, style_id: str):
        self.style = style_id
        for pid, card in self._pattern_cards.items():
            card.set_selected(pid == style_id)

    def _set_color(self, hex_code: str):
        self.color = _safe_border_color(hex_code)
        current_upper = self.color.upper()
        for hex_c, btn in self._palette_buttons.items():
            btn.set_selected(hex_c == current_upper)

    def _on_toggle_changed(self, checked: bool):
        self.is_enabled = checked

    def _on_reset(self):
        self.style = "solid"
        self.color = "#000000"
        self.is_enabled = True
        self.toggle_switch.setChecked(True)
        self._sync_ui_states()
        self.reset_requested.emit()

    def _on_apply(self):
        self.applied = True
        self.preview_changed.emit(self.get_border_config())
        self.accept()

    def reject(self):
        if not self.applied:
            self.preview_changed.emit(self.initial_border)
        super().reject()

    def get_border_config(self) -> dict | None:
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
        for btn in self._palette_buttons.values():
            btn.theme = theme
            btn.update()
        if hasattr(self, "toggle_switch"):
            self.toggle_switch.theme = theme
            self.toggle_switch.update()
