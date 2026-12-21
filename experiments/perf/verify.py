"""Compare uncached Git tree records with a single frozen monthly snapshot."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
from repolens.storage.reader import StorageReader
if __name__ == "__main__":
    from full_scan import add_function, scan_tree
else:
    from experiments.perf.full_scan import add_function, scan_tree


def differences(tree, saved):
    return dict(only_tree=sorted(tree.keys()-saved.keys()),
                only_db=sorted(saved.keys()-tree.keys()),
                same_key_diff=[dict(key=k, tree=tree[k], db=saved[k])
                               for k in sorted(tree.keys() & saved.keys()) if tree[k]!=saved[k]])


def compare_snapshot(repo, db, sha, roots, seq, month=None):
    tree, saved = {}, {}
    scan = scan_tree(repo, sha, roots=roots, details=tree)
    with closing(sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT s.run_id, month, source_files, parsed_files, source_sloc AS sloc,
                   source_functions AS functions, cc_median, cc_p90, high_cc_count AS cc_gt_10,
                   cst_aligned_count AS aligned, doc_count AS docs, annotated_count AS annotated,
                   a.repo_id, a.config_json, r.bucket_time
            FROM snapshots s JOIN revisions r USING(run_id,seq)
            JOIN analysis_runs a USING(run_id)
            WHERE s.seq=? AND r.sha=? AND (? IS NULL OR month=?) AND a.status='complete'
            """, (seq, sha, month, month)).fetchall()
    if len(rows)!=1:
        raise ValueError("expected one completed run matching month, seq and SHA")
    row = dict(rows[0])
    cfg = json.loads(row.pop("config_json"))
    run_id = row.pop("run_id")
    for field in ("month", "repo_id", "bucket_time"):
        scan[field] = row.pop(field)
    scan["run_id"] = run_id
    scan["config_digest"] = hashlib.sha256(
        json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    snapshot = StorageReader(run_id, db).snapshot_inputs(run_id, seq)
    for file in snapshot.files:
        if file.role == "source":
            saved[("file",file.path)] = (file.status, file.file_sloc)
    for item in snapshot.functions:
        if item.role == "source":
            add_function(saved, item.path, item.definition, item.cst,
                         [hit.rule_id for hit in item.smell_hits])
    for name, value in row.items():
        tree[("summary",name)] = scan[name]
        saved[("summary",name)] = value
    return scan, row, differences(tree, saved)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--roots", nargs="+", default=["requests/", "src/requests/"])
    ap.add_argument("--seq", type=int, required=True)
    ap.add_argument("--sha", required=True)
    ap.add_argument("--month", required=True)
    ap.add_argument("--freeze", type=Path, default=Path(__file__).resolve().parents[2]
                    / "docs/checkpoints/requests-v2/freeze.json")
    a = ap.parse_args()
    try:
        freeze = json.loads(a.freeze.read_bytes())
        chain = a.freeze.with_name("first-parent.txt").read_text().splitlines()
        digest = hashlib.sha256(json.dumps(chain, separators=(",", ":")).encode()).hexdigest()
        if (digest != freeze["chain_digest"] or not 0 <= a.seq < len(chain)
                or chain[a.seq] != a.sha):
            raise ValueError("frozen sequence or SHA mismatch")
        scan, snapshot, diffs = compare_snapshot(a.repo, a.db, a.sha, a.roots, a.seq, a.month)
        if any(scan[k] != freeze[k] for k in ("repo_id", "config_digest", "run_id")):
            raise ValueError("snapshot belongs to another freeze")
    except (KeyError, ValueError, OSError, sqlite3.Error, subprocess.CalledProcessError) as exc:
        print(json.dumps(dict(status="pending", reason=str(exc))))
        raise SystemExit(2)
    status = "pending" if scan["parse_failures"] or not scan["source_files"] else (
        "retest" if any(diffs.values()) else "pass")
    print(json.dumps(dict(month=a.month, sha=a.sha, seq=a.seq, status=status,
                          scan=scan, snapshot=snapshot, diffs=diffs),
                     ensure_ascii=False, indent=2, sort_keys=True))
    raise SystemExit(0 if status=="pass" else 1)
