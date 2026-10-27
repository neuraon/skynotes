import time
from pathlib import Path
from typing import Optional
from PyQt6.QtWidgets import (
    QMainWindow, QSplitter, QStatusBar, QFileDialog, QMessageBox, QDialog,
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton
)
from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QKeySequence, QDesktopServices, QIcon, QShortcut
from app.ui.desktop_menu import DesktopMenuBar, DesktopDropdownMenu

try:
    from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
    HAS_PRINT_SUPPORT = True
except ImportError:
    HAS_PRINT_SUPPORT = False

from app.config import config
from app.core.storage import storage
from app.core.exporter import Exporter
from app.core.nt_format import NTDocument, NTFormatError, UnsupportedNTVersion, load_nt, save_nt, with_nt_extension
from app.ui.sidebar import NotesSidebar
from app.ui.editor import DocumentEditor
from app import __version__
from app.ui.ribbon import RibbonBar
from app.ui.ai_panel import AIPanel
from app.ui.model_dialog import ModelDialog
from app.ui.ai_settings_dialog import AISettingsDialog
from app.ai.gguf_engine import engine
from app.ai.worker import ModelLoadWorker
from app.ui.style import get_stylesheet, get_tokens
from app.ui.icons import get_fa_icon, get_zoom_icon


class MainWindow(QMainWindow):
    """Main desktop application window for Skynotes."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SkyNotes by Neuraon - Offline Word & Local AI")
        icon_path = Path(__file__).resolve().parent / "assets" / "skynotes-app-icon.ico"
        if not icon_path.is_file():
            icon_path = icon_path.with_suffix(".png")
        self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(1380, 860)
        self.setMinimumSize(960, 600)

        self.current_note_id: Optional[int] = None
        self.current_nt_path: Optional[Path] = None
        self.is_loading_note = False

        self.sidebar_last_width = 260
        self.ai_panel_last_width = 320

        self.has_unsaved_changes = False
        self.first_unsaved_time: Optional[float] = None
        self._close_after_model_restore = False
        self.model_restore_worker = None

        # Auto-save timer (5 seconds)
        auto_save_ms = 5000
        config.set("auto_save_interval", auto_save_ms)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(auto_save_ms)
        self.save_timer.timeout.connect(self._auto_save_current_note)

        self._init_ui()
        self._setup_menu_bar()
        self._apply_theme()

        # Start with all windows active: load active note if available, and focus the editor
        if self.sidebar.notes_list.count() > 0:
            self.sidebar.select_first_note()
        self.editor.text_edit.setFocus()
        if config.get("restore_model_on_startup", False):
            QTimer.singleShot(0, self._restore_saved_model)
        else:
            self.ai_panel.update_model_status()

    def _init_ui(self):
        # 1. Editor Canvas
        self.editor = DocumentEditor()
        self.editor.note_modified.connect(self._on_editor_modified)
        self.editor.ai_requested.connect(self._on_editor_ai_requested)
        self.editor.ai_preset_requested.connect(self._on_editor_preset_requested)

        # 2. Word-like Ribbon Bar
        self.ribbon = RibbonBar(self.editor.text_edit, self)
        self.ribbon.attach_page_settings_control(self.editor)
        self.ribbon.page_size_changed.connect(self.editor.set_page_size)
        self.ribbon.pages_requested.connect(lambda: self.editor.show_pages_panel(self.editor.btn_page_settings))
        self.ribbon.margins_changed.connect(self.editor.set_margins)
        self.ribbon.page_border_requested.connect(self._open_page_border_dialog)
        self.ribbon.zoom_changed.connect(self.editor.set_zoom)
        self.ribbon.fit_width_requested.connect(self.editor.fit_to_width)
        self.ribbon.fit_page_requested.connect(self.editor.fit_to_page)
        self.editor.zoom_changed.connect(self.ribbon.set_zoom_text)
        self.ribbon.toggle_sidebar_clicked.connect(self._toggle_sidebar)
        self.ribbon.toggle_ai_clicked.connect(self._toggle_ai_panel)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.ribbon)

        # 3. Sidebar (Notes & Folders)
        self.sidebar = NotesSidebar(self)
        self.sidebar.note_selected.connect(self._load_note)
        self.sidebar.note_deleted.connect(self._on_note_deleted)
        self.sidebar.note_renamed.connect(self._on_note_renamed)
        self.sidebar.collapse_requested.connect(self._collapse_sidebar)

        # 4. AI Assistant Panel
        self.ai_panel = AIPanel(self._get_active_note_data, self)
        self.ai_panel.insert_to_note_requested.connect(self._on_insert_ai_text)
        self.ai_panel.replace_selection_requested.connect(self._on_replace_ai_selection)
        self.ai_panel.source_open_requested.connect(self._open_ai_source)
        self.ai_panel.collapse_requested.connect(self._collapse_ai_panel)
        self.editor.text_edit.selectionChanged.connect(
            lambda: self.ai_panel.set_selection_context(bool(self.editor.get_selected_text()))
        )

        # 5. Main Horizontal Splitter (with visible draggable handles)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setHandleWidth(1)
        self.splitter.addWidget(self.sidebar)
        self.splitter.addWidget(self.editor)
        self.splitter.addWidget(self.ai_panel)

        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)

        # All windows/panels active and visible side-by-side
        self.sidebar.show()
        self.editor.show()
        self.ai_panel.show()
        self.splitter.setSizes([260, 780, 340])
        self.ribbon.set_sidebar_checked(True)
        self.ribbon.set_ai_checked(True)
        self.splitter.setCollapsible(0, False)
        self.splitter.setCollapsible(1, False)
        self.splitter.setCollapsible(2, False)

        self.setCentralWidget(self.splitter)

        # 6. Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.editor.main_layout.removeWidget(self.editor.info_bar)
        self.status_bar.addWidget(self.editor.info_bar, 1)
        self.status_bar.setSizeGripEnabled(False)
        self.status_bar.showMessage("Ready | Local AI · Web search on demand", 2200)

    def _open_ai_source(self, url: str):
        from app.ai.web_search import _public_http_url
        safe_url = _public_http_url(url)
        if not safe_url:
            return
        try:
            from app.ui.source_browser import SourceBrowserDialog
        except ImportError:
            self.status_bar.showMessage("In-app source reading needs PyQt6-WebEngine. Install the project requirements and restart.", 7000)
            return
        if not getattr(self, "source_browser", None):
            self.source_browser = SourceBrowserDialog(self)
        self.source_browser.open_url(safe_url)

    def _setup_menu_bar(self):
        theme = config.get("theme", "dark")
        tokens = get_tokens(theme)

        # 1. Hide native OS menubar and instantiate professional DesktopMenuBar
        self.menuBar().hide()
        self.desktop_menu_bar = DesktopMenuBar(theme=theme, parent=self)
        self.setMenuWidget(self.desktop_menu_bar)

        # 2. Top-level menus with content-aware widths
        menu_file = self.desktop_menu_bar.add_menu("File", width_menu=340)
        menu_edit = self.desktop_menu_bar.add_menu("Edit", width_menu=280)
        menu_settings = self.desktop_menu_bar.add_menu("Settings", width_menu=250)
        menu_ai = self.desktop_menu_bar.add_menu("AI Intelligence", width_menu=300)
        menu_view = self.desktop_menu_bar.add_menu("View", width_menu=280)
        menu_help = self.desktop_menu_bar.add_menu("Help", width_menu=220)
        self.desktop_menu_bar.finish_setup()

        # 3. Create global QActions attached to MainWindow
        self.action_new = QAction("&New Note", self)
        self.action_new.setShortcut(QKeySequence.StandardKey.New)
        self.action_new.triggered.connect(self.sidebar._create_new_note)
        self.addAction(self.action_new)

        self.action_open_nt = QAction("&Open Skynotes Document...", self)
        self.action_open_nt.setShortcut(QKeySequence.StandardKey.Open)
        self.action_open_nt.triggered.connect(self._open_nt_dialog)
        self.addAction(self.action_open_nt)

        self.action_save = QAction("&Save Note", self)
        self.action_save.setShortcut(QKeySequence.StandardKey.Save)
        self.action_save.triggered.connect(self._save_current_note_now)
        self.addAction(self.action_save)

        self.action_save_as_nt = QAction("Save &As Skynotes Document...", self)
        self.action_save_as_nt.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.action_save_as_nt.triggered.connect(self._save_as_nt)
        self.addAction(self.action_save_as_nt)

        self.action_register_nt = QAction("Register .nt File Type...", self)
        self.action_register_nt.triggered.connect(self._register_nt_association)
        self.addAction(self.action_register_nt)

        self.action_print = QAction("&Print...", self)
        self.action_print.setShortcut(QKeySequence("Ctrl+P"))
        self.action_print.triggered.connect(self._print_document)
        self.addAction(self.action_print)

        self.action_pdf = QAction("Export to &PDF...", self)
        self.action_pdf.setShortcut(QKeySequence("Ctrl+Shift+E"))
        self.action_pdf.triggered.connect(self._export_pdf)
        self.addAction(self.action_pdf)

        self.action_html = QAction("Export to &HTML...", self)
        self.action_html.triggered.connect(self._export_html)
        self.addAction(self.action_html)

        self.action_txt = QAction("Export to &Text...", self)
        self.action_txt.triggered.connect(self._export_txt)
        self.addAction(self.action_txt)

        self.action_exit = QAction("E&xit", self)
        self.action_exit.triggered.connect(self.close)
        self.addAction(self.action_exit)

        # Populate File Dropdown (Exact Section 13 Redesign)
        menu_file.add_command("New Note", "Ctrl+N", "plus", tokens.accent, self.action_new.trigger)
        menu_file.add_command("Open Skynotes Document...", "Ctrl+O", "folder_open", tokens.folder_icon, self.action_open_nt.trigger)
        menu_file.add_command("Save Note", "Ctrl+S", "file", tokens.note_icon, self.action_save.trigger)
        menu_file.add_command("Save As Skynotes Document...", "Ctrl+Shift+S", "file", tokens.text_muted, self.action_save_as_nt.trigger)
        menu_file.add_command("Register .nt File Type...", "", "gear", tokens.text_muted, self.action_register_nt.trigger)
        menu_file.add_separator()
        menu_file.add_command("Print...", "Ctrl+P", "print", tokens.text_muted, self.action_print.trigger)
        menu_file.add_command("Export to PDF...", "Ctrl+Shift+E", "file_pdf", tokens.danger, self.action_pdf.trigger)
        menu_file.add_command("Export to HTML...", "", "code", tokens.accent, self.action_html.trigger)
        menu_file.add_command("Export to Text...", "", "file", tokens.text_muted, self.action_txt.trigger)
        menu_file.add_separator()
        menu_file.add_command("Exit", "", "xmark", tokens.text_muted, self.action_exit.trigger)

        # Edit Actions
        self.action_undo = QAction("&Undo", self.editor.text_edit)
        self.action_undo.setShortcut(QKeySequence.StandardKey.Undo)
        self.action_undo.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.action_undo.triggered.connect(self.editor.text_edit.undo)
        self.addAction(self.action_undo)

        self.action_redo = QAction("&Redo", self.editor.text_edit)
        self.action_redo.setShortcut(QKeySequence.StandardKey.Redo)
        self.action_redo.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.action_redo.triggered.connect(self.editor.text_edit.redo)
        self.addAction(self.action_redo)

        self.action_cut = QAction("Cu&t", self.editor.text_edit)
        self.action_cut.setShortcut(QKeySequence.StandardKey.Cut)
        self.action_cut.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.action_cut.triggered.connect(self.editor.text_edit.cut)
        self.addAction(self.action_cut)

        self.action_copy = QAction("&Copy", self.editor.text_edit)
        self.action_copy.setShortcut(QKeySequence.StandardKey.Copy)
        self.action_copy.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.action_copy.triggered.connect(self.editor.text_edit.copy)
        self.addAction(self.action_copy)

        self.action_paste = QAction("&Paste", self.editor.text_edit)
        self.action_paste.setShortcut(QKeySequence.StandardKey.Paste)
        self.action_paste.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.action_paste.triggered.connect(self.editor.text_edit.paste)
        self.addAction(self.action_paste)

        self.action_select_all = QAction("Select &All", self.editor.text_edit)
        self.action_select_all.setShortcut(QKeySequence.StandardKey.SelectAll)
        self.action_select_all.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.action_select_all.triggered.connect(self.editor.text_edit.selectAll)
        self.addAction(self.action_select_all)

        self.action_ai_suggest = QAction("Suggest &Edits for Document", self)
        self.action_ai_suggest.triggered.connect(lambda: self._trigger_ai_panel_task("suggest_edits"))
        self.addAction(self.action_ai_suggest)

        self.action_ai_polish = QAction("&Polish & Fix Grammar", self)
        self.action_ai_polish.triggered.connect(lambda: self._trigger_ai_panel_task("polish"))
        self.addAction(self.action_ai_polish)

        self.action_ai_summarize = QAction("&Summarize in AI Panel", self)
        self.action_ai_summarize.triggered.connect(lambda: self._trigger_ai_panel_task("summarize"))
        self.addAction(self.action_ai_summarize)

        self.action_symbols = QAction("&Symbols & Special Characters...", self)
        self.action_symbols.setShortcut(QKeySequence("Ctrl+Shift+U"))
        self.action_symbols.triggered.connect(self._open_symbols_dialog)
        self.addAction(self.action_symbols)

        # Populate Edit Dropdown
        menu_edit.add_command("Undo", "Ctrl+Z", "undo", tokens.text_muted, self.action_undo.trigger)
        menu_edit.add_command("Redo", "Ctrl+Y", "redo", tokens.text_muted, self.action_redo.trigger)
        menu_edit.add_separator()
        menu_edit.add_command("Cut", "Ctrl+X", "scissors", tokens.text_muted, self.action_cut.trigger)
        menu_edit.add_command("Copy", "Ctrl+C", "copy", tokens.text_muted, self.action_copy.trigger)
        menu_edit.add_command("Paste", "Ctrl+V", "clipboard", tokens.text_muted, self.action_paste.trigger)
        menu_edit.add_command("Select All", "Ctrl+A", "grid", tokens.text_muted, self.action_select_all.trigger)
        menu_edit.add_command("Symbols & Special Characters...", "Ctrl+Shift+U", "shapes", tokens.accent, self.action_symbols.trigger)
        menu_edit.add_separator()
        menu_edit.add_command("Suggest Edits for Document", "", "sparkles", tokens.accent, self.action_ai_suggest.trigger)
        menu_edit.add_command("Polish & Fix Grammar", "", "pen", tokens.accent, self.action_ai_polish.trigger)
        menu_edit.add_command("Summarize in AI Panel", "", "align_left", tokens.accent, self.action_ai_summarize.trigger)

        # Settings Actions
        self.action_model = QAction("&Model Settings...", self)
        self.action_model.setShortcut(QKeySequence("Ctrl+M"))
        self.action_model.triggered.connect(self._open_model_dialog)
        self.addAction(self.action_model)

        self.action_ai_settings = QAction("AI &Writing Settings...", self)
        self.action_ai_settings.triggered.connect(self._open_ai_settings_dialog)
        self.addAction(self.action_ai_settings)

        self.action_page_border = QAction("Page &Border...", self)
        self.action_page_border.triggered.connect(self._open_page_border_dialog)
        self.addAction(self.action_page_border)

        # Populate Settings Dropdown
        menu_settings.add_command("Model Settings...", "Ctrl+M", "gear", tokens.accent, self.action_model.trigger)
        menu_settings.add_command("AI Writing Settings...", "", "sparkles", tokens.accent, self.action_ai_settings.trigger)
        menu_settings.add_separator()
        menu_settings.add_command("Page Border...", "", "square", tokens.accent, self.action_page_border.trigger)

        # AI Intelligence Actions
        self.action_copilot = QAction("&AI Assistant (Ctrl+K)...", self)
        self.action_copilot.setShortcut(QKeySequence("Ctrl+K"))
        self.action_copilot.triggered.connect(self._on_copilot_shortcut)
        self.addAction(self.action_copilot)

        self.action_ai_suggest_main = QAction("&Suggest Edits to Document", self)
        self.action_ai_suggest_main.triggered.connect(lambda: self._trigger_ai_panel_task("suggest_edits"))
        self.addAction(self.action_ai_suggest_main)

        self.action_toggle_ai = QAction("Toggle &AI Side Panel", self)
        self.action_toggle_ai.setShortcut(QKeySequence("Ctrl+Shift+A"))
        self.action_toggle_ai.triggered.connect(self._toggle_ai_panel)
        self.addAction(self.action_toggle_ai)

        # Populate AI Intelligence Dropdown (Exact Section 14 Redesign)
        menu_ai.add_command("AI Assistant (Ctrl+K)...", "Ctrl+K", "sparkles", tokens.accent, self.action_copilot.trigger)
        menu_ai.add_command("Suggest Edits to Document", "", "pen", tokens.accent, self.action_ai_suggest_main.trigger)
        menu_ai.add_separator()
        menu_ai.add_command("Toggle AI Side Panel", "Ctrl+Shift+A", "robot", tokens.text_muted, self.action_toggle_ai.trigger)

        # View Actions
        self.action_toggle_sidebar = QAction("Toggle &Notes Sidebar", self)
        self.action_toggle_sidebar.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.action_toggle_sidebar.triggered.connect(self._toggle_sidebar)
        self.addAction(self.action_toggle_sidebar)

        self.action_pages = QAction("&Pages Panel...", self)
        self.action_pages.setShortcut(QKeySequence("Ctrl+Shift+P"))
        self.action_pages.triggered.connect(lambda: self.editor.show_pages_panel(self.editor.btn_page_settings))
        self.addAction(self.action_pages)

        self.action_dots = QAction("Show &Desk Dot Grid", self)
        self.action_dots.setCheckable(True)
        self.action_dots.setChecked(config.get("show_canvas_dots", False))
        self.action_dots.toggled.connect(self._toggle_canvas_dots)
        self.addAction(self.action_dots)

        self.action_word_suggestions = QAction("Word Suggestions While Typing", self)
        self.action_word_suggestions.setCheckable(True)
        self.action_word_suggestions.setChecked(config.get("word_suggestions", True))
        self.action_word_suggestions.toggled.connect(self._toggle_word_suggestions)
        self.addAction(self.action_word_suggestions)

        self.action_theme = QAction("Toggle &Dark / Light Theme", self)
        self.action_theme.triggered.connect(self._toggle_theme)
        self.addAction(self.action_theme)

        self.action_zoom_in = QAction("Zoom &In", self)
        self.action_zoom_in.setShortcuts([QKeySequence("Ctrl+="), QKeySequence("Ctrl++")])
        self.action_zoom_in.triggered.connect(self.editor.zoom_in)
        self.addAction(self.action_zoom_in)

        self.action_zoom_out = QAction("Zoom &Out", self)
        self.action_zoom_out.setShortcut(QKeySequence("Ctrl+-"))
        self.action_zoom_out.triggered.connect(self.editor.zoom_out)
        self.addAction(self.action_zoom_out)

        self.action_zoom_reset = QAction("&Reset Zoom (100%)", self)
        self.action_zoom_reset.setShortcut(QKeySequence("Ctrl+0"))
        self.action_zoom_reset.triggered.connect(self.editor.reset_zoom)
        self.addAction(self.action_zoom_reset)

        self.action_fit_width = QAction("Fit to &Width", self)
        self.action_fit_width.setShortcut(QKeySequence("Ctrl+Alt+W"))
        self.action_fit_width.triggered.connect(self.editor.fit_to_width)
        self.addAction(self.action_fit_width)

        self.action_fit_page = QAction("Fit to &Page", self)
        self.action_fit_page.setShortcut(QKeySequence("Ctrl+Alt+P"))
        self.action_fit_page.triggered.connect(self.editor.fit_to_page)
        self.addAction(self.action_fit_page)

        # Populate View Dropdown
        menu_view.add_command("Toggle Notes Sidebar", "Ctrl+Shift+S", "file", tokens.note_icon, self.action_toggle_sidebar.trigger)
        menu_view.add_command("Toggle AI Side Panel", "Ctrl+Shift+A", "robot", tokens.text_muted, self.action_toggle_ai.trigger)
        menu_view.add_command("Pages Panel...", "Ctrl+Shift+P", "file", tokens.text_muted, self.action_pages.trigger)
        menu_view.add_command("Page Border...", "", "square", tokens.text_muted, self.action_page_border.trigger)
        menu_view.add_separator()
        self._item_dots = menu_view.add_command("Show Desk Dot Grid", "", "grid", None, self.action_dots.toggle, checkable=True, checked=self.action_dots.isChecked())
        self._item_word_sugg = menu_view.add_command("Word Suggestions While Typing", "", "pen", None, self.action_word_suggestions.toggle, checkable=True, checked=self.action_word_suggestions.isChecked())
        menu_view.add_command("Toggle Dark / Light Theme", "", "sun" if theme == "dark" else "moon", tokens.warning, self.action_theme.trigger)
        menu_view.add_separator()
        menu_view.add_command("Zoom In", "Ctrl+=", "zoom_in", tokens.accent, self.action_zoom_in.trigger)
        menu_view.add_command("Zoom Out", "Ctrl+-", "zoom_out", tokens.accent, self.action_zoom_out.trigger)
        menu_view.add_command("Reset Zoom (100%)", "Ctrl+0", "magnifying_glass", tokens.text_muted, self.action_zoom_reset.trigger)
        menu_view.add_command("Fit to Width", "Ctrl+Alt+W", "arrows_left_right", tokens.text_muted, self.action_fit_width.trigger)
        menu_view.add_command("Fit to Page", "Ctrl+Alt+P", "file", tokens.text_muted, self.action_fit_page.trigger)

        # Help Actions
        self.action_about = QAction("&About SkyNotes", self)
        self.action_about.triggered.connect(self._show_about_dialog)
        self.addAction(self.action_about)

        self.action_github = QAction("Neuraon on &GitHub...", self)
        self.action_github.triggered.connect(lambda: QDesktopServices.openUrl(QUrl("https://github.com/neuraon")))
        self.addAction(self.action_github)

        # Populate Help Dropdown
        menu_help.add_command("About SkyNotes", "", "info", tokens.info, self.action_about.trigger)
        menu_help.add_command("Neuraon on GitHub...", "", "code", tokens.text_muted, self.action_github.trigger)

        # Alt shortcuts for top menubar (Alt+F, Alt+E, Alt+S, Alt+A, Alt+V, Alt+H)
        btn_map = [
            ("Alt+F", self.desktop_menu_bar.buttons[0]),
            ("Alt+E", self.desktop_menu_bar.buttons[1]),
            ("Alt+S", self.desktop_menu_bar.buttons[2]),
            ("Alt+A", self.desktop_menu_bar.buttons[3]),
            ("Alt+V", self.desktop_menu_bar.buttons[4]),
            ("Alt+H", self.desktop_menu_bar.buttons[5]),
        ]
        for key, btn in btn_map:
            sc = QShortcut(QKeySequence(key), self)
            sc.activated.connect(btn.toggle_menu)

        self._apply_menu_icons(theme)

    def _apply_menu_icons(self, theme: str):
        if not hasattr(self, "action_new"):
            return
        self.action_new.setIcon(get_fa_icon("plus", theme, 16))
        self.action_save.setIcon(get_fa_icon("file", theme, 16))
        self.action_print.setIcon(get_fa_icon("print", theme, 16))
        self.action_pdf.setIcon(get_fa_icon("file_pdf", theme, 16))
        self.action_html.setIcon(get_fa_icon("code", theme, 16))
        self.action_txt.setIcon(get_fa_icon("file", theme, 16))
        self.action_exit.setIcon(get_fa_icon("xmark", theme, 16))

        self.action_undo.setIcon(get_fa_icon("undo", theme, 16))
        self.action_redo.setIcon(get_fa_icon("redo", theme, 16))
        self.action_cut.setIcon(get_fa_icon("scissors", theme, 16))
        self.action_copy.setIcon(get_fa_icon("copy", theme, 16))
        self.action_paste.setIcon(get_fa_icon("clipboard", theme, 16))
        self.action_select_all.setIcon(get_fa_icon("grid", theme, 16))

        self.action_ai_suggest.setIcon(get_fa_icon("sparkles", theme, 16))
        self.action_ai_polish.setIcon(get_fa_icon("pen", theme, 16))
        self.action_ai_summarize.setIcon(get_fa_icon("align_left", theme, 16))
        if hasattr(self, "menu_ai_edits"):
            self.menu_ai_edits.setIcon(get_fa_icon("sparkles", theme, 16))

        self.action_copilot.setIcon(get_fa_icon("sparkles", theme, 16))
        self.action_ai_suggest_main.setIcon(get_fa_icon("sparkles", theme, 16))
        self.action_model.setIcon(get_fa_icon("gear", theme, 16))
        self.action_ai_settings.setIcon(get_fa_icon("sparkles", theme, 16))
        self.action_toggle_ai.setIcon(get_fa_icon("robot", theme, 16))

        self.action_toggle_sidebar.setIcon(get_fa_icon("file", theme, 16))
        if hasattr(self, "action_pages"):
            self.action_pages.setIcon(get_fa_icon("file", theme, 16))
        self.action_dots.setIcon(get_fa_icon("grid", theme, 16))
        self.action_theme.setIcon(get_fa_icon("sun" if theme == "dark" else "moon", theme, 16))
        self.action_zoom_in.setIcon(get_zoom_icon(theme, "in", 16))
        self.action_zoom_out.setIcon(get_zoom_icon(theme, "out", 16))
        self.action_zoom_reset.setIcon(get_fa_icon("magnifying_glass", theme, 16))
        if hasattr(self, "action_fit_width"):
            self.action_fit_width.setIcon(get_fa_icon("arrows_left_right", theme, 16))
        if hasattr(self, "action_fit_page"):
            self.action_fit_page.setIcon(get_fa_icon("file", theme, 16))

        self.action_about.setIcon(get_fa_icon("info", theme, 16))
        self.action_github.setIcon(get_fa_icon("code", theme, 16))

    def _apply_theme(self):
        theme = config.get("theme", "dark")
        self.setStyleSheet(get_stylesheet(theme))
        if hasattr(self, "desktop_menu_bar") and hasattr(self.desktop_menu_bar, "apply_theme"):
            self.desktop_menu_bar.apply_theme(theme)
        if hasattr(self, "editor") and hasattr(self.editor, "set_theme"):
            self.editor.set_theme(theme)
        if hasattr(self, "ribbon") and hasattr(self.ribbon, "apply_theme"):
            self.ribbon.apply_theme(theme)
        if hasattr(self, "sidebar") and hasattr(self.sidebar, "apply_theme"):
            self.sidebar.apply_theme(theme)
        if hasattr(self, "ai_panel") and hasattr(self.ai_panel, "apply_theme"):
            self.ai_panel.apply_theme(theme)
        self._apply_menu_icons(theme)

    def _toggle_theme(self):
        current = config.get("theme", "dark")
        new_theme = "light" if current == "dark" else "dark"
        config.set("theme", new_theme)
        self._apply_theme()

    def _toggle_canvas_dots(self, checked: bool):
        if hasattr(self, "_item_dots"):
            self._item_dots.set_checked(checked)
        if hasattr(self, "editor"):
            if hasattr(self.editor, "set_show_dots"):
                self.editor.set_show_dots(checked)
            elif hasattr(self.editor, "canvas_view"):
                self.editor.canvas_view.set_show_dots(checked)

    def _toggle_word_suggestions(self, checked: bool):
        if hasattr(self, "_item_word_sugg"):
            self._item_word_sugg.set_checked(checked)
        config.set("word_suggestions", bool(checked))
        if hasattr(self, "editor") and hasattr(self.editor, "text_edit"):
            self.editor.text_edit.set_word_suggestions_enabled(checked)

    def _load_note(self, note_id: int):
        # Save previous note if modified
        if (self.current_note_id and self.current_note_id != note_id and self.has_unsaved_changes) or (not self.current_note_id and self.has_unsaved_changes):
            self._save_current_note_now()

        note = storage.get_note(note_id)
        if not note:
            return

        native_document = None
        native_path = Path(note["source_path"]) if note.get("source_path") else None
        if native_path:
            try:
                native_document = load_nt(native_path)
            except (NTFormatError, OSError):
                native_path = None

        self.is_loading_note = True
        self.current_note_id = note_id
        self.current_nt_path = native_path
        self.has_unsaved_changes = False
        self.first_unsaved_time = None
        self.editor.set_content(
            native_document.title if native_document else note["title"],
            native_document.html if native_document else note["content_html"],
        )
        if native_document:
            self.editor.set_page_size(native_document.page_size)
            self.editor.set_margins(*native_document.margins_mm)
            if native_document.page_border:
                self.editor.set_page_border(native_document.page_border)
            else:
                self.editor.clear_page_border()
        elif note.get("page_border"):
            try:
                import json
                border_data = json.loads(note["page_border"])
                self.editor.set_page_border(border_data)
            except Exception:
                self.editor.clear_page_border()
        else:
            self.editor.clear_page_border()
        self.ribbon.set_page_size_display(native_document.page_size if native_document else self.editor.current_page_size)
        self.ribbon.set_margins_display(self.editor.current_margins_mm)
        self.is_loading_note = False
        self.setWindowTitle(f"{note['title']} - Skynotes by Neuraon")
        self.status_bar.showMessage(f"Loaded: {note['title']}", 2500)

    def _on_editor_modified(self):
        if self.is_loading_note:
            return
        self.has_unsaved_changes = True
        now = time.time()
        if self.first_unsaved_time is None:
            self.first_unsaved_time = now

        # If changes have been pending for 5 seconds or more, save immediately
        if now - self.first_unsaved_time >= 5.0:
            self.save_timer.stop()
            self._auto_save_current_note()
        else:
            # Otherwise keep the 5-second auto-save countdown active
            if not self.save_timer.isActive():
                self.save_timer.start(5000)

    def _persist_current_note(self, status_msg: str):
        title = self.editor.get_title()
        html = self.editor.get_html()
        plain = self.editor.get_plain_text()

        import json
        border_json = json.dumps(self.editor.get_page_border()) if self.editor.get_page_border() else None
        if not self.current_note_id:
            if (not title or title == "Untitled Document") and not plain.strip():
                return False
            self.current_note_id = storage.create_note(
                title=title if title != "Untitled Document" else "Untitled Note",
                folder_id=self.sidebar.current_folder_id,
                content_html=html,
                content_plain=plain,
                page_border=border_json,
            )
            self.sidebar.current_note_id = self.current_note_id
        else:
            storage.update_note(
                self.current_note_id,
                title=title,
                content_html=html,
                content_plain=plain,
                page_border=border_json,
            )

        if self.current_nt_path:
            try:
                self._write_current_nt(self.current_nt_path)
            except (NTFormatError, OSError) as exc:
                self.status_bar.showMessage("The app note was saved, but the .nt file could not be updated.", 7000)
                QMessageBox.warning(self, "Skynotes document not saved", str(exc))
                return False

        self.has_unsaved_changes = False
        self.first_unsaved_time = None
        self.editor.set_saved_status("Saved")
        self.setWindowTitle(f"{title} - Skynotes by Neuraon")
        self.status_bar.showMessage(status_msg, 2000)
        self.sidebar.refresh_notes()
        return True

    def _auto_save_current_note(self):
        if not self.has_unsaved_changes:
            return
        self._persist_current_note("Auto-saved (5s)")

    def _save_current_note_now(self):
        self.save_timer.stop()
        self._persist_current_note("Note saved successfully.")

    def _nt_document(self) -> NTDocument:
        return NTDocument(
            title=self.editor.get_title(), html=self.editor.get_html(),
            page_size=self.editor.current_page_size,
            margins_mm=tuple(self.editor.current_margins_mm),
            page_border=self.editor.get_page_border(),
        )

    def _write_current_nt(self, path: Path) -> Path:
        saved_path = save_nt(path, self._nt_document())
        self.current_nt_path = saved_path
        return saved_path

    def _open_nt_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Skynotes Document", "", "Skynotes Documents (*.nt)")
        if path:
            self._open_nt_file(path)

    def _open_nt_file(self, path: str | Path):
        # Parse and validate before saving or replacing the current editor state.
        try:
            document = load_nt(path)
        except UnsupportedNTVersion as exc:
            QMessageBox.information(self, "Skynotes document version not supported", str(exc))
            return False
        except (NTFormatError, OSError) as exc:
            QMessageBox.warning(self, "Could not open Skynotes document", str(exc))
            return False

        if self.has_unsaved_changes and not self._persist_current_note("Previous note saved."):
            return False
        try:
            native_path = Path(path).resolve()
            existing = storage.get_note_by_source_path(native_path)
            if existing:
                note_id = existing["id"]
                storage.update_note(note_id, title=document.title, content_html=document.html,
                                    content_plain="", source_path=native_path)
            else:
                note_id = storage.create_note(
                    title=document.title, folder_id=self.sidebar.current_folder_id,
                    content_html=document.html, content_plain="", source_path=native_path,
                )
            self.sidebar.refresh_notes()
            self._load_note(note_id)
            self.is_loading_note = True
            self.editor.set_page_size(document.page_size)
            self.editor.set_margins(*document.margins_mm)
            if document.page_border:
                self.editor.set_page_border(document.page_border)
            else:
                self.editor.clear_page_border()
            self.is_loading_note = False
            self.current_nt_path = native_path
            self.has_unsaved_changes = False
            self.first_unsaved_time = None
            self.setWindowTitle(f"{document.title} - Skynotes by Neuraon")
            self.status_bar.showMessage(f"Opened {Path(path).name}", 3000)
            return True
        except Exception as exc:
            self.is_loading_note = False
            QMessageBox.warning(self, "Could not open Skynotes document", f"The document could not be added to your workspace.\n{exc}")
            return False

    def _save_as_nt(self):
        suggested = with_nt_extension(Path(self.editor.get_title())).name
        path, _ = QFileDialog.getSaveFileName(self, "Save Skynotes Document As", suggested, "Skynotes Documents (*.nt)")
        if not path:
            return False
        target = with_nt_extension(path)
        try:
            target = save_nt(target, self._nt_document())
            self.current_nt_path = target
            if self.current_note_id:
                storage.update_note(self.current_note_id, source_path=target)
            # Keep the existing note index/search database synchronized too.
            if not self._persist_current_note("Skynotes document saved."):
                self.has_unsaved_changes = False
                self.first_unsaved_time = None
                self.editor.set_saved_status("Saved")
            self.status_bar.showMessage(f"Saved {target.name}", 3000)
            return True
        except (NTFormatError, OSError) as exc:
            QMessageBox.warning(self, "Could not save Skynotes document", str(exc))
            return False

    def _register_nt_association(self):
        from app.core.file_association import register_nt_file_association
        success, message = register_nt_file_association()
        if success:
            QMessageBox.information(self, "Skynotes .nt documents", message)
        else:
            QMessageBox.warning(self, "Skynotes .nt documents", message)

    def _on_note_deleted(self, note_id: int):
        if self.current_note_id == note_id:
            self.current_note_id = None
            if self.sidebar.notes_list.count() > 0:
                self.sidebar.select_first_note()
            else:
                self.is_loading_note = True
                self.editor.set_content("Untitled Note", "")
                self.is_loading_note = False
                self.has_unsaved_changes = False
                self.first_unsaved_time = None

    def _on_note_renamed(self, note_id: int, title: str):
        if self.current_note_id == note_id:
            self.editor.title_input.setText(title)
            self.setWindowTitle(f"{title} - Skynotes by Neuraon")

    def _get_active_note_data(self) -> dict:
        return {
            "id": self.current_note_id,
            "title": self.editor.get_title(),
            "plain_text": self.editor.get_plain_text(),
            "selected_text": self.editor.get_selected_text(),
            "editor_cursor": self.editor.text_edit.textCursor()
        }

    def _on_insert_ai_text(self, text: str):
        if not self.editor or not hasattr(self.editor, "text_edit"):
            return
        target = getattr(self.ai_panel, "_target_cursor", None)
        if target and target.document() == self.editor.text_edit.document():
            cursor = target
            if cursor.hasSelection():
                cursor.clearSelection()
        else:
            cursor = self.editor.text_edit.textCursor()

        if not cursor.atStart() and not cursor.atBlockStart():
            cursor.insertText("\n\n")

        cursor.insertText(text)
        self.editor.text_edit.setTextCursor(cursor)
        self.editor.text_edit.setFocus()
        self.ai_panel._target_cursor = None
        self.status_bar.showMessage("AI response inserted into document.", 2500)

    def _on_replace_ai_selection(self, text: str):
        if not self.editor or not hasattr(self.editor, "text_edit"):
            return
        cursor = getattr(self.ai_panel, "_target_cursor", None)
        if not cursor or not cursor.hasSelection() or cursor.document() != self.editor.text_edit.document():
            cursor = self.editor.text_edit.textCursor()
        if not cursor.hasSelection():
            self.status_bar.showMessage("No text selected to replace.", 2500)
            return
        cursor.insertText(text)
        self.editor.text_edit.setTextCursor(cursor)
        self.editor.text_edit.setFocus()
        self.ai_panel._target_cursor = None
        self.status_bar.showMessage("Selection replaced with AI suggestion.", 2500)

    def _trigger_ai_panel_task(self, task_type: str):
        self._show_ai_panel()
        self.ai_panel.execute_task_from_menu(task_type)

    def _on_copilot_shortcut(self):
        self._show_ai_panel()
        selected = self.editor.get_selected_text()
        if selected:
            self.ai_panel.txt_input.setPlainText(f"Regarding: \"{selected}\"\n")
        self.ai_panel.txt_input.setFocus()

    def _on_editor_ai_requested(self, selected_text: str, surrounding_text: str):
        self._show_ai_panel()
        self.ai_panel.set_selection_context(bool(selected_text))
        self.ai_panel.txt_input.setFocus()

    def _on_editor_preset_requested(self, instruction: str, selected_text: str):
        self._show_ai_panel()
        prompt = f"{instruction}\n\nSelected text:\n\"{selected_text}\"" if selected_text else instruction
        self.ai_panel.txt_input.setPlainText(prompt)
        self.ai_panel.txt_input.setFocus()

    def _open_page_border_dialog(self):
        from app.ui.borders import PageBorderDialog
        current_border = self.editor.get_page_border()
        dialog = PageBorderDialog(initial_border=current_border, parent=self)
        dialog.preview_changed.connect(self.editor.preview_page_border)
        dialog.reset_requested.connect(self.editor.reset_page_border)

        if dialog.exec():
            new_border = dialog.get_border_config()
            self.editor.set_page_border(new_border)
            self._on_editor_modified()
        else:
            self.editor.preview_page_border(current_border)

    def _open_symbols_dialog(self):
        if hasattr(self, "ribbon"):
            self.ribbon._open_symbols_panel()

    def _open_model_dialog(self):
        dialog = ModelDialog(self)
        dialog.model_loaded.connect(lambda name: self.ai_panel.update_model_status())
        dialog.center_on_window()
        dialog.exec()

    def _restore_saved_model(self):
        """Restore the previously selected local GGUF asynchronously at application startup."""
        if engine.is_loaded():
            self.ai_panel.update_model_status()
            return

        saved_path = str(config.get("last_model_path", "") or "").strip()
        model_path = Path(saved_path).expanduser() if saved_path else None
        if model_path is None or not model_path.is_file():
            model_directory = Path(config.get("model_directory", "") or "").expanduser()
            try:
                available_models = sorted(model_directory.glob("*.gguf")) if model_directory.is_dir() else []
            except OSError:
                available_models = []
            if len(available_models) == 1:
                model_path = available_models[0]
                config.set("last_model_path", str(model_path))
            elif not saved_path and not available_models:
                self.ai_panel.update_model_status()
                return
            else:
                model_path = None

        if model_path is None:
            self.ai_panel.set_model_status_message(
                "Choose a local model", "warning",
                "Open Settings → Model Settings to select a downloaded GGUF file.",
            )
            self.status_bar.showMessage(
                "Choose your downloaded AI model in Settings → Model Settings.", 8000
            )
            return
        if not engine.is_available():
            self.ai_panel.update_model_status()
            return
        if model_path.suffix.lower() != ".gguf" or not model_path.is_file():
            self.ai_panel.set_model_status_message(
                "Saved model file not found", "warning",
                "Open Settings → Model Settings to select the downloaded GGUF file again.",
            )
            self.status_bar.showMessage(
                "The saved AI model path is unavailable. Choose it again in Settings → Model Settings.", 8000
            )
            return

        self.ai_panel.set_model_status_message("Restoring local model…", "info", model_path.name)
        self.model_restore_worker = ModelLoadWorker(
            model_path=str(model_path),
            n_ctx=config.get("n_ctx", 2048),
            n_threads=config.get("n_threads", 4),
            n_gpu_layers=config.get("n_gpu_layers", 0),
            parent=self,
        )
        self.model_restore_worker.loaded.connect(self._on_saved_model_loaded)
        self.model_restore_worker.error.connect(self._on_saved_model_error)
        self.model_restore_worker.finished.connect(self._on_saved_model_thread_finished)
        self.model_restore_worker.start()

    def _on_saved_model_loaded(self, success: bool, model_name: str):
        if success:
            self.ai_panel.update_model_status()
            self.status_bar.showMessage(f"Local AI model ready: {model_name}", 5000)
        else:
            self._on_saved_model_error("Model loader did not activate the saved file.")

    def _on_saved_model_error(self, _error: str):
        self.ai_panel.set_model_status_message(
            "Could not restore saved model", "danger",
            "Open Settings → Model Settings, select a compatible GGUF file, and load it again.",
        )
        self.status_bar.showMessage(
            "Could not restore the saved AI model. Open Settings → Model Settings to load it again.", 8000
        )

    def _on_saved_model_thread_finished(self):
        if self._close_after_model_restore:
            QTimer.singleShot(0, self.close)

    def _open_ai_settings_dialog(self):
        AISettingsDialog(self).exec()

    def _show_sidebar(self):
        self.sidebar.show()
        sizes = self.splitter.sizes()
        if len(sizes) >= 3:
            w = max(240, self.sidebar_last_width)
            sizes[0] = w
            if sizes[1] > w + 300:
                sizes[1] -= w
            self.splitter.setSizes(sizes)
        self.ribbon.set_sidebar_checked(True)

    def _collapse_sidebar(self):
        sizes = self.splitter.sizes()
        if len(sizes) >= 1 and sizes[0] > 50:
            self.sidebar_last_width = sizes[0]
        self.sidebar.hide()
        self.ribbon.set_sidebar_checked(False)

    def _toggle_sidebar(self):
        if self.sidebar.isVisible():
            self._collapse_sidebar()
        else:
            self._show_sidebar()

    def _show_ai_panel(self):
        self.ai_panel.show()
        sizes = self.splitter.sizes()
        if len(sizes) >= 3:
            w = max(280, self.ai_panel_last_width)
            sizes[2] = w
            if sizes[1] > w + 300:
                sizes[1] -= w
            self.splitter.setSizes(sizes)
        self.ribbon.set_ai_checked(True)

    def _collapse_ai_panel(self):
        sizes = self.splitter.sizes()
        if len(sizes) >= 3 and sizes[2] > 50:
            self.ai_panel_last_width = sizes[2]
        self.ai_panel.hide()
        self.ribbon.set_ai_checked(False)

    def _toggle_ai_panel(self):
        if self.ai_panel.isVisible():
            self._collapse_ai_panel()
        else:
            self._show_ai_panel()

    def _print_document(self):
        if not HAS_PRINT_SUPPORT:
            QMessageBox.warning(self, "Printing", "Print support is not available on this platform.")
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            border = self.editor.get_page_border()
            has_border = False
            apply_to = "whole_document"
            if border and border.get("enabled", True):
                b_style = border.get("style", "solid").lower().replace("-", "_")
                if b_style != "none":
                    b_sides = border.get("sides")
                    has_border = any(b_sides.values()) if isinstance(b_sides, dict) else bool(border.get("all_sides", True))
                apply_to = border.get("apply_to", "whole_document")

            if has_border:
                from PyQt6.QtGui import QAbstractTextDocumentLayout
                res = printer.resolution()
                paint_rect = printer.pageLayout().paintRectPixels(res)
                doc = self.editor.get_document()
                doc.setPageSize(QRectF(paint_rect).size())
                painter = QPainter(printer)
                for page_num in range(doc.pageCount()):
                    if page_num > 0:
                        printer.newPage()
                    w = painter.window().width()
                    h = painter.window().height()
                    rect = QRectF(0, 0, w, h)
                    if apply_to != "first_page" or page_num == 0:
                        Exporter._draw_pdf_border(painter, rect, border, res)
                    painter.save()
                    painter.translate(0, -page_num * h)
                    ctx = QAbstractTextDocumentLayout.PaintContext()
                    ctx.clip = QRectF(0, page_num * h, w, h)
                    doc.documentLayout().draw(painter, ctx)
                    painter.restore()
                painter.end()
            else:
                self.editor.text_edit.print(printer)
            self.status_bar.showMessage("Document sent to printer.", 2500)

    def _export_pdf(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Note to PDF",
            f"{self.editor.get_title()}.pdf",
            "PDF Files (*.pdf)"
        )
        if file_path:
            success = Exporter.export_pdf(
                self.editor.get_document(),
                file_path,
                page_size_name=self.editor.current_page_size,
                margins_mm=self.editor.current_margins_mm,
                border_config=self.editor.get_page_border()
            )
            if success:
                QMessageBox.information(self, "Export Complete", f"Note exported to PDF:\n{file_path}")
            else:
                QMessageBox.critical(self, "Export Failed", "Failed to export document to PDF.")

    def _export_html(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Note to HTML",
            f"{self.editor.get_title()}.html",
            "HTML Files (*.html)"
        )
        if file_path:
            success = Exporter.export_html(self.editor.get_document(), file_path)
            if success:
                QMessageBox.information(self, "Export Complete", f"Note exported to HTML:\n{file_path}")

    def _export_txt(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Note to Text",
            f"{self.editor.get_title()}.txt",
            "Text Files (*.txt)"
        )
        if file_path:
            success = Exporter.export_plain_text(self.editor.get_document(), file_path)
            if success:
                QMessageBox.information(self, "Export Complete", f"Note exported to Text:\n{file_path}")

    def _show_about_dialog(self):
        theme = config.get("theme", "dark")
        tokens = get_tokens(theme)
        dialog = QDialog(self)
        dialog.setWindowTitle("About SkyNotes")
        dialog.setWindowIcon(self.windowIcon())
        dialog.setFixedWidth(560)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(48, 48))
        logo.setAccessibleName("SkyNotes application icon")
        header.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)

        title_block = QVBoxLayout()
        title_block.setSpacing(3)
        title = QLabel("SkyNotes")
        title.setStyleSheet(f"font-size: 22px; font-weight: 700; color: {tokens.text_primary};")
        company = QLabel(f"Built by Neuraon Technologies  ·  Version {__version__}")
        company.setStyleSheet(f"font-size: 12px; color: {tokens.text_muted};")
        title_block.addWidget(title)
        title_block.addWidget(company)
        header.addLayout(title_block, 1)
        layout.addLayout(header)

        body = QLabel(
            "<p>We believe powerful software should feel simple, stay out of the way, "
            "and give people control over their own work.</p>"
            "<p>SkyNotes brings writing, document organization, and local AI together "
            "in one focused desktop workspace. It combines a familiar document-editing "
            "experience with the ability to run compatible AI models directly on your computer.</p>"
            "<p>Your documents stay local. Your models stay local. Your workspace stays yours.</p>"
            "<p>SkyNotes is designed for people who want the capabilities of modern AI "
            "without making their everyday writing workflow complicated.</p>"
            f"<p style='color:{tokens.accent};font-weight:600'>Built with a focus on simplicity, privacy, and useful technology.</p>"
            f"<h3 style='color:{tokens.text_primary};margin-top:16px'>Neuraon Technologies</h3>"
            "<p>Neuraon Technologies builds practical digital products designed to be fast, "
            "intuitive, and genuinely useful. From productivity tools to AI-powered software, "
            "our goal is simple: <b>build technology that people can actually use.</b></p>"
            f"<p><a href='https://skynotes.neuraon.com/' style='color:{tokens.accent}'>SkyNotes website</a>"
            " &nbsp;·&nbsp; "
            f"<a href='https://neuraon.com/' style='color:{tokens.accent}'>Neuraon Technologies</a>"
            " &nbsp;·&nbsp; "
            f"<a href='https://github.com/neuraon' style='color:{tokens.accent}'>GitHub</a></p>"
        )
        body.setWordWrap(True)
        body.setTextFormat(Qt.TextFormat.RichText)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        body.setOpenExternalLinks(True)
        body.setStyleSheet(f"font-size: 13px; color: {tokens.text_secondary}; line-height: 1.45;")
        layout.addWidget(body)

        close = QPushButton("Close")
        close.setObjectName("secondaryButton")
        close.setDefault(True)
        close.clicked.connect(dialog.accept)
        layout.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        dialog.exec()

    def closeEvent(self, event):
        if self.model_restore_worker and self.model_restore_worker.isRunning():
            self._close_after_model_restore = True
            self.status_bar.showMessage("Finishing local model startup before closing…")
            event.ignore()
            return
        # Ensure latest edits are persisted before exit
        if self.current_note_id:
            self._save_current_note_now()
        event.accept()
