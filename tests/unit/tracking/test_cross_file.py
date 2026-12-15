"""Independent file states for whole-revision tracking."""
import unittest
from repolens.analysis.parser import parse_blob
from tests.fixtures.analysis import as_blob

SOURCE = "def transform(x): return x * 7\n"
RENAMED = SOURCE.replace("transform", "scale")
START = {"a.py": SOURCE}
MOVE = {"b.py": RENAMED}
COPY = {**START, **MOVE}
DUPLICATE = {"a.py": SOURCE * 2}
GAP = {"a.py": "def broken(:"}


def parsed(files):
    return {path: parse_blob(as_blob(text.encode())) for path, text in files.items()}


class CrossFileInputs(unittest.TestCase):
    def test_expected_candidates(self):
        old = parsed(START)["a.py"].definitions[0]
        new = parsed(MOVE)["b.py"].definitions[0]
        self.assertEqual(old.struct_hash, new.struct_hash)
        self.assertNotEqual(old.content_hash, new.content_hash)
        self.assertEqual(len(parsed(COPY)), 2)
        self.assertEqual(len(parsed(DUPLICATE)["a.py"].definitions), 2)
        self.assertEqual(parsed(GAP)["a.py"].status, "error")

    def test_revision_indices(self):
        from repolens.contracts import FileChange, FunctionRef
        from repolens.tracking.events import RevisionIndex
        from repolens.tracking.match import Previous
        old = parsed(START)["a.py"]
        new = parsed(MOVE)["b.py"]
        fn, = old.definitions
        ref = FunctionRef("a.py", old.blob_oid, old.parser_key, fn.local_key)
        change = FileChange(1, "R", "a.py", "b.py", old.blob_oid, new.blob_oid,
                            "source", "source", 1, 1, 80, False)
        index = RevisionIndex()
        index.collect(change, old, new, Previous({"a.py": 0}, {ref: ("F1", 0)}))
        self.assertEqual(index.old.entries[ref].previous, ("F1", 0))
        self.assertEqual(index.rename_scores, {("a.py", "b.py"): 80})
        self.assertEqual(index.old.content[fn.content_hash][0].ref, ref)
        self.assertEqual(index.new.structure[fn.struct_hash][0].ref.path, "b.py")
        self.assertEqual(index.new.names["b.py", "scale"][0].fn, new.definitions[0])
