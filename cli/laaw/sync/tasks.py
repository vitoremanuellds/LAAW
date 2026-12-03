"""Push/pull the task ledger against the central repository."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ..constants import (
    CENTRAL_MISSING_MSG,
    CENTRAL_TASKS_MISSING_MSG,
    DOT_LAAW_DIR,
    ERROR_PREFIX,
    GIT_COMMIT_MSG,
    LOCAL_TASKS_MISSING_MSG,
    PULLED_MSG,
    PULL_REFUSED_MSG,
    PUSHED_MSG,
    TASKS_FOLDER,
)

if TYPE_CHECKING:
    from ..ledger.storage import TaskStore


class TasksSync:
    """Push/pull of a project's .laaw/tasks/ against <central>/<project>/tasks.

    Push replaces the central copy with the local tree; if the central path
    is a git repo, a commit is made (never a push — the remote is manual).
    Pull errors on a non-empty local tasks directory unless `force` is set,
    in which case the local tree is replaced by the central one.
    """

    central_repo: Path
    project: str
    tasks_dir: Path
    _store: TaskStore | None

    def __init__(self, central_repo: Path, project: str, base: Path = Path(), store: TaskStore | None = None) -> None:
        self.central_repo = central_repo
        self.project = project
        self.tasks_dir = base / DOT_LAAW_DIR / TASKS_FOLDER
        self._store = store

    def push(self) -> None:
        """Replace <central>/<project>/tasks with the local tasks tree.

        If a store is attached, flushes it first so the pushed tree includes
        any pending buffered state.
        """
        if self._store is not None:
            self._store.flush()
        if not self.central_repo.is_dir():
            self._fail(CENTRAL_MISSING_MSG.format(path=self.central_repo))
        if not self.tasks_dir.is_dir():
            self._fail(LOCAL_TASKS_MISSING_MSG.format(path=self.tasks_dir))
        dest = self.central_repo / self.project / TASKS_FOLDER
        if dest.exists():
            shutil.rmtree(str(dest))
        shutil.copytree(str(self.tasks_dir), str(dest))
        self._git_commit()
        print(PUSHED_MSG.format(project=self.project, central=str(self.central_repo)))

    def pull(self, force: bool = False) -> None:
        """Copy <central>/<project>/tasks into the local tasks directory.

        If a store is attached, rebuilds its in-memory state after the replace.
        """
        central_tasks = self.central_repo / self.project / TASKS_FOLDER
        if not central_tasks.is_dir():
            self._fail(CENTRAL_TASKS_MISSING_MSG.format(path=central_tasks))
        if self.tasks_dir.exists() and any(self.tasks_dir.iterdir()):
            if not force:
                self._fail(PULL_REFUSED_MSG.format(path=self.tasks_dir))
            shutil.rmtree(str(self.tasks_dir))
        shutil.copytree(str(central_tasks), str(self.tasks_dir), dirs_exist_ok=True)
        if self._store is not None:
            self._store.load()
        print(PULLED_MSG.format(central=str(self.central_repo), project=self.project))

    # --- private helpers ---

    def _git_commit(self) -> None:
        if not self._is_git_repo():
            return
        subprocess.run(("git", "add", "."), cwd=self.central_repo, check=True, capture_output=True)
        if subprocess.run(("git", "diff", "--cached", "--quiet"), cwd=self.central_repo).returncode == 0:
            return
        subprocess.run(
            ("git", "commit", "-m", GIT_COMMIT_MSG.format(project=self.project)),
            cwd=self.central_repo,
            check=True,
            capture_output=True,
        )

    def _is_git_repo(self) -> None:
        result = subprocess.run(
            ("git", "rev-parse", "--is-inside-work-tree"),
            cwd=self.central_repo,
            capture_output=True,
            text=True,
        )
        return result.returncode == 0 and result.stdout.strip() == "true"

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
