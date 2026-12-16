"""Exercise the CLI study ports against a non-root baseline and real SQLite."""
from contextlib import chdir
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest

from tests.fixtures.git.build import build_micro_repo
from repolens.app.study import load_config
from repolens.app.preflight import _digest
from repolens.app.bundle import run
from repolens.analysis.parser import ParserRules
from repolens.analysis.cst_features import CST_KEY
from repolens.storage.study import study_ports


class StudyPortsTests(unittest.TestCase):
    def test_window_and_replay(self):
        cfg = load_config(Path(__file__).resolve().parents[3] / "configs/study.toml")
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            repo = Path(tmp) / "repo"
            ids = build_micro_repo(str(repo))
            registry = Path(".repolens/registry")
            registry.mkdir(parents=True)
            (registry / "requests.txt").write_text(str(repo), encoding="utf8")
            ports = study_ports()
            chain = [ids[k] for k in ("B0", "C1", "C2", "C3", "C4")]
            spec = dict(repo_id="requests", run_id="window", object_format="sha1",
                        baseline_sha=ids["B0"], tip=ids["C4"], db_path=Path(tmp)/"data.db",
                        config=cfg, config_digest=_digest(cfg), parser_key=ParserRules().parser_key,
                        cst_key=CST_KEY, start_utc=1672531200, end_utc=1680307200,
                        chain_digest=_digest(chain), change_count=4, **ports)
            miner = spec["miner"] = ports["git"](spec)
            tail = list(miner.iter_changes(dict(spec, baseline_sha=ids["C2"])))
            self.assertEqual([c.revision.sha for c in tail], chain[2:])
            self.assertTrue(all(f.added is not None for c in tail[1:] for f in c.files))
            for _ in range(2):
                self.assertEqual(run(spec), "window")
            _, reader = ports["open_run"](spec)
            for seq in range(5):
                snapshot = reader.snapshot_inputs("window", seq)
                fn, = [f for f in snapshot.functions if f.role == "source"]
                self.assertEqual(fn.definition.qualified_name, "total" if seq < 2 else "subtotal")
                self.assertEqual(fn.definition.cc, 1 if seq < 3 else 3)
            self.assertIs(reader.changes("window")[2].facts.structural_change, True)
            with sqlite3.connect(spec["db_path"]) as db:
                self.assertEqual(db.execute("select count(*) from revisions").fetchone(), (5,))
                self.assertEqual(db.execute("select count(*) from snapshots").fetchone(), (3,))
                self.assertEqual(db.execute("select status from analysis_runs").fetchone(), ("complete",))
            db.close()
            from repolens.storage import writer
            ctx = writer.RunContext("window", spec["db_path"])
            with self.assertRaises(writer.WriteConsistencyError):
                writer.finish_run(ctx, 5)
            item = dict(rel_path="tables/a.csv", kind="csv", sha256="a"*64)
            with self.assertRaises(ValueError):
                writer.register_artifacts("study", [item, dict(item, rel_path="../b")], ctx=ctx)
            with sqlite3.connect(ctx.db_path) as db:
                self.assertEqual(db.execute("select count(*) from artifacts").fetchone(), (0,))
            db.close()
            for _ in range(2):
                writer.register_artifacts("study", [item], ctx=ctx)
            with self.assertRaises(writer.WriteConsistencyError):
                writer.register_artifacts("study", [dict(item, sha256="b"*64)], ctx=ctx)
            (repo / "new.py").write_text("x = 1\n", encoding="utf8")
            (repo / "src/pkg/calc.py").unlink()
            for args in (["add", "-A"], ["-c", "user.name=Fixture", "-c", "user.email=test@example.org",
                                        "commit", "-m", "add and delete"]):
                subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
            latest = list(miner.iter_changes(dict(spec, tip="HEAD")))[-1]
            self.assertEqual({f.kind for f in latest.files}, {"A", "D"})
