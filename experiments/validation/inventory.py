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
    with (HERE.parent/"cochange/audit.csv").open(encoding="utf8", newline="") as f:
        samples = list(csv.DictReader(f))
    require(all(s["verified"]=="match" for s in samples), "C audit")
    return dict(functions=dict(checked=functions["total"], matched=functions["matched"],
                               discrepancies=functions["differences"]),
                links=links["summary"], monthly=audit(),
                valid_quarters={k:r["valid_quarters"] for k,r in quarters.items()},
                received_scans=[s["sha"] for s in scans],
                received_commits=[s["sha"] for s in samples],
                pending=["B06: Flask and Click early and late full scans (4)",
                         "C05: Flask and Click independent source-change audits (20) and figures"],
                limitations=["Flask implicit class receivers", "Three missed edges vs automatic labels"])


if __name__ == "__main__":
    print(json.dumps(inventory(), indent=2))
