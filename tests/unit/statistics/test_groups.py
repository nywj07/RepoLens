"""C03 grouped rates and the 25-column micro projection."""

import unittest

from repolens.statistics.cochange import CochangeSpec, audit, cochange_rows
from repolens.statistics.mapping import MappingRules
from repolens.statistics.monthly import group_rates, size_bucket

from tests.fixtures.statistics.reader import micro_reader

RULES = MappingRules(repo="requests", roots=("src/pkg/", "tests/"))


class CochangeRowsTests(unittest.TestCase):
    def setUp(self):
        self.rows = cochange_rows(micro_reader(), CochangeSpec("micro", "requests", RULES))

    def test_four_rows_and_rates(self):
        self.assertEqual([row["seq"] for row in self.rows], [1, 2, 3, 4])
        self.assertEqual(audit(self.rows), ((1, 3, 1 / 3), (1, 1, 1.0)))
        for row in self.rows:
            self.assertEqual(row["sync_rate"], 1 / 3)
            self.assertEqual(row["lag3_rate"], 1.0)

    def test_hit_fields(self):
        first = self.rows[0]
        self.assertEqual(first["lag3_status"], "hit")
        self.assertEqual(first["lag3_distance"], 1)
        self.assertEqual(first["lag3_mapping_source"], "heuristic")
        self.assertEqual(first["matched_module"], "calc")
        self.assertEqual(first["source_path"], "src/pkg/calc.py")
        self.assertEqual(first["test_path"], "tests/test_calc.py")
        self.assertEqual(first["lag3_match_sha"], self.rows[1]["sha"])

    def test_non_hit_rows_have_empty_evidence(self):
        for row in self.rows[1:]:
            for name in (
                "lag3_distance", "lag3_match_sha", "lag3_mapping_source",
                "matched_module", "source_path", "test_path",
            ):
                self.assertIsNone(row[name])

    def test_statuses(self):
        self.assertEqual(
            [row["lag3_status"] for row in self.rows],
            ["hit", "not_applicable", "censored", "not_applicable"],
        )


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.rows = cochange_rows(micro_reader(), CochangeSpec("micro", "requests", RULES))

    def test_group_by_month(self):
        groups = group_rates(self.rows, ["month"])
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["month"], "2023-01")
        self.assertEqual((groups[0]["sync_num"], groups[0]["sync_den"]), (1, 3))
        self.assertEqual(groups[0]["sync_rate"], 1 / 3)
        self.assertEqual((groups[0]["lag3_num"], groups[0]["lag3_den"]), (1, 1))
        self.assertEqual(groups[0]["lag3_rate"], 1.0)
        self.assertEqual(groups[0]["censored"], 1)

    def test_group_zero_denominator_is_none(self):
        groups = group_rates(self.rows[2:], ["month"])
        self.assertEqual(groups[0]["lag3_den"], 0)
        self.assertIsNone(groups[0]["lag3_rate"])
        self.assertEqual(groups[0]["censored"], 1)

    def test_size_bucket_boundaries(self):
        cases = {
            None: "unknown", 0: "0", 1: "1-10", 10: "1-10",
            11: "11-50", 50: "11-50", 51: "51-200", 200: "51-200",
            201: "201+",
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                self.assertEqual(size_bucket(value), expected)

    def test_group_by_size_bucket(self):
        groups = group_rates(self.rows, ["size_bucket"])
        labels = {group["size_bucket"] for group in groups}
        self.assertEqual(labels, {"0", "1-10"})

    def test_group_keeps_exclusion_counts(self):
        group = group_rates(self.rows, ["month"])[0]
        self.assertEqual(group["hit"], 1)
        self.assertEqual(group["miss"], 0)
        self.assertEqual(group["unmapped"], 0)
        self.assertEqual(group["censored"], 1)
        self.assertEqual(group["rows"], 4)


if __name__ == "__main__":
    unittest.main()
