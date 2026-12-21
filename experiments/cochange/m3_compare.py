#!/usr/bin/env python3
"""C05.4/C05.5 cross-project comparison, sensitivity and anomaly checks.

Consumes the published A07 bundles (Requests v2 + Flask/Click A07) and writes
formal comparison/sensitivity/anomaly tables plus figure sources, SVG and PNG.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from repolens.reporting.figures import render_figures
from repolens.statistics.comparison import compare
from repolens.statistics.monthly import group_rates

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments" / "cochange"
BUNDLES = {
    "requests": ROOT / "docs" / "checkpoints" / "requests-v2",
    "flask": ROOT / "docs" / "checkpoints" / "A07" / "flask",
    "click": ROOT / "docs" / "checkpoints" / "A07" / "click",
}
COMPARISON_COLUMNS = (
    "study_id", "repo_id", "period_start", "period_end", "valid_months",
    "cc_median", "cc_p90", "high_cc_rate", "smell_density", "sync_num",
    "sync_den", "sync_rate", "lag3_num", "lag3_den", "lag3_rate", "censored",
    "unmapped", "missing", "common_months", "common_cc_median", "common_cc_p90",
    "common_high_cc_rate", "common_smell_density", "common_sync_num",
    "common_sync_den", "common_sync_rate", "common_lag3_num", "common_lag3_den",
    "common_lag3_rate",
)


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def cell(value: object) -> object:
    if value is None:
        return ""
    if isinstance(value, bool):
        return int(value)
    return value


def write_csv(path: Path, columns: tuple[str, ...], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(columns))
        writer.writeheader()
        for row in rows:
            writer.writerow({name: cell(row.get(name)) for name in columns})


def load_bundles():
    bundles = []
    for repo, base in BUNDLES.items():
        bundles.append({
            "repo_id": repo,
            "monthly": read_rows(base / "monthly_metrics.csv"),
            "cochange": read_rows(base / "cochange.csv"),
        })
    return bundles


def build_comparison(bundles):
    spec = {
        "study_id": "python-evolution-2023-2025-v2",
        "period_start": "2023-01",
        "period_end": "2025-12",
        "min_parse_rate": 0.95,
    }
    rows = compare(bundles, spec)
    reference = {row["repo_id"]: row for row in
                 read_rows(ROOT / "docs" / "checkpoints" / "A07" / "comparison.csv")}
    for row in rows:
        expected = reference[row["repo_id"]]
        for name in COMPARISON_COLUMNS:
            value, ref = row.get(name), expected.get(name)
            if isinstance(value, (int, float)) and ref not in ("", None):
                if abs(float(value) - float(ref)) > 1e-12:
                    raise ValueError(f"{row['repo_id']} {name}: {value} != {ref}")
            elif str(cell(value)) != str(ref):
                raise ValueError(f"{row['repo_id']} {name}: {value} != {ref}")
    return rows


def build_sensitivity(bundles):
    rows = []
    for bundle in bundles:
        monthly = bundle["monthly"]
        valid = [
            row for row in monthly
            if row["parse_rate"] not in ("", "None") and float(row["parse_rate"]) >= 0.95
        ]
        functions = sum(int(row["functions"]) for row in valid)
        for threshold in (8, 10, 12):
            count = sum(int(row[f"cc_gt_{threshold}"]) for row in valid)
            rows.append({
                "repo_id": bundle["repo_id"],
                "threshold": threshold,
                "cc_count": count,
                "functions": functions,
                "rate": count / functions if functions else None,
            })
    return rows


def build_anomalies(bundles):
    rows = []
    for bundle in bundles:
        repo = bundle["repo_id"]
        monthly = bundle["monthly"]
        cochange = bundle["cochange"]
        seq_month = {int(row["seq"]): row["month"] for row in cochange}
        diag_by_month = Counter(
            seq_month.get(int(row["seq"]), "?") for row in read_rows(
                BUNDLES[repo] / "diagnostics.csv"
            ) if row["seq"].isdigit()
        )
        best = None
        for prev, cur in zip(monthly, monthly[1:]):
            delta = int(cur["sloc"]) - int(prev["sloc"])
            if best is None or abs(delta) > abs(best[2]):
                best = (prev, cur, delta)
        prev, cur, delta = best
        month = cur["month"]
        changes = [row for row in cochange if row["month"] == month]
        with_churn = [row for row in changes if row["source_churn"] not in ("", "None")]
        total_churn = sum(int(row["source_churn"]) for row in with_churn)
        top = max(changes, key=lambda row: int(row["source_churn"] or 0))
        top_churn = int(top["source_churn"] or 0)
        rows.append({
            "repo_id": repo,
            "month": month,
            "prev_month": prev["month"],
            "prev_sloc": int(prev["sloc"]),
            "sloc": int(cur["sloc"]),
            "delta_sloc": delta,
            "prev_functions": int(prev["functions"]),
            "functions": int(cur["functions"]),
            "delta_functions": int(cur["functions"]) - int(prev["functions"]),
            "prev_cc_median": float(prev["cc_median"]),
            "cc_median": float(cur["cc_median"]),
            "prev_cc_p90": float(prev["cc_p90"]),
            "cc_p90": float(cur["cc_p90"]),
            "parse_rate": cur["parse_rate"],
            "commits": len(changes),
            "merges": sum(row["is_merge"] == "1" for row in changes),
            "diagnostics": diag_by_month.get(month, 0),
            "total_source_churn": total_churn,
            "top_commit_sha": top["sha"],
            "top_commit_churn": top_churn,
            "top_commit_share": round(top_churn / total_churn, 4) if total_churn else None,
        })
    return rows


def build_figures(bundles):
    months = sorted({
        row["month"] for bundle in bundles for row in bundle["monthly"]
    })
    by_repo = {bundle["repo_id"]: bundle for bundle in bundles}
    monthly_rates = {}
    for repo, bundle in by_repo.items():
        groups = {row["month"]: row for row in group_rates(bundle["cochange"], ["month"])}
        monthly_rates[repo] = groups
    specs = []
    for field, name, title in (
        ("sync_rate", "rq4_sync_rate", "Monthly sync rate by project"),
        ("lag3_rate", "rq4_lag3_rate", "Monthly Lag-3 hit rate by project"),
    ):
        series = []
        for repo in ("requests", "flask", "click"):
            values = [
                (monthly_rates[repo].get(month) or {}).get(field)
                for month in months
            ]
            series.append((repo, months, values))
        specs.append({"name": name, "title": title, "ylabel": "rate", "series": series})
    for threshold in (8, 10, 12):
        series = []
        for repo in ("requests", "flask", "click"):
            rows = {row["month"]: row for row in by_repo[repo]["monthly"]}
            values = [
                float(rows[month][f"cc_gt_{threshold}_rate"])
                if month in rows and rows[month][f"cc_gt_{threshold}_rate"] not in ("", "None")
                else None
                for month in months
            ]
            series.append((repo, months, values))
        specs.append({
            "name": f"rq4_cc_gt_{threshold}_rate",
            "title": f"Monthly CC>{threshold} rate by project",
            "ylabel": "share of production functions",
            "series": series,
        })
    out_dir = OUT / "figures"
    written = render_figures({"figures": specs}, out_dir)
    for item in written:
        source = out_dir / item["source"]
        with source.open(encoding="utf-8", newline="") as stream:
            lines = list(csv.reader(stream))
        expected = 1 + 3 * len(months)
        if len(lines) != expected:
            raise ValueError(f"{item['name']}: source rows {len(lines)} != {expected}")
    return written, len(months)


def main() -> int:
    bundles = load_bundles()
    comparison = build_comparison(bundles)
    write_csv(OUT / "m3_comparison.csv", COMPARISON_COLUMNS, comparison)
    sensitivity = build_sensitivity(bundles)
    write_csv(
        OUT / "m3_sensitivity.csv",
        ("repo_id", "threshold", "cc_count", "functions", "rate"),
        sensitivity,
    )
    anomalies = build_anomalies(bundles)
    write_csv(OUT / "m3_anomalies.csv", tuple(anomalies[0].keys()), anomalies)
    written, month_count = build_figures(bundles)
    print("comparison matches A07/comparison.csv:", len(comparison), "rows")
    print("sensitivity rows:", len(sensitivity))
    print("anomaly rows:", len(anomalies), [(r["repo_id"], r["month"]) for r in anomalies])
    print("figures:", len(written), "months:", month_count)
    for item in written:
        print(" ", item["name"], item["svg"], item["png"], item["source"], item["points"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
