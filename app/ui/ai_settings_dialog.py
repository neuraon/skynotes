"""Small user-facing preferences for the centralized Skynotes AI prompt builder."""
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QVBoxLayout,
)
from app.config import config
from app.ui.style import get_tokens


class AISettingsDialog(QDialog):
    """Configure writing preferences used by Skynotes AI's dynamic system prompt."""

    def __init__(self, parent=None):
        super().__init__(parent)
        theme = config.get("theme", "dark")
        tokens = get_tokens(theme)
        self.setWindowTitle("AI Writing Settings")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(14)

        title = QLabel("AI Writing Settings")
        title.setStyleSheet(f"font-size: 16px; font-weight: 700; color: {tokens.text_primary};")
        layout.addWidget(title)

        description = QLabel("These preferences guide Skynotes AI when your request does not specify a style or length.")
        description.setWordWrap(True)
        description.setStyleSheet(f"font-size: 12px; color: {tokens.text_secondary};")
        layout.addWidget(description)

        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)

        self.style_combo = QComboBox()
        self.style_combo.addItem("Match my document", "match_document")
        self.style_combo.addItem("Professional", "professional")
        self.style_combo.addItem("Friendly", "friendly")
        self.style_combo.addItem("Simple and clear", "simple")
        self.style_combo.setCurrentIndex(max(0, self.style_combo.findData(config.get("ai_writing_style", "match_document"))))
        form.addRow("Writing style", self.style_combo)

        self.length_combo = QComboBox()
        self.length_combo.addItem("Concise", "concise")
        self.length_combo.addItem("Balanced", "balanced")
        self.length_combo.addItem("Detailed", "detailed")
        self.length_combo.setCurrentIndex(max(0, self.length_combo.findData(config.get("ai_response_length", "balanced"))))
        form.addRow("Response length", self.length_combo)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _save_and_accept(self):
        config.set("ai_writing_style", self.style_combo.currentData())
        config.set("ai_response_length", self.length_combo.currentData())
        self.accept()
