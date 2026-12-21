"""B05 paired trials. Timers inside run/export overlap the outer CLI wall time."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import tomllib

import psutil

ROOT = Path(__file__).resolve().parents[2]
WORKER = Path(__file__).with_name("worker.py")
INTERVAL = 0.1


def measure(cmd, cwd, log):
    peak = 0
    start = time.perf_counter()
    with log.open("wb") as stream, subprocess.Popen(
        cmd, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT,
        env=dict(os.environ, PYTHONPATH=str(ROOT/"src"), PYTHONUTF8="1")
    ) as proc:
        while proc.poll() is None:
            if time.perf_counter()-start > 3600:
                proc.kill()
                raise TimeoutError(log.name)
            try:
                parent = psutil.Process(proc.pid)
                rss = parent.memory_info().rss
                for child in parent.children(recursive=True):
                    try:
                        rss += child.memory_info().rss
                    except psutil.Error:
                        continue
                peak = max(peak, rss)
            except psutil.Error:
                pass
            try:
                proc.wait(timeout=INTERVAL)
            except subprocess.TimeoutExpired:
                pass
        if proc.returncode or not peak:
            raise RuntimeError(f"stage failed or RSS unavailable: {log}")
    return round(time.perf_counter()-start, 4), peak


def normalized(path):
    with path.open(encoding="utf8", newline="") as f:
        return [{k:v for k,v in row.items() if k != "run_id"} for row in csv.DictReader(f)]


def trial(work, cfg, repo_path, repo, size, repeat, warm, study):
    label = "warm" if warm else "cold"
    exp = f"{label}-{size}-{repeat}"
    folder = work/exp
    folder.mkdir()
    pair = work/f"cold-{size}-{repeat}"
    seed = str(pair/"cache.json") if warm else "-"
    limit = [] if size == "full" else ["--limit", size]
    common = ["--config", str(cfg), "--repo", repo, "--experiment-id", exp, *limit]
    commands = dict(register=[repo, str(repo_path)], preflight=common, run=common,
                    export=["--study",study,"--repo",repo,"--out","results",*limit])
    times, stats, peak = Counter(), Counter(), 0
    for verb, args in commands.items():
        prefix = [sys.executable, "-m", "repolens"]
        if verb in ("run", "export"):
            prefix = [sys.executable, str(WORKER), seed if verb=="run" else "-"]
        if verb == "preflight":
            start = time.perf_counter()
        times[verb], rss = measure([*prefix, verb, *args], folder, folder/(verb+".log"))
        peak = max(peak, rss)
    elapsed = time.perf_counter()-start
    for name in ("run", "export"):
        metrics = json.loads((folder/(name+".json")).read_bytes())
        stats.update(metrics["stats"])
        times.update(metrics["seconds"])
    out = folder/"results"
    m = json.loads((out/"manifest.json").read_bytes())
    db = folder/".repolens"/study/repo/("trial-"+size if limit else "full")/"analysis.sqlite"
    wal = db.with_suffix(".sqlite-wal")
    rec = dict(repo=repo, size=size, cache=label, repeat=repeat, experiment_id=exp,
               run_id=m["run_id"], tip=m["tip"], baseline=m["baseline_sha"],
               n=m["change_count"], config_hash=m["config_digest"], chain=m["chain_digest"],
               elapsed_total_s=round(elapsed,4), peak_rss_bytes=peak, db_bytes=db.stat().st_size,
               db_wal_bytes=wal.stat().st_size if wal.exists() else 0,
               stage_seconds=json.dumps({k:round(v,5) for k,v in times.items()}),
               unique_blobs=stats["unique_blobs"])
    for kind in ("ast","cst"):
        for suffix in ("lookups","hits","preheated","parses","failures"):
            key = kind+"_"+suffix
            rec[key] = stats[key]
        n = rec[kind+"_lookups"]
        rec[kind+"_hit_rate"] = rec[kind+"_hits"]/n if n else None
        if warm and n and not rec[kind+"_preheated"]:
            raise ValueError("no warm hits for "+kind)
    if warm:
        other = json.loads((pair/"results/manifest.json").read_bytes())
        if m["run_id"] == other["run_id"] or any(
                m[k]!=other[k] for k in ("chain_digest","config_digest","counts")):
            raise ValueError("inconsistent pair")
        files = list(out.glob("*.csv"))
        if len(files)!=7 or any(normalized(p)!=normalized(pair/"results"/p.name) for p in files):
            raise ValueError("CSV mismatch")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, type=Path)
    ap.add_argument("--repo", default="requests")
    ap.add_argument("--repo-path", type=Path)
    ap.add_argument("--sizes", nargs="+", choices=["100","500","full"], default=["100","500","full"])
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--work-dir", type=Path, default=Path("tmp/bench"))
    ap.add_argument("--out", type=Path, default=Path("experiments/perf/runs-paired.csv"))
    args = ap.parse_args()
    if args.repeat < 1:
        ap.error("positive repeat required")
    cfg = args.config.resolve()
    study = tomllib.loads(cfg.read_text(encoding="utf8"))["study"]["id"]
    repo = (args.repo_path or Path("repos")/args.repo).resolve()
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    meta = dict(python=platform.python_version(), os=platform.platform(), cpu=platform.processor(),
                cores=psutil.cpu_count(), ram_bytes=psutil.virtual_memory().total,
                psutil=psutil.__version__, interval_s=INTERVAL,
                git=subprocess.check_output(["git","--version"],text=True).strip(),
                code=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip())
    with args.out.open("x", newline="", encoding="utf8") as f:
        args.out.with_suffix(".json").write_text(json.dumps(meta,indent=2))
        writer = None
        for size in args.sizes:
            for rep in range(1,args.repeat+1):
                for warm in (False,True):
                    row = trial(work,cfg,repo,args.repo,size,rep,warm,study)
                    if writer is None:
                        writer = csv.DictWriter(f,fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                    f.flush()
                    print(row["experiment_id"],row["elapsed_total_s"],flush=True)


if __name__ == "__main__":
    main()
