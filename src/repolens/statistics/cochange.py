"""Co-change classification and Lag-3 window statistics (C01).

Step order follows GUIDE_C v8:
  C01.3 classify   -> per-revision S/T flags
  C01.4 lag3       -> complete-window status for source-only rows
  C01.5 rate/audit -> recompute both rates from contribution columns
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from ..contracts import ChangeSet

__all__ = ("audit", "classify", "lag3", "rate")

_LAG3_STATUSES = frozenset({"hit", "miss", "unmapped", "censored"})
_MAPPING_SOURCES = frozenset({"explicit", "heuristic"})


def classify(changes: ChangeSet) -> tuple[bool, bool]:
    """Return ``(S, T)`` for one non-baseline change set.

    S means production source changed; T means test or test-support files
    changed. Mode-only changes are ignored on both sides. Both sides are
    checked, so a source-to-test move sets both flags.
    """
    source = False
    test = False
    for change in changes.files:
        if change.mode_only:
            continue
        roles = (change.old_role, change.new_role)
        if "source" in roles:
            source = True
        if "test" in roles or "support" in roles:
            test = True
    return source, test


def lag3(
    s: bool,
    t: bool,
    future: Sequence[tuple[Sequence[tuple], bool]],
) -> tuple:
    """Classify a source-only row against the next three first-parent rows.

    ``future`` items are ``(pairs, unresolved)`` where each pair is
    ``(mapping_source, module, source_path, test_path)``. Only a complete
    three-step window is judged; every shorter window is censored even when
    a later row would have matched.
    """
    if not s or t:
        return "not_applicable", None, None
    if len(future) < 3:
        return "censored", None, None

    uncertain = False
    for distance, (pairs, unresolved) in enumerate(future[:3], start=1):
        if pairs:
            best = min(pairs, key=lambda pair: (pair[0] != "explicit", *pair[1:]))
            return "hit", distance, best
        uncertain = uncertain or unresolved
    return ("unmapped" if uncertain else "miss"), None, None


def rate(
    rows: Iterable[Mapping[str, object]],
    prefix: str,
) -> tuple[int, int, float | None]:
    """Sum ``<prefix>_num`` / ``<prefix>_den`` and return the rate.

    The rate is ``None`` when the denominator is zero.
    """
    numerator = sum(int(row[f"{prefix}_num"]) for row in rows)
    denominator = sum(int(row[f"{prefix}_den"]) for row in rows)
    return numerator, denominator, numerator / denominator if denominator else None


def audit(
    rows: Iterable[Mapping[str, object]],
) -> tuple[
    tuple[int, int, float | None],
    tuple[int, int, float | None],
]:
    """Recompute sync and Lag-3 rates from the four contribution columns."""
    sample = list(rows)
    if len({(row["run_id"], row["seq"]) for row in sample}) != len(sample):
        raise ValueError("duplicate (run_id, seq)")
    source_only = sum(
        int(row["S"]) == 1 and int(row["T"]) == 0 for row in sample
    )
    judged = sum(row["lag3_status"] in _LAG3_STATUSES for row in sample)
    if source_only != judged:
        raise ValueError("Lag-3 status rows do not match source-only rows")
    hits = sum(row["lag3_mapping_source"] in _MAPPING_SOURCES for row in sample)
    if hits != rate(sample, "lag3")[0]:
        raise ValueError("mapping sources do not match Lag-3 hits")
    return rate(sample, "sync"), rate(sample, "lag3")
