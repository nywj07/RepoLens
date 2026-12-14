"""Check source fixtures and the historical byte parser."""

import ast
import unittest
from unittest.mock import patch

from repolens.analysis.parser import ParserRules, parse_blob

from tests.fixtures.analysis import (
    CONSTANT, DOCSTRING, NESTED, RENAME, SPACING, as_blob, broken_blob,
)


class SourceFixtureTests(unittest.TestCase):
    def pair(self, sample):
        self.assertNotEqual(sample.before.blob_oid, sample.after.blob_oid)
        nodes = []
        for blob in (sample.before, sample.after):
            tree = ast.parse(blob.raw)
            self.assertEqual(len(tree.body), 1)
            self.assertIsInstance(tree.body[0], ast.FunctionDef)
            nodes.append(tree.body[0])
        return nodes

    def assert_same_tree(self, before, after):
        self.assertEqual(ast.dump(before), ast.dump(after))

    def test_only_spaces_change(self):
        self.assertEqual(SPACING.before.raw.replace(b" * ", b"*"), SPACING.after.raw)
        self.assert_same_tree(*self.pair(SPACING))

    def test_only_docstring_changes(self):
        before, after = self.pair(DOCSTRING)
        self.assertEqual(ast.get_docstring(before), "Old note.")
        self.assertEqual(ast.get_docstring(after), "New note.")
        after.body[0] = before.body[0]
        self.assert_same_tree(before, after)

    def test_only_function_name_changes(self):
        before, after = self.pair(RENAME)
        self.assertEqual((before.name, after.name), ("total", "subtotal"))
        after.name = before.name
        self.assert_same_tree(before, after)

    def test_only_numeric_constant_changes(self):
        before, after = self.pair(CONSTANT)
        old, new = before.body[0].value.right, after.body[0].value.right
        self.assertEqual((old.value, new.value), (2, 3))
        new.value = old.value
        self.assert_same_tree(before, after)

    def test_only_inner_implementation_changes(self):
        before, after = self.pair(NESTED)
        old, new = before.body[0], after.body[0]
        self.assertEqual((before.name, old.name), ("outer", "inner"))
        self.assertIsInstance(old.body[0].value.op, ast.Add)
        self.assertIsInstance(new.body[0].value.op, ast.Sub)
        new.body[0].value.op = old.body[0].value.op
        self.assert_same_tree(before, after)

    def test_invalid_source_has_syntax_error_on_first_line(self):
        with self.assertRaises(SyntaxError) as error:
            ast.parse(broken_blob().raw)
        self.assertEqual(error.exception.lineno, 1)


class ByteParserTests(unittest.TestCase):
    def test_valid_empty_is_not_failure(self):
        for raw in (b"", b"value = lambda x: x\n", b"# only a comment\n"):
            result = parse_blob(as_blob(raw))
            self.assertEqual(result.status, "ok")
            self.assertEqual(result.definitions, ())
            self.assertEqual(result.diagnostics, ())
        bad = parse_blob(broken_blob())
        self.assertNotEqual(bad.status, "ok")
        self.assertEqual(bad.definitions, ())
        self.assertEqual(bad.diagnostics[0].code, "syntax_error")
        self.assertTrue(bad.diagnostics[0].affects_stats)

    def test_encoding_cookie_and_bom(self):
        text = "def 计算(x):\r\n    return x\r\n"
        for raw in (text.encode("utf-8-sig"), ("# coding: gbk\n" + text).encode("gbk")):
            result = parse_blob(as_blob(raw))
            self.assertEqual(result.definitions[0].qualified_name, "计算")

    def test_encoding_failures(self):
        for raw in (b"# coding: no-such-encoding\n", b"# coding: ascii\n# \xff",
                    b"\xef\xbb\xbf# coding: latin-1\n", b"# coding: base64_codec\n"):
            with self.subTest(raw=raw):
                result = parse_blob(as_blob(raw))
                self.assertNotEqual(result.status, "ok")
                self.assertEqual(result.diagnostics[0].code, "decode_error")

    def test_decorated_async_method(self):
        raw = (b"class Client:\n    @staticmethod\n    @tag(1)\n"
               b"    async def test_send(x: int = 1, /, *, flag=False) -> None:\n"
               b"        return None\n")
        fn, = parse_blob(as_blob(raw)).definitions
        self.assertEqual(fn.qualified_name, "Client.test_send")
        self.assertEqual(fn.class_name, "Client")
        self.assertEqual((fn.start_line, fn.end_line), (4, 5))
        self.assertEqual(fn.decorators, ("staticmethod", "tag(1)"))
        self.assertTrue(fn.is_async)
        self.assertTrue(fn.test_candidate)
        self.assertIn("flag=False", fn.signature)
        self.assertTrue(fn.signature.endswith(" -> None"))

    def test_repeated_scopes(self):
        block = b"def outer():\n    def inner(): pass\n    def inner(): pass\n"
        defs = parse_blob(as_blob(block * 2)).definitions
        self.assertEqual([d.occurrence for d in defs], [1, 1, 2, 2, 1, 2])
        self.assertEqual([d.qualified_name for d in defs],
                         ["outer", "outer.<locals>.inner", "outer.<locals>.inner"] * 2)
        self.assertEqual(len({d.local_key for d in defs}), 6)
        shifted = parse_blob(as_blob(b"\n" + block * 2)).definitions
        self.assertEqual([d.local_key for d in defs], [d.local_key for d in shifted])

    def test_static_only(self):
        raw = b"raise RuntimeError('never run')\n@unknown\ndef f(x=missing()): pass\n"
        fn, = parse_blob(as_blob(raw)).definitions
        self.assertEqual(fn.qualified_name, "f")
        self.assertFalse(fn.test_candidate)

    def test_size_boundary_and_cache(self):
        blob = as_blob(b"#" * 2_097_152)
        cache = {}
        valid = parse_blob(blob, ParserRules(), cache=cache)
        self.assertEqual(valid.status, "ok")
        self.assertIn((blob.object_format, blob.blob_oid, valid.parser_key), cache)
        with patch("ast.parse", side_effect=AssertionError("cache miss")):
            self.assertIs(parse_blob(blob, cache=cache), valid)
        rejected = parse_blob(blob, ParserRules(max_blob_bytes=32), cache=cache)
        self.assertNotEqual(valid.parser_key, rejected.parser_key)
        self.assertEqual(rejected.diagnostics[0].code, "too_large")
        larger = parse_blob(as_blob(blob.raw + b"x"))
        self.assertEqual(larger.diagnostics[0].code, "too_large")

    def test_class_in_function_and_local_in_method(self):
        raw = (b"def factory():\n    class Local:\n        def method(self):\n"
               b"            def nested(): pass\n")
        outer, method, nested = parse_blob(as_blob(raw)).definitions
        self.assertIsNone(outer.class_name)
        self.assertEqual(method.class_name, "factory.<locals>.Local")
        self.assertEqual(nested.qualified_name, "factory.<locals>.Local.method.<locals>.nested")
        self.assertIsNone(nested.class_name)
