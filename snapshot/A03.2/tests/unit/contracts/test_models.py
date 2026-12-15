"""Check independent reference inputs and the shared models."""

from dataclasses import FrozenInstanceError, replace
from datetime import UTC, timedelta
import unittest

from repolens.contracts import (
    BlobInput, ChangeFacts, ChangeSet, CstFeature, FileChange, FunctionDef, FunctionEvent,
    ParsedBlob, Revision, RevisionDelta, validate_change,
)
from tests.fixtures.contracts.file_changes import add_then_delete


class FileChangeFixtureTests(unittest.TestCase):
    def setUp(self):
        (self.first, self.add), (self.second, self.delete) = add_then_delete()

    def test_revision_chain(self):
        self.assertEqual(self.first["run_id"], self.second["run_id"])
        self.assertEqual(self.second["first_parent"], self.first["sha"])
        self.assertNotEqual(self.first["sha"], self.second["sha"])
        for seq, rev in enumerate((self.first, self.second), start=1):
            self.assertEqual(rev["seq"], seq)
            self.assertIs(rev["is_baseline"], False)
            self.assertEqual(rev["parent_count"], 1)
            for key in ("sha", "first_parent"):
                self.assertRegex(rev[key], r"^[0-9a-f]{40}$")
            self.assertIs(rev["committed_at"].tzinfo, UTC)
            self.assertEqual(rev["bucket_time"], rev["committed_at"])
        self.assertLess(self.first["bucket_time"], self.second["bucket_time"])

    def test_addition_has_no_old_side(self):
        self.assertEqual(self.add["kind"], "A")
        for field in ("old_path", "old_oid", "old_role"):
            self.assertIsNone(self.add[field])
        self.assertEqual(self.add["new_path"], "src/pkg/calc.py")
        self.assertEqual(self.add["new_role"], "source")
        self.assertRegex(self.add["new_oid"], r"^[0-9a-f]{40}$")
        self.assertEqual((self.add["added"], self.add["deleted"]), (2, 0))

    def test_deletion_has_no_new_side(self):
        self.assertEqual(self.delete["kind"], "D")
        for field in ("path", "oid", "role"):
            self.assertIsNone(self.delete[f"new_{field}"])
            self.assertEqual(self.delete[f"old_{field}"], self.add[f"new_{field}"])
        self.assertEqual((self.delete["added"], self.delete["deleted"]), (0, 2))

    def test_file_metadata(self):
        for change in (self.add, self.delete):
            self.assertEqual(change["change_no"], 1)
            self.assertIsNone(change["rename_score"])
            self.assertIs(change["mode_only"], False)
            for key in ("added", "deleted"):
                self.assertIs(type(change[key]), int)


class ContractTests(unittest.TestCase):
    def setUp(self):
        (rev, change), _ = add_then_delete()
        self.rev = Revision(**rev)
        self.file = FileChange(**change)

    def test_reference_inputs(self):
        for rev, change in add_then_delete():
            result = ChangeSet(Revision(**rev), (FileChange(**change),))
            self.assertIsNone(validate_change(result))
            self.assertEqual(vars(result.revision), rev)
            self.assertEqual(vars(result.files[0]), {**change, "old_mode": None, "new_mode": None})

    def test_unknown_line_counts(self):
        for rev, fields in add_then_delete():
            for name in ("added", "deleted"):
                for value in (None, 0):
                    with self.subTest(kind=fields["kind"], field=name, value=value):
                        file = FileChange(**{**fields, name: value})
                        result = ChangeSet(Revision(**rev), (file,)).files[0]
                        self.assertIs(type(getattr(result, name)), type(value))
                        self.assertEqual(getattr(result, name), value)
                        self.assertIs(result.mode_only, False)

    def test_baseline_and_time(self):
        root = replace(self.rev, seq=0, first_parent=None, parent_count=0, is_baseline=True)
        ChangeSet(root, ())
        for invalid in (dict(seq=0), dict(first_parent=None), dict(sha="abc"),
                        dict(committed_at=self.rev.committed_at.replace(tzinfo=None)),
                        dict(bucket_time=self.rev.bucket_time - timedelta(seconds=1))):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ChangeSet(replace(self.rev, **invalid), ())

    def test_absent_and_required_sides(self):
        for rev, data in add_then_delete():
            side, missing = ("new", "old") if data["kind"] == "A" else ("old", "new")
            for field in ("path", "role", "oid"):
                for key, value in ((side, None), (missing, data[f"{side}_{field}"])):
                    bad = {**data, f"{key}_{field}": value}
                    with self.subTest(bad=bad), self.assertRaises(ValueError):
                        ChangeSet(Revision(**rev), (FileChange(**bad),))

    def test_file_values(self):
        for invalid in (dict(kind="X"), dict(new_role="invalid"), dict(new_oid="abc"),
                        dict(new_path=r"src\app.py"), dict(new_path="../app.py"),
                        dict(added=False), dict(deleted=-1), dict(mode_only=0)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ChangeSet(self.rev, (replace(self.file, **invalid),))

    def test_sorted_immutable_files(self):
        files = [replace(self.file, change_no=2, new_path="src/中文.py", added=None), self.file]
        changes = ChangeSet(self.rev, files)
        files.clear()
        self.assertEqual([f.change_no for f in changes.files], [1, 2])
        self.assertIsNone(changes.files[1].added)
        with self.assertRaises(FrozenInstanceError):
            changes.revision.seq = 2
        with self.assertRaises(ValueError):
            ChangeSet(self.rev, (self.file, self.file))

    def test_blob_and_definition_order(self):
        blob = BlobInput("sha256", "a" * 64, b"")
        with self.assertRaises(ValueError):
            replace(blob, object_format="sha1")
        first = FunctionDef("f1", "f", 1, 1, 2, "()", "b"*64, "c"*64, 1, 0, 2, 0, False)
        last = replace(first, local_key="f2", occurrence=2, start_line=3, end_line=4)
        parsed = ParsedBlob(blob.blob_oid, "parser", "ok", 4, (last, first), ())
        self.assertEqual(parsed.definitions, (first, last))
        with self.assertRaises(ValueError):
            replace(parsed, definitions=(first, first))

    def test_missing_features(self):
        missing = CstFeature("f", False, None, None, None, None)
        with self.assertRaises(ValueError):
            replace(missing, has_docstring=False)

    def test_delta_event_keys(self):
        changes = ChangeSet(self.rev, (self.file,))
        event = FunctionEvent(1, 1, None, None, None, ("gap",), "unresolved", 0, None)
        later = replace(event, event_no=2)
        facts = ChangeFacts(True, False, 2, False, None, False, False)
        delta = RevisionDelta(changes, (), (), (), (later, event), (), facts, ())
        self.assertEqual(delta.events, (event, later))
        for invalid in ((event, event), (replace(event, seq=2),)):
            with self.assertRaises(ValueError):
                replace(delta, events=invalid)
