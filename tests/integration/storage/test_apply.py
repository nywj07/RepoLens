"""B02 集成测试：验证迁移、重复写入保护与原子写入。"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from repolens.contracts import ChangeSet, FileChange, Revision
from repolens.storage.writer import (
    WriteConsistencyError,
    apply_revision,
    open_run,
    read_checkpoint,
)

REPO = {"repo_id": "r", "study_id": "s", "run_id": "run1",
        "upstream_url": "demo", "repo_path": "local",
        "object_format": "sha1", "tip_sha": "c4", "baseline_sha": "b0",
        "start_utc": 100, "end_utc": 200, "config": {"k": "v"}}


def _revision(seq, sha, baseline=False):
    return Revision(
        run_id="run1", seq=seq, sha=sha,
        first_parent=None if baseline else f"parent{seq}",
        parent_count=0 if baseline else 1,
        committed_at=100 + seq, bucket_time=100 + seq,
        is_baseline=baseline,
    )


class ApplyTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test.db"
        self.spec = dict(REPO, db_path=str(self.db_path))
        open_run(self.spec)

    def tearDown(self):
        self._tmp.cleanup()

    def test_migration_has_14_tables(self):
        conn = sqlite3.connect(str(self.db_path))
        n = conn.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        self.assertEqual(n, 14)
        conn.close()

    def test_baseline_and_increment_write(self):
        # 基线：两个文件
        baseline = ChangeSet(revision=_revision(0, "b0", baseline=True), files=[
            FileChange(0, "A", None, "src/pkg/calc.py", None, "a1",
                       None, "source", None, None, None, False),
            FileChange(1, "A", None, "tests/test_calc.py", None, "t1",
                       None, "test", None, None, None, False),
        ])
        apply_revision("run1", self.db_path, baseline)

        # C1：只改生产文件
        c1 = ChangeSet(revision=_revision(1, "c1"), files=[
            FileChange(0, "M", "src/pkg/calc.py", "src/pkg/calc.py", "a1", "a2",
                       "source", "source", None, None, None, False),
        ])
        apply_revision("run1", self.db_path, c1)

        self.assertEqual(read_checkpoint("run1", self.db_path), 1)
        conn = sqlite3.connect(str(self.db_path))
        revs = conn.execute(
            "SELECT seq, sha, is_baseline FROM revisions ORDER BY seq"
        ).fetchall()
        self.assertEqual(revs, [(0, "b0", 1), (1, "c1", 0)])
        # 未改的测试文件仍应有一条"活着"的区间
        live = conn.execute(
            "SELECT path FROM file_intervals WHERE end_seq IS NULL "
            "AND run_id='run1' ORDER BY path"
        ).fetchall()
        self.assertEqual([p for (p,) in live],
                        ["src/pkg/calc.py", "tests/test_calc.py"])
        conn.close()

    def test_same_seq_same_sha_is_idempotent(self):
        baseline = ChangeSet(revision=_revision(0, "b0", baseline=True), files=[])
        apply_revision("run1", self.db_path, baseline)
        apply_revision("run1", self.db_path, baseline)  # 再跑一次无副作用
        conn = sqlite3.connect(str(self.db_path))
        n = conn.execute("SELECT count(*) FROM revisions").fetchone()[0]
        self.assertEqual(n, 1)
        conn.close()

    def test_same_seq_diff_sha_rejected(self):
        baseline = ChangeSet(revision=_revision(0, "b0", baseline=True), files=[])
        apply_revision("run1", self.db_path, baseline)
        clash = ChangeSet(revision=_revision(0, "WRONG", baseline=True), files=[])
        with self.assertRaises(WriteConsistencyError):
            apply_revision("run1", self.db_path, clash)

    def test_skip_sequence_rejected(self):
        # 直接写序号 1，跳过 0，应报错
        c1 = ChangeSet(revision=_revision(1, "c1"), files=[])
        with self.assertRaises(WriteConsistencyError):
            apply_revision("run1", self.db_path, c1)

    def test_failure_rolls_back_checkpoint(self):
        baseline = ChangeSet(revision=_revision(0, "b0", baseline=True), files=[
            FileChange(0, "A", None, "src/pkg/calc.py", None, "a1",
                       None, "source", None, None, None, False),
        ])
        apply_revision("run1", self.db_path, baseline)
        # 构造会失败的同序号不同哈希，应保持检查点在 0
        clash = ChangeSet(revision=_revision(0, "WRONG", baseline=True), files=[])
        with self.assertRaises(WriteConsistencyError):
            apply_revision("run1", self.db_path, clash)
        self.assertEqual(read_checkpoint("run1", self.db_path), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
