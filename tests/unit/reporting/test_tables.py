"""C04 table export: stable headers, escaping, zero denominators."""

import csv
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from repolens.contracts import COCHANGE_COLUMNS
from repolens.reporting.tables import TABLE_COLUMNS, export_tables
from repolens.statistics.cochange import CochangeSpec, audit, cochange_rows
from repolens.statistics.mapping import MappingRules

from tests.fixtures.statistics.reader import micro_reader

RULES = MappingRules(repo="requests", roots=("src/pkg/", "tests/"))
STAMP = datetime(2023, 1, 1, tzinfo=UTC)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def bundle() -> dict[str, object]:
    rows = cochange_rows(micro_reader(), CochangeSpec("micro", "requests", RULES))
    return {
        "cochange": rows,
        "revisions": [
            {
                "run_id": "micro", "seq": 1, "sha": "a" * 40,
                "first_parent": "b" * 40, "committed_at": STAMP,
                "bucket_time": STAMP, "is_merge": False, "added": 2,
                "deleted": 1, "file_count": 3,
            }
        ],
        "function_events": [
            {
                "run_id": "micro", "seq": 1, "event_no": 1, "lineage_id": "F1",
                "old_path": "src/pkg/calc.py", "old_qualified_name": "total",
                "old_start_line": 1, "old_cc": 1, "new_path": "src/pkg/calc.py",
                "new_qualified_name": "subtotal", "new_start_line": 1,
                "new_cc": 1, "flags": "rename+heuristic", "match_method": "heuristic",
                "candidate_count": 1, "structural_change": False,
            }
        ],
        "monthly_metrics": [
            {
                "run_id": "micro", "month": "2023-01", "seq": 1, "sloc": 15,
                "functions": 4, "cc_median": 3, "cc_p90": 7.5,
                "cc_gt_8": 1, "cc_gt_8_rate": 0.25, "cc_gt_10": 0,
                "cc_gt_10_rate": 0.0, "cc_gt_12": 0, "cc_gt_12_rate": 0.0,
                "smell_entries": 0, "smell_density": 0.0, "smell_functions": 0,
                "smell_function_rate": 0.0, "parse_rate": 2 / 3, "aligned": 0,
                "alignment_rate": 0.0, "doc_functions": 0, "doc_rate": None,
                "fully_annotated": 0, "annotation_rate": None,
            }
        ],
        "quarterly_functions": [
            {
                "run_id": "micro", "quarter": "2023Q1", "lineage_id": "F1",
                "start_cc": 1, "start_sloc": 10, "module": "calc",
                "modifications": 2, "included": True,
                "reason": "含逗号, 和\n换行",
            }
        ],
        "comparison": [
            {
                "study_id": "demo", "repo_id": "requests", "period_start": "2023-01",
                "period_end": "2023-12", "valid_months": 12, "cc_median": 3,
                "cc_p90": 7.5, "high_cc_rate": 0.1, "smell_density": 2.5,
                "sync_num": 1, "sync_den": 0, "sync_rate": None,
                "lag3_num": 0, "lag3_den": 0, "lag3_rate": None,
                "censored": 1, "unmapped": 0, "missing": 0,
            }
        ],
        "diagnostics": [
            {
                "run_id": "micro", "seq": 1, "path": "src/pkg/calc.py",
                "stage": "parse", "code": "E1", "reason": "bad",
                "affects_stats": True,
            }
        ],
    }


class TableExportTests(unittest.TestCase):
    def test_writes_seven_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = export_tables(bundle(), tmp)
            self.assertEqual({item["name"] for item in written}, set(TABLE_COLUMNS))
            for name in TABLE_COLUMNS:
                self.assertTrue((Path(tmp) / f"{name}.csv").exists())

    def test_cochange_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_tables(bundle(), tmp)
            rows = read_csv(Path(tmp) / "cochange.csv")
            self.assertEqual(list(rows[0].keys()), list(COCHANGE_COLUMNS))
            self.assertEqual(len(rows), 4)
            self.assertEqual(audit(rows), ((1, 3, 1 / 3), (1, 1, 1.0)))
            for row in rows:
                if row["lag3_status"] != "hit":
                    for name in (
                        "lag3_distance", "lag3_match_sha", "lag3_mapping_source",
                        "matched_module", "source_path", "test_path",
                    ):
                        self.assertEqual(row[name], "")

    def test_text_with_comma_and_newline_roundtrips(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_tables(bundle(), tmp)
            rows = read_csv(Path(tmp) / "quarterly_functions.csv")
            self.assertEqual(rows[0]["reason"], "含逗号, 和\n换行")

    def test_zero_denominator_is_empty_cell(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_tables(bundle(), tmp)
            rows = read_csv(Path(tmp) / "comparison.csv")
            self.assertEqual(rows[0]["sync_rate"], "")
            self.assertEqual(rows[0]["lag3_rate"], "")

    def test_boolean_and_datetime_serialization(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_tables(bundle(), tmp)
            rows = read_csv(Path(tmp) / "revisions.csv")
            self.assertEqual(rows[0]["is_merge"], "0")
            self.assertTrue(rows[0]["committed_at"].startswith("2023-01-01"))

    def test_missing_table_is_header_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = cochange_rows(micro_reader(), CochangeSpec("micro", "requests", RULES))
            export_tables({"cochange": rows}, tmp)
            monthly = read_csv(Path(tmp) / "monthly_metrics.csv")
            self.assertEqual(monthly, [])


if __name__ == "__main__":
    unittest.main()
