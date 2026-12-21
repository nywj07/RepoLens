"""C05.3-C05.6 checks on published bundles and generated M3 artifacts."""

import csv
import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUNDLES = {
    "requests": ROOT / "docs" / "checkpoints" / "requests-v2",
    "flask": ROOT / "docs" / "checkpoints" / "A07" / "flask",
    "click": ROOT / "docs" / "checkpoints" / "A07" / "click",
}
FIGURES = ("rq4_sync_rate", "rq4_lag3_rate", "rq4_cc_gt_8_rate",
           "rq4_cc_gt_10_rate", "rq4_cc_gt_12_rate")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class AuditOutputTests(unittest.TestCase):
    def test_thirty_rows_cover_three_repositories(self):
        rows = read_csv(ROOT / "experiments" / "cochange" / "audit-m3.csv")
        self.assertEqual(len(rows), 30)
        counts = Counter(row["repo_id"] for row in rows)
        self.assertEqual(counts, {"requests": 10, "flask": 10, "click": 10})
        self.assertTrue(all(row["verified"] == "match" for row in rows))
        self.assertTrue(all(row["independent_S"] == "1" for row in rows))

    def test_m2_requests_archive_is_preserved(self):
        rows = read_csv(ROOT / "experiments" / "cochange" / "audit.csv")
        self.assertEqual(len(rows), 10)
        self.assertEqual(Counter(row["repo_id"] for row in rows), {"requests": 10})
        self.assertTrue(all(row["verified"] == "match" for row in rows))

    def test_bundle_contributions_conserve_counts(self):
        expected = {
            "requests": ("135", "13/46", "2/33"),
            "flask": ("204", "32/81", "1/48"),
            "click": ("214", "54/72", "1/18"),
        }
        for repo, base in BUNDLES.items():
            with self.subTest(repo=repo):
                rows = read_csv(base / "cochange.csv")
                freeze = json.loads((base / "freeze.json").read_text(encoding="utf-8"))
                self.assertEqual(len(rows), freeze["change_count"])
                self.assertEqual(len(rows), int(expected[repo][0]))
                categories = Counter((row["S"], row["T"]) for row in rows)
                self.assertEqual(sum(categories.values()), len(rows))
                source_only = sum(row["S"] == "1" and row["T"] == "0" for row in rows)
                judged = sum(
                    row["lag3_status"] in {"hit", "miss", "censored", "unmapped"}
                    for row in rows
                )
                self.assertEqual(source_only, judged)
                hits = sum(row["lag3_status"] == "hit" for row in rows)
                sources = sum(
                    row["lag3_mapping_source"] in {"explicit", "heuristic"}
                    for row in rows
                )
                self.assertEqual(hits, sources)
                sync_num = sum(int(row["sync_num"]) for row in rows)
                sync_den = sum(int(row["sync_den"]) for row in rows)
                lag_num = sum(int(row["lag3_num"]) for row in rows)
                lag_den = sum(int(row["lag3_den"]) for row in rows)
                self.assertEqual(f"{sync_num}/{sync_den}", expected[repo][1])
                self.assertEqual(f"{lag_num}/{lag_den}", expected[repo][2])


class ComparisonOutputTests(unittest.TestCase):
    def test_comparison_rates_and_months(self):
        rows = read_csv(ROOT / "experiments" / "cochange" / "m3_comparison.csv")
        self.assertEqual([row["repo_id"] for row in rows],
                         ["requests", "flask", "click"])
        for row in rows:
            self.assertEqual(row["valid_months"], "36")
            self.assertEqual(row["common_months"], "36")
            self.assertEqual(row["missing"], "0")
            self.assertAlmostEqual(
                float(row["sync_rate"]),
                int(row["sync_num"]) / int(row["sync_den"]),
            )
            self.assertAlmostEqual(
                float(row["lag3_rate"]),
                int(row["lag3_num"]) / int(row["lag3_den"]),
            )

    def test_sensitivity_rates(self):
        rows = read_csv(ROOT / "experiments" / "cochange" / "m3_sensitivity.csv")
        self.assertEqual(len(rows), 9)
        for row in rows:
            self.assertAlmostEqual(
                float(row["rate"]),
                int(row["cc_count"]) / int(row["functions"]),
            )

    def test_anomaly_consistency(self):
        rows = read_csv(ROOT / "experiments" / "cochange" / "m3_anomalies.csv")
        self.assertEqual(
            [(row["repo_id"], row["month"]) for row in rows],
            [("requests", "2024-03"), ("flask", "2023-02"), ("click", "2024-11")],
        )
        for row in rows:
            self.assertEqual(
                int(row["delta_sloc"]), int(row["sloc"]) - int(row["prev_sloc"])
            )
            self.assertEqual(
                int(row["delta_functions"]),
                int(row["functions"]) - int(row["prev_functions"]),
            )
            self.assertEqual(row["parse_rate"], "1.0")
            self.assertAlmostEqual(
                float(row["top_commit_share"]),
                int(row["top_commit_churn"]) / int(row["total_source_churn"]),
                places=3,
            )

    def test_figure_sources_and_files(self):
        base = ROOT / "experiments" / "cochange" / "figures"
        for name in FIGURES:
            with self.subTest(name=name):
                self.assertTrue((base / f"{name}.svg").exists())
                self.assertTrue((base / f"{name}.png").exists())
                rows = read_csv(base / f"{name}.csv")
                self.assertEqual(len(rows), 108)
                text = (base / f"{name}.svg").read_text(encoding="utf-8")
                self.assertIn("<svg", text)


if __name__ == "__main__":
    unittest.main()
