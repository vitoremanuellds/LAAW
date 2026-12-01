"""Tests for the TaskStore (path helpers, load, buffered writes + flush)."""

import json
import tempfile
import unittest
from pathlib import Path

from laaw.ledger.records import TaskMeta, slugify
from laaw.ledger.storage import TaskStore


class MetaDirForTests(unittest.TestCase):
    def test_given_no_parent_when_meta_dir_for_then_returns_root_meta(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        # Act
        result = store.meta_dir_for(None)
        # Assert
        self.assertEqual(result, root / "meta")

    def test_given_parent_when_meta_dir_for_then_returns_nested_meta(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        (root / "meta").mkdir(parents=True)
        parent_id = "P1-00001"
        (root / f"{parent_id}_{slugify('Parent Task')}").mkdir(parents=True)
        (root / f"{parent_id}_{slugify('Parent Task')}" / "meta").mkdir()
        record = {
            "id": parent_id, "status": "planning", "name": "Parent Task",
            "description": "", "type": "supertask", "dependencies": [], "parent": None,
        }
        (root / "meta" / f"{parent_id}.json").write_text(json.dumps(record))
        store = TaskStore(root)
        # Act
        result = store.meta_dir_for(parent_id)
        # Assert
        self.assertEqual(result, root / f"{parent_id}_{slugify('Parent Task')}" / "meta")


class LoadTests(unittest.TestCase):
    def test_given_empty_root_when_load_then_returns_empty_list(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        # Act
        result = store.load()
        # Assert
        self.assertEqual(result, [])

    def test_given_record_when_load_then_returns_task_meta(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        (root / "meta").mkdir(parents=True)
        record = {
            "id": "T1-00001", "status": "not-planned", "name": "Test task",
            "description": "desc", "type": "simple", "dependencies": [], "parent": None,
        }
        (root / "meta" / "T1-00001.json").write_text(json.dumps(record))
        store = TaskStore(root)
        # Act
        result = store.load()
        # Assert
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].id, "T1-00001")
        self.assertEqual(result[0].name, "Test task")


class FlushTests(unittest.TestCase):
    def test_given_no_state_when_flush_then_does_not_raise(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        # Act / Assert
        self.assertIsNone(store.flush())

    def test_given_buffered_record_when_not_flushed_then_nothing_on_disk(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        meta = make_meta("T1-00001", name="Test task")
        store.write_meta(meta)
        # Act / Assert
        self.assertFalse((root / "meta" / "T1-00001.json").exists())

    def test_given_buffered_record_when_flushed_then_record_written(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        meta = make_meta("T1-00001", name="Test task")
        store.write_meta(meta)
        # Act
        store.flush()
        # Assert
        path = root / "meta" / "T1-00001.json"
        self.assertTrue(path.is_file())
        data = json.loads(path.read_text())
        self.assertEqual(data["id"], "T1-00001")
        self.assertEqual(data["name"], "Test task")

    def test_given_buffered_folder_ops_when_flushed_then_applied_in_order(self) -> None:
        # Arrange: create a folder with files, then move it — flush applies both
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        folder = root / "T1-00001_task"
        moved = root / "T1-00001_renamed"
        store.create_folder(folder, {"notes.md": "n"})
        store.move_folder(folder, moved)
        # Act
        store.flush()
        # Assert
        self.assertTrue((moved / "notes.md").is_file())
        self.assertFalse(folder.exists())

    def test_given_buffered_delete_when_flushed_then_record_removed(self) -> None:
        # Arrange: a record on disk, buffered deletion of it
        root = Path(tempfile.mkdtemp())
        (root / "meta").mkdir(parents=True)
        path = root / "meta" / "T1-00001.json"
        path.write_text(json.dumps({"id": "T1-00001", "status": "cancelled", "name": "X", "description": "", "type": "simple", "dependencies": [], "parent": None}))
        store = TaskStore(root)
        store.delete_file(path)
        # Act
        store.flush()
        # Assert
        self.assertFalse(path.exists())

    def test_given_failed_command_when_not_flushed_then_disk_untouched(self) -> None:
        # Arrange: buffer a mutation, then no flush (simulating sys.exit before flush)
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        store.write_meta(make_meta("T1-00001", name="X"))
        # Act / Assert: disk stays empty
        meta_dir = root / "meta"
        self.assertTrue(not meta_dir.is_dir() or not list(meta_dir.iterdir()))


def make_meta(task_id: str, name: str) -> TaskMeta:
    from laaw.ledger.records import TaskMeta

    return TaskMeta(
        id=task_id,
        status="not-planned",
        name=name,
        description="",
        type="simple",
        dependencies=[],
        parent=None,
        folder=Path() / f"{task_id}.json",
    )


if __name__ == "__main__":
    unittest.main()
