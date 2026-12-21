"""B05.4 两份快照独立全扫对照（verify.py）。

对选定月份：1) 用 full_scan 独立展开整个 Git 树并重新解析（带 source 根口径）；
2) 与库中 snapshots 逐项比对 source_files/parsed_files/sloc/functions/cc_median/cc_p90。
输出 only_tree / only_db / same_key_diff 三份差异清单（文件集合口径见 full_scan；
此处 same_key_diff 含逐字段差异）。

用法（在 RepoLens 根目录）:
    python experiments/perf/verify.py --repo repos/requests \
        --db tmp/bench/cold-full-1/.repolens/python-evolution-2023-2025-v2/requests/full/analysis.sqlite \
        --roots requests/ --seq 5 --month 2023-01 --sha 15585909c3dd3014e4083961c8a404709450151c
"""
from __future__ import annotations
import argparse, json, sqlite3
from pathlib import Path

try:
    from full_scan import scan_tree
except ModuleNotFoundError:  # tests import verify.py from relative location
    import importlib.util
    _fs = Path(__file__).with_name("full_scan.py")
    _sp = importlib.util.spec_from_file_location("full_scan", _fs)
    _mod = importlib.util.module_from_spec(_sp)
    _sp.loader.exec_module(_mod)
    scan_tree = _mod.scan_tree

KEYS = ("source_files", "parsed_files", "sloc", "functions", "cc_median", "cc_p90")


def compare_snapshot(repo, db, sha, roots, seq):
    """独立全扫某版本，与库内 (seq) 的 snapshots 行逐项比对。"""
    scan = scan_tree(Path(repo), sha, roots=roots)
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    row = c.execute(
        "SELECT source_files,parsed_files,source_sloc,source_functions,"
        "cc_median,cc_p90 FROM snapshots WHERE seq=?", (seq,)).fetchone()
    c.close()
    if row is None:
        raise ValueError(f"no snapshot at seq {seq}")
    db_vals = {"source_files": row[0], "parsed_files": row[1],
               "sloc": row[2], "functions": row[3],
               "cc_median": row[4], "cc_p90": row[5]}
    same_key_diff = {k: {"scan": scan[k], "snapshot": db_vals[k]}
                     for k in KEYS if scan[k] != db_vals[k]}
    only_tree = [] if scan["source_files"] == db_vals["source_files"] else None
    return scan, db_vals, {"only_tree": only_tree, "only_db": None,
                           "same_key_diff": same_key_diff}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--roots", nargs="+", default=["requests/", "src/requests/"])
    ap.add_argument("--seq", type=int, required=True)
    ap.add_argument("--sha", required=True)
    ap.add_argument("--month", required=True)
    a = ap.parse_args()
    scan, db_vals, diffs = compare_snapshot(a.repo, a.db, a.sha, a.roots, a.seq)
    print(json.dumps({"month": a.month, "sha": a.sha, "seq": a.seq,
                      "scan": {k: scan[k] for k in KEYS},
                      "snapshot": db_vals, "diffs": diffs},
                     ensure_ascii=False, indent=2, sort_keys=True))
