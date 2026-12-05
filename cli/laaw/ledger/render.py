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


def task_tree(records: list[TaskRecord], focus_id: str | None = None) -> str:
    """Return the stdout tree: nested markdown blocks, one per task.

    Top-level blocks use `##` headings; descendants are the same block
    indented two spaces under their parent with `###` headings. The Type
    line appears only for supertask-type records; Description is omitted.

    `focus_id` narrows the tree to that record and its descendants (the
    focused record renders at top level); when omitted, the full forest
    of top-level tasks renders.
    """
    by_parent: dict[str | None, list[TaskRecord]] = {}
    for record in sorted(records, key=lambda r: r.id):
        by_parent.setdefault(record.parent, []).append(record)
    by_id = {record.id: record for record in records}

    roots: list[TaskRecord]
    if focus_id is None:
        roots = by_parent.get(None, [])
    else:
        focused = by_id[focus_id]
        roots = [focused]

    def folder_path(record: TaskRecord) -> str:
        names: list[str] = []
        current: TaskRecord | None = record
        while current is not None:
            names.append(f"{current.id}{FOLDER_SEP}{slugify(current.name)}")
            current = by_id.get(current.parent) if current.parent else None
        return "/".join(reversed(names))

    def block(record: TaskRecord, depth: int) -> str:
        indent = "  " * depth
        lines = [f"{indent}{'##' if depth == 0 else '###'} {record.id}{_TASK_SEP}{record.name}", ""]
        lines.append(f"{indent}- **Status**: `{record.status}`")
        if record.type == SUPERTASK_TYPE:
            lines.append(f"{indent}- **Type**: `{record.type}`")
        deps = COMMA_SPACE.join(f"`{d}`" for d in record.dependencies) if record.dependencies else "none"
        lines.append(f"{indent}- **Dependencies**: {deps}")
        lines.append(f"{indent}- **Folder**: `{folder_path(record)}`")
        children = by_parent.get(record.id, [])
        out = NEWLINE.join(lines)
        if children:
            sub_blocks = [block(child, depth + 1) for child in children]
            out += NEWLINE + NEWLINE + NEWLINE.join(sub_blocks)
        return out

    blocks = [block(root, 0) for root in roots]
    return NEWLINE.join(blocks)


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
