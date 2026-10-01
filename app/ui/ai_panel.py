import html
import re
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QPlainTextEdit, QTextEdit, QCheckBox, QFrame, QMessageBox,
    QApplication
)
from PyQt6.QtCore import pyqtSignal, Qt, QTimer, QSize
from PyQt6.QtGui import QTextCursor
from app.ai.gguf_engine import engine, LLAMA_CPP_AVAILABLE
from app.ai.worker import AIInferenceWorker
from app.config import config
from app.ui.icons import get_fa_icon
from app.ui.style import get_tokens
from app.core.rich_text_security import sanitize_rich_html


def format_ai_response_to_html(raw: str, theme: str = "dark") -> str:
    """Formats AI response markdown into rich HTML with syntax code boxes, suggestions, and bold styling."""
    tokens = get_tokens(theme)
    code_bg = tokens.bg_surface_elevated
    code_border = tokens.border_medium
    code_text = tokens.text_primary
    lang_color = tokens.action_primary_bg
    inline_bg = tokens.bg_surface_hover
    inline_text = tokens.info
    heading_color = tokens.action_primary_bg

    def replace_code_block(match):
        lang = match.group(1) or ""
        code = match.group(2)
        escaped_code = code.strip()
        lang_title = f"<div style='font-size: 10px; color: {lang_color}; font-weight: bold; margin-bottom: 4px;'>{lang.upper() if lang else 'CODE'}</div>"
        return (
            f"<div style='background-color: {code_bg}; border: 1px solid {code_border}; border-radius: 6px; padding: 8px 12px; margin: 8px 0;'>"
            f"{lang_title}"
            f"<pre style='margin: 0; color: {code_text}; font-family: Consolas, Courier New, monospace; font-size: 12px; white-space: pre-wrap;'>{escaped_code}</pre>"
            f"</div>"
        )

    # Escape model output before adding our own formatting so generated HTML is displayed as text.
    text = html.escape(raw)

    # Convert code blocks ```lang ... ```
    text = re.sub(r'```(\w+)?\n?(.*?)```', replace_code_block, text, flags=re.DOTALL)

    # Inline code `code`
    text = re.sub(r'`([^`\n]+)`', f"<code style='background-color: {inline_bg}; color: {inline_text}; padding: 2px 5px; border-radius: 4px; font-family: Consolas, monospace; font-size: 11px;'>\\1</code>", text)

    # Bold **text** or __text__
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'__(.*?)__', r'<b>\1</b>', text)

    # Italic *text*
    text = re.sub(r'(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)', r'<i>\1</i>', text)

    # Headings
    text = re.sub(r'^### (.*?)$', f"<h4 style='color: {heading_color}; margin: 6px 0 2px 0;'>\\1</h4>", text, flags=re.MULTILINE)
    text = re.sub(r'^## (.*?)$', f"<h3 style='color: {heading_color}; margin: 8px 0 3px 0;'>\\1</h3>", text, flags=re.MULTILINE)

    # Bullet lists
    text = re.sub(r'^\* (.*?)$', r"• \1", text, flags=re.MULTILINE)
    text = re.sub(r'^- (.*?)$', r"• \1", text, flags=re.MULTILINE)

    # Line breaks
    text = text.replace('\n', '<br/>')
    return text


class AIPanel(QFrame):
    """Offline GGUF AI assistant panel providing document context reasoning, editing, code, and chat."""

    insert_to_note_requested = pyqtSignal(str)
    replace_selection_requested = pyqtSignal(str)
    open_model_settings_requested = pyqtSignal()
    collapse_requested = pyqtSignal()

    def __init__(self, get_current_note_fn, parent=None):
        super().__init__(parent)
        self.setObjectName("aiPanelFrame")
        self.setMinimumWidth(280)
        self.setMaximumWidth(420)
        self.get_current_note_fn = get_current_note_fn
        self.worker = None
        self.last_ai_response = ""
        self.response_start_pos = 0
        self._current_theme = config.get("theme", "dark")
        self._init_ui()
        self.update_model_status()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(10)

        # Header with Model Status, Settings, and Close Button
        header = QHBoxLayout()
        header.setSpacing(6)

        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(16, 16)
        self.lbl_logo.setStyleSheet("background: transparent;")
        header.addWidget(self.lbl_logo)

        self.lbl_title = QLabel("AI Assistant")
        self.lbl_title.setStyleSheet("font-size: 15px; font-weight: 700; background: transparent;")
        header.addWidget(self.lbl_title)

        header.addStretch()

        self.btn_settings = QPushButton(" Model")
        self.btn_settings.setFixedHeight(26)
        self.btn_settings.setToolTip("Configure local GGUF model")
        self.btn_settings.clicked.connect(self.open_model_settings_requested.emit)
        header.addWidget(self.btn_settings)

        self.btn_close = QPushButton()
        self.btn_close.setFixedSize(26, 26)
        self.btn_close.setToolTip("Collapse AI Panel (Ctrl+Shift+A)")
        self.btn_close.clicked.connect(self.collapse_requested.emit)
        header.addWidget(self.btn_close)

        layout.addLayout(header)

        # Model Status Pill
        self.lbl_model_badge = QLabel("● No Model Loaded")
        self.lbl_model_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_model_badge.setFixedHeight(22)
        layout.addWidget(self.lbl_model_badge)

        # Quick Action / Preset Buttons
        self.lbl_actions = QLabel("AI EDIT & WRITING TOOLS")
        layout.addWidget(self.lbl_actions)

        action_grid = QVBoxLayout()
        action_grid.setSpacing(4)

        self.btn_suggest_edits = QPushButton(" Suggest Edits & Improvements")
        self.btn_suggest_edits.setObjectName("aiActionButton")
        self.btn_suggest_edits.clicked.connect(lambda: self._execute_preset("suggest_edits"))
        action_grid.addWidget(self.btn_suggest_edits)

        self.btn_code = QPushButton(" Code Generator & Explainer")
        self.btn_code.setObjectName("aiActionButton")
        self.btn_code.clicked.connect(lambda: self._execute_preset("code"))
        action_grid.addWidget(self.btn_code)

        self.btn_polish = QPushButton(" Polish & Fix Grammar")
        self.btn_polish.setObjectName("aiActionButton")
        self.btn_polish.clicked.connect(lambda: self._execute_preset("polish"))
        action_grid.addWidget(self.btn_polish)

        self.btn_summarize = QPushButton(" Summarize Note")
        self.btn_summarize.setObjectName("aiActionButton")
        self.btn_summarize.clicked.connect(lambda: self._execute_preset("summarize"))
        action_grid.addWidget(self.btn_summarize)

        self.btn_actions = QPushButton(" Extract Action Items")
        self.btn_actions.setObjectName("aiActionButton")
        self.btn_actions.clicked.connect(lambda: self._execute_preset("actions"))
        action_grid.addWidget(self.btn_actions)

        layout.addLayout(action_grid)

        # Conversation Display Area
        self.lbl_chat = QLabel("CONVERSATION")
        layout.addWidget(self.lbl_chat)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)

        # Response Action Buttons (Insert, Replace, Copy)
        btn_action_row = QHBoxLayout()
        btn_action_row.setSpacing(4)

        self.btn_insert = QPushButton(" Insert")
        self.btn_insert.setToolTip("Insert AI response at the bottom of the document")
        self.btn_insert.setEnabled(False)
        self.btn_insert.clicked.connect(self._insert_response_into_note)
        btn_action_row.addWidget(self.btn_insert)

        self.btn_replace = QPushButton(" Replace")
        self.btn_replace.setToolTip("Replace the currently selected text in the document with this AI suggestion")
        self.btn_replace.setEnabled(False)
        self.btn_replace.clicked.connect(self._replace_selection_in_note)
        btn_action_row.addWidget(self.btn_replace)

        self.btn_copy = QPushButton(" Copy")
        self.btn_copy.setToolTip("Copy response to clipboard")
        self.btn_copy.setEnabled(False)
        self.btn_copy.clicked.connect(self._copy_response)
        btn_action_row.addWidget(self.btn_copy)

        layout.addLayout(btn_action_row)

        # Context Checkbox
        self.chk_include_context = QCheckBox("Include active note as context")
        self.chk_include_context.setChecked(True)
        layout.addWidget(self.chk_include_context)

        # User Input Box
        self.txt_input = QPlainTextEdit()
        self.txt_input.setFixedHeight(70)
        self.txt_input.setPlaceholderText("Ask the local AI anything about this note...")
        layout.addWidget(self.txt_input)

        # Send / Stop Controls
        btn_box = QHBoxLayout()
        self.btn_stop = QPushButton(" Stop")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_generation)
        btn_box.addWidget(self.btn_stop)

        self.btn_send = QPushButton(" Send Prompt")
        self.btn_send.setObjectName("primaryButton")
        self.btn_send.clicked.connect(self._send_user_prompt)
        btn_box.addWidget(self.btn_send)
        layout.addLayout(btn_box)

        self.apply_theme_icons()

    def apply_theme_icons(self, theme: str = None):
        """Applies theme-aware Font Awesome icons and tokens to all buttons and labels in the AI panel."""
        if theme is None:
            theme = config.get("theme", "dark")
        self._current_theme = theme
        tokens = get_tokens(theme)

        self.lbl_logo.setPixmap(get_fa_icon("robot", theme, 16).pixmap(16, 16))
        self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {tokens.accent}; background: transparent;")
        self.lbl_actions.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {tokens.text_muted}; margin-top: 4px; letter-spacing: 0.5px; background: transparent;")
        self.lbl_chat.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {tokens.text_muted}; margin-top: 4px; letter-spacing: 0.5px; background: transparent;")
        self.chk_include_context.setStyleSheet(f"font-size: 11px; color: {tokens.text_secondary};")

        self.chat_display.setStyleSheet(f"""
            QTextEdit {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_medium};
                border-radius: 6px;
                padding: 8px;
                font-size: 12px;
                color: {tokens.text_primary};
            }}
        """)
        self.txt_input.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {tokens.bg_input};
                border: 1px solid {tokens.border_input};
                border-radius: 6px;
                padding: 6px 8px;
                font-size: 12px;
                color: {tokens.text_primary};
            }}
            QPlainTextEdit:focus {{
                border: 1.5px solid {tokens.border_focus};
            }}
        """)

        self.btn_settings.setIcon(get_fa_icon("gear", theme, 16))
        self.btn_settings.setIconSize(QSize(16, 16))
        self.btn_close.setIcon(get_fa_icon("xmark", theme, 12))
        self.btn_close.setIconSize(QSize(12, 12))

        self.btn_suggest_edits.setIcon(get_fa_icon("sparkles", theme, 16))
        self.btn_suggest_edits.setIconSize(QSize(16, 16))
        self.btn_code.setIcon(get_fa_icon("code", theme, 16))
        self.btn_code.setIconSize(QSize(16, 16))
        self.btn_polish.setIcon(get_fa_icon("pen", theme, 16))
        self.btn_polish.setIconSize(QSize(16, 16))
        self.btn_summarize.setIcon(get_fa_icon("align_left", theme, 16))
        self.btn_summarize.setIconSize(QSize(16, 16))
        self.btn_actions.setIcon(get_fa_icon("list_check", theme, 16))
        self.btn_actions.setIconSize(QSize(16, 16))

        self.btn_insert.setFixedHeight(28)
        self.btn_insert.setIcon(get_fa_icon("arrow_down", theme, 16))
        self.btn_insert.setIconSize(QSize(16, 16))

        self.btn_replace.setFixedHeight(28)
        self.btn_replace.setIcon(get_fa_icon("pen", theme, 16))
        self.btn_replace.setIconSize(QSize(16, 16))

        self.btn_copy.setFixedHeight(28)
        self.btn_copy.setIcon(get_fa_icon("copy", theme, 16))
        self.btn_copy.setIconSize(QSize(16, 16))

        self.btn_stop.setFixedHeight(30)
        self.btn_stop.setIcon(get_fa_icon("square", theme, 16))
        self.btn_stop.setIconSize(QSize(16, 16))

        self.btn_send.setFixedHeight(30)
        self.btn_send.setIcon(get_fa_icon("paper_plane", theme, 13, custom_color=tokens.action_primary_text))
        self.btn_send.setIconSize(QSize(16, 16))

        self.update_model_status()

    def apply_theme(self, theme: str):
        self.apply_theme_icons(theme)

    def update_model_status(self):
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        tokens = get_tokens(theme)
        if not LLAMA_CPP_AVAILABLE:
            self.lbl_model_badge.setText("● llama-cpp-python not installed")
            self.lbl_model_badge.setStyleSheet(f"background-color: {tokens.danger_subtle}; color: {tokens.danger}; border: 1px solid {tokens.danger_border}; border-radius: 11px; padding: 2px 10px; font-size: 11px; font-weight: 500;")
        elif engine.is_loaded():
            name = engine.get_model_name()
            self.lbl_model_badge.setText(f"● Active: {name}")
            self.lbl_model_badge.setStyleSheet(f"background-color: {tokens.success_subtle}; color: {tokens.success}; border: 1px solid {tokens.success_border}; border-radius: 11px; padding: 2px 10px; font-size: 11px; font-weight: 500;")
        else:
            self.lbl_model_badge.setText("● No GGUF Model Loaded")
            self.lbl_model_badge.setStyleSheet(f"background-color: {tokens.warning_subtle}; color: {tokens.warning}; border: 1px solid {tokens.warning_border}; border-radius: 11px; padding: 2px 10px; font-size: 11px; font-weight: 500;")

    def execute_task_from_menu(self, task_type: str):
        """Called from Main Window menu actions."""
        self._execute_preset(task_type)

    def _execute_preset(self, preset_type: str):
        note_data = self.get_current_note_fn()
        content = note_data.get("plain_text", "").strip() if note_data else ""
        selected = note_data.get("selected_text", "").strip() if note_data else ""

        if not content and not selected:
            QMessageBox.information(self, "Empty Note", "The current note is empty. Please add content or select text first.")
            return

        presets = {
            "suggest_edits": (
                "Review this document carefully and suggest specific edits, improvements, and revisions. "
                "Explain what can be enhanced and why, followed by the improved text or code examples."
            ),
            "code": (
                "Analyze this document and help write, debug, or explain code for it. "
                "First provide clear suggestions and explanations, then provide complete, well-commented code blocks."
            ),
            "summarize": "Please provide a concise, high-level summary of the above note with key takeaways.",
            "continue": "Continue writing from where the document leaves off, maintaining style and tone.",
            "polish": "Rewrite and polish the document text to improve clarity, grammar, and professionalism while retaining the original meaning.",
            "actions": "Extract all actionable tasks, to-dos, and decisions from the above note into a clean bulleted checklist."
        }
        prompt = presets.get(preset_type, "")
        target_content = selected if selected else content
        self._run_inference(user_prompt=prompt, note_content=target_content)

    def _send_user_prompt(self):
        prompt = self.txt_input.toPlainText().strip()
        if not prompt:
            return

        note_content = ""
        if self.chk_include_context.isChecked():
            note_data = self.get_current_note_fn()
            if note_data:
                selected = note_data.get("selected_text", "").strip()
                full_text = note_data.get("plain_text", "").strip()
                note_content = selected if selected else full_text

        self.txt_input.clear()
        self._run_inference(user_prompt=prompt, note_content=note_content)

    def _run_inference(self, user_prompt: str, note_content: str = ""):
        if not engine.is_loaded():
            QMessageBox.warning(
                self, "Model Required",
                "No GGUF model is loaded.\nClick '⚙️ Model' at the top to select and load a .gguf file from your disk."
            )
            return

        messages = [
            {"role": "system", "content": "You are Skynotes AI, a helpful, precise offline document assistant and code expert."}
        ]

        if note_content:
            context_snippet = note_content[:4000]  # truncate to prevent context blowout
            messages.append({
                "role": "user",
                "content": f"Here is the content of the current note document:\n```\n{context_snippet}\n```\n\nRequest: {user_prompt}"
            })
        else:
            messages.append({"role": "user", "content": user_prompt})

        tokens = get_tokens(self._current_theme)

        # Append to UI
        self.chat_display.append(
            f"<b style='color: {tokens.action_primary_bg};'>You:</b> "
            f"{html.escape(user_prompt)}<br/>"
        )
        self.chat_display.append(f"<b style='color: {tokens.success};'>AI:</b> ")
        self.response_start_pos = self.chat_display.textCursor().position()

        self.btn_send.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_insert.setEnabled(False)
        self.btn_replace.setEnabled(False)
        self.btn_copy.setEnabled(False)
        self.last_ai_response = ""

        # Launch Worker
        temp = config.get("temperature", 0.7)
        self.worker = AIInferenceWorker(messages=messages, max_tokens=1024, temperature=temp)
        self.worker.token_received.connect(self._on_token_received)
        self.worker.finished.connect(self._on_inference_finished)
        self.worker.error.connect(self._on_inference_error)
        self.worker.start()

    def _on_token_received(self, token: str):
        cursor = self.chat_display.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText(token)
        self.chat_display.setTextCursor(cursor)
        self.last_ai_response += token

    def _on_inference_finished(self, full_text: str):
        tokens = get_tokens(self._current_theme)
        # Format response with rich HTML code boxes and markdown styles
        if self.last_ai_response.strip():
            formatted_html = format_ai_response_to_html(self.last_ai_response, self._current_theme)
            cursor = self.chat_display.textCursor()
            cursor.setPosition(self.response_start_pos, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
            cursor.insertHtml(sanitize_rich_html(
                formatted_html + f"<br/><hr style='border: 1px solid {tokens.border_medium};'/><br/>"
            ))
            self.chat_display.setTextCursor(cursor)
        else:
            self.chat_display.append(f"<br/><hr style='border: 1px solid {tokens.border_medium};'/><br/>")

        self.btn_send.setEnabled(True)
        self.btn_stop.setEnabled(False)
        has_resp = bool(self.last_ai_response.strip())
        self.btn_insert.setEnabled(has_resp)
        self.btn_replace.setEnabled(has_resp)
        self.btn_copy.setEnabled(has_resp)

    def _on_inference_error(self, err: str):
        tokens = get_tokens(self._current_theme)
        self.chat_display.append(
            f"<br/><span style='color: {tokens.danger}; font-weight: 500;'>"
            f"Error: {html.escape(err)}</span><br/>"
        )
        self.btn_send.setEnabled(True)
        self.btn_stop.setEnabled(False)

    def _stop_generation(self):
        if self.worker:
            self.worker.stop()
        self.btn_stop.setEnabled(False)
        self.btn_send.setEnabled(True)

    def _insert_response_into_note(self):
        if self.last_ai_response.strip():
            self.insert_to_note_requested.emit(self.last_ai_response.strip())

    def _replace_selection_in_note(self):
        if self.last_ai_response.strip():
            self.replace_selection_requested.emit(self.last_ai_response.strip())

    def _copy_response(self):
        if self.last_ai_response.strip():
            QApplication.clipboard().setText(self.last_ai_response.strip())
            self.btn_copy.setText("✓ Copied")
            QTimer.singleShot(1500, lambda: self.btn_copy.setText("📋 Copy"))
