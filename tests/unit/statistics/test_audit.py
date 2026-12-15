"""C05 audit sampling script: deterministic rows, blank verification."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

from repolens.statistics.cochange import CochangeSpec, cochange_rows
from repolens.statistics.mapping import MappingRules

from tests.fixtures.statistics.reader import micro_reader

ROOT = Path(__file__).resolve().parents[3]
AUDIT_PATH = ROOT / "experiments" / "cochange" / "audit.py"

spec = importlib.util.spec_from_file_location("cochange_audit", AUDIT_PATH)
audit_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = cochange_rows(
            micro_reader(),
            CochangeSpec("micro", "requests", MappingRules(roots=("src/pkg/", "tests/"))),
        )

    def test_records_leave_verification_blank(self):
        records = audit_module.audit_records(self.rows, seed=3, n=10)
        self.assertEqual(len(records), 3)
        for record in records:
            self.assertEqual(record["independent_S"], "")
            self.assertEqual(record["independent_T"], "")
            self.assertEqual(record["independent_status"], "")
            self.assertEqual(record["verified"], "")
            self.assertIn(record["stratum"], {"hit", "censored", "not_applicable"})

    def test_write_audit_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.csv"
            records = audit_module.write_audit(self.rows, path, seed=3, n=10)
            self.assertEqual(len(records), 3)
            with path.open(encoding="utf-8", newline="") as stream:
                text = stream.read()
            self.assertTrue(text.startswith(",".join(audit_module.AUDIT_COLUMNS)))
            self.assertIn("independent_S", text)

    def test_sampling_is_deterministic(self):
        first = audit_module.audit_records(self.rows, seed=9, n=10)
        second = audit_module.audit_records(self.rows, seed=9, n=10)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
