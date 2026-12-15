"""Isolated study inputs. No network or real project data required."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from repolens.app.study import require_ports, run_paths


class StudyInputs(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory(prefix="研究 试跑 ")))
        self.full = run_paths(self.root, "study", "requests")
        self.trial = run_paths(self.root, "study", "requests", 100)

    def test_no_shared_outputs(self):
        for paths in (self.full, self.trial):
            paths.output.mkdir(parents=True)
        self.trial.database.touch()
        (self.trial.output / "sample.csv").touch()
        self.assertFalse(self.full.database.exists())
        self.assertEqual(list(self.full.output.iterdir()), [])
        self.assertNotEqual(self.trial, run_paths(self.root, "study", "requests", 500))

    def test_invalid_inputs_never_create_files(self):
        for limit in (0, -1, False, 1.5):
            with self.assertRaises(ValueError):
                run_paths(self.root, "s", "requests", limit)
        with self.assertRaises(ValueError):
            run_paths(self.root, "s", "../requests")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_identify_missing_ports_before_calling_any(self):
        git = Mock()
        with self.assertRaisesRegex(RuntimeError, "reader, export"):
            require_ports({"git": git, "reader": None}, "git", "reader", "export")
        git.assert_not_called()


class CommandTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.cfg = self.root / "study.toml"
        self.cfg.write_text("""[study]
id="sample"
start_utc="2023-01-01T00:00:00Z"
end_utc="2026-01-01T00:00:00Z"
history="first_parent"
timezone="UTC"
snapshot="month_end"
[thresholds]
sloc=50
cc=10
params=5
depth=4
[analysis]
exclude_dirs=["vendor"]
[cochange]
[[repositories]]
id="requests"
source_roots=["src/"]
test_roots=["tests/"]
""", encoding="utf-8")
        self.calls = []
        self.ports = {}
        for name in ("register", "preflight", "git", "store", "reader", "statistics",
                     "finish", "completed", "export"):
            self.ports[name] = lambda *args, key=name: self.calls.append(key) or (
                {"status":"complete"} if key == "completed" else key)
        self.study = ["--config", str(self.cfg), "--repo", "requests"]
        self.export = ["export", "--study", "sample", "--repo", "requests", "--out", "out"]

    def invoke(self, *args):
        from contextlib import redirect_stderr, redirect_stdout
        from io import StringIO
        from repolens.cli import main
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()) as err:
            code = main(args, ports=self.ports)
        return code, err.getvalue()

    def test_order(self):
        for args in (["register", "requests", str(self.root)], ["preflight", *self.study],
                     ["run", *self.study], self.export):
            self.assertEqual(self.invoke(*args), (0, ""))
        self.assertEqual(self.calls, ["register", "preflight", "preflight", "git", "store",
                                      "reader", "statistics", "finish", "completed", "export"])

    def test_no_partial_side_effects(self):
        del self.ports["reader"]
        self.assertIn("reader", self.invoke("run", *self.study)[1])
        self.assertEqual(self.calls, [])

    def test_block_trials_or_checkpoints(self):
        for record in ({"status":"running"}, {"status":"complete", "limit":100}):
            self.ports["completed"] = lambda *args: record
            self.assertEqual(self.invoke(*self.export)[0], 1)
        self.assertEqual(self.calls, [])

    def test_preflight_rejects_invalid_config(self):
        original = self.cfg.read_text(encoding="utf-8")
        for before, after in (("2026", "2022"), ("cc=10", "cc=-1"), ("tests/", "src/t/"),
                              ("src/", "vendor/"), ("[cochange]", '[cochange]\nmodule_map="missing"')):
            self.cfg.write_text(original.replace(before, after), encoding="utf-8")
            self.assertEqual(self.invoke("run", *self.study)[0], 1)
        self.assertEqual(self.calls, [])
