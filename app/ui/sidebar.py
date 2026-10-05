import json
from typing import Optional, List, Dict
from datetime import datetime, timezone

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QToolButton,
    QMenu, QMessageBox, QLabel, QFrame, QScrollArea, QDialog,
    QTreeWidget, QTreeWidgetItem, QToolTip, QApplication, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import pyqtSignal, Qt, QSize, QPoint, QMimeData, QTimer, QEvent
from PyQt6.QtGui import QIcon, QAction, QDrag, QPixmap, QPainter, QColor, QFont, QKeySequence, QKeyEvent

from app.core.storage import storage
from app.ui.icons import get_fa_icon
from app.config import config
from app.ui.style import get_tokens, UI

MIME_TYPE_ITEM = "application/x-skynotes-item"


def format_relative_time(date_str: str) -> str:
    """Format an ISO/UTC datetime string into a calm, human-friendly relative label."""
    if not date_str:
        return ""
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        diff = (now - dt).total_seconds()
        if diff < 60:
            return "Just now"
        elif diff < 3600:
            m = max(1, int(diff / 60))
            return f"{m}m ago"
        elif diff < 86400:
            h = max(1, int(diff / 3600))
            return f"{h}h ago"
        elif diff < 86400 * 7:
            d = max(1, int(diff / 86400))
            return f"{d}d ago"
        else:
            return dt.strftime("%b %d")
    except Exception:
        return date_str.split(" ")[0] if " " in date_str else date_str


class ElidedLabel(QLabel):
    """QLabel that automatically truncates text with an ellipsis when width is constrained."""

    double_clicked = pyqtSignal()

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._full_text = text
        self.setMinimumWidth(20)
        self._update_elided_text()

    def set_full_text(self, text: str):
        self._full_text = text
        self.setToolTip(text)
        self._update_elided_text()

    def get_full_text(self) -> str:
        return self._full_text

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided_text()

    def showEvent(self, event):
        super().showEvent(event)
        self._update_elided_text()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            metrics = self.fontMetrics()
            text_width = metrics.horizontalAdvance(self.text())
            # Only trigger rename if double-clicked directly within the filename text boundary
            if event.pos().x() <= text_width + 8:
                self.double_clicked.emit()
                event.accept()
                return
            else:
                # Outside text boundary: ignore so it bubbles to parent FileItemWidget to open
                event.ignore()
                return
        super().mouseDoubleClickEvent(event)

    def _update_elided_text(self):
        metrics = self.fontMetrics()
        elided = metrics.elidedText(self._full_text, Qt.TextElideMode.ElideRight, max(10, self.width()))
        self.setText(elided)


class InlineRenameEdit(QLineEdit):
    """Inline text editor for files and folders with Enter-to-save and Esc-to-cancel."""

    committed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, text: str, theme: str = "dark", parent=None):
        super().__init__(text, parent)
        self.theme = theme
        self._is_finishing = False
        self.setFrame(False)
        self._apply_style()

    def _apply_style(self, error: bool = False):
        tokens = get_tokens(self.theme)
        border_color = tokens.danger if error else tokens.accent
        self.setStyleSheet(f"""
            QLineEdit {{
                background-color: {tokens.bg_input};
                color: {tokens.text_primary};
                border: 1.5px solid {border_color};
                border-radius: 4px;
                padding: 2px 6px;
                min-height: 20px;
                font-size: 12px;
                font-weight: 500;
                selection-background-color: {tokens.accent};
                selection-color: {tokens.text_on_accent};
            }}
        """)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not self._is_finishing:
                self._is_finishing = True
                self.committed.emit(self.text().strip())
            event.accept()
        elif event.key() == Qt.Key.Key_Escape:
            if not self._is_finishing:
                self._is_finishing = True
                self.cancelled.emit()
            event.accept()
        else:
            super().keyPressEvent(event)

    def focusOutEvent(self, event):
        if not self._is_finishing:
            self._is_finishing = True
            text = self.text().strip()
            if not text:
                self.cancelled.emit()
            else:
                self.committed.emit(text)
        super().focusOutEvent(event)


class MoveItemDialog(QDialog):
    """Clean dialog to choose a target destination folder for a note or folder."""

    def __init__(self, item_type: str, item_id: int, current_parent_id: Optional[int], theme: str = "dark", parent=None):
        super().__init__(parent)
        self.item_type = item_type
        self.item_id = item_id
        self.current_parent_id = current_parent_id
        self.theme = theme
        self.selected_target_id: Optional[int] = None
        self.setWindowTitle(f"Move {'Folder' if item_type == 'folder' else 'Note'}")
        self.setMinimumSize(320, 380)
        self._init_ui()
        self._apply_theme()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        lbl_prompt = QLabel("Select destination folder:")
        lbl_prompt.setStyleSheet("font-weight: 600; font-size: 13px;")
        layout.addWidget(lbl_prompt)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.tree)

        # Buttons
        btn_box = QHBoxLayout()
        btn_box.addStretch()

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_cancel)

        self.btn_move = QPushButton("Move Here")
        self.btn_move.setObjectName("primaryButton")
        self.btn_move.clicked.connect(self._on_move_confirmed)
        btn_box.addWidget(self.btn_move)

        layout.addLayout(btn_box)
        self._populate_tree()

    def _apply_theme(self):
        tokens = get_tokens(self.theme)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {tokens.bg_surface};
                color: {tokens.text_primary};
            }}
            QTreeWidget {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
                padding: 4px;
            }}
            QTreeWidget::item {{
                padding: 6px 8px;
                border-radius: 4px;
            }}
            QTreeWidget::item:hover {{
                background-color: {tokens.bg_surface_hover};
            }}
            QTreeWidget::item:selected {{
                background-color: {tokens.accent};
                color: {tokens.text_on_accent};
            }}
        """)

    def _populate_tree(self):
        self.tree.clear()
        tokens = get_tokens(self.theme)

        # Root "Home" option
        root_item = QTreeWidgetItem(["Home (Root)"])
        root_item.setIcon(0, get_fa_icon("house", self.theme, 14, custom_color=tokens.accent))
        root_item.setData(0, Qt.ItemDataRole.UserRole, None)
        self.tree.addTopLevelItem(root_item)

        all_folders = storage.get_folders()
        by_parent = {}
        for f in all_folders:
            by_parent.setdefault(f["parent_id"], []).append(f)

        folder_color = tokens.folder_icon

        def add_subfolders(parent_item, parent_id):
            for f in by_parent.get(parent_id, []):
                # Disallow moving folder into itself or its descendants
                is_invalid = False
                if self.item_type == "folder":
                    if f["id"] == self.item_id or storage.is_descendant_folder(self.item_id, f["id"]):
                        is_invalid = True

                item = QTreeWidgetItem([f["name"]])
                item.setIcon(0, get_fa_icon("folder", self.theme, 14, custom_color=folder_color))
                item.setData(0, Qt.ItemDataRole.UserRole, f["id"])

                if is_invalid:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
                    item.setToolTip(0, "Cannot move a folder into itself or its subfolders")

                parent_item.addChild(item)
                add_subfolders(item, f["id"])

        add_subfolders(root_item, None)
        self.tree.expandAll()

        # Default selection: root item
        root_item.setSelected(True)
        self._on_selection_changed()

    def _on_selection_changed(self):
        items = self.tree.selectedItems()
        if not items:
            self.btn_move.setEnabled(False)
            return

        item = items[0]
        if not (item.flags() & Qt.ItemFlag.ItemIsEnabled):
            self.btn_move.setEnabled(False)
            return

        target_id = item.data(0, Qt.ItemDataRole.UserRole)
        # Disable if already in this folder
        if target_id == self.current_parent_id:
            self.btn_move.setEnabled(False)
        else:
            self.btn_move.setEnabled(True)

    def _on_move_confirmed(self):
        items = self.tree.selectedItems()
        if not items:
            return
        self.selected_target_id = items[0].data(0, Qt.ItemDataRole.UserRole)
        self.accept()


class BreadcrumbSegment(QFrame):
    """Clickable and drop-target breadcrumb segment (e.g. Home / Projects)."""

    clicked = pyqtSignal(object)       # folder_id (None for Home)
    item_dropped = pyqtSignal(object)  # folder_id (None for Home)

    def __init__(self, title: str, folder_id: Optional[int], is_last: bool = False, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.title_text = title
        self.folder_id = folder_id
        self.is_last = is_last
        self.theme = theme
        self.is_hovered = False
        self.is_drop_target = False
        self.setAcceptDrops(True)
        self._init_ui()
        self.update_style()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(4)

        self.lbl = QLabel(self.title_text)
        self.lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.lbl)

    def update_style(self):
        tokens = get_tokens(self.theme)

        if self.is_drop_target:
            bg = tokens.accent_subtle
            border = f"1px dashed {tokens.accent}"
            color = tokens.accent
        elif self.is_last:
            bg = "transparent"
            border = "1px solid transparent"
            color = tokens.text_primary
        elif self.is_hovered:
            bg = tokens.bg_surface_hover
            border = f"1px solid {tokens.border_subtle}"
            color = tokens.text_primary
        else:
            bg = "transparent"
            border = "1px solid transparent"
            color = tokens.text_secondary

        weight = "700" if self.is_last else "500"
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: {border};
                border-radius: 4px;
            }}
            QLabel {{
                color: {color};
                font-size: 11px;
                font-weight: {weight};
                background: transparent;
            }}
        """)
        self.setCursor(Qt.CursorShape.PointingHandCursor if not self.is_last else Qt.CursorShape.ArrowCursor)

    def enterEvent(self, event):
        if not self.is_last:
            self.is_hovered = True
            self.update_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.is_hovered = False
        self.is_drop_target = False
        self.update_style()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.folder_id)
        super().mousePressEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(MIME_TYPE_ITEM):
            try:
                data = json.loads(bytes(event.mimeData().data(MIME_TYPE_ITEM)).decode("utf-8"))
                item_type = data.get("type")
                item_id = data.get("id")
                # Cannot drop folder into itself or if already in this folder
                if item_type == "folder":
                    if item_id == self.folder_id or storage.is_descendant_folder(item_id, self.folder_id):
                        event.ignore()
                        return
                event.acceptProposedAction()
                self.is_drop_target = True
                self.update_style()
                return
            except Exception:
                pass
        event.ignore()

    def dragLeaveEvent(self, event):
        self.is_drop_target = False
        self.update_style()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self.is_drop_target = False
        self.update_style()
        if event.mimeData().hasFormat(MIME_TYPE_ITEM):
            try:
                data = json.loads(bytes(event.mimeData().data(MIME_TYPE_ITEM)).decode("utf-8"))
                drag_items = data.get("items", [])
                if not drag_items:
                    drag_type = data.get("type")
                    drag_id = data.get("id")
                    if drag_type and drag_id is not None:
                        drag_items = [(drag_type, drag_id)]

                moved_any = False
                for item_type, item_id in drag_items:
                    if item_type == "note":
                        storage.move_note(item_id, self.folder_id)
                        moved_any = True
                    elif item_type == "folder":
                        if item_id != self.folder_id and not storage.is_descendant_folder(item_id, self.folder_id):
                            if storage.move_folder(item_id, self.folder_id):
                                moved_any = True
                if moved_any:
                    event.acceptProposedAction()
                    self.item_dropped.emit(self.folder_id)
                else:
                    event.ignore()
            except Exception:
                event.ignore()


class BreadcrumbBar(QFrame):
    """Breadcrumb navigation path with instant back button and clickable/droppable segments."""

    folder_navigated = pyqtSignal(object)  # folder_id
    item_dropped = pyqtSignal()

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.theme = theme
        self.current_folder_id: Optional[int] = None
        self._init_ui()

    def _init_ui(self):
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(4, 2, 4, 2)
        self.layout.setSpacing(4)

        self.segments_box = QHBoxLayout()
        self.segments_box.setContentsMargins(0, 0, 0, 0)
        self.segments_box.setSpacing(2)
        self.layout.addLayout(self.segments_box)
        self.layout.addStretch()

        self.lbl_stats = QLabel("")
        self.lbl_stats.setStyleSheet("font-size: 11px; background: transparent;")
        self.layout.addWidget(self.lbl_stats)

        self.apply_theme(self.theme)

    def apply_theme(self, theme: str):
        self.theme = theme
        tokens = get_tokens(theme)
        self.lbl_stats.setStyleSheet(f"font-size: 11px; color: {tokens.text_muted}; background: transparent;")
        self.update_path(self.current_folder_id)

    def update_path(self, folder_id: Optional[int], search_active: bool = False, search_query: str = ""):
        self.current_folder_id = folder_id

        # Clear existing breadcrumb items
        while self.segments_box.count() > 0:
            item = self.segments_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tokens = get_tokens(self.theme)

        if search_active:
            seg = QLabel(f"Search: '{search_query}'")
            seg.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {tokens.accent}; background: transparent;")
            self.segments_box.addWidget(seg)
            self.lbl_stats.setText("")
            return

        path = storage.get_folder_path(folder_id)

        # Home Segment
        is_home_last = (len(path) == 0)
        home_seg = BreadcrumbSegment("Home", None, is_last=is_home_last, theme=self.theme)
        home_seg.clicked.connect(self.folder_navigated.emit)
        home_seg.item_dropped.connect(lambda _: self.item_dropped.emit())
        self.segments_box.addWidget(home_seg)

        for i, f in enumerate(path):
            # Slash separator
            sep = QLabel("/")
            sep.setStyleSheet(f"font-size: 11px; font-weight: 500; color: {tokens.text_muted}; background: transparent; padding: 0 1px;")
            self.segments_box.addWidget(sep)

            is_last = (i == len(path) - 1)
            seg = BreadcrumbSegment(f["name"], f["id"], is_last=is_last, theme=self.theme)
            seg.clicked.connect(self.folder_navigated.emit)
            seg.item_dropped.connect(lambda _: self.item_dropped.emit())
            self.segments_box.addWidget(seg)

        # Update item count summary
        counts = storage.get_folder_item_count(folder_id)
        parts = []
        if counts["folders"] > 0:
            parts.append(f"{counts['folders']} folder{'s' if counts['folders'] != 1 else ''}")
        if counts["notes"] > 0:
            parts.append(f"{counts['notes']} note{'s' if counts['notes'] != 1 else ''}")
        self.lbl_stats.setText(" • ".join(parts) if parts else "Empty")


class FileItemWidget(QFrame):
    """Interactive row widget representing a folder or note with inline rename, distinct colors, and drag & drop."""

    selected = pyqtSignal(str, int, bool, bool)  # item_type, item_id, ctrl_pressed, shift_pressed
    open_requested = pyqtSignal(str, int)        # item_type, item_id
    delete_requested = pyqtSignal(str, int, str)
    duplicate_requested = pyqtSignal(str, int)
    move_requested = pyqtSignal(str, int)
    rename_committed = pyqtSignal(str, int, str)
    item_moved = pyqtSignal()
    pin_toggled = pyqtSignal(int, bool)

    def __init__(
        self,
        item_type: str,            # "folder" or "note"
        data: dict,
        is_selected: bool = False,
        is_active: bool = False,
        parent_folder_id: Optional[int] = None,
        theme: str = "dark",
        parent=None
    ):
        super().__init__(parent)
        self.setObjectName("fileItemWidget")
        self.item_type = item_type
        self.data = data
        self.item_id = data["id"]
        self.is_selected = is_selected
        self.is_active = is_active
        self.parent_folder_id = parent_folder_id
        self.theme = theme

        self.is_hovered = False
        self.is_drop_target = False
        self.is_renaming = False
        self.edit_rename: Optional[InlineRenameEdit] = None
        self._drag_start_pos: Optional[QPoint] = None

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        if self.item_type == "folder":
            self.setAcceptDrops(True)

        self._init_ui()
        self.update_style()

    def get_title(self) -> str:
        return self.data["name"] if self.item_type == "folder" else self.data["title"]

    def parent_sidebar(self) -> Optional["NotesSidebar"]:
        curr = self.parent()
        while curr and not isinstance(curr, NotesSidebar):
            curr = curr.parent()
        return curr

    def _init_ui(self):
        self.layout_row = QHBoxLayout(self)
        self.layout_row.setContentsMargins(8, 4, 6, 4)
        self.layout_row.setSpacing(8)

        # Leading Icon (16x16)
        self.lbl_icon = QLabel()
        self.lbl_icon.setFixedSize(16, 16)
        self.lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_icon.setStyleSheet("background: transparent;")
        self.layout_row.addWidget(self.lbl_icon)

        # Main Info Box (Title + Subtitle)
        self.info_box = QVBoxLayout()
        self.info_box.setContentsMargins(0, 0, 0, 0)
        self.info_box.setSpacing(1)

        self.lbl_title = ElidedLabel(self.get_title())
        self.lbl_title.setStyleSheet("background: transparent; border: none; font-size: 12px; font-weight: 500;")
        self.lbl_title.double_clicked.connect(self.start_rename)
        self.info_box.addWidget(self.lbl_title)

        # Subtitle (item count for folder, relative date for note)
        subtitle_text = ""
        if self.item_type == "folder":
            counts = storage.get_folder_item_count(self.item_id)
            subtitle_text = f"{counts['total']} items" if counts['total'] > 0 else "Empty folder"
        else:
            rel = format_relative_time(self.data.get("updated_at", ""))
            subtitle_text = rel if rel else "Just now"

        self.lbl_sub = QLabel(subtitle_text)
        self.lbl_sub.setStyleSheet("background: transparent; border: none; font-size: 11px;")
        self.info_box.addWidget(self.lbl_sub)

        self.layout_row.addLayout(self.info_box, 1)

        # Pin Icon (if note is pinned)
        if self.item_type == "note" and self.data.get("is_pinned"):
            self.lbl_pin = QLabel()
            self.lbl_pin.setFixedSize(14, 14)
            self.lbl_pin.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.lbl_pin.setStyleSheet("background: transparent;")
            self.lbl_pin.setToolTip("Pinned Note")
            self.layout_row.addWidget(self.lbl_pin)

        # ⋯ Options Button (24x24)
        self.btn_more = QToolButton()
        self.btn_more.setFixedSize(24, 24)
        self.btn_more.setToolTip("More Options")
        self.btn_more.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_more.setVisible(False)
        self.btn_more.clicked.connect(self._show_options_menu)
        self.layout_row.addWidget(self.btn_more)

    def set_selected(self, selected: bool):
        if self.is_selected != selected:
            self.is_selected = selected
            self.update_style()

    def set_active(self, active: bool):
        if self.is_active != active:
            self.is_active = active
            self.update_style()

    def update_style(self):
        tokens = get_tokens(self.theme)

        # Consistent 1px border and 3px border-left to eliminate layout shift across all states
        if self.is_drop_target:
            bg = tokens.accent_subtle
            border = f"1px dashed {tokens.accent}"
            border_left = f"3px solid {tokens.accent}"
        elif self.is_selected:
            bg = tokens.accent_subtle
            border = f"1px solid {tokens.accent_border}"
            border_left = f"3px solid {tokens.accent}"
        elif self.is_active:
            bg = "transparent"
            border = "1px solid transparent"
            border_left = f"3px solid {tokens.border_focus}"
        elif self.is_hovered:
            bg = tokens.bg_surface_hover
            border = "1px solid transparent"
            border_left = "3px solid transparent"
        else:
            bg = "transparent"
            border = "1px solid transparent"
            border_left = "3px solid transparent"

        focus_ring = f"outline: 1.5px solid {tokens.border_focus};" if self.hasFocus() else "outline: none;"

        self.setStyleSheet(f"""
            QFrame#fileItemWidget {{
                background-color: {bg};
                border: {border};
                border-left: {border_left};
                border-radius: {UI.RADIUS_MD}px;
                {focus_ring}
            }}
            QToolButton {{
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
                padding: 0px;
            }}
            QToolButton:hover {{
                background-color: {tokens.bg_surface_active};
                border: 1px solid {tokens.border_medium};
            }}
        """)

        # Icon colors
        icon_size = 15
        if self.item_type == "folder":
            self.lbl_icon.setPixmap(get_fa_icon("folder", self.theme, icon_size, custom_color=tokens.folder_icon).pixmap(icon_size, icon_size))
        else:
            note_color = tokens.note_active_icon if (self.is_active or self.is_selected) else tokens.note_icon
            self.lbl_icon.setPixmap(get_fa_icon("file", self.theme, icon_size, custom_color=note_color).pixmap(icon_size, icon_size))

        if hasattr(self, "lbl_pin"):
            self.lbl_pin.setPixmap(get_fa_icon("bookmark", self.theme, 11, custom_color=tokens.pin_icon).pixmap(11, 11))

        self.btn_more.setIcon(get_fa_icon("ellipsis_vertical", self.theme, 12, custom_color=tokens.text_muted))

        if self.is_selected:
            title_color = tokens.action_primary_bg if self.theme == "light" else "#ffffff"
            title_weight = "600"
            sub_color = tokens.text_primary if self.theme == "light" else "#cbd5e1"
        elif self.is_active:
            title_color = tokens.action_primary_bg
            title_weight = "600"
            sub_color = tokens.text_secondary
        else:
            title_color = tokens.text_primary
            title_weight = "500"
            sub_color = tokens.text_muted

        self.lbl_title.setStyleSheet(f"background: transparent; border: none; font-size: 12px; color: {title_color}; font-weight: {title_weight};")
        self.lbl_sub.setStyleSheet(f"background: transparent; border: none; font-size: 11px; color: {sub_color};")

    def enterEvent(self, event):
        self.is_hovered = True
        if not self.is_renaming:
            self.btn_more.setVisible(True)
        self.update_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.is_hovered = False
        self.btn_more.setVisible(False)
        self.update_style()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        self.update_style()
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self.update_style()
        super().focusOutEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start_pos = event.pos()
            modifiers = event.modifiers()
            ctrl = bool(modifiers & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier))
            shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
            self.selected.emit(self.item_type, self.item_id, ctrl, shift)
            self.setFocus()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            if not self.is_selected:
                self.selected.emit(self.item_type, self.item_id, False, False)
            self._show_options_menu(event.globalPosition().toPoint())
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Double-clicking anywhere on the item opens it (unless on filename text which renames)
            self.open_requested.emit(self.item_type, self.item_id)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def mouseReleaseEvent(self, event):
        # Single click selection happens on mousePressEvent; do NOT open or rename on release
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.open_requested.emit(self.item_type, self.item_id)
            event.accept()
            return
        elif key == Qt.Key.Key_F2:
            self.start_rename()
            event.accept()
            return

        sidebar = self.parent_sidebar()
        if sidebar:
            sidebar.keyPressEvent(event)
            if event.isAccepted():
                return
        super().keyPressEvent(event)

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton) or not self._drag_start_pos or self.is_renaming:
            return
        if (event.pos() - self._drag_start_pos).manhattanLength() < QApplication.startDragDistance():
            return

        # Start Drag & Drop with multi-selection support
        drag = QDrag(self)
        mime_data = QMimeData()
        sidebar = self.parent_sidebar()
        if sidebar and (self.item_type, self.item_id) in sidebar.selected_items:
            drag_items = list(sidebar.selected_items)
        else:
            drag_items = [(self.item_type, self.item_id)]

        payload = json.dumps({"items": drag_items, "type": self.item_type, "id": self.item_id})
        mime_data.setData(MIME_TYPE_ITEM, payload.encode("utf-8"))
        drag.setMimeData(mime_data)

        # Render preview pixmap
        pixmap = QPixmap(self.size())
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setOpacity(0.8)
        self.render(painter)
        painter.end()

        drag.setPixmap(pixmap)
        drag.setHotSpot(event.pos())
        drag.exec(Qt.DropAction.MoveAction)

    def dragEnterEvent(self, event):
        if self.item_type != "folder" or not event.mimeData().hasFormat(MIME_TYPE_ITEM):
            event.ignore()
            return
        try:
            data = json.loads(bytes(event.mimeData().data(MIME_TYPE_ITEM)).decode("utf-8"))
            drag_items = data.get("items", [])
            if not drag_items:
                drag_type = data.get("type")
                drag_id = data.get("id")
                if drag_type and drag_id is not None:
                    drag_items = [(drag_type, drag_id)]

            # Cannot drop folder into itself or its descendants
            for d_type, d_id in drag_items:
                if d_type == "folder" and (d_id == self.item_id or storage.is_descendant_folder(d_id, self.item_id)):
                    event.ignore()
                    return

            event.acceptProposedAction()
            self.is_drop_target = True
            self.update_style()
        except Exception:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.is_drop_target = False
        self.update_style()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self.is_drop_target = False
        self.update_style()
        if not event.mimeData().hasFormat(MIME_TYPE_ITEM):
            return
        try:
            data = json.loads(bytes(event.mimeData().data(MIME_TYPE_ITEM)).decode("utf-8"))
            drag_items = data.get("items", [])
            if not drag_items:
                drag_type = data.get("type")
                drag_id = data.get("id")
                if drag_type and drag_id is not None:
                    drag_items = [(drag_type, drag_id)]

            moved_any = False
            for d_type, d_id in drag_items:
                if d_type == "note":
                    storage.move_note(d_id, self.item_id)
                    moved_any = True
                elif d_type == "folder":
                    if d_id != self.item_id and not storage.is_descendant_folder(d_id, self.item_id):
                        if storage.move_folder(d_id, self.item_id):
                            moved_any = True

            if moved_any:
                event.acceptProposedAction()
                self.item_moved.emit()
            else:
                event.ignore()
        except Exception:
            event.ignore()

    def start_rename(self):
        """Replaces label with inline QLineEdit for inline rename."""
        if self.is_renaming:
            return

        self.is_renaming = True
        self.lbl_title.setVisible(False)
        self.btn_more.setVisible(False)

        current_title = self.get_title()
        self.edit_rename = InlineRenameEdit(current_title, self.theme, self)
        self.edit_rename.committed.connect(self._on_rename_commit)
        self.edit_rename.cancelled.connect(self._on_rename_cancel)
        self.info_box.insertWidget(0, self.edit_rename)
        self.edit_rename.setFocus()

        # Preserve file extension selection if appropriate
        if "." in current_title and not current_title.startswith("."):
            dot_idx = current_title.rfind(".")
            self.edit_rename.setSelection(0, dot_idx)
        else:
            self.edit_rename.selectAll()

    def _on_rename_commit(self, new_name: str):
        if not self.is_renaming:
            return

        new_name = new_name.strip()
        current_name = self.get_title()

        if not new_name:
            if hasattr(self, "edit_rename") and self.edit_rename:
                self.edit_rename._apply_style(error=True)
                self.edit_rename.selectAll()
                self.edit_rename.setFocus()
                self.edit_rename._is_finishing = False
            QToolTip.showText(
                self.mapToGlobal(QPoint(0, self.height())),
                "Name cannot be empty.",
                self
            )
            return

        if new_name == current_name:
            self._on_rename_cancel()
            return

        # Check duplicate name in same parent
        if self.item_type == "folder":
            if storage.folder_name_exists(new_name, parent_id=self.parent_folder_id, exclude_id=self.item_id):
                if hasattr(self, "edit_rename") and self.edit_rename:
                    self.edit_rename._apply_style(error=True)
                    self.edit_rename.selectAll()
                    self.edit_rename.setFocus()
                    self.edit_rename._is_finishing = False
                QToolTip.showText(
                    self.mapToGlobal(QPoint(0, self.height())),
                    f"A folder named '{new_name}' already exists in this folder.",
                    self
                )
                return
            storage.rename_folder(self.item_id, new_name)
            self.data["name"] = new_name
        else:
            if storage.note_title_exists(new_name, folder_id=self.parent_folder_id, exclude_id=self.item_id):
                if hasattr(self, "edit_rename") and self.edit_rename:
                    self.edit_rename._apply_style(error=True)
                    self.edit_rename.selectAll()
                    self.edit_rename.setFocus()
                    self.edit_rename._is_finishing = False
                QToolTip.showText(
                    self.mapToGlobal(QPoint(0, self.height())),
                    f"A note named '{new_name}' already exists in this folder.",
                    self
                )
                return
            storage.update_note(self.item_id, title=new_name)
            self.data["title"] = new_name

        self._on_rename_cancel()
        self.lbl_title.set_full_text(new_name)
        self.rename_committed.emit(self.item_type, self.item_id, new_name)

    def _on_rename_cancel(self):
        if hasattr(self, "edit_rename") and self.edit_rename is not None:
            self.edit_rename.deleteLater()
            self.info_box.removeWidget(self.edit_rename)
            self.edit_rename = None
        self.is_renaming = False
        self.lbl_title.setVisible(True)
        if self.is_hovered:
            self.btn_more.setVisible(True)

    def _show_options_menu(self, global_pos: Optional[QPoint] = None):
        menu = QMenu(self)
        theme = self.theme
        tokens = get_tokens(theme)

        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {tokens.bg_surface_elevated};
                color: {tokens.text_primary};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
                padding: 4px;
            }}
            QMenu::item {{
                padding: 6px 22px 6px 8px;
                border-radius: 4px;
                font-size: 12px;
            }}
            QMenu::item:selected {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
            }}
            QMenu::separator {{
                height: 1px;
                background-color: {tokens.border_subtle};
                margin: 4px 6px;
            }}
        """)

        act_icon = get_fa_icon("folder_open" if self.item_type == "folder" else "file", theme, 13, custom_color=tokens.folder_icon if self.item_type == "folder" else tokens.note_icon)
        act_open = menu.addAction(act_icon, "Open")
        act_rename = menu.addAction(get_fa_icon("pen", theme, 13, custom_color=tokens.accent), "Rename (F2)")
        act_duplicate = menu.addAction(get_fa_icon("copy", theme, 13), "Duplicate")
        act_move = menu.addAction(get_fa_icon("arrow_turn_right", theme, 13), "Move to...")

        act_pin = None
        if self.item_type == "note":
            is_pinned = bool(self.data.get("is_pinned", 0))
            act_pin = menu.addAction(get_fa_icon("bookmark", theme, 13, custom_color=tokens.pin_icon), "Unpin Note" if is_pinned else "Pin to Top")

        menu.addSeparator()
        act_delete = menu.addAction(get_fa_icon("trash", theme, 13, custom_color=tokens.danger), f"Delete {'Folder' if self.item_type == 'folder' else 'Note'}")

        pos = global_pos if isinstance(global_pos, QPoint) else self.btn_more.mapToGlobal(QPoint(0, self.btn_more.height()))
        action = menu.exec(pos)

        if not self.is_hovered:
            self.btn_more.setVisible(False)

        if action == act_open:
            self.open_requested.emit(self.item_type, self.item_id)
        elif action == act_rename:
            QTimer.singleShot(30, self.start_rename)
        elif action == act_duplicate:
            self.duplicate_requested.emit(self.item_type, self.item_id)
        elif action == act_move:
            self.move_requested.emit(self.item_type, self.item_id)
        elif action == act_pin:
            is_pinned = bool(self.data.get("is_pinned", 0))
            self.pin_toggled.emit(self.item_id, not is_pinned)
        elif action == act_delete:
            self.delete_requested.emit(self.item_type, self.item_id, self.get_title())


class _NotesListProxy:
    """Compatibility proxy for main_window.py checking sidebar.notes_list.count()."""

    def __init__(self, sidebar):
        self._sidebar = sidebar

    def count(self) -> int:
        return len(self._sidebar.get_visible_notes())


class NewMenuItem(QFrame):
    """A balanced, centered row item inside NewDropdownMenu: [Icon] [Menu Label] [Shortcut]"""
    triggered = pyqtSignal()

    def __init__(self, icon_name: str, icon_color: str, label_text: str, shortcut_text: str = "", parent=None):
        super().__init__(parent)
        self._hovered = False
        self._icon_name = icon_name
        self._icon_color = icon_color
        self.setObjectName("newMenuItem")
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(14)  # 12-16px gap between icon and text

        # 1. Fixed-width icon container (18px) vertically & horizontally centered
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(18, 18)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setStyleSheet("background: transparent; border: none;")
        layout.addWidget(self.icon_lbl)

        # 2. Menu label (all start at exact same position: 10 + 18 + 14 = 42px)
        self.text_lbl = QLabel(label_text)
        self.text_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.text_lbl.setStyleSheet("font-size: 13px; font-weight: 500; background: transparent; border: none;")
        layout.addWidget(self.text_lbl)

        layout.addStretch()

        # 3. Shortcut aligned on the right
        self.sc_lbl = QLabel(shortcut_text)
        self.sc_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        self.sc_lbl.setStyleSheet("font-size: 11px; font-weight: 500; background: transparent; border: none;")
        layout.addWidget(self.sc_lbl)

    def apply_theme(self, theme: str, icon_color: str):
        self._icon_color = icon_color
        tokens = get_tokens(theme)
        pix = get_fa_icon(self._icon_name, theme, 14, custom_color=self._icon_color).pixmap(14, 14)
        self.icon_lbl.setPixmap(pix)
        self.text_lbl.setStyleSheet(f"font-size: 13px; font-weight: 500; color: {tokens.text_primary}; background: transparent; border: none;")
        self.sc_lbl.setStyleSheet(f"font-size: 11px; font-weight: 500; color: {tokens.text_muted}; background: transparent; border: none;")
        self.update_highlight(self._hovered, theme)

    def update_highlight(self, highlighted: bool, theme: str = "dark"):
        self._hovered = highlighted
        tokens = get_tokens(theme)
        bg = tokens.bg_surface_hover if highlighted else "transparent"
        self.setStyleSheet(f"""
            QFrame#newMenuItem {{
                background-color: {bg};
                border-radius: 6px;
                border: none;
            }}
        """)

    def enterEvent(self, event):
        parent = self.parentWidget()
        theme = getattr(parent, "_current_theme", "dark")
        self.update_highlight(True, theme)
        super().enterEvent(event)

    def leaveEvent(self, event):
        parent = self.parentWidget()
        theme = getattr(parent, "_current_theme", "dark")
        self.update_highlight(False, theme)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.triggered.emit()
        super().mousePressEvent(event)


class NewDropdownMenu(QFrame):
    """Anchored dropdown popup for '+ New' with centered balanced layout, equal margins, and fixed icon column."""

    note_requested = pyqtSignal()
    folder_requested = pyqtSignal()

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("newDropdownMenu")
        self.setFixedWidth(200)
        self._current_theme = theme

        # Subtle elevation shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setXOffset(0)
        shadow.setYOffset(4)
        shadow.setColor(QColor(0, 0, 0, 75))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(2)

        tokens = get_tokens(theme)

        self.item_note = NewMenuItem("file", tokens.note_icon, "New Note", "Ctrl+N", self)
        self.item_note.triggered.connect(self._on_note)
        layout.addWidget(self.item_note)

        self.item_folder = NewMenuItem("folder_plus", tokens.folder_icon, "New Folder", "", self)
        self.item_folder.triggered.connect(self._on_folder)
        layout.addWidget(self.item_folder)

        self.items = [self.item_note, self.item_folder]
        self._selected_idx = -1
        self.apply_theme(theme)

    def apply_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)
        self.setStyleSheet(f"""
            QFrame#newDropdownMenu {{
                background-color: {tokens.bg_surface_elevated};
                border: 1px solid {tokens.border_medium};
                border-radius: 8px;
            }}
        """)
        self.item_note.apply_theme(theme, tokens.note_icon)
        self.item_folder.apply_theme(theme, tokens.folder_icon)

    def _on_note(self):
        self.close()
        self.note_requested.emit()

    def _on_folder(self):
        self.close()
        self.folder_requested.emit()

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            event.accept()
        elif event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Tab):
            self._selected_idx = (self._selected_idx + 1) % len(self.items)
            self._highlight_selected()
            event.accept()
        elif event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Backtab):
            self._selected_idx = (self._selected_idx - 1) % len(self.items)
            self._highlight_selected()
            event.accept()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            if 0 <= self._selected_idx < len(self.items):
                self.items[self._selected_idx].triggered.emit()
            event.accept()
        else:
            super().keyPressEvent(event)

    def _highlight_selected(self):
        for i, item in enumerate(self.items):
            item.update_highlight(i == self._selected_idx, self._current_theme)

    def popup_at(self, btn: QPushButton, win: QWidget = None):
        """Open the popup anchored to the top-right of btn with a 4px gap, boundary clamped."""
        self._selected_idx = -1
        self._highlight_selected()

        self.adjustSize()
        pw = self.width()
        ph = self.height()

        btn_global = btn.mapToGlobal(btn.rect().topLeft())
        btn_w = btn.width()
        gap = 4

        x = btn_global.x() + btn_w + gap
        y = btn_global.y()

        if win:
            win_geo = win.geometry()
            win_tl = win.mapToGlobal(win_geo.topLeft())
            win_right = win_tl.x() + win_geo.width()
            win_bottom = win_tl.y() + win_geo.height()
            win_left = win_tl.x()
            win_top = win_tl.y()

            # If the popup overflows right, open on the left side of the button
            if x + pw > win_right:
                x = btn_global.x() - pw - gap
                if x < win_left:
                    x = win_left + gap

            # If the popup overflows bottom, push it up
            if y + ph > win_bottom:
                y = max(win_top + gap, win_bottom - ph - gap)

        self.move(x, y)
        self.show()


class NotesSidebar(QFrame):
    """Modern productivity-focused File Management Sidebar with breadcrumbs, inline rename, and grid/list views."""

    note_selected = pyqtSignal(int)
    note_created = pyqtSignal()
    note_deleted = pyqtSignal(int)
    note_renamed = pyqtSignal(int, str)
    collapse_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebarFrame")
        self.setMinimumWidth(260)
        self.setMaximumWidth(400)

        self.current_folder_id: Optional[int] = None
        self.current_note_id: Optional[int] = None
        self.selected_items: list[tuple[str, int]] = []
        self._anchor_item: Optional[tuple[str, int]] = None
        self._clipboard: Optional[dict] = None
        self.selected_item: Optional[tuple] = None  # (item_type, item_id)
        self._newly_created_note_id: Optional[int] = None
        self._newly_created_folder_id: Optional[int] = None
        self._current_theme: str = config.get("theme", "dark")
        self.sort_by: str = config.get("sidebar_sort_by", "updated_desc")

        self.notes_list = _NotesListProxy(self)
        self._init_ui()
        self.apply_theme(self._current_theme)
        self.refresh_items()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 12, 10, 12)
        main_layout.setSpacing(8)

        # 1. Header Bar: Logo + Skynotes + Collapse
        header = QHBoxLayout()
        header.setSpacing(6)

        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(16, 16)
        self.lbl_logo.setStyleSheet("background: transparent;")
        header.addWidget(self.lbl_logo)

        self.lbl_app = QLabel("SkyNotes")
        self.lbl_app.setStyleSheet("font-size: 15px; font-weight: 700; background: transparent;")
        header.addWidget(self.lbl_app)
        header.addStretch()

        self.btn_collapse = QToolButton()
        self.btn_collapse.setFixedSize(26, 26)
        self.btn_collapse.setToolTip("Collapse Sidebar (Ctrl+Shift+S)")
        self.btn_collapse.clicked.connect(self.collapse_requested.emit)
        header.addWidget(self.btn_collapse)
        main_layout.addLayout(header)

        # 2. Search Bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search files & folders...")
        self.search_bar.setClearButtonEnabled(True)
        self.search_bar.textChanged.connect(self._on_search_changed)
        main_layout.addWidget(self.search_bar)

        # 3. Minimal Action Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(4)

        # "New" Button with Dropdown Menu (single plus icon, no dropdown arrow)
        self.btn_new = QPushButton("New")
        self.btn_new.setObjectName("primaryButton")
        self.btn_new.setFixedHeight(UI.BUTTON_HEIGHT)
        self.btn_new.setCursor(Qt.CursorShape.PointingHandCursor)

        self.menu_new = NewDropdownMenu(self._current_theme, self)
        self.menu_new.note_requested.connect(self._create_new_note)
        self.menu_new.folder_requested.connect(self._create_new_folder)
        # Open the menu via a custom handler so we control anchoring and centered balanced layout.
        self.btn_new.clicked.connect(self._show_new_menu)
        toolbar.addWidget(self.btn_new)
        main_layout.addLayout(toolbar)

        # 4. Breadcrumb Bar
        self.breadcrumb_bar = BreadcrumbBar(self._current_theme, self)
        self.breadcrumb_bar.folder_navigated.connect(self.navigate_to_folder)
        self.breadcrumb_bar.item_dropped.connect(self.refresh_items)
        main_layout.addWidget(self.breadcrumb_bar)

        # 5. Scroll Area for Items
        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("sidebarScrollArea")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("background: transparent; border: none;")
        self.scroll_area.viewport().setStyleSheet("background: transparent;")

        self.items_container = QWidget()
        self.items_container.setObjectName("sidebarItemsContainer")
        self.items_container.setStyleSheet("background: transparent;")
        self.scroll_area.setWidget(self.items_container)
        main_layout.addWidget(self.scroll_area, 1)

        self.scroll_area.viewport().installEventFilter(self)
        self.items_container.installEventFilter(self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def apply_theme(self, theme: str):
        self._current_theme = theme
        tokens = get_tokens(theme)

        self.lbl_logo.setPixmap(get_fa_icon("file", theme, 16, custom_color=tokens.accent).pixmap(16, 16))
        self.lbl_app.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {tokens.accent}; background: transparent;")
        self.lbl_app.setAccessibleName("SkyNotes by Neuraon")
        self.btn_collapse.setIcon(get_fa_icon("chevron_left", theme, 12))
        self.btn_collapse.setStyleSheet(f"""
            QToolButton {{
                background: transparent;
                border: 1px solid transparent;
                border-radius: 4px;
            }}
            QToolButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border: 1px solid {tokens.border_medium};
            }}
        """)

        self.btn_new.setIcon(get_fa_icon("plus", theme, 13, custom_color=tokens.action_primary_text))
        self.btn_new.setStyleSheet(f"""
            QPushButton#primaryButton {{
                background-color: {tokens.action_primary_bg};
                color: {tokens.action_primary_text};
                border: 1px solid {tokens.action_primary_border};
                font-weight: 600;
                font-size: 13px;
                border-radius: {UI.RADIUS_MD}px;
                padding: 5px 14px;
            }}
            QPushButton#primaryButton:hover {{
                background-color: {tokens.action_primary_hover};
                border-color: {tokens.action_primary_border};
            }}
            QPushButton#primaryButton:pressed {{
                background-color: {tokens.action_primary_pressed};
            }}
        """)
        if hasattr(self, "menu_new") and isinstance(self.menu_new, NewDropdownMenu):
            self.menu_new.apply_theme(theme)

        # Leading search icon
        if not hasattr(self, "search_action"):
            self.search_action = self.search_bar.addAction(
                get_fa_icon("search", theme, 13, custom_color=tokens.text_muted),
                QLineEdit.ActionPosition.LeadingPosition
            )
        else:
            self.search_action.setIcon(get_fa_icon("search", theme, 13, custom_color=tokens.text_muted))

        self.search_bar.setStyleSheet(f"""
            QLineEdit {{
                background-color: {tokens.bg_input};
                color: {tokens.text_primary};
                border: 1px solid {tokens.border_input};
                border-radius: {UI.RADIUS_MD}px;
                padding: 5px 8px 5px 26px;
                font-size: 12px;
            }}
            QLineEdit:focus {{
                border: 1.5px solid {tokens.border_focus};
            }}
        """)

        self.scroll_area.setStyleSheet("background: transparent; border: none;")
        self.scroll_area.viewport().setStyleSheet("background: transparent;")
        self.items_container.setStyleSheet("background: transparent;")
        self.breadcrumb_bar.apply_theme(theme)
        self.refresh_items()

    def navigate_to_folder(self, folder_id: Optional[int]):
        self.current_folder_id = folder_id
        if self.search_bar.text():
            self.search_bar.blockSignals(True)
            self.search_bar.clear()
            self.search_bar.blockSignals(False)
        self.refresh_items()

    def refresh_notes(self):
        """Standard method called by main_window.py to reload view."""
        self.refresh_items()

    def refresh_items(self):
        """Loads subfolders and notes for the current folder and renders the list view."""
        query = self.search_bar.text().strip()
        search_active = bool(query)

        # Update breadcrumbs
        self.breadcrumb_bar.update_path(self.current_folder_id, search_active, query)

        # Fetch subfolders and notes
        if search_active:
            folders = storage.get_folders(search_query=query, sort_by=self.sort_by)
            notes = storage.get_notes(search_query=query, sort_by=self.sort_by)
        else:
            folders = storage.get_folders(parent_id=self.current_folder_id, sort_by=self.sort_by)
            notes = storage.get_notes(folder_id=self.current_folder_id, sort_by=self.sort_by)

        # Guarantee newly created folder is explicitly placed at the very top of folders
        if getattr(self, "_newly_created_folder_id", None):
            f_idx = next((i for i, f in enumerate(folders) if f["id"] == self._newly_created_folder_id), None)
            if f_idx is not None and f_idx > 0:
                item = folders.pop(f_idx)
                folders.insert(0, item)

        # Guarantee newly created note is explicitly placed at the very top of notes (after pinned if any, or 0)
        if getattr(self, "_newly_created_note_id", None):
            n_idx = next((i for i, n in enumerate(notes) if n["id"] == self._newly_created_note_id), None)
            if n_idx is not None and n_idx > 0:
                item = notes.pop(n_idx)
                insert_pos = 0
                for i, n in enumerate(notes):
                    if n.get("is_pinned"):
                        insert_pos = i + 1
                    else:
                        break
                notes.insert(insert_pos, item)

        self._visible_notes = notes

        # Re-create layout on items_container
        old_layout = self.items_container.layout()
        if old_layout:
            while old_layout.count() > 0:
                item = old_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            QWidget().setLayout(old_layout)

        if len(folders) == 0 and len(notes) == 0:
            self._render_empty_state()
            return

        self._render_list_view(folders, notes)

    def _render_empty_state(self):
        layout = QVBoxLayout(self.items_container)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(16, 40, 16, 40)
        layout.setSpacing(10)

        tokens = get_tokens(self._current_theme)
        icon_lbl = QLabel()
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setPixmap(get_fa_icon("folder_open", self._current_theme, 36, custom_color=tokens.folder_icon).pixmap(36, 36))
        icon_lbl.setStyleSheet("background: transparent;")
        layout.addWidget(icon_lbl)
        title_lbl = QLabel("Folder is empty")
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {tokens.text_secondary}; background: transparent;")
        layout.addWidget(title_lbl)

        sub_lbl = QLabel("Use '+ New' above to create a note or folder.")
        sub_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub_lbl.setStyleSheet(f"font-size: 11px; color: {tokens.text_muted}; background: transparent;")
        layout.addWidget(sub_lbl)

    def _render_list_view(self, folders: list, notes: list):
        layout = QVBoxLayout(self.items_container)
        layout.setContentsMargins(2, 4, 2, 8)
        layout.setSpacing(3)

        tokens = get_tokens(self._current_theme)

        # 1. Folders Section
        if folders:
            lbl_f_sec = QLabel(f"Folders · {len(folders)}")
            lbl_f_sec.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {tokens.text_muted}; margin: 6px 8px 3px 8px; background: transparent;")
            layout.addWidget(lbl_f_sec)

            for f in folders:
                is_sel = ("folder", f["id"]) in self.selected_items
                w = FileItemWidget(
                    item_type="folder",
                    data=f,
                    is_selected=is_sel,
                    parent_folder_id=self.current_folder_id,
                    theme=self._current_theme,
                    parent=self.items_container
                )
                self._connect_item_signals(w)
                layout.addWidget(w)

        # 2. Notes Section
        if notes:
            lbl_n_sec = QLabel(f"Notes · {len(notes)}")
            lbl_n_sec.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {tokens.text_muted}; margin: 10px 8px 3px 8px; background: transparent;")
            layout.addWidget(lbl_n_sec)

            for n in notes:
                is_sel = ("note", n["id"]) in self.selected_items
                w = FileItemWidget(
                    item_type="note",
                    data=n,
                    is_selected=is_sel,
                    is_active=(n["id"] == self.current_note_id),
                    parent_folder_id=self.current_folder_id,
                    theme=self._current_theme,
                    parent=self.items_container
                )
                self._connect_item_signals(w)
                layout.addWidget(w)

        layout.addStretch()

    def _connect_item_signals(self, widget: FileItemWidget):
        widget.selected.connect(self._on_item_selected)
        widget.open_requested.connect(self._on_item_open_requested)
        widget.delete_requested.connect(self._confirm_and_delete)
        widget.duplicate_requested.connect(self._on_duplicate_item)
        widget.move_requested.connect(self._on_move_item)
        widget.rename_committed.connect(self._on_rename_committed)
        widget.item_moved.connect(self.refresh_items)
        widget.pin_toggled.connect(self._on_pin_toggled)

    def _on_item_selected(self, item_type: str, item_id: int, ctrl: bool = False, shift: bool = False):
        self.select_item(item_type, item_id, ctrl=ctrl, shift=shift)

    def _on_item_open_requested(self, item_type: str, item_id: int):
        if item_type == "folder":
            self.navigate_to_folder(item_id)
        else:
            self.current_note_id = item_id
            self.select_item("note", item_id, ctrl=False, shift=False)
            self._sync_active_note_item()
            self.note_selected.emit(item_id)

    def select_item(self, item_type: str, item_id: int, ctrl: bool = False, shift: bool = False):
        key = (item_type, item_id)
        all_widgets = self.items_container.findChildren(FileItemWidget)
        keys_in_order = [(w.item_type, w.item_id) for w in all_widgets]

        if not ctrl and not shift:
            # Single click selects only this item
            self.selected_items = [key]
            self._anchor_item = key
        elif ctrl and not shift:
            # Ctrl+click toggles selection
            if key in self.selected_items:
                self.selected_items.remove(key)
            else:
                self.selected_items.append(key)
                self._anchor_item = key
        elif shift:
            # Shift+click range selection
            if not self._anchor_item or self._anchor_item not in keys_in_order:
                self._anchor_item = keys_in_order[0] if keys_in_order else key
            try:
                anchor_idx = keys_in_order.index(self._anchor_item)
                target_idx = keys_in_order.index(key)
                start = min(anchor_idx, target_idx)
                end = max(anchor_idx, target_idx)
                range_keys = keys_in_order[start:end + 1]
                if ctrl:
                    for rk in range_keys:
                        if rk not in self.selected_items:
                            self.selected_items.append(rk)
                else:
                    self.selected_items = range_keys
            except ValueError:
                self.selected_items = [key]
                self._anchor_item = key

        self.selected_item = self.selected_items[0] if self.selected_items else None
        self._sync_selection_ui()

    def select_all(self):
        all_widgets = self.items_container.findChildren(FileItemWidget)
        self.selected_items = [(w.item_type, w.item_id) for w in all_widgets]
        self.selected_item = self.selected_items[0] if self.selected_items else None
        self._sync_selection_ui()

    def clear_selection(self):
        self.selected_items = []
        self.selected_item = None
        self._sync_selection_ui()

    def _sync_selection_ui(self):
        for child in self.items_container.findChildren(FileItemWidget):
            child.set_selected((child.item_type, child.item_id) in self.selected_items)
            if child.item_type == "note":
                child.set_active(child.item_id == self.current_note_id)

    def _sync_active_note_item(self):
        for child in self.items_container.findChildren(FileItemWidget):
            if child.item_type == "note":
                child.set_active(child.item_id == self.current_note_id)

    def navigate_selection(self, delta: int, extend_selection: bool = False):
        all_widgets = self.items_container.findChildren(FileItemWidget)
        if not all_widgets:
            return

        keys = [(w.item_type, w.item_id) for w in all_widgets]
        current_key = self.selected_items[-1] if self.selected_items else None

        if current_key and current_key in keys:
            cur_idx = keys.index(current_key)
            new_idx = max(0, min(len(keys) - 1, cur_idx + delta))
        else:
            new_idx = 0 if delta > 0 else len(keys) - 1

        target_widget = all_widgets[new_idx]
        self.select_item(target_widget.item_type, target_widget.item_id, ctrl=False, shift=extend_selection)
        self.scroll_area.ensureWidgetVisible(target_widget)
        target_widget.setFocus()

    def copy_selected(self):
        if not self.selected_items and self.current_note_id:
            self.selected_items = [("note", self.current_note_id)]
        if self.selected_items:
            self._clipboard = {"action": "copy", "items": list(self.selected_items)}
            win = self.window()
            if win and hasattr(win, "status_bar"):
                win.status_bar.showMessage(f"Copied {len(self.selected_items)} item(s) to clipboard", 2000)

    def cut_selected(self):
        if not self.selected_items and self.current_note_id:
            self.selected_items = [("note", self.current_note_id)]
        if self.selected_items:
            self._clipboard = {"action": "cut", "items": list(self.selected_items)}
            win = self.window()
            if win and hasattr(win, "status_bar"):
                win.status_bar.showMessage(f"Cut {len(self.selected_items)} item(s)", 2000)

    def paste_clipboard(self):
        if not self._clipboard or not self._clipboard.get("items"):
            return

        action = self._clipboard["action"]
        items = self._clipboard["items"]
        target_parent = self.current_folder_id
        new_selection = []

        for item_type, item_id in items:
            if action == "copy":
                if item_type == "note":
                    new_id = storage.duplicate_note(item_id)
                    if new_id:
                        storage.move_note(new_id, target_parent)
                        new_selection.append(("note", new_id))
                elif item_type == "folder":
                    new_id = storage.duplicate_folder(item_id, target_parent_id=target_parent)
                    if new_id:
                        new_selection.append(("folder", new_id))
            elif action == "cut":
                if item_type == "note":
                    storage.move_note(item_id, target_parent)
                    new_selection.append(("note", item_id))
                elif item_type == "folder":
                    if item_id != target_parent and not storage.is_descendant_folder(item_id, target_parent):
                        storage.move_folder(item_id, target_parent)
                        new_selection.append(("folder", item_id))

        if action == "cut":
            self._clipboard = None

        self.refresh_items()
        self.clear_selection()
        for key in new_selection:
            self.selected_items.append(key)
        self._sync_selection_ui()

        win = self.window()
        if win and hasattr(win, "status_bar"):
            win.status_bar.showMessage(f"Pasted {len(new_selection)} item(s)", 2500)

    def _delete_selected_items(self):
        if not self.selected_items:
            if self.current_note_id:
                note = storage.get_note(self.current_note_id)
                if note:
                    self._confirm_and_delete("note", self.current_note_id, note["title"])
            return

        if len(self.selected_items) == 1:
            item_type, item_id = self.selected_items[0]
            if item_type == "note":
                note = storage.get_note(item_id)
                title = note["title"] if note else "Untitled Note"
            else:
                folder = storage.get_folder(item_id)
                title = folder["name"] if folder else "Folder"
            self._confirm_and_delete(item_type, item_id, title)
            return

        count = len(self.selected_items)
        confirm = QMessageBox.question(
            self,
            "Delete Items",
            f"Are you sure you want to delete these {count} selected items?\n\nDeleted items cannot be recovered.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            deleted_notes = []
            for item_type, item_id in list(self.selected_items):
                if item_type == "note":
                    storage.delete_note(item_id)
                    deleted_notes.append(item_id)
                else:
                    storage.delete_folder(item_id)
            self.clear_selection()
            self.refresh_items()
            for note_id in deleted_notes:
                self.note_deleted.emit(note_id)

    def _show_background_context_menu(self, global_pos: QPoint):
        menu = QMenu(self)
        tokens = get_tokens(self._current_theme)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {tokens.bg_surface_elevated};
                color: {tokens.text_primary};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
                padding: 4px;
            }}
            QMenu::item {{
                padding: 6px 22px 6px 8px;
                border-radius: 4px;
                font-size: 12px;
            }}
            QMenu::item:selected {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.text_primary};
            }}
            QMenu::separator {{
                height: 1px;
                background-color: {tokens.border_subtle};
                margin: 4px 6px;
            }}
        """)
        act_new_note = menu.addAction(get_fa_icon("file", self._current_theme, 13, custom_color=tokens.note_icon), "New Note (Ctrl+N)")
        act_new_folder = menu.addAction(get_fa_icon("folder_plus", self._current_theme, 13, custom_color=tokens.folder_icon), "New Folder")
        menu.addSeparator()
        act_paste = menu.addAction(get_fa_icon("clipboard", self._current_theme, 13), "Paste (Ctrl+V)")
        act_paste.setEnabled(bool(self._clipboard and self._clipboard.get("items")))
        act_select_all = menu.addAction("Select All (Ctrl+A)")

        action = menu.exec(global_pos)
        if action == act_new_note:
            self._create_new_note()
        elif action == act_new_folder:
            self._create_new_folder()
        elif action == act_paste:
            self.paste_clipboard()
        elif action == act_select_all:
            self.select_all()

    def eventFilter(self, watched, event):
        if watched in (self.scroll_area.viewport(), self.items_container):
            if event.type() == QEvent.Type.MouseButtonPress:
                child = self.items_container.childAt(self.items_container.mapFromGlobal(event.globalPosition().toPoint()))
                if child is None or child is self.items_container:
                    if event.button() == Qt.MouseButton.LeftButton:
                        self.clear_selection()
                    elif event.button() == Qt.MouseButton.RightButton:
                        self._show_background_context_menu(event.globalPosition().toPoint())
        return super().eventFilter(watched, event)

    def _confirm_and_delete(self, item_type: str, item_id: int, title: str):
        msg = f"Are you sure you want to delete the {item_type} '{title}'?"
        if item_type == "folder":
            msg += "\n\nAll notes and subfolders inside it will also be deleted."

        confirm = QMessageBox.question(
            self, f"Delete {item_type.capitalize()}",
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            if item_type == "folder":
                storage.delete_folder(item_id)
                self.refresh_items()
            else:
                storage.delete_note(item_id)
                self.refresh_items()
                self.note_deleted.emit(item_id)

    def _on_duplicate_item(self, item_type: str, item_id: int):
        if item_type == "folder":
            new_id = storage.duplicate_folder(item_id)
            if new_id:
                self.refresh_items()
                self.select_item("folder", new_id, ctrl=False, shift=False)
        else:
            new_id = storage.duplicate_note(item_id)
            if new_id:
                self.refresh_items()
                self.select_item("note", new_id, ctrl=False, shift=False)

    def _on_move_item(self, item_type: str, item_id: int):
        dialog = MoveItemDialog(item_type, item_id, self.current_folder_id, self._current_theme, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            target_id = dialog.selected_target_id
            if item_type == "note":
                storage.move_note(item_id, target_id)
            else:
                storage.move_folder(item_id, target_id)
            self.refresh_items()

    def _on_rename_committed(self, item_type: str, item_id: int, new_title: str):
        if item_type == "note":
            if getattr(self, "_newly_created_note_id", None) == item_id:
                self._newly_created_note_id = None
            self.note_renamed.emit(item_id, new_title)
            for n in getattr(self, "_visible_notes", []):
                if n.get("id") == item_id:
                    n["title"] = new_title
                    break
        elif item_type == "folder":
            if getattr(self, "_newly_created_folder_id", None) == item_id:
                self._newly_created_folder_id = None
            self.breadcrumb_bar.update_path(self.current_folder_id)

    def _on_pin_toggled(self, note_id: int, is_pinned: bool):
        storage.update_note(note_id, is_pinned=1 if is_pinned else 0)
        self.refresh_items()

    def _on_search_changed(self, text: str):
        self.refresh_items()

    def _show_new_menu(self):
        """Open the New menu anchored to the top-right of btn_new with centered balanced layout."""
        self.menu_new.popup_at(self.btn_new, self.window())


    def _create_new_note(self):
        # Save previous note if window has unsaved changes before creating new one
        win = self.window()
        if win and hasattr(win, "_save_current_note_now") and getattr(win, "has_unsaved_changes", False):
            win._save_current_note_now()

        note_id = storage.create_note(
            title="Untitled Note",
            folder_id=self.current_folder_id,
            content_html="<p></p>",
            content_plain=""
        )
        self._newly_created_note_id = note_id
        self.current_note_id = note_id
        self.refresh_items()
        self.select_item("note", note_id, ctrl=False, shift=False)
        self.scroll_area.verticalScrollBar().setValue(0)
        self.note_selected.emit(note_id)
        self.note_created.emit()

        # Ensure scroll to top and trigger inline rename on the newly created note widget
        QTimer.singleShot(20, lambda: self.scroll_area.verticalScrollBar().setValue(0))
        QTimer.singleShot(100, lambda: self._trigger_rename_for_item("note", note_id))

    def _create_new_folder(self):
        # Generate next available "New Folder" name
        base_name = "New Folder"
        name = base_name
        counter = 2
        while storage.folder_name_exists(name, parent_id=self.current_folder_id):
            name = f"{base_name} {counter}"
            counter += 1

        folder_id = storage.create_folder(name, parent_id=self.current_folder_id)
        self._newly_created_folder_id = folder_id
        self.refresh_items()
        self.select_item("folder", folder_id, ctrl=False, shift=False)
        self.scroll_area.verticalScrollBar().setValue(0)

        # Ensure scroll to top and trigger inline rename on the newly created folder widget
        QTimer.singleShot(20, lambda: self.scroll_area.verticalScrollBar().setValue(0))
        QTimer.singleShot(100, lambda: self._trigger_rename_for_item("folder", folder_id))

    def _trigger_rename_for_item(self, item_type: str, item_id: int):
        for child in self.items_container.findChildren(FileItemWidget):
            if child.item_type == item_type and child.item_id == item_id:
                self.scroll_area.ensureWidgetVisible(child)
                child.start_rename()
                break

    def get_visible_notes(self) -> list:
        return getattr(self, "_visible_notes", [])

    def select_first_note(self):
        notes = self.get_visible_notes()
        if notes:
            first_note_id = notes[0]["id"]
            self.current_note_id = first_note_id
            self.select_item("note", first_note_id, ctrl=False, shift=False)
            self._sync_active_note_item()
            self.note_selected.emit(first_note_id)

    def keyPressEvent(self, event):
        key = event.key()
        modifiers = event.modifiers()
        ctrl = bool(modifiers & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier))
        shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.selected_items:
                primary = self.selected_items[0]
                self._on_item_open_requested(primary[0], primary[1])
                event.accept()
                return
        elif key == Qt.Key.Key_F2:
            target = self.selected_items[0] if self.selected_items else (("note", self.current_note_id) if self.current_note_id else None)
            if target:
                self._trigger_rename_for_item(target[0], target[1])
                event.accept()
                return
        elif key == Qt.Key.Key_Escape:
            self.clear_selection()
            event.accept()
            return
        elif key == Qt.Key.Key_Delete:
            self._delete_selected_items()
            event.accept()
            return
        elif key == Qt.Key.Key_Up:
            self.navigate_selection(-1, extend_selection=shift)
            event.accept()
            return
        elif key == Qt.Key.Key_Down:
            self.navigate_selection(1, extend_selection=shift)
            event.accept()
            return
        elif ctrl and key == Qt.Key.Key_A:
            self.select_all()
            event.accept()
            return
        elif ctrl and key == Qt.Key.Key_C:
            self.copy_selected()
            event.accept()
            return
        elif ctrl and key == Qt.Key.Key_X:
            self.cut_selected()
            event.accept()
            return
        elif ctrl and key == Qt.Key.Key_V:
            self.paste_clipboard()
            event.accept()
            return

        super().keyPressEvent(event)
