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
