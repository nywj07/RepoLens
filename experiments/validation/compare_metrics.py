"""Read-only comparison to source labels locked before opening SQLite."""
from contextlib import closing
import csv
from hashlib import sha256
from pathlib import Path
import sqlite3

from .sample import HERE


def database(repo):
    if repo == "requests":
        return Path("worklog/A/evidence/A06.4/requests-v2.sqlite")
    return Path("tmp/A07-release")/(repo+".sqlite")


def connect(repo):
    return closing(sqlite3.connect(database(repo).resolve().as_uri()+"?mode=ro", uri=True))


def check():
    path = HERE/"labels.csv"
    if sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != (
            "334a64c25abdc1ca8d7c92a88a28dc1807498d96494f6abaff2d76090df9492d"):
        raise ValueError("label drift")
    with path.open(encoding="utf8", newline="") as f:
        labels = list(csv.DictReader(f))
    differences = []
    for row in labels:
        repo, sha, file, line = row["id"].split(":")
        with connect(repo) as db:
            seq, = db.execute("SELECT seq FROM revisions WHERE sha=?", (sha,)).fetchone()
            if not db.execute("SELECT 1 FROM snapshots WHERE seq=?", (seq,)).fetchone():
                raise ValueError("not month end")
            data, = db.execute("""SELECT params,sloc,depth,cc,has_docstring,annotated_params,
                    has_return_annotation,fully_annotated,lineage_id,start_seq
                    FROM function_intervals JOIN function_defs USING(analysis_id,local_key)
                    WHERE path=? AND qualified_name=? AND occurrence=? AND start_line=? AND end_line=?
                    AND start_seq<=? AND (end_seq IS NULL OR end_seq>?)""",
                    (file,row["name"],row["occurrence"],line,row["end"],seq,seq))
            hits = sorted(r[0] for r in db.execute(
                "SELECT rule_id FROM smell_hits WHERE lineage_id=? AND start_seq=?", data[-2:]))
            keys = ("params","sloc","depth","cc","doc","annotated","returns","fully")
            if data[:-2] != tuple(int(row[k]) for k in keys) or hits != row["rules"].split():
                delta = {k: dict(expected=int(row[k]), observed=v)
                         for k, v in zip(keys, data[:-2]) if int(row[k]) != v}
                if hits != row["rules"].split():
                    delta["rules"] = dict(expected=row["rules"].split(), observed=hits)
                differences.append(dict(id=row["id"], changes=delta))
    return dict(total=len(labels), matched=len(labels)-len(differences), differences=differences)


def receiver_instances():
    """Describe the scope of the implicit receiver discrepancy in the frozen data."""
    from .draw import git, definitions
    from .metrics_check import measure

    affected = []
    for repo in ("requests", "flask", "click"):
        with connect(repo) as db:
            for month, sha, path, name, line, params, full in db.execute("""
                SELECT month,sha,path,qualified_name,start_line,params,fully_annotated
                FROM snapshots JOIN revisions USING(run_id,seq)
                JOIN function_intervals i USING(run_id) JOIN function_defs USING(analysis_id,local_key)
                WHERE start_seq<=seq AND (end_seq IS NULL OR end_seq>seq)
                  AND qualified_name GLOB '*.__init_subclass__' ORDER BY month,path"""):
                text = git(repo, "show", sha+":"+path).decode("utf-8-sig")
                node, = [n for q,n,_ in definitions(text) if q==name and n.lineno==line]
                result = measure(text, node, True)
                if (params, full) != (result["params"], result["fully"]):
                    affected.append(dict(repo=repo, month=month, name=name, line=line,
                                         params=params, expected_params=result["params"],
                                         fully=full, expected_fully=result["fully"]))
    return affected


if __name__ == "__main__":
    import json
    print(json.dumps(dict(**check(), receiver_instances=receiver_instances()), indent=2))
