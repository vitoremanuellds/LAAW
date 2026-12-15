"""Tests for Cli dispatch."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from laaw.cli import run


class CliTests(unittest.TestCase):
    def test_given_help_flag_when_run_then_exits_zero(self) -> None:
        # Arrange
        # Act
        with self.assertRaises(SystemExit) as ctx:
            run(["--help"])
        # Assert
        self.assertEqual(ctx.exception.code, 0)

    def test_given_unknown_command_when_run_then_exits_two(self) -> None:
        # Arrange
        # Act
        with self.assertRaises(SystemExit) as ctx:
            run(["bogus"])
        # Assert
        self.assertEqual(ctx.exception.code, 2)

    def test_given_removed_command_when_run_then_exits_two(self) -> None:
        # Arrange
        # Act & Assert
        with self.assertRaises(SystemExit) as ctx:
            run(["task", "add", "Gone"])
        self.assertEqual(ctx.exception.code, 2)

    def test_given_sync_workflow_when_run_then_dispatches_to_workflow_sync(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # Act
            run(["sync", "workflow", str(target)])
            # Assert
            base = target / ".laaw"
            self.assertTrue((base / "workflow" / "workflow.md").is_file())
            self.assertTrue((base / "tasks").is_dir())
            self.assertTrue((base / "notes").is_dir())
            self.assertTrue((target / ".context" / "_index.md").is_file())
            self.assertIn(".laaw/", (target / ".gitignore").read_text())

    def test_given_sync_skills_when_run_then_dispatches_to_skills_sync(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            # Act
            run(["sync", "skills", str(dest)])
            # Assert
            self.assertTrue((dest / "plan" / "SKILL.md").is_file())
            self.assertTrue((dest / "gather-context" / "SKILL.md").is_file())


class CliSyncTasksTests(unittest.TestCase):
    def _run_in(self, cwd: Path, argv: list[str]) -> None:
        orig_cwd = Path.cwd()
        os.chdir(str(cwd))
        try:
            run(argv)
        finally:
            os.chdir(str(orig_cwd))

    def test_given_no_config_when_sync_tasks_push_then_exits_with_config_missing_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            # Act & Assert
            with self.assertRaises(SystemExit):
                self._run_in(target, ["sync", "tasks", "push"])

    def test_given_config_when_sync_tasks_push_then_pushes(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            central = Path(tmp) / "central"
            central.mkdir()
            (target / ".laaw" / "config.json").write_text(
                json.dumps({"central_repo": str(central), "project": "proj"})
            )
            # Act
            self._run_in(target, ["sync", "tasks", "push"])
            # Assert
            self.assertTrue((central / "proj" / "tasks").is_dir())

    def test_given_config_when_sync_tasks_pull_then_pulls(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            local_tasks = target / ".laaw" / "tasks"
            local_tasks.mkdir(parents=True)
            central = Path(tmp) / "central"
            task_dir = central / "proj" / "tasks" / "26-12-15-1540__demo"
            task_dir.mkdir(parents=True)
            (task_dir / "task.md").write_text("# Demo\n")
            (target / ".laaw" / "config.json").write_text(
                json.dumps({"central_repo": str(central), "project": "proj"})
            )
            # Act
            self._run_in(target, ["sync", "tasks", "pull"])
            # Assert
            pulled = local_tasks / "26-12-15-1540__demo" / "task.md"
            self.assertEqual(pulled.read_text(), "# Demo\n")


if __name__ == "__main__":
    unittest.main()