"""C03 monthly aggregation: sizes, quantiles, smells and coverage."""

import unittest

from repolens.contracts import CstFeature, SnapshotInputs
from repolens.statistics.monthly import monthly, quantile

from tests.fixtures.statistics.reader import (
    MemoryReader, definition, file_row, function,
)


def _snapshot(files, functions) -> SnapshotInputs:
    return SnapshotInputs(tuple(files), tuple(functions))


class QuantileTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(quantile([1, 2, 4, 9], 0.5), 3)
        self.assertEqual(quantile([1, 2, 4, 9], 0.9), 7.5)

    def test_empty_is_none(self):
        self.assertIsNone(quantile([], 0.5))


class MonthlyTests(unittest.TestCase):
    def test_parse_rate_sloc_and_quantiles(self):
        files = [
            file_row("src/a.py", sloc=10),
            file_row("src/b.py", sloc=20, status="failed"),
            file_row("src/c.py", sloc=5),
        ]
        functions = [
            function("f1", "src/a.py", definition("f1", cc=1)),
            function("f2", "src/a.py", definition("f2", cc=2, start_line=10)),
            function("f3", "src/c.py", definition("f3", cc=4)),
            function("f4", "src/c.py", definition("f4", cc=9, start_line=10)),
        ]
        reader = MemoryReader(snapshots={1: _snapshot(files, functions)})

        row = monthly(reader, "run", "2023-01", 1)

        self.assertEqual(row["source_files"], 3)
        self.assertEqual(row["parsed_files"], 2)
        self.assertEqual(row["sloc"], 15)
        self.assertEqual(row["functions"], 4)
        self.assertEqual(row["parse_rate"], 2 / 3)
        self.assertEqual(row["cc_median"], 3)
        self.assertEqual(row["cc_p90"], 7.5)
        self.assertEqual((row["cc_gt_8"], row["cc_gt_8_rate"]), (1, 1 / 4))
        self.assertEqual((row["cc_gt_10"], row["cc_gt_10_rate"]), (0, 0.0))
        self.assertEqual(row["alignment_rate"], 0.0)
        self.assertIsNone(row["doc_rate"])
        self.assertIsNone(row["annotation_rate"])

    def test_smell_entries_are_not_deduplicated(self):
        files = [file_row("src/a.py", sloc=100)]
        functions = [
            function("f1", "src/a.py", definition("f1", cc=12, sloc=60, params=6, depth=5)),
            function("f2", "src/a.py", definition("f2", cc=1, sloc=5, start_line=70)),
        ]
        reader = MemoryReader(snapshots={1: _snapshot(files, functions)})

        row = monthly(reader, "run", "2023-01", 1)

        self.assertEqual(row["smell_entries"], 4)
        self.assertEqual(row["smell_functions"], 1)
        self.assertEqual(row["smell_function_rate"], 0.5)
        self.assertEqual(row["smell_density"], 40.0)
        self.assertEqual(row["smell_counts"]["S04"], 1)

    def test_doc_and_annotation_denominators(self):
        files = [file_row("src/a.py", sloc=10)]
        aligned = CstFeature("f1", True, True, 1, True, True)
        no_doc = CstFeature("f2", True, False, 0, False, False)
        unknown = CstFeature("f3", True, None, None, None, None)
        unaligned = CstFeature("f4", False, None, None, None, None)
        functions = [
            function("f1", "src/a.py", definition("f1"), cst=aligned),
            function("f2", "src/a.py", definition("f2", start_line=5), cst=no_doc),
            function("f3", "src/a.py", definition("f3", start_line=10), cst=unknown),
            function("f4", "src/a.py", definition("f4", start_line=15), cst=unaligned),
        ]
        reader = MemoryReader(snapshots={1: _snapshot(files, functions)})

        row = monthly(reader, "run", "2023-01", 1)

        self.assertEqual(row["aligned"], 3)
        self.assertEqual(row["alignment_rate"], 0.75)
        self.assertEqual(row["doc_functions"], 1)
        self.assertEqual(row["doc_rate"], 1 / 3)
        self.assertEqual(row["fully_annotated"], 1)
        self.assertEqual(row["annotation_rate"], 1 / 3)

    def test_two_aligned_functions(self):
        files = [file_row("src/a.py", sloc=10)]
        functions = [
            function("f1", "src/a.py", definition("f1"),
                     cst=CstFeature("f1", True, True, 1, True, True)),
            function("f2", "src/a.py", definition("f2", start_line=5),
                     cst=CstFeature("f2", True, False, 0, True, False)),
        ]
        reader = MemoryReader(snapshots={1: _snapshot(files, functions)})
        row = monthly(reader, "run", "2023-01", 1)
        self.assertEqual(row["alignment_rate"], 1.0)

    def test_empty_snapshot_keeps_unknowns(self):
        reader = MemoryReader(snapshots={1: _snapshot([], [])})
        row = monthly(reader, "run", "2023-01", 1)
        self.assertEqual(row["sloc"], 0)
        self.assertEqual(row["functions"], 0)
        self.assertIsNone(row["parse_rate"])
        self.assertIsNone(row["cc_median"])
        self.assertIsNone(row["smell_density"])
        self.assertIsNone(row["alignment_rate"])

    def test_same_blob_twice_counts_two_instances(self):
        files = [file_row("src/a.py", sloc=10), file_row("src/b.py", sloc=10)]
        first = definition("same", cc=3)
        second = definition("same", cc=3)
        functions = [
            function("f1", "src/a.py", first),
            function("f2", "src/b.py", second),
        ]
        reader = MemoryReader(snapshots={1: _snapshot(files, functions)})
        row = monthly(reader, "run", "2023-01", 1)
        self.assertEqual(row["functions"], 2)
        self.assertEqual(row["sloc"], 20)

    def test_empty_month_reuses_previous_snapshot(self):
        files = [file_row("src/a.py", sloc=10)]
        functions = [function("f1", "src/a.py", definition("f1", cc=2))]
        reader = MemoryReader(snapshots={1: _snapshot(files, functions)})
        january = monthly(reader, "run", "2023-01", 1)
        february = monthly(reader, "run", "2023-02", 1)
        self.assertEqual(january["functions"], february["functions"])
        self.assertEqual(february["month"], "2023-02")


if __name__ == "__main__":
    unittest.main()
