"""C02 mapping rules: explicit overrides, shared support and unique fallback."""

import unittest
from pathlib import Path

from repolens.statistics.cochange import lag3
from repolens.statistics.mapping import (
    MappingRules, Resolution, load_rules, pairs_for_step, resolve,
)

ROOT = Path(__file__).resolve().parents[3]
INVENTORY = (
    "src/pkg/http/client.py",
    "src/pkg/db/client.py",
    "src/pkg/utils.py",
)
RULES = MappingRules(
    repo="requests",
    roots=("src/pkg/", "tests/"),
    source_maps={},
    test_maps={"requests": {"tests/test_transport.py": "http.client"}},
)
START = "src/pkg/http/client.py"
Z = ([], False)


class ResolveTests(unittest.TestCase):
    def test_explicit_test_override(self):
        self.assertEqual(
            resolve("requests", "test", "tests/test_transport.py", INVENTORY, RULES),
            Resolution("http.client", "explicit", "confirmed"),
        )

    def test_explicit_override_beats_filename(self):
        rules = MappingRules(
            repo="requests",
            roots=("src/pkg/", "tests/"),
            test_maps={"requests": {"tests/http/test_client.py": "db.client"}},
        )
        self.assertEqual(
            resolve("requests", "test", "tests/http/test_client.py", INVENTORY, rules),
            Resolution("db.client", "explicit", "confirmed"),
        )

    def test_shared_support_is_skipped(self):
        self.assertEqual(
            resolve("requests", "test", "tests/conftest.py", INVENTORY, RULES),
            Resolution(None, None, "skipped"),
        )
        self.assertEqual(
            resolve("requests", "test", "tests/helpers/util.py", INVENTORY, RULES),
            Resolution(None, None, "skipped"),
        )

    def test_nested_test_prefix_and_suffix(self):
        for path in ("tests/http/test_client.py", "tests/http/client_test.py"):
            with self.subTest(path=path):
                self.assertEqual(
                    resolve("requests", "test", path, INVENTORY, RULES).module,
                    "http.client",
                )

    def test_flat_test_is_ambiguous_when_two_basenames_match(self):
        result = resolve("requests", "test", "tests/test_client.py", INVENTORY, RULES)
        self.assertEqual(result.disposition, "ambiguous")
        self.assertEqual(set(result.candidates), {"db.client", "http.client"})

    def test_flat_test_matches_unique_basename(self):
        self.assertEqual(
            resolve("requests", "test", "tests/test_utils.py", INVENTORY, RULES),
            Resolution("utils", "heuristic", "confirmed", ("src/pkg/utils.py",)),
        )

    def test_unknown_test_has_no_evidence(self):
        self.assertEqual(
            resolve("requests", "test", "tests/test_missing.py", INVENTORY, RULES),
            Resolution(None, None, "other"),
        )

    def test_longest_root_wins(self):
        rules = MappingRules(roots=("src/", "src/requests/", "tests/"))
        self.assertEqual(
            rules.module_for("source", "src/requests/http/client.py"),
            "http.client",
        )


class PairTests(unittest.TestCase):
    def test_heuristic_pair(self):
        pairs, unresolved = pairs_for_step(
            START, ["tests/http/test_client.py"], INVENTORY, RULES
        )
        self.assertEqual(
            pairs,
            (("heuristic", "http.client", START, "tests/http/test_client.py"),),
        )
        self.assertFalse(unresolved)

    def test_explicit_pair(self):
        pairs, unresolved = pairs_for_step(
            START, ["tests/test_transport.py"], INVENTORY, RULES
        )
        self.assertEqual(
            pairs,
            (("explicit", "http.client", START, "tests/test_transport.py"),),
        )
        self.assertFalse(unresolved)

    def test_shared_support_is_miss_not_unmapped(self):
        self.assertEqual(
            pairs_for_step(START, ["tests/conftest.py"], INVENTORY, RULES),
            ((), False),
        )

    def test_same_name_ambiguity_is_unresolved(self):
        self.assertEqual(
            pairs_for_step(START, ["tests/test_client.py"], INVENTORY, RULES),
            ((), True),
        )

    def test_clear_other_module_is_miss(self):
        self.assertEqual(
            pairs_for_step(START, ["tests/test_utils.py"], INVENTORY, RULES),
            ((), False),
        )

    def test_same_step_prefers_explicit(self):
        pairs, _ = pairs_for_step(
            START,
            ["tests/http/test_client.py", "tests/test_transport.py"],
            INVENTORY,
            RULES,
        )
        self.assertEqual(pairs[0][0], "explicit")
        hit = lag3(1, 0, [(pairs, False), Z, Z])
        self.assertEqual(hit[0], "hit")
        self.assertEqual(hit[2][0], "explicit")

    def test_earliest_step_precedes_source(self):
        first, _ = pairs_for_step(
            START, ["tests/http/test_client.py"], INVENTORY, RULES
        )
        second, _ = pairs_for_step(
            START, ["tests/test_transport.py"], INVENTORY, RULES
        )
        hit = lag3(1, 0, [(first, False), (second, False), Z])
        self.assertEqual(hit[0], "hit")
        self.assertEqual(hit[1], 1)
        self.assertEqual(hit[2][0], "heuristic")


class ConfigTests(unittest.TestCase):
    def test_requests_config_has_no_explicit_overrides(self):
        rules = load_rules(
            str(ROOT / "configs" / "module_map.toml"),
            roots=("requests/", "src/requests/", "tests/"),
        )
        self.assertIsNone(
            rules.explicit("requests", "source", "requests/utils.py")
        )
        self.assertIsNone(
            rules.explicit("requests", "test", "tests/test_utils.py")
        )
        self.assertEqual(
            rules.module_for("source", "requests/utils.py"),
            "utils",
        )
        self.assertEqual(
            rules.module_for("source", "src/requests/utils.py"),
            "utils",
        )
        self.assertEqual(
            rules.module_for("test", "tests/test_utils.py"),
            "utils",
        )

    def test_flask_and_click_configs_have_no_explicit_overrides(self):
        path = str(ROOT / "configs" / "module_map.toml")
        flask = load_rules(
            path, repo="flask", roots=("flask/", "src/flask/", "tests/"),
        )
        click = load_rules(
            path, repo="click", roots=("click/", "src/click/", "tests/"),
        )
        self.assertIsNone(flask.explicit("flask", "source", "src/flask/app.py"))
        self.assertIsNone(flask.explicit("flask", "test", "tests/test_config.py"))
        self.assertEqual(flask.module_for("source", "src/flask/app.py"), "app")
        self.assertEqual(flask.module_for("source", "flask/app.py"), "app")
        self.assertEqual(flask.module_for("test", "tests/test_config.py"), "config")
        self.assertIsNone(click.explicit("click", "source", "src/click/core.py"))
        self.assertIsNone(click.explicit("click", "test", "tests/test_parser.py"))
        self.assertEqual(click.module_for("source", "src/click/core.py"), "core")
        self.assertEqual(click.module_for("test", "tests/test_parser.py"), "parser")


if __name__ == "__main__":
    unittest.main()
