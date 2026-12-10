"""Tests for the `laaw doctor` integrity checks."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from laaw.doctor import (
    check_folders,
    check_parents,
    check_record_identity,
    check_views,
    findings,
)
from laaw.constants import DEFAULT_STATUS
from laaw.ledger import TaskStore, render_views
from laaw.ledger.records import TaskRecord


def _store() -> TaskStore:
    """An empty store rooted in a throwaway directory."""
    return TaskStore(Path(tempfile.mkdtemp()) / "tasks")


def _add(
    store: TaskStore,
    task_id: str,
    status: str = DEFAULT_STATUS,
    deps: tuple[str, ...] = (),
    parent: str | None = None,
    task_type: str = "simple",
    name: str | None = None,
) -> TaskRecord:
    """Register a record and write it to disk, as the CLI would."""
    record = TaskRecord(
        id=task_id,
        status=status,
        name=name if name is not None else task_id,
        description="",
        type=task_type,
        dependencies=list(deps),
        parent=parent,
        folder=store.record_path(task_id),
    )
    store.add_record(record)
    store.write_record(record)
    return record


def _plan(store: TaskStore, record: TaskRecord) -> Path:
    """Create the working folder a planned record is supposed to have, on disk."""
    folder = store.planned_folder(record)
    store.create_folder(folder, {"notes.md": "# Notes\n"})
    store.flush()
    return folder


def _clean(store: TaskStore) -> None:
    """Persist everything and bring the generated views up to date."""
    store.flush()
    render_views(store)
    store.flush()


class RecordIdentityTests(unittest.TestCase):
    def test_given_written_records_when_checked_then_no_findings(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T1")
        _add(store, "T2")
        store.flush()
        # Act
        found = check_record_identity(store)
        # Assert
        self.assertEqual(found, [])

    def test_given_file_whose_id_differs_from_its_name_when_checked_then_finding(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T1")
        store.flush()
        (store.root / "records" / "T9.json").write_text(
            json.dumps({"id": "WRONG", "status": "planning", "name": "T9"})
        )
        store.load()
        # Act
        found = check_record_identity(store)
        # Assert
        self.assertEqual(len(found), 1)
        self.assertIn("T9.json", found[0])
        self.assertIn("WRONG", found[0])

    def test_given_unparsable_record_when_checked_then_finding(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T1")
        store.flush()
        (store.root / "records" / "BAD.json").write_text("{not json")
        # Act
        found = check_record_identity(store)
        # Assert
        self.assertEqual(found, ["unreadable record: BAD.json"])


class ViewTests(unittest.TestCase):
    def test_given_rendered_ledger_when_checked_then_no_findings(self) -> None:
        # Arrange
        store = _store()
        parent = _add(store, "S1", status="planning", task_type="supertask")
        _plan(store, parent)
        _add(store, "C1", status="planning", parent="S1")
        _clean(store)
        # Act
        found = check_views(store)
        # Assert
        self.assertEqual(found, [])

    def test_given_edited_record_when_views_not_rerun_then_stale_finding(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T1")
        _clean(store)
        _add(store, "T2")
        store.flush()
        # Act
        found = check_views(store)
        # Assert
        self.assertEqual(found, ["stale view: _tasks.md differs from the records"])

    def test_given_no_index_when_checked_then_missing_finding(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T1")
        store.flush()
        # Act
        found = check_views(store)
        # Assert
        self.assertEqual(found, ["missing view: _tasks.md"])

    def test_given_planned_supertask_without_subtasks_view_then_missing_finding(self) -> None:
        # Arrange
        store = _store()
        parent = _add(store, "S1", status="planning", task_type="supertask")
        _plan(store, parent)
        _clean(store)
        folder = store.planned_folder(parent)
        (folder / "_subtasks.md").unlink()
        # Act
        found = check_views(store)
        # Assert
        self.assertEqual(found, [f"missing view: {folder.name}/_subtasks.md"])

    def test_given_unplanned_supertask_when_checked_then_no_finding(self) -> None:
        # Arrange — render_views skips supertasks with no folder; so does doctor.
        store = _store()
        _add(store, "S1", task_type="supertask")
        _clean(store)
        # Act
        found = check_views(store)
        # Assert
        self.assertEqual(found, [])


class FolderTests(unittest.TestCase):
    def test_given_planned_record_with_matching_folder_when_checked_then_no_findings(self) -> None:
        # Arrange
        store = _store()
        _plan(store, _add(store, "T1", status="planning"))
        _clean(store)
        # Act
        found = check_folders(store)
        # Assert
        self.assertEqual(found, [])

    def test_given_planned_record_without_folder_when_checked_then_missing_finding(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T1", status="planning")
        _clean(store)
        # Act
        found = check_folders(store)
        # Assert
        self.assertEqual(found, ["missing folder: T1 is planning but has none"])

    def test_given_folder_with_drifted_slug_when_checked_then_wrong_slug_finding(self) -> None:
        # Arrange
        store = _store()
        record = _add(store, "T1", status="planning", name="My Task")
        folder = _plan(store, record)
        drifted = folder.parent / f"{record.id}__old-name"
        folder.rename(drifted)
        _clean(store)
        # Act
        found = check_folders(store)
        # Assert
        self.assertEqual(len(found), 1)
        self.assertIn("wrong slug: T1", found[0])
        self.assertIn("T1__old-name", found[0])
        self.assertIn("T1__my-task", found[0])

    def test_given_not_planned_record_without_folder_when_checked_then_no_findings(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T1")
        _clean(store)
        # Act
        found = check_folders(store)
        # Assert
        self.assertEqual(found, [])


class ParentTests(unittest.TestCase):
    def test_given_planned_supertask_parent_when_checked_then_no_findings(self) -> None:
        # Arrange
        store = _store()
        _plan(store, _add(store, "S1", status="planning", task_type="supertask"))
        _add(store, "C1", status="planning", parent="S1")
        _clean(store)
        # Act
        found = check_parents(store)
        # Assert
        self.assertEqual(found, [])

    def test_given_unregistered_parent_when_checked_then_orphan_finding(self) -> None:
        # Arrange
        store = _store()
        _add(store, "C1", status="planning", parent="GONE")
        _clean(store)
        # Act
        found = check_parents(store)
        # Assert
        self.assertEqual(found, ["orphan subtask: C1 points at unregistered parent GONE"])

    def test_given_simple_parent_when_checked_then_bad_parent_finding(self) -> None:
        # Arrange
        store = _store()
        _add(store, "S1", status="planning")
        _add(store, "C1", status="planning", parent="S1")
        _clean(store)
        # Act
        found = check_parents(store)
        # Assert
        self.assertEqual(found, ["bad parent: C1's parent S1 is not a supertask"])

    def test_given_unplanned_parent_when_checked_then_unplanned_finding(self) -> None:
        # Arrange — a supertask parent with no folder yet is not planned.
        store = _store()
        _add(store, "S1", status="planning", task_type="supertask")
        _add(store, "C1", status="planning", parent="S1")
        _clean(store)
        # Act
        found = check_parents(store)
        # Assert
        self.assertEqual(
            found, ["unplanned parent: C1's parent S1 is not planned"]
        )


class FindingsTests(unittest.TestCase):
    def test_given_clean_ledger_when_all_checks_run_then_no_findings(self) -> None:
        # Arrange
        store = _store()
        _plan(store, _add(store, "S1", status="planning", task_type="supertask"))
        _plan(store, _add(store, "C1", status="planning", parent="S1"))
        _add(store, "T1")
        _clean(store)
        # Act
        found = findings(store)
        # Assert
        self.assertEqual(found, [])

    def test_given_several_problems_when_all_checks_run_then_groups_all_report(self) -> None:
        # Arrange — one finding per check group, in check order.
        store = _store()
        _add(store, "S1", status="planning", task_type="supertask")  # unplanned parent
        _add(store, "C1", status="planning", parent="S1")
        _clean(store)
        # Act
        found = findings(store)
        # Assert
        self.assertEqual(
            found,
            [
                "missing folder: C1 is planning but has none",
                "missing folder: S1 is planning but has none",
                "unplanned parent: C1's parent S1 is not planned",
            ],
        )


if __name__ == "__main__":
    unittest.main()