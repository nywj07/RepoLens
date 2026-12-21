#!/usr/bin/env python3
"""Independent audit for frozen study bundles (C04.5 Requests, C05.3 Flask/Click).

Reads only Git objects from a full upstream clone and the frozen baseline
directory. It deliberately does not import the classification, mapping or
statistics code under test. Samples are chosen from independently derived
S/T flags, then compared with the program's cochange.csv.
"""

from __future__ import annotations

import argparse
import csv
import fnmatch
import json
import random
import subprocess
import tomllib
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import NamedTuple

_SKIP_PARTS = {
    "vendor", "vendored", "build", ".venv", "__pycache__",
    "node_modules", "site-packages",
}
_TEST_PARTS = {"tests", "test", "testing"}
_BLOB_MODES = {"100644", "100755"}
_MIGRATION_SHA = "d63e94f552ebf77ccf45d97e5863ac46500fa2c7"

AUDIT_COLUMNS = (
    "run_id", "repo_id", "seq", "sha", "month", "is_merge", "stratum",
    "program_S", "program_T", "independent_S", "independent_T",
    "program_lag3_status", "independent_lag3_status",
    "program_distance", "independent_distance",
    "program_match_sha", "independent_match_sha",
    "program_mapping_source", "independent_mapping_source",
    "program_module", "independent_module",
    "program_source_path", "independent_source_path",
    "program_test_path", "independent_test_path",
    "verified", "note",
)


class FileChange(NamedTuple):
    kind: str
    old_path: str | None
    new_path: str | None
    old_role: str | None
    new_role: str | None
    mode_only: bool


class Rules(NamedTuple):
    roots: tuple[str, ...]
    source_roots: tuple[str, ...]
    test_roots: tuple[str, ...]
    exclude_dirs: frozenset[str]
    prefixes: tuple[str, ...]
    suffixes: tuple[str, ...]
    allow_unique_basename: bool
    shared_globs: tuple[str, ...]


def git(repo: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True, capture_output=True, timeout=120,
    ).stdout


def base_role(path: str | None) -> str | None:
    if path is None:
        return None
    if not path.endswith(".py"):
        return "other"
    parts = [part for part in path.split("/") if part]
    if any(part in _SKIP_PARTS or part.startswith(".") for part in parts):
        return "excluded"
    if PurePosixPath(path).name == "conftest.py":
        return "support"
    if any(part in _TEST_PARTS for part in parts):
        return "test"
    if PurePosixPath(path).name.startswith("test_") or path.endswith("_test.py"):
        return "test"
    return "source"


def scoped_role(path: str | None, original: str | None, rules: Rules) -> str | None:
    if path is None:
        return None
    if not path.endswith(".py") or original == "excluded":
        return original
    directories = set(path.split("/")[:-1])
    if directories.intersection(rules.exclude_dirs):
        return "excluded"
    if any(path.startswith(root) for root in rules.source_roots):
        return "source"
    if any(path.startswith(root) for root in rules.test_roots):
        return "support" if original == "support" else "test"
    return "other"


def _clean_oid(value: str) -> str | None:
    if len(value) == 40 and value != "0" * 40:
        return value
    return None


def parse_changes(repo: Path, parent: str, child: str, rules: Rules) -> list[FileChange]:
    raw = git(
        repo, "diff-tree", "-r", "--no-commit-id", "--raw", "--no-abbrev",
        "-M50%", "-z", "--no-ext-diff", "--no-textconv", parent, child,
    )
    tokens = raw.split(b"\0")
    index = 0
    result: list[FileChange] = []
    while index < len(tokens):
        head = tokens[index]
        if not head:
            index += 1
            continue
        text = head.decode("utf-8")
        if not text.startswith(":"):
            index += 1
            continue
        fields = text.split(" ")
        if len(fields) < 5:
            index += 1
            continue
        old_mode, new_mode = fields[0][1:], fields[1]
        old_oid, new_oid = _clean_oid(fields[2]), _clean_oid(fields[3])
        kind = fields[4][0]
        if kind not in ("A", "D", "M", "R", "T"):
            index += 1
            continue
        index += 1
        if kind == "R":
            old_path = tokens[index].decode("utf-8") if index < len(tokens) and tokens[index] else None
            new_path = tokens[index + 1].decode("utf-8") if index + 1 < len(tokens) and tokens[index + 1] else None
            index += 2
        else:
            path = tokens[index].decode("utf-8") if index < len(tokens) and tokens[index] else None
            index += 1
            old_path = None if kind == "A" else path
            new_path = None if kind == "D" else path
        mode_only = bool(
            old_oid and old_oid == new_oid
            and old_mode in _BLOB_MODES and new_mode in _BLOB_MODES
            and old_mode != new_mode
        )
        result.append(
            FileChange(
                kind, old_path, new_path,
                scoped_role(old_path, base_role(old_path), rules),
                scoped_role(new_path, base_role(new_path), rules),
                mode_only,
            )
        )
    return result


def change_flags(changes: list[FileChange]) -> dict[str, object]:
    source = test = False
    source_paths: set[str] = set()
    test_paths: set[str] = set()
    for change in changes:
        if change.mode_only:
            continue
        if "source" in (change.old_role, change.new_role):
            source = True
            for role, path in ((change.old_role, change.old_path), (change.new_role, change.new_path)):
                if role == "source" and path:
                    source_paths.add(path)
        if "test" in (change.old_role, change.new_role) or "support" in (change.old_role, change.new_role):
            test = True
            for role, path in ((change.old_role, change.old_path), (change.new_role, change.new_path)):
                if role in ("test", "support") and path:
                    test_paths.add(path)
    return {
        "S": source,
        "T": test,
        "source_paths": tuple(sorted(source_paths)),
        "test_paths": tuple(sorted(test_paths)),
    }


def load_rules(baseline: Path, repo_id: str) -> Rules:
    config = tomllib.loads((baseline / "config.resolved.toml").read_text(encoding="utf-8"))
    repo, = (item for item in config["repositories"] if item["id"] == repo_id)
    options = config["cochange"]
    if options.get("module_map"):
        raise ValueError("explicit module_map is not supported by this standalone audit")
    effective = config.get("effective_map", {}).get(repo_id, {})
    if effective.get("source") or effective.get("test"):
        raise ValueError("explicit effective_map is not supported by this standalone audit")
    source_roots = tuple(
        root if root.endswith("/") else root + "/" for root in repo["source_roots"]
    )
    test_roots = tuple(
        root if root.endswith("/") else root + "/" for root in repo["test_roots"]
    )
    return Rules(
        roots=source_roots + test_roots,
        source_roots=source_roots,
        test_roots=test_roots,
        exclude_dirs=frozenset(config["analysis"]["exclude_dirs"]),
        prefixes=tuple(options["test_name_prefixes"]),
        suffixes=tuple(options["test_name_suffixes"]),
        allow_unique_basename=bool(options["allow_unique_basename"]),
        shared_globs=tuple(options["shared_test_globs"]),
    )


def strip_longest_root(path: str, roots: tuple[str, ...]) -> str:
    for root in sorted(roots, key=len, reverse=True):
        if path.startswith(root):
            return path[len(root):]
    return path


def module_name(role: str, path: str, rules: Rules) -> str:
    relative = strip_longest_root(path, rules.roots)
    parts = [part for part in relative.split("/") if part]
    if parts and parts[-1].endswith(".py"):
        parts[-1] = parts[-1][:-3]
    if role == "test" and parts:
        base = parts[-1]
        for prefix in rules.prefixes:
            if base.startswith(prefix):
                base = base[len(prefix):]
                break
        for suffix in rules.suffixes:
            if base.endswith(suffix):
                base = base[:-len(suffix)]
                break
        parts[-1] = base
    return ".".join(part for part in parts if part)


def is_shared(path: str, globs: tuple[str, ...]) -> bool:
    name = PurePosixPath(path).name
    for pattern in globs:
        if pattern.startswith("**/"):
            tail = pattern[3:]
            if fnmatch.fnmatchcase(name, tail) or fnmatch.fnmatchcase(path, tail):
                return True
        elif pattern.endswith("/**"):
            if path.startswith(pattern[:-3] + "/"):
                return True
        elif fnmatch.fnmatchcase(path, pattern):
            return True
    return False


class RepoCache:
    def __init__(self, repo: Path):
        self.repo = repo
        self.trees: dict[str, set[str]] = {}

    def paths(self, sha: str) -> set[str]:
        if sha not in self.trees:
            raw = git(self.repo, "ls-tree", "-r", "--name-only", sha).decode("utf-8")
            self.trees[sha] = {line for line in raw.splitlines() if line}
        return self.trees[sha]

    def source_modules(
        self, sha: str, parent: str | None, rules: Rules,
    ) -> dict[str, tuple[str, ...]]:
        paths = set(self.paths(sha))
        if parent:
            paths |= self.paths(parent)
        modules: dict[str, list[str]] = {}
        for path in paths:
            if scoped_role(path, base_role(path), rules) == "source":
                modules.setdefault(module_name("source", path, rules), []).append(path)
        return {name: tuple(sorted(values)) for name, values in modules.items()}


def resolve_test(
    path: str,
    source_modules: dict[str, tuple[str, ...]],
    rules: Rules,
) -> tuple[str, str | None, tuple[str, ...]]:
    if is_shared(path, rules.shared_globs):
        return "skipped", None, ()
    module = module_name("test", path, rules)
    if module in source_modules:
        return "confirmed", module, ()
    if rules.allow_unique_basename and "." not in module:
        candidates = tuple(
            sorted(name for name in source_modules if name.rsplit(".", 1)[-1] == module)
        )
        if len(candidates) == 1:
            return "confirmed", candidates[0], ()
        if len(candidates) > 1:
            return "ambiguous", None, candidates
    return "other", None, ()


def independent_lag3(
    seq: int,
    flags: dict[str, object],
    changes: dict[int, list[FileChange]],
    chain: list[str],
    cache: RepoCache,
    rules: Rules,
) -> dict[str, object]:
    if not (flags["S"] and not flags["T"]):
        return {"status": "not_applicable", "distance": None, "pair": None, "match_sha": None}
    remaining = len(chain) - 1 - seq
    if remaining < 3:
        return {"status": "censored", "distance": None, "pair": None, "match_sha": None}

    start_paths = flags["source_paths"]
    start_modules = {module_name("source", path, rules) for path in start_paths}
    parent = chain[seq - 1] if seq > 0 else None
    inventory = cache.source_modules(chain[seq], parent, rules)

    unresolved = False
    for distance in (1, 2, 3):
        future = seq + distance
        test_paths = change_flags(changes[future])["test_paths"]
        pairs: set[tuple[str, str, str, str]] = set()
        for test_path in test_paths:
            disposition, module, candidates = resolve_test(test_path, inventory, rules)
            if disposition == "confirmed" and module in start_modules:
                for source_path in start_paths:
                    if module_name("source", source_path, rules) == module:
                        pairs.add(("heuristic", module, source_path, test_path))
            elif disposition == "ambiguous" and start_modules.intersection(candidates):
                unresolved = True
        if pairs:
            best = min(pairs, key=lambda pair: (pair[0] != "explicit", pair[1], pair[2], pair[3]))
            return {
                "status": "hit",
                "distance": distance,
                "pair": best,
                "match_sha": chain[future],
            }
    return {
        "status": "unmapped" if unresolved else "miss",
        "distance": None,
        "pair": None,
        "match_sha": None,
    }


def read_baseline(baseline: Path) -> tuple[list[str], dict, list[dict[str, str]]]:
    chain = [
        line.strip() for line in (baseline / "first-parent.txt").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    freeze = json.loads((baseline / "freeze.json").read_text(encoding="utf-8"))
    with (baseline / "cochange.csv").open(encoding="utf-8", newline="") as stream:
        program = list(csv.DictReader(stream))
    return chain, freeze, program


def verify_chain(repo: Path, chain: list[str], freeze: dict) -> None:
    raw = git(
        repo, "rev-list", "--first-parent", "--reverse",
        f"{freeze['baseline_sha']}..{freeze['tip']}",
    ).decode("utf-8")
    actual = [freeze["baseline_sha"]] + raw.split()
    if actual != chain:
        raise ValueError("first-parent chain does not match git history")


def sample_commits(
    records: list[dict[str, object]],
    seed: int,
    n: int = 10,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    candidates = [record for record in records if record["S"]]
    rng = random.Random(seed)
    chosen: dict[int, str] = {}

    migration = next((r for r in candidates if r["sha"] == _MIGRATION_SHA), None)
    if migration is not None:
        chosen[migration["seq"]] = "migration"
    tail = max(candidates, key=lambda r: r["seq"]) if candidates else None
    if tail is not None and tail["seq"] not in chosen and len(chosen) < n:
        chosen[tail["seq"]] = "tail"

    buckets: dict[str, list[dict[str, object]]] = {
        "sync": [], "source_only_merge": [], "source_only_nonmerge": [],
    }
    for record in candidates:
        if record["seq"] in chosen:
            continue
        if record["T"]:
            buckets["sync"].append(record)
        elif record["is_merge"]:
            buckets["source_only_merge"].append(record)
        else:
            buckets["source_only_nonmerge"].append(record)
    for bucket in buckets.values():
        bucket.sort(key=lambda r: r["seq"])
        rng.shuffle(bucket)

    order = ("sync", "source_only_merge", "source_only_nonmerge")
    target = min(n, len(candidates))
    while len(chosen) < target:
        progressed = False
        for name in order:
            if buckets[name] and len(chosen) < target:
                record = buckets[name].pop()
                chosen[record["seq"]] = name
                progressed = True
        if not progressed:
            break

    picked = sorted(chosen.items())
    return [dict(next(r for r in records if r["seq"] == seq), stratum=stratum)
            for seq, stratum in picked], {
        "seed": seed, "counts": Counter(chosen.values()), "source_candidates": len(candidates),
    }


def _value(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(int(value))
    return str(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Independent audit of frozen study bundles")
    parser.add_argument("--repo", default="repos/requests")
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--out", default="experiments/cochange/audit-m3.csv")
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--n", type=int, default=10)
    parser.add_argument("--merge", action="store_true",
                        help="keep rows of other repositories in --out and replace this repo_id")
    args = parser.parse_args(argv)

    repo = Path(args.repo)
    baseline = Path(args.baseline)
    chain, freeze, program_rows = read_baseline(baseline)
    rules = load_rules(baseline, freeze["repo_id"])
    verify_chain(repo, chain, freeze)

    parents: dict[str, list[str]] = {}
    for sha in chain:
        text = git(repo, "show", "-s", "--format=%P", sha).decode("utf-8").strip()
        parents[sha] = text.split() if text else []

    changes: dict[int, list[FileChange]] = {
        seq: parse_changes(repo, chain[seq - 1], chain[seq], rules)
        for seq in range(1, len(chain))
    }
    cache = RepoCache(repo)
    records: list[dict[str, object]] = []
    for seq in range(1, len(chain)):
        flags = change_flags(changes[seq])
        record = {
            "run_id": freeze["run_id"],
            "repo_id": freeze["repo_id"],
            "seq": seq,
            "sha": chain[seq],
            "is_merge": len(parents[chain[seq]]) > 1,
            **flags,
        }
        record["lag3"] = independent_lag3(seq, record, changes, chain, cache, rules)
        records.append(record)

    sample, sample_meta = sample_commits(records, args.seed, args.n)
    program_by_seq = {int(row["seq"]): row for row in program_rows}

    independent_sync_num = sum(1 for r in records if r["S"] and r["T"])
    independent_sync_den = sum(1 for r in records if r["S"])
    independent_lag3_num = sum(1 for r in records if r["lag3"]["status"] == "hit")
    independent_lag3_den = sum(
        1 for r in records if r["lag3"]["status"] in {"hit", "miss"}
    )
    program_sync_num = sum(int(row["sync_num"]) for row in program_rows)
    program_sync_den = sum(int(row["sync_den"]) for row in program_rows)
    program_lag3_num = sum(int(row["lag3_num"]) for row in program_rows)
    program_lag3_den = sum(int(row["lag3_den"]) for row in program_rows)

    out_rows: list[dict[str, object]] = []
    mismatches = 0
    for record in sample:
        program = program_by_seq[record["seq"]]
        lag = record["lag3"]
        pair = lag["pair"]
        independent_values = {
            "S": int(bool(record["S"])),
            "T": int(bool(record["T"])),
            "is_merge": int(bool(record["is_merge"])),
            "lag3_status": lag["status"],
            "lag3_distance": lag["distance"],
            "lag3_match_sha": lag["match_sha"],
            "lag3_mapping_source": pair[0] if pair else None,
            "matched_module": pair[1] if pair else None,
            "source_path": pair[2] if pair else None,
            "test_path": pair[3] if pair else None,
            "lag3_num": int(lag["status"] == "hit"),
            "lag3_den": int(lag["status"] in {"hit", "miss"}),
        }
        program_values = {
            "S": int(program["S"]),
            "T": int(program["T"]),
            "is_merge": int(program["is_merge"]),
            "lag3_status": program["lag3_status"],
            "lag3_distance": int(program["lag3_distance"]) if program["lag3_distance"] else None,
            "lag3_match_sha": program["lag3_match_sha"] or None,
            "lag3_mapping_source": program["lag3_mapping_source"] or None,
            "matched_module": program["matched_module"] or None,
            "source_path": program["source_path"] or None,
            "test_path": program["test_path"] or None,
            "lag3_num": int(program["lag3_num"]),
            "lag3_den": int(program["lag3_den"]),
        }
        differences = [
            f"{key}: program={program_values[key]!r} independent={independent_values[key]!r}"
            for key in program_values
            if program_values[key] != independent_values[key]
        ]
        verified = "match" if not differences else "mismatch"
        mismatches += bool(differences)
        out_rows.append(
            {
                "run_id": program["run_id"],
                "repo_id": freeze["repo_id"],
                "seq": record["seq"],
                "sha": record["sha"],
                "month": program["month"],
                "is_merge": _value(program_values["is_merge"]),
                "stratum": record["stratum"],
                "program_S": _value(program_values["S"]),
                "program_T": _value(program_values["T"]),
                "independent_S": _value(independent_values["S"]),
                "independent_T": _value(independent_values["T"]),
                "program_lag3_status": _value(program_values["lag3_status"]),
                "independent_lag3_status": _value(independent_values["lag3_status"]),
                "program_distance": _value(program_values["lag3_distance"]),
                "independent_distance": _value(independent_values["lag3_distance"]),
                "program_match_sha": _value(program_values["lag3_match_sha"]),
                "independent_match_sha": _value(independent_values["lag3_match_sha"]),
                "program_mapping_source": _value(program_values["lag3_mapping_source"]),
                "independent_mapping_source": _value(independent_values["lag3_mapping_source"]),
                "program_module": _value(program_values["matched_module"]),
                "independent_module": _value(independent_values["matched_module"]),
                "program_source_path": _value(program_values["source_path"]),
                "independent_source_path": _value(independent_values["source_path"]),
                "program_test_path": _value(program_values["test_path"]),
                "independent_test_path": _value(independent_values["test_path"]),
                "verified": verified,
                "note": " + ".join(differences),
            }
        )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows_to_write = list(out_rows)
    if args.merge and out_path.exists():
        with out_path.open(encoding="utf-8", newline="") as stream:
            existing = list(csv.DictReader(stream))
        existing = [
            row for row in existing
            if row.get("repo_id") != str(freeze["repo_id"])
        ]
        rows_to_write = existing + rows_to_write
    repo_order = {"requests": 0, "flask": 1, "click": 2}
    rows_to_write.sort(
        key=lambda row: (
            repo_order.get(str(row.get("repo_id")), 99),
            int(row["seq"]),
        )
    )
    with out_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(AUDIT_COLUMNS))
        writer.writeheader()
        writer.writerows(rows_to_write)

    print(f"repo: {freeze['repo_id']}")
    print(f"chain: {len(chain)} commits (baseline + {len(chain) - 1} changes), verified against git")
    print(f"sample: seed={args.seed}, n={len(out_rows)}, strata={dict(sample_meta['counts'])}, source_candidates={sample_meta['source_candidates']}")
    print(f"independent rates: sync={independent_sync_num}/{independent_sync_den}, lag3={independent_lag3_num}/{independent_lag3_den}")
    print(f"program rates:     sync={program_sync_num}/{program_sync_den}, lag3={program_lag3_num}/{program_lag3_den}")
    print(f"sampled rows: {len(out_rows)}, matched={len(out_rows) - mismatches}, mismatched={mismatches}")
    for row in out_rows:
        if row["verified"] != "match":
            print(f"  MISMATCH seq={row['seq']} sha={row['sha']}: {row['note']}")
    return 0 if (mismatches == 0 and
                 (independent_sync_num, independent_sync_den, independent_lag3_num, independent_lag3_den)
                 == (program_sync_num, program_sync_den, program_lag3_num, program_lag3_den)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
