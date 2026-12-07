"""Tests for the Ledger class (flat records/ model)."""

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from laaw.constants import DEFAULT_TYPE, EMPTY
from laaw.ledger import TaskStore, add_task, delete_task, edit_task, get as op_get, is_planned, plan_task, record_from_dict, render_views, set_status, make_id, slugify


class SlugifyTests(unittest.TestCase):
    _led: TaskStore | None = None
    def test_given_name_with_spaces_when_slugified_then_hyphenated(self) -> None:
        # Arrange
        name = "My Task Name"
        # Act
        result = slugify(name)
        # Assert
        self.assertEqual(result, "my-task-name")

    def test_given_name_with_punctuation_when_slugified_then_cleaned(self) -> None:
        # Arrange
        name = "Hello World! Foo--Bar"
        # Act
        result = slugify(name)
        # Assert
        self.assertEqual(result, "hello-world-foo-bar")

    def test_given_already_slugified_when_slugified_then_unchanged(self) -> None:
        # Arrange
        name = "already-slug"
        # Act
        result = slugify(name)
        # Assert
        self.assertEqual(result, "already-slug")


class MakeIdTests(unittest.TestCase):
    _led: TaskStore | None = None
    def test_given_no_existing_when_making_id_then_returns_yy_mm_dd_hhmm(self) -> None:
        # Arrange / Act
        result = make_id()
        # Assert
        self.assertRegex(result, r"^[0-9]{2}-[0-9]{2}-[0-9]{2}-[0-9]{4}$")

    def test_given_fixed_now_when_making_id_then_parts_match_time(self) -> None:
        # Arrange
        now = datetime(2026, 12, 3, 14, 56, 42)
        # Act
        result = make_id(now=now)
        # Assert (seconds are truncated to the minute)
        self.assertEqual(result, "26-12-03-1456")

    def test_given_collision_when_making_id_then_advances_one_minute(self) -> None:
        # Arrange
        now = datetime(2026, 12, 3, 14, 56)
        first = make_id(now=now)
        # Act
        result = make_id({first}, now=now)
        # Assert
        self.assertEqual(result, "26-12-03-1457")

    def test_given_collision_at_midnight_when_making_id_then_carries_into_next_day(self) -> None:
        # Arrange
        now = datetime(2026, 12, 3, 23, 59)
        existing = {"26-12-03-2359"}
        # Act
        result = make_id(existing, now=now)
        # Assert
        self.assertEqual(result, "26-12-04-0000")

    def test_given_collision_at_year_end_when_making_id_then_carries_into_next_year(self) -> None:
        # Arrange
        now = datetime(2026, 12, 31, 23, 59)
        existing = {"26-12-31-2359", "27-01-01-0000"}
        # Act
        result = make_id(existing, now=now)
        # Assert
        self.assertEqual(result, "27-01-01-0001")

    def test_given_collision_at_feb_end_leap_year_when_making_id_then_carries_into_march(self) -> None:
        # Arrange (2028 is a leap year: Feb has 29 days)
        now = datetime(2028, 2, 29, 23, 59)
        existing = {"28-02-29-2359"}
        # Act
        result = make_id(existing, now=now)
        # Assert
        self.assertEqual(result, "28-03-01-0000")


class LedgerCreateTests(unittest.TestCase):
    _led: TaskStore | None = None
    def _ledger(self, tmp: str) -> TaskStore:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = TaskStore(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        assert self._led is not None
        self._led.flush()

    def test_given_name_and_desc_when_create_then_record_only_no_folder(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            meta = add_task(led, "My Task", description="test")
            self.flush()
            # Assert
            self.assertTrue(meta.folder.is_file())
            self.assertEqual(meta.folder.name, f"{meta.id}.json")
            data = json.loads(meta.folder.read_text())
            self.assertEqual(data["id"], meta.id)
            self.assertEqual(data["name"], "My Task")
            self.assertEqual(data["description"], "test")
            self.assertEqual(data["type"], "simple")
            self.assertEqual(data["dependencies"], [])
            # No working folder created at registration.
            self.assertFalse(is_planned(led, meta.id))

    def test_given_supertask_when_create_then_record_only_no_subtasks_md(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            meta = add_task(led, "Super", type="supertask")
            self.flush()
            # Assert
            self.assertEqual(json.loads(meta.folder.read_text())["type"], "supertask")
            self.assertFalse(is_planned(led, meta.id))

    def test_given_planned_parent_when_create_subtask_then_record_in_flat_records(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = add_task(led, "Super", type="supertask")
            plan_task(led, parent.id)
            self.flush()
            # Act
            child = add_task(led, "Sub", parent=parent.id)
            self.flush()
            # Assert
            self.assertEqual(child.parent, parent.id)
            self.assertTrue(child.folder.is_file())
            self.assertEqual(child.folder.parent.name, "records")
            self.assertEqual(child.folder.parent, Path(tmp) / ".laaw" / "tasks" / "records")

    def test_given_unplanned_parent_when_create_subtask_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = add_task(led, "Super", type="supertask")
            # Act & Assert
            with self.assertRaises(SystemExit):
                add_task(led, "Sub", parent=parent.id)

    def test_given_unknown_parent_when_create_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act & Assert
            with self.assertRaises(SystemExit):
                add_task(led, "Sub", parent="NONEXIST")

    def test_given_non_supertask_parent_when_create_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            simple = add_task(led, "Simple")
            # Act & Assert
            with self.assertRaises(SystemExit):
                add_task(led, "Sub", parent=simple.id)

    def test_given_unknown_dep_when_create_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act & Assert
            with self.assertRaises(SystemExit):
                add_task(led, "T", deps=["FAKEID"])

    def test_given_valid_deps_when_create_then_deps_recorded(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = add_task(led, "A")
            b = add_task(led, "B")
            # Act
            meta = add_task(led, "C", deps=[a.id, b.id])
            # Assert
            self.assertEqual(meta.dependencies, [a.id, b.id])


class LedgerPlanTests(unittest.TestCase):
    _led: TaskStore | None = None
    def _ledger(self, tmp: str) -> TaskStore:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = TaskStore(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        assert self._led is not None
        self._led.flush()

    def test_given_registered_task_when_plan_then_folder_with_notes(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "My Task")
            # Act
            plan_task(led, meta.id)
            self.flush()
            # Assert
            self.assertTrue(is_planned(led, meta.id))
            folder = led.planned_folder(op_get(led, meta.id))
            self.assertTrue(folder.is_dir())
            self.assertTrue((folder / "notes.md").is_file())

    def test_given_supertask_when_plan_then_subtasks_md_created(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "Super", type="supertask")
            # Act
            plan_task(led, meta.id)
            self.flush()
            # Assert
            folder = led.planned_folder(op_get(led, meta.id))
            self.assertTrue((folder / "_subtasks.md").is_file())

    def test_given_planned_task_when_plan_again_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "T")
            plan_task(led, meta.id)
            self.flush()
            # Act & Assert
            with self.assertRaises(SystemExit):
                plan_task(led, meta.id)


class LedgerUpdateTests(unittest.TestCase):
    _led: TaskStore | None = None
    def _ledger(self, tmp: str) -> TaskStore:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = TaskStore(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        assert self._led is not None
        self._led.flush()

    def test_given_rename_unplanned_when_update_then_record_slug_changes_id_unchanged(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "Original")
            original_id = meta.id
            # Act
            edit_task(led, original_id, name="Renamed")
            fresh = op_get(led, original_id)
            # Assert
            self.assertEqual(fresh.name, "Renamed")
            self.assertIn(original_id, str(fresh.folder))

    def test_given_rename_planned_when_update_then_folder_moved(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "Original")
            plan_task(led, meta.id)
            self.flush()
            old_folder = led.planned_folder(op_get(led, meta.id))
            # Act
            edit_task(led, meta.id, name="Renamed")
            self.flush()
            fresh = op_get(led, meta.id)
            new_folder = led.planned_folder(fresh)
            # Assert
            self.assertTrue(new_folder.is_dir())
            self.assertFalse(old_folder.exists())

    def test_given_promote_when_update_then_type_recorded(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "T", type="simple")
            # Act
            edit_task(led, meta.id, type="supertask")
            fresh = op_get(led, meta.id)
            # Assert
            self.assertEqual(fresh.type, "supertask")

    def test_given_demote_with_children_when_update_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = add_task(led, "P", type="supertask")
            plan_task(led, parent.id)
            self.flush()
            add_task(led, "C", parent=parent.id)
            # Act & Assert
            with self.assertRaises(SystemExit):
                edit_task(led, parent.id, type="simple")

    def test_given_add_dep_when_update_then_dep_recorded(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = add_task(led, "A")
            b = add_task(led, "B")
            # Act
            edit_task(led, b.id, add_dep=a.id)
            fresh = op_get(led, b.id)
            # Assert
            self.assertEqual(fresh.dependencies, [a.id])

    def test_given_unknown_add_dep_when_update_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = add_task(led, "A")
            # Act & Assert
            with self.assertRaises(SystemExit):
                edit_task(led, a.id, add_dep="FAKEID")

    def test_given_remove_dep_when_update_then_dep_removed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = add_task(led, "A")
            b = add_task(led, "B", deps=[a.id])
            # Act
            edit_task(led, b.id, remove_dep=a.id)
            fresh = op_get(led, b.id)
            # Assert
            self.assertEqual(fresh.dependencies, [])

    def test_given_remove_missing_dep_when_update_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = add_task(led, "A")
            # Act & Assert
            with self.assertRaises(SystemExit):
                edit_task(led, a.id, remove_dep="FAKEID")


class LedgerDeleteTests(unittest.TestCase):
    _led: TaskStore | None = None
    def _ledger(self, tmp: str) -> TaskStore:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = TaskStore(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        assert self._led is not None
        self._led.flush()

    def test_given_non_cancelled_when_delete_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "T")
            # Act & Assert
            with self.assertRaises(SystemExit):
                delete_task(led, meta.id)

    def test_given_cancelled_unplanned_when_delete_then_record_removed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "T")
            self.flush()
            meta.status = "cancelled"
            led.write_record(meta)
            self.flush()
            record_path = meta.folder
            # Act
            delete_task(led, meta.id)
            self.flush()
            # Assert
            self.assertFalse(record_path.exists())

    def test_given_cancelled_planned_when_delete_then_folder_and_record_removed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "T")
            plan_task(led, meta.id)
            self.flush()
            folder = led.planned_folder(op_get(led, meta.id))
            m = op_get(led, meta.id)
            m.status = "cancelled"
            led.write_record(m)
            self.flush()
            # Act
            delete_task(led, meta.id)
            self.flush()
            # Assert
            self.assertFalse(folder.exists())
            self.assertEqual(led.all_records(), [])

    def test_given_cancelled_with_dependent_when_delete_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = add_task(led, "A")
            add_task(led, "B", deps=[a.id])
            self.flush()
            meta_a = op_get(led, a.id)
            meta_a.status = "cancelled"
            led.write_record(meta_a)
            self.flush()
            # Act & Assert
            with self.assertRaises(SystemExit):
                delete_task(led, a.id)


class LedgerRenderTests(unittest.TestCase):
    _led: TaskStore | None = None
    def _ledger(self, tmp: str) -> TaskStore:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = TaskStore(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        assert self._led is not None
        self._led.flush()

    def test_given_empty_tasks_when_render_then_header_only(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            render_views(led)
            self.flush()
            # Assert
            content = (Path(tmp) / ".laaw" / "tasks" / "_tasks.md").read_text()
            self.assertEqual(content.rstrip(), "# Tasks")

    def test_given_tasks_when_render_then_rows_present(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = add_task(led, "Alpha")
            b = add_task(led, "Beta")
            # Act
            render_views(led)
            self.flush()
            # Assert
            content = (Path(tmp) / ".laaw" / "tasks" / "_tasks.md").read_text()
            self.assertIn(a.id, content)
            self.assertIn(b.id, content)
            self.assertNotIn("|\n\n|", content)

    def test_given_planned_supertask_with_sub_when_render_then_subtasks_md_has_row(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = add_task(led, "P", type="supertask")
            plan_task(led, parent.id)
            self.flush()
            child = add_task(led, "C", parent=parent.id)
            # Act
            render_views(led)
            self.flush()
            # Assert
            folder = led.planned_folder(op_get(led, parent.id))
            sub_content = (folder / "_subtasks.md").read_text()
            self.assertIn(child.id, sub_content)


class LedgerStatusTests(unittest.TestCase):
    _led: TaskStore | None = None
    def _ledger(self, tmp: str) -> TaskStore:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = TaskStore(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        assert self._led is not None
        self._led.flush()

    def test_given_task_when_set_status_to_valid_then_record_updated_others_untouched(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "My Task", description="desc")
            # Act
            result = set_status(led, meta.id, "planning")
            self.flush()
            # Assert
            self.assertEqual(result.status, "planning")
            data = json.loads(op_get(led, meta.id).folder.read_text())
            self.assertEqual(data["status"], "planning")
            self.assertEqual(data["name"], "My Task")
            self.assertEqual(data["description"], "desc")
            self.assertEqual(data["dependencies"], [])

    def test_given_invalid_status_when_set_status_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = add_task(led, "My Task")
            # Act & Assert
            with self.assertRaises(SystemExit):
                set_status(led, meta.id, "bogus")

    def test_given_unknown_id_when_set_status_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act & Assert
            with self.assertRaises(SystemExit):
                set_status(led, "NOPE", "planning")


class RecordFromDictTests(unittest.TestCase):
    def test_given_valid_dict_when_built_then_record_has_every_field(self) -> None:
        # Arrange
        data = {
            "id": "26-12-06-1210",
            "status": "done",
            "name": "Demo task",
            "description": "A description",
            "type": "simple",
            "dependencies": ["BETQ-67036"],
            "parent": None,
        }
        # Act
        record = record_from_dict(data)
        # Assert
        assert record is not None
        self.assertEqual(record.id, "26-12-06-1210")
        self.assertEqual(record.status, "done")
        self.assertEqual(record.name, "Demo task")
        self.assertEqual(record.description, "A description")
        self.assertEqual(record.type, "simple")
        self.assertEqual(record.dependencies, ["BETQ-67036"])
        self.assertIsNone(record.parent)
        self.assertEqual(record.folder, Path())

    def test_given_missing_required_field_when_built_then_returns_none(self) -> None:
        # Arrange
        data = {"status": "planning", "name": "No id"}
        # Act
        record = record_from_dict(data)
        # Assert
        self.assertIsNone(record)

    def test_given_non_string_field_when_built_then_returns_none(self) -> None:
        # Arrange
        data = {"id": "26-12-06-1210", "status": "planning", "name": 42}
        # Act
        record = record_from_dict(data)
        # Assert
        self.assertIsNone(record)

    def test_given_non_list_dependencies_when_built_then_returns_none(self) -> None:
        # Arrange
        data = {"id": "X", "status": "planning", "name": "n", "dependencies": "BETQ"}
        # Act
        record = record_from_dict(data)
        # Assert
        self.assertIsNone(record)

    def test_given_non_string_dependency_when_built_then_returns_none(self) -> None:
        # Arrange
        data = {"id": "X", "status": "planning", "name": "n", "dependencies": ["BETQ", 42]}
        # Act
        record = record_from_dict(data)
        # Assert
        self.assertIsNone(record)

    def test_given_non_string_parent_when_built_then_returns_none(self) -> None:
        # Arrange
        data = {"id": "X", "status": "planning", "name": "n", "parent": 42}
        # Act
        record = record_from_dict(data)
        # Assert
        self.assertIsNone(record)

    def test_given_missing_optional_fields_when_built_then_defaults_apply(self) -> None:
        # Arrange
        data = {"id": "X", "status": "planning", "name": "n"}
        # Act
        record = record_from_dict(data)
        # Assert
        assert record is not None
        self.assertEqual(record.description, EMPTY)
        self.assertEqual(record.type, DEFAULT_TYPE)
        self.assertEqual(record.dependencies, [])
        self.assertIsNone(record.parent)


if __name__ == "__main__":
    unittest.main()
