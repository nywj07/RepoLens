"""Pure-helper checks for the standalone C04.5 Requests audit script."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AUDIT_PATH = ROOT / "experiments" / "cochange" / "requests_audit.py"

spec = importlib.util.spec_from_file_location("requests_audit", AUDIT_PATH)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

RULES = audit.Rules(
    roots=("requests/", "src/requests/", "tests/"),
    source_roots=("requests/", "src/requests/"),
    test_roots=("tests/",),
    exclude_dirs=frozenset({"vendor", "vendored", "build", ".venv", "__pycache__"}),
    prefixes=("test_",),
    suffixes=("_test",),
    allow_unique_basename=True,
    shared_globs=(
        "**/conftest.py", "tests/helpers/**", "tests/compat.py",
        "tests/utils.py", "tests/testserver/**",
    ),
)


def scoped(path):
    return audit.scoped_role(path, audit.base_role(path), RULES)


class RoleTests(unittest.TestCase):
    def test_frozen_roots_scope_python_files(self):
        self.assertEqual(scoped("requests/utils.py"), "source")
        self.assertEqual(scoped("src/requests/utils.py"), "source")
        self.assertEqual(scoped("tests/test_utils.py"), "test")
        self.assertEqual(scoped("tests/conftest.py"), "support")
        self.assertEqual(scoped("setup.py"), "other")
        self.assertEqual(scoped("docs/conf.py"), "other")
        self.assertEqual(scoped("vendor/requests/x.py"), "excluded")
        self.assertEqual(scoped("README.md"), "other")


class ModuleTests(unittest.TestCase):
    def test_module_names_align_across_migration(self):
        self.assertEqual(audit.module_name("source", "requests/utils.py", RULES), "utils")
        self.assertEqual(audit.module_name("source", "src/requests/utils.py", RULES), "utils")
        self.assertEqual(audit.module_name("test", "tests/test_utils.py", RULES), "utils")
        self.assertEqual(
            audit.module_name("test", "tests/http/client_test.py", RULES),
            "http.client",
        )

    def test_shared_globs(self):
        for path in (
            "tests/conftest.py", "tests/helpers/util.py", "tests/compat.py",
            "tests/utils.py", "tests/testserver/server.py",
        ):
            with self.subTest(path=path):
                self.assertTrue(audit.is_shared(path, RULES.shared_globs))
        self.assertFalse(audit.is_shared("tests/test_utils.py", RULES.shared_globs))


class FlagTests(unittest.TestCase):
    def test_mode_only_is_ignored(self):
        changes = [
            audit.FileChange("M", "requests/utils.py", "requests/utils.py",
                             "source", "source", True),
        ]
        flags = audit.change_flags(changes)
        self.assertFalse(flags["S"])
        self.assertFalse(flags["T"])

    def test_source_and_test_flags(self):
        changes = [
            audit.FileChange("M", "src/requests/utils.py", "src/requests/utils.py",
                             "source", "source", False),
            audit.FileChange("M", "tests/test_utils.py", "tests/test_utils.py",
                             "test", "test", False),
        ]
        flags = audit.change_flags(changes)
        self.assertTrue(flags["S"])
        self.assertTrue(flags["T"])
        self.assertEqual(flags["source_paths"], ("src/requests/utils.py",))
        self.assertEqual(flags["test_paths"], ("tests/test_utils.py",))


if __name__ == "__main__":
    unittest.main()
