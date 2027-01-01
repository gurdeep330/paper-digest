import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from website import build  # noqa: E402

PAPER = {
    "key": "ABCD1234", "title": "<script>alert(1)</script>", "authors": "A", "topic": "t",
    "relevance": "Yes", "reason": "r", "use": "u", "gist": "g", "points": ["p"],
    "limitations": "l", "published": "2026", "saved": "2026-01-02", "full_text": False,
    "url": "javascript:alert(1)", "figures": [],
}


class BuildTest(unittest.TestCase):
    def test_pages_are_written_and_text_is_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp)
            build([PAPER], docs)
            paper = (docs / "papers" / "ABCD1234.html").read_text()
            index = (docs / "index.html").read_text()
        self.assertNotIn("<script>alert", index + paper)
        self.assertNotIn('href="javascript:', paper)
        self.assertIn("abstract only", paper)
        self.assertEqual(index.count('type="checkbox" value='), 6)  # 3 levels, in 2 filters


DEEP = {
    **PAPER, "key": "DEEP0001", "title": "Deep", "url": "https://example.org",
    "technical": [{"aspect": "Loss <b>", "detail": "cross-entropy"}],
    "datasets": [{"name": "D", "contents": "c", "size": "s", "role": "r", "access": "a"}],
    "architecture": {"overview": "o", "steps": [{"name": "n", "detail": "d"}], "training": "t"},
    "application": {"fit": "f", "steps": ["first"], "needs": "n", "mismatch": "m"},
    "sections": [{"heading": "H", "text": "t", "figures": [1]}],
    "figures": [{"n": 1, "file": "x.png", "label": "Figure 1", "why": "w",
                 "reading": "<i>axes</i>", "takeaway": "up"}],
}


class DeepDiveTest(unittest.TestCase):
    def test_deep_dive_is_folded_and_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp)
            build([DEEP], docs)
            page = (docs / "papers" / "DEEP0001.html").read_text()
        self.assertIn('<details class="deep">', page)
        self.assertNotIn("<details class=\"deep\" open", page)
        self.assertIn("Loss &lt;b&gt;", page)
        self.assertNotIn("<i>axes</i>", page)
        for heading in ("Using it in your project", "Technical details", "How to read it."):
            self.assertIn(heading, page)


if __name__ == "__main__":
    unittest.main()
