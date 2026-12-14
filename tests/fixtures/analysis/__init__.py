"""Independent source pairs and hand-written fingerprint expectations for A02."""

from dataclasses import dataclass
import hashlib
from pathlib import Path

from repolens.contracts import BlobInput


def as_blob(raw: bytes) -> BlobInput:
    header = b"blob %d\0" % len(raw)
    return BlobInput("sha1", hashlib.sha1(header + raw).hexdigest(), raw)


@dataclass(frozen=True)
class SourcePair:
    before: BlobInput
    after: BlobInput
    content_changed: bool
    structure_changed: bool
    doc_changed: bool = False


SPACING = SourcePair(
    as_blob(b"def area(x):\n    return x * x\n"),
    as_blob(b"def area(x):\n    return x*x\n"),
    content_changed=False, structure_changed=False,
)
DOCSTRING = SourcePair(
    as_blob(b'def echo(x):\n    """Old note."""\n    return x\n'),
    as_blob(b'def echo(x):\n    """New note."""\n    return x\n'),
    content_changed=False, structure_changed=False, doc_changed=True,
)
RENAME = SourcePair(
    as_blob(b"def total(price, count):\n    return price * count\n"),
    as_blob(b"def subtotal(price, count):\n    return price * count\n"),
    content_changed=True, structure_changed=False,
)
CONSTANT = SourcePair(
    as_blob(b"def scale(x):\n    return x * 2\n"),
    as_blob(b"def scale(x):\n    return x * 3\n"),
    content_changed=True, structure_changed=True,
)
# Expectations on this pair refer to outer. The inner function is scored separately.
NESTED = SourcePair(
    as_blob(b"def outer(x):\n    def inner(y):\n        return y + 1\n    return inner(x)\n"),
    as_blob(b"def outer(x):\n    def inner(y):\n        return y - 1\n    return inner(x)\n"),
    content_changed=False, structure_changed=False,
)
INNER_CONTENT_CHANGED = True
INNER_STRUCTURE_CHANGED = True


def broken_blob() -> BlobInput:
    return as_blob(Path(__file__).with_name("broken.py.txt").read_bytes())
