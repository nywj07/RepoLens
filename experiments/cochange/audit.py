"""C05 audit sampling scaffold.

Real independent verification must read frozen Git trees (A07). This module
only selects deterministic samples and writes the audit table with the
independent columns left blank for that manual check. Empty verification
columns must never be reported as a pass.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from repolens.statistics.comparison import sample_starts

AUDIT_COLUMNS = (
    "run_id", "seq", "sha", "month", "S", "T", "is_merge", "lag3_status",
    "stratum", "independent_S", "independent_T", "independent_status",
    "verified", "note",
)


def audit_records(rows, seed: int = 20231201, n: int = 30) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for row in sample_starts(rows, seed, n):
        records.append(
            {
                "run_id": row["run_id"],
                "seq": row["seq"],
                "sha": row["sha"],
                "month": row["month"],
                "S": row["S"],
                "T": row["T"],
                "is_merge": row.get("is_merge"),
                "lag3_status": row["lag3_status"],
                "stratum": row["stratum"],
                "independent_S": "",
                "independent_T": "",
                "independent_status": "",
                "verified": "",
                "note": "",
            }
        )
    return records


def write_audit(rows, path: str | Path, seed: int = 20231201, n: int = 30) -> list[dict[str, object]]:
    records = audit_records(rows, seed, n)
    with Path(path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(AUDIT_COLUMNS))
        writer.writeheader()
        writer.writerows(records)
    return records


def read_rows(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Select deterministic audit rows")
    parser.add_argument("cochange_csv")
    parser.add_argument("out_csv")
    parser.add_argument("--seed", type=int, default=20231201)
    parser.add_argument("--n", type=int, default=30)
    args = parser.parse_args(argv)

    records = write_audit(read_rows(args.cochange_csv), args.out_csv, args.seed, args.n)
    print(f"wrote {len(records)} rows to {args.out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
