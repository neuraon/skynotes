import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt, QMimeData
from PyQt6.QtGui import QAction, QColor, QFont, QKeySequence, QTextCharFormat, QTextCursor, QTextFormat, QTextListFormat
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest

from app.core.rich_text_security import safe_link_url, sanitize_rich_html, insert_safe_link
from app.ui.editor import DocumentEditor, RichTextEditWithAI
from app.ui.link_dialog import FloatingLinkPreview
from app.ui.ribbon import RibbonBar


class RichTextSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_editor(self):
        editor = RichTextEditWithAI()
        editor.apply_theme("dark")
        return editor

    def test_link_protocol_allowlist(self):
        for url in ("https://example.com/a", "http://example.com", "mailto:person@example.com"):
            self.assertEqual(safe_link_url(url), url)
        for url in ("javascript:alert(1)", "data:text/html,hi", "file:///etc/passwd", "//example.com", "https://user:pass@example.com"):
            self.assertIsNone(safe_link_url(url), url)

    def test_html_sanitizer_keeps_format_and_removes_active_content(self):
        source = (
            '<p onclick="alert(1)"><b>bold</b> <i>italic</i> '
            '<a href="javascript:alert(1)" onmouseover="bad()">bad link</a> '
            '<a href="https://example.com">safe link</a>'
            '<script>run_bad_code()</script><svg onload="bad()"><text>hidden</text></svg>'
            '<img src="file:///secret"> tail</p>'
        )
        safe = sanitize_rich_html(source)
        self.assertIn("<b>bold</b>", safe)
        self.assertIn("<i>italic</i>", safe)
        self.assertIn('href="https://example.com"', safe)
        self.assertNotIn("onclick", safe)
        self.assertNotIn("onmouseover", safe)
        self.assertNotIn("javascript:", safe)
        self.assertNotIn("run_bad_code", safe)
        self.assertNotIn("hidden", safe)
        self.assertNotIn("file:///secret", safe)
        self.assertIn("tail", safe)

    def test_link_insertion_preserves_selected_format_and_rejects_unsafe_url(self):
        editor = self.make_editor()
        cursor = editor.textCursor()
        fmt = QTextCharFormat()
        fmt.setFontWeight(700)
        fmt.setForeground(Qt.GlobalColor.red)
        cursor.insertText("styled link", fmt)
        cursor = editor.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(len("styled link"), QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)
        self.assertTrue(insert_safe_link(editor, "styled link", "https://example.com"))
        self.assertFalse(insert_safe_link(editor, "styled link", "javascript:alert(1)"))
        block = editor.document().firstBlock()
        link_fragment = block.begin().fragment()
        self.assertTrue(link_fragment.charFormat().isAnchor())
        self.assertEqual(link_fragment.charFormat().anchorHref(), "https://example.com")
        self.assertEqual(link_fragment.charFormat().fontWeight(), 700)
        self.assertTrue(link_fragment.charFormat().foreground().color().red() > 200)

    def test_preview_refuses_to_open_unsafe_url(self):
        from unittest.mock import patch
        preview = FloatingLinkPreview()
        preview.current_url = "javascript:alert(1)"
        with patch("app.ui.link_dialog.QDesktopServices.openUrl") as open_url:
            preview._open_url()
        open_url.assert_not_called()

    def test_paste_sanitizes_html_and_keeps_paragraph_format(self):
        editor = self.make_editor()
        mime = QMimeData()
        mime.setHtml('<p><strong>Keep</strong></p><script>evil()</script><p>text</p>')
        editor.insertFromMimeData(mime)
        self.assertEqual(editor.toPlainText().replace("\u2029", "\n"), "Keep\ntext")
        self.assertNotIn("evil()", editor.toHtml())
        editor.undo()
        self.assertEqual(editor.toPlainText(), "")
        editor.redo()
        self.assertIn("Keep", editor.toPlainText())

    def test_copy_cut_paste_and_undo_redo_keep_text(self):
        editor = self.make_editor()
        editor.setPlainText("alpha beta")
        cursor = editor.textCursor()
        cursor.setPosition(6)
        cursor.setPosition(10, QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)
        editor.copy()
        editor.cut()
        self.assertEqual(editor.toPlainText(), "alpha ")
        editor.undo()
        self.assertEqual(editor.toPlainText(), "alpha beta")
        editor.redo()
        self.assertEqual(editor.toPlainText(), "alpha ")
        editor.paste()
        self.assertEqual(editor.toPlainText(), "alpha beta")

    def test_editor_keyboard_shortcuts_typing_and_paragraphs(self):
        editor = self.make_editor()
        undo_action = QAction(editor)
        undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        undo_action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        undo_action.triggered.connect(editor.undo)
        editor.show()
        editor.setFocus()
        QTest.keyClicks(editor, "abc")
        QTest.keyClick(editor, Qt.Key.Key_Return)
        QTest.keyClicks(editor, "def")
        self.assertEqual(editor.toPlainText(), "abc\ndef")
        QTest.keyClick(editor, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(editor.toPlainText(), "abc\n")
        QTest.keyClick(editor, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(editor.toPlainText(), "abc\ndef")
        QTest.keyClick(editor, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        self.assertTrue(editor.textCursor().hasSelection())

    def test_ordered_list_style_survives_sanitization(self):
        safe = sanitize_rich_html('<ol type="a" start="3"><li>first</li><li>second</li></ol>')
        self.assertIn('<ol type="a" start="3">', safe)
        editor = self.make_editor()
        editor.setHtml(safe)
        serialized = editor.toHtml()
        self.assertIn('<ol type="a"', serialized)

    def test_case_change_preserves_mixed_formatting_and_undo(self):
        editor = self.make_editor()
        cursor = editor.textCursor()
        bold = QTextCharFormat()
        bold.setFontWeight(700)
        cursor.insertText("hello ", bold)
        plain = QTextCharFormat()
        plain.setForeground(Qt.GlobalColor.red)
        cursor.insertText("world", plain)
        cursor = editor.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(11, QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)
        ribbon = RibbonBar(editor)
        ribbon._change_case("upper")
        self.assertEqual(editor.toPlainText(), "HELLO WORLD")
        doc = editor.document()
        self.assertEqual(doc.findBlock(0).begin().fragment().charFormat().fontWeight(), 700)
        block_iterator = doc.findBlock(0).begin()
        block_iterator += 1
        second = block_iterator.fragment()
        self.assertTrue(second.charFormat().foreground().color().red() > 200)
        editor.undo()
        self.assertEqual(editor.toPlainText(), "hello world")

    def test_theme_switch_preserves_selection_and_undo_content(self):
        editor = DocumentEditor()
        editor.set_content("Test", "<p>existing text</p>")
        cursor = editor.text_edit.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(8, QTextCursor.MoveMode.KeepAnchor)
        editor.text_edit.setTextCursor(cursor)
        editor.text_edit.insertPlainText("replacement")
        before = editor.text_edit.toPlainText()
        cursor = editor.text_edit.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(11, QTextCursor.MoveMode.KeepAnchor)
        editor.text_edit.setTextCursor(cursor)
        editor.set_theme("light")
        self.assertEqual(editor.text_edit.toPlainText(), before)
        self.assertTrue(editor.text_edit.textCursor().hasSelection())
        editor.text_edit.undo()
        self.assertEqual(editor.text_edit.toPlainText(), "existing text")

    def test_case_change_keeps_paragraphs_and_non_bmp_cursor_ranges(self):
        editor = self.make_editor()
        cursor = editor.textCursor()
        cursor.insertText("first 😀 line\nsecond line")
        cursor = editor.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(editor.document().characterCount() - 1, QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)
        ribbon = RibbonBar(editor)
        ribbon._change_case("upper")
        self.assertEqual(editor.toPlainText(), "FIRST 😀 LINE\nSECOND LINE")
        self.assertTrue(editor.textCursor().hasSelection())
        editor.undo()
        self.assertEqual(editor.toPlainText(), "first 😀 line\nsecond line")

    def test_toolbar_text_and_paragraph_formatting_controls(self):
        editor = self.make_editor()
        cursor = editor.textCursor()
        cursor.insertText("format me")
        cursor.setPosition(0)
        cursor.setPosition(9, QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)
        ribbon = RibbonBar(editor)

        for button, handler in (
            (ribbon.btn_bold, ribbon._toggle_bold),
            (ribbon.btn_italic, ribbon._toggle_italic),
            (ribbon.btn_underline, ribbon._toggle_underline),
            (ribbon.btn_strike, ribbon._toggle_strikethrough),
        ):
            button.setChecked(True)
            handler()
        ribbon._set_font_size("18")
        ribbon._set_font_family(QFont("Arial"))
        ribbon._apply_text_color(QColor("#cc2233"))
        ribbon._apply_highlight_color(QColor("#ffee66"))

        fmt = editor.document().firstBlock().begin().fragment().charFormat()
        self.assertTrue(fmt.fontWeight() >= QFont.Weight.Bold)
        self.assertTrue(fmt.fontItalic() and fmt.fontUnderline() and fmt.fontStrikeOut())
        self.assertAlmostEqual(fmt.fontPointSize(), 18.0)
        self.assertEqual(fmt.fontFamilies()[0], "Arial")
        self.assertEqual(fmt.foreground().color(), QColor("#cc2233"))
        self.assertEqual(fmt.background().color(), QColor("#ffee66"))

        ribbon._set_alignment(Qt.AlignmentFlag.AlignHCenter)
        ribbon._indent()
        ribbon._set_line_spacing(1.5)
        ribbon._set_paragraph_spacing(top=7, bottom=9)
        block_format = editor.textCursor().blockFormat()
        self.assertTrue(block_format.alignment() & Qt.AlignmentFlag.AlignHCenter)
        self.assertGreater(block_format.leftMargin(), 0)
        self.assertAlmostEqual(block_format.lineHeight(), 150.0)
        self.assertEqual(block_format.topMargin(), 7.0)
        self.assertEqual(block_format.bottomMargin(), 9.0)
        ribbon._insert_bullet_list()
        self.assertIsNotNone(editor.textCursor().currentList())
        self.assertEqual(editor.textCursor().currentList().format().style(), QTextListFormat.Style.ListDisc)

    def test_pagination_keeps_large_document_text_accessible(self):
        editor = DocumentEditor()
        content = "".join(f"<p>Paragraph {index} with enough content to wrap naturally.</p>" for index in range(400))
        editor.set_content("Long document", content)
        self.app.processEvents()
        stable_page_count = len(editor.pages)
        editor._do_check_auto_overflow()
        self.app.processEvents()
        self.assertEqual(len(editor.pages), stable_page_count)
        self.assertGreaterEqual(len(editor.pages), 2)
        plain_text = editor.text_edit.toPlainText()
        self.assertIn("Paragraph 0", plain_text)
        self.assertIn("Paragraph 399", plain_text)
        cursor = editor.text_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        editor.text_edit.setTextCursor(cursor)
        self.assertGreaterEqual(editor.get_current_page_number(), 2)

    def test_stored_page_break_and_paragraph_spacing_survive_sanitization(self):
        editor = DocumentEditor()
        editor.set_content("Page breaks", "<p style='margin-top:12px'>first</p><p style='margin-top:123px; page-break-before:always'>second</p>")
        self.app.processEvents()
        self.assertEqual(len(editor.pages), 2)
        first_block = editor.text_edit.document().findBlockByNumber(0)
        second_block = editor.text_edit.document().findBlockByNumber(1)
        self.assertEqual(first_block.blockFormat().topMargin(), 12)
        self.assertTrue(second_block.blockFormat().pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)

        saved_html = editor.get_html()
        reopened = DocumentEditor()
        reopened.set_content("Page breaks", saved_html)
        self.app.processEvents()
        self.assertEqual(len(reopened.pages), 2)

    def test_undo_after_overflow_restores_only_user_content(self):
        editor = DocumentEditor()
        initial_html = "".join(f"<p>line {index}</p>" for index in range(35))
        editor.set_content("Undo at page boundary", initial_html)
        self.app.processEvents()
        before = editor.text_edit.toPlainText()
        cursor = editor.text_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText("\n" + "overflow text\n" * 90)
        editor.text_edit.setTextCursor(cursor)
        editor._check_auto_overflow()
        QTest.qWait(120)
        self.assertGreaterEqual(len(editor.pages), 2)
        editor.text_edit.undo()
        self.assertEqual(editor.text_edit.toPlainText(), before)
        editor.text_edit.redo()
        self.assertTrue(editor.text_edit.toPlainText().startswith(before))
        self.assertTrue(editor.text_edit.toPlainText().endswith("overflow text\n" * 90))
        self.assertGreaterEqual(len(editor.pages), 2)

    def test_deleting_trailing_page_content_collapses_page_and_undo_restores_it(self):
        editor = DocumentEditor()
        editor.set_content("Collapse page", "<p>first page</p><p style='page-break-before:always'>second page</p>")
        editor._refresh_pages_model()
        self.assertEqual(len(editor.pages), 2)
        cursor = editor.text_edit.textCursor()
        cursor.setPosition(editor.pages[1].start_pos)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        editor.text_edit.setTextCursor(cursor)
        editor._do_check_auto_overflow()
        self.assertEqual(len(editor.pages), 1)
        editor.text_edit.undo()
        editor._do_check_auto_overflow()
        self.assertIn("second page", editor.text_edit.toPlainText())
        self.assertEqual(len(editor.pages), 2)

    def test_pages_panel_delete_first_page_uses_valid_qt_page_break_flag(self):
        editor = DocumentEditor()
        editor.set_content("Delete first page", "<p>first page</p><p style='page-break-before:always'>second page</p>")
        editor._refresh_pages_model()
        editor._delete_page(0)
        self.assertEqual(len(editor.pages), 1)
        self.assertIn("second page", editor.text_edit.toPlainText())
        self.assertNotIn("first page", editor.text_edit.toPlainText())

    def test_explicit_blank_page_survives_other_edits_then_collapses_when_emptied(self):
        editor = DocumentEditor()
        editor.set_content("Manual page", "<p>first page</p>")
        editor._add_page()
        self.assertEqual(len(editor.pages), 2)
        cursor = editor.text_edit.textCursor()
        cursor.setPosition(0)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
        cursor.insertText(" edited")
        editor.text_edit.setTextCursor(cursor)
        editor._do_check_auto_overflow()
        self.assertEqual(len(editor.pages), 2)

        cursor = QTextCursor(editor.text_edit.document())
        cursor.setPosition(editor.pages[-1].start_pos)
        cursor.insertText("temporary")
        editor.text_edit.setTextCursor(cursor)
        editor._check_auto_overflow()
        editor._do_check_auto_overflow()
        self.assertEqual(len(editor.pages), 2)
        cursor = editor.text_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        editor.text_edit.setTextCursor(cursor)
        editor._do_check_auto_overflow()
        self.assertEqual(len(editor.pages), 1)

    def test_code_block_and_datetime_features_completely_removed(self):
        editor = self.make_editor()
        ribbon = RibbonBar(editor)
        self.assertFalse(hasattr(ribbon, "btn_code"))
        self.assertFalse(hasattr(ribbon, "btn_datetime"))
        self.assertFalse(hasattr(ribbon, "_insert_code_block"))
        self.assertFalse(hasattr(ribbon, "_insert_date_time"))
        self.assertIsNone(ribbon.findChild(RibbonBar, "btnCode"))
        self.assertIsNone(ribbon.findChild(RibbonBar, "btnDateTime"))

        # User-written date/time and code strings remain fully supported
        cursor = editor.textCursor()
        user_content = "Meeting on October 10, 2026 at 08:30 AM.\nCode example: const x = 42;"
        cursor.insertText(user_content)
        self.assertIn("October 10, 2026", editor.toPlainText())
        self.assertIn("const x = 42;", editor.toPlainText())


if __name__ == "__main__":
    unittest.main()
