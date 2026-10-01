"""Small offline prefix-completion index for the editor."""

from bisect import bisect_left
from pathlib import Path
from importlib.util import find_spec


_INDEX = None


class WordSuggestionIndex:
    """Prefix suggestions ranked by the local English frequency corpus."""

    def __init__(self):
        self._frequency = {}
        self._words = []
        self._load_words()

    def _load_words(self):
        spec = find_spec("symspellpy")
        dictionary = None
        if spec and spec.origin:
            candidate = Path(spec.origin).with_name("frequency_dictionary_en_82_765.txt")
            if candidate.is_file():
                dictionary = candidate

        if dictionary:
            try:
                with dictionary.open("r", encoding="utf-8") as source:
                    for line in source:
                        parts = line.split()
                        if not parts:
                            continue
                        word = parts[0].casefold()
                        if word.isalpha():
                            try:
                                self._frequency[word] = int(parts[1]) if len(parts) > 1 else 1
                            except ValueError:
                                self._frequency[word] = 1
            except OSError:
                self._frequency.clear()

        # Keep suggestions available in minimal installs where optional corpus
        # data was not packaged with SymSpell.
        if not self._frequency:
            for word in (
                "about", "after", "again", "also", "always", "because", "before",
                "between", "change", "clear", "come", "could", "different", "document",
                "editor", "every", "first", "follow", "from", "good", "great", "have",
                "hello", "help", "here", "important", "into", "just", "know", "like",
                "make", "more", "most", "note", "other", "people", "please", "right",
                "should", "some", "suggest", "text", "their", "there", "these", "think",
                "this", "through", "time", "today", "use", "very", "want", "what", "when",
                "where", "which", "with", "word", "work", "would", "write", "your",
            ):
                self._frequency[word] = 1

        self._words = sorted(self._frequency)

    def suggest(self, prefix: str, limit: int = 3) -> list[str]:
        prefix = prefix.casefold()
        if len(prefix) < 2 or not self._words:
            return []

        candidates = []
        index = bisect_left(self._words, prefix)
        while index < len(self._words) and self._words[index].startswith(prefix):
            word = self._words[index]
            if word != prefix:
                candidates.append(word)
            index += 1

        candidates.sort(key=lambda word: (-self._frequency.get(word, 0), len(word), word))
        return candidates[:limit]


def get_word_suggestion_index() -> WordSuggestionIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = WordSuggestionIndex()
    return _INDEX
