import html
import re
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit,
    QLabel, QFrame, QPushButton, QToolButton, QMenu, QSlider, QInputDialog, QWidgetAction
)
from PyQt6.QtCore import pyqtSignal, Qt, QTimer, QUrl, QSize, QPoint, QPointF, QRectF, QLineF
from PyQt6.QtGui import (
    QTextOption, QTextDocument, QKeyEvent, QMouseEvent, QWheelEvent,
    QTextCharFormat, QTextCursor, QTextBlockFormat, QTextFormat,
    QFont, QColor, QDesktopServices, QPainter, QResizeEvent, QPen
)
from app.config import config
from app.ui.canvas import DocumentCanvasView
from app.ui.link_dialog import FloatingLinkPreview, InsertHyperlinkDialog
from app.ui.color_palette import ColorPaletteMenu
from app.ui.icons import get_fa_icon, create_color_bar_icon
from app.ui.style import get_tokens
from app.ui.pages_panel import PagesPanel
from app.core.rich_text_security import safe_link_url, sanitize_rich_html, insert_safe_link
from app.core.word_suggestions import get_word_suggestion_index


# QTextBlockFormat user property used to distinguish generated pagination from
# explicit page breaks. Generated breaks are recalculated after edits so that
# removing text near the start of a document pulls later content back up.
AUTO_PAGE_BREAK_PROPERTY = int(QTextFormat.Property.UserProperty) + 1
AUTO_PAGE_BREAK_SPLIT_PROPERTY = int(QTextFormat.Property.UserProperty) + 2
AUTO_PAGE_BREAK_MARGIN_PROPERTY = int(QTextFormat.Property.UserProperty) + 3


def format_ai_text_to_html(raw: str) -> str:
    """Converts markdown bold/italic syntax and linebreaks to clean rich HTML."""
    s = html.escape(raw)
    s = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'__(.*?)__', r'<b>\1</b>', s)
    s = re.sub(r'(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)', r'<i>\1</i>', s)
    s = s.replace('\n', '<br/>')
    return s


def clean_html_backgrounds(raw_html: str, theme: str = "dark") -> str:
    """Strips hardcoded white / light background colors and default dark body colors from rich HTML so it respects the active theme."""
    if not raw_html:
        return ""
    # Strip background-color: #fff, #ffffff, white, rgb(255, 255, 255), rgba(255, 255, 255, ...)
    cleaned = re.sub(
        r'background-color:\s*(?:#ffffff|#fff|white|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\)|rgba\(\s*255\s*,\s*255\s*,\s*255\s*,\s*[^)]+\));?',
        '',
        raw_html,
        flags=re.IGNORECASE
    )
    # Strip background: #fff, #ffffff, white, etc.
    cleaned = re.sub(
        r'(?<![a-zA-Z0-9_-])background:\s*(?:#ffffff|#fff|white|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\)|rgba\(\s*255\s*,\s*255\s*,\s*255\s*,\s*[^)]+\));?',
        '',
        cleaned,
        flags=re.IGNORECASE
    )
    # Strip bgcolor="#ffffff", bgcolor="white", bgcolor='#fff'
    cleaned = re.sub(
        r'bgcolor=["\']?(?:#ffffff|#fff|white)["\']?',
        '',
        cleaned,
        flags=re.IGNORECASE
    )
    # On white paper, text must be dark (#1e293b). Strip any white or light text colors:
    cleaned = re.sub(
        r'color:\s*(?:#ffffff|#fff|white|#cdd6f4|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\));?',
        '',
        cleaned,
        flags=re.IGNORECASE
    )
    return cleaned


class FloatingSelectionBubble(QFrame):
    """Floating selection bubble toolbar appearing directly above highlighted text."""

    bold_clicked = pyqtSignal()
    italic_clicked = pyqtSignal()
    underline_clicked = pyqtSignal()
    strike_clicked = pyqtSignal()
    subscript_clicked = pyqtSignal()
    superscript_clicked = pyqtSignal()
    color_selected = pyqtSignal(QColor)
    highlight_selected = pyqtSignal(QColor)
    clear_clicked = pyqtSignal()
    link_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("floatingSelectionBubble")
        self._current_theme = "dark"

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        # Bold (26x26 Square)
        self.btn_bold = QToolButton()
        self.btn_bold.setFixedSize(26, 26)
        self.btn_bold.setToolTip("Make Bold (Ctrl+B)")
        self.btn_bold.clicked.connect(self.bold_clicked.emit)
        layout.addWidget(self.btn_bold)

        # Italic (26x26 Square)
        self.btn_italic = QToolButton()
        self.btn_italic.setFixedSize(26, 26)
        self.btn_italic.setToolTip("Make Italic (Ctrl+I)")
        self.btn_italic.clicked.connect(self.italic_clicked.emit)
        layout.addWidget(self.btn_italic)

        # Underline (26x26 Square)
        self.btn_underline = QToolButton()
        self.btn_underline.setFixedSize(26, 26)
        self.btn_underline.setToolTip("Make Underline (Ctrl+U)")
        self.btn_underline.clicked.connect(self.underline_clicked.emit)
        layout.addWidget(self.btn_underline)

        # Strikethrough (26x26 Square)
        self.btn_strike = QToolButton()
        self.btn_strike.setFixedSize(26, 26)
        self.btn_strike.setToolTip("Strikethrough")
        self.btn_strike.clicked.connect(self.strike_clicked.emit)
        layout.addWidget(self.btn_strike)

        # Subscript & Superscript (26x26 Squares)
        self.btn_subscript = QToolButton()
        self.btn_subscript.setFixedSize(26, 26)
        self.btn_subscript.setToolTip("Subscript")
        self.btn_subscript.clicked.connect(self.subscript_clicked.emit)
        layout.addWidget(self.btn_subscript)

        self.btn_superscript = QToolButton()
        self.btn_superscript.setFixedSize(26, 26)
        self.btn_superscript.setToolTip("Superscript")
        self.btn_superscript.clicked.connect(self.superscript_clicked.emit)
        layout.addWidget(self.btn_superscript)

        # Text Color (26x26 Square)
        self.btn_color = QToolButton()
        self.btn_color.setFixedSize(26, 26)
        self.btn_color.setToolTip("Text Color (100 Colors)")
        self.btn_color.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.text_color_menu = ColorPaletteMenu(mode="text", parent=self)
        self.text_color_menu.color_selected.connect(self.color_selected.emit)
        self.btn_color.setMenu(self.text_color_menu)
        layout.addWidget(self.btn_color)

        # Highlight Color (26x26 Square)
        self.btn_highlight = QToolButton()
        self.btn_highlight.setFixedSize(26, 26)
        self.btn_highlight.setToolTip("Highlight / Background Color (100 Colors)")
        self.btn_highlight.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.highlight_color_menu = ColorPaletteMenu(mode="highlight", parent=self)
        self.highlight_color_menu.color_selected.connect(self.highlight_selected.emit)
        self.btn_highlight.setMenu(self.highlight_color_menu)
        layout.addWidget(self.btn_highlight)

        # Clear Formatting (26x26 Square)
        self.btn_clear = QToolButton()
        self.btn_clear.setFixedSize(26, 26)
        self.btn_clear.setToolTip("Clear Formatting")
        self.btn_clear.clicked.connect(self.clear_clicked.emit)
        layout.addWidget(self.btn_clear)

        # Link (26x26 Square)
        self.btn_link = QToolButton()
        self.btn_link.setFixedSize(26, 26)
        self.btn_link.setToolTip("Add Link (Ctrl+L)")
        self.btn_link.clicked.connect(self.link_clicked.emit)
        layout.addWidget(self.btn_link)

        self.current_text_color = QColor("#1e293b")
        self.current_highlight_color = QColor(0, 0, 0, 0)
        self.set_theme(self._current_theme)
        self.adjustSize()
        self.hide()

    def set_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)
        self.setStyleSheet(f"""
            QFrame#floatingSelectionBubble {{
                background-color: {tokens.bg_surface};
                border: 1.5px solid {tokens.border_focus};
                border-radius: 8px;
            }}
            QToolButton {{
                background-color: transparent;
                color: {tokens.text_primary};
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 0px;
            }}
            QToolButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border: 1px solid {tokens.border_medium};
                color: {tokens.text_primary};
            }}
            QToolButton::menu-indicator {{
                image: none;
                width: 0px;
            }}
        """)
        self.btn_bold.setIcon(get_fa_icon("bold", theme, 13))
        self.btn_bold.setIconSize(QSize(13, 13))
        self.btn_italic.setIcon(get_fa_icon("italic", theme, 13))
        self.btn_italic.setIconSize(QSize(13, 13))
        self.btn_underline.setIcon(get_fa_icon("underline", theme, 13))
        self.btn_underline.setIconSize(QSize(13, 13))
        self.btn_strike.setIcon(get_fa_icon("strikethrough", theme, 13))
        self.btn_strike.setIconSize(QSize(13, 13))
        self.btn_subscript.setIcon(get_fa_icon("subscript", theme, 12))
        self.btn_subscript.setIconSize(QSize(12, 12))
        self.btn_superscript.setIcon(get_fa_icon("superscript", theme, 12))
        self.btn_superscript.setIconSize(QSize(12, 12))
        self.btn_color.setIcon(create_color_bar_icon("font", self.current_text_color, theme, 13))
        self.btn_color.setIconSize(QSize(13, 13))
        self.btn_highlight.setIcon(create_color_bar_icon("highlighter", self.current_highlight_color, theme, 13))
        self.btn_highlight.setIconSize(QSize(13, 13))
        self.btn_clear.setIcon(get_fa_icon("eraser", theme, 13))
        self.btn_clear.setIconSize(QSize(13, 13))
        self.btn_link.setIcon(get_fa_icon("link", theme, 13))
        self.btn_link.setIconSize(QSize(13, 13))

        for button in self.findChildren(QToolButton):
            if not button.toolTip():
                continue
            if not button.accessibleName():
                button.setAccessibleName(button.toolTip().split(" (", 1)[0])

        if hasattr(self, "text_color_menu"):
            self.text_color_menu.set_theme(theme)
            self.text_color_menu.set_selected_color(self.current_text_color)
        if hasattr(self, "highlight_color_menu"):
            self.highlight_color_menu.set_theme(theme)
            self.highlight_color_menu.set_selected_color(self.current_highlight_color)

    def update_states(self, fmt: QTextCharFormat):
        """Syncs bubble color bars and menus with current selection formatting."""
        fg_brush = fmt.foreground()
        if fg_brush.style() != Qt.BrushStyle.NoBrush and fg_brush.color().isValid() and fg_brush.color().alpha() > 0:
            active_fg = fg_brush.color()
        else:
            active_fg = QColor("#1e293b")

        bg_brush = fmt.background()
        if bg_brush.style() != Qt.BrushStyle.NoBrush and bg_brush.color().isValid() and bg_brush.color().alpha() > 0:
            active_bg = bg_brush.color()
        else:
            active_bg = QColor(0, 0, 0, 0)

        theme = self._current_theme
        if self.current_text_color != active_fg:
            self.current_text_color = active_fg
            self.btn_color.setIcon(create_color_bar_icon("font", active_fg, theme, 13))
            if hasattr(self, "text_color_menu"):
                self.text_color_menu.set_selected_color(active_fg)

        if self.current_highlight_color != active_bg:
            self.current_highlight_color = active_bg
            self.btn_highlight.setIcon(create_color_bar_icon("highlighter", active_bg, theme, 13))
            if hasattr(self, "highlight_color_menu"):
                self.highlight_color_menu.set_selected_color(active_bg)

    def is_menu_active(self) -> bool:
        return (
            (hasattr(self, "text_color_menu") and self.text_color_menu.isVisible()) or
            (hasattr(self, "highlight_color_menu") and self.highlight_color_menu.isVisible())
        )


class RichTextEditWithAI(QTextEdit):
    """Word-like rich text editor canvas with white paper styling, hover link preview, and inline AI."""

    ai_requested = pyqtSignal(str, str)
    ai_preset_requested = pyqtSignal(str, str)
    zoom_in_requested = pyqtSignal()
    zoom_out_requested = pyqtSignal()
    zoom_reset_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.bubble = FloatingSelectionBubble(self)
        self.bubble.bold_clicked.connect(self._toggle_bold_selection)
        self.bubble.italic_clicked.connect(self._toggle_italic_selection)
        self.bubble.underline_clicked.connect(self._toggle_underline_selection)
        self.bubble.strike_clicked.connect(self._toggle_strike_selection)
        self.bubble.subscript_clicked.connect(self._toggle_subscript_selection)
        self.bubble.superscript_clicked.connect(self._toggle_superscript_selection)
        self.bubble.color_selected.connect(self._apply_text_color_selection)
        self.bubble.highlight_selected.connect(self._apply_highlight_color_selection)
        self.bubble.clear_clicked.connect(self._clear_formatting_selection)
        self.bubble.link_clicked.connect(self._on_bubble_link_clicked)

        self.link_preview = FloatingLinkPreview(self)
        self.link_preview.remove_requested.connect(self._remove_current_link)

        self.word_suggestions_enabled = bool(config.get("word_suggestions", True))
        self._suggestion_buttons = []
        self._suggestion_index = 0
        self._init_word_suggestion_popup()

        self.selectionChanged.connect(self._on_selection_changed)
        self.cursorPositionChanged.connect(self._check_cursor_link)

    def _init_word_suggestion_popup(self):
        self.word_suggestion_popup = QFrame(self)
        self.word_suggestion_popup.setObjectName("wordSuggestionPopup")
        self.word_suggestion_popup.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.word_suggestion_popup.setFrameShape(QFrame.Shape.StyledPanel)
        self.word_suggestion_layout = QHBoxLayout(self.word_suggestion_popup)
        self.word_suggestion_layout.setContentsMargins(5, 4, 5, 4)
        self.word_suggestion_layout.setSpacing(4)
        self.word_suggestion_popup.hide()

    def set_word_suggestions_enabled(self, enabled: bool):
        self.word_suggestions_enabled = bool(enabled)
        if not self.word_suggestions_enabled:
            self.word_suggestion_popup.hide()
        else:
            self._schedule_word_suggestions()

    def _schedule_word_suggestions(self, *_args):
        if not self.word_suggestions_enabled:
            self.word_suggestion_popup.hide()
            return
        QTimer.singleShot(0, self._update_word_suggestions)

    def _update_word_suggestions(self):
        if (not self.word_suggestions_enabled or not self.isEnabled() or
                self.textCursor().hasSelection()):
            self.word_suggestion_popup.hide()
            return

        cursor = self.textCursor()
        block = cursor.block()
        line = block.text()
        offset = max(0, min(cursor.position() - block.position(), len(line)))
        prefix_match = re.search(r"[A-Za-z]+$", line[:offset])
        if not prefix_match:
            self.word_suggestion_popup.hide()
            return
        if offset < len(line) and (line[offset].isalpha() or line[offset] == "'"):
            self.word_suggestion_popup.hide()
            return

        prefix = prefix_match.group(0)
        words = get_word_suggestion_index().suggest(prefix, limit=3)
        if not words:
            self.word_suggestion_popup.hide()
            return

        self.word_suggestion_popup.setMinimumSize(0, 0)
        while self.word_suggestion_layout.count():
            item = self.word_suggestion_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._suggestion_buttons = []
        self._suggestion_index = 0
        for suggestion in words:
            button = QToolButton(self.word_suggestion_popup)
            button.setText(suggestion)
            button.setToolTip(f"Insert '{suggestion}' (Tab)")
            button.setAccessibleName(f"Use suggestion {suggestion}")
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFixedSize(max(44, button.fontMetrics().horizontalAdvance(suggestion) + 20), 27)
            button.clicked.connect(
                lambda _checked=False, word=suggestion: self._accept_word_suggestion(word)
            )
            self.word_suggestion_layout.addWidget(button)
            self._suggestion_buttons.append(button)

        self._style_word_suggestion_buttons()
        self.word_suggestion_layout.activate()
        margins = self.word_suggestion_layout.contentsMargins()
        popup_width = (
            margins.left() + margins.right() +
            sum(button.width() for button in self._suggestion_buttons) +
            self.word_suggestion_layout.spacing() * max(0, len(self._suggestion_buttons) - 1) + 2
        )
        popup_height = margins.top() + margins.bottom() + max(
            (button.height() for button in self._suggestion_buttons), default=27
        ) + 2
        popup_size = QSize(popup_width, popup_height)
        self.word_suggestion_popup.setMinimumSize(popup_size)
        self.word_suggestion_popup.resize(popup_size)
        caret = self.cursorRect(cursor)
        caret_in_editor = self.viewport().mapTo(self, caret.topLeft())
        x = max(4, min(caret_in_editor.x() - 4,
                       self.width() - self.word_suggestion_popup.width() - 4))
        y = caret_in_editor.y() - self.word_suggestion_popup.height() - 7
        if y < 2:
            y = caret_in_editor.y() + caret.height() + 7
        y = max(2, min(y, self.height() - self.word_suggestion_popup.height() - 2))
        self.word_suggestion_popup.move(x, y)
        self.word_suggestion_popup.show()
        self.word_suggestion_popup.raise_()

    def _style_word_suggestion_buttons(self):
        tokens = get_tokens(getattr(self, "_current_theme", "dark"))
        for index, button in enumerate(self._suggestion_buttons):
            background = tokens.action_primary_bg if index == self._suggestion_index else "transparent"
            foreground = tokens.action_primary_text if index == self._suggestion_index else tokens.text_primary
            button.setStyleSheet(
                f"QToolButton {{ border: none; border-radius: 6px; padding: 4px 8px; "
                f"color: {foreground}; background: {background}; font-size: 12px; }}"
                f"QToolButton:hover {{ background: {tokens.bg_surface_hover}; color: {tokens.text_primary}; }}"
            )

    def _accept_word_suggestion(self, suggestion: str):
        cursor = self.textCursor()
        block = cursor.block()
        line = block.text()
        offset = max(0, min(cursor.position() - block.position(), len(line)))
        prefix_match = re.search(r"[A-Za-z]+$", line[:offset])
        if not prefix_match:
            self.word_suggestion_popup.hide()
            return

        prefix = prefix_match.group(0)
        if prefix.isupper():
            suggestion = suggestion.upper()
        elif prefix[:1].isupper():
            suggestion = suggestion.capitalize()
        start = block.position() + prefix_match.start()
        cursor.setPosition(start)
        cursor.setPosition(block.position() + offset, QTextCursor.MoveMode.KeepAnchor)
        cursor.insertText(suggestion + " ")
        self.setTextCursor(cursor)
        self.word_suggestion_popup.hide()

    def _move_word_suggestion(self, direction: int):
        if not self._suggestion_buttons:
            return
        self._suggestion_index = (self._suggestion_index + direction) % len(self._suggestion_buttons)
        self._style_word_suggestion_buttons()

    def _apply_word_suggestion_theme(self, theme: str):
        if not hasattr(self, "word_suggestion_popup"):
            return
        tokens = get_tokens(theme)
        self.word_suggestion_popup.setStyleSheet(
            f"QFrame#wordSuggestionPopup {{ background: {tokens.bg_surface_elevated}; "
            f"border: 1px solid {tokens.border_medium}; border-radius: 9px; }}"
        )
        self._style_word_suggestion_buttons()

    def _on_selection_changed(self):
        cursor = self.textCursor()
        if cursor.hasSelection() and cursor.selectedText().strip():
            self.word_suggestion_popup.hide()
            self.bubble.update_states(cursor.charFormat())
            rect = self.cursorRect(cursor)
            b_width = self.bubble.width()
            max_x = max(10, self.viewport().width() - b_width - 15)
            bubble_x = max(10, min(rect.x() - 80, max_x))
            bubble_y = rect.y() - 48
            if bubble_y < 10:
                bubble_y = rect.y() + rect.height() + 8
            self.bubble.move(bubble_x, bubble_y)
            self.bubble.show()
            self.bubble.raise_()
        else:
            if not self.bubble.is_menu_active():
                self.bubble.hide()

    def _check_cursor_link(self):
        cursor = self.textCursor()
        fmt = cursor.charFormat()
        if fmt.isAnchor() and safe_link_url(fmt.anchorHref()):
            rect = self.cursorRect(cursor)
            self.link_preview.show_preview(safe_link_url(fmt.anchorHref()), rect.x(), rect.y())
        else:
            if not self.link_preview.underMouse():
                self.link_preview.hide()

    def _remove_current_link(self):
        cursor = self.textCursor()
        cursor.select(cursor.SelectionType.WordUnderCursor)
        fmt = cursor.charFormat()
        fmt.setAnchor(False)
        fmt.setAnchorHref("")
        fmt.setFontUnderline(False)
        cursor.mergeCharFormat(fmt)
        self.setTextCursor(cursor)
        self.link_preview.hide()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.MiddleButton:
            event.ignore()
            return
        # Open links on Ctrl/Cmd + click (safe schemes only).
        if event.button() == Qt.MouseButton.LeftButton and event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            anchor = self.anchorAt(event.pos())
            if anchor:
                safe_url = safe_link_url(anchor)
                if safe_url:
                    QDesktopServices.openUrl(QUrl(safe_url))
                event.accept()
                self.word_suggestion_popup.hide()
                return
        super().mousePressEvent(event)
        self.word_suggestion_popup.hide()

    def insertFromMimeData(self, source):
        """Paste only sanitized rich text; plain text continues through Qt normally."""
        if source and source.hasHtml():
            safe_html = sanitize_rich_html(source.html())
            cursor = self.textCursor()
            cursor.insertHtml(safe_html)
            self.setTextCursor(cursor)
            return
        super().insertFromMimeData(source)

    def _toggle_bold_selection(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            fmt = cursor.charFormat()
            new_weight = QFont.Weight.Normal if fmt.fontWeight() == QFont.Weight.Bold else QFont.Weight.Bold
            new_fmt = QTextCharFormat()
            new_fmt.setFontWeight(new_weight)
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)

    def _toggle_italic_selection(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            fmt = cursor.charFormat()
            new_fmt = QTextCharFormat()
            new_fmt.setFontItalic(not fmt.fontItalic())
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)

    def _toggle_underline_selection(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            fmt = cursor.charFormat()
            new_fmt = QTextCharFormat()
            new_fmt.setFontUnderline(not fmt.fontUnderline())
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)

    def _toggle_strike_selection(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            fmt = cursor.charFormat()
            new_fmt = QTextCharFormat()
            new_fmt.setFontStrikeOut(not fmt.fontStrikeOut())
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)

    def _toggle_subscript_selection(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            fmt = cursor.charFormat()
            new_fmt = QTextCharFormat()
            if fmt.verticalAlignment() == QTextCharFormat.VerticalAlignment.AlignSubScript:
                new_fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignNormal)
            else:
                new_fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignSubScript)
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)

    def _toggle_superscript_selection(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            fmt = cursor.charFormat()
            new_fmt = QTextCharFormat()
            if fmt.verticalAlignment() == QTextCharFormat.VerticalAlignment.AlignSuperScript:
                new_fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignNormal)
            else:
                new_fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignSuperScript)
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)

    def _apply_text_color_selection(self, color: QColor):
        cursor = self.textCursor()
        if cursor.hasSelection():
            new_fmt = QTextCharFormat()
            new_fmt.setForeground(color)
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)
            self.bubble.update_states(cursor.charFormat())

    def _apply_highlight_color_selection(self, color: QColor):
        cursor = self.textCursor()
        if cursor.hasSelection():
            new_fmt = QTextCharFormat()
            new_fmt.setBackground(color)
            cursor.mergeCharFormat(new_fmt)
            self.setTextCursor(cursor)
            self.bubble.update_states(cursor.charFormat())

    def _clear_formatting_selection(self):
        cursor = self.textCursor()
        if cursor.hasSelection():
            default_fmt = QTextCharFormat()
            default_fmt.setFontFamilies(["Segoe UI"])
            default_fmt.setFontPointSize(11.0)
            default_fmt.setFontWeight(QFont.Weight.Normal)
            default_fmt.setFontItalic(False)
            default_fmt.setFontUnderline(False)
            default_fmt.setFontStrikeOut(False)
            default_fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignNormal)
            default_fmt.setForeground(QColor("#1e293b"))
            default_fmt.setBackground(QColor(0, 0, 0, 0))
            cursor.setCharFormat(default_fmt)
            self.setTextCursor(cursor)
            self.bubble.update_states(default_fmt)

    def _on_bubble_link_clicked(self):
        cursor = self.textCursor()
        selected_text = cursor.selectedText()
        dialog = InsertHyperlinkDialog(selected_text=selected_text, parent=self)
        if dialog.exec():
            display_text, url = dialog.get_link_data()
            insert_safe_link(self, display_text, url)

    def wheelEvent(self, event: QWheelEvent):
        # Forward mouse wheel events to the parent canvas view for desk zooming and scrolling
        event.ignore()

    def keyPressEvent(self, event: QKeyEvent):
        if self.word_suggestion_popup.isVisible():
            if event.key() == Qt.Key.Key_Down:
                self._move_word_suggestion(1)
                event.accept()
                return
            if event.key() == Qt.Key.Key_Up:
                self._move_word_suggestion(-1)
                event.accept()
                return
            if event.key() == Qt.Key.Key_Tab:
                if self._suggestion_buttons:
                    self._accept_word_suggestion(
                        self._suggestion_buttons[self._suggestion_index].text()
                    )
                event.accept()
                return
            if event.key() == Qt.Key.Key_Escape:
                self.word_suggestion_popup.hide()
                event.accept()
                return

        # Keyboard zoom shortcuts: Ctrl++, Ctrl+=, Ctrl+-, Ctrl+0
        if event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            self.word_suggestion_popup.hide()
            if event.key() in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
                self.zoom_in_requested.emit()
                event.accept()
                return
            elif event.key() in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
                self.zoom_out_requested.emit()
                event.accept()
                return
            elif event.key() == Qt.Key.Key_0:
                self.zoom_reset_requested.emit()
                event.accept()
                return
            elif event.key() in (Qt.Key.Key_K, Qt.Key.Key_Space):
                cursor = self.textCursor()
                selected = cursor.selectedText()
                surrounding = self.toPlainText()
                self.ai_requested.emit(selected, surrounding)
                event.accept()
                return
            elif event.key() == Qt.Key.Key_L:
                self._on_bubble_link_clicked()
                event.accept()
                return
        super().keyPressEvent(event)
        if (event.text() and not event.modifiers() & (
                Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier |
                Qt.KeyboardModifier.AltModifier
        )) or event.key() in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            self._schedule_word_suggestions()
        else:
            self.word_suggestion_popup.hide()
        if hasattr(self, "editor") and self.editor and hasattr(self.editor, "ensure_cursor_visible"):
            self.editor.ensure_cursor_visible()

    def focusOutEvent(self, event):
        self.word_suggestion_popup.hide()
        super().focusOutEvent(event)

    def contextMenuEvent(self, event):
        menu = self.createStandardContextMenu()
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        cursor = self.textCursor()
        selected = cursor.selectedText().strip()

        # Link Action
        act_link = menu.addAction("🔗 Insert Hyperlink (Ctrl+L)")
        act_link.triggered.connect(self._on_bubble_link_clicked)
        menu.addSeparator()

        # AI Submenu
        ai_menu = QMenu("✨ AI Writing Tools", self)
        ai_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        act_ask = ai_menu.addAction("✨ Ask AI Copilot (Ctrl+K)")
        act_ask.triggered.connect(lambda: self.ai_requested.emit(selected, self.toPlainText()))

        if selected:
            ai_menu.addSeparator()
            act_bold_terms = ai_menu.addAction("🎯 AI Bold Key Terms")
            act_bold_terms.triggered.connect(lambda: self.ai_preset_requested.emit(
                "Rewrite this text keeping the exact meaning, but emphasize all key concepts, names, and important terms in <b>bold</b>.",
                selected
            ))

            act_improve = ai_menu.addAction("✨ Improve Writing")
            act_improve.triggered.connect(lambda: self.ai_preset_requested.emit("Improve and polish this writing", selected))

            act_grammar = ai_menu.addAction("📝 Fix Grammar & Spelling")
            act_grammar.triggered.connect(lambda: self.ai_preset_requested.emit("Fix any grammar and spelling mistakes", selected))

            act_shorter = ai_menu.addAction("📏 Make Shorter")
            act_shorter.triggered.connect(lambda: self.ai_preset_requested.emit("Make this more concise and brief", selected))

            act_longer = ai_menu.addAction("📖 Expand & Elaborate")
            act_longer.triggered.connect(lambda: self.ai_preset_requested.emit("Expand and elaborate with more details", selected))

            act_prof = ai_menu.addAction("👔 Make Professional")
            act_prof.triggered.connect(lambda: self.ai_preset_requested.emit("Rewrite in a professional corporate tone", selected))

            act_sum = ai_menu.addAction("💡 Summarize Selection")
            act_sum.triggered.connect(lambda: self.ai_preset_requested.emit("Provide a brief summary of this selection", selected))

        menu.addMenu(ai_menu)
        menu.exec(event.globalPos())

    def apply_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)
        self.current_text_color = QColor("#1e293b")
        if hasattr(self, "bubble") and self.bubble:
            self.bubble.set_theme(theme)
        if hasattr(self, "link_preview") and self.link_preview:
            self.link_preview.set_theme(theme)
        self._apply_word_suggestion_theme(theme)

        doc = self.document()
        if doc:
            doc.setDefaultStyleSheet(f"""
                body, p, div, span, li {{
                    color: #1e293b;
                    background-color: transparent;
                }}
                a {{
                    color: #4f46e5;
                    text-decoration: underline;
                }}
            """)

        self.setStyleSheet(f"""
            QTextEdit#documentEditor {{
                background-color: transparent;
                background: transparent;
                color: #1e293b;
                border: none;
                border-radius: 0px;
                selection-background-color: #c7d2fe;
                selection-color: #1e1b4b;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11pt;
            }}
            QScrollBar:vertical, QScrollBar:horizontal {{
                background: transparent;
                background-color: transparent;
                width: 0px;
                height: 0px;
                border: none;
            }}
        """)
        self.viewport().setStyleSheet("background: transparent; background-color: transparent;")

        # Theme changes are presentation-only. Rewriting the document HTML here
        # would reset selections and can clear the user's undo/redo history.


class Page:
    """Represents a single page in the document.

    Page numbers are NEVER hardcoded; they are always derived dynamically from
    the page's index in the document's page list at render/display time.
    """

    def __init__(self, editor, start_pos: int = 0, end_pos: int = 0, is_auto: bool = False):
        self.editor = editor
        self.start_pos = start_pos
        self.end_pos = end_pos
        self.is_auto = is_auto

    @property
    def number(self) -> int:
        """Derived live from list index at render/display time."""
        if self.editor and hasattr(self.editor, "pages") and self in self.editor.pages:
            return self.editor.pages.index(self) + 1
        return 1

    def is_empty(self) -> bool:
        """Return True if this page has no non-whitespace text."""
        if not self.editor or not hasattr(self.editor, "text_edit"):
            return True
        doc = self.editor.text_edit.document()
        if not doc:
            return True
        doc_len = doc.characterCount()
        s = max(0, min(self.start_pos, doc_len - 1))
        e = max(s, min(self.end_pos, doc_len - 1))
        if s >= e:
            return True
        cursor = QTextCursor(doc)
        cursor.setPosition(s)
        cursor.setPosition(e, QTextCursor.MoveMode.KeepAnchor)
        raw_text = cursor.selectedText()
        clean = raw_text.replace("\u2029", "").replace("\n", "").strip()
        return len(clean) == 0

    def get_content_height(self) -> float:
        """Calculate vertical height in pixels of content belonging to this page."""
        if not self.editor or not hasattr(self.editor, "text_edit"):
            return 0.0
        doc = self.editor.text_edit.document()
        if not doc:
            return 0.0
        layout = doc.documentLayout()
        doc_len = doc.characterCount()
        start_block = doc.findBlock(max(0, min(self.start_pos, doc_len - 1)))
        end_block = doc.findBlock(max(0, min(self.end_pos, doc_len - 1)))
        if not start_block.isValid():
            return 0.0
        top = layout.blockBoundingRect(start_block).top()
        if start_block.blockFormat().topMargin() > 0:
            top += start_block.blockFormat().topMargin()
        bottom = layout.blockBoundingRect(end_block).bottom() if end_block.isValid() else top
        return max(0.0, bottom - top)

    def __repr__(self):
        return f"<Page {self.number} pos={self.start_pos}..{self.end_pos} empty={self.is_empty()}>"


class MultiPageCardWidget(QFrame):
    """Paints Word-like physical paper pages with margin guides and desk gaps."""

    def __init__(self, editor, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.setObjectName("pageCard")
        self.desk_gap = 24
        self._current_theme = "dark"
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("background: transparent; border: none;")

    def set_theme(self, theme: str):
        self._current_theme = theme
        self.setStyleSheet("background: transparent; border: none;")
        self.update()

    def wheelEvent(self, event):
        event.ignore()

    def _draw_page_border(self, painter: QPainter, rect: QRectF, config: dict):
        if not config or not config.get("enabled", True):
            return
        style = config.get("style", "solid").lower().replace("-", "_")
        if style == "none":
            return

        sides = config.get("sides")
        if isinstance(sides, dict):
            if not any(sides.values()):
                return
        else:
            all_s = bool(config.get("all_sides", True))
            if not all_s:
                return
            sides = {"top": all_s, "bottom": all_s, "left": all_s, "right": all_s}

        color = QColor(config.get("color", "#000000"))
        width = float(config.get("width", 1.5))

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        pen_style = Qt.PenStyle.SolidLine
        if style == "dotted":
            pen_style = Qt.PenStyle.DotLine
        elif style == "dashed":
            pen_style = Qt.PenStyle.DashLine
        elif style == "dash_dot":
            pen_style = Qt.PenStyle.DashDotLine

        all_enabled = all(sides.values())

        if style == "double":
            pen = QPen(color, 1.0, Qt.PenStyle.SolidLine)
            painter.setPen(pen)
            gap = 3.0
            if all_enabled:
                painter.drawRect(rect)
                inner = rect.adjusted(gap, gap, -gap, -gap)
                if inner.width() > 0 and inner.height() > 0:
                    painter.drawRect(inner)
            else:
                if sides.get("top"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.right(), rect.top()))
                    painter.drawLine(QLineF(rect.left(), rect.top() + gap, rect.right(), rect.top() + gap))
                if sides.get("bottom"):
                    painter.drawLine(QLineF(rect.left(), rect.bottom(), rect.right(), rect.bottom()))
                    painter.drawLine(QLineF(rect.left(), rect.bottom() - gap, rect.right(), rect.bottom() - gap))
                if sides.get("left"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.left(), rect.bottom()))
                    painter.drawLine(QLineF(rect.left() + gap, rect.top(), rect.left() + gap, rect.bottom()))
                if sides.get("right"):
                    painter.drawLine(QLineF(rect.right(), rect.top(), rect.right(), rect.bottom()))
                    painter.drawLine(QLineF(rect.right() - gap, rect.top(), rect.right() - gap, rect.bottom()))
        else:
            pen = QPen(color, width, pen_style)
            painter.setPen(pen)
            if all_enabled:
                painter.drawRect(rect)
            else:
                if sides.get("top"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.right(), rect.top()))
                if sides.get("bottom"):
                    painter.drawLine(QLineF(rect.left(), rect.bottom(), rect.right(), rect.bottom()))
                if sides.get("left"):
                    painter.drawLine(QLineF(rect.left(), rect.top(), rect.left(), rect.bottom()))
                if sides.get("right"):
                    painter.drawLine(QLineF(rect.right(), rect.top(), rect.right(), rect.bottom()))

        painter.restore()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pages = getattr(self.editor, "pages", [])
        num_pages = max(1, len(pages))
        base_page_w = 559 if self.editor.current_page_size == "A5" else 794
        base_page_h = 794 if self.editor.current_page_size == "A5" else 1123
        scaled_page_h = base_page_h
        scaled_w = base_page_w

        tokens = get_tokens(self._current_theme)
        paper_bg = QColor("#ffffff") # Always pure white paper sheet

        # Margin calculations in screen pixels
        top_mm, bottom_mm, left_mm, right_mm = self.editor.current_margins_mm
        px_per_mm = 96.0 / 25.4
        left_px = max(10, int(round(left_mm * px_per_mm)))
        top_px = max(10, int(round(top_mm * px_per_mm)))
        right_px = max(10, int(round(right_mm * px_per_mm)))
        bottom_px = max(10, int(round(bottom_mm * px_per_mm)))

        border_cfg = self.editor.get_active_border() if hasattr(self.editor, "get_active_border") else None

        for i in range(num_pages):
            page_y = i * (scaled_page_h + self.desk_gap)
            page_rect = QRectF(0, page_y, scaled_w, scaled_page_h)

            # 1. Physical page surface: square corners with no outline or shadow.
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(paper_bg)
            painter.drawRect(page_rect)

            # 2. Document page border (Page edge default with safe inset, or Text area following margins)
            apply_to = border_cfg.get("apply_to", "whole_document") if border_cfg else "whole_document"
            draw_this_page = (apply_to != "first_page" or i == 0)

            has_border = False
            if border_cfg and border_cfg.get("enabled", True):
                b_style = border_cfg.get("style", "solid").lower().replace("-", "_")
                if b_style != "none":
                    b_sides = border_cfg.get("sides")
                    if isinstance(b_sides, dict):
                        has_border = any(b_sides.values())
                    else:
                        has_border = bool(border_cfg.get("all_sides", True))

            if has_border and draw_this_page:
                pos_mode = border_cfg.get("position", "page_edge")
                raw_dist = border_cfg.get("distance_mm")
                if raw_dist is None:
                    raw_dist = border_cfg.get("inset_mm") or border_cfg.get("inset")
                dist_mm = float(raw_dist if raw_dist is not None else (10.0 if pos_mode == "page_edge" else 2.0))

                if pos_mode == "text_area":
                    # Follows the document's configured margins
                    left_px = max(10, int(round((left_mm - dist_mm) * px_per_mm))) if left_mm > dist_mm else max(5, int(round(left_mm * px_per_mm)))
                    top_px = max(10, int(round((top_mm - dist_mm) * px_per_mm))) if top_mm > dist_mm else max(5, int(round(top_mm * px_per_mm)))
                    right_px = max(10, int(round((right_mm - dist_mm) * px_per_mm))) if right_mm > dist_mm else max(5, int(round(right_mm * px_per_mm)))
                    bottom_px = max(10, int(round((bottom_mm - dist_mm) * px_per_mm))) if bottom_mm > dist_mm else max(5, int(round(bottom_mm * px_per_mm)))
                    border_rect = QRectF(
                        page_rect.left() + left_px,
                        page_rect.top() + top_px,
                        page_rect.width() - left_px - right_px,
                        page_rect.height() - top_px - bottom_px
                    )
                else:
                    # Page edge mode (default): independent of document text margins
                    inset_px = max(4, int(round(dist_mm * px_per_mm)))
                    border_rect = QRectF(
                        page_rect.left() + inset_px,
                        page_rect.top() + inset_px,
                        page_rect.width() - 2 * inset_px,
                        page_rect.height() - 2 * inset_px
                    )

                self._draw_page_border(painter, border_rect, border_cfg)

            # 3. Subtle page number footer watermark on bottom right of paper
            painter.setPen(QColor(tokens.text_muted))
            font = QFont("Segoe UI", 9)
            painter.setFont(font)
            footer_text = f"Page {i + 1}"
            footer_rect = QRectF(page_rect.left(), page_rect.bottom() - 28, page_rect.width() - 28, 20)
            painter.drawText(footer_rect, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, footer_text)

        painter.end()


class DocumentEditor(QWidget):
    """Word-like document editor canvas with white paper, dotted desk canvas, margins, and AI."""

    note_modified = pyqtSignal()
    ai_requested = pyqtSignal(str, str)
    ai_preset_requested = pyqtSignal(str, str)
    zoom_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_page_size = "A4"
        self.current_margins_mm = (25, 25, 25, 25) # Top, Bottom, Left, Right in mm
        self.current_page_border: dict | None = None
        self._preview_page_border: dict | None = None
        self.current_zoom = 100
        self._zoom_mode = "actual"
        self._suspend_modified = False
        self._is_paginating = False
        self.pages: list[Page] = []
        self._manual_empty_page_blocks = []
        self.pages_panel = None
        self._overflow_timer = QTimer(self)
        self._overflow_timer.setSingleShot(True)
        self._overflow_timer.setInterval(50)
        self._overflow_timer.timeout.connect(self._do_check_auto_overflow)
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        self.main_layout = main_layout
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Scroll area acting as the desk (with Ctrl+Wheel zoom)
        # Document Canvas View (Word-like canvas viewport supporting true display/viewport zoom transforms)
        self.canvas_view = DocumentCanvasView(editor=self)
        self.canvas_view.zoom_in_requested.connect(self.zoom_in)
        self.canvas_view.zoom_out_requested.connect(self.zoom_out)
        self.canvas_view.zoom_changed.connect(self._on_canvas_zoom_changed)
        self.canvas_view.resized.connect(self._on_viewport_resized)
        self.scroll_area = self.canvas_view
        self.page_container = self.canvas_view

        # Document Paper Card (A4 / A5)
        self.page_card = MultiPageCardWidget(self)
        self.page_card.setObjectName("pageCard")
        self.page_card.setStyleSheet("background: transparent; border: none;")

        self.card_layout = QVBoxLayout(self.page_card)
        self.card_layout.setContentsMargins(36, 36, 36, 36) # Normal margins (25mm at 100% default)
        self.card_layout.setSpacing(0)

        # Document title state (hidden from paper canvas - document title shown in title bar and sidebar)
        self.title_input = QLineEdit()
        self.title_input.setVisible(False)
        self.title_input.textChanged.connect(self._on_content_changed)
        self.card_layout.addWidget(self.title_input)

        # Rich Text Edit on Paper
        self.text_edit = RichTextEditWithAI()
        self.text_edit.editor = self
        self.text_edit.setObjectName("documentEditor")
        self.text_edit.setAcceptRichText(True)
        self.text_edit.setWordWrapMode(QTextOption.WrapMode.WordWrap)
        self.text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.text_edit.setFrameShape(QFrame.Shape.NoFrame)
        self.text_edit.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.text_edit.viewport().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.text_edit.apply_theme(config.get("theme", "dark"))
        self.text_edit.textChanged.connect(self._on_content_changed)
        self.text_edit.currentCharFormatChanged.connect(lambda _fmt: self._update_cursor_context())
        self.text_edit.cursorPositionChanged.connect(self._on_cursor_position_changed)
        self.text_edit.ai_requested.connect(self.ai_requested.emit)
        self.text_edit.ai_preset_requested.connect(self.ai_preset_requested.emit)
        self.text_edit.zoom_in_requested.connect(self.zoom_in)
        self.text_edit.zoom_out_requested.connect(self.zoom_out)
        self.text_edit.zoom_reset_requested.connect(self.reset_zoom)
        self.card_layout.addWidget(self.text_edit)

        # Add balanced horizontal stretches around the paper card
        self.canvas_view.set_page_widget(self.page_card)
        main_layout.addWidget(self.canvas_view)







        # Bottom Info Bar (Word count, Page info, Save status, Zoom controls)
        self.info_bar = QWidget()
        self.info_bar.setObjectName("editorInfoBar")
        self.info_bar.setFixedHeight(34)
        info_layout = QHBoxLayout(self.info_bar)
        self.info_layout = info_layout
        info_layout.setContentsMargins(14, 0, 14, 0)
        info_layout.setSpacing(6)

        self.lbl_doc_name = QToolButton()
        self.lbl_doc_name.setObjectName("documentStatusName")
        self.lbl_doc_name.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.lbl_doc_name.setText("Skynotes")
        self.lbl_doc_name.setToolTip("Current document")
        info_layout.addWidget(self.lbl_doc_name)

        self.sep_doc_name = QFrame()
        self.sep_doc_name.setFrameShape(QFrame.Shape.NoFrame)
        self.sep_doc_name.setFixedWidth(1)
        info_layout.addWidget(self.sep_doc_name)

        self.lbl_page_size = QLabel("A4")
        info_layout.addWidget(self.lbl_page_size)
        self.sep_page_size = QFrame()
        self.sep_page_size.setFrameShape(QFrame.Shape.NoFrame)
        self.sep_page_size.setFixedWidth(1)
        info_layout.addWidget(self.sep_page_size)

        self.lbl_margins = QLabel("Normal Margins")
        info_layout.addWidget(self.lbl_margins)
        self.sep_margins = QFrame()
        self.sep_margins.setFrameShape(QFrame.Shape.NoFrame)
        self.sep_margins.setFixedWidth(1)
        info_layout.addWidget(self.sep_margins)

        self.lbl_page_info = QToolButton()
        self.lbl_page_info.setObjectName("pageStatusButton")
        self.lbl_page_info.setToolTip("Page information and navigation")
        self.lbl_page_info.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_page_info.clicked.connect(lambda: self.show_pages_panel(self.lbl_page_info))
        info_layout.addWidget(self.lbl_page_info)

        self.sep_page_status = QFrame()
        self.sep_page_status.setFrameShape(QFrame.Shape.NoFrame)
        self.sep_page_status.setFixedWidth(1)
        info_layout.addWidget(self.sep_page_status)

        self.lbl_stats = QLabel("0 words  |  0 characters")
        info_layout.addWidget(self.lbl_stats)

        self.sep_status = QFrame()
        self.sep_status.setFrameShape(QFrame.Shape.NoFrame)
        self.sep_status.setFixedWidth(1)
        info_layout.addWidget(self.sep_status)

        self.lbl_status = QLabel("✓  Saved")
        info_layout.addWidget(self.lbl_status)

        info_layout.addStretch()

        # Separator
        self.sep_zoom = QFrame()
        self.sep_zoom.setFrameShape(QFrame.Shape.NoFrame)
        self.sep_zoom.setFixedWidth(1)
        info_layout.addWidget(self.sep_zoom)

        # Zoom Controls (Word-style: Perfect 24x24 Squares)
        self.btn_zoom_out = QToolButton()
        self.btn_zoom_out.setFixedSize(24, 24)
        self.btn_zoom_out.setToolTip("Zoom Out (Ctrl+-)")
        self.btn_zoom_out.setAccessibleName("Zoom out")
        self.btn_zoom_out.clicked.connect(self.zoom_out)
        info_layout.addWidget(self.btn_zoom_out)

        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(25, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(85)
        self.zoom_slider.setToolTip("Zoom Slider (50% - 200%)")
        self.zoom_slider.valueChanged.connect(self._on_slider_zoom_changed)

        # Clickable Zoom Percentage Button (with preset popup menu)
        self.btn_zoom_pct = QPushButton("100%")
        self.btn_zoom_pct.setFixedWidth(52)
        self.btn_zoom_pct.setFixedHeight(24)
        self.btn_zoom_pct.setToolTip("Click for Zoom Presets or Reset (Ctrl+0)")
        self.zoom_menu = QMenu(self)
        self.zoom_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._build_zoom_menu()
        slider_action = QWidgetAction(self.zoom_menu)
        slider_action.setText("Zoom Slider")
        slider_action.setDefaultWidget(self.zoom_slider)
        self.zoom_menu.addSeparator()
        self.zoom_menu.addAction(slider_action)
        self.btn_zoom_pct.setMenu(self.zoom_menu)
        info_layout.addWidget(self.btn_zoom_pct)

        self.btn_zoom_in = QToolButton()
        self.btn_zoom_in.setFixedSize(24, 24)
        self.btn_zoom_in.setToolTip("Zoom In (Ctrl++)")
        self.btn_zoom_in.setAccessibleName("Zoom in")
        self.btn_zoom_in.clicked.connect(self.zoom_in)
        info_layout.addWidget(self.btn_zoom_in)

        main_layout.addWidget(self.info_bar)

        # Initialize paper layout and symmetrical zoom geometry
        self._apply_zoom_layout()
        self._refresh_pages_model()
        self.set_theme(config.get("theme", "dark"))

    def set_show_dots(self, show: bool):
        if hasattr(self, "canvas_view") and self.canvas_view:
            self.canvas_view.set_show_dots(show)

    def set_page_settings_control(self, button: QWidget):
        """Replace the static page-size status text with its compact settings control."""
        index = self.info_layout.indexOf(self.lbl_page_size)
        if index < 0:
            return
        self.info_layout.removeWidget(self.lbl_page_size)
        self.lbl_page_size.hide()
        button.setParent(self.info_bar)
        self.info_layout.insertWidget(index, button)
        self.btn_page_settings = button
        self.btn_page_size_control = button.findChild(QToolButton, "btnPageSetup")
        if self.btn_page_size_control is not None:
            self.btn_page_size_control.setText(self.current_page_size)

    def set_theme(self, theme: str):
        """Propagates theme changes to canvas, card, editor, bubble, and info bar using design tokens."""
        self._current_theme = theme
        if hasattr(self, "canvas_view") and self.canvas_view:
            self.canvas_view.set_theme(theme)
        if hasattr(self, "page_card") and self.page_card:
            self.page_card.set_theme(theme)
        if hasattr(self, "pages_panel") and self.pages_panel is not None:
            self.pages_panel.set_theme(theme)
        if hasattr(self, "text_edit") and self.text_edit:
            self.text_edit.apply_theme(theme)
        tokens = get_tokens(theme)
        self.info_bar.setStyleSheet(f"""
            QWidget#editorInfoBar {{
                background-color: {tokens.bg_surface};
            }}
        """)
        self.lbl_stats.setStyleSheet(f"color: {tokens.text_muted}; font-size: 11px; background: transparent;")
        self.lbl_doc_name.setIcon(get_fa_icon("file", theme, 15))
        self.lbl_doc_name.setIconSize(QSize(15, 15))
        self.lbl_doc_name.setStyleSheet(f"QToolButton {{ color: {tokens.text_primary}; font-size: 11px; font-weight: 600; border: none; background: transparent; padding: 2px 4px; }}")
        for label in (self.lbl_page_size, self.lbl_margins):
            label.setStyleSheet(f"color: {tokens.text_secondary}; font-size: 11px; background: transparent;")
        self.lbl_page_info.setStyleSheet(f"QToolButton {{ color: {tokens.text_secondary}; font-size: 11px; background: transparent; border: 1px solid transparent; border-radius: 4px; padding: 3px 7px; }} QToolButton:hover {{ color: {tokens.text_primary}; background: {tokens.bg_surface_hover}; border-color: {tokens.border_medium}; }}")
        self.lbl_status.setStyleSheet(f"color: {tokens.success}; font-size: 11px; font-weight: 500; background: transparent;")
        for separator in (self.sep_doc_name, self.sep_page_size, self.sep_margins, self.sep_page_status, self.sep_status, self.sep_zoom):
            separator.setStyleSheet(f"background-color: {tokens.border_medium}; margin: 4px 8px; border: none;")

        self.btn_zoom_out.setIcon(get_fa_icon("minus", theme, 12))
        self.btn_zoom_out.setIconSize(QSize(12, 12))
        self.btn_zoom_out.setText("")
        self.btn_zoom_in.setIcon(get_fa_icon("plus", theme, 12))
        self.btn_zoom_in.setIconSize(QSize(12, 12))
        self.btn_zoom_in.setText("")

        btn_tool_style = f"""
            QToolButton {{
                background: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                color: {tokens.text_primary};
                font-weight: bold;
                font-size: 13px;
                padding: 0px;
            }}
            QToolButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border-color: {tokens.border_medium};
            }}
        """
        self.btn_zoom_out.setStyleSheet(btn_tool_style)
        self.btn_zoom_in.setStyleSheet(btn_tool_style)
        self.zoom_slider.setStyleSheet(f"QSlider::groove:horizontal {{ height: 4px; background: {tokens.border_medium}; border-radius: 2px; }} QSlider::sub-page:horizontal {{ background: {tokens.action_primary_bg}; border-radius: 2px; }} QSlider::handle:horizontal {{ width: 12px; margin: -5px 0; border-radius: 6px; background: {tokens.action_primary_bg}; }}")

        self.btn_zoom_pct.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                color: {tokens.text_primary};
                font-size: 11px;
                font-weight: 600;
                padding: 2px 4px;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border-color: {tokens.border_medium};
                color: {tokens.accent};
            }}
            QPushButton::menu-indicator {{
                image: none;
                width: 0px;
                height: 0px;
            }}
        """)

    def apply_theme(self, theme: str):
        self.set_theme(theme)

    # --- Zoom Controls & Scaling Handlers ---
    def zoom_in(self, anchor: QPoint = None):
        if not isinstance(anchor, QPoint):
            anchor = None
        levels = [25, 50, 75, 90, 100, 110, 125, 150, 175, 200]
        for lvl in levels:
            if lvl > self.current_zoom:
                self.set_zoom(lvl, anchor)
                return
        self.set_zoom(min(200, self.current_zoom + 10), anchor)

    def zoom_out(self, anchor: QPoint = None):
        if not isinstance(anchor, QPoint):
            anchor = None
        levels = [50, 75, 90, 100, 110, 125, 150, 175, 200]
        for lvl in reversed(levels):
            if lvl < self.current_zoom:
                self.set_zoom(lvl, anchor)
                return
        self.set_zoom(max(25, self.current_zoom - 10), anchor)

    def reset_zoom(self):
        self.set_zoom(100)

    def fit_to_width(self):
        if hasattr(self, "canvas_view") and hasattr(self, "page_card"):
            self._zoom_mode = "width"
            self.canvas_view.fit_to_width(self.page_card.width())

    def fit_to_page(self):
        if hasattr(self, "canvas_view") and hasattr(self, "page_card"):
            base_page_h = 794 if self.current_page_size == "A5" else 1123
            self._zoom_mode = "page"
            self.canvas_view.fit_to_page(self.page_card.width(), base_page_h)

    def set_zoom(self, percent: int, anchor: QPoint = None):
        if not isinstance(anchor, QPoint):
            anchor = None
        percent = max(25, min(200, percent))
        self._zoom_mode = "actual" if percent == 100 else "custom"
        self.current_zoom = percent

        if hasattr(self, "canvas_view"):
            self.canvas_view.set_zoom(percent, anchor)

        if hasattr(self, "zoom_slider") and self.zoom_slider.value() != percent:
            self.zoom_slider.blockSignals(True)
            self.zoom_slider.setValue(percent)
            self.zoom_slider.blockSignals(False)

        if hasattr(self, "btn_zoom_pct"):
            self.btn_zoom_pct.setText(f"{percent}%")

        self.zoom_changed.emit(self.current_zoom)

    def _on_canvas_zoom_changed(self, percent: int):
        self.current_zoom = percent
        if hasattr(self, "zoom_slider") and self.zoom_slider.value() != percent:
            self.zoom_slider.blockSignals(True)
            self.zoom_slider.setValue(percent)
            self.zoom_slider.blockSignals(False)
        if hasattr(self, "btn_zoom_pct"):
            self.btn_zoom_pct.setText(f"{percent}%")
        self.zoom_changed.emit(self.current_zoom)

    def _on_slider_zoom_changed(self, value: int):
        rounded = int(round(value / 5.0) * 5)
        self.set_zoom(rounded)

    def _max_content_height(self, page_index: int = 0) -> int:
        base_page_h = 794 if self.current_page_size == "A5" else 1123
        top_mm, bottom_mm, _, _ = self.current_margins_mm
        px_per_mm = 96 / 25.4
        top_px = max(10, int(round(top_mm * px_per_mm)))
        bottom_px = max(10, int(round(bottom_mm * px_per_mm)))
        return max(150, base_page_h - top_px - bottom_px)

    def _page_body_height(self):
        return self._max_content_height(0)

    def _refresh_pages_model(self):
        """Build the single live page list from document layout positions.

        The panel's list and the main document view always stay in sync by
        reading from this same ordered list of Page objects.
        """
        if not hasattr(self, "text_edit") or not self.text_edit.document():
            return
        doc = self.text_edit.document()
        block = doc.begin()
        page_starts = [0]
        while block.isValid():
            if block.position() > 0:
                fmt = block.blockFormat()
                if bool(fmt.pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore):
                    page_starts.append(block.position())
            block = block.next()

        doc_len = doc.characterCount()
        new_pages = []
        for i, s in enumerate(page_starts):
            e = (page_starts[i + 1] - 1) if (i + 1 < len(page_starts)) else (doc_len - 1)
            new_pages.append(Page(self, start_pos=s, end_pos=e))

        self.pages = new_pages
        if hasattr(self, "lbl_page_info"):
            self._update_page_info()
        if hasattr(self, "pages_panel") and self.pages_panel is not None and self.pages_panel.isVisible():
            self.pages_panel.refresh()

    def get_current_page_number(self) -> int:
        """Derived live from list index at render/display time."""
        if not self.pages:
            return 1
        pos = self.text_edit.textCursor().position()
        for page in self.pages:
            if page.start_pos <= pos <= page.end_pos:
                return page.number
        return len(self.pages)

    def _current_page_number(self):
        return self.get_current_page_number()

    def show_pages_panel(self, anchor=None):
        """Opens the single Pages panel listing every page with live sync."""
        self._refresh_pages_model()
        if not hasattr(self, "pages_panel") or self.pages_panel is None:
            self.pages_panel = PagesPanel(self)
            self.pages_panel.jump_requested.connect(self._jump_to_page)
            self.pages_panel.add_requested.connect(self._add_page)
            self.pages_panel.delete_requested.connect(self._delete_page)

        if self.pages_panel.isVisible():
            self.pages_panel.close()
            return

        if anchor is not None:
            target_pt = anchor.mapToGlobal(QPoint(0, anchor.height() + 4))
            self.pages_panel.popup_at(target_pt)
        else:
            global_pt = self.mapToGlobal(QPoint(self.width() // 2 - 140, 60))
            self.pages_panel.popup_at(global_pt)

    def _jump_to_page(self, index: int):
        self._refresh_pages_model()
        if not self.pages or not (0 <= index < len(self.pages)):
            return
        page = self.pages[index]

        doc = self.text_edit.document()
        cursor = QTextCursor(doc)
        cursor.setPosition(max(0, min(page.start_pos, doc.characterCount() - 1)))
        self.text_edit.setTextCursor(cursor)
        self.text_edit.setFocus()
        self.ensure_cursor_visible()
        self._update_page_info()

    def _add_page(self):
        """Appends a new blank page at the end of the document, hooked into undo/redo."""
        doc = self.text_edit.document()
        layout = doc.documentLayout()
        cursor = QTextCursor(doc)
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.beginEditBlock()
        block_format = QTextBlockFormat()
        block_format.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)

        base_page_w = 559 if self.current_page_size == "A5" else 794
        base_page_h = 794 if self.current_page_size == "A5" else 1123
        desk_gap = 24

        top_mm, bottom_mm, _, _ = self.current_margins_mm
        px_per_mm = 96 / 25.4
        top_px = max(10, int(round(top_mm * px_per_mm)))
        bottom_px = max(10, int(round(bottom_mm * px_per_mm)))

        next_page_idx = max(1, len(self.pages))
        target_y_local = next_page_idx * (base_page_h + desk_gap)
        prev_block = doc.lastBlock()
        prev_bottom = layout.blockBoundingRect(prev_block).bottom() if (prev_block and prev_block.isValid()) else 0.0
        needed_margin = max(0, int(round(target_y_local - prev_bottom)))
        block_format.setTopMargin(needed_margin)

        cursor.insertBlock(block_format)
        cursor.endEditBlock()
        manual_block = cursor.block()
        self._manual_empty_page_blocks.append(manual_block)

        self.text_edit.setTextCursor(cursor)
        self._refresh_pages_model()
        self._update_card_geometry()
        self._jump_to_page(len(self.pages) - 1)
        self.note_modified.emit()

    def _delete_page(self, index: int):
        """Deletes page from document and hooks into the existing undo/redo stack."""
        self._refresh_pages_model()
        if len(self.pages) <= 1 or not (0 <= index < len(self.pages)):
            return

        page = self.pages[index]
        doc = self.text_edit.document()
        page_block = doc.findBlock(page.start_pos)
        self._manual_empty_page_blocks = [
            block for block in self._manual_empty_page_blocks
            if block.isValid() and block != page_block
        ]
        cursor = QTextCursor(doc)
        cursor.beginEditBlock()

        if index == 0:
            next_page = self.pages[1]
            cursor.setPosition(0)
            cursor.setPosition(next_page.start_pos, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
            first_block = doc.begin()
            if first_block.isValid():
                cur_first = QTextCursor(first_block)
                fmt = first_block.blockFormat()
                fmt.setPageBreakPolicy(QTextFormat.PageBreakFlag(0))
                fmt.setTopMargin(0)
                cur_first.setBlockFormat(fmt)
        else:
            start = page.start_pos
            end = min(page.end_pos + 1, doc.characterCount() - 1)
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()

        cursor.endEditBlock()
        self.text_edit.setTextCursor(cursor)
        self._refresh_pages_model()
        self._do_check_auto_overflow()
        self._update_card_geometry()
        self._update_page_info()
        self.text_edit.setFocus()
        self.note_modified.emit()

    def _check_auto_overflow(self):
        """Monitors content height and handles Word-style auto page creation and deletion."""
        if self._suspend_modified or self._is_paginating or not hasattr(self, "text_edit"):
            return
        current_block = self.text_edit.textCursor().block()
        if current_block.isValid() and current_block.text().strip():
            self._manual_empty_page_blocks = [
                block for block in self._manual_empty_page_blocks
                if block.isValid() and block != current_block
            ]
        if hasattr(self, "_overflow_timer"):
            self._overflow_timer.start(50)
        else:
            self._do_check_auto_overflow()

    @staticmethod
    def _mark_auto_page_break(block_format: QTextBlockFormat, split_paragraph=False):
        block_format.setProperty(AUTO_PAGE_BREAK_PROPERTY, True)
        block_format.setProperty(AUTO_PAGE_BREAK_SPLIT_PROPERTY, bool(split_paragraph))
        block_format.setProperty(AUTO_PAGE_BREAK_MARGIN_PROPERTY, block_format.topMargin())

    def _mark_legacy_auto_page_breaks(self):
        """Upgrade saved pagination breaks to reflowable breaks.

        Older note HTML does not carry our user property. Preserve an explicit
        empty page at the end, while treating other legacy breaks as automatic.
        """
        doc = self.text_edit.document()
        last_page_start = self.pages[-1].start_pos if self.pages else -1
        block = doc.begin()
        while block.isValid():
            next_block = block.next()
            fmt = block.blockFormat()
            if (block.position() > 0 and
                    fmt.pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore and
                    block.position() != last_page_start):
                fmt.setProperty(AUTO_PAGE_BREAK_PROPERTY, True)
                fmt.setProperty(AUTO_PAGE_BREAK_MARGIN_PROPERTY, 0.0)
                cur = QTextCursor(block)
                cur.setBlockFormat(fmt)
            block = next_block

    def _clear_auto_page_breaks(self):
        """Remove stale generated breaks before measuring the current flow."""
        doc = self.text_edit.document()
        block = doc.begin()
        while block.isValid():
            next_block = block.next()
            fmt = block.blockFormat()
            if fmt.property(AUTO_PAGE_BREAK_PROPERTY):
                joins_split = bool(fmt.property(AUTO_PAGE_BREAK_SPLIT_PROPERTY))
                policy = fmt.pageBreakPolicy()
                policy = QTextFormat.PageBreakFlag(
                    policy.value & ~QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore.value
                )
                fmt.setPageBreakPolicy(policy)
                original_margin = fmt.property(AUTO_PAGE_BREAK_MARGIN_PROPERTY)
                fmt.setTopMargin(float(original_margin or 0.0))
                fmt.clearProperty(AUTO_PAGE_BREAK_PROPERTY)
                fmt.clearProperty(AUTO_PAGE_BREAK_SPLIT_PROPERTY)
                fmt.clearProperty(AUTO_PAGE_BREAK_MARGIN_PROPERTY)
                cur = QTextCursor(block)
                cur.joinPreviousEditBlock()
                cur.setBlockFormat(fmt)
                if joins_split:
                    cur.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                    cur.deletePreviousChar()
                cur.endEditBlock()
            block = next_block

    def _do_check_auto_overflow(self):
        if not hasattr(self, "text_edit") or not self.text_edit.document():
            return
        if self._suspend_modified or self._is_paginating:
            return

        doc = self.text_edit.document()
        layout = doc.documentLayout()
        if not layout:
            return

        self._is_paginating = True
        recheck_depth = getattr(self, "_pagination_recheck_depth", 0)
        needs_recheck = False
        try:
            self._clear_auto_page_breaks()
            self._refresh_pages_model()

            base_page_h = 794 if self.current_page_size == "A5" else 1123
            desk_gap = 24

            top_mm, bottom_mm, _, _ = self.current_margins_mm
            px_per_mm = 96 / 25.4
            top_px = max(10, int(round(top_mm * px_per_mm)))
            bottom_px = max(10, int(round(bottom_mm * px_per_mm)))
            content_h = base_page_h - top_px - bottom_px

            # 1. Auto-remove trailing empty page if content no longer overflows:
            # Only if empty and at the end — never auto-delete a page with content,
            # never delete page 1. A cursor at the now-empty trailing page must
            # not prevent the document from collapsing it after content deletion.
            if len(self.pages) > 1:
                last_page = self.pages[-1]
                prev_page = self.pages[-2]
                if last_page.is_empty():
                    last_break = doc.findBlock(last_page.start_pos)
                    is_explicit_blank_page = any(
                        block.isValid() and block == last_break
                        for block in self._manual_empty_page_blocks
                    )
                    if is_explicit_blank_page:
                        last_page = None
                if last_page is not None and last_page.is_empty():
                    if prev_page.get_content_height() <= content_h:
                        block = doc.findBlock(last_page.start_pos)
                        if block.isValid():
                            cur = QTextCursor(block)
                            cur.joinPreviousEditBlock()
                            fmt = block.blockFormat()
                            fmt.setPageBreakPolicy(QTextFormat.PageBreakFlag(0))
                            fmt.setTopMargin(0)
                            cur.setBlockFormat(fmt)
                            if block.length() <= 1 and block.position() > 0:
                                cur.select(QTextCursor.SelectionType.BlockUnderCursor)
                                cur.removeSelectedText()
                            cur.endEditBlock()
                            self._refresh_pages_model()
                            self._update_card_geometry()
                            return

            # 2. Check and realign existing page breaks & handle new overflows
            curr_page = 0
            page_top_y = 0.0
            block = doc.begin()
            prev_block = None
            splits_count = 0
            # A fixed split cap truncated very large documents. Every split
            # consumes at least one document position, so the document length
            # is a finite progress bound for this pagination pass.
            max_splits = max(200, doc.characterCount())

            while block.isValid() and splits_count < max_splits:
                fmt = block.blockFormat()
                is_page_break = bool(fmt.pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)

                if is_page_break and block.position() > 0:
                    curr_page += 1
                    page_top_y = curr_page * (base_page_h + desk_gap)
                    # Align this block so it starts at exactly page_top_y
                    if prev_block is not None and prev_block.isValid():
                        prev_bottom = layout.blockBoundingRect(prev_block).bottom()
                        expected_margin = max(0, int(round(page_top_y - prev_bottom)))
                        if fmt.topMargin() != expected_margin:
                            cur = QTextCursor(block)
                            cur.joinPreviousEditBlock()
                            fmt.setTopMargin(expected_margin)
                            cur.setBlockFormat(fmt)
                            cur.endEditBlock()

                rect = layout.blockBoundingRect(block)
                block_bottom = rect.bottom()
                allowed_bottom = page_top_y + content_h

                if block_bottom > (allowed_bottom + 2):
                    # Check if block has multiple lines and can be split at line boundary
                    block_layout = block.layout()
                    split_done = False
                    if block_layout and block_layout.lineCount() > 1:
                        for line_idx in range(block_layout.lineCount()):
                            line = block_layout.lineAt(line_idx)
                            line_bottom = rect.top() + line.y() + line.height()
                            if line_bottom > (allowed_bottom + 1):
                                if line_idx > 0:
                                    split_pos = block.position() + line.textStart()
                                    cur = QTextCursor(doc)
                                    cur.setPosition(split_pos)
                                    cur.joinPreviousEditBlock()
                                    bf = QTextBlockFormat()
                                    bf.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
                                    self._mark_auto_page_break(bf, split_paragraph=True)
                                    next_page_idx = curr_page + 1
                                    next_page_top = next_page_idx * (base_page_h + desk_gap)
                                    prev_line = block_layout.lineAt(line_idx - 1)
                                    line_prev_bottom = rect.top() + prev_line.y() + prev_line.height()
                                    needed_margin = max(0, int(round(next_page_top - line_prev_bottom)))
                                    bf.setTopMargin(needed_margin)
                                    cur.insertBlock(bf)
                                    cur.endEditBlock()
                                    split_done = True
                                    splits_count += 1
                                    break
                    if split_done:
                        prev_block = block
                        block = block.next()
                        continue

                    next_block = block.next()
                    if next_block.isValid():
                        cur = QTextCursor(next_block)
                        cur.joinPreviousEditBlock()
                        next_fmt = next_block.blockFormat()
                        next_fmt.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
                        self._mark_auto_page_break(next_fmt)
                        next_page_idx = curr_page + 1
                        next_page_top = next_page_idx * (base_page_h + desk_gap)
                        needed_margin = max(0, int(round(next_page_top - block_bottom)))
                        next_fmt.setTopMargin(needed_margin)
                        cur.setBlockFormat(next_fmt)
                        cur.endEditBlock()
                        splits_count += 1
                        prev_block = block
                        block = next_block
                        continue
                    else:
                        # At the very end of document
                        if block.length() <= 1:
                            cur = QTextCursor(block)
                            cur.joinPreviousEditBlock()
                            fmt = block.blockFormat()
                            fmt.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
                            self._mark_auto_page_break(fmt)
                            next_page_idx = curr_page + 1
                            next_page_top = next_page_idx * (base_page_h + desk_gap)
                            prev_bottom = layout.blockBoundingRect(prev_block).bottom() if (prev_block and prev_block.isValid()) else 0.0
                            needed_margin = max(0, int(round(next_page_top - prev_bottom)))
                            fmt.setTopMargin(needed_margin)
                            cur.setBlockFormat(fmt)
                            cur.endEditBlock()
                            splits_count += 1
                        else:
                            cur = QTextCursor(block)
                            cur.movePosition(QTextCursor.MoveOperation.EndOfBlock)
                            cur.joinPreviousEditBlock()
                            bf = QTextBlockFormat()
                            bf.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
                            self._mark_auto_page_break(bf)
                            next_page_idx = curr_page + 1
                            next_page_top = next_page_idx * (base_page_h + desk_gap)
                            needed_margin = max(0, int(round(next_page_top - block_bottom)))
                            bf.setTopMargin(needed_margin)
                            cur.insertBlock(bf)
                            cur.endEditBlock()
                            splits_count += 1
                        break

                prev_block = block
                block = block.next()

            self._refresh_pages_model()
            self._update_card_geometry()
            # Adding a page break changes QTextDocument's layout lazily. A
            # single scan can therefore place a few breaks using stale block
            # geometry, then discover additional overflow only on the next
            # scan. Finish the reflow before returning so page count and
            # cursor navigation do not depend on a later timer/event.
            needs_recheck = splits_count > 0
        finally:
            self._is_paginating = False

        if needs_recheck and recheck_depth < 8:
            self._pagination_recheck_depth = recheck_depth + 1
            try:
                self._do_check_auto_overflow()
            finally:
                self._pagination_recheck_depth = recheck_depth

    def _update_card_geometry(self):
        if not hasattr(self, "page_card") or not hasattr(self, "text_edit"):
            return
        base_page_w = 559 if self.current_page_size == "A5" else 794
        base_page_h = 794 if self.current_page_size == "A5" else 1123
        desk_gap = 24

        num_pages = max(1, len(self.pages))
        total_card_h = num_pages * base_page_h + (num_pages - 1) * desk_gap

        self.page_card.setFixedWidth(base_page_w)
        self.page_card.setFixedHeight(total_card_h)

        top_mm, bottom_mm, left_mm, right_mm = self.current_margins_mm
        px_per_mm = 96 / 25.4
        left_px = max(10, int(round(left_mm * px_per_mm)))
        top_px = max(10, int(round(top_mm * px_per_mm)))
        right_px = max(10, int(round(right_mm * px_per_mm)))
        bottom_px = max(10, int(round(bottom_mm * px_per_mm)))

        self.card_layout.setContentsMargins(left_px, top_px, right_px, bottom_px)

        edit_h = max(200, total_card_h - top_px - bottom_px)
        self.text_edit.setFixedHeight(edit_h)

        if hasattr(self, "canvas_view") and self.canvas_view:
            self.canvas_view.update_scene_geometry(base_page_w, total_card_h)

        self.page_card.update()

    def _apply_zoom_layout(self):
        self._update_card_geometry()

    def _adjust_editor_height(self):
        self._update_card_geometry()

    def _on_cursor_position_changed(self):
        self._update_cursor_context()
        self.ensure_cursor_visible()

    def ensure_cursor_visible(self):
        if not hasattr(self, "canvas_view") or not self.canvas_view or not self.canvas_view.proxy:
            return
        cursor = self.text_edit.textCursor()
        rect = self.text_edit.cursorRect(cursor)
        # cursorRect is in the editor viewport's coordinates. Mapping through
        # the embedded widget and scene avoids double-counting paper margins.
        viewport = self.text_edit.viewport()
        proxy = self.canvas_view.proxy
        viewport_origin = proxy.subWidgetRect(viewport).topLeft()
        top_left = viewport_origin + QPointF(rect.left(), rect.top())
        bottom_right = viewport_origin + QPointF(rect.right(), rect.bottom())
        proxy_rect = QRectF(top_left, bottom_right).normalized()
        scene_rect = proxy.mapRectToScene(proxy_rect)
        scene_rect.adjust(-20, -20, 20, 30)
        self.canvas_view.ensureVisible(scene_rect, 20, 30)

    def _on_viewport_resized(self):
        if self._zoom_mode == "page":
            self.fit_to_page()
        elif self._zoom_mode == "width":
            self.fit_to_width()

    def set_custom_zoom(self):
        percent, accepted = QInputDialog.getInt(
            self, "Custom Zoom", "Zoom percentage:", self.current_zoom, 25, 200, 5
        )
        if accepted:
            self.set_zoom(percent)

    def resizeEvent(self, event: QResizeEvent):
        super().resizeEvent(event)

    def _build_zoom_menu(self):
        self.zoom_menu.clear()
        act_actual = self.zoom_menu.addAction("Actual Size (100%)")
        act_actual.triggered.connect(self.reset_zoom)
        self.zoom_menu.addSeparator()
        for percent in (50, 75, 90, 100, 110, 125, 150, 175, 200):
            action = self.zoom_menu.addAction(f"{percent}%")
            action.triggered.connect(lambda checked=False, value=percent: self.set_zoom(value))
        self.zoom_menu.addSeparator()
        act_fit_w = self.zoom_menu.addAction("Fit to Width")
        act_fit_w.triggered.connect(self.fit_to_width)
        act_fit_p = self.zoom_menu.addAction("Fit to Page")
        act_fit_p.triggered.connect(self.fit_to_page)
        self.zoom_menu.addSeparator()
        act_custom = self.zoom_menu.addAction("Custom…")
        act_custom.triggered.connect(self.set_custom_zoom)

    # --- Page Size & Margins Handlers ---
    def set_page_size(self, size_name: str):
        self.current_page_size = size_name
        self._update_card_geometry()
        self._refresh_pages_model()
        self._do_check_auto_overflow()
        self._update_page_info()

    def set_margins(self, top_mm: int, bottom_mm: int, left_mm: int, right_mm: int):
        previous = self.current_margins_mm
        self.current_margins_mm = (top_mm, bottom_mm, left_mm, right_mm)
        self._update_card_geometry()
        self._refresh_pages_model()
        self._do_check_auto_overflow()
        self._update_page_info()
        self.page_card.update()

    def get_page_border(self) -> dict | None:
        return self.current_page_border.copy() if self.current_page_border else None

    def get_active_border(self) -> dict | None:
        if self._preview_page_border is not None:
            return self._preview_page_border
        return self.current_page_border

    def preview_page_border(self, config: dict | None):
        self._preview_page_border = config.copy() if config else None
        if hasattr(self, "page_card") and self.page_card:
            self.page_card.update()

    def set_page_border(self, config: dict | None):
        self._preview_page_border = None
        self.current_page_border = config.copy() if config else None
        if hasattr(self, "page_card") and self.page_card:
            self.page_card.update()
        self.note_modified.emit()

    def reset_page_border(self):
        self._preview_page_border = None
        self.current_page_border = None
        if hasattr(self, "page_card") and self.page_card:
            self.page_card.update()
        self.note_modified.emit()

    def clear_page_border(self):
        self._preview_page_border = None
        self.current_page_border = None
        if hasattr(self, "page_card") and self.page_card:
            self.page_card.update()
    def _update_page_info(self):
        margins = tuple(self.current_margins_mm)
        margin_label = {
            (25, 25, 25, 25): "Normal",
            (13, 13, 13, 13): "Narrow",
            (25, 25, 19, 19): "Moderate",
            (25, 25, 50, 50): "Wide",
        }.get(margins, "Custom")
        page_count = len(getattr(self, "pages", [])) or 1
        current_page = self._current_page_number() if hasattr(self, "text_edit") else 1
        self.lbl_page_size.setText(self.current_page_size)
        if getattr(self, "btn_page_size_control", None) is not None:
            self.btn_page_size_control.setText(self.current_page_size)
        self.lbl_margins.setText(f"{margin_label} Margins")
        self.lbl_page_info.setText(f"Page {current_page} of {page_count}")

    def _trigger_copilot(self):
        cursor = self.text_edit.textCursor()
        selected = cursor.selectedText()
        surrounding = self.text_edit.toPlainText()
        self.ai_requested.emit(selected, surrounding)

    def _on_content_changed(self):
        self._update_stats()
        if hasattr(self, "lbl_doc_name"):
            name = self.get_title()
            self.lbl_doc_name.setText(name)
            self.lbl_doc_name.setToolTip(name)
        tokens = get_tokens(self._current_theme)
        self.lbl_status.setText("Unsaved changes...")
        self.lbl_status.setStyleSheet(f"color: {tokens.warning}; font-size: 11px;")
        self.note_modified.emit()
        self._check_auto_overflow()

    def _update_stats(self):
        text = self.text_edit.toPlainText().strip()
        words = len(text.split()) if text else 0
        chars = len(text)
        self.lbl_stats.setText(f"{words} words  |  {chars} characters")

    def _update_cursor_context(self):
        self._update_page_info()

    def set_content(self, title: str, html_content: str):
        self._suspend_modified = True
        self.blockSignals(True)
        self.title_input.setText(title)
        if hasattr(self, "lbl_doc_name"):
            self.lbl_doc_name.setText(title or "Skynotes")
            self.lbl_doc_name.setToolTip(title or "Skynotes")
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        cleaned_html = clean_html_backgrounds(html_content, theme)
        self.text_edit.setHtml(sanitize_rich_html(cleaned_html))
        self._update_stats()
        self.blockSignals(False)
        self._suspend_modified = False
        self._refresh_pages_model()
        self._manual_empty_page_blocks = []
        if len(self.pages) > 1 and self.pages[-1].is_empty():
            last_block = self.text_edit.document().findBlock(self.pages[-1].start_pos)
            if last_block.isValid():
                self._manual_empty_page_blocks.append(last_block)
        self._mark_legacy_auto_page_breaks()
        self._do_check_auto_overflow()
        self._update_card_geometry()
        self.set_saved_status("Saved")

    def get_title(self) -> str:
        t = self.title_input.text().strip()
        if t and t.lower() not in ("untitled document", "untitled note"):
            return t
        first_line = self.text_edit.toPlainText().strip().split("\n")[0].strip()
        if first_line:
            clean = first_line.lstrip("#*-•123456789. ")[:50].strip()
            if clean:
                return clean
        return "Untitled Note"

    def get_html(self) -> str:
        # Pagination is derived from content and should not become a permanent
        # hard break in saved HTML. Explicit user page breaks remain intact.
        doc = self.text_edit.document().clone()
        block = doc.begin()
        while block.isValid():
            next_block = block.next()
            fmt = block.blockFormat()
            if fmt.property(AUTO_PAGE_BREAK_PROPERTY):
                joins_split = bool(fmt.property(AUTO_PAGE_BREAK_SPLIT_PROPERTY))
                policy = QTextFormat.PageBreakFlag(
                    fmt.pageBreakPolicy().value &
                    ~QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore.value
                )
                fmt.setPageBreakPolicy(policy)
                original_margin = fmt.property(AUTO_PAGE_BREAK_MARGIN_PROPERTY)
                fmt.setTopMargin(float(original_margin or 0.0))
                fmt.clearProperty(AUTO_PAGE_BREAK_PROPERTY)
                fmt.clearProperty(AUTO_PAGE_BREAK_SPLIT_PROPERTY)
                fmt.clearProperty(AUTO_PAGE_BREAK_MARGIN_PROPERTY)
                cursor = QTextCursor(block)
                cursor.setBlockFormat(fmt)
                if joins_split:
                    cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                    cursor.deletePreviousChar()
            block = next_block
        return doc.toHtml()

    def get_plain_text(self) -> str:
        return self.text_edit.toPlainText()

    def get_selected_text(self) -> str:
        cursor = self.text_edit.textCursor()
        return cursor.selectedText()

    def insert_text(self, text: str):
        cursor = self.text_edit.textCursor()
        cursor.insertText(text)
        self.text_edit.setTextCursor(cursor)

    def insert_html(self, html: str):
        cursor = self.text_edit.textCursor()
        cursor.insertHtml(sanitize_rich_html(html))
        self.text_edit.setTextCursor(cursor)

    def append_text(self, text: str):
        cursor = self.text_edit.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText("\n" + text)
        self.text_edit.setTextCursor(cursor)

    def set_saved_status(self, text: str = "Saved"):
        tokens = get_tokens(self._current_theme)
        if text.startswith("Saved"):
            self.lbl_status.setText(f"✓  {text}")
            self.lbl_status.setStyleSheet(f"color: {tokens.success}; font-size: 11px; font-weight: 500;")
        else:
            self.lbl_status.setText(text)
            self.lbl_status.setStyleSheet(f"color: {tokens.warning}; font-size: 11px;")

    def get_document(self) -> QTextDocument:
        return self.text_edit.document()
