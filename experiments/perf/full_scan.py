"""独立全量扫描脚本（B05.2）：不依赖流水线缓存，从 Git 直接展开并统计。

用作快照对照：对指定版本（或每个月末版本）从头解析生产 .py，统计
SLOC、函数数、CC 分布等，输出可与 save_month 快照比对的 JSON。
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from repolens.analysis.metrics import SourceLines

_EXCLUDE = {"vendor", "vendored", "build", ".venv", "__pycache__", "dist", ".git"}
_MAX_BYTES = 2_097_152


def _git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        timeout=300,
    )


def scan_tree(repo_path, rev="HEAD", roots=None) -> dict:
    """独立展开 rev 的文件树，逐一 AST 解析生产 .py，得到全扫描统计。

    roots 为生产源目录（如 ["requests/", "src/requests/"]）。缺省时统计所有
    非排除 .py（全树口径）；指定时只统计落在任一源根下的文件，与基准库
    snapshots 的 source 列口径一致，供 B05.4 对账。
    """
    repo = Path(repo_path).resolve()
    entries = _git(repo, "ls-tree", "-r", "-z", rev).split(b"\x00")
    normalized_roots = None
    if roots:
        normalized_roots = tuple(r if r.endswith("/") else r + "/" for r in roots)
    sources = []
    for entry in entries:
        if not entry:
            continue
        meta, _, path = entry.partition(b"\t")
        fields = meta.split(b" ")
        if len(fields) < 3:
            continue
        mode, kind, oid = fields[0].decode(), fields[1].decode(), fields[2].decode()
        if mode not in ("100644", "100755") or kind != "blob":
            continue
        p = path.decode("utf-8", errors="replace")
        if not p.endswith(".py") or any(seg in _EXCLUDE for seg in p.split("/")):
            continue
        if normalized_roots and not any(p.startswith(r) for r in normalized_roots):
            continue
        sources.append((p, oid))

    files = 0
    parsed_files = 0
    sloc = 0
    functions = 0
    ccs = []
    parse_failures = []
    total_bytes = 0
    for path, oid in sources:
        raw = _git(repo, "cat-file", "blob", oid)
        total_bytes += len(raw)
        files += 1
        if len(raw) > _MAX_BYTES:
            parse_failures.append((path, "too_large"))
            continue
        try:
            source = raw.decode("utf-8")
            tree = ast.parse(source)
        except (UnicodeDecodeError, SyntaxError):
            parse_failures.append((path, "parse_error"))
            continue
        parsed_files += 1
        # SLOC 采用与 A 的解析器一致的 tokenize 物理行口径（SourceLines）。
        normalized = source.replace("\r\n", "\n").replace("\r", "\n")
        sloc += len(SourceLines(tree, normalized).code)
        cc_sum = 0
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions += 1
                cc = 1
                child_iter = ast.walk(node)
                next(child_iter)
                for n in child_iter:
                    if isinstance(n, (ast.If, ast.For, ast.While, ast.ExceptHandler,
                                      ast.With, ast.Try, ast.BoolOp, ast.Match)):
                        cc += 1
                    elif isinstance(n, (ast.comprehension,)):
                        cc += 1
                ccs.append(cc)
                cc_sum += cc
    ccs_sorted = sorted(ccs)
    return {
        "rev": rev,
        "source_files": files,
        "parsed_files": parsed_files,
        "parse_failures": len(parse_failures),
        "parse_ratio": round(parsed_files / files, 4) if files else None,
        "sloc": sloc,
        "functions": functions,
        "total_blob_bytes": total_bytes,
        "cc_median": _quantile(ccs_sorted, 0.5),
        "cc_p90": _quantile(ccs_sorted, 0.9),
        "cc_gt_10": sum(1 for c in ccs if c > 10),
    }


def _quantile(sorted_values, p):
    if not sorted_values:
        return None
    n = len(sorted_values)
    pos = (n - 1) * p
    lo, hi = int(pos), int(pos + 0.9999)
    if hi >= n:
        hi = n - 1
    return float(sorted_values[lo]) if lo == hi else (
        sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)
    )


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    rev = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
    roots = None
    if len(sys.argv) > 3:
        roots = [r for r in sys.argv[3].split(",") if r]
    print(json.dumps(scan_tree(repo, rev, roots=roots),
                     ensure_ascii=False, indent=2, sort_keys=True))
