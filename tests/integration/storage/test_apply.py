"""B02 集成测试：RevisionDelta 写入、迁移、区间、冲突、回滚。"""

import hashlib
import sqlite3
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from repolens.contracts import (
    BlobInput, ChangeFacts, ChangeSet, CloseFile, CloseFunction, FileChange,
    FunctionDef, FunctionEvent, FunctionRef, OpenFile, OpenFunction, ParsedBlob,
    Revision, RevisionDelta, SmellHit,
)
from repolens.storage.writer import (
    RunContext, WriteConsistencyError, active_at, apply_revision,
    open_run, read_checkpoint,
)

BASE_TIME = datetime(2022, 12, 31, tzinfo=UTC)
SRC_PATH = "src/pkg/calc.py"
TEST_PATH = "tests/test_calc.py"


def _rev(seq, run="run1", parent=None, baseline=False):
    t = BASE_TIME + timedelta(days=seq)
    sha = f"{seq + 10:040d}"
    if baseline:
        return Revision(run, seq, sha, None, 0, t, t, True)
    if parent is None:
        parent = f"{seq:040d}"
    return Revision(run, seq, sha, parent, 1, t, t, False)


def _blob(raw: bytes) -> BlobInput:
    oid = hashlib.sha1(raw).hexdigest()
    return BlobInput("sha1", oid, raw)


def _facts():
    return ChangeFacts(True, False, None, False, None, False, False)


class StorageTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "test.db"
        self.ctx = RunContext("run1", self.db)
        self.spec = dict(
            repo_id="r", study_id="s", run_id="run1", upstream_url="demo",
            repo_path="local", object_format="sha1", tip_sha="c4",
            baseline_sha="b0", start_utc=100, end_utc=200, config={"k": "v"},
            db_path=str(self.db),
        )
        open_run(self.spec)

    def tearDown(self):
        self._tmp.cleanup()

    def _baseline(self):
        """基线：src/test 两个文件，各含一个函数定义。"""
        rev = _rev(0, baseline=True)
        src = _blob(b"def total(price,count):\n return price*count\n")
        test = _blob(b"def test_total():\n assert total(2,3)==6\n")
        src_fn = FunctionDef("total", "total", 1, 1, 2, "(price,count)",
                             "a" * 64, "b" * 64, 1, 0, 2, 2, False)
        src_pb = ParsedBlob(src.blob_oid, "py", "ok", 2, (src_fn,), ())
        open_src = OpenFile(SRC_PATH, "source", src.blob_oid, "py")
        open_test = OpenFile(TEST_PATH, "test", test.blob_oid, "py")
        open_fn = OpenFunction(
            "F1", FunctionRef(SRC_PATH, src.blob_oid, "py", "total"),
            "source", "created",
        )
        f_src = FileChange(0, "A", None, SRC_PATH, None, src.blob_oid,
                           None, "source", None, None, None, False,
                           old_mode=None, new_mode="100644")
        f_test = FileChange(1, "A", None, TEST_PATH, None, test.blob_oid,
                            None, "test", None, None, None, False,
                            old_mode=None, new_mode="100644")
        cs = ChangeSet(rev, (f_src, f_test))
        return RevisionDelta(
            cs, (src_pb,), (), (open_src, open_test, open_fn), (), (), None, (),
        )

    def test_migration_14_tables(self):
        conn = sqlite3.connect(str(self.db))
        n = conn.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        self.assertEqual(n, 14)
        conn.close()

    def test_apply_baseline_and_checkpoint(self):
        apply_revision("run1", self.ctx, self._baseline())
        self.assertEqual(read_checkpoint("run1", self.ctx), 0)
        snap = active_at("run1", self.ctx, 0)
        # 两个文件（src + test）
        self.assertEqual(len(snap["files"]), 2)
        # 生产函数 total，cc=1
        self.assertIn(
            ("F1", SRC_PATH, "total", 1),
            [(f[0], f[1], f[2], f[3]) for f in snap["functions"]],
        )

    def test_idempotent_same_seq_same_sha(self):
        self._baseline()
        d = self._baseline()
        apply_revision("run1", self.ctx, d)
        apply_revision("run1", self.ctx, d)
        conn = sqlite3.connect(str(self.db))
        self.assertEqual(
            conn.execute("SELECT count(*) FROM revisions").fetchone()[0], 1
        )
        conn.close()

    def test_diff_sha_rejected(self):
        apply_revision("run1", self.ctx, self._baseline())
        # 同序号 0、不同 SHA 的基线 → 应拒绝
        bad_rev = _rev(0, baseline=True)
        bad_rev = Revision(bad_rev.run_id, 0, "ffffffffffffffffffffffffffffffffffffffff",
                           None, 0, bad_rev.committed_at, bad_rev.bucket_time, True)
        bad = RevisionDelta(ChangeSet(bad_rev, ()), (), (), (), (), (), None, ())
        with self.assertRaises(WriteConsistencyError):
            apply_revision("run1", self.ctx, bad)

    def test_skip_sequence_rejected(self):
        delta = RevisionDelta(ChangeSet(_rev(1), ()), (), (), (), (), (), _facts(), ())
        with self.assertRaises(WriteConsistencyError):
            apply_revision("run1", self.ctx, delta)


if __name__ == "__main__":
    unittest.main(verbosity=2)

class RevisionDeltaTest(unittest.TestCase):
    """覆盖非基线变更：事件、摘要、同位素与函数区间持久化，以及回滚恢复。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "test2.db"
        self.ctx = RunContext("run2", self.db)
        self.spec = dict(
            repo_id="r", study_id="s", run_id="run2", upstream_url="demo",
            repo_path="local", object_format="sha1", tip_sha="c4",
            baseline_sha="b0", start_utc=100, end_utc=200, config={},
            db_path=str(self.db),
        )
        open_run(self.spec)

    def tearDown(self):
        self._tmp.cleanup()

    def _baseline(self, run="run2"):
        rev = _rev(0, run=run, parent=None, baseline=True)
        src = _blob(b"def total(price,count):\n return price*count\n")
        src_fn = FunctionDef("total", "total", 1, 1, 2, "(price,count)",
                             "a" * 64, "b" * 64, 1, 0, 2, 2, False)
        src_pb = ParsedBlob(src.blob_oid, "py", "ok", 2, (src_fn,), ())
        f = FileChange(0, "A", None, SRC_PATH, None, src.blob_oid, None,
                       "source", None, None, None, False, None, "100644")
        cs = ChangeSet(rev, (f,))
        return RevisionDelta(
            cs, (src_pb,), (),
            (OpenFile(SRC_PATH, "source", src.blob_oid, "py"),
             OpenFunction("F1", FunctionRef(SRC_PATH, src.blob_oid, "py", "total"),
                          "source", "created")),
            (), (), None, (),
        )

    def _c1(self, run="run2"):
        rev = _rev(1, run=run, parent=f"{10:040d}")
        src2 = _blob(b"def total(price,count):\n # c\n return price*count\n")
        src2_fn = FunctionDef("total", "total", 1, 1, 3, "(price,count)",
                              "c" * 64, "b" * 64, 1, 0, 3, 2, False)
        src2_pb = ParsedBlob(src2.blob_oid, "py", "ok", 3, (src2_fn,), ())
        old_blob = _blob(b"def total(price,count):\n return price*count\n")
        f = FileChange(1, "M", SRC_PATH, SRC_PATH, old_blob.blob_oid,
                       src2.blob_oid,
                       "source", "source", None, None, None, False, "100644", "100644")
        event = FunctionEvent(
            seq=1, event_no=1, lineage_id="F1",
            old_ref=FunctionRef(SRC_PATH, old_blob.blob_oid, "py", "total"),
            new_ref=FunctionRef(SRC_PATH, src2.blob_oid, "py", "total"),
            flags=("continued",), match_method="same_name",
            candidate_count=1, structural_change=False,
        )
        cs = ChangeSet(rev, (f,))
        return RevisionDelta(
            cs, (src2_pb,),
            (CloseFile(SRC_PATH, 0), CloseFunction("F1", 0)),
            (OpenFile(SRC_PATH, "source", src2.blob_oid, "py"),
             OpenFunction("F1", FunctionRef(SRC_PATH, src2.blob_oid, "py", "total"),
                          "source", "continued")),
            (event,), (SmellHit("F1", "S04", 10, 5),), _facts(), (),
        )

    def test_non_baseline_full_delta(self):
        apply_revision("run2", self.ctx, self._baseline())
        apply_revision("run2", self.ctx, self._c1())
        self.assertEqual(read_checkpoint("run2", self.ctx), 1)
        conn = sqlite3.connect(str(self.db))
        # change_summary 有 C1 且 is_merge=0
        self.assertEqual(
            conn.execute("SELECT count(*) FROM change_summary WHERE run_id='run2' "
                         "AND seq=1").fetchone()[0], 1
        )
        # function_events 有 1 条，match_method=same_name
        self.assertEqual(
            conn.execute("SELECT match_method FROM function_events WHERE "
                         "run_id='run2'").fetchone()[0], "same_name"
        )
        # 单条同位素
        self.assertEqual(
            conn.execute("SELECT count(*) FROM smell_hits WHERE run_id='run2'"
                         ).fetchone()[0], 1
        )
        conn.close()

    def test_bucket_boundary_exclusive(self):
        apply_revision("run2", self.ctx, self._baseline())
        apply_revision("run2", self.ctx, self._c1())
        # 序号 1 处，函数区间 [0,1) 已关闭，active_at(1) 应返回新版本
        snap = active_at("run2", self.ctx, 1)
        funcs = [(f[0], f[2], f[3]) for f in snap["functions"]]
        self.assertEqual(funcs, [("F1", "total", 1)])  # 仅改名前的同身份，cc=1

    def test_rollback_on_failure(self):
        apply_revision("run2", self.ctx, self._baseline())
        # 构造会被拒绝的同序号不同哈希 → 检查点在 0
        bad_rev = Revision("run2", 0, "f" * 40, None, 0,
                           BASE_TIME, BASE_TIME, True)
        bad = RevisionDelta(ChangeSet(bad_rev, ()), (), (), (), (), (), None, ())
        with self.assertRaises(WriteConsistencyError):
            apply_revision("run2", self.ctx, bad)
        self.assertEqual(read_checkpoint("run2", self.ctx), 0)
        # 旧定义仍活动，事件 0
        conn = sqlite3.connect(str(self.db))
        self.assertEqual(
            conn.execute("SELECT count(*) FROM function_events WHERE "
                         "run_id='run2'").fetchone()[0], 0
        )
        conn.close()
