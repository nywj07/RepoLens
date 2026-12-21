"""Collect both completed runs. Keep SQLite assets outside Git."""
import csv
import json
import shutil
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from repolens.app.study import freeze_study
from repolens.statistics.comparison import compare

BASE = Path("docs/checkpoints")
DEST = BASE / "A07"
ASSETS = Path("tmp/A07-release")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def database(name, manifest):
    source = Path(".repolens") / manifest["study_id"] / name / "full/analysis.sqlite"
    target = ASSETS / (name + ".sqlite")
    if not target.exists():
        with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(target)) as dst:
                src.backup(dst)
                dst.execute("UPDATE repositories SET local_path=?", ("repos/"+name,))
                dst.commit()
                dst.execute("VACUUM")
    with closing(sqlite3.connect(target.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "integrity")
        require(db.execute("SELECT repo_id,local_path FROM repositories").fetchall() ==
                [(name, "repos/"+name)], "path")
        require(db.execute("SELECT run_id,status,checkpoint_seq FROM analysis_runs").fetchall() ==
                [(manifest["run_id"], "complete", manifest["change_count"])], "run")
        require(db.execute("SELECT count(*) FROM snapshots").fetchone() == (36,), "months")
    data = target.read_bytes()
    require(str(Path.cwd()).encode() not in data and b"Users\\" not in data, "local path")
    return sha256(data).hexdigest()


def collect():
    ASSETS.mkdir(exist_ok=True, parents=True)
    frozen = json.loads((BASE/"A07-freeze.json").read_bytes())["snapshot"]
    members, bundles, index = [], [], {}
    for name in ("requests", "flask", "click"):
        folder = BASE/"requests-v2" if name == "requests" else Path("results")/name
        manifest = json.loads((folder/"manifest.json").read_bytes())
        config = json.loads((folder/"effective.json").read_bytes())
        for key in ("tip", "baseline_sha", "chain_digest", "config_digest", "change_count"):
            require(manifest[key] == frozen[name][key], name+" "+key)
        require(config == frozen[name]["config"], name+" config")
        for item in manifest["artifacts"]:
            require(sha256((folder/item["rel_path"]).read_bytes()).hexdigest() == item["sha256"],
                    item["rel_path"])
        members.append(dict(manifest=manifest, config=config))
        index[name] = dict(run_id=manifest["run_id"], code=manifest["code_sha"],
                           manifest_sha256=sha256((folder/"manifest.json").read_bytes()).hexdigest())
        if name != "requests":
            index[name]["sqlite_sha256"] = database(name, manifest)
        tables = {}
        for table in ("monthly_metrics", "cochange"):
            with (folder/(table+".csv")).open(encoding="utf8", newline="") as f:
                tables[table] = list(csv.DictReader(f))
        for r in tables["monthly_metrics"]:
            for k in ("cc_median", "cc_p90", "cc_gt_10_rate", "smell_density", "parse_rate"):
                r[k] = float(r[k]) if r[k] else None
        for r in tables["cochange"]:
            for k in ("sync_num", "sync_den", "lag3_num", "lag3_den"):
                r[k] = int(r[k])
        bundles.append(dict(repo_id=name, monthly=tables["monthly_metrics"], cochange=tables["cochange"]))
    freeze_study(members[0]["config"], members)
    rows = compare(bundles, dict(study_id=manifest["study_id"], period_start="2023-01",
                                 period_end="2025-12", min_parse_rate=0.95))
    stage = ASSETS / "package"
    stage.mkdir(exist_ok=True)
    for name in ("flask", "click"):
        shutil.copytree(Path("results")/name, stage/name, dirs_exist_ok=True)
    with (stage/"comparison.csv").open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (stage/"index.json").write_text(json.dumps(index, indent=2), encoding="utf8")
    if DEST.exists():
        raise FileExistsError(DEST)
    stage.rename(DEST)
    print(json.dumps(index, indent=2))


if __name__ == "__main__":
    collect()
