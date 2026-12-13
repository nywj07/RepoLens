"""Independent checks for the in-memory A01.3 inputs and hand-counted answers."""

import ast
from datetime import UTC, datetime, timedelta
import hashlib
import unittest

from tests.fixtures.contracts import micro_contract
from tests.fixtures.contracts.micro import EXPECTED, micro_blobs


class MicroContractTests(unittest.TestCase):
    def setUp(self):
        self.history = micro_contract()
        self.blobs = micro_blobs()

    def test_chain(self):
        self.assertEqual(len(self.history), 5)
        self.assertEqual(self.history, micro_contract())
        self.assertEqual(len({c.revision.sha for c in self.history}), 5)
        parent = None
        for seq, change in enumerate(self.history):
            rev = change.revision
            self.assertEqual(rev.seq, seq)
            self.assertIs(rev.is_baseline, seq == 0)
            self.assertEqual(rev.first_parent, parent)
            self.assertEqual(rev.parent_count, int(seq != 0))
            self.assertEqual(rev.run_id, self.history[0].revision.run_id)
            self.assertEqual(rev.committed_at, datetime(2022, 12, 31, tzinfo=UTC) + timedelta(days=seq))
            self.assertEqual(rev.bucket_time, rev.committed_at)
            parent = rev.sha

    def test_replay_and_blob_ids(self):
        active = {}
        for change, row in zip(self.history, EXPECTED, strict=True):
            roles = []
            for file in change.files:
                roles.append(file.new_role)
                self.assertEqual(file.kind, "A" if change.revision.is_baseline else "M")
                self.assertEqual(file.old_oid, active.get(file.new_path))
                self.assertNotEqual(file.old_oid, file.new_oid)
                blob = self.blobs[file.new_oid]
                raw = blob.raw
                header = b"blob %d\0" % len(raw)
                self.assertEqual(hashlib.sha1(header + raw).hexdigest(), file.new_oid)
                self.assertEqual(blob.blob_oid, file.new_oid)
                ast.parse(raw)
                before = self.blobs[file.old_oid].raw.splitlines() if file.old_oid else []
                self.assertEqual(len(raw.splitlines()) - len(before), file.added - file.deleted)
                active[file.new_path] = file.new_oid
            self.assertEqual(set(active), {"src/pkg/calc.py", "tests/test_calc.py"})
            if change.revision.is_baseline:
                self.assertIsNone(row.S)
                self.assertIsNone(row.T)
            else:
                self.assertIs(row.S, "source" in roles)
                self.assertIs(row.T, "test" in roles)

    def test_source_changes(self):
        def source(seq):
            return self.blobs[self.history[seq].files[0].new_oid].raw

        self.assertNotEqual(source(0), source(1))
        self.assertEqual(ast.dump(ast.parse(source(0))), ast.dump(ast.parse(source(1))))
        self.assertEqual(source(1).replace(b"total(", b"subtotal("), source(2))
        self.assertEqual(len(self.history[4].files), 1)
        for seq, row in enumerate(EXPECTED):
            fn = ast.parse(source(min(seq, 3))).body[0]
            self.assertEqual(fn.name, row.name)
            self.assertEqual(1 + sum(isinstance(n, ast.If) for n in ast.walk(fn)), row.cc)
            self.assertEqual(row.identity, "F1")
        self.assertIsNone(EXPECTED[0].structural_change)
        self.assertIs(EXPECTED[2].structural_change, False)
        self.assertEqual([r.label for r in EXPECTED if r.structural_change], ["C3"])

    def test_reference_counts(self):
        rows = EXPECTED[1:]
        self.assertEqual([r.label for r in EXPECTED], ["B0", "C1", "C2", "C3", "C4"])
        for attr, expected in (("S", (1, 3)), ("structural_change", (0, 1))):
            selected = [r for r in rows if getattr(r, attr)]
            self.assertEqual((sum(r.T for r in selected), len(selected)), expected)
        self.assertEqual([r.lag3_status for r in rows],
                         ["hit", "not_applicable", "censored", "not_applicable"])
        self.assertEqual((rows[0].distance, rows[0].match, rows[0].source), (1, "C2", "heuristic"))
        for row in rows[1:]:
            self.assertEqual((row.distance, row.match, row.source), (None, None, None))
        self.assertEqual(sum(r.lag3_status == "hit" for r in rows), 1)
        self.assertEqual(sum(r.lag3_status in ("hit", "miss") for r in rows), 1)

    def test_negative_count_guard_and_followup(self):
        c2, c3, c4 = self.history[2:]
        self.assertEqual([f.new_role for f in c3.files], ["source"])
        self.assertEqual([f.new_role for f in c4.files], ["test"])
        before = self.blobs[c2.files[0].new_oid].raw
        guarded = self.blobs[c3.files[0].new_oid].raw
        lines = guarded.splitlines(keepends=True)
        self.assertEqual(lines[1:3], [b"    if count < 0:\n", b"        return 0\n"])
        self.assertEqual(b"".join(lines[:1] + lines[3:]), before)
        original = self.blobs[c2.files[1].new_oid].raw
        updated = self.blobs[c4.files[0].new_oid].raw
        self.assertTrue(updated.startswith(original))
        added = ast.parse(updated[len(original):]).body
        self.assertEqual(len(added), 1)
        self.assertTrue(added[0].name.startswith("test_"))
        self.assertEqual(ast.dump(added[0].body[0]),
                         ast.dump(ast.parse("assert subtotal(2, -1) == 0").body[0]))
