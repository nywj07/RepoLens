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
        if Path(mapping).is_absolute() or ".." in Path(mapping).parts:
            raise ValueError("expected relative module map")
        with (path.parent / mapping).open("rb") as stream:
            cfg["effective_map"] = tomllib.load(stream)
        for rules in cfg["effective_map"].values():
            if not isinstance(rules, dict) or set(rules) - {"source", "test"}:
                raise ValueError("invalid mapping sections")
            if set(rules.get("source", {})) & set(rules.get("test", {})):
                raise ValueError("conflicting module map paths")
    return cfg


def dispatch(args, ports=None):
    native = ports is None
    if ports is None:
        from .preflight import preflight, register
        ports = {"register": register, "preflight": lambda *values: preflight(values, experiment_id=getattr(args, "experiment_id", None))}
        if args.command in ("run", "export"):
            from importlib.util import find_spec
            if find_spec("repolens.storage") and find_spec("repolens.storage.study"):
                from repolens.storage.study import study_ports
                ports.update(study_ports())
                if args.command == "export":
                    from .publication import completed, publish
                    ports.update(completed=completed, export=publish)
    if args.command == "register":
        run_paths(".", "local", args.repo)
        require_ports(ports, "register")
        return ports["register"](args.repo, args.path.resolve())
    if args.command == "export":
        require_ports(ports, "completed", "export")
        from .bundle import export_study
        return export_study(args.study, args.out, completed=ports["completed"],
                            export=ports["export"], repo_id=args.repo, limit=args.limit)
    cfg = load_config(args.config)
    selected = [r for r in cfg["repositories"] if args.repo is None or r["id"] == args.repo]
    if not selected:
        raise ValueError("unknown repository")
    check_only = args.command == "preflight"
    required = ("preflight",)
    if not check_only:
        required += (("git", "open_run", "finish") if "open_run" in ports else
                     ("git", "store", "reader", "statistics", "finish"))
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
        if "open_run" in ports:
            from .bundle import run
            if native:
                from .preflight import _persist
                from importlib.metadata import version
                import subprocess
                revision = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
                code = revision.stdout.strip() or version("repolens")
                if not (paths.directory / "code-sha.txt").exists():
                    _persist(paths.directory / "code-sha.txt", code)
                stream = ScopedMiner(stream, repo, cfg["analysis"])
                _persist(paths.directory / "config.resolved.toml", args.config.read_text(encoding="utf8"))
                owner = {"requests": "psf", "flask": "pallets", "click": "pallets"}.get(repo["id"])
                url = f"https://github.com/{owner}/{repo['id']}.git" if owner else ""
                spec.update(ref_name=repo["ref"], upstream_url=url)
            results.append(run(dict(spec, miner=stream, config=cfg, db_path=paths.database,
                                    open_run=ports["open_run"], finish=ports["finish"])))
            continue
        run_id = ports["store"](spec, stream)
        reader = ports["reader"](run_id)
        stats = ports["statistics"](spec, reader)
        ports["finish"](spec, run_id, stats)
        results.append(run_id)
    return "\n".join(results)


class ScopedMiner:
    """Apply the frozen roots independently to both sides of moves."""

    def __init__(self, miner, repo, analysis):
        from functools import lru_cache
        self.miner = miner
        self.ctx = miner.ctx
        self.read_blob = lru_cache(maxsize=128)(miner.read_blob)
        self.excluded = set(analysis["exclude_dirs"])
        self.source, self.tests = (
            tuple(p.rstrip("/") + "/" for p in repo[k])
            for k in ("source_roots", "test_roots")
        )

    def role(self, path, original):
        if not path or not path.endswith(".py") or original == "excluded":
            return original
        if self.excluded.intersection(path.split("/")[:-1]):
            return "excluded"
        if path.startswith(self.source):
            return "source"
        if path.startswith(self.tests):
            return "support" if original == "support" else "test"
        return "other"

    def iter_changes(self, spec):
        from dataclasses import replace
        for change in self.miner.iter_changes(spec):
            yield replace(change, files=tuple(
                replace(f, old_role=self.role(f.old_path, f.old_role),
                        new_role=self.role(f.new_path, f.new_role)) for f in change.files))


def freeze_study(spec, preflights) -> dict:
    """Snapshot the expected common settings and each manifest/config pair."""
    from copy import deepcopy
    from .bundle import validate_bundle

    bundle = deepcopy({"spec": spec, "members": list(preflights)})
    errors = validate_bundle(bundle)
    if errors:
        raise ValueError("incomparable study: " + ", ".join(errors))
    return bundle
