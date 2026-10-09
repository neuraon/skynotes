import html
import re
from datetime import datetime
from PyQt6.QtWidgets import (
    QToolBar, QToolButton, QComboBox, QFontComboBox,
    QWidget, QHBoxLayout, QVBoxLayout, QGridLayout, QLabel, QFrame, QMenu,
    QStylePainter, QStyleOptionComboBox, QStyle, QWidgetAction, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QObject, QPoint
from PyQt6.QtGui import (
    QFont, QTextCharFormat, QTextCursor, QTextListFormat, QPainter,
    QTextBlockFormat, QColor, QIcon, QAction
)
from app.ui.link_dialog import InsertHyperlinkDialog
from app.ui.borders import CustomMarginsDialog
from app.ui.color_palette import ColorPaletteMenu
from app.ui.icons import get_fa_icon, get_list_icon, get_line_spacing_icon, get_text_case_icon, create_color_bar_icon
from app.ui.font_text_widget import FontTextInputWidget
from app.ui.style import get_tokens
from app.config import config
from app.core.rich_text_security import insert_safe_link


class ElidedComboBox(QComboBox):
    """QComboBox that safely elides overflowing text with '...' so text never overlaps the arrow."""

    def paintEvent(self, event):
        painter = QStylePainter(self)
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        avail = max(10, self.width() - 26)
        opt.currentText = opt.fontMetrics.elidedText(opt.currentText, Qt.TextElideMode.ElideRight, avail)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, opt)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, opt)


class ElidedFontComboBox(QFontComboBox):
    """QFontComboBox that safely elides overflowing font names with '...' so text never overlaps the arrow."""

    def paintEvent(self, event):
        painter = QStylePainter(self)
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        avail = max(10, self.width() - 26)
        opt.currentText = opt.fontMetrics.elidedText(opt.currentText, Qt.TextElideMode.ElideRight, avail)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, opt)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, opt)


class FontSizeComboBox(QComboBox):
    """Editable size picker with the same crisp chevron used by the font picker."""

    def paintEvent(self, event):
        painter = QStylePainter(self)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)

        chevron = get_fa_icon("chevron_down", config.get("theme", "dark"), 9, custom_color="#0ea5e9")
        pixmap = chevron.pixmap(QSize(9, 9))
        painter.drawPixmap(self.width() - 18, (self.height() - 9) // 2, pixmap)


class PageSettingsComboBox(QComboBox):
    """Page-size and margin picker with a crisp, theme-aware chevron icon."""

    def paintEvent(self, event):
        painter = QStylePainter(self)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)

        theme = config.get("theme", "dark")
        color = get_tokens(theme).text_secondary
        chevron = get_fa_icon("chevron_down", theme, 10, custom_color=color)
        painter.drawPixmap(self.width() - 19, (self.height() - 10) // 2, chevron.pixmap(10, 10))


class FontSizeWidget(QWidget):
    """Clean single-row font size control (height 30px) with perfect square 30x30 stepper buttons."""

    size_changed = pyqtSignal(str)
    grow_clicked = pyqtSignal()
    shrink_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("fontSizeWidget")
        self.setFixedHeight(30)
        self._init_ui()

    def _init_ui(self):
        hbox = QHBoxLayout(self)
        hbox.setContentsMargins(2, 2, 2, 2)
        hbox.setSpacing(2)

        # Font Size Dropdown / Input clearly showing the number
        self.size_combo = FontSizeComboBox()
        self.size_combo.setObjectName("fontSizeSpinBox")
        self.size_combo.setEditable(True)
        if self.size_combo.lineEdit():
            self.size_combo.lineEdit().setAlignment(Qt.AlignmentFlag.AlignCenter)
        sizes = [8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 26, 28, 36, 48, 72]
        for s in sizes:
            self.size_combo.addItem(str(s))
        self.size_combo.setCurrentText("12")
        self.size_combo.setFixedWidth(68)
        self.size_combo.setFixedHeight(26)
        self.size_combo.setMaxVisibleItems(12)
        self.size_combo.setToolTip("Font Size (pt)")
        if self.size_combo.view():
            self.size_combo.view().setMinimumWidth(92)
            self.size_combo.view().setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.size_combo.currentTextChanged.connect(self._on_text_changed)
        hbox.addWidget(self.size_combo)

        # Grow & Shrink: Perfect 30x30 square buttons
        self.btn_big = QToolButton()
        self.btn_big.setObjectName("btnFontBig")
        self.btn_big.setText("A+")
        self.btn_big.setToolTip("Make Font Bigger (Grow Size)")
        self.btn_big.setFixedSize(26, 26)
        self.btn_big.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_big.clicked.connect(self.grow_clicked.emit)
        hbox.addWidget(self.btn_big)

        self.btn_small = QToolButton()
        self.btn_small.setObjectName("btnFontSmall")
        self.btn_small.setText("A−")
        self.btn_small.setToolTip("Make Font Smaller (Shrink Size)")
        self.btn_small.setFixedSize(26, 26)
        self.btn_small.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_small.clicked.connect(self.shrink_clicked.emit)
        hbox.addWidget(self.btn_small)

    def _on_text_changed(self, text: str):
        cleaned = text.strip()
        if cleaned:
            self.size_changed.emit(cleaned)

    def current_size_text(self) -> str:
        return self.size_combo.currentText().strip()

    def set_size_text(self, text: str):
        self.size_combo.blockSignals(True)
        self.size_combo.setCurrentText(str(text))
        if self.size_combo.lineEdit():
            self.size_combo.lineEdit().setText(str(text))
        self.size_combo.blockSignals(False)


class SegmentedGroupWidget(QFrame):
    """Horizontal connected group of perfect 30x30 square buttons."""

    def __init__(self, buttons, parent=None):
        super().__init__(parent)
        self.setProperty("class", "segmentedGroup")
        self.setFixedHeight(30)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(1)
        for btn in buttons:
            btn.setFixedSize(28, 28)
            btn.setProperty("class", "squareToolBtn")
            layout.addWidget(btn)


class FormattingSquareWidget(SegmentedGroupWidget):
    """Connected segmented group of 4 perfect 30x30 square buttons: B, I, U, S."""

    def __init__(self, bold_btn: QToolButton, italic_btn: QToolButton,
                 underline_btn: QToolButton, strike_btn: QToolButton, parent=None):
        super().__init__([bold_btn, italic_btn, underline_btn, strike_btn], parent)


class AlignmentSquareWidget(SegmentedGroupWidget):
    """Connected segmented group of 4 perfect 30x30 square buttons: Left, Center, Right, Justify."""

    def __init__(self, left_btn: QToolButton, center_btn: QToolButton,
                 right_btn: QToolButton, justify_btn: QToolButton, parent=None):
        super().__init__([left_btn, center_btn, right_btn, justify_btn], parent)


class ListSquareWidget(SegmentedGroupWidget):
    """Connected segmented group of 4 perfect 30x30 square buttons: Bullet, Numbered, Checklist, Alpha."""

    def __init__(self, bullet_btn: QToolButton, numbered_btn: QToolButton,
                 checklist_btn: QToolButton, alpha_btn: QToolButton, parent=None):
        super().__init__([bullet_btn, numbered_btn, checklist_btn, alpha_btn], parent)


class RibbonBar(QToolBar):
    """Word-style rich text formatting ribbon and layout toolbar with 100-color palette."""

    page_size_changed = pyqtSignal(str)              # "A4" or "A5"
    pages_requested = pyqtSignal()
    margins_changed = pyqtSignal(int, int, int, int) # top, bottom, left, right in mm
    page_border_requested = pyqtSignal()
    insert_link_requested = pyqtSignal()
    toggle_sidebar_clicked = pyqtSignal()
    toggle_ai_clicked = pyqtSignal()
    zoom_changed = pyqtSignal(int)
    fit_width_requested = pyqtSignal()
    fit_page_requested = pyqtSignal()

    def __init__(self, editor, parent=None):
        super().__init__("Formatting Ribbon", parent)
        self.editor = editor
        self.current_text_color = QColor("#1e293b")
        self.current_highlight_color = QColor(0, 0, 0, 0)
        self._current_theme = config.get("theme", "dark")
        self.setMovable(False)
        self.setFloatable(False)
        self.setObjectName("ribbonBar")
        self._init_ui()

    def _init_ui(self):
        # 0. Sidebar Toggle Button
        self.btn_toggle_sidebar = QToolButton()
        self.btn_toggle_sidebar.setText("Notes")
        self.btn_toggle_sidebar.setFixedHeight(32)
        self.btn_toggle_sidebar.setCheckable(True)
        self.btn_toggle_sidebar.setChecked(True)
        self.btn_toggle_sidebar.setToolTip("Toggle Notes Sidebar (Ctrl+Shift+S)")
        self.btn_toggle_sidebar.clicked.connect(self.toggle_sidebar_clicked.emit)
        self.addWidget(self.btn_toggle_sidebar)

        self.addSeparator()

        # 1. Document History (Undo / Redo): Perfect 30x30 Squares
        self.btn_undo = QToolButton()
        self.btn_undo.setObjectName("btnUndo")
        self.btn_undo.setProperty("class", "squareToolBtn")
        self.btn_undo.setFixedSize(30, 30)
        self.btn_undo.setText("")
        self.btn_undo.setToolTip("Undo (Ctrl+Z)")
        self.btn_undo.clicked.connect(self.editor.undo)
        self.btn_undo.setEnabled(False)
        self.editor.undoAvailable.connect(self.btn_undo.setEnabled)
        self.addWidget(self.btn_undo)

        self.btn_redo = QToolButton()
        self.btn_redo.setObjectName("btnRedo")
        self.btn_redo.setProperty("class", "squareToolBtn")
        self.btn_redo.setFixedSize(30, 30)
        self.btn_redo.setText("")
        self.btn_redo.setToolTip("Redo (Ctrl+Y)")
        self.btn_redo.clicked.connect(self.editor.redo)
        self.btn_redo.setEnabled(False)
        self.editor.redoAvailable.connect(self.btn_redo.setEnabled)
        self.addWidget(self.btn_redo)

        self.addSeparator()

        # 2. Font Family Picker
        self.quick_text_widget = FontTextInputWidget(
            current_font="Segoe UI",
            theme=config.get("theme", "dark"),
            parent=self
        )
        self.quick_text_widget.set_editor(self.editor)
        self.quick_text_widget.font_changed.connect(lambda f: self._set_font_family(QFont(f, 10)))
        self.addWidget(self.quick_text_widget)
        self.font_family_combo = self.quick_text_widget

        # 3. Font Size UI (Single-row height 30px with 30x30 square buttons)
        self.font_size_widget = FontSizeWidget(self)
        self.font_size_combo = self.font_size_widget.size_combo
        self.font_size_widget.size_changed.connect(self._set_font_size)
        self.font_size_widget.grow_clicked.connect(self._grow_font)
        self.font_size_widget.shrink_clicked.connect(self._shrink_font)
        self.btn_grow_font = self.font_size_widget.btn_big
        self.btn_shrink_font = self.font_size_widget.btn_small
        self.addWidget(self.font_size_widget)

        self.addSeparator()

        # 4. Core Text Formatting in Connected Segmented Group (each 30x30 square)
        self.btn_bold = QToolButton()
        self.btn_bold.setObjectName("btnSquareB")
        self.btn_bold.setProperty("class", "squareToolBtn")
        self.btn_bold.setText("B")
        self.btn_bold.setCheckable(True)
        self.btn_bold.setFixedSize(30, 30)
        self.btn_bold.setToolTip("Bold (Ctrl+B)")
        self.btn_bold.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_bold.clicked.connect(self._toggle_bold)

        self.btn_italic = QToolButton()
        self.btn_italic.setObjectName("btnSquareI")
        self.btn_italic.setProperty("class", "squareToolBtn")
        self.btn_italic.setText("I")
        self.btn_italic.setCheckable(True)
        self.btn_italic.setFixedSize(30, 30)
        self.btn_italic.setToolTip("Italic (Ctrl+I)")
        self.btn_italic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_italic.clicked.connect(self._toggle_italic)

        self.btn_underline = QToolButton()
        self.btn_underline.setObjectName("btnSquareU")
        self.btn_underline.setProperty("class", "squareToolBtn")
        self.btn_underline.setText("U")
        self.btn_underline.setCheckable(True)
        self.btn_underline.setFixedSize(30, 30)
        self.btn_underline.setToolTip("Underline (Ctrl+U)")
        self.btn_underline.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_underline.clicked.connect(self._toggle_underline)

        self.btn_strike = QToolButton()
        self.btn_strike.setObjectName("btnSquareS")
        self.btn_strike.setProperty("class", "squareToolBtn")
        self.btn_strike.setText("S")
        self.btn_strike.setCheckable(True)
        self.btn_strike.setFixedSize(30, 30)
        self.btn_strike.setToolTip("Strikethrough")
        self.btn_strike.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_strike.clicked.connect(self._toggle_strikethrough)

        self.format_square_widget = FormattingSquareWidget(
            self.btn_bold, self.btn_italic, self.btn_underline, self.btn_strike, self
        )
        self.addWidget(self.format_square_widget)

        # Subscript & Superscript in connected segmented group (30x30 squares)
        self.btn_superscript = QToolButton()
        self.btn_superscript.setObjectName("btnScriptSuper")
        self.btn_superscript.setProperty("class", "squareToolBtn")
        self.btn_superscript.setText("X²")
        self.btn_superscript.setCheckable(True)
        self.btn_superscript.setFixedSize(30, 30)
        self.btn_superscript.setToolTip("Superscript")
        self.btn_superscript.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_superscript.clicked.connect(self._toggle_superscript)

        self.btn_subscript = QToolButton()
        self.btn_subscript.setObjectName("btnScriptSub")
        self.btn_subscript.setProperty("class", "squareToolBtn")
        self.btn_subscript.setText("X₂")
        self.btn_subscript.setCheckable(True)
        self.btn_subscript.setFixedSize(30, 30)
        self.btn_subscript.setToolTip("Subscript")
        self.btn_subscript.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_subscript.clicked.connect(self._toggle_subscript)

        self.script_widget = SegmentedGroupWidget([self.btn_superscript, self.btn_subscript], self)
        self.script_action = self.addWidget(self.script_widget)

        # Clear Formatting Button: Perfect 30x30 Square
        self.btn_clear_formatting = QToolButton()
        self.btn_clear_formatting.setObjectName("btnClearFormat")
        self.btn_clear_formatting.setProperty("class", "squareToolBtn")
        self.btn_clear_formatting.setText("T⃠")
        self.btn_clear_formatting.setToolTip("Clear Formatting (Reset font, styles & colors)")
        self.btn_clear_formatting.setFixedSize(30, 30)
        self.btn_clear_formatting.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_formatting.clicked.connect(self._clear_formatting)
        self.addWidget(self.btn_clear_formatting)

        # 6. 100-Color Palette Buttons: Perfect 30x30 Squares
        self.btn_color = QToolButton()
        self.btn_color.setObjectName("btnTextColor")
        self.btn_color.setProperty("class", "squareToolBtn")
        self.btn_color.setFixedSize(30, 30)
        self.btn_color.setToolTip("Text Color (100 Colors)")
        self.btn_color.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.text_color_menu = ColorPaletteMenu(mode="text", parent=self)
        self.text_color_menu.color_selected.connect(self._apply_text_color)
        self.btn_color.setMenu(self.text_color_menu)
        self.addWidget(self.btn_color)

        self.btn_highlight = QToolButton()
        self.btn_highlight.setObjectName("btnHighlightColor")
        self.btn_highlight.setProperty("class", "squareToolBtn")
        self.btn_highlight.setFixedSize(30, 30)
        self.btn_highlight.setToolTip("Highlight / Background Color (100 Colors)")
        self.btn_highlight.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.highlight_color_menu = ColorPaletteMenu(mode="highlight", parent=self)
        self.highlight_color_menu.color_selected.connect(self._apply_highlight_color)
        self.btn_highlight.setMenu(self.highlight_color_menu)
        self.addWidget(self.btn_highlight)

        self.addSeparator()

        # 7. Alignment in Connected Segmented Group (each 30x30 square)
        self.btn_align_left = QToolButton()
        self.btn_align_left.setObjectName("btnSquareAlignLeft")
        self.btn_align_left.setProperty("class", "squareToolBtn")
        self.btn_align_left.setText("⇤")
        self.btn_align_left.setCheckable(True)
        self.btn_align_left.setFixedSize(30, 30)
        self.btn_align_left.setToolTip("Align Left (Ctrl+L)")
        self.btn_align_left.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_align_left.clicked.connect(lambda: self._set_alignment(Qt.AlignmentFlag.AlignLeft))

        self.btn_align_center = QToolButton()
        self.btn_align_center.setObjectName("btnSquareAlignCenter")
        self.btn_align_center.setProperty("class", "squareToolBtn")
        self.btn_align_center.setText("≡")
        self.btn_align_center.setCheckable(True)
        self.btn_align_center.setFixedSize(30, 30)
        self.btn_align_center.setToolTip("Align Center (Ctrl+E)")
        self.btn_align_center.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_align_center.clicked.connect(lambda: self._set_alignment(Qt.AlignmentFlag.AlignHCenter))

        self.btn_align_right = QToolButton()
        self.btn_align_right.setObjectName("btnSquareAlignRight")
        self.btn_align_right.setProperty("class", "squareToolBtn")
        self.btn_align_right.setText("⇥")
        self.btn_align_right.setCheckable(True)
        self.btn_align_right.setFixedSize(30, 30)
        self.btn_align_right.setToolTip("Align Right (Ctrl+R)")
        self.btn_align_right.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_align_right.clicked.connect(lambda: self._set_alignment(Qt.AlignmentFlag.AlignRight))

        self.btn_align_justify = QToolButton()
        self.btn_align_justify.setObjectName("btnSquareAlignJustify")
        self.btn_align_justify.setProperty("class", "squareToolBtn")
        self.btn_align_justify.setText("≣")
        self.btn_align_justify.setCheckable(True)
        self.btn_align_justify.setFixedSize(30, 30)
        self.btn_align_justify.setToolTip("Justify (Ctrl+J)")
        self.btn_align_justify.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_align_justify.clicked.connect(lambda: self._set_alignment(Qt.AlignmentFlag.AlignJustify))

        self.align_square_widget = AlignmentSquareWidget(
            self.btn_align_left, self.btn_align_center, self.btn_align_right, self.btn_align_justify, self
        )
        self.addWidget(self.align_square_widget)

        # Indent & Outdent in connected segmented group (30x30 squares)
        self.btn_outdent = QToolButton()
        self.btn_outdent.setObjectName("btnOutdent")
        self.btn_outdent.setProperty("class", "squareToolBtn")
        self.btn_outdent.setText("«")
        self.btn_outdent.setFixedSize(30, 30)
        self.btn_outdent.setToolTip("Decrease Indent")
        self.btn_outdent.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_outdent.clicked.connect(self._outdent)

        self.btn_indent = QToolButton()
        self.btn_indent.setObjectName("btnIndent")
        self.btn_indent.setProperty("class", "squareToolBtn")
        self.btn_indent.setText("»")
        self.btn_indent.setFixedSize(30, 30)
        self.btn_indent.setToolTip("Increase Indent")
        self.btn_indent.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_indent.clicked.connect(self._indent)

        self.indent_widget = SegmentedGroupWidget([self.btn_outdent, self.btn_indent], self)
        self.addWidget(self.indent_widget)

        # Change Case Dropdown Menu (Aa \u25be)
        self.btn_change_case = QToolButton()
        self.btn_change_case.setObjectName("btnChangeCase")
        self.btn_change_case.setIcon(get_text_case_icon(self._current_theme, 16))
        self.btn_change_case.setIconSize(QSize(16, 16))
        self.btn_change_case.setText("\u25be")
        self.btn_change_case.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_change_case.setFixedSize(44, 32)
        self.btn_change_case.setToolTip("Change Case")
        self.btn_change_case.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_change_case.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        case_menu = QMenu(self)
        case_menu.addAction("UPPERCASE", lambda: self._change_case("upper"))
        case_menu.addAction("lowercase", lambda: self._change_case("lower"))
        case_menu.addAction("Capitalize Each Word", lambda: self._change_case("capitalize_each_word"))
        case_menu.addAction("Sentence case", lambda: self._change_case("sentence"))
        case_menu.addAction("tOGGLE cASE", lambda: self._change_case("toggle"))
        self.btn_change_case.setMenu(case_menu)
        self.insertWidget(self.script_action, self.btn_change_case)

        # Line & Paragraph Spacing (↕ ▾)
        self.btn_line_spacing = QToolButton()
        self.btn_line_spacing.setObjectName("btnLineSpacing")
        self.btn_line_spacing.setText("\u25be")
        self.btn_line_spacing.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_line_spacing.setFixedSize(44, 32)
        self.btn_line_spacing.setToolTip("Line & Paragraph Spacing")
        self.btn_line_spacing.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        spacing_menu = QMenu(self)
        spacing_menu.addAction("1.0 (Single Spacing)", lambda: self._set_line_spacing(1.0))
        spacing_menu.addAction("1.15 (Standard)", lambda: self._set_line_spacing(1.15))
        spacing_menu.addAction("1.5 (1.5 Lines)", lambda: self._set_line_spacing(1.5))
        spacing_menu.addAction("2.0 (Double Spacing)", lambda: self._set_line_spacing(2.0))
        spacing_menu.addSeparator()
        spacing_menu.addAction("Add Space Before Paragraph", lambda: self._set_paragraph_spacing(top=8))
        spacing_menu.addAction("Add Space After Paragraph", lambda: self._set_paragraph_spacing(bottom=8))
        spacing_menu.addAction("Remove Paragraph Spacing", lambda: self._set_paragraph_spacing(top=0, bottom=0))
        self.btn_line_spacing.setMenu(spacing_menu)
        self.addWidget(self.btn_line_spacing)

        self.addSeparator()

        # 8. Lists in Connected Segmented Group (each 30x30 square)
        self.btn_bullet_list = QToolButton()
        self.btn_bullet_list.setObjectName("btnSquareBullet")
        self.btn_bullet_list.setProperty("class", "squareToolBtn")
        self.btn_bullet_list.setText("•")
        self.btn_bullet_list.setCheckable(True)
        self.btn_bullet_list.setFixedSize(30, 30)
        self.btn_bullet_list.setToolTip("Bulleted List (•)")
        self.btn_bullet_list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_bullet_list.clicked.connect(self._insert_bullet_list)

        self.btn_numbered_list = QToolButton()
        self.btn_numbered_list.setObjectName("btnSquareNumbered")
        self.btn_numbered_list.setProperty("class", "squareToolBtn")
        self.btn_numbered_list.setText("1.")
        self.btn_numbered_list.setCheckable(True)
        self.btn_numbered_list.setFixedSize(30, 30)
        self.btn_numbered_list.setToolTip("Numbered List (1, 2, 3)")
        self.btn_numbered_list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_numbered_list.clicked.connect(self._insert_numbered_list)

        self.btn_checklist = QToolButton()
        self.btn_checklist.setObjectName("btnSquareChecklist")
        self.btn_checklist.setProperty("class", "squareToolBtn")
        self.btn_checklist.setText("☑")
        self.btn_checklist.setCheckable(True)
        self.btn_checklist.setFixedSize(30, 30)
        self.btn_checklist.setToolTip("Checklist Task Item (☐ / ☑)")
        self.btn_checklist.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_checklist.clicked.connect(self._insert_checklist_item)

        self.btn_alpha_list = QToolButton()
        self.btn_alpha_list.setObjectName("btnSquareAlpha")
        self.btn_alpha_list.setProperty("class", "squareToolBtn")
        self.btn_alpha_list.setText("a.")
        self.btn_alpha_list.setCheckable(True)
        self.btn_alpha_list.setFixedSize(30, 30)
        self.btn_alpha_list.setToolTip("Alphabetical List (a, b, c)")
        self.btn_alpha_list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_alpha_list.clicked.connect(self._insert_alpha_list)

        self.list_square_widget = ListSquareWidget(
            self.btn_bullet_list, self.btn_numbered_list,
            self.btn_checklist, self.btn_alpha_list, self
        )
        self.addWidget(self.list_square_widget)


        self.btn_link = QToolButton()
        self.btn_link.setObjectName("btnLink")
        self.btn_link.setProperty("class", "squareToolBtn")
        self.btn_link.setFixedSize(30, 30)
        self.btn_link.setToolTip("Insert Hyperlink (Ctrl+L)")
        self.btn_link.clicked.connect(self._prompt_insert_link)
        self.addWidget(self.btn_link)

        # 9. Inserts: Quote, Code, Symbols, Date: Perfect 30x30 Squares








        self.btn_quote = QToolButton()
        self.btn_quote.setObjectName("btnQuote")
        self.btn_quote.setProperty("class", "squareToolBtn")
        self.btn_quote.setFixedSize(30, 30)
        self.btn_quote.setToolTip("Insert Blockquote")
        self.btn_quote.clicked.connect(self._insert_blockquote)
        self.addWidget(self.btn_quote)

        self.btn_code = QToolButton()
        self.btn_code.setObjectName("btnCode")
        self.btn_code.setProperty("class", "squareToolBtn")
        self.btn_code.setFixedSize(30, 30)
        self.btn_code.setToolTip("Insert Monospace Code Block")
        self.btn_code.clicked.connect(self._insert_code_block)
        self.addWidget(self.btn_code)

        # Symbols Menu (Ω ▾)
        self.btn_symbols = QToolButton()
        self.btn_symbols.setObjectName("btnSymbols")
        self.btn_symbols.setProperty("class", "squareToolBtn")
        self.btn_symbols.setFixedSize(30, 30)
        self.btn_symbols.setText("Ω")
        self.btn_symbols.setToolTip("Insert Special Symbol / Character")
        self.btn_symbols.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        sym_menu = QMenu(self)
        symbols_categories = [
            ("Typography", ["©", "®", "™", "—", "–", "…", "•", "§", "¶", "«", "»"]),
            ("Math & Science", ["±", "×", "÷", "≠", "≈", "≤", "≥", "√", "∞", "∑", "π", "°", "µ"]),
            ("Arrows", ["←", "→", "↑", "↓", "↔", "⇒", "⇔", "➜", "➤"]),
            ("Currency", ["$", "€", "£", "¥", "₹", "₿", "¢"]),
            ("Badges & Checks", ["✓", "✔", "✕", "★", "☆", "❤", "✦", "▲", "▼", "◆"])
        ]
        for cat_name, chars in symbols_categories:
            sub = sym_menu.addMenu(cat_name)
            for ch in chars:
                act = sub.addAction(ch)
                act.triggered.connect(lambda checked=False, s=ch: self.editor.insertPlainText(s))
        self.btn_symbols.setMenu(sym_menu)
        self.addWidget(self.btn_symbols)

        # Date & Time Menu: Perfect 30x30 Square
        self.btn_datetime = QToolButton()
        self.btn_datetime.setObjectName("btnDateTime")
        self.btn_datetime.setProperty("class", "squareToolBtn")
        self.btn_datetime.setFixedSize(30, 30)
        self.btn_datetime.setToolTip("Insert Date & Time Stamp")
        self.btn_datetime.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        dt_menu = QMenu(self)
        dt_menu.addAction("Full Date (e.g. September 22, 2026)", lambda: self._insert_date_time("date"))
        dt_menu.addAction("ISO Date (e.g. 2026-09-22)", lambda: self._insert_date_time("iso_date"))
        dt_menu.addAction("Current Time (e.g. 11:30 AM)", lambda: self._insert_date_time("time"))
        dt_menu.addAction("Date & Time Stamp", lambda: self._insert_date_time("datetime"))
        self.btn_datetime.setMenu(dt_menu)
        self.addWidget(self.btn_datetime)

        # Page setup is a compact contextual menu, separate from formatting.
        self.page_size_combo = ElidedComboBox(self)
        self.page_size_combo.addItem("Page: A4")
        self.page_size_combo.addItem("Page: A5")
        self.page_size_combo.setFixedHeight(32)
        if self.page_size_combo.view():
            self.page_size_combo.view().setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.page_size_combo.setToolTip("Select Document Page Format")
        self.page_size_combo.currentTextChanged.connect(self._on_page_size_changed)
        self.page_size_combo.hide()

        self.btn_pages = QToolButton(self)
        self.btn_pages.setText("Pages")
        self.btn_pages.setToolTip("Show pages in this document")
        self.btn_pages.clicked.connect(self.pages_requested.emit)
        self.btn_pages.hide()

        self.margins_combo = ElidedComboBox(self)
        self.margins_combo.addItem("Margins: Normal")
        self.margins_combo.addItem("Narrow (12.7 mm)")
        self.margins_combo.addItem("Moderate (19 mm)")
        self.margins_combo.addItem("Wide (50 mm)")
        self.margins_combo.addItem("Custom Margins...")
        self.margins_combo.setFixedHeight(32)
        if self.margins_combo.view():
            self.margins_combo.view().setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.margins_combo.setToolTip("Configure Document Margins")
        self.margins_combo.activated.connect(self._on_margin_selected)
        self.margins_combo.hide()

        # 12. Document Zoom Dropdown
        self.zoom_combo = ElidedComboBox(self)
        self.zoom_combo.addItem("100%")
        self.zoom_combo.addItem("50%")
        self.zoom_combo.addItem("75%")
        self.zoom_combo.addItem("90%")
        self.zoom_combo.addItem("110%")
        self.zoom_combo.addItem("125%")
        self.zoom_combo.addItem("150%")
        self.zoom_combo.addItem("175%")
        self.zoom_combo.addItem("200%")
        self.zoom_combo.addItem("Fit to Width")
        self.zoom_combo.addItem("Fit to Page")
        self.zoom_combo.setFixedHeight(32)
        if self.zoom_combo.view():
            self.zoom_combo.view().setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.zoom_combo.setToolTip("Document Zoom Level")
        self.zoom_combo.activated.connect(self._on_zoom_selected)
        self.zoom_combo.setFixedWidth(88)
        self.zoom_combo.hide()

        self.page_setup_menu = QMenu(self)
        self.page_setup_content = QWidget()
        self.page_setup_content.setObjectName("pageSetupContent")
        self.page_setup_content.setFixedWidth(276)
        popup_layout = QGridLayout(self.page_setup_content)
        popup_layout.setContentsMargins(12, 10, 12, 12)
        popup_layout.setHorizontalSpacing(10)
        popup_layout.setVerticalSpacing(6)
        popup_title = QLabel("Page Settings")
        popup_title.setObjectName("pageSetupTitle")
        popup_layout.addWidget(popup_title, 0, 0, 1, 2)

        paper_label = QLabel("Paper Size")
        popup_layout.addWidget(paper_label, 1, 0)
        self.page_size_picker = PageSettingsComboBox()
        self.page_size_picker.setObjectName("pageSizePicker")
        self.page_size_picker.addItems(("A4", "A5"))
        self.page_size_picker.setFixedHeight(34)
        self.page_size_picker.currentTextChanged.connect(lambda value: self._on_page_size_changed(f"Page: {value}"))
        popup_layout.addWidget(self.page_size_picker, 2, 0)

        orientation_label = QLabel("Orientation")
        popup_layout.addWidget(orientation_label, 1, 1)
        self.orientation_value = QToolButton()
        self.orientation_value.setText("Portrait  ›")
        self.orientation_value.setEnabled(False)
        self.orientation_value.setFixedHeight(34)
        popup_layout.addWidget(self.orientation_value, 2, 1)

        margins_label = QLabel("Margins")
        popup_layout.addWidget(margins_label, 3, 0, 1, 2)
        self.margins_picker = PageSettingsComboBox()
        self.margins_picker.setObjectName("pageMarginsPicker")
        self.margins_picker.addItems(("Normal", "Narrow (12.7 mm)", "Moderate (19 mm)", "Wide (50 mm)", "Custom Margins..."))
        self.margins_picker.setFixedHeight(34)
        self.margins_picker.activated.connect(self._on_margin_selected)
        popup_layout.addWidget(self.margins_picker, 4, 0, 1, 2)

        border_label = QLabel("Page Border")
        popup_layout.addWidget(border_label, 5, 0, 1, 2)
        self.btn_border_setup = QToolButton()
        self.btn_border_setup.setObjectName("btnPageBorderSetup")
        self.btn_border_setup.setText("Border Settings…")
        self.btn_border_setup.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_border_setup.setFixedHeight(34)
        self.btn_border_setup.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_border_setup.clicked.connect(self._on_border_button_clicked)
        popup_layout.addWidget(self.btn_border_setup, 6, 0, 1, 2)

        popup_action = QWidgetAction(self.page_setup_menu)
        popup_action.setDefaultWidget(self.page_setup_content)
        self.page_setup_menu.addAction(popup_action)
        # Keep the required compact radius local to this one popover. The app-wide
        # menu style remains unchanged for every other menu.
        self.page_setup_menu.setStyleSheet("QMenu { border-radius: 4px; }")
        popup_shadow = QGraphicsDropShadowEffect(self.page_setup_menu)
        popup_shadow.setBlurRadius(18)
        popup_shadow.setXOffset(0)
        popup_shadow.setYOffset(4)
        popup_shadow.setColor(QColor(0, 0, 0, 45))
        self.page_setup_menu.setGraphicsEffect(popup_shadow)
        self.btn_page_setup = QToolButton(self)
        self.btn_page_setup.setObjectName("btnPageSetup")
        self.btn_page_setup.setText("A4")
        self.btn_page_setup.setToolTip("Page Setup")
        self.btn_page_setup.setFixedHeight(24)
        self.btn_page_setup.setFixedWidth(49)
        self.btn_page_setup.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_page_setup.clicked.connect(self._show_page_settings_popup)
        self.btn_page_setup_dropdown = QToolButton(self)
        self.btn_page_setup_dropdown.setObjectName("btnPageSetupDropdown")
        self.btn_page_setup_dropdown.setToolTip("Open Page Settings")
        self.btn_page_setup_dropdown.setAccessibleName("Open Page Settings")
        self.btn_page_setup_dropdown.setFixedSize(20, 24)
        self.btn_page_setup_dropdown.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_page_setup_dropdown.clicked.connect(self._show_page_settings_popup)
        self.page_setup_control = QWidget(self)
        page_control_layout = QHBoxLayout(self.page_setup_control)
        page_control_layout.setContentsMargins(0, 0, 0, 0)
        page_control_layout.setSpacing(0)
        page_control_layout.addWidget(self.btn_page_setup)
        page_control_layout.addWidget(self.btn_page_setup_dropdown)
        self.page_setup_control.setFixedSize(69, 24)

        # 13. AI Panel Toggle Button
        self.btn_toggle_ai = QToolButton()
        self.btn_toggle_ai.setText("AI assistant")
        self.btn_toggle_ai.setFixedHeight(32)
        self.btn_toggle_ai.setCheckable(True)
        self.btn_toggle_ai.setChecked(True)
        self.btn_toggle_ai.setToolTip("Toggle AI Assistant Panel (Ctrl+Shift+A)")
        self.btn_toggle_ai.clicked.connect(self.toggle_ai_clicked.emit)
        # Connect editor cursor position change to update ribbon states
        self.editor.cursorPositionChanged.connect(self.update_ribbon_states)
        self.editor.currentCharFormatChanged.connect(lambda _fmt: self.update_ribbon_states())
        self.update_ribbon_states()
        self.apply_theme_icons()

    def apply_theme_icons(self, theme: str = None):
        """Applies modern Font Awesome vector icons with theme awareness to all ribbon tools."""
        if theme is None:
            theme = config.get("theme", "dark")
        tokens = get_tokens(theme)

        self.btn_toggle_sidebar.setIcon(get_fa_icon("file", theme, 16))
        self.btn_toggle_sidebar.setIconSize(QSize(16, 16))
        self.btn_toggle_sidebar.setText("Notes")

        if hasattr(self, "btn_page_setup"):
            selected = self.page_size_combo.currentText()
            self.set_page_size_display("A5" if "A5" in selected else "A4")
            self.btn_page_setup.setIcon(get_fa_icon("file", theme, 13))
            self.btn_page_setup.setIconSize(QSize(13, 13))
            self.btn_page_setup.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self.btn_page_setup_dropdown.setIcon(get_fa_icon("chevron_down", theme, 10))
            self.btn_page_setup_dropdown.setIconSize(QSize(10, 10))
            self._style_page_setup_popup(theme)
            self._style_page_settings_button(theme)

        self.btn_undo.setIcon(get_fa_icon("undo", theme, 18))
        self.btn_undo.setIconSize(QSize(18, 18))
        self.btn_undo.setText("")

        self.btn_redo.setIcon(get_fa_icon("redo", theme, 18))
        self.btn_redo.setIconSize(QSize(18, 18))
        self.btn_redo.setText("")


        # Connected Segmented Format Cluster (B, I, U, S)
        format_controls = (
            (self.btn_bold, "B", "bold", False),
            (self.btn_italic, "I", "italic", False),
            (self.btn_underline, "U", "underline", False),
            (self.btn_strike, "abc", "strike", True),
        )
        for button, label, style, strike_out in format_controls:
            button.setIcon(QIcon())
            button.setText(label)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            control_font = QFont("Segoe UI", 12)
            control_font.setPointSize(9 if label == "abc" else 12)
            control_font.setBold(style == "bold")
            control_font.setItalic(style == "italic")
            control_font.setUnderline(style == "underline")
            control_font.setStrikeOut(strike_out)
            button.setFont(control_font)

        # Sub / Super
        self.btn_superscript.setIcon(QIcon())
        self.btn_superscript.setText("x²")
        script_font = QFont("Segoe UI", 12)
        script_font.setPointSize(12)
        script_font.setWeight(QFont.Weight.DemiBold)
        self.btn_superscript.setFont(script_font)

        self.btn_subscript.setIcon(QIcon())
        self.btn_subscript.setText("x₂")
        self.btn_subscript.setFont(script_font)

        # Clear Format: Perfect 30x30 square
        self.btn_clear_formatting.setIcon(get_fa_icon("eraser", theme, 16))
        self.btn_clear_formatting.setIconSize(QSize(16, 16))
        self.btn_clear_formatting.setText("")

        # Text & Highlight Color: Perfect 30x30 squares with dynamic active color bar
        self.btn_color.setIcon(create_color_bar_icon("font", self.current_text_color, theme, 16))
        self.btn_color.setIconSize(QSize(16, 16))
        self.btn_color.setText("")

        self.btn_highlight.setIcon(create_color_bar_icon("highlighter", self.current_highlight_color, theme, 16))
        self.btn_highlight.setIconSize(QSize(16, 16))
        self.btn_highlight.setText("")

        if hasattr(self, "text_color_menu"):
            self.text_color_menu.set_theme(theme)
            self.text_color_menu.set_selected_color(self.current_text_color)
        if hasattr(self, "highlight_color_menu"):
            self.highlight_color_menu.set_theme(theme)
            self.highlight_color_menu.set_selected_color(self.current_highlight_color)

        # Connected Segmented Alignment Cluster (Left, Center, Right, Justify)
        self.btn_align_left.setIcon(get_fa_icon("align_left", theme, 16))
        self.btn_align_left.setIconSize(QSize(16, 16))
        self.btn_align_left.setText("")

        self.btn_align_center.setIcon(get_fa_icon("align_center", theme, 16))
        self.btn_align_center.setIconSize(QSize(16, 16))
        self.btn_align_center.setText("")

        self.btn_align_right.setIcon(get_fa_icon("align_right", theme, 16))
        self.btn_align_right.setIconSize(QSize(16, 16))
        self.btn_align_right.setText("")

        self.btn_align_justify.setIcon(get_fa_icon("align_justify", theme, 16))
        self.btn_align_justify.setIconSize(QSize(16, 16))
        self.btn_align_justify.setText("")

        # Outdent / Indent
        self.btn_outdent.setIcon(get_fa_icon("outdent", theme, 16))
        self.btn_outdent.setIconSize(QSize(16, 16))
        self.btn_outdent.setText("")

        self.btn_indent.setIcon(get_fa_icon("indent", theme, 16))
        self.btn_indent.setIconSize(QSize(16, 16))
        self.btn_indent.setText("")

        # Connected Segmented Lists Cluster (Bullet, Numbered, Checklist, Alpha)
        self.btn_bullet_list.setIcon(get_list_icon("bullet", theme, 16))
        self.btn_bullet_list.setIconSize(QSize(16, 16))
        self.btn_bullet_list.setText("")

        self.btn_numbered_list.setIcon(get_list_icon("number", theme, 16))
        self.btn_numbered_list.setIconSize(QSize(16, 16))
        self.btn_numbered_list.setText("")

        self.btn_checklist.setIcon(get_list_icon("check", theme, 16))
        self.btn_checklist.setIconSize(QSize(16, 16))
        self.btn_checklist.setText("")

        self.btn_alpha_list.setIcon(get_list_icon("alpha", theme, 16))
        self.btn_alpha_list.setIconSize(QSize(16, 16))
        self.btn_alpha_list.setText("")

        # Link
        self.btn_link.setIcon(get_fa_icon("link", theme, 16))
        self.btn_link.setIconSize(QSize(16, 16))
        self.btn_link.setText("")

        # Inserts (Quote, Code, Date, Borders): 30x30 squares




        self.btn_quote.setIcon(get_fa_icon("quote_left", theme, 16))
        self.btn_quote.setIconSize(QSize(16, 16))
        self.btn_quote.setText("")

        self.btn_code.setIcon(get_fa_icon("code", theme, 16))
        self.btn_code.setIconSize(QSize(16, 16))
        self.btn_code.setText("")

        self.btn_datetime.setIcon(get_fa_icon("calendar", theme, 16))
        self.btn_datetime.setIconSize(QSize(16, 16))
        self.btn_datetime.setText("")

        if hasattr(self, "btn_border_setup"):
            self.btn_border_setup.setIcon(get_fa_icon("square", theme, 14, custom_color=tokens.accent))
            self.btn_border_setup.setIconSize(QSize(14, 14))

        self.btn_change_case.setText("Aa \u25be")

        self.btn_line_spacing.setIcon(get_line_spacing_icon(theme, 16))
        self.btn_line_spacing.setIconSize(QSize(16, 16))
        self.btn_line_spacing.setText("\u25be")


        # AI Assistant
        self.btn_toggle_ai.setIcon(get_fa_icon("sparkles", theme, 16))
        self.btn_toggle_ai.setIconSize(QSize(16, 16))
        self.btn_toggle_ai.setText("AI assistant")
        if hasattr(self, "btn_pages"):
            self.btn_pages.setIcon(get_fa_icon("file", theme, 14))
            self.btn_pages.setIconSize(QSize(14, 14))
            self.btn_pages.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        # Keep icon-only square controls centered consistently; script controls
        # intentionally use centered text glyphs instead of pictorial icons.
        for button in self.findChildren(QToolButton):
            if button.objectName() in {
                "btnScriptSuper", "btnScriptSub", "btnSquareB", "btnSquareI",
                "btnSquareU", "btnSquareS"
            }:
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            elif button.property("class") == "squareToolBtn":
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
                button.setIconSize(QSize(16, 16))
            if not button.text().strip() and button.toolTip() and not button.accessibleName():
                button.setAccessibleName(button.toolTip().split(" (", 1)[0])

        if hasattr(self, "quick_text_widget"):
            self.quick_text_widget.apply_theme(theme)

        overflow_button = self.findChild(QToolButton, "qt_toolbar_ext_button")
        if overflow_button is not None:
            overflow_button.setIcon(get_fa_icon("ellipsis", theme, 14))
            overflow_button.setIconSize(QSize(14, 14))
            overflow_button.setToolTip("More formatting options")

    def apply_theme(self, theme: str):
        """Applies theme to ribbon and all nested components."""
        self._current_theme = theme
        self.apply_theme_icons(theme)

    def set_sidebar_checked(self, checked: bool):
        self.btn_toggle_sidebar.blockSignals(True)
        self.btn_toggle_sidebar.setChecked(checked)
        self.btn_toggle_sidebar.blockSignals(False)

    def set_ai_checked(self, checked: bool):
        self.btn_toggle_ai.blockSignals(True)
        self.btn_toggle_ai.setChecked(checked)
        self.btn_toggle_ai.blockSignals(False)

    def _on_zoom_selected(self, index: int):
        raw_text = self.zoom_combo.currentText().strip()
        if raw_text == "Fit to Width":
            self.fit_width_requested.emit()
            return
        elif raw_text == "Fit to Page":
            self.fit_page_requested.emit()
            return
        text = raw_text.replace("%", "").strip()
        try:
            val = int(text)
            self.zoom_changed.emit(val)
        except ValueError:
            pass

    def set_zoom_text(self, percent: int):
        self.zoom_combo.blockSignals(True)
        item_text = f"{percent}%"
        idx = self.zoom_combo.findText(item_text)
        if idx >= 0:
            self.zoom_combo.setCurrentIndex(idx)
        else:
            self.zoom_combo.setCurrentText(item_text)
        self.zoom_combo.blockSignals(False)

    def _selected_text_html(self, fallback: str) -> str:
        selected = self.editor.textCursor().selectedText()
        if not selected.strip():
            return html.escape(fallback)
        return html.escape(selected).replace("\u2029", "<br/>")

    # --- Typography & Size Handlers ---
    def _grow_font(self):
        try:
            curr = float(self.font_size_widget.current_size_text())
        except (ValueError, TypeError):
            curr = 12.0
        sizes = [8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 26, 28, 36, 48, 72]
        target = None
        for s in sizes:
            if s > curr:
                target = s
                break
        if target is None:
            target = int(curr + 4)
        self.font_size_widget.set_size_text(str(target))
        self._set_font_size(str(target))

    def _shrink_font(self):
        try:
            curr = float(self.font_size_widget.current_size_text())
        except (ValueError, TypeError):
            curr = 12.0
        sizes = [8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 26, 28, 36, 48, 72]
        target = None
        for s in reversed(sizes):
            if s < curr:
                target = s
                break
        if target is None:
            target = max(6, int(curr - 2))
        self.font_size_widget.set_size_text(str(target))
        self._set_font_size(str(target))

    def _set_font_family(self, font: QFont):
        fmt = QTextCharFormat()
        fmt.setFontFamilies([font.family()])
        self._apply_char_format(fmt)

    def _set_font_size(self, size_str: str):
        if not size_str:
            return
        try:
            fmt = QTextCharFormat()
            fmt.setFontPointSize(float(size_str))
            self._apply_char_format(fmt)
        except ValueError:
            pass

    def _toggle_bold(self):
        fmt = QTextCharFormat()
        weight = QFont.Weight.Bold if self.btn_bold.isChecked() else QFont.Weight.Normal
        fmt.setFontWeight(weight)
        self._apply_char_format(fmt)

    def _toggle_italic(self):
        fmt = QTextCharFormat()
        fmt.setFontItalic(self.btn_italic.isChecked())
        self._apply_char_format(fmt)

    def _toggle_underline(self):
        fmt = QTextCharFormat()
        fmt.setFontUnderline(self.btn_underline.isChecked())
        self._apply_char_format(fmt)

    def _toggle_strikethrough(self):
        fmt = QTextCharFormat()
        fmt.setFontStrikeOut(self.btn_strike.isChecked())
        self._apply_char_format(fmt)

    def _toggle_subscript(self):
        fmt = QTextCharFormat()
        if self.btn_subscript.isChecked():
            fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignSubScript)
            self.btn_superscript.blockSignals(True)
            self.btn_superscript.setChecked(False)
            self.btn_superscript.blockSignals(False)
        else:
            fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignNormal)
        self._apply_char_format(fmt)

    def _toggle_superscript(self):
        fmt = QTextCharFormat()
        if self.btn_superscript.isChecked():
            fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignSuperScript)
            self.btn_subscript.blockSignals(True)
            self.btn_subscript.setChecked(False)
            self.btn_subscript.blockSignals(False)
        else:
            fmt.setVerticalAlignment(QTextCharFormat.VerticalAlignment.AlignNormal)
        self._apply_char_format(fmt)

    def _clear_formatting(self):
        cursor = self.editor.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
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
            self.editor.setTextCursor(cursor)
            self.update_ribbon_states()

    def _apply_text_color(self, color: QColor):
        fmt = QTextCharFormat()
        fmt.setForeground(color)
        self._apply_char_format(fmt)
        self.current_text_color = color
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        self.btn_color.setIcon(create_color_bar_icon("font", color, theme, 16))
        if hasattr(self, "text_color_menu"):
            self.text_color_menu.set_selected_color(color)

    def _apply_highlight_color(self, color: QColor):
        fmt = QTextCharFormat()
        fmt.setBackground(color)
        self._apply_char_format(fmt)
        self.current_highlight_color = color
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        self.btn_highlight.setIcon(create_color_bar_icon("highlighter", color, theme, 16))
        if hasattr(self, "highlight_color_menu"):
            self.highlight_color_menu.set_selected_color(color)

    def _apply_char_format(self, fmt: QTextCharFormat):
        cursor = self.editor.textCursor()
        if not cursor.hasSelection():
            self.editor.mergeCurrentCharFormat(fmt)
        else:
            cursor.mergeCharFormat(fmt)

    def _change_case(self, case_type: str):
        cursor = self.editor.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        if not cursor.hasSelection() or not cursor.selectedText():
            return
        doc = cursor.document()
        selection_start = cursor.selectionStart()
        selection_end = cursor.selectionEnd()
        char_records = []
        title_word_start = True
        sentence_start = True
        block = doc.findBlock(selection_start)
        while block.isValid() and block.position() <= selection_end:
            iterator = block.begin()
            while not iterator.atEnd():
                fragment = iterator.fragment()
                if fragment.isValid():
                    fragment_pos = fragment.position()
                    for char in fragment.text():
                        char_end = fragment_pos + (2 if ord(char) > 0xFFFF else 1)
                        if char_end > selection_start and fragment_pos < selection_end:
                            if case_type == "upper":
                                changed = char.upper()
                            elif case_type == "lower":
                                changed = char.lower()
                            elif case_type == "toggle":
                                changed = char.swapcase()
                            elif case_type == "capitalize_each_word":
                                is_word = char.isalnum()
                                changed = char.title() if is_word and title_word_start else (char.lower() if is_word else char)
                                title_word_start = not is_word and char not in "'’"
                            elif case_type == "sentence":
                                if char.isalpha():
                                    changed = char.upper() if sentence_start else char.lower()
                                    sentence_start = False
                                else:
                                    changed = char
                                    if char in ".?!":
                                        sentence_start = True
                            else:
                                changed = char
                            char_records.append((max(fragment_pos, selection_start), min(char_end, selection_end), changed, fragment.charFormat()))
                        fragment_pos = char_end
                iterator += 1
            if case_type == "sentence":
                sentence_start = True
            block = block.next()

        if not char_records:
            return
        # Combine adjacent characters with identical formats and edit right to
        # left, preserving paragraph structure and mixed formatting runs.
        runs = []
        for start, end, changed, fmt in char_records:
            if runs and runs[-1][1] == start and runs[-1][3] == fmt:
                runs[-1] = (runs[-1][0], end, runs[-1][2] + changed, fmt)
            else:
                runs.append((start, end, changed, fmt))
        total_delta = sum(len(value.encode("utf-16-le")) // 2 - (end - start) for start, end, value, _fmt in runs)
        cursor.beginEditBlock()
        for start, end, replacement, fmt in reversed(runs):
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cursor.insertText(replacement, fmt)
        cursor.endEditBlock()
        restored = QTextCursor(doc)
        restored.setPosition(selection_start)
        restored.setPosition(max(selection_start, selection_end + total_delta), QTextCursor.MoveMode.KeepAnchor)
        self.editor.setTextCursor(restored)

    def _set_line_spacing(self, factor: float):
        cursor = self.editor.textCursor()
        block_fmt = cursor.blockFormat()
        block_fmt.setLineHeight(factor * 100, int(QTextBlockFormat.LineHeightTypes.ProportionalHeight.value))
        cursor.setBlockFormat(block_fmt)

    def _set_paragraph_spacing(self, top: int = None, bottom: int = None):
        cursor = self.editor.textCursor()
        block_fmt = cursor.blockFormat()
        if top is not None:
            block_fmt.setTopMargin(float(top))
        if bottom is not None:
            block_fmt.setBottomMargin(float(bottom))
        cursor.setBlockFormat(block_fmt)

    def _set_alignment(self, flag):
        self.editor.setAlignment(flag)
        self._update_alignment_states()

    def _update_alignment_states(self):
        align = self.editor.alignment()
        self.btn_align_left.blockSignals(True)
        self.btn_align_center.blockSignals(True)
        self.btn_align_right.blockSignals(True)
        self.btn_align_justify.blockSignals(True)

        is_center = bool(align & Qt.AlignmentFlag.AlignHCenter)
        is_right = bool(align & Qt.AlignmentFlag.AlignRight)
        is_justify = bool(align & Qt.AlignmentFlag.AlignJustify)
        is_left = (not is_center and not is_right and not is_justify) or bool(align & Qt.AlignmentFlag.AlignLeft)

        self.btn_align_left.setChecked(is_left)
        self.btn_align_center.setChecked(is_center)
        self.btn_align_right.setChecked(is_right)
        self.btn_align_justify.setChecked(is_justify)

        self.btn_align_left.blockSignals(False)
        self.btn_align_center.blockSignals(False)
        self.btn_align_right.blockSignals(False)
        self.btn_align_justify.blockSignals(False)

    def _indent(self):
        cursor = self.editor.textCursor()
        block_fmt = cursor.blockFormat()
        block_fmt.setLeftMargin(block_fmt.leftMargin() + 24)
        cursor.setBlockFormat(block_fmt)

    def _outdent(self):
        cursor = self.editor.textCursor()
        block_fmt = cursor.blockFormat()
        curr = block_fmt.leftMargin()
        if curr > 0:
            block_fmt.setLeftMargin(max(0, curr - 24))
            cursor.setBlockFormat(block_fmt)

    def _toggle_list(self, style: QTextListFormat.Style):
        cursor = self.editor.textCursor()
        curr_list = cursor.currentList()
        if curr_list and curr_list.format().style() == style:
            curr_list.remove(cursor.block())
            block_fmt = cursor.blockFormat()
            block_fmt.setObjectIndex(-1)
            cursor.setBlockFormat(block_fmt)
        else:
            list_format = QTextListFormat()
            list_format.setStyle(style)
            cursor.createList(list_format)
        self._update_list_states()

    def _insert_bullet_list(self):
        self._toggle_list(QTextListFormat.Style.ListDisc)

    def _insert_numbered_list(self):
        self._toggle_list(QTextListFormat.Style.ListDecimal)

    def _insert_alpha_list(self):
        self._toggle_list(QTextListFormat.Style.ListLowerAlpha)

    def _insert_checklist_item(self):
        cursor = self.editor.textCursor()
        block = cursor.block()
        text = block.text()
        block_cursor = QTextCursor(block)
        block_cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        if text.startswith("☐ "):
            block_cursor.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor, 2)
            block_cursor.insertText("☑ ")
        elif text.startswith("☑ "):
            block_cursor.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor, 2)
            block_cursor.insertText("☐ ")
        else:
            block_cursor.insertText("☐ ")
        self.editor.setTextCursor(cursor)
        self._update_list_states()

    def _insert_horizontal_rule(self):
        pass


    def _insert_blockquote(self):
        cursor = self.editor.textCursor()
        selected = self._selected_text_html("Quote text here...")
        cursor.insertHtml(
            f'<blockquote style="border-left: 4px solid #6366f1; padding-left: 12px; margin: 8px 0; color: #475569; font-style: italic;">'
            f'{selected}</blockquote><p><br></p>'
        )

    def _insert_code_block(self):
        cursor = self.editor.textCursor()
        selected = self._selected_text_html("code goes here").replace("<br/>", "\n")
        cursor.insertHtml(
            f'<pre style="background-color: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 6px; padding: 10px; font-family: Consolas, monospace; font-size: 12px; color: #0f172a;">'
            f'<code>{selected}</code></pre><p><br></p>'
        )

    def _insert_date_time(self, format_type: str):
        now = datetime.now()
        if format_type == "date":
            text = now.strftime("%B %d, %Y")
        elif format_type == "iso_date":
            text = now.strftime("%Y-%m-%d")
        elif format_type == "time":
            text = now.strftime("%I:%M %p")
        elif format_type == "datetime":
            text = now.strftime("%B %d, %Y at %I:%M %p")
        else:
            text = now.strftime("%Y-%m-%d %H:%M")
        cursor = self.editor.textCursor()
        cursor.insertText(text)


    def _prompt_insert_link(self):
        cursor = self.editor.textCursor()
        selected_text = cursor.selectedText()
        dialog = InsertHyperlinkDialog(selected_text=selected_text, parent=self)
        if dialog.exec():
            display_text, url = dialog.get_link_data()
            insert_safe_link(self.editor, display_text, url)

    # --- Page Setup & Margins Handlers ---
    def _on_page_size_changed(self, text: str):
        size = "A5" if "A5" in text else "A4"
        self.set_page_size_display(size)
        self.page_size_changed.emit(size)

    def set_page_size_display(self, size: str):
        size = "A5" if size == "A5" else "A4"
        if hasattr(self, "page_size_combo"):
            self.page_size_combo.blockSignals(True)
            self.page_size_combo.setCurrentIndex(1 if size == "A5" else 0)
            self.page_size_combo.blockSignals(False)
        if hasattr(self, "btn_page_setup"):
            self.btn_page_setup.setText(size)
        if hasattr(self, "page_size_picker"):
            self.page_size_picker.blockSignals(True)
            self.page_size_picker.setCurrentIndex(1 if size == "A5" else 0)
            self.page_size_picker.blockSignals(False)

    def set_margins_display(self, margins):
        values = tuple(margins)
        index = {
            (25, 25, 25, 25): 0,
            (13, 13, 13, 13): 1,
            (25, 25, 19, 19): 2,
            (25, 25, 50, 50): 3,
        }.get(values, 4)
        self.margins_picker.blockSignals(True)
        self.margins_picker.setCurrentIndex(index)
        self.margins_picker.blockSignals(False)

    def attach_page_settings_control(self, document_editor):
        document_editor.set_page_settings_control(self.page_setup_control)
        self._style_page_settings_button(config.get("theme", "dark"))

    def _style_page_settings_button(self, theme: str):
        tokens = get_tokens(theme)
        button_style = f"""
            QToolButton {{ color: {tokens.text_primary}; background: transparent;
                border: 1px solid transparent; border-radius: 4px;
                padding: 2px 5px; font-size: 11px; font-weight: 600; }}
            QToolButton:hover {{ background: {tokens.bg_surface_hover}; border-color: {tokens.border_medium}; }}
            QToolButton:focus {{ border-color: {tokens.border_focus}; }}
        """
        self.btn_page_setup.setStyleSheet(button_style)
        self.btn_page_setup_dropdown.setStyleSheet(button_style + " QToolButton { padding: 2px 3px; }")

    def _style_page_setup_popup(self, theme: str):
        tokens = get_tokens(theme)
        self.page_setup_menu.setStyleSheet(f"""
            QMenu {{ background: {tokens.bg_surface_elevated}; color: {tokens.text_primary};
                border: 1px solid {tokens.border_medium}; border-radius: 4px; padding: 4px; }}
        """)
        self.page_setup_content.setStyleSheet(f"""
            QWidget#pageSetupContent {{ background: {tokens.bg_surface_elevated}; color: {tokens.text_primary}; }}
            QLabel {{ color: {tokens.text_secondary}; font-size: 12px; background: transparent; }}
            QLabel#pageSetupTitle {{ color: {tokens.text_primary}; font-size: 15px; font-weight: 650; padding-bottom: 2px; }}
            QComboBox, QToolButton {{ background: {tokens.bg_surface}; color: {tokens.text_primary}; border: 1px solid {tokens.border_medium}; border-radius: 4px; padding: 0 10px; text-align: left; }}
            QComboBox#pageSizePicker::down-arrow, QComboBox#pageMarginsPicker::down-arrow {{ image: none; border: none; width: 0px; height: 0px; }}
            QComboBox:hover, QToolButton:hover {{ border-color: {tokens.border_focus}; background: {tokens.bg_surface_hover}; }}
            QComboBox:disabled, QToolButton:disabled {{ color: {tokens.text_secondary}; opacity: 1; }}
        """)

    def _show_page_settings_popup(self):
        menu = self.page_setup_menu
        menu.ensurePolished()
        menu.adjustSize()
        anchor = self.btn_page_setup
        top_left = anchor.mapToGlobal(QPoint(0, 0))
        size = menu.sizeHint()
        screen = anchor.screen() if hasattr(anchor, "screen") else None
        area = screen.availableGeometry() if screen else None
        x = top_left.x()
        y = top_left.y() - size.height() - 5
        if area:
            x = max(area.left() + 4, min(x, area.right() - size.width() - 4))
            y = max(area.top() + 4, min(y, area.bottom() - size.height() - 4))
        menu.popup(QPoint(x, y))

    def _on_margin_selected(self, index: int):
        margins = {
            0: (25, 25, 25, 25),  # Normal (1 inch)
            1: (13, 13, 13, 13),  # Narrow (0.5 inch)
            2: (25, 25, 19, 19),  # Moderate
            3: (25, 25, 50, 50),  # Wide
        }
        if index in margins:
            top, bottom, left, right = margins[index]
            self.margins_changed.emit(top, bottom, left, right)
        elif index == 4:
            dialog = CustomMarginsDialog(parent=self)
            if dialog.exec():
                top, bottom, left, right = dialog.get_margins_mm()
                self.margins_changed.emit(top, bottom, left, right)

    def _on_border_button_clicked(self):
        self.page_setup_menu.close()
        self.page_border_requested.emit()

    def update_ribbon_states(self):
        """Syncs ribbon buttons with formatting at current cursor position."""
        fmt = self.editor.currentCharFormat()
        
        self.btn_bold.blockSignals(True)
        self.btn_bold.setChecked(fmt.fontWeight() == QFont.Weight.Bold)
        self.btn_bold.blockSignals(False)

        self.btn_italic.blockSignals(True)
        self.btn_italic.setChecked(fmt.fontItalic())
        self.btn_italic.blockSignals(False)

        self.btn_underline.blockSignals(True)
        self.btn_underline.setChecked(fmt.fontUnderline())
        self.btn_underline.blockSignals(False)

        self.btn_strike.blockSignals(True)
        self.btn_strike.setChecked(fmt.fontStrikeOut())
        self.btn_strike.blockSignals(False)

        self.btn_subscript.blockSignals(True)
        self.btn_subscript.setChecked(fmt.verticalAlignment() == QTextCharFormat.VerticalAlignment.AlignSubScript)
        self.btn_subscript.blockSignals(False)

        self.btn_superscript.blockSignals(True)
        self.btn_superscript.setChecked(fmt.verticalAlignment() == QTextCharFormat.VerticalAlignment.AlignSuperScript)
        self.btn_superscript.blockSignals(False)

        # Update font family & size
        fam = fmt.fontFamilies()
        if fam and isinstance(fam, list) and len(fam) > 0:
            if hasattr(self, "quick_text_widget"):
                self.quick_text_widget.set_font_family(fam[0])
            elif hasattr(self, "font_family_combo") and hasattr(self.font_family_combo, "setCurrentFont"):
                self.font_family_combo.blockSignals(True)
                self.font_family_combo.setCurrentFont(QFont(fam[0], 10))
                self.font_family_combo.blockSignals(False)

        sz = int(fmt.fontPointSize())
        if sz <= 0:
            sz = int(self.editor.font().pointSize())
        if sz <= 0:
            sz = 12
        self.font_size_widget.set_size_text(str(sz))

        # Update text alignment 4-box square active state
        self._update_alignment_states()

        # Update lists 4-box square active state
        self._update_list_states()

        # Update text & highlight color indicators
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

        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        if getattr(self, "current_text_color", None) != active_fg:
            self.current_text_color = active_fg
            self.btn_color.setIcon(create_color_bar_icon("font", active_fg, theme, 16))
            if hasattr(self, "text_color_menu"):
                self.text_color_menu.set_selected_color(active_fg)

        if getattr(self, "current_highlight_color", None) != active_bg:
            self.current_highlight_color = active_bg
            self.btn_highlight.setIcon(create_color_bar_icon("highlighter", active_bg, theme, 16))
            if hasattr(self, "highlight_color_menu"):
                self.highlight_color_menu.set_selected_color(active_bg)

    def _update_list_states(self):
        cursor = self.editor.textCursor()
        curr_list = cursor.currentList()
        style = curr_list.format().style() if curr_list else None

        self.btn_bullet_list.blockSignals(True)
        self.btn_numbered_list.blockSignals(True)
        self.btn_checklist.blockSignals(True)
        self.btn_alpha_list.blockSignals(True)

        self.btn_bullet_list.setChecked(style == QTextListFormat.Style.ListDisc)
        self.btn_numbered_list.setChecked(style == QTextListFormat.Style.ListDecimal)
        self.btn_alpha_list.setChecked(style == QTextListFormat.Style.ListLowerAlpha)

        line_text = cursor.block().text().strip()
        self.btn_checklist.setChecked(line_text.startswith("☐") or line_text.startswith("☑"))

        self.btn_bullet_list.blockSignals(False)
        self.btn_numbered_list.blockSignals(False)
        self.btn_checklist.blockSignals(False)
        self.btn_alpha_list.blockSignals(False)
