"""数据契约：跨模块共享的不可变数据结构（B 侧使用的类型）。

这些只放数据类、枚举与类型别名，不含业务逻辑。字段与 GUIDE_B 的
协议草案对齐；问号代表可空，[] 代表有序序列。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Revision:
    """一次主线提交，序号 0 为基线。"""
    run_id: str
    seq: int
    sha: str
    first_parent: Optional[str]
    parent_count: int
    committed_at: int  # UTC 秒
    bucket_time: int  # 累计最大值后的分桶时间（UTC 秒）
    is_baseline: bool


@dataclass(frozen=True)
class FileChange:
    """一次变更里单个文件的变化。kind 取值 A/D/M/R/T。"""
    change_no: int
    kind: str
    old_path: Optional[str]
    new_path: Optional[str]
    old_oid: Optional[str]
    new_oid: Optional[str]
    old_role: Optional[str]
    new_role: Optional[str]
    added: Optional[int]
    deleted: Optional[int]
    rename_score: Optional[int]
    mode_only: bool


@dataclass(frozen=True)
class ChangeSet:
    """一个版本次序的完整变更。"""
    revision: Revision
    files: list[FileChange] = field(default_factory=list)


@dataclass(frozen=True)
class BlobInput:
    """传给解析器的原始字节。"""
    object_format: str
    blob_oid: str
    raw: bytes
