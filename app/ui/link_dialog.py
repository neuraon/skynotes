from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QApplication
)
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QDesktopServices
from app.config import config
from app.ui.style import get_tokens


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
        lbl_title = QLabel("Add Hyperlink")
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

        # Buttons
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_ok = QPushButton("Insert Link")
        self.btn_ok.setObjectName("primaryButton")
        self.btn_ok.clicked.connect(self._on_submit)
        btn_box.addWidget(self.btn_ok)

        layout.addLayout(btn_box)

    def _on_submit(self):
        url = self.txt_url.text().strip()
        if not url or url == "https://":
            return
        if not (url.startswith("http://") or url.startswith("https://") or url.startswith("mailto:")):
            url = "https://" + url
            self.txt_url.setText(url)
        self.accept()

    def get_link_data(self):
        display_text = self.txt_display.text().strip() or self.txt_url.text().strip()
        url = self.txt_url.text().strip()
        return display_text, url


class FloatingLinkPreview(QFrame):
    """Floating preview card appearing over hyperlinks (Open, Copy, Edit, Remove)."""

    edit_requested = pyqtSignal(str)   # emits url
    remove_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("floatingLinkPreview")
        self.current_url = ""
        self._current_theme = config.get("theme", "dark")
        self._init_ui()
        self.apply_theme(self._current_theme)
        self.hide()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        self.lbl_url = QLabel("")
        self.lbl_url.setMaximumWidth(180)
        layout.addWidget(self.lbl_url)

        self.btn_open = QPushButton("Open")
        self.btn_open.setToolTip("Open URL in Browser")
        self.btn_open.clicked.connect(self._open_url)
        layout.addWidget(self.btn_open)

        self.btn_copy = QPushButton("Copy")
        self.btn_copy.setToolTip("Copy URL to clipboard")
        self.btn_copy.clicked.connect(self._copy_url)
        layout.addWidget(self.btn_copy)

        self.btn_remove = QPushButton("✕")
        self.btn_remove.setToolTip("Remove Hyperlink")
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
                border: 1px solid {tokens.border_focus};
                border-radius: 6px;
            }}
            QLabel {{
                color: {tokens.accent};
                font-size: 11px;
                font-weight: 500;
                background: transparent;
            }}
            QPushButton {{
                background-color: transparent;
                color: {tokens.text_primary};
                border: none;
                border-radius: 3px;
                padding: 3px 6px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
            }}
        """)

    def set_theme(self, theme: str):
        self.apply_theme(theme)

    def show_preview(self, url: str, pos_x: int, pos_y: int):
        self.current_url = url
        display_url = url if len(url) <= 28 else url[:25] + "..."
        self.lbl_url.setText(display_url)
        self.move(max(10, pos_x), max(10, pos_y - 36))
        self.show()
        self.raise_()

    def _open_url(self):
        if self.current_url:
            QDesktopServices.openUrl(QUrl(self.current_url))
            self.hide()

    def _copy_url(self):
        if self.current_url:
            QApplication.clipboard().setText(self.current_url)
            self.hide()
