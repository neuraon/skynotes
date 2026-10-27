import html
import re
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QPlainTextEdit, QTextEdit, QTextBrowser, QFrame, QMessageBox, QGridLayout, QMenu,
    QApplication, QSizePolicy
)
from PyQt6.QtCore import pyqtSignal, Qt, QTimer, QSize
from PyQt6.QtGui import QTextCursor, QKeyEvent, QInputMethodEvent
from app.ai.gguf_engine import engine, LLAMA_CPP_AVAILABLE
from app.ai.worker import AIInferenceWorker
from app.config import config
from app.ui.icons import get_fa_icon
from app.ui.style import get_tokens
from app.core.rich_text_security import sanitize_rich_html
from app.ai.dsp import AI_ACTIONS, get_action, resolve_action_for_prompt, build_system_prompt, build_user_message
from app.ai.web_search import requires_web_search, WebSearchWorker
from app.ai.conversation import ConversationState
from urllib.parse import urlsplit


class AIComposer(QPlainTextEdit):
    """Multiline composer: Enter sends, Shift+Enter inserts a newline, IME preedit is preserved."""
    send_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._composing = False
        self._ime_commit_pending = False
        self.setMinimumHeight(42)
        self.setMaximumHeight(126)
        self.document().documentLayout().documentSizeChanged.connect(self._fit_height)
        self.textChanged.connect(self._fit_height)

    def inputMethodEvent(self, event: QInputMethodEvent):
        was_composing = self._composing
        self._composing = bool(event.preeditString())
        super().inputMethodEvent(event)
        if was_composing and not self._composing and (event.commitString() or event.replacementLength()):
            self._ime_commit_pending = True
        if not event.preeditString():
            self._composing = False

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self._ime_commit_pending:
                self._ime_commit_pending = False
                event.accept()
            elif self._composing or event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(event)
            else:
                self.send_requested.emit()
                event.accept()
            return
        super().keyPressEvent(event)

    def _fit_height(self, *_args):
        doc_height = int(self.document().size().height()) + 18
        self.setFixedHeight(max(42, min(126, doc_height)))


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
    collapse_requested = pyqtSignal()
    source_open_requested = pyqtSignal(str)

    def __init__(self, get_current_note_fn, parent=None):
        super().__init__(parent)
        self.setObjectName("aiPanelFrame")
        self.setMinimumWidth(280)
        self.setMaximumWidth(420)
        self.get_current_note_fn = get_current_note_fn
        self.worker = None
        self.web_worker = None
        self._web_sources = []
        self.conversation = ConversationState()
        self._pending_conversation_turn = False
        self._response_topic = None
        self._response_used_web = False
        self.last_ai_response = ""
        self.response_start_pos = 0
        self._current_theme = config.get("theme", "dark")
        self._selection_state = None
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

        self.lbl_title = QLabel("Skynotes AI")
        self.lbl_title.setStyleSheet("font-size: 15px; font-weight: 700; background: transparent;")
        self.lbl_byline = QLabel("Built by Neuraon Technologies")
        brand_block = QVBoxLayout()
        brand_block.setContentsMargins(0, 0, 0, 0)
        brand_block.setSpacing(0)
        brand_block.addWidget(self.lbl_title)
        brand_block.addWidget(self.lbl_byline)
        header.addLayout(brand_block)

        header.addStretch()

        self.btn_close = QPushButton()
        self.btn_close.setObjectName("aiPanelCloseButton")
        self.btn_close.setFixedSize(30, 30)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setToolTip("Collapse AI Panel (Ctrl+Shift+A)")
        self.btn_close.clicked.connect(self.collapse_requested.emit)
        header.addWidget(self.btn_close)

        layout.addLayout(header)

        # Model Status Pill
        self.lbl_model_badge = QLabel("● No Model Loaded")
        self.lbl_model_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_model_badge.setFixedHeight(30)
        layout.addWidget(self.lbl_model_badge)

        # Quick Action / Preset Buttons
        self.lbl_actions = QLabel("Writing tools")
        layout.addWidget(self.lbl_actions)

        self.action_container = QWidget()
        self.action_grid = QGridLayout(self.action_container)
        self.action_grid.setContentsMargins(0, 0, 0, 0)
        self.action_grid.setHorizontalSpacing(6)
        self.action_grid.setVerticalSpacing(5)
        self.action_buttons = {}
        for action in AI_ACTIONS:
            button = QPushButton(action.label)
            button.setObjectName("aiActionButton")
            button.setToolTip(
                f"{action.label} — {action.description}" if action.description else action.task
            )
            button.setIcon(get_fa_icon(action.icon, self._current_theme, 14))
            if action.id == "change_tone":
                tone_menu = QMenu(button)
                tone_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                for tone in ("Professional", "Formal", "Friendly", "Casual", "Confident", "Persuasive"):
                    tone_action = tone_menu.addAction(tone)
                    tone_action.triggered.connect(lambda _checked=False, value=tone: self._run_tone_action(value))
                button.setMenu(tone_menu)
            else:
                button.clicked.connect(lambda _checked=False, action_id=action.id: self._execute_preset(action_id))
            self.action_buttons[action.id] = button
            self.action_grid.addWidget(button, 0, 0)
        layout.addWidget(self.action_container)
        self.set_selection_context(False)

        # Conversation Display Area
        self.lbl_chat = QLabel("Conversation")
        layout.addWidget(self.lbl_chat)

        self.chat_display = QTextBrowser()
        self.chat_display.setReadOnly(True)
        self.chat_display.setOpenLinks(False)
        self.chat_display.anchorClicked.connect(lambda url: self.source_open_requested.emit(url.toString()))
        self.chat_display.setPlaceholderText("Your writing assistant inside Skynotes.\nChoose an action or ask a question below.")
        self.chat_display.setAccessibleName("Skynotes AI conversation")
        layout.addWidget(self.chat_display)

        # Response Action Buttons Layout:
        # [             Insert             ]
        # [     Replace     ][   Try Again   ]
        self.response_actions_widget = QWidget()
        action_layout = QVBoxLayout(self.response_actions_widget)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(6)

        self.btn_insert = QPushButton("Insert")
        self.btn_insert.setObjectName("primaryButton")
        self.btn_insert.setToolTip("Insert the response at the captured cursor position")
        self.btn_insert.setEnabled(False)
        self.btn_insert.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_insert.setFixedHeight(36)
        self.btn_insert.clicked.connect(self._insert_response_into_note)
        action_layout.addWidget(self.btn_insert)

        sub_row = QHBoxLayout()
        sub_row.setContentsMargins(0, 0, 0, 0)
        sub_row.setSpacing(6)

        self.btn_replace = QPushButton("Replace")
        self.btn_replace.setObjectName("secondaryButton")
        self.btn_replace.setToolTip("Replace exactly the selection used for this request")
        self.btn_replace.setEnabled(False)
        self.btn_replace.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_replace.setFixedHeight(28)
        self.btn_replace.clicked.connect(self._replace_selection_in_note)
        sub_row.addWidget(self.btn_replace, 1)

        self.btn_retry = QPushButton("Try Again")
        self.btn_retry.setObjectName("secondaryButton")
        self.btn_retry.setToolTip("Retry the last request")
        self.btn_retry.setEnabled(False)
        self.btn_retry.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_retry.setFixedHeight(28)
        self.btn_retry.clicked.connect(self._retry_last_request)
        sub_row.addWidget(self.btn_retry, 1)

        action_layout.addLayout(sub_row)
        layout.addWidget(self.response_actions_widget)

        # Retained for backwards compatibility with external references
        self.btn_copy = QPushButton("Copy")
        self.btn_copy.setEnabled(False)
        self.btn_copy.clicked.connect(self._copy_response)
        self.btn_copy.hide()

        # User Input Box
        self.txt_input = AIComposer()
        self.txt_input.setAccessibleName("Message to Skynotes AI")
        self.txt_input.setPlaceholderText("Ask Skynotes AI about your document…")
        self.txt_input.send_requested.connect(self._send_user_prompt)
        self.txt_input.textChanged.connect(self._update_send_enabled)
        layout.addWidget(self.txt_input)

        # Send / Stop Controls
        btn_box = QHBoxLayout()
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_generation)
        btn_box.addWidget(self.btn_stop)

        self.btn_send = QPushButton("Send")
        self.btn_send.setObjectName("primaryButton")
        self.btn_send.clicked.connect(self._send_user_prompt)
        btn_box.addWidget(self.btn_send)
        layout.addLayout(btn_box)

        self.apply_theme_icons()
        self._update_send_enabled()

    def apply_theme_icons(self, theme: str = None):
        """Applies theme-aware Font Awesome icons and tokens to all buttons and labels in the AI panel."""
        if theme is None:
            theme = config.get("theme", "dark")
        self._current_theme = theme
        tokens = get_tokens(theme)

        self.lbl_logo.setPixmap(get_fa_icon("robot", theme, 16).pixmap(16, 16))
        self.lbl_title.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {tokens.accent}; background: transparent;")
        self.lbl_actions.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_secondary}; margin-top: 4px; background: transparent;")
        self.lbl_chat.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {tokens.text_secondary}; margin-top: 4px; background: transparent;")
        self.lbl_byline.setStyleSheet(f"font-size: 10px; color: {tokens.text_muted}; background: transparent;")

        self.chat_display.setStyleSheet(f"""
            QTextBrowser {{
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
                border: 1px solid {tokens.border_focus};
            }}
        """)

        self.btn_close.setIcon(get_fa_icon("xmark", theme, 12))
        self.btn_close.setIconSize(QSize(12, 12))
        self.btn_close.setStyleSheet(f"""
            QPushButton#aiPanelCloseButton {{
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                color: {tokens.text_muted};
            }}
            QPushButton#aiPanelCloseButton:hover {{
                background-color: {tokens.bg_surface_hover};
                border-color: {tokens.border_medium};
                color: {tokens.text_primary};
            }}
            QPushButton#aiPanelCloseButton:focus {{
                border-color: {tokens.border_focus};
                outline: none;
            }}
        """)

        for action in AI_ACTIONS:
            button = self.action_buttons[action.id]
            button.setIcon(get_fa_icon(action.icon, theme, 14))
            button.setIconSize(QSize(14, 14))
            self._apply_action_button_alignment(button)

        self.btn_insert.setFixedHeight(36)
        self.btn_insert.setIcon(get_fa_icon("arrow_down", theme, 14, custom_color=tokens.action_primary_text))
        self.btn_insert.setIconSize(QSize(14, 14))

        self.btn_replace.setFixedHeight(28)
        self.btn_replace.setIcon(get_fa_icon("pen", theme, 12))
        self.btn_replace.setIconSize(QSize(12, 12))

        self.btn_retry.setFixedHeight(28)
        self.btn_retry.setIcon(get_fa_icon("redo", theme, 12))
        self.btn_retry.setIconSize(QSize(12, 12))

        self.btn_copy.setFixedHeight(28)
        self.btn_copy.setIcon(get_fa_icon("copy", theme, 12))
        self.btn_copy.setIconSize(QSize(12, 12))

        self.btn_stop.setFixedHeight(32)
        self.btn_stop.setIcon(get_fa_icon("square", theme, 16))
        self.btn_stop.setIconSize(QSize(16, 16))

        self.btn_send.setFixedHeight(36)
        self.btn_send.setIcon(get_fa_icon("paper_plane", theme, 13, custom_color=tokens.action_primary_text))
        self.btn_send.setIconSize(QSize(16, 16))

        self.update_model_status()

    def apply_theme(self, theme: str):
        self.apply_theme_icons(theme)

    def update_model_status(self):
        theme = getattr(self, "_current_theme", config.get("theme", "dark"))
        tokens = get_tokens(theme)
        if not LLAMA_CPP_AVAILABLE:
            self.lbl_model_badge.setText("● llama-cpp-python is not installed")
            self.lbl_model_badge.setStyleSheet(f"background-color: {tokens.danger_subtle}; color: {tokens.danger}; border: 1px solid {tokens.danger_border}; border-radius: 14px; padding: 3px 10px; font-size: 12px; font-weight: 500;")
        elif engine.is_loading:
            self.set_model_status_message("Restoring local model…", "info")
        elif engine.is_loaded():
            name = engine.get_model_name()
            self.lbl_model_badge.setText("Local model ready")
            self.lbl_model_badge.setToolTip(f"Active local model: {name}")
            self.lbl_model_badge.setStyleSheet(f"background-color: {tokens.success_subtle}; color: {tokens.success}; border: 1px solid {tokens.success_border}; border-radius: 14px; padding: 3px 10px; font-size: 12px; font-weight: 500;")
        else:
            self.lbl_model_badge.setText("● No local model loaded")
            self.lbl_model_badge.setStyleSheet(f"background-color: {tokens.warning_subtle}; color: {tokens.warning}; border: 1px solid {tokens.warning_border}; border-radius: 14px; padding: 3px 10px; font-size: 12px; font-weight: 500;")

    def set_model_status_message(self, message: str, state: str = "warning", detail: str = ""):
        tokens = get_tokens(getattr(self, "_current_theme", config.get("theme", "dark")))
        palettes = {
            "success": (tokens.success_subtle, tokens.success, tokens.success_border),
            "info": (tokens.accent_subtle, tokens.accent, tokens.accent_border),
            "danger": (tokens.danger_subtle, tokens.danger, tokens.danger_border),
            "warning": (tokens.warning_subtle, tokens.warning, tokens.warning_border),
        }
        background, foreground, border = palettes.get(state, palettes["warning"])
        self.lbl_model_badge.setText(message)
        self.lbl_model_badge.setToolTip(detail)
        self.lbl_model_badge.setStyleSheet(
            f"background-color: {background}; color: {foreground}; border: 1px solid {border}; "
            "border-radius: 14px; padding: 3px 10px; font-size: 12px; font-weight: 500;"
        )

    def execute_task_from_menu(self, task_type: str):
        """Called from Main Window menu actions."""
        self._execute_preset(task_type)

    def set_selection_context(self, has_selection: bool):
        """Show only actions relevant to the current editor selection state."""
        has_selection = bool(has_selection)
        if self._selection_state == has_selection:
            return
        self._selection_state = has_selection
        selected_ids = {"polish_text", "humanize", "fix_grammar", "rewrite", "shorten", "expand", "change_tone", "summarize", "explain"}
        unselected_ids = {"continue", "draft", "brainstorm", "improve_paragraph", "summarize", "explain", "humanize"}
        visible = selected_ids if has_selection else unselected_ids
        while self.action_grid.count():
            self.action_grid.takeAt(0)
        visible_actions = [action for action in AI_ACTIONS if action.id in visible]
        has_single_final_button = len(visible_actions) % 2 == 1
        for action in AI_ACTIONS:
            self.action_buttons[action.id].setVisible(action.id in visible)
            self.action_buttons[action.id].setProperty(
                "singleFinalAction", bool(has_single_final_button and visible_actions[-1].id == action.id)
            )

        row = column = 0
        for index, action in enumerate(visible_actions):
            button = self.action_buttons[action.id]
            self._apply_action_button_alignment(button)
            is_final_single = has_single_final_button and index == len(visible_actions) - 1
            if is_final_single:
                self.action_grid.addWidget(button, row, 0, 1, 2)
                row += 1
                column = 0
            else:
                self.action_grid.addWidget(button, row, column)
                column += 1
                if column == 2:
                    column = 0
                    row += 1
        self.lbl_actions.setText("For selected text" if has_selection else "Get started")
        self.action_buttons["summarize"].setText("Summarize" if has_selection else "Summarize Document")

    @staticmethod
    def _apply_action_button_alignment(button):
        alignment = "center" if button.property("singleFinalAction") else "left"
        button.setStyleSheet(
            f"QPushButton {{ text-align: {alignment}; padding: 5px 10px; min-height: 32px; border-radius: 6px; }}"
        )

    def _run_tone_action(self, tone: str):
        note_data = self.get_current_note_fn() or {}
        self._run_inference(
            user_prompt=f"Change the selected text to a {tone.lower()} tone.",
            action_id="change_tone", note_data=note_data,
        )

    def _execute_preset(self, preset_type: str):
        note_data = self.get_current_note_fn()
        aliases = {"polish": "polish_text", "suggest_edits": "polish_text"}
        action_id = aliases.get(preset_type, preset_type)
        action = get_action(action_id)
        if not action:
            return
        if action.id == "humanize" and not ((note_data or {}).get("selected_text") or "").strip():
            QMessageBox.information(
                self, "Select text to humanize",
                "Select the text you want to humanize, then choose Humanize again.",
            )
            return
        self._run_inference(user_prompt=action.label, action_id=action_id, note_data=note_data)

    def _send_user_prompt(self):
        if (self.worker and self.worker.isRunning()) or (self.web_worker and self.web_worker.isRunning()):
            return
        prompt = self.txt_input.toPlainText().strip()
        if not prompt:
            self._update_send_enabled()
            return
        note_data = self.get_current_note_fn() or {}
        if (
            resolve_action_for_prompt(prompt, bool(note_data.get("selected_text"))).id == "humanize"
            and not (note_data.get("selected_text") or "").strip()
        ):
            QMessageBox.information(
                self, "Select text to humanize",
                "Select the text you want to humanize, then send your request again.",
            )
            return
        resolved = self.conversation.resolve(prompt)
        if resolved.clarification:
            tokens = get_tokens(self._current_theme)
            self.chat_display.append(f"<b style='color: {tokens.action_primary_bg};'>You:</b> {html.escape(prompt)}<br/>")
            self.chat_display.append(f"<b style='color: {tokens.success};'>AI:</b> {html.escape(resolved.clarification)}<br/><br/>")
            self.txt_input.clear()
            return

        # Greetings are fully isolated: no stale topic, no history, no document context.
        is_greeting = resolved.intent == "greeting"
        history = [] if is_greeting else self.conversation.relevant_history(resolved.topic)
        self.conversation.begin_turn(resolved)
        self._pending_conversation_turn = True
        self._response_topic = resolved.topic
        use_web = (not is_greeting) and (
            requires_web_search(resolved.query) or (
                resolved.is_followup and self.conversation.last_answer_used_web
            )
        )
        if use_web:
            self._start_web_request(
                prompt, search_query=resolved.query,
                conversation_history=history, conversation_turn=True,
            )
        else:
            self._run_inference(
                user_prompt=resolved.query,
                action_id="greeting" if is_greeting else None,
                note_data={} if is_greeting else note_data,
                display_prompt=prompt,
                conversation_history=history,
                conversation_turn=True,
            )
        if (self.worker and self.worker.isRunning()) or (self.web_worker and self.web_worker.isRunning()):
            self.txt_input.clear()

    def _update_send_enabled(self):
        if hasattr(self, "btn_send"):
            busy = bool((self.worker and self.worker.isRunning()) or (self.web_worker and self.web_worker.isRunning()))
            self.btn_send.setEnabled(bool(self.txt_input.toPlainText().strip()) and not busy)

    @staticmethod
    def _make_context(note_data):
        text = (note_data.get("plain_text") or "")
        selected = (note_data.get("selected_text") or "").strip()
        cursor = note_data.get("editor_cursor")
        pos = min(cursor.position(), len(text)) if cursor else len(text)
        start = text.rfind("\n", 0, pos) + 1
        end = text.find("\n", pos)
        if end < 0:
            end = len(text)
        paragraph = text[start:end].strip()
        before = text[max(0, pos - 700):pos].strip()
        after = text[pos:min(len(text), pos + 700)].strip()
        excerpt = text[max(0, pos - 900):min(len(text), pos + 900)].strip()
        return selected, before, paragraph, after, excerpt

    def _start_web_request(self, user_prompt: str, *, search_query: str | None = None, conversation_history=None, conversation_turn=False):
        if (self.worker and self.worker.isRunning()) or (self.web_worker and self.web_worker.isRunning()):
            return
        if conversation_turn:
            self._pending_conversation_turn = True
            self._response_topic = self.conversation.active_topic
        search_query = search_query or user_prompt
        self._last_request = (search_query, "web_answer", {}, user_prompt, conversation_history or [], conversation_turn)
        tokens = get_tokens(self._current_theme)
        self.chat_display.append(f"<b style='color: {tokens.action_primary_bg};'>You:</b> {html.escape(user_prompt)}<br/>")
        self.btn_send.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_insert.setEnabled(False)
        self.btn_replace.setEnabled(False)
        self.btn_copy.setEnabled(False)
        self.last_ai_response = ""
        self.btn_retry.hide()
        self.web_worker = WebSearchWorker(search_query, self)
        self.web_worker.status.connect(self._on_web_status)
        self.web_worker.succeeded.connect(
            lambda sources, query=search_query, display=user_prompt, history=conversation_history or [], is_turn=conversation_turn:
                self._on_web_search_succeeded(query, display, sources, history, is_turn)
        )
        self.web_worker.failed.connect(self._on_web_search_failed)
        self.web_worker.cancelled.connect(self._on_web_search_cancelled)
        self.web_worker.start()

    def _on_web_status(self, message: str):
        tokens = get_tokens(self._current_theme)
        self.chat_display.append(f"<span style='color: {tokens.info};'>{html.escape(message)}</span><br/>")

    def _on_web_search_succeeded(self, query: str, display_prompt: str, sources: list, conversation_history=None, conversation_turn=False):
        self._web_sources = sources
        self._on_web_status("Generating answer...")
        self._run_inference(
            query, action_id="web_answer", note_data={}, web_sources=sources,
            request_already_shown=True, display_prompt=display_prompt,
            conversation_history=conversation_history, conversation_turn=conversation_turn,
        )

    def _on_web_search_failed(self):
        tokens = get_tokens(self._current_theme)
        message = "I couldn't access the web right now, so I didn't generate an answer. Try again when you're online."
        self.chat_display.append(f"<span style='color: {tokens.warning};'>{html.escape(message)}</span><br/><br/>")
        self._complete_conversation_turn(message, used_web=True)
        self.btn_send.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_retry.setEnabled(bool(getattr(self, "_last_request", None)))
        self._update_send_enabled()

    def _on_web_search_cancelled(self):
        self.btn_send.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.chat_display.append("<span>Web search cancelled.</span><br/>")
        self._complete_conversation_turn("Web search cancelled.", used_web=True)
        self._update_send_enabled()

    def _run_inference(self, user_prompt: str, action_id=None, note_data=None, web_sources=None, request_already_shown=False, display_prompt=None, conversation_history=None, conversation_turn=False):
        if self.worker and self.worker.isRunning():
            return
        if conversation_turn:
            self._pending_conversation_turn = True
            self._response_topic = self.conversation.active_topic
        if not engine.is_loaded():
            if action_id == "web_answer":
                tokens = get_tokens(self._current_theme)
                failure = "Sources were found, but no local model is loaded to write an answer. Load a GGUF model and try again."
                self.chat_display.append(
                    f"<span style='color: {tokens.warning};'>{html.escape(failure)}</span>"
                    + self._source_cards_html(web_sources or [], tokens) + "<br/>"
                )
                self._complete_conversation_turn(failure, used_web=True)
                self.btn_send.setEnabled(True)
                self.btn_stop.setEnabled(False)
                self.btn_retry.show()
                self._update_send_enabled()
                return
            QMessageBox.warning(
                self, "Model Required",
                "No GGUF model is loaded.\nClick '⚙️ Model' at the top to select and load a .gguf file from your disk."
            )
            self._complete_conversation_turn("No local model is loaded.", used_web=False)
            return

        if web_sources is None:
            self._web_sources = []

        note_data = note_data or {}
        display_prompt = display_prompt if display_prompt is not None else user_prompt
        conversation_history = conversation_history or []
        action = get_action(action_id) if action_id else resolve_action_for_prompt(display_prompt, bool(note_data.get("selected_text")))
        if conversation_turn and action.id in {"polish_text", "draft"} and (
            display_prompt.strip() != user_prompt.strip()
            or re.search(r"\?|^(?:what|who|where|when|why|how|which|is|are|do|does|did|can|could)\b", display_prompt.strip(), re.I)
        ):
            action = get_action("conversation")
        # Greeting action: force empty document context (defense in depth).
        if action.id == "greeting":
            note_data = {}
            conversation_history = []
        elif action.id == "conversation" and conversation_turn and not self._conversation_refers_to_document(user_prompt, conversation_history):
            # Keep unrelated private note text out of ordinary conversational questions.
            note_data = {}
        selected, before, paragraph, after, excerpt = self._make_context(note_data)
        if action.id == "summarize" and not selected:
            n_ctx = engine.get_n_ctx() if hasattr(engine, "get_n_ctx") else config.get("n_ctx", 2048)
            char_budget = min(12000, max(2400, (n_ctx - 600) * 3))
            excerpt = (note_data.get("plain_text") or "")[:char_budget]
            before = paragraph = after = ""
        if action.id == "humanize" and not (note_data.get("selected_text") or "").strip():
            QMessageBox.information(
                self,
                "Select text to humanize",
                "Select the text you want to humanize, then choose Humanize again.",
            )
            return
        if action and action.selection_only and not selected:
            # The current paragraph becomes the explicit target when no text is selected.
            selected = paragraph
        self._target_cursor = note_data.get("editor_cursor")
        self._target_has_selection = bool(note_data.get("selected_text"))
        self._response_output = action.output
        self._response_action_id = action.id
        self._last_request = (user_prompt, action.id, note_data, display_prompt, conversation_history, conversation_turn)
        self._response_used_web = bool(web_sources)
        if web_sources:
            self._web_sources = web_sources
        system_prompt = build_system_prompt(
            action,
            has_selection=bool(selected),
            title=note_data.get("title", ""),
            conversation_topic=self._response_topic if conversation_turn else "",
            preferences={
                "writing_style": config.get("ai_writing_style", "match_document"),
                "response_length": config.get("ai_response_length", "balanced"),
            },
        )
        user_message = build_user_message(
            user_prompt, original_instruction=display_prompt, selected=selected, before=before, paragraph=paragraph,
            after=after, document_excerpt=excerpt if not selected else "", web_sources=web_sources,
            conversation_history=conversation_history,
        )
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}]

        tokens = get_tokens(self._current_theme)

        # Append to UI
        if not request_already_shown:
            self.chat_display.append(
                f"<b style='color: {tokens.action_primary_bg};'>You:</b> "
                f"{html.escape(display_prompt)}<br/>"
            )
        self.chat_display.append(f"<b style='color: {tokens.success};'>AI:</b> ")
        self.response_start_pos = self.chat_display.textCursor().position()
        self._response_buffered = False  # Always stream live; relevance check runs post-generation

        self.btn_send.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_insert.setEnabled(False)
        self.btn_replace.setEnabled(False)
        self.btn_copy.setEnabled(False)
        self.btn_retry.setEnabled(False)
        self.last_ai_response = ""

        # Launch Worker
        temp = config.get("temperature", 0.7)
        max_tokens = 512 if action.id == "web_answer" else 1024
        self.worker = AIInferenceWorker(messages=messages, max_tokens=max_tokens, temperature=temp)
        self.worker.token_received.connect(self._on_token_received)
        self.worker.finished.connect(self._on_inference_finished)
        self.worker.error.connect(self._on_inference_error)
        self.worker.start()

    @staticmethod
    def _conversation_refers_to_document(prompt: str, history=None) -> bool:
        reference = re.compile(r"\b(this|that|it|selected|highlighted|document|note|paragraph|sentence|text|here)\b", re.I)
        if reference.search(prompt or ""):
            return True
        return any(item.get("role") == "user" and reference.search(item.get("content", "")) for item in (history or []))

    def _on_token_received(self, token: str):
        if not getattr(self, "_response_buffered", False):
            cursor = self.chat_display.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            cursor.insertText(token)
            self.chat_display.setTextCursor(cursor)
        self.last_ai_response += token

    def _on_inference_finished(self, full_text: str):
        tokens = get_tokens(self._current_theme)
        rejected_as_unrelated = False
        if self._pending_conversation_turn and not self.conversation.response_is_relevant(self.last_ai_response, self._response_topic):
            self.last_ai_response = "I may have misunderstood the topic. Please clarify what you mean or try again."
            rejected_as_unrelated = True
        if self._response_action_id == "web_answer":
            source_count = len(self._web_sources)
            self.last_ai_response = re.sub(
                r"\[(\d+)\]",
                lambda match: match.group(0) if 1 <= int(match.group(1)) <= source_count else "",
                self.last_ai_response,
            )
        # Format response with rich HTML code boxes and markdown styles
        if self.last_ai_response.strip():
            formatted_html = format_ai_response_to_html(self.last_ai_response, self._current_theme)
            cursor = self.chat_display.textCursor()
            cursor.setPosition(self.response_start_pos, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
            cursor.insertHtml(sanitize_rich_html(
                formatted_html + ("" if rejected_as_unrelated else self._source_cards_html(self._web_sources, tokens)) + f"<br/><hr style='border: 1px solid {tokens.border_medium};'/><br/>"
            ))
            self.chat_display.setTextCursor(cursor)
        else:
            self.chat_display.append(f"<br/><hr style='border: 1px solid {tokens.border_medium};'/><br/>")

        self.btn_send.setEnabled(True)
        self.btn_stop.setEnabled(False)
        has_resp = bool(self.last_ai_response.strip())
        self.btn_insert.setEnabled(has_resp)
        self.btn_insert.setText("Insert")
        self.btn_replace.setEnabled(has_resp and bool(self._target_has_selection))
        self.btn_replace.setText("Replace")
        self.btn_copy.setEnabled(has_resp)
        self.btn_retry.setEnabled(bool(getattr(self, "_last_request", None)))
        self._complete_conversation_turn(self.last_ai_response, used_web=self._response_used_web)
        self._response_buffered = False
        self._update_send_enabled()
        QTimer.singleShot(60, self._update_send_enabled)

    def _on_inference_error(self, err: str):
        print(f"[AIPanel] Inference error: {err}")
        tokens = get_tokens(self._current_theme)
        if "exceed context window" in err.lower() or "context window" in err.lower():
            err_msg = (
                "The request exceeded the local model's context window. "
                "Try increasing context length (n_ctx) in Model Settings or asking a shorter question."
            )
        else:
            err_msg = "Couldn't complete the request. Please try again."
        self.chat_display.append(
            f"<br/><span style='color: {tokens.danger}; font-weight: 500;'>"
            f"{html.escape(err_msg)}</span><br/>"
        )
        self._complete_conversation_turn(f"The request failed: {err}", used_web=self._response_used_web)
        self.btn_send.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_retry.setEnabled(bool(getattr(self, "_last_request", None)))
        self._update_send_enabled()
        QTimer.singleShot(60, self._update_send_enabled)

    def _stop_generation(self):
        if self.worker:
            self.worker.stop()
        if self.web_worker and self.web_worker.isRunning():
            self.web_worker.stop()
            self.btn_stop.setEnabled(False)
            self.btn_send.setEnabled(False)
            return
        self.btn_stop.setEnabled(False)
        self.btn_send.setEnabled(True)

    def _complete_conversation_turn(self, answer: str, *, used_web: bool):
        if self._pending_conversation_turn:
            self.conversation.complete_turn(answer, used_web=used_web)
            self._pending_conversation_turn = False

    def _retry_last_request(self):
        request = getattr(self, "_last_request", None)
        if request:
            self.btn_retry.setEnabled(False)
            if request[1] == "web_answer":
                display_prompt = request[3] if len(request) > 3 else request[0]
                history = request[4] if len(request) > 4 else []
                is_turn = request[5] if len(request) > 5 else False
                self._start_web_request(display_prompt, search_query=request[0], conversation_history=history, conversation_turn=is_turn)
            else:
                self._run_inference(request[0], action_id=request[1], note_data=request[2], display_prompt=request[3] if len(request) > 3 else request[0], conversation_history=request[4] if len(request) > 4 else [], conversation_turn=request[5] if len(request) > 5 else False)

    @staticmethod
    def _source_cards_html(sources, tokens):
        if not sources:
            return ""
        cards = [f"<br/><b style='color:{tokens.text_secondary};'>Sources</b><br/>"]
        for index, source in enumerate(sources[:3], 1):
            url = source.get("url", "")
            title = html.escape(source.get("title", "Source"))
            host = html.escape(urlsplit(url).hostname or url)
            cards.append(
                f"<div style='margin:5px 0;padding:7px 9px;border:1px solid {tokens.border_medium};border-radius:7px;'>"
                f"<a href='{html.escape(url, quote=True)}' style='color:{tokens.accent};text-decoration:none;'><b>[{index}] {title}</b><br/>"
                f"<span style='color:{tokens.text_muted};font-size:10px;'>{host}</span></a></div>"
            )
        return "".join(cards)

    def _insert_response_into_note(self):
        if self.last_ai_response.strip():
            self.insert_to_note_requested.emit(self.last_ai_response.strip())

    def _replace_selection_in_note(self):
        if self.last_ai_response.strip():
            self.replace_selection_requested.emit(self.last_ai_response.strip())

    def _copy_response(self):
        if self.last_ai_response.strip():
            QApplication.clipboard().setText(self.last_ai_response.strip())
            self.btn_copy.setIcon(get_fa_icon("check", self._current_theme, 16))
            self.btn_copy.setToolTip("Copied to clipboard")
            QTimer.singleShot(1500, self._restore_copy_button)

    def _restore_copy_button(self):
        self.btn_copy.setIcon(get_fa_icon("copy", self._current_theme, 16))
        self.btn_copy.setToolTip("Copy response to clipboard")
