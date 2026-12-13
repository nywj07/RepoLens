"""Independent fp-v1 expectations for CPython 3.12."""

import ast
from hashlib import sha256
import unittest

from repolens.analysis.fingerprint import fingerprint, fingerprints
from repolens.analysis.parser import parse_blob
from repolens.contracts import FunctionDef, ParsedBlob
from tests.fixtures.analysis import (
    CONSTANT, DOCSTRING, INNER_CONTENT_CHANGED, INNER_STRUCTURE_CHANGED,
    NESTED, RENAME, SPACING, as_blob, broken_blob,
)


def node(source):
    return ast.parse(source).body[0]


class FingerprintTests(unittest.TestCase):
    def test_reference_digests(self):
        fn = node("def total(x): return x * 2")
        content = "382a2052e4e87516c108bf4eae73f23f4c7922914d82fea0a2685a0421d5087f"
        structure = "8c9dfef1cb4a9c0bd260356ac335864c0823fb6c0cf9ae18270a33479ef978ba"
        self.assertEqual(fingerprint(fn), content)
        self.assertEqual(fingerprint(fn, True), structure)
        self.assertEqual(fingerprints(fn), (content, structure, None))

    def test_original_tree_is_unchanged(self):
        fn = node('def outer():\n    "note"\n    def inner(): return 3\n    return inner')
        original = ast.dump(fn, include_attributes=True)
        fingerprints(fn)
        fingerprint(fn, True)
        self.assertEqual(ast.dump(fn, include_attributes=True), original)

    def test_five_pairs(self):
        for case in (SPACING, DOCSTRING, RENAME, CONSTANT, NESTED):
            with self.subTest(sample=case.before.raw):
                old = parse_blob(case.before).definitions[0]
                new = parse_blob(case.after).definitions[0]
                self.assertEqual(old.content_hash != new.content_hash, case.content_changed)
                self.assertEqual(old.struct_hash != new.struct_hash, case.structure_changed)
                self.assertEqual(old.doc_hash != new.doc_hash, case.doc_changed)
        old = parse_blob(NESTED.before).definitions[1]
        new = parse_blob(NESTED.after).definitions[1]
        self.assertEqual(old.content_hash != new.content_hash, INNER_CONTENT_CHANGED)
        self.assertEqual(old.struct_hash != new.struct_hash, INNER_STRUCTURE_CHANGED)

    def test_doc_presence_and_literal_value(self):
        plain = fingerprints(node("def f(): return 1"))
        for text in ("", "  中文\n  ", "note"):
            doc = fingerprints(node(f"def f():\n    {text!r}\n    return 1"))
            self.assertEqual(plain[:2], doc[:2])
            self.assertEqual(doc[2], sha256(text.encode()).hexdigest())
        self.assertIsNone(plain[2])

    def test_positions_and_comments(self):
        a = node("def f(x): return x + 1")
        b = node("\n# note\ndef f(x):\n    return x+1 # trailing")
        self.assertEqual(fingerprints(a), fingerprints(b))

    def test_semantic_changes_are_visible(self):
        src = "@a\n@b\ndef f(x: int = 2) -> int: return f(x) + 2"
        ref = fingerprints(node(src))
        for before, after in (("@a\n@b", "@b\n@a"), ("def", "async def"),
                              ("x: int", "x: float"), ("= 2", "= 3"),
                              ("-> int", "-> str"), ("+ 2", "+ 2.0"),
                              ("+ 2", "- 2"), ("return f", "return g"),
                              ("(x:", "(*, x:"), ("x: int", "y: int")):
            with self.subTest(change=after):
                other = fingerprints(node(src.replace(before, after)))
                self.assertNotEqual(ref[0], other[0])
                self.assertNotEqual(ref[1], other[1])

    def test_rename_does_not_rewrite_references_or_strings(self):
        src = 'def f(f): return f("f")'
        ref = fingerprint(node(src), True)
        renamed = src.replace("def f", "def g")
        self.assertEqual(ref, fingerprint(node(renamed), True))
        for target in (renamed.replace('"f"', '"g"'), renamed.replace("return f", "return g")):
            self.assertNotEqual(ref, fingerprint(node(target), True))

    def test_nested_async_shell(self):
        src = "def f(x):\n    if x:\n        @tag\n        async def g(y): return y*2"
        ref = fingerprints(node(src))
        self.assertEqual(ref, fingerprints(node(src.replace("*2", "*3"))))
        for before, after in (("tag", "other"), ("g(y)", "h(y)"), ("g(y)", "g(z)")):
            self.assertNotEqual(ref[1], fingerprint(node(src.replace(before, after)), True))

    def test_public_result_and_cache(self):
        cache = {}
        result = parse_blob(DOCSTRING.before, cache=cache)
        self.assertIsInstance(result, ParsedBlob)
        self.assertIsInstance(result.definitions[0], FunctionDef)
        self.assertIn(":fp-v1:", result.parser_key)
        self.assertNotIn("pending", result.parser_key)
        self.assertIs(result, parse_blob(DOCSTRING.before, cache=cache))
        bad = parse_blob(broken_blob())
        self.assertIsInstance(bad, ParsedBlob)
        self.assertEqual(bad.status, "error")
        self.assertIsNone(bad.file_sloc)
        self.assertEqual(bad.definitions, ())

    def test_location_and_occurrence_not_hashed(self):
        fn = "def f(x): return x + 1\n"
        defs = parse_blob(as_blob((fn * 2).encode())).definitions
        self.assertNotEqual(defs[0].local_key, defs[1].local_key)
        self.assertEqual(defs[0].content_hash, defs[1].content_hash)
        self.assertEqual(defs[0].struct_hash, defs[1].struct_hash)
