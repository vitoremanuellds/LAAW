"""Tests for Cli dispatch."""

import tempfile
import unittest
from pathlib import Path

from laaw.cli import Cli


class CliTests(unittest.TestCase):
    def test_given_help_flag_when_run_then_exits_zero(self) -> None:
        # Arrange
        cli = Cli()
        # Act
        with self.assertRaises(SystemExit) as ctx:
            cli.run(["--help"])
        # Assert
        self.assertEqual(ctx.exception.code, 0)

    def test_given_unknown_command_when_run_then_exits_two(self) -> None:
        # Arrange
        cli = Cli()
        # Act
        with self.assertRaises(SystemExit) as ctx:
            cli.run(["bogus"])
        # Assert
        self.assertEqual(ctx.exception.code, 2)

    def test_given_sync_workflow_when_run_then_dispatches_to_workflow_sync(self) -> None:
        # Arrange
        cli = Cli()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # Act
            cli.run(["sync", "workflow", str(target)])
            # Assert
            base = target / ".laaw"
            self.assertTrue((base / "workflow" / "workflow.md").is_file())
            self.assertTrue((base / "tasks" / "_tasks.md").is_file())
            self.assertTrue((base / "context" / "_index.md").is_file())

    def test_given_sync_skills_when_run_then_dispatches_to_skills_sync(self) -> None:
        # Arrange
        cli = Cli()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            # Act
            cli.run(["sync", "skills", str(dest)])
            # Assert
            self.assertTrue((dest / "plan-task" / "SKILL.md").is_file())
            self.assertTrue((dest / "gather-context" / "SKILL.md").is_file())

    def test_given_task_add_when_run_then_creates_folder(self) -> None:
        # Arrange
        cli = Cli()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            orig_cwd = Path.cwd()
            import os
            os.chdir(str(target))
            try:
                # Act
                cli.run(["task", "add", "Dispatch Task"])
                # Assert
                folders = list((target / ".laaw" / "tasks").iterdir())
                task_folders = [f for f in folders if f.is_dir() and f.name != "_tasks.md"]
                self.assertTrue(task_folders)
                meta_path = task_folders[0] / "meta.json"
                self.assertTrue(meta_path.is_file())
            finally:
                os.chdir(str(orig_cwd))

    def test_given_tasks_render_when_run_then_renders_tables(self) -> None:
        # Arrange
        cli = Cli()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            orig_cwd = Path.cwd()
            import os
            os.chdir(str(target))
            try:
                # Act
                cli.run(["tasks", "render"])
                # Assert
                self.assertTrue((target / ".laaw" / "tasks" / "_tasks.md").is_file())
            finally:
                os.chdir(str(orig_cwd))


if __name__ == "__main__":
    unittest.main()
