"""In-memory B0–C4 ChangeSets for the C01 co-change sample.

The contract fixture is shared with A/B. C reuses it directly so the
statistics code is tested against the same records the tracking code sees.
"""

from repolens.contracts import ChangeSet

from tests.fixtures.contracts.micro import micro_contract

MICRO_RUN_ID = "micro"


def micro_changes() -> list[ChangeSet]:
    """Return B0 followed by C1–C4, ordered by sequence."""
    return micro_contract()
