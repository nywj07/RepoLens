"""Instrument a single CLI process. Only immutable parser results cross runs."""
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
import json
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

from repolens.analysis import cst_features, parser
from repolens.app import bundle, pipeline, publication
from repolens.cli import main
from repolens.contracts import ParsedBlob, Diagnostic, CstFeature
from repolens.mining import history
from repolens.storage import writer


def restore(raw):
    defs = tuple(parser.IndexedFunction(**dict(d, decorators=tuple(d["decorators"])))
                 for d in raw["definitions"])
    return ParsedBlob(**dict(raw, definitions=defs,
                             diagnostics=tuple(Diagnostic(**d) for d in raw["diagnostics"])))


def run(args, seed):
    stats, times = Counter(), Counter()
    ast, cst = {}, {}
    cold = seed == "-"
    if not cold:
        data = json.loads(Path(seed).read_bytes())
        ast = {tuple(k): restore(v) for k, v in data["ast"]}
        cst = {tuple(k): (status, tuple(CstFeature(**d) for d in defs))
               for k, status, defs in data["cst"]}
    primed = set(ast)
    seen = set()
    original = pipeline.parse_blob
    extract = cst_features._extract

    def parse(blob, rules=parser.ParserRules(), *, cache):
        key = (blob.object_format, blob.blob_oid, rules.parser_key)
        stats["ast_lookups"] += 1
        if key in ast:
            stats["ast_hits"] += 1
            if key in primed and key not in seen:
                stats["ast_preheated"] += 1
        else:
            stats["ast_parses"] += 1
        seen.add(key)
        result = original(blob, rules, cache=ast)
        stats["ast_failures"] += result.status != "ok"
        return result

    def features(blob, defs):
        key = (blob.object_format, blob.blob_oid, parser.ParserRules().parser_key,
               cst_features.CST_KEY)
        stats["cst_lookups"] += 1
        if key in cst:
            stats["cst_hits"] += 1
            stats["cst_preheated"] += 1
        else:
            stats["cst_parses"] += 1
            cst[key] = extract(blob, defs)
        stats["cst_failures"] += cst[key][0] != "ok"
        return cst[key]

    class MonthCache(dict):
        def __contains__(self, key):
            hit = super().__contains__(key)
            if hit:
                stats["cst_lookups"] += 1
                stats["cst_hits"] += 1
            return hit

    init = bundle.StudyRun.__init__

    def instrument(self, *values, **kwargs):
        init(self, *values, **kwargs)
        self.cache = MonthCache()

    def timer(fn, label):
        def timed(*a, **kw):
            start = perf_counter()
            try:
                return fn(*a, **kw)
            finally:
                times[label] += perf_counter() - start
        return timed

    with ExitStack() as stack:
        def bind(obj, name, fn):
            stack.enter_context(patch.object(obj, name, fn))
        bind(bundle.StudyRun, "__init__", instrument)
        bind(pipeline, "parse_blob", timer(parse, "ast"))
        bind(cst_features, "_extract", timer(features, "cst"))
        for obj, label, names in (
            (history, "git", ["_git"]),
            (history.MinerImpl, "git", ["read_blob"]),
            (pipeline, "tracking", ["track"]),
            (writer, "storage", ["apply_revision", "save_cst", "save_month", "save_lag"]),
            (bundle, "summary", ["monthly"]),
            (bundle.StudyRun, "summary", ["quarterly"]),
            (publication, "summary", ["collect"]),
            (publication, "figures", ["render_figures"]),
            (publication, "tables", ["export_tables"]),
        ):
            for name in names:
                bind(obj, name, timer(getattr(obj, name), label))
        code = main(args)
    if code:
        return code
    if args[0] == "run":
        stats["unique_blobs"] = len(seen)
        if cold:
            payload = dict(ast=[[k, asdict(v)] for k, v in ast.items()],
                           cst=[[k, status, [asdict(d) for d in defs]]
                                for k, (status, defs) in cst.items()])
            Path("cache.json").write_text(json.dumps(payload), encoding="utf8")
    Path(args[0]+".json").write_text(json.dumps(dict(stats=stats, seconds=times)))
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[2:], sys.argv[1]))
