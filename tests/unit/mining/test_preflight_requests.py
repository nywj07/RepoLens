import unittest
from unittest.mock import patch
from experiments.perf.preflight_requests import preflight_requests


class PreflightTests(unittest.TestCase):
    def check_repo(self, shallow, paths):
        with patch("experiments.perf.preflight_requests._git",
                   side_effect=[shallow, "sha1", "a"*40, "300", "b"*40, paths]):
            return preflight_requests(".")

    def test_full_layouts(self):
        for source in ("requests", "src/requests"):
            result = self.check_repo("false", source + "/api.py\ntests/test_api.py")
            self.assertTrue(result["ok"])
            self.assertFalse(result["checks"]["shallow"])

    def test_shallow_or_wrong_root(self):
        self.assertFalse(self.check_repo("true", "requests/api.py\ntests/t.py")["ok"])
        self.assertFalse(self.check_repo("false", "requests2/api.py\ntests/t.py")["ok"])
