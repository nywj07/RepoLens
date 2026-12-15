"""Shared records. UTC datetimes and Git-relative paths stay independent of SQL."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import re
from typing import Literal, get_args


ChangeKind = Literal["A", "D", "M", "R", "T"]
FileRole = Literal["source", "test", "support", "other", "excluded"]
ObjectFormat = Literal["sha1", "sha256"]


def _oid(value: str, length: int | None = None) -> None:
    if not isinstance(value, str) or len(value) not in (40, 64) or (
        length is not None and len(value) != length
    ) or not re.fullmatch(r"[0-9a-fA-F]+", value):
        raise ValueError("expected a full Git object ID")


def _path(path: str) -> None:
    if (not isinstance(path, str) or "\\" in path or "\0" in path
            or re.match(r"^[A-Za-z]:/", path)
            or any(part in ("", ".", "..") for part in path.split("/"))):
        raise ValueError("expected a Git-relative path")


def _count(name: str, value: int) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


@dataclass(frozen=True)
class Revision:
    """Key (run_id, seq). Only roots lack a first parent. Sequence 0 is the baseline."""

    run_id: str
    seq: int
    sha: str
    first_parent: str | None
    parent_count: int
    committed_at: datetime
    bucket_time: datetime
    is_baseline: bool


@dataclass(frozen=True)
class FileChange:
    """Key (run_id, seq, change_no). A lacks old, D lacks new. Unknown counts are None."""

    change_no: int
    kind: ChangeKind
    old_path: str | None
    new_path: str | None
    old_oid: str | None
    new_oid: str | None
    old_role: FileRole | None
    new_role: FileRole | None
    added: int | None
    deleted: int | None
    rename_score: int | None
    mode_only: bool
    old_mode: str | None = None
    new_mode: str | None = None


@dataclass(frozen=True)
class ChangeSet:
    revision: Revision
    files: tuple[FileChange, ...]

    def __post_init__(self):
        ordered = sorted(self.files, key=lambda f: f.change_no)
        object.__setattr__(self, "files", tuple(ordered))
        validate_change(self)


def validate_change(change: ChangeSet) -> None:
    """Validate one revision. Continuity across revisions belongs to the stream."""
    r = change.revision
    _count("seq", r.seq)
    _count("parent_count", r.parent_count)
    if not r.run_id or r.is_baseline is not (r.seq == 0):
        raise ValueError("invalid run or baseline")
    _oid(r.sha)
    if (r.first_parent is None) != (r.parent_count == 0):
        raise ValueError("first_parent inconsistent with parent_count")
    if r.first_parent is not None:
        _oid(r.first_parent, len(r.sha))
    for stamp in (r.committed_at, r.bucket_time):
        if not isinstance(stamp, datetime) or stamp.utcoffset() != timedelta(0):
            raise ValueError("expected UTC datetime")
    if r.bucket_time < r.committed_at:
        raise ValueError("bucket_time precedes committed_at")

    seen = set()
    for f in change.files:
        _count("change_no", f.change_no)
        if f.change_no in seen:
            raise ValueError("duplicate change_no")
        seen.add(f.change_no)
        if f.kind not in get_args(ChangeKind) or type(f.mode_only) is not bool:
            raise ValueError("invalid change kind or mode_only")
        if (f.kind == 'A' and f.old_mode is not None) or (f.kind == 'D' and f.new_mode is not None):
            raise ValueError('absent side cannot have a mode')
        for missing, path, oid, role in (
            (f.kind == "A", f.old_path, f.old_oid, f.old_role),
            (f.kind == "D", f.new_path, f.new_oid, f.new_role),
        ):
            if missing:
                if (path, oid, role) != (None, None, None):
                    raise ValueError("absent side must contain only None")
                continue
            _path(path)
            _oid(oid, len(r.sha))
            if role not in get_args(FileRole):
                raise ValueError("invalid file role")
        for name in ("added", "deleted", "rename_score"):
            value = getattr(f, name)
            if value is not None:
                _count(name, value)
        if f.rename_score is not None and (f.kind != "R" or f.rename_score > 100):
            raise ValueError("rename_score requires R and a percentage")


@dataclass(frozen=True)
class BlobInput:
    object_format: ObjectFormat
    blob_oid: str
    raw: bytes

    def __post_init__(self):
        if self.object_format not in get_args(ObjectFormat) or not isinstance(self.raw, bytes):
            raise ValueError("expected Git object format and raw bytes")
        _oid(self.blob_oid, 40 if self.object_format == "sha1" else 64)


@dataclass(frozen=True)
class FunctionDef:
    """local_key is unique within a parsed blob. No repository path is cached."""

    local_key: str
    qualified_name: str
    occurrence: int
    start_line: int
    end_line: int
    signature: str
    content_hash: str
    struct_hash: str
    cc: int
    depth: int
    sloc: int
    params: int
    test_candidate: bool
    decorators: tuple[str, ...] | None = None
    doc_hash: str | None = None


@dataclass(frozen=True)
class Diagnostic:
    stage: str
    code: str
    reason: str
    affects_stats: bool
    path: str | None = None
    seq: int | None = None


@dataclass(frozen=True)
class ParsedBlob:
    """Cache by input format, blob_oid and parser_key. Unknown SLOC stays None."""

    blob_oid: str
    parser_key: str
    status: str
    file_sloc: int | None
    definitions: tuple[FunctionDef, ...]
    diagnostics: tuple[Diagnostic, ...]

    def __post_init__(self):
        _oid(self.blob_oid)
        if self.file_sloc is not None:
            _count("file_sloc", self.file_sloc)
        defs = sorted(self.definitions, key=lambda d: (d.start_line, d.local_key))
        if len({d.local_key for d in defs}) != len(defs):
            raise ValueError("duplicate local_key")
        object.__setattr__(self, "definitions", tuple(defs))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))


@dataclass(frozen=True)
class CstFeature:
    """Unaligned definitions have no observable CST values."""

    local_key: str
    cst_aligned: bool
    has_docstring: bool | None
    annotated_params: int | None
    has_return_annotation: bool | None
    fully_annotated: bool | None

    def __post_init__(self):
        values = (self.has_docstring, self.annotated_params,
                  self.has_return_annotation, self.fully_annotated)
        if not self.cst_aligned and any(v is not None for v in values):
            raise ValueError("unaligned features must be unknown")
        if self.annotated_params is not None:
            _count("annotated_params", self.annotated_params)


@dataclass(frozen=True)
class FunctionRef:
    path: str
    blob_oid: str
    parser_key: str
    local_key: str

    def __post_init__(self):
        _path(self.path)
        _oid(self.blob_oid)
        if not self.parser_key or not self.local_key:
            raise ValueError('incomplete function reference')


@dataclass(frozen=True)
class FunctionEvent:
    """Key (run_id, seq, event_no). Unresolved identity or change stays None."""

    seq: int
    event_no: int
    lineage_id: str | None
    old_ref: FunctionRef | None
    new_ref: FunctionRef | None
    flags: tuple[str, ...]
    match_method: str
    candidate_count: int
    structural_change: bool | None

    def __post_init__(self):
        _count("event_no", self.event_no)
        _count("candidate_count", self.candidate_count)
        object.__setattr__(self, "flags", tuple(sorted(self.flags)))


@dataclass(frozen=True)
class ChangeFacts:
    """File-level flags are known even when AST-dependent flags are missing."""

    S: bool
    T: bool
    source_churn: int | None
    ast_complete: bool
    structural_change: bool | None
    test_def_changed: bool | None
    is_merge: bool

    def __post_init__(self):
        if self.source_churn is not None:
            _count("source_churn", self.source_churn)
        for flag in (self.S, self.T, self.ast_complete, self.is_merge):
            if type(flag) is not bool:
                raise ValueError("expected a known boolean")
        for flag in (self.structural_change, self.test_def_changed):
            if flag is not None and type(flag) is not bool:
                raise ValueError("expected a boolean or None")


# The enclosing revision supplies run_id and the exclusive end / inclusive start.
@dataclass(frozen=True)
class CloseFile:
    path: str
    start_seq: int


@dataclass(frozen=True)
class CloseFunction:
    lineage_id: str
    start_seq: int


@dataclass(frozen=True)
class OpenFile:
    path: str
    role: FileRole
    blob_oid: str
    parser_key: str | None

    def __post_init__(self):
        _oid(self.blob_oid)
        _path(self.path)
        if self.role not in get_args(FileRole):
            raise ValueError("invalid file role")


@dataclass(frozen=True)
class OpenFunction:
    lineage_id: str
    ref: FunctionRef
    role: FileRole
    match_state: str

    def __post_init__(self):
        if not self.lineage_id or not isinstance(self.ref, FunctionRef):
            raise ValueError("expected a lineage and a function reference")
        if self.role not in get_args(FileRole):
            raise ValueError("invalid function role")


@dataclass(frozen=True)
class SmellHit:
    """Binds to the function interval starting in the enclosing delta."""

    lineage_id: str
    rule_id: str
    threshold: float
    observed: float


@dataclass(frozen=True)
class RevisionDelta:
    """Atomic changes. Close old intervals before opening the new ones."""

    changes: ChangeSet
    parsed_blobs: tuple[ParsedBlob, ...]
    close_intervals: tuple[CloseFile | CloseFunction, ...]
    open_intervals: tuple[OpenFile | OpenFunction, ...]
    events: tuple[FunctionEvent, ...]
    smell_hits: tuple[SmellHit, ...]
    change_facts: ChangeFacts | None
    diagnostics: tuple[Diagnostic, ...]

    def __post_init__(self):
        revision = self.changes.revision
        if revision.is_baseline:
            if self.change_facts is not None:
                raise ValueError("baseline must not carry change_facts")
        elif not isinstance(self.change_facts, ChangeFacts):
            raise ValueError("non-baseline revision requires change_facts")
        elif self.change_facts.is_merge != (revision.parent_count > 1):
            raise ValueError("is_merge inconsistent with parent_count")

        events = sorted(self.events, key=lambda e: e.event_no)
        if any(e.seq != self.changes.revision.seq for e in events):
            raise ValueError("event outside revision")
        if len({e.event_no for e in events}) != len(events):
            raise ValueError("duplicate event_no")
        blobs = sorted(self.parsed_blobs, key=lambda b: (b.blob_oid, b.parser_key))
        object.__setattr__(self, "events", tuple(events))
        object.__setattr__(self, "parsed_blobs", tuple(blobs))
        for name in ("close_intervals", "open_intervals", "smell_hits", "diagnostics"):
            object.__setattr__(self, name, tuple(getattr(self, name)))

        seq = self.changes.revision.seq
        closed = set()
        for item in self.close_intervals:
            if isinstance(item, CloseFile):
                _path(item.path)
                key = ("file", item.path)
            elif isinstance(item, CloseFunction) and item.lineage_id:
                key = ("function", item.lineage_id)
            else:
                raise ValueError("invalid close operation")
            _count("start_seq", item.start_seq)
            if item.start_seq >= seq or key in closed:
                raise ValueError("empty or duplicate interval closure")
            closed.add(key)

        opened = set()
        for item in self.open_intervals:
            if isinstance(item, OpenFile):
                key = ("file", item.path)
            elif isinstance(item, OpenFunction):
                key = ("function", item.lineage_id)
            else:
                raise ValueError("invalid open operation")
            if key in opened:
                raise ValueError("duplicate interval opening")
            opened.add(key)

        hits = set()
        for hit in self.smell_hits:
            key = (hit.lineage_id, hit.rule_id)
            if ("function", hit.lineage_id) not in opened or key in hits:
                raise ValueError("unbound or duplicate smell hit")
            hits.add(key)
