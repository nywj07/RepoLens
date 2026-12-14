"""Cross-project comparison and deterministic audit sampling (C05)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import random

from .cochange import rate

__all__ = ("compare", "sample_starts")


def compare(bundles: Iterable[Mapping[str, object]], spec: Mapping[str, object]) -> list[dict[str, object]]:
    """Compare projects on the same UTC window and common valid months.

    Each bundle provides ``repo_id``, ``monthly`` rows and ``cochange`` rows.
    Monthly rows with ``parse_rate`` below ``min_parse_rate`` stay in the
    output's missing count but are excluded from the comparable summary.
    """
    study_id = str(spec.get("study_id", "study"))
    period_start = str(spec.get("period_start", ""))
    period_end = str(spec.get("period_end", ""))
    min_parse = float(spec.get("min_parse_rate", 0.95))
    window = _month_range(period_start, period_end)

    prepared = []
    for bundle in bundles:
        repo_id = str(bundle["repo_id"])
        monthly = [
            dict(row) for row in bundle.get("monthly", ())
            if period_start <= str(row["month"]) <= period_end
        ]
        cochange = [
            dict(row) for row in bundle.get("cochange", ())
            if period_start <= str(row["month"]) <= period_end
        ]
        present = {str(row["month"]) for row in monthly}
        valid = {
            str(row["month"]) for row in monthly
            if _valid_month(row, min_parse)
        }
        prepared.append((repo_id, monthly, cochange, present, valid))

    common = set.intersection(*(valid for *_, valid in prepared)) if prepared else set()

    result: list[dict[str, object]] = []
    for repo_id, monthly, cochange, present, valid in prepared:
        valid_rows = [row for row in monthly if str(row["month"]) in valid]
        common_rows = [row for row in monthly if str(row["month"]) in common]
        all_rates = _rate_counts(cochange)
        common_rates = _rate_counts(
            [row for row in cochange if str(row["month"]) in common]
        )
        result.append(
            {
                "study_id": study_id,
                "repo_id": repo_id,
                "period_start": period_start,
                "period_end": period_end,
                "valid_months": len(valid),
                "cc_median": _mean(row.get("cc_median") for row in valid_rows),
                "cc_p90": _mean(row.get("cc_p90") for row in valid_rows),
                "high_cc_rate": _mean(row.get("cc_gt_10_rate") for row in valid_rows),
                "smell_density": _mean(row.get("smell_density") for row in valid_rows),
                **all_rates,
                "missing": len(window - present),
                "common_months": len(common),
                "common_cc_median": _mean(row.get("cc_median") for row in common_rows),
                "common_cc_p90": _mean(row.get("cc_p90") for row in common_rows),
                "common_high_cc_rate": _mean(row.get("cc_gt_10_rate") for row in common_rows),
                "common_smell_density": _mean(row.get("smell_density") for row in common_rows),
                "common_sync_num": common_rates["sync_num"],
                "common_sync_den": common_rates["sync_den"],
                "common_sync_rate": common_rates["sync_rate"],
                "common_lag3_num": common_rates["lag3_num"],
                "common_lag3_den": common_rates["lag3_den"],
                "common_lag3_rate": common_rates["lag3_rate"],
            }
        )
    return result


def sample_starts(rows: Iterable[Mapping[str, object]], seed: int, n: int = 10) -> list[dict[str, object]]:
    """Deterministically sample source-touching rows, stratified by status."""
    materialized = sorted(
        (dict(row) for row in rows),
        key=lambda row: (str(row["run_id"]), int(row["seq"])),
    )
    source = [row for row in materialized if int(row["S"]) == 1]
    if not source:
        return []

    rng = random.Random(seed)
    buckets: dict[str, list[dict[str, object]]] = {}
    for row in source:
        buckets.setdefault(str(row["lag3_status"]), []).append(row)
    for bucket in buckets.values():
        rng.shuffle(bucket)

    order = ("hit", "miss", "censored", "unmapped", "not_applicable")
    selected: list[dict[str, object]] = []
    target = min(n, len(source))
    while len(selected) < target:
        progressed = False
        for status in order:
            bucket = buckets.get(status)
            if bucket:
                selected.append(bucket.pop())
                progressed = True
                if len(selected) >= target:
                    break
        if not progressed:
            break

    selected.sort(key=lambda row: (str(row["run_id"]), int(row["seq"])))
    return [dict(row, stratum=str(row["lag3_status"])) for row in selected[:target]]


def _valid_month(row: Mapping[str, object], min_parse: float) -> bool:
    parse_rate = row.get("parse_rate")
    return parse_rate is not None and float(parse_rate) >= min_parse


def _rate_counts(rows: Iterable[Mapping[str, object]]) -> dict[str, object]:
    materialized = list(rows)
    sync = rate(materialized, "sync")
    lag = rate(materialized, "lag3")
    return {
        "sync_num": sync[0],
        "sync_den": sync[1],
        "sync_rate": sync[2],
        "lag3_num": lag[0],
        "lag3_den": lag[1],
        "lag3_rate": lag[2],
        "censored": sum(row["lag3_status"] == "censored" for row in materialized),
        "unmapped": sum(row["lag3_status"] == "unmapped" for row in materialized),
    }


def _mean(values: Iterable[object]) -> float | None:
    numbers = [float(value) for value in values if value is not None]
    return sum(numbers) / len(numbers) if numbers else None


def _month_range(start: str, end: str) -> set[str]:
    if not start or not end or start > end:
        return set()
    start_year, start_month = (int(part) for part in start.split("-"))
    end_year, end_month = (int(part) for part in end.split("-"))
    months = set()
    year, month = start_year, start_month
    while (year, month) <= (end_year, end_month):
        months.add(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return months
