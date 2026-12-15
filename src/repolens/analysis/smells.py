"""Strict thresholds on production function intervals."""
from collections.abc import Mapping
from types import MappingProxyType

from repolens.contracts import SmellHit

DEFAULTS = MappingProxyType({"sloc": 50, "params": 5, "depth": 4, "cc": 10})
RULES = (("S01", "sloc"), ("S02", "params"), ("S03", "depth"), ("S04", "cc"))


def smell_hits(metrics, thresholds=DEFAULTS):
    """Return rule, threshold and observation in stable rule order."""
    hits = []
    for rule, field in RULES:
        value = metrics[field] if isinstance(metrics, Mapping) else getattr(metrics, field)
        limit = thresholds[field]
        if value > limit:
            hits.append((rule, limit, value))
    return hits


def interval_hits(lineage_id, fn, thresholds=DEFAULTS):
    # RevisionDelta supplies run_id and start_seq.
    return [SmellHit(lineage_id, *hit) for hit in smell_hits(fn, thresholds)]


def count_hits(hits):
    """Count hits and distinct functions in a single snapshot."""
    functions = set()
    count = 0
    for hit in hits:
        functions.add(hit.lineage_id)
        count += 1
    return count, len(functions)
