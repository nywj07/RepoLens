"""Hand-counted examples for the M1 subset of function metrics."""

import unittest

from repolens.analysis.parser import parse_blob
from tests.fixtures.analysis import as_blob, broken_blob
from tests.fixtures.contracts import micro_blobs, micro_contract


def read(text):
    return parse_blob(as_blob(text.encode("utf-8")))


def metrics(fn):
    return fn.cc, fn.depth, fn.sloc, fn.params


class MicroMetricTests(unittest.TestCase):
    def test_micro_history(self):
        blobs = micro_blobs()
        observed = []
        for change in micro_contract():
            for f in change.files:
                if f.new_role == "source":
                    source = parse_blob(blobs[f.new_oid])
            fn, = source.definitions
            self.assertEqual(source.file_sloc, fn.sloc)
            observed.append(metrics(fn))
        self.assertEqual(observed, [(1, 0, 2, 2)] * 3 + [(2, 1, 4, 2)] * 2)

    def test_branch_chain_and_nested_else(self):
        for tail, expected in (("    elif b: return 2", 1),
                               ("    else:\n        if b: return 2", 2)):
            fn, = read("def f(a, b):\n    if a: return 1\n" + tail).definitions
            self.assertEqual((fn.cc, fn.depth), (3, expected))

    def test_cc_v1_invalidates_micro_cache(self):
        result = read("def f(x):\n    return 1 if x and x.a else 0\n")
        self.assertEqual(metrics(result.definitions[0]), (3, 0, 2, 1))
        self.assertNotIn("cc-micro", result.parser_key)
        self.assertIn(":cc-v1:", result.parser_key)

    def test_nested_scopes_and_decorators(self):
        result = read("""@outer_tag
def outer(x):
    if x:
        @inner_tag
        async def inner(y):
            if y:
                if x: return y
        return inner
    return None
""")
        outer, inner = result.definitions
        self.assertEqual(result.file_sloc, 9)
        self.assertEqual(metrics(outer), (2, 1, 4, 1))
        self.assertEqual(metrics(inner), (3, 2, 3, 1))

    def test_class_body_excluded_from_outer(self):
        result = read("""def factory():
    class C:
        "doc"
        def method(self):
            if True: pass
    return C
""")
        factory, method = result.definitions
        self.assertEqual(result.file_sloc, 5)
        self.assertEqual(metrics(factory), (1, 0, 2, 0))
        self.assertEqual(metrics(method), (2, 1, 2, 0))

    def test_docstrings_and_real_code(self):
        result = read('''"""module
doc"""
# comment
VALUE = 1

def 中文(x):
    """说明
    结束"""  # comment
    label = """first
second"""
    return (
        x + 1  # comment
    )
''')
        self.assertEqual(result.file_sloc, 7)
        self.assertEqual(metrics(result.definitions[0]), (1, 0, 6, 1))

    def test_unicode_and_shared_lines(self):
        result = read('def 函数(): "说明"; return 1\r\n\r\ndef f():\r\n    "仅文档"\r\n')
        self.assertEqual(result.file_sloc, 2)
        self.assertEqual([d.sloc for d in result.definitions], [1, 1])
        self.assertEqual(read('def f():\n    "文档"; return 1').file_sloc, 2)

    def test_receivers_and_argument_kinds(self):
        result = read("""class C:
    def f(self, x, /, *args, y, **kw): pass
    @staticmethod
    def g(self, x, /, *args, y, **kw): pass
    @classmethod
    def h(cls, /, *, flag): pass
    def m(self):
        def local(self): pass
def module(self): pass
""")
        self.assertEqual([d.params for d in result.definitions], [4, 5, 1, 0, 1, 1])

    def test_unknown_file_size_vs_zero(self):
        self.assertIsNone(parse_blob(broken_blob()).file_sloc)
        self.assertEqual(read("# nothing\n").file_sloc, 0)

    def test_multiline_decorator_belongs_to_neither_function(self):
        result = read("def outer():\n    @(\n        tag\n    )\n    def inner(): pass\n    return inner\n")
        self.assertEqual(result.file_sloc, 6)
        self.assertEqual([fn.sloc for fn in result.definitions], [2, 1])
