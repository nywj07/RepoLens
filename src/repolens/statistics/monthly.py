"""Month-end quality aggregation and grouped co-change rates (C03)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import math

__all__ = ("group_rates", "monthly", "quantile", "size_bucket")

_SIZE_BUCKETS = (
    (0, "0"),
    (10, "1-10"),
    (50, "11-50"),
    (200, "51-200"),
)

_SMELL_RULES = (
    ("S01", lambda definition: definition.sloc > 50),
    ("S02", lambda definition: definition.params > 5),
    ("S03", lambda definition: definition.depth > 4),
    ("S04", lambda definition: definition.cc > 10),
)


def quantile(values: Iterable[float], p: float) -> float | None:
    """Linear-interpolated quantile at position ``(n - 1) * p``."""
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * p
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return float(ordered[lower])
    fraction = round(position - lower, 10)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def monthly(reader, run_id: str, month: str, seq: int) -> dict[str, object]:
    """Aggregate one month-end snapshot.

    ``seq`` is the last mainline revision strictly before the next month's
    first day. Empty months reuse the previous snapshot and pass its seq.
    File SLOC is summed once per parsed production file, never per function.
    """
    snapshot = reader.snapshot_inputs(run_id, seq)

    source_files = [row for row in snapshot.files if row.role == "source"]
    parsed_files = [
        row for row in source_files if row.status == "ok" and row.file_sloc is not None
    ]
    sloc = sum(row.file_sloc for row in parsed_files)

    functions = [row for row in snapshot.functions if row.role == "source"]
    count = len(functions)
    ccs = [row.definition.cc for row in functions]
    aligned = [
        row for row in functions
        if row.cst is not None and row.cst.cst_aligned is True
    ]

    smell_counts: dict[str, int] = {rule: 0 for rule, _ in _SMELL_RULES}
    smell_functions: set[str] = set()
    for row in functions:
        for rule, predicate in _SMELL_RULES:
            if predicate(row.definition):
                smell_counts[rule] += 1
                smell_functions.add(row.lineage_id)
    smell_entries = sum(smell_counts.values())

    def complexity_rate(threshold: int) -> tuple[int, float | None]:
        hits = sum(value > threshold for value in ccs)
        return hits, hits / count if count else None

    gt8, gt8_rate = complexity_rate(8)
    gt10, gt10_rate = complexity_rate(10)
    gt12, gt12_rate = complexity_rate(12)

    doc_functions = sum(
        1 for row in aligned if row.cst is not None and row.cst.has_docstring is True
    )
    fully_annotated = sum(
        1 for row in aligned if row.cst is not None and row.cst.fully_annotated is True
    )

    return {
        "run_id": run_id,
        "month": month,
        "seq": seq,
        "source_files": len(source_files),
        "parsed_files": len(parsed_files),
        "sloc": sloc,
        "functions": count,
        "cc_median": quantile(ccs, 0.5),
        "cc_p90": quantile(ccs, 0.9),
        "cc_gt_8": gt8,
        "cc_gt_8_rate": gt8_rate,
        "cc_gt_10": gt10,
        "cc_gt_10_rate": gt10_rate,
        "cc_gt_12": gt12,
        "cc_gt_12_rate": gt12_rate,
        "smell_entries": smell_entries,
        "smell_density": smell_entries * 1000 / sloc if sloc else None,
        "smell_functions": len(smell_functions),
        "smell_function_rate": len(smell_functions) / count if count else None,
        "smell_counts": smell_counts,
        "parse_rate": len(parsed_files) / len(source_files) if source_files else None,
        "aligned": len(aligned),
        "alignment_rate": len(aligned) / count if count else None,
        "doc_functions": doc_functions,
        "doc_rate": doc_functions / len(aligned) if aligned else None,
        "fully_annotated": fully_annotated,
        "annotation_rate": fully_annotated / len(aligned) if aligned else None,
    }


def size_bucket(value: int | None) -> str:
    """Bucket source churn for RQ3 grouping."""
    if value is None:
        return "unknown"
    for upper, label in _SIZE_BUCKETS:
        if value <= upper:
            return label
    return "201+"


def group_rates(
    rows: Iterable[Mapping[str, object]],
    keys: Iterable[str],
) -> list[dict[str, object]]:
    """Recompute both rates inside each group and keep exclusion counts."""
    key_list = tuple(keys)
    groups: dict[tuple[object, ...], dict[str, int]] = {}
    for row in rows:
        materialized = dict(row)
        if "size_bucket" in key_list and "size_bucket" not in materialized:
            materialized["size_bucket"] = size_bucket(materialized.get("source_churn"))
        key = tuple(materialized[name] for name in key_list)
        acc = groups.setdefault(
            key,
            {
                "rows": 0,
                "sync_num": 0,
                "sync_den": 0,
                "lag3_num": 0,
                "lag3_den": 0,
                "hit": 0,
                "miss": 0,
                "censored": 0,
                "unmapped": 0,
            },
        )
        acc["rows"] += 1
        acc["sync_num"] += int(materialized["sync_num"])
        acc["sync_den"] += int(materialized["sync_den"])
        acc["lag3_num"] += int(materialized["lag3_num"])
        acc["lag3_den"] += int(materialized["lag3_den"])
        status = materialized["lag3_status"]
        if status in {"hit", "miss", "censored", "unmapped"}:
            acc[str(status)] += 1

    result: list[dict[str, object]] = []
    for key, acc in sorted(groups.items(), key=lambda item: tuple(str(part) for part in item[0])):
        row: dict[str, object] = dict(zip(key_list, key))
        row.update(acc)
        row["sync_rate"] = acc["sync_num"] / acc["sync_den"] if acc["sync_den"] else None
        row["lag3_rate"] = acc["lag3_num"] / acc["lag3_den"] if acc["lag3_den"] else None
        result.append(row)
    return result
