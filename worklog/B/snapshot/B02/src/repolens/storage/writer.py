"""SQLite 写入器：打开运行、逐版本写入变更并推进检查点。

单写者模型，一次修订一个事务。同序号同哈希重复写入无副作用；
同序号不同哈希拒绝；异常时回滚并保持检查点在上一序号。
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from ..contracts import ChangeSet, FileChange, Revision

_MIGRATION = Path(__file__).resolve().parent / "migrations" / "001_initial.sql"


@dataclass(frozen=True)
class RunContext:
    """一次运行的基本上下文：run_id 与底层数据库路径。"""
    run_id: str
    db_path: Path


class WriteConsistencyError(RuntimeError):
    """同序号遇到不同哈希或序号跳号时抛出。"""


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def _signature_key(change: FileChange) -> str:
    """用内容 OID 做临时局部键，落库后由 A 换成真实函数局部键。"""
    return change.new_oid or change.old_oid or "?"


def _ensure_run(conn: sqlite3.Connection, spec: dict) -> None:
    """幂等登记 repositories 与 analysis_runs，返回 run_id。"""
    cfg_hash = hashlib.sha256(
        json.dumps(spec.get("config", {}), sort_keys=True).encode("utf-8")
    ).hexdigest()
    now = int(time.time())
    conn.execute("BEGIN IMMEDIATE")
    conn.execute(
        "INSERT OR IGNORE INTO repositories(repo_id, upstream_url, local_path, "
        "object_format) VALUES(?,?,?,?)",
        (spec["repo_id"], spec.get("upstream_url", ""),
         str(spec.get("repo_path", "")), spec.get("object_format", "sha1")),
    )
    has_run = conn.execute(
        "SELECT count(*) FROM analysis_runs WHERE run_id=?", (spec["run_id"],)
    ).fetchone()[0]
    if has_run == 0:
        conn.execute(
            "INSERT INTO analysis_runs(run_id, study_id, repo_id, ref_name, "
            "tip_sha, baseline_sha, start_utc, end_utc, config_hash, config_json, "
            "tool_version, status, checkpoint_seq, created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (spec["run_id"], spec.get("study_id", "study"),
             spec["repo_id"], spec.get("ref_name", "refs/heads/main"),
             spec["tip_sha"], spec["baseline_sha"],
             spec["start_utc"], spec["end_utc"],
             cfg_hash, json.dumps(spec.get("config", {})),
             spec.get("tool_version", "0.1"), "running", -1, now),
        )
    conn.execute("COMMIT")


def open_run(spec: dict) -> RunContext:
    """建库、执行初始化迁移并登记运行，返回 RunContext。"""
    db_path = Path(spec["db_path"])
    run_id = spec["run_id"]
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = _connect(db_path)
    try:
        if not _is_migrated(conn):
            conn.executescript(_MIGRATION.read_text(encoding="utf-8"))
        _ensure_run(conn, spec)
    finally:
        conn.close()
    return RunContext(run_id=run_id, db_path=db_path)


def _is_migrated(conn: sqlite3.Connection) -> bool:
    row = conn.execute("PRAGMA user_version").fetchone()
    return row is not None and row[0] >= 1


def read_checkpoint(run_id: str, db_path) -> int:
    """返回指定运行最近成功写入的序号，未开始为 -1。"""
    conn = _connect(Path(db_path))
    try:
        row = conn.execute(
            "SELECT checkpoint_seq FROM analysis_runs WHERE run_id=?", (run_id,)
        ).fetchone()
        return row[0] if row else -1
    finally:
        conn.close()


def apply_revision(run_id: str, db_path, cs: ChangeSet) -> None:
    """把一次变更写进数据库。一次修订一个事务。

    同序号同哈希重复写入返回（无副作用）；同序号不同哈希抛
    WriteConsistencyError；新序号必须是 checkpoint+1。基线（seq 0）
    只写 revisions 与文件，不写 change_summary。
    """
    revision: Revision = cs.revision
    conn = _connect(Path(db_path))
    try:
        conn.execute("BEGIN IMMEDIATE")
        checkpoint = conn.execute(
            "SELECT checkpoint_seq FROM analysis_runs WHERE run_id=?", (run_id,)
        ).fetchone()[0]
        seq = revision.seq

        # 已有同序号记录？优先判定重复写入，避免被跳号检查误伤。
        existing = conn.execute(
            "SELECT sha FROM revisions WHERE run_id=? AND seq=?",
            (run_id, seq),
        ).fetchone()
        if existing is not None:
            if existing[0] == revision.sha:
                conn.execute("ROLLBACK")
                return  # 同序同哈希：无副作用
            conn.execute("ROLLBACK")
            raise WriteConsistencyError(
                f"同序号 {seq} 哈希不一致：已有 {existing[0]}，"
                f"本次 {revision.sha}"
            )

        # 序号必须是 checkpoint+1（首个为 0）。
        expected = checkpoint + 1
        if seq != expected:
            conn.execute("ROLLBACK")
            raise WriteConsistencyError(
                f"序号跳号：期望 {expected}，实际 {seq}"
            )

        # 插入 revisions
        conn.execute(
            "INSERT INTO revisions(run_id, seq, sha, first_parent, parent_count, "
            "committed_at, bucket_time, is_baseline) VALUES(?,?,?,?,?,?,?,?)",
            (run_id, seq, revision.sha, revision.first_parent,
             revision.parent_count, revision.committed_at,
             revision.bucket_time, int(revision.is_baseline)),
        )

        # 文件变更 + 解析缓存 + 文件区间
        for change in cs.files:
            _apply_file_change(conn, run_id, seq, change, revision)

        # 推进检查点（必须恰好改一行）
        cur = conn.execute(
            "UPDATE analysis_runs SET checkpoint_seq=? WHERE run_id=? AND "
            "checkpoint_seq=?",
            (seq, run_id, checkpoint),
        )
        if cur.rowcount != 1:
            conn.execute("ROLLBACK")
            raise WriteConsistencyError("检查点推进失败：影响行数不是 1")
        conn.execute("COMMIT")
    except sqlite3.Error as exc:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise WriteConsistencyError(str(exc)) from exc
    finally:
        conn.close()


def _apply_file_change(conn, run_id: int, seq: int, change: FileChange,
                       revision: Revision) -> None:
    """写一条 file_changes、解析缓存、file_intervals。"""
    conn.execute(
        "INSERT INTO file_changes(run_id, seq, change_no, kind, old_path, new_path, "
        "old_oid, new_oid, old_role, new_role, old_mode, new_mode, added, deleted, "
        "rename_score, mode_only) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (run_id, seq, change.change_no, change.kind, change.old_path,
         change.new_path, change.old_oid, change.new_oid, change.old_role,
         change.new_role, None, None, change.added, change.deleted,
         change.rename_score, int(change.mode_only)),
    )

    if revision.is_baseline:
        # 基线按完整文件树注入，全部视为新增。
        analysis_id = _blob_id(conn, change.new_oid, spec_parser_key="py")
        conn.execute(
            "INSERT INTO file_intervals(run_id, path, start_seq, end_seq, role, "
            "blob_oid, analysis_id) VALUES(?,?,?,NULL,?,?,?)",
            (run_id, change.new_path, seq, change.new_role,
             change.new_oid, analysis_id),
        )
        return

    # 增量：先关闭旧文件区间，再为新增侧开新区间。
    if change.old_path is not None:
        conn.execute(
            "UPDATE file_intervals SET end_seq=? WHERE run_id=? AND path=? AND "
            "end_seq IS NULL",
            (seq, run_id, change.old_path),
        )
    if change.new_path is not None and change.kind != "D":
        new_key = change.new_oid
        analysis_id = _blob_id(conn, new_key, spec_parser_key="py")
        conn.execute(
            "INSERT INTO file_intervals(run_id, path, start_seq, end_seq, role, "
            "blob_oid, analysis_id) VALUES(?,?,?,NULL,?,?,?)",
            (run_id, change.new_path, seq, change.new_role, new_key, analysis_id),
        )


def _blob_id(conn, blob_oid, spec_parser_key: str) -> int:
    """确保 blob_analysis 行存在并返回 analysis_id。"""
    row = conn.execute(
        "SELECT analysis_id FROM blob_analysis WHERE object_format=? AND blob_oid=? "
        "AND parser_key=?",
        ("sha1", blob_oid, spec_parser_key),
    ).fetchone()
    if row:
        return row[0]
    conn.execute(
        "INSERT INTO blob_analysis(object_format, blob_oid, parser_key, status, "
        "analyzer_version) VALUES(?,?,?,?,?)",
        ("sha1", blob_oid, spec_parser_key, "ok", "0.1"),
    )
    cur = conn.execute(
        "SELECT analysis_id FROM blob_analysis WHERE object_format=? AND blob_oid=? "
        "AND parser_key=?",
        ("sha1", blob_oid, spec_parser_key),
    )
    return cur.fetchone()[0]
