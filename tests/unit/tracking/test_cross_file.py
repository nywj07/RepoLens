"""Independent file states for whole-revision tracking."""
import unittest
from repolens.analysis.parser import parse_blob
from tests.fixtures.analysis import as_blob

SOURCE = "def transform(x): return x * 7\n"
RENAMED = SOURCE.replace("transform", "scale")
START = {"a.py": SOURCE}
MOVE = {"b.py": RENAMED}
COPY = {**START, **MOVE}
DUPLICATE = {"a.py": SOURCE * 2}
GAP = {"a.py": "def broken(:"}


def parsed(files):
    return {path: parse_blob(as_blob(text.encode())) for path, text in files.items()}


class CrossFileInputs(unittest.TestCase):
    def test_expected_candidates(self):
        old = parsed(START)["a.py"].definitions[0]
        new = parsed(MOVE)["b.py"].definitions[0]
        self.assertEqual(old.struct_hash, new.struct_hash)
        self.assertNotEqual(old.content_hash, new.content_hash)
        self.assertEqual(len(parsed(COPY)), 2)
        self.assertEqual(len(parsed(DUPLICATE)["a.py"].definitions), 2)
        self.assertEqual(parsed(GAP)["a.py"].status, "error")

    def test_revision_indices(self):
        from repolens.contracts import FileChange, FunctionRef
        from repolens.tracking.events import RevisionIndex
        from repolens.tracking.match import Previous
        old = parsed(START)["a.py"]
        new = parsed(MOVE)["b.py"]
        fn, = old.definitions
        ref = FunctionRef("a.py", old.blob_oid, old.parser_key, fn.local_key)
        change = FileChange(1, "R", "a.py", "b.py", old.blob_oid, new.blob_oid,
                            "source", "source", 1, 1, 80, False)
        index = RevisionIndex()
        index.collect(change, old, new, Previous({"a.py": 0}, {ref: ("F1", 0)}))
        self.assertEqual(index.old.entries[ref].previous, ("F1", 0))
        self.assertEqual(index.rename_scores, {("a.py", "b.py"): 80})
        self.assertEqual(index.old.content[fn.content_hash][0].ref, ref)
        self.assertEqual(index.new.structure[fn.struct_hash][0].ref.path, "b.py")
        self.assertEqual(index.new.names["b.py", "scale"][0].fn, new.definitions[0])


def transition(start, end):
    from repolens.contracts import FileChange, ChangeSet
    from repolens.tracking.match import Previous, track
    from tests.fixtures.contracts import micro_contract
    from tests.unit.tracking.test_match import advance

    state, before = Previous(), {}
    for template, after in zip(micro_contract(), (parsed(start), parsed(end))):
        files = []
        for i, path in enumerate(sorted(before.keys() | after.keys()), 1):
            old, new = before.get(path), after.get(path)
            kind = "M" if old and new else "A" if new else "D"
            files.append(FileChange(i, kind, path if old else None, path if new else None,
                                    old and old.blob_oid, new and new.blob_oid,
                                    old and "source", new and "source", 1, 1, None, False))
        delta = track(state, ChangeSet(template.revision, tuple(files)), before, after,
                      classification=(True, False) if before else None)
        state = advance(state, delta)
        before = after
    return delta


class CrossFileEvents(unittest.TestCase):
    def test_move_and_replay(self):
        delta = transition(START, MOVE)
        self.assertEqual(delta, transition(START, MOVE))
        event, = delta.events
        self.assertEqual(event.flags, ("name_changed", "path_changed"))
        self.assertEqual(event.lineage_id, "F0.1")
        self.assertFalse(event.structural_change)

    def test_copy_keeps_original(self):
        original, copy = transition(START, COPY).events
        self.assertEqual(original.lineage_id, "F0.1")
        self.assertNotEqual(copy.lineage_id, original.lineage_id)
        self.assertEqual(copy.match_method, "added")

    def test_failed_path_cannot_feed_a_move(self):
        gap, added = transition(START, {**GAP, **MOVE}).events
        self.assertEqual((gap.match_method, added.match_method), ("gap", "added"))
        self.assertNotEqual(gap.lineage_id, added.lineage_id)

    def test_fan_out(self):
        events = transition(START, {**MOVE, "c.py": SOURCE}).events
        self.assertEqual([e.candidate_count for e in events], [2, 1, 1])
        self.assertTrue(all(e.match_method == "ambiguous" for e in events))

    def test_distinct_endpoints(self):
        for end in (MOVE, COPY, GAP, DUPLICATE, {**MOVE, "c.py": SOURCE}):
            delta = transition(START, end)
            for side in ("old_ref", "new_ref"):
                refs = [getattr(e, side) for e in delta.events if getattr(e, side)]
                self.assertEqual(len(refs), len(set(refs)))
