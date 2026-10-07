import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from app.ui.main_window import MainWindow


def main():
    # Setup High DPI attributes for crisp display on 4K/retina screens
    if hasattr(Qt.ApplicationAttribute, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt.ApplicationAttribute, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("SkyNotes by Neuraon")
    app.setOrganizationName("Neuraon")
    icon_path = Path(__file__).resolve().parent / "app" / "ui" / "assets" / "skynotes-app-icon.ico"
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
