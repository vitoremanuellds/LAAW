"""Tests for the typed namespace accessors and from_namespace conversions.

Each test parses a representative argv and converts it, so every parser dest
read by a conversion is exercised (a missing or renamed dest fails here).
"""

import argparse
import unittest
from pathlib import Path

from laaw.cli.parser import build_parser
from laaw.cli.types import (
    SetupArgs,
    SyncSkillsArgs,
    SyncTasksArgs,
    SyncWorkflowArgs,
    action_of,
    command_of,
)


def parse(argv: list[str]) -> argparse.Namespace:
    """Parse `argv` with the real `laaw` parser."""
    return build_parser().parse_args(argv)


class DispatchAccessorTests(unittest.TestCase):
    def test_command_and_action_read_from_parsed_argv(self) -> None:
        # Arrange
        args = parse(["sync", "tasks", "push"])

        # Act / Assert
        self.assertEqual(command_of(args), "sync")
        self.assertEqual(action_of(args), "tasks")


class SyncConversionsTests(unittest.TestCase):
    def test_sync_workflow_path_is_expanded(self) -> None:
        # Arrange
        args = parse(["sync", "workflow", "/tmp/target"])

        # Act
        parsed = SyncWorkflowArgs.from_namespace(args)

        # Assert
        self.assertEqual(parsed.path, Path("/tmp/target").resolve())

    def test_sync_skills_path_is_expanded(self) -> None:
        # Arrange
        args = parse(["sync", "skills", "/tmp/skills"])

        # Act
        parsed = SyncSkillsArgs.from_namespace(args)

        # Assert
        self.assertEqual(parsed.path, Path("/tmp/skills").resolve())

    def test_sync_tasks_push_force_reads_subaction_and_flag(self) -> None:
        # Arrange
        args = parse(["sync", "tasks", "push", "--force"])

        # Act
        parsed = SyncTasksArgs.from_namespace(args)

        # Assert
        self.assertEqual(parsed.subaction, "push")
        self.assertTrue(parsed.force)

    def test_sync_tasks_pull_defaults_force_off(self) -> None:
        # Arrange
        args = parse(["sync", "tasks", "pull"])

        # Act
        parsed = SyncTasksArgs.from_namespace(args)

        # Assert
        self.assertEqual(parsed.subaction, "pull")
        self.assertFalse(parsed.force)


class SetupConversionsTests(unittest.TestCase):
    def test_setup_reads_all_options(self) -> None:
        # Arrange
        args = parse(
            [
                "setup",
                "/tmp/project",
                "--workflow",
                "wf",
                "--skills",
                "sk",
                "--no-agents-md",
                "--tasks-repo",
                "repo",
                "--tasks-dir",
                "dir",
            ]
        )

        # Act
        parsed = SetupArgs.from_namespace(args)

        # Assert
        self.assertEqual(parsed.path, Path("/tmp/project").resolve())
        self.assertEqual(parsed.workflow, "wf")
        self.assertEqual(parsed.skills, "sk")
        self.assertTrue(parsed.no_agents_md)
        self.assertEqual(parsed.tasks_repo, "repo")
        self.assertEqual(parsed.tasks_dir, "dir")


if __name__ == "__main__":
    unittest.main()