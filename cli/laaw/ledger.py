"""Task ledger: meta.json per task folder, CRUD, and table generation."""

from __future__ import annotations

import json
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from .constants import (
    BASE36_DIGITS,
    CANCELLED_STATUS,
    CANNOT_DEMOTE_MSG,
    COMMA_SPACE,
    CREATED_TASK_MSG,
    DEFAULT_STATUS,
    DEFAULT_TYPE,
    DEP_NOT_PRESENT_MSG,
    DELETED_TASK_MSG,
    INVALID_STATUS_MSG,

    DONE_STATUS,
    EMPTY,
    ERROR_PREFIX,
    META_FILE,
    NEWLINE,
    NOTES_FILE,
    NOTES_TEMPLATE,
    NOT_CANCELLED_MSG,
    NOT_FOUND_MSG,
    HYPHEN,
    PARENT_NOT_SUPERTASK_MSG,
    RENDERED_MSG,
    STATUSES,
    STILL_DEPENDENT_MSG,
    STATUS_SET_MSG,
    SUBTASKS_FILE,
    SUPERTASK_TYPE,
    TABLE_ROW,
    TABLE_HEADER,
    TASKS_INDEX_FILE,
    UPDATED_TASK_MSG,
)


def make_id(existing: set[str] | None = None) -> str:
    """Generate a unique base36 ID from the current epoch milliseconds.

    If the ID already exists in `existing`, advances by 1ms until unique.
    """
    ms = int(time.time() * 1000)
    candidate = _to_base36(ms)
    while existing and candidate in existing:
        ms += 1
        candidate = _to_base36(ms)
    return candidate


def _to_base36(n: int) -> str:
    """Encode a non-negative integer as uppercase base36 (0-9A-Z)."""
    if n == 0:
        return BASE36_DIGITS[0]
    result = []
    while n:
        n, rem = divmod(n, 36)
        result.append(BASE36_DIGITS[rem])
    return EMPTY.join(reversed(result))


def slugify(name: str) -> str:
    """Convert a name to a folder slug: lowercase, non-alphanumeric to hyphen."""
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", HYPHEN, s)
    s = re.sub(r"-+", HYPHEN, s).strip(HYPHEN)
    return s


@dataclass
class TaskMeta:
    """One task's ledger record (the contents of meta.json)."""

    id: str
    status: str
    name: str
    description: str
    type: str
    dependencies: list[str] = field(default_factory=list)
    folder: Path = Path()  # resolved path, not serialized; set on load/create


class Ledger:
    """Reads and writes the per-folder meta.json ledger under a tasks directory."""

    tasks_dir: Path

    def __init__(self, tasks_dir: Path) -> None:
        self.tasks_dir = tasks_dir

    def scan(self) -> list[TaskMeta]:
        """Walk the tasks directory and return all TaskMeta records."""
        results: list[TaskMeta] = []
        if not self.tasks_dir.is_dir():
            return results
        for path in sorted(self.tasks_dir.rglob(META_FILE)):
            meta = self._load_meta(path)
            if meta is not None:
                results.append(meta)
        return results

    def get(self, task_id: str) -> TaskMeta:
        """Find a task by ID. Raises SystemExit if not found."""
        for meta in self.scan():
            if meta.id == task_id:
                return meta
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
        """Create a new task folder with meta.json (+ notes.md, _subtasks.md)."""
        deps = deps or []
        for dep in deps:
            self.get(dep)  # raises if unknown

        parent_meta: TaskMeta | None = None
        if parent is not None:
            parent_meta = self.get(parent)
            if parent_meta.type != SUPERTASK_TYPE:
                self._fail(PARENT_NOT_SUPERTASK_MSG.format(parent=parent))

        existing_ids = {m.id for m in self.scan()}
        task_id = make_id(existing_ids)
        slug = slugify(name)
        folder_name = f"{task_id}_{slug}"

        if parent_meta is not None:
            folder = parent_meta.folder / folder_name
        else:
            folder = self.tasks_dir / folder_name

        folder.mkdir(parents=True, exist_ok=False)
        meta = TaskMeta(
            id=task_id,
            status=DEFAULT_STATUS,
            name=name,
            description=description,
            type=type,
            dependencies=list(deps),
            folder=folder,
        )
        self._write_meta(meta)
        (folder / NOTES_FILE).write_text(NOTES_TEMPLATE)
        if type == SUPERTASK_TYPE:
            (folder / SUBTASKS_FILE).write_text(TABLE_HEADER)
        print(CREATED_TASK_MSG.format(folder=folder))
        return meta

    def update(
        self,
        task_id: str,
        name: str | None = None,
        description: str | None = None,
        type: str | None = None,
        add_dep: str | None = None,
        remove_dep: str | None = None,
    ) -> TaskMeta:
        """Modify a task's meta.json in place."""
        meta = self.get(task_id)
        folder = meta.folder

        if name is not None:
            old_folder = folder
            new_slug = slugify(name)
            new_name = f"{meta.id}_{new_slug}"
            new_folder = old_folder.parent / new_name
            shutil.move(str(old_folder), str(new_folder))
            meta.name = name
            meta.folder = new_folder

        if description is not None:
            meta.description = description

        if type is not None:
            if type == SUPERTASK_TYPE and meta.type == DEFAULT_TYPE:
                (meta.folder / SUBTASKS_FILE).write_text(TABLE_HEADER)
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

        self._write_meta(meta)
        print(UPDATED_TASK_MSG.format(id=meta.id))
        return meta

    def delete(self, task_id: str) -> None:
        """Delete a cancelled task and its entire folder tree."""
        meta = self.get(task_id)
        if meta.status != CANCELLED_STATUS:
            self._fail(NOT_CANCELLED_MSG.format(task_id=task_id, status=meta.status))
        dependents = [m for m in self.scan() if task_id in m.dependencies]
        live = [m for m in dependents if m.status not in (DONE_STATUS, CANCELLED_STATUS)]
        if live:
            ids = COMMA_SPACE.join(m.id for m in live)
            self._fail(STILL_DEPENDENT_MSG.format(ids=ids))
        shutil.rmtree(str(meta.folder))
        print(DELETED_TASK_MSG.format(folder=meta.folder))

    def set_status(self, task_id: str, status: str) -> TaskMeta:
        """Set a task's status in its meta.json (ID, name, deps untouched)."""
        if status not in STATUSES:
            self._fail(INVALID_STATUS_MSG.format(status=status, statuses=COMMA_SPACE.join(STATUSES)))
        meta = self.get(task_id)
        meta.status = status
        self._write_meta(meta)
        print(STATUS_SET_MSG.format(id=meta.id, status=status))
        return meta

    def render(self) -> None:
        """Regenerate _tasks.md and all _subtasks.md from meta.json data."""
        tasks = self.scan()
        top_level = [m for m in tasks if m.folder.parent == self.tasks_dir]
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        (self.tasks_dir / TASKS_INDEX_FILE).write_text(self._table(top_level))

        for meta in tasks:
            if meta.type == SUPERTASK_TYPE:
                children = [m for m in tasks if m.folder.parent == meta.folder]
                sub_path = meta.folder / SUBTASKS_FILE
                sub_path.write_text(self._table(children))
        print(RENDERED_MSG.format(path=self.tasks_dir / TASKS_INDEX_FILE))

    # --- private helpers ---

    def _load_meta(self, path: Path) -> TaskMeta | None:
        try:
            data = json.loads(path.read_text())
            return TaskMeta(
                id=data["id"],
                status=data["status"],
                name=data["name"],
                description=data.get("description", EMPTY),
                type=data.get("type", DEFAULT_TYPE),
                dependencies=data.get("dependencies", []),
                folder=path.parent,
            )
        except (json.JSONDecodeError, KeyError):
            return None

    def _write_meta(self, meta: TaskMeta) -> None:
        data = {
            "id": meta.id,
            "status": meta.status,
            "name": meta.name,
            "description": meta.description,
            "type": meta.type,
            "dependencies": meta.dependencies,
        }
        (meta.folder / META_FILE).write_text(json.dumps(data, indent=2) + NEWLINE)

    def _children(self, parent_id: str) -> list[TaskMeta]:
        tasks = self.scan()
        parent = next((x for x in tasks if x.id == parent_id), None)
        if parent is None:
            return []
        return [m for m in tasks if m.folder.parent == parent.folder]

    def _table(self, tasks: list[TaskMeta]) -> str:
        rows = []
        for m in tasks:
            deps = COMMA_SPACE.join(m.dependencies) if m.dependencies else EMPTY
            rows.append(TABLE_ROW.format(id=m.id, status=m.status, name=m.name, description=m.description, type=m.type, deps=deps))
        return TABLE_HEADER + NEWLINE.join(rows) + NEWLINE

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
