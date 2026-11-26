"""Task ledger: a nested meta/ folder of per-task JSON records, CRUD, and table generation."""

from __future__ import annotations

import json
import re
import shutil
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from .constants import (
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
    META_FOLDER,
    NEWLINE,
    NOTES_FILE,
    NOTES_TEMPLATE,
    NOT_CANCELLED_MSG,
    NOT_FOUND_MSG,
    HYPHEN,
    PARENT_NOT_PLANNED_MSG,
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
    """Generate a unique ID from the current local time: LLLL-NNNNN.

    LLLL is the days since 1970-01-01 in base26 over A-Z (zero-padded to 4
    letters); NNNNN is the seconds of day (0-86399) zero-padded to 5 digits.
    If the ID already exists in `existing`, advances the seconds value by 1
    (wrapping past 86399 into the next day) until unique.
    """
    now = time.localtime()
    days_since_epoch = int(time.time() // 86400)
    seconds_of_day = int(time.time()) % 86400
    candidate = _encode(days_since_epoch, seconds_of_day)
    while existing and candidate in existing:
        days_since_epoch, seconds_of_day = _advance(days_since_epoch, seconds_of_day)
        candidate = _encode(days_since_epoch, seconds_of_day)
    return candidate


def _encode(days: int, seconds: int) -> str:
    """Encode a (days since epoch, seconds of day) pair as LLLL-NNNNN."""
    letters = []
    for i in range(4):
        days, rem = divmod(days, 26)
        letters.append(chr(ord("A") + rem))
    return EMPTY.join(reversed(letters)) + HYPHEN + f"{seconds:05d}"


def _advance(days: int, seconds: int) -> tuple[int, int]:
    """Advance one second, wrapping past 86399 into the next day."""
    seconds += 1
    if seconds > 86399:
        days += 1
        seconds = 0
    return days, seconds


def slugify(name: str) -> str:
    """Convert a name to a folder slug: lowercase, non-alphanumeric to hyphen."""
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", HYPHEN, s)
    s = re.sub(r"-+", HYPHEN, s).strip(HYPHEN)
    return s


@dataclass
class TaskMeta:
    """One task's ledger record (the contents of a <id>.json file)."""

    id: str
    status: str
    name: str
    description: str
    type: str
    dependencies: list[str] = field(default_factory=list)
    parent: str | None = None  # supertask ID for subtasks; None for top-level tasks
    folder: Path = Path()  # resolved record path, not serialized; set on load/create


class Ledger:
    """Reads and writes the nested meta/ ledger of per-task JSON records."""

    tasks_dir: Path

    def __init__(self, tasks_dir: Path) -> None:
        self.tasks_dir = tasks_dir

    # --- record location helpers ---

    def _meta_dir_for(self, parent_id: str | None) -> Path:
        """The meta/ folder that holds records for tasks with the given parent.

        Top-level tasks live in .laaw/tasks/meta/; a subtask's record lives in its
        parent's working folder under meta/ (the parent must be planned).
        """
        if parent_id is None:
            return self.tasks_dir / META_FOLDER
        parent = self.get(parent_id)
        base = self._base_for(parent.parent)  # top-level -> tasks_dir, else parent's folder
        return base / f"{parent.id}_{slugify(parent.name)}" / META_FOLDER

    def _record_path(self, task_id: str, parent_id: str | None) -> Path:
        """The <id>.json path for a task with the given parent."""
        return self._meta_dir_for(parent_id) / f"{task_id}.json"

    def _base_for(self, parent_id: str | None) -> Path:
        """The directory that contains a task's working folder (or its meta/)."""
        if parent_id is None:
            return self.tasks_dir
        parent = self.get(parent_id)
        return self._base_for(parent.parent) / f"{parent.id}_{slugify(parent.name)}"

    # --- core API ---

    def scan(self) -> list[TaskMeta]:
        """Walk every meta/ folder and return all TaskMeta records."""
        results: list[TaskMeta] = []
        if not self.tasks_dir.is_dir():
            return results
        for path in sorted(self.tasks_dir.rglob(f"**/{META_FOLDER}/*.json")):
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
        """Register a task: write only its <id>.json record (no working folder)."""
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

        existing_ids = {m.id for m in self.scan()}
        task_id = make_id(existing_ids)
        meta = TaskMeta(
            id=task_id,
            status=DEFAULT_STATUS,
            name=name,
            description=description,
            type=type,
            dependencies=list(deps),
            parent=parent,
            folder=self._record_path(task_id, parent),
        )
        self._write_meta(meta)
        print(CREATED_TASK_MSG.format(record=meta.folder))
        return meta

    def plan(self, task_id: str) -> TaskMeta:
        """Create a registered task's working folder ({id}_{slug}/ + notes.md)."""
        meta = self.get(task_id)
        if self.is_planned(task_id):
            self._fail(f"already planned: {task_id}")
        folder = self._planned_folder(meta)
        folder.mkdir(parents=True, exist_ok=False)
        (folder / NOTES_FILE).write_text(NOTES_TEMPLATE)
        if meta.type == SUPERTASK_TYPE:
            (folder / SUBTASKS_FILE).write_text(TABLE_HEADER)
        return meta

    def is_planned(self, task_id: str) -> bool:
        """True if the task has a working folder ({id}_{slug}/)."""
        return self._planned_folder(self.get(task_id)).is_dir()

    def update(
        self,
        task_id: str,
        name: str | None = None,
        description: str | None = None,
        type: str | None = None,
        add_dep: str | None = None,
        remove_dep: str | None = None,
    ) -> TaskMeta:
        """Modify a task's record in place (moving the folder if it exists)."""
        meta = self.get(task_id)

        if name is not None:
            planned_folder = self._planned_folder(meta)
            if planned_folder is not None and planned_folder.is_dir():
                new_slug = slugify(name)
                new_folder = planned_folder.parent / f"{meta.id}_{new_slug}"
                shutil.move(str(planned_folder), str(new_folder))
            meta.name = name

        if description is not None:
            meta.description = description

        if type is not None:
            folder = self._planned_folder(meta)
            if type == SUPERTASK_TYPE and meta.type == DEFAULT_TYPE:
                if folder is not None and folder.is_dir():
                    (folder / SUBTASKS_FILE).write_text(TABLE_HEADER)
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
        """Delete a cancelled task's record (+ working folder + nested records)."""
        meta = self.get(task_id)
        if meta.status != CANCELLED_STATUS:
            self._fail(NOT_CANCELLED_MSG.format(task_id=task_id, status=meta.status))
        dependents = [m for m in self.scan() if task_id in m.dependencies]
        live = [m for m in dependents if m.status not in (DONE_STATUS, CANCELLED_STATUS)]
        if live:
            ids = COMMA_SPACE.join(m.id for m in live)
            self._fail(STILL_DEPENDENT_MSG.format(ids=ids))
        folder = self._planned_folder(meta)
        if folder is not None and folder.is_dir():
            shutil.rmtree(str(folder))
        meta.folder.unlink()
        print(DELETED_TASK_MSG.format(record=meta.folder))

    def set_status(self, task_id: str, status: str) -> TaskMeta:
        """Set a task's status in its record (ID, name, deps untouched)."""
        if status not in STATUSES:
            self._fail(INVALID_STATUS_MSG.format(status=status, statuses=COMMA_SPACE.join(STATUSES)))
        meta = self.get(task_id)
        meta.status = status
        self._write_meta(meta)
        print(STATUS_SET_MSG.format(id=meta.id, status=status))
        return meta

    def row_for(self, task_id: str) -> str:
        """Return the single-row table string for one task (no header)."""
        m = self.get(task_id)
        deps = COMMA_SPACE.join(m.dependencies) if m.dependencies else EMPTY
        return TABLE_ROW.format(id=m.id, status=m.status, name=m.name, description=m.description, type=m.type, deps=deps)

    def render(self) -> None:
        """Regenerate _tasks.md and all _subtasks.md from the records."""
        tasks = self.scan()
        top_level = [m for m in tasks if m.parent is None]
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        (self.tasks_dir / TASKS_INDEX_FILE).write_text(self._table(top_level))

        for meta in tasks:
            if meta.type == SUPERTASK_TYPE:
                folder = self._planned_folder(meta)
                if folder is not None and folder.is_dir():
                    children = [m for m in tasks if m.parent == meta.id]
                    (folder / SUBTASKS_FILE).write_text(self._table(children))
        print(RENDERED_MSG.format(path=self.tasks_dir / TASKS_INDEX_FILE))

    # --- private helpers ---

    def _planned_folder(self, meta: TaskMeta) -> Path:
        """The working folder path for a task (may not exist yet)."""
        base = self._base_for(meta.parent)
        return base / f"{meta.id}_{slugify(meta.name)}"

    def _load_meta(self, path: Path) -> TaskMeta | None:
        try:
            data = json.loads(path.read_text())
            parent = data.get("parent")
            if parent is None and path.parent != self.tasks_dir / META_FOLDER:
                # infer parent from the enclosing working folder's ID prefix
                parent = path.parent.parent.name.split(HYPHEN, 1)[0]
            return TaskMeta(
                id=data["id"],
                status=data["status"],
                name=data["name"],
                description=data.get("description", EMPTY),
                type=data.get("type", DEFAULT_TYPE),
                dependencies=data.get("dependencies", []),
                parent=parent,
                folder=path,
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
            "parent": meta.parent,
        }
        meta.folder.parent.mkdir(parents=True, exist_ok=True)
        meta.folder.write_text(json.dumps(data, indent=2) + NEWLINE)

    def _children(self, parent_id: str) -> list[TaskMeta]:
        tasks = self.scan()
        return [m for m in tasks if m.parent == parent_id]

    def _table(self, tasks: list[TaskMeta]) -> str:
        rows = []
        for m in tasks:
            deps = COMMA_SPACE.join(m.dependencies) if m.dependencies else EMPTY
            rows.append(TABLE_ROW.format(id=m.id, status=m.status, name=m.name, description=m.description, type=m.type, deps=deps))
        return TABLE_HEADER + NEWLINE.join(rows) + NEWLINE

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
