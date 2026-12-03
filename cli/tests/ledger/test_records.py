"""Tests for the Ledger class (flat records/ model)."""

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from laaw.ledger import Ledger, make_id, slugify


class SlugifyTests(unittest.TestCase):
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
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = Ledger(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        self._led.store.flush()

    def test_given_name_and_desc_when_create_then_record_only_no_folder(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            meta = led.create("My Task", description="test")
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
            self.assertFalse(led.is_planned(meta.id))

    def test_given_supertask_when_create_then_record_only_no_subtasks_md(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            meta = led.create("Super", type="supertask")
            self.flush()
            # Assert
            self.assertEqual(json.loads(meta.folder.read_text())["type"], "supertask")
            self.assertFalse(led.is_planned(meta.id))

    def test_given_planned_parent_when_create_subtask_then_record_in_flat_records(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = led.create("Super", type="supertask")
            led.plan(parent.id)
            self.flush()
            # Act
            child = led.create("Sub", parent=parent.id)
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
            parent = led.create("Super", type="supertask")
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.create("Sub", parent=parent.id)

    def test_given_unknown_parent_when_create_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.create("Sub", parent="NONEXIST")

    def test_given_non_supertask_parent_when_create_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            simple = led.create("Simple")
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.create("Sub", parent=simple.id)

    def test_given_unknown_dep_when_create_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.create("T", deps=["FAKEID"])

    def test_given_valid_deps_when_create_then_deps_recorded(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("A")
            b = led.create("B")
            # Act
            meta = led.create("C", deps=[a.id, b.id])
            # Assert
            self.assertEqual(meta.dependencies, [a.id, b.id])


class LedgerPlanTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = Ledger(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        self._led.store.flush()

    def test_given_registered_task_when_plan_then_folder_with_notes(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("My Task")
            # Act
            led.plan(meta.id)
            self.flush()
            # Assert
            self.assertTrue(led.is_planned(meta.id))
            folder = led.store.planned_folder(led.get(meta.id))
            self.assertTrue(folder.is_dir())
            self.assertTrue((folder / "notes.md").is_file())

    def test_given_supertask_when_plan_then_subtasks_md_created(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("Super", type="supertask")
            # Act
            led.plan(meta.id)
            self.flush()
            # Assert
            folder = led.store.planned_folder(led.get(meta.id))
            self.assertTrue((folder / "_subtasks.md").is_file())

    def test_given_planned_task_when_plan_again_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T")
            led.plan(meta.id)
            self.flush()
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.plan(meta.id)


class LedgerUpdateTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = Ledger(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        self._led.store.flush()

    def test_given_rename_unplanned_when_update_then_record_slug_changes_id_unchanged(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("Original")
            original_id = meta.id
            # Act
            led.update(original_id, name="Renamed")
            fresh = led.get(original_id)
            # Assert
            self.assertEqual(fresh.name, "Renamed")
            self.assertIn(original_id, str(fresh.folder))

    def test_given_rename_planned_when_update_then_folder_moved(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("Original")
            led.plan(meta.id)
            self.flush()
            old_folder = led.store.planned_folder(led.get(meta.id))
            # Act
            led.update(meta.id, name="Renamed")
            self.flush()
            fresh = led.get(meta.id)
            new_folder = led.store.planned_folder(fresh)
            # Assert
            self.assertTrue(new_folder.is_dir())
            self.assertFalse(old_folder.exists())

    def test_given_promote_when_update_then_type_recorded(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T", type="simple")
            # Act
            led.update(meta.id, type="supertask")
            fresh = led.get(meta.id)
            # Assert
            self.assertEqual(fresh.type, "supertask")

    def test_given_demote_with_children_when_update_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = led.create("P", type="supertask")
            led.plan(parent.id)
            self.flush()
            led.create("C", parent=parent.id)
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.update(parent.id, type="simple")

    def test_given_add_dep_when_update_then_dep_recorded(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("A")
            b = led.create("B")
            # Act
            led.update(b.id, add_dep=a.id)
            fresh = led.get(b.id)
            # Assert
            self.assertEqual(fresh.dependencies, [a.id])

    def test_given_unknown_add_dep_when_update_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("A")
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.update(a.id, add_dep="FAKEID")

    def test_given_remove_dep_when_update_then_dep_removed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("A")
            b = led.create("B", deps=[a.id])
            # Act
            led.update(b.id, remove_dep=a.id)
            fresh = led.get(b.id)
            # Assert
            self.assertEqual(fresh.dependencies, [])

    def test_given_remove_missing_dep_when_update_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("A")
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.update(a.id, remove_dep="FAKEID")


class LedgerDeleteTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = Ledger(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        self._led.store.flush()

    def test_given_non_cancelled_when_delete_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T")
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.delete(meta.id)

    def test_given_cancelled_unplanned_when_delete_then_record_removed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T")
            self.flush()
            meta.status = "cancelled"
            led.store.write_meta(meta)
            self.flush()
            record_path = meta.folder
            # Act
            led.delete(meta.id)
            self.flush()
            # Assert
            self.assertFalse(record_path.exists())

    def test_given_cancelled_planned_when_delete_then_folder_and_record_removed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T")
            led.plan(meta.id)
            self.flush()
            folder = led.store.planned_folder(led.get(meta.id))
            m = led.get(meta.id)
            m.status = "cancelled"
            led.store.write_meta(m)
            self.flush()
            # Act
            led.delete(meta.id)
            self.flush()
            # Assert
            self.assertFalse(folder.exists())
            self.assertEqual(led.scan(), [])

    def test_given_cancelled_with_dependent_when_delete_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("A")
            led.create("B", deps=[a.id])
            self.flush()
            meta_a = led.get(a.id)
            meta_a.status = "cancelled"
            led.store.write_meta(meta_a)
            self.flush()
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.delete(a.id)


class LedgerRenderTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = Ledger(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        self._led.store.flush()

    def test_given_empty_tasks_when_render_then_header_only(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            led.render()
            self.flush()
            # Assert
            content = (Path(tmp) / ".laaw" / "tasks" / "_tasks.md").read_text()
            self.assertIn("| ID | Status | Name |", content)

    def test_given_tasks_when_render_then_rows_present(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("Alpha")
            b = led.create("Beta")
            # Act
            led.render()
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
            parent = led.create("P", type="supertask")
            led.plan(parent.id)
            self.flush()
            child = led.create("C", parent=parent.id)
            # Act
            led.render()
            self.flush()
            # Assert
            folder = led.store.planned_folder(led.get(parent.id))
            sub_content = (folder / "_subtasks.md").read_text()
            self.assertIn(child.id, sub_content)


class LedgerStatusTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        led = Ledger(tasks)
        self._led = led
        return led

    def flush(self) -> None:
        self._led.store.flush()

    def test_given_task_when_set_status_to_valid_then_record_updated_others_untouched(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("My Task", description="desc")
            # Act
            result = led.set_status(meta.id, "planning")
            self.flush()
            # Assert
            self.assertEqual(result.status, "planning")
            data = json.loads(led.get(meta.id).folder.read_text())
            self.assertEqual(data["status"], "planning")
            self.assertEqual(data["name"], "My Task")
            self.assertEqual(data["description"], "desc")
            self.assertEqual(data["dependencies"], [])

    def test_given_invalid_status_when_set_status_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("My Task")
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.set_status(meta.id, "bogus")

    def test_given_unknown_id_when_set_status_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.set_status("NOPE", "planning")


if __name__ == "__main__":
    unittest.main()
