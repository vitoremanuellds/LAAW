"""Task table rendering: row and table string builders (no I/O)."""

from __future__ import annotations

from ..constants import COMMA_SPACE, EMPTY, NEWLINE, TABLE_HEADER, TABLE_ROW
from .records import TaskMeta


def row_for(meta: TaskMeta) -> str:
    """Return the single-row table string for one task (no header)."""
    deps = COMMA_SPACE.join(meta.dependencies) if meta.dependencies else EMPTY
    return TABLE_ROW.format(
        id=meta.id, status=meta.status, name=meta.name, description=meta.description, type=meta.type, deps=deps
    )


def table(tasks: list[TaskMeta]) -> str:
    """Return the full table (header + rows + trailing newline) for a list of tasks."""
    rows = [row_for(m) for m in tasks]
    return TABLE_HEADER + NEWLINE.join(rows) + NEWLINE
