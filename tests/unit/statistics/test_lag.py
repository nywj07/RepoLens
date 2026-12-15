"""Fixed expectations for the four-row micro sample and the Lag-3 kernel.

C01.1 fixes the expected counts before the implementation steps:
  C1 source-only, hit at distance 1 via heuristic
  C2 source+test, not applicable
  C3 source-only, censored because only one step remains
  C4 test-only, not applicable
"""

import csv
import unittest
from datetime import UTC, datetime
from pathlib import Path

from repolens.contracts import ChangeSet, FileChange, Revision
from repolens.statistics.cochange import audit, classify, lag3, rate

from tests.fixtures.statistics.micro import micro_changes

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "statistics" / "micro.csv"
RUN_ID = "micro"

_STAMP = datetime(2023, 1, 1, tzinfo=UTC)
_OID_A = "a" * 40
_OID_B = "b" * 40
_OID_C = "c" * 40
_OID_D = "d" * 40


def load_micro() -> list[dict[str, str]]:
    with FIXTURE.open(encoding="utf-8", newline="") as stream:
        return [dict(row, run_id=RUN_ID) for row in csv.DictReader(stream)]


def _revision(seq: int = 1) -> Revision:
    return Revision("micro", seq, _OID_A, _OID_B, 1, _STAMP, _STAMP, False)


def _change(*files: FileChange, seq: int = 1) -> ChangeSet:
    return ChangeSet(_revision(seq), files)


def _file(
    change_no: int,
    kind: str,
    old_path: str | None = None,
    new_path: str | None = None,
    old_role: str | None = None,
    new_role: str | None = None,
    mode_only: bool = False,
) -> FileChange:
    return FileChange(
        change_no=change_no,
        kind=kind,
        old_path=old_path,
        new_path=new_path,
        old_oid=_OID_C if old_path else None,
        new_oid=_OID_D if new_path else None,
        old_role=old_role,
        new_role=new_role,
        added=None,
        deleted=None,
        rename_score=100 if kind == "R" else None,
        mode_only=mode_only,
    )


class MicroSampleTests(unittest.TestCase):
    """The fixed four-row projection itself must not drift."""

    def test_four_rows_in_order(self):
        rows = load_micro()
        self.assertEqual(
            [(r["seq"], r["S"], r["T"], r["lag3_status"]) for r in rows],
            [
                ("1", "1", "0", "hit"),
                ("2", "1", "1", "not_applicable"),
                ("3", "1", "0", "censored"),
                ("4", "0", "1", "not_applicable"),
            ],
        )

    def test_contribution_columns(self):
        rows = load_micro()
        self.assertEqual(
            [
                (
                    r["sync_num"],
                    r["sync_den"],
                    r["lag3_num"],
                    r["lag3_den"],
                    r["lag3_distance"],
                    r["lag3_mapping_source"],
                )
                for r in rows
            ],
            [
                ("0", "1", "1", "1", "1", "heuristic"),
                ("1", "1", "0", "0", "", ""),
                ("0", "1", "0", "0", "", ""),
                ("0", "0", "0", "0", "", ""),
            ],
        )


class ClassifyTests(unittest.TestCase):
    def test_micro_flags(self):
        self.assertEqual(
            [classify(changes) for changes in micro_changes()[1:]],
            [(True, False), (True, True), (True, False), (False, True)],
        )

    def test_mode_only_is_ignored(self):
        changes = _change(
            _file(1, "M", "src/pkg/calc.py", "src/pkg/calc.py", "source", "source", mode_only=True)
        )
        self.assertEqual(classify(changes), (False, False))

    def test_source_to_test_move_sets_both(self):
        changes = _change(
            _file(1, "R", "src/pkg/calc.py", "tests/test_calc.py", "source", "test")
        )
        self.assertEqual(classify(changes), (True, True))

    def test_support_counts_as_test(self):
        changes = _change(
            _file(1, "M", "tests/helpers/util.py", "tests/helpers/util.py", "support", "support")
        )
        self.assertEqual(classify(changes), (False, True))

    def test_other_and_excluded_are_ignored(self):
        changes = _change(
            _file(1, "M", "docs/readme.md", "docs/readme.md", "other", "other"),
            _file(2, "M", "vendor/x.py", "vendor/x.py", "excluded", "excluded"),
        )
        self.assertEqual(classify(changes), (False, False))


class Lag3KernelTests(unittest.TestCase):
    def setUp(self):
        self.z = ([], False)
        self.u = ([], True)
        self.h = ("heuristic", "calc", "src/pkg/calc.py", "tests/test_calc.py")
        self.e = ("explicit", "calc", "src/pkg/calc.py", "tests/test_sum.py")
        self.hit = ([self.h], False)
        self.explicit = ([self.e], False)

    def test_test_change_is_not_applicable(self):
        self.assertEqual(lag3(1, 1, [self.hit, self.explicit, self.z])[0], "not_applicable")

    def test_test_only_start_is_not_applicable(self):
        self.assertEqual(lag3(0, 1, [self.hit, self.hit, self.hit])[0], "not_applicable")

    def test_fewer_than_three_steps_is_censored(self):
        for n in (0, 1, 2):
            self.assertEqual(lag3(1, 0, [self.hit] * n)[0], "censored")

    def test_hit_at_first_step(self):
        self.assertEqual(lag3(1, 0, [self.hit, self.explicit, self.z]), ("hit", 1, self.h))

    def test_explicit_wins_within_one_step(self):
        self.assertEqual(
            lag3(1, 0, [([self.h, self.e], False), self.z, self.z]),
            ("hit", 1, self.e),
        )

    def test_hit_at_third_step(self):
        self.assertEqual(lag3(1, 0, [self.u, self.z, self.hit]), ("hit", 3, self.h))

    def test_fourth_step_is_outside_the_window(self):
        self.assertEqual(lag3(1, 0, [self.z, self.z, self.z, self.hit])[0], "miss")

    def test_unmapped_when_unresolved(self):
        self.assertEqual(lag3(1, 0, [self.z, self.u, self.z])[0], "unmapped")


class RateAuditTests(unittest.TestCase):
    def test_audit_micro_returns_expected_rates(self):
        self.assertEqual(audit(load_micro()), ((1, 3, 1 / 3), (1, 1, 1.0)))

    def test_rate_with_zero_denominator_is_none(self):
        self.assertEqual(rate(load_micro()[2:], "lag3"), (0, 0, None))


if __name__ == "__main__":
    unittest.main()
