"""Study inputs and dependency checks shared by the CLI and integration tests."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunPaths:
    directory: Path
    database: Path
    output: Path


def run_paths(root, study_id, repo_id, limit=None):
    for name in (study_id, repo_id):
        if not name or name in (".", "..") or any(
                not (c.isalnum() or c in "-_.") for c in name):
            raise ValueError("invalid study or repository id")
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("expected positive trial length")
    mode = "full" if limit is None else f"trial-{limit}"
    directory = Path(root) / study_id / repo_id / mode
    return RunPaths(directory, directory / "analysis.sqlite", directory / "export")


def require_ports(ports, *names):
    missing = [name for name in names if not callable(ports.get(name))]
    if missing:
        raise RuntimeError("missing study dependencies: " + ", ".join(missing))
