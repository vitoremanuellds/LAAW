"""Tests for the TaskStore (path helpers, load, buffered writes + flush)."""

import json
import tempfile
import unittest
from pathlib import Path

from laaw.ledger.records import TaskRecord
from laaw.ledger.storage import TaskStore


class RecordPathTests(unittest.TestCase):
    def test_given_any_parent_when_record_path_then_flat_records_folder(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        # Act / Assert: top-level and subtask records share one flat folder
        self.assertEqual(store.record_path("T1-00001"), root / "records" / "T1-00001.json")
        self.assertEqual(store.record_path("T2-00002"), root / "records" / "T2-00002.json")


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
        (root / "records").mkdir(parents=True)
        record: dict[str, object] = {
            "id": "T1-00001", "status": "not-planned", "name": "Test task",
            "description": "desc", "type": "simple", "dependencies": [], "parent": None,
        }
        (root / "records" / "T1-00001.json").write_text(json.dumps(record))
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
        store.write_record(meta)
        # Act / Assert
        self.assertFalse((root / "records" / "T1-00001.json").exists())

    def test_given_buffered_record_when_flushed_then_record_written(self) -> None:
        # Arrange
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        meta = make_meta("T1-00001", name="Test task")
        store.write_record(meta)
        # Act
        store.flush()
        # Assert
        path = root / "records" / "T1-00001.json"
        self.assertTrue(path.is_file())
        data = json.loads(path.read_text())
        self.assertEqual(data["id"], "T1-00001")
        self.assertEqual(data["name"], "Test task")

    def test_given_buffered_folder_ops_when_flushed_then_applied_in_order(self) -> None:
        # Arrange: create a folder with files, then move it — flush applies both
        root = Path(tempfile.mkdtemp())
        store = TaskStore(root)
        folder = root / "T1-00001__task"
        moved = root / "T1-00001__renamed"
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
        (root / "records").mkdir(parents=True)
        path = root / "records" / "T1-00001.json"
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
        store.write_record(make_meta("T1-00001", name="X"))
        # Act / Assert: disk stays empty
        records_dir = root / "records"
        self.assertTrue(not records_dir.is_dir() or not list(records_dir.iterdir()))


def make_meta(task_id: str, name: str) -> TaskRecord:
    from laaw.ledger.records import TaskRecord

    return TaskRecord(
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
