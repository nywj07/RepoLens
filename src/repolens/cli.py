"""Command-line entry point for RepoLens."""

import argparse
import sqlite3
import subprocess
import tomllib
from datetime import datetime, timedelta
from types import SimpleNamespace
from functools import partial
from pathlib import Path
import sys


def main(argv=None, *, ports=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m repolens", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Analyze repository history", allow_abbrev=False)
    run.add_argument("--config", type=Path, required=True, help="Study TOML file")
    run.add_argument("--repo", help="Limit the study to a registered repository")
    run.add_argument("--limit", type=int, help="Isolated short trial")
    run.add_argument("--experiment-id")
    register = commands.add_parser("register", allow_abbrev=False)
    register.add_argument("repo")
    register.add_argument("path", type=Path)
    check = commands.add_parser("preflight", allow_abbrev=False)
    check.add_argument("--config", type=Path, required=True)
    check.add_argument("--repo")
    check.add_argument("--limit", type=int, help="Select the matching isolated trial")
    check.add_argument("--experiment-id")
    export = commands.add_parser("export", allow_abbrev=False)
    export.add_argument("--study", required=True)
    export.add_argument("--repo")
    export.add_argument("--limit", type=int, help="Select the matching isolated trial")
    export.add_argument("--out", type=Path, required=True)

    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code

    if hasattr(args, "config") and not args.config.is_file():
        print(f"repolens: configuration file not found: {args.config}", file=sys.stderr)
        return 2

    try:
        if args.command == "run" and args.repo == "micro":
            if args.limit is not None:
                raise ValueError("micro requires the full fixture")
            run_id = _run_micro(args.config.resolve(), args.repo)
        else:
            from .app.study import dispatch
            run_id = dispatch(args, ports)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, ImportError,
            sqlite3.Error, subprocess.CalledProcessError) as exc:
        print(f"repolens: {exc}", file=sys.stderr)
        return 1
    print(run_id)
    return 0


def _run_micro(config: Path, repo_id):
    """Local M1 integration only. Paths are relative to the temporary TOML."""
    from .app.pipeline import run_pipeline

    try:
        from .mining.history import MinerImpl, RunContext
        from .storage import writer
        from .statistics import cochange
    except ImportError as exc:
        raise RuntimeError(f"run unavailable: modules not connected ({exc})") from exc

    with config.open("rb") as stream:
        cfg = tomllib.load(stream)
    if repo_id != "micro":
        raise ValueError("only --repo micro is supported in M1")
    repo, = [r for r in cfg["repositories"] if r["id"] == repo_id]
    study = cfg["study"]
    path = (config.parent / repo["path"]).resolve()
    db = (config.parent / study["db_path"]).resolve()
    if not (path / ".git").exists() or db.is_relative_to(path) or db.exists():
        raise ValueError("expected a local Git repository and a fresh external database")

    def timestamp(key):
        dt = datetime.fromisoformat(study[key])
        if dt.utcoffset() != timedelta(0):
            raise ValueError("expected UTC study window")
        return int(dt.timestamp())

    spec = dict(run_id=study["run_id"], study_id=study["id"], repo_id=repo_id,
                repo_path=str(path), db_path=db, object_format=repo.get("object_format", "sha1"),
                tip=repo["ref"], tip_sha=repo["ref"], baseline_sha=repo["baseline_sha"],
                start_utc=timestamp("start_utc"), end_utc=timestamp("end_utc"), config=cfg)
    if spec["start_utc"] >= spec["end_utc"]:
        raise ValueError("invalid study window")
    miner = MinerImpl(RunContext(repo_path=path, object_format=spec["object_format"]))
    if not hasattr(writer, "save_lag"):
        raise RuntimeError("storage.save_lag is not connected")
    ctx = writer.open_run(spec)

    def source_paths_at(run_id, seq):
        active = writer.active_at(run_id=run_id, ctx=ctx, seq=seq)
        return tuple(row[0] for row in active["files"] if row[1] == "source")

    store = SimpleNamespace(
        apply_revision=partial(writer.apply_revision, ctx=ctx),
        source_paths_at=source_paths_at,
        save_lag=partial(writer.save_lag, ctx=ctx),
    )
    return run_pipeline(spec, miner, store, cochange)
