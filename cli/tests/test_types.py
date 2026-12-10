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
    TaskAddArgs,
    TaskDeleteArgs,
    TaskEditArgs,
    TaskStatusArgs,
    TasksListArgs,
    action_of,
    command_of,
)


def parse(argv: list[str]) -> argparse.Namespace:
    """Parse `argv` with the real `laaw` parser."""
    return build_parser().parse_args(argv)


class DispatchAccessorTests(unittest.TestCase):
    def test_command_and_action_read_from_parsed_argv(self) -> None:
        # Arrange
        args = parse(["task", "add", "Demo"])

        # Act / Assert
        self.assertEqual(command_of(args), "task")
        self.assertEqual(action_of(args), "add")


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


class TaskConversionsTests(unittest.TestCase):
    def test_task_add_reads_all_fields_with_defaults(self) -> None:
        # Arrange
        args = parse(["task", "add", "Demo", "--deps", "A, B", "--parent", "P"])

        # Act
        parsed = TaskAddArgs.from_namespace(args)

        # Assert
        self.assertEqual(parsed.name, "Demo")
        self.assertEqual(parsed.description, "")
        self.assertEqual(parsed.task_type, "simple")
        self.assertEqual(parsed.deps, ("A", "B"))
        self.assertEqual(parsed.parent, "P")

    def test_task_edit_reads_dep_dests(self) -> None:
        # Arrange
        args = parse(["task", "edit", "X", "--add-dep", "Y", "--remove-dep", "Z"])

        # Act
        parsed = TaskEditArgs.from_namespace(args)

        # Assert
        self.assertEqual(parsed.task_id, "X")
        self.assertEqual(parsed.add_dep, "Y")
        self.assertEqual(parsed.remove_dep, "Z")
        self.assertIsNone(parsed.name)

    def test_task_delete_and_status_read_the_id_positional(self) -> None:
        # Arrange
        delete_args = parse(["task", "delete", "ID"])
        status_args = parse(["task", "status", "ID", "done"])

        # Act
        deleted = TaskDeleteArgs.from_namespace(delete_args)
        status = TaskStatusArgs.from_namespace(status_args)

        # Assert
        self.assertEqual(deleted.task_id, "ID")
        self.assertEqual(status.task_id, "ID")
        self.assertEqual(status.status, "done")


class TasksAndSetupConversionsTests(unittest.TestCase):
    def test_tasks_list_id_is_optional(self) -> None:
        # Arrange / Act
        with_id = TasksListArgs.from_namespace(parse(["tasks", "list", "ID"]))
        without_id = TasksListArgs.from_namespace(parse(["tasks", "list"]))

        # Assert
        self.assertEqual(with_id.task_id, "ID")
        self.assertIsNone(without_id.task_id)

    def test_tasks_list_all_flag_defaults_off_and_widens(self) -> None:
        # Arrange / Act
        default = TasksListArgs.from_namespace(parse(["tasks", "list"]))
        widened = TasksListArgs.from_namespace(parse(["tasks", "list", "--all"]))

        # Assert
        self.assertFalse(default.all_tasks)
        self.assertTrue(widened.all_tasks)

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