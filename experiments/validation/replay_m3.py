"""A07.2: replay the pinned B06.3 handoff against local Git objects."""
from pathlib import Path
import json
import subprocess

from experiments.validation.m3_inputs import inspect_inputs, reconcile, compare_mapping
from experiments.validation.m2 import evaluate
from repolens.app.preflight import _digest
from repolens.app.study import load_config

B = "17cb463c80179f8d3d76701f695a059c9409519f"


def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args],
                                   encoding="utf8").strip()


def require(condition, field):
    if not condition:
        raise ValueError(field)


def replay(root, name, report, config, window):
    path = root / "repos" / name
    repo, = config["repositories"]
    ref = repo["ref"]
    require(git(path, "rev-parse", "--is-shallow-repository") == "false", "shallow")
    raw = git(path, "log", "--first-parent", "--reverse", "--format=%H %ct %P", ref)
    history = []
    clock = adjusted = 0
    for line in raw.splitlines():
        sha, stamp, *parents = line.split()
        history.append(dict(sha=sha, parent=parents[0] if parents else None, time=int(stamp)))
        adjusted += int(stamp) < clock
        clock = max(clock, int(stamp))
    require(f"| {name} | `{ref}` | sha1 | 否 | {len(history)} |" in report, name+" ref")
    rows = [r.split("|") for r in report.replace("`", "").replace(" ", "").splitlines()
            if r.startswith("|"+name+"|") and len(r.split("|")) == 8]
    (_, _, baseline, count, tip, boundary, fixes, _), = rows
    require(int(fixes) == adjusted, name+" clock")
    active = f"src/{name}/"
    require(f"生效源码根为 `{active}`" in report, name+" roots")
    for line in report.splitlines():
        if not line.startswith("| "+name.title()+" |"):
            continue
        _, _, label, old, src, tests, total, _ = [x.strip() for x in line.split("|")]
        sha = label.split()[1]
        files = [p for p in git(path, "ls-tree", "-r", "--name-only", sha).splitlines()
                 if p.endswith(".py")]
        counts = [sum(p.startswith(prefix) for p in files)
                  for prefix in (name+"/", active, "tests/", "")]
        require(counts == list(map(int, (old, src, tests, total))), label)
    return dict(repo, history=history, baseline_sha=baseline, tip=tip, boundary=boundary,
                change_count=int(count), status="pass", adjusted=adjusted,
                root_intervals=[dict(first=0, last=int(count), first_sha=baseline,
                                     last_sha=tip, root=active, test_root="tests/")],
                start_utc=window["start_utc"], end_utc=window["end_utc"])


def main():
    root = Path(".")
    require(evaluate(root)["status"] == "pass", "M2")
    report = git(root, "show", B+":docs/checkpoints/B06.3-preflight.md")
    window = json.loads(Path("docs/checkpoints/requests-v2/freeze.json").read_bytes())
    records = {}
    for name, item in inspect_inputs(root)["candidates"].items():
        config = load_config(Path(f"configs/study-{name}.toml"))
        require(_digest(config) == item["candidate_digest"], name+" config")
        records[name] = replay(root, name, report, config, window)
    result = compare_mapping(root, reconcile(root, records))
    require(not result["missing"] and not result["issues"], str(result.get("issues")))
    snapshot = result["candidate_snapshot"]
    for name, record in records.items():
        require(record["boundary"] == snapshot[name]["boundary"], name+" boundary")
    payload = dict(preflight_commit=B, snapshot=snapshot, digest=_digest(snapshot))
    path = Path("docs/checkpoints/A07-freeze.json")
    if path.exists():
        require(json.loads(path.read_bytes()) == payload, "existing freeze differs")
    else:
        with path.open("x", encoding="utf8") as out:
            json.dump(payload, out, indent=2, sort_keys=True)
            out.write("\n")
    print("verified", payload["digest"])


if __name__ == "__main__":
    main()
