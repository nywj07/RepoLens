"""A08.6 evidence inventory for the frozen batch, before joint sign-off."""
import csv
from hashlib import sha256
import json

from .audit_m3 import audit, load, require
from .compare_metrics import check, receiver_instances, database
from .draw import REPOS
from .link_audit import evaluate
from .quarter_audit import rebuild
from .sample import HERE, BASE
from .m2 import evaluate as m2


def c05(folder, index):
    samples, pending = [], []
    counts = dict.fromkeys(REPOS, 0)
    seen = set()
    audit_file = folder/"audit-m3.csv"
    if audit_file.is_file():
        with audit_file.open(encoding="utf8", newline="") as f:
            for row in csv.DictReader(f):
                repo, sha = row["repo_id"], row["sha"]
                require(repo in counts and row["run_id"] == index[repo]["run_id"], "C run")
                require((repo, sha) not in seen and len(sha) == 40, "duplicate or invalid C sample")
                require(row["verified"] == "match" and row["independent_S"] == "1"
                        and all(row[k] == row[k.replace("program_", "independent_", 1)]
                                for k in row if k.startswith("program_")), "C audit mismatch")
                seen.add((repo, sha))
                counts[repo] += 1
                samples.append(sha)
    for repo, count in counts.items():
        require(count <= 10, "unexpected C sample count")
        if count < 10:
            pending.append(f"C05: {repo} missing {10-count} samples")
    figures = [f"figures/rq4_{metric}_rate.{ext}"
               for metric in ("sync", "lag3", "cc_gt_8", "cc_gt_10", "cc_gt_12")
               for ext in ("csv", "png", "svg")]
    files = figures + ["m3_comparison.csv", "m3_sensitivity.csv", "m3_anomalies.csv"]
    received = []
    for name in files:
        path = folder/name
        if path.is_file() and path.stat().st_size:
            received.append(name)
        else:
            pending.append("C05: missing "+name)
    return samples, dict(counts=counts, files=received), pending


def inventory():
    require(m2(BASE.parents[1])["status"] == "pass", "M2")
    index = load(BASE/"A07/index.json")
    for repo in REPOS:
        expected = ("c74c26a830f3e0ad47be4603962ef9b1e3ae239359ddba2142c701718dc44dc0"
                    if repo=="requests" else index[repo]["sqlite_sha256"])
        require(sha256(database(repo).read_bytes()).hexdigest() == expected, repo+" database")
    functions = dict(**check(), receiver_instances=receiver_instances())
    require(functions == load(HERE/"metric-audit.json"), "function report")
    links = evaluate()
    require(json.loads(json.dumps(links)) == load(HERE/"link-audit.json"), "link report")
    quarters = {repo: rebuild(repo) for repo in REPOS}
    require(quarters == load(HERE/"quarter-audit.json"), "quarter report")
    perf = HERE.parent/"perf"
    scans = [load(perf/f"snapshot-{month}.json") for month in ("2023-01", "2025-12")]
    samples, delivery, pending = c05(HERE.parent/"cochange", index)
    return dict(functions=dict(checked=functions["total"], matched=functions["matched"],
                               discrepancies=functions["differences"]),
                links=links["summary"], monthly=audit(),
                valid_quarters={k:r["valid_quarters"] for k,r in quarters.items()},
                received_scans=[s["sha"] for s in scans],
                received_commits=samples, c05=delivery,
                pending=["B06: Flask and Click early and late full scans (4)", *pending],
                limitations=["Flask implicit class receivers", "Three missed edges vs automatic labels"])


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2))
