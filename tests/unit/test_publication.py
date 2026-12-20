"""Check the published full study without a local checkout of Requests."""
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from repolens.app.study import ScopedMiner
from repolens.app.publication import validate


class PublicationTests(unittest.TestCase):
    def test_scoped_roles(self):
        miner = ScopedMiner(SimpleNamespace(ctx=None, read_blob=bytes),
                            dict(source_roots=["src/"], test_roots=["tests/"]),
                            dict(exclude_dirs=["vendor"]))
        self.assertEqual(miner.role("setup.py", "source"), "other")
        self.assertEqual(miner.role("src/a.py", "test"), "source")
        self.assertEqual(miner.role("tests/a.py", "source"), "test")
        self.assertEqual(miner.role("src/vendor/lib.py", "source"), "excluded")
        self.assertIsNone(miner.role(None, None))

    def test_frozen_package(self):
        folder = Path(__file__).resolve().parents[2] / "docs/checkpoints/requests-v2"
        manifest = json.loads((folder / "manifest.json").read_bytes())
        for item in manifest["artifacts"]:
            data = (folder / item["rel_path"]).read_bytes()
            self.assertEqual(sha256(data).hexdigest(), item["sha256"])
        self.assertEqual(manifest["counts"]["cochange"], manifest["change_count"])
        import csv
        bundle = {}
        for key in manifest["counts"]:
            with (folder / (key+".csv")).open(encoding="utf8", newline="") as stream:
                bundle[key] = list(csv.DictReader(stream))
            self.assertEqual(len(bundle[key]), manifest["counts"][key])
        comparison, = bundle["comparison"]
        for prefix in ("sync", "lag3"):
            for suffix in ("num", "den", "rate"):
                key = prefix+"_"+suffix
                comparison[key] = float(comparison[key]) if comparison[key] else None
        rates = validate(folder, bundle)
        self.assertEqual(len(rates), 37)
        self.assertEqual(rates["all"][0][:2], (13, 46))
        self.assertEqual(rates["all"][1][:2], (2, 33))
