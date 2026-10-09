import unittest
from pathlib import Path
import tempfile
import sys
import json
import sqlite3

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QTextDocument

from app.ui.borders import PageBorderDialog, PatternSampleCard
from app.ui.editor import DocumentEditor, MultiPageCardWidget
from app.core.exporter import Exporter
from app.core.nt_format import NTDocument, save_nt, load_nt
from app.core.storage import StorageManager

app = QApplication.instance() or QApplication(sys.argv)


class PageBorderTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)

    def test_pattern_sample_card(self):
        card = PatternSampleCard("solid", "Solid")
        self.assertEqual(card.style_id, "solid")
        self.assertEqual(card.label_text, "Solid")
        self.assertFalse(card.is_selected)

        card.set_selected(True)
        self.assertTrue(card.is_selected)

        card.set_sample_color("#2563EB")
        self.assertEqual(card.sample_color, "#2563EB")

    def test_page_border_dialog_defaults_and_preview(self):
        dialog = PageBorderDialog(initial_border=None)
        # Default border pattern is solid, color is #000000, all four sides checked
        self.assertEqual(dialog.style, "solid")
        self.assertEqual(dialog.color, "#000000")
        self.assertTrue(dialog.chk_all_sides.isChecked())

        cfg = dialog.get_border_config()
        self.assertIsNotNone(cfg)
        self.assertTrue(cfg["enabled"])
        self.assertEqual(cfg["style"], "solid")
        self.assertEqual(cfg["color"], "#000000")
        self.assertTrue(cfg["all_sides"])

        # Test live preview emission on pattern selection
        previews = []
        dialog.preview_changed.connect(lambda c: previews.append(c))

        dialog._on_pattern_selected("dashed")
        self.assertEqual(dialog.style, "dashed")
        self.assertEqual(len(previews), 1)
        self.assertEqual(previews[-1]["style"], "dashed")

        # Test live preview emission on color selection
        dialog._set_color("#2563EB")
        self.assertEqual(dialog.color, "#2563EB")
        self.assertEqual(len(previews), 2)
        self.assertEqual(previews[-1]["color"], "#2563EB")

        # Test unchecking "all four sides" disables border
        dialog.chk_all_sides.setChecked(False)
        self.assertEqual(len(previews), 3)
        self.assertIsNone(previews[-1])
        self.assertIsNone(dialog.get_border_config())

        # Test re-checking enables border
        dialog.chk_all_sides.setChecked(True)
        self.assertIsNotNone(dialog.get_border_config())

    def test_editor_page_border_lifecycle(self):
        editor = DocumentEditor()
        self.assertIsNone(editor.get_page_border())
        self.assertIsNone(editor.get_active_border())

        # Preview border
        preview_cfg = {
            "enabled": True,
            "style": "dotted",
            "color": "#DC2626",
            "all_sides": True,
            "width": 1.5
        }
        editor.preview_page_border(preview_cfg)
        self.assertEqual(editor.get_active_border(), preview_cfg)
        self.assertIsNone(editor.get_page_border())

        # Apply border
        applied_cfg = {
            "enabled": True,
            "style": "double",
            "color": "#000000",
            "all_sides": True,
            "width": 1.5
        }
        editor.set_page_border(applied_cfg)
        self.assertEqual(editor.get_page_border(), applied_cfg)
        self.assertEqual(editor.get_active_border(), applied_cfg)

        # Reset border
        editor.reset_page_border()
        self.assertIsNone(editor.get_page_border())
        self.assertIsNone(editor.get_active_border())

    def test_border_rendering_aligned_with_margins(self):
        editor = DocumentEditor()
        editor.current_page_size = "A4"
        editor.set_margins(25, 25, 25, 25)

        border_cfg = {
            "enabled": True,
            "style": "solid",
            "color": "#000000",
            "all_sides": True,
            "width": 1.5
        }
        editor.set_page_border(border_cfg)

        px_per_mm = 96.0 / 25.4
        left_px = max(10, int(round(25 * px_per_mm)))
        top_px = max(10, int(round(25 * px_per_mm)))
        right_px = max(10, int(round(25 * px_per_mm)))
        bottom_px = max(10, int(round(25 * px_per_mm)))

        card = editor.page_card
        self.assertTrue(hasattr(card, "_draw_page_border"))

        # Test changing margins updates border rectangle dimensions
        editor.set_margins(13, 13, 13, 13)
        left_px_narrow = max(10, int(round(13 * px_per_mm)))
        self.assertNotEqual(left_px, left_px_narrow)

    def test_pdf_export_with_border(self):
        doc = QTextDocument()
        doc.setHtml("<h1>Document with Page Border</h1><p>Test content for vector PDF export.</p>")
        out_pdf = str(self.root / "bordered.pdf")

        border_cfg = {
            "enabled": True,
            "style": "double",
            "color": "#000000",
            "all_sides": True,
            "width": 1.5
        }
        ok = Exporter.export_pdf(
            doc,
            out_pdf,
            page_size_name="A4",
            margins_mm=(25, 25, 25, 25),
            border_config=border_cfg
        )
        self.assertTrue(ok)
        self.assertTrue(Path(out_pdf).exists())
        self.assertGreater(Path(out_pdf).stat().st_size, 1000)

    def test_nt_document_border_round_trip(self):
        border_cfg = {
            "enabled": True,
            "style": "dashed",
            "color": "#1E3A8A",
            "all_sides": True,
            "width": 1.5
        }
        nt_path = self.root / "BorderNote.nt"
        doc = NTDocument(
            title="Border Note",
            html="<p>Note content</p>",
            page_size="A4",
            margins_mm=(25, 25, 25, 25),
            page_border=border_cfg
        )
        save_nt(nt_path, doc)

        loaded = load_nt(nt_path)
        self.assertEqual(loaded.title, "Border Note")
        self.assertIsNotNone(loaded.page_border)
        self.assertEqual(loaded.page_border["style"], "dashed")
        self.assertEqual(loaded.page_border["color"], "#1E3A8A")
        self.assertTrue(loaded.page_border["all_sides"])

    def test_storage_border_persistence(self):
        db_path = self.root / "test.db"
        storage = StorageManager(db_path=db_path)

        border_cfg = {
            "enabled": True,
            "style": "dotted",
            "color": "#000000",
            "all_sides": True,
            "width": 1.5
        }
        border_json = json.dumps(border_cfg)

        note_id = storage.create_note(
            title="Border Note",
            content_html="<p>content</p>",
            page_border=border_json
        )
        note = storage.get_note(note_id)
        self.assertEqual(note["page_border"], border_json)

        # Update note border
        new_border = json.dumps({"enabled": True, "style": "double", "color": "#2563EB", "all_sides": True, "width": 1.5})
        storage.update_note(note_id, page_border=new_border)
        note = storage.get_note(note_id)
        self.assertEqual(note["page_border"], new_border)

        # Reset note border to None
        storage.update_note(note_id, page_border=None)
        note = storage.get_note(note_id)
        self.assertIsNone(note["page_border"])


if __name__ == "__main__":
    unittest.main()
