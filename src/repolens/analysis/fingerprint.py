"""Versioned AST fingerprints for one function, independent of location."""

import ast
from copy import deepcopy
from hashlib import sha256

type Function = ast.FunctionDef | ast.AsyncFunctionDef
VERSION = "fp-v1"


class _Shell(ast.NodeTransformer):
    """Retain nested names, signatures and decorators, but not implementations."""

    def visit_FunctionDef(self, node: Function) -> Function:
        node.body = [ast.Pass()]
        return node

    visit_AsyncFunctionDef = visit_FunctionDef


def _normalize(fn: Function) -> Function:
    root = deepcopy(fn)
    if ast.get_docstring(root, clean=False) is not None:
        root.body = root.body[1:]
    shell = _Shell()
    root.body = [shell.visit(stmt) for stmt in root.body]
    return root


def _digest(root: Function) -> str:
    data = ast.dump(root, annotate_fields=True, include_attributes=False, indent=None)
    return sha256((VERSION + "\0" + data).encode("utf-8")).hexdigest()


def fingerprint(fn: Function, structural: bool = False) -> str:
    """Ignore only the root definition name when structural is true."""
    root = _normalize(fn)
    if structural:
        root.name = "__SELF__"
    return _digest(root)


def fingerprints(fn: Function) -> tuple[str, str, str | None]:
    """Produce content, structure and doc hashes with one private copy."""
    doc = ast.get_docstring(fn, clean=False)
    # Escaped lone surrogates are valid inside Python string constants.
    doc_hash = None if doc is None else sha256(doc.encode("utf-8", "surrogatepass")).hexdigest()
    root = _normalize(fn)
    content = _digest(root)
    root.name = "__SELF__"
    return content, _digest(root), doc_hash
