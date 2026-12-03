"""Tests for the TasksSync class."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from laaw.constants import GIT_COMMIT_MSG
from laaw.ledger.storage import TaskStore
from laaw.sync.tasks import TasksSync


class TasksSyncPushTests(unittest.TestCase):
    def _project(self, base: Path) -> Path:
        tasks = base / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        return tasks

    def test_given_local_tasks_and_git_central_when_push_then_tree_copied_and_committed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            tasks = self._project(base)
            task_folder = tasks / "ab12cd34_demo"
            task_folder.mkdir()
            (task_folder / "meta.json").write_text(json.dumps({"id": "AB12CD34"}))
            central = Path(tmp) / "central"
            central.mkdir()
            subprocess.run(("git", "init", "-q"), cwd=central, check=True, capture_output=True)
            subprocess.run(("git", "config", "user.email", "t@t"), cwd=central, check=True)
            subprocess.run(("git", "config", "user.name", "t"), cwd=central, check=True)
            sync = TasksSync(central, "proj", base=base)
            # Act
            sync.push()
            # Assert
            self.assertTrue((central / "proj" / "tasks" / "ab12cd34_demo" / "meta.json").is_file())
            log = subprocess.run(("git", "log", "--format=%s", "-n", "1"), cwd=central, capture_output=True, text=True)
            self.assertEqual(log.stdout.strip(), GIT_COMMIT_MSG.format(project="proj"))

    def test_given_local_tasks_and_plain_central_when_push_then_tree_copied_no_git(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            tasks = self._project(base)
            (tasks / "_tasks.md").write_text("# Task table\n")
            central = Path(tmp) / "central"
            central.mkdir()
            sync = TasksSync(central, "proj", base=base)
            # Act
            sync.push()
            # Assert
            self.assertEqual((central / "proj" / "tasks" / "_tasks.md").read_text(), "# Task table\n")
            self.assertFalse((central / ".git").exists())

    def test_given_missing_central_when_push_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            self._project(base)
            sync = TasksSync(Path(tmp) / "no-such-central", "proj", base=base)
            # Act & Assert
            with self.assertRaises(SystemExit):
                sync.push()

    def test_given_missing_local_tasks_when_push_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            (base / ".laaw").mkdir(parents=True)
            central = Path(tmp) / "central"
            central.mkdir()
            sync = TasksSync(central, "proj", base=base)
            # Act & Assert
            with self.assertRaises(SystemExit):
                sync.push()


class TasksSyncPullTests(unittest.TestCase):
    def _central(self, tmp: Path) -> Path:
        central = tmp / "central"
        central.mkdir()
        (central / "proj" / "tasks" / "ab12cd34_demo").mkdir(parents=True)
        (central / "proj" / "tasks" / "ab12cd34_demo" / "meta.json").write_text(json.dumps({"id": "AB12CD34"}))
        (central / "proj" / "tasks" / "_tasks.md").write_text("# Task table\n")
        return central

    def test_given_empty_local_when_pull_then_populated_from_central(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            (base / ".laaw" / "tasks").mkdir(parents=True)
            central = self._central(Path(tmp))
            sync = TasksSync(central, "proj", base=base)
            # Act
            sync.pull()
            # Assert
            self.assertEqual((base / ".laaw" / "tasks" / "_tasks.md").read_text(), "# Task table\n")
            self.assertTrue((base / ".laaw" / "tasks" / "ab12cd34_demo" / "meta.json").is_file())

    def test_given_nonempty_local_when_pull_without_force_then_refused_and_untouched(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            local_tasks = base / ".laaw" / "tasks"
            local_tasks.mkdir(parents=True)
            stale = local_tasks / "zz987654_stale"
            stale.mkdir()
            (stale / "meta.json").write_text(json.dumps({"id": "ZZ987654"}))
            central = self._central(Path(tmp))
            sync = TasksSync(central, "proj", base=base)
            # Act & Assert
            with self.assertRaises(SystemExit):
                sync.pull()
            self.assertTrue(stale.is_dir())
            self.assertFalse((local_tasks / "ab12cd34_demo").exists())

    def test_given_nonempty_local_when_pull_with_force_then_replaced_by_central(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            local_tasks = base / ".laaw" / "tasks"
            local_tasks.mkdir(parents=True)
            stale = local_tasks / "zz987654_stale"
            stale.mkdir()
            (stale / "meta.json").write_text(json.dumps({"id": "ZZ987654"}))
            central = self._central(Path(tmp))
            sync = TasksSync(central, "proj", base=base)
            # Act
            sync.pull(force=True)
            # Assert
            self.assertFalse(stale.exists())
            self.assertTrue((local_tasks / "ab12cd34_demo" / "meta.json").is_file())
            self.assertEqual((local_tasks / "_tasks.md").read_text(), "# Task table\n")

    def test_given_missing_central_tasks_when_pull_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            (base / ".laaw" / "tasks").mkdir(parents=True)
            central = Path(tmp) / "central"
            central.mkdir()
            sync = TasksSync(central, "proj", base=base)
            # Act & Assert
            with self.assertRaises(SystemExit):
                sync.pull()


class TasksSyncStoreTests(unittest.TestCase):
    def test_given_store_with_pending_ops_when_push_then_flushed_state_in_central(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            tasks_dir = base / ".laaw" / "tasks"
            tasks_dir.mkdir(parents=True)
            central = Path(tmp) / "central"
            central.mkdir()
            store = TaskStore(tasks_dir)
            # Buffer a record write (simulates pending state)
            from laaw.ledger.records import TaskMeta
            meta = TaskMeta(id="AB12CD34", status="not-planned", name="demo", description="", type="simple", dependencies=[], parent=None, folder=tasks_dir / "records" / "AB12CD34.json")
            store.add_meta(meta)
            store.write_meta(meta)
            sync = TasksSync(central, "proj", base=base, store=store)
            # Act
            sync.push()
            # Assert: flushed record appears in central copy
            self.assertTrue((central / "proj" / "tasks" / "records" / "AB12CD34.json").is_file())

    def test_given_store_when_pull_then_store_rebuilt(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            tasks_dir = base / ".laaw" / "tasks"
            tasks_dir.mkdir(parents=True)
            central = Path(tmp) / "central"
            (central / "proj" / "tasks" / "records").mkdir(parents=True)
            (central / "proj" / "tasks" / "records" / "AB12CD34.json").write_text(json.dumps({"id": "AB12CD34", "status": "done", "name": "demo", "description": "", "type": "simple", "dependencies": [], "parent": None}))
            store = TaskStore(tasks_dir)
            sync = TasksSync(central, "proj", base=base, store=store)
            # Act
            sync.pull(force=True)
            # Assert: store memory reflects the pulled state
            self.assertIn("AB12CD34", store.meta_ids())
            self.assertEqual(store.get("AB12CD34").status, "done")


if __name__ == "__main__":
    unittest.main()
