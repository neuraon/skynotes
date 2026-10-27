import sys
from pathlib import Path

# Ensure root workspace is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main():
    try:
        from PyQt6.QtWidgets import QApplication, QMenu
        from PyQt6.QtCore import Qt, QTimer, qInstallMessageHandler, QObject, QEvent
        from PyQt6.QtGui import QIcon, QFont
        from app.ui.main_window import MainWindow
    except ImportError:
        # If launched with an interpreter that lacks PyQt6, re-launch using local venv
        venv_python = PROJECT_ROOT / "venv" / "Scripts" / "python.exe"
        if venv_python.is_file() and Path(sys.executable).resolve() != venv_python.resolve():
            import subprocess
            result = subprocess.run([str(venv_python), str(Path(__file__).resolve())] + sys.argv[1:])
            sys.exit(result.returncode)
        raise

    # Setup High DPI attributes for crisp display on 4K/retina screens
    if hasattr(Qt.ApplicationAttribute, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt.ApplicationAttribute, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("SkyNotes by Neuraon")
    app.setOrganizationName("Neuraon")
    app.setFont(QFont("Segoe UI", 10))

    class DropdownTranslucencyFilter(QObject):
        """Global safety net ensuring all popup menus and combobox popups have translucent background."""

        def eventFilter(self, watched, event):
            if event.type() in (QEvent.Type.Show, QEvent.Type.Polish):
                if isinstance(watched, QMenu):
                    if not watched.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground):
                        watched.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                elif watched.__class__.__name__ == "QComboBoxPrivateContainer":
                    if not watched.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground):
                        watched.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            return super().eventFilter(watched, event)

    translucency_filter = DropdownTranslucencyFilter(app)
    app.installEventFilter(translucency_filter)

    def _qt_message_handler(_mode, _context, message):
        if message == "QFont::setPointSize: Point size <= 0 (-1), must be greater than 0":
            return
        print(message)

    qInstallMessageHandler(_qt_message_handler)

    icon_path = PROJECT_ROOT / "app" / "ui" / "assets" / "skynotes-app-icon.ico"
    if not icon_path.is_file():
        icon_path = icon_path.with_suffix(".png")
    app.setWindowIcon(QIcon(str(icon_path)))

    # Add a per-user Open With entry when possible; existing file defaults are preserved.
    from app.core.file_association import register_nt_file_association
    register_nt_file_association()

    # Load any local custom fonts into the application font database
    from app.ui.font_text_widget import load_local_fonts
    load_local_fonts()

    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()

    # Windows may launch Skynotes with a document path after .nt association.
    document_path = next((arg for arg in sys.argv[1:] if arg.lower().endswith(".nt")), None)
    if document_path:
        QTimer.singleShot(0, lambda path=document_path: window._open_nt_file(path))

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
