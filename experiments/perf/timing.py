"""性能计时脚本（B05.2）：测量整条流水线的分阶段资源开销。

固定结束版本，分别测 100 / 500 / 完整区间的运行耗时，并记录
冷缓存（清库）与热缓存（复用已有 DB）两种模式。输出 JSON 供存档。
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path


def measure(fn, *args) -> tuple[float, object]:
    t0 = time.perf_counter()
    result = fn(*args)
    elapsed = time.perf_counter() - t0
    return elapsed, result


def db_size_mb(db_path: Path) -> float:
    if not db_path.exists():
        return 0.0
    return db_path.stat().st_size / (1024 * 1024)


def run_timing(repo_path, db_path, *, limit=None, warm=False) -> dict:
    """构造最小 CLI 参数并调用 repolens run，测全链路耗时与库体积。

    说明：完整 Requests 全链路依赖 `configs/study.toml` 与 registry；
    本脚本测量的是可独立的“寄存器 + 试跑”路径。真实 Requests 全量
    实测在 Requests 仓库就绪后由 B05 手动补充。
    """
    db = Path(db_path)
    started_journal = None
    if not warm and db.exists():
        db.unlink()
    cmd = [sys.executable, "-m", "repolens", "run", "--config", "configs/study.toml",
           "--repo", "requests"]
    if limit:
        cmd += ["--limit", str(limit)]
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    elapsed = time.perf_counter() - t0
    size = db_size_mb(db)
    return {
        "limit": limit,
        "mode": "warm" if warm else "cold",
        "exit": proc.returncode,
        "elapsed_s": round(elapsed, 3),
        "db_size_mb": round(size, 3),
        "stdout_tail": proc.stdout.strip().splitlines()[-1:] if proc.stdout else [],
        "stderr_tail": proc.stderr.strip().splitlines()[-3:] if proc.stderr else [],
    }


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else "requests"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("perf_result.json")
    results = []
    for limit, warm in ((100, False), (500, False), (None, False), (None, True)):
        results.append(run_timing(repo, "perf_trial.sqlite", limit=limit, warm=warm))
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2, sort_keys=True),
                   encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False, indent=2, sort_keys=True))
