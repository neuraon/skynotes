import unittest
from app.ai.dsp import get_action, build_system_prompt, build_user_message
from app.ai.gguf_engine import engine
from app.ai.web_search import requires_web_search


class TestWebSearchAI(unittest.TestCase):
    def test_requires_web_search(self):
        self.assertTrue(requires_web_search("check nifty today and tell"))
        self.assertTrue(requires_web_search("what is the weather today?"))
        self.assertTrue(requires_web_search("latest news about space"))
        self.assertFalse(requires_web_search("summarize this note"))
        self.assertFalse(requires_web_search("rewrite this sentence to sound friendly"))

    def test_web_sources_bounded_in_user_message(self):
        sources = [
            {"title": "Source 1", "url": "https://example.com/1", "content": "A" * 5000},
            {"title": "Source 2", "url": "https://example.com/2", "content": "B" * 5000},
            {"title": "Source 3", "url": "https://example.com/3", "content": "C" * 5000},
        ]
        user_msg = build_user_message("What happened today?", web_sources=sources)
        # Verify that total user message length does not exceed reasonable token budget (~3000 chars)
        self.assertLess(len(user_msg), 3500)
        self.assertIn("Source 1", user_msg)
        self.assertIn("Source 2", user_msg)
        self.assertIn("Source 3", user_msg)

    def test_web_sources_snippet_fallback(self):
        sources = [
            {"title": "Source 1", "url": "https://example.com/1", "content": "", "snippet": "Useful snippet text"},
        ]
        user_msg = build_user_message("Check facts", web_sources=sources)
        self.assertIn("Useful snippet text", user_msg)

    def test_engine_get_n_ctx(self):
        ctx = engine.get_n_ctx()
        self.assertIsInstance(ctx, int)
        self.assertGreaterEqual(ctx, 512)


if __name__ == "__main__":
    unittest.main()
