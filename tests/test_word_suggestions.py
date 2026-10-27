import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.core.word_suggestions import WordSuggestionIndex, get_word_suggestion_index, _INDEX


class WordSuggestionIndexTests(unittest.TestCase):

    def test_default_initialization(self):
        index = WordSuggestionIndex()
        self.assertTrue(len(index._words) > 0)
        self.assertTrue(len(index._frequency) > 0)
        self.assertEqual(index._words, sorted(index._words))

    def test_fallback_corpus_when_symspell_missing(self):
        with patch("app.core.word_suggestions.find_spec", return_value=None):
            index = WordSuggestionIndex()
            self.assertIn("about", index._frequency)
            self.assertEqual(index._frequency["about"], 1)
            self.assertIn("word", index._frequency)
            self.assertEqual(index._words, sorted(index._words))

    def test_load_words_from_dictionary_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dict_path = Path(tmpdir) / "frequency_dictionary_en_82_765.txt"
            dict_path.write_text(
                "\n"
                "apple 500\n"
                "APPLICATION 200\n"
                "apply invalid_freq\n"
                "apricot\n"
                "app123 100\n"
                "apple-pie 50\n",
                encoding="utf-8"
            )

            mock_spec = MagicMock()
            mock_spec.origin = str(dict_path)

            with patch("app.core.word_suggestions.find_spec", return_value=mock_spec):
                index = WordSuggestionIndex()

                self.assertEqual(index._frequency.get("apple"), 500)
                self.assertEqual(index._frequency.get("application"), 200)
                self.assertEqual(index._frequency.get("apply"), 1)
                self.assertEqual(index._frequency.get("apricot"), 1)
                self.assertNotIn("app123", index._frequency)
                self.assertNotIn("apple-pie", index._frequency)
                self.assertEqual(index._words, sorted(index._words))

    def test_load_words_oserror_falls_back(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dict_path = Path(tmpdir) / "frequency_dictionary_en_82_765.txt"
            dict_path.write_text("apple 500\n", encoding="utf-8")

            mock_spec = MagicMock()
            mock_spec.origin = str(dict_path)

            with patch("app.core.word_suggestions.find_spec", return_value=mock_spec):
                with patch.object(Path, "open", side_effect=OSError("Read error")):
                    index = WordSuggestionIndex()
                    self.assertIn("about", index._frequency)
                    self.assertNotIn("apple", index._frequency)

    def test_suggest_prefix_length(self):
        index = WordSuggestionIndex()
        self.assertEqual(index.suggest(""), [])
        self.assertEqual(index.suggest("a"), [])
        self.assertEqual(index.suggest("A"), [])

    def test_suggest_case_insensitivity(self):
        index = WordSuggestionIndex()
        suggestions_lower = index.suggest("th")
        suggestions_upper = index.suggest("TH")
        suggestions_mixed = index.suggest("Th")
        self.assertEqual(suggestions_lower, suggestions_upper)
        self.assertEqual(suggestions_lower, suggestions_mixed)

    def test_suggest_excludes_exact_prefix_match(self):
        index = WordSuggestionIndex()
        index._words = ["test", "testing", "tester"]
        index._frequency = {"test": 1000, "testing": 500, "tester": 100}

        suggestions = index.suggest("test")
        self.assertNotIn("test", suggestions)
        self.assertEqual(suggestions, ["testing", "tester"])

    def test_suggest_ranking_and_sorting(self):
        index = WordSuggestionIndex()
        # Words with equal prefix "ca":
        # "cat" (freq 100, len 3)
        # "cats" (freq 100, len 4)
        # "car" (freq 100, len 3) -> same freq & len as "cat", alphabetically "car" < "cat"
        # "castle" (freq 500, len 6) -> highest freq, should be first
        index._words = ["car", "cat", "cats", "castle"]
        index._frequency = {
            "cat": 100,
            "cats": 100,
            "car": 100,
            "castle": 500,
        }

        suggestions = index.suggest("ca", limit=10)
        self.assertEqual(suggestions, ["castle", "car", "cat", "cats"])

    def test_suggest_limit(self):
        index = WordSuggestionIndex()
        index._words = ["word1", "word2", "word3", "word4"]
        index._frequency = {"word1": 10, "word2": 20, "word3": 30, "word4": 40}

        suggestions_default = index.suggest("wo")
        self.assertEqual(len(suggestions_default), 3)

        suggestions_limit_1 = index.suggest("wo", limit=1)
        self.assertEqual(len(suggestions_limit_1), 1)
        self.assertEqual(suggestions_limit_1, ["word4"])

    def test_suggest_no_match(self):
        index = WordSuggestionIndex()
        self.assertEqual(index.suggest("zzzzzzz"), [])

    def test_suggest_when_words_list_empty(self):
        index = WordSuggestionIndex()
        index._words = []
        index._frequency = {}
        self.assertEqual(index.suggest("th"), [])

    def test_get_word_suggestion_index_singleton(self):
        with patch("app.core.word_suggestions._INDEX", None):
            instance1 = get_word_suggestion_index()
            instance2 = get_word_suggestion_index()
            self.assertIs(instance1, instance2)
            self.assertIsInstance(instance1, WordSuggestionIndex)


if __name__ == "__main__":
    unittest.main()
