"""100-Color Palette Grid & Picker Menu for Skynotes Rich Text Editor."""

from typing import Optional, List
from PyQt6.QtWidgets import (
    QWidget, QMenu, QWidgetAction, QVBoxLayout, QHBoxLayout,
    QGridLayout, QToolButton, QPushButton, QLabel, QColorDialog,
    QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QRectF
from PyQt6.QtGui import QColor, QPainter, QPixmap, QPen, QIcon
from app.ui.icons import get_fa_icon
from app.ui.style import get_tokens

# Strict mathematical geometry for perfect square color boxes
SWATCH_SIZE = 20
SWATCH_SPACING = 3
SWATCH_MARGIN = 6
FRAME_SIZE = (10 * SWATCH_SIZE) + (9 * SWATCH_SPACING) + (2 * SWATCH_MARGIN) + 2  # 241px
WIDGET_WIDTH = FRAME_SIZE + 20  # 261px


# 10 Columns × 10 Rows = 100 Curated Palette Colors
# Covers theme hues, saturated accents, dark tones, and soft pastel highlighter shades.
PALETTE_100_COLORS = [
    # Row 0: Base Theme Colors (Darks & Deep Accents)
    ["#000000", "#1e293b", "#1e3a8a", "#312e81", "#581c87", "#831843", "#991b1b", "#9a3412", "#854d0e", "#064e3b"],
    # Row 1: Deep Saturated Tones
    ["#171717", "#334155", "#1e40af", "#3730a3", "#6b21a8", "#9d174d", "#b91c1c", "#c2410c", "#a16207", "#065f46"],
    # Row 2: Standard Saturated Tones
    ["#262626", "#475569", "#1d4ed8", "#4338ca", "#7e22ce", "#be185d", "#dc2626", "#ea580c", "#ca8a04", "#047857"],
    # Row 3: Vibrant Mid-Tones
    ["#404040", "#64748b", "#2563eb", "#4f46e5", "#9333ea", "#db2777", "#ef4444", "#f97316", "#eab308", "#059669"],
    # Row 4: Bright Primary Accents
    ["#525252", "#94a3b8", "#3b82f6", "#6366f1", "#a855f7", "#ec4899", "#f87171", "#fb923c", "#facc15", "#10b981"],
    # Row 5: Medium Tints & Highlights
    ["#737373", "#cbd5e1", "#60a5fa", "#818cf8", "#c084fc", "#f472b6", "#fca5a5", "#fdba74", "#fde047", "#34d399"],
    # Row 6: Soft Pastels
    ["#a3a3a3", "#e2e8f0", "#93c5fd", "#a5b4fc", "#d8b4fe", "#f9a8d4", "#fecaca", "#fed7aa", "#fef08a", "#6ee7b7"],
    # Row 7: Light Pastels & Markers
    ["#d4d4d4", "#f1f5f9", "#bfdbfe", "#c7d2fe", "#e9d5ff", "#fbcfe8", "#fee2e2", "#ffedd5", "#fef9c3", "#a7f3d0"],
    # Row 8: Delicate Background Tints
    ["#e5e5e5", "#f8fafc", "#dbeafe", "#e0e7ff", "#f3e8ff", "#fdf2f8", "#fff1f2", "#fff7ed", "#fefce8", "#d1fae5"],
    # Row 9: Pure White & Vivid Modern Accents
    ["#ffffff", "#0284c7", "#06b6d4", "#0d9488", "#14b8a6", "#22c55e", "#84cc16", "#eab308", "#f43f5e", "#d946ef"],
]


def is_color_dark(hex_str: str) -> bool:
    """Calculates perceived color luminance to pick contrasting icons/borders."""
    try:
        c = QColor(hex_str)
        lum = c.red() * 0.299 + c.green() * 0.587 + c.blue() * 0.114
        return lum < 140
    except Exception:
        return False


def _create_swatch_icon(color: QColor, is_slash: bool = False, size: int = 14) -> QIcon:
    """Renders a sharp mini square swatch icon for automatic and transparent color buttons."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    rect = QRectF(1.0, 1.0, float(size - 2), float(size - 2))
    if is_slash or not color.isValid() or color.alpha() == 0:
        p.setPen(QPen(QColor("#94a3b8"), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect, 2.0, 2.0)
        p.setPen(QPen(QColor("#ef4444"), 1.5))
        p.drawLine(int(rect.left() + 2), int(rect.bottom() - 2), int(rect.right() - 2), int(rect.top() + 2))
    else:
        p.setPen(QPen(QColor(0, 0, 0, 40), 0.8))
        p.setBrush(color)
        p.drawRoundedRect(rect, 2.0, 2.0)
    p.end()
    return QIcon(pix)


class ColorPaletteWidget(QWidget):
    """100-Color interactive palette grid with perfect square boxes and design tokens."""

    color_selected = pyqtSignal(QColor)

    def __init__(self, mode="text", parent=None):
        super().__init__(parent)
        self.mode = mode  # "text" or "highlight"
        self.selected_color: Optional[QColor] = None
        self.swatch_buttons: List[QToolButton] = []
        self._current_theme = "dark"
        self.setFixedWidth(WIDGET_WIDTH)
        self._init_ui()
        self.set_theme("dark")

    def _init_ui(self):
        self.setObjectName("colorPaletteWidget")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 1. Automatic / Reset Button
        self.btn_auto = QPushButton()
        self.btn_auto.setFixedSize(FRAME_SIZE, 30)
        self.btn_auto.setCursor(Qt.CursorShape.PointingHandCursor)
        if self.mode == "text":
            self.btn_auto.setText("Automatic text color")
            self._default_color = QColor("#1e293b")
            self.btn_auto.setIcon(_create_swatch_icon(self._default_color, is_slash=False, size=14))
        else:
            self.btn_auto.setText("No highlight")
            self._default_color = QColor(0, 0, 0, 0)
            self.btn_auto.setIcon(_create_swatch_icon(self._default_color, is_slash=True, size=14))

        self.btn_auto.setIconSize(QSize(14, 14))
        self.btn_auto.clicked.connect(lambda: self._on_color_clicked(self._default_color))
        layout.addWidget(self.btn_auto, 0, Qt.AlignmentFlag.AlignCenter)

        # Header Label
        self.lbl_title = QLabel("Color palette")
        layout.addWidget(self.lbl_title)

        # 2. 10x10 Grid of 100 Perfect Square Color Boxes (20x20 each)
        self.grid_frame = QFrame()
        self.grid_frame.setFixedSize(FRAME_SIZE, FRAME_SIZE)
        grid_layout = QGridLayout(self.grid_frame)
        grid_layout.setContentsMargins(SWATCH_MARGIN, SWATCH_MARGIN, SWATCH_MARGIN, SWATCH_MARGIN)
        grid_layout.setSpacing(SWATCH_SPACING)

        self.swatch_buttons.clear()
        for row_idx, row in enumerate(PALETTE_100_COLORS):
            for col_idx, hex_code in enumerate(row):
                btn = QToolButton()
                btn.setFixedSize(SWATCH_SIZE, SWATCH_SIZE)
                btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.setToolTip(f"{hex_code.upper()}")
                btn.setAccessibleName(f"Color {hex_code.upper()}")
                btn.setProperty("color_hex", hex_code)
                btn.clicked.connect(lambda checked=False, c=hex_code: self._on_color_clicked(QColor(c)))
                self.swatch_buttons.append(btn)
                grid_layout.addWidget(btn, row_idx, col_idx, Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.grid_frame, 0, Qt.AlignmentFlag.AlignCenter)

        # 3. Custom Color Dialog Launcher
        self.btn_more = QPushButton("Custom color…")
        self.btn_more.setFixedSize(FRAME_SIZE, 30)
        self.btn_more.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_more.clicked.connect(self._open_custom_dialog)
        layout.addWidget(self.btn_more, 0, Qt.AlignmentFlag.AlignCenter)

    def set_theme(self, theme: str):
        """Applies dynamic theme styling using semantic design tokens."""
        self._current_theme = theme
        tokens = get_tokens(theme)

        self.setStyleSheet(f"""
            QWidget#colorPaletteWidget {{
                background-color: {tokens.bg_surface};
                border: 1px solid {tokens.border_medium};
                border-radius: 8px;
            }}
        """)

        self.btn_auto.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.bg_surface_elevated};
                color: {tokens.text_primary};
                border: 1px solid {tokens.border_subtle};
                border-radius: 5px;
                padding: 4px 8px;
                font-size: 12px;
                font-weight: 600;
                text-align: left;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border-color: {tokens.border_focus};
                color: {tokens.text_primary};
            }}
        """)

        self.lbl_title.setStyleSheet(f"""
            QLabel {{
                font-size: 11px;
                font-weight: 600;
                color: {tokens.text_muted};
                margin-top: 2px;
            }}
        """)

        self.grid_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {tokens.bg_window};
                border: 1px solid {tokens.border_subtle};
                border-radius: 6px;
            }}
        """)

        for btn in self.swatch_buttons:
            hex_code = btn.property("color_hex")
            is_dark = is_color_dark(hex_code)
            border_col = "rgba(0, 0, 0, 0.22)" if not is_dark else "rgba(255, 255, 255, 0.15)"
            btn.setStyleSheet(f"""
                QToolButton {{
                    background-color: {hex_code};
                    border: 1px solid {border_col};
                    border-radius: 2px;
                    width: {SWATCH_SIZE}px;
                    min-width: {SWATCH_SIZE}px;
                    max-width: {SWATCH_SIZE}px;
                    height: {SWATCH_SIZE}px;
                    min-height: {SWATCH_SIZE}px;
                    max-height: {SWATCH_SIZE}px;
                    padding: 0px;
                    margin: 0px;
                }}
                QToolButton:hover {{
                    border: 1.5px solid {tokens.accent};
                }}
            """)

        self.btn_more.setIcon(get_fa_icon("sliders", theme, 13))
        self.btn_more.setIconSize(QSize(13, 13))
        self.btn_more.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.bg_surface_elevated};
                color: {tokens.text_primary};
                border: 1px solid {tokens.border_subtle};
                border-radius: 5px;
                padding: 4px 8px;
                font-size: 12px;
                font-weight: 500;
                text-align: left;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border-color: {tokens.border_focus};
                color: {tokens.text_primary};
            }}
        """)

        if self.selected_color:
            self.set_selected_color(self.selected_color)

    def set_selected_color(self, color: Optional[QColor]):
        """Highlights the active color in the swatch grid with a contrasting checkmark."""
        self.selected_color = color
        selected_hex = color.name().lower() if color and color.isValid() and color.alpha() > 0 else None

        for btn in self.swatch_buttons:
            hex_code = btn.property("color_hex")
            if hex_code and selected_hex and hex_code.lower() == selected_hex:
                check_col = "#ffffff" if is_color_dark(hex_code) else "#0f172a"
                btn.setIcon(get_fa_icon("check", custom_color=check_col, size=11))
                btn.setIconSize(QSize(11, 11))
            else:
                btn.setIcon(QIcon())

    def _on_color_clicked(self, color: QColor):
        self.set_selected_color(color)
        self.color_selected.emit(color)

    def _open_custom_dialog(self):
        initial = self.selected_color if self.selected_color and self.selected_color.isValid() else QColor("#1e293b")
        col = QColorDialog.getColor(initial=initial, parent=self.window(), title="Choose Custom Color")
        if col.isValid():
            self._on_color_clicked(col)


class ColorPaletteMenu(QMenu):
    """Drop-down QMenu hosting the interactive 100-Color palette widget."""

    color_selected = pyqtSignal(QColor)

    def __init__(self, mode="text", parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.mode = mode
        self.setObjectName("colorPaletteMenu")

        self.palette_widget = ColorPaletteWidget(mode=mode, parent=self)
        self.palette_widget.color_selected.connect(self._on_color_picked)

        action = QWidgetAction(self)
        action.setDefaultWidget(self.palette_widget)
        self.addAction(action)
        self.set_theme("dark")

    def set_theme(self, theme: str):
        tokens = get_tokens(theme)
        self.setStyleSheet(f"""
            QMenu#colorPaletteMenu {{
                background-color: transparent;
                border: none;
                padding: 0px;
            }}
        """)
        self.palette_widget.set_theme(theme)

    def set_selected_color(self, color: QColor):
        self.palette_widget.set_selected_color(color)

    def _on_color_picked(self, color: QColor):
        self.close()
        self.color_selected.emit(color)
