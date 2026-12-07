"""Task ledger records: the TaskRecord dataclass and ID/slug helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import TypeIs

from ..constants import DEFAULT_TYPE, EMPTY, HYPHEN


def make_id(existing: set[str] | None = None, now: datetime | None = None) -> str:
    """Generate a unique ID from the current local time: YY-MM-DD-HHMM.

    The candidate is `now` (default: local time) truncated to the minute.
    If it already exists in `existing`, one minute is added, carrying into
    hour, day, month, and year, until the candidate is unique.
    """
    moment = now if now is not None else datetime.now()
    candidate = _encode(moment)
    while existing and candidate in existing:
        moment = moment.replace(second=0) + timedelta(minutes=1)
        candidate = _encode(moment)
    return candidate


def _encode(moment: datetime) -> str:
    """Encode a datetime truncated to the minute as YY-MM-DD-HHMM."""
    return f"{moment.year % 100:02d}{HYPHEN}{moment.month:02d}{HYPHEN}{moment.day:02d}{HYPHEN}{moment.hour:02d}{moment.minute:02d}"


def slugify(name: str) -> str:
    """Convert a name to a folder slug: lowercase, non-alphanumeric to hyphen."""
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", HYPHEN, s)
    s = re.sub(r"-+", HYPHEN, s).strip(HYPHEN)
    return s


@dataclass
class TaskRecord:
    """One task's ledger record (the contents of a records/<id>.json file)."""

    id: str
    status: str
    name: str
    description: str
    type: str
    dependencies: list[str] = field(default_factory=list)
    parent: str | None = None  # supertask ID for subtasks; None for top-level tasks
    folder: Path = Path()  # resolved record path, not serialized; set on load/create


def _is_json_object(value: object) -> TypeIs[dict[str, object]]:
    """Narrow a parsed JSON value to an object with typed field values."""
    return isinstance(value, dict)


def _is_json_list(value: object) -> TypeIs[list[object]]:
    """Narrow a parsed JSON value to an array with typed element values."""
    return isinstance(value, list)


def record_from_dict(data: object) -> TaskRecord | None:
    """Build a TaskRecord from a parsed JSON value, extracting every field.

    Returns None when `data` is not a JSON object, when a required field
    (id, status, name) is missing or not a string, or when an optional
    field has an unexpected type. The record's `folder` is left at its
    default; the loader assigns the record's actual path.
    """
    if not _is_json_object(data):
        return None
    task_id = data.get("id")
    status = data.get("status")
    name = data.get("name")
    if not isinstance(task_id, str) or not isinstance(status, str) or not isinstance(name, str):
        return None
    description = data.get("description", EMPTY)
    if not isinstance(description, str):
        return None
    task_type = data.get("type", DEFAULT_TYPE)
    if not isinstance(task_type, str):
        return None
    raw_dependencies = data.get("dependencies", [])
    if not _is_json_list(raw_dependencies):
        return None
    dependencies: list[str] = []
    for item in raw_dependencies:
        if not isinstance(item, str):
            return None
        dependencies.append(item)
    raw_parent = data.get("parent")
    parent: str | None = None
    if raw_parent is not None:
        if not isinstance(raw_parent, str):
            return None
        parent = raw_parent
    return TaskRecord(
        id=task_id,
        status=status,
        name=name,
        description=description,
        type=task_type,
        dependencies=dependencies,
        parent=parent,
    )
