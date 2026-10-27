import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication
from app.ui.inline_ai import InlineAIBar


class InlineAIAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.bar = InlineAIBar()

    def test_buttons_have_tooltips_and_accessible_names(self):
        """Verify that all buttons and controls in InlineAIBar have non-empty tooltips and accessible names."""
        self.assertTrue(self.bar.btn_close.toolTip())
        self.assertEqual(self.bar.btn_close.accessibleName(), "Close AI Copilot")
        self.assertEqual(self.bar.btn_close.accessibleDescription(), "Closes the AI Copilot bar")

        self.assertTrue(self.bar.btn_submit.toolTip())
        self.assertEqual(self.bar.btn_submit.accessibleName(), "Generate AI response")

        self.assertTrue(self.bar.txt_prompt.accessibleName())

        self.assertTrue(self.bar.btn_discard.toolTip())
        self.assertEqual(self.bar.btn_discard.accessibleName(), "Discard generated text")

        self.assertTrue(self.bar.btn_retry.toolTip())
        self.assertEqual(self.bar.btn_retry.accessibleName(), "Regenerate response")

        self.assertTrue(self.bar.btn_accept.toolTip())
        self.assertEqual(self.bar.btn_accept.accessibleName(), "Insert generated text into note")

        # Quick action chips
        self.assertGreater(len(self.bar._chips_buttons), 0)
        for btn in self.bar._chips_buttons:
            self.assertTrue(btn.toolTip().startswith("Prompt instruction:"))
            self.assertTrue(btn.accessibleName().endswith("quick action"))


if __name__ == "__main__":
    unittest.main()
