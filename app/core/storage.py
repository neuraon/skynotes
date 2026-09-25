import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from app.config import CONFIG_DIR

DB_PATH = CONFIG_DIR / "skynotes.db"
_UNSET = object()


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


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
                    is_pinned INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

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
            <li><b>Word-Class Formatting:</b> Headings, bold, italic, underline, custom fonts, text colors, highlights, bullet/numbered lists, and tables.</li>
            <li><b>Local GGUF AI:</b> Connect any local <code>.gguf</code> model file to summarize, rewrite, continue writing, or chat right beside your notes.</li>
            <li><b>Instant Export:</b> Export your formatted documents directly to PDF or HTML with one click.</li>
        </ul>
        <hr/>
        <p><i>Tip: Open the AI Assistant panel on the right and load your .gguf model to get started with offline intelligence!</i></p>
        """
        welcome_plain = "Welcome to Skynotes by Neuraon\n\nSkynotes is your private, offline desktop workspace combining a Word-like document editor with integrated local GGUF AI intelligence.\n\nKey Features:\n- 100% Offline & Private: Zero telemetry, zero online APIs.\n- Word-Class Formatting: Headings, bold, italic, underline, lists, and tables.\n- Local GGUF AI: Connect any local .gguf model file.\n- Instant Export: Export to PDF or HTML."
        
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO notes (title, content_html, content_plain) VALUES (?, ?, ?)",
            ("Welcome to Skynotes", welcome_html.strip(), welcome_plain.strip())
        )
        conn.commit()

    # --- Folder Operations ---
    def create_folder(self, name, parent_id=None):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO folders (name, parent_id) VALUES (?, ?)", (name, parent_id))
            conn.commit()
            return cur.lastrowid

    def get_folders(self):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM folders ORDER BY name ASC")
            return [dict(row) for row in cur.fetchall()]

    def rename_folder(self, folder_id, new_name):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE folders SET name = ? WHERE id = ?", (new_name, folder_id))
            conn.commit()

    def delete_folder(self, folder_id):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
            conn.commit()

    # --- Note Operations ---
    def create_note(self, title="Untitled Note", folder_id=None, content_html="", content_plain=""):
        with self.get_connection() as conn:
            cur = conn.cursor()
            now = _utc_now()
            cur.execute(
                """
                INSERT INTO notes (title, folder_id, content_html, content_plain, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (title, folder_id, content_html, content_plain, now, now)
            )
            conn.commit()
            return cur.lastrowid

    def get_notes(self, folder_id=None, search_query=None):
        with self.get_connection() as conn:
            cur = conn.cursor()
            query = "SELECT id, folder_id, title, is_pinned, created_at, updated_at FROM notes WHERE 1=1"
            params = []

            if folder_id is not None:
                query += " AND folder_id = ?"
                params.append(folder_id)

            if search_query:
                query += " AND (title LIKE ? ESCAPE '\\' OR content_plain LIKE ? ESCAPE '\\')"
                like_str = f"%{_escape_like(search_query)}%"
                params.extend([like_str, like_str])

            query += " ORDER BY is_pinned DESC, updated_at DESC"
            cur.execute(query, params)
            return [dict(row) for row in cur.fetchall()]

    def get_note(self, note_id):
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_note(self, note_id, title=None, content_html=None, content_plain=None, is_pinned=None, folder_id=_UNSET):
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


storage = StorageManager()
