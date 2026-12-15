"""B0–C4 in memory. Commit IDs are synthetic. Blob IDs use Git SHA-1 framing."""

from datetime import UTC, datetime, timedelta
import hashlib
from typing import NamedTuple

from repolens.contracts import BlobInput, ChangeSet, FileChange, Revision


class ExpectedRow(NamedTuple):
    label: str
    identity: str
    name: str
    cc: int
    structural_change: bool | None
    S: bool | None
    T: bool | None
    lag3_status: str | None
    distance: int | None = None
    match: str | None = None
    source: str | None = None


# Hand-counted answers. B0 initializes state and never contributes to a rate.
EXPECTED = (
    ExpectedRow("B0", "F1", "total", 1, None, None, None, None),
    ExpectedRow("C1", "F1", "total", 1, False, True, False, "hit", 1, "C2", "heuristic"),
    ExpectedRow("C2", "F1", "subtotal", 1, False, True, True, "not_applicable"),
    ExpectedRow("C3", "F1", "subtotal", 2, True, True, False, "censored"),
    ExpectedRow("C4", "F1", "subtotal", 2, False, False, True, "not_applicable"),
)

_SRC = "src/pkg/calc.py"
_TEST = "tests/test_calc.py"
_BASE = b"def total(price, count):\n    return price * count\n"
_STYLE = b"def total(price, count):\n    return price*count  # product\n"
_RENAME = _STYLE.replace(b"total(", b"subtotal(")
_INITIAL_TEST = b"from pkg.calc import total\n\ndef test_product():\n    assert total(2, 3) == 6\n"
_RENAMED_TEST = _INITIAL_TEST.replace(b"total", b"subtotal")


def _negative_case():
    guarded = _RENAME.replace(b"    return", b"    if count < 0:\n        return 0\n    return")
    negative_test = _RENAMED_TEST + b"\ndef test_negative_count():\n    assert subtotal(2, -1) == 0\n"
    return guarded, negative_test


# Each entry lists the path, new contents, added lines and removed lines.
def _batches():
    guarded, negative_test = _negative_case()
    return (
        ((_SRC, _BASE, 2, 0), (_TEST, _INITIAL_TEST, 4, 0)),
        ((_SRC, _STYLE, 1, 1),),
        ((_SRC, _RENAME, 1, 1), (_TEST, _RENAMED_TEST, 2, 2)),
        ((_SRC, guarded, 2, 0),),
        ((_TEST, negative_test, 3, 0),),
    )


def _blob(raw: bytes) -> BlobInput:
    oid = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    return BlobInput("sha1", oid, raw)


def micro_blobs() -> dict[str, BlobInput]:
    """Resolve both old and new OIDs without opening a working tree."""
    blobs = (_blob(raw) for batch in _batches() for _, raw, _, _ in batch)
    return {blob.blob_oid: blob for blob in blobs}


def micro_contract() -> list[ChangeSet]:
    """Build new records without consulting the expected answers."""
    result = []
    active = {}
    parent = None
    for seq, batch in enumerate(_batches()):
        timestamp = datetime(2022, 12, 31, tzinfo=UTC) + timedelta(days=seq)
        sha = hashlib.sha1(f"micro-revision-{seq}".encode()).hexdigest()
        revision = Revision("micro", seq, sha, parent, int(seq != 0),
                            timestamp, timestamp, seq == 0)
        files = []
        for number, (path, raw, added, deleted) in enumerate(batch, start=1):
            old = active.get(path)
            role = "source" if path == _SRC else "test"
            active[path] = _blob(raw).blob_oid
            files.append(FileChange(
                change_no=number, kind="M" if old else "A",
                old_path=path if old else None, new_path=path,
                old_oid=old, new_oid=active[path],
                old_role=role if old else None, new_role=role,
                added=added, deleted=deleted, rename_score=None, mode_only=False,
            ))
        result.append(ChangeSet(revision, tuple(files)))
        parent = sha
    return result
