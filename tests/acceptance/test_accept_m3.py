from unittest import TestCase

from experiments.validation.accept_m3 import score
from experiments.validation.inventory import load, HERE


class Acceptance(TestCase):
    def test_complete_batch_preserves_algorithm_errors(self):
        data = load(HERE/"inventory.json")
        self.assertEqual(score(data, dict(micro=11, full=306)), "pass")
        self.assertEqual(score(data, dict(micro=11)), "pending")
        self.assertEqual(score(data, dict(micro=False, full=306)), "retest")
        data["received_scans"].pop()
        self.assertEqual(score(data, dict(micro=11, full=306)), "pending")
