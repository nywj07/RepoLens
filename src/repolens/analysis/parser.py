"""Index Python definitions from historical bytes without importing target code."""

import ast
from collections import Counter
from collections.abc import MutableMapping
from dataclasses import dataclass
from io import BytesIO
import sys
import tokenize

from repolens.contracts import BlobInput, Diagnostic, FunctionDef, ParsedBlob

from .fingerprint import VERSION as FINGERPRINT_VERSION, fingerprints

from .metrics import SourceLines, parameters


@dataclass(frozen=True)
class ParserRules:
    max_blob_bytes: int = 2_097_152

    def __post_init__(self):
        if type(self.max_blob_bytes) is not int or self.max_blob_bytes < 0:
            raise ValueError("max_blob_bytes must be a nonnegative integer")

    @property
    def parser_key(self) -> str:
        major, minor = sys.version_info[:2]
        return (f"py{major}.{minor}:ast-index-v2:exec:type_comments=0:cc-micro-v1:{FINGERPRINT_VERSION}:"
                f"max={self.max_blob_bytes}")


@dataclass(frozen=True, kw_only=True)
class IndexedFunction(FunctionDef):
    """Additional lexical context for analysis, outside the shared storage contract."""

    class_name: str | None
    is_async: bool
    rename_eligible: bool


def _rename_eligible(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """Exclude stubs and simple constant returns from cross-name matching."""
    body = node.body[1:] if ast.get_docstring(node, clean=False) is not None else node.body
    if not body:
        return False
    if len(body) > 1:
        return True
    stmt = body[0]
    if isinstance(stmt, ast.Pass):
        return False
    if isinstance(stmt, (ast.Expr, ast.Return)):
        return stmt.value is not None and not isinstance(stmt.value, ast.Constant)
    if isinstance(stmt, ast.Raise):
        exc = stmt.exc.func if isinstance(stmt.exc, ast.Call) else stmt.exc
        if isinstance(exc, ast.Name) and exc.id == "NotImplementedError":
            return False
    return True


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    params = ", ".join(ast.unparse(p) for p in node.type_params)
    generics = f"[{params}]" if params else ""
    returns = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"{generics}({ast.unparse(node.args)}){returns}"


class _Indexer(ast.NodeVisitor):
    def __init__(self, lines: SourceLines):
        self.lines = lines
        self.definitions: list[IndexedFunction] = []
        self._prefix = ""
        self._key = ""
        self._class = None
        self._counts = Counter()

    def _visit_scope(self, node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
        is_class = isinstance(node, ast.ClassDef)
        kind = "class" if is_class else "def"
        self._counts[kind, node.name] += 1
        occurrence = self._counts[kind, node.name]
        name = self._prefix + node.name
        key = f"{self._key}{kind}:{node.name}#{occurrence}"
        if not is_class:
            cc, depth, sloc = self.lines.measure(node)
            content, structure, doc = fingerprints(node)
            self.definitions.append(IndexedFunction(
                rename_eligible=_rename_eligible(node),
                content_hash=content, struct_hash=structure, doc_hash=doc,
                cc=cc, depth=depth, sloc=sloc,
                params=len(parameters(node, method=self._class is not None)),
                local_key=key, qualified_name=name, occurrence=occurrence,
                start_line=node.lineno, end_line=node.end_lineno,
                signature=_signature(node),
                decorators=tuple(ast.unparse(d) for d in node.decorator_list),
                class_name=self._class, is_async=isinstance(node, ast.AsyncFunctionDef),
                test_candidate=node.name.startswith("test_"),
            ))

        parent = self._prefix, self._key, self._class, self._counts
        self._prefix = name + ("." if is_class else ".<locals>.")
        self._key = key + "/"
        self._class = name if is_class else None
        self._counts = Counter()
        for statement in node.body:
            self.visit(statement)
        self._prefix, self._key, self._class, self._counts = parent

    visit_ClassDef = _visit_scope
    visit_FunctionDef = _visit_scope
    visit_AsyncFunctionDef = _visit_scope


def _index_bytes(raw: bytes, limit: int) -> tuple[tuple[IndexedFunction, ...], int | None, Diagnostic | None]:
    if len(raw) > limit:
        return (), None, Diagnostic("ast", "too_large", f"{len(raw)} bytes exceeds {limit}", True)
    try:
        encoding, _ = tokenize.detect_encoding(BytesIO(raw).readline)
        text = raw.decode(encoding, errors="strict")
    except (SyntaxError, UnicodeError, LookupError, ValueError) as exc:
        return (), None, Diagnostic("ast", "decode_error", str(exc), True)

    try:
        tree = ast.parse(text)
        lines = SourceLines(tree, text.replace('\r\n', '\n').replace('\r', '\n'))
        indexer = _Indexer(lines)
        indexer.visit(tree)
        return tuple(sorted(indexer.definitions, key=lambda d: d.start_line)), len(lines.code), None
    except SyntaxError as exc:
        return (), None, Diagnostic("ast", "syntax_error", f"line {exc.lineno}: {exc.msg}", True)
    except (RecursionError, ValueError, OverflowError, tokenize.TokenError) as exc:
        return (), None, Diagnostic("ast", "parse_error", str(exc), True)


def parse_blob(
    blob: BlobInput,
    rules: ParserRules = ParserRules(),
    *,
    cache: MutableMapping[tuple[str, str, str], ParsedBlob] | None = None,
) -> ParsedBlob:
    """Read an optional caller-owned cache keyed by Git identity and parser version."""
    key = (blob.object_format, blob.blob_oid, rules.parser_key)
    if cache is not None and key in cache:
        return cache[key]

    definitions, file_sloc, error = _index_bytes(blob.raw, rules.max_blob_bytes)
    result = ParsedBlob(blob.blob_oid, rules.parser_key, "error" if error else "ok",
                        file_sloc, definitions, (error,) if error else ())
    if cache is not None:
        cache[key] = result
    return result
