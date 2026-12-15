"""M1 exact tracking within a file. The caller supplies active intervals and S/T."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from repolens.analysis.smells import DEFAULTS, interval_hits
from repolens.contracts import (
    ChangeFacts, ChangeSet, CloseFile, CloseFunction, Diagnostic, FileChange,
    FunctionDef, FunctionEvent, FunctionRef, OpenFile, OpenFunction,
    ParsedBlob, RevisionDelta,
)


@dataclass(frozen=True)
class Previous:
    """Active interval starts for this run, before the current revision."""

    files: Mapping[str, int] = field(default_factory=dict)
    functions: Mapping[FunctionRef, tuple[str, int]] = field(default_factory=dict)


@dataclass(frozen=True)
class _Link:
    old: FunctionDef | None
    new: FunctionDef | None
    method: str
    candidates: int = 0


def _group(defs, attribute):
    groups = defaultdict(list)
    for fn in defs:
        groups[getattr(fn, attribute)].append(fn)
    return groups


def _unpaired(left, right, method):
    # Two one-sided records cannot be mistaken for an accepted edge.
    for fn in left:
        yield _Link(fn, None, method, len(right))
    for fn in right:
        yield _Link(None, fn, method, len(left))


def _match(old, new):
    if any(blob is not None and blob.status != "ok" for blob in (old, new)):
        left = old.definitions if old and old.status == "ok" else ()
        right = new.definitions if new and new.status == "ok" else ()
        yield from _unpaired(left, right, "gap")
        return

    before = _group(old.definitions if old else (), "qualified_name")
    after = _group(new.definitions if new else (), "qualified_name")
    pending_old, pending_new = [], []
    for name in sorted(before.keys() | after.keys()):
        a, b = before[name], after[name]
        if len(a) > 1 or len(b) > 1:
            yield from _unpaired(a, b, "ambiguous")
        elif a and b:
            yield _Link(a[0], b[0], "qualified_name", 1)
        else:
            pending_old.extend(a)
            pending_new.extend(b)

    before = _group(pending_old, "struct_hash")
    after = _group(pending_new, "struct_hash")
    for digest in sorted(before.keys() | after.keys()):
        a, b = before[digest], after[digest]
        if not a or not b:
            yield from _unpaired(a, b, "deleted" if a else "added")
        elif len(a) == len(b) == 1 and all(
            getattr(fn, "rename_eligible", False) for fn in (a[0], b[0])
        ):
            yield _Link(a[0], b[0], "struct_hash", 1)
        else:
            yield from _unpaired(a, b, "ambiguous")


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

    for file in changes.files:
        old = _input(old_defs, file.old_path, file.old_oid, file.old_role)
        new = _input(new_defs, file.new_path, file.new_oid, file.new_role)
        if old and new and old.parser_key != new.parser_key:
            raise ValueError("parser versions differ")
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

        for link in _match(old, new):
            a, b = link.old, link.new
            old_ref = new_ref = None
            identity = None
            number = len(events) + 1
            if a:
                old_ref = FunctionRef(file.old_path, old.blob_oid, old.parser_key, a.local_key)
                identity, start = previous.functions[old_ref]
                closes.append(CloseFunction(identity, start))
            if b:
                new_ref = FunctionRef(file.new_path, new.blob_oid, new.parser_key, b.local_key)
                if identity is None:
                    identity = f"F{seq}.{number}"
                opens.append(OpenFunction(identity, new_ref, file.new_role, link.method))
                if file.new_role == 'source':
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
                test_changed |= bool((a and file.old_role == "test" and a.test_candidate)
                                     or (b and file.new_role == "test" and b.test_candidate))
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
