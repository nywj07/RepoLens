"""B01 单测：五版微仓、第一父链、文件角色、真实 iter_changes 采集。"""

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

from repolens.contracts import BlobInput, Revision
from repolens.mining.history import (
    MinerImpl, PreflightError, RunContext, _classify_role, bucket_times,
    commit_chain,
)

BASE_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "git"
_SPEC = importlib.util.spec_from_file_location("git_build", BASE_DIR / "build.py")
_BUILD = importlib.util.module_from_spec(_SPEC)
_BUILD.__name__ = "git_build"
_SPEC.loader.exec_module(_BUILD)
build_micro_repo = _BUILD.build_micro_repo


class MicroRepoTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.hashes = build_micro_repo(str(self.repo))
        self.ctx = RunContext(repo_path=self.repo, object_format="sha1")
        self.miner = MinerImpl(self.ctx)

    def tearDown(self):
        self._tmp.cleanup()

    def test_five_commits_in_order(self):
        self.assertEqual(sorted(self.hashes), ["B0", "C1", "C2", "C3", "C4"])
        chain = commit_chain(self.repo, self.hashes["C4"], "sha1")
        self.assertEqual(len(chain), 5)
        for prev, cur in zip(chain, chain[1:]):
            self.assertEqual(cur["parents"][0], prev["sha"])

    def test_revision_has_utc_datetime(self):
        chain = commit_chain(self.repo, self.hashes["C4"], "sha1")
        bucket_times(chain)
        revs = [
            Revision(
                run_id="r", seq=i, sha=rec["sha"],
                first_parent=rec["parents"][0] if rec["parents"] else None,
                parent_count=len(rec["parents"]),
                committed_at=rec["committed_at"], bucket_time=rec["bucket_time"],
                is_baseline=(i == 0),
            )
            for i, rec in enumerate(chain)
        ]
        for rev in revs:
            self.assertEqual(rev.committed_at.utcoffset().total_seconds(), 0)
            self.assertEqual(rev.bucket_time.utcoffset().total_seconds(), 0)
            self.assertEqual(len(rev.sha), 40)

    def test_iter_changes_real(self):
        changes = list(self.miner.iter_changes({
            "run_id": "r", "tip": self.hashes["C4"],
        }))
        self.assertEqual(len(changes), 5)
        self.assertTrue(changes[0].revision.is_baseline)
        # 基线 = 2 个文件
        self.assertEqual(len(changes[0].files), 2)
        # C1：仅改生产源码
        self.assertEqual(len(changes[1].files), 1)
        # C2：改名并改测试，2 个文件
        self.assertEqual(len(changes[2].files), 2)
        # 第一父链衔接
        for prev, cur in zip(changes, changes[1:]):
            self.assertEqual(cur.revision.first_parent, prev.revision.sha)

    def test_read_blob(self):
        # 从基线文件变化里取一个真实 blob oid（而非 commit SHA）再读
        changes = list(self.miner.iter_changes({
            "run_id": "r", "tip": self.hashes["C4"],
        }))
        baseline = changes[0]
        blob_oid = baseline.files[0].new_oid
        self.assertIsNotNone(blob_oid)
        blob = self.miner.read_blob(blob_oid)
        self.assertIsInstance(blob, BlobInput)
        self.assertIn(b"def total", blob.raw)

    def test_classify_roles(self):
        self.assertEqual(_classify_role("src/pkg/calc.py"), "source")
        self.assertEqual(_classify_role("tests/test_calc.py"), "test")
        self.assertEqual(_classify_role("conftest.py"), "support")
        self.assertEqual(_classify_role(".venv/lib/x.py"), "excluded")


class BucketTest(unittest.TestCase):
    def test_cumulative_max(self):
        from datetime import datetime, timezone
        t = lambda s: datetime.fromtimestamp(s, timezone.utc)
        chain = [
            {"committed_at": t(90)}, {"committed_at": t(110)},
            {"committed_at": t(105)}, {"committed_at": t(120)},
            {"committed_at": t(130)},
        ]
        bucket_times(chain)
        self.assertEqual(
            [c["bucket_time"] for c in chain],
            [t(90), t(110), t(110), t(120), t(130)],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
