"""Tests for WorkflowSync."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from laaw.constants import (
    CONTEXT_INDEX_TEMPLATE,
    GITIGNORE_ENTRIES,
)
from laaw.paths import CheckoutRoot
from laaw.sync.workflow import sync_workflow


def run_sync(target: Path) -> None:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        sync_workflow(CheckoutRoot(repo_root=Path(__file__).resolve().parents[2]), target)


class WorkflowSyncTests(unittest.TestCase):
    def test_given_missing_target_when_sync_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "does-not-exist"
            # Act & Assert
            with self.assertRaises(SystemExit):
                run_sync(target)

    def test_given_fresh_project_when_sync_then_creates_workflow_and_skeleton(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # Act
            run_sync(target)
            # Assert
            workflow_copy = target / ".laaw" / "workflow" / "workflow.md"
            source = Path(__file__).resolve().parents[2] / "workflow" / "workflow.md"
            self.assertTrue(workflow_copy.is_file())
            self.assertEqual(workflow_copy.read_text(), source.read_text())
            self.assertTrue((target / ".laaw" / "tasks").is_dir())
            self.assertTrue((target / ".laaw" / "notes").is_dir())
            self.assertEqual(
                (target / ".context" / "_index.md").read_text(),
                CONTEXT_INDEX_TEMPLATE,
            )

    def test_given_existing_indexes_when_sync_then_keeps_them(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            run_sync(target)
            index = target / ".context" / "_index.md"
            index.write_text("custom content")
            # Act
            run_sync(target)
            # Assert
            self.assertEqual(index.read_text(), "custom content")

    def test_given_no_gitignore_when_sync_then_creates_it_with_entries(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # Act
            run_sync(target)
            # Assert
            content = (target / ".gitignore").read_text()
            for entry in GITIGNORE_ENTRIES:
                self.assertIn(entry, content)

    def test_given_gitignore_without_trailing_newline_when_sync_then_appends_entries(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / ".gitignore").write_text("existing-entry")
            # Act
            run_sync(target)
            # Assert
            content = (target / ".gitignore").read_text()
            self.assertTrue(content.startswith("existing-entry\n"))
            for entry in GITIGNORE_ENTRIES:
                self.assertIn(entry, content)

    def test_given_gitignore_with_all_entries_when_sync_then_leaves_it_unchanged(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            original = "".join(e + "\n" for e in GITIGNORE_ENTRIES)
            (target / ".gitignore").write_text(original)
            # Act
            run_sync(target)
            # Assert
            self.assertEqual((target / ".gitignore").read_text(), original)

    def test_given_re_sync_when_sync_then_entries_added_only_once(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # Act
            run_sync(target)
            run_sync(target)
            # Assert
            content = (target / ".gitignore").read_text()
            for entry in GITIGNORE_ENTRIES:
                self.assertEqual(content.count(entry), 1)


if __name__ == "__main__":
    unittest.main()
