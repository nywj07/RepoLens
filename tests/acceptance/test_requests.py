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
