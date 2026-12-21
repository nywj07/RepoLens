"""Derive automatic reference edges from Git without loading the predictor."""
import ast
from collections import defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path

from .draw import HERE, git, inventory, tree, source, location


def calls(repo, sha):
    index = defaultdict(list)
    for path, oid in tree(repo, sha).items():
        for node in ast.walk(ast.parse(source(repo, oid))):
            if isinstance(node, ast.Call):
                key = getattr(node.func, "attr", getattr(node.func, "id", None))
                if key:
                    index[key].append(f"{path}:{node.lineno}")
    return index


def sites(index, name):
    return sorted(index[name.split(".")[-1]])


def label(group, raw):
    repo, parent, sha = group["repo"], group["parent"], group["sha"]
    if git(repo, "rev-parse", sha+"^1").decode().strip() != parent:
        raise ValueError("parent")
    before, after = (inventory(repo, x) for x in (parent, sha))
    old_calls, new_calls = (calls(repo, x) for x in (parent, sha))
    changed = git(repo, "diff", "-M50%", "--name-status", parent, sha).decode().splitlines()
    raw.mkdir(parents=True, exist_ok=True)
    (raw/"diff.txt").write_text("\n".join(changed), encoding="utf8")
    decisions, edges = [], []
    unknown = False
    for anchor in group["old"]:
        k = anchor["path"], anchor["name"], anchor["occurrence"]
        old = before[k]
        if old["line"] != anchor["line"]:
            raise ValueError("anchor")
        candidates = []
        old_sites = sites(old_calls, k[1])
        for dest, new in sorted(after.items()):
            same = k[1:] == dest[1:]
            body = old["body"] == new["body"] and bool(old["body"])
            signature = old["signature"] == new["signature"]
            if not (same or body or (signature and dest not in before and
                    (k[0] == dest[0] or k[1].split(".")[-1] == dest[1].split(".")[-1]))):
                continue
            similarity = SequenceMatcher(None, old["body"], new["body"]).ratio()
            new_sites = sites(new_calls, dest[1])
            candidates.append(dict(**location(dest, new), same_slot=k == dest,
                new_slot=dest not in before, same_name=same, same_body=body,
                same_signature=signature, statement_similarity=round(similarity, 3),
                calls=new_sites))
            for version, path in ((parent, k[0]), (sha, dest[0])):
                file = raw/version/path
                if not file.exists():
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_bytes(git(repo, "show", version+":"+path))
        oldfile = raw/parent/k[0]
        if not oldfile.exists():
            oldfile.parent.mkdir(parents=True, exist_ok=True)
            oldfile.write_bytes(git(repo, "show", parent+":"+k[0]))
        stable = [c for c in candidates if c["same_slot"]]
        exact = [c for c in candidates if c["new_slot"] and c["same_body"] and c["same_signature"]]
        moved = [c for c in candidates if c["new_slot"] and c["same_name"]
                 and (c["same_signature"] or c["statement_similarity"] >= .5)
                 and (c["calls"] or old_sites)]
        possible = [c for c in candidates if c["new_slot"] and
                    (c["same_name"] or c["same_body"] or c["statement_similarity"] >= .5)]
        options = stable or exact or moved
        winner = options[0] if len(options) == 1 else None
        if winner:
            reason = "same slot" if stable else "unique body and signature" if exact else "name and context"
            edges.append([k[0], old["line"], winner["path"], winner["line"]])
        elif possible:
            unknown = True
            reason = "inconclusive"
        else:
            reason = "no compatible replacement"
        decisions.append(dict(anchor=anchor, calls=old_sites, candidates=candidates,
                              reason=reason, selected=winner))
    return dict(id=group["id"], parent=parent, sha=sha, repo=repo,
                decisions=decisions, edges=None if unknown else edges)


if __name__ == "__main__":
    groups = json.loads((HERE/"selection.json").read_bytes())["groups"]
    labels = []
    for group in groups:
        item = label(group, Path("worklog/A/evidence/A08.4")/group["sha"])
        labels.append(item)
        for d in item["decisions"]:
            print(group["sha"][:7], d["anchor"]["name"], d["reason"],
                  d["selected"]["name"] if d["selected"] else "-", len(d["candidates"]), flush=True)
    text = json.dumps(labels, indent=2, sort_keys=True)+"\n"
    path = HERE/"reference-links.json"
    if path.exists() and path.read_text(encoding="utf8") != text:
        raise ValueError("label drift")
    if not path.exists():
        path.write_bytes(text.encode())
    print(sha256(text.encode()).hexdigest())
