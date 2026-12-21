"""A07.2 local preparation only. No Git collection or study registration."""
import json
from copy import deepcopy
from pathlib import Path
import re
import tomllib

from repolens.analysis.cst_features import CST_KEY
from repolens.analysis.parser import ParserRules
from repolens.app.preflight import _digest
from repolens.app.study import load_config


def prepare(spec, mapping, refs, frozen):
    common = {k: v for k, v in spec.items() if k not in ("repositories", "effective_map")}
    if (_digest(common) != refs["common_digest"] or spec["study"]["id"] != refs["study_id"]
            or refs["study_id"] != frozen["study_id"] or _digest(spec) != frozen["config_digest"]):
        raise ValueError("Requests configuration or common policy changed")
    if frozen["parser_key"] != ParserRules().parser_key or frozen["cst_key"] != CST_KEY:
        raise ValueError("parser version changed")
    candidates = {}
    for repo in ("flask", "click"):
        ref = refs["refs"][repo]
        if not re.fullmatch("[0-9a-f]{40}", ref):
            raise ValueError(f"{repo}: full reference required")
        if mapping.get(repo) != {"source": {}, "test": {}}:
            raise ValueError(f"{repo}: expected reviewed empty C05.2 overrides")
        cfg = deepcopy(common)
        cfg["repositories"] = [dict(id=repo, ref=ref, source_roots=[repo+"/", "src/"+repo+"/"],
                                    test_roots=["tests/"])]
        cfg["effective_map"] = {repo: deepcopy(mapping[repo])}
        candidates[repo] = dict(config=cfg, candidate_digest=_digest(cfg))
    return candidates


def inspect_inputs(root):
    base = root / "docs/checkpoints"
    frozen = json.loads((base / "requests-v2/freeze.json").read_bytes())
    refs = json.loads((base / "M3-refs.json").read_bytes())
    spec = load_config(root / "configs/study.toml")
    mapping = tomllib.loads((root / "configs/module_map.toml").read_text(encoding="utf8"))
    candidates = prepare(spec, mapping, refs, frozen)
    return dict(status="pending", common_digest=refs["common_digest"], candidates=candidates,
                remaining=["B06.3 independent history, baseline, tip and root verification",
                           "C05.2 reconcile mapping evidence with verified roots"])


def check_history(record, candidate, frozen):
    """Check normalized evidence, without fetching Git objects or inferring roots."""
    cfg = deepcopy(candidate["config"])
    repo, = cfg["repositories"]
    roots = record["source_roots"]
    if (not isinstance(roots, list) or not roots or len(set(roots)) != len(roots)
            or not set(roots).issubset(repo["source_roots"])):
        raise ValueError("source_roots")
    repo["source_roots"] = roots.copy()
    for key in ("ref", "test_roots"):
        if record[key] != repo[key]:
            raise ValueError(key)
    for key in ("start_utc", "end_utc"):
        if record[key] != frozen[key]:
            raise ValueError(key)
    if record.get("candidate_digest", _digest(cfg)) != _digest(cfg):
        raise ValueError("candidate_digest")
    if record["status"] != "pass":
        raise ValueError("unresolved preflight")
    chain = []
    seen = set()
    previous = None
    clock = None
    boundary = False
    for row in record["history"]:
        sha, timestamp = row["sha"], row["time"]
        if type(timestamp) is not int or not re.fullmatch("[a-f0-9]{40}", sha) or sha in seen:
            raise ValueError("invalid or repeated revision")
        if previous is not None and row["parent"] != previous:
            raise ValueError("first-parent gap")
        previous = sha
        seen.add(sha)
        clock = timestamp if clock is None else max(clock, timestamp)
        if clock < frozen["start_utc"]:
            chain = [sha]
        elif clock < frozen["end_utc"]:
            if not chain:
                raise ValueError("missing baseline")
            chain.append(sha)
        else:
            boundary = True
    if previous != repo["ref"] or not boundary or len(chain) < 2:
        raise ValueError("insufficient window or reference coverage")
    if record["baseline_sha"] != chain[0] or record["tip"] != chain[-1]:
        raise ValueError("baseline or tip mismatch")
    return dict(baseline_sha=chain[0], tip=chain[-1], chain_digest=_digest(chain),
                change_count=len(chain)-1, config=deepcopy(cfg))


def reconcile(root, records):
    report = inspect_inputs(root)
    frozen = json.loads((root / "docs/checkpoints/requests-v2/freeze.json").read_bytes())
    issues, missing, checked = [], [], {}
    if not isinstance(records, dict):
        return dict(status="retest", issues=["expected repository object"])
    for repo, candidate in report["candidates"].items():
        try:
            checked[repo] = check_history(records[repo], candidate, frozen)
        except KeyError as exc:
            missing.append(f"{repo}: missing {exc}")
        except (TypeError, ValueError) as exc:
            issues.append(f"{repo}: {exc}")
    result = dict(status="retest" if issues else "pending", issues=issues, missing=missing)
    if not issues and not missing:
        requests = root / "docs/checkpoints/requests-v2/effective.json"
        config = json.loads(requests.read_bytes())
        if _digest(config) != frozen["config_digest"]:
            raise ValueError("Requests effective configuration changed")
        snapshot = dict(requests=dict(config=config, **frozen), **checked)
        result.update(candidate_snapshot=snapshot, snapshot_digest=_digest(snapshot),
                      remaining=["verify provenance, root intervals and C05.2 evidence"])
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    try:
        report = (reconcile(Path("."), json.loads(args.evidence.read_bytes()))
                  if args.evidence else inspect_inputs(Path(".")))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report = dict(status="retest", issues=[str(exc)])
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report["status"] == "retest" else 2)
