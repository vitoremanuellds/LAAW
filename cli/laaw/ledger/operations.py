"""Task operations: business rules over a TaskStore (CRUD, planning, status).

Plain functions — no facade class. All mutations change the in-memory record
set and buffer disk ops on the store; nothing touches disk until
`store.flush()`, so a failed command leaves the tasks tree untouched.
Errors are `sys.exit("error: …")`.
"""

from __future__ import annotations

import sys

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
    STATUS_SET_MSG,
    STATUSES,
    STILL_DEPENDENT_MSG,
    SUBTASKS_FILE,
    SUPERTASK_TYPE,
    UPDATED_TASK_MSG,
)
from .records import TaskRecord, make_id, slugify
from .render import task_entry
from .storage import TaskStore


def _fail(message: str) -> None:
    sys.exit(ERROR_PREFIX.format(message=message))


def get(store: TaskStore, task_id: str) -> TaskRecord:
    """Find a task by ID. Exits with an error if not found."""
    try:
        return store.get(task_id)
    except KeyError:
        _fail(NOT_FOUND_MSG.format(task_id=task_id))
        raise AssertionError("unreachable")


def is_planned(store: TaskStore, task_id: str) -> bool:
    """True if the task has a working folder ({id}__{slug})."""
    return store.planned_folder(get(store, task_id)).is_dir()


def add_task(
    store: TaskStore,
    name: str,
    description: str = EMPTY,
    type: str = DEFAULT_TYPE,
    deps: list[str] | None = None,
    parent: str | None = None,
) -> TaskRecord:
    """Register a task: buffer only its record (no working folder)."""
    deps = deps or []
    for dep in deps:
        get(store, dep)  # exits if unknown

    if parent is not None:
        parent_record = get(store, parent)
        if parent_record.type != SUPERTASK_TYPE:
            _fail(PARENT_NOT_SUPERTASK_MSG.format(parent=parent))
        if not is_planned(store, parent):
            _fail(PARENT_NOT_PLANNED_MSG.format(parent=parent))

    task_id = make_id(store.record_ids())
    record = TaskRecord(
        id=task_id,
        status=DEFAULT_STATUS,
        name=name,
        description=description,
        type=type,
        dependencies=list(deps),
        parent=parent,
        folder=store.record_path(task_id),
    )
    store.add_record(record)
    store.write_record(record)
    print(CREATED_TASK_MSG.format(record=record.folder))
    return record


def plan_task(store: TaskStore, task_id: str) -> TaskRecord:
    """Buffer the working-folder creation ({id}__{slug}/ + notes.md)."""
    record = get(store, task_id)
    if is_planned(store, task_id):
        _fail(f"already planned: {task_id}")
    folder = store.planned_folder(record)
    files = {NOTES_FILE: NOTES_TEMPLATE}
    if record.type == SUPERTASK_TYPE:
        files[SUBTASKS_FILE] = ""
    store.create_folder(folder, files)
    return record


def edit_task(
    store: TaskStore,
    task_id: str,
    name: str | None = None,
    description: str | None = None,
    type: str | None = None,
    add_dep: str | None = None,
    remove_dep: str | None = None,
) -> TaskRecord:
    """Modify a task's record (buffering the folder move on rename)."""
    record = get(store, task_id)

    if name is not None:
        planned_folder = store.planned_folder(record)
        if planned_folder.is_dir():
            new_slug = slugify(name)
            new_folder = planned_folder.parent / f"{record.id}{FOLDER_SEP}{new_slug}"
            store.move_folder(planned_folder, new_folder)
        record.name = name

    if description is not None:
        record.description = description

    if type is not None:
        folder = store.planned_folder(record)
        if type == SUPERTASK_TYPE and record.type == DEFAULT_TYPE:
            if folder.is_dir():
                store.write_file(folder / SUBTASKS_FILE, "")
        elif type == DEFAULT_TYPE and record.type == SUPERTASK_TYPE:
            children = store.children_of(record.id)
            if children:
                _fail(CANNOT_DEMOTE_MSG.format(count=len(children)))
        record.type = type

    if add_dep is not None:
        get(store, add_dep)  # exits if unknown
        if add_dep not in record.dependencies:
            record.dependencies.append(add_dep)

    if remove_dep is not None:
        if remove_dep in record.dependencies:
            record.dependencies.remove(remove_dep)
        else:
            _fail(DEP_NOT_PRESENT_MSG.format(dep=remove_dep))

    store.write_record(record)
    print(UPDATED_TASK_MSG.format(id=record.id))
    return record


def delete_task(store: TaskStore, task_id: str) -> None:
    """Buffer deletion of a cancelled task's record (+ working folder)."""
    record = get(store, task_id)
    if record.status != CANCELLED_STATUS:
        _fail(NOT_CANCELLED_MSG.format(task_id=task_id, status=record.status))
    dependents = [r for r in store.all_records() if task_id in r.dependencies]
    live = [r for r in dependents if r.status not in (DONE_STATUS, CANCELLED_STATUS)]
    if live:
        ids = COMMA_SPACE.join(r.id for r in live)
        _fail(STILL_DEPENDENT_MSG.format(ids=ids))
    folder = store.planned_folder(record)
    if folder.is_dir():
        store.delete_folder(folder)
    store.delete_file(record.folder)
    store.remove_record(task_id)
    print(DELETED_TASK_MSG.format(record=record.folder))


def set_status(store: TaskStore, task_id: str, status: str) -> TaskRecord:
    """Set a task's status (ID, name, deps untouched)."""
    if status not in STATUSES:
        _fail(
            INVALID_STATUS_MSG.format(
                status=status, statuses=COMMA_SPACE.join(STATUSES)
            )
        )
    record = get(store, task_id)
    record.status = status
    store.write_record(record)
    print(STATUS_SET_MSG.format(id=record.id, status=status))
    return record


def row_for(store: TaskStore, task_id: str) -> str:
    """Return the single markdown block for one task (no page heading)."""
    record = get(store, task_id)
    return task_entry(record, include_type=record.parent is None)
