"""Independent source-only metrics. Compare only after saving the labels."""
import ast
import csv
from hashlib import sha256
import io
import json
import tokenize

from .draw import FUNC, definitions, git
from .sample import HERE, requests_samples


def measure(text, node, method):
    lines = text.splitlines()
    args = node.args
    pos = args.posonlyargs + args.args
    if method and pos and pos[0].arg in ("self", "cls") and not any(
            ast.unparse(d).split(".")[-1] == "staticmethod" for d in node.decorator_list):
        pos = pos[1:]
    params = [x for x in (*pos, args.vararg, *args.kwonlyargs, args.kwarg) if x]
    annotated = sum(x.annotation is not None for x in params)
    depth = 0
    decisions = []
    ignored = set()
    doc = ast.get_docstring(node, clean=False)
    if doc is not None:
        ignored.update(range(node.body[0].lineno, node.body[0].end_lineno+1))

    def visit(x, level):
        nonlocal depth
        if isinstance(x, (*FUNC, ast.ClassDef)):
            start = min([x.lineno]+[d.lineno for d in x.decorator_list])
            ignored.update(range(start, x.end_lineno+1))
            return
        if isinstance(x, ast.Lambda):
            return
        if isinstance(x, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With,
                          ast.AsyncWith, ast.Match, ast.Try, ast.TryStar)):
            if not (isinstance(x, ast.If) and lines[x.lineno-1].lstrip().startswith("elif")):
                level += 1
            depth = max(depth, level)
        extra = int(isinstance(x, (ast.If, ast.IfExp, ast.For, ast.AsyncFor,
                                   ast.While, ast.ExceptHandler)))
        if isinstance(x, ast.BoolOp):
            extra = len(x.values)-1
        if isinstance(x, ast.comprehension):
            extra = 1+len(x.ifs)
        if isinstance(x, ast.match_case):
            catchall = isinstance(x.pattern, ast.MatchAs) and x.pattern.pattern is None
            extra = 2 if x.guard else int(not catchall)
        if extra:
            anchor = getattr(x, "target", getattr(x, "pattern", x))
            decisions.extend([anchor.lineno]*extra)
        for child in ast.iter_child_nodes(x):
            visit(child, level)

    for statement in node.body:
        visit(statement, 0)
    used = set()
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.ENDMARKER,
                          tokenize.INDENT, tokenize.DEDENT):
            continue
        used.update(range(token.start[0], token.end[0]+1))
    used = sorted(used.intersection(range(node.lineno, node.end_lineno+1))-ignored)
    cc = 1+len(decisions)
    rules = " ".join(f"S0{i}" for i, (value, limit) in
                     enumerate(zip((len(used), len(params), depth, cc), (50,5,4,10)), 1)
                     if value > limit)
    return dict(params=len(params), sloc=len(used), depth=depth, cc=cc,
                doc=int(bool((doc or "").strip())), annotated=annotated,
                returns=int(node.returns is not None),
                fully=int(annotated == len(params) and node.returns is not None),
                rules=rules, effective_lines=" ".join(map(str, used)),
                decision_lines=" ".join(map(str, decisions)))


def labels():
    prior = requests_samples()["functions"]
    for row in json.loads((HERE/"selection.json").read_bytes())["functions"]:
        repo, sha, path, line = row["id"].split(":")
        text = git(repo, "show", sha+":"+path).decode("utf-8-sig")
        matches = [(n,m) for q,n,m in definitions(text) if q == row["name"]]
        node, method = matches[row["occurrence"]-1]
        if (node.lineno, node.end_lineno) != (int(line), row["end"]):
            raise ValueError(row["id"])
        metrics = measure(text, node, method)
        if repo == "requests":
            original = prior[row["id"]]
            if any(metrics[k] != original[k] for k in metrics.keys() & original.keys()):
                raise ValueError(("prior mismatch", row["id"], metrics))
        yield dict(**row, **metrics)


if __name__ == "__main__":
    data = list(labels())
    target = HERE/"labels.csv"
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=data[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    payload = stream.getvalue().encode()
    if target.exists() and target.read_bytes().replace(b"\r\n", b"\n") != payload:
        raise ValueError("locked labels differ")
    if not target.exists():
        target.write_bytes(payload)
    print(len(data), sha256(payload).hexdigest())
