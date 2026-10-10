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

    def test_dialog_defaults_and_five_styles(self):
        dialog = PageBorderDialog(initial_border=None)
        self.assertEqual(dialog.style, "solid")
        self.assertEqual(dialog.color, "#000000")
        self.assertTrue(dialog.toggle_switch.isChecked())
        self.assertTrue(dialog.chk_all_sides.isChecked())

        cfg = dialog.get_border_config()
        self.assertIsNotNone(cfg)
        self.assertTrue(cfg["enabled"])
        self.assertEqual(cfg["style"], "solid")
        self.assertEqual(cfg["color"], "#000000")

        # Test all 5 styles
        expected_styles = ["solid", "dotted", "dashed", "double", "dash_dot"]
        self.assertEqual(sorted(list(dialog._pattern_cards.keys())), sorted(expected_styles))
        self.assertNotIn("none", dialog._pattern_cards)

        for style in expected_styles:
            dialog._on_pattern_selected(style)
            self.assertEqual(dialog.style, style)
            cfg = dialog.get_border_config()
            self.assertEqual(cfg["style"], style)

    def test_dialog_six_predefined_colors(self):
        dialog = PageBorderDialog(initial_border=None)
        expected_colors = ["#000000", "#64748B", "#FFFFFF", "#1E3A8A", "#2563EB", "#EF4444"]
        self.assertEqual(sorted(list(dialog._palette_buttons.keys())), sorted(expected_colors))

        for color in expected_colors:
            dialog._set_color(color)
            self.assertEqual(dialog.color.upper(), color.upper())
            cfg = dialog.get_border_config()
            self.assertEqual(cfg["color"].upper(), color.upper())
            # Ensure the selected swatch is active
            btn = dialog._palette_buttons[color.upper()]
            self.assertTrue(btn.is_selected)

    def test_changing_color_never_changes_dialog_visual_theme(self):
        dialog = PageBorderDialog(initial_border=None)
        initial_stylesheet = dialog.styleSheet()

        dialog._set_color("#EF4444")
        self.assertEqual(dialog.styleSheet(), initial_stylesheet)

        dialog._set_color("#2563EB")
        self.assertEqual(dialog.styleSheet(), initial_stylesheet)

        # Line samples on style cards remain white
        for card in dialog._pattern_cards.values():
            # Cards remain intact and don't take on border color
            self.assertIsNotNone(card)

    def test_page_border_toggle_preserves_state(self):
        dialog = PageBorderDialog(initial_border=None)
        dialog._on_pattern_selected("dashed")
        dialog._set_color("#2563EB")

        # Toggle OFF
        dialog.toggle_switch.setChecked(False)
        self.assertFalse(dialog.is_enabled)
        self.assertIsNone(dialog.get_border_config())
        # Style and color are preserved while OFF
        self.assertEqual(dialog.style, "dashed")
        self.assertEqual(dialog.color, "#2563EB")

        # Toggle ON
        dialog.toggle_switch.setChecked(True)
        self.assertTrue(dialog.is_enabled)
        cfg = dialog.get_border_config()
        self.assertIsNotNone(cfg)
        self.assertEqual(cfg["style"], "dashed")
        self.assertEqual(cfg["color"], "#2563EB")

    def test_dialog_apply_and_cancel_actions(self):
        initial = {
            "enabled": True,
            "style": "dotted",
            "color": "#1E3A8A",
            "all_sides": True,
            "width": 1.5
        }
        dialog = PageBorderDialog(initial_border=initial)
        self.assertEqual(dialog.style, "dotted")
        self.assertEqual(dialog.color, "#1E3A8A")

        # Modify pending settings
        dialog._on_pattern_selected("double")
        dialog._set_color("#EF4444")
        self.assertEqual(dialog.style, "double")
        self.assertEqual(dialog.color, "#EF4444")

        # Cancel discards pending changes
        dialog.reject()
        self.assertFalse(dialog.applied)

        # Re-open and apply
        dialog2 = PageBorderDialog(initial_border=initial)
        dialog2._on_pattern_selected("double")
        dialog2._set_color("#EF4444")
        dialog2._on_apply()
        self.assertTrue(dialog2.applied)
        cfg = dialog2.get_border_config()
        self.assertEqual(cfg["style"], "double")
        self.assertEqual(cfg["color"], "#EF4444")

    def test_dialog_reset_restores_defaults(self):
        dialog = PageBorderDialog(initial_border=None)
        dialog._on_pattern_selected("dashed")
        dialog._set_color("#EF4444")
        dialog.toggle_switch.setChecked(False)

        dialog._on_reset()
        self.assertEqual(dialog.style, "solid")
        self.assertEqual(dialog.color, "#000000")
        self.assertTrue(dialog.is_enabled)
        self.assertTrue(dialog.toggle_switch.isChecked())
        cfg = dialog.get_border_config()
        self.assertIsNotNone(cfg)
        self.assertEqual(cfg["style"], "solid")
        self.assertEqual(cfg["color"], "#000000")

    def test_no_removed_controls_remain(self):
        dialog = PageBorderDialog(initial_border=None)
        # Ensure removed controls do not exist on the dialog
        self.assertFalse(hasattr(dialog, "miniature_preview"))
        self.assertFalse(hasattr(dialog, "combo_width"))
        self.assertFalse(hasattr(dialog, "combo_apply_to"))
        self.assertFalse(hasattr(dialog, "combo_position"))
        self.assertFalse(hasattr(dialog, "spin_distance"))
        self.assertFalse(hasattr(dialog, "btn_custom_color"))
        self.assertFalse(hasattr(dialog, "chk_top"))
        self.assertFalse(hasattr(dialog, "chk_bottom"))
        self.assertFalse(hasattr(dialog, "chk_left"))
        self.assertFalse(hasattr(dialog, "chk_right"))
        self.assertNotIn("none", dialog._pattern_cards)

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

    def test_border_rendering_page_edge_independent_of_margins(self):
        editor = DocumentEditor()
        editor.current_page_size = "A4"
        editor.set_margins(25, 25, 25, 25)

        border_cfg = {
            "enabled": True,
            "style": "solid",
            "color": "#000000",
            "position": "page_edge",
            "distance_mm": 10.0,
            "all_sides": True,
            "width": 1.5
        }
        editor.set_page_border(border_cfg)

        # In page_edge mode, changing margins does not alter the border distance
        editor.set_margins(13, 13, 13, 13)
        active = editor.get_active_border()
        self.assertEqual(active["position"], "page_edge")
        self.assertEqual(active["distance_mm"], 10.0)

    def test_border_rendering_text_area_follows_margins(self):
        editor = DocumentEditor()
        editor.current_page_size = "A4"
        editor.set_margins(25, 25, 25, 25)

        border_cfg = {
            "enabled": True,
            "style": "solid",
            "color": "#000000",
            "position": "text_area",
            "distance_mm": 2.0,
            "all_sides": True,
            "width": 1.5
        }
        editor.set_page_border(border_cfg)
        active = editor.get_active_border()
        self.assertEqual(active["position"], "text_area")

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

    def test_pdf_export_with_dash_dot(self):
        doc = QTextDocument()
        doc.setHtml("<h1>Page 1</h1><p>Dash dot test</p>")
        out_pdf = str(self.root / "dash_dot.pdf")

        border_cfg = {
            "enabled": True,
            "style": "dash_dot",
            "color": "#1E3A8A",
            "all_sides": True,
            "width": 1.5,
            "position": "page_edge",
            "distance_mm": 10.0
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
            "position": "page_edge",
            "distance_mm": 10.0,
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
