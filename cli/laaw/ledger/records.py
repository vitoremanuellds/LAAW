"""Task ledger records: the TaskMeta dataclass and ID/slug helpers."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from ..constants import EMPTY, HYPHEN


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
