"""In-memory Reader fixtures for C03 monthly and co-change tests."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from repolens.contracts import (
    ChangeFacts, ChangeRow, FunctionDef, SnapshotFile, SnapshotFunction,
    SnapshotInputs,
)

from tests.fixtures.contracts.micro import micro_contract

MICRO_FACTS = (
    ChangeFacts(True, False, 2, True, False, False, False),   # C1
    ChangeFacts(True, True, 2, True, False, True, False),     # C2
    ChangeFacts(True, False, 2, True, True, False, False),    # C3
    ChangeFacts(False, True, 0, True, False, True, False),    # C4
)


def micro_change_rows() -> list[ChangeRow]:
    return [
        ChangeRow(changes, facts)
        for changes, facts in zip(micro_contract()[1:], MICRO_FACTS)
    ]


class MemoryReader:
    """Minimal Reader implementation backed by dictionaries."""

    def __init__(
        self,
        change_rows: Iterable[ChangeRow] = (),
        source_paths: Mapping[int, Iterable[str]] | None = None,
        snapshots: Mapping[int, SnapshotInputs] | None = None,
    ):
        self._change_rows = list(change_rows)
        self._source_paths = {
            seq: tuple(paths) for seq, paths in (source_paths or {}).items()
        }
        self._snapshots = dict(snapshots or {})

    def changes(self, run_id: str) -> list[ChangeRow]:
        return list(self._change_rows)

    def source_paths_at(self, run_id: str, seq: int) -> tuple[str, ...]:
        return self._source_paths.get(seq, ())

    def snapshot_inputs(self, run_id: str, seq: int) -> SnapshotInputs:
        return self._snapshots[seq]

    def events(self, run_id: str, start_seq: int, end_seq: int):
        return []


def micro_reader() -> MemoryReader:
    return MemoryReader(
        micro_change_rows(),
        source_paths={seq: ("src/pkg/calc.py",) for seq in range(1, 5)},
    )


def definition(
    local_key: str,
    *,
    cc: int = 1,
    sloc: int = 1,
    params: int = 0,
    depth: int = 0,
    start_line: int = 1,
) -> FunctionDef:
    return FunctionDef(
        local_key=local_key,
        qualified_name=f"pkg.{local_key}",
        occurrence=0,
        start_line=start_line,
        end_line=start_line + sloc,
        signature=f"def {local_key}()",
        content_hash="c" * 40,
        struct_hash="d" * 40,
        cc=cc,
        depth=depth,
        sloc=sloc,
        params=params,
        test_candidate=False,
    )


def function(
    lineage_id: str,
    path: str,
    definition_row: FunctionDef,
    *,
    cst=None,
    role: str = "source",
) -> SnapshotFunction:
    return SnapshotFunction(
        lineage_id=lineage_id,
        path=path,
        role=role,
        definition=definition_row,
        smell_hits=(),
        cst=cst,
    )


def file_row(
    path: str,
    *,
    role: str = "source",
    sloc: int | None = 10,
    status: str = "ok",
) -> SnapshotFile:
    return SnapshotFile(path=path, role=role, file_sloc=sloc, status=status)
