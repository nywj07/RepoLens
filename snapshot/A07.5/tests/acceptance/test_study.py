"""Synthetic manifests only. No registration, repository reads or publication."""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from unittest import TestCase

from repolens.app.bundle import validate_bundle
from repolens.app.preflight import _digest
from repolens.app.study import freeze_study, load_config


class StudyComparison(TestCase):
    def setUp(self):
        self.spec = load_config(Path(__file__).resolve().parents[2] / "configs/study.toml")
        study = self.spec["study"]
        self.inputs = []
        for repo in ("requests", "flask", "click"):
            cfg = deepcopy(self.spec)
            cfg["repositories"] = [dict(id=repo, ref="HEAD", source_roots=[f"src/{repo}/"],
                                        test_roots=["tests/"])]
            manifest = dict(repo_id=repo, run_id=_digest(repo), config_digest=_digest(cfg),
                            study_id=study["id"], parser_key="mock-ast", cst_key="mock-cst",
                            limit=None, start_utc=int(datetime.fromisoformat(study["start_utc"]).timestamp()),
                            end_utc=int(datetime.fromisoformat(study["end_utc"]).timestamp()))
            self.inputs.append(dict(manifest=manifest, config=cfg))

    def test_distinct_repositories_and_runs(self):
        frozen = freeze_study(self.spec, self.inputs)
        self.assertEqual(validate_bundle(frozen), [])
        self.assertEqual(len({m["manifest"]["run_id"] for m in frozen["members"]}), 3)
        self.inputs[0]["config"]["thresholds"]["cc"] = 0
        self.assertEqual(validate_bundle(frozen), [])

    def test_manifest_window(self):
        self.inputs[1]["manifest"]["end_utc"] -= 1
        with self.assertRaisesRegex(ValueError, "flask.*end_utc"):
            freeze_study(self.spec, self.inputs)

    def test_rehashed_threshold_or_algorithm(self):
        for section, key, value in (("thresholds", "cc", 11), ("analysis", "matching", "fuzzy"),
                                    ("cochange", "lag_k", 4)):
            with self.subTest(key=key):
                inputs = deepcopy(self.inputs)
                member = inputs[2]
                member["config"][section][key] = value
                member["manifest"]["config_digest"] = _digest(member["config"])
                with self.assertRaisesRegex(ValueError, f"click.*{section}"):
                    freeze_study(self.spec, inputs)

    def test_missing_or_duplicate_repo(self):
        for inputs in (self.inputs[:2], self.inputs[:2] + [self.inputs[0]]):
            with self.assertRaisesRegex(ValueError, "repositories"):
                freeze_study(self.spec, inputs)

    def test_revalidate_after_tampering(self):
        bundle = freeze_study(self.spec, self.inputs)
        m = bundle["members"][1]["manifest"]
        m.update(run_id=self.inputs[0]["manifest"]["run_id"], limit=100,
                 config_digest="stale", parser_key="other")
        errors = " ".join(validate_bundle(bundle))
        for key in ("run_id", "trial", "config_digest", "parser_key"):
            self.assertIn(key, errors)


class PublishedStudy(TestCase):
    def test_published_three_repository_bundle(self):
        import json
        from experiments.validation.audit_m3 import audit

        base = Path(__file__).resolve().parents[2] / "docs/checkpoints"
        expected = json.loads((base/"A07/audit.json").read_bytes())
        for record in expected.values():
            del record["trace"]
        self.assertEqual(audit(base), expected)
