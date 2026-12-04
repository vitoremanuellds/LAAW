"""Write the .laaw/config.json pointer and prepare the central-repo project folder."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ..constants import (
    COMMIT_MADE_MSG,
    COMMIT_SKIPPED_MSG,
    CONFIG_FILE,
    CONFIG_KEY_CENTRAL_REPO,
    CONFIG_KEY_PROJECT,
    DOT_LAAW_DIR,
    NO_GIT_COMMIT_MSG,
    PROJECT_CREATED_MSG,
    SETUP_COMMIT_MSG,
    TASKS_FOLDER,
)


def write_config_pointer(base: Path, central_repo: Path, project: str) -> None:
    """Create/overwrite the `<base>/.laaw/config.json` pointer file."""
    path = base / DOT_LAAW_DIR / CONFIG_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        CONFIG_KEY_CENTRAL_REPO: str(central_repo),
        CONFIG_KEY_PROJECT: project,
    }
    path.write_text(json.dumps(data, indent=2) + "\n")


def list_projects(central: Path) -> list[str]:
    """Project folders in the central repo (immediate subdirs with tasks/)."""
    if not central.is_dir():
        return []
    return sorted(p.name for p in central.iterdir() if p.is_dir() and (p / TASKS_FOLDER).is_dir())


def create_project(central: Path, project: str) -> Path:
    """Create <central>/<project>/tasks and return its path."""
    folder = central / project / TASKS_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    print(PROJECT_CREATED_MSG.format(path=folder))
    return folder


def commit_if_repo(central: Path, project: str) -> None:
    """Commit the central repo if it is one (skip on clean staging, never push)."""
    if not _is_git_repo(central):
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


def _is_git_repo(central: Path) -> bool:
    result = subprocess.run(
        ("git", "rev-parse", "--is-inside-work-tree"),
        cwd=central,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"
