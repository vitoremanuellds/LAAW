"""Tests for Paths."""

import unittest
from pathlib import Path

from laaw.paths import CheckoutRoot, checkout_root


class PathsTests(unittest.TestCase):
    def test_given_no_root_when_constructed_then_uses_checkout(self) -> None:
        # Arrange
        paths = checkout_root()
        # Act
        root = paths.repo_root
        # Assert
        self.assertTrue((root / "cli" / "laaw").is_dir())
        self.assertTrue(paths.workflow_dir.is_dir())
        self.assertTrue(paths.skills_dir.is_dir())

    def test_given_explicit_root_when_constructed_then_resolves_from_it(self) -> None:
        # Arrange
        root = Path("/tmp/does-not-matter")
        paths = CheckoutRoot(repo_root=root)
        # Act
        wf = paths.workflow_dir
        sk = paths.skills_dir
        # Assert
        self.assertEqual(wf, Path("/tmp/does-not-matter/workflow"))
        self.assertEqual(sk, Path("/tmp/does-not-matter/skills"))


if __name__ == "__main__":
    unittest.main()
