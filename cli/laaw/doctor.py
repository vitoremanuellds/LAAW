"""Ledger integrity checks for `laaw doctor`.

The checks are pure functions over a `TaskStore`: they read, they never write,
buffer, or flush. A finding is a one-line string naming the offending IDs; the
cure for it belongs to another command (`laaw tasks render` to regenerate a
stale view, `laaw task edit` to re-point a parent), never to the check itself.
"""

from __future__ import annotations

import json
from pathlib import Path

from .constants import (
    DEFAULT_STATUS,
    FOLDER_SEP,
    RECORDS_FOLDER,
    SUBTASKS_FILE,
    SUPERTASK_TYPE,
    TASKS_INDEX_FILE,
)
from .ledger import TaskStore, record_from_dict, task_list


def findings(store: TaskStore) -> list[str]:
    """Run every check and return the findings in check order."""
    return (
        check_record_identity(store)
        + check_views(store)
        + check_folders(store)
        + check_parents(store)
    )


def check_record_identity(store: TaskStore) -> list[str]:
    """Every record file must parse and its `id` must equal its filename."""
    found: list[str] = []
    for path in sorted(_records_dir(store).glob("*.json")):
        record = record_from_dict(_read_json(path))
        if record is None:
            found.append(f"unreadable record: {path.name}")
        elif record.id != path.stem:
            found.append(f"id/filename mismatch: {path.name} holds id {record.id}")
    return found


def check_views(store: TaskStore) -> list[str]:
    """`_tasks.md` and every planned supertask's `_subtasks.md` must be current."""
    records = store.all_records()
    found: list[str] = []

    top_level = [r for r in records if r.parent is None]
    found += _compare(
        store.root / TASKS_INDEX_FILE,
        task_list(top_level, include_type=True),
        TASKS_INDEX_FILE,
    )

    for record in sorted(records, key=lambda r: r.id):
        if record.type != SUPERTASK_TYPE:
            continue
        folder = store.planned_folder(record)
        if not folder.is_dir():
            continue
        children = [r for r in records if r.parent == record.id]
        found += _compare(
            folder / SUBTASKS_FILE,
            task_list(children, parent_folder=folder.name),
            f"{folder.name}/{SUBTASKS_FILE}",
        )
    return found


def check_folders(store: TaskStore) -> list[str]:
    """Every record past `not-planned` needs a folder whose slug matches its name."""
    found: list[str] = []
    for record in sorted(store.all_records(), key=lambda r: r.id):
        if record.status == DEFAULT_STATUS:
            continue
        expected = store.planned_folder(record)
        actual = _existing_folder(expected)
        if actual is None:
            found.append(f"missing folder: {record.id} is {record.status} but has none")
        elif actual.name != expected.name:
            found.append(
                f"wrong slug: {record.id} folder is {actual.name}, expected {expected.name}"
            )
    return found


def check_parents(store: TaskStore) -> list[str]:
    """A subtask's parent must be registered, of type supertask, and planned."""
    by_id = {r.id: r for r in store.all_records()}
    found: list[str] = []
    for record in sorted(store.all_records(), key=lambda r: r.id):
        parent_id = record.parent
        if parent_id is None:
            continue
        parent = by_id.get(parent_id)
        if parent is None:
            found.append(f"orphan subtask: {record.id} points at unregistered parent {parent_id}")
        elif parent.type != SUPERTASK_TYPE:
            found.append(f"bad parent: {record.id}'s parent {parent_id} is not a supertask")
        elif not store.planned_folder(parent).is_dir():
            found.append(f"unplanned parent: {record.id}'s parent {parent_id} is not planned")
    return found


def _records_dir(store: TaskStore) -> Path:
    return store.root / RECORDS_FOLDER


def _read_json(path: Path) -> object:
    """Read a file as a JSON value; `None` stands for unreadable or invalid."""
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _compare(path: Path, expected: str, label: str) -> list[str]:
    """One finding when a view is absent or differs from what renders now."""
    if not path.is_file():
        return [f"missing view: {label}"]
    if path.read_text() != expected:
        return [f"stale view: {label} differs from the records"]
    return []


def _existing_folder(expected: Path) -> Path | None:
    """The working folder, found by ID prefix when the slug has drifted."""
    if expected.is_dir():
        return expected
    task_id = expected.name.split(FOLDER_SEP)[0]
    matches = sorted(expected.parent.glob(f"{task_id}{FOLDER_SEP}*"))
    return matches[0] if matches else None