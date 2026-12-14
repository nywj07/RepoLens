"""Co-change classification, Lag-3 windows and the 25-column detail (C01/C03)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC

from ..contracts import ChangeSet, COCHANGE_COLUMNS
from .mapping import MappingRules, SourceIndex, build_index, pairs_for_step

__all__ = ("CochangeSpec", "audit", "classify", "cochange_rows", "lag3", "rate")

_LAG3_STATUSES = frozenset({"hit", "miss", "unmapped", "censored"})
_MAPPING_SOURCES = frozenset({"explicit", "heuristic"})


@dataclass(frozen=True)
class CochangeSpec:
    run_id: str
    repo: str = "requests"
    rules: MappingRules = field(default_factory=MappingRules)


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


def cochange_rows(reader, spec: CochangeSpec) -> list[dict[str, object]]:
    """Build the 25-column cochange detail for one run.

    ``reader`` follows ``contracts.Reader``: ``changes`` and
    ``source_paths_at`` are the only methods used here.
    """
    change_rows = list(reader.changes(spec.run_id))
    output: list[dict[str, object]] = []

    for index, change_row in enumerate(change_rows):
        changes = change_row.changes
        facts = change_row.facts
        revision = changes.revision
        s, t = facts.S, facts.T

        status, distance, best = "not_applicable", None, None
        if s and not t:
            inventory = build_index(
                reader.source_paths_at(spec.run_id, revision.seq), spec.rules, spec.repo
            )
            starts = _source_paths(changes)
            future = []
            for future_row in change_rows[index + 1 : index + 4]:
                test_paths = _test_paths(future_row.changes)
                future.append(
                    _pairs_for_row(starts, test_paths, inventory, spec.rules, spec.repo)
                )
            status, distance, best = lag3(s, t, future)

        sync_num = int(s and t)
        sync_den = int(s)
        lag3_num = int(status == "hit")
        lag3_den = int(status in {"hit", "miss"})
        hit = status == "hit" and best is not None

        reasons: list[str] = []
        if status in {"censored", "unmapped"}:
            reasons.append(status)
        if sync_den == 0:
            reasons.append("sync_den=0")
        if lag3_den == 0:
            reasons.append("lag3_den=0")

        match_sha = None
        if hit:
            match_sha = change_rows[index + distance].changes.revision.sha

        output.append(
            {
                "run_id": spec.run_id,
                "seq": revision.seq,
                "sha": revision.sha,
                "month": revision.bucket_time.astimezone(UTC).strftime("%Y-%m"),
                "is_merge": int(facts.is_merge),
                "S": int(s),
                "T": int(t),
                "source_churn": facts.source_churn,
                "ast_complete": int(facts.ast_complete),
                "structural_change": _optional_int(facts.structural_change),
                "test_def_changed": _optional_int(facts.test_def_changed),
                "sync_num": sync_num,
                "sync_den": sync_den,
                "lag3_status": status,
                "lag3_num": lag3_num,
                "lag3_den": lag3_den,
                "lag3_distance": distance if hit else None,
                "lag3_match_sha": match_sha,
                "lag3_mapping_source": best[0] if hit else None,
                "matched_module": best[1] if hit else None,
                "source_path": best[2] if hit else None,
                "test_path": best[3] if hit else None,
                "sync_rate": None,
                "lag3_rate": None,
                "reason": "+".join(reasons) or None,
            }
        )

    sync = rate(output, "sync")
    lag_three = rate(output, "lag3")
    for row in output:
        row["sync_rate"] = sync[2]
        row["lag3_rate"] = lag_three[2]

    audit(output)
    missing = set(COCHANGE_COLUMNS) - set(output[0]) if output else set()
    if missing:
        raise ValueError(f"missing cochange columns: {sorted(missing)}")
    return output


def _pairs_for_row(
    starts: Sequence[str],
    test_paths: Sequence[str],
    inventory: SourceIndex,
    rules: MappingRules,
    repo: str,
) -> tuple[tuple[tuple[str, str, str, str], ...], bool]:
    pairs: set[tuple[str, str, str, str]] = set()
    unresolved = False
    for start in starts:
        step_pairs, step_unresolved = pairs_for_step(
            start, test_paths, inventory, rules, repo=repo
        )
        pairs.update(step_pairs)
        unresolved = unresolved or step_unresolved
    ordered = tuple(sorted(pairs, key=lambda pair: (pair[0] != "explicit", *pair[1:])))
    return ordered, unresolved


def _source_paths(changes: ChangeSet) -> tuple[str, ...]:
    paths: set[str] = set()
    for change in changes.files:
        if change.mode_only:
            continue
        if change.old_role == "source" and change.old_path is not None:
            paths.add(change.old_path)
        if change.new_role == "source" and change.new_path is not None:
            paths.add(change.new_path)
    return tuple(sorted(paths))


def _test_paths(changes: ChangeSet) -> tuple[str, ...]:
    paths: set[str] = set()
    for change in changes.files:
        if change.mode_only:
            continue
        if change.old_role in {"test", "support"} and change.old_path is not None:
            paths.add(change.old_path)
        if change.new_role in {"test", "support"} and change.new_path is not None:
            paths.add(change.new_path)
    return tuple(sorted(paths))


def _optional_int(value: bool | None) -> int | None:
    return None if value is None else int(value)
