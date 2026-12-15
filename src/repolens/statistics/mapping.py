"""Map source and test paths to a shared module name (C02).

Resolution order follows GUIDE_C v8:
  1. explicit override for (repo, role, path)
  2. skip shared test support files (conftest.py, tests/helpers/**)
  3. longest known root, then full module-name match
  4. flat test files only: unique basename fallback
  5. otherwise no evidence
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
import fnmatch
from pathlib import PurePosixPath
import tomllib
from typing import NamedTuple


class Resolution(NamedTuple):
    module: str | None
    source: str | None          # "explicit" | "heuristic" | None
    disposition: str            # "confirmed" | "skipped" | "ambiguous" | "other"
    candidates: tuple[str, ...] = ()


@dataclass(frozen=True)
class MappingRules:
    repo: str = "requests"
    roots: tuple[str, ...] = ("src/", "tests/", "requests/", "flask/", "click/")
    test_name_prefixes: tuple[str, ...] = ("test_",)
    test_name_suffixes: tuple[str, ...] = ("_test",)
    allow_unique_basename: bool = True
    shared_test_globs: tuple[str, ...] = ("**/conftest.py", "tests/helpers/**")
    source_maps: Mapping[str, Mapping[str, str]] = field(default_factory=dict)
    test_maps: Mapping[str, Mapping[str, str]] = field(default_factory=dict)

    def explicit(self, repo: str, role: str, path: str) -> str | None:
        if role == "source":
            return self.source_maps.get(repo, {}).get(path)
        if role == "test":
            return self.test_maps.get(repo, {}).get(path)
        return None

    def is_shared_test(self, path: str) -> bool:
        return any(_glob_matches(path, pattern) for pattern in self.shared_test_globs)

    def module_for(self, role: str, path: str) -> str:
        relative = _strip_longest_root(path, self.roots)
        parts = [part for part in relative.split("/") if part]
        if parts and parts[-1].endswith(".py"):
            parts[-1] = parts[-1][:-3]
        if role == "test" and parts:
            last = parts[-1]
            for prefix in self.test_name_prefixes:
                if last.startswith(prefix):
                    last = last[len(prefix):]
                    break
            for suffix in self.test_name_suffixes:
                if last.endswith(suffix):
                    last = last[: -len(suffix)]
                    break
            parts[-1] = last
        return ".".join(part for part in parts if part)


class SourceIndex(NamedTuple):
    modules: Mapping[str, tuple[str, ...]]
    basenames: Mapping[str, tuple[str, ...]]


def load_rules(
    path: str,
    *,
    repo: str = "requests",
    roots: Sequence[str] | None = None,
) -> MappingRules:
    """Load ``[repo.source]`` and ``[repo.test]`` tables from a TOML file."""
    with open(path, "rb") as stream:
        data = tomllib.load(stream)
    source_maps: dict[str, dict[str, str]] = {}
    test_maps: dict[str, dict[str, str]] = {}
    for name, section in data.items():
        if not isinstance(section, dict):
            continue
        source = section.get("source")
        test = section.get("test")
        if isinstance(source, dict):
            source_maps[name] = {str(key): str(value) for key, value in source.items()}
        if isinstance(test, dict):
            test_maps[name] = {str(key): str(value) for key, value in test.items()}
    return MappingRules(
        repo=repo,
        roots=tuple(roots) if roots is not None else MappingRules.roots,
        source_maps=source_maps,
        test_maps=test_maps,
    )


def build_index(
    inventory: Iterable[str],
    rules: MappingRules,
    repo: str | None = None,
) -> SourceIndex:
    modules: dict[str, list[str]] = {}
    basenames: dict[str, list[str]] = {}
    for path in inventory:
        module = _explicit_or_module(rules, repo or rules.repo, "source", path)
        if not module:
            continue
        modules.setdefault(module, []).append(path)
        basenames.setdefault(module.rsplit(".", 1)[-1], []).append(module)
    return SourceIndex(
        {key: tuple(sorted(set(paths))) for key, paths in modules.items()},
        {key: tuple(sorted(set(names))) for key, names in basenames.items()},
    )


def resolve(
    repo: str,
    role: str,
    path: str,
    inventory: Iterable[str] | SourceIndex,
    rules: MappingRules,
) -> Resolution:
    explicit = rules.explicit(repo, role, path)
    if explicit is not None:
        return Resolution(explicit, "explicit", "confirmed")

    if role == "test" and rules.is_shared_test(path):
        return Resolution(None, None, "skipped")

    module = rules.module_for(role, path)
    if not module:
        return Resolution(None, None, "other")

    if role != "test":
        return Resolution(module, "heuristic", "confirmed")

    index = inventory if isinstance(inventory, SourceIndex) else build_index(inventory, rules, repo)
    if module in index.modules:
        return Resolution(module, "heuristic", "confirmed", index.modules[module])

    if rules.allow_unique_basename and "." not in module:
        candidates = index.basenames.get(module, ())
        if len(candidates) == 1:
            return Resolution(candidates[0], "heuristic", "confirmed")
        if len(candidates) > 1:
            return Resolution(None, None, "ambiguous", candidates)

    return Resolution(None, None, "other")


def pairs_for_step(
    start: str,
    step: Iterable[str],
    inventory: Iterable[str] | SourceIndex,
    rules: MappingRules,
    *,
    repo: str | None = None,
) -> tuple[tuple[tuple[str, str, str, str], ...], bool]:
    """Return explicit/heuristic pairs and whether ambiguity could change the result."""
    run = repo or rules.repo
    index = inventory if isinstance(inventory, SourceIndex) else build_index(inventory, rules, run)

    start_resolution = resolve(run, "source", start, index, rules)
    if start_resolution.disposition != "confirmed" or start_resolution.module is None:
        return (), False

    pairs: set[tuple[str, str, str, str]] = set()
    unresolved = False
    for test_path in step:
        test_resolution = resolve(run, "test", test_path, index, rules)
        if test_resolution.disposition == "confirmed":
            if test_resolution.module == start_resolution.module:
                source = (
                    "explicit"
                    if "explicit" in (start_resolution.source, test_resolution.source)
                    else "heuristic"
                )
                pairs.add((source, start_resolution.module, start, test_path))
        elif test_resolution.disposition == "ambiguous":
            if start_resolution.module in test_resolution.candidates:
                unresolved = True

    ordered = tuple(sorted(pairs, key=lambda pair: (pair[0] != "explicit", *pair[1:])))
    return ordered, unresolved


def _explicit_or_module(rules: MappingRules, repo: str, role: str, path: str) -> str | None:
    explicit = rules.explicit(repo, role, path)
    return explicit if explicit is not None else rules.module_for(role, path)


def _strip_longest_root(path: str, roots: Sequence[str]) -> str:
    normalized = tuple(root if root.endswith("/") else root + "/" for root in roots)
    for root in sorted(normalized, key=len, reverse=True):
        if path.startswith(root):
            return path[len(root):]
    return path


def _glob_matches(path: str, pattern: str) -> bool:
    if pattern.startswith("**/"):
        tail = pattern[3:]
        return fnmatch.fnmatchcase(PurePosixPath(path).name, tail) or fnmatch.fnmatchcase(path, tail)
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-3] + "/")
    return fnmatch.fnmatchcase(path, pattern)
