"""M1 revision ingestion. The caller binds storage to a single run."""

from repolens.analysis.parser import parse_blob
from repolens.contracts import CloseFile, OpenFile
from repolens.tracking.match import Previous, track


def run_pipeline(spec, miner, store, stats) -> str:
    """Ingest a fresh baseline and its first-parent changes in order."""
    run_id = spec["run_id"]
    files, functions, by_id, cache = {}, {}, {}, {}
    parent = None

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
        old = parse_side(changes, "old")
        new = parse_side(changes, "new")
        flags = None if rev.is_baseline else stats.classify(changes)
        delta = track(Previous(files, functions), changes, old, new, classification=flags)
        store.apply_revision(run_id=run_id, delta=delta)
        for item in delta.close_intervals:
            if isinstance(item, CloseFile):
                del files[item.path]
            else:
                del functions[by_id.pop(item.lineage_id)]
        for item in delta.open_intervals:
            if isinstance(item, OpenFile):
                files[item.path] = seq
            else:
                functions[item.ref] = (item.lineage_id, seq)
                by_id[item.lineage_id] = item.ref
        parent = rev.sha

    if parent is None or parent != spec["tip"]:
        raise ValueError("missing baseline or incomplete history")
    return run_id
