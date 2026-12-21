"""Stable sample keys and seeded, prediction-free sampling."""
import json
from pathlib import Path
from random import Random
import re

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]/"docs/checkpoints"


def key(repo, sha, path, line):
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("full SHA required")
    return f"{repo}:{sha}:{path}:{line}"


def sample_ids(pool, seed, strata):
    unique = {}
    for row in pool:
        uid = row["id"]
        if unique.setdefault(uid, row) != row:
            raise ValueError(f"conflicting sample {uid}")
    rng = Random(seed)
    result = []
    for label, n in sorted(strata.items()):
        ids = sorted(k for k, r in unique.items() if r["stratum"] == label)
        result.extend(rng.sample(ids, min(n, len(ids))))
    return result


def requests_samples():
    folder = BASE/"requests-audit"
    sample = json.loads((folder/"sample.json").read_bytes())
    source = (folder/"independent.md").read_text(encoding="utf8")
    labels = [r.split("|") for r in source.splitlines() if r.startswith("|")][2:]
    functions = {}
    pairs = []
    for (path, name, line, end), label in zip(sample["sample"], labels, strict=True):
        uid = key("requests", sample["sha"], path, line)
        if uid in functions or label[1] != name:
            raise ValueError(uid)
        functions[uid] = dict(name=name, end=end, params=int(label[2]), sloc=int(label[3]),
                              depth=int(label[4]), cc=int(label[5]), doc=int(label[6]),
                              rules=label[7], annotated=0, returns=0, fully=0)
        pairs.append([path.removeprefix("src/"), line, path, line])
    arrows = re.findall(r"([0-9a-f]{40}) → ([0-9a-f]{40})", source)
    if arrows[0] != (sample["parent"], sample["move"]) or len(arrows) != 2:
        raise ValueError("unexpected prior labels")
    path = "src/requests/sessions.py"
    groups = {}
    for (parent, child), edges in zip(arrows, (pairs, [[path, 500, path, 500]]), strict=True):
        groups["requests:"+child] = dict(parent=parent, edges=edges)
    return dict(functions=functions, groups=groups)


if __name__ == "__main__":
    print(json.dumps(requests_samples(), indent=2, sort_keys=True))
