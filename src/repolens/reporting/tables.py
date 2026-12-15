"""Stable CSV exports for the seven study tables (C04)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
import csv
from datetime import datetime
from pathlib import Path

from ..contracts import COCHANGE_COLUMNS
from ..statistics.cochange import audit

__all__ = ("TABLE_COLUMNS", "export_tables")

TABLE_COLUMNS: dict[str, tuple[str, ...]] = {
    "revisions": (
        "run_id", "seq", "sha", "first_parent", "committed_at", "bucket_time",
        "is_merge", "added", "deleted", "file_count",
    ),
    "function_events": (
        "run_id", "seq", "event_no", "lineage_id", "old_path",
        "old_qualified_name", "old_start_line", "old_cc", "new_path",
        "new_qualified_name", "new_start_line", "new_cc", "flags",
        "match_method", "candidate_count", "structural_change",
    ),
    "monthly_metrics": (
        "run_id", "month", "seq", "sloc", "functions", "cc_median", "cc_p90",
        "cc_gt_8", "cc_gt_8_rate", "cc_gt_10", "cc_gt_10_rate", "cc_gt_12",
        "cc_gt_12_rate", "smell_entries", "smell_density", "smell_functions",
        "smell_function_rate", "parse_rate", "aligned", "alignment_rate",
        "doc_functions", "doc_rate", "fully_annotated", "annotation_rate",
    ),
    "quarterly_functions": (
        "run_id", "quarter", "lineage_id", "start_cc", "start_sloc", "module",
        "modifications", "included", "reason",
    ),
    "comparison": (
        "study_id", "repo_id", "period_start", "period_end", "valid_months",
        "cc_median", "cc_p90", "high_cc_rate", "smell_density", "sync_num",
        "sync_den", "sync_rate", "lag3_num", "lag3_den", "lag3_rate",
        "censored", "unmapped", "missing",
    ),
    "diagnostics": (
        "run_id", "seq", "path", "stage", "code", "reason", "affects_stats",
    ),
    "cochange": COCHANGE_COLUMNS,
}

_SORT_KEYS: dict[str, tuple[str, ...]] = {
    "revisions": ("run_id", "seq"),
    "function_events": ("run_id", "seq", "event_no"),
    "monthly_metrics": ("run_id", "month", "seq"),
    "quarterly_functions": ("run_id", "quarter", "lineage_id"),
    "comparison": ("study_id", "repo_id", "period_start"),
    "diagnostics": ("run_id", "seq", "path", "stage", "code"),
    "cochange": ("run_id", "seq"),
}


def export_tables(bundle, out_dir: str | Path) -> list[dict[str, object]]:
    """Write all seven CSV tables under ``out_dir``.

    ``bundle`` may be a mapping or an object with table attributes. Missing
    tables are written with their header only so the output shape is stable.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[dict[str, object]] = []

    for name, columns in TABLE_COLUMNS.items():
        rows = _prepare(name, _get(bundle, name))
        if name == "cochange" and rows:
            audit(rows)
        path = out / f"{name}.csv"
        _write_csv(path, columns, rows)
        written.append({"kind": "csv", "name": name, "path": path.name, "rows": len(rows)})
    return written


def _get(bundle, name: str):
    if isinstance(bundle, Mapping):
        return bundle.get(name, ())
    return getattr(bundle, name, ())


def _prepare(name: str, rows: Iterable[Mapping[str, object]]) -> list[dict[str, object]]:
    materialized = [dict(row) for row in rows]
    keys = _SORT_KEYS.get(name, ())
    if keys:
        materialized.sort(key=lambda row: tuple(_sort_part(row.get(key)) for key in keys))
    return materialized


def _sort_part(value: object) -> tuple[int, object]:
    if value is None:
        return (0, 0)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return (1, value)
    return (2, str(value))


def _write_csv(path: Path, columns: Sequence[str], rows: Iterable[Mapping[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(columns), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({name: _cell(row.get(name)) for name in columns})


def _cell(value: object) -> object:
    if value is None:
        return ""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value
