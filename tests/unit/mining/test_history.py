"""B01 单测：验证微型仓库生成、第一父链顺序与文件角色分类。"""

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

from repolens.mining.history import _classify_role, commit_chain

# 复用 fixtures 里的 build.py，避免重复实现生成逻辑。
BASE_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "git"

_BUILD_SPEC = importlib.util.spec_from_file_location(
    "git_build", BASE_DIR / "build.py"
)
_BUILD_MOD = importlib.util.module_from_spec(_BUILD_SPEC)
_BUILD_MOD.__name__ = "git_build"
_BUILD_SPEC.loader.exec_module(_BUILD_MOD)
build_micro_repo = _BUILD_MOD.build_micro_repo


class MicroRepoTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def _git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.repo, capture_output=True, text=True,
        )

    def test_five_commits_in_order(self):
        hashes = build_micro_repo(self.repo)
        self.assertEqual(sorted(hashes), ["B0", "C1", "C2", "C3", "C4"])

        chain = commit_chain(self.repo, hashes["C4"], "sha1")
        self.assertEqual(len(chain), 5)
        self.assertEqual(chain[0]["sha"], hashes["B0"])
        self.assertEqual(chain[4]["sha"], hashes["C4"])

        for prev, cur in zip(chain, chain[1:]):
            self.assertEqual(cur["parents"][0], prev["sha"])

    def test_baseline_has_both_files(self):
        hashes = build_micro_repo(self.repo)
        out = self._git("ls-tree", "-r", "--name-only", hashes["B0"])
        paths = out.stdout.split()
        self.assertIn("src/pkg/calc.py", paths)
        self.assertIn("tests/test_calc.py", paths)

    def test_classify_roles(self):
        self.assertEqual(_classify_role(b"src/pkg/calc.py"), "source")
        self.assertEqual(_classify_role(b"conftest.py"), "support")
        self.assertEqual(_classify_role(b".venv/lib/x.py"), "excluded")


if __name__ == "__main__":
    unittest.main(verbosity=2)
