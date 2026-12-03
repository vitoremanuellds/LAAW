"""Sync the workflow files and the tasks/context skeleton into a project."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from ..constants import (
    COPIED_MSG,
    CONTEXT_FOLDER,
    CONTEXT_INDEX_FILE,
    CONTEXT_INDEX_TEMPLATE,
    CREATED_MSG,
    DOT_LAAW_DIR,
    EMPTY,
    ERROR_PREFIX,
    GITIGNORE_ENTRIES,
    GITIGNORE_FILE,
    GITIGNORE_UPDATED_MSG,
    KEPT_MSG,
    NEWLINE,
    NOT_A_DIRECTORY_MSG,
    NOT_IN_CHECKOUT_MSG,
    SLASH,
    SPACE,
    TASKS_FOLDER,
    TASKS_INDEX_FILE,
    TASKS_INDEX_TEMPLATE,
    WORKFLOW_FILES,
    WORKFLOW_FOLDER,
    WORKFLOW_SYNCED_MSG,
)
from ..paths import Paths

if TYPE_CHECKING:
    from ..ledger.storage import TaskStore


class WorkflowSync:
    """Copies the workflow files into a project and creates the .laaw/ skeleton."""

    _paths: Paths

    def __init__(self, paths: Paths) -> None:
        self._paths = paths

    def sync(self, target: Path, dest: Path | None = None, store: TaskStore | None = None) -> None:
        if not target.is_dir():
            self._fail(NOT_A_DIRECTORY_MSG.format(target=target))

        dest = (target / DOT_LAAW_DIR / WORKFLOW_FOLDER) if dest is None else dest
        dest.mkdir(parents=True, exist_ok=True)
        for name in WORKFLOW_FILES:
            src = self._paths.workflow_dir / name
            if not src.is_file():
                self._fail(NOT_IN_CHECKOUT_MSG.format(src=src))
            shutil.copy2(src, dest / name)
            print(COPIED_MSG.format(name=name, dest=dest / name))

        self._create_skeleton(target, store)
        self._update_gitignore(target, store)
        print(WORKFLOW_SYNCED_MSG.format(target=target))

    def _create_skeleton(self, target: Path, store: TaskStore | None) -> None:
        for rel, template in (
            (TASKS_FOLDER, TASKS_INDEX_TEMPLATE),
            (CONTEXT_FOLDER, CONTEXT_INDEX_TEMPLATE),
        ):
            folder = target / DOT_LAAW_DIR / rel
            folder.mkdir(parents=True, exist_ok=True)
            index = folder / (TASKS_INDEX_FILE if rel == TASKS_FOLDER else CONTEXT_INDEX_FILE)
            if index.exists():
                print(KEPT_MSG.format(path=index))
            elif store is not None:
                store.write_file(index, template)
                print(CREATED_MSG.format(path=index))
            else:
                index.write_text(template)
                print(CREATED_MSG.format(path=index))

    def _update_gitignore(self, target: Path, store: TaskStore | None) -> None:
        gitignore = target / GITIGNORE_FILE
        content = gitignore.read_text() if gitignore.exists() else NEWLINE
        if content and not content.endswith(NEWLINE):
            content += NEWLINE
        added = [e for e in GITIGNORE_ENTRIES if e.rstrip(SLASH) not in content]
        if added:
            new_content = content + EMPTY.join(e + NEWLINE for e in added)
            if store is not None:
                store.write_file(gitignore, new_content)
            else:
                gitignore.write_text(new_content)
            print(GITIGNORE_UPDATED_MSG.format(path=gitignore, entries=SPACE.join(added)))

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
