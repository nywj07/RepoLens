"""Exact tracking across an entire revision. The caller supplies active intervals and S/T."""

from .events import Entry, RevisionIndex
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from repolens.analysis.smells import DEFAULTS, interval_hits
from repolens.contracts import (
    ChangeFacts, ChangeSet, CloseFile, CloseFunction, Diagnostic, FileChange,
    FunctionEvent, FunctionRef, OpenFile, OpenFunction,
    ParsedBlob, RevisionDelta,
)


@dataclass(frozen=True)
class Previous:
    """Active interval starts for this run, before the current revision."""

    files: Mapping[str, int] = field(default_factory=dict)
    functions: Mapping[FunctionRef, tuple[str, int]] = field(default_factory=dict)


@dataclass(frozen=True)
class _Link:
    old: Entry | None
    new: Entry | None
    method: str
    candidates: int = 0


def _unpaired(left, right, method):
    # Two one-sided records cannot be mistaken for an accepted edge.
    for fn in left:
        yield _Link(fn, None, method, len(right))
    for fn in right:
        yield _Link(None, fn, method, len(left))


def _match(index):
    before, after = index.old, index.new
    left, right = set(before.entries), set(after.entries)
    for side, pending, old in ((before, left, True), (after, right, False)):
        for entry in side.entries.values():
            if entry.gap:
                pending.remove(entry.ref)
                yield _Link(entry if old else None, None if old else entry, "gap")

    groups = {(index.paths.get(path), name) for path, name in before.names if path in index.paths}
    groups.update(after.names)
    reverse = {new: old for old, new in index.paths.items()}
    for path, name in sorted(groups):
        a = before.names.get((reverse.get(path), name), ())
        b = after.names.get((path, name), ())
        if len(a) == len(b) == 1:
            yield _Link(a[0], b[0], "qualified_name", 1)
        elif len(a) > 1 or len(b) > 1:
            yield from _unpaired(a, b, "ambiguous")
        else:
            continue
        left.difference_update(e.ref for e in a)
        right.difference_update(e.ref for e in b)

    for (path, _), items in before.names.items():
        if path not in index.paths and len(items) > 1:
            yield from _unpaired(items, (), "ambiguous")
            left.difference_update(e.ref for e in items)

    for digest in sorted(before.structure.keys() | after.structure.keys()):
        a = [e for e in before.structure[digest] if e.ref in left]
        b = [e for e in after.structure[digest] if e.ref in right]
        if not a or not b:
            yield from _unpaired(a, b, "deleted" if a else "added")
        elif len(a) == len(b) == 1 and all(
            getattr(e.fn, "rename_eligible", False) for e in (a[0], b[0])
        ):
            yield _Link(a[0], b[0], "struct_hash", 1)
        else:
            yield from _unpaired(a, b, "ambiguous")


def _order(link):
    entry = link.old or link.new
    return entry.ref.path, entry.ref.local_key, link.old is None


def _input(parsed, path, oid, role):
    if role not in ("source", "test", "support"):
        return None
    blob = parsed.get(path)
    if blob is None or blob.blob_oid != oid:
        raise ValueError(f"missing or mismatched parsed blob for {path}")
    return blob


def _churn(files: tuple[FileChange, ...]) -> int | None:
    churn = 0
    for f in files:
        if f.mode_only or "source" not in (f.old_role, f.new_role):
            continue
        if f.added is None or f.deleted is None:
            return None
        churn += f.added + f.deleted
    return churn


def track(previous: Previous, changes: ChangeSet,
          old_defs: Mapping[str, ParsedBlob], new_defs: Mapping[str, ParsedBlob],
          *, thresholds=DEFAULTS, classification: tuple[bool, bool] | None = None) -> RevisionDelta:
    """Return an atomic delta without mutating previous. Input maps use Git paths.

    Baseline has no classification. Non-baseline S/T come from the caller.
    A recovered or ambiguous definition starts a fresh, unlinked interval.
    """
    rev = changes.revision
    if rev.is_baseline != (classification is None):
        raise ValueError("classification is required only for non-baseline revisions")
    seq = rev.seq
    opens, closes, events, diagnostics = [], [], [], []
    hits = []
    parsed = {}
    incomplete = set()
    unknown = set()
    source_changed = test_changed = False

    index = RevisionIndex()
    for file in changes.files:
        old = _input(old_defs, file.old_path, file.old_oid, file.old_role)
        new = _input(new_defs, file.new_path, file.new_oid, file.new_role)
        index.collect(file, old, new, previous)
        if file.old_path is not None:
            closes.append(CloseFile(file.old_path, previous.files[file.old_path]))
        if file.new_path is not None:
            opens.append(OpenFile(file.new_path, file.new_role, file.new_oid,
                                  new.parser_key if new else None))
        roles = {file.old_role, file.new_role}
        for blob, path in ((old, file.old_path), (new, file.new_path)):
            if blob is None:
                continue
            parsed[blob.blob_oid, blob.parser_key] = blob
            diagnostics.extend(replace(d, seq=seq, path=path) for d in blob.diagnostics)
            if blob.status != "ok":
                incomplete.update(roles)
                unknown.update(roles)
                diagnostics.append(Diagnostic("tracking", "gap", "unparsed revision",
                                              True, path, seq))

    links = sorted(_match(index), key=_order)
    for side in ("old", "new"):
        refs = [getattr(link, side).ref for link in links if getattr(link, side)]
        if len(refs) != len(set(refs)) or set(refs) != set(getattr(index, side).entries):
            raise ValueError("non-unique or incomplete revision mapping")
    for link in links:
        a, b = link.old and link.old.fn, link.new and link.new.fn
        old_ref, new_ref = link.old and link.old.ref, link.new and link.new.ref
        roles = {e.role for e in (link.old, link.new) if e}
        identity = None
        number = len(events) + 1
        if a:
            identity, start = link.old.previous
            closes.append(CloseFunction(identity, start))
        if b:
            if identity is None:
                identity = f"F{seq}.{number}"
            opens.append(OpenFunction(identity, new_ref, link.new.role, link.method))
            if link.new.role == 'source':
                hits.extend(interval_hits(identity, b, thresholds))
        flags = []
        structural = None
        if a and b:
            structural = a.struct_hash != b.struct_hash
            if a.qualified_name != b.qualified_name:
                flags.append("name_changed")
            if old_ref.path != new_ref.path:
                flags.append("path_changed")
            if a.doc_hash != b.doc_hash:
                flags.append("doc_changed")
            if structural:
                flags.append("structural_change")
                source_changed |= "source" in roles
        else:
            flags.append(link.method)
        if link.method == "ambiguous":
            unknown.update(roles)
            ref = old_ref or new_ref
            diagnostics.append(Diagnostic("tracking", "ambiguous",
                                          f"{ref.local_key}: {link.candidates} candidates",
                                          True, ref.path, seq))
        if link.method in ("added", "deleted") or structural:
            test_changed |= bool((a and link.old.role == "test" and a.test_candidate)
                                 or (b and link.new.role == "test" and b.test_candidate))
        events.append(FunctionEvent(seq, number, identity, old_ref, new_ref,
                                    tuple(flags), link.method, link.candidates, structural))
    facts = None
    if classification is not None:
        s, t = classification
        facts = ChangeFacts(s, t, _churn(changes.files), not incomplete,
                            None if "source" in unknown else source_changed,
                            None if "test" in unknown else test_changed,
                            rev.parent_count > 1)
    return RevisionDelta(changes, tuple(parsed.values()), tuple(closes), tuple(opens),
                         tuple(events), tuple(hits), facts, tuple(diagnostics))
