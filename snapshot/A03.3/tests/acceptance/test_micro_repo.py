"""A03 entry point checks and test-only adapters. No Git/SQLite acceptance yet."""

from dataclasses import replace
from pathlib import Path
from importlib.util import find_spec
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from repolens.contracts import (
    BlobInput, ChangeRow, CloseFile, CloseFunction, OpenFile, OpenFunction,
    Reader, RevisionDelta, SnapshotFile, SnapshotFunction, SnapshotInputs,
)
from tests.fixtures.contracts import micro_blobs, micro_contract


class MicroMiner:
    def __init__(self):
        self.blobs = micro_blobs()

    def iter_changes(self, spec):
        yield from micro_contract()

    def read_blob(self, oid: str) -> BlobInput:
        return self.blobs[oid]


class MemoryStore:
    """Single micro run. Keep deltas so reads can target an earlier sequence."""

    def __init__(self):
        self.deltas: list[RevisionDelta] = []

    def apply_revision(self, run_id, delta: RevisionDelta):
        rev = delta.changes.revision
        if rev.run_id != run_id or (self.deltas and self.run_id != run_id):
            raise ValueError("wrong run")
        if 0 <= rev.seq < len(self.deltas):
            if self.deltas[rev.seq].changes.revision.sha == rev.sha:
                return
            raise ValueError("conflicting revision")
        if rev.seq != len(self.deltas) or rev.is_baseline != (rev.seq == 0):
            raise ValueError("unexpected sequence")
        self.run_id = run_id
        self.deltas.append(delta)

    def _rows(self, run_id):
        if not self.deltas or self.run_id != run_id:
            raise KeyError(run_id)
        return self.deltas

    def read_checkpoint(self, run_id):
        return len(self._rows(run_id)) - 1

    def changes(self, run_id):
        for delta in self._rows(run_id)[1:]:
            yield ChangeRow(delta.changes, delta.change_facts)

    def events(self, run_id, start_seq, end_seq):
        for delta in self._rows(run_id):
            if start_seq <= delta.changes.revision.seq < end_seq:
                yield from delta.events

    def snapshot_inputs(self, run_id, seq):
        rows = self._rows(run_id)
        if not 0 <= seq < len(rows):
            raise IndexError(seq)
        files, functions, blobs = {}, {}, {}
        for delta in rows[:seq + 1]:
            for blob in delta.parsed_blobs:
                blobs[blob.blob_oid, blob.parser_key] = blob
            for item in delta.close_intervals:
                if isinstance(item, CloseFile):
                    del files[item.path]
                elif isinstance(item, CloseFunction):
                    del functions[item.lineage_id]
            for item in delta.open_intervals:
                if isinstance(item, OpenFile):
                    blob = blobs[item.blob_oid, item.parser_key]
                    files[item.path] = SnapshotFile(
                        item.path, item.role, blob.file_sloc, blob.status)
                elif isinstance(item, OpenFunction):
                    ref = item.ref
                    blob = blobs[ref.blob_oid, ref.parser_key]
                    fn, = [f for f in blob.definitions if f.local_key == ref.local_key]
                    functions[item.lineage_id] = SnapshotFunction(
                        item.lineage_id, ref.path, item.role, fn, (), None)
        return SnapshotInputs(tuple(files.values()), tuple(functions.values()))

    def source_paths_at(self, run_id, seq):
        return tuple(f.path for f in self.snapshot_inputs(run_id, seq).files
                     if f.role == "source")


class AdapterTests(unittest.TestCase):
    def test_miner_order_and_bytes(self):
        miner = MicroMiner()
        changes = list(miner.iter_changes(None))
        self.assertEqual([c.revision.seq for c in changes], list(range(5)))
        self.assertEqual([c.revision.first_parent for c in changes[1:]],
                         [c.revision.sha for c in changes[:-1]])
        for change in changes:
            for file in change.files:
                for oid in (file.old_oid, file.new_oid):
                    if oid:
                        self.assertEqual(miner.read_blob(oid).blob_oid, oid)
        with self.assertRaises(KeyError):
            miner.read_blob("0" * 40)

    def test_store_replay_and_reader(self):
        # Exercise the writer with real A02 deltas, independently of the CLI.
        from tests.unit.tracking.test_match import replay

        store = MemoryStore()
        reader: Reader = store
        deltas = [delta for delta, _ in replay()]
        with self.assertRaisesRegex(ValueError, "sequence"):
            store.apply_revision("micro", deltas[1])
        for delta in deltas:
            store.apply_revision("micro", delta)
            store.apply_revision("micro", delta)
        self.assertEqual(store.read_checkpoint("micro"), 4)
        self.assertEqual([row.changes.revision.seq for row in reader.changes("micro")],
                         [1, 2, 3, 4])
        self.assertEqual(list(reader.events("micro", 2, 3)), list(deltas[2].events))
        self.assertEqual(tuple(reader.source_paths_at("micro", 0)), ("src/pkg/calc.py",))
        for seq, name in ((1, "total"), (2, "subtotal"), (4, "subtotal")):
            snap = reader.snapshot_inputs("micro", seq)
            fn, = [f for f in snap.functions if f.role == "source"]
            self.assertEqual(fn.definition.qualified_name, name)
        with self.assertRaises(KeyError):
            reader.snapshot_inputs("other", 0)
        with self.assertRaises(IndexError):
            reader.snapshot_inputs("micro", 5)
        change = deltas[0].changes
        conflict = replace(change, revision=replace(change.revision, sha="f" * 40))
        with self.assertRaisesRegex(ValueError, "conflicting"):
            store.apply_revision("micro", replace(deltas[0], changes=conflict))
        self.assertEqual(store.deltas, deltas)


def invoke_cli(workdir, *args):
    return subprocess.run(
        [sys.executable, "-I", "-X", "utf8", "-m", "repolens", *args],
        cwd=workdir, capture_output=True, text=True, encoding="utf-8", timeout=120,
    )


class CliTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[2] / "tmp"
        root.mkdir(exist_ok=True)
        self.workdir = Path(self.enterContext(TemporaryDirectory(dir=root, prefix="微仓 ")))

    def test_help(self):
        for args in (("--help",), ("run", "--help")):
            result = invoke_cli(self.workdir, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("run", result.stdout)
        self.assertIn("--config", result.stdout)
        self.assertIn("--repo", result.stdout)

    def test_bad_arguments(self):
        for args, message in [(("run", "--repo", "micro"), "--config"),
                              (("run", "--config", "不存在.toml"), "not found")]:
            with self.subTest(args=args):
                result = invoke_cli(self.workdir, *args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_missing_configuration_produces_no_results(self):
        config = self.workdir / "研究 配置.toml"
        config.write_text("# CLI preflight only\n", encoding="utf-8")
        result = invoke_cli(self.workdir, "run", "--config", config.name, "--repo", "micro")
        self.assertEqual(result.returncode, 1, result.stderr)
        modules = ("mining.history", "storage.writer", "statistics.cochange")
        wired = all(find_spec(f"repolens.{module}") for module in modules)
        self.assertIn("repositories" if wired else "not connected", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(list(self.workdir.iterdir()), [config])


class PipelineTests(unittest.TestCase):
    def test_order(self):
        from repolens.app.pipeline import run_pipeline

        calls = []

        class Stats:
            @staticmethod
            def classify(changes):
                calls.append(("classify", changes.revision.seq))
                return False, True

            @staticmethod
            def CochangeSpec(run_id, repo):
                return run_id

            @staticmethod
            def cochange_rows(reader, run_id):
                calls.append(("window", len(reader.changes(run_id))))
                for row in reader.changes(run_id):
                    rev = row.changes.revision
                    yield dict(run_id=run_id, seq=rev.seq, sha=rev.sha,
                               sync_num=0, sync_den=0, lag3_num=0, lag3_den=0)

        class Store(MemoryStore):
            def save_lag(self, run_id, rows):
                calls.append(("save", len(rows)))

            def apply_revision(self, run_id, delta):
                calls.append(("write", delta.changes.revision.seq))
                super().apply_revision(run_id, delta)

        rows = micro_contract()
        spec = dict(run_id="micro", repo_id="micro", baseline_sha=rows[0].revision.sha,
                    tip=rows[-1].revision.sha)
        store = Store()
        self.assertEqual(run_pipeline(spec, MicroMiner(), store, Stats()), "micro")
        self.assertEqual(calls, [("write", 0)] + [
            (op, seq) for seq in range(1, 5) for op in ("classify", "write")] + [("window", 4), ("save", 4)])
        self.assertTrue(all(not row.facts.S and row.facts.T for row in store.changes("micro")))

    def test_wrong_baseline_no_writes(self):
        from repolens.app.pipeline import run_pipeline

        store = MemoryStore()
        with self.assertRaisesRegex(ValueError, "baseline"):
            run_pipeline(dict(run_id="micro", baseline_sha="f" * 40), MicroMiner(), store, None)
        self.assertFalse(store.deltas)

    def test_window_boundaries(self):
        from repolens.app.pipeline import run_pipeline

        rows = micro_contract()
        spec = dict(run_id="micro", repo_id="micro", baseline_sha=rows[0].revision.sha,
                    tip=rows[-1].revision.sha, start_utc=1672531200, end_utc=1672790400)

        class Stats:
            @staticmethod
            def classify(changes):
                return True, False

        store = MemoryStore()
        with self.assertRaisesRegex(ValueError, "outside study window"):
            run_pipeline(spec, MicroMiner(), store, Stats())
        self.assertEqual(store.read_checkpoint("micro"), 3)
        spec["start_utc"] = rows[0].revision.bucket_time.timestamp()
        store = MemoryStore()
        with self.assertRaisesRegex(ValueError, "outside study window"):
            run_pipeline(spec, MicroMiner(), store, Stats())
        self.assertFalse(store.deltas)

    def test_truncated_history_never_calls_statistics_window(self):
        from repolens.app.pipeline import run_pipeline
        from unittest.mock import Mock

        changes = micro_contract()
        spec = dict(run_id="micro", repo_id="micro", baseline_sha=changes[0].revision.sha,
                    tip=changes[-1].revision.sha)
        miner = MicroMiner()
        miner.iter_changes = lambda spec: iter(changes[:-1])
        stats = Mock()
        stats.classify.return_value = (True, False)
        store = MemoryStore()
        with self.assertRaisesRegex(ValueError, "incomplete history"):
            run_pipeline(spec, miner, store, stats)
        self.assertEqual(store.read_checkpoint("micro"), 3)
        stats.cochange_rows.assert_not_called()
