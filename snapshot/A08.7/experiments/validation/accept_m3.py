"""A08.7. Run from the evidence checkout with a separate clean main and interpreter."""
import argparse
import csv
import json
from pathlib import Path
import re
import subprocess

from .inventory import HERE, REPOS, inventory, require


def score(data, tests):
    if any(v is False for v in tests.values()):
        return "retest"
    if data["pending"] or not all(tests.get(k) for k in ("micro", "full")):
        return "pending"
    counts = (data["functions"]["checked"], data["links"]["decided"] +
              data["links"]["undecidable"], len(set(data["received_scans"])),
              len(data["received_commits"]))
    if any(n > target for n, target in zip(counts, (15, 30, 6, 30))):
        return "retest"
    return "pass" if counts == (15, 30, 6, 30) else "pending"


def accept(root, python):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args], text=True).strip()

    revision = git("rev-parse", "HEAD")
    require(revision == git("rev-parse", "origin/main") and not git("status", "--porcelain")
            and not git("ls-files", "worklog"), "clean main")
    tests = {}
    for name, args in [("micro", ["tests.acceptance.test_micro_repo"]),
                       ("full", ["discover", "-s", "tests"])]:
        result = subprocess.run([python, "-m", "unittest", *args], cwd=root,
                                stderr=subprocess.PIPE, stdout=subprocess.DEVNULL)
        count = re.search(rb"Ran (\d+) tests?", result.stderr)
        tests[name] = (int(count[1]) if not result.returncode and count
                       and result.stderr.rstrip().endswith(b"OK") else False)
    data = inventory()
    if not data["pending"]:
        with (HERE.parent/"cochange/m3_comparison.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        require(len(rows) == 3 and {r["repo_id"] for r in rows} == set(REPOS), "RQ4 repos")
        for row in rows:
            repo = row["repo_id"]
            metrics = data["monthly"][repo]
            lag = metrics["lag"]
            require(int(row["common_months"]) == metrics["valid"] == 36
                    and int(row["lag3_num"]) == lag["hit"]
                    and int(row["lag3_den"]) == lag["hit"] + lag["miss"]
                    and int(row["sync_den"]) == lag["hit"] + lag["miss"] +
                    lag.get("censored", 0) + int(row["sync_num"]), repo+" denominators")
    return dict(status=score(data, tests), baseline=revision, tests=tests, pending=data["pending"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("python", type=Path)
    args = parser.parse_args()
    try:
        report = accept(args.root.resolve(), args.python.resolve())
    except FileNotFoundError:
        report = dict(status="pending", reason="missing local input")
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        report = dict(status="retest", reason=str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["status"] == "pass" else 1)
