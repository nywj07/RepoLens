import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest import TestCase

from experiments.validation.m2 import evaluate


class M2Check(TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[2]
        self.root = Path(self.enterContext(TemporaryDirectory()))
        for folder in ("docs/checkpoints", "experiments/perf", "experiments/cochange"):
            copytree(root / folder, self.root / folder)

    def test_reference(self):
        report = evaluate(self.root)
        self.assertEqual(report["status"], "pass", report)

    def test_missing_then_failed(self):
        (self.root / "experiments/perf/snapshot-2023-01.json").unlink()
        self.assertEqual(evaluate(self.root)["status"], "pending")
        path = self.root / "docs/checkpoints/requests-audit/joint.json"
        evidence = json.loads(path.read_bytes())
        evidence["tests"]["all"][1] = 1
        path.write_text(json.dumps(evidence), encoding="utf8")
        report = evaluate(self.root)
        self.assertEqual(report["status"], "retest")
        self.assertEqual(len(report["issues"]), 2)

    def test_audit_disagreement(self):
        path = self.root / "experiments/cochange/audit.csv"
        path.write_bytes(path.read_bytes().replace(b",match,", b",different,", 1))
        report = evaluate(self.root)
        self.assertEqual(report["status"], "retest")
        self.assertTrue(any("audit seq" in issue for issue in report["issues"]))

    def test_incomplete_sample(self):
        path = self.root / "experiments/cochange/audit.csv"
        path.write_bytes(b"".join(path.read_bytes().splitlines(True)[:-1]))
        self.assertEqual(evaluate(self.root)["status"], "pending")

    def test_figure_drift(self):
        path = self.root / "docs/checkpoints/requests-v2/figures/rates.svg"
        path.write_bytes(b"changed")
        self.assertEqual(evaluate(self.root)["status"], "retest")
