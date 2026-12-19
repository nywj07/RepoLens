"""Local registration and immutable first-parent preflight, without a checkout."""
from bisect import bisect_left
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from repolens.analysis.cst_features import CST_KEY
from repolens.analysis.parser import ParserRules


def _git(path, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(path), *args],
        stderr=subprocess.PIPE, encoding="utf-8", timeout=120).strip()


def _persist(path, text):
    if path.exists():
        if path.read_text(encoding="utf-8") != text:
            raise ValueError(f"conflicting local registration or freeze: {path.name}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(text)


def register(repo_id, path):
    root = Path(_git(path, "rev-parse", "--show-toplevel")).resolve()
    if root != path or Path.cwd().resolve().is_relative_to(root):
        raise ValueError("expected an independent repository root")
    _persist(Path(".repolens/registry") / (repo_id + ".txt"), str(root))
    return repo_id


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def preflight(spec, *, experiment_id=None):
    cfg, repo, paths, limit = spec
    analysis, cochange = cfg["analysis"], cfg["cochange"]
    if (analysis["metric_version"] != "cc-v1" or analysis["matching"] != "exact"
            or analysis["max_blob_bytes"] != ParserRules().max_blob_bytes
            or not 0 <= analysis["min_parse_ratio"] <= 1
            or cochange["lag_k"] != 3 or cochange["window_policy"] != "complete_only"
            or not analysis["libcst"]["enabled"]
            or analysis["libcst"]["scope"] != "month_end_source"
            or analysis["libcst"]["feature_version"] != "docs-types-v1"):
        raise ValueError("unsupported frozen analysis settings")
    repo_id = repo["id"]
    root = Path((Path(".repolens/registry") / (repo_id + ".txt")).read_text(encoding="utf-8"))
    if _git(root, "rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("shallow history")
    tip = _git(root, "rev-parse", "--verify", "--end-of-options", repo["ref"] + "^{commit}")
    fmt = _git(root, "rev-parse", "--show-object-format")
    history = _git(root, "log", "--first-parent", "--reverse", "--format=%H %ct", tip)
    times, commits = [], []
    adjusted = 0
    for row in history.splitlines():
        oid, stamp = row.split()
        stamp = int(stamp)
        if times and stamp < times[-1]:
            adjusted += 1
            stamp = times[-1]
        times.append(stamp)
        commits.append(oid)
    study = cfg["study"]
    start, end = [int(datetime.fromisoformat(study[k]).timestamp()) for k in ("start_utc","end_utc")]
    lo, hi = bisect_left(times, start), bisect_left(times, end)
    if not lo or lo == hi or hi == len(times):
        raise ValueError("missing baseline, study changes or end coverage")
    original_lo = lo
    if limit:
        lo = max(lo, hi-limit)
    chain = commits[lo-1:hi]
    samples = {}
    for sha in (chain[0], chain[len(chain)//2], chain[-1]):
        names = _git(root, "ls-tree", "-r", "--name-only", sha).splitlines()
        samples[sha] = {}
        for kind in ("source_roots", "test_roots"):
            matched = [r for r in repo[kind] if any(
                p.startswith(r.rstrip("/") + "/") and p.endswith(".py") for p in names)]
            if not matched:
                raise ValueError(f"{kind} missing at {sha}")
            samples[sha][kind] = matched
    frozen = dict(study_id=study["id"], repo_id=repo_id, object_format=fmt,
                  ref_sha=tip, baseline_sha=chain[0], tip=chain[-1], limit=limit,
                  start_utc=start, end_utc=end, chain_digest=_digest(chain),
                  change_count=len(chain)-1, adjusted=adjusted, samples=samples,
                  config_digest=_digest(cfg), cst_key=CST_KEY, parser_key=ParserRules().parser_key)
    if limit:
        frozen["slice_start_utc"] = times[lo] if lo > original_lo else start
        frozen["partial_history"] = lo > original_lo
    if experiment_id is not None:
        if not 1 <= len(experiment_id) <= 64 or not all(
                c.isascii() and (c.isalnum() or c in "-_.") for c in experiment_id):
            raise ValueError("invalid experiment id")
        frozen["experiment_id"] = experiment_id
    frozen["run_id"] = _digest(frozen)
    _persist(paths.directory / "freeze.json", json.dumps(frozen, indent=2, sort_keys=True))
    _persist(paths.directory / "effective.json", json.dumps(cfg, indent=2, sort_keys=True))
    _persist(paths.directory / "first-parent.txt", "\n".join(chain))
    return frozen
