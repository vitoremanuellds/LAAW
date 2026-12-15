"""Sync the workflow files and the v2 skeleton into a project."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from ..constants import (
    CONTEXT_DIR,
    CONTEXT_INDEX_FILE,
    CONTEXT_INDEX_TEMPLATE,
    COPIED_MSG,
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
    NOTES_FOLDER,
    SLASH,
    SPACE,
    TASKS_FOLDER,
    WORKFLOW_FILES,
    WORKFLOW_FOLDER,
    WORKFLOW_SYNCED_MSG,
)
from ..paths import CheckoutRoot


def sync_workflow(
    checkout_root: CheckoutRoot,
    target: Path,
    dest: Path | None = None,
) -> None:
    """Copy the workflow files into a project and create the v2 skeleton."""
    if not target.is_dir():
        _fail(NOT_A_DIRECTORY_MSG.format(target=target))

    dest = (target / DOT_LAAW_DIR / WORKFLOW_FOLDER) if dest is None else dest
    dest.mkdir(parents=True, exist_ok=True)
    for name in WORKFLOW_FILES:
        src = checkout_root.workflow_dir / name
        if not src.is_file():
            _fail(NOT_IN_CHECKOUT_MSG.format(src=src))
        shutil.copy2(src, dest / name)
        print(COPIED_MSG.format(name=name, dest=dest / name))

    _create_skeleton(target)
    _update_gitignore(target)
    print(WORKFLOW_SYNCED_MSG.format(target=target))


def _create_skeleton(target: Path) -> None:
    for rel in (TASKS_FOLDER, NOTES_FOLDER):
        (target / DOT_LAAW_DIR / rel).mkdir(parents=True, exist_ok=True)
    context_dir = target / CONTEXT_DIR
    context_dir.mkdir(parents=True, exist_ok=True)
    index = context_dir / CONTEXT_INDEX_FILE
    if index.exists():
        print(KEPT_MSG.format(path=index))
    else:
        index.write_text(CONTEXT_INDEX_TEMPLATE)
        print(CREATED_MSG.format(path=index))


def _update_gitignore(target: Path) -> None:
    gitignore = target / GITIGNORE_FILE
    content = gitignore.read_text() if gitignore.exists() else NEWLINE
    if content and not content.endswith(NEWLINE):
        content += NEWLINE
    added = [e for e in GITIGNORE_ENTRIES if e.rstrip(SLASH) not in content]
    if added:
        gitignore.write_text(content + EMPTY.join(e + NEWLINE for e in added))
        print(GITIGNORE_UPDATED_MSG.format(path=gitignore, entries=SPACE.join(added)))


def _fail(message: str) -> None:
    sys.exit(ERROR_PREFIX.format(message=message))