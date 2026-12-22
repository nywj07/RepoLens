import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from experiments.validation.inventory import BASE, HERE, c05, load


class InventoryTests(TestCase):
    def test_current_delivery(self):
        samples, delivery, pending = c05(HERE.parent/"cochange", load(BASE/"A07/index.json"))
        saved = load(HERE/"inventory.json")
        self.assertEqual(samples, saved["received_commits"])
        self.assertEqual(delivery, saved["c05"])
        self.assertEqual(len(samples), 30)
        self.assertEqual(len(delivery["files"]), 18)
        self.assertFalse(pending)

    def test_partial_and_duplicate(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        with (HERE.parent/"cochange/audit-m3.csv").open(encoding="utf8", newline="") as f:
            row = next(csv.DictReader(f))
        index = load(BASE/"A07/index.json")
        with (root/"audit-m3.csv").open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
            f.flush()
            samples, _, pending = c05(root, index)
            self.assertEqual(len(samples), 1)
            self.assertIn("C05: missing figures/rq4_sync_rate.png", pending)
            writer.writerow(row)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            c05(root, index)
