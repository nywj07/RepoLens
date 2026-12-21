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


class QuarterReader:
    def source_paths_at(self, run_id, seq):
        return ("copy.py", "replacement.py")

    def __init__(self):
        self.starts = []

    def changes(self, run_id):
        from datetime import datetime, UTC
        from types import SimpleNamespace as Obj
        for seq in range(1, 6):
            rev = Obj(run_id=run_id, seq=seq,
                      bucket_time=datetime(2024, 1 if seq < 5 else 4, 1, tzinfo=UTC))
            yield Obj(changes=Obj(revision=rev))

    def snapshot_inputs(self, run_id, seq):
        from repolens.contracts import SnapshotFile, SnapshotFunction, SnapshotInputs
        from repolens.analysis.parser import parse_blob
        from tests.fixtures.analysis import as_blob
        self.starts.append(seq)
        ids = EXPECTED if seq == 0 else ("stay", "zero", "copy", "replacement")
        fn, = parse_blob(as_blob(b"def f(): pass")).definitions
        return SnapshotInputs(
            tuple(SnapshotFile(k+".py", "source", 1, "ok") for k in ids),
            tuple(SnapshotFunction(k, k+".py", "source", fn, (), None) for k in ids))

    def events(self, run_id, start_seq, end_seq):
        from dataclasses import replace
        from repolens.contracts import FunctionRef
        for ev in events():
            if start_seq <= ev.seq < end_seq:
                ref = FunctionRef(ev.lineage_id+".py", "a"*40, "test", "f")
                yield replace(ev, new_ref=ref if ev.match_method == "added" else None)


class CohortTests(unittest.TestCase):
    def test_lock_start_and_count_distinct_changes(self):
        from datetime import UTC, datetime
        from repolens.statistics.rq2 import QuarterSpec, rows
        reader = QuarterReader()
        data = rows(reader, QuarterSpec("run", "repo", datetime(2024,1,1,tzinfo=UTC),
                                        datetime(2024,7,1,tzinfo=UTC)))
        self.assertEqual(reader.starts, [0, 4])
        first = {r.lineage_id:r for r in data if r.quarter == "2024Q1"}
        second = {r.lineage_id:r for r in data if r.quarter == "2024Q2"}
        self.assertEqual({k:first[k].sequences for k in EXPECTED}, EXPECTED)
        self.assertEqual({k for k,r in first.items() if r.included}, {"stay","zero"})
        self.assertEqual(first["removed"].modifications, 1)
        self.assertEqual(first["lost"].reason, "gap")
        self.assertEqual(first["tie"].reason, "ambiguous")
        self.assertEqual(first["copy"].reason, "added")
        self.assertTrue(second["copy"].included)
        self.assertEqual(second["zero"].sequences, (5,))


class CorrelationTests(unittest.TestCase):
    def test_average_ranks_and_limits(self):
        from repolens.statistics.rq2 import estimate
        pairs = [(i//3+1, i//3) for i in range(30)]
        self.assertAlmostEqual(estimate(pairs)[1], 1)
        self.assertEqual(estimate(pairs[:-1]), (29, None, "n_lt_30"))
        self.assertEqual(estimate([(1,i) for i in range(30)])[2], "constant")
        self.assertEqual(estimate([(i,0) for i in range(30)])[2], "constant")
        self.assertEqual(estimate(pairs, False)[2], "incomplete")
        self.assertEqual(estimate(pairs + [(None, 1)])[2], "incomplete")

    def test_strata_and_isolation(self):
        from dataclasses import replace
        from repolens.statistics.rq2 import QuarterRow, summary
        sample = [QuarterRow("r", "a", "2024Q1", str(i), 31-i, 10, "m", "m.py",
                             tuple(range(i)), True, None) for i in range(30)]
        for n in (11, 30, 31, 60, 61):
            sample.append(replace(sample[0], start_sloc=n, lineage_id=f"n{n}"))
        sample.append(replace(sample[0], lineage_id="gone", included=False, reason="deleted"))
        other = [replace(sample[0], quarter="2024Q2"), replace(sample[0], repo_id="b")]
        result = summary(sample + other)
        self.assertEqual(len(result), 15)
        self.assertEqual([r.n for r in result[:5]], [35,30,2,2,1])
        self.assertAlmostEqual(result[1].rho, -1)
        self.assertEqual(result[1].exclusions, {"deleted": 1})
        self.assertTrue(all(r.reason == "n_lt_30" for r in result[2:]))
        sample[0] = replace(sample[0], complete=False)
        self.assertEqual(summary(sample)[1].reason, "incomplete")


class BoundaryTests(unittest.TestCase):
    def test_bad_start_never_borrows_previous_quarter(self):
        from dataclasses import replace
        from datetime import UTC, datetime
        from repolens.statistics.rq2 import QuarterSpec, rows, summary

        class BadStart(QuarterReader):
            def snapshot_inputs(self, run_id, seq):
                snapshot = super().snapshot_inputs(run_id, seq)
                if seq == 4:
                    files = (replace(snapshot.files[0], status="error"), *snapshot.files[1:])
                    return replace(snapshot, files=files)
                return snapshot

        reader = BadStart()
        data = rows(reader, QuarterSpec("run", "repo", datetime(2024,1,1,tzinfo=UTC),
                                        datetime(2024,7,1,tzinfo=UTC)))
        self.assertEqual(reader.starts, [0, 4])
        self.assertTrue(all(r.reason == "incomplete" for r in summary(data)[5:]))

    def test_empty_quarter_reuses_baseline(self):
        from datetime import UTC, datetime
        from repolens.statistics.rq2 import QuarterSpec, rows
        reader = QuarterReader()
        reader.changes = lambda run_id: ()
        data = rows(reader, QuarterSpec("run", "repo", datetime(2024,1,1,tzinfo=UTC),
                                        datetime(2024,7,1,tzinfo=UTC)))
        self.assertEqual(reader.starts, [0, 0])
        self.assertEqual(len(data), 2 * len(EXPECTED))
        self.assertTrue(all(r.modifications == 0 for r in data))


class IndependentRanks(unittest.TestCase):
    def test_ties_and_boundaries(self):
        from experiments.validation.quarter_audit import average_ranks, estimate as independent
        self.assertEqual(average_ranks([5, 2, 2, 4]), [4, 1.5, 1.5, 3])
        pairs = [(i//3+1, i//3) for i in range(30)]
        self.assertAlmostEqual(independent(pairs)[0], 1)
        self.assertEqual(independent(pairs[:-1]), (None, "n_lt_30"))
        self.assertEqual(independent([(1,i) for i in range(30)]), (None, "constant"))
        self.assertEqual(independent(pairs, False), (None, "incomplete"))
