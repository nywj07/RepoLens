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


def validate_intervals(intervals, chain, roots):
    """Inclusive sequence ranges, including the baseline at index zero."""
    if not isinstance(intervals, list) or not intervals:
        raise ValueError("root_intervals must be a nonempty list")
    cursor = 0
    for i, span in enumerate(intervals):
        if not isinstance(span, dict):
            raise ValueError(f"root_intervals[{i}] expected object")
        start, end = span["first"], span["last"]
        if (type(start) is not int or type(end) is not int or start != cursor
                or not start <= end < len(chain)):
            raise ValueError(f"root_intervals[{i}] expected first={cursor}, last<={len(chain)-1}")
        if span["root"] not in roots or span["test_root"] != "tests/":
            raise ValueError(f"root_intervals[{i}] unregistered root")
        if span["first_sha"] != chain[start] or span["last_sha"] != chain[end]:
            raise ValueError(f"root_intervals[{i}] endpoint SHA mismatch")
        cursor = end + 1
    if cursor != len(chain):
        raise ValueError(f"root_intervals missing sequence {cursor}")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def load_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_object)


def check_history(record, candidate, frozen):
    """Check normalized evidence, without fetching Git objects or inferring roots."""
    cfg = deepcopy(candidate["config"])
    repo, = cfg["repositories"]
    if not isinstance(record, dict):
        raise ValueError("expected record object")
    if record.get("id", repo["id"]) != repo["id"]:
        raise ValueError("repository id mismatch")
    if not isinstance(record["history"], list):
        raise ValueError("history must be a list")
    roots = record["source_roots"]
    if (not isinstance(roots, list) or not roots or len(set(roots)) != len(roots)
            or not set(roots).issubset(repo["source_roots"])):
        raise ValueError("source_roots")
    repo["source_roots"] = roots.copy()
    for key in ("ref", "test_roots"):
        if record[key] != repo[key]:
            raise ValueError(key)
    for key in ("start_utc", "end_utc"):
        if type(record[key]) is not int or record[key] != frozen[key]:
            raise ValueError(key)
    if record.get("candidate_digest", _digest(cfg)) != _digest(cfg):
        raise ValueError("candidate_digest")
    if record["status"] != "pass":
        raise ValueError("unresolved preflight")
    chain = []
    seen = set()
    previous = None
    clock = None
    boundary = None
    for i, row in enumerate(record["history"]):
        if not isinstance(row, dict):
            raise ValueError(f"history[{i}] expected object")
        if i == 0:
            parent = row["parent"]
            if parent is not None and not re.fullmatch("[a-f0-9]{40}", parent):
                raise ValueError("invalid initial parent")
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
            boundary = boundary or sha
    if record["history"] and record["history"][0]["parent"] in seen:
        raise ValueError("first-parent cycle")
    if previous != repo["ref"] or not boundary or len(chain) < 2:
        raise ValueError("insufficient window or reference coverage")
    if record["baseline_sha"] != chain[0] or record["tip"] != chain[-1]:
        raise ValueError("baseline or tip mismatch")
    if "root_intervals" in record:
        validate_intervals(record["root_intervals"], chain, roots)
    for key, expected in (("chain_digest", _digest(chain)), ("change_count", len(chain)-1)):
        if key in record and _digest(record[key]) != _digest(expected):
            raise ValueError(f"{key} expected {expected}")
    return dict(boundary=boundary, baseline_sha=chain[0], tip=chain[-1], chain_digest=_digest(chain),
                evidence_digest=_digest(record), root_intervals=deepcopy(record.get("root_intervals")),
                config_digest=_digest(cfg),
                change_count=len(chain)-1, config=deepcopy(cfg))


def compare_mapping(root, report):
    """Compare independent evidence against C's dated handoff, before persistence."""
    if "candidate_snapshot" not in report:
        return report
    evidence = load_json(root / "docs/checkpoints/A07-mapping-reference.json")
    snapshot = report["candidate_snapshot"]
    for repo in ("flask", "click"):
        expected = evidence["repositories"][repo]
        actual = snapshot[repo]
        registered, = actual["config"]["repositories"]
        for field in ("baseline_sha", "tip", "boundary", "change_count", "ref"):
            value = registered["ref"] if field == "ref" else actual[field]
            if value != expected[field]:
                report["issues"].append(
                    f"{repo}: {field} received {value}, C05.2 expected {expected[field]}")
        for span in actual["root_intervals"] or []:
            if span["root"] != expected["root"]:
                report["issues"].append(
                    f"{repo}: seq {span['first']}..{span['last']} root differs from C05.2")
    if report["issues"]:
        report["status"] = "retest"
        del report["candidate_snapshot"], report["snapshot_digest"]
        report["remaining"] = ["reconcile B06.3 and C05.2 before freezing"]
    else:
        snapshot["mapping_commit"] = evidence["commit"]
        report["snapshot_digest"] = _digest(snapshot)
        report["remaining"] = ["verify original B06.3 evidence and sign off A07.2"]
    return report


def reconcile(root, records):
    report = inspect_inputs(root)
    frozen = json.loads((root / "docs/checkpoints/requests-v2/freeze.json").read_bytes())
    issues, missing, checked = [], [], {}
    if not isinstance(records, dict):
        return dict(status="retest", issues=["expected repository object"])
    for extra in sorted(set(records) - set(report["candidates"])):
        issues.append(f"unexpected repository: {extra}")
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
        missing.extend(f"{repo}: missing root_intervals" for repo in checked
                       if checked[repo]["root_intervals"] is None)
        result.update(candidate_snapshot=snapshot, snapshot_digest=_digest(snapshot),
                      remaining=["verify provenance, root intervals and C05.2 evidence"])
    return result


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--snapshot", type=Path, help="create or recheck a candidate without overwriting")
    args = parser.parse_args(argv)
    if args.snapshot and not args.evidence:
        parser.error("--snapshot requires --evidence")
    try:
        report = (compare_mapping(Path("."), reconcile(Path("."), load_json(args.evidence)))
                  if args.evidence else inspect_inputs(Path(".")))
        if args.snapshot and "candidate_snapshot" in report and not report["missing"]:
            payload = {k: report[k] for k in ("candidate_snapshot", "snapshot_digest")}
            try:
                with args.snapshot.open("x", encoding="utf8") as out:
                    json.dump(payload, out, indent=2, sort_keys=True)
                report["snapshot_file"] = "created"
            except FileExistsError:
                if _digest(load_json(args.snapshot)) != _digest(payload):
                    raise ValueError("snapshot differs from evidence; original preserved")
                report["snapshot_file"] = "verified"
        elif args.snapshot and args.snapshot.exists():
            report["snapshot_file"] = "not verified"
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report = dict(status="retest", issues=[str(exc)])
    print(json.dumps(report, indent=2))
    return 1 if report["status"] == "retest" else 2


if __name__ == "__main__":
    raise SystemExit(main())
