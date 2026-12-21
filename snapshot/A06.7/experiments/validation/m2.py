"""Reconcile the archived M2 batch. Run from the project root with -m."""
import csv
import json
import math
from hashlib import sha256
from pathlib import Path
from statistics import median

from experiments.perf.check_pairs import fingerprint
from repolens.app.preflight import _digest


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def benchmark(perf, base, freeze):
    machine = read(perf / "runs-paired.json")
    require(all(machine[k] for k in ("cpu", "os", "python", "git", "ram_bytes"))
            and machine["code"] == "d3f60fe3f672a0b991f21f03d4d2d3d8b1484505", "machine/version")
    pairs = read(perf / "paired-check.json")
    chain = (base / "first-parent.txt").read_text().splitlines()
    tables = {p.name: fingerprint(p) for p in base.glob("*.csv")}
    require(len(tables) == 7 and pairs["runs"] == 18, "table/trial count")
    for size in ("100", "500", "full"):
        hashes = pairs["hashes_without_run_id"][size]
        require(hashes.keys() == tables.keys() and (size == "100" or hashes == tables),
                f"table fingerprints {size}")
    trials = rows(perf / "runs-paired.csv")
    if len(trials) < 18:
        raise FileNotFoundError("incomplete trials")
    expected = {(s, c, str(i)) for s in ("100", "500", "full")
                for c in ("cold", "warm") for i in range(1, 4)}
    require(len(trials) == len({r["run_id"] for r in trials}) == 18 and
            {(r["size"], r["cache"], r["repeat"]) for r in trials} == expected, "trial keys")
    times = {}
    for r in trials:
        size, mode = r["size"], r["cache"]
        segment = chain[-101:] if size == "100" else chain
        key = f"{size}-{mode}"
        times.setdefault(key, []).append(float(r["elapsed_total_s"]))
        stages = json.loads(r["stage_seconds"])
        require(r["repo"] == "requests" and r["config_hash"] == freeze["config_digest"]
                and r["tip"] == freeze["tip"] and r["baseline"] == segment[0]
                and r["chain"] == _digest(segment) and int(r["n"]) == len(segment)-1
                and all(int(r[k]) > 0 for k in ("peak_rss_bytes", "db_bytes", "unique_blobs"))
                and all(stages[k] > 0 for k in ("preflight", "run", "export"))
                and 0 < times[key][-1] < math.inf, key)
        for kind in ("ast", "cst"):
            hits, lookups, parses, reused, failures = (int(r[f"{kind}_{field}"]) for field in
                ("hits", "lookups", "parses", "preheated", "failures"))
            require(lookups == hits + parses and lookups > 0 and not failures
                    and 0 <= reused <= hits and math.isclose(float(r[kind+"_hit_rate"]), hits/lookups)
                    and ((mode == "warm" and reused and not parses)
                         or (mode == "cold" and not reused and parses > 0)), key + kind)
    require({k: median(v) for k, v in times.items()} == pairs["medians_s"], "medians")
    for month, seq in (("2023-01", 5), ("2025-12", 135)):
        snap = read(perf / f"snapshot-{month}.json")
        scan = snap["scan"]
        require(snap["status"] == "pass" and snap["seq"] == seq
                and snap["sha"] == scan["rev"] == chain[seq] and snap["month"] == scan["month"] == month
                and all(scan[k] == freeze[k] for k in ("repo_id", "run_id", "config_digest"))
                and not scan["parse_failures"] and scan["functions"] > 0
                and all(scan[k] == snap["snapshot"][k] for k in
                        ("functions", "source_files", "sloc", "aligned", "docs", "annotated"))
                and all(snap["diffs"][k] == [] for k in ("only_db", "only_tree", "same_key_diff")),
                month)
    return pairs["medians_s"]


def verify_rates(base, audit, freeze):
    changes = rows(base / "cochange.csv")
    by_sha = {r["sha"]: r for r in changes}
    samples = rows(audit)
    if len(samples) < 10:
        raise FileNotFoundError("C04.5 samples")
    require(len(samples) == len({r["sha"] for r in samples}) == 10, "C04.5 sample count")
    fields = dict(S="S", T="T", lag3_status="lag3_status", distance="lag3_distance",
                  match_sha="lag3_match_sha", mapping_source="lag3_mapping_source",
                  module="matched_module", source_path="source_path", test_path="test_path")
    for sample in samples:
        row = by_sha.get(sample["sha"])
        require(row and sample["verified"] == "match" and sample["run_id"] == freeze["run_id"]
                and sample["seq"] == row["seq"] and row["S"] == "1"
                and all(sample["program_"+k] == sample["independent_"+k] == row[col]
                        for k, col in fields.items()), f"audit seq {sample['seq']}")
    month = "2023-08"
    subset = [r for r in changes if r["month"] == month]
    summary = read(base / "summary.json")["rates"][month]
    points = {r["label"]: float(r["value"]) for r in rows(base / "figures/rates.csv")
              if r["month"] == month}
    for i, label in enumerate(("sync", "lag3")):
        n, d = [sum(int(r[label + suffix]) for r in subset) for suffix in ("_num", "_den")]
        require((n, d) == ((1, 3), (1, 2))[i] and [n, d, n/d] == summary[i]
                and points[label] == n/d, label)


def evaluate(root):
    checkpoint = root / "docs/checkpoints"
    base = checkpoint / "requests-v2"
    result = {"status": "pending", "issues": []}
    try:
        manifest = read(base / "manifest.json")
        freeze = read(base / "freeze.json")
    except (OSError, ValueError) as exc:
        return dict(result, status="pending" if isinstance(exc, OSError) else "retest",
                    issues=[str(exc)])
    if not isinstance(freeze, dict):
        return dict(result, status="retest", issues=["invalid freeze"])
    result.update({k: freeze.get(k) for k in ("run_id", "config_digest", "tip", "study_id")})

    def package():
        require(sha256((base / "manifest.json").read_bytes()).hexdigest() ==
                "f503f681c9d4cb0512ddfc278af37e404a59ae8b5a79378b3a13263d0f9eb7ae", "manifest")
        for item in manifest["artifacts"]:
            path = base / item["rel_path"]
            require(sha256(path.read_bytes()).hexdigest() == item["sha256"], item["rel_path"])

    def acceptance():
        evidence = read(checkpoint / "requests-audit/joint.json")
        require(evidence["tested_commit"] == "207d5036497586ad90fab8002df33180f375f473"
                and evidence["run_id"] == freeze["run_id"] and evidence["differences"] == []
                and evidence["functions"] == 5 and evidence["edges"] == 6
                and evidence["identical_tables"] == 7 and evidence["paired_manifests"] == 18
                and all(evidence["tests"][k] == [n, 0, 0, 0] for k, n in
                        (("requests", 12), ("micro", 11), ("all", 260))), "A06.6")

    def performance():
        result["medians_s"] = benchmark(root / "experiments/perf", base, freeze)

    def archived_inputs():
        evidence = read(checkpoint / "requests-audit/joint.json")
        for name in ("perf/runs-paired.csv", "perf/paired-check.json", "cochange/audit.csv"):
            path = root / "experiments" / name
            if name.endswith(".csv") and len(rows(path)) < (18 if name.startswith("perf") else 10):
                raise FileNotFoundError(name)
            data = path.read_bytes().replace(b"\r\n", b"\n")
            require(sha256(data).hexdigest() == evidence["sha256_lf"][name], name)

    result["status"] = "pass"
    for name, check in (("package", package), ("A06", acceptance), ("B05", performance),
                        ("archive", archived_inputs),
                        ("C04/T12", lambda: verify_rates(
                            base, root / "experiments/cochange/audit.csv", freeze))):
        try:
            check()
        except (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError, csv.Error) as exc:
            result["issues"].append(f"{name}: {exc}")
            if not isinstance(exc, (OSError, KeyError)):
                result["status"] = "retest"
            elif result["status"] == "pass":
                result["status"] = "pending"
    return result


if __name__ == "__main__":
    report = evaluate(Path("."))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit({"pass": 0, "pending": 2, "retest": 1}[report["status"]])
