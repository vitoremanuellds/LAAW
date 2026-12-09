"""Tests for the status transition graph, the dependency gate, and deletion."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from laaw.constants import ALLOWED_TRANSITIONS, DEFAULT_STATUS, STATUSES
from laaw.ledger import TaskStore, delete_task, set_status
from laaw.ledger.records import TaskRecord

LIVE_STATUSES = ("not-planned", "planning", "in-progress", "propagating-context")


def _store() -> TaskStore:
    """An empty store rooted in a throwaway directory."""
    return TaskStore(Path(tempfile.mkdtemp()) / "tasks")


def _add(
    store: TaskStore,
    task_id: str,
    status: str = DEFAULT_STATUS,
    deps: tuple[str, ...] = (),
    parent: str | None = None,
    task_type: str = "simple",
) -> TaskRecord:
    """Register a record in memory only — no disk write, no validation."""
    record = TaskRecord(
        id=task_id,
        status=status,
        name=task_id,
        description="",
        type=task_type,
        dependencies=list(deps),
        parent=parent,
        folder=store.record_path(task_id),
    )
    store.add_record(record)
    return record


class AllowedEdgeTests(unittest.TestCase):
    def test_given_source_when_edge_allowed_then_status_moves(self) -> None:
        for source, targets in ALLOWED_TRANSITIONS.items():
            for target in targets:
                with self.subTest(f"{source} -> {target}"):
                    # Arrange
                    store = _store()
                    _add(store, "T", status=source)
                    # Act
                    result = set_status(store, "T", target)
                    # Assert
                    self.assertEqual(result.status, target)
                    self.assertEqual(store.get("T").status, target)

    def test_given_every_status_when_listed_then_map_covers_all_six(self) -> None:
        # Arrange / Act
        keys = set(ALLOWED_TRANSITIONS)
        # Assert: the graph keys on exactly the statuses the CLI accepts
        self.assertEqual(keys, set(STATUSES))


class RefusedEdgeTests(unittest.TestCase):
    def test_given_source_when_edge_absent_then_fails_and_writes_nothing(self) -> None:
        for source in STATUSES:
            for target in STATUSES:
                if target in ALLOWED_TRANSITIONS[source]:
                    continue
                with self.subTest(f"{source} -> {target}"):
                    # Arrange
                    store = _store()
                    _add(store, "T", status=source)
                    # Act / Assert
                    with self.assertRaises(SystemExit):
                        set_status(store, "T", target)
                    self.assertEqual(store.get("T").status, source)


class MessageTests(unittest.TestCase):
    def test_given_illegal_edge_when_set_status_then_message_names_both(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T", status="done")
        # Act / Assert
        with self.assertRaises(SystemExit) as ctx:
            set_status(store, "T", "planning")
        self.assertEqual(str(ctx.exception), "error: invalid transition: done → planning")

    def test_given_corrupt_record_status_when_set_status_then_fails_cleanly(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T", status="banana")
        # Act / Assert: exit 1 with a message, not a KeyError traceback
        with self.assertRaises(SystemExit) as ctx:
            set_status(store, "T", "planning")
        self.assertEqual(
            str(ctx.exception),
            "error: record has an unknown status: T (status=banana)",
        )

    def test_given_unlisted_status_value_when_set_status_then_fails(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T")
        # Act / Assert
        with self.assertRaises(SystemExit):
            set_status(store, "T", "bogus")

    def test_given_unknown_id_when_set_status_then_fails(self) -> None:
        # Arrange
        store = _store()
        # Act / Assert
        with self.assertRaises(SystemExit):
            set_status(store, "NOPE", "planning")


class DependencyGateTests(unittest.TestCase):
    def test_given_dependency_not_done_when_in_progress_then_refused(self) -> None:
        for dep_status in (*LIVE_STATUSES, "cancelled"):
            with self.subTest(dep_status):
                # Arrange
                store = _store()
                _add(store, "D", status=dep_status)
                _add(store, "T", status="planning", deps=("D",))
                # Act / Assert
                with self.assertRaises(SystemExit) as ctx:
                    set_status(store, "T", "in-progress")
                self.assertEqual(str(ctx.exception), "error: dependencies not done: D")
                self.assertEqual(store.get("T").status, "planning")

    def test_given_dependency_done_when_in_progress_then_allowed(self) -> None:
        # Arrange
        store = _store()
        _add(store, "D", status="done")
        _add(store, "T", status="planning", deps=("D",))
        # Act
        result = set_status(store, "T", "in-progress")
        # Assert
        self.assertEqual(result.status, "in-progress")

    def test_given_dependency_record_gone_when_in_progress_then_refused(self) -> None:
        # Arrange: a dangling dependency can never be satisfied
        store = _store()
        _add(store, "T", status="planning", deps=("GONE",))
        # Act / Assert
        with self.assertRaises(SystemExit):
            set_status(store, "T", "in-progress")

    def test_given_rework_when_back_into_in_progress_then_gate_runs_again(self) -> None:
        # Arrange: the propagating-context -> in-progress edge is gated too
        store = _store()
        _add(store, "D", status="cancelled")
        _add(store, "T", status="propagating-context", deps=("D",))
        # Act / Assert
        with self.assertRaises(SystemExit):
            set_status(store, "T", "in-progress")

    def test_given_several_pending_when_in_progress_then_message_names_all(self) -> None:
        # Arrange
        store = _store()
        _add(store, "D1", status="planning")
        _add(store, "D2", status="in-progress")
        _add(store, "T", status="planning", deps=("D1", "D2"))
        # Act / Assert
        with self.assertRaises(SystemExit) as ctx:
            set_status(store, "T", "in-progress")
        self.assertEqual(str(ctx.exception), "error: dependencies not done: D1, D2")

    def test_given_no_dependencies_when_in_progress_then_allowed(self) -> None:
        # Arrange
        store = _store()
        _add(store, "T", status="planning")
        # Act / Assert
        self.assertEqual(set_status(store, "T", "in-progress").status, "in-progress")


class DeleteStatusTests(unittest.TestCase):
    def test_given_terminal_status_when_delete_then_record_removed(self) -> None:
        for status in ("cancelled", "done"):
            with self.subTest(status):
                # Arrange
                store = _store()
                _add(store, "T", status=status)
                # Act
                delete_task(store, "T")
                # Assert
                self.assertNotIn("T", store.record_ids())

    def test_given_live_status_when_delete_then_fails_naming_status(self) -> None:
        for status in LIVE_STATUSES:
            with self.subTest(status):
                # Arrange
                store = _store()
                _add(store, "T", status=status)
                # Act / Assert
                with self.assertRaises(SystemExit) as ctx:
                    delete_task(store, "T")
                self.assertEqual(
                    str(ctx.exception),
                    f"error: task is not deletable: T (status={status})",
                )
                self.assertIn("T", store.record_ids())

    def test_given_live_dependent_when_delete_then_fails_naming_it(self) -> None:
        # Arrange
        store = _store()
        _add(store, "D", status="done")
        _add(store, "T", status="in-progress", deps=("D",))
        # Act / Assert
        with self.assertRaises(SystemExit) as ctx:
            delete_task(store, "D")
        self.assertEqual(str(ctx.exception), "error: still depended on by: T")

    def test_given_only_done_dependents_when_delete_then_allowed(self) -> None:
        # Arrange
        store = _store()
        _add(store, "D", status="done")
        _add(store, "T", status="done", deps=("D",))
        # Act
        delete_task(store, "D")
        # Assert
        self.assertNotIn("D", store.record_ids())

    def test_given_supertask_with_subtasks_when_delete_then_fails_naming_them(self) -> None:
        # Arrange
        store = _store()
        _add(store, "S", status="done", task_type="supertask")
        _add(store, "C1", status="done", parent="S")
        _add(store, "C2", status="not-planned", parent="S")
        # Act / Assert
        with self.assertRaises(SystemExit) as ctx:
            delete_task(store, "S")
        self.assertEqual(
            str(ctx.exception),
            "error: supertask has subtask records:\n       C1, C2\n       (delete them first)",
        )
        self.assertIn("S", store.record_ids())

    def test_given_supertask_without_subtasks_when_delete_then_allowed(self) -> None:
        # Arrange
        store = _store()
        _add(store, "S", status="done", task_type="supertask")
        # Act
        delete_task(store, "S")
        # Assert
        self.assertNotIn("S", store.record_ids())


class NoWriteOnRefusalTests(unittest.TestCase):
    def test_given_refused_transition_when_flushed_then_disk_unchanged(self) -> None:
        # Arrange: a record on disk, then a transition the graph forbids
        store = _store()
        record = _add(store, "T", status="planning")
        store.write_record(record)
        store.flush()
        # Act
        with self.assertRaises(SystemExit):
            set_status(store, "T", "done")
        store.flush()
        # Assert
        on_disk = json.loads(store.record_path("T").read_text())
        self.assertEqual(on_disk["status"], "planning")


if __name__ == "__main__":
    unittest.main()