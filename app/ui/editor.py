import html
import re
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit,
    QScrollArea, QLabel, QFrame, QPushButton, QToolButton, QMenu,
    QSlider, QGraphicsDropShadowEffect, QApplication
)
from PyQt6.QtCore import pyqtSignal, Qt, QTimer, QPoint, QUrl, QSize
from PyQt6.QtGui import (
    QTextOption, QTextDocument, QKeyEvent, QMouseEvent, QWheelEvent,
    QTextCharFormat, QFont, QCursor, QColor, QDesktopServices, QResizeEvent
)
from app.config import config
from app.ui.canvas import DottedCanvasWidget
from app.ui.link_dialog import FloatingLinkPreview, InsertHyperlinkDialog
from app.ui.color_palette import ColorPaletteMenu
from app.ui.icons import get_fa_icon, create_color_bar_icon
from app.ui.style import get_tokens


def format_ai_text_to_html(raw: str) -> str:
    """Converts markdown bold/italic syntax and linebreaks to clean rich HTML."""
    s = html.escape(raw)
    s = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'__(.*?)__', r'<b>\1</b>', s)
    s = re.sub(r'(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)', r'<i>\1</i>', s)
    s = s.replace('\n', '<br/>')
    return s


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

        # Authentic floating elevation shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(14)
        shadow.setXOffset(0)
        shadow.setYOffset(3)
        shadow.setColor(QColor(0, 0, 0, 50))
        self.setGraphicsEffect(shadow)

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

        self.selectionChanged.connect(self._on_selection_changed)
        self.cursorPositionChanged.connect(self._check_cursor_link)

    def _on_selection_changed(self):
        cursor = self.textCursor()
        if cursor.hasSelection() and cursor.selectedText().strip():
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
        if fmt.isAnchor() and fmt.anchorHref():
            rect = self.cursorRect(cursor)
            self.link_preview.show_preview(fmt.anchorHref(), rect.x(), rect.y())
        else:
            if not self.link_preview.underMouse():
                self.link_preview.hide()

    def _remove_current_link(self):
        cursor = self.textCursor()
        cursor.select(cursor.SelectionType.WordUnderCursor)
        fmt = cursor.charFormat()
        fmt.setAnchor(False)
        fmt.setAnchorHref("")
        fmt.setForeground(QColor("#1e293b"))
        fmt.setFontUnderline(False)
        cursor.mergeCharFormat(fmt)
        self.link_preview.hide()

    def mousePressEvent(self, event: QMouseEvent):
        # Open link on Ctrl + Click (safe schemes only)
        if event.button() == Qt.MouseButton.LeftButton and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            anchor = self.anchorAt(event.pos())
            if anchor:
                url = QUrl(anchor)
                if url.scheme().lower() in ("http", "https", "mailto"):
                    QDesktopServices.openUrl(url)
                event.accept()
                return
        super().mousePressEvent(event)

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
            if not display_text or not url:
                return
            safe_href = html.escape(url, quote=True)
            safe_text = html.escape(display_text)
            markup = (
                f'<a href="{safe_href}" style="color: #4f46e5; text-decoration: underline;">{safe_text}</a>'
            )
            cursor.insertHtml(markup)

    def wheelEvent(self, event: QWheelEvent):
        # Ctrl + Mouse Wheel for smooth page zoom
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in_requested.emit()
            elif delta < 0:
                self.zoom_out_requested.emit()
            event.accept()
            return

        # Normal mouse wheel: Scroll the paper desk smoothly
        delta = event.angleDelta().y()
        if delta != 0:
            # If text_edit itself has an active inner scrollbar that can scroll, use it
            v_bar = self.verticalScrollBar()
            if v_bar and v_bar.maximum() > 0:
                val = v_bar.value()
                max_val = v_bar.maximum()
                if (delta > 0 and val > 0) or (delta < 0 and val < max_val):
                    super().wheelEvent(event)
                    return

            # Otherwise, scroll the outer paper desk
            parent = self.parent()
            while parent is not None:
                if isinstance(parent, QScrollArea):
                    desk_vbar = parent.verticalScrollBar()
                    if desk_vbar and desk_vbar.maximum() > 0:
                        step = int((delta / 120.0) * 60)
                        desk_vbar.setValue(desk_vbar.value() - step)
                        event.accept()
                        return
                parent = parent.parent()

        super().wheelEvent(event)

    def keyPressEvent(self, event: QKeyEvent):
        # Keyboard zoom shortcuts: Ctrl++, Ctrl+=, Ctrl+-, Ctrl+0
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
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

    def contextMenuEvent(self, event):
        menu = self.createStandardContextMenu()
        menu.addSeparator()

        cursor = self.textCursor()
        selected = cursor.selectedText().strip()

        # Link Action
        act_link = menu.addAction("🔗 Insert Hyperlink (Ctrl+L)")
        act_link.triggered.connect(self._on_bubble_link_clicked)
        menu.addSeparator()

        # AI Submenu
        ai_menu = QMenu("✨ AI Writing Tools", self)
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


class DocumentScrollArea(QScrollArea):
    """Word-like document desk canvas supporting Ctrl+Wheel zooming anywhere."""

    zoom_in_requested = pyqtSignal()
    zoom_out_requested = pyqtSignal()
    resized = pyqtSignal()

    def resizeEvent(self, event: QResizeEvent):
        super().resizeEvent(event)
        self.resized.emit()

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in_requested.emit()
            elif delta < 0:
                self.zoom_out_requested.emit()
            event.accept()
            return
        super().wheelEvent(event)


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
        self.current_zoom = 100
        self.current_zoom_step = 0
        self._suspend_modified = False
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Scroll area acting as the desk (with Ctrl+Wheel zoom)
        self.scroll_area = DocumentScrollArea()
        self.scroll_area.setObjectName("documentScrollArea")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.zoom_in_requested.connect(self.zoom_in)
        self.scroll_area.zoom_out_requested.connect(self.zoom_out)
        self.scroll_area.resized.connect(self._on_viewport_resized)

        # Dotted Canvas Desk Background
        self.page_container = DottedCanvasWidget()
        self.page_container.setObjectName("pageContainer")
        container_layout = QVBoxLayout(self.page_container)
        container_layout.setContentsMargins(0, 20, 0, 60)
        container_layout.setSpacing(0)

        # Centered horizontal row with balanced stretches on both sides
        # Guarantees the paper zooms symmetrically from both sides
        self.page_row = QHBoxLayout()
        self.page_row.setContentsMargins(40, 0, 40, 0)
        self.page_row.setSpacing(0)

        # The Pure White Paper Card (A4 / A5)
        self.page_card = QFrame()
        self.page_card.setObjectName("pageCard")
        self.page_card.setStyleSheet("""
            QFrame#pageCard {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
            }
        """)

        shadow = QGraphicsDropShadowEffect(self.page_card)
        shadow.setBlurRadius(28)
        shadow.setXOffset(0)
        shadow.setYOffset(8)
        shadow.setColor(QColor(15, 23, 42, 50))
        self.page_card.setGraphicsEffect(shadow)

        self.card_layout = QVBoxLayout(self.page_card)
        self.card_layout.setContentsMargins(36, 36, 36, 36) # Normal margins (25mm at 100% default)
        self.card_layout.setSpacing(14)

        # Title Input on White Paper
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Untitled document")
        self.title_input.setStyleSheet("""
            QLineEdit {
                font-size: 22px;
                font-weight: 700;
                color: #0f172a;
                background-color: transparent;
                border: none;
                border-bottom: 1px solid #e2e8f0;
                border-radius: 0px;
                padding: 4px 2px 10px 2px;
            }
            QLineEdit:focus {
                border-bottom: 2px solid #6366f1;
            }
        """)
        self.title_input.textChanged.connect(self._on_content_changed)
        self.card_layout.addWidget(self.title_input)

        # Rich Text Edit on White Paper
        self.text_edit = RichTextEditWithAI()
        self.text_edit.setObjectName("documentEditor")
        self.text_edit.setAcceptRichText(True)
        self.text_edit.setWordWrapMode(QTextOption.WrapMode.WordWrap)
        self.text_edit.setFrameShape(QFrame.Shape.NoFrame)
        self.text_edit.setStyleSheet("""
            QTextEdit#documentEditor {
                background-color: #ffffff;
                color: #1e293b;
                border: none;
                border-radius: 0px;
                selection-background-color: #c7d2fe;
                selection-color: #1e1b4b;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11pt;
            }
            QScrollBar:vertical {
                background-color: #ffffff;
                width: 8px;
                margin: 0px;
                border: none;
            }
            QScrollBar::handle:vertical {
                background-color: #cbd5e1;
                min-height: 24px;
                border-radius: 4px;
                margin: 1px;
                border: none;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #94a3b8;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background-color: #ffffff;
                border: none;
            }
        """)
        self.text_edit.textChanged.connect(self._on_content_changed)
        self.text_edit.textChanged.connect(self._adjust_editor_height)
        self.text_edit.currentCharFormatChanged.connect(lambda _fmt: self._update_cursor_context())
        self.text_edit.cursorPositionChanged.connect(self._update_cursor_context)
        self.text_edit.ai_requested.connect(self.ai_requested.emit)
        self.text_edit.ai_preset_requested.connect(self.ai_preset_requested.emit)
        self.text_edit.zoom_in_requested.connect(self.zoom_in)
        self.text_edit.zoom_out_requested.connect(self.zoom_out)
        self.text_edit.zoom_reset_requested.connect(self.reset_zoom)
        self.card_layout.addWidget(self.text_edit)

        # Add balanced horizontal stretches around the paper card
        self.page_row.addStretch(1)
        self.page_row.addWidget(self.page_card)
        self.page_row.addStretch(1)

        container_layout.addLayout(self.page_row)
        self.scroll_area.setWidget(self.page_container)
        main_layout.addWidget(self.scroll_area)

        # Bottom Info Bar (Word count, Page info, Save status, Zoom controls)
        self.info_bar = QWidget()
        self.info_bar.setObjectName("editorInfoBar")
        self.info_bar.setFixedHeight(34)
        info_layout = QHBoxLayout(self.info_bar)
        info_layout.setContentsMargins(16, 0, 16, 0)

        self.lbl_stats = QLabel("0 words  |  0 characters")
        info_layout.addWidget(self.lbl_stats)

        info_layout.addStretch()

        self.lbl_page_info = QLabel("A4  |  Normal Margins")
        info_layout.addWidget(self.lbl_page_info)

        self.lbl_status = QLabel("Saved")
        info_layout.addWidget(self.lbl_status)

        # Separator
        self.sep = QFrame()
        self.sep.setFrameShape(QFrame.Shape.VLine)
        info_layout.addWidget(self.sep)

        # Zoom Controls (Word-style: Perfect 24x24 Squares)
        self.btn_zoom_out = QToolButton()
        self.btn_zoom_out.setFixedSize(24, 24)
        self.btn_zoom_out.setText("−")
        self.btn_zoom_out.setToolTip("Zoom Out (Ctrl+-)")
        self.btn_zoom_out.clicked.connect(self.zoom_out)
        info_layout.addWidget(self.btn_zoom_out)

        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(85)
        self.zoom_slider.setToolTip("Zoom Slider (50% - 200%)")
        self.zoom_slider.valueChanged.connect(self._on_slider_zoom_changed)
        info_layout.addWidget(self.zoom_slider)

        self.btn_zoom_in = QToolButton()
        self.btn_zoom_in.setFixedSize(24, 24)
        self.btn_zoom_in.setText("+")
        self.btn_zoom_in.setToolTip("Zoom In (Ctrl++)")
        self.btn_zoom_in.clicked.connect(self.zoom_in)
        info_layout.addWidget(self.btn_zoom_in)

        # Clickable Zoom Percentage Button (with preset popup menu)
        self.btn_zoom_pct = QPushButton("100%")
        self.btn_zoom_pct.setFixedWidth(52)
        self.btn_zoom_pct.setFixedHeight(24)
        self.btn_zoom_pct.setToolTip("Click for Zoom Presets or Reset (Ctrl+0)")
        self.zoom_menu = QMenu(self)
        self._build_zoom_menu()
        self.btn_zoom_pct.setMenu(self.zoom_menu)
        info_layout.addWidget(self.btn_zoom_pct)

        main_layout.addWidget(self.info_bar)

        # Initialize paper layout and symmetrical zoom geometry
        self._apply_zoom_layout()
        self.set_theme(config.get("theme", "dark"))

    def set_theme(self, theme: str):
        """Propagates theme changes to canvas, bubble, and info bar using design tokens."""
        self._current_theme = theme
        if hasattr(self, "page_container"):
            self.page_container.set_theme(theme)
        if hasattr(self.text_edit, "bubble"):
            self.text_edit.bubble.set_theme(theme)
        tokens = get_tokens(theme)
        self.info_bar.setStyleSheet(f"""
            QWidget#editorInfoBar {{
                background-color: {tokens.bg_surface};
                border-top: 1px solid {tokens.border_medium};
            }}
        """)
        self.lbl_stats.setStyleSheet(f"color: {tokens.text_muted}; font-size: 11px; background: transparent;")
        self.lbl_page_info.setStyleSheet(f"color: {tokens.text_muted}; font-size: 11px; margin-right: 14px; background: transparent;")
        self.lbl_status.setStyleSheet(f"color: {tokens.success}; font-size: 11px; font-weight: 500; background: transparent;")
        self.sep.setStyleSheet(f"background-color: {tokens.border_medium}; margin: 4px 8px; border: none;")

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
        """)

    def apply_theme(self, theme: str):
        self.set_theme(theme)

    # --- Zoom Controls & Scaling Handlers ---
    def zoom_in(self):
        levels = [50, 75, 90, 100, 110, 125, 150, 175, 200]
        for lvl in levels:
            if lvl > self.current_zoom:
                self.set_zoom(lvl)
                return
        self.set_zoom(min(200, self.current_zoom + 10))

    def zoom_out(self):
        levels = [50, 75, 90, 100, 110, 125, 150, 175, 200]
        for lvl in reversed(levels):
            if lvl < self.current_zoom:
                self.set_zoom(lvl)
                return
        self.set_zoom(max(50, self.current_zoom - 10))

    def reset_zoom(self):
        self.set_zoom(100)

    def set_zoom(self, percent: int):
        percent = max(50, min(200, percent))
        if self.current_zoom == percent:
            return

        old_step = self.current_zoom_step
        new_step = self._get_zoom_step_for_percent(percent)
        step_diff = new_step - old_step

        if step_diff > 0:
            self.text_edit.zoomIn(step_diff)
        elif step_diff < 0:
            self.text_edit.zoomOut(abs(step_diff))

        self.current_zoom = percent
        self.current_zoom_step = new_step

        self._apply_zoom_layout()
        self.zoom_changed.emit(self.current_zoom)

    def _get_zoom_step_for_percent(self, percent: int) -> int:
        if percent <= 50:
            return -4
        elif percent <= 75:
            return -2
        elif percent <= 90:
            return -1
        elif percent == 100:
            return 0
        elif percent <= 110:
            return 1
        elif percent <= 125:
            return 2
        elif percent <= 150:
            return 4
        elif percent <= 175:
            return 6
        else:
            return 8

    def _on_slider_zoom_changed(self, value: int):
        rounded = int(round(value / 5.0) * 5)
        self.set_zoom(rounded)

    def _apply_zoom_layout(self):
        old_width = self.page_card.width() if hasattr(self, "page_card") and self.page_card.width() > 0 else 0
        factor = self.current_zoom / 100.0

        # Recalibrated base dimensions where 100% zoom = comfortable 75% scale
        # Use the real page size at 96 DPI so 100% zoom and millimetre margins
        # behave like a familiar word processor.
        base_width = 559 if self.current_page_size == "A5" else 794
        scaled_width = int(base_width * factor)
        self.page_card.setFixedWidth(scaled_width)

        top_mm, bottom_mm, left_mm, right_mm = self.current_margins_mm
        px_per_mm = 96 / 25.4
        left_px = max(10, int(left_mm * px_per_mm * factor))
        top_px = max(10, int(top_mm * px_per_mm * factor))
        right_px = max(10, int(right_mm * px_per_mm * factor))
        bottom_px = max(10, int(bottom_mm * px_per_mm * factor))
        self.card_layout.setContentsMargins(left_px, top_px, right_px, bottom_px)
        self._adjust_editor_height()

        title_font_size = max(16, int(27 * factor))
        self.title_input.setStyleSheet(f"""
            QLineEdit {{
                font-size: {title_font_size}px;
                font-weight: 700;
                color: #0f172a;
                background-color: transparent;
                border: none;
                border-radius: 0px;
                padding: 2px 0 10px 0;
            }}
            QLineEdit:focus {{
                border-bottom: 2px solid #6366f1;
            }}
        """)

        if hasattr(self, "zoom_slider") and self.zoom_slider.value() != self.current_zoom:
            self.zoom_slider.blockSignals(True)
            self.zoom_slider.setValue(self.current_zoom)
            self.zoom_slider.blockSignals(False)

        if hasattr(self, "btn_zoom_pct"):
            self.btn_zoom_pct.setText(f"{self.current_zoom}%")

        # Keep canvas desk wide enough for paper plus 40px margins on both sides
        min_canvas_w = scaled_width + 80
        if hasattr(self, "page_container"):
            self.page_container.setMinimumWidth(min_canvas_w)

        # Maintain symmetrical horizontal zoom centering
        self._center_scroll_symmetrically(old_width, scaled_width)

    def _center_scroll_symmetrically(self, old_width: int, new_width: int):
        if not hasattr(self, "scroll_area") or not self.scroll_area.viewport():
            return

        v_w = self.scroll_area.viewport().width()
        min_canvas_w = new_width + 80

        if min_canvas_w > v_w:
            h_bar = self.scroll_area.horizontalScrollBar()
            old_canvas_w = (old_width + 80) if old_width > 0 else min_canvas_w
            old_center = int((old_canvas_w - v_w) / 2) if old_canvas_w > v_w else 0
            user_offset = (h_bar.value() - old_center) if (old_canvas_w > v_w and h_bar.maximum() > 0) else 0
            target_scroll = max(0, int((min_canvas_w - v_w) / 2) + user_offset)

            if h_bar.maximum() > 0:
                h_bar.setValue(min(h_bar.maximum(), target_scroll))

            def _apply_after_layout():
                if hasattr(self, "scroll_area") and self.scroll_area.viewport():
                    h = self.scroll_area.horizontalScrollBar()
                    h.setValue(min(h.maximum(), target_scroll))

            QTimer.singleShot(0, _apply_after_layout)
        else:
            QTimer.singleShot(0, lambda: self.scroll_area.horizontalScrollBar().setValue(0))

    def _on_viewport_resized(self):
        if not hasattr(self, "scroll_area") or not self.scroll_area.viewport():
            return
        v_w = self.scroll_area.viewport().width()
        scaled_width = self.page_card.width() if hasattr(self, "page_card") else 630
        min_canvas_w = scaled_width + 80
        if min_canvas_w > v_w:
            h_bar = self.scroll_area.horizontalScrollBar()
            target_scroll = max(0, min(h_bar.maximum(), int((min_canvas_w - v_w) / 2)))
            h_bar.setValue(target_scroll)
        else:
            self.scroll_area.horizontalScrollBar().setValue(0)

    def resizeEvent(self, event: QResizeEvent):
        super().resizeEvent(event)
        self._on_viewport_resized()

    def _adjust_editor_height(self):
        if not hasattr(self, "text_edit") or not hasattr(self, "page_card"):
            return
        factor = self.current_zoom / 100.0
        base_page_h = 794 if self.current_page_size == "A5" else 1123
        scaled_page_h = int(base_page_h * factor)
        margins = self.card_layout.contentsMargins()
        fixed_content = (
            margins.top() + margins.bottom()
            + self.title_input.sizeHint().height()
            + self.card_layout.spacing() + 40
        )
        min_editor_h = max(int(280 * factor), scaled_page_h - fixed_content)

        # Dynamically expand editor height when document text exceeds single page
        doc_h = int(self.text_edit.document().size().height()) if self.text_edit.document() else 0
        target_h = max(min_editor_h, doc_h + 36)
        self.text_edit.setMinimumHeight(target_h)

    def _build_zoom_menu(self):
        self.zoom_menu.clear()
        presets = [50, 75, 90, 100, 110, 125, 150, 175, 200]
        for p in presets:
            label = f"{p}%" + (" (Default)" if p == 100 else "")
            action = self.zoom_menu.addAction(label)
            action.triggered.connect(lambda checked=False, val=p: self.set_zoom(val))

    # --- Page Size & Margins Handlers ---
    def set_page_size(self, size_name: str):
        self.current_page_size = size_name
        self._apply_zoom_layout()
        self._update_page_info()

    def set_margins(self, top_mm: int, bottom_mm: int, left_mm: int, right_mm: int):
        self.current_margins_mm = (top_mm, bottom_mm, left_mm, right_mm)
        self._apply_zoom_layout()
        self._update_page_info()

    def _update_page_info(self):
        t, b, l, r = self.current_margins_mm
        margin_label = "Normal" if l == 25 else ("Narrow" if l == 13 else ("Wide" if l == 50 else f"{l}mm"))
        self.lbl_page_info.setText(f"{self.current_page_size}  |  {margin_label} Margins")

    def _trigger_copilot(self):
        cursor = self.text_edit.textCursor()
        selected = cursor.selectedText()
        surrounding = self.text_edit.toPlainText()
        self.ai_requested.emit(selected, surrounding)

    def _on_content_changed(self):
        self._update_stats()
        self.lbl_status.setText("Unsaved changes...")
        self.lbl_status.setStyleSheet("color: #f59e0b; font-size: 11px;")
        self.note_modified.emit()

    def _update_stats(self):
        text = self.text_edit.toPlainText().strip()
        words = len(text.split()) if text else 0
        chars = len(text)
        self.lbl_stats.setText(f"{words} words  |  {chars} characters")

    def _update_cursor_context(self):
        cursor = self.text_edit.textCursor()
        table = cursor.currentTable()
        if table is not None:
            cell = cursor.currentTableCell()
            if cell.isValid():
                self.lbl_page_info.setText(f"Table  |  Row {cell.row() + 1}, column {cell.column() + 1}")
                return
        self._update_page_info()

    def set_content(self, title: str, html_content: str):
        self.blockSignals(True)
        self.title_input.setText(title)
        self.text_edit.setHtml(html_content)
        if self.current_zoom_step != 0:
            self.text_edit.zoomIn(self.current_zoom_step)
        self._update_stats()
        self._adjust_editor_height()
        self.set_saved_status("Saved")
        self.blockSignals(False)

    def get_title(self) -> str:
        return self.title_input.text().strip() or "Untitled Document"

    def get_html(self) -> str:
        if self.current_zoom_step != 0:
            self.text_edit.zoomOut(self.current_zoom_step)
            html = self.text_edit.toHtml()
            self.text_edit.zoomIn(self.current_zoom_step)
            return html
        return self.text_edit.toHtml()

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
        cursor.insertHtml(html)
        self.text_edit.setTextCursor(cursor)

    def append_text(self, text: str):
        cursor = self.text_edit.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText("\n" + text)
        self.text_edit.setTextCursor(cursor)

    def set_saved_status(self, text: str = "Saved"):
        self.lbl_status.setText(text)
        if text.startswith("Saved"):
            self.lbl_status.setStyleSheet("color: #10b981; font-size: 11px; font-weight: 500;")
        else:
            self.lbl_status.setStyleSheet("color: #f59e0b; font-size: 11px;")

    def get_document(self) -> QTextDocument:
        return self.text_edit.document()
