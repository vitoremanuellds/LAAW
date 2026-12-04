"""Task ledger records: the TaskRecord dataclass and ID/slug helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from ..constants import HYPHEN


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
