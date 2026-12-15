"""Hand-counted production metric fixtures."""
import unittest

from repolens.analysis.parser import parse_blob
from tests.fixtures.analysis import as_blob


# 1 signature + 4 nested ifs + 1 pass + 5 independent ifs and passes + 34 assignments.
BOUNDARY = (
    "def boundary(a, b, c, d, e):\n"
    + "".join("    " * level + "if a:\n" for level in range(1, 5))
    + "                    pass\n"
    + "    if b:\n        pass\n" * 5
    + "    c += d\n" * 34
)


class MetricTests(unittest.TestCase):
    def test_all_four_equalities(self):
        fn, = parse_blob(as_blob(BOUNDARY.encode())).definitions
        self.assertEqual((fn.sloc, fn.params, fn.depth, fn.cc), (50, 5, 4, 10))

    def test_file_and_nested_scopes(self):
        text = '''"模块说明"
x = """值

下一行"""
def outer(self):
    "说明"; y = 1
    # ignored
    @decorate
    def inner(self):
        return self
    return y
'''
        blob = parse_blob(as_blob(text.encode()))
        self.assertEqual(blob.file_sloc, 8)
        self.assertEqual([(f.sloc, f.params) for f in blob.definitions], [(3, 1), (2, 1)])

    def test_parameter_kinds(self):
        text = """class C:
    def f(self,x,/,*args,y,**kw): pass
    @classmethod
    def g(cls,x,/,*,y): pass
    @staticmethod
    def h(self,x,/,*args,y,**kw): pass
"""
        blob = parse_blob(as_blob(text.encode()))
        self.assertEqual([f.params for f in blob.definitions], [4, 2, 5])

    def test_cc_v1(self):
        cases = [
            ("if xs and flag:\n    return [x for x in xs if x > 0]\nelif flag:\n    return []", 6, 1),
            ("if a: pass\nelse:\n    if b: pass", 3, 2),
            ("return a if a and b and c or d else b", 5, 0),
            ("return {k:v for k in xs for v in k if a and b if c}", 6, 0),
            ("return {x for x in xs}, (y for y in ys if y)", 4, 0),
            ("try:\n    with ctx: pass\nexcept A: pass\nexcept B: pass\nfinally: pass", 3, 2),
            ("try: pass\nexcept* A: pass", 2, 1),
            ("async with ctx:\n    async for x in xs:\n        while a: pass", 3, 3),
            ("for x in xs: pass\nelse: pass", 2, 1),
            ("match x:\n    case 1: pass\n    case _ if a or b: pass\n    case _ as name: pass", 5, 1),
            ("match x:\n    case 1 | _: pass", 1, 1),
            ("match x:\n    case value: pass", 1, 1),
            ("def inner(): return a or b\nreturn lambda: a if b else c", 1, 0),
        ]
        for body, cc, depth in cases:
            with self.subTest(body=body):
                source = "async def f():\n    " + body.replace("\n", "\n    ")
                fn = parse_blob(as_blob(source.encode())).definitions[0]
                self.assertEqual((fn.cc, fn.depth), (cc, depth))

    def test_threshold_neighbors(self):
        from repolens.analysis.smells import DEFAULTS, count_hits, interval_hits, smell_hits

        for rule, field, limit in (("S01", "sloc", 50), ("S02", "params", 5),
                                   ("S03", "depth", 4), ("S04", "cc", 10)):
            for offset in (-1, 0, 1):
                metrics = dict(DEFAULTS, **{field: limit + offset})
                self.assertEqual(smell_hits(metrics, DEFAULTS),
                                 [(rule, limit, limit + 1)] if offset == 1 else [])
        fn, = parse_blob(as_blob(BOUNDARY.encode())).definitions
        hits = interval_hits("F1", fn, {k: v-1 for k, v in DEFAULTS.items()})
        self.assertEqual(count_hits(hits), (4, 1))
        self.assertEqual(count_hits(hits + interval_hits("F2", fn, dict(DEFAULTS, cc=8))),
                         (5, 2))
        self.assertEqual(count_hits([]), (0, 0))
