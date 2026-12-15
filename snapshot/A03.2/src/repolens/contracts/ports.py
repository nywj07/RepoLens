"""Structural interfaces. Implementations are injected by the application."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Protocol

from .models import (
    BlobInput, ChangeFacts, ChangeSet, CstFeature, FileRole, FunctionDef,
    FunctionEvent, SmellHit,
)


@dataclass(frozen=True)
class ChangeRow:
    changes: ChangeSet
    facts: ChangeFacts

    def __post_init__(self):
        if self.changes.revision.is_baseline or not isinstance(self.facts, ChangeFacts):
            raise ValueError("changes() requires a non-baseline row with facts")


@dataclass(frozen=True)
class SnapshotFile:
    path: str
    role: FileRole
    file_sloc: int | None
    status: str


@dataclass(frozen=True)
class SnapshotFunction:
    lineage_id: str
    path: str
    role: FileRole
    definition: FunctionDef
    smell_hits: tuple[SmellHit, ...]
    cst: CstFeature | None

    def __post_init__(self):
        if self.cst is not None and self.cst.local_key != self.definition.local_key:
            raise ValueError("CST key mismatch")
        if any(hit.lineage_id != self.lineage_id for hit in self.smell_hits):
            raise ValueError("smell lineage mismatch")


@dataclass(frozen=True)
class SnapshotInputs:
    """Count file size once even if a file contains many functions."""

    files: tuple[SnapshotFile, ...]
    functions: tuple[SnapshotFunction, ...]

    def __post_init__(self):
        files = sorted(self.files, key=lambda row: row.path)
        functions = sorted(self.functions, key=lambda row: (row.path, row.definition.local_key))
        if len({f.path for f in files}) != len(files):
            raise ValueError("duplicate file path")
        if len({f.lineage_id for f in functions}) != len(functions):
            raise ValueError("duplicate active lineage")
        object.__setattr__(self, "files", tuple(files))
        object.__setattr__(self, "functions", tuple(functions))


class Miner[Spec](Protocol):
    def iter_changes(self, spec: Spec) -> Iterator[ChangeSet]:
        """Yield the baseline first, then consecutive first-parent revisions."""
        ...

    def read_blob(self, oid: str) -> BlobInput: ...


class Reader(Protocol):
    """Read one run. Return rows in sequence, path and local-key order."""

    def changes(self, run_id: str) -> Iterable[ChangeRow]: ...

    def source_paths_at(self, run_id: str, seq: int) -> Iterable[str]: ...

    def snapshot_inputs(self, run_id: str, seq: int) -> SnapshotInputs: ...

    def events(self, run_id: str, start_seq: int, end_seq: int) -> Iterable[FunctionEvent]:
        """Read [start_seq, end_seq) ordered by (seq, event_no)."""
        ...
