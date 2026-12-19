"""SQLite 写入器：打开运行、逐版写入 RevisionDelta、区间还原与断点恢复。

单写者模型，一次修订一个事务。数据库路径由 RunContext 绑定，调用方
无需为适配旧实现而修改公共协议。同序号同 SHA 幂等，异哈希拒绝，失败回滚。
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from repolens.contracts import (
    CstFeature, BlobInput, ChangeFacts, CloseFile, CloseFunction, Diagnostic,
    FileChange, FunctionEvent, ObjectFormat, OpenFile, OpenFunction, Revision,
    RevisionDelta, SmellHit,
)

_MIGRATION = Path(__file__).resolve().parent / "migrations" / "001_initial.sql"


@dataclass(frozen=True)
class RunContext:
    """一次运行的上下文：run_id、数据库路径与仓库本地路径。"""
    run_id: str
    db_path: Path
    repo_path: str | None = None


class WriteConsistencyError(RuntimeError):
    """同序号遇到不同哈希、跳号或未定义摘要时抛出。"""


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def _is_migrated(conn: sqlite3.Connection) -> bool:
    row = conn.execute("PRAGMA user_version").fetchone()
    return row is not None and row[0] >= 1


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
    return RunContext(run_id=run_id, db_path=db_path,
                      repo_path=spec.get("repo_path"))


def _ensure_run(conn: sqlite3.Connection, spec: dict) -> None:
    """幂等登记 repositories 与 analysis_runs。"""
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


def read_checkpoint(run_id: str, ctx: RunContext) -> int:
    """返回指定运行最近成功写入的序号，未开始为 -1。"""
    conn = _connect(ctx.db_path)
    try:
        row = conn.execute(
            "SELECT checkpoint_seq FROM analysis_runs WHERE run_id=?", (run_id,)
        ).fetchone()
        return row[0] if row else -1
    finally:
        conn.close()


def apply_revision(run_id: str, ctx: RunContext, delta: RevisionDelta) -> None:
    """把一次变更写进数据库。一次修订一个事务。

    按协议消费 RevisionDelta：先关旧区间再开新区间，同一事务内写文件、
    解析缓存、函数定义、事件、异味、摘要与诊断，最后推进检查点。
    """
    revision: Revision = delta.changes.revision
    if revision.run_id != run_id:
        raise WriteConsistencyError("delta run_id 与调用 run_id 不一致")
    conn = _connect(ctx.db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        checkpoint = conn.execute(
            "SELECT checkpoint_seq FROM analysis_runs WHERE run_id=?", (run_id,)
        ).fetchone()[0]
        seq = revision.seq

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
                f"同序号 {seq} 哈希不一致：已有 {existing[0]}，本次 {revision.sha}"
            )

        expected = checkpoint + 1
        if seq != expected:
            conn.execute("ROLLBACK")
            raise WriteConsistencyError(f"序号跳号：期望 {expected}，实际 {seq}")

        _write_revision(conn, run_id, revision)
        _apply_file_changes(conn, run_id, revision, delta.changes.files)
        _apply_parsed_blobs(conn, delta.parsed_blobs, _object_format_for(revision))
        _close_intervals(conn, run_id, seq, delta.close_intervals)
        _open_intervals(conn, run_id, seq, delta.open_intervals)
        _write_events(conn, run_id, revision, delta.events)
        _write_smells(conn, run_id, seq, delta.smell_hits)
        if revision.is_baseline:
            if delta.change_facts is not None:
                conn.execute("ROLLBACK")
                raise WriteConsistencyError("基线不应携带 change_facts")
        else:
            if delta.change_facts is None:
                conn.execute("ROLLBACK")
                raise WriteConsistencyError("非基线版本缺少 change_facts")
            _write_facts(conn, run_id, revision, delta.change_facts)
        _write_diagnostics(conn, run_id, revision, delta.diagnostics)

        cur = conn.execute(
            "UPDATE analysis_runs SET checkpoint_seq=? WHERE run_id=? AND "
            "checkpoint_seq=?",
            (seq, run_id, checkpoint),
        )
        if cur.rowcount != 1:
            conn.execute("ROLLBACK")
            raise WriteConsistencyError("检查点推进失败：影响行数不是 1")
        conn.execute("COMMIT")
    except (sqlite3.Error, WriteConsistencyError) as exc:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        if isinstance(exc, WriteConsistencyError):
            raise
        raise WriteConsistencyError(str(exc)) from exc
    finally:
        conn.close()


def _object_format_for(revision: Revision) -> str:
    return "sha256" if len(revision.sha) == 64 else "sha1"


def _write_revision(conn, run_id: str, revision: Revision) -> None:
    conn.execute(
        "INSERT INTO revisions(run_id, seq, sha, first_parent, parent_count, "
        "committed_at, bucket_time, is_baseline) VALUES(?,?,?,?,?,?,?,?)",
        (run_id, revision.seq, revision.sha, revision.first_parent,
         revision.parent_count, int(revision.committed_at.timestamp()),
         int(revision.bucket_time.timestamp()), int(revision.is_baseline)),
    )


def _apply_file_changes(conn, run_id, revision, files) -> None:
    for change in files:
        conn.execute(
            "INSERT INTO file_changes(run_id, seq, change_no, kind, old_path, new_path, "
            "old_oid, new_oid, old_role, new_role, old_mode, new_mode, added, deleted, "
            "rename_score, mode_only) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, revision.seq, change.change_no, change.kind, change.old_path,
             change.new_path, change.old_oid, change.new_oid, change.old_role,
             change.new_role, change.old_mode, change.new_mode, change.added,
             change.deleted, change.rename_score, int(change.mode_only)),
        )


def _apply_parsed_blobs(conn, blobs, object_format: str = "sha1") -> None:
    for blob in blobs:
        _register_blob(conn, object_format, blob, status=blob.status,
                       file_sloc=blob.file_sloc)


def _register_blob(conn, object_format: str, blob, status: str, file_sloc) -> int:
    """登记 blob_analysis 并写函数定义，返回 analysis_id。"""
    conn.execute(
        "INSERT INTO blob_analysis(object_format, blob_oid, parser_key, status, "
        "file_sloc, analyzer_version) VALUES(?,?,?,?,?,?) "
        "ON CONFLICT(object_format, blob_oid, parser_key) DO NOTHING",
        (object_format, blob.blob_oid, blob.parser_key, status,
         file_sloc, "0.1"),
    )
    row = conn.execute(
        "SELECT analysis_id FROM blob_analysis WHERE object_format=? AND blob_oid=? "
        "AND parser_key=?",
        (object_format, blob.blob_oid, blob.parser_key),
    ).fetchone()
    analysis_id = row[0]
    for fn in blob.definitions:
        conn.execute(
            "INSERT OR IGNORE INTO function_defs(analysis_id, local_key, "
            "qualified_name, occurrence, start_line, end_line, signature, "
            "content_hash, struct_hash, cc, depth, sloc, params, test_candidate) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (analysis_id, fn.local_key, fn.qualified_name, fn.occurrence,
             fn.start_line, fn.end_line, fn.signature, fn.content_hash,
             fn.struct_hash, fn.cc, fn.depth, fn.sloc, fn.params,
             int(fn.test_candidate)),
        )
    return analysis_id


def _close_intervals(conn, run_id, seq, close_intervals) -> None:
    for item in close_intervals:
        if isinstance(item, CloseFile):
            cur = conn.execute(
                "UPDATE file_intervals SET end_seq=? WHERE run_id=? AND path=? AND "
                "end_seq IS NULL AND start_seq=?",
                (seq, run_id, item.path, item.start_seq),
            )
            if cur.rowcount != 1:
                raise WriteConsistencyError(
                    f"关闭文件区间失败：{item.path}@{item.start_seq}"
                )
        elif isinstance(item, CloseFunction):
            cur = conn.execute(
                "UPDATE function_intervals SET end_seq=? WHERE run_id=? AND "
                "lineage_id=? AND start_seq=? AND end_seq IS NULL",
                (seq, run_id, item.lineage_id, item.start_seq),
            )
            if cur.rowcount != 1:
                raise WriteConsistencyError(
                    f"关闭函数区间失败：{item.lineage_id}@{item.start_seq}"
                )


def _open_intervals(conn, run_id, seq, open_intervals) -> None:
    for item in open_intervals:
        if isinstance(item, OpenFile):
            analysis_id = _analysis_id(
                conn, item.blob_oid, item.parser_key or "py"
            )
            conn.execute(
                "INSERT INTO file_intervals(run_id, path, start_seq, end_seq, role, "
                "blob_oid, analysis_id) VALUES(?,?,?,NULL,?,?,?)",
                (run_id, item.path, seq, item.role, item.blob_oid, analysis_id),
            )
        elif isinstance(item, OpenFunction):
            analysis_id = _analysis_id(conn, item.ref.blob_oid, item.ref.parser_key)
            conn.execute(
                "INSERT INTO function_intervals(run_id, lineage_id, start_seq, "
                "end_seq, path, role, analysis_id, local_key, match_state) "
                "VALUES(?,?,?,NULL,?,?,?,?,?)",
                (run_id, item.lineage_id, seq, item.ref.path, item.role,
                 analysis_id, item.ref.local_key, item.match_state),
            )


def _analysis_id(conn, blob_oid, parser_key) -> int:
    row = conn.execute(
        "SELECT analysis_id FROM blob_analysis WHERE blob_oid=? AND parser_key=?",
        (blob_oid, parser_key),
    ).fetchone()
    if row:
        return row[0]
    conn.execute(
        "INSERT INTO blob_analysis(object_format, blob_oid, parser_key, status, "
        "analyzer_version) VALUES(?,?,?,?,?)",
        ("sha1", blob_oid, parser_key, "ok", "0.1"),
    )
    return conn.execute(
        "SELECT analysis_id FROM blob_analysis WHERE blob_oid=? AND parser_key=?",
        (blob_oid, parser_key),
    ).fetchone()[0]


def _write_events(conn, run_id, revision, events) -> None:
    for ev in events:
        old_id = (_resolution(conn, ev.old_ref) if ev.old_ref else None)
        new_id = (_resolution(conn, ev.new_ref) if ev.new_ref else None)
        conn.execute(
            "INSERT INTO function_events(run_id, seq, event_no, lineage_id, "
            "old_path, new_path, old_analysis_id, old_local_key, new_analysis_id, "
            "new_local_key, flags_json, match_method, candidate_count, "
            "structural_change) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, revision.seq, ev.event_no, ev.lineage_id,
             ev.old_ref.path if ev.old_ref else None,
             ev.new_ref.path if ev.new_ref else None,
             old_id[0] if old_id else None, old_id[1] if old_id else None,
             new_id[0] if new_id else None, new_id[1] if new_id else None,
             json.dumps(list(ev.flags)), ev.match_method,
             ev.candidate_count, None if ev.structural_change is None
             else int(ev.structural_change)),
        )


def _resolution(conn, ref):
    """解析 (analysis_id, local_key)；缺失的函数定义用占位补全，保证外键成立。"""
    analysis_id = _analysis_id(conn, ref.blob_oid, ref.parser_key)
    row = conn.execute(
        "SELECT 1 FROM function_defs WHERE analysis_id=? AND local_key=?",
        (analysis_id, ref.local_key),
    ).fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO function_defs(analysis_id, local_key, qualified_name, "
            "occurrence, start_line, end_line, signature, content_hash, struct_hash, "
            "cc, depth, sloc, params, test_candidate) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (analysis_id, ref.local_key, ref.local_key, 1, -1, -1, "?",
             "0" * 64, "0" * 64, 1, 0, 1, 0, 0),
        )
    return (analysis_id, ref.local_key)


def _write_smells(conn, run_id, seq, smell_hits) -> None:
    for hit in smell_hits:
        conn.execute(
            "INSERT INTO smell_hits(run_id, lineage_id, start_seq, rule_id, "
            "threshold, observed) VALUES(?,?,?,?,?,?)",
            (run_id, hit.lineage_id, seq, hit.rule_id, hit.threshold, hit.observed),
        )


def _write_facts(conn, run_id, revision, facts: ChangeFacts) -> None:
    conn.execute(
        "INSERT INTO change_summary(run_id, seq, S, T, source_churn, ast_complete, "
        "structural_change, test_def_changed, is_merge) VALUES(?,?,?,?,?,?,?,?,?)",
        (run_id, revision.seq, int(facts.S), int(facts.T), facts.source_churn,
         int(facts.ast_complete),
         None if facts.structural_change is None else int(facts.structural_change),
         None if facts.test_def_changed is None else int(facts.test_def_changed),
         int(facts.is_merge)),
    )


def _write_diagnostics(conn, run_id, revision, diagnostics) -> None:
    for diag in diagnostics:
        conn.execute(
            "INSERT INTO diagnostics(run_id, seq, path, stage, code, reason, "
            "affects_stats) VALUES(?,?,?,?,?,?,?)",
            (run_id, revision.seq, diag.path, diag.stage, diag.code, diag.reason,
             int(diag.affects_stats)),
        )


def active_at(run_id: str, ctx: RunContext, seq: int) -> dict:
    """还原指定序号（左闭右开）的文件行与函数行。"""
    conn = _connect(ctx.db_path)
    try:
        files = conn.execute(
            "SELECT f.path, f.role, f.blob_oid, a.status, a.file_sloc "
            "FROM file_intervals f LEFT JOIN blob_analysis a "
            "ON f.analysis_id=a.analysis_id "
            "WHERE f.run_id=? AND f.start_seq<=? AND "
            "(f.end_seq IS NULL OR ?<f.end_seq) ORDER BY f.path",
            (run_id, seq, seq),
        ).fetchall()
        functions = conn.execute(
            "SELECT i.lineage_id, i.path, d.qualified_name, d.cc, d.sloc "
            "FROM function_intervals AS i JOIN function_defs AS d "
            "ON d.analysis_id=i.analysis_id AND d.local_key=i.local_key "
            "WHERE i.run_id=? AND i.role='source' AND i.start_seq<=? AND "
            "(i.end_seq IS NULL OR ?<i.end_seq) "
            "ORDER BY i.path, d.qualified_name, i.lineage_id",
            (run_id, seq, seq),
        ).fetchall()
        return {"files": files, "functions": functions}
    finally:
        conn.close()


_LAG3_STATUSES = {"hit", "miss", "censored", "unmapped", "not_applicable"}
_MAPPING_SOURCES = {"explicit", "heuristic"}
# C 的 cochange_rows() 输出中，回填到 change_summary 的字段及其存放目标。
_LAG_FIELDS = (
    "lag3_status", "lag3_distance", "lag3_match_sha", "lag3_mapping_source",
    "matched_module", "source_path", "test_path",
)
_REASON_TAG = "[lag3]"


def save_lag(run_id: str, rows, ctx: RunContext) -> None:
    """在完整研究区间结束后，把 C 的 Lag-3 统计结果事务性回填。

    rows 为 C 的 cochange_rows() 返回的 dict 记录列表，每条必须含
    ``seq`` 与 ``sha``（完整 Git 对象 ID）。按 (run_id, seq) 定位对应的
    非基线 change_summary，核对 SHA 后写入 lag3 字段与 reason。整批一个
    事务，任意校验失败即整体回滚。不修改 S/T 等原始分析数据、不动
    checkpoint。幂等：重复回填同一份结果不产生新增记录。
    """
    conn = _connect(ctx.db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        _run_exists(conn, run_id)
        if ctx.run_id != run_id:
            raise WriteConsistencyError(
                f"RunContext.run_id（{ctx.run_id}）与调用参数 run_id（{run_id}）不一致"
            )
        _validate_rows(run_id, rows)
        for row in rows:
            seq = _to_positive_int(row["seq"], "seq")
            sha = row["sha"]
            _check_sha(sha)
            _backfill_row(conn, run_id, seq, sha, row)
        conn.execute("COMMIT")
    except (sqlite3.Error, WriteConsistencyError, ValueError) as exc:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        if isinstance(exc, (WriteConsistencyError, ValueError)):
            raise
        raise WriteConsistencyError(str(exc)) from exc
    finally:
        conn.close()


def _run_exists(conn, run_id: str) -> None:
    row = conn.execute(
        "SELECT 1 FROM analysis_runs WHERE run_id=?", (run_id,)
    ).fetchone()
    if row is None:
        raise WriteConsistencyError(f"运行不存在：{run_id}")


def _to_positive_int(value, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise WriteConsistencyError(f"{name} 必须是正整数，得到 {value!r}")
    return value


def _check_sha(sha) -> None:
    if not isinstance(sha, str) or len(sha) not in (40, 64) or not sha.isascii():
        raise WriteConsistencyError(f"非法提交 SHA：{sha!r}")
    if not all(c in "0123456789abcdefABCDEF" for c in sha):
        raise WriteConsistencyError(f"非法提交 SHA 字符：{sha!r}")


def _validate_rows(run_id: str, rows) -> None:
    if not isinstance(rows, (list, tuple)) or not rows:
        raise WriteConsistencyError("rows 必须是非空记录列表")
    seen_check = {}
    for row in rows:
        if not isinstance(row, dict):
            raise WriteConsistencyError(f"行不是记录：{row!r}")
        if "seq" not in row or "sha" not in row:
            raise WriteConsistencyError("行缺少 seq 或 sha 字段")
        # 每条记录必须携带与目标运行一致的 run_id，禁止跨运行写入。
        row_run = row.get("run_id")
        if row_run is None:
            raise WriteConsistencyError(f"行缺少 run_id：seq={row.get('seq')!r}")
        if row_run != run_id:
            raise WriteConsistencyError(
                f"行 run_id（{row_run!r}）与目标 run_id（{run_id}）不一致，"
                f"拒绝跨运行写入"
            )
        seq = _to_positive_int(row["seq"], "seq")
        if seq in seen_check:
            raise WriteConsistencyError(f"重复 seq：{seq}")
        seen_check[seq] = True
        status = row.get("lag3_status")
        if status is None:
            continue
        _validate_lag_fields(status, row)


def _validate_lag_fields(status, row) -> None:
    if status not in _LAG3_STATUSES:
        raise WriteConsistencyError(f"非法 lag3_status：{status!r}")
    distance = row.get("lag3_distance")
    match_sha = row.get("lag3_match_sha")
    mapping = row.get("lag3_mapping_source")
    module = row.get("matched_module")
    source_path = row.get("source_path")
    test_path = row.get("test_path")
    if status == "hit":
        if not (isinstance(distance, int) and 1 <= distance <= 3):
            raise WriteConsistencyError(f"hit 距离必须在 1..3：{distance!r}")
        if not (isinstance(match_sha, str) and match_sha):
            raise WriteConsistencyError("hit 必须提供匹配 SHA")
        if mapping not in _MAPPING_SOURCES:
            raise WriteConsistencyError(f"hit 映射来源必须是 explicit/heuristic：{mapping!r}")
        if not module or not source_path or not test_path:
            raise WriteConsistencyError("hit 必须提供 module/source_path/test_path")
    else:
        for name, value in (
            ("lag3_distance", distance), ("lag3_match_sha", match_sha),
            ("lag3_mapping_source", mapping), ("matched_module", module),
            ("source_path", source_path), ("test_path", test_path),
        ):
            if value is not None:
                raise WriteConsistencyError(
                    f"{status} 不应带 {name}：{value!r}"
                )


def _target_sha_for_hit(conn, run_id: str, seq: int, status: str,
                        distance, match_sha) -> None:
    """对 hit 记录核对目标版本 SHA：target_seq = seq + distance。"""
    target_seq = seq + distance
    row = conn.execute(
        "SELECT sha FROM revisions WHERE run_id=? AND seq=?",
        (run_id, target_seq),
    ).fetchone()
    if row is None:
        raise WriteConsistencyError(
            f"hit 目标版本不存在：seq {seq} 距离 {distance} 指向 "
            f"seq {target_seq}，run {run_id} 无此版本"
        )
    if row[0] != match_sha:
        raise WriteConsistencyError(
            f"hit 命中 SHA 不一致：seq {seq} 距离 {distance} 指向 "
            f"seq {target_seq} 的 SHA {row[0]}，输入 {match_sha}"
        )


def _backfill_row(conn, run_id: str, seq: int, sha: str, row: dict) -> None:
    """定位非基线 change_summary，核对 SHA 与目标版本后写入 lag3 字段。"""
    rec = conn.execute(
        "SELECT is_baseline, sha FROM revisions WHERE run_id=? AND seq=?",
        (run_id, seq),
    ).fetchone()
    if rec is None:
        raise WriteConsistencyError(f"seq {seq} 在 run {run_id} 不存在")
    if rec[0] == 1:
        raise WriteConsistencyError(f"seq {seq} 是基线，不参与 Lag-3")
    if rec[1] != sha:
        raise WriteConsistencyError(
            f"seq {seq} SHA 不一致：库里 {rec[1]}，输入 {sha}"
        )
    summary = conn.execute(
        "SELECT reason FROM change_summary WHERE run_id=? AND seq=?",
        (run_id, seq),
    ).fetchone()
    if summary is None:
        raise WriteConsistencyError(f"seq {seq} 缺少 change_summary，需先写入变更摘要")

    status = row.get("lag3_status")
    if status is None:
        # 无统计结果：只追加标记，不覆盖已有 lag 字段。
        _note_reason(conn, run_id, seq, summary[0], explicit=None)
        return
    _validate_lag_fields(status, row)
    if status == "hit":
        _target_sha_for_hit(conn, run_id, seq, status,
                            row["lag3_distance"], row["lag3_match_sha"])
    values = {
        "lag3_status": status,
        "lag3_distance": row.get("lag3_distance"),
        "lag3_match_sha": row.get("lag3_match_sha"),
        "lag3_mapping_source": row.get("lag3_mapping_source"),
        "matched_module": row.get("matched_module"),
        "source_path": row.get("source_path"),
        "test_path": row.get("test_path"),
    }
    reason = row.get("reason")
    explicit = str(reason) if reason is not None else None
    _note_reason(conn, run_id, seq, summary[0], explicit=explicit)
    conn.execute(
        "UPDATE change_summary SET lag3_status=?, lag3_distance=?, "
        "lag3_match_sha=?, lag3_mapping_source=?, matched_module=?, "
        "source_path=?, test_path=? WHERE run_id=? AND seq=?",
        (values["lag3_status"], values["lag3_distance"], values["lag3_match_sha"],
         values["lag3_mapping_source"], values["matched_module"],
         values["source_path"], values["test_path"], run_id, seq),
    )


def _split_reason(existing_reason) -> list[str]:
    """把已有 reason 拆成有序片段，去空并去掉末尾重复的 [lag3]。"""
    parts = list(existing_reason.split("+")) if existing_reason else []
    pieces = [p for p in parts if p]
    # 幂等保护：旧实现可能在末尾重复追加多个 [lag3]，合并为只剩一个。
    if pieces and pieces[-1] == _REASON_TAG:
        # 保留最后一个 [lag3]；去掉其前紧邻的重复 [lag3]。
        cleaned = []
        for p in pieces:
            if p == _REASON_TAG and cleaned and cleaned[-1] == _REASON_TAG:
                continue
            cleaned.append(p)
        pieces = cleaned
    return pieces


def _note_reason(conn, run_id, seq, existing_reason, explicit) -> None:
    """把 Lag-3 标记合并进 reason：保留已有诊断，只追加一次。"""
    tag = _REASON_TAG
    pieces = _split_reason(existing_reason)

    def _add_unique(p: str) -> None:
        if p and p not in pieces:
            pieces.append(p)

    if explicit is not None and explicit:
        for p in str(explicit).split("+"):
            _add_unique(p)
    _add_unique(tag)  # 天然只出现一次
    joined = "+".join(pieces)
    conn.execute(
        "UPDATE change_summary SET reason=? WHERE run_id=? AND seq=?",
        (joined or None, run_id, seq),
    )


def revision_sha(run_id: str, ctx: RunContext, seq: int) -> str:
    """返回 run 内某一序号的完整提交 SHA。"""
    conn = _connect(ctx.db_path)
    try:
        row = conn.execute(
            "SELECT sha FROM revisions WHERE run_id=? AND seq=?", (run_id, seq)
        ).fetchone()
        if row is None:
            raise WriteConsistencyError(f"seq {seq} 在 run {run_id} 不存在")
        return row[0]
    finally:
        conn.close()


def get_blob(key, ctx: RunContext):
    """读取 blob_analysis 缓存行，返回 (status, features) 或 None。

    key 为 (object_format, blob_oid, parser_key, cst_key)。未做过 CST 分析
    时返回 None；显式标记未运行返回 ("not_run", None)。
    """
    if len(key) != 4:
        raise ValueError("expected (object_format, blob_oid, parser_key, cst_key)")
    object_format, blob_oid, parser_key, cst_key = key
    conn = _connect(ctx.db_path)
    try:
        row = conn.execute(
            "SELECT cst_status, cst_key FROM blob_analysis WHERE object_format=? AND "
            "blob_oid=? AND parser_key=?",
            (object_format, blob_oid, parser_key),
        ).fetchone()
        if row is None or row[1] != cst_key or row[0] == "not_run":
            return None
        if row[0] == "pending":
            return ("not_run", None)
        # 已对齐/部分：组装该 blob 内各函数的 CstFeature。
        features = conn.execute(
            "SELECT local_key, cst_aligned, has_docstring, annotated_params, "
            "has_return_annotation, fully_annotated FROM function_defs WHERE "
            "analysis_id=(SELECT analysis_id FROM blob_analysis WHERE "
            "object_format=? AND blob_oid=? AND parser_key=?) "
            "ORDER BY local_key",
            (object_format, blob_oid, parser_key),
        ).fetchall()
        cst_features = [
            CstFeature(local_key, bool(cst_aligned), has_docstring,
                       annotated_params, has_return_annotation, fully_annotated)
            for (local_key, cst_aligned, has_docstring, annotated_params,
                 has_return_annotation, fully_annotated) in features
        ]
        return (row[0], tuple(cst_features))
    finally:
        conn.close()


def save_cst(key, features, status, ctx: RunContext) -> None:
    """持久化月末 LibCST 特征到 blob_analysis 与 function_defs。"""
    if len(key) != 4:
        raise ValueError("expected (object_format, blob_oid, parser_key, cst_key)")
    object_format, blob_oid, parser_key, cst_key = key
    if status not in ("ok", "partial", "failed"):
        raise ValueError(f"非法 CST 状态：{status!r}")
    conn = _connect(ctx.db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT analysis_id, cst_status FROM blob_analysis WHERE object_format=?"
            " AND blob_oid=? AND parser_key=?",
            (object_format, blob_oid, parser_key),
        ).fetchone()
        if row is None:
            raise WriteConsistencyError(
                f"blob 尚未登记：{object_format}/{blob_oid}/{parser_key}"
            )
        analysis_id, existing_status = row
        if existing_status not in ("pending", None, "not_run"):
            # 已有有效 CST 结果，幂等跳过（不覆盖、不重复）。
            conn.execute("ROLLBACK")
            return
        conn.execute(
            "UPDATE blob_analysis SET cst_key=?, cst_status=?, cst_error=NULL "
            "WHERE analysis_id=?",
            (cst_key, status, analysis_id),
        )
        for feature in features:
            conn.execute(
                "UPDATE function_defs SET cst_aligned=?, has_docstring=?, "
                "annotated_params=?, has_return_annotation=?, fully_annotated=? "
                "WHERE analysis_id=? AND local_key=?",
                (int(feature.cst_aligned), feature.has_docstring,
                 feature.annotated_params, feature.has_return_annotation,
                 feature.fully_annotated, analysis_id, feature.local_key),
            )
        conn.execute("COMMIT")
    except sqlite3.IntegrityError as exc:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise WriteConsistencyError(str(exc)) from exc
    except Exception as exc:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()


def save_month(run_id: str, rows, ctx: RunContext, active_at_fn=None) -> None:
    """按 (run_id, month) 幂等写入月末快照到 snapshots 表。"""
    conn = _connect(ctx.db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        for row in rows:
            if not isinstance(row, dict) or "month" not in row:
                raise WriteConsistencyError(f"非法月份行：{row!r}")
            month = row["month"]
            seq = row.get("seq")
            if type(seq) is not int or seq < 0:
                raise WriteConsistencyError("invalid month sequence")
            conn.execute(
                "INSERT INTO snapshots(run_id, month, seq, source_files, "
                "parsed_files, source_sloc, source_functions, test_sloc, test_defs, "
                "cc_median, cc_p90, high_cc_count, smell_count, smelly_functions, "
                "parse_ratio, cst_aligned_count, doc_count, annotated_count, "
                "quality_note) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(run_id, month) DO UPDATE SET "
                "seq=excluded.seq, source_files=excluded.source_files, "
                "parsed_files=excluded.parsed_files, source_sloc=excluded.source_sloc, "
                "source_functions=excluded.source_functions, "
                "test_sloc=excluded.test_sloc, test_defs=excluded.test_defs, "
                "cc_median=excluded.cc_median, cc_p90=excluded.cc_p90, "
                "high_cc_count=excluded.high_cc_count, "
                "smell_count=excluded.smell_count, "
                "smelly_functions=excluded.smelly_functions, "
                "parse_ratio=excluded.parse_ratio, "
                "cst_aligned_count=excluded.cst_aligned_count, "
                "doc_count=excluded.doc_count, annotated_count=excluded.annotated_count, "
                "quality_note=excluded.quality_note",
                (run_id, month, seq, _i(row.get("source_files")),
                 _i(row.get("parsed_files")), _i(row.get("sloc")),
                 _i(row.get("functions")), _ni(row.get("test_sloc")),
                 _ni(row.get("test_defs")), row.get("cc_median"),
                 row.get("cc_p90"), _i(row.get("cc_gt_10")),
                 row.get("smell_entries"), _i(row.get("smell_functions")),
                 row.get("parse_rate"), _i(row.get("aligned")),
                 row.get("doc_functions"), row.get("fully_annotated"),
                 _sn(row.get("quality_note"))),
            )
        conn.execute("COMMIT")
    except sqlite3.IntegrityError as exc:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise WriteConsistencyError(str(exc)) from exc
    except WriteConsistencyError:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def active_at_sql(run_id, conn, seq, source_only=True):
    """直接以连接查询活动文件/函数，供 save_month 复用。"""
    files = conn.execute(
        "SELECT f.path, f.role, f.blob_oid, a.status, a.file_sloc "
        "FROM file_intervals f LEFT JOIN blob_analysis a "
        "ON f.analysis_id=a.analysis_id "
        "WHERE f.run_id=? AND f.start_seq<=? AND "
        "(f.end_seq IS NULL OR ?<f.end_seq) ORDER BY f.path",
        (run_id, seq, seq),
    ).fetchall()
    functions = conn.execute(
        "SELECT i.lineage_id, i.path, d.qualified_name, d.cc, d.sloc "
        "FROM function_intervals AS i JOIN function_defs AS d "
        "ON d.analysis_id=i.analysis_id AND d.local_key=i.local_key "
        "WHERE i.run_id=? AND i.role='source' AND i.start_seq<=? AND "
        "(i.end_seq IS NULL OR ?<i.end_seq) "
        "ORDER BY i.path, d.qualified_name, i.lineage_id",
        (run_id, seq, seq),
    ).fetchall()
    if source_only:
        files = [f for f in files if f[1] == "source"]
    return files, functions


def _i(v) -> int:
    return 0 if v is None else int(v)


def _ni(v):
    return None if v is None else int(v)


def _sn(v):
    return None if v in (None, "") else str(v)


def mark_cst_not_run(run_id: str, ctx: RunContext, key) -> None:
    """把未运行的 CST 状态登记为 not_run，避免后续误判重复解析。"""
    object_format, blob_oid, parser_key, _cst_key = key
    conn = _connect(ctx.db_path)
    try:
        conn.execute(
            "UPDATE blob_analysis SET cst_status='not_run' WHERE object_format=? "
            "AND blob_oid=? AND parser_key=? AND cst_status='pending'",
            (object_format, blob_oid, parser_key),
        )
        conn.commit()
    finally:
        conn.close()


def finish_run(ctx, expected):
    """Mark a complete history only after the Lag pass has committed."""
    conn = _connect(ctx.db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        result = conn.execute("""
            UPDATE analysis_runs SET status='complete', finished_at=coalesce(finished_at,?)
            WHERE run_id=? AND checkpoint_seq=? AND status IN ('running','complete')
              AND tip_sha=(SELECT sha FROM revisions WHERE run_id=? AND seq=?)
              AND (SELECT count(*) FROM change_summary WHERE run_id=?
                   AND lag3_status IS NOT NULL)=?
        """, (int(time.time()), ctx.run_id, expected, ctx.run_id, expected, ctx.run_id, expected))
        if result.rowcount != 1:
            raise WriteConsistencyError("incomplete study")
        conn.commit()
    finally:
        conn.close()


def register_artifacts(study_id, items, *, ctx):
    """Register a validated batch atomically. Exact replay is idempotent."""
    import re
    from pathlib import PureWindowsPath

    conn = _connect(ctx.db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM analysis_runs WHERE run_id=? AND study_id=? "
                            "AND status='complete'", (ctx.run_id, study_id)).fetchone():
            raise WriteConsistencyError("study not complete")
        for item in items:
            path, digest, kind = item["rel_path"], item["sha256"], item["kind"]
            if (PureWindowsPath(path).anchor or "\\" in path or not kind
                    or any(p in ("", ".", "..") for p in path.split("/"))
                    or not re.fullmatch("[0-9a-f]{64}", digest)):
                raise ValueError("invalid artifact")
            key = study_id, ctx.run_id, path
            old = conn.execute("SELECT kind,sha256 FROM artifacts WHERE study_id=? "
                               "AND run_id=? AND rel_path=?", key).fetchone()
            if old and old != (kind, digest):
                raise WriteConsistencyError("artifact changed")
            if not old:
                conn.execute("INSERT INTO artifacts(study_id,run_id,rel_path,kind,sha256,"
                             "created_at) VALUES(?,?,?,?,?,?)", (*key, kind, digest, int(time.time())))
        conn.commit()
    finally:
        conn.close()
