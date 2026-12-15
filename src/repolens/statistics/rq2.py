"""Quarter-start cohorts and subsequent distinct first-parent modifications."""
from bisect import bisect_left
from dataclasses import dataclass
from datetime import datetime, UTC
from pathlib import PurePosixPath


@dataclass(frozen=True)
class QuarterSpec:
    run_id: str
    repo_id: str
    start: datetime
    end: datetime
    min_parse_rate: float = .95


@dataclass(frozen=True)
class QuarterRow:
    run_id: str
    repo_id: str
    quarter: str
    lineage_id: str
    start_cc: int | None
    start_sloc: int | None
    module: str | None
    path: str | None
    sequences: tuple[int, ...]
    included: bool
    reason: str | None
    complete: bool = True

    @property
    def modifications(self):
        return len(self.sequences) if self.start_cc is not None else None


def _quarter(reader, spec, label, first, end):
    snapshot = reader.snapshot_inputs(spec.run_id, first - 1)
    files = [f for f in snapshot.files if f.role == "source"]
    valid = {f.path for f in files if f.status == "ok"}
    complete = bool(files) and len(valid) / len(files) >= spec.min_parse_rate
    cohort = {f.lineage_id: f for f in snapshot.functions
              if f.role == "source" and f.path in valid}
    seen = {key: set() for key in cohort}
    excluded, added = {}, {}
    path_seq, paths = None, set()
    for event in reader.events(spec.run_id, first, end):
        if not first <= event.seq < end:
            raise ValueError("event outside requested quarter")
        key = event.lineage_id
        if key not in cohort:
            if key and event.match_method == "added" and event.new_ref:
                if path_seq != event.seq:
                    paths = set(reader.source_paths_at(spec.run_id, event.seq))
                    path_seq = event.seq
                if event.new_ref.path in paths:
                    added[key] = event.new_ref.path
            continue
        if key in excluded:
            continue
        if event.match_method in ("gap", "deleted", "ambiguous"):
            excluded[key] = event.match_method
        elif event.structural_change is True:
            seen[key].add(event.seq)
        elif event.structural_change is None:
            excluded[key] = "incomplete"
    for key, fn in sorted(cohort.items()):
        reason = excluded.get(key) if complete else "start_quality"
        module = ".".join(PurePosixPath(fn.path).with_suffix("").parts)
        yield QuarterRow(spec.run_id, spec.repo_id, label, key, fn.definition.cc,
                         fn.definition.sloc, module, fn.path, tuple(sorted(seen[key])),
                         reason is None, reason, complete and reason != "incomplete")
    for key, path in sorted(added.items()):
        yield QuarterRow(spec.run_id, spec.repo_id, label, key, None, None, None,
                         path, (), False, "added", complete)


def rows(reader, spec):
    for boundary in (spec.start, spec.end):
        if boundary.tzinfo is None or boundary != datetime(
                boundary.year, boundary.month, 1, tzinfo=UTC) or boundary.month not in (1,4,7,10):
            raise ValueError("expected UTC quarter boundaries")
    if spec.start >= spec.end or not 0 <= spec.min_parse_rate <= 1:
        raise ValueError("invalid quarter range or quality limit")
    times = []
    for i, change in enumerate(reader.changes(spec.run_id), 1):
        rev = change.changes.revision
        if rev.seq != i or rev.run_id != spec.run_id or (times and rev.bucket_time < times[-1]):
            raise ValueError("incomplete or unordered first-parent stream")
        times.append(rev.bucket_time)
    result = []
    start = spec.start
    while start < spec.end:
        end = datetime(start.year + (start.month == 10), (start.month + 2) % 12 + 1, 1, tzinfo=UTC)
        label = f"{start.year}Q{(start.month-1)//3+1}"
        result.extend(_quarter(reader, spec, label, bisect_left(times, start) + 1,
                               bisect_left(times, end) + 1))
        start = end
    return result


@dataclass(frozen=True)
class CorrelationRow:
    run_id: str
    repo_id: str
    quarter: str
    stratum: str
    n: int
    rho: float | None
    reason: str | None
    exclusions: dict[str, int]


def estimate(pairs, complete=True):
    from scipy.stats import spearmanr
    n = len(pairs)
    if not complete or any(x is None or y is None for x, y in pairs):
        return n, None, "incomplete"
    if n < 30:
        return n, None, "n_lt_30"
    x, y = zip(*pairs)
    if len(set(x)) == 1 or len(set(y)) == 1:
        return n, None, "constant"
    return n, float(spearmanr(x, y, nan_policy="raise").statistic), None


def summary(rows):
    """Report each run independently, including empty length strata."""
    from collections import Counter, defaultdict
    groups = defaultdict(list)
    for row in rows:
        groups[row.run_id, row.repo_id, row.quarter].append(row)
    result = []
    for key, cohort in sorted(groups.items()):
        if len({r.lineage_id for r in cohort}) != len(cohort):
            raise ValueError("duplicate quarterly identity")
        strata = {"all": cohort, "1-10": [], "11-30": [], "31-60": [], "61+": []}
        for row in cohort:
            n = row.start_sloc
            if n is not None:
                label = "1-10" if n <= 10 else "11-30" if n <= 30 else "31-60" if n <= 60 else "61+"
                strata[label].append(row)
        quality = not any(r.reason == "start_quality" for r in cohort)
        for label, group in strata.items():
            complete = quality and all(r.complete for r in group)
            excluded = Counter(r.reason for r in group if not r.included)
            pairs = [(r.start_cc, r.modifications) for r in group if r.included]
            result.append(CorrelationRow(*key, label, *estimate(pairs, complete), dict(excluded)))
    return result
