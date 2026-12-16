"""M1 Git 历史采集：读取第一父链、文件差异与 blob 字节。

对外按公共协议提供 Miner 风格结构：在 RunContext 绑定仓库上下文后，
iter_changes(spec) 逐次产出正式 ChangeSet，read_blob(oid) 读取单个 blob。
全部使用 UTC datetime 与完整的 Git 对象 ID，符合 repolens.contracts 校验。
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

from repolens.contracts import (
    BlobInput, ChangeSet, FileChange, FileRole, ObjectFormat, Revision,
)

_TIMEOUT = 120
_BLOB_MODES = {"100644", "100755"}
_SKIP_PARTS = {"vendor", "vendored", "build", ".venv", "__pycache__",
               "node_modules", "site-packages"}


@dataclass(frozen=True)
class RunContext:
    """一次采集的仓库上下文：本地路径与对象格式。"""
    repo_path: Path
    object_format: ObjectFormat


class PreflightError(RuntimeError):
    """正式运行前因历史不完整等原因终止。"""
    stage: str

    def __init__(self, stage: str, message: str):
        super().__init__(f"[{stage}] {message}")
        self.stage = stage


def commit_chain(repo: Path, tip: str, object_format: str) -> list[dict]:
    """按第一父链（旧→新）返回提交记录，验证相邻父链衔接。

    每行格式为 '%H%x00%P%x00%ct'：完整 SHA、父列表（空格分隔）、UTC 秒。
    """
    raw = _git(
        repo,
        "log", "--first-parent", "--reverse",
        "--format=%H%x00%P%x00%ct", tip,
    )
    records: list[dict] = []
    for line in raw.split(b"\n"):
        if not line:
            continue
        sha_b, parents_b, ct_b = line.split(b"\x00")
        parents = [p.decode() for p in parents_b.split() if p]
        records.append({
            "sha": sha_b.decode(),
            "parents": parents,
            "committed_at": datetime.fromtimestamp(int(ct_b.decode()), timezone.utc),
        })
    for prev, cur in zip(records, records[1:]):
        if not cur["parents"] or cur["parents"][0] != prev["sha"]:
            raise PreflightError("chain", f"{cur['sha']} 第一父链断裂")
    return records


def _git(repo: Path, *args: str) -> bytes:
    proc = subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, timeout=_TIMEOUT,
    )
    return proc.stdout


def _classify_role(path: str) -> FileRole:
    """按 Git 相对路径给文件角色分类：source/test/support/excluded/other。"""
    if not path.endswith(".py"):
        return "other"
    parts = [p for p in path.split("/") if p]
    if any(p in _SKIP_PARTS or p.startswith(".") for p in parts):
        return "excluded"
    if Path(path).name == "conftest.py":
        return "support"
    test_roots = {"tests", "test", "testing"}
    if any(p in test_roots for p in parts):
        return "test"
    if Path(path).name.startswith("test_") or path.endswith("_test.py"):
        return "test"
    return "source"


def _parse_ls_tree(raw: bytes, object_len: int) -> list[dict]:
    """解析 ls-tree -r -z 输出：mode/type/oid/path，只保留普通 blob。"""
    entries: list[dict] = []
    for entry in raw.split(b"\x00"):
        if not entry:
            continue
        head, _, path_b = entry.partition(b"\t")
        mode, kind, oid = head.decode().split(" ")
        if mode in _BLOB_MODES and kind == "blob" and len(oid) == object_len:
            entries.append({"mode": mode, "oid": oid, "path": _decode(path_b)})
    return entries


def _decode(path_b: bytes) -> str:
    try:
        return path_b.decode("utf-8")
    except UnicodeDecodeError:
        raise PreflightError("path", f"路径非 UTF-8，不可逆表示：{path_b.hex()}")


def _parse_diff_raw(raw: bytes, object_len: int) -> list[dict]:
    """解析 diff-tree -r --raw -z 输出为文件级变更。

    记录形如 ':oldmode newmode oldoid newoid status<score> NUL [old NUL] new NUL'。
    重命名（R/C）带两段路径，T 类型改变同样处理；跳过符号链接与子模块。
    """
    changes: list[dict] = []
    tokens = raw.split(b"\x00")
    idx = 0
    while idx < len(tokens):
        head = tokens[idx]
        if not head:
            idx += 1
            continue
        text = _decode(head)
        if not text.startswith(":"):
            idx += 1
            continue
        fields = text.split(" ")
        if len(fields) < 5:
            idx += 1
            continue
        old_mode = fields[0][1:]
        new_mode = fields[1]
        old_oid = _clean_oid(fields[2], object_len)
        new_oid = _clean_oid(fields[3], object_len)
        status_field = fields[4]
        if not old_oid and not new_oid and (old_mode, new_mode) == ("000000", "000000"):
            idx += 1
            continue

        kind = status_field[0]
        if kind not in ("A", "D", "M", "R", "T"):
            idx += 1
            continue
        rename_score = None
        is_double = kind == "R"
        if is_double:
            try:
                rename_score = int(status_field[1:].split("/")[0])
            except ValueError:
                rename_score = None

        idx += 1
        if is_double:
            if idx + 1 >= len(tokens):
                break
            old_path = _decode(tokens[idx]) if tokens[idx] else None
            new_path = _decode(tokens[idx + 1]) if tokens[idx + 1] else None
            idx += 2
        else:
            p = _decode(tokens[idx]) if idx < len(tokens) and tokens[idx] else None
            old_path = None if kind == "A" else p
            new_path = None if kind == "D" else p
            idx += 1

        # 普通 blob 模式之外类型改变无关计数，跳过符号链接/子模块。
        mode_only = (old_oid == new_oid and old_oid and old_mode in _BLOB_MODES
                     and new_mode in _BLOB_MODES and old_mode != new_mode)
        old_role = _classify_role(old_path) if old_path else None
        new_role = _classify_role(new_path) if new_path else None
        changes.append({
            "kind": kind, "old_path": old_path, "new_path": new_path,
            "old_oid": old_oid, "new_oid": new_oid,
            "old_role": old_role, "new_role": new_role,
            "rename_score": rename_score, "mode_only": mode_only,
            "old_mode": old_mode if old_oid else None,
            "new_mode": new_mode if new_oid else None,
        })
    return changes


def _numstat(raw):
    fields = iter(raw.rstrip(b"\0").split(b"\0") if raw else ())
    result = {}
    for field in fields:
        added, deleted, path = field.split(b"\t", 2)
        if not path:
            next(fields)  # rename source
            path = next(fields)
        result[_decode(path)] = tuple(None if n == b"-" else int(n) for n in (added, deleted))
    return result


def _clean_oid(oid: str, object_len: int) -> Optional[str]:
    if oid and len(oid) == object_len and oid != "0" * object_len:
        return oid
    return None


def bucket_times(chain: list[dict]) -> None:
    """就地把 committed_at 校正为第一父链累计最大的 bucket_time。"""
    acc = None
    for rec in chain:
        acc = rec["committed_at"] if acc is None else max(acc, rec["committed_at"])
        rec["bucket_time"] = acc


class MinerImpl:
    """以 RunContext 为仓库上下文的 Git 采集实现（Miner 协议的结构化实现）。"""

    def __init__(self, ctx: RunContext):
        self.ctx = ctx
        self._oid_len = 40 if ctx.object_format == "sha1" else 64

    def iter_changes(self, spec: dict) -> Iterator[ChangeSet]:
        repo = self.ctx.repo_path
        run_id = spec["run_id"]
        tip = spec["tip"]
        chain = commit_chain(repo, tip, self.ctx.object_format)
        bucket_times(chain)
        if not chain:
            raise PreflightError("chain", "仓库没有提交，缺少基线")

        baseline = spec.get("baseline_sha")
        if baseline:
            start = next((i for i, rec in enumerate(chain) if rec["sha"] == baseline), None)
            if start is None:
                raise PreflightError("chain", "baseline outside first-parent chain")
            chain = chain[start:]

        for index, rec in enumerate(chain):
            seq = index
            is_baseline = seq == 0
            first_parent = rec["parents"][0] if rec["parents"] else None
            # 单行属性校验为不属于 baseline 的继任版本。
            parent_count = len(rec["parents"])
            revision = Revision(
                run_id=run_id, seq=seq, sha=rec["sha"],
                first_parent=first_parent, parent_count=parent_count,
                committed_at=rec["committed_at"], bucket_time=rec["bucket_time"],
                is_baseline=is_baseline,
            )
            files: list[FileChange] = []
            if is_baseline:
                tree = _git(repo, "ls-tree", "-r", "-z", rec["sha"])
                for i, ent in enumerate(_parse_ls_tree(tree, self._oid_len)):
                    files.append(FileChange(
                        change_no=i, kind="A",
                        old_path=None, new_path=ent["path"],
                        old_oid=None, new_oid=ent["oid"],
                        old_role=None, new_role=_classify_role(ent["path"]),
                        added=None, deleted=None, rename_score=None,
                        mode_only=False, old_mode=None, new_mode=ent["mode"],
                    ))
            else:
                if not first_parent:
                    raise PreflightError("chain", f"{rec['sha']} 无第一父，不能作增量")
                raw = _git(
                    repo, "diff-tree", "-r", "--no-commit-id", "--raw", "--no-abbrev",
                    "-M50%", "-z", "--no-ext-diff", "--no-textconv",
                    first_parent, rec["sha"],
                )
                counts = _numstat(_git(
                    repo, "diff-tree", "-r", "--no-commit-id", "--numstat",
                    "-M50%", "-z", "--no-ext-diff", "--no-textconv", first_parent, rec["sha"],
                ))
                for i, ch in enumerate(_parse_diff_raw(raw, self._oid_len)):
                    added, deleted = counts[ch["new_path"] or ch["old_path"]]
                    files.append(FileChange(
                        change_no=i, kind=ch["kind"],
                        old_path=ch["old_path"], new_path=ch["new_path"],
                        old_oid=ch["old_oid"], new_oid=ch["new_oid"],
                        old_role=ch["old_role"], new_role=ch["new_role"],
                        added=added, deleted=deleted,
                        rename_score=ch["rename_score"], mode_only=ch["mode_only"],
                        old_mode=ch["old_mode"], new_mode=ch["new_mode"],
                    ))
            yield ChangeSet(revision=revision, files=tuple(files))

    def read_blob(self, oid: str) -> BlobInput:
        repo = self.ctx.repo_path
        proc = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "blob", oid],
            capture_output=True, timeout=_TIMEOUT,
        )
        if proc.returncode != 0:
            raise PreflightError("blob", f"blob {oid} 读取失败")
        return BlobInput(
            object_format=self.ctx.object_format, blob_oid=oid, raw=proc.stdout,
        )
