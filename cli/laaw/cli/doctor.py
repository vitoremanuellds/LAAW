"""Handler for `laaw doctor`: run the checks, report the findings, never write."""

from __future__ import annotations

import sys
from pathlib import Path

from ..constants import (
    DOCTOR_CLEAN_MSG,
    DOCTOR_FINDING_MSG,
    DOCTOR_FOUND_MSG,
    DOT_LAAW_DIR,
    TASKS_FOLDER,
)
from ..doctor import findings
from ..ledger import TaskStore


def handle() -> None:
    """Print one line per finding and exit 1 when there is any.

    The store is only ever loaded, never flushed, so a doctor run cannot alter
    the ledger even when the findings are real.
    """
    store = TaskStore(Path().resolve() / DOT_LAAW_DIR / TASKS_FOLDER)
    found = findings(store)
    if not found:
        print(DOCTOR_CLEAN_MSG)
        return
    print(DOCTOR_FOUND_MSG.format(count=len(found)))
    for finding in found:
        print(DOCTOR_FINDING_MSG.format(finding=finding))
    sys.exit(1)