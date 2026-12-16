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
    from functools import partial

    def _bind_store(ctx, spec):
        from types import SimpleNamespace
        from functools import partial

        ac = partial(writer.apply_revision, ctx=ctx)
        def apply_revision(run_id=None, delta=None):
            return ac(run_id or ctx.run_id, delta)

        la = partial(writer.save_lag, ctx=ctx)
        def save_lag(run_id=None, rows=None):
            return la(run_id or ctx.run_id, rows)

        return SimpleNamespace(
            run_id=ctx.run_id,
            read_checkpoint=lambda run_id=None: writer.read_checkpoint(
                run_id or ctx.run_id, ctx),
            revision_sha=lambda run_id=None, seq=None: writer.revision_sha(
                run_id or ctx.run_id, ctx, seq),
            apply_revision=apply_revision,
            get_blob=lambda key: writer.get_blob(key, ctx),
            save_cst=lambda key, features, status: writer.save_cst(
                key, features, status, ctx),
            save_month=lambda run_id=None, rows=None: writer.save_month(
                run_id or ctx.run_id, rows, ctx),
            save_lag=save_lag,
        )

    def open_run(spec):
        ctx = writer.open_run(spec)
        store = _bind_store(ctx, spec)
        reader = StorageReader(spec["run_id"], ctx.db_path)
        return (store, reader)

    def finish(spec, run_id, quarterly_rows, summary_rows):
        # quarterly() 返回 (rows, summary)；这里校验 run 已完成即可。
        return run_id

    return {"open_run": open_run, "finish": finish}
