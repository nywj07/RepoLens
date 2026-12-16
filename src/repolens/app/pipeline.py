"""Revision ingestion. The caller binds storage to a single run."""

from repolens.analysis.parser import parse_blob
from repolens.analysis.smells import DEFAULTS
from repolens.contracts import ChangeRow, CloseFile, OpenFile, check_contributions
from repolens.tracking.match import Previous, track


class _WindowReader:
    """Expose only committed changes and historical source paths to statistics."""

    def __init__(self, run_id, store):
        self.run_id = run_id
        self.store = store
        self.rows = []

    def changes(self, run_id):
        if run_id != self.run_id:
            raise KeyError(run_id)
        return tuple(self.rows)

    def source_paths_at(self, run_id, seq):
        if run_id != self.run_id:
            raise KeyError(run_id)
        return self.store.source_paths_at(run_id, seq)


def _finish_window(reader, stats, repo, rules=None):
    run_id = reader.run_id
    options = {} if rules is None else {"rules": rules}
    spec = stats.CochangeSpec(run_id=run_id, repo=repo, **options)
    rows = list(stats.cochange_rows(reader, spec))
    expected = [(r.changes.revision.seq, r.changes.revision.sha) for r in reader.rows]
    if [(r["seq"], r["sha"]) for r in rows] != expected or any(
        r["run_id"] != run_id for r in rows
    ):
        raise ValueError("window result does not match committed revisions")
    check_contributions(rows)
    if rules is not None:
        from .bundle import check_columns
        check_columns(rows)
    reader.store.save_lag(run_id=run_id, rows=rows)


def run_pipeline(spec, miner, store, stats, *, study=None) -> str:
    """Rebuild tracking state on replay, writing only after the checkpoint."""
    run_id = spec["run_id"]
    files, functions, by_id, cache = {}, {}, {}, {}
    reader = _WindowReader(run_id, store)
    parent = None
    checkpoint = study.checkpoint if study else -1
    active = {}
    chain = []
    start, end = spec.get("start_utc"), spec.get("end_utc")
    if (start is None) != (end is None) or (start is not None and start >= end):
        raise ValueError("invalid study window")

    def parse_side(changes, side):
        parsed = {}
        for change in changes.files:
            if getattr(change, side + "_role") in ("source", "test", "support"):
                path = getattr(change, side + "_path")
                oid = getattr(change, side + "_oid")
                parsed[path] = parse_blob(miner.read_blob(oid), cache=cache)
        return parsed

    for seq, changes in enumerate(miner.iter_changes(spec)):
        rev = changes.revision
        if rev.run_id != run_id or rev.seq != seq or rev.is_baseline != (seq == 0):
            raise ValueError("unexpected run or sequence")
        if seq and rev.first_parent != parent:
            raise ValueError("broken first-parent chain")
        if not seq and rev.sha != spec["baseline_sha"]:
            raise ValueError("unexpected baseline")
        if start is not None:
            bucket = rev.bucket_time.timestamp()
            baseline_ok = bucket < (end if spec.get("limit") else start)
            if not (baseline_ok if rev.is_baseline else start <= bucket < end):
                raise ValueError("revision outside study window")
        if study and seq:
            study.flush_before(rev.bucket_time, seq - 1, active)
        chain.append(rev.sha)
        old = parse_side(changes, "old")
        new = parse_side(changes, "new")
        flags = None if rev.is_baseline else stats.classify(changes)
        delta = track(Previous(files, functions), changes, old, new, classification=flags,
                      thresholds=study.config["thresholds"] if study else DEFAULTS)
        if seq > checkpoint:
            store.apply_revision(run_id=run_id, delta=delta)
        elif study.store.revision_sha(run_id, seq) != rev.sha:
            raise ValueError("resume revision mismatch")
        for item in delta.close_intervals:
            if isinstance(item, CloseFile):
                del files[item.path]
                active.pop(item.path, None)
            else:
                del functions[by_id.pop(item.lineage_id)]
        for item in delta.open_intervals:
            if isinstance(item, OpenFile):
                files[item.path] = seq
                if study and item.role == "source":
                    active[item.path] = new[item.path]
            else:
                functions[item.ref] = (item.lineage_id, seq)
                by_id[item.lineage_id] = item.ref
        if not rev.is_baseline:
            reader.rows.append(ChangeRow(changes, delta.change_facts))
        parent = rev.sha

    if parent is None or parent != spec["tip"]:
        raise ValueError("missing baseline or incomplete history")
    if study:
        study.finish_history(chain, active)
    _finish_window(reader, stats, spec['repo_id'], study.rules if study else None)
    return run_id
