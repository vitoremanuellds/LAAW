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
from ..paths import Paths


class SkillsSync:
    """Copies every skill folder from the LAAW checkout into a destination."""

    _paths: Paths

    def __init__(self, paths: Paths) -> None:
        self._paths = paths

    def sync(self, dest: Path) -> None:
        src = self._paths.skills_dir
        if not src.is_dir():
            self._fail(NOT_IN_CHECKOUT_MSG.format(src=src))

        skills = sorted(p for p in src.iterdir() if p.is_dir())
        if not skills:
            self._fail(NO_SKILLS_MSG.format(src=src))

        dest.mkdir(parents=True, exist_ok=True)
        for skill in skills:
            shutil.copytree(skill, dest / skill.name, dirs_exist_ok=True)
            print(COPIED_MSG.format(name=skill.name, dest=dest / skill.name))

        print(SKILLS_SYNCED_MSG.format(count=len(skills), dest=dest))

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
