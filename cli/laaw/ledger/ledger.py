"""Task ledger: in-memory facade over TaskStore — CRUD, planning, table generation.

All mutations change the in-memory record set and buffer disk ops on the store;
nothing touches disk until `store.flush()`, so a failed command leaves the tasks
tree untouched. Public API and printed messages match the previous flat Ledger.
"""

from __future__ import annotations

import sys
from pathlib import Path

from ..constants import (
    CANCELLED_STATUS,
    CANNOT_DEMOTE_MSG,
    COMMA_SPACE,
    CREATED_TASK_MSG,
    DEFAULT_STATUS,
    DEFAULT_TYPE,
    DELETED_TASK_MSG,
    DEP_NOT_PRESENT_MSG,
    DONE_STATUS,
    EMPTY,
    ERROR_PREFIX,
    FOLDER_SEP,
    INVALID_STATUS_MSG,
    NOT_CANCELLED_MSG,
    NOT_FOUND_MSG,
    NOTES_FILE,
    NOTES_TEMPLATE,
    PARENT_NOT_PLANNED_MSG,
    PARENT_NOT_SUPERTASK_MSG,
    RENDERED_MSG,
    STATUS_SET_MSG,
    STATUSES,
    STILL_DEPENDENT_MSG,
    SUBTASKS_FILE,
    SUPERTASK_TYPE,
    TABLE_HEADER,
    TASKS_INDEX_FILE,
    UPDATED_TASK_MSG,
)
from .records import TaskMeta, make_id, slugify
from .storage import TaskStore
from .tables import row_for, table

__all__ = ["Ledger"]


class Ledger:
    """In-memory ledger over a TaskStore; flush the store to persist."""

    store: TaskStore

    def __init__(self, store: TaskStore | Path) -> None:
        if isinstance(store, Path):
            store = TaskStore(store)
        self.store = store

    # --- core API ---

    def scan(self) -> list[TaskMeta]:
        """Return all in-memory records (the previous disk walk, now from memory)."""
        return self.store.all_metas()

    def get(self, task_id: str) -> TaskMeta:
        """Find a task by ID in memory. Raises SystemExit if not found."""
        try:
            return self.store.get(task_id)
        except KeyError:
            self._fail(NOT_FOUND_MSG.format(task_id=task_id))
            raise AssertionError("unreachable")

    def create(
        self,
        name: str,
        description: str = EMPTY,
        type: str = DEFAULT_TYPE,
        deps: list[str] | None = None,
        parent: str | None = None,
    ) -> TaskMeta:
        """Register a task: buffer only its <id>.json record (no working folder)."""
        deps = deps or []
        for dep in deps:
            self.get(dep)  # raises if unknown

        parent_meta: TaskMeta | None = None
        if parent is not None:
            parent_meta = self.get(parent)
            if parent_meta.type != SUPERTASK_TYPE:
                self._fail(PARENT_NOT_SUPERTASK_MSG.format(parent=parent))
            if not self.is_planned(parent_meta.id):
                self._fail(PARENT_NOT_PLANNED_MSG.format(parent=parent))

        existing_ids = self.store.meta_ids()
        task_id = make_id(existing_ids)
        meta = TaskMeta(
            id=task_id,
            status=DEFAULT_STATUS,
            name=name,
            description=description,
            type=type,
            dependencies=list(deps),
            parent=parent,
            folder=self.store.record_path(task_id),
        )
        self.store.add_meta(meta)
        self.store.write_meta(meta)
        print(CREATED_TASK_MSG.format(record=meta.folder))
        return meta

    def plan(self, task_id: str) -> TaskMeta:
        """Buffer the working-folder creation ({id}_{slug}/ + notes.md)."""
        meta = self.get(task_id)
        if self.is_planned(task_id):
            self._fail(f"already planned: {task_id}")
        folder = self.store.planned_folder(meta)
        files = {NOTES_FILE: NOTES_TEMPLATE}
        if meta.type == SUPERTASK_TYPE:
            files[SUBTASKS_FILE] = TABLE_HEADER
        self.store.create_folder(folder, files)
        return meta

    def is_planned(self, task_id: str) -> bool:
        """True if the task has a working folder ({id}_{slug}/)."""
        return self.store.planned_folder(self.get(task_id)).is_dir()

    def update(
        self,
        task_id: str,
        name: str | None = None,
        description: str | None = None,
        type: str | None = None,
        add_dep: str | None = None,
        remove_dep: str | None = None,
    ) -> TaskMeta:
        """Modify a task's record in memory (buffering the folder move if it exists)."""
        meta = self.get(task_id)

        if name is not None:
            planned_folder = self.store.planned_folder(meta)
            if planned_folder.is_dir():
                new_slug = slugify(name)
                new_folder = planned_folder.parent / f"{meta.id}{FOLDER_SEP}{new_slug}"
                self.store.move_folder(planned_folder, new_folder)
                meta.folder = self.store.record_path(meta.id)
            meta.name = name

        if description is not None:
            meta.description = description

        if type is not None:
            folder = self.store.planned_folder(meta)
            if type == SUPERTASK_TYPE and meta.type == DEFAULT_TYPE:
                if folder.is_dir():
                    self.store.write_file(folder / SUBTASKS_FILE, TABLE_HEADER)
            elif type == DEFAULT_TYPE and meta.type == SUPERTASK_TYPE:
                children = self._children(meta.id)
                if children:
                    self._fail(CANNOT_DEMOTE_MSG.format(count=len(children)))
            meta.type = type

        if add_dep is not None:
            self.get(add_dep)  # raises if unknown
            if add_dep not in meta.dependencies:
                meta.dependencies.append(add_dep)

        if remove_dep is not None:
            if remove_dep in meta.dependencies:
                meta.dependencies.remove(remove_dep)
            else:
                self._fail(DEP_NOT_PRESENT_MSG.format(dep=remove_dep))

        self.store.write_meta(meta)
        print(UPDATED_TASK_MSG.format(id=meta.id))
        return meta

    def delete(self, task_id: str) -> None:
        """Buffer deletion of a cancelled task's record (+ working folder)."""
        meta = self.get(task_id)
        if meta.status != CANCELLED_STATUS:
            self._fail(NOT_CANCELLED_MSG.format(task_id=task_id, status=meta.status))
        dependents = [m for m in self.store.all_metas() if task_id in m.dependencies]
        live = [
            m for m in dependents if m.status not in (DONE_STATUS, CANCELLED_STATUS)
        ]
        if live:
            ids = COMMA_SPACE.join(m.id for m in live)
            self._fail(STILL_DEPENDENT_MSG.format(ids=ids))
        folder = self.store.planned_folder(meta)
        if folder.is_dir():
            self.store.delete_folder(folder)
        self.store.delete_file(meta.folder)
        self.store.remove_meta(meta.id)
        print(DELETED_TASK_MSG.format(record=meta.folder))

    def set_status(self, task_id: str, status: str) -> TaskMeta:
        """Set a task's status in memory (ID, name, deps untouched)."""
        if status not in STATUSES:
            self._fail(
                INVALID_STATUS_MSG.format(
                    status=status, statuses=COMMA_SPACE.join(STATUSES)
                )
            )
        meta = self.get(task_id)
        meta.status = status
        self.store.write_meta(meta)
        print(STATUS_SET_MSG.format(id=meta.id, status=status))
        return meta

    def row_for(self, task_id: str) -> str:
        """Return the single-row table string for one task (no header)."""
        return row_for(self.get(task_id))

    def render(self) -> None:
        """Buffer regeneration of _tasks.md and all _subtasks.md from the records."""
        tasks = self.store.all_metas()
        top_level = [m for m in tasks if m.parent is None]
        self.store.write_file(
            self.store.root / TASKS_INDEX_FILE, self._table(top_level)
        )

        for meta in tasks:
            if meta.type == SUPERTASK_TYPE:
                folder = self.store.planned_folder(meta)
                if folder.is_dir():
                    children = [m for m in tasks if m.parent == meta.id]
                    self.store.write_file(folder / SUBTASKS_FILE, self._table(children))
        print(RENDERED_MSG.format(path=self.store.root / TASKS_INDEX_FILE))

    # --- private helpers ---

    def _children(self, parent_id: str) -> list[TaskMeta]:
        return self.store.children_of(parent_id)

    def _table(self, tasks: list[TaskMeta]) -> str:
        return table(tasks)

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
