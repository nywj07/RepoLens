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


def b06(base=BASE):
    from experiments.perf.verify import compare_snapshot

    table = base/"B06-snapshots.md"
    if not table.exists():
        return [], ["B06: missing table"]
    records, pending, seen = [], [], set()
    for line in table.read_text(encoding="utf8").splitlines():
        cells = [s.strip() for s in line.strip("|").split("|")]
        if len(cells) != 8 or cells[0].lower() not in REPOS:
            continue
        name, month, ref, *metrics, status = cells
        repo = name.lower()
        key = (repo, month)
        require(key not in seen and month in ("2023-01", "2025-12"), "B06 month")
        seen.add(key)
        folder = base/"requests-v2" if repo == "requests" else base/"A07"/repo
        freeze = load(folder/"freeze.json")
        with (folder/"monthly_metrics.csv").open(encoding="utf8") as f:
            row, = [r for r in csv.DictReader(f) if r["month"] == month]
        seq = int(row["seq"])
        sha = (folder/"first-parent.txt").read_text().splitlines()[seq]
        require(ref.strip(chr(96)) == sha and status == "pass", "B06 SHA/status")
        roots = ["requests/", "src/requests/"] if repo == "requests" else [f"src/{repo}/"]
        scan, _, diffs = compare_snapshot(str(base.parents[1]/"repos"/repo), database(repo),
                                          sha, roots, seq, month)
        require(not any(diffs.values()) and not scan["parse_failures"]
                and all(scan[k] == freeze[k] for k in ("repo_id", "run_id", "config_digest"))
                and [str(scan[k]) for k in ("source_files", "parsed_files", "sloc", "functions")]
                == metrics, f"B06 {repo} {month}")
        records.append(sha)
    for repo in REPOS:
        for month in ("2023-01", "2025-12"):
            if (repo, month) not in seen:
                pending.append(f"B06: missing {repo} {month}")
    return records, pending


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
    scans, missing = b06()
    samples, delivery, pending = c05(HERE.parent/"cochange", index)
    return dict(functions=dict(checked=functions["total"], matched=functions["matched"],
                               discrepancies=functions["differences"]),
                links=links["summary"], monthly=audit(),
                valid_quarters={k:r["valid_quarters"] for k,r in quarters.items()},
                received_scans=scans,
                received_commits=samples, c05=delivery,
                pending=missing + pending,
                limitations=["Flask implicit class receivers", "Three missed edges vs automatic labels"])


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2))
