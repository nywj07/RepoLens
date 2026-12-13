"""Wire contract for cochange.csv. Classification and CSV writing belong to C."""

from collections.abc import Iterable, Mapping
from typing import NamedTuple


COCHANGE_COLUMNS = (
    "run_id", "seq", "sha", "month", "is_merge", "S", "T", "source_churn",
    "ast_complete", "structural_change", "test_def_changed", "sync_num",
    "sync_den", "lag3_status", "lag3_num", "lag3_den", "lag3_distance",
    "lag3_match_sha", "lag3_mapping_source", "matched_module", "source_path",
    "test_path", "sync_rate", "lag3_rate", "reason",
)
COCHANGE_KEY = ("run_id", "seq")


class Rates(NamedTuple):
    sync_rate: float | None
    lag3_rate: float | None
    reason: str | None


def _integer(value: object) -> int:
    if type(value) is int:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        return int(value)
    raise ValueError("expected an integer or a CSV integer field")


def check_contributions(rows: Iterable[Mapping[str, object]]) -> Rates:
    """Recount one run from the four 0/1 columns, ignoring repeated display rates."""
    run = None
    seen = set()
    totals = {"sync": [0, 0], "lag3": [0, 0]}
    for row in rows:
        run_id, seq = row["run_id"], _integer(row["seq"])
        if not isinstance(run_id, str) or not run_id or seq <= 0:
            raise ValueError("expected a run and a non-baseline sequence")
        if run is not None and run != run_id:
            raise ValueError("select one run before recounting")
        run = run_id
        key = (run_id, seq)
        if key in seen:
            raise ValueError("duplicate (run_id, seq)")
        seen.add(key)
        for name, total in totals.items():
            num = _integer(row[name + "_num"])
            den = _integer(row[name + "_den"])
            if not 0 <= num <= den <= 1:
                raise ValueError("invalid contribution")
            total[0] += num
            total[1] += den

    sn, sd = totals["sync"]
    ln, ld = totals["lag3"]
    missing = [name + "_den=0" for name, (_, den) in totals.items() if not den]
    return Rates(sn / sd if sd else None, ln / ld if ld else None,
                 ", ".join(missing) or None)
