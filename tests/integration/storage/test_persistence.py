"""M2 存储持久化往返：write -> Reader 回读 + save_cst/save_month 幂等。"""

import sqlite3
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from repolens.contracts import (
    BlobInput, ChangeFacts, ChangeSet, CloseFile, CloseFunction, CstFeature,
    FileChange, FunctionDef, FunctionEvent, OpenFile, OpenFunction, ParsedBlob,
    Revision, RevisionDelta, SmellHit,
)
from repolens.storage.reader import StorageReader
from repolens.storage.writer import (
    RunContext, WriteConsistencyError, apply_revision, get_blob, open_run,
    read_checkpoint, revision_sha, save_cst, save_month,
)

BASE_TIME = datetime(2022, 12, 31, tzinfo=UTC)
SRC = "src/pkg/calc.py"
TEST = "tests/test_calc.py"
_SRCPY = b"def total(price,count):\n return price*count\n"


def _blob(raw):
    import hashlib
    return BlobInput("sha1", hashlib.sha1(raw).hexdigest(), raw)


def _rev(seq, run, parent=None, baseline=False):
    t = BASE_TIME + timedelta(days=seq)
    sha = f"{seq + 20:040d}"
    if baseline:
        return Revision(run, seq, sha, None, 0, t, t, True)
    return Revision(run, seq, sha, parent or f"{seq:040d}", 1, t, t, False)


def _facts():
    return ChangeFacts(True, False, None, True, None, None, False)


def _delta(seq, run, baseline=False, prev_start=0):
    rev = _rev(seq, run, baseline=baseline)
    src = _blob((_SRCPY + b"\n# v%r\n" % seq) if not baseline else _SRCPY)
    if baseline:
        file = FileChange(0, "A", None, SRC, None, src.blob_oid, None,
                          "source", None, None, None, False, None, "100644")
        cs = ChangeSet(rev, (file,))
        closes, opens = (), (OpenFile(SRC, "source", src.blob_oid, "py"),)
    else:
        old = _blob((_SRCPY + b"\n# v%r\n" % (seq - 1)))
        file = FileChange(1, "M", SRC, SRC, old.blob_oid, src.blob_oid,
                          "source", "source", None, None, None, False,
                          "100644", "100644")
        cs = ChangeSet(rev, (file,))
        # 关闭上一个活动文件/函数区间（起点 prev_start），再开新的。
        closes = (CloseFile(SRC, prev_start), CloseFunction("F1", prev_start))
        opens = (OpenFile(SRC, "source", src.blob_oid, "py"),)
    defn = FunctionDef("total", "total", 1, 1, 3, "(price,count)", "a"*64, "b"*64,
                       1, 0, 3, 2, False)
    fn_pb = ParsedBlob(src.blob_oid, "py", "ok", 3, (defn,), ())
    open_fn = OpenFunction("F1", __import__("repolens.contracts", fromlist=["FunctionRef"])
                           .FunctionRef(SRC, src.blob_oid, "py", "total"),
                           "source", "created" if baseline else "continued")
    opens = opens + (open_fn,)
    return RevisionDelta(
        cs, (fn_pb,), closes, opens, (),
        (SmellHit("F1", "S04", 10.0, 12.0),) if not baseline else (),
        None if baseline else _facts(), (),
    )


def _spec(run, db_path):
    return dict(repo_id="r", study_id="s", run_id=run, upstream_url="demo",
                repo_path="local", object_format="sha1", tip_sha="c4",
                baseline_sha="b0", start_utc=100, end_utc=200, config={},
                db_path=str(db_path))


class StoragePersistenceTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "s.db"
        self.ctx = RunContext("run1", self.db)
        open_run(_spec("run1", self.db))
        # 避免 WAL 句柄占用导致 Windows 清理失败
        conn = sqlite3.connect(str(self.db))
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.close()
        self._seed("run1")

    def tearDown(self):
        # 确保无残留连接后再清理，避免 Windows 文件占用。
        try:
            conn = sqlite3.connect(str(self.db))
            conn.close()
        except sqlite3.Error:
            pass
        self._tmp.cleanup()

    def _seed(self, run):
        apply_revision(run, self.ctx, _delta(0, run, baseline=True))
        apply_revision(run, self.ctx, _delta(1, run, prev_start=0))
        apply_revision(run, self.ctx, _delta(2, run, prev_start=1))

    def test_revision_sha(self):
        self.assertEqual(revision_sha("run1", self.ctx, 1), f"{1+20:040d}")

    def test_reader_changes(self):
        reader = StorageReader("run1", self.db)
        rows = reader.changes("run1")
        self.assertEqual(len(rows), 2)
        self.assertEqual([r.changes.revision.seq for r in rows], [1, 2])
        self.assertTrue(rows[0].facts.S)
        self.assertEqual(rows[0].changes.files[0].kind, "M")

    def test_reader_source_paths_at(self):
        reader = StorageReader("run1", self.db)
        self.assertEqual(list(reader.source_paths_at("run1", 2)), [SRC])

    def test_reader_snapshot_inputs(self):
        reader = StorageReader("run1", self.db)
        snap = reader.snapshot_inputs("run1", 2)
        self.assertEqual(len(snap.files), 1)
        self.assertEqual(snap.files[0].path, SRC)
        self.assertEqual(len(snap.functions), 1)
        fn = snap.functions[0]
        self.assertEqual(fn.lineage_id, "F1")
        self.assertEqual(fn.definition.qualified_name, "total")
        self.assertEqual(fn.definition.cc, 1)

    def test_reader_events_empty(self):
        # 未见事件写入（本次 delta 未带事件），应为空序列。
        reader = StorageReader("run1", self.db)
        self.assertEqual(list(reader.events("run1", 1, 3)), [])

    def test_save_cst_and_get_blob_roundtrip(self):
        oid = _blob(_SRCPY).blob_oid
        key = ("sha1", oid, "py", "libcst-v1")
        feat = (CstFeature("total", True, True, 2, True, True),)
        save_cst(key, feat, "ok", self.ctx)
        status, features = get_blob(key, self.ctx)
        self.assertEqual(status, "ok")
        self.assertEqual(features[0].has_docstring, True)

    def test_save_cst_idempotent(self):
        oid = _blob(_SRCPY).blob_oid
        key = ("sha1", oid, "py", "libcst-v1")
        for _ in range(3):
            save_cst(key, (CstFeature("total", True, True, 2, True, True),),
                     "ok", self.ctx)
        conn = sqlite3.connect(str(self.db))
        status, = conn.execute("SELECT cst_status FROM blob_analysis WHERE blob_oid=?",
                               (oid,)).fetchone()
        conn.close()
        self.assertEqual(status, "ok")

    def test_save_month_roundtrip(self):
        row = dict(run_id="run1", month="2023-01", seq=1, source_files=1,
                   parsed_files=1, sloc=5, functions=2, test_sloc=None,
                   test_defs=None, cc_median=2.0, cc_p90=3.0, cc_gt_10=0,
                   smell_entries=1, smell_functions=1, parse_rate=1.0,
                   aligned=0, doc_functions=0, fully_annotated=0, quality_note=None)
        save_month("run1", [row], self.ctx)
        conn = sqlite3.connect(str(self.db))
        stored = conn.execute("SELECT month, source_sloc, source_functions "
                              "FROM snapshots WHERE run_id='run1' AND month='2023-01'").fetchone()
        conn.close()
        self.assertEqual(stored, ("2023-01", 5, 2))

    def test_save_month_idempotent(self):
        row = dict(run_id="run1", month="2023-01", seq=1, source_files=1,
                   parsed_files=1, sloc=5, functions=2, test_sloc=None,
                   test_defs=None, cc_median=2.0, cc_p90=3.0, cc_gt_10=0,
                   smell_entries=1, smell_functions=1, parse_rate=1.0,
                   aligned=0, doc_functions=0, fully_annotated=0, quality_note=None)
        for _ in range(3):
            save_month("run1", [row], self.ctx)
        conn = sqlite3.connect(str(self.db))
        n = conn.execute("SELECT count(*) FROM snapshots WHERE run_id='run1'").fetchone()[0]
        conn.close()
        self.assertEqual(n, 1)

    def test_reader_rejects_other_run(self):
        reader = StorageReader("run1", self.db)
        with self.assertRaises(KeyError):
            reader.changes("other")


if __name__ == "__main__":
    unittest.main(verbosity=2)
