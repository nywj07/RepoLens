"""Physical lines, effective parameters and cc-v1 structural metrics."""

import ast
from bisect import bisect_right
from io import StringIO
import tokenize

type Function = ast.FunctionDef | ast.AsyncFunctionDef
_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_IGNORED = {tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT, tokenize.NL,
            tokenize.NEWLINE, tokenize.ENDMARKER, tokenize.ENCODING}


def parameters(fn: Function, *, method: bool) -> tuple[ast.arg, ...]:
    """Enumerate counted parameters in signature order for metrics and annotations."""
    args = fn.args
    positional = args.posonlyargs + args.args
    decorators = {d.id if isinstance(d, ast.Name) else d.attr
                  for d in fn.decorator_list if isinstance(d, (ast.Name, ast.Attribute))}
    if method and positional and "staticmethod" not in decorators:
        receiver = "cls" if "classmethod" in decorators else "self"
        if positional[0].arg == receiver:
            positional = positional[1:]
    if args.vararg:
        positional.append(args.vararg)
    positional.extend(args.kwonlyargs)
    if args.kwarg:
        positional.append(args.kwarg)
    return tuple(positional)


def _doc_ranges(tree: ast.Module, lines: list[str]):
    """Translate AST UTF-8 byte columns to tokenize character columns."""
    def position(line, column):
        prefix = lines[line - 1].encode("utf-8")[:column]
        return line, len(prefix.decode("utf-8"))

    for scope in ast.walk(tree):
        if isinstance(scope, (ast.Module, *_SCOPES)) and ast.get_docstring(scope, clean=False) is not None:
            stmt = scope.body[0]
            yield (position(stmt.lineno, stmt.col_offset),
                   position(stmt.end_lineno, stmt.end_col_offset))


def _irrefutable(pattern: ast.pattern) -> bool:
    if isinstance(pattern, ast.MatchAs):
        return pattern.pattern is None or _irrefutable(pattern.pattern)
    if isinstance(pattern, ast.MatchOr):
        return any(map(_irrefutable, pattern.patterns))
    return False


class SourceLines:
    """Tokenize once per file. File rows include module statements and decorators."""

    def __init__(self, tree: ast.Module, text: str):
        self.code = set()
        self.elifs = set()
        self._decorators: list[int] = []
        lines = text.split("\n")
        docs = iter(sorted(_doc_ranges(tree, lines)))
        span = next(docs, None)
        for token in tokenize.generate_tokens(StringIO(text).readline):
            if token.type in _IGNORED or token.string == ";":
                continue
            while span and token.start >= span[1]:
                span = next(docs, None)
            if span and span[0] <= token.start < span[1]:
                continue
            start, col = token.start
            if token.string == "elif":
                self.elifs.add(start)
            if token.string == "@" and not lines[start - 1][:col].strip():
                self._decorators.append(start)
            self.code.update(row for row in range(start, token.end[0] + 1)
                             if lines[row - 1].strip())

    def measure(self, fn: Function) -> tuple[int, int, int]:
        """Return CC, maximum depth and physical SLOC for this function only."""
        cc, depth = 1, 0
        rows = self.code.intersection(range(fn.lineno, fn.end_lineno + 1))

        def visit(node, level):
            nonlocal cc, depth
            if isinstance(node, _SCOPES):
                start = node.lineno
                if node.decorator_list:
                    # A parenthesized decorator expression may start below its @.
                    first = node.decorator_list[0].lineno
                    index = bisect_right(self._decorators, first)
                    start = self._decorators[index - 1] if index else first
                rows.difference_update(range(start, node.end_lineno + 1))
                return
            if isinstance(node, ast.Lambda):
                return
            if isinstance(node, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While,
                                 ast.ExceptHandler)):
                cc += 1
            elif isinstance(node, ast.BoolOp):
                cc += len(node.values) - 1
            elif isinstance(node, ast.comprehension):
                cc += 1 + len(node.ifs)
            elif isinstance(node, ast.match_case):
                cc += 2 if node.guard is not None else int(not _irrefutable(node.pattern))
            if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try,
                                 ast.TryStar, ast.With, ast.AsyncWith, ast.Match)):
                if not isinstance(node, ast.If) or node.lineno not in self.elifs:
                    level += 1
                depth = max(depth, level)
            for child in ast.iter_child_nodes(node):
                visit(child, level)

        for statement in fn.body:
            visit(statement, 0)
        return cc, depth, len(rows)


def measure(fn: Function, tokens: SourceLines, scope: str | None) -> dict[str, int]:
    """Scope is the direct enclosing class name, or None for non-methods."""
    cc, depth, sloc = tokens.measure(fn)
    return dict(cc=cc, depth=depth, sloc=sloc,
                params=len(parameters(fn, method=scope is not None)))
