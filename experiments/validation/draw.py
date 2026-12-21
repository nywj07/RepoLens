"""Select validation cases exclusively from Git source and the first-parent chain."""
import ast
from collections import Counter, defaultdict
from functools import lru_cache
import json
import subprocess

from .sample import BASE, HERE, key, requests_samples, sample_ids

SEED = 20261221
REPOS = ("requests", "flask", "click")
FUNC = (ast.FunctionDef, ast.AsyncFunctionDef)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(HERE.parents[1]/"repos"/repo), *args])


@lru_cache(maxsize=128)
def tree(repo, sha):
    entries = git(repo, "ls-tree", "-r", sha, "--", repo+"/", "src/"+repo+"/")
    return {path: meta.split()[2] for line in entries.decode().splitlines()
            for meta, path in [line.split("\t")] if path.endswith(".py")}


@lru_cache(maxsize=256)
def source(repo, oid):
    return git(repo, "cat-file", "blob", oid).decode("utf-8-sig")


def definitions(text):
    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            named = isinstance(child, (*FUNC, ast.ClassDef))
            q = prefix+child.name if named else prefix
            if isinstance(child, FUNC):
                yield q, child, isinstance(node, ast.ClassDef)
            yield from walk(child, q+"." if named else prefix)
    return walk(ast.parse(text), "")


@lru_cache(maxsize=512)
def parsed(repo, oid):
    output = {}
    counts = Counter()
    for name, node, method in definitions(source(repo, oid)):
        counts[name] += 1
        body = node.body
        if ast.get_docstring(node) is not None:
            body = body[1:]
        span = node.end_lineno-node.lineno+1
        kind = ("async" if isinstance(node, ast.AsyncFunctionDef) else
                "nested" if any(isinstance(x, FUNC) and x is not node for x in ast.walk(node)) else
                "decorated" if node.decorator_list else "long" if span > 50 else
                "simple" if span <= 8 else "medium")
        output[name, counts[name]] = dict(name=name, occurrence=counts[name], line=node.lineno,
            end=node.end_lineno, kind=kind, body=tuple(map(ast.dump, body)),
            signature=ast.dump(node.args), method=method)
    return output


def inventory(repo, sha):
    return {(path, *k): row for path, oid in tree(repo, sha).items()
            for k, row in parsed(repo, oid).items()}


def location(k, row):
    return dict(path=k[0], name=k[1], occurrence=k[2], line=row["line"], end=row["end"])


def functions(repo, sha):
    pool = []
    for k, r in inventory(repo, sha).items():
        pool.append(dict(id=key(repo, sha, k[0], r["line"]), stratum=r["kind"],
                         **location(k, r)))
    counts = Counter(r["stratum"] for r in pool)
    strata = [s for s in ("async", "nested", "decorated", "long", "simple", "medium") if counts[s]][:5]
    selected = sample_ids(pool, SEED, dict.fromkeys(strata, 1))
    return [r for r in pool if r["id"] in selected], counts


def contexts(repo, chain, used):
    pool = []
    old = inventory(repo, chain[0])
    for parent, sha in zip(chain, chain[1:]):
        new = inventory(repo, sha)
        if "requests:"+sha not in used:
            by_body = defaultdict(list)
            for k in new.keys()-old.keys():
                by_body[new[k]["body"]].append(k)
            for k, row in old.items():
                copies = by_body[row["body"]]
                if k in new:
                    if copies and row["body"] and new[k]["body"] == row["body"]:
                        label = "copy"
                    elif (row["body"], row["signature"]) != (new[k]["body"], new[k]["signature"]):
                        label = "edit"
                    else:
                        continue
                elif len(copies) > 1 or any(x[1] == k[1] for x in new.keys()-old.keys()) and not copies:
                    label = "ambiguous"
                elif copies:
                    label = "rename" if copies[0][0] == k[0] else "move"
                else:
                    label = "unmatched"
                pool.append(dict(id=key(repo, sha, k[0], row["line"]), parent=parent,
                                 sha=sha, repo=repo, stratum=label, old=[location(k, row)]))
        old = new
    # Select rare strata first, never reuse a child revision.
    selected = []
    for label, limit in [("ambiguous", 1), ("move", 1), ("rename", 1), ("copy", 1),
                         ("unmatched", 2), ("edit", 10)]:
        candidates = [r for r in pool if r["stratum"] == label]
        lookup = {r["id"]: r for r in candidates}
        taken = 0
        for uid in sample_ids(candidates, SEED, {label:len(candidates)}):
            row = lookup[uid]
            if len(selected) == 10-len(used) or taken == limit:
                break
            if row["sha"] not in {s["sha"] for s in selected}:
                selected.append(row)
                taken += 1
    return selected, Counter(r["stratum"] for r in pool)


def draw():
    prior = requests_samples()
    funcs, groups, pools = [], [], {}
    for uid, row in prior["functions"].items():
        repo, sha, path, line = uid.split(":")
        funcs.append(dict(id=uid, path=path, line=int(line), name=row["name"], end=row["end"],
                          stratum="M2", occurrence=1))
    for uid, item in prior["groups"].items():
        repo, sha = uid.split(":")
        old = inventory(repo, item["parent"])
        anchors = [location(k, r) for k, r in old.items()
                   if any((k[0],r["line"]) == tuple(e[:2]) for e in item["edges"])]
        groups.append(dict(id=uid, parent=item["parent"], sha=sha, repo=repo, old=anchors,
                           stratum="move" if len(anchors)>1 else "edit"))
    for name in REPOS:
        base = BASE/"requests-v2" if name=="requests" else BASE/"A07"/name
        chain = (base/"first-parent.txt").read_text().splitlines()
        if name != "requests":
            chosen, counts = functions(name, chain[-1])
            funcs.extend(chosen)
            pools[name+"_functions"] = counts
        chosen, counts = contexts(name, chain, prior["groups"] if name=="requests" else {})
        groups.extend(chosen)
        pools[name+"_contexts"] = counts
    for rows, count in ((funcs,15),(groups,30)):
        if len(rows) != count or len({r["id"] for r in rows}) != count:
            raise ValueError(f"sample gap or duplicate: {len(rows)}/{count}")
    return dict(seed=SEED, candidates=pools, functions=funcs, groups=groups)


if __name__ == "__main__":
    print(json.dumps(draw(), indent=2, sort_keys=True))
