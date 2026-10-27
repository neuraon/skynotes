from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QApplication
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QUrl
from PyQt6.QtGui import QDesktopServices
from app.config import config
from app.ui.style import get_tokens
from app.ui.icons import get_fa_icon
from app.core.rich_text_security import safe_link_url


class InsertHyperlinkDialog(QDialog):
    """Word-style Insert Hyperlink dialog."""

    def __init__(self, selected_text: str = "", existing_url: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Insert Hyperlink")
        self.setFixedWidth(440)
        self.selected_text = selected_text
        self.existing_url = existing_url
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        theme = config.get("theme", "dark")
        tokens = get_tokens(theme)

        # Title
        lbl_title = QLabel("Add link")
        lbl_title.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {tokens.accent}; background: transparent;")
        layout.addWidget(lbl_title)

        # Text to display
        lbl_display = QLabel("Text to display:")
        lbl_display.setStyleSheet(f"color: {tokens.text_secondary}; font-size: 12px; background: transparent;")
        layout.addWidget(lbl_display)

        self.txt_display = QLineEdit()
        self.txt_display.setText(self.selected_text)
        self.txt_display.setPlaceholderText("Link text...")
        layout.addWidget(self.txt_display)

        # Web Address
        lbl_url = QLabel("Address / URL:")
        lbl_url.setStyleSheet(f"color: {tokens.text_secondary}; font-size: 12px; background: transparent;")
        layout.addWidget(lbl_url)

        self.txt_url = QLineEdit()
        self.txt_url.setText(self.existing_url or "https://")
        self.txt_url.setPlaceholderText("https://example.com")
        layout.addWidget(self.txt_url)

        self.lbl_url_error = QLabel("")
        self.lbl_url_error.setWordWrap(True)
        self.lbl_url_error.setStyleSheet(f"color: {tokens.danger}; font-size: 11px; background: transparent;")
        self.lbl_url_error.hide()
        layout.addWidget(self.lbl_url_error)

        # Buttons
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("secondaryButton")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_ok = QPushButton("Insert link")
        self.btn_ok.setObjectName("primaryButton")
        self.btn_ok.setObjectName("primaryButton")
        self.btn_ok.clicked.connect(self._on_submit)
        btn_box.addWidget(self.btn_ok)

        layout.addLayout(btn_box)

    def _on_submit(self):
        url = self.txt_url.text().strip()
        if not url or url == "https://":
            self.lbl_url_error.setText("Enter a valid http, https, or mailto link.")
            self.lbl_url_error.show()
            return
        # Treat unqualified web addresses as HTTPS, but never rewrite an
        # explicitly supplied unknown scheme such as javascript: or file:.
        if ":" not in url.split("/", 1)[0]:
            url = "https://" + url
        safe_url = safe_link_url(url)
        if not safe_url:
            self.lbl_url_error.setText("Only valid http, https, and mailto links are allowed.")
            self.lbl_url_error.show()
            return
        self.txt_url.setText(safe_url)
        self.accept()

    def get_link_data(self):
        display_text = self.txt_display.text().strip() or self.txt_url.text().strip()
        url = self.txt_url.text().strip()
        return display_text, url


class FloatingLinkPreview(QFrame):
    """Floating preview card appearing over hyperlinks (Open, Copy, Edit, Remove)."""

    edit_requested = pyqtSignal(str)   # emits url
    remove_requested = pyqtSignal()

    def __init__(self, parent=None, theme: str = None):
        super().__init__(parent)
        self.setObjectName("floatingLinkPreview")
        self.current_url = ""
        self._current_theme = theme or config.get("theme", "dark")
        self._init_ui()
        self.apply_theme(self._current_theme)
        self.hide()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        self.lbl_url = QLabel("")
        self.lbl_url.setMaximumWidth(180)
        self.lbl_url.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.lbl_url)

        self.btn_open = QPushButton("Open")
        self.btn_open.setToolTip("Open link in your browser")
        self.btn_open.clicked.connect(self._open_url)
        layout.addWidget(self.btn_open)

        self.btn_copy = QPushButton("Copy")
        self.btn_copy.setToolTip("Copy URL to clipboard")
        self.btn_copy.clicked.connect(self._copy_url)
        layout.addWidget(self.btn_copy)

        self.btn_remove = QPushButton()
        self.btn_remove.setIcon(get_fa_icon("xmark", config.get("theme", "dark"), 13))
        self.btn_remove.setIconSize(QSize(13, 13))
        self.btn_remove.setFixedSize(30, 30)
        self.btn_remove.setAccessibleName("Remove link")
        self.btn_remove.setToolTip("Remove link")
        self.btn_remove.clicked.connect(self.remove_requested.emit)
        layout.addWidget(self.btn_remove)

        self.adjustSize()

    def apply_theme(self, theme: str = None):
        if theme is None:
            theme = config.get("theme", "dark")
        self._current_theme = theme
        tokens = get_tokens(theme)

        self.setStyleSheet(f"""
            QFrame#floatingLinkPreview {{
                background-color: {tokens.bg_surface};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
            }}
            QLabel {{
                color: {tokens.accent};
                font-size: 11px;
                font-weight: 500;
                background: transparent;
                border: none;
            }}
            QPushButton {{
                background-color: transparent;
                color: {tokens.text_primary};
                border: 1px solid transparent;
                border-radius: 3px;
                padding: 3px 6px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
                border-color: {tokens.border_medium};
            }}
            QPushButton:focus {{
                border-color: {tokens.border_focus};
                outline: none;
            }}
        """)

    def set_theme(self, theme: str):
        self.apply_theme(theme)

    def show_preview(self, url: str, pos_x: int, pos_y: int):
        safe_url = safe_link_url(url)
        if not safe_url:
            self.current_url = ""
            self.hide()
            return
        self.current_url = safe_url
        display_url = safe_url if len(safe_url) <= 28 else safe_url[:25] + "..."
        self.lbl_url.setText(display_url)
        self.move(max(10, pos_x), max(10, pos_y - 36))
        self.show()
        self.raise_()

    def _open_url(self):
        safe_url = safe_link_url(self.current_url)
        if safe_url:
            QDesktopServices.openUrl(QUrl(safe_url))
            self.hide()

    def _copy_url(self):
        if self.current_url:
            QApplication.clipboard().setText(self.current_url)
            self.hide()
