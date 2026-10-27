from typing import Optional, Callable, List
from PyQt6.QtWidgets import (
    QWidget,
    QFrame,
    QLabel,
    QHBoxLayout,
    QVBoxLayout,
    QGraphicsDropShadowEffect,
)
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import QColor, QKeyEvent, QPainter, QPainterPath

from app.ui.icons import get_fa_icon
from app.ui.style import get_tokens


class SkynotesMenuItem(QFrame):
    """
    Standard desktop menu item conforming to Skynotes UI Design System:
    - Height: 38px
    - 16px left and right padding
    - Fixed 20px-wide icon column (16px icon, centered)
    - Exactly 12px gap between icon column and text label
    - Every menu label begins at exactly 48px from left edge
    - Left-aligned label (14px, weight 500)
    - Right-aligned keyboard shortcut (12px, muted)
    - Subtle blue-tinted hover, stronger blue active/selected state
    """

    triggered = pyqtSignal()

    def __init__(
        self,
        icon_name: Optional[str],
        icon_color: Optional[str],
        label_text: str,
        shortcut_text: str = "",
        callback: Optional[Callable] = None,
        enabled: bool = True,
        custom_text_color: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._hovered = False
        self._selected = False
        self._enabled = enabled
        self._icon_name = icon_name
        self._icon_color = icon_color
        self._callback = callback
        self._custom_text_color = custom_text_color

        self.setObjectName("skynotesMenuItem")
        self.setFixedHeight(38)
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(12)  # Exactly 12px between icon column and text

        # 1. Fixed 20px-wide icon column
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(20, 20)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.icon_lbl)

        # 2. Left-aligned menu label (starts at exactly 16 + 20 + 12 = 48px)
        self.text_lbl = QLabel(label_text)
        self.text_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.text_lbl)

        layout.addStretch()

        # 3. Right-aligned shortcut in a consistent column
        self.sc_lbl = QLabel(shortcut_text)
        self.sc_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.sc_lbl)

        if callback is not None:
            self.triggered.connect(callback)

    def apply_theme(self, theme: str, default_icon_color: Optional[str] = None):
        tokens = get_tokens(theme)
        effective_icon_color = self._icon_color or default_icon_color or tokens.text_muted

        if self._icon_name:
            pix = get_fa_icon(self._icon_name, theme, 16, custom_color=effective_icon_color).pixmap(16, 16)
            self.icon_lbl.setPixmap(pix)
        else:
            self.icon_lbl.clear()

        text_color = self._custom_text_color or tokens.text_primary
        if not self._enabled:
            text_color = tokens.text_disabled

        self.text_lbl.setStyleSheet(
            f"font-size: 14px; font-weight: 500; color: {text_color}; background: transparent; border: none;"
        )
        self.sc_lbl.setStyleSheet(
            f"font-size: 12px; font-weight: 500; color: {tokens.text_muted if self._enabled else tokens.text_disabled}; "
            f"background: transparent; border: none;"
        )
        self._update_style(theme)

    def set_selected(self, selected: bool, theme: str = "dark"):
        self._selected = selected
        self._update_style(theme)

    def _update_style(self, theme: str = "dark"):
        if not self._enabled:
            bg = "transparent"
        elif self._selected:
            # Active / selected: stronger blue background
            bg = "rgba(99, 102, 241, 0.25)" if theme == "dark" else "rgba(79, 70, 229, 0.18)"
        elif self._hovered:
            # Hover: subtle blue-tinted background
            bg = "rgba(99, 102, 241, 0.12)" if theme == "dark" else "rgba(79, 70, 229, 0.08)"
        else:
            bg = "transparent"

        self.setStyleSheet(f"""
            QFrame#skynotesMenuItem {{
                background-color: {bg};
                border-radius: 6px;
                border: none;
            }}
        """)

    def enterEvent(self, event):
        if self._enabled:
            self._hovered = True
            parent = self.parentWidget()
            theme = getattr(parent, "_current_theme", "dark")
            self._update_style(theme)
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._enabled:
            self._hovered = False
            parent = self.parentWidget()
            theme = getattr(parent, "_current_theme", "dark")
            self._update_style(theme)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._enabled:
            parent = self.parentWidget()
            if isinstance(parent, SkynotesDropdownMenu):
                parent.close()
            self.triggered.emit()
        super().mousePressEvent(event)


class SkynotesMenuSeparator(QFrame):
    """Subtle 1px horizontal separator line with 8px vertical spacing between logical groups."""

    def __init__(self, theme: str = "dark", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("skynotesMenuSeparator")
        self.setFixedHeight(17)  # 8px top margin + 1px line + 8px bottom margin

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(0)

        self.line = QFrame()
        self.line.setFixedHeight(1)
        layout.addWidget(self.line)

        self.apply_theme(theme)

    def apply_theme(self, theme: str):
        tokens = get_tokens(theme)
        self.setStyleSheet("background: transparent; border: none;")
        self.line.setStyleSheet(f"background-color: {tokens.border_subtle}; border: none;")


SHADOW_MARGIN = 0


class SkynotesDropdownMenu(QFrame):
    """
    Standard compact desktop application menu popup:
    - Width: 280px (industry standard desktop popup width)
    - Border radius: 8px
    - Subtle 1px border
    - Clamped to application window boundaries
    - Keyboard navigation (Up/Down/Tab/Enter/Escape)
    - Click-outside auto-dismissal
    """

    def __init__(self, theme: str = "dark", parent: Optional[QWidget] = None, width: int = 280):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setObjectName("skynotesDropdownMenu")
        self._current_theme = theme
        self.items: List[SkynotesMenuItem] = []
        self._selected_idx: int = -1
        self._content_width = width

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # Card container with smooth anti-aliased rounded corners and subtle border
        self.container = QFrame(self)
        self.container.setObjectName("menuContainer")
        self.container.setFixedWidth(width)
        outer_layout.addWidget(self.container)

        self._layout = QVBoxLayout(self.container)
        self._layout.setContentsMargins(6, 6, 6, 6)
        self._layout.setSpacing(2)

        self.apply_theme(theme)

    def apply_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)
        self.setStyleSheet("background: transparent; border: none;")
        self.container.setStyleSheet(f"""
            QFrame#menuContainer {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 8px;
            }}
        """)
        for item in self.items:
            item.apply_theme(theme)
        for child in self.container.findChildren(SkynotesMenuSeparator):
            child.apply_theme(theme)

    def add_item(
        self,
        icon_name: Optional[str] = None,
        icon_color: Optional[str] = None,
        label_text: str = "",
        shortcut_text: str = "",
        callback: Optional[Callable] = None,
        enabled: bool = True,
        custom_text_color: Optional[str] = None,
    ) -> SkynotesMenuItem:
        item = SkynotesMenuItem(
            icon_name=icon_name,
            icon_color=icon_color,
            label_text=label_text,
            shortcut_text=shortcut_text,
            callback=callback,
            enabled=enabled,
            custom_text_color=custom_text_color,
            parent=self.container,
        )
        item.apply_theme(self._current_theme)
        self._layout.addWidget(item)
        self.items.append(item)
        return item

    def add_separator(self) -> SkynotesMenuSeparator:
        sep = SkynotesMenuSeparator(self._current_theme, self.container)
        self._layout.addWidget(sep)
        return sep

    def keyPressEvent(self, event: QKeyEvent):
        enabled_indices = [i for i, it in enumerate(self.items) if it._enabled]
        if not enabled_indices:
            if event.key() == Qt.Key.Key_Escape:
                self.close()
                event.accept()
            else:
                super().keyPressEvent(event)
            return

        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
        elif event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Tab):
            if self._selected_idx in enabled_indices:
                curr_pos = enabled_indices.index(self._selected_idx)
                self._selected_idx = enabled_indices[(curr_pos + 1) % len(enabled_indices)]
            else:
                self._selected_idx = enabled_indices[0]
            self._highlight_selected()
            event.accept()
        elif event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Backtab):
            if self._selected_idx in enabled_indices:
                curr_pos = enabled_indices.index(self._selected_idx)
                self._selected_idx = enabled_indices[(curr_pos - 1) % len(enabled_indices)]
            else:
                self._selected_idx = enabled_indices[-1]
            self._highlight_selected()
            event.accept()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            if 0 <= self._selected_idx < len(self.items):
                item = self.items[self._selected_idx]
                if item._enabled:
                    self.close()
                    item.triggered.emit()
            event.accept()
        else:
            super().keyPressEvent(event)

    def _highlight_selected(self):
        for i, item in enumerate(self.items):
            item.set_selected(i == self._selected_idx, self._current_theme)

    def popup_at(self, anchor_widget: QWidget, win: Optional[QWidget] = None, gap: int = 4):
        """Open popup anchored to top-right of anchor_widget, clamped to window bounds."""
        self._selected_idx = -1
        self._highlight_selected()

        self.adjustSize()
        pw = self.width()
        ph = self.height()

        anchor_global = anchor_widget.mapToGlobal(anchor_widget.rect().topLeft())
        anchor_w = anchor_widget.width()

        x = anchor_global.x() + anchor_w + gap - SHADOW_MARGIN
        y = anchor_global.y() - SHADOW_MARGIN

        self._clamp_and_show(x, y, pw, ph, anchor_global, anchor_w, gap, win)

    def popup_at_pos(self, global_pos: QPoint, win: Optional[QWidget] = None, gap: int = 4):
        """Open popup at a global screen coordinate, clamped to window bounds."""
        self._selected_idx = -1
        self._highlight_selected()

        self.adjustSize()
        pw = self.width()
        ph = self.height()

        x = global_pos.x() - SHADOW_MARGIN
        y = global_pos.y() - SHADOW_MARGIN

        self._clamp_and_show(x, y, pw, ph, global_pos, 0, gap, win)

    def _clamp_and_show(
        self,
        x: int,
        y: int,
        pw: int,
        ph: int,
        origin_pt: QPoint,
        origin_w: int,
        gap: int,
        win: Optional[QWidget] = None,
    ):
        if win:
            win_geo = win.geometry()
            win_tl = win.mapToGlobal(win_geo.topLeft())
            win_right = win_tl.x() + win_geo.width()
            win_bottom = win_tl.y() + win_geo.height()
            win_left = win_tl.x()
            win_top = win_tl.y()

            # If overflowing right, flip to left side of trigger
            if x + pw - SHADOW_MARGIN > win_right:
                if origin_w > 0:
                    x = origin_pt.x() - pw - gap + SHADOW_MARGIN
                else:
                    x = win_right - pw - gap + SHADOW_MARGIN
                if x < win_left - SHADOW_MARGIN:
                    x = win_left - SHADOW_MARGIN + gap

            # If overflowing bottom, shift upward
            if y + ph - SHADOW_MARGIN > win_bottom:
                y = max(win_top - SHADOW_MARGIN + gap, win_bottom - ph - gap + SHADOW_MARGIN)

        self.move(x, y)
        self.show()
