"""B05.5 test_bench：三档冷/热计时与全扫一致性核对（基于 B01 微仓）。

GUIDE_B：先用 B01 的小仓库编写计时器、缓存隔离和全树重扫脚本，先跑本
test_bench.py，真实 Requests 命令在 A06 基准包后手动补充。本测试用真实
临时 Git 仓库 + 真实临时 SQLite，不依赖 Requests，也不当热跑。
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_BASE = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "git"
_BLD = "git_build"

_spec = importlib.util.spec_from_file_location(_BLD, _BASE / "build.py")
_mod = importlib.util.module_from_spec(_spec)
_mod.__name__ = _BLD
_spec.loader.exec_module(_mod)
build_micro_repo = _mod.build_micro_repo

# 复用实验脚本的纯函数（scan_tree）
_FS = Path(__file__).resolve().parents[3] / "experiments" / "perf" / "full_scan.py"
spec_fs = importlib.util.spec_from_file_location("full_scan", _FS)
mod_fs = importlib.util.module_from_spec(spec_fs)
spec_fs.loader.exec_module(mod_fs)
scan_tree = mod_fs.scan_tree

# 复用 verify.py 的快照对照纯函数（compare_snapshot）
_VER = Path(__file__).resolve().parents[3] / "experiments" / "perf" / "verify.py"
spec_ver = importlib.util.spec_from_file_location("verify", _VER)
mod_ver = importlib.util.module_from_spec(spec_ver)
spec_ver.loader.exec_module(mod_ver)
compare_snapshot = mod_ver.compare_snapshot


class BenchTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name) / "micro"
        self.hashes = build_micro_repo(str(self.repo))
        self.db = Path(self._tmp.name) / "bench.sqlite"

    def tearDown(self):
        self._tmp.cleanup()

    def test_full_scan_matches_git_tree(self):
        """全扫源文件数与 git ls-tree 的生产 .py 文件数一致（不用区间挑文件）。"""
        tip = self.hashes["C4"]
        stat = scan_tree(str(self.repo), tip)
        # 微仓有 2 个 .py：src/pkg/calc.py + tests/test_calc.py，均非排除目录
        self.assertEqual(stat["source_files"], 2)
        self.assertEqual(stat["parsed_files"], 2)
        self.assertIsNotNone(stat["parse_ratio"])
        self.assertGreaterEqual(stat["functions"], 2)

    def test_full_scan_stable_across_runs(self):
        """同一版本两次全扫结果一致（可复现）。"""
        tip = self.hashes["C4"]
        a = scan_tree(str(self.repo), tip)
        b = scan_tree(str(self.repo), tip)
        self.assertEqual(a, b)

    def test_full_scan_cold_missing_db_returns_zero(self):
        """数据库还不存在时，库体积按 0 处理，不报错。"""
        from experiments.perf.timing import db_size_mb
        self.assertEqual(db_size_mb(self.db), 0.0)

    def test_lag_blanket_full_scan_baseline_b0(self):
        """基线 B0 也应能独立全扫。"""
        stat = scan_tree(str(self.repo), self.hashes["B0"])
        self.assertEqual(stat["source_files"], 2)

    def test_compare_snapshot_roots_scope(self):
        """独立全扫用 source 根口径，只统计落在根下的文件。"""
        tip = self.hashes["C4"]
        stat = scan_tree(str(self.repo), tip, roots=["src/pkg/"])
        # src/pkg/calc.py 在生产根下；tests/test_calc.py 不在 -> 只 1 个 source 文件
        self.assertEqual(stat["source_files"], 1)
        # 同一版本全树口径包含 tests/test_calc.py -> 2 个
        self.assertEqual(scan_tree(str(self.repo), tip)["source_files"], 2)



    def test_equal_counts_cannot_hide_replaced_file(self):
        tree = {("file", "new.py"): 1, ("function", "a.py", "f", 1): 2}
        saved = {("file", "old.py"): 1, ("function", "a.py", "f", 1): 3}
        diff = mod_ver.differences(tree, saved)
        self.assertEqual(diff["only_tree"], [("file", "new.py")])
        self.assertEqual(diff["only_db"], [("file", "old.py")])
        self.assertEqual(len(diff["same_key_diff"]), 1)
        self.assertFalse(any(mod_ver.differences(tree, tree).values()))

    def test_uncached_function_features(self):
        details = {}
        scan = scan_tree(self.repo, self.hashes["C4"], roots=["src/"], details=details)
        self.assertEqual(scan["aligned"], 1)
        key = ("function", "src/pkg/calc.py", "subtotal", 1)
        self.assertEqual(details[key][2], 3)
        self.assertTrue(details[key][-1][0])

    def test_serialized_cache_keeps_lexical_metadata(self):
        from dataclasses import asdict
        from experiments.perf.worker import restore
        from repolens.analysis.parser import parse_blob
        from repolens.contracts import BlobInput
        for source in (b"class A:\n @staticmethod\n def f(x): return x", b"def :"):
            result = parse_blob(BlobInput("sha1", "1"*40, source))
            self.assertEqual(restore(json.loads(json.dumps(asdict(result)))), result)

    def test_csv_comparison_ignores_only_run_id(self):
        from experiments.perf.bench import normalized
        def read(run, value):
            path = Path(self._tmp.name)/"sample.csv"
            path.write_text(f"run_id,value\n{run},{value}\n", encoding="utf8")
            return normalized(path)
        self.assertEqual(read("cold", 1), read("warm", 1))
        self.assertNotEqual(read("cold", 1), read("warm", 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
