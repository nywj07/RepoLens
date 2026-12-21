import json
from pathlib import Path
from unittest import TestCase

from experiments.validation.m3_inputs import inspect_inputs, reconcile


class Handoff(TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[2]
        frozen = json.loads((self.root / "docs/checkpoints/requests-v2/freeze.json").read_bytes())
        start, end = frozen["start_utc"], frozen["end_utc"]
        self.data = {}
        for name, item in inspect_inputs(self.root)["candidates"].items():
            repo, = item["config"]["repositories"]
            ids = ["1"*40, "2"*40, "3"*40, "4"*40, repo["ref"]]
            times = [start-1, start, start-10, end, end-10]
            history = [dict(sha=sha, parent=ids[i-1] if i else None, time=times[i])
                       for i, sha in enumerate(ids)]
            self.data[name] = dict(repo, history=history, status="pass", baseline_sha=ids[0],
                                   tip=ids[2], start_utc=start, end_utc=end)

    def test_half_open_and_clock_reversal(self):
        result = reconcile(self.root, self.data)
        self.assertEqual(result["status"], "pending")
        self.assertEqual(result["candidate_snapshot"]["click"]["change_count"], 2)
        self.assertEqual(result["snapshot_digest"], reconcile(self.root, self.data)["snapshot_digest"])

    def test_missing_input(self):
        del self.data["click"]
        result = reconcile(self.root, self.data)
        self.assertTrue(result["missing"])
        self.assertNotIn("candidate_snapshot", result)

    def test_gaps_and_disagreements(self):
        self.data["flask"]["history"][2]["parent"] = "0"*40
        self.data["click"]["tip"] = "4"*40
        result = reconcile(self.root, self.data)
        self.assertEqual(len(result["issues"]), 2)
        self.assertNotIn("candidate_snapshot", result)

    def test_narrowed_root(self):
        self.data["click"]["source_roots"] = ["src/click/"]
        cfg = reconcile(self.root, self.data)["candidate_snapshot"]["click"]["config"]
        self.assertEqual(cfg["repositories"][0]["source_roots"], ["src/click/"])

    def test_missing_boundaries(self):
        record = self.data["flask"]
        record["history"].pop(0)
        self.assertIn("baseline", reconcile(self.root, self.data)["issues"][0])
        self.data["click"]["history"][-2]["time"] -= 1
        self.assertEqual(len(reconcile(self.root, self.data)["issues"]), 2)

    def test_drift(self):
        for key, value in (("ref", "other"), ("source_roots", []), ("start_utc", 0),
                           ("candidate_digest", "stale"), ("status", "conflict"),
                           ("baseline_sha", "bad"), ("history", None)):
            with self.subTest(key=key):
                records = dict(self.data, click=dict(self.data["click"], **{key: value}))
                self.assertEqual(reconcile(self.root, records)["status"], "retest")
