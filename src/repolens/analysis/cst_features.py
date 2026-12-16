"""LibCST enrichment of active production definitions at month end."""
from collections import Counter, defaultdict
from importlib.metadata import version

import libcst as cst
from libcst.metadata import MetadataWrapper, PositionProvider

from repolens.contracts import CstFeature

CST_KEY = f"libcst-{version('libcst')}:docs-types-v1"


def _params(node, method):
    p = node.params
    args = [*p.posonly_params, *p.params]
    decorators = set()
    for dec in node.decorators:
        value = dec.decorator
        if isinstance(value, cst.Attribute):
            value = value.attr
        if isinstance(value, cst.Name):
            decorators.add(value.value)
    if method and args and "staticmethod" not in decorators:
        receiver = "cls" if "classmethod" in decorators else "self"
        if args[0].name.value == receiver:
            args.pop(0)
    if isinstance(p.star_arg, cst.Param):
        args.append(p.star_arg)
    args.extend(p.kwonly_params)
    if p.star_kwarg:
        args.append(p.star_kwarg)
    return args


class _Index(cst.CSTVisitor):
    METADATA_DEPENDENCIES = (PositionProvider,)

    def __init__(self):
        self.stack = [("", False, Counter())]
        self.rows = defaultdict(list)

    def visit_ClassDef(self, node):
        self.stack.append((self.stack[-1][0] + node.name.value + ".", True, Counter()))

    def leave_ClassDef(self, node):
        self.stack.pop()

    def visit_FunctionDef(self, node):
        prefix, method, counts = self.stack[-1]
        name = prefix + node.name.value
        counts[name] += 1
        key = (name, counts[name], self.get_metadata(PositionProvider, node).start.line)
        args = _params(node, method)
        annotated = sum(arg.annotation is not None for arg in args)
        returns = node.returns is not None
        doc = bool((node.get_docstring(clean=False) or "").strip())
        self.rows[key].append((len(args), doc, annotated, returns, returns and annotated == len(args)))
        self.stack.append((name + ".<locals>.", False, Counter()))

    def leave_FunctionDef(self, node):
        self.stack.pop()


def _extract(blob, defs):
    index = _Index()
    try:
        MetadataWrapper(cst.parse_module(blob.raw)).visit(index)
    except (cst.ParserSyntaxError, UnicodeError, LookupError, ValueError, RecursionError):
        return "failed", tuple(CstFeature(d.local_key, False, None, None, None, None) for d in defs)
    keys = [(d.qualified_name, d.occurrence, d.start_line) for d in defs]
    counts = Counter(keys)
    features = []
    for d, key in zip(defs, keys):
        rows = index.rows[key]
        if counts[key] == len(rows) == 1 and rows[0][0] == d.params:
            features.append(CstFeature(d.local_key, True, *rows[0][1:]))
        else:
            features.append(CstFeature(d.local_key, False, None, None, None, None))
    status = "ok" if all(f.cst_aligned for f in features) else "partial"
    return status, tuple(features)


def extract_cst(blob, defs):
    return list(_extract(blob, tuple(defs))[1])


def month_features(active, read_blob, cache):
    """Yield per-path instances. Cache values contain atomic (status, features) pairs."""
    for path, role, parsed in active:
        if role != "source" or parsed.status != "ok":
            continue
        key = (parsed.blob_oid, parsed.parser_key, CST_KEY)
        if key not in cache:
            blob = read_blob(parsed.blob_oid)
            if blob.blob_oid != parsed.blob_oid:
                raise ValueError("wrong blob for snapshot")
            cache[key] = _extract(blob, parsed.definitions)
        for feature in cache[key][1]:
            yield path, feature
