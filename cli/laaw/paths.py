"""Path resolution for the LAAW CLI."""

from __future__ import annotations

from pathlib import Path


class Paths:
    """Resolves the LAAW checkout root and the source locations it ships from."""

    repo_root: Path

    def __init__(self, repo_root: Path | None = None) -> None:
        default = Path(__file__).resolve().parents[2]
        self.repo_root = (repo_root or default).resolve()

    @property
    def workflow_dir(self) -> Path:
        """Directory holding the workflow source files."""
        return self.repo_root / "workflow"

    @property
    def skills_dir(self) -> Path:
        """Directory holding the skill folders."""
        return self.repo_root / "skills"
