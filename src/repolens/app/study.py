"""Study inputs and dependency checks shared by the CLI and integration tests."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import tomllib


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


def load_config(path):
    with path.open("rb") as stream:
        cfg = tomllib.load(stream)
    study = cfg["study"]
    start, end = (datetime.fromisoformat(study[k]) for k in ("start_utc", "end_utc"))
    if any(t.utcoffset() != timedelta(0) for t in (start, end)) or start >= end:
        raise ValueError("invalid UTC window")
    if (study["history"], study["timezone"], study["snapshot"]) != (
            "first_parent", "UTC", "month_end"):
        raise ValueError("unsupported study policy")
    for key in ("sloc", "params", "depth", "cc"):
        value = cfg["thresholds"][key]
        if type(value) is not int or value < 0:
            raise ValueError(f"invalid threshold {key}")
    if not cfg["repositories"]:
        raise ValueError("no repositories")
    ids = set()
    for repo in cfg["repositories"]:
        run_paths(".", study["id"], repo["id"])
        if repo["id"].casefold() in ids:
            raise ValueError("duplicate repository id")
        ids.add(repo["id"].casefold())
        roots = []
        for field in ("source_roots", "test_roots"):
            if not isinstance(repo[field], list) or not repo[field]:
                raise ValueError("missing roots")
            for root in repo[field]:
                parts = root.removesuffix("/").split("/")
                if any(p in ("", ".", "..") or "\\" in p or ":" in p for p in parts):
                    raise ValueError("invalid root")
                if any(p in cfg["analysis"]["exclude_dirs"] for p in parts):
                    raise ValueError("excluded root")
                if any(parts[:len(r)] == r or r[:len(parts)] == parts for r in roots):
                    raise ValueError("overlapping roots")
                roots.append(parts)
    mapping = cfg["cochange"].get("module_map")
    if mapping is not None:
        with (path.parent / mapping).open("rb") as stream:
            cfg["effective_map"] = tomllib.load(stream)
    return cfg


def dispatch(args, ports=None):
    if ports is None:
        ports = {}
    if args.command == "register":
        run_paths(".", "local", args.repo)
        require_ports(ports, "register")
        return ports["register"](args.repo, args.path.resolve())
    if args.command == "export":
        require_ports(ports, "completed", "export")
        record = ports["completed"](args.study, args.repo)
        if not record or record["status"] != "complete" or record.get("limit") is not None:
            raise ValueError("export requires a completed full run")
        return ports["export"](record, args.out)
    cfg = load_config(args.config)
    selected = [r for r in cfg["repositories"] if args.repo is None or r["id"] == args.repo]
    if not selected:
        raise ValueError("unknown repository")
    check_only = args.command == "preflight"
    required = ("preflight",) if check_only else (
        "preflight", "git", "store", "reader", "statistics", "finish")
    require_ports(ports, *required)
    results = []
    for repo in selected:
        limit = getattr(args, "limit", None)
        paths = run_paths(".repolens", cfg["study"]["id"], repo["id"], limit)
        spec = ports["preflight"](cfg, repo, paths, limit)
        if check_only:
            results.append(str(spec))
            continue
        stream = ports["git"](spec)
        run_id = ports["store"](spec, stream)
        reader = ports["reader"](run_id)
        stats = ports["statistics"](spec, reader)
        ports["finish"](spec, run_id, stats)
        results.append(run_id)
    return "\n".join(results)
