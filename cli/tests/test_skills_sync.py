"""Tests for SkillsSync."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from laaw.paths import CheckoutRoot
from laaw.sync.skills import sync_skills


def run_sync(dest: Path, root: Path | None = None) -> None:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        checkout = CheckoutRoot(repo_root=root) if root else CheckoutRoot(repo_root=Path(__file__).resolve().parents[2])
        sync_skills(checkout.skills_dir, dest)


class SkillsSyncTests(unittest.TestCase):
    def test_given_missing_source_when_sync_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dest"
        # Act & Assert
        with self.assertRaises(SystemExit):
            run_sync(dest, root=Path("/tmp/no-such-checkout"))

    def test_given_empty_source_when_sync_then_fails(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills").mkdir()
            dest = root / "dest"
        # Act & Assert
        with self.assertRaises(SystemExit):
            run_sync(dest, root=root)

    def test_given_single_skill_when_sync_then_copies_it(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills" / "alpha").mkdir(parents=True)
            (root / "skills" / "alpha" / "SKILL.md").write_text("content")
            dest = root / "dest"
            # Act
            run_sync(dest, root=root)
            # Assert
            self.assertTrue((dest / "alpha" / "SKILL.md").is_file())
            self.assertEqual((dest / "alpha" / "SKILL.md").read_text(), "content")

    def test_given_multiple_skills_when_sync_then_copies_all(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("alpha", "beta"):
                (root / "skills" / name).mkdir(parents=True)
                (root / "skills" / name / "SKILL.md").write_text(name)
            dest = root / "dest"
            # Act
            run_sync(dest, root=root)
            # Assert
            for name in ("alpha", "beta"):
                self.assertTrue((dest / name / "SKILL.md").is_file())

    def test_given_re_sync_when_sync_then_overwrites(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "skills" / "alpha").mkdir(parents=True)
            (root / "skills" / "alpha" / "SKILL.md").write_text("v1")
            dest = root / "dest"
            run_sync(dest, root=root)
            (root / "skills" / "alpha" / "SKILL.md").write_text("v2")
            # Act
            run_sync(dest, root=root)
            # Assert
            self.assertEqual((dest / "alpha" / "SKILL.md").read_text(), "v2")


if __name__ == "__main__":
    unittest.main()
