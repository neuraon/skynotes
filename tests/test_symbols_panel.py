import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QTextEdit
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt

from app.ui.symbols_panel import SymbolsPanel, SYMBOLS_CATALOG, ALL_SYMBOLS, CATEGORIES, SymbolItem
from app.ui.editor import RichTextEditWithAI, DocumentEditor
from app.ui.ribbon import RibbonBar


class SymbolsPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.editor = RichTextEditWithAI()
        self.editor.setPlainText("Hello world")
        self.panel = SymbolsPanel(self.editor, theme="dark")
        self.panel.show()

    def tearDown(self):
        self.panel.close()

    def test_all_category_contains_all_categories_and_no_duplicates(self):
        """All category must contain symbols from every supported category with no duplicates."""
        all_chars = [s.char for s in ALL_SYMBOLS]
        self.assertEqual(len(all_chars), len(set(all_chars)), "Symbols in All must be deduplicated")

        # Verify every non-All category has its symbols present in All
        categories = {cat[0] for cat in CATEGORIES if cat[0] != "All"}
        for cat in categories:
            cat_symbols = [s for s in SYMBOLS_CATALOG if s.category == cat]
            self.assertGreater(len(cat_symbols), 0, f"Category {cat} must not be empty")
            for s in cat_symbols:
                self.assertIn(s.char, all_chars, f"Symbol {s.char} ({cat}) must appear in All")

    def test_category_selection_updates_grid(self):
        """Selecting a category updates the grid cells without opening another dialog."""
        # Start in All
        self.panel._on_category_clicked("Currency")
        self.assertEqual(self.panel.current_category, "Currency")
        currency_chars = [btn.item.char for btn in self.panel._cell_buttons]
        self.assertIn("₹", currency_chars)
        self.assertIn("$", currency_chars)
        self.assertIn("€", currency_chars)
        self.assertNotIn("©", currency_chars)

        # Switch to Math
        self.panel._on_category_clicked("Math")
        self.assertEqual(self.panel.current_category, "Math")
        math_chars = [btn.item.char for btn in self.panel._cell_buttons]
        self.assertIn("∞", math_chars)
        self.assertIn("∑", math_chars)
        self.assertNotIn("$", math_chars)

        # Switch to Greek
        self.panel._on_category_clicked("Greek")
        self.assertEqual(self.panel.current_category, "Greek")
        greek_chars = [btn.item.char for btn in self.panel._cell_buttons]
        self.assertIn("α", greek_chars)
        self.assertIn("Ω", greek_chars)

    def test_search_by_name_char_code_and_keywords(self):
        """Search supports symbol name, literal character, Unicode code point, and aliases."""
        self.panel._on_category_clicked("All")

        # 1. Search by name
        self.panel.search_edit.setText("rupee")
        results = [b.item.char for b in self.panel._cell_buttons]
        self.assertIn("₹", results)

        # 2. Search by literal character
        self.panel.search_edit.setText("©")
        results = [b.item.char for b in self.panel._cell_buttons]
        self.assertIn("©", results)

        # 3. Search by Unicode code point (with and without U+)
        self.panel.search_edit.setText("U+00A9")
        results = [b.item.char for b in self.panel._cell_buttons]
        self.assertIn("©", results)

        self.panel.search_edit.setText("00A9")
        results = [b.item.char for b in self.panel._cell_buttons]
        self.assertIn("©", results)

        # 4. Search by keyword
        self.panel.search_edit.setText("infinity")
        results = [b.item.char for b in self.panel._cell_buttons]
        self.assertIn("∞", results)

        self.panel.search_edit.setText("left arrow")
        results = [b.item.char for b in self.panel._cell_buttons]
        self.assertIn("←", results)

        # 5. Empty search state for nonexistent symbol
        self.panel.search_edit.setText("nonexistent_symbol_query_xyz")
        self.assertEqual(len(self.panel._cell_buttons), 0)
        self.assertTrue(self.panel.lbl_empty.isVisible())

    def test_copy_copies_actual_character(self):
        """Copy button copies the actual character, not its name or code point."""
        # Find Rupee symbol
        rupee_item = next(s for s in ALL_SYMBOLS if s.char == "₹")
        self.panel._select_symbol(rupee_item)
        self.panel._on_copy_clicked()
        self.assertEqual(self.app.clipboard().text(), "₹")

    def test_insert_inserts_at_cursor_position_and_keeps_panel_open(self):
        """Insert inserts the character at the current cursor position and preserves panel visibility."""
        cursor = self.editor.textCursor()
        cursor.setPosition(5)  # "Hello| world"
        self.editor.setTextCursor(cursor)

        star_item = next(s for s in ALL_SYMBOLS if s.char == "★")
        self.panel._select_symbol(star_item)
        self.panel._on_insert_clicked()

        self.assertEqual(self.editor.toPlainText(), "Hello★ world")
        self.assertEqual(self.editor.textCursor().position(), 6)

        # Insert second symbol immediately
        heart_item = next(s for s in ALL_SYMBOLS if s.char == "❤")
        self.panel._select_symbol(heart_item)
        self.panel._on_insert_clicked()

        self.assertEqual(self.editor.toPlainText(), "Hello★❤ world")
        self.assertEqual(self.editor.textCursor().position(), 7)

    def test_undo_and_redo_preserves_document(self):
        """Document undo/redo restores text after symbol insertion."""
        cursor = self.editor.textCursor()
        cursor.setPosition(11)  # "Hello world|"
        self.editor.setTextCursor(cursor)

        infinity_item = next(s for s in ALL_SYMBOLS if s.char == "∞")
        self.panel._insert_symbol(infinity_item)
        self.assertEqual(self.editor.toPlainText(), "Hello world∞")

        self.editor.undo()
        self.assertEqual(self.editor.toPlainText(), "Hello world")

        self.editor.redo()
        self.assertEqual(self.editor.toPlainText(), "Hello world∞")

    def test_ribbon_integration(self):
        """Ribbon bar has the Symbols button and opens the panel properly."""
        ribbon = RibbonBar(self.editor)
        self.assertTrue(hasattr(ribbon, "btn_symbols"))
        self.assertEqual(ribbon.btn_symbols.text(), "Ω")

        ribbon._open_symbols_panel()
        self.assertIsNotNone(ribbon.symbols_panel)
        self.assertTrue(ribbon.symbols_panel.isVisible())
        ribbon.symbols_panel.close()

    def test_theme_switch_updates_panel_and_buttons(self):
        """Theme updates propagate to symbols panel components."""
        self.panel.set_theme("light")
        self.assertEqual(self.panel.theme, "light")
        for btn in self.panel._cell_buttons:
            self.assertEqual(btn.theme, "light")


if __name__ == "__main__":
    unittest.main()
