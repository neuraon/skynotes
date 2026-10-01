import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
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

    # Load any local custom fonts into the application font database
    from app.ui.font_text_widget import load_local_fonts
    load_local_fonts()

    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
