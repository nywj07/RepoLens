"""Exercise real Git preflight in-process with an isolated five-revision history."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from repolens.app.preflight import preflight, register
from repolens.app.study import load_config, run_paths
from tests.fixtures.git.build import build_micro_repo


class RealPreflight(TestCase):
    def setUp(self):
        self.cfg = load_config(Path(__file__).resolve().parents[2]/"configs/study.toml")
        self.cfg["study"]["end_utc"] = "2023-01-04T12:00:00Z"
        self.repo = self.cfg["repositories"][0]
        self.repo.update(id="micro", source_roots=["src/pkg/"])
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.ids = build_micro_repo(str(self.root/"upstream"))
        self.enterContext(chdir(self.root))
        register("micro", self.root/"upstream")

    def freeze(self, limit=None, name=None):
        paths = run_paths(self.root, "demo", "micro", limit)
        return preflight((self.cfg, self.repo, paths, limit), experiment_id=name)

    def test_boundary_replay_and_drift(self):
        result = self.freeze()
        self.assertEqual(result["baseline_sha"], self.ids["B0"])
        self.assertEqual(result["tip"], self.ids["C3"])
        self.assertEqual(result["change_count"], 3)
        self.assertEqual(self.freeze(), result)
        self.cfg["thresholds"]["cc"] += 1
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.freeze()

    def test_partial_and_full_trials(self):
        partial = self.freeze(1, "one")
        self.assertTrue(partial["partial_history"])
        self.assertEqual(partial["baseline_sha"], self.ids["C2"])
        self.assertFalse(self.freeze(10, "all")["partial_history"])
        with self.assertRaisesRegex(ValueError, "experiment"):
            self.freeze(2, "../bad")

    def test_invalid_inputs(self):
        with self.assertRaisesRegex(ValueError, "independent"):
            register("bad", self.root/"upstream"/"tests")
        self.repo["test_roots"] = ["absent/"]
        with self.assertRaisesRegex(ValueError, "test_roots"):
            self.freeze()
        self.cfg["study"]["end_utc"] = "2026-01-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "end coverage"):
            self.freeze()
        self.cfg["analysis"]["matching"] = "other"
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.freeze()
