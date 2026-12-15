"""Quarter begins at seq 1, seq 5 belongs to the next quarter."""
import unittest
from repolens.contracts import FunctionEvent

EXPECTED = {"stay": (1, 3), "zero": (), "lost": (), "removed": (1,), "tie": ()}


def events():
    for i, (seq, identity, method, changed) in enumerate([
        (1, "stay", "qualified_name", True),
        (1, "stay", "qualified_name", True),
        (1, "removed", "qualified_name", True),
        (2, "stay", "struct_hash", False),
        (2, "lost", "gap", None),
        (2, "copy", "added", None),
        (3, "stay", "qualified_name", True),
        (3, "tie", "ambiguous", None),
        (4, "removed", "deleted", None),
        (4, "replacement", "added", None),
        (5, "zero", "qualified_name", True),
    ], 1):
        yield FunctionEvent(seq, i, identity, None, None, (), method, 1, changed)


class QuarterInputs(unittest.TestCase):
    def test_hand_count(self):
        seen = {key: set() for key in EXPECTED}
        for event in events():
            if event.seq < 5 and event.structural_change:
                seen[event.lineage_id].add(event.seq)
        self.assertEqual({k: tuple(sorted(v)) for k, v in seen.items()}, EXPECTED)
