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
