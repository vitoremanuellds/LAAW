"""Tests for task view rendering (list-format entries and views)."""

from __future__ import annotations

import tempfile
import unittest
from typing import override
from pathlib import Path

from laaw.constants import COMMA_SPACE, FOLDER_SEP, SUBTASKS_FILE, TASKS_INDEX_FILE
from laaw.ledger import TaskStore, add_task, plan_task, render_views, task_entry, task_list, task_tree
from laaw.ledger.records import TaskRecord


def _make_record(
    id: str = "25-01-15-1430",
    status: str = "not-planned",
    name: str = "Demo Task",
    description: str = "A demo task.",
    type: str = "simple",
    dependencies: list[str] | None = None,
    parent: str | None = None,
) -> TaskRecord:
    return TaskRecord(
        id=id,
        status=status,
        name=name,
        description=description,
        type=type,
        dependencies=list(dependencies or []),
        parent=parent,
    )


class TaskEntryTests(unittest.TestCase):
    """List-format entry builders."""

    def test_given_simple_task_when_entry_then_includes_all_fields(self) -> None:
        # Arrange
        record = _make_record()
        # Act
        entry = task_entry(record, include_type=True)
        # Assert
        self.assertIn("## 25-01-15-1430 · Demo Task", entry)
        self.assertIn("## 25-01-15-1430 · Demo Task", entry)
        self.assertIn("- **Description**: A demo task.", entry)
        self.assertIn("- **Status**: `not-planned`", entry)
        self.assertIn("- **Type**: `simple`", entry)
        self.assertIn("- **Dependencies**: none", entry)
        self.assertIn(f"- **Folder**: `25-01-15-1430{FOLDER_SEP}demo-task`", entry)

    def test_given_task_with_deps_when_entry_then_joins_deps(self) -> None:
        # Arrange
        record = _make_record(dependencies=["a", "b"])
        # Act
        entry = task_entry(record, include_type=True)
        # Assert
        self.assertIn(f"- **Dependencies**: " + COMMA_SPACE.join([f"`{d}`" for d in ['a', 'b']]), entry)

    def test_given_subtask_when_entry_then_folder_is_relative_to_parent(self) -> None:
        # Arrange
        record = _make_record(id="25-01-15-1431", name="Sub One")
        # Act
        entry = task_entry(record, parent_folder=f"25-01-15-1430{FOLDER_SEP}parent")
        # Assert
        self.assertIn(f"- **Folder**: `25-01-15-1430{FOLDER_SEP}parent/25-01-15-1431{FOLDER_SEP}sub-one`", entry)
        self.assertNotIn("**Type**", entry)


class TaskListTests(unittest.TestCase):
    """Full view (heading + sorted entries)."""

    def test_given_no_tasks_when_list_then_returns_empty_view(self) -> None:
        # Act
        result = task_list([])
        # Assert
        self.assertEqual("# Tasks", result.rstrip())

    def test_given_tasks_when_list_then_sorts_by_id_and_includes_type(self) -> None:
        # Arrange
        records = [_make_record(id="25-01-15-1431"), _make_record(id="25-01-15-1430")]
        # Act
        result = task_list(records, include_type=True)
        # Assert
        first_pos = result.find("## 25-01-15-1430")
        second_pos = result.find("## 25-01-15-1431")
        self.assertGreaterEqual(first_pos, 0)
        self.assertLess(first_pos, second_pos)


class TaskTreeTests(unittest.TestCase):
    """Stdout tree builder."""

    def test_given_no_tasks_when_tree_then_returns_empty(self) -> None:
        self.assertEqual(task_tree([]), "")

    def test_given_top_tasks_when_tree_then_sorted_without_description(self) -> None:
        records = [_make_record(id="25-01-15-1431", name="Second"), _make_record(id="25-01-15-1430", name="First")]
        result = task_tree(records)
        self.assertLess(result.find("## 25-01-15-1430"), result.find("## 25-01-15-1431"))
        self.assertNotIn("Description", result)

    def test_given_subtask_when_tree_then_indented_under_parent(self) -> None:
        parent = _make_record(id="25-01-15-1430", name="Parent", type="supertask")
        child = _make_record(id="25-01-15-1431", name="Child", parent=parent.id)
        result = task_tree([child, parent])
        self.assertIn("## 25-01-15-1430 · Parent", result)
        self.assertIn("- **Type**: `supertask`", result)
        self.assertIn("  ### 25-01-15-1431 · Child", result)
        self.assertIn(f"  - **Folder**: `25-01-15-1430{FOLDER_SEP}parent/25-01-15-1431{FOLDER_SEP}child`", result)
        self.assertNotIn("- **Type**: `simple`", result)

    def test_given_focus_when_tree_then_only_subtree_at_top_level(self) -> None:
        parent = _make_record(id="25-01-15-1430", name="Parent", type="supertask")
        other = _make_record(id="25-01-15-1429", name="Other")
        child = _make_record(id="25-01-15-1431", name="Child", parent=parent.id)
        result = task_tree([parent, other, child], focus_id=parent.id)
        self.assertIn("## 25-01-15-1430 · Parent", result)
        self.assertIn("  ### 25-01-15-1431 · Child", result)
        self.assertNotIn("Other", result)

    def test_given_finished_tasks_when_tree_then_hidden_by_default(self) -> None:
        finished = _make_record(id="25-01-15-1430", status="done", name="Finished")
        abandoned = _make_record(id="25-01-15-1431", status="cancelled", name="Abandoned")
        live = _make_record(id="25-01-15-1432", name="Live")
        result = task_tree([finished, abandoned, live])
        self.assertIn("## 25-01-15-1432 · Live", result)
        self.assertNotIn("Finished", result)
        self.assertNotIn("Abandoned", result)

    def test_given_include_finished_when_tree_then_every_status_prints(self) -> None:
        finished = _make_record(id="25-01-15-1430", status="done", name="Finished")
        abandoned = _make_record(id="25-01-15-1431", status="cancelled", name="Abandoned")
        live = _make_record(id="25-01-15-1432", name="Live")
        result = task_tree([finished, abandoned, live], include_finished=True)
        self.assertIn("## 25-01-15-1430 · Finished", result)
        self.assertIn("## 25-01-15-1431 · Abandoned", result)
        self.assertIn("## 25-01-15-1432 · Live", result)

    def test_given_finished_supertask_with_live_child_when_tree_then_parent_kept(self) -> None:
        # Arrange — the finished parent stays so the live subtask keeps its place.
        parent = _make_record(id="25-01-15-1430", status="done", name="Parent", type="supertask")
        live_child = _make_record(id="25-01-15-1431", name="Live", parent=parent.id)
        done_child = _make_record(id="25-01-15-1432", status="done", name="Finished", parent=parent.id)
        # Act
        result = task_tree([parent, live_child, done_child])
        # Assert
        self.assertIn("## 25-01-15-1430 · Parent", result)
        self.assertIn("  ### 25-01-15-1431 · Live", result)
        self.assertNotIn("Finished", result)

    def test_given_kept_ancestor_when_tree_then_folder_path_is_still_full(self) -> None:
        # Arrange
        parent = _make_record(id="25-01-15-1430", status="cancelled", name="Parent", type="supertask")
        child = _make_record(id="25-01-15-1431", name="Live", parent=parent.id)
        # Act
        result = task_tree([child, parent])
        # Assert
        self.assertIn(
            f"  - **Folder**: `25-01-15-1430{FOLDER_SEP}parent/25-01-15-1431{FOLDER_SEP}live`",
            result,
        )

    def test_given_finished_supertask_with_only_finished_children_when_tree_then_subtree_hidden(self) -> None:
        # Arrange
        parent = _make_record(id="25-01-15-1430", status="done", name="Parent", type="supertask")
        child = _make_record(id="25-01-15-1431", status="cancelled", name="Child", parent=parent.id)
        # Act
        result = task_tree([child, parent])
        # Assert
        self.assertEqual(result, "")

    def test_given_focus_on_finished_task_when_tree_then_it_still_prints(self) -> None:
        # Arrange — naming an ID is an explicit request, so status does not hide it.
        finished = _make_record(id="25-01-15-1430", status="done", name="Finished")
        live = _make_record(id="25-01-15-1431", name="Live")
        # Act
        result = task_tree([finished, live], focus_id=finished.id)
        # Assert
        self.assertIn("## 25-01-15-1430 · Finished", result)
        self.assertNotIn("Live", result)

    def test_given_nested_when_tree_then_folder_paths_are_full(self) -> None:
        grandchild = _make_record(id="25-01-15-1432", name="Grand", parent="25-01-15-1431")
        child = _make_record(id="25-01-15-1431", name="Child", parent="25-01-15-1430")
        parent = _make_record(id="25-01-15-1430", name="Parent", type="supertask")
        result = task_tree([grandchild, child, parent])
        self.assertIn(
            f"    - **Folder**: `25-01-15-1430{FOLDER_SEP}parent/25-01-15-1431{FOLDER_SEP}child/25-01-15-1432{FOLDER_SEP}grand`",
            result,
        )


class RenderViewsTests(unittest.TestCase):
    """_tasks.md and _subtasks.md regeneration."""

    _tmp: tempfile.TemporaryDirectory[str] | None = None
    store: TaskStore | None = None

    @override
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory[str]()
        self.store = TaskStore(Path(self._tmp.name))

    @override
    def tearDown(self) -> None:
        if self._tmp is not None:
            self._tmp.cleanup()

    def test_given_tasks_when_render_then_writes_views(self) -> None:
        # Arrange
        assert self.store is not None
        store = self.store
        parent = add_task(store, "Parent", type="supertask")
        plan_task(store, parent.id)
        store.flush()
        child = add_task(store, "Child", parent=parent.id)
        store.flush()
        # Act
        render_views(store)
        store.flush()
        # Assert
        tasks_view = (store.root / TASKS_INDEX_FILE).read_text()
        subtasks_view = (store.planned_folder(parent) / SUBTASKS_FILE).read_text()
        self.assertIn(f"## {parent.id} · Parent", tasks_view)
        self.assertIn("- **Type**: `supertask`", tasks_view)
        self.assertIn(f"## {child.id} · Child", subtasks_view)
        self.assertNotIn("**Type**", subtasks_view)

    def test_given_unplanned_supertask_when_render_then_no_subtasks_file(self) -> None:
        # Arrange
        assert self.store is not None
        store = self.store
        parent = add_task(store, "Parent", type="supertask")
        store.flush()
        # Act
        render_views(store)
        store.flush()
        # Assert
        self.assertFalse((store.planned_folder(parent) / SUBTASKS_FILE).exists())


if __name__ == "__main__":
    unittest.main()
