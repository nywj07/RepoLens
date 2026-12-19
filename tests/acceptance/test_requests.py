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
        self.export = ["export", "--study", "sample", "--repo", "requests", "--out", str(self.root)]

        def export(record, directory):
            from repolens.contracts import COCHANGE_COLUMNS
            self.calls.append("export")
            (directory / "cochange.csv").write_text(",".join(COCHANGE_COLUMNS), encoding="utf-8")
            return ["cochange.csv"]
        self.ports["export"] = export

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


    def test_explicit_trial_export(self):
        self.ports["completed"] = lambda study, repo, n: {"status": "complete", "limit": n}
        self.assertEqual(self.invoke(*self.export, "--limit", "100")[0], 0)
        self.ports["completed"] = lambda *args: {"status": "complete", "limit": 500}
        self.assertEqual(self.invoke(*self.export, "--limit", "100")[0], 1)

    def test_partial_quarter(self):
        from datetime import UTC, datetime
        from repolens.app.bundle import reporting_window
        start = datetime(2023, 1, 1, tzinfo=UTC)
        cut = datetime(2023, 8, 15, tzinfo=UTC)
        spec = dict(start_utc=start.timestamp(), slice_start_utc=cut.timestamp(),
                    partial_history=True)
        self.assertEqual(reporting_window(spec), (cut.replace(day=1), start.replace(month=10)))
        self.assertEqual(reporting_window(dict(start_utc=start.timestamp())), (start, start))

    def test_preflight_rejects_invalid_config(self):
        original = self.cfg.read_text(encoding="utf-8")
        for before, after in (("2026", "2022"), ("cc=10", "cc=-1"), ("tests/", "src/t/"),
                              ("src/", "vendor/"), ("[cochange]", '[cochange]\nmodule_map="missing"')):
            self.cfg.write_text(original.replace(before, after), encoding="utf-8")
            self.assertEqual(self.invoke("run", *self.study)[0], 1)
        self.assertEqual(self.calls, [])


class StudyPipeline(TestCase):
    def test_months_checkpoint_and_lag(self):
        from dataclasses import replace
        from datetime import datetime, UTC
        from tests.acceptance.test_micro_repo import MemoryStore, MicroMiner
        from tests.fixtures.contracts import micro_contract
        from repolens.app.bundle import StudyRun
        from repolens.app.study import load_config
        from repolens.app.preflight import _digest
        from repolens.analysis.cst_features import CST_KEY
        from repolens.analysis.parser import ParserRules

        class Store(MemoryStore):
            def __init__(self):
                super().__init__()
                self.months, self.cache, self.lag = {}, {}, []

            def read_checkpoint(self, run_id):
                return len(self.deltas)-1

            def revision_sha(self, run_id, seq):
                return self.deltas[seq].changes.revision.sha

            def save_cst(self, key, features, status):
                if key in self.cache:
                    raise AssertionError("duplicate parse")
                self.cache[key] = (status, features)

            def get_blob(self, key):
                return self.cache.get(key)

            def snapshot_inputs(self, run_id, seq):
                snap = super().snapshot_inputs(run_id, seq)
                defs = [f for _, features in self.cache.values() for f in features]
                return replace(snap, functions=tuple(
                    replace(item, cst=next((f for f in defs if f.local_key == item.definition.local_key), None))
                    for item in snap.functions))

            def save_month(self, run_id, rows):
                for row in rows:
                    self.months[row["month"]] = row

            def save_lag(self, run_id, rows):
                if len(self.months) != 3:
                    raise AssertionError("premature Lag-3")
                self.lag = rows

        cfg = load_config(Path(__file__).resolve().parents[2] / "configs/study.toml")
        chain = [c.revision.sha for c in micro_contract()]
        spec = dict(run_id=micro_contract()[0].revision.run_id, repo_id="requests",
                    object_format="sha1", baseline_sha=chain[0], tip=chain[-1],
                    start_utc=datetime(2023,1,1,tzinfo=UTC).timestamp(),
                    end_utc=datetime(2023,4,1,tzinfo=UTC).timestamp(),
                    change_count=4, chain_digest=_digest(chain), config_digest=_digest(cfg),
                    cst_key=CST_KEY, parser_key=ParserRules().parser_key)
        store = Store()
        for replay in range(2):
            study = StudyRun(spec, cfg, MicroMiner(), store, store)
            self.assertEqual(study.execute(), spec["run_id"])
            self.assertEqual(len(store.deltas), 5)
            self.assertEqual(len(store.cache), 1)
            self.assertEqual(list(store.months), ["2023-01", "2023-02", "2023-03"])
            self.assertEqual([r["lag3_status"] for r in store.lag],
                             ["hit", "not_applicable", "censored", "not_applicable"])
            data, strata = study.quarterly()
            self.assertEqual(data[0].modifications, 1)
            self.assertEqual(len(strata), 5)
        with self.assertRaisesRegex(ValueError, "frozen"):
            StudyRun(dict(spec, config_digest="other"), cfg, MicroMiner(), store, store)
        with self.assertRaisesRegex(ValueError, "history"):
            StudyRun(dict(spec, chain_digest="other"), cfg, MicroMiner(), store, store).execute()

    def test_exact_export_header(self):
        from repolens.app.bundle import check_export
        from repolens.contracts import COCHANGE_COLUMNS
        root = Path(self.enterContext(TemporaryDirectory()))
        path = root / "cochange.csv"
        path.write_text(",".join(COCHANGE_COLUMNS), encoding="utf-8")
        check_export(root)
        path.write_text(",".join(reversed(COCHANGE_COLUMNS)), encoding="utf-8")
        with self.assertRaises(ValueError):
            check_export(root)


class FrozenRequests(TestCase):
    def test_august_contributions_and_figure(self):
        import csv
        import json

        folder = Path(__file__).resolve().parents[2] / "docs/checkpoints/requests-v2"

        def read(name):
            with (folder / name).open(encoding="utf8", newline="") as stream:
                return [row for row in csv.DictReader(stream) if row["month"] == "2023-08"]

        changes = read("cochange.csv")
        points = {p["label"]: float(p["value"]) for p in read("figures/rates.csv")}
        summary = json.loads((folder/"summary.json").read_bytes())["rates"]["2023-08"]
        for index, prefix in enumerate(("sync", "lag3")):
            n, d = [sum(int(r[prefix + suffix]) for r in changes) for suffix in ("_num", "_den")]
            self.assertEqual([n, d, n/d], summary[index])
            self.assertEqual(points[prefix], n/d)
        self.assertEqual(points, {"sync": 1/3, "lag3": 1/2})
