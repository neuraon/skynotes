from typing import Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QToolButton,
    QListWidget, QListWidgetItem, QTreeWidget, QTreeWidgetItem,
    QMenu, QInputDialog, QMessageBox, QLabel, QFrame
)
from PyQt6.QtCore import pyqtSignal, Qt, QSize, QPoint
from PyQt6.QtGui import QIcon, QAction
from app.core.storage import storage
from app.ui.icons import get_fa_icon
from app.config import config


from app.ui.style import get_tokens


class ElidedLabel(QLabel):
    """QLabel that automatically truncates text with an ellipsis when width is constrained."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._full_text = text
        self.setMinimumWidth(30)
        self._update_elided_text()

    def set_full_text(self, text: str):
        self._full_text = text
        self.setToolTip(text)
        self._update_elided_text()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided_text()

    def _update_elided_text(self):
        metrics = self.fontMetrics()
        elided = metrics.elidedText(self._full_text, Qt.TextElideMode.ElideRight, max(10, self.width()))
        self.setText(elided)


class NoteItemWidget(QFrame):
    """Custom interactive note row widget with file icon, title, active state, and calm square hover action button."""

    selected = pyqtSignal(int)
    delete_requested = pyqtSignal(int, str)
    context_menu_requested = pyqtSignal(int, QPoint)

    def __init__(self, note_id: int, title: str, is_pinned: bool, is_active: bool = False, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.note_id = note_id
        self.title_text = title
        self.is_pinned = is_pinned
        self.is_active = is_active
        self.is_hovered = False
        self.theme = theme
        self.setObjectName("noteItemWidget")
        self._init_ui()
        self.update_style()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 8, 4)
        layout.setSpacing(8)

        # File icon
        self.lbl_icon = QLabel()
        self.lbl_icon.setFixedSize(14, 14)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setStyleSheet("background: transparent;")
        layout.addWidget(self.lbl_icon)

        # Pin badge
        if self.is_pinned:
            self.lbl_pin = QLabel()
            self.lbl_pin.setFixedSize(14, 14)
            self.lbl_pin.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.lbl_pin.setStyleSheet("background: transparent;")
            layout.addWidget(self.lbl_pin)

        # Note title with auto-ellipsis
        self.lbl_title = ElidedLabel(self.title_text)
        self.lbl_title.setToolTip(self.title_text)
        self.lbl_title.setStyleSheet("background: transparent; border: none; font-size: 12px;")
        layout.addWidget(self.lbl_title, 1)

        # Calm Square Hover Action Button (24x24 square, non-destructive hover)
        self.btn_delete = QToolButton()
        self.btn_delete.setObjectName("noteDeleteBtn")
        self.btn_delete.setFixedSize(24, 24)
        self.btn_delete.setIconSize(QSize(13, 13))
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.setToolTip("Note Options / Delete")
        sp = self.btn_delete.sizePolicy()
        sp.setRetainSizeWhenHidden(True)
        self.btn_delete.setSizePolicy(sp)
        self.btn_delete.setVisible(False)
        self.btn_delete.clicked.connect(self._on_delete_clicked)
        layout.addWidget(self.btn_delete)

    def _on_delete_clicked(self):
        self.delete_requested.emit(self.note_id, self.title_text)

    def set_active(self, active: bool):
        self.is_active = active
        self.update_style()

    def set_theme(self, theme: str):
        self.theme = theme
        self.update_style()

    def update_style(self):
        tokens = get_tokens(self.theme)
        if self.is_active:
            bg = tokens.accent_subtle
            border_left = f"3px solid {tokens.accent}"
            text_color = tokens.text_primary
            font_weight = "600"
            btn_hover_bg = tokens.bg_surface_active
        elif self.is_hovered:
            bg = tokens.bg_surface_hover
            border_left = "3px solid transparent"
            text_color = tokens.text_primary
            font_weight = "500"
            btn_hover_bg = tokens.bg_surface_active
        else:
            bg = "transparent"
            border_left = "3px solid transparent"
            text_color = tokens.text_primary
            font_weight = "normal"
            btn_hover_bg = tokens.bg_surface_hover

        self.setStyleSheet(f"""
            QFrame#noteItemWidget {{
                background-color: {bg};
                border-left: {border_left};
                border-radius: 6px;
            }}
            QLabel {{
                color: {text_color};
                font-weight: {font_weight};
                background: transparent;
            }}
            QToolButton#noteDeleteBtn {{
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 0px;
            }}
            QToolButton#noteDeleteBtn:hover {{
                background-color: {btn_hover_bg};
                border: 1px solid {tokens.border_medium};
            }}
        """)
        self.lbl_icon.setPixmap(get_fa_icon("file", self.theme, 13).pixmap(13, 13))
        self.btn_delete.setIcon(get_fa_icon("ellipsis_vertical", self.theme, 12))
        if hasattr(self, "lbl_pin"):
            self.lbl_pin.setPixmap(get_fa_icon("bookmark", self.theme, 12).pixmap(12, 12))

    def enterEvent(self, event):
        self.is_hovered = True
        self.btn_delete.setVisible(True)
        self.update_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.is_hovered = False
        self.btn_delete.setVisible(False)
        self.update_style()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.selected.emit(self.note_id)
        elif event.button() == Qt.MouseButton.RightButton:
            self.context_menu_requested.emit(self.note_id, event.globalPosition().toPoint())
        super().mousePressEvent(event)


class NotesSidebar(QFrame):
    """Sidebar navigation for folders, note lists, search, and document management."""

    note_selected = pyqtSignal(int)      # note_id
    note_created = pyqtSignal()
    note_deleted = pyqtSignal(int)
    note_renamed = pyqtSignal(int, str)
    collapse_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebarFrame")
        self.setMinimumWidth(240)
        self.setMaximumWidth(380)
        self.current_folder_id: Optional[int] = None
        self.current_note_id: Optional[int] = None
        self._current_theme: str = config.get("theme", "dark")
        self._init_ui()
        self.apply_theme_icons(self._current_theme)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(12)

        # Header Title with Collapse Button
        title_box = QHBoxLayout()
        title_box.setSpacing(8)

        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(16, 16)
        self.lbl_logo.setStyleSheet("background: transparent;")
        title_box.addWidget(self.lbl_logo)

        self.lbl_app = QLabel("Skynotes")
        self.lbl_app.setStyleSheet("font-size: 15px; font-weight: 700; background: transparent;")
        title_box.addWidget(self.lbl_app)
        title_box.addStretch()

        self.btn_collapse = QPushButton()
        self.btn_collapse.setFixedSize(26, 26)
        self.btn_collapse.setToolTip("Collapse Notes Sidebar (Ctrl+Shift+S)")
        self.btn_collapse.clicked.connect(self.collapse_requested.emit)
        title_box.addWidget(self.btn_collapse)

        layout.addLayout(title_box)

        # Search Bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search notes...")
        self.search_bar.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.search_bar)

        # Top Buttons: "New Note", "New Folder"
        btn_box = QHBoxLayout()
        self.btn_new_note = QPushButton(" New Note")
        self.btn_new_note.setObjectName("primaryButton")
        self.btn_new_note.clicked.connect(self._create_new_note)
        btn_box.addWidget(self.btn_new_note)

        self.btn_new_folder = QPushButton()
        self.btn_new_folder.setToolTip("New Folder")
        self.btn_new_folder.setFixedSize(30, 30)
        self.btn_new_folder.clicked.connect(self._create_new_folder)
        btn_box.addWidget(self.btn_new_folder)
        layout.addLayout(btn_box)

        # Folders List / Selector
        self.lbl_folders = QLabel("FOLDERS")
        layout.addWidget(self.lbl_folders)

        self.folder_tree = QTreeWidget()
        self.folder_tree.setHeaderHidden(True)
        self.folder_tree.setFixedHeight(120)
        self.folder_tree.itemClicked.connect(self._on_folder_selected)
        layout.addWidget(self.folder_tree)

        # Notes Section Header
        self.lbl_notes = QLabel("NOTES")
        layout.addWidget(self.lbl_notes)

        # Notes List Widget
        self.notes_list = QListWidget()
        self.notes_list.setObjectName("notesList")
        self.notes_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.notes_list.customContextMenuRequested.connect(self._show_note_context_menu)
        self.notes_list.currentItemChanged.connect(self._on_current_item_changed)
        layout.addWidget(self.notes_list)

    def apply_theme_icons(self, theme: str = None):
        """Refreshes sidebar buttons, folders, labels, and note items with theme-aware Font Awesome icons and tokens."""
        if theme is None:
            theme = config.get("theme", "dark")
        self._current_theme = theme
        tokens = get_tokens(theme)

        self.lbl_logo.setPixmap(get_fa_icon("file", theme, 16).pixmap(16, 16))
        self.lbl_app.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {tokens.accent}; background: transparent;")
        self.lbl_folders.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {tokens.text_muted}; margin-top: 6px; letter-spacing: 0.5px; background: transparent;")
        self.lbl_notes.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {tokens.text_muted}; margin-top: 6px; letter-spacing: 0.5px; background: transparent;")

        self.btn_collapse.setIcon(get_fa_icon("chevron_left", theme, 12))
        self.btn_collapse.setIconSize(QSize(12, 12))
        self.btn_new_note.setIcon(get_fa_icon("plus", theme, 16, custom_color="#ffffff"))
        self.btn_new_note.setIconSize(QSize(16, 16))
        self.btn_new_folder.setIcon(get_fa_icon("folder", theme, 16))
        self.btn_new_folder.setIconSize(QSize(16, 16))

        if not hasattr(self, "search_action"):
            self.search_action = self.search_bar.addAction(
                get_fa_icon("search", theme, 14),
                QLineEdit.ActionPosition.LeadingPosition
            )
        else:
            self.search_action.setIcon(get_fa_icon("search", theme, 14))

        self.refresh_folders()
        for i in range(self.notes_list.count()):
            item = self.notes_list.item(i)
            widget = self.notes_list.itemWidget(item)
            if widget and hasattr(widget, "set_theme"):
                widget.set_theme(theme)

    def apply_theme(self, theme: str):
        self.apply_theme_icons(theme)

    def refresh_folders(self):
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        selected_folder_id = self.current_folder_id
        self.folder_tree.clear()
        
        # Add "All Notes" root item
        all_item = QTreeWidgetItem(["All Notes"])
        all_item.setIcon(0, get_fa_icon("folder_open", theme, 14))
        all_item.setData(0, Qt.ItemDataRole.UserRole, None)
        self.folder_tree.addTopLevelItem(all_item)

        folders = storage.get_folders()
        by_parent = {}
        for folder in folders:
            by_parent.setdefault(folder["parent_id"], []).append(folder)

        selected_item = all_item if selected_folder_id is None else None

        def add_children(parent_item, parent_id):
            nonlocal selected_item
            for folder in by_parent.get(parent_id, []):
                item = QTreeWidgetItem([folder["name"]])
                item.setIcon(0, get_fa_icon("folder", theme, 14))
                item.setData(0, Qt.ItemDataRole.UserRole, folder["id"])
                parent_item.addChild(item) if parent_item else self.folder_tree.addTopLevelItem(item)
                if folder["id"] == selected_folder_id:
                    selected_item = item
                add_children(item, folder["id"])

        add_children(None, None)
        if selected_item is None:
            selected_item = all_item
            self.current_folder_id = None
        self.folder_tree.setCurrentItem(selected_item)

    def refresh_notes(self):
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        self.notes_list.clear()
        query = self.search_bar.text().strip()
        notes = storage.get_notes(folder_id=self.current_folder_id, search_query=query if query else None)

        for n in notes:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, n["id"])
            item.setSizeHint(QSize(200, 36))
            self.notes_list.addItem(item)

            widget = NoteItemWidget(
                note_id=n["id"],
                title=n["title"],
                is_pinned=bool(n["is_pinned"]),
                is_active=(n["id"] == self.current_note_id),
                theme=theme,
                parent=self.notes_list
            )
            widget.selected.connect(self._on_note_selected_id)
            widget.delete_requested.connect(self._confirm_and_delete_note)
            widget.context_menu_requested.connect(self._show_note_context_menu_for_id)
            self.notes_list.setItemWidget(item, widget)

            if n["id"] == self.current_note_id:
                self.notes_list.setCurrentItem(item)

    def _on_note_selected_id(self, note_id: int):
        self.current_note_id = note_id
        self._sync_active_note_item()
        self.note_selected.emit(note_id)

    def _on_current_item_changed(self, current: QListWidgetItem, previous: QListWidgetItem):
        if not current:
            return
        note_id = current.data(Qt.ItemDataRole.UserRole)
        if note_id and note_id != self.current_note_id:
            self.current_note_id = note_id
            self._sync_active_note_item()
            self.note_selected.emit(note_id)

    def _sync_active_note_item(self):
        for i in range(self.notes_list.count()):
            item = self.notes_list.item(i)
            nid = item.data(Qt.ItemDataRole.UserRole)
            is_active = (nid == self.current_note_id)
            if is_active:
                self.notes_list.blockSignals(True)
                self.notes_list.setCurrentItem(item)
                self.notes_list.blockSignals(False)
            widget = self.notes_list.itemWidget(item)
            if widget and hasattr(widget, "set_active"):
                widget.set_active(is_active)

    def _confirm_and_delete_note(self, note_id: int, title: str):
        confirm = QMessageBox.question(
            self, "Delete Note",
            f"Are you sure you want to delete '{title}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            storage.delete_note(note_id)
            self.refresh_notes()
            self.note_deleted.emit(note_id)

    def _on_search_changed(self, text: str):
        self.refresh_notes()

    def _on_folder_selected(self, item: QTreeWidgetItem, column: int):
        folder_id = item.data(0, Qt.ItemDataRole.UserRole)
        self.current_folder_id = folder_id
        self.refresh_notes()

    def _create_new_note(self):
        note_id = storage.create_note(
            title="Untitled Note",
            folder_id=self.current_folder_id,
            content_html="<p></p>",
            content_plain=""
        )
        self.current_note_id = note_id
        self.refresh_notes()
        self.note_selected.emit(note_id)
        self.note_created.emit()

    def _create_new_folder(self):
        name, ok = QInputDialog.getText(self, "New Folder", "Folder name:")
        if ok and name.strip():
            new_folder_id = storage.create_folder(name.strip(), parent_id=self.current_folder_id)
            self.current_folder_id = new_folder_id
            self.refresh_folders()
            self.refresh_notes()

    def _show_note_context_menu(self, pos):
        item = self.notes_list.itemAt(pos)
        if not item:
            return
        note_id = item.data(Qt.ItemDataRole.UserRole)
        self._show_note_context_menu_for_id(note_id, self.notes_list.mapToGlobal(pos))

    def _show_note_context_menu_for_id(self, note_id: int, global_pos: QPoint):
        note = storage.get_note(note_id)
        if not note:
            return

        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        menu = QMenu(self)

        # Pin / Unpin
        pin_text = "Unpin Note" if note["is_pinned"] else "Pin to Top"
        action_pin = menu.addAction(get_fa_icon("bookmark", theme, 14), pin_text)

        # Rename
        action_rename = menu.addAction(get_fa_icon("pen", theme, 16), "Rename Note")

        menu.addSeparator()

        # Delete
        action_delete = menu.addAction(get_fa_icon("trash", theme, 16), "Delete Note")

        action = menu.exec(global_pos)
        if action == action_pin:
            storage.update_note(note_id, is_pinned=0 if note["is_pinned"] else 1)
            self.refresh_notes()
        elif action == action_rename:
            new_title, ok = QInputDialog.getText(self, "Rename Note", "New Title:", text=note["title"])
            if ok and new_title.strip():
                title = new_title.strip()
                storage.update_note(note_id, title=title)
                self.refresh_notes()
                self.note_renamed.emit(note_id, title)
        elif action == action_delete:
            self._confirm_and_delete_note(note_id, note["title"])

    def select_first_note(self):
        if self.notes_list.count() > 0:
            first_item = self.notes_list.item(0)
            note_id = first_item.data(Qt.ItemDataRole.UserRole)
            self.current_note_id = note_id
            self._sync_active_note_item()
            self.note_selected.emit(note_id)
