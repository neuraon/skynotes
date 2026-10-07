"""Small isolated Chromium source reader. Requires the optional PyQt6-WebEngine wheel."""
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QVBoxLayout
from PyQt6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineProfile, QWebEngineSettings,
    QWebEngineUrlRequestInterceptor,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView

from app.ai.web_search import _public_http_url


class _SourcePage(QWebEnginePage):
    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        return bool(_public_http_url(url.toString()))

    def createWindow(self, _window_type):
        # Block popups/new windows; links stay in the one reusable reader.
        return None


class _PublicWebOnlyInterceptor(QWebEngineUrlRequestInterceptor):
    """Apply URL policy to subresources as well as top-level navigation."""
    def interceptRequest(self, info):
        if not _public_http_url(info.requestUrl().toString()):
            info.block(True)


class SourceBrowserDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Skynotes — Source")
        self.resize(960, 720)
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        self.back_button = QPushButton("Back")
        self.forward_button = QPushButton("Forward")
        self.reload_button = QPushButton("Reload")
        self.close_button = QPushButton("Close")
        for button in (self.back_button, self.forward_button, self.reload_button):
            toolbar.addWidget(button)
        toolbar.addStretch(1)
        toolbar.addWidget(self.close_button)
        layout.addLayout(toolbar)

        self.view = QWebEngineView(self)
        # A nameless profile is off-the-record: no persistent cookies or cache.
        self.profile = QWebEngineProfile(self)
        self.request_interceptor = _PublicWebOnlyInterceptor(self.profile)
        self.profile.setUrlRequestInterceptor(self.request_interceptor)
        self.profile.downloadRequested.connect(lambda download: download.cancel())
        self.page = _SourcePage(self.profile, self.view)
        self.view.setPage(self.page)
        settings = self.page.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, False)
        layout.addWidget(self.view, 1)
        self.back_button.clicked.connect(self.view.back)
        self.forward_button.clicked.connect(self.view.forward)
        self.reload_button.clicked.connect(self.view.reload)
        self.close_button.clicked.connect(self.hide)

    def open_url(self, url: str):
        safe = _public_http_url(url)
        if safe:
            self.view.setUrl(QUrl(safe))
            self.show()
            self.raise_()
            self.activateWindow()
