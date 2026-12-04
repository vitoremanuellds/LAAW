"""Task view rendering: markdown view builders and view regeneration."""

from __future__ import annotations

from ..constants import (
    COMMA_SPACE,
    EMPTY,
    FOLDER_SEP,
    NEWLINE,
    SUBTASKS_FILE,
    SUPERTASK_TYPE,
    TASKS_INDEX_FILE,
)
from .records import TaskRecord, slugify
from .storage import TaskStore

_TASKS_HEADING = "# Tasks"
_SUBTASKS_HEADING = "# Subtasks"
_TASK_SEP = " · "


def task_entry(record: TaskRecord, parent_folder: str | None = None, include_type: bool = False) -> str:
    """Return the markdown block for one task.

    `parent_folder` is the supertask's working-folder name (for subtask
    entries whose Folder line must be relative to the tasks root);
    `include_type` adds the Type field (only for _tasks.md).
    """
    folder_name = f"{record.id}{FOLDER_SEP}{slugify(record.name)}"
    if parent_folder is not None:
        folder_name = f"{parent_folder}/{folder_name}"
    lines = [
        f"## {record.id}{_TASK_SEP}{record.name}",
        EMPTY,
        f"- **Status**: `{record.status}`",
    ]
    if include_type:
        lines.append(f"- **Type**: `{record.type}`")
    deps = COMMA_SPACE.join(f"`{d}`" for d in record.dependencies) if record.dependencies else "none"
    lines.append(f"- **Dependencies**: {deps}")
    lines.append(f"- **Description**: {record.description}")
    lines.append(f"- **Folder**: `{folder_name}`")
    return NEWLINE.join(lines)


def task_list(records: list[TaskRecord], parent_folder: str | None = None, include_type: bool = False) -> str:
    """Return the full view (page heading + entries sorted by ID)."""
    heading = _TASKS_HEADING if parent_folder is None else _SUBTASKS_HEADING
    blocks = [task_entry(r, parent_folder=parent_folder, include_type=include_type) for r in sorted(records, key=lambda r: r.id)]
    if not blocks:
        return heading + NEWLINE
    return heading + NEWLINE + NEWLINE + (NEWLINE + NEWLINE).join(blocks) + NEWLINE


def render_views(store: TaskStore) -> None:
    """Buffer regeneration of _tasks.md and every planned supertask's _subtasks.md."""
    records = store.all_records()
    top_level = [r for r in records if r.parent is None]
    store.write_file(store.root / TASKS_INDEX_FILE, task_list(top_level, include_type=True))

    for record in records:
        if record.type != SUPERTASK_TYPE:
            continue
        folder = store.planned_folder(record)
        if not folder.is_dir():
            continue
        children = [r for r in records if r.parent == record.id]
        parent_folder_name = folder.name
        store.write_file(folder / SUBTASKS_FILE, task_list(children, parent_folder=parent_folder_name))
