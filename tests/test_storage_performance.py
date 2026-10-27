import tempfile
import time
import unittest
from app.core.storage import StorageManager


class TestStoragePerformance(unittest.TestCase):
    def setUp(self):
        self.tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.storage = StorageManager(db_path=self.tmp_db.name)

    def test_get_notes_include_content(self):
        folder_id = self.storage.create_folder("Test Folder")
        note_id = self.storage.create_note(
            title="Sample Note",
            folder_id=folder_id,
            content_html="<p>Sample HTML</p>",
            content_plain="Sample Plain",
        )

        notes_without_content = self.storage.get_notes(folder_id=folder_id, include_content=False)
        self.assertEqual(len(notes_without_content), 1)
        self.assertNotIn("content_html", notes_without_content[0])

        notes_with_content = self.storage.get_notes(folder_id=folder_id, include_content=True)
        self.assertEqual(len(notes_with_content), 1)
        self.assertIn("content_html", notes_with_content[0])
        self.assertEqual(notes_with_content[0]["content_html"], "<p>Sample HTML</p>")
        self.assertEqual(notes_with_content[0]["content_plain"], "Sample Plain")

    def test_duplicate_folder_correctness(self):
        # Create parent folder with note and child folder with note
        parent_id = self.storage.create_folder("Parent")
        self.storage.create_note(
            title="Parent Note 1",
            folder_id=parent_id,
            content_html="<b>P1 HTML</b>",
            content_plain="P1 Plain",
        )

        child_id = self.storage.create_folder("Child", parent_id=parent_id)
        self.storage.create_note(
            title="Child Note 1",
            folder_id=child_id,
            content_html="<i>C1 HTML</i>",
            content_plain="C1 Plain",
        )

        dup_parent_id = self.storage.duplicate_folder(parent_id)
        self.assertIsNotNone(dup_parent_id)

        dup_parent = self.storage.get_folder(dup_parent_id)
        self.assertEqual(dup_parent["name"], "Parent (Copy)")

        dup_parent_notes = self.storage.get_notes(folder_id=dup_parent_id, include_content=True)
        self.assertEqual(len(dup_parent_notes), 1)
        self.assertEqual(dup_parent_notes[0]["title"], "Parent Note 1")
        self.assertEqual(dup_parent_notes[0]["content_html"], "<b>P1 HTML</b>")

        child_folders = self.storage.get_folders(parent_id=dup_parent_id)
        self.assertEqual(len(child_folders), 1)
        self.assertEqual(child_folders[0]["name"], "Child")

        dup_child_notes = self.storage.get_notes(folder_id=child_folders[0]["id"], include_content=True)
        self.assertEqual(len(dup_child_notes), 1)
        self.assertEqual(dup_child_notes[0]["title"], "Child Note 1")
        self.assertEqual(dup_child_notes[0]["content_html"], "<i>C1 HTML</i>")

    def test_duplicate_folder_performance_and_query_count(self):
        folder_id = self.storage.create_folder("Bulk Folder")
        num_notes = 200

        for i in range(num_notes):
            self.storage.create_note(
                title=f"Note {i}",
                folder_id=folder_id,
                content_html=f"<p>HTML Content {i}</p>",
                content_plain=f"Plain Content {i}",
            )

        # Track number of SELECT statements during duplicate_folder
        select_queries = []

        conn = self.storage.get_connection()

        def trace_callback(stmt):
            if stmt.strip().upper().startswith("SELECT"):
                select_queries.append(stmt)

        conn.set_trace_callback(trace_callback)

        start_time = time.perf_counter()
        dup_folder_id = self.storage.duplicate_folder(folder_id)
        elapsed_ms = (time.perf_counter() - start_time) * 1000

        duplicated_notes = self.storage.get_notes(folder_id=dup_folder_id)
        self.assertEqual(len(duplicated_notes), num_notes)

        # Note queries check: N+1 SELECT queries would execute >= num_notes SELECT queries on notes table.
        # With single SELECT, SELECT queries on notes table for folder duplication is exactly 1.
        note_selects = [q for q in select_queries if "FROM notes" in q]
        print(f"Duplicating {num_notes} notes took {elapsed_ms:.2f} ms")
        print(f"SELECT queries on 'notes' table: {len(note_selects)}")

        self.assertLessEqual(len(note_selects), 1, "Should execute at most 1 SELECT query on notes table (no N+1 query)")


if __name__ == "__main__":
    unittest.main()
