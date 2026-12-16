"""SQLite 只读适配器：把落库结果按 contracts.Reader 协议回读。

所有查询显式限定 run_id，按主线序号、路径与局部键稳定排序，供
statistics（cochange/monthly/rq2）在真实 run 结束后直接读取。
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, UTC
from pathlib import Path

from repolens.contracts import (
    ChangeFacts, ChangeRow, ChangeSet, CstFeature, FileChange, FunctionDef,
    FunctionEvent, FunctionRef, Revision, SmellHit,
)
from repolens.contracts.ports import SnapshotFile, SnapshotFunction, SnapshotInputs


class StorageReader:
    """按 contracts.Reader 实现的数据库只读读取器。"""

    def __init__(self, run_id: str, db_path):
        self.run_id = run_id
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def changes(self, run_id: str):
        """非基线提交的 (ChangeSet, ChangeFacts) 流，按序号稳定排序。"""
        if run_id != self.run_id:
            raise KeyError(run_id)
        conn = self._connect()
        try:
            revisions = conn.execute(
                "SELECT seq, sha, first_parent, parent_count, committed_at, "
                "bucket_time FROM revisions WHERE run_id=? AND is_baseline=0 "
                "ORDER BY seq",
                (run_id,),
            ).fetchall()
            rows = []
            for (seq, sha, first_parent, parent_count, committed_at, bucket_time) in revisions:
                files = conn.execute(
                    "SELECT change_no, kind, old_path, new_path, old_oid, new_oid, "
                    "old_role, new_role, added, deleted, rename_score, mode_only, "
                    "old_mode, new_mode FROM file_changes WHERE run_id=? AND seq=? "
                    "ORDER BY change_no",
                    (run_id, seq),
                ).fetchall()
                file_changes = tuple(
                    FileChange(
                        change_no=cn, kind=k, old_path=old_path, new_path=new_path,
                        old_oid=old_oid, new_oid=new_oid, old_role=old_role,
                        new_role=new_role, added=added, deleted=deleted,
                        rename_score=rename_score, mode_only=bool(mode_only),
                        old_mode=old_mode, new_mode=new_mode,
                    )
                    for (cn, k, old_path, new_path, old_oid, new_oid, old_role,
                         new_role, added, deleted, rename_score, mode_only,
                         old_mode, new_mode) in files
                )
                facts = conn.execute(
                    "SELECT S, T, source_churn, ast_complete, structural_change, "
                    "test_def_changed, is_merge FROM change_summary WHERE run_id=? "
                    "AND seq=?",
                    (run_id, seq),
                ).fetchone()
                if facts is None:
                    raise ValueError(f"seq {seq} 缺少 change_summary")
                revision = Revision(
                    run_id=run_id, seq=seq, sha=sha, first_parent=first_parent,
                    parent_count=parent_count,
                    committed_at=datetime.fromtimestamp(committed_at, UTC),
                    bucket_time=datetime.fromtimestamp(bucket_time, UTC),
                    is_baseline=False,
                )
                row = ChangeRow(
                    changes=ChangeSet(revision, file_changes),
                    facts=ChangeFacts(
                        S=bool(facts[0]), T=bool(facts[1]), source_churn=facts[2],
                        ast_complete=bool(facts[3]), structural_change=facts[4],
                        test_def_changed=facts[5], is_merge=bool(facts[6]),
                    ),
                )
                rows.append(row)
            return rows
        finally:
            conn.close()

    def source_paths_at(self, run_id: str, seq: int):
        """起点全部生产路径（活动区间，删项补查第一父）。"""
        if run_id != self.run_id:
            raise KeyError(run_id)
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT DISTINCT path FROM file_intervals WHERE run_id=? AND "
                "role='source' AND start_seq<=? AND "
                "(end_seq IS NULL OR ?>end_seq) ORDER BY path",
                (run_id, seq, seq),
            ).fetchall()
            # 包含当前序号修改中新增的生产路径
            added = conn.execute(
                "SELECT DISTINCT new_path FROM file_changes WHERE run_id=? AND "
                "new_role='source' AND new_path IS NOT NULL AND seq<=? "
                "ORDER BY new_path",
                (run_id, seq),
            ).fetchall()
            paths = {p for (p,) in rows}
            paths.update(p for (p,) in added if p)
            return sorted(paths)
        finally:
            conn.close()

    def snapshot_inputs(self, run_id: str, seq: int) -> SnapshotInputs:
        """在指定序号还原文件行与函数行（含 CST 特征）。"""
        if run_id != self.run_id:
            raise KeyError(run_id)
        conn = self._connect()
        try:
            file_rows = conn.execute(
                "SELECT f.path, f.role, a.status, a.file_sloc "
                "FROM file_intervals f LEFT JOIN blob_analysis a "
                "ON f.analysis_id=a.analysis_id "
                "WHERE f.run_id=? AND f.start_seq<=? AND "
                "(f.end_seq IS NULL OR ?>f.end_seq) ORDER BY f.path, f.start_seq",
                (run_id, seq, seq),
            ).fetchall()
            # 同一路径只保留最近一次开启的区间，避免重复文件行。
            files = tuple(
                SnapshotFile(path=path, role=role, file_sloc=file_sloc, status=status)
                for (path, role, status, file_sloc) in _dedupe_last(file_rows)
            )

            fn_rows = conn.execute(
                "SELECT i.lineage_id, i.path, i.role, "
                "d.qualified_name, d.occurrence, d.start_line, d.end_line, d.signature, "
                "d.content_hash, d.struct_hash, d.cc, d.depth, d.sloc, d.params, "
                "d.test_candidate, d.cst_aligned, d.has_docstring, d.annotated_params, "
                "d.has_return_annotation, d.fully_annotated, "
                "d.analysis_id, d.local_key "
                "FROM function_intervals AS i JOIN function_defs AS d "
                "ON d.analysis_id=i.analysis_id AND d.local_key=i.local_key "
                "WHERE i.run_id=? AND i.start_seq<=? AND "
                "(i.end_seq IS NULL OR ?>i.end_seq) "
                "ORDER BY i.path, d.qualified_name, i.lineage_id",
                (run_id, seq, seq),
            ).fetchall()
            functions = []
            seen_lineage = set()
            for row in fn_rows:
                (lineage_id, path, role, qualified_name, occurrence, start_line,
                 end_line, signature, content_hash, struct_hash, cc, depth, sloc,
                 params, test_candidate, cst_aligned, has_docstring,
                 annotated_params, has_return_annotation, fully_annotated,
                 analysis_id, local_key) = row
                # 同一 lineage 的多段活动区间只保留最近一次开启（最后一条）。
                if lineage_id in seen_lineage:
                    continue
                seen_lineage.add(lineage_id)
                definition = FunctionDef(
                    local_key=local_key, qualified_name=qualified_name,
                    occurrence=occurrence, start_line=start_line, end_line=end_line,
                    signature=signature, content_hash=content_hash,
                    struct_hash=struct_hash, cc=cc, depth=depth, sloc=sloc,
                    params=params, test_candidate=bool(test_candidate),
                )
                # 该 lineage 当前活动区间的异味命中（最近一次开启的区间）。
                smell_rows = conn.execute(
                    "SELECT rule_id, threshold, observed FROM smell_hits "
                    "WHERE run_id=? AND lineage_id=? ORDER BY start_seq DESC "
                    "LIMIT 20",
                    (run_id, lineage_id),
                ).fetchall()
                cst = None
                if cst_aligned is not None:
                    cst = CstFeature(
                        local_key=local_key, cst_aligned=bool(cst_aligned),
                        has_docstring=has_docstring,
                        annotated_params=annotated_params,
                        has_return_annotation=has_return_annotation,
                        fully_annotated=fully_annotated,
                    )
                functions.append(SnapshotFunction(
                    lineage_id=lineage_id, path=path, role=role,
                    definition=definition, smell_hits=tuple(
                        SmellHit(lineage_id=lineage_id, rule_id=r, threshold=t,
                                 observed=o)
                        for (r, t, o) in smell_rows
                    ), cst=cst,
                ))
            return SnapshotInputs(files=files, functions=tuple(functions))
        finally:
            conn.close()

    def events(self, run_id: str, start_seq: int, end_seq: int):
        """半开区间内事件，按 (seq, event_no) 稳定排序。"""
        if run_id != self.run_id:
            raise KeyError(run_id)
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT seq, event_no, lineage_id, old_path, new_path, "
                "old_analysis_id, old_local_key, new_analysis_id, new_local_key, "
                "flags_json, match_method, candidate_count, structural_change "
                "FROM function_events WHERE run_id=? AND ?<=seq AND seq<? "
                "ORDER BY seq, event_no",
                (run_id, start_seq, end_seq),
            ).fetchall()
            events = []
            for (seq, event_no, lineage_id, old_path, new_path, old_analysis_id,
                 old_local_key, new_analysis_id, new_local_key, flags_json,
                 match_method, candidate_count, structural_change) in rows:
                old_ref = None
                if old_analysis_id is not None and old_local_key is not None:
                    oid, pkey = conn.execute(
                        "SELECT blob_oid, parser_key FROM blob_analysis WHERE "
                        "analysis_id=?", (old_analysis_id,)
                    ).fetchone()
                    old_ref = FunctionRef(old_path, oid, pkey, old_local_key)
                new_ref = None
                if new_analysis_id is not None and new_local_key is not None:
                    oid, pkey = conn.execute(
                        "SELECT blob_oid, parser_key FROM blob_analysis WHERE "
                        "analysis_id=?", (new_analysis_id,)
                    ).fetchone()
                    new_ref = FunctionRef(new_path, oid, pkey, new_local_key)
                events.append(FunctionEvent(
                    seq=seq, event_no=event_no, lineage_id=lineage_id,
                    old_ref=old_ref, new_ref=new_ref,
                    flags=tuple(json.loads(flags_json)) if flags_json else (),
                    match_method=match_method, candidate_count=candidate_count,
                    structural_change=structural_change,
                ))
            return events
        finally:
            conn.close()


def _dedupe_last(rows):
    """rows 形如 (path, *rest) 且已按 (path, start_seq) 排序，保留每个 path 最后一条。"""
    seen = {}
    for row in rows:
        seen[row[0]] = row
    return list(seen.values())

