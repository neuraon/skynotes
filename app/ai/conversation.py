"""Small in-memory conversation state for resolving short AI follow-ups."""
from __future__ import annotations

from dataclasses import dataclass
import re


_CORRECTIONS = {
    "pythone": "python", "pyhton": "python", "pythn": "python",
    "javascrpt": "javascript", "javscript": "javascript",
    "verison": "version", "versoin": "version", "recieve": "receive",
}
_ALIASES = {
    "python": "Python", "python 3": "Python", "node.js": "Node.js", "nodejs": "Node.js", "node": "Node.js",
    "javascript": "JavaScript", "typescript": "TypeScript", "rust": "Rust", "java": "Java",
    "c++": "C++", "c#": "C#", "pyqt": "PyQt", "pyside": "PySide",
    "windows": "Windows", "linux": "Linux", "macos": "macOS", "chatgpt": "ChatGPT",
    "openai": "OpenAI", "skynotes": "Skynotes", "weather": "weather",
    "world war 2": "World War II", "world war ii": "World War II", "ww2": "World War II",
    "ai": "AI", "artificial intelligence": "AI", "iphone": "iPhone", "android": "Android",
}
_STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "do", "does", "did",
    "what", "whats", "who", "where", "when", "why", "how", "which", "can", "could", "would",
    "should", "please", "tell", "me", "about", "to", "for", "of", "in", "on", "at", "with",
    "and", "or", "but", "this", "that", "it", "my", "your", "we", "they", "i", "you", "new",
    "latest", "current", "currently", "recent", "today", "now", "year", "version", "release",
    "one", "changed", "change", "much", "more", "less", "there", "any", "some", "from", "by",
    "actually", "forget", "instead", "way", "the", "in", "about", "thanks", "thank", "you",
    "okay", "ok", "bye", "cool", "great", "explain", "define", "describe",
    "mean", "help", "fix", "create", "make", "tell", "show", "please",
    # NOTE: "hi", "hello", "hey" are intentionally NOT in _STOP_WORDS.
    # They are handled by the greeting detector, not silently stripped.
}
_FRAGMENT = re.compile(
    r"^(?:new\s+version|(?:what\s+is\s+)?(?:the\s+)?latest\s+version|latest(?:\s+one)?|what\s+about\s+now|how\s+much|why|which\s+one|"
    r"what\s+changed|this\s+year|and\s+this(?:\s+one)?|in\s+\w[\w.+#-]*)[?.! ]*$",
    re.I,
)
_VERSION_FOLLOWUP = re.compile(
    r"^(?:new\s+version|(?:what\s+is\s+)?(?:the\s+)?latest\s+version|latest(?:\s+one)?|this\s+year)$",
    re.I,
)

# ---------------------------------------------------------------------------
# Greeting detection — runs BEFORE any topic resolution so that greetings
# never inherit a stale active_topic.
# ---------------------------------------------------------------------------

# Matches a *standalone* greeting — nothing meaningful follows.
_GREETINGS = re.compile(
    r"^(?:"
    r"hi+|hello+|hey+(?:\s+there)?|"
    r"good\s+(?:morning|afternoon|evening|day)|"
    r"howdy|greetings|sup|what'?s\s+up|yo|"
    r"how\s+are\s+you(?:\s+doing)?|"
    r"how\s+do\s+you\s+do|"
    r"nice\s+to\s+meet\s+you|"
    r"good\s+to\s+see\s+you"
    r")[!?.,\s]*$",
    re.I,
)

# Matches a greeting prefix with *more text* following it.
_GREETING_PREFIX = re.compile(
    r"^(?:hi+|hello+|hey+(?:\s+there)?|good\s+(?:morning|afternoon|evening|day)|howdy|greetings)"
    r"[!?.,]*\s*[,.]?\s+",
    re.I,
)


def normalize_input(text: str) -> str:
    text = " ".join((text or "").split())
    return re.sub(r"\b[\w']+\b", lambda m: _CORRECTIONS.get(m.group(0).lower(), m.group(0)), text)


def _known_topic(text: str) -> str | None:
    low = text.lower()
    matches = []
    for alias, canonical in _ALIASES.items():
        for match in re.finditer(rf"(?<!\w){re.escape(alias)}(?!\w)", low):
            matches.append((match.start(), len(alias), canonical))
    return max(matches)[2] if matches else None


def _extract_topic(text: str) -> str | None:
    known = _known_topic(text)
    if known:
        return known
    cleaned = re.sub(r"https?://\S+", " ", text.lower())
    words = re.findall(r"[a-z0-9]+(?:[.+#'-][a-z0-9]+)*", cleaned)
    meaningful = [word for word in words if word not in _STOP_WORDS and not word.isdigit()]
    if not meaningful:
        return None
    # Use a small subject phrase rather than letting old assistant prose redefine the topic.
    return " ".join(meaningful[-4:]).strip().title()


@dataclass
class ConversationTurn:
    topic: str
    user: str
    resolved: str
    assistant: str = ""


@dataclass(frozen=True)
class ResolvedMessage:
    original: str
    normalized: str
    query: str
    topic: str | None
    is_followup: bool = False
    clarification: str = ""
    intent: str = ""  # "greeting" | "greeting_with_request" | ""


class ConversationState:
    """Keeps only a short bounded in-memory history, filtered to the active topic."""

    def __init__(self, max_turns: int = 8):
        self.max_turns = max_turns
        self.turns: list[ConversationTurn] = []
        self.active_topic: str | None = None
        self.last_resolved_query = ""
        self.last_answer_used_web = False
        self.pending_clarification = ""

    @property
    def last_turn(self) -> ConversationTurn | None:
        return self.turns[-1] if self.turns else None

    def resolve(self, message: str) -> ResolvedMessage:
        normalized = normalize_input(message)
        stripped = normalized.strip("!?., \t")

        # ------------------------------------------------------------------
        # STEP 0 — Greeting detection.
        # Must run BEFORE topic resolution so greetings never inherit
        # active_topic from a previous turn.
        # ------------------------------------------------------------------
        if _GREETINGS.fullmatch(stripped):
            # Pure standalone greeting — no topic, no history, no document context.
            return ResolvedMessage(message, normalized, normalized, None, False, "", intent="greeting")

        prefix_match = _GREETING_PREFIX.match(normalized)
        if prefix_match and len(normalized) > prefix_match.end():
            # "hi, what is Python?" — strip the greeting prefix, resolve the rest normally.
            rest = normalized[prefix_match.end():].strip()
            inner = self._resolve_inner(rest, message)
            return ResolvedMessage(
                message, normalized, inner.query, inner.topic,
                inner.is_followup, inner.clarification, intent="greeting_with_request",
            )

        return self._resolve_inner(normalized, message)

    def _resolve_inner(self, normalized: str, original_message: str) -> ResolvedMessage:
        """Core resolution logic (greeting prefix already stripped by caller)."""
        known = _known_topic(normalized)
        if self.pending_clarification:
            bare_answer = (
                len(normalized.split()) <= 4
                and not re.search(
                    r"\b(what|who|where|when|why|how|tell|search|find|latest|current|today|new|version)\b",
                    normalized, re.I,
                )
                and "?" not in normalized
            )
            answer_topic = (known or _extract_topic(normalized)) if bare_answer else None
            if answer_topic:
                pending_text = self.pending_clarification
                pending = pending_text.lower()
                self.pending_clarification = ""
                if "version" in pending or pending.strip(" ?.\t") == "latest":
                    query = f"What is the latest version of {answer_topic}?"
                elif pending.startswith("why"):
                    query = f"Why is {answer_topic} relevant to the previous question?"
                elif pending.startswith("how much"):
                    query = f"How much does {answer_topic} cost?"
                else:
                    query = f"Tell me about {answer_topic}."
                return ResolvedMessage(original_message, normalized, query, answer_topic, False)
            self.pending_clarification = ""
        if _FRAGMENT.fullmatch(normalized) and not self.active_topic:
            prompt = "What would you like to know about " + known + "?" if known else self._clarification_for(normalized)
            if known:
                self.active_topic = known
                self.pending_clarification = ""
            else:
                self.pending_clarification = normalized
            return ResolvedMessage(original_message, normalized, normalized, known, True, prompt)
        if _FRAGMENT.fullmatch(normalized) and known and self.active_topic and known.lower() != self.active_topic.lower():
            prior = self.last_resolved_query
            if prior and re.search(r"\b(version|release)\b", prior, re.I):
                query = f"What is the latest version of {known}?"
            else:
                query = f"{normalized} (switching the previous question to {known}: {prior})"
            return ResolvedMessage(original_message, normalized, query, known, True)
        explicit_topic = _extract_topic(normalized) if not _FRAGMENT.fullmatch(normalized) else known
        followup = bool(
            self.active_topic
            and (not explicit_topic or explicit_topic.lower() == self.active_topic.lower())
            and _FRAGMENT.fullmatch(normalized)
        )

        if explicit_topic and (not self.active_topic or explicit_topic.lower() != self.active_topic.lower()):
            topic = explicit_topic
            query = self._normalize_standalone(normalized, topic)
            return ResolvedMessage(original_message, normalized, query, topic, False)

        topic = self.active_topic or explicit_topic
        if followup:
            if not topic:
                self.pending_clarification = normalized
                return ResolvedMessage(original_message, normalized, normalized, None, True, "New version of what?")
            low = normalized.lower().strip(" ?.\t")
            in_topic = (
                low.startswith("in ")
                and _known_topic(normalized)
                and _known_topic(normalized).lower() == topic.lower()
            )
            needs_version = "version" in low or (
                low in {"latest", "latest one", "this year"}
                and bool(re.search(r"\b(version|release|latest|current|new)\b", self.last_resolved_query, re.I))
            )
            if in_topic and self.last_resolved_query:
                query = self.last_resolved_query
            elif _VERSION_FOLLOWUP.fullmatch(normalized) and needs_version:
                query = f"What is the latest version of {topic}?"
            elif low in {"what about now", "this year"}:
                query = f"What is currently true about {topic}? Previous question: {self.last_resolved_query}"
            else:
                query = (
                    f"{normalized} (continuing the discussion about {topic}; "
                    f"previous question: {self.last_resolved_query})"
                )
            return ResolvedMessage(original_message, normalized, query, topic, True)

        if topic and not explicit_topic:
            # A short contextless fragment should not silently become a new topic.
            if len(normalized.split()) <= 4 and _FRAGMENT.fullmatch(normalized):
                self.pending_clarification = normalized
                return ResolvedMessage(original_message, normalized, normalized, topic, True, "New version of what?")
        topic = explicit_topic or topic
        query = self._normalize_standalone(normalized, topic)
        return ResolvedMessage(original_message, normalized, query, topic, False)

    @staticmethod
    def _normalize_standalone(text: str, topic: str | None) -> str:
        if not topic:
            return text
        low = text.lower().strip(" ?.\t")
        if re.search(r"\bwhat\s+is\s+new\s+in\s+", low) or re.search(r"\bwhat\s+is\s+.+\s+new$", low):
            return f"What is new in {topic}?"
        if re.search(r"\bwhat\s+is\s+latest\s+in\s+", low) or re.search(r"\bwhat\s+is\s+.+\s+latest$", low):
            return f"What is the latest information about {topic}?"
        if re.search(r"\b(?:latest|current|new)\s+(?:version|release)\s+(?:of|for)\s+", low):
            return f"What is the latest version of {topic}?"
        return text

    def begin_turn(self, resolved: ResolvedMessage) -> None:
        if resolved.clarification:
            return
        # Greetings must NOT update active_topic — preserve it so the user's
        # next real question still has the correct topic context.
        if resolved.intent != "greeting":
            self.active_topic = resolved.topic or self.active_topic
            self.last_resolved_query = resolved.query
        self.turns.append(
            ConversationTurn(resolved.topic or "", resolved.original[:1200], resolved.query[:1200])
        )
        self.turns = self.turns[-self.max_turns:]

    def complete_turn(self, answer: str, *, used_web: bool = False) -> None:
        if self.turns:
            self.turns[-1].assistant = (answer or "")[:2000]
        self.last_answer_used_web = bool(used_web)

    @staticmethod
    def _clarification_for(message: str) -> str:
        low = message.lower().strip(" ?.\t")
        if "version" in low or low == "latest":
            return "New version of what?"
        if low.startswith("why"):
            return "What would you like me to explain?"
        if low.startswith("how much"):
            return "How much for what?"
        return "What are you referring to?"

    @staticmethod
    def response_is_relevant(answer: str, topic: str | None) -> bool:
        if not topic:
            # No topic = greeting / context-free turn.
            # Reject answers that name a known technical topic — that signals
            # stale context leaked into the prompt.
            known = _known_topic(answer)
            if known is not None:
                return False
            # Also reject very long answers (> 60 words) for topic-free turns —
            # a legitimate greeting reply should be short.
            return len(answer.split()) <= 60
        if re.search(rf"(?<!\w){re.escape(topic.lower())}(?!\w)", answer.lower()):
            return True
        answer_topic = _known_topic(answer)
        return answer_topic is None or answer_topic.lower() == topic.lower()

    def relevant_history(self, topic: str | None = None, limit: int = 4) -> list[dict[str, str]]:
        # No-topic turns (greetings) get NO history — prevents stale context leak.
        if not topic:
            return []
        topic_lower = topic.lower()
        matching = [turn for turn in self.turns[:-1] if turn.topic.lower() == topic_lower]
        history = []
        for turn in matching[-limit:]:
            history.append({"role": "user", "content": turn.resolved[:700]})
            if turn.assistant:
                history.append({"role": "assistant", "content": turn.assistant[:900]})
        return history[-8:]
