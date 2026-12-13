"""Synthetic Git records for a file added and then deleted unchanged."""

from datetime import UTC, datetime


def add_then_delete():
    """Return fresh field dictionaries for two Revision/FileChange pairs."""
    first = datetime(2023, 1, 1, tzinfo=UTC)
    second = datetime(2023, 1, 2, tzinfo=UTC)
    addition = {
        "run_id": "add-delete", "seq": 1, "sha": "1" * 40,
        "first_parent": "0a" * 20, "parent_count": 1,
        "committed_at": first, "bucket_time": first, "is_baseline": False,
    }
    deletion = {
        "run_id": "add-delete", "seq": 2, "sha": "2" * 40,
        "first_parent": "1" * 40, "parent_count": 1,
        "committed_at": second, "bucket_time": second, "is_baseline": False,
    }
    added_file = {
        "change_no": 1, "kind": "A",
        "old_path": None, "new_path": "src/pkg/calc.py",
        "old_oid": None, "new_oid": "a" * 40,
        "old_role": None, "new_role": "source",
        "added": 2, "deleted": 0, "rename_score": None, "mode_only": False,
    }
    deleted_file = {
        "change_no": 1, "kind": "D",
        "old_path": "src/pkg/calc.py", "new_path": None,
        "old_oid": "a" * 40, "new_oid": None,
        "old_role": "source", "new_role": None,
        "added": 0, "deleted": 2, "rename_score": None, "mode_only": False,
    }
    return (addition, added_file), (deletion, deleted_file)
