"""B04.4 提前实现的 save_lag 专项测试。

覆盖：五种状态回填、幂等、异常校验、事务回滚、run 隔离、
原始数据与 checkpoint 不变。全部使用真实临时 SQLite。
"""

import sqlite3
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from repolens.contracts import (
    BlobInput, ChangeFacts, ChangeSet, FileChange, FunctionDef, OpenFile,
    OpenFunction, ParsedBlob, Revision, RevisionDelta,
)
from repolens.storage.writer import (
    RunContext, WriteConsistencyError, apply_revision, open_run,
    read_checkpoint, save_lag,
)

BASE_TIME = datetime(2022, 12, 31, tzinfo=UTC)
SRC = "src/pkg/calc.py"
TEST = "tests/test_calc.py"
_SRCPY = b"def total(price,count):\n return price*count\n"


def _blob(raw: bytes) -> BlobInput:
    import hashlib
    return BlobInput("sha1", hashlib.sha1(raw).hexdigest(), raw)


def _rev(seq, run, parent=None, baseline=False):
    t = BASE_TIME
    sha = f"{seq + 20:040d}"
    if baseline:
        return Revision(run, seq, sha, None, 0, t, t, True)
    if parent is None:
        parent = f"{seq:040d}"
    return Revision(run, seq, sha, parent, 1, t, t, False)


def _facts():
    return ChangeFacts(True, False, None, False, None, False, False)


_CONTRACTS = __import__("repolens.contracts", fromlist=[
    "FunctionDef", "FunctionRef", "CloseFile", "CloseFunction"])


def get_live_start(conn, run, seq_path):
    row = conn.execute(
        "SELECT start_seq FROM file_intervals WHERE run_id=? AND path=? AND "
        "end_seq IS NULL", (run, SRC),
    ).fetchone()
    return row[0] if row else None


def _delta(seq, run, baseline=False, prev_src=None, prev_start=0):
    """一个版本的增量：修改生产文件，构造合法的 Close/Open 区间。"""
    rev = _rev(seq, run, baseline=baseline)
    src = _blob((_SRCPY + b"\n# v%r\n" % seq) if not baseline else _SRCPY)
    if baseline:
        file = FileChange(0, "A", None, SRC, None, src.blob_oid, None,
                          "source", None, None, None, False, None, "100644")
        cs = ChangeSet(rev, (file,))
    else:
        old_src = prev_src or _blob((_SRCPY + b"\n# v%r\n" % (seq - 1)))
        file = FileChange(1, "M", SRC, SRC, old_src.blob_oid, src.blob_oid,
                          "source", "source", None, None, None, False,
                          "100644", "100644")
        cs = ChangeSet(rev, (file,))
    defn = _CONTRACTS.FunctionDef("total", "total", 1, 1, 3, "(price,count)",
                                  "a" * 64, "b" * 64, 1, 0, 3, 2, False)
    fn_pb = ParsedBlob(src.blob_oid, "py", "ok", 3, (defn,), ())
    ref = _CONTRACTS.FunctionRef(SRC, src.blob_oid, "py", "total")
    open_file = OpenFile(SRC, "source", src.blob_oid, "py")
    open_fn = OpenFunction("F1", ref, "source", "created" if baseline else "continued")
    if baseline:
        closes, opens = (), (open_file, open_fn)
    else:
        # 关闭上一活动区间（起点为 prev_start），再开新区间
        closes = (_CONTRACTS.CloseFile(SRC, prev_start),
                  _CONTRACTS.CloseFunction("F1", prev_start))
        opens = (open_file, open_fn)
    return RevisionDelta(
        cs, (fn_pb,), closes, opens, (), (),
        None if baseline else _facts(), (),
    )


def _spec(run, db_path):
    return dict(repo_id="r", study_id="s", run_id=run, upstream_url="demo",
                repo_path="local", object_format="sha1", tip_sha="c4",
                baseline_sha="b0", start_utc=100, end_utc=200, config={},
                db_path=str(db_path))


def _hit_row(run, seq, sha, status="hit", distance=1, mapping="heuristic",
             match_sha=None):
    return {
        "run_id": run, "seq": seq, "sha": sha,
        "lag3_status": status,
        "lag3_distance": distance if status == "hit" else None,
        "lag3_match_sha": match_sha if status == "hit" else None,
        "lag3_mapping_source": mapping if status == "hit" else None,
        "matched_module": "calc" if status == "hit" else None,
        "source_path": SRC if status == "hit" else None,
        "test_path": TEST if status == "hit" else None,
        "reason": None,
    }


class SaveLagTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "lag.db"
        self.ctx = RunContext("run1", self.db)
        open_run(_spec("run1", self.db))
        # 建立 4 个版本（seq 1..4）加基线，用正式协议写入最新 main 适配
        self._seed_run("run1")

    def tearDown(self):
        self._tmp.cleanup()

    def _seed_run(self, run, seqs=(1, 2, 3, 4), ctx=None):
        ctx = ctx or self.ctx
        # 先写基线 seq 0，再写 seq 1..n（apply_revision 要求序号连续递增）
        apply_revision(run, ctx, _delta(0, run, baseline=True))
        live_start = 0
        for seq in seqs:
            d = _delta(seq, run, prev_start=live_start)
            apply_revision(run, ctx, d)
            live_start = seq

    def _live_start(self, run):
        conn = sqlite3.connect(str(self.db))
        row = conn.execute(
            "SELECT start_seq FROM file_intervals WHERE run_id=? AND path=? "
            "AND end_seq IS NULL", (run, SRC),
        ).fetchone()
        conn.close()
        return row[0] if row else 0

    def _summary(self, run, seq, col="*"):
        conn = sqlite3.connect(str(self.db))
        row = conn.execute(
            f"SELECT {col} FROM change_summary WHERE run_id=? AND seq=?",
            (run, seq),
        ).fetchone()
        conn.close()
        return row

    def _shas(self, run, seqs):
        conn = sqlite3.connect(str(self.db))
        out = {
            s: conn.execute(
                "SELECT sha FROM revisions WHERE run_id=? AND seq=?", (run, s)
            ).fetchone()[0]
            for s in seqs
        }
        conn.close()
        return out

    def test_normal_four_rows(self):
        shas = self._shas("run1", (1, 2, 3, 4))
        rows = [
            _hit_row("run1", 1, shas[1], "hit", 1, "heuristic", shas[2]),
            _hit_row("run1", 2, shas[2], "not_applicable"),
            _hit_row("run1", 3, shas[3], "censored"),
            _hit_row("run1", 4, shas[4], "not_applicable"),
        ]
        save_lag(run_id="run1", rows=rows, ctx=self.ctx)
        self.assertEqual(self._summary("run1", 1, "lag3_status")[0], "hit")
        self.assertEqual(self._summary("run1", 1, "lag3_distance")[0], 1)
        self.assertEqual(self._summary("run1", 1, "lag3_mapping_source")[0], "heuristic")
        self.assertEqual(self._summary("run1", 2, "lag3_status")[0], "not_applicable")
        self.assertEqual(self._summary("run1", 3, "lag3_status")[0], "censored")
        self.assertEqual(self._summary("run1", 4, "lag3_status")[0], "not_applicable")

    def test_miss_status(self):
        shas = self._shas("run1", (1,))
        save_lag("run1", [_hit_row("run1", 1, shas[1], "miss")], self.ctx)
        self.assertEqual(self._summary("run1", 1, "lag3_status")[0], "miss")
        # miss 不应带命中字段
        self.assertIsNone(self._summary("run1", 1, "lag3_distance")[0])

    def test_unmapped_status(self):
        shas = self._shas("run1", (1,))
        save_lag("run1", [_hit_row("run1", 1, shas[1], "unmapped")], self.ctx)
        self.assertEqual(self._summary("run1", 1, "lag3_status")[0], "unmapped")

    def test_idempotent(self):
        shas = self._shas("run1", (1, 2))
        rows = [_hit_row("run1", 1, shas[1], "hit", 1, "explicit", shas[2])]
        save_lag("run1", rows, self.ctx)
        first = self._summary("run1", 1, "lag3_status,lag3_distance")
        save_lag("run1", rows, self.ctx)
        second = self._summary("run1", 1, "lag3_status,lag3_distance")
        self.assertEqual(first, second)
        # 行数不增加
        conn = sqlite3.connect(str(self.db))
        n = conn.execute("SELECT count(*) FROM change_summary WHERE run_id='run1'"
                         ).fetchone()[0]
        conn.close()
        self.assertEqual(n, 4)

    def test_nonexistent_seq_rejected(self):
        shas = self._shas("run1", (1,))
        bad = _hit_row("run1", 99, "0" * 40, "not_applicable")
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", [bad], self.ctx)

    def test_sha_mismatch_rejected(self):
        shas = self._shas("run1", (1,))
        wrong = _hit_row("run1", 1, "f" * 40, "not_applicable")
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", [wrong], self.ctx)

    def test_wrong_run_id_rejected(self):
        with self.assertRaises(WriteConsistencyError):
            save_lag("run_zzz", [], self.ctx)

    def test_duplicate_seq_rejected(self):
        shas = self._shas("run1", (1, 2))
        rows = [
            _hit_row("run1", 1, shas[1], "not_applicable"),
            _hit_row("run1", 1, shas[2], "not_applicable"),
        ]
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", rows, self.ctx)

    def test_invalid_status_rejected(self):
        shas = self._shas("run1", (1,))
        bad = _hit_row("run1", 1, shas[1], "bogus")
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", [bad], self.ctx)

    def test_invalid_hit_fields_rejected(self):
        shas = self._shas("run1", (1, 2))
        bad = _hit_row("run1", 1, shas[1], "hit", distance=9,
                       match_sha=shas[2])
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", [bad], self.ctx)

    def test_batch_rollback_on_failure(self):
        shas = self._shas("run1", (1, 2, 3, 4))
        rows = [
            _hit_row("run1", 1, shas[1], "hit", 1, "explicit", shas[2]),
            _hit_row("run1", 2, shas[2], "not_applicable"),
            _hit_row("run1", 3, shas[3], "censored"),
            _hit_row("run1", 4, "f" * 40, "not_applicable"),  # SHA 错误触发回滚
        ]
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", rows, self.ctx)
        # 整批回滚：seq1 未被写入
        self.assertIsNone(self._summary("run1", 1, "lag3_status")[0])

    def test_run_isolation(self):
        # 另一 run，在同库内建独立基线+seq 1
        ctx2 = RunContext("run2", self.db)
        open_run(_spec("run2", self.db))
        self._seed_run("run2", seqs=(1,), ctx=ctx2)
        shas1 = self._shas("run1", (1,))
        shas2 = self._shas("run2", (1,))
        # run2 回填不影响 run1
        save_lag("run2", [_hit_row("run2", 1, shas2[1], "miss")], ctx2)
        self.assertEqual(self._summary("run2", 1, "lag3_status")[0], "miss")
        self.assertIsNone(self._summary("run1", 1, "lag3_status")[0])

    def test_original_fields_unchanged(self):
        shas = self._shas("run1", (1, 2))
        before = self._summary("run1", 1, "S,T,structural_change,source_churn")
        save_lag("run1", [_hit_row("run1", 1, shas[1], "hit",
                                   1, "explicit", shas[2])], self.ctx)
        after = self._summary("run1", 1, "S,T,structural_change,source_churn")
        self.assertEqual(before, after)

    def test_checkpoint_unchanged(self):
        before = read_checkpoint("run1", self.ctx)
        shas = self._shas("run1", (1, 2, 3, 4))
        rows = [_hit_row("run1", s, shas[s], "not_applicable")
                for s in (1, 2, 3, 4)]
        save_lag("run1", rows, self.ctx)
        self.assertEqual(read_checkpoint("run1", self.ctx), before)

    def test_preserve_existing_reason(self):
        # change_summary 初始 reason 大多为 None；手工补一个诊断再确认保留
        shas = self._shas("run1", (1,))
        conn = sqlite3.connect(str(self.db))
        conn.execute("UPDATE change_summary SET reason='sync_den=0' "
                     "WHERE run_id='run1' AND seq=1")
        conn.commit()
        conn.close()
        save_lag("run1", [_hit_row("run1", 1, shas[1], "not_applicable")], self.ctx)
        reason = self._summary("run1", 1, "reason")[0]
        self.assertIn("sync_den=0", reason)
        self.assertIn("[lag3]", reason)


if __name__ == "__main__":
    unittest.main(verbosity=2)
