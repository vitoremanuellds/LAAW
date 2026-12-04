"""Path resolution for the LAAW CLI."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def checkout_root() -> CheckoutRoot:
    """The LAAW checkout that ships the CLI code."""
    return CheckoutRoot(repo_root=Path(__file__).resolve().parents[2])


@dataclass(frozen=True)
class CheckoutRoot:
    """The LAAW checkout root and the source locations it ships from."""

    repo_root: Path

    @property
    def workflow_dir(self) -> Path:
        """Directory holding the workflow source files."""
        return self.repo_root / "workflow"

    @property
    def skills_dir(self) -> Path:
        """Directory holding the skill folders."""
        return self.repo_root / "skills"
