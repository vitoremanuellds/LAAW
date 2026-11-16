"""Write the .laaw/config.json pointer and prepare the central-repo project folder."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from ..constants import (
    COMMIT_MADE_MSG,
    COMMIT_SKIPPED_MSG,
    CONFIG_FILE,
    CONFIG_KEY_CENTRAL_REPO,
    CONFIG_KEY_PROJECT,
    DOT_LAAW_DIR,
    ERROR_PREFIX,
    NO_GIT_COMMIT_MSG,
    PROJECT_CREATED_MSG,
    SETUP_COMMIT_MSG,
    TASKS_FOLDER,
)


class ConfigWriter:
    """The `<project>/.laaw/config.json` pointer plus central-repo folder setup.

    The pointer shape is {"central_repo": "<path>", "project": "<folder>"}.
    Central folder setup: list existing projects (dirs with a tasks/ folder),
    create <central>/<project>/tasks, and commit if the central is a git
    repo (never a push — the remote is manual).
    """

    path: Path

    def __init__(self, base: Path | None = None) -> None:
        base = Path() if base is None else base
        self.path = base / DOT_LAAW_DIR / CONFIG_FILE

    def write(self, central_repo: Path, project: str) -> None:
        """Create/overwrite the config pointer file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            CONFIG_KEY_CENTRAL_REPO: str(central_repo),
            CONFIG_KEY_PROJECT: project,
        }
        self.path.write_text(json.dumps(data, indent=2) + "\n")

    @staticmethod
    def list_projects(central: Path) -> list[str]:
        """Project folders in the central repo (immediate subdirs with tasks/)."""
        if not central.is_dir():
            return []
        return sorted(p.name for p in central.iterdir() if p.is_dir() and (p / TASKS_FOLDER).is_dir())

    @staticmethod
    def create_project(central: Path, project: str) -> Path:
        """Create <central>/<project>/tasks and return its path."""
        folder = central / project / TASKS_FOLDER
        folder.mkdir(parents=True, exist_ok=True)
        print(PROJECT_CREATED_MSG.format(path=folder))
        return folder

    @staticmethod
    def commit_if_repo(central: Path, project: str) -> None:
        """Commit the central repo if it is one (skip on clean staging, never push)."""
        if not ConfigWriter._is_git_repo(central):
            print(NO_GIT_COMMIT_MSG.format(path=central))
            return
        subprocess.run(("git", "add", "."), cwd=central, check=True, capture_output=True)
        if subprocess.run(("git", "diff", "--cached", "--quiet"), cwd=central).returncode == 0:
            print(COMMIT_SKIPPED_MSG)
            return
        subprocess.run(
            ("git", "commit", "-m", SETUP_COMMIT_MSG.format(project=project)),
            cwd=central,
            check=True,
            capture_output=True,
        )
        print(COMMIT_MADE_MSG.format(path=central))

    @staticmethod
    def _is_git_repo(central: Path) -> bool:
        result = subprocess.run(
            ("git", "rev-parse", "--is-inside-work-tree"),
            cwd=central,
            capture_output=True,
            text=True,
        )
        return result.returncode == 0 and result.stdout.strip() == "true"

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
