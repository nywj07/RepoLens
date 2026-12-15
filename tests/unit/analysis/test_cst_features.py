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
