"""B4/B5 持久化存储的 study_ports：把启动注入命令、给出事务性写入窗口。

store 是 writer 的函数集合（via RunContext），reader 是 StorageReader。
bundle.run(spec) 约定：spec["open_run"](spec) 返回 (store, reader)，
spec["finish"](run_id, quarterly_rows, summary_rows) 负责回填 Lag-3 与
checkpoint 推进后的清扫。
"""

from __future__ import annotations

from . import writer
from .reader import StorageReader


def study_ports():
    from pathlib import Path
    from types import SimpleNamespace
    from repolens.mining.history import MinerImpl, RunContext

    bound = {}

    def git(spec):
        repo = spec["repo_id"]
        if not repo or not all(c.isalnum() or c in "-_." for c in repo):
            raise ValueError("invalid repository id")
        path = spec.get("repo_path")
        if not path:
            path = (Path(".repolens/registry") / (repo + ".txt")).read_text(encoding="utf8")
        return MinerImpl(RunContext(Path(path), spec["object_format"]))

    def _bind_store(ctx, reader):
        def apply_revision(run_id, delta):
            writer.apply_revision(run_id, ctx, delta)

        def save_lag(run_id, rows):
            writer.save_lag(run_id, rows=rows, ctx=ctx)

        return SimpleNamespace(
            run_id=ctx.run_id,
            read_checkpoint=lambda run_id=None: writer.read_checkpoint(
                run_id or ctx.run_id, ctx),
            revision_sha=lambda run_id=None, seq=None: writer.revision_sha(
                run_id or ctx.run_id, ctx, seq),
            apply_revision=apply_revision,
            source_paths_at=reader.source_paths_at,
            get_blob=lambda key: writer.get_blob(key, ctx),
            save_cst=lambda key, features, status: writer.save_cst(
                key, features, status, ctx),
            save_month=lambda run_id=None, rows=None: writer.save_month(
                run_id or ctx.run_id, rows, ctx),
            save_lag=save_lag,
        )

    def open_run(spec):
        params = dict(spec)
        params.setdefault("tip_sha", params["tip"])
        params.setdefault("repo_path", str(params["miner"].ctx.repo_path))
        ctx = writer.open_run(params)
        bound[ctx.run_id] = ctx, spec["change_count"]
        reader = StorageReader(ctx.run_id, ctx.db_path)
        return _bind_store(ctx, reader), reader

    def finish(run_id, quarterly_rows, summary_rows):
        if any(row.run_id != run_id for row in (*quarterly_rows, *summary_rows)):
            raise ValueError("quarterly result belongs to another run")
        writer.finish_run(*bound[run_id])
        return run_id

    return {"git": git, "open_run": open_run, "finish": finish}
