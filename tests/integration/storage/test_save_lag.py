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

    # ---- 问题一：reason 幂等性 ----

    def _dump_row(self, run, seq):
        """完整导出一行 change_summary 供幂等性对比。"""
        conn = sqlite3.connect(str(self.db))
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT run_id, seq, S, T, lag3_status, lag3_distance, lag3_match_sha, "
            "lag3_mapping_source, matched_module, source_path, test_path, reason "
            "FROM change_summary WHERE run_id=? AND seq=?",
            (run, seq),
        ).fetchone()
        conn.close()
        return dict(row) if row else None

    def test_reason_idempotent_multiple_runs(self):
        """相同复合原因重复回填后，整行数据库记录保持一致。"""
        shas = self._shas("run1", (1, 2, 3))
        reason = "censored+lag3_den=0"
        rows = [
            {"run_id": "run1", "seq": 1, "sha": shas[1], "lag3_status": "censored",
             "lag3_distance": None, "lag3_match_sha": None, "lag3_mapping_source": None,
             "matched_module": None, "source_path": None, "test_path": None,
             "reason": reason},
            {"run_id": "run1", "seq": 2, "sha": shas[2], "lag3_status": "not_applicable"},
            {"run_id": "run1", "seq": 3, "sha": shas[3], "lag3_status": "not_applicable"},
        ]
        save_lag("run1", rows, self.ctx)
        first = self._dump_row("run1", 1)
        reasons_seen = set()
        for _ in range(3):
            save_lag("run1", rows, self.ctx)
            after = self._dump_row("run1", 1)
            # 完整记录必须逐字段相等（不止行数）
            self.assertEqual(first, after)
            reasons_seen.add(after["reason"])
        # 复合原因只保留一份，不叠加成 censored+lag3_den=0+[lag3]+censored+...
        self.assertEqual(after["reason"], "censored+lag3_den=0+[lag3]")
        self.assertEqual(len(reasons_seen), 1)

    def test_reason_idempotent_repairs_legacy_dup(self):
        """若历史数据已带重复 [lag3]，再次回填应修复为单一 [lag3]。"""
        shas = self._shas("run1", (1,))
        conn = sqlite3.connect(str(self.db))
        conn.execute(
            "UPDATE change_summary SET reason='censored+lag3_den=0+[lag3]+[lag3]+[lag3]' "
            "WHERE run_id='run1' AND seq=1",
        )
        conn.commit()
        conn.close()
        rows = _hit_row("run1", 1, shas[1], "censored")
        rows["reason"] = "censored+lag3_den=0"
        save_lag("run1", [rows], self.ctx)
        self.assertEqual(self._summary("run1", 1, "reason")[0],
                         "censored+lag3_den=0+[lag3]")

    def test_reason_none_and_empty(self):
        """reason 为 None 或空串都不出错，且不追加空片段。"""
        shas = self._shas("run1", (1, 2))
        for seq, reason in ((1, None), (2, "")):
            rows = _hit_row("run1", seq, shas[seq], "not_applicable")
            rows["reason"] = reason
            save_lag("run1", [rows], self.ctx)
            self.assertEqual(self._summary("run1", seq, "reason")[0], "[lag3]")

    # ---- 问题二：run_id 一致性 ----

    def test_row_missing_run_id_rejected(self):
        shas = self._shas("run1", (1,))
        bad = _hit_row("run1", 1, shas[1], "not_applicable")
        bad.pop("run_id")
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", [bad], self.ctx)

    def test_row_wrong_run_id_rejected_and_rollback(self):
        shas = self._shas("run1", (1, 2, 3))
        rows = [
            _hit_row("run1", 1, shas[1], "not_applicable"),
            # 第 2 行 run_id 被篡改成别的运行，必须整批拒绝
            _hit_row("run2bogus", 2, shas[2], "not_applicable"),
            _hit_row("run1", 3, shas[3], "not_applicable"),
        ]
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", rows, self.ctx)
        # 整批回滚：seq1 未写入
        self.assertIsNone(self._summary("run1", 1, "lag3_status")[0])
        self.assertIsNone(self._summary("run1", 2, "lag3_status")[0])

    def test_runcontext_run_id_mismatch_rejected(self):
        """ctx.run_id 与 save_lag 的 run_id 参数不一致时拒绝。"""
        shas = self._shas("run1", (1,))
        wrong_ctx = RunContext("run_zzz", self.db)
        rows = [_hit_row("run1", 1, shas[1], "not_applicable")]
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", rows, wrong_ctx)

    def test_mixed_run_rows_rejected(self):
        """同一批里混合两个运行的行，整批拒绝。"""
        # 建 run2
        ctx2 = RunContext("run2", self.db)
        open_run(_spec("run2", self.db))
        self._seed_run("run2", seqs=(1,), ctx=ctx2)
        shas1 = self._shas("run1", (1,))
        shas2 = self._shas("run2", (1,))
        rows = [
            _hit_row("run1", 1, shas1[1], "not_applicable"),
            _hit_row("run2", 1, shas2[1], "not_applicable"),
        ]
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", rows, self.ctx)
        self.assertIsNone(self._summary("run1", 1, "lag3_status")[0])

    # ---- 问题三：命中 SHA 与距离一致性 ----

    def test_hit_wrong_target_sha_rejected(self):
        """C1 声称命中 C3（distance=1 -> 应为 C2），SHA 不符则拒绝。"""
        shas = self._shas("run1", (1, 2, 3))
        bad = _hit_row("run1", 1, shas[1], "hit", 1, "heuristic", shas[3])
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", [bad], self.ctx)
        self.assertIsNone(self._summary("run1", 1, "lag3_status")[0])

    def test_hit_nonexistent_target_seq_rejected(self):
        """distance 指向不存在的目标序号时拒绝。"""
        shas = self._shas("run1", (1, 2, 3, 4))
        # seq 4 distance 3 -> 目标 seq 7 不存在
        bad = _hit_row("run1", 4, shas[4], "hit", 3, "heuristic", "0" * 40)
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", [bad], self.ctx)
        self.assertIsNone(self._summary("run1", 4, "lag3_status")[0])

    def test_hit_correct_target_sha_accepted(self):
        shas = self._shas("run1", (1, 2, 3))
        good = _hit_row("run1", 1, shas[1], "hit", 1, "explicit", shas[2])
        save_lag("run1", [good], self.ctx)
        self.assertEqual(self._summary("run1", 1, "lag3_match_sha")[0], shas[2])

    def test_hit_bad_distance_rolls_back_batch(self):
        """整批中一行距离错误，整批回滚。"""
        shas = self._shas("run1", (1, 2, 3))
        rows = [
            _hit_row("run1", 1, shas[1], "hit", 1, "explicit", shas[2]),
            # 第 2 行：seq2 distance=1 目标是 seq3，但声称匹配 seq4 的 SHA，
            # 造成目标 SHA 不一致，触发整批回滚。
            _hit_row("run1", 2, shas[2], "hit", 1, "heuristic", "f" * 40),
        ]
        with self.assertRaises(WriteConsistencyError):
            save_lag("run1", rows, self.ctx)
        self.assertIsNone(self._summary("run1", 1, "lag3_status")[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
