import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from digest import clean_date, journal_name, snap  # noqa: E402
from website import nice  # noqa: E402


def image(w, h, rects):
    px = bytearray([255]) * (w * h)
    for x0, y0, x1, y1 in rects:
        for y in range(y0, y1 + 1):
            px[y * w + x0:y * w + x1 + 1] = bytes(x1 - x0 + 1)
    return w, h, bytes(px)


class SnapTest(unittest.TestCase):
    def test_edge_cutting_a_figure_moves_out_to_the_gap(self):
        gray = image(100, 200, [(10, 20, 60, 45)])           # the figure
        self.assertEqual(snap(gray, (5, 10, 70, 35)), (10, 20, 60, 45))  # box ends mid-figure

    def test_blank_margins_are_trimmed_and_neighbours_excluded(self):
        gray = image(100, 200, [(10, 20, 60, 60), (10, 120, 60, 130)])
        self.assertEqual(snap(gray, (0, 0, 99, 100)), (10, 20, 60, 60))


class MetadataTest(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(clean_date("2026-10-06T02:44:46Z"), "2026-10-06")
        self.assertEqual(clean_date("", "March 2026"), "2026")
        self.assertEqual(clean_date(None, None), "")
        self.assertEqual(nice("2026-04"), "Apr 2026")
        self.assertEqual(nice("2026-04-11"), "11 Apr 2026")

    def test_journal_from_fields_then_link(self):
        self.assertEqual(journal_name({"publicationTitle": "Nature"}), "Nature")
        self.assertEqual(journal_name({"url": "http://biorxiv.org/lookup/doi/10.1/x"}),
                         "bioRxiv (preprint)")
        self.assertEqual(journal_name({"DOI": "10.48550/arXiv.2410.10393"}), "arXiv (preprint)")


if __name__ == "__main__":
    unittest.main()
