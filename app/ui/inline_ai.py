from typing import Optional, List, Dict
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QLabel, QFrame, QTextEdit, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from app.ai.gguf_engine import engine, LLAMA_CPP_AVAILABLE
from app.ai.worker import AIInferenceWorker
from app.config import config
from app.ui.icons import get_fa_icon
from app.ui.style import get_tokens


class InlineAIBar(QFrame):
    """Floating inline AI assistant bar for in-place text generation, rewriting, and autocomplete."""

    accepted = pyqtSignal(str)   # emits final generated text to insert/replace
    dismissed = pyqtSignal()     # closed by user

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("inlineAIFrame")
        self.worker: Optional[AIInferenceWorker] = None
        self.generated_text: str = ""
        self.target_mode: str = "insert"  # "insert" or "replace"
        self.selected_text: str = ""
        self.surrounding_text: str = ""
        self._current_theme: str = config.get("theme", "dark")
        self._chips_buttons: List[QPushButton] = []

        self._init_ui()
        self.apply_theme(self._current_theme)
        self.hide()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        # 1. Header Bar: Title + Close button
        header = QHBoxLayout()
        header.setSpacing(6)

        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(16, 16)
        self.lbl_logo.setStyleSheet("background: transparent;")
        header.addWidget(self.lbl_logo)

        self.lbl_title = QLabel("AI Copilot (Ctrl+K)")
        self.lbl_title.setStyleSheet("font-weight: 700; font-size: 13px; background: transparent;")
        header.addWidget(self.lbl_title)

        header.addStretch()

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setToolTip("Close AI Copilot (Esc)")
        self.btn_close.setAccessibleName("Close AI Copilot")
        self.btn_close.setAccessibleDescription("Closes the AI Copilot bar")
        self.btn_close.clicked.connect(self.close_bar)
        header.addWidget(self.btn_close)
        layout.addLayout(header)

        # 2. Main Input Box
        input_row = QHBoxLayout()
        self.txt_prompt = QLineEdit()
        self.txt_prompt.setPlaceholderText("Ask AI to write, rewrite, brainstorm, or edit... (Press Enter)")
        self.txt_prompt.setAccessibleName("AI prompt input")
        self.txt_prompt.returnPressed.connect(self._on_enter_pressed)
        input_row.addWidget(self.txt_prompt)

        self.btn_submit = QPushButton("Generate")
        self.btn_submit.setObjectName("primaryButton")
        self.btn_submit.setToolTip("Generate AI response for the prompt (Enter)")
        self.btn_submit.setAccessibleName("Generate AI response")
        self.btn_submit.clicked.connect(self._generate_custom_prompt)
        input_row.addWidget(self.btn_submit)

        layout.addLayout(input_row)

        # 3. Quick Action Chips
        chips_row = QHBoxLayout()
        chips_row.setSpacing(6)

        actions = [
            ("Bold Key Terms", "Rewrite this text keeping the meaning identical, but emphasize all key concepts and terms in <b>bold</b>"),
            ("Improve", "Rewrite and improve clarity and flow"),
            ("Fix Grammar", "Fix any spelling and grammar mistakes"),
            ("Shorter", "Make this more concise and brief"),
            ("Expand", "Elaborate and provide more depth"),
            ("Continue", "Continue writing the next logical sentences")
        ]

        for label, instruction in actions:
            btn = QPushButton(label)
            btn.setToolTip(f"Prompt instruction: {instruction}")
            btn.setAccessibleName(f"{label} quick action")
            btn.clicked.connect(lambda checked, ins=instruction: self._trigger_quick_action(ins))
            chips_row.addWidget(btn)
            self._chips_buttons.append(btn)

        chips_row.addStretch()
        layout.addLayout(chips_row)

        # 4. Preview / Streaming Box (Collapsible)
        self.preview_box = QTextEdit()
        self.preview_box.setReadOnly(True)
        self.preview_box.setFixedHeight(120)
        self.preview_box.setAccessibleName("AI generated text preview")
        self.preview_box.hide()
        layout.addWidget(self.preview_box)

        # 5. Bottom Action Buttons (Accept, Try Again, Discard)
        self.btn_row = QHBoxLayout()
        self.btn_row.addStretch()

        self.btn_discard = QPushButton("Discard")
        self.btn_discard.setToolTip("Discard generated response and close (Esc)")
        self.btn_discard.setAccessibleName("Discard generated text")
        self.btn_discard.clicked.connect(self.close_bar)
        self.btn_row.addWidget(self.btn_discard)

        self.btn_retry = QPushButton("Try again")
        self.btn_retry.setToolTip("Regenerate response with current prompt")
        self.btn_retry.setAccessibleName("Regenerate response")
        self.btn_retry.clicked.connect(self._retry_generation)
        self.btn_row.addWidget(self.btn_retry)

        self.btn_accept = QPushButton("Insert into note")
        self.btn_accept.setObjectName("primaryButton")
        self.btn_accept.setToolTip("Insert generated response into note")
        self.btn_accept.setAccessibleName("Insert generated text into note")
        self.btn_accept.clicked.connect(self._accept_generation)
        self.btn_row.addWidget(self.btn_accept)

        self.btn_row_widget = QWidget()
        self.btn_row_widget.setLayout(self.btn_row)
        self.btn_row_widget.hide()
        layout.addWidget(self.btn_row_widget)

    def apply_theme(self, theme: str = None):
        """Applies theme-aware tokens, styles, and vector icons to the inline AI bar."""
        if theme is None:
            theme = config.get("theme", "dark")
        self._current_theme = theme
        tokens = get_tokens(theme)

        self.lbl_logo.setPixmap(get_fa_icon("sparkles", theme, 14).pixmap(14, 14))
        self.lbl_title.setStyleSheet(f"font-weight: 700; color: {tokens.accent}; font-size: 13px; background: transparent;")

        self.btn_close.setIcon(get_fa_icon("xmark", theme, 12))
        self.btn_close.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                color: {tokens.text_muted};
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background-color: {tokens.bg_surface_hover};
                color: {tokens.danger};
            }}
        """)

        self.setStyleSheet(f"""
            QFrame#inlineAIFrame {{
                background-color: {tokens.bg_surface};
                border: 1.5px solid {tokens.border_focus};
                border-radius: 10px;
            }}
        """)

        self.txt_prompt.setStyleSheet(f"""
            QLineEdit {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_input};
                border-radius: 6px;
                padding: 6px 10px;
                font-size: 13px;
                color: {tokens.text_primary};
            }}
            QLineEdit:focus {{
                border: 1.5px solid {tokens.border_focus};
            }}
        """)

        chip_style = f"""
            QPushButton {{
                background-color: {tokens.bg_surface_elevated};
                color: {tokens.text_primary};
                border: 1px solid {tokens.border_medium};
                border-radius: 12px;
                padding: 3px 10px;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {tokens.accent_subtle};
                border-color: {tokens.accent_border};
                color: {tokens.accent};
            }}
        """
        for btn in self._chips_buttons:
            btn.setStyleSheet(chip_style)

        self.preview_box.setStyleSheet(f"""
            QTextEdit {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
                padding: 8px;
                font-size: 12px;
                color: {tokens.text_primary};
            }}
        """)

        self.btn_submit.setIcon(get_fa_icon("paper_plane", theme, 12, custom_color="#ffffff"))
        self.btn_retry.setIcon(get_fa_icon("redo", theme, 12))
        self.btn_accept.setIcon(get_fa_icon("check", theme, 12, custom_color="#ffffff"))

    def set_theme(self, theme: str):
        self.apply_theme(theme)

    def open_bar(self, selected_text: str = "", surrounding_text: str = ""):
        """Opens and focuses the inline AI bar with contextual text."""
        self.selected_text = selected_text
        self.surrounding_text = surrounding_text
        self.generated_text = ""
        self.preview_box.clear()
        self.preview_box.hide()
        self.btn_row_widget.hide()

        if selected_text:
            self.target_mode = "replace"
            self.lbl_title.setText(f"AI Copilot — Editing Selection ({len(selected_text.split())} words)")
            self.txt_prompt.setPlaceholderText("How should AI edit the selected text? (e.g. 'rewrite in formal tone')")
        else:
            self.target_mode = "insert"
            self.lbl_title.setText("AI Copilot — Inline Writer")
            self.txt_prompt.setPlaceholderText("Ask AI to write anything... (e.g. 'Draft an email about...')")

        self.show()
        self.txt_prompt.setFocus()
        self.txt_prompt.selectAll()

    def close_bar(self):
        if self.worker:
            self.worker.stop()
        self.hide()
        self.dismissed.emit()

    def _on_enter_pressed(self):
        self._generate_custom_prompt()

    def _trigger_quick_action(self, instruction: str):
        self.txt_prompt.setText(instruction)
        self._execute_ai(instruction)

    def _generate_custom_prompt(self):
        prompt = self.txt_prompt.text().strip()
        if not prompt:
            return
        self._execute_ai(prompt)

    def _execute_ai(self, prompt: str):
        if not LLAMA_CPP_AVAILABLE:
            QMessageBox.warning(
                self, "Dependency Missing",
                "llama-cpp-python is required to run local AI models.\n\n"
                "Install the pre-built wheel on Windows via:\n"
                "pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
            )
            return

        if not engine.is_loaded():
            QMessageBox.warning(
                self, "No Model Loaded",
                "Please load a .gguf model first using the 'Manage GGUF Model' menu (Ctrl+M)."
            )
            return

        # Prepare messages
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": "You are an expert AI text editor assistant. Generate high-quality text as requested without conversational filler or prefixes."}
        ]

        if self.selected_text:
            user_msg = (
                f"Selected text from document:\n```\n{self.selected_text}\n```\n\n"
                f"Instruction: {prompt}\n\n"
                f"Output only the revised or resulting text:"
            )
        else:
            context_snip = self.surrounding_text[-1500:] if self.surrounding_text else ""
            user_msg = (
                f"Context from preceding document:\n```\n{context_snip}\n```\n\n"
                f"Task: {prompt}\n\n"
                f"Output the resulting text directly:"
            )

        messages.append({"role": "user", "content": user_msg})

        # UI state
        self.preview_box.show()
        self.preview_box.clear()
        self.btn_row_widget.show()
        self.btn_accept.setEnabled(False)
        self.btn_submit.setEnabled(False)
        self.generated_text = ""

        # Launch Worker
        temp = config.get("temperature", 0.7)
        self.worker = AIInferenceWorker(messages=messages, max_tokens=1024, temperature=temp)
        self.worker.token_received.connect(self._on_token_stream)
        self.worker.finished.connect(self._on_stream_finished)
        self.worker.error.connect(self._on_stream_error)
        self.worker.start()

    def _on_token_stream(self, token: str):
        self.generated_text += token
        cursor = self.preview_box.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(token)
        self.preview_box.setTextCursor(cursor)

    def _on_stream_finished(self, full_text: str):
        self.btn_accept.setEnabled(True)
        self.btn_submit.setEnabled(True)

    def _on_stream_error(self, err: str):
        self.preview_box.append(f"\n[Error: {err}]")
        self.btn_submit.setEnabled(True)

    def _retry_generation(self):
        prompt = self.txt_prompt.text().strip()
        if prompt:
            self._execute_ai(prompt)

    def _accept_generation(self):
        text_to_insert = self.generated_text.strip()
        if text_to_insert:
            self.accepted.emit(text_to_insert)
        self.close_bar()
