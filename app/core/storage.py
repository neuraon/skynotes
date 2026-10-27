import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from app.config import CONFIG_DIR

DB_PATH = CONFIG_DIR / "skynotes.db"
_UNSET = object()


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class StorageManager:
    """Manages local SQLite database for folders and rich-text notes."""

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    parent_id INTEGER NULL REFERENCES folders(id) ON DELETE CASCADE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    folder_id INTEGER NULL REFERENCES folders(id) ON DELETE SET NULL,
                    title TEXT NOT NULL,
                    content_html TEXT NOT NULL DEFAULT '',
                    content_plain TEXT NOT NULL DEFAULT '',
                    source_path TEXT NULL,
                    is_pinned INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # Native document path is optional and remains local workspace metadata.
            note_columns = {row[1] for row in conn.execute("PRAGMA table_info(notes)")}
            if "source_path" not in note_columns:
                conn.execute("ALTER TABLE notes ADD COLUMN source_path TEXT NULL")
            if "page_border" not in note_columns:
                conn.execute("ALTER TABLE notes ADD COLUMN page_border TEXT NULL")

            # Populate with a welcoming note if completely empty
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM notes")
            if cur.fetchone()[0] == 0:
                self._seed_initial_data(conn)

    def _seed_initial_data(self, conn):
        welcome_html = """
        <h1 style="color: #4f46e5;">Welcome to Skynotes by Neuraon</h1>
        <p><b>Skynotes</b> is your private, offline desktop workspace combining a <i>Word-like</i> document editor with integrated local <b>GGUF AI intelligence</b>.</p>
        <hr/>
        <h3>✨ Key Features:</h3>
        <ul>
            <li><b>100% Offline & Private:</b> Your notes and AI models stay exclusively on your computer. Zero telemetry, zero online APIs.</li>
            <li><b>Word-Class Formatting:</b> Headings, bold, italic, underline, custom fonts, text colors, highlights, bullet/numbered lists.</li>
            <li><b>Local GGUF AI:</b> Connect any local <code>.gguf</code> model file to summarize, rewrite, continue writing, or chat right beside your notes.</li>
            <li><b>Instant Export:</b> Export your formatted documents directly to PDF or HTML with one click.</li>
        </ul>
        <hr/>
        <p><i>Tip: Open the AI Assistant panel on the right and load your .gguf model to get started with offline intelligence!</i></p>
        """
        welcome_plain = "Welcome to Skynotes by Neuraon\n\nSkynotes is your private, offline desktop workspace combining a Word-like document editor with integrated local GGUF AI intelligence.\n\nKey Features:\n- 100% Offline & Private: Zero telemetry, zero online APIs.\n- Word-Class Formatting: Headings, bold, italic, underline, lists.\n- Local GGUF AI: Connect any local .gguf model file.\n- Instant Export: Export to PDF or HTML."
        
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO notes (title, content_html, content_plain) VALUES (?, ?, ?)",
            ("Welcome to Skynotes", welcome_html.strip(), welcome_plain.strip())
        )
        conn.commit()

    # --- Folder Operations ---
    def create_folder(self, name: str, parent_id=None) -> int:
        name = name.strip() if name else "New Folder"
        with self.get_connection() as conn:
            cur = conn.cursor()
            now = _utc_now()
            cur.execute("INSERT INTO folders (name, parent_id, created_at) VALUES (?, ?, ?)", (name, parent_id, now))
            conn.commit()
            return cur.lastrowid

    def get_folder(self, folder_id: int):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM folders WHERE id = ?", (folder_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_folders(self, parent_id=_UNSET, search_query: str = None, sort_by: str = "created_desc"):
        with self.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM folders WHERE 1=1"
            params = []

            if parent_id is None:
                query += " AND parent_id IS NULL"
            elif parent_id is not _UNSET:
                query += " AND parent_id = ?"
                params.append(parent_id)

            if search_query:
                query += " AND name LIKE ? ESCAPE '\\'"
                like_str = f"%{_escape_like(search_query)}%"
                params.append(like_str)

            if sort_by == "name_desc":
                query += " ORDER BY name COLLATE NOCASE DESC, id DESC"
            elif sort_by == "name_asc":
                query += " ORDER BY name COLLATE NOCASE ASC, id ASC"
            elif sort_by == "created_asc":
                query += " ORDER BY created_at ASC, id ASC"
            else:
                # "created_desc", "updated_desc", or default
                query += " ORDER BY created_at DESC, id DESC"

            cur.execute(query, params)
            return [dict(row) for row in cur.fetchall()]

    def rename_folder(self, folder_id: int, new_name: str):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE folders SET name = ? WHERE id = ?", (new_name.strip(), folder_id))
            conn.commit()

    def delete_folder(self, folder_id: int):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
            conn.commit()

    def move_folder(self, folder_id: int, new_parent_id) -> bool:
        if folder_id == new_parent_id:
            return False
        if new_parent_id is not None and self.is_descendant_folder(folder_id, new_parent_id):
            return False
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE folders SET parent_id = ? WHERE id = ?", (new_parent_id, folder_id))
            conn.commit()
        return True

    def is_descendant_folder(self, folder_id: int, potential_child_id) -> bool:
        if potential_child_id is None or folder_id is None:
            return False
        if folder_id == potential_child_id:
            return True
        curr_id = potential_child_id
        visited = set()
        while curr_id is not None and curr_id not in visited:
            visited.add(curr_id)
            f = self.get_folder(curr_id)
            if not f:
                break
            if f["parent_id"] == folder_id:
                return True
            curr_id = f["parent_id"]
        return False

    def get_folder_path(self, folder_id) -> list:
        if folder_id is None:
            return []
        path = []
        curr_id = folder_id
        visited = set()
        while curr_id is not None and curr_id not in visited:
            visited.add(curr_id)
            f = self.get_folder(curr_id)
            if not f:
                break
            path.append({"id": f["id"], "name": f["name"]})
            curr_id = f["parent_id"]
        path.reverse()
        return path

    def get_folder_item_count(self, folder_id) -> dict:
        with self.get_connection() as conn:
            cur = conn.cursor()
            if folder_id is None:
                cur.execute("SELECT COUNT(*) FROM folders WHERE parent_id IS NULL")
                folders_cnt = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM notes WHERE folder_id IS NULL")
                notes_cnt = cur.fetchone()[0]
            else:
                cur.execute("SELECT COUNT(*) FROM folders WHERE parent_id = ?", (folder_id,))
                folders_cnt = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM notes WHERE folder_id = ?", (folder_id,))
                notes_cnt = cur.fetchone()[0]
            return {
                "folders": folders_cnt,
                "notes": notes_cnt,
                "total": folders_cnt + notes_cnt
            }

    def folder_name_exists(self, name: str, parent_id=None, exclude_id=None) -> bool:
        name = name.strip()
        with self.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT id FROM folders WHERE LOWER(name) = LOWER(?)"
            params = [name]
            if parent_id is None:
                query += " AND parent_id IS NULL"
            else:
                query += " AND parent_id = ?"
                params.append(parent_id)
            if exclude_id is not None:
                query += " AND id != ?"
                params.append(exclude_id)
            cur.execute(query, params)
            return cur.fetchone() is not None

    def duplicate_folder(self, folder_id: int, target_parent_id=_UNSET):
        src = self.get_folder(folder_id)
        if not src:
            return None
        parent_id = src["parent_id"] if target_parent_id is _UNSET else target_parent_id
        base_name = f"{src['name']} (Copy)" if parent_id == src["parent_id"] else src["name"]
        new_name = base_name
        counter = 2
        while self.folder_name_exists(new_name, parent_id=parent_id):
            new_name = f"{base_name} {counter}"
            counter += 1

        new_folder_id = self.create_folder(new_name, parent_id=parent_id)

        # Duplicate notes in this folder using a single SELECT (eliminates N+1 query problem)
        notes = self.get_notes(folder_id=folder_id, include_content=True)
        if notes:
            with self.get_connection() as conn:
                cur = conn.cursor()
                now = _utc_now()
                for full_note in notes:
                    cur.execute(
                        """
                        INSERT INTO notes (title, folder_id, content_html, content_plain, source_path, page_border, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            full_note["title"],
                            new_folder_id,
                            full_note["content_html"],
                            full_note["content_plain"],
                            full_note.get("source_path"),
                            full_note.get("page_border"),
                            now,
                            now,
                        ),
                    )
                conn.commit()

        # Recursively duplicate child folders
        children = self.get_folders(parent_id=folder_id)
        for child in children:
            self.duplicate_folder(child["id"], target_parent_id=new_folder_id)

        return new_folder_id

    # --- Note Operations ---
    def create_note(self, title="Untitled Note", folder_id=None, content_html="", content_plain="", source_path=None, page_border=None):
        with self.get_connection() as conn:
            cur = conn.cursor()
            now = _utc_now()
            cur.execute(
                """
                INSERT INTO notes (title, folder_id, content_html, content_plain, source_path, page_border, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, folder_id, content_html, content_plain, source_path, page_border, now, now)
            )
            conn.commit()
            return cur.lastrowid

    def get_notes(self, folder_id=_UNSET, search_query=None, sort_by="updated_desc", include_content: bool = False):
        with self.get_connection() as conn:
            cur = conn.cursor()
            select_cols = "*" if include_content else "id, folder_id, title, is_pinned, created_at, updated_at"
            query = f"SELECT {select_cols} FROM notes WHERE 1=1"
            params = []

            if folder_id is None:
                query += " AND folder_id IS NULL"
            elif folder_id is not _UNSET:
                query += " AND folder_id = ?"
                params.append(folder_id)

            if search_query:
                query += " AND (title LIKE ? ESCAPE '\\' OR content_plain LIKE ? ESCAPE '\\')"
                like_str = f"%{_escape_like(search_query)}%"
                params.extend([like_str, like_str])

            if sort_by == "name_asc":
                query += " ORDER BY is_pinned DESC, title COLLATE NOCASE ASC, id DESC"
            elif sort_by == "name_desc":
                query += " ORDER BY is_pinned DESC, title COLLATE NOCASE DESC, id DESC"
            elif sort_by == "created_desc":
                query += " ORDER BY is_pinned DESC, created_at DESC, id DESC"
            elif sort_by == "created_asc":
                query += " ORDER BY is_pinned DESC, created_at ASC, id ASC"
            elif sort_by == "updated_asc":
                query += " ORDER BY is_pinned DESC, updated_at ASC, id ASC"
            else:
                query += " ORDER BY is_pinned DESC, updated_at DESC, id DESC"

            cur.execute(query, params)
            return [dict(row) for row in cur.fetchall()]

    def get_note(self, note_id):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_note_by_source_path(self, source_path):
        if not source_path:
            return None
        source_path = str(Path(source_path).resolve())
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM notes WHERE source_path = ? COLLATE NOCASE", (source_path,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_note(self, note_id, title=None, content_html=None, content_plain=None, is_pinned=None, folder_id=_UNSET, source_path=_UNSET, page_border=_UNSET):
        with self.get_connection() as conn:
            cur = conn.cursor()
            fields = []
            params = []

            if title is not None:
                fields.append("title = ?")
                params.append(title)
            if content_html is not None:
                fields.append("content_html = ?")
                params.append(content_html)
            if content_plain is not None:
                fields.append("content_plain = ?")
                params.append(content_plain)
            if is_pinned is not None:
                fields.append("is_pinned = ?")
                params.append(is_pinned)
            if folder_id is not _UNSET:
                fields.append("folder_id = ?")
                params.append(folder_id)
            if source_path is not _UNSET:
                fields.append("source_path = ?")
                params.append(str(Path(source_path).resolve()) if source_path else None)
            if page_border is not _UNSET:
                fields.append("page_border = ?")
                params.append(page_border)

            if not fields:
                return

            fields.append("updated_at = ?")
            params.append(_utc_now())

            params.append(note_id)
            sql = f"UPDATE notes SET {', '.join(fields)} WHERE id = ?"
            cur.execute(sql, params)
            conn.commit()

    def delete_note(self, note_id):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            conn.commit()

    def move_note(self, note_id: int, new_folder_id):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE notes SET folder_id = ?, updated_at = ? WHERE id = ?",
                (new_folder_id, _utc_now(), note_id)
            )
            conn.commit()

    def duplicate_note(self, note_id: int, new_title=None):
        note = self.get_note(note_id)
        if not note:
            return None
        base_title = new_title if new_title else f"{note['title']} (Copy)"
        title = base_title
        counter = 2
        while self.note_title_exists(title, folder_id=note["folder_id"]):
            title = f"{base_title} {counter}"
            counter += 1

        new_id = self.create_note(
            title=title,
            folder_id=note["folder_id"],
            content_html=note["content_html"],
            content_plain=note["content_plain"]
        )
        return new_id

    def note_title_exists(self, title: str, folder_id=None, exclude_id=None) -> bool:
        title = title.strip()
        with self.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT id FROM notes WHERE LOWER(title) = LOWER(?)"
            params = [title]
            if folder_id is None:
                query += " AND folder_id IS NULL"
            else:
                query += " AND folder_id = ?"
                params.append(folder_id)
            if exclude_id is not None:
                query += " AND id != ?"
                params.append(exclude_id)
            cur.execute(query, params)
            return cur.fetchone() is not None


storage = StorageManager()
