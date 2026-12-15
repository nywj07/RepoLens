"""C04 headless figure rendering and source tables."""

import csv
import tempfile
import unittest
from pathlib import Path

from repolens.reporting.figures import render_figures

SERIES = [
    (
        "requests",
        ["2023-01", "2023-02", "2023-03"],
        [1 / 3, None, 1.0],
    ),
    (
        "flask",
        ["2023-01", "2023-02", "2023-03"],
        [0.5, 0.4, None],
    ),
]


class FigureTests(unittest.TestCase):
    def test_renders_svg_png_and_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = render_figures(
                {
                    "figures": [
                        {
                            "name": "rq3_demo",
                            "title": "RQ3 demo",
                            "ylabel": "rate",
                            "series": SERIES,
                        }
                    ]
                },
                tmp,
            )
            self.assertEqual(len(written), 1)
            base = Path(tmp)
            for suffix in (".svg", ".png", ".csv"):
                path = base / f"rq3_demo{suffix}"
                self.assertTrue(path.exists())
                self.assertGreater(path.stat().st_size, 0)
            self.assertIn("<svg", (base / "rq3_demo.svg").read_text(encoding="utf-8"))

    def test_source_table_keeps_missing_values_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            render_figures(
                {
                    "figures": [
                        {"name": "rq3_demo", "series": SERIES}
                    ]
                },
                tmp,
            )
            with (Path(tmp) / "rq3_demo.csv").open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["value"], str(1 / 3))
            self.assertEqual(rows[1]["value"], "")

    def test_no_figures(self):
        self.assertEqual(render_figures({}, tempfile.mkdtemp()), [])


if __name__ == "__main__":
    unittest.main()
