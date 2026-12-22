"""C·25 static checks on the independent A08 link-evaluation recheck."""

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "experiments" / "cochange" / "a08_recheck.py"
RESULT = ROOT / "experiments" / "cochange" / "a08-recheck.json"


class RecheckTests(unittest.TestCase):
    def test_output_matches_a08_report(self):
        data = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertTrue(data["all_match"])
        self.assertTrue(all(data["checks"].values()))
        summary = data["summary"]
        self.assertEqual(
            (summary["tp"], summary["fp"], summary["fn"], summary["exact"]), (27, 0, 3, 27)
        )
        self.assertEqual(summary["decided"], 30)
        self.assertEqual(summary["undecidable"], 0)
        self.assertAlmostEqual(summary["accuracy"], 0.9)
        self.assertAlmostEqual(summary["precision"], 1.0)
        self.assertAlmostEqual(summary["recall"], 0.9)
        self.assertAlmostEqual(summary["f1"], 2 * 27 / (2 * 27 + 3))
        self.assertEqual((data["abstain"], data["eligible"], data["no_candidates"]), (2, 32, 2))
        self.assertAlmostEqual(data["abstention_rate"], 2 / 32)

    def test_script_recomputes_from_frozen_inputs(self):
        spec = importlib.util.spec_from_file_location("a08_recheck", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.recompute()
        self.assertTrue(result["all_match"])
        self.assertEqual(result["summary"]["exact"], 27)


if __name__ == "__main__":
    unittest.main()
