"""Font family picker and preview popover for the editor ribbon."""

from typing import Optional, List
from pathlib import Path
import shutil
from PyQt6.QtWidgets import (
    QWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QLineEdit,
    QToolButton, QMenu, QWidgetAction, QListWidget, QListWidgetItem,
    QPushButton, QFileDialog, QMessageBox, QApplication
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QPoint, QEvent, QTimer
from PyQt6.QtGui import (
    QFont, QFontDatabase, QTextCharFormat, QTextCursor, QColor, QIcon
)

from app.ui.icons import get_fa_icon
from app.ui.style import get_tokens
from app.config import CONFIG_DIR

LOCAL_FONTS_DIR = CONFIG_DIR / "fonts"


def load_local_fonts() -> List[str]:
    """Loads all local custom fonts from ~/.skynotes/fonts into QFontDatabase."""
    LOCAL_FONTS_DIR.mkdir(parents=True, exist_ok=True)
    loaded_families: List[str] = []
    for font_path in LOCAL_FONTS_DIR.iterdir():
        if font_path.is_file() and font_path.suffix.lower() in {".ttf", ".otf", ".ttc", ".otc"}:
            try:
                dest_str = str(font_path.resolve()).replace("\\", "/")
                fid = QFontDatabase.addApplicationFont(dest_str)
                if fid < 0:
                    with open(font_path, "rb") as f:
                        fid = QFontDatabase.addApplicationFontFromData(f.read())
                if fid >= 0:
                    fams = QFontDatabase.applicationFontFamilies(fid)
                    for fam in fams:
                        if fam not in loaded_families:
                            loaded_families.append(fam)
            except Exception as e:
                print(f"[FontManager] Error loading local font {font_path.name}: {e}")
    return loaded_families


# Curated popular modern fonts given priority at the top of the list
CURATED_FONTS = [
    "Inter",
    "Segoe UI",
    "Arial",
    "Roboto",
    "Georgia",
    "Cascadia Code",
    "Consolas",
    "Times New Roman",
    "Trebuchet MS",
    "Verdana",
    "Courier New",
    "Comic Sans MS",
]


class SearchLineEdit(QLineEdit):
    """Search input field with Up/Down keyboard navigation signals."""

    down_pressed = pyqtSignal()
    up_pressed = pyqtSignal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Down:
            self.down_pressed.emit()
            return
        elif event.key() == Qt.Key.Key_Up:
            self.up_pressed.emit()
            return
        super().keyPressEvent(event)


class ElidedFontLabel(QLabel):
    """QLabel that safely elides long font names with '...' and displays full name in tooltip."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._raw_text = text
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def setText(self, text: str):
        self._raw_text = str(text)
        self._update_elision()

    def setFont(self, font: QFont):
        super().setFont(font)
        self._update_elision()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elision()

    def _update_elision(self):
        fm = self.fontMetrics()
        avail_w = max(10, self.width())
        elided = fm.elidedText(self._raw_text, Qt.TextElideMode.ElideRight, avail_w)
        super().setText(elided)
        self.setToolTip(self._raw_text)


class FontPopoverContent(QWidget):
    """Inner popover widget hosting a search bar and a font list with actual font previews."""

    font_selected = pyqtSignal(str)

    def __init__(self, current_font: str = "Segoe UI", theme: str = "dark", parent=None):
        super().__init__(parent)
        self.current_font = current_font
        self.theme = theme
        self._all_fonts: List[str] = []
        self._init_ui()
        self._populate_fonts()
        self.apply_theme(theme)

    def _init_ui(self):
        self.setObjectName("fontPopoverContent")
        self.setFixedSize(260, 320)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        # 1. Search Box
        self.search_box = QFrame()
        self.search_box.setObjectName("fontSearchBox")
        s_box_layout = QHBoxLayout(self.search_box)
        s_box_layout.setContentsMargins(6, 3, 6, 3)
        s_box_layout.setSpacing(4)

        self.lbl_search_icon = QLabel()
        self.lbl_search_icon.setFixedSize(14, 14)
        s_box_layout.addWidget(self.lbl_search_icon)

        self.search_input = SearchLineEdit()
        self.search_input.setObjectName("fontSearchInput")
        self.search_input.setPlaceholderText("Search fonts...")
        self.search_input.textChanged.connect(self._filter_fonts)
        self.search_input.down_pressed.connect(self._focus_list_down)
        s_box_layout.addWidget(self.search_input)

        layout.addWidget(self.search_box)

        # Font list gets the main space in the popover.
        self.font_list = QListWidget()
        self.font_list.setObjectName("fontListWidget")
        self.font_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.font_list.itemClicked.connect(self._on_item_clicked)
        self.font_list.itemActivated.connect(self._on_item_clicked)
        layout.addWidget(self.font_list)

        # Keep font import below the choices so a normal font click never opens a file dialog.
        self.btn_add_local_font = QPushButton("Add local font…")
        self.btn_add_local_font.setObjectName("addLocalFontButton")
        self.btn_add_local_font.setToolTip("Choose a .ttf, .otf, .ttc, or .otc font file")
        self.btn_add_local_font.setIcon(get_fa_icon("plus", self.theme, 12))
        self.btn_add_local_font.clicked.connect(self._add_local_font)
        layout.addWidget(self.btn_add_local_font)

    def _populate_fonts(self):
        """Discovers system scalable fonts, placing curated modern fonts at the top."""
        load_local_fonts()

        try:
            system_fonts = QFontDatabase.families()
        except Exception:
            db = QFontDatabase()
            system_fonts = db.families()

        seen = set()
        ordered = []

        # Add curated fonts first if installed
        for f in CURATED_FONTS:
            if f in system_fonts and f not in seen:
                ordered.append(f)
                seen.add(f)

        # Add remaining system fonts alphabetically
        for f in sorted(system_fonts):
            if f not in seen and not f.startswith("@"):
                ordered.append(f)
                seen.add(f)

        self._all_fonts = ordered
        self._refresh_list(self._all_fonts)

    def _add_local_font(self):
        # 1. Resolve top-level window for dialog parenting before closing popover
        popover_menu = self.window()
        top_window = None
        if popover_menu and hasattr(popover_menu, "parent") and popover_menu.parent():
            top_window = popover_menu.parent().window()
        if not top_window:
            top_window = QApplication.activeWindow()

        # 2. Close popover menu immediately so it releases modal grab and doesn't abort the native dialog
        if popover_menu and hasattr(popover_menu, "close"):
            popover_menu.close()

        # 3. Open native dialog slightly deferred so QMenu event loop terminates completely
        QTimer.singleShot(50, lambda: self._open_font_file_dialog(top_window))

    def _open_font_file_dialog(self, parent_window):
        font_path, _ = QFileDialog.getOpenFileName(
            parent_window,
            "Add a local font to Skynotes",
            str(Path.home()),
            "Font files (*.ttf *.otf *.ttc *.otc);;All files (*.*)"
        )
        if not font_path:
            return

        source = Path(font_path)
        if not source.exists() or not source.is_file():
            return

        LOCAL_FONTS_DIR.mkdir(parents=True, exist_ok=True)
        destination = LOCAL_FONTS_DIR / source.name

        try:
            if destination.resolve() != source.resolve():
                shutil.copy2(source, destination)

            dest_str = str(destination.resolve()).replace("\\", "/")
            font_id = QFontDatabase.addApplicationFont(dest_str)
            if font_id < 0:
                with open(destination, "rb") as f:
                    font_id = QFontDatabase.addApplicationFontFromData(f.read())

            families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []

            if not families:
                # Fallback: check all families in database for matching name
                all_fams = QFontDatabase.families()
                stem = source.stem.replace("-", " ").replace("_", " ")
                matching = [f for f in all_fams if f.lower() == stem.lower() or f.lower().startswith(source.stem.lower())]
                if matching:
                    families = matching

            if not families:
                if destination.resolve() != source.resolve():
                    destination.unlink(missing_ok=True)
                QMessageBox.warning(
                    parent_window,
                    "Font could not be added",
                    "Skynotes could not read this font file. Choose a valid TTF, OTF, TTC, or OTC file."
                )
                return

            for family in families:
                if family not in self._all_fonts:
                    self._all_fonts.append(family)
            self._all_fonts.sort(key=str.casefold)
            self.current_font = families[0]
            self._refresh_list(self._all_fonts)
            self.font_selected.emit(families[0])

            if parent_window and hasattr(parent_window, "status_bar") and parent_window.status_bar:
                parent_window.status_bar.showMessage(f"Font '{families[0]}' added and selected.", 3000)

        except Exception as exc:
            QMessageBox.warning(parent_window, "Could not add font", str(exc))

    def _refresh_list(self, fonts: List[str]):
        self.font_list.clear()
        check_icon = get_fa_icon("check", self.theme, 11)

        for font_name in fonts:
            item = QListWidgetItem(font_name)
            # Render each font item using its actual font
            item_font = QFont(font_name, 11)
            item.setFont(item_font)
            item.setSizeHint(QSize(236, 28))

            if font_name.lower() == self.current_font.lower():
                item.setIcon(check_icon)

            self.font_list.addItem(item)

        # Scroll to selected font
        matches = self.font_list.findItems(self.current_font, Qt.MatchFlag.MatchFixedString)
        if matches:
            self.font_list.setCurrentItem(matches[0])
            self.font_list.scrollToItem(matches[0])

    def _filter_fonts(self, query: str):
        q = query.strip().lower()
        if not q:
            self._refresh_list(self._all_fonts)
            return

        filtered = [f for f in self._all_fonts if q in f.lower()]
        self._refresh_list(filtered)

    def _focus_list_down(self):
        if self.font_list.count() > 0:
            curr = self.font_list.currentRow()
            next_row = min(curr + 1, self.font_list.count() - 1) if curr >= 0 else 0
            self.font_list.setCurrentRow(next_row)
            self.font_list.setFocus()

    def _on_item_clicked(self, item: QListWidgetItem):
        if item:
            font_name = item.text()
            self.current_font = font_name
            self.font_selected.emit(font_name)

    def set_current_font(self, font_name: str):
        self.current_font = font_name
        self._refresh_list(self._all_fonts)

    def showEvent(self, event):
        super().showEvent(event)
        self.search_input.clear()
        self.search_input.setFocus()

    def apply_theme(self, theme: str):
        self.theme = theme
        t = get_tokens(theme)
        self.lbl_search_icon.setPixmap(get_fa_icon("search", theme, 12).pixmap(12, 12))
        self.btn_add_local_font.setIcon(get_fa_icon("plus", theme, 12))

        self.setStyleSheet(f"""
            QWidget#fontPopoverContent {{
                background-color: {t.bg_surface};
                border: 1px solid {t.border_medium};
                border-radius: 8px;
                color: {t.text_primary};
                font-family: 'Segoe UI', -apple-system, sans-serif;
            }}
            QFrame#fontSearchBox {{
                background-color: {t.bg_input};
                border: 1px solid {t.border_medium};
                border-radius: 6px;
            }}
            QLineEdit#fontSearchInput {{
                background: transparent;
                border: none;
                color: {t.text_primary};
                font-size: 11px;
                padding: 1px;
            }}
            QLineEdit#fontSearchInput:focus {{
                outline: none;
            }}
            QPushButton#addLocalFontButton {{
                text-align: left;
                background-color: {t.bg_surface_elevated};
                border: 1px solid {t.border_medium};
                border-radius: 6px;
                color: {t.text_primary};
                min-height: 28px;
                padding: 2px 8px;
            }}
            QPushButton#addLocalFontButton:hover {{
                background-color: {t.accent_subtle};
                border-color: {t.accent_border};
                color: {t.accent};
            }}
            QListWidget#fontListWidget {{
                background-color: {t.bg_surface};
                border: none;
                outline: none;
            }}
            QListWidget#fontListWidget::item {{
                padding: 4px 8px;
                border-radius: 5px;
                color: {t.text_primary};
            }}
            QListWidget#fontListWidget::item:hover {{
                background-color: {t.bg_surface_hover};
            }}
            QListWidget#fontListWidget::item:selected {{
                background-color: {t.accent};
                color: {t.text_on_accent};
            }}
        """)


class FontPopover(QMenu):
    """Desktop popover menu hosting the font selection list."""

    font_chosen = pyqtSignal(str)

    def __init__(self, current_font: str = "Segoe UI", theme: str = "dark", parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setObjectName("fontPopoverMenu")
        self.content = FontPopoverContent(current_font=current_font, theme=theme, parent=self)
        self.content.font_selected.connect(self._on_font_selected)

        action = QWidgetAction(self)
        action.setDefaultWidget(self.content)
        self.addAction(action)
        self.set_theme(theme)

    def _on_font_selected(self, font_name: str):
        self.close()
        self.font_chosen.emit(font_name)

    def set_current_font(self, font_name: str):
        self.content.set_current_font(font_name)

    def set_theme(self, theme: str):
        t = get_tokens(theme)
        self.setStyleSheet(f"""
            QMenu#fontPopoverMenu {{
                background-color: transparent;
                border: none;
                padding: 0px;
            }}
        """)
        self.content.apply_theme(theme)


class FontDropdownButton(QFrame):
    """Compact button showing selected font name on the left and a downward chevron on the right."""

    font_changed = pyqtSignal(str)

    def __init__(self, current_font: str = "Segoe UI", theme: str = "dark", parent=None):
        super().__init__(parent)
        self.setObjectName("fontDropdownBtn")
        self.current_font = current_font
        self.theme = theme
        self.popover = FontPopover(current_font=current_font, theme=theme, parent=self)
        self.popover.font_chosen.connect(self._on_font_chosen)

        self.setFixedHeight(26)
        self.setMinimumWidth(0)
        self.setMaximumWidth(1000)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(f"Font: {current_font} (Click to change)")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 0, 6, 0)
        layout.setSpacing(4)

        # 1. Selected Font Name (left)
        self.lbl_name = ElidedFontLabel(self.current_font)
        self.lbl_name.setObjectName("lblFontName")
        self.lbl_name.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.lbl_name, 1)

        # 2. Downward Chevron Icon (right)
        self.lbl_chevron = QLabel()
        self.lbl_chevron.setObjectName("lblFontChevron")
        self.lbl_chevron.setFixedSize(10, 10)
        self.lbl_chevron.setStyleSheet("background: transparent; border: none;")
        self.lbl_chevron.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.lbl_chevron, 0, Qt.AlignmentFlag.AlignCenter)

        self._update_display()
        self.apply_theme(theme)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._open_popover()
        super().mousePressEvent(event)

    def _update_display(self):
        self.lbl_name.setText(self.current_font)
        # Display font name using its actual font
        font_name = self.current_font or "Segoe UI"
        preview_font = QFont(font_name, 10)
        preview_font.setPointSize(10)
        self.lbl_name.setFont(preview_font)
        self.setToolTip(f"Font: {self.current_font} (Click to change)")

    def _open_popover(self):
        pos = self.mapToGlobal(QPoint(0, self.height() + 4))
        self.popover.set_current_font(self.current_font)
        self.popover.exec(pos)

    def _on_font_chosen(self, font_name: str):
        self.current_font = font_name
        self._update_display()
        self.font_changed.emit(font_name)

    def set_font_family(self, font_name: str):
        self.current_font = font_name
        self._update_display()
        self.popover.set_current_font(font_name)

    def apply_theme(self, theme: str):
        self.theme = theme
        t = get_tokens(theme)
        self.lbl_chevron.setPixmap(get_fa_icon("chevron_down", theme, 9, custom_color="#0ea5e9").pixmap(9, 9))

        self.setStyleSheet(f"""
            QFrame#fontDropdownBtn {{
                background-color: transparent;
                border: none;
                border-radius: 6px;
            }}
            QFrame#fontDropdownBtn:hover {{
                background-color: {t.bg_surface_hover};
            }}
            QLabel#lblFontName {{
                color: {t.text_primary};
                font-size: 11px;
                font-weight: 500;
            }}
        """)
        self.popover.set_theme(theme)


class FontTextInputWidget(QFrame):
    """Compact font-family picker used by the editor ribbon."""
    font_changed = pyqtSignal(str)     # (font_family)

    def __init__(self, current_font: str = "Segoe UI", theme: str = "dark", parent=None):
        super().__init__(parent)
        self.setObjectName("fontTextInputFrame")
        self.current_font = current_font
        self.theme = theme
        self.editor = None

        self._init_ui()
        self.apply_theme(theme)

    def _init_ui(self):
        self.setFixedHeight(30)
        self.setFixedWidth(160)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 2, 3, 2)
        layout.setSpacing(4)

        # Font selector only: the old unrelated text-entry field made this control
        # unnecessarily wide and looked like a second document input.
        self.font_btn = FontDropdownButton(current_font=self.current_font, theme=self.theme, parent=self)
        self.font_btn.font_changed.connect(self._on_font_changed)
        layout.addWidget(self.font_btn, 1)

    def set_editor(self, editor):
        """Optionally links directly to a document editor for automatic text insertion."""
        self.editor = editor

    def _on_font_changed(self, font_name: str):
        self.current_font = font_name
        if self.editor:
            fmt = QTextCharFormat()
            fmt.setFontFamilies([font_name])
            cursor = self.editor.textCursor()
            if cursor.hasSelection():
                cursor.mergeCharFormat(fmt)
            self.editor.mergeCurrentCharFormat(fmt)
        self.font_changed.emit(font_name)

    def set_font_family(self, font_name: str):
        self.current_font = font_name
        self.font_btn.set_font_family(font_name)

    def setCurrentFont(self, font: QFont):
        """Compatibility method for QFontComboBox drop-in replacement."""
        self.set_font_family(font.family())

    def currentFont(self) -> QFont:
        """Compatibility method returning current font as QFont."""
        return QFont(self.current_font or "Segoe UI", 10)

    def apply_theme(self, theme: str):
        self.theme = theme
        t = get_tokens(theme)

        self.font_btn.apply_theme(theme)
        self.setStyleSheet(f"""
            QFrame#fontTextInputFrame {{
                background-color: {t.bg_input};
                border: 1px solid {t.border_medium};
                border-radius: 9px;
            }}
            QFrame#fontTextInputFrame:hover {{
                border-color: {t.border_focus};
            }}
        """)

