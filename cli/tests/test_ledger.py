"""Tests for the Ledger class."""

import json
import tempfile
import unittest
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
    def test_given_no_existing_when_making_id_then_returns_8_chars(self) -> None:
        # Arrange
        # Act
        result = make_id()
        # Assert
        self.assertEqual(len(result), 8)
        self.assertTrue(set(result) <= set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"))

    def test_given_existing_collision_when_making_id_then_advances(self) -> None:
        # Arrange
        existing = {make_id()}
        # Act
        result = make_id(existing)
        # Assert
        self.assertNotIn(result, existing)


class LedgerCreateTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        return Ledger(tasks)

    def test_given_name_and_desc_when_create_then_folder_with_meta(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            meta = led.create("My Task", description="test")
            # Assert
            self.assertTrue(meta.folder.is_dir())
            data = json.loads((meta.folder / "meta.json").read_text())
            self.assertEqual(data["id"], meta.id)
            self.assertEqual(data["name"], "My Task")
            self.assertEqual(data["description"], "test")
            self.assertEqual(data["type"], "simple")
            self.assertEqual(data["dependencies"], [])
            self.assertTrue((meta.folder / "notes.md").is_file())

    def test_given_supertask_type_when_create_then_subtasks_md_created(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            meta = led.create("Super", type="supertask")
            # Assert
            self.assertTrue((meta.folder / "_subtasks.md").is_file())

    def test_given_parent_when_create_then_nested_folder(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = led.create("Super", type="supertask")
            # Act
            child = led.create("Sub", parent=parent.id)
            # Assert
            self.assertEqual(child.folder.parent, parent.folder)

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


class LedgerUpdateTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        return Ledger(tasks)

    def test_given_rename_when_update_then_folder_slug_changes_id_unchanged(self) -> None:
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

    def test_given_promote_when_update_then_subtasks_md_created(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T", type="simple")
            # Act
            led.update(meta.id, type="supertask")
            fresh = led.get(meta.id)
            # Assert
            self.assertEqual(fresh.type, "supertask")
            self.assertTrue((fresh.folder / "_subtasks.md").is_file())

    def test_given_demote_with_children_when_update_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = led.create("P", type="supertask")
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
        return Ledger(tasks)

    def test_given_non_cancelled_when_delete_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T")
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.delete(meta.id)

    def test_given_cancelled_when_delete_then_folder_removed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("T")
            p = meta.folder / "meta.json"
            d = json.loads(p.read_text())
            d["status"] = "cancelled"
            p.write_text(json.dumps(d))
            # Act
            led.delete(meta.id)
            # Assert
            self.assertFalse(meta.folder.exists())

    def test_given_cancelled_with_dependent_when_delete_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            a = led.create("A")
            b = led.create("B", deps=[a.id])
            p = a.folder / "meta.json"
            d = json.loads(p.read_text())
            d["status"] = "cancelled"
            p.write_text(json.dumps(d))
            # Act & Assert
            with self.assertRaises(SystemExit):
                led.delete(a.id)


class LedgerRenderTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        return Ledger(tasks)

    def test_given_empty_tasks_when_render_then_header_only(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            # Act
            led.render()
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
            # Assert
            content = (Path(tmp) / ".laaw" / "tasks" / "_tasks.md").read_text()
            self.assertIn(a.id, content)
            self.assertIn(b.id, content)
            self.assertNotIn("|\n\n|", content)

    def test_given_supertask_with_sub_when_render_then_subtasks_md_has_row(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            parent = led.create("P", type="supertask")
            child = led.create("C", parent=parent.id)
            # Act
            led.render()
            # Assert
            sub_content = (parent.folder / "_subtasks.md").read_text()
            self.assertIn(child.id, sub_content)


class LedgerStatusTests(unittest.TestCase):
    def _ledger(self, tmp: str) -> Ledger:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        return Ledger(tasks)

    def test_given_task_when_set_status_to_valid_then_meta_updated_others_untouched(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            led = self._ledger(tmp)
            meta = led.create("My Task", description="desc")
            # Act
            result = led.set_status(meta.id, "planning")
            # Assert
            self.assertEqual(result.status, "planning")
            data = json.loads((meta.folder / "meta.json").read_text())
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
