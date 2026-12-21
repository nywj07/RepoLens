"""Audit published M3 data directly from archived bytes."""
from collections import Counter
import csv
import json
from pathlib import Path

from repolens.app.preflight import _digest
from repolens.app.publication import checksum
from repolens.app.study import freeze_study
from repolens.reporting.tables import TABLE_COLUMNS


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def rows(path, header=None):
    with path.open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream)
        if header:
            require(tuple(reader.fieldnames) == tuple(header), path.name)
        return list(reader)


def verify(folder, manifest, aggregate):
    for item in manifest["artifacts"]:
        require(checksum(folder/item["rel_path"]) == item["sha256"], item["rel_path"])
    tables = {}
    for name, header in TABLE_COLUMNS.items():
        table = rows(folder/(name+".csv"), header)
        require(len(table) == manifest["counts"][name], name)
        require(all(r.get("run_id", manifest["run_id"]) == manifest["run_id"] for r in table), name)
        tables[name] = table
    chain = (folder/"first-parent.txt").read_text().splitlines()
    require(chain == [r["sha"] for r in tables["revisions"]] and
            _digest(chain) == manifest["chain_digest"], "chain")
    changes = tables["cochange"]
    require(len(changes) == len(chain)-1 == manifest["change_count"], "length")
    statuses = Counter()
    for seq, row in enumerate(changes, 1):
        require(int(row["seq"]) == seq and row["sha"] == chain[seq], "sequence")
        s, t = int(row["S"]), int(row["T"])
        status = row["lag3_status"]
        allowed = ({"not_applicable"} if not s or t else
                   {"censored"} if seq+3 > len(changes) else {"hit", "miss", "unmapped"})
        require(status in allowed, f"window {seq}")
        statuses[status] += 1
        if status == "hit":
            distance = int(row["lag3_distance"])
            require(1 <= distance <= 3 and row["lag3_match_sha"] == chain[seq+distance]
                    and row["lag3_mapping_source"] in ("explicit", "heuristic"), "hit")
        else:
            require(not row["lag3_mapping_source"], "non-hit")
        require([int(row[k]) for k in ("sync_num", "sync_den", "lag3_num", "lag3_den")]
                == [s*t, s, int(status=="hit"), int(status in ("hit", "miss"))], "rates")
    summary = load(folder/"summary.json")
    points = {(r["month"], r["label"]): r["value"]
              for r in rows(folder/"figures/rates.csv")}
    months = [r["month"] for r in tables["monthly_metrics"]]
    require(months == [f"{y}-{m:02}" for y in range(2023, 2026) for m in range(1, 13)], "months")
    valid = sum(float(r["parse_rate"]) >= .95 for r in tables["monthly_metrics"])
    require(valid == int(aggregate["valid_months"]), "valid months")
    for month in ["all", *months]:
        subset = [r for r in changes if month == "all" or r["month"] == month]
        for i, key in enumerate(("sync", "lag3")):
            n, d = [sum(int(r[key+k]) for r in subset) for k in ("_num", "_den")]
            rate = n/d if d else None
            require(summary["rates"][month][i] == [n, d, rate], month)
            if month == "all":
                for row in (aggregate, tables["comparison"][0]):
                    require([int(row[key+"_num"]), int(row[key+"_den"]), float(row[key+"_rate"])]
                            == [n, d, rate], key)
            else:
                value = points[month, key]
                require((float(value) if value else None) == rate, "figure "+month)
    quarters = tables["quarterly_functions"]
    groups = [q for q in summary["quarters"] if q["stratum"] == "all"]
    require(len(groups) == 12, "quarters")
    for q in groups:
        subset = [r for r in quarters if r["quarter"] == q["quarter"]]
        excluded = Counter(r["reason"] for r in subset if r["included"] == "0")
        require(q["n"] == len(subset)-sum(excluded.values()) and q["exclusions"] == excluded,
                q["quarter"])
    return dict(valid=valid, quarterly_n=[q["n"] for q in groups], lag=dict(statuses),
                excluded=Counter(r["reason"] for r in quarters if r["included"] == "0"))


def audit(base=Path("docs/checkpoints")):
    package = base/"A07"
    index = load(package/"index.json")
    comparison = {r["repo_id"]: r for r in rows(package/"comparison.csv")}
    snapshot = load(base/"A07-freeze.json")
    require(_digest(snapshot["snapshot"]) == snapshot["digest"], "snapshot")
    members, results = [], {}
    for name in ("requests", "flask", "click"):
        folder = base/"requests-v2" if name == "requests" else package/name
        manifest = load(folder/"manifest.json")
        expected = snapshot["snapshot"][name]
        config = load(folder/"effective.json")
        require(checksum(folder/"manifest.json") == index[name]["manifest_sha256"]
                and index[name]["run_id"] == manifest["run_id"]
                and manifest["code_sha"] == index[name]["code"]
                and config == expected["config"], name)
        require(all(manifest[k] == expected[k] for k in
                    ("baseline_sha", "tip", "chain_digest", "config_digest")), name+" inputs")
        members.append(dict(manifest=manifest, config=config))
        results[name] = verify(folder, manifest, comparison[name])
    freeze_study(members[0]["config"], members)
    return results


def trace(folder, database):
    """Trace the first median to an active source instance and original Git text."""
    from contextlib import closing
    import sqlite3
    import statistics
    import subprocess

    manifest = load(folder/"manifest.json")
    point = rows(folder/"figures/complexity.csv")[0]
    month = rows(folder/"monthly_metrics.csv")[0]
    seq = int(month["seq"])
    sha = (folder/"first-parent.txt").read_text().splitlines()[seq]
    with closing(sqlite3.connect(database.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        data = db.execute("""SELECT cc,path,qualified_name,start_line,end_line
            FROM function_intervals JOIN function_defs USING(analysis_id,local_key)
            WHERE run_id=? AND role='source' AND start_seq<=? AND (end_seq IS NULL OR end_seq>?)
            ORDER BY path,start_line""", (manifest["run_id"], seq, seq)).fetchall()
    median = statistics.median(r[0] for r in data)
    require(point["label"] == "cc_median" and point["month"] == month["month"] and
            float(point["value"]) == median == float(month["cc_median"]), "median")
    cc, path, name, line, end = next(r for r in data if r[0] == median)
    source = subprocess.check_output(["git", "-C", "repos/"+manifest["repo_id"],
                                      "show", sha+":"+path]).decode("utf8").splitlines()
    require(any("def "+name.split(".")[-1]+"(" in s for s in source[line-1:end]), name)
    return dict(month=point["month"], seq=seq, sha=sha, path=path, name=name, line=line, cc=cc)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
