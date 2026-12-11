"""Tests for Cli dispatch."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from laaw.cli import run
from laaw.ledger import TaskStore, add_task, plan_task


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

    def test_given_sync_workflow_when_run_then_dispatches_to_workflow_sync(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # Act
            run(["sync", "workflow", str(target)])
            # Assert
            base = target / ".laaw"
            self.assertTrue((base / "workflow" / "workflow.md").is_file())
            self.assertTrue((base / "tasks" / "_tasks.md").is_file())
            self.assertTrue((base / "context" / "_index.md").is_file())

    def test_given_sync_skills_when_run_then_dispatches_to_skills_sync(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            # Act
            run(["sync", "skills", str(dest)])
            # Assert
            self.assertTrue((dest / "plan-task" / "SKILL.md").is_file())
            self.assertTrue((dest / "gather-context" / "SKILL.md").is_file())

    def test_given_task_add_when_run_then_creates_record_only_and_prints_row(self) -> None:
        # Arrange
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
                    run(["task", "add", "Dispatch Task"])
                captured = out.getvalue()
                # Assert
                tasks = target / ".laaw" / "tasks"
                records = list((tasks / "records").glob("*.json"))
                self.assertEqual(len(records), 1)
                working_dirs = [d for d in tasks.iterdir() if d.is_dir() and d.name != "records"]
                self.assertEqual(working_dirs, [])
                task_id = json.loads(records[0].read_text())["id"]
                self.assertIn(task_id, captured)  # the printed row contains the ID
                self.assertTrue((tasks / "_tasks.md").is_file())  # re-rendered
            finally:
                os.chdir(str(orig_cwd))

    def test_given_task_delete_when_run_then_view_no_longer_lists_the_task(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                run(["task", "add", "Doomed Task"])
                record_file = next((target / ".laaw" / "tasks" / "records").glob("*.json"))
                task_id = json.loads(record_file.read_text())["id"]
                self.assertIn(task_id, (target / ".laaw" / "tasks" / "_tasks.md").read_text())
                # Act
                run(["task", "status", task_id, "cancelled"])
                run(["task", "delete", task_id])
                view = (target / ".laaw" / "tasks" / "_tasks.md").read_text()
            finally:
                os.chdir(str(orig_cwd))
        # Assert
        self.assertNotIn(task_id, view)

    def test_given_task_add_under_unplanned_parent_when_run_then_exits_with_planned_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            _seed_ledger = TaskStore(target / ".laaw" / "tasks")
            parent_id = add_task(_seed_ledger, "Parent St", type="supertask").id
            _seed_ledger.flush()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert
                with self.assertRaises(SystemExit) as ctx:
                    run(["task", "add", "Sub Task", "--parent", parent_id])
                self.assertIn(f"parent must be planned before adding subtasks: {parent_id}", str(ctx.exception))
            finally:
                os.chdir(str(orig_cwd))

    def test_given_task_add_subtask_of_planned_supertask_when_run_then_record_in_flat_records(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".laaw" / "tasks").mkdir(parents=True)
            tasks = target / ".laaw" / "tasks"
            ledger = TaskStore(tasks)
            parent_id = add_task(ledger, "Parent St", type="supertask").id
            plan_task(ledger, parent_id)
            ledger.flush()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                run(["task", "add", "Sub Task", "--parent", parent_id])
                # Assert
                records = list((tasks / "records").glob("*.json"))
                sub_records = [r for r in records if json.loads(r.read_text())["parent"] == parent_id]
                self.assertEqual(len(sub_records), 1)
                self.assertTrue(records[0].parent.name == "records")
            finally:
                os.chdir(str(orig_cwd))

    def test_given_tasks_render_when_run_then_renders_tables_from_records(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = target / ".laaw" / "tasks"
            tasks.mkdir(parents=True)
            _seed_ledger = TaskStore(tasks)
            task_id = add_task(_seed_ledger, "Rendered Task").id
            _seed_ledger.flush()
            orig_cwd = Path.cwd()
            import os
            os.chdir(str(target))
            try:
                # Act
                run(["tasks", "render"])
                # Assert
                table = (tasks / "_tasks.md").read_text()
                self.assertIn(task_id, table)
                self.assertIn("Rendered Task", table)
            finally:
                os.chdir(str(orig_cwd))


class CliTasksListTests(unittest.TestCase):
    """`laaw tasks list [id]` — read-only stdout tree."""

    def _run_in(self, cwd: Path, argv: list[str]) -> str:
        orig_cwd = Path.cwd()
        os.chdir(str(cwd))
        try:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                run(argv)
            return buffer.getvalue()
        finally:
            os.chdir(str(orig_cwd))

    def test_given_empty_ledger_when_list_then_prints_nothing(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            tasks = Path(tmp) / ".laaw" / "tasks"
            tasks.mkdir(parents=True)
            # Act
            output = self._run_in(Path(tmp), ["tasks", "list"])
        # Assert
        self.assertEqual(output, "")

    def test_given_supertask_with_subtask_when_list_then_indented_tree(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            tasks = Path(tmp) / ".laaw" / "tasks"
            tasks.mkdir(parents=True)
            store = TaskStore(tasks)
            parent = add_task(store, "Parent", type="supertask")
            plan_task(store, parent.id)
            store.flush()
            child = add_task(store, "Child", parent=parent.id)
            store.flush()
            # Act
            output = self._run_in(Path(tmp), ["tasks", "list"])
        # Assert
        self.assertIn(f"## {parent.id} · Parent", output)
        self.assertIn(f"  ### {child.id} · Child", output)
        self.assertIn("- **Type**: `supertask`", output)

    def test_given_id_when_list_then_narrows_to_subtree(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            tasks = Path(tmp) / ".laaw" / "tasks"
            tasks.mkdir(parents=True)
            store = TaskStore(tasks)
            parent = add_task(store, "Parent", type="supertask")
            plan_task(store, parent.id)
            store.flush()
            child = add_task(store, "Child", parent=parent.id)
            store.flush()
            # Act
            output = self._run_in(Path(tmp), ["tasks", "list", child.id])
        # Assert
        self.assertIn(f"## {child.id} · Child", output)
        self.assertNotIn("Parent", output)

    def test_given_unknown_id_when_list_then_exits_with_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            tasks = Path(tmp) / ".laaw" / "tasks"
            tasks.mkdir(parents=True)
            # Act / Assert
            with self.assertRaises(SystemExit) as ctx:
                self._run_in(Path(tmp), ["tasks", "list", "NOPE"])
        self.assertEqual(ctx.exception.code, "error: task not found: NOPE")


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
            _seed_ledger = TaskStore(tasks)
            task_id = add_task(_seed_ledger, "Demo").id
            _seed_ledger.flush()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    run(["task", "status", task_id, "planning"])
                captured = out.getvalue()
                # Assert
                records = list((tasks / "records").glob("*.json"))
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
            _seed_ledger = TaskStore(tasks)
            task_id = add_task(_seed_ledger, "Demo").id
            _seed_ledger.flush()
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                run(["task", "status", task_id, "planning"])
                # Assert
                self.assertTrue((central / "proj" / "tasks").is_dir())
                self.assertTrue(any((central / "proj" / "tasks").iterdir()))
            finally:
                os.chdir(str(orig_cwd))

    def _push_target(self, tmp: str) -> tuple[Path, Path, str]:
        """A target wired to a central repo, with one seeded task."""
        target = Path(tmp)
        tasks = self._setup(tmp)
        central = Path(tmp) / "central"
        central.mkdir()
        (target / ".laaw" / "config.json").write_text(
            json.dumps({"central_repo": str(central), "project": "proj"})
        )
        store = TaskStore(tasks)
        task_id = add_task(store, "Demo").id
        store.flush()
        return target, central, task_id

    def _pushed(self, central: Path, task_id: str) -> Path:
        return central / "proj" / "tasks" / "records" / f"{task_id}.json"

    def test_given_pointer_when_task_add_then_auto_push(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target, central, _ = self._push_target(tmp)
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                run(["task", "add", "Fresh"])
                # Assert
                pushed = list((central / "proj" / "tasks" / "records").glob("*.json"))
                self.assertEqual(len(pushed), 2)
            finally:
                os.chdir(str(orig_cwd))

    def test_given_pointer_when_task_edit_then_auto_push(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target, central, task_id = self._push_target(tmp)
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                run(["task", "edit", task_id, "--description", "edited"])
                # Assert
                self.assertIn("edited", self._pushed(central, task_id).read_text())
            finally:
                os.chdir(str(orig_cwd))

    def test_given_pointer_when_task_delete_then_auto_push(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target, central, task_id = self._push_target(tmp)
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                run(["task", "status", task_id, "cancelled"])
                run(["task", "delete", task_id])
                # Assert
                self.assertFalse(self._pushed(central, task_id).exists())
            finally:
                os.chdir(str(orig_cwd))

    def test_given_invalid_status_when_task_status_then_exits(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = self._setup(str(target))
            task_id = add_task(TaskStore(tasks), "Demo").id
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert
                with self.assertRaises(SystemExit):
                    run(["task", "status", task_id, "bogus"])
            finally:
                os.chdir(str(orig_cwd))


class CliFailureIsolationTests(unittest.TestCase):
    def test_given_failed_command_when_run_then_tasks_tree_untouched(self) -> None:
        # Arrange: a valid task on disk; the command will fail (unknown status)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            tasks = self._setup(str(target))
            seed = TaskStore(tasks)
            task_id = add_task(seed, "Demo").id
            seed.flush()
            before = sorted(p.read_text() for p in tasks.rglob("*") if p.is_file())
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert: the command exits with an error
                with self.assertRaises(SystemExit):
                    run(["task", "status", task_id, "bogus"])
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
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act & Assert
                with self.assertRaises(SystemExit):
                    run(["sync", "tasks", "push"])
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
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                run(["sync", "tasks", "push"])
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
            orig_cwd = Path.cwd()
            os.chdir(str(target))
            try:
                # Act
                run(["sync", "tasks", "pull"])
                # Assert
                self.assertEqual((local_tasks / "_tasks.md").read_text(), "# Task table\n")
            finally:
                os.chdir(str(orig_cwd))


if __name__ == "__main__":
    unittest.main()
