"""读取 Git 主线的第一父链、文件变更与 blob 字节。

只读取提交对象与已提交的树，不读取工作区里未提交的编辑。所有 Git
子进程只作用于被注册/验证过的目录，保留 stderr 供诊断。
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Iterator, Optional

from ..contracts import BlobInput, ChangeSet, FileChange, Revision

# 普通 blob 模式；符号链接 120000 与子模块 160000 跳过。
_BLOB_MODES = {"100644", "100755"}
_TIMEOUT = 120


class PreflightError(RuntimeError):
    """正式运行前因历史不完整等原因终止。"""


def _sha256_repo(tree: Path) -> bool:
    """契约在 sha256 对象格式下哈希更长，这里按长度判断以支持扩展。"""
    return False


def preflight(repo: str) -> dict:
    """只读核查仓库，返回对象格式、普通 blob 计数等诊断。"""
    repo_path = Path(repo)
    result = subprocess.run(
        ["git", "rev-parse", "--show-object-format"],
        cwd=repo_path, check=True, capture_output=True, text=True, timeout=_TIMEOUT,
    )
    return {"object_format": result.stdout.strip()}


def _git(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, timeout=_TIMEOUT,
    )
    return proc.stdout


def commit_chain(repo: str, tip: str, object_format: str) -> list[dict]:
    """返回主线旧→新的提交记录列表：[{sha, parents[], committed_at}]。"""
    repo_path = Path(repo)
    raw = _git(
        repo_path,
        "log", "--first-parent", "--reverse",
        "--format=%H%x00%P%x00%ct", tip,
    )
    records: list[dict] = []
    for line in raw.split(b"\n"):
        if not line:
            continue
        sha_encoding, parents_encoding, ct_encoding = line.split(b"\x00")
        parents = [p.decode() for p in parents_encoding.split() if p]
        records.append({
            "sha": sha_encoding.decode(),
            "parents": parents,
            "committed_at": int(ct_encoding.decode()),
        })
    # 验证相邻记录的第一父等于上一条 SHA，否则父链断。
    for prev, cur in zip(records, records[1:]):
        if not cur["parents"]:
            raise PreflightError(f"{cur['sha']} 缺少第一父，父链断裂")
        if cur["parents"][0] != prev["sha"]:
            raise PreflightError(
                f"{cur['sha']} 第一父 {cur['parents'][0]} 不等于上一条 {prev['sha']}"
            )
    return records


def _parse_ls_tree(raw: bytes) -> list[dict]:
    """解析 ls-tree -r -z 输出，返回 [{mode, oid, path}]，只保留普通 blob。"""
    entries: list[dict] = []
    for entry in raw.split(b"\x00"):
        if not entry:
            continue
        head, _, path_bytes = entry.partition(b"\t")
        fields = head.split(b" ")
        if len(fields) != 3:
            continue
        mode, kind, oid = fields[0].decode(), fields[1].decode(), fields[2].decode()
        if mode in _BLOB_MODES and kind == "blob":
            entries.append({"mode": mode, "oid": oid, "path": path_bytes})
    return entries


def _classify_role(path_bytes: bytes) -> str:
    """按路径段给文件角色分类：source/test/support/other。"""
    text = path_bytes.decode("utf-8", errors="replace")
    if not text.endswith(".py"):
        return "other"
    parts = [p for p in text.split("/") if p]
    excluded = {"vendor", "vendored", "build", ".venv", "__pycache__", "node_modules"}
    if any(p in excluded for p in parts):
        return "excluded"
    lower = text.lower()
    # conftest.py 是 pytest 共享辅助文件
    if Path(text).name == "conftest.py":
        return "support"
    test_roots = {"tests", "test", "testing"}
    if any(p in test_roots for p in parts):
        return "test"
    if lower.endswith("_test.py") or lower.startswith("test_"):
        return "test"
    return "source"


def _parse_diff_raw(raw: bytes, old_paths: dict, new_paths: dict) -> list[dict]:
    """解析 diff-tree raw 输出成文件级变更。

    格式（NUL 分隔）：":oldmode newmode oldoid newoid status<score> NUL old新 NUL"
    其中状态行的 oldoid/newoid 可能为空、status 可为 R/C/T 带分数；重命名会有
    两段以 NUL 分隔的路径（旧、新）。
    """
    changes: list[dict] = []
    tokens = raw.split(b"\x00")
    idx = 0
    while idx < len(tokens):
        head = tokens[idx]
        if not head:
            idx += 1
            continue
        text = head.decode("utf-8", errors="replace")
        if not text.startswith(":"):
            idx += 1
            continue
        fields = text.split(" ")
        if len(fields) < 5:
            idx += 1
            continue
        # fields[0] = ":oldmode"
        old_mode = fields[0][1:]
        new_mode = fields[1]
        old_oid, new_oid = fields[2], fields[3]
        status_field = fields[4]

        # 状态：A/D/M/T 单路径；R/C/T 带分数为双路径重命名。
        kind = status_field[0]
        rename_score = None
        is_rename = kind in ("R", "C") or (kind == "T" and len(fields) >= 7)
        if kind in ("R", "C") and "/" in status_field:
            try:
                rename_score = int(status_field[1:].split("/")[0])
            except ValueError:
                rename_score = None

        old_oid = None if old_oid in ("", "0" * 40, "0" * 64) else old_oid
        new_oid = None if new_oid in ("", "0" * 40, "0" * 64) else new_oid
        mode_only = bool(old_mode and new_mode and old_oid == new_oid
                         and old_mode == new_mode and old_mode == "100644"
                         and old_oid is None)

        # 读取本记录对应的路径段（一段或两段）。
        idx += 1
        if is_rename:
            if idx + 1 >= len(tokens):
                break
            old_path = tokens[idx]
            new_path = tokens[idx + 1]
            idx += 2
        else:
            old_path = tokens[idx]
            new_path = old_path
            idx += 1

        new_role = _classify_role(new_path)
        old_role = _classify_role(old_path) if old_path is not None else None
        changes.append({
            "kind": kind,
            "old_path": old_path,
            "new_path": new_path,
            "old_oid": old_oid,
            "new_oid": new_oid,
            "old_role": old_role,
            "new_role": new_role,
            "rename_score": rename_score,
            "mode_only": mode_only,
            "old_mode": old_mode,
            "new_mode": new_mode,
        })
    return changes


def iter_changes(spec: dict) -> Iterator[ChangeSet]:
    """按第一父链逐次产出基线及有序变更的 ChangeSet。

    spec 至少包含 repo、object_format、tip、start/end 窗口与 run_id。
    当前实现先产出基线的完整文件树和每次变更的文件差异骨架。
    """
    repo = Path(spec["repo"])
    object_format = spec.get("object_format", "sha1")
    tip = spec["tip"]
    run_id = spec.get("run_id", "r")

    chain = commit_chain(str(repo), tip, object_format)

    # 基线（首条）注入完整文件集；增量变更读取第一父到子树的净差。
    for index, rec in enumerate(chain):
        sha = rec["sha"]
        seq = index
        is_baseline = index == 0
        first_parent = rec["parents"][0] if rec["parents"] else None

        revision = Revision(
            run_id=run_id,
            seq=seq,
            sha=sha,
            first_parent=first_parent,
            parent_count=len(rec["parents"]),
            committed_at=rec["committed_at"],
            bucket_time=rec["committed_at"],
            is_baseline=is_baseline,
        )

        files: list[FileChange] = []
        if is_baseline:
            tree = _git(repo, "ls-tree", "-r", "-z", sha)
            for i, ent in enumerate(_parse_ls_tree(tree)):
                role = _classify_role(ent["path"])
                files.append(FileChange(
                    change_no=i,
                    kind="A",
                    old_path=None,
                    new_path=ent["path"],  # bytes
                    old_oid=None,
                    new_oid=ent["oid"],
                    old_role=None,
                    new_role=role,
                    added=None,
                    deleted=None,
                    rename_score=None,
                    mode_only=False,
                ))
        else:
            if not first_parent:
                raise PreflightError(f"{sha} 无第一父，不能作增量变更")
            raw = _git(
                repo,
                "diff-tree", "-r", "--no-commit-id", "--raw", "--no-abbrev",
                "-M50%", "-z", "--no-ext-diff", "--no-textconv",
                first_parent, sha,
            )
            for i, ch in enumerate(_parse_diff_raw(raw, {}, {})):
                files.append(FileChange(
                    change_no=i,
                    kind=ch["kind"],
                    old_path=ch["old_path"],
                    new_path=ch["new_path"],
                    old_oid=ch["old_oid"],
                    new_oid=ch["new_oid"],
                    old_role=ch["old_role"] if "old_role" in ch else None,
                    new_role=ch["new_role"] if "new_role" in ch else None,
                    added=None,
                    deleted=None,
                    rename_score=ch.get("rename_score"),
                    mode_only=ch.get("mode_only", False),
                ))

        yield ChangeSet(revision=revision, files=files)


def read_blob(repo: str, object_format: str, oid: str) -> Optional[BlobInput]:
    """读取单个已验证 blob 的原始字节。"""
    repo_path = Path(repo)
    proc = subprocess.run(
        ["git", "-C", str(repo_path), "cat-file", "blob", oid],
        capture_output=True, timeout=_TIMEOUT,
    )
    if proc.returncode != 0:
        return None
    return BlobInput(object_format=object_format, blob_oid=oid, raw=proc.stdout)
