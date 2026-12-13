"""Contract checks independent of mining, storage and reporting implementations."""

import csv
from dataclasses import fields, replace
from io import StringIO
from typing import get_type_hints
import unittest

from repolens.contracts import (
    COCHANGE_COLUMNS, COCHANGE_KEY, ChangeFacts, ChangeRow, CloseFile, CloseFunction,
    CstFeature, Diagnostic, FunctionDef, FunctionEvent, FunctionRef, OpenFile, OpenFunction, Reader,
    RevisionDelta, SmellHit, SnapshotFile, SnapshotFunction, SnapshotInputs,
    check_contributions,
)
from tests.fixtures.contracts import micro_contract


class ExportTests(unittest.TestCase):
    def test_csv_layout_and_key(self):
        header = (
            "run_id,seq,sha,month,is_merge,S,T,source_churn,ast_complete,structural_change,"
            "test_def_changed,sync_num,sync_den,lag3_status,lag3_num,lag3_den,lag3_distance,"
            "lag3_match_sha,lag3_mapping_source,matched_module,source_path,test_path,"
            "sync_rate,lag3_rate,reason"
        )
        self.assertEqual(len(COCHANGE_COLUMNS), 25)
        self.assertEqual(",".join(COCHANGE_COLUMNS), header)
        self.assertEqual(COCHANGE_KEY, ("run_id", "seq"))

    def test_zero_denominators(self):
        empty = check_contributions([])
        self.assertIsNone(empty.sync_rate)
        self.assertIsNone(empty.lag3_rate)
        self.assertIn("sync_den", empty.reason)
        self.assertIn("lag3_den", empty.reason)
        row = dict(run_id="r", seq=1, sync_num=0, sync_den=1, lag3_num=0, lag3_den=0)
        rates = check_contributions([row])
        self.assertEqual(rates.sync_rate, 0)
        self.assertIsNone(rates.lag3_rate)
        self.assertEqual(check_contributions([{**row, "lag3_den": 1}]), (0, 0, None))

    def test_csv_recount(self):
        rows = csv.DictReader(StringIO(
            "run_id,seq,sync_num,sync_den,lag3_num,lag3_den\n"
            "m,1,0,1,1,1\nm,2,1,1,0,0\nm,3,0,1,0,0\nm,4,0,0,0,0\n"
        ))
        self.assertEqual(check_contributions(rows), (1/3, 1, None))

    def test_invalid_contributions(self):
        row = dict(run_id="r", seq=1, sync_num=0, sync_den=1, lag3_num=0, lag3_den=0)
        for patch in (dict(seq="1"), dict(seq=0), dict(seq=2, run_id="x"),
                      dict(seq=2, lag3_num=1), dict(seq=2, sync_den=None)):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                check_contributions([row, {**row, **patch}])


class StorageContractTests(unittest.TestCase):
    def setUp(self):
        self.base, self.change = micro_contract()[:2]
        self.path = "src/pkg/calc.py"
        self.oid = self.change.files[0].new_oid
        self.ref = FunctionRef(self.path, self.oid, "parser", "total")
        self.facts = ChangeFacts(True, False, None, False, None, False, False)

    def test_unknown_is_not_false_or_zero(self):
        self.assertIsNone(self.facts.structural_change)
        self.assertIs(self.facts.test_def_changed, False)
        self.assertIsNone(self.facts.source_churn)
        self.assertEqual(replace(self.facts, source_churn=0).source_churn, 0)
        for patch in (dict(S=None), dict(structural_change=0), dict(source_churn=False)):
            with self.assertRaises(ValueError):
                replace(self.facts, **patch)

    def test_reader_signatures(self):
        expected = {
            "changes": (["run_id"], ChangeRow),
            "source_paths_at": (["run_id", "seq"], str),
            "snapshot_inputs": (["run_id", "seq"], SnapshotInputs),
            "events": (["run_id", "start_seq", "end_seq"], FunctionEvent),
        }
        for name, (args, record) in expected.items():
            hints = get_type_hints(getattr(Reader, name))
            result = hints.pop("return")
            self.assertEqual(list(hints), args)
            self.assertEqual(getattr(result, "__args__", (result,)), (record,))

    def test_snapshot_alignment(self):
        definition = FunctionDef("total", "total", 1, 1, 2, "(price, count)",
                                 "a"*64, "b"*64, 1, 0, 2, 2, False,
                                 decorators=("@example",), doc_hash="c"*64)
        file = SnapshotFile(self.path, "source", 8, "ok")
        fn = SnapshotFunction("F1", self.path, "source", definition, (), None)
        other = replace(fn, lineage_id="F2", definition=replace(definition, local_key="z"))
        snap = SnapshotInputs((file,), (other, fn))
        self.assertEqual(snap.functions, (fn, other))
        self.assertEqual(sum(f.file_sloc for f in snap.files), 8)
        with self.assertRaises(ValueError):
            replace(fn, cst=CstFeature("z", False, None, None, None, None))
        with self.assertRaises(ValueError):
            replace(snap, files=(file, file))

    def test_public_refs_and_extensions(self):
        self.assertEqual([f.name for f in fields(self.ref)],
                         ["path", "blob_oid", "parser_key", "local_key"])
        for patch in (dict(local_key=""), dict(path="/private"), dict(blob_oid="abc")):
            with self.assertRaises(ValueError):
                replace(self.ref, **patch)
        file = replace(self.change.files[0], old_mode="100644", new_mode="100755")
        self.assertEqual(replace(self.change, files=(file,)).files[0].new_mode, "100755")
        self.assertIsNone(Diagnostic("ast", "bad", "syntax", True).path)

    def test_interval_updates(self):
        file = OpenFile(self.path, "source", self.oid, "parser")
        function = OpenFunction("F1", self.ref, "source", "continued")
        hit = SmellHit("F1", "S04", 10, 11)
        delta = RevisionDelta(self.change, (), (CloseFile(self.path, 0), CloseFunction("F1", 0)),
                              (file, function), (), (hit,), self.facts, ())
        for patch in (dict(close_intervals=(CloseFile(self.path, 1),)),
                      dict(close_intervals=(CloseFunction("F1", 0),)*2),
                      dict(open_intervals=(file, function, function)),
                      dict(open_intervals=(file,)), dict(smell_hits=(hit, hit))):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                replace(delta, **patch)

    def test_baseline_has_no_summary(self):
        baseline = RevisionDelta(self.base, (), (), (), (), (), None, ())
        with self.assertRaisesRegex(ValueError, "baseline"):
            replace(baseline, change_facts=self.facts)
        with self.assertRaises(ValueError):
            ChangeRow(self.base, self.facts)

    def test_summary_required_before_storage(self):
        delta = RevisionDelta(self.change, (), (), (), (), (), self.facts, ())
        self.assertIsNone(delta.change_facts.structural_change)
        self.assertIs(ChangeRow(self.change, self.facts).facts.T, False)
        with self.assertRaisesRegex(ValueError, "requires change_facts"):
            replace(delta, change_facts=None)
        with self.assertRaisesRegex(ValueError, "is_merge"):
            replace(delta, change_facts=replace(self.facts, is_merge=True))
        with self.assertRaises(ValueError):
            ChangeRow(self.change, None)
