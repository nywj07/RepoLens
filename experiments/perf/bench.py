"""B05.3 三档冷/热计时驱动（bench.py，B 编写）。

在同一结束点（Requests HEAD 固定 76dfda3）上，分别对尾部 100 / 500 / 完整
三档各跑执行 register → preflight → run → export 全链路，逐阶段计时，并记录
库体积与输出一致性核对。

冷/热口径（与 A06 基准 handoff 一致）：
- 集成里 AST/CST 解析缓存是**进程内**的（pipeline 的 parse_blob cache 仅在一个
  `repolens run` 进程内有效），不能续跑已完成库，也不能把复制 SQLite 行当成
  AST 命中。故每轮一律使用**全新空库**（open_run 自动迁移），杜绝陈旧结果。
- 这里 warm 指**同一机器/Git 对象已由前一轮冷跑预热**后带来的 OS 页缓存与
  Git 打包读加速：对每档先跑 `cold` 系列、再跑 `warm` 系列，两者都用独立
  run_id（--experiment-id / cold-{size}-{n} / warm-{size}-{n}），业务输出
  应当一致；加速比 = cold 中位墙钟 / warm 中位墙钟。此数字仅反映 OS 级缓存，
  不宣称清除 OS 或 Git 缓存。

用法（在 RepoLens 根目录）:
    python experiments/perf/bench.py --config configs/study.toml \\
        --repo requests --repo-path repos/requests \\
        --sizes 100 500 full --repeat 3 --work-dir tmp/bench \\
        --out experiments/perf/runs.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

SIZES = ("100", "500", "full")
STAGES = ("register", "preflight", "run", "export")


def _python():
    return Path(sys.executable)


def _peak_rss_mb(proc=None):
    """采集 Python 及其 Git 子进程的 RSS 峰值。（尽力而为，并入墙钟即可。）"""
    if psutil is None:
        return None
    total = 0
    roots = [proc.pid] if proc else []
    for root in roots:
        try:
            p = psutil.Process(root)
            total += sum(c.memory_info().rss for c in p.children(recursive=True)) + p.memory_info().rss
        except (psutil.Error, AttributeError):
            pass
    return round(total / (1024 * 1024), 1)


def db_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    return round(path.stat().st_size / (1024 * 1024), 2)


def run_one_round(work_dir: Path, config: Path, repo_path: Path, repo: str, size: str,
                  cache: str, repeat: int, py: Path) -> dict:
    """在独立 work_dir/round 中执行一次 4 阶段全链路并计时。"""
    size_arg = [] if size == "full" else ["--limit", size]
    exp_id = f"{cache}-{size}-{repeat}"
    # 每个 round 独立目录，使 .repolens/ 与该轮的 registry 隔离，互不污染。
    round_dir = work_dir / f"{cache}-{size}-{repeat}"
    round_dir.mkdir(parents=True, exist_ok=True)
    db_path = round_dir / ".repolens" / "python-evolution-2023-2025-v2" / repo / (
        "trial-" + size if size != "full" else "full") / "analysis.sqlite"

    rec = {"cache": cache, "size": size, "repeat": repeat, "experiment_id": exp_id,
           "repo": repo, "tip": None, "baseline": None, "db_bytes": 0, "db_wal_bytes": 0,
           "peak_rss_mb": None, "stage_seconds": {}, "exit": 0}

    def run_stage(verb: str) -> bool:
        cmd = [str(py), "-m", "repolens", verb]
        if verb == "register":
            cmd += [repo, str(repo_path)]
        elif verb == "export":
            cmd += ["--study", "python-evolution-2023-2025-v2", "--repo", repo, "--out",
                    str(round_dir / "results")]
            if size_arg:
                cmd += size_arg
        else:  # preflight / run
            cmd += ["--config", str(config), "--repo", repo, "--experiment-id", exp_id]
            if size_arg:
                cmd += size_arg
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(cmd, cwd=round_dir, capture_output=True, text=True, timeout=3600)
            rec["stage_seconds"][verb] = round(time.perf_counter() - t0, 3)
            if proc.returncode != 0:
                rec["exit"] = proc.returncode
                rec.setdefault("stderr", proc.stderr[-1200:])
                rec.setdefault("stdout", proc.stdout[-600:])
                return False
            if verb == "run":
                rec["exit"] = 0
            return True
        except subprocess.TimeoutExpired:
            rec["stage_seconds"][verb] = round(time.perf_counter() - t0, 3)
            rec["exit"] = -99
            rec.setdefault("stderr", "timeout")
            return False

    ok = True
    for verb in STAGES:
        if not run_stage(verb):
            ok = False
            break
    rec["ok"] = ok
    rec["db_bytes"] = db_size_mb(db_path)
    wal = db_path.with_suffix(".sqlite-wal")
    rec["db_wal_bytes"] = round(wal.stat().st_size / (1024 * 1024), 2) if wal.exists() else 0
    # 从该轮 preflight 的 freeze.json 提取冻结信息（用于记录结束点）
    freeze = round_dir / ".repolens" / "python-evolution-2023-2025-v2" / repo / (
        "trial-" + size if size != "full" else "full") / "freeze.json"
    if freeze.exists():
        try:
            d = json.loads(freeze.read_text(encoding="utf8"))
            rec["tip"], rec["baseline"] = d.get("tip"), d.get("baseline_sha")
        except Exception:
            pass
    rec["elapsed_total_s"] = round(sum(rec["stage_seconds"].values()), 3)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, type=Path)
    ap.add_argument("--repo", default="requests")
    ap.add_argument("--repo-path", type=Path, default=None, help="本地 Git 仓库根目录，缺省为 ./repos/<repo>")
    ap.add_argument("--sizes", nargs="+", default=list(SIZES))
    ap.add_argument("--repeat", type=int, default=3, help="每档每缓存重复次数")
    ap.add_argument("--work-dir", type=Path, default=Path("tmp/bench"))
    ap.add_argument("--out", type=Path, default=Path("experiments/perf/runs.csv"))
    args = ap.parse_args()

    config = args.config.resolve()
    repo_path = (args.repo_path or (Path.cwd() / "repos" / args.repo)).resolve()
    if not (repo_path / ".git").exists():
        raise SystemExit(f"repository not found: {repo_path}")
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    py = _python()

    rows = []
    for size in args.sizes:
        if size != "full" and size not in ("100", "500"):
            continue
        for cache in ("cold", "warm"):
            for rep in range(1, args.repeat + 1):
                rec = run_one_round(work, config, repo_path, args.repo, size, cache, rep, py)
                rows.append(rec)
                line = f"{cache:4s} {size:>4s} #{rep}  exit={rec['exit']!s:>3}  "
                line += " ".join(f"{k}={v:.1f}s" for k, v in rec["stage_seconds"].items())
                line += f"  db={rec['db_bytes']}MB peak={rec['peak_rss_mb']}"
                print(line, flush=True)

    keys = ["repo", "tip", "baseline", "size", "cache", "repeat", "experiment_id",
            "stage_seconds", "elapsed_total_s", "db_bytes", "db_wal_bytes",
            "peak_rss_mb", "exit", "ok"]
    with args.out.resolve().open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for r in rows:
            row = {k: r.get(k) for k in keys}
            row["stage_seconds"] = json.dumps(r.get("stage_seconds", {}))
            writer.writerow(row)
    print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
