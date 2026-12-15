"""C05 cross-project comparison and deterministic sampling."""

import unittest

from repolens.statistics.comparison import compare, sample_starts

SPEC = {
    "study_id": "demo",
    "period_start": "2023-01",
    "period_end": "2023-03",
    "min_parse_rate": 0.95,
}


def monthly(month, parse=1.0, cc=2.0, p90=4.0, high=0.1, smell=1.0):
    return {
        "month": month, "parse_rate": parse, "cc_median": cc, "cc_p90": p90,
        "cc_gt_10_rate": high, "smell_density": smell,
    }


def cochange(month, seq, status, s=1, t=0):
    return {
        "run_id": "run", "seq": seq, "month": month, "S": s, "T": t,
        "is_merge": 0, "lag3_status": status,
        "sync_num": int(s and t), "sync_den": int(s),
        "lag3_num": int(status == "hit"),
        "lag3_den": int(status in {"hit", "miss"}),
    }


REQUESTS = {
    "repo_id": "requests",
    "monthly": [
        monthly("2023-01", cc=2),
        monthly("2023-02", parse=0.9, cc=8, p90=8, high=0.2, smell=2),
        monthly("2023-03", cc=4, p90=8, high=0.2, smell=2),
    ],
    "cochange": [
        cochange("2023-01", 1, "hit"),
        cochange("2023-02", 2, "miss", s=1, t=1),
        cochange("2023-03", 3, "censored"),
    ],
}

FLASK = {
    "repo_id": "flask",
    "monthly": [
        monthly("2023-01", cc=3, p90=5, high=0.0, smell=1.5),
        monthly("2023-03", cc=5, p90=9, high=0.3, smell=3),
    ],
    "cochange": [
        cochange("2023-01", 1, "hit"),
        cochange("2023-03", 2, "hit", s=1, t=1),
    ],
}


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.rows = {row["repo_id"]: row for row in compare([REQUESTS, FLASK], SPEC)}

    def test_valid_and_missing_months(self):
        self.assertEqual(self.rows["requests"]["valid_months"], 2)
        self.assertEqual(self.rows["requests"]["missing"], 0)
        self.assertEqual(self.rows["flask"]["valid_months"], 2)
        self.assertEqual(self.rows["flask"]["missing"], 1)
        self.assertEqual(self.rows["requests"]["common_months"], 2)

    def test_invalid_parse_month_is_excluded(self):
        self.assertEqual(self.rows["requests"]["cc_median"], 3.0)
        self.assertEqual(self.rows["requests"]["cc_p90"], 6.0)

    def test_full_and_common_rates(self):
        requests = self.rows["requests"]
        self.assertEqual((requests["sync_num"], requests["sync_den"]), (1, 3))
        self.assertEqual(requests["sync_rate"], 1 / 3)
        self.assertEqual((requests["lag3_num"], requests["lag3_den"]), (1, 2))
        self.assertEqual(requests["lag3_rate"], 0.5)
        self.assertEqual(
            (requests["common_sync_num"], requests["common_sync_den"]), (0, 2)
        )
        self.assertEqual(
            (requests["common_lag3_num"], requests["common_lag3_den"]), (1, 1)
        )
        self.assertEqual(requests["common_lag3_rate"], 1.0)

    def test_common_months_recompute_flask(self):
        flask = self.rows["flask"]
        self.assertEqual((flask["common_sync_num"], flask["common_sync_den"]), (1, 2))
        self.assertEqual((flask["common_lag3_num"], flask["common_lag3_den"]), (2, 2))
        self.assertEqual(flask["censored"], 0)

    def test_zero_denominator_is_none(self):
        empty = {"repo_id": "empty", "monthly": [], "cochange": []}
        row = compare([empty], SPEC)[0]
        self.assertIsNone(row["sync_rate"])
        self.assertIsNone(row["lag3_rate"])
        self.assertEqual(row["valid_months"], 0)
        self.assertEqual(row["missing"], 3)


class SampleTests(unittest.TestCase):
    def setUp(self):
        statuses = ["hit", "miss", "censored", "unmapped", "not_applicable"]
        self.rows = [
            {
                "run_id": "run", "seq": seq,
                "sha": f"{seq:040x}", "month": "2023-01",
                "S": 1 if seq <= 10 else 0, "T": 0,
                "is_merge": 0, "lag3_status": statuses[seq % len(statuses)],
            }
            for seq in range(1, 13)
        ]

    def test_deterministic_and_source_only(self):
        first = sample_starts(self.rows, seed=7, n=10)
        second = sample_starts(self.rows, seed=7, n=10)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 10)
        self.assertTrue(all(int(row["S"]) == 1 for row in first))
        self.assertGreater(len({row["stratum"] for row in first}), 1)

    def test_n_larger_than_source(self):
        rows = sample_starts(self.rows, seed=1, n=100)
        self.assertEqual(len(rows), 10)

    def test_no_source_rows(self):
        self.assertEqual(sample_starts([], seed=1), [])
        no_source = [dict(row, S=0) for row in self.rows]
        self.assertEqual(sample_starts(no_source, seed=1), [])


if __name__ == "__main__":
    unittest.main()
