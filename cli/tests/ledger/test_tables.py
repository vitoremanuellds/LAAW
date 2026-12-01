"""Tests for the table rendering helpers."""

import unittest
from pathlib import Path

from laaw.ledger.records import TaskMeta


def _meta(id="T1-00001", name="Task one", description="desc", type="simple", deps=None, parent=None):
    return TaskMeta(
        id=id, status="not-planned", name=name, description=description, type=type,
        dependencies=deps or [], parent=parent, folder=Path(),
    )


class RowForTests(unittest.TestCase):
    def test_given_simple_task_when_row_for_then_returns_single_row(self) -> None:
        # Arrange
        meta = _meta(id="ABCD-00001", name="Add login", description="adds a login endpoint")
        # Act
        row = row_for(meta)
        # Assert
        self.assertIn("ABCD-00001", row)
        self.assertIn("not-planned", row)
        self.assertIn("Add login", row)
        self.assertIn("simple", row)

    def test_given_task_with_deps_when_row_for_then_joins_deps(self) -> None:
        # Arrange
        meta = _meta(deps=["X1-00001", "X2-00002"])
        # Act
        row = row_for(meta)
        # Assert
        self.assertIn("X1-00001, X2-00002", row)


class TableTests(unittest.TestCase):
    def test_given_empty_list_when_table_then_returns_header_only(self) -> None:
        # Act
        result = table([])
        # Assert
        self.assertIn("| ID | Status | Name | Description | Type | Dependencies |", result)

    def test_given_tasks_when_table_then_includes_all_rows(self) -> None:
        # Arrange
        tasks = [_meta(id="A1-00001", name="Task A"), _meta(id="B2-00002", name="Task B")]
        # Act
        result = table(tasks)
        # Assert
        self.assertIn("A1-00001", result)
        self.assertIn("B2-00002", result)


from laaw.ledger.tables import row_for, table
