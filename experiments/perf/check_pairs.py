"""Reconcile paired measurements against the frozen sequence and CSV bodies."""
import argparse
import csv
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from statistics import median


def fingerprint(path):
    with path.open(encoding="utf8", newline="") as f:
        reader = csv.DictReader(f)
        digest = hashlib.sha256()
        digest.update(json.dumps(reader.fieldnames).encode())
        for row in reader:
            row.pop("run_id", None)
            digest.update(json.dumps(row, sort_keys=True).encode())
        return digest.hexdigest()


def check(rows, work, reference, repeats):
    freeze = json.loads((reference/"freeze.json").read_bytes())
    chain = (reference/"first-parent.txt").read_text().splitlines()
    expected = {(size, mode, str(i)) for size in ("100","500","full")
                for mode in ("cold","warm") for i in range(1, repeats+1)}
    ids = set()
    times = defaultdict(list)
    tables = {p.name: fingerprint(p) for p in reference.glob("*.csv")}
    if len(tables)!=7:
        raise ValueError("incomplete frozen export")
    signatures = {}
    for row in rows:
        size, mode, rep = row["size"], row["cache"], row["repeat"]
        key = size, mode, rep
        if key not in expected or row["run_id"] in ids:
            raise ValueError("duplicate or unexpected measurement")
        expected.remove(key)
        ids.add(row["run_id"])
        n = min(len(chain)-1, int(size) if size!="full" else len(chain)-1)
        segment = chain[-n-1:]
        digest = hashlib.sha256(json.dumps(segment, separators=(",",":")).encode()).hexdigest()
        if (row["chain"]!=digest or row["baseline"]!=segment[0] or row["tip"]!=segment[-1]
                or int(row["n"])!=n or row["config_hash"]!=freeze["config_digest"]
                or min(int(row["peak_rss_bytes"]),int(row["db_bytes"]))<=0):
            raise ValueError(f"invalid input or missing resources {key}")
        for kind in ("ast", "cst"):
            total, hits, parses, reused, failed = (
                int(row[kind+"_"+k]) for k in ("lookups","hits","parses","preheated","failures"))
            if (total!=hits+parses or failed or not total or not 0<=reused<=hits
                    or (mode=="warm" and (not reused or parses))
                    or (mode=="cold" and (reused or not parses))):
                raise ValueError(f"cache mismatch {key}, {kind}")
        output = work/f"{mode}-{size}-{rep}"/"results"
        manifest = json.loads((output/"manifest.json").read_bytes())
        if (manifest["run_id"]!=row["run_id"] or manifest["ref_sha"]!=freeze["ref_sha"]
                or manifest["chain_digest"]!=digest or manifest["config_digest"]!=row["config_hash"]
                or manifest["experiment_id"]!=row["experiment_id"]):
            raise ValueError(f"manifest mismatch {key}")
        current = {name:fingerprint(output/name) for name in tables}
        if current!=signatures.setdefault(size,current) or (n==len(chain)-1 and current!=tables):
            raise ValueError(f"CSV mismatch {key}")
        times[size,mode].append(float(row["elapsed_total_s"]))
    if expected:
        raise ValueError(f"missing measurements {expected}")
    return dict(runs=len(ids), medians_s={f"{size}-{mode}":median(v)
                                         for (size,mode),v in times.items()},
                hashes_without_run_id=signatures)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=Path, default=Path("tmp/bench"))
    ap.add_argument("--csv", type=Path, default=Path("experiments/perf/runs-paired.csv"))
    ap.add_argument("--repeat", type=int, default=3)
    args = ap.parse_args()
    with args.csv.open(encoding="utf8", newline="") as stream:
        print(json.dumps(check(csv.DictReader(stream), args.work_dir,
                               Path("docs/checkpoints/requests-v2"), args.repeat), indent=2))
