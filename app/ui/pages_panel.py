from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QToolButton, QScrollArea, QWidget, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QSize
from PyQt6.QtGui import QColor, QPainter, QPainterPath
from app.ui.style import get_tokens
from app.ui.icons import get_fa_icon


class PageRowWidget(QWidget):
    """A single page row in the Pages Panel supporting jump and inline delete confirmation."""

    jump_clicked = pyqtSignal(int)
    delete_clicked = pyqtSignal(int)

    def __init__(self, page_index: int, page_number: int, is_current: bool, is_empty: bool, total_pages: int, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.page_index = page_index
        self.page_number = page_number
        self.is_current = is_current
        self.is_empty = is_empty
        self.total_pages = total_pages
        self.theme = theme
        self.is_confirming = False
        self._init_ui()

    def _init_ui(self):
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(6, 3, 6, 3)
        self.layout.setSpacing(6)
        self._render_normal()

    def _clear_layout(self):
        while self.layout.count():
            item = self.layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

    def _render_normal(self):
        self._clear_layout()
        tokens = get_tokens(self.theme)

        # 1. Jump Button (Clicking anywhere on the row jump to the page)
        self.btn_jump = QPushButton()
        self.btn_jump.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_jump.setFixedHeight(30)
        
        # Icon & text
        icon = get_fa_icon("file", self.theme, 13)
        self.btn_jump.setIcon(icon)
        self.btn_jump.setIconSize(QSize(13, 13))
        
        status_suffix = " (Current)" if self.is_current else ""
        self.btn_jump.setText(f"Page {self.page_number}{status_suffix}")
        
        bg_color = tokens.bg_surface_active if self.is_current else "transparent"
        text_weight = "bold" if self.is_current else "500"
        text_color = tokens.accent if self.is_current else tokens.text_primary

        self.btn_jump.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color};
                color: {text_color};
                font-weight: {text_weight};
                font-size: 12px;
                border: 1px solid {'transparent' if not self.is_current else tokens.border_focus};
                border-radius: 5px;
                text-align: left;
                padding-left: 8px;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
                border-color: {tokens.border_medium};
            }}
            QPushButton:focus {{
                border: 1px solid {tokens.border_focus};
                outline: none;
            }}
        """)
        self.btn_jump.clicked.connect(lambda: self.jump_clicked.emit(self.page_index))
        self.layout.addWidget(self.btn_jump, 1)

        # 2. Small Delete Icon Button next to it
        self.btn_delete = QToolButton()
        self.btn_delete.setFixedSize(30, 30)
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.setIcon(get_fa_icon("trash", self.theme, 13))
        self.btn_delete.setIconSize(QSize(13, 13))
        self.btn_delete.setAccessibleName(f"Delete page {self.page_number}")
        self.btn_delete.setToolTip(f"Delete page {self.page_number}")
        
        # Document must keep at least 1 page; disable delete if total_pages <= 1
        can_delete = self.total_pages > 1
        self.btn_delete.setEnabled(can_delete)
        
        self.btn_delete.setStyleSheet(f"""
            QToolButton {{
                background-color: transparent;
                color: {tokens.text_muted if can_delete else tokens.text_disabled};
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 0px;
            }}
            QToolButton:hover {{
                background-color: {tokens.danger_subtle if can_delete else 'transparent'};
                color: {tokens.danger if can_delete else tokens.text_disabled};
                border: 1px solid {tokens.danger if can_delete else 'transparent'};
            }}
            QToolButton:focus {{
                border: 1px solid {tokens.border_focus};
                outline: none;
            }}
        """)
        self.btn_delete.clicked.connect(self._on_delete_clicked)
        self.layout.addWidget(self.btn_delete)

    def _on_delete_clicked(self):
        if self.is_empty:
            # If empty: delete immediately, remaining pages shift up and renumber
            self.delete_clicked.emit(self.page_index)
        else:
            # If it has content: show inline confirm before removing it
            self._render_confirm()

    def _render_confirm(self):
        self._clear_layout()
        self.is_confirming = True
        tokens = get_tokens(self.theme)

        confirm_box = QWidget()
        vbox = QVBoxLayout(confirm_box)
        vbox.setContentsMargins(6, 4, 6, 4)
        vbox.setSpacing(6)

        lbl = QLabel(f"Delete page {self.page_number} and its content?")
        lbl.setStyleSheet(f"color: {tokens.danger}; font-size: 12px; font-weight: 600;")
        lbl.setWordWrap(True)
        vbox.addWidget(lbl)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)

        btn_confirm = QPushButton("Confirm")
        btn_confirm.setFixedHeight(30)
        btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_confirm.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.danger};
                color: {tokens.danger_text};
                font-size: 12px;
                font-weight: bold;
                border: none;
                border-radius: 4px;
                padding: 2px 10px;
            }}
            QPushButton:hover {{
                background-color: {tokens.danger_hover};
            }}
            QPushButton:focus {{
                border: 1px solid {tokens.border_focus};
                outline: none;
            }}
        """)
        btn_confirm.clicked.connect(lambda: self.delete_clicked.emit(self.page_index))
        btn_row.addWidget(btn_confirm)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setFixedHeight(30)
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
                font-size: 12px;
                border: 1px solid {tokens.border_medium};
                border-radius: 4px;
                padding: 2px 10px;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_active};
            }}
            QPushButton:focus {{
                border: 1px solid {tokens.border_focus};
                outline: none;
            }}
        """)
        btn_cancel.clicked.connect(self._render_normal)
        btn_row.addWidget(btn_cancel)

        btn_row.addStretch()
        vbox.addLayout(btn_row)

        confirm_box.setObjectName("pageConfirmBox")
        confirm_box.setStyleSheet(f"""
            QFrame#pageConfirmBox {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
            }}
            QLabel {{
                background: transparent;
                border: none;
            }}
        """)
        self.layout.addWidget(confirm_box)


SHADOW_MARGIN = 0


class PagesPanel(QFrame):
    """Floating popover panel listing every page in the document with real-time sync."""

    jump_requested = pyqtSignal(int)
    add_requested = pyqtSignal()
    delete_requested = pyqtSignal(int)

    def __init__(self, editor, parent=None):
        # Configure as a lightweight floating popup window
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.editor = editor
        self._current_theme = "dark"
        self.setObjectName("pagesPopoverPanel")

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.container = QFrame(self)
        self.container.setObjectName("pagesContainer")
        self.container.setFixedWidth(280)
        self.container.setMaximumHeight(420)
        outer_layout.addWidget(self.container)

        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self.container)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # 1. Header with title and page count badge
        header = QWidget()
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(4, 2, 4, 4)
        h_layout.setSpacing(6)

        self.lbl_title = QLabel("Pages")
        self.lbl_title.setStyleSheet("font-size: 13px; font-weight: 700; background: transparent; border: none;")
        h_layout.addWidget(self.lbl_title)

        self.lbl_badge = QLabel("1 page")
        h_layout.addWidget(self.lbl_badge)

        h_layout.addStretch()

        self.btn_close = QToolButton()
        self.btn_close.setIcon(get_fa_icon("xmark", self._current_theme, 12))
        self.btn_close.setIconSize(QSize(12, 12))
        self.btn_close.setAccessibleName("Close pages panel")
        self.btn_close.setToolTip("Close pages panel")
        self.btn_close.setFixedSize(30, 30)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.clicked.connect(self.close)
        h_layout.addWidget(self.btn_close)

        main_layout.addWidget(header)

        # 2. Scroll area containing the page list rows
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(2)
        self.list_layout.addStretch()

        self.scroll_area.setWidget(self.list_container)
        main_layout.addWidget(self.scroll_area, 1)

        # 3. "+ Add Page" Action Button at bottom
        self.btn_add = QPushButton("Add page")
        self.btn_add.setIcon(get_fa_icon("plus", self._current_theme, 14))
        self.btn_add.setIconSize(QSize(14, 14))
        self.btn_add.setFixedHeight(32)
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self._on_add_clicked)
        main_layout.addWidget(self.btn_add)

        self.set_theme(self._current_theme)

    def set_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)
        self.btn_close.setIcon(get_fa_icon("xmark", theme, 12))
        self.btn_add.setIcon(get_fa_icon("plus", theme, 14))
        self.setStyleSheet("background: transparent; border: none;")
        self.container.setStyleSheet(f"""
            QFrame#pagesContainer {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 8px;
            }}
            QScrollArea {{
                background: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 0px;
            }}
            QScrollBar::handle:vertical {{
                background: {tokens.scrollbar_handle};
                border-radius: 3px;
                min-height: 20px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {tokens.scrollbar_handle_hover};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)
        self.lbl_title.setStyleSheet(f"color: {tokens.text_primary}; font-size: 13px; font-weight: 700; background: transparent; border: none;")
        self.lbl_badge.setStyleSheet(f"""
            color: {tokens.text_secondary};
            font-size: 11px;
            font-weight: 600;
            background-color: {tokens.bg_surface_hover};
            border: 1px solid {tokens.border_medium};
            border-radius: 4px;
            padding: 1px 6px;
        """)
        self.btn_close.setStyleSheet(f"""
            QToolButton {{
                background: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                color: {tokens.text_muted};
            }}
            QToolButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border-color: {tokens.border_medium};
                color: {tokens.text_primary};
            }}
        """)
        self.btn_add.setStyleSheet(f"""
            QPushButton {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
                font-size: 12px;
                font-weight: 600;
                padding: 0 12px;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_active};
                border-color: {tokens.border_focus};
                color: {tokens.text_primary};
            }}
            QPushButton:pressed {{
                background-color: {tokens.action_primary_pressed};
                color: #ffffff;
            }}
        """)
        self.refresh()

    def apply_theme(self, theme: str):
        self.set_theme(theme)

    def refresh(self):
        """Re-render all page rows reading live from editor.pages.
        
        Page numbers are always derived live from position/index, never hardcoded.
        """
        if not self.editor or not hasattr(self.editor, "pages"):
            return

        pages = self.editor.pages
        total_pages = len(pages)
        self.lbl_badge.setText(f"{total_pages} {'page' if total_pages == 1 else 'pages'}")

        # Current page number based on editor cursor position
        current_page_num = self.editor.get_current_page_number() if hasattr(self.editor, "get_current_page_number") else 1

        # Clear existing rows (leaving stretch at end)
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        # Build each row directly from ordered pages list
        for idx, page in enumerate(pages):
            page_num = idx + 1  # Live computation from list index
            is_cur = (page_num == current_page_num)
            is_empty = page.is_empty() if hasattr(page, "is_empty") else False

            row = PageRowWidget(
                page_index=idx,
                page_number=page_num,
                is_current=is_cur,
                is_empty=is_empty,
                total_pages=total_pages,
                theme=self._current_theme,
                parent=self.list_container
            )
            row.jump_clicked.connect(self._on_jump_clicked)
            row.delete_clicked.connect(self._on_delete_clicked)
            self.list_layout.insertWidget(idx, row)

    def _on_jump_clicked(self, page_index: int):
        self.jump_requested.emit(page_index)
        self.close()

    def _on_delete_clicked(self, page_index: int):
        self.delete_requested.emit(page_index)
        self.refresh()

    def _on_add_clicked(self):
        self.add_requested.emit()
        self.refresh()

    def popup_at(self, global_pos: QPoint):
        """Display the popover anchored neatly at the requested position."""
        self.refresh()
        self.adjustSize()
        self.move(global_pos.x() - SHADOW_MARGIN, global_pos.y() - SHADOW_MARGIN)
        self.show()
        self.raise_()
        self.activateWindow()
