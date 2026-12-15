"""One content object, two month-end paths."""
import unittest

from repolens.analysis.parser import parse_blob
from tests.fixtures.analysis import as_blob


METHOD = as_blob(b'''class Catalog:
    @classmethod
    async def find(cls, key: str, /, *, limit: int = 1) -> str:
        """Look up a key."""
        return key
''')
MONTH_END = {"src/catalog.py": METHOD, "src/archive/catalog.py": METHOD}


class MonthEndInputs(unittest.TestCase):
    def test_shared_decorated_method(self):
        self.assertEqual(len(MONTH_END), 2)
        self.assertEqual(len({b.blob_oid for b in MONTH_END.values()}), 1)
        for blob in MONTH_END.values():
            fn, = parse_blob(blob).definitions
            self.assertEqual((fn.qualified_name, fn.start_line, fn.params),
                             ("Catalog.find", 3, 2))

    def test_nested_names_and_annotations(self):
        from repolens.analysis.cst_features import extract_cst
        blob = as_blob(b'''def outer(x):
    def local(self: int, /, *a: int, y, **kw: int) -> None: pass
    def local() -> None: "  "
class C:
    @staticmethod
    def f(self) -> str: pass
''')
        defs = parse_blob(blob).definitions
        rows = extract_cst(blob, defs)
        self.assertEqual([r.local_key for r in rows], [d.local_key for d in defs])
        self.assertTrue(all(r.cst_aligned for r in rows))
        self.assertEqual([r.annotated_params for r in rows], [0, 3, 0, 0])
        self.assertEqual([r.fully_annotated for r in rows], [False, False, True, False])
        self.assertFalse(rows[2].has_docstring)

    def test_missing_or_duplicate_key(self):
        from dataclasses import replace
        from repolens.analysis.cst_features import extract_cst
        fn, = parse_blob(METHOD).definitions
        for defs in ([replace(fn, start_line=2)], [fn, fn], [replace(fn, occurrence=2)]):
            for row in extract_cst(METHOD, defs):
                self.assertFalse(row.cst_aligned)
                self.assertIsNone(row.has_docstring)
                self.assertIsNone(row.fully_annotated)

    def test_month_counts_and_failure(self):
        from unittest.mock import patch
        import libcst
        from repolens.analysis.cst_features import month_features
        parsed = parse_blob(METHOD)
        other = as_blob(b"def other(): pass")
        active = [(path, "source", parsed) for path in MONTH_END]
        active.extend([("ignored", "test", parsed), ("third", "source", parse_blob(other))])
        cache = {}
        blobs = {b.blob_oid: b for b in (METHOD, other)}
        parse = libcst.parse_module

        def controlled(raw):
            if raw == other.raw:
                raise ValueError("simulated failure")
            return parse(raw)

        with patch.object(libcst, "parse_module", side_effect=controlled) as parser:
            rows = list(month_features(active, blobs.get, cache))
            self.assertEqual(rows, list(month_features(active, blobs.get, cache)))
            self.assertEqual(parser.call_count, 2)
        aligned = [r for _, r in rows if r.cst_aligned]
        self.assertEqual((len(aligned), len(rows)), (2, 3))
        self.assertTrue(all(r.has_docstring and r.fully_annotated for r in aligned))
        self.assertIsNone(rows[-1][1].has_docstring)
        self.assertEqual({v[0] for v in cache.values()}, {"ok", "failed"})

    def test_real_syntax_failure_preserves_ast(self):
        from repolens.analysis.cst_features import extract_cst
        parsed = parse_blob(METHOD)
        original = tuple(parsed.definitions)
        row, = extract_cst(as_blob(b"async def broken("), parsed.definitions)
        self.assertFalse(row.cst_aligned)
        self.assertIsNone(row.annotated_params)
        self.assertIsNone(row.has_return_annotation)
        self.assertEqual(parsed.definitions, original)
        self.assertEqual(len(original), 1)
