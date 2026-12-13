"""Replay changes from the A01 contract without a Git or database adapter."""

from dataclasses import replace
import unittest

from repolens.analysis.parser import parse_blob
from repolens.contracts import (
    ChangeSet, CloseFile, CloseFunction, OpenFile, OpenFunction,
)
from repolens.tracking.match import Previous, track
from tests.fixtures.analysis import as_blob
from tests.fixtures.contracts import EXPECTED, micro_blobs, micro_contract


def advance(previous, delta):
    """Apply the interval operations to a new in-memory view."""
    files = dict(previous.files)
    functions = dict(previous.functions)
    seq = delta.changes.revision.seq
    for close in delta.close_intervals:
        if isinstance(close, CloseFile):
            assert files.pop(close.path) == close.start_seq
        elif isinstance(close, CloseFunction):
            ref, = [r for r, value in functions.items()
                    if value == (close.lineage_id, close.start_seq)]
            del functions[ref]
    for item in delta.open_intervals:
        if isinstance(item, OpenFile):
            files[item.path] = seq
        if isinstance(item, OpenFunction):
            assert item.ref not in functions
            functions[item.ref] = (item.lineage_id, seq)
    return Previous(files, functions)


def replay():
    blobs = micro_blobs()
    state = Previous()
    for change, row in zip(micro_contract(), EXPECTED, strict=True):
        old = {f.old_path: parse_blob(blobs[f.old_oid]) for f in change.files if f.old_oid}
        new = {f.new_path: parse_blob(blobs[f.new_oid]) for f in change.files if f.new_oid}
        classification = None if change.revision.is_baseline else (row.S, row.T)
        delta = track(state, change, old, new, classification=classification)
        state = advance(state, delta)
        yield delta, state


def history(*sources):
    state = Previous()
    before = {}
    for template, source in zip(micro_contract(), sources):
        f = template.files[0]
        parsed = parse_blob(as_blob(source.encode()))
        path = f.new_path
        old_oid = before[path].blob_oid if before else None
        change = ChangeSet(template.revision, (replace(f, old_oid=old_oid, new_oid=parsed.blob_oid),))
        after = {path: parsed}
        delta = track(state, change, before, after,
                      classification=(True, False) if before else None)
        state = advance(state, delta)
        yield delta
        before = after


class TrackingTests(unittest.TestCase):
    def test_five_versions(self):
        seen = []
        for delta, state in replay():
            ref, = [r for r in state.functions if r.path == "src/pkg/calc.py"]
            blob = parse_blob(micro_blobs()[ref.blob_oid])
            fn, = blob.definitions
            facts = delta.change_facts
            seen.append((state.functions[ref][0], fn.qualified_name, fn.cc,
                         facts.structural_change if facts else None))
        self.assertEqual(len({item[0] for item in seen}), 1)
        self.assertEqual([item[1:] for item in seen], [
            ("total", 1, None), ("total", 1, False), ("subtotal", 1, False),
            ("subtotal", 2, True), ("subtotal", 2, False),
        ])

    def test_event_evidence_and_unmodified_file(self):
        versions = list(replay())
        events = [[e for e in delta.events if (e.new_ref or e.old_ref).path.startswith("src/")]
                  for delta, _ in versions]
        self.assertEqual([len(group) for group in events], [1, 1, 1, 1, 0])
        self.assertEqual(events[1][0].flags, ())
        self.assertEqual(events[2][0].flags, ("name_changed",))
        self.assertEqual(events[2][0].match_method, "struct_hash")
        self.assertEqual(events[3][0].flags, ("structural_change",))
        self.assertEqual([v[0].change_facts.test_def_changed for v in versions[1:]],
                         [False, True, False, True])
        self.assertEqual(list(replay()), versions)

    def test_same_name_precedes_hash(self):
        _, delta = history("def f(x): return x*2", "def f(x): return x*3\ndef g(x): return x*2")
        same, copy = delta.events
        self.assertEqual(same.match_method, "qualified_name")
        self.assertTrue(same.structural_change)
        self.assertIsNone(copy.old_ref)
        self.assertNotEqual(same.lineage_id, copy.lineage_id)

    def test_nonunique_hash_in_both_directions(self):
        one = "def f(x): return x*2"
        two = "def g(x): return x*2\ndef h(x): return x*2"
        for old, new in ((one, two), (two, one)):
            _, delta = history(old, new)
            self.assertEqual(sorted(e.candidate_count for e in delta.events), [1, 1, 2])
            self.assertTrue(all(e.match_method == "ambiguous" for e in delta.events))
            self.assertTrue(all(not (e.old_ref and e.new_ref) for e in delta.events))
            self.assertIsNone(delta.change_facts.structural_change)

    def test_duplicate_names_do_not_match_by_order(self):
        raw = "def f(x): return x*2\ndef f(x): return x*3"
        _, delta = history(raw, raw.replace("*3", "*4"))
        self.assertEqual(len(delta.events), 4)
        self.assertTrue(all(e.flags == ("ambiguous",) for e in delta.events))
        self.assertTrue(all(e.candidate_count == 2 for e in delta.events))

    def test_stub_is_not_a_unique_rename(self):
        for body in ("pass", "...", "return 0", "raise NotImplementedError()"):
            _, delta = history("def f(): " + body, "def g(): " + body)
            self.assertEqual([e.match_method for e in delta.events], ["ambiguous"] * 2)

    def test_parse_gap_and_recovery(self):
        src = "def f(x): return x*2"
        base, bad, recovered = history(src, "def f(:", src)
        for delta in (bad, recovered):
            self.assertFalse(delta.change_facts.ast_complete)
            self.assertIsNone(delta.change_facts.structural_change)
            self.assertEqual([e.flags for e in delta.events], [("gap",)])
            self.assertIn("gap", {d.code for d in delta.diagnostics})
        self.assertNotEqual(base.events[0].lineage_id, recovered.events[0].lineage_id)

    def test_valid_empty_file_is_not_a_gap(self):
        _, delta = history("def f(x): return x*2", "# empty")
        self.assertEqual(delta.events[0].flags, ("deleted",))
        self.assertTrue(delta.change_facts.ast_complete)
        self.assertIs(delta.change_facts.structural_change, False)

    def test_doc_change_is_separate(self):
        code = 'def f(x):\n    "old"\n    return x'
        _, delta = history(code, code.replace("old", "new"))
        self.assertEqual(delta.events[0].flags, ("doc_changed",))
        self.assertIs(delta.events[0].structural_change, False)

    def test_requires_caller_classification_and_parsed_inputs(self):
        base, change = micro_contract()[:2]
        with self.assertRaisesRegex(ValueError, "classification"):
            track(Previous(), change, {}, {})
        with self.assertRaisesRegex(ValueError, "classification"):
            track(Previous(), base, {}, {}, classification=(True, True))
        with self.assertRaisesRegex(ValueError, "missing"):
            track(Previous(), base, {}, {})
