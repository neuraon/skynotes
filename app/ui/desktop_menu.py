from typing import Optional, Callable, List
from PyQt6.QtWidgets import (
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QGraphicsDropShadowEffect,
)
from PyQt6.QtCore import Qt, QPoint, pyqtSignal, QEvent
from PyQt6.QtGui import QColor, QKeyEvent, QPainter, QPainterPath

from app.ui.icons import get_fa_icon, get_zoom_icon
from app.ui.style import get_tokens


class DesktopMenuItem(QFrame):
    """
    Compact desktop command row conforming to professional desktop UX:
    - Item height: 36px (within 34-38px)
    - Left/right padding: 10px inside row
    - Fixed 20px-wide icon column
    - 16px vector icon centered
    - Exactly 12px gap between icon column and command label
    - All labels start at the exact same horizontal position
    - Left-aligned command text (14px, weight 500)
    - Right-aligned keyboard shortcut (13px, muted)
    - Full-row subtle dark-blue hover (radius 5px), stronger blue active state
    """

    triggered = pyqtSignal()

    def __init__(
        self,
        label_text: str,
        shortcut_text: str = "",
        icon_name: Optional[str] = None,
        icon_color: Optional[str] = None,
        callback: Optional[Callable] = None,
        enabled: bool = True,
        checkable: bool = False,
        checked: bool = False,
        custom_text_color: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._hovered = False
        self._selected = False
        self._enabled = enabled
        self._checkable = checkable
        self._checked = checked
        self._icon_name = icon_name
        self._icon_color = icon_color
        self._label_text = label_text
        self._shortcut_text = shortcut_text
        self._callback = callback
        self._custom_text_color = custom_text_color

        self.setObjectName("desktopMenuItem")
        self.setFixedHeight(36)
        self.setCursor(Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(12)  # Exactly 12px between icon column and command text

        # 1. Fixed 20px-wide icon column
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(20, 20)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.icon_lbl)

        # 2. Left-aligned command text
        self.text_lbl = QLabel(label_text)
        self.text_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.text_lbl)

        layout.addStretch()

        # 3. Dedicated right-aligned shortcut column
        self.sc_lbl = QLabel(shortcut_text)
        self.sc_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.sc_lbl)

        if callback is not None:
            self.triggered.connect(callback)

    def set_checked(self, checked: bool):
        self._checked = checked
        parent = self.parentWidget()
        theme = getattr(parent, "_current_theme", "dark")
        self.apply_theme(theme)

    def is_checked(self) -> bool:
        return self._checked

    def apply_theme(self, theme: str, default_icon_color: Optional[str] = None):
        tokens = get_tokens(theme)
        effective_icon_color = self._icon_color or default_icon_color or tokens.text_muted

        if self._checkable and self._checked:
            pix = get_fa_icon("check", theme, 14, custom_color=tokens.accent).pixmap(14, 14)
            self.icon_lbl.setPixmap(pix)
        elif self._icon_name:
            if self._icon_name.startswith("zoom_"):
                op = "in" if "in" in self._icon_name else "out"
                pix = get_zoom_icon(theme, op, 16).pixmap(16, 16)
            else:
                pix = get_fa_icon(self._icon_name, theme, 16, custom_color=effective_icon_color).pixmap(16, 16)
            self.icon_lbl.setPixmap(pix)
        else:
            self.icon_lbl.clear()

        text_color = self._custom_text_color or tokens.text_primary
        if not self._enabled:
            text_color = tokens.text_disabled

        self.text_lbl.setStyleSheet(
            f"font-family: 'Segoe UI', -apple-system, sans-serif; font-size: 14px; font-weight: 500; color: {text_color}; background: transparent; border: none;"
        )
        self.sc_lbl.setStyleSheet(
            f"font-family: 'Segoe UI', -apple-system, sans-serif; font-size: 13px; font-weight: 400; color: {tokens.text_muted if self._enabled else tokens.text_disabled}; "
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
            bg = "rgba(99, 102, 241, 0.25)" if theme == "dark" else "rgba(79, 70, 229, 0.18)"
        elif self._hovered:
            bg = "rgba(99, 102, 241, 0.14)" if theme == "dark" else "rgba(79, 70, 229, 0.08)"
        else:
            bg = "transparent"

        self.setStyleSheet(f"""
            QFrame#desktopMenuItem {{
                background-color: {bg};
                border-radius: 3px;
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
            if isinstance(parent, DesktopDropdownMenu):
                parent.close()
            if self._checkable:
                self._checked = not self._checked
            self.triggered.emit()
        super().mousePressEvent(event)


class DesktopMenuSeparator(QFrame):
    """Subtle 1px divider with 8px top/bottom spacing between logical groups."""

    def __init__(self, theme: str = "dark", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("desktopMenuSeparator")
        self.setFixedHeight(17)  # 8px top + 1px line + 8px bottom

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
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


class DesktopDropdownMenu(QFrame):
    """
    Professional desktop application dropdown menu:
    - 6px border radius
    - 1px border
    - Content-aware width
    - Vertical padding: 6px
    - Positioned directly underneath corresponding menubar item
    - Boundary clamped to window
    """

    closed = pyqtSignal()
    navigate_left = pyqtSignal()
    navigate_right = pyqtSignal()

    def __init__(self, theme: str = "dark", parent: Optional[QWidget] = None, width: int = 280):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setObjectName("desktopDropdownMenu")
        self._current_theme = theme
        self.items: List[DesktopMenuItem] = []
        self._selected_idx: int = -1
        self._content_width = width

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.container = QFrame(self)
        self.container.setObjectName("desktopMenuContainer")
        self.container.setFixedWidth(width)
        outer_layout.addWidget(self.container)

        self._layout = QVBoxLayout(self.container)
        self._layout.setContentsMargins(4, 6, 4, 6)
        self._layout.setSpacing(1)

        self.apply_theme(theme)

    def apply_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)
        self.setStyleSheet("background: transparent; border: none;")
        self.container.setStyleSheet(f"""
            QFrame#desktopMenuContainer {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
            }}
        """)
        for item in self.items:
            item.apply_theme(theme)
        for child in self.container.findChildren(DesktopMenuSeparator):
            child.apply_theme(theme)

    def add_command(
        self,
        label_text: str,
        shortcut_text: str = "",
        icon_name: Optional[str] = None,
        icon_color: Optional[str] = None,
        callback: Optional[Callable] = None,
        enabled: bool = True,
        checkable: bool = False,
        checked: bool = False,
        custom_text_color: Optional[str] = None,
    ) -> DesktopMenuItem:
        item = DesktopMenuItem(
            label_text=label_text,
            shortcut_text=shortcut_text,
            icon_name=icon_name,
            icon_color=icon_color,
            callback=callback,
            enabled=enabled,
            checkable=checkable,
            checked=checked,
            custom_text_color=custom_text_color,
            parent=self.container,
        )
        item.apply_theme(self._current_theme)
        self._layout.addWidget(item)
        self.items.append(item)
        return item

    def add_separator(self) -> DesktopMenuSeparator:
        sep = DesktopMenuSeparator(self._current_theme, self.container)
        self._layout.addWidget(sep)
        return sep

    def closeEvent(self, event):
        super().closeEvent(event)
        self.closed.emit()

    def keyPressEvent(self, event: QKeyEvent):
        enabled_indices = [i for i, it in enumerate(self.items) if it._enabled]

        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
            return
        elif event.key() == Qt.Key.Key_Left:
            self.close()
            self.navigate_left.emit()
            event.accept()
            return
        elif event.key() == Qt.Key.Key_Right:
            self.close()
            self.navigate_right.emit()
            event.accept()
            return

        if not enabled_indices:
            super().keyPressEvent(event)
            return

        if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Tab):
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
                    if item._checkable:
                        item._checked = not item._checked
                    item.triggered.emit()
            event.accept()
        else:
            super().keyPressEvent(event)

    def _highlight_selected(self):
        for i, item in enumerate(self.items):
            item.set_selected(i == self._selected_idx, self._current_theme)

    def popup_under(self, trigger_btn: QWidget, win: Optional[QWidget] = None):
        """Position dropdown directly underneath trigger button, clamped to window."""
        self._selected_idx = -1
        self._highlight_selected()

        self.adjustSize()
        pw = self.width()
        ph = self.height()

        btn_global = trigger_btn.mapToGlobal(QPoint(0, trigger_btn.height()))
        x = btn_global.x() - SHADOW_MARGIN
        y = btn_global.y() + 1 - SHADOW_MARGIN

        if win:
            win_geo = win.geometry()
            win_tl = win.mapToGlobal(win_geo.topLeft())
            win_right = win_tl.x() + win_geo.width()
            win_bottom = win_tl.y() + win_geo.height()
            win_left = win_tl.x()
            win_top = win_tl.y()

            # Clamp right
            if x + pw - SHADOW_MARGIN > win_right:
                x = max(win_left - SHADOW_MARGIN + 4, win_right - pw + SHADOW_MARGIN - 4)

            # Clamp bottom
            if y + ph - SHADOW_MARGIN > win_bottom:
                # If overflowing bottom, open upward from button
                btn_top = trigger_btn.mapToGlobal(QPoint(0, 0)).y()
                y = max(win_top - SHADOW_MARGIN + 4, btn_top - ph + SHADOW_MARGIN - 1)

        self.move(x, y)
        self.show()


class DesktopMenuButton(QPushButton):
    """Top menu bar item button with native hover and active states."""

    def __init__(self, title: str, menubar: "DesktopMenuBar", width_menu: int = 280, parent=None):
        super().__init__(title, parent)
        self.menubar = menubar
        self.dropdown = DesktopDropdownMenu(theme=menubar._current_theme, parent=menubar.window(), width=width_menu)
        self.dropdown.closed.connect(self._on_dropdown_closed)
        self.dropdown.navigate_left.connect(lambda: self.menubar._navigate_from(self, -1))
        self.dropdown.navigate_right.connect(lambda: self.menubar._navigate_from(self, 1))

        self.setFixedHeight(28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self.toggle_menu)
        self.apply_theme(menubar._current_theme)

    def apply_theme(self, theme: str):
        tokens = get_tokens(theme)
        is_open = self.dropdown.isVisible()
        bg = "rgba(99, 102, 241, 0.25)" if is_open else "transparent"
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg};
                color: {tokens.text_primary};
                font-size: 14px;
                font-weight: 500;
                padding: 0 12px;
                border-radius: 4px;
                border: none;
                text-align: center;
                min-height: 28px;
                max-height: 28px;
                height: 28px;
            }}
            QPushButton:hover {{
                background-color: rgba(99, 102, 241, 0.14);
                color: {tokens.text_primary};
            }}
        """)
        self.dropdown.apply_theme(theme)

    def enterEvent(self, event):
        # If another menu is already open, hovering this button immediately switches to it
        if self.menubar.is_any_menu_open() and not self.dropdown.isVisible():
            self.menubar.close_all_menus()
            self.open_menu()
        super().enterEvent(event)

    def toggle_menu(self):
        if self.dropdown.isVisible():
            self.dropdown.close()
        else:
            self.menubar.close_all_menus()
            self.open_menu()

    def open_menu(self):
        self.dropdown.popup_under(self, self.menubar.window())
        self._update_active_style(True)

    def _on_dropdown_closed(self):
        self._update_active_style(False)

    def _update_active_style(self, is_active: bool):
        tokens = get_tokens(self.menubar._current_theme)
        bg = "rgba(99, 102, 241, 0.25)" if is_active else "transparent"
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg};
                color: {tokens.text_primary};
                font-size: 14px;
                font-weight: 500;
                padding: 0 12px;
                border-radius: 4px;
                border: none;
                text-align: center;
                min-height: 28px;
                max-height: 28px;
                height: 28px;
            }}
            QPushButton:hover {{
                background-color: rgba(99, 102, 241, 0.14);
                color: {tokens.text_primary};
            }}
        """)


class DesktopMenuBar(QFrame):
    """
    Top desktop application menu bar:
    - Lightweight, native feel
    - Consistent horizontal padding (12px)
    - 36px bar height
    - Subtle dark-blue hover and active states
    - Typography: 14px, weight 500
    - Smooth menu switching on mouse hover
    - Keyboard navigation (Left/Right to switch menus)
    """

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.setObjectName("desktopMenuBar")
        self.setFixedHeight(36)
        self._current_theme = theme
        self.buttons: List[DesktopMenuButton] = []

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(6, 4, 6, 4)
        self._layout.setSpacing(2)

        self.apply_theme(theme)

    def apply_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)
        self.setStyleSheet(f"""
            QFrame#desktopMenuBar {{
                background-color: {tokens.bg_surface};
                border-bottom: 1px solid {tokens.border_medium};
            }}
        """)
        for btn in self.buttons:
            btn.apply_theme(theme)

    def add_menu(self, title: str, width_menu: int = 280) -> DesktopDropdownMenu:
        btn = DesktopMenuButton(title, self, width_menu=width_menu, parent=self)
        self._layout.addWidget(btn)
        self.buttons.append(btn)
        return btn.dropdown

    def finish_setup(self):
        self._layout.addStretch()

    def is_any_menu_open(self) -> bool:
        return any(btn.dropdown.isVisible() for btn in self.buttons)

    def close_all_menus(self):
        for btn in self.buttons:
            if btn.dropdown.isVisible():
                btn.dropdown.close()

    def _navigate_from(self, current_btn: DesktopMenuButton, direction: int):
        if not self.buttons:
            return
        idx = self.buttons.index(current_btn)
        new_idx = (idx + direction) % len(self.buttons)
        target_btn = self.buttons[new_idx]
        target_btn.open_menu()
