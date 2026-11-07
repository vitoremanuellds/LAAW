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


if __name__ == "__main__":
    unittest.main()
