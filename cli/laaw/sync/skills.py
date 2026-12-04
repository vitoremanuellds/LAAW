"""Sync the skill folders into a path."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from ..constants import (
    COPIED_MSG,
    ERROR_PREFIX,
    NOT_IN_CHECKOUT_MSG,
    NO_SKILLS_MSG,
    SKILLS_SYNCED_MSG,
)


def sync_skills(skills_dir: Path, dest: Path) -> None:
    """Copy every skill folder from the LAAW checkout into `dest`."""
    if not skills_dir.is_dir():
        _fail(NOT_IN_CHECKOUT_MSG.format(src=skills_dir))

    skills = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if not skills:
        _fail(NO_SKILLS_MSG.format(src=skills_dir))

    dest.mkdir(parents=True, exist_ok=True)
    for skill in skills:
        shutil.copytree(skill, dest / skill.name, dirs_exist_ok=True)
        print(COPIED_MSG.format(name=skill.name, dest=dest / skill.name))

    print(SKILLS_SYNCED_MSG.format(count=len(skills), dest=dest))


def _fail(message: str) -> None:
    sys.exit(ERROR_PREFIX.format(message=message))
