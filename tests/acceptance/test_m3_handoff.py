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

    def add_intervals(self):
        for name, record in self.data.items():
            record["root_intervals"] = [
                dict(first=0, last=0, first_sha="1"*40, last_sha="1"*40,
                     root=name+"/", test_root="tests/"),
                dict(first=1, last=2, first_sha="2"*40, last_sha="3"*40,
                     root=f"src/{name}/", test_root="tests/")]

    def test_migration_conflicts(self):
        for field, value in (("first", 0), ("first", 2), ("first", True), ("last", 3),
                             ("root", "src/flask/"), ("test_root", "helpers/"),
                             ("first_sha", "3"*40), ("last_sha", "2"*40)):
            with self.subTest(field=field, value=value):
                self.add_intervals()
                self.data["click"]["root_intervals"][1][field] = value
                report = reconcile(self.root, self.data)
                self.assertEqual(report["status"], "retest")
                self.assertIn("click: root_intervals", report["issues"][0])
                self.assertNotIn("candidate_snapshot", report)

    def test_incomplete_or_missing_interval(self):
        self.add_intervals()
        self.data["click"]["root_intervals"].pop()
        self.assertEqual(reconcile(self.root, self.data)["status"], "retest")
        self.add_intervals()
        del self.data["flask"]["root_intervals"][0]["first_sha"]
        self.assertIn("first_sha", reconcile(self.root, self.data)["missing"][0])

    def test_bad_records(self):
        for key, value in (("id", "flask"), ("change_count", 2.0), ("chain_digest", "bad"),
                           ("start_utc", float(self.data["click"]["start_utc"])),
                           ("history", [None]), ("source_roots", [[]])):
            with self.subTest(key=key):
                records = dict(self.data, click=dict(self.data["click"], **{key: value}))
                self.assertEqual(reconcile(self.root, records)["status"], "retest")
        self.data["flask"]["history"][0]["parent"] = "3"*40
        self.data["unexpected"] = {}
        self.assertEqual(len(reconcile(self.root, self.data)["issues"]), 2)

    def match_reference(self, intervals=False):
        # Synthetic chain interiors. Never treat this fixture as upstream evidence.
        path = self.root / "docs/checkpoints/A07-mapping-reference.json"
        for name, ref in json.loads(path.read_bytes())["repositories"].items():
            record = self.data[name]
            count = ref["change_count"]
            ids = [ref["baseline_sha"]] + [f"{i:040x}" for i in range(1, count)]
            ids.extend([ref["tip"], ref["boundary"], ref["ref"]])
            times = [record["start_utc"]-1] + [record["start_utc"]+i for i in range(count)]
            times.extend([record["end_utc"], record["end_utc"]+1])
            record.update(baseline_sha=ids[0], tip=ids[count],
                          history=[dict(sha=sha, parent=ids[i-1] if i else None, time=times[i])
                                   for i, sha in enumerate(ids)])
            if intervals:
                record["root_intervals"] = [dict(first=0, last=count, first_sha=ids[0],
                                                  last_sha=ids[count], root=ref["root"],
                                                  test_root="tests/")]

    def test_mapping_root_conflict(self):
        from experiments.validation.m3_inputs import compare_mapping
        self.match_reference(intervals=True)
        self.data["click"]["root_intervals"][0]["root"] = "click/"
        result = compare_mapping(self.root, reconcile(self.root, self.data))
        self.assertIn("root differs", result["issues"][0])
        self.assertNotIn("candidate_snapshot", result)

    def test_cli_snapshot_lifecycle(self):
        from contextlib import chdir, redirect_stdout
        from io import StringIO
        from tempfile import TemporaryDirectory
        from experiments.validation.m3_inputs import main

        temp = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(chdir(self.root))
        evidence, snapshot = temp/"input.json", temp/"snapshot.json"

        def run(code):
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(main(["--evidence", str(evidence), "--snapshot", str(snapshot)]), code)
            return json.loads(output.getvalue())

        evidence.write_text('{"click": {}, "click": {}}', encoding="utf8")
        self.assertIn("duplicate", run(1)["issues"][0])
        evidence.write_text(json.dumps(self.data), encoding="utf8")
        self.assertIn("C05.2", run(1)["issues"][0])
        self.assertFalse(snapshot.exists())
        self.match_reference()
        evidence.write_text(json.dumps(self.data), encoding="utf8")
        self.assertEqual(len(run(2)["missing"]), 2)
        self.assertFalse(snapshot.exists())
        self.match_reference(intervals=True)
        evidence.write_text(json.dumps(self.data), encoding="utf8")
        self.assertEqual(run(2)["snapshot_file"], "created")
        original = snapshot.read_bytes()
        self.assertEqual(run(2)["snapshot_file"], "verified")
        self.data["click"]["history"][2]["time"] -= 1
        evidence.write_text(json.dumps(self.data), encoding="utf8")
        self.assertEqual(run(1)["status"], "retest")
        self.assertEqual(snapshot.read_bytes(), original)
        snapshot.write_bytes(b"{}")
        self.assertEqual(run(1)["status"], "retest")
        self.assertEqual(snapshot.read_bytes(), b"{}")
