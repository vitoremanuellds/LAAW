"""Push/pull the task ledger against the central repository."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ..config import ConfigError, load_config
from ..constants import (
    AUTO_PUSH_SKIPPED_MSG,
    CENTRAL_MISSING_MSG,
    CENTRAL_TASKS_MISSING_MSG,
    CONFIG_FILE,
    DOT_LAAW_DIR,
    ERROR_PREFIX,
    GIT_COMMIT_MSG,
    LOCAL_TASKS_MISSING_MSG,
    PULL_REFUSED_MSG,
    PULLED_MSG,
    PUSHED_MSG,
    TASKS_FOLDER,
)

if TYPE_CHECKING:
    from ..ledger.storage import TaskStore


def push_tasks(
    central_repo: Path,
    project: str,
    base: Path | None = None,
    store: TaskStore | None = None,
) -> None:
    """Replace <central>/<project>/tasks with the local tasks tree.

    Push replaces the central copy with the local tree; if the central path
    is a git repo, a commit is made (never a push — the remote is manual).
    If a store is attached, flushes it first so the pushed tree includes
    any pending buffered state.
    """
    base_path = Path() if base is None else base
    tasks_dir = base_path / DOT_LAAW_DIR / TASKS_FOLDER
    if store is not None:
        store.flush()
    if not central_repo.is_dir():
        _fail(CENTRAL_MISSING_MSG.format(path=central_repo))
    if not tasks_dir.is_dir():
        _fail(LOCAL_TASKS_MISSING_MSG.format(path=tasks_dir))
    dest = central_repo / project / TASKS_FOLDER
    if dest.exists():
        shutil.rmtree(str(dest))
    shutil.copytree(str(tasks_dir), str(dest))
    _git_commit(central_repo, project)
    print(PUSHED_MSG.format(project=project, central=str(central_repo)))


def pull_tasks(
    central_repo: Path,
    project: str,
    base: Path | None = None,
    store: TaskStore | None = None,
    force: bool = False,
) -> None:
    """Copy <central>/<project>/tasks into the local tasks directory.

    Pull errors on a non-empty local tasks directory unless `force` is set,
    in which case the local tree is replaced by the central one.
    If a store is attached, rebuilds its in-memory state after the replace.
    """
    base_path = Path() if base is None else base
    tasks_dir = base_path / DOT_LAAW_DIR / TASKS_FOLDER
    central_tasks = central_repo / project / TASKS_FOLDER
    if not central_tasks.is_dir():
        _fail(CENTRAL_TASKS_MISSING_MSG.format(path=central_tasks))
    if tasks_dir.exists() and any(tasks_dir.iterdir()):
        if not force:
            _fail(PULL_REFUSED_MSG.format(path=tasks_dir))
        shutil.rmtree(str(tasks_dir))
    shutil.copytree(str(central_tasks), str(tasks_dir), dirs_exist_ok=True)
    if store is not None:
        store.load()
    print(PULLED_MSG.format(central=str(central_repo), project=project))


def _git_commit(central_repo: Path, project: str) -> None:
    if not _is_git_repo(central_repo):
        return
    subprocess.run(
        ("git", "add", "."), cwd=central_repo, check=True, capture_output=True
    )
    if (
        subprocess.run(
            ("git", "diff", "--cached", "--quiet"), cwd=central_repo
        ).returncode
        == 0
    ):
        return
    subprocess.run(
        ("git", "commit", "-m", GIT_COMMIT_MSG.format(project=project)),
        cwd=central_repo,
        check=True,
        capture_output=True,
    )


def _is_git_repo(central_repo: Path) -> bool:
    result = subprocess.run(
        ("git", "rev-parse", "--is-inside-work-tree"),
        cwd=central_repo,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def auto_push(base: Path) -> None:
    """Push the ledger to the central repo after a status change.

    Prints a skip note when no .laaw/config.json points at a central repo.
    """
    config_path = base / DOT_LAAW_DIR / CONFIG_FILE
    if not config_path.is_file():
        print(AUTO_PUSH_SKIPPED_MSG.format(path=str(config_path)))
        return
    try:
        config = load_config(base)
    except ConfigError as e:
        _fail(str(e))
        raise AssertionError("unreachable")
    push_tasks(config.central_repo, config.project, base)


def _fail(message: str) -> None:
    sys.exit(ERROR_PREFIX.format(message=message))
