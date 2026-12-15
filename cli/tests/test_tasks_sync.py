"""Tests for the tasks push/pull functions."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from laaw.constants import GIT_COMMIT_MSG
from laaw.sync.tasks import pull_tasks, push_tasks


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
            task_folder = tasks / "26-12-15-1540__demo"
            task_folder.mkdir()
            (task_folder / "task.md").write_text("# Demo\n")
            central = Path(tmp) / "central"
            central.mkdir()
            subprocess.run(("git", "init", "-q"), cwd=central, check=True, capture_output=True)
            subprocess.run(("git", "config", "user.email", "t@t"), cwd=central, check=True)
            subprocess.run(("git", "config", "user.name", "t"), cwd=central, check=True)
            # Act
            push_tasks(central, 'proj', base=base)
            # Assert
            self.assertTrue((central / "proj" / "tasks" / "26-12-15-1540__demo" / "task.md").is_file())
            log = subprocess.run(("git", "log", "--format=%s", "-n", "1"), cwd=central, capture_output=True, text=True)
            self.assertEqual(log.stdout.strip(), GIT_COMMIT_MSG.format(project="proj"))

    def test_given_local_tasks_and_plain_central_when_push_then_tree_copied_no_git(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            tasks = self._project(base)
            task_folder = tasks / "26-12-15-1540__demo"
            task_folder.mkdir()
            (task_folder / "task.md").write_text("# Demo\n")
            central = Path(tmp) / "central"
            central.mkdir()
            # Act
            push_tasks(central, 'proj', base=base)
            # Assert
            self.assertEqual((central / "proj" / "tasks" / "26-12-15-1540__demo" / "task.md").read_text(), "# Demo\n")
            self.assertFalse((central / ".git").exists())

    def test_given_missing_central_when_push_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            self._project(base)
            # Act & Assert
            with self.assertRaises(SystemExit):
                push_tasks(Path(tmp) / "no-such-central", "proj", base=base)

    def test_given_missing_local_tasks_when_push_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            (base / ".laaw").mkdir(parents=True)
            central = Path(tmp) / "central"
            central.mkdir()
            # Act & Assert
            with self.assertRaises(SystemExit):
                push_tasks(central, 'proj', base=base)


class TasksSyncPullTests(unittest.TestCase):
    def _central(self, tmp: Path) -> Path:
        central = tmp / "central"
        central.mkdir()
        task_folder = central / "proj" / "tasks" / "26-12-15-1540__demo"
        task_folder.mkdir(parents=True)
        (task_folder / "task.md").write_text("# Demo\n")
        return central

    def test_given_empty_local_when_pull_then_populated_from_central(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            (base / ".laaw" / "tasks").mkdir(parents=True)
            central = self._central(Path(tmp))
            # Act
            pull_tasks(central, 'proj', base=base)
            # Assert
            self.assertEqual((base / ".laaw" / "tasks" / "26-12-15-1540__demo" / "task.md").read_text(), "# Demo\n")

    def test_given_nonempty_local_when_pull_without_force_then_refused_and_untouched(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            local_tasks = base / ".laaw" / "tasks"
            local_tasks.mkdir(parents=True)
            stale = local_tasks / "26-12-15-0000__stale"
            stale.mkdir()
            (stale / "task.md").write_text("# Stale\n")
            central = self._central(Path(tmp))
            # Act & Assert
            with self.assertRaises(SystemExit):
                pull_tasks(central, 'proj', base=base)
            self.assertTrue(stale.is_dir())
            self.assertFalse((local_tasks / "26-12-15-1540__demo").exists())

    def test_given_nonempty_local_when_pull_with_force_then_replaced_by_central(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            local_tasks = base / ".laaw" / "tasks"
            local_tasks.mkdir(parents=True)
            stale = local_tasks / "26-12-15-0000__stale"
            stale.mkdir()
            (stale / "task.md").write_text("# Stale\n")
            central = self._central(Path(tmp))
            # Act
            pull_tasks(central, 'proj', base=base, force=True)
            # Assert
            self.assertFalse(stale.exists())
            self.assertTrue((local_tasks / "26-12-15-1540__demo" / "task.md").is_file())

    def test_given_missing_central_tasks_when_pull_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "project"
            (base / ".laaw" / "tasks").mkdir(parents=True)
            central = Path(tmp) / "central"
            central.mkdir()
            # Act & Assert
            with self.assertRaises(SystemExit):
                pull_tasks(central, 'proj', base=base)


if __name__ == "__main__":
    unittest.main()