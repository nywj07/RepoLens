"""B05.2 Requests 预检清单：在运行前核对仓库与冻结配置。

不启动整条流水线，只做轻量只读核查并输出预检通过/待办清单，
供 M2/M3 在正式跑 Requests 前使用。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        stderr=subprocess.PIPE, encoding="utf-8", timeout=120,
    ).strip()


def preflight_requests(repo_path, *, config=None) -> dict:
    """对 Requests 仓库做只读预检，返回检查项与结论。"""
    repo = Path(repo_path).resolve()
    checks = {}
    checks["is_git"] = (repo / ".git").exists()
    if not checks["is_git"]:
        return {"ok": False, "checks": checks, "issues": ["not a git repository"]}

    checks["shallow"] = _git(repo, "rev-parse", "--is-shallow-repository") == "true"
    checks["object_format"] = _git(repo, "rev-parse", "--show-object-format")
    tip = _git(repo, "rev-parse", "--verify", "--end-of-options", "HEAD^{commit}")
    checks["tip_sha"] = tip
    counts = _git(repo, "rev-list", "--first-parent", "--count", "HEAD")
    checks["first_parent_count"] = int(counts)
    baseline = _git(repo, "rev-list", "--first-parent", "--max-parents=0", "HEAD",
                    ).splitlines()
    checks["roots"] = [b for b in baseline]

    # 统计生产/测试根目录是否存在请求源码
    paths = _git(repo, "ls-tree", "-r", "--name-only", tip).splitlines()
    for root_dir in ("requests", "src/requests", "tests"):
        checks[f"has_{root_dir.replace('/', '_')}"] = any(
            line.startswith(root_dir + "/") and line.endswith(".py")
            for line in paths
        )

    issues = []
    for name, ok in (
        ("is_git", checks["is_git"]), ("shallow", not checks["shallow"]),
    ):
        if not ok:
            issues.append(f"{name} 未通过")
    if not checks["shallow"] and checks["is_git"]:
        if checks["first_parent_count"] < 200:
            issues.append("历史过短：建议使用完整克隆")
    if not (checks["has_requests"] or checks["has_src_requests"]) or not checks["has_tests"]:
        issues.append("missing Requests source or test roots")
    checks["issues"] = issues
    return {"ok": not issues, "checks": checks, "issues": issues}


if __name__ == "__main__":
    import json
    path = sys.argv[1] if len(sys.argv) > 1 else "."
    result = preflight_requests(path)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
