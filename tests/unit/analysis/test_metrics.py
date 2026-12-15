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
