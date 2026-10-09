from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QSpinBox,
    QPushButton, QFrame, QCheckBox, QColorDialog, QToolButton,
    QComboBox, QGridLayout, QWidget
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


class PatternSampleCard(QFrame):
    """Selectable visual sample card showing the actual rendered border pattern line and label."""
    clicked = pyqtSignal(str)

    def __init__(self, style_id: str, label_text: str, parent=None, theme="dark"):
        super().__init__(parent)
        self.style_id = style_id
        self.label_text = label_text
        self.is_selected = False
        self.sample_color = "#000000"
        self.sample_width = 1.5
        self.theme = theme
        self.setFixedSize(142, 38)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(f"Border pattern {label_text}")

    def set_selected(self, selected: bool):
        self.is_selected = selected
        self.update()

    def set_sample_color(self, color_hex: str):
        self.sample_color = color_hex
        self.update()

    def set_sample_width(self, width: float):
        self.sample_width = width
        self.update()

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

        # Background and border
        if self.is_selected:
            painter.setPen(QPen(QColor(tokens.accent), 2))
            painter.setBrush(QColor(tokens.bg_surface_hover))
        elif self.hasFocus():
            painter.setPen(QPen(QColor(tokens.border_focus), 2))
            painter.setBrush(QColor(tokens.bg_surface))
        else:
            painter.setPen(QPen(QColor(tokens.border_medium), 1))
            painter.setBrush(QColor(tokens.bg_surface))

        painter.drawRoundedRect(rect, 4, 4)

        # Label on the left
        painter.setPen(QColor(tokens.text_primary if self.is_selected else tokens.text_secondary))
        font = QFont("Segoe UI", 9)
        if self.is_selected:
            font.setBold(True)
        painter.setFont(font)
        label_rect = QRectF(10, 0, 54, h)
        painter.drawText(label_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.label_text)

        # Line pattern sample on the right
        line_x1 = 68
        line_x2 = w - 10
        line_y = int(h / 2)
        line_color = QColor(self.sample_color)

        if self.style_id == "none":
            painter.setPen(QPen(QColor(tokens.text_muted), 1, Qt.PenStyle.DashLine))
            painter.drawLine(line_x1, line_y, line_x2, line_y)
        elif self.style_id == "solid":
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

        painter.end()


class MiniatureA4PreviewWidget(QFrame):
    """Miniature portrait A4 page preview widget displaying live border and document context."""

    def __init__(self, parent=None, theme="dark"):
        super().__init__(parent)
        self.theme = theme
        self.border_config = None
        self.setFixedSize(220, 310)
        self.setStyleSheet("background: transparent; border: none;")

    def set_border_config(self, config: dict | None):
        self.border_config = config
        self.update()

    def set_theme(self, theme: str):
        self.theme = theme
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tokens = get_tokens(self.theme)

        w = self.width()
        # A4 ratio: 210 x 297 = 1 : 1.414.
        sheet_w = 170.0
        sheet_h = 240.0
        sheet_x = (w - sheet_w) / 2.0
        sheet_y = 16.0
        sheet_rect = QRectF(sheet_x, sheet_y, sheet_w, sheet_h)

        # 1. Subtle drop shadow behind sheet
        shadow_rect = sheet_rect.adjusted(2, 3, 2, 3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 45))
        painter.drawRect(shadow_rect)

        # 2. Pure white paper sheet
        painter.setBrush(QColor("#FFFFFF"))
        painter.setPen(QPen(QColor("#CBD5E1"), 1))
        painter.drawRect(sheet_rect)

        # 3. Skeleton dummy document lines (gives realistic document context)
        painter.setPen(Qt.PenStyle.NoPen)
        # Title skeleton bar
        painter.setBrush(QColor(203, 213, 225))
        painter.drawRoundedRect(QRectF(sheet_rect.left() + 20, sheet_rect.top() + 24, 75, 7), 2, 2)

        # Paragraph 1 skeleton lines
        skeleton_color = QColor(226, 232, 240)
        painter.setBrush(skeleton_color)
        for row_y in [38, 48, 58, 68]:
            line_w = sheet_rect.width() - 40 if row_y != 68 else sheet_rect.width() - 75
            painter.drawRoundedRect(QRectF(sheet_rect.left() + 20, sheet_rect.top() + row_y, line_w, 4), 1.5, 1.5)

        # Paragraph 2 skeleton lines
        for row_y in [82, 92, 102, 112, 122]:
            line_w = sheet_rect.width() - 40 if row_y != 122 else sheet_rect.width() - 60
            painter.drawRoundedRect(QRectF(sheet_rect.left() + 20, sheet_rect.top() + row_y, line_w, 4), 1.5, 1.5)

        # Paragraph 3 skeleton lines
        for row_y in [136, 146, 156, 166]:
            line_w = sheet_rect.width() - 40 if row_y != 166 else sheet_rect.width() - 85
            painter.drawRoundedRect(QRectF(sheet_rect.left() + 20, sheet_rect.top() + row_y, line_w, 4), 1.5, 1.5)

        # 4. Render active border on miniature paper
        cfg = self.border_config
        if cfg and cfg.get("enabled", True):
            style = cfg.get("style", "solid").lower().replace("-", "_")
            if style != "none":
                sides = cfg.get("sides")
                if not isinstance(sides, dict):
                    all_s = bool(cfg.get("all_sides", True))
                    sides = {"top": all_s, "bottom": all_s, "left": all_s, "right": all_s}

                if any(sides.values()):
                    color = QColor(cfg.get("color", "#000000"))
                    width_val = float(cfg.get("width", 1.5))
                    draw_w = max(1.0, min(5.0, width_val * 0.9))

                    pos_mode = cfg.get("position", "page_edge")
                    dist_mm = float(cfg.get("distance_mm", 10.0 if pos_mode == "page_edge" else 2.0))
                    scale_mm = sheet_w / 210.0
                    if pos_mode == "text_area":
                        margin_px = 25.0 * scale_mm
                        dist_px = dist_mm * scale_mm
                        inset_x = max(6.0, margin_px - dist_px)
                        inset_y = max(6.0, margin_px - dist_px)
                    else:
                        inset_x = max(4.0, dist_mm * scale_mm)
                        inset_y = max(4.0, dist_mm * scale_mm)

                    b_rect = sheet_rect.adjusted(inset_x, inset_y, -inset_x, -inset_y)

                    painter.save()
                    pen_style = Qt.PenStyle.SolidLine
                    if style == "dotted":
                        pen_style = Qt.PenStyle.DotLine
                    elif style == "dashed":
                        pen_style = Qt.PenStyle.DashLine
                    elif style in ("dash_dot", "dash-dot"):
                        pen_style = Qt.PenStyle.DashDotLine

                    all_sides = all(sides.values())

                    if style == "double":
                        pen = QPen(color, 1.0, Qt.PenStyle.SolidLine)
                        painter.setPen(pen)
                        gap = 2.5
                        if all_sides:
                            painter.drawRect(b_rect)
                            inner = b_rect.adjusted(gap, gap, -gap, -gap)
                            if inner.width() > 0 and inner.height() > 0:
                                painter.drawRect(inner)
                        else:
                            if sides.get("top"):
                                painter.drawLine(QLineF(b_rect.left(), b_rect.top(), b_rect.right(), b_rect.top()))
                                painter.drawLine(QLineF(b_rect.left(), b_rect.top() + gap, b_rect.right(), b_rect.top() + gap))
                            if sides.get("bottom"):
                                painter.drawLine(QLineF(b_rect.left(), b_rect.bottom(), b_rect.right(), b_rect.bottom()))
                                painter.drawLine(QLineF(b_rect.left(), b_rect.bottom() - gap, b_rect.right(), b_rect.bottom() - gap))
                            if sides.get("left"):
                                painter.drawLine(QLineF(b_rect.left(), b_rect.top(), b_rect.left(), b_rect.bottom()))
                                painter.drawLine(QLineF(b_rect.left() + gap, b_rect.top(), b_rect.left() + gap, b_rect.bottom()))
                            if sides.get("right"):
                                painter.drawLine(QLineF(b_rect.right(), b_rect.top(), b_rect.right(), b_rect.bottom()))
                                painter.drawLine(QLineF(b_rect.right() - gap, b_rect.top(), b_rect.right() - gap, b_rect.bottom()))
                    else:
                        pen = QPen(color, draw_w, pen_style)
                        painter.setPen(pen)
                        if all_sides:
                            painter.drawRect(b_rect)
                        else:
                            if sides.get("top"):
                                painter.drawLine(QLineF(b_rect.left(), b_rect.top(), b_rect.right(), b_rect.top()))
                            if sides.get("bottom"):
                                painter.drawLine(QLineF(b_rect.left(), b_rect.bottom(), b_rect.right(), b_rect.bottom()))
                            if sides.get("left"):
                                painter.drawLine(QLineF(b_rect.left(), b_rect.top(), b_rect.left(), b_rect.bottom()))
                            if sides.get("right"):
                                painter.drawLine(QLineF(b_rect.right(), b_rect.top(), b_rect.right(), b_rect.bottom()))

                    painter.restore()

        # 5. Bottom caption
        painter.setPen(QColor(tokens.text_muted))
        font = QFont("Segoe UI", 8)
        painter.setFont(font)
        caption_rect = QRectF(0, sheet_y + sheet_h + 8, w, 20)
        painter.drawText(caption_rect, Qt.AlignmentFlag.AlignCenter, "Portrait A4 (210 × 297 mm)")

        painter.end()


class PageBorderDialog(QDialog):
    """Professional two-column document page border setup panel with live A4 preview."""

    preview_changed = pyqtSignal(object)  # Emitted with border dict or None
    reset_requested = pyqtSignal()

    def __init__(self, initial_border: dict | None = None, parent=None, theme=None):
        super().__init__(parent)
        self.setWindowTitle("Page Borders")
        self.setFixedSize(670, 560)
        self.theme = theme or config.get("theme", "dark")
        self.initial_border = initial_border.copy() if initial_border else None
        self.applied = False

        init = initial_border or {}
        raw_style = init.get("style", "solid")
        self.style = raw_style.lower().replace("-", "_") if isinstance(raw_style, str) else "solid"
        self.color = _safe_border_color(init.get("color"))
        self.position = init.get("position", "page_edge")
        if self.position not in ("page_edge", "text_area"):
            self.position = "page_edge"
        default_dist = 10.0 if self.position == "page_edge" else 2.0
        self.distance_mm = float(init.get("distance_mm", default_dist))
        self.width_val = float(init.get("width", 1.5))
        self.apply_to = init.get("apply_to", "whole_document")
        if self.apply_to not in ("whole_document", "first_page"):
            self.apply_to = "whole_document"

        # Sides initialization
        init_sides = init.get("sides")
        if isinstance(init_sides, dict):
            self.sides = {
                "top": bool(init_sides.get("top", True)),
                "bottom": bool(init_sides.get("bottom", True)),
                "left": bool(init_sides.get("left", True)),
                "right": bool(init_sides.get("right", True)),
            }
        else:
            all_s = bool(init.get("all_sides", True))
            self.sides = {"top": all_s, "bottom": all_s, "left": all_s, "right": all_s}

        self.all_sides = all(self.sides.values())

        self._pattern_cards: dict[str, PatternSampleCard] = {}
        self._palette_buttons: dict[str, QToolButton] = {}
        self._init_ui()
        self._update_all_states()

    def _init_ui(self):
        tokens = get_tokens(self.theme)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(12)

        # 1. Header with Title, Subtitle, and Close button
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(get_fa_icon("square", self.theme, 18).pixmap(18, 18))
        header_layout.addWidget(icon_lbl)

        title_vbox = QVBoxLayout()
        title_vbox.setSpacing(2)
        self.lbl_title = QLabel("Page Borders")
        self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {tokens.text_primary};")
        title_vbox.addWidget(self.lbl_title)

        self.lbl_subtitle = QLabel("Customize the border around your document page.")
        self.lbl_subtitle.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")
        title_vbox.addWidget(self.lbl_subtitle)
        header_layout.addLayout(title_vbox)

        header_layout.addStretch()

        self.btn_close = QToolButton(self)
        self.btn_close.setText("✕")
        self.btn_close.setFixedSize(24, 24)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setStyleSheet(f"""
            QToolButton {{
                background: transparent;
                color: {tokens.text_muted};
                border: none;
                border-radius: 3px;
                font-size: 12px;
            }}
            QToolButton:hover {{
                background: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
            }}
        """)
        self.btn_close.clicked.connect(self.reject)
        header_layout.addWidget(self.btn_close)
        main_layout.addLayout(header_layout)

        # Subtle divider
        sep_header = QFrame()
        sep_header.setFrameShape(QFrame.Shape.HLine)
        sep_header.setStyleSheet(f"background-color: {tokens.border_subtle}; margin: 0;")
        main_layout.addWidget(sep_header)

        # 2. Two-Column Body Layout
        body_layout = QHBoxLayout()
        body_layout.setSpacing(20)

        # === LEFT COLUMN: Border Controls (~360px) ===
        left_column = QVBoxLayout()
        left_column.setSpacing(10)

        # Section A: Border Style
        lbl_style = QLabel("Border Style")
        lbl_style.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        left_column.addWidget(lbl_style)

        style_grid = QGridLayout()
        style_grid.setHorizontalSpacing(8)
        style_grid.setVerticalSpacing(6)
        patterns = [
            ("none", "None", 0, 0),
            ("solid", "Solid", 0, 1),
            ("dotted", "Dotted", 1, 0),
            ("dashed", "Dashed", 1, 1),
            ("double", "Double", 2, 0),
            ("dash_dot", "Dash-dot", 2, 1),
        ]
        self._pattern_cards = {}
        for pid, plabel, r, c in patterns:
            card = PatternSampleCard(pid, plabel, parent=self, theme=self.theme)
            card.set_sample_color(self.color)
            card.set_sample_width(self.width_val)
            card.set_selected(pid == self.style)
            card.clicked.connect(self._on_pattern_selected)
            self._pattern_cards[pid] = card
            style_grid.addWidget(card, r, c)
        left_column.addLayout(style_grid)

        # Section B: Border Color
        lbl_color = QLabel("Border Color")
        lbl_color.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        left_column.addWidget(lbl_color)

        color_row = QHBoxLayout()
        color_row.setSpacing(6)
        palette = [
            ("#000000", "Black"),
            ("#6B7280", "Gray"),
            ("#FFFFFF", "White"),
            ("#1E3A8A", "Dark blue"),
            ("#2563EB", "Brand blue"),
            ("#DC2626", "Red"),
        ]
        self._palette_buttons = {}
        for hex_code, name in palette:
            btn_pal = QToolButton()
            btn_pal.setFixedSize(26, 26)
            btn_pal.setToolTip(name)
            btn_pal.setAccessibleName(name)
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
        left_column.addLayout(color_row)

        # Section C: Line Width & Apply To
        width_scope_row = QHBoxLayout()
        width_scope_row.setSpacing(12)

        # Width
        vbox_width = QVBoxLayout()
        vbox_width.setSpacing(4)
        lbl_width = QLabel("Line Width")
        lbl_width.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        vbox_width.addWidget(lbl_width)

        self.combo_width = QComboBox()
        self.combo_width.setFixedHeight(28)
        widths = [
            ("0.5 pt", 0.5),
            ("1 pt", 1.0),
            ("1.5 pt", 1.5),
            ("2.25 pt", 2.25),
            ("3 pt", 3.0),
            ("4.5 pt", 4.5),
            ("6 pt", 6.0),
        ]
        width_idx = 2
        for i, (w_label, w_val) in enumerate(widths):
            self.combo_width.addItem(w_label, w_val)
            if abs(w_val - self.width_val) < 0.05:
                width_idx = i
        self.combo_width.setCurrentIndex(width_idx)
        self.combo_width.currentIndexChanged.connect(self._on_width_changed)
        vbox_width.addWidget(self.combo_width)
        width_scope_row.addLayout(vbox_width, 1)

        # Apply To
        vbox_scope = QVBoxLayout()
        vbox_scope.setSpacing(4)
        lbl_apply_to = QLabel("Apply To")
        lbl_apply_to.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        vbox_scope.addWidget(lbl_apply_to)

        self.combo_apply_to = QComboBox()
        self.combo_apply_to.setFixedHeight(28)
        self.combo_apply_to.addItem("Whole document", "whole_document")
        self.combo_apply_to.addItem("First page only", "first_page")
        self.combo_apply_to.setCurrentIndex(1 if self.apply_to == "first_page" else 0)
        self.combo_apply_to.currentIndexChanged.connect(self._on_apply_to_changed)
        vbox_scope.addWidget(self.combo_apply_to)
        width_scope_row.addLayout(vbox_scope, 1)

        left_column.addLayout(width_scope_row)

        # Section D: Border Sides
        lbl_sides = QLabel("Border Sides")
        lbl_sides.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        left_column.addWidget(lbl_sides)

        sides_row = QHBoxLayout()
        sides_row.setSpacing(12)

        self.chk_all_sides = QCheckBox("All four sides")
        self.chk_all_sides.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {tokens.text_primary};")
        self.chk_all_sides.setChecked(self.all_sides)
        self.chk_all_sides.toggled.connect(self._on_all_sides_toggled)
        left_column.addWidget(self.chk_all_sides)

        self.chk_top = QCheckBox("Top")
        self.chk_top.setChecked(self.sides.get("top", True))
        self.chk_top.toggled.connect(lambda v: self._on_single_side_toggled("top", v))
        sides_row.addWidget(self.chk_top)

        self.chk_bottom = QCheckBox("Bottom")
        self.chk_bottom.setChecked(self.sides.get("bottom", True))
        self.chk_bottom.toggled.connect(lambda v: self._on_single_side_toggled("bottom", v))
        sides_row.addWidget(self.chk_bottom)

        self.chk_left = QCheckBox("Left")
        self.chk_left.setChecked(self.sides.get("left", True))
        self.chk_left.toggled.connect(lambda v: self._on_single_side_toggled("left", v))
        sides_row.addWidget(self.chk_left)

        self.chk_right = QCheckBox("Right")
        self.chk_right.setChecked(self.sides.get("right", True))
        self.chk_right.toggled.connect(lambda v: self._on_single_side_toggled("right", v))
        sides_row.addWidget(self.chk_right)

        sides_row.addStretch()
        left_column.addLayout(sides_row)

        # Section E: Position & Inset Distance (Compact)
        pos_row = QHBoxLayout()
        pos_row.setSpacing(6)
        lbl_measure = QLabel("Measure:")
        lbl_measure.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")
        pos_row.addWidget(lbl_measure)

        self.combo_position = QComboBox()
        self.combo_position.setFixedHeight(26)
        self.combo_position.addItem("Page edge", "page_edge")
        self.combo_position.addItem("Text area", "text_area")
        self.combo_position.setCurrentIndex(0 if self.position == "page_edge" else 1)
        self.combo_position.currentIndexChanged.connect(self._on_position_changed)
        pos_row.addWidget(self.combo_position, 1)

        lbl_dist = QLabel("Distance:")
        lbl_dist.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")
        pos_row.addWidget(lbl_dist)

        self.spin_distance = QSpinBox()
        self.spin_distance.setFixedHeight(26)
        self.spin_distance.setRange(1, 50)
        self.spin_distance.setValue(int(round(self.distance_mm)))
        self.spin_distance.setSuffix(" mm")
        self.spin_distance.valueChanged.connect(self._on_distance_changed)
        pos_row.addWidget(self.spin_distance)

        left_column.addLayout(pos_row)
        left_column.addStretch()
        body_layout.addLayout(left_column, 1)

        # === RIGHT COLUMN: Live A4 Preview (~250px) ===
        right_column = QVBoxLayout()
        right_column.setSpacing(8)

        lbl_preview_title = QLabel("Live A4 Preview")
        lbl_preview_title.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_primary};")
        right_column.addWidget(lbl_preview_title)

        self.preview_container = QFrame()
        self.preview_container.setObjectName("previewContainer")
        self.preview_container.setStyleSheet(f"""
            QFrame#previewContainer {{
                background-color: {tokens.bg_window};
                border: 1px solid {tokens.border_subtle};
                border-radius: 6px;
            }}
        """)
        container_layout = QVBoxLayout(self.preview_container)
        container_layout.setContentsMargins(10, 10, 10, 10)
        container_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.miniature_preview = MiniatureA4PreviewWidget(parent=self, theme=self.theme)
        container_layout.addWidget(self.miniature_preview)
        right_column.addWidget(self.preview_container, 1)

        body_layout.addLayout(right_column)
        main_layout.addLayout(body_layout, 1)

        # 3. Footer Separator and Actions
        sep_footer = QFrame()
        sep_footer.setFrameShape(QFrame.Shape.HLine)
        sep_footer.setStyleSheet(f"background-color: {tokens.border_subtle}; margin: 0;")
        main_layout.addWidget(sep_footer)

        footer_layout = QHBoxLayout()
        footer_layout.setSpacing(8)

        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setFixedHeight(30)
        self.btn_reset.setToolTip("Restore default solid border settings")
        self.btn_reset.clicked.connect(self._on_reset)
        footer_layout.addWidget(self.btn_reset)

        footer_layout.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setFixedHeight(30)
        self.btn_cancel.clicked.connect(self.reject)
        footer_layout.addWidget(self.btn_cancel)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setFixedHeight(30)
        self.btn_apply.setObjectName("primaryButton")
        self.btn_apply.setToolTip("Apply border to document")
        self.btn_apply.clicked.connect(self._on_apply)
        footer_layout.addWidget(self.btn_apply)

        main_layout.addLayout(footer_layout)

    def _update_all_states(self):
        self._update_palette_swatches()
        for pid, card in self._pattern_cards.items():
            card.set_selected(pid == self.style)
            card.set_sample_color(self.color)
            card.set_sample_width(self.width_val)
        self.miniature_preview.set_border_config(self.get_border_config())

    def _update_palette_swatches(self):
        tokens = get_tokens(self.theme)
        current_upper = (self.color or "").upper()
        for hex_code, btn in self._palette_buttons.items():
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

    def _on_width_changed(self, index: int):
        val = self.combo_width.currentData()
        if val is not None:
            self.width_val = float(val)
            for card in self._pattern_cards.values():
                card.set_sample_width(self.width_val)
            self._emit_preview()

    def _on_apply_to_changed(self, index: int):
        self.apply_to = self.combo_apply_to.currentData() or "whole_document"
        self._emit_preview()

    def _on_all_sides_toggled(self, checked: bool):
        self.all_sides = checked
        self.chk_top.blockSignals(True)
        self.chk_bottom.blockSignals(True)
        self.chk_left.blockSignals(True)
        self.chk_right.blockSignals(True)

        self.chk_top.setChecked(checked)
        self.chk_bottom.setChecked(checked)
        self.chk_left.setChecked(checked)
        self.chk_right.setChecked(checked)

        self.sides = {"top": checked, "bottom": checked, "left": checked, "right": checked}

        self.chk_top.blockSignals(False)
        self.chk_bottom.blockSignals(False)
        self.chk_left.blockSignals(False)
        self.chk_right.blockSignals(False)

        self._emit_preview()

    def _on_single_side_toggled(self, side: str, checked: bool):
        self.sides[side] = checked
        all_checked = all(self.sides.values())
        self.all_sides = all_checked

        self.chk_all_sides.blockSignals(True)
        self.chk_all_sides.setChecked(all_checked)
        self.chk_all_sides.blockSignals(False)

        self._emit_preview()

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

    def _emit_preview(self):
        cfg = self.get_border_config()
        self.miniature_preview.set_border_config(cfg)
        self.preview_changed.emit(cfg)

    def _on_apply(self):
        self.applied = True
        self.accept()

    def _on_reset(self):
        # Restores sensible defaults in the dialog and updates preview
        self.style = "solid"
        self.color = "#000000"
        self.width_val = 1.5
        self.apply_to = "whole_document"
        self.position = "page_edge"
        self.distance_mm = 10.0
        self.sides = {"top": True, "bottom": True, "left": True, "right": True}
        self.all_sides = True

        # Sync UI controls
        self.combo_width.blockSignals(True)
        self.combo_width.setCurrentIndex(2)  # 1.5 pt
        self.combo_width.blockSignals(False)

        self.combo_apply_to.blockSignals(True)
        self.combo_apply_to.setCurrentIndex(0)
        self.combo_apply_to.blockSignals(False)

        self.combo_position.blockSignals(True)
        self.combo_position.setCurrentIndex(0)
        self.combo_position.blockSignals(False)

        self.spin_distance.blockSignals(True)
        self.spin_distance.setValue(10)
        self.spin_distance.blockSignals(False)

        self.chk_all_sides.blockSignals(True)
        self.chk_all_sides.setChecked(True)
        self.chk_all_sides.blockSignals(False)

        for chk in (self.chk_top, self.chk_bottom, self.chk_left, self.chk_right):
            chk.blockSignals(True)
            chk.setChecked(True)
            chk.blockSignals(False)

        self._update_all_states()
        self._emit_preview()

    def reject(self):
        if not self.applied:
            # Revert document to initial state before opening dialog
            self.preview_changed.emit(self.initial_border)
        super().reject()

    def get_border_config(self) -> dict | None:
        if self.style == "none":
            return None
        sides = {
            "top": self.chk_top.isChecked(),
            "bottom": self.chk_bottom.isChecked(),
            "left": self.chk_left.isChecked(),
            "right": self.chk_right.isChecked(),
        }
        if not any(sides.values()):
            return None
        all_sides = all(sides.values())
        return {
            "enabled": True,
            "style": self.style,
            "color": self.color,
            "position": self.position,
            "distance_mm": self.distance_mm,
            "all_sides": all_sides,
            "sides": sides,
            "width": self.width_val,
            "apply_to": self.apply_to,
        }

    def apply_theme(self, theme: str):
        self.theme = theme
        tokens = get_tokens(theme)
        if hasattr(self, "lbl_title"):
            self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {tokens.text_primary};")
        if hasattr(self, "lbl_subtitle"):
            self.lbl_subtitle.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")
        if hasattr(self, "preview_container"):
            self.preview_container.setStyleSheet(f"""
                QFrame#previewContainer {{
                    background-color: {tokens.bg_window};
                    border: 1px solid {tokens.border_subtle};
                    border-radius: 6px;
                }}
            """)
        for card in self._pattern_cards.values():
            card.set_theme(theme)
        self.miniature_preview.set_theme(theme)
        self._update_palette_swatches()

    _update_current_color_swatch = _update_palette_swatches
