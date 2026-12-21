from copy import deepcopy
import json
from pathlib import Path
import tomllib
from unittest import TestCase

from experiments.validation.m3_inputs import inspect_inputs, prepare
from repolens.app.study import load_config


class InputPreparation(TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[2]
        base = self.root / "docs/checkpoints"
        self.spec = load_config(self.root / "configs/study.toml")
        self.refs = json.loads((base / "M3-refs.json").read_bytes())
        self.mapping = tomllib.loads((self.root / "configs/module_map.toml").read_text("utf8"))
        self.frozen = json.loads((base / "requests-v2/freeze.json").read_bytes())

    def test_candidates_are_not_approval(self):
        report = inspect_inputs(self.root)
        self.assertEqual(report["status"], "pending")
        self.assertEqual(set(report["candidates"]), {"flask", "click"})
        for repo, item in report["candidates"].items():
            cfg = item["config"]
            self.assertEqual(cfg["repositories"][0]["ref"], self.refs["refs"][repo])
            for key in ("analysis", "cochange", "study", "thresholds"):
                self.assertEqual(cfg[key], self.spec[key])

    def test_common_policy_drift(self):
        for section, key in (("study", "start_utc"), ("thresholds", "cc"),
                             ("analysis", "min_parse_ratio"), ("cochange", "lag_k")):
            cfg = deepcopy(self.spec)
            cfg[section][key] = 0
            with self.assertRaisesRegex(ValueError, "policy"):
                prepare(cfg, self.mapping, self.refs, self.frozen)

    def test_missing_mapping_is_not_empty_override(self):
        del self.mapping["flask"]["source"]
        with self.assertRaisesRegex(ValueError, "flask"):
            prepare(self.spec, self.mapping, self.refs, self.frozen)

    def test_short_reference(self):
        self.refs["refs"]["click"] = "HEAD"
        with self.assertRaisesRegex(ValueError, "click"):
            prepare(self.spec, self.mapping, self.refs, self.frozen)

    def test_parser_changed(self):
        self.frozen["parser_key"] = "other"
        with self.assertRaisesRegex(ValueError, "parser"):
            prepare(self.spec, self.mapping, self.refs, self.frozen)
