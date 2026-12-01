"""Tests for Cli dispatch."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from laaw.cli import Cli
from laaw.ledger import Ledger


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

    def test_given_task_add_when_run_then_creates_record_only_and_prints_row(self) -> None:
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
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    cli.run(["task", "add", "Dispatch Task"])
                captured = out.getvalue()
                # Assert
                tasks = target / ".laaw" / "tasks"
                records = list((tasks / "meta").glob("*.json"))
                self.assertEqual(len(records), 1)
                working_dirs = [d for d in tasks.iterdir() if d.is_dir() and d.name != "meta"]
                self.assertEqual(working_dirs, [])
                task_id = json.loads(records[0].read_text())["id"]
                self.assertIn(task_id, captured)  # the printed row contains the ID
                self.assertTrue((tasks / "_tasks.md").is_file())  # re-rendered
            finally:
                os.chdir(str(orig_cwd))

    def test_given_task_add_under_unplanned_parent_when_run_then_exits_with_planned_error(self) -> None:
        # Arrange
        cli = Cli()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            _seed_ledger = Ledger(target / ".laaw" / "tasks")
            parent_id = _seed_ledger.create("Parent St", type="supertask").id
            _seed_ledger.store.flush()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert
                with self.assertRaises(SystemExit) as ctx:
                    cli.run(["task", "add", "Sub Task", "--parent", parent_id])
                self.assertIn(f"parent must be planned before adding subtasks: {parent_id}", str(ctx.exception))
            finally:
                os.chdir(str(orig_cwd))

    def test_given_task_add_subtask_of_planned_supertask_when_run_then_records_in_parent_meta(self) -> None:
        # Arrange
        cli = Cli()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            tasks = target / ".laaw" / "tasks"
            ledger = Ledger(tasks)
            parent_id = ledger.create("Parent St", type="supertask").id
            ledger.plan(parent_id)
            ledger.store.flush()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                cli.run(["task", "add", "Sub Task", "--parent", parent_id])
                # Assert
                parent_folder = next(p for p in tasks.iterdir() if p.is_dir() and p.name.startswith(parent_id))
                records = list((parent_folder / "meta").glob("*.json"))
                self.assertEqual(len(records), 1)
                self.assertEqual(json.loads(records[0].read_text())["parent"], parent_id)
                self.assertFalse((tasks / "meta" / f"{records[0].name}").is_file())
            finally:
                os.chdir(str(orig_cwd))

    def test_given_tasks_render_when_run_then_renders_tables_from_records(self) -> None:
        # Arrange
        cli = Cli()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = target / ".laaw" / "tasks"
            tasks.mkdir(parents=True)
            _seed_ledger = Ledger(tasks)
            task_id = _seed_ledger.create("Rendered Task").id
            _seed_ledger.store.flush()
            orig_cwd = Path.cwd()
            import os
            os.chdir(str(target))
            try:
                # Act
                cli.run(["tasks", "render"])
                # Assert
                table = (tasks / "_tasks.md").read_text()
                self.assertIn(task_id, table)
                self.assertIn("Rendered Task", table)
            finally:
                os.chdir(str(orig_cwd))


class CliTaskStatusTests(unittest.TestCase):
    def _setup(self, tmp: str) -> Path:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        return tasks

    def test_given_valid_status_when_task_status_then_meta_updated_and_tables_rendered_and_row_printed(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = self._setup(str(target))
            _seed_ledger = Ledger(tasks)
            task_id = _seed_ledger.create("Demo").id
            _seed_ledger.store.flush()
            cli = Cli()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    cli.run(["task", "status", task_id, "planning"])
                captured = out.getvalue()
                # Assert
                records = list((tasks / "meta").glob("*.json"))
                self.assertEqual(len(records), 1)
                self.assertEqual(json.loads(records[0].read_text())["status"], "planning")
                self.assertTrue((tasks / "_tasks.md").is_file())
                self.assertIn(task_id, (tasks / "_tasks.md").read_text())
                self.assertIn("skipped sync push", captured)
                # the printed row contains the task ID and the new status
                self.assertIn(task_id, captured)
                self.assertIn("planning", captured)
            finally:
                os.chdir(str(orig_cwd))

    def test_given_valid_status_and_config_when_task_status_then_auto_push(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = self._setup(str(target))
            central = Path(tmp) / "central"
            central.mkdir()
            (target / ".laaw" / "config.json").write_text(json.dumps({"central_repo": str(central), "project": "proj"}))
            _seed_ledger = Ledger(tasks)
            task_id = _seed_ledger.create("Demo").id
            _seed_ledger.store.flush()
            cli = Cli()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                cli.run(["task", "status", task_id, "planning"])
                # Assert
                self.assertTrue((central / "proj" / "tasks").is_dir())
                self.assertTrue(any((central / "proj" / "tasks").iterdir()))
            finally:
                os.chdir(str(orig_cwd))

    def test_given_invalid_status_when_task_status_then_exits(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = self._setup(str(target))
            task_id = Ledger(tasks).create("Demo").id
            cli = Cli()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert
                with self.assertRaises(SystemExit):
                    cli.run(["task", "status", task_id, "bogus"])
            finally:
                os.chdir(str(orig_cwd))


class CliFailureIsolationTests(unittest.TestCase):
    def test_given_failed_command_when_run_then_tasks_tree_untouched(self) -> None:
        # Arrange: a valid task on disk; the command will fail (unknown status)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = self._setup(str(target))
            seed = Ledger(tasks)
            task_id = seed.create("Demo").id
            seed.store.flush()
            before = sorted(p.read_text() for p in tasks.rglob("*") if p.is_file())
            cli = Cli()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert: the command exits with an error
                with self.assertRaises(SystemExit):
                    cli.run(["task", "status", task_id, "bogus"])
                # Assert: nothing on disk changed (no flush after a failed command)
                after = sorted(p.read_text() for p in tasks.rglob("*") if p.is_file())
                self.assertEqual(before, after)
            finally:
                os.chdir(str(orig_cwd))

    def _setup(self, tmp: str) -> Path:
        tasks = Path(tmp) / ".laaw" / "tasks"
        tasks.mkdir(parents=True)
        return tasks


class CliSyncTasksTests(unittest.TestCase):
    def test_given_no_config_when_sync_tasks_push_then_exits_with_config_missing_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            cli = Cli()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert
                with self.assertRaises(SystemExit):
                    cli.run(["sync", "tasks", "push"])
            finally:
                os.chdir(str(orig_cwd))

    def test_given_config_when_sync_tasks_push_then_pushes(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            central = Path(tmp) / "central"
            central.mkdir()
            (target / ".laaw" / "config.json").write_text(json.dumps({"central_repo": str(central), "project": "proj"}))
            cli = Cli()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                cli.run(["sync", "tasks", "push"])
                # Assert
                self.assertTrue((central / "proj" / "tasks").is_dir())
            finally:
                os.chdir(str(orig_cwd))

    def test_given_config_when_sync_tasks_pull_then_pulls(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            local_tasks = target / ".laaw" / "tasks"
            local_tasks.mkdir(parents=True)
            central = Path(tmp) / "central"
            (central / "proj" / "tasks").mkdir(parents=True)
            (central / "proj" / "tasks" / "_tasks.md").write_text("# Task table\n")
            (target / ".laaw" / "config.json").write_text(json.dumps({"central_repo": str(central), "project": "proj"}))
            cli = Cli()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                cli.run(["sync", "tasks", "pull"])
                # Assert
                self.assertEqual((local_tasks / "_tasks.md").read_text(), "# Task table\n")
            finally:
                os.chdir(str(orig_cwd))


if __name__ == "__main__":
    unittest.main()
