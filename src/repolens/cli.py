"""Command-line entry point for RepoLens."""

import argparse
from pathlib import Path
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m repolens", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Analyze repository history", allow_abbrev=False)
    run.add_argument("--config", type=Path, required=True, help="Study TOML file")
    run.add_argument("--repo", help="Limit the study to a registered repository")

    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code

    if not args.config.is_file():
        print(f"repolens: configuration file not found: {args.config}", file=sys.stderr)
        return 2

    # Never substitute fixture results for an analysis run.
    print("repolens: run unavailable: Git miner, SQLite store and statistics "
          "are not connected", file=sys.stderr)
    return 1
