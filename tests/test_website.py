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


if __name__ == "__main__":
    unittest.main()
