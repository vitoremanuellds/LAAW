"""Manage the LAAW marker section in a project's AGENTS.md file."""

from __future__ import annotations

import sys
from pathlib import Path

from ..constants import (
    AGENTS_MD_APPENDED_MSG,
    AGENTS_MD_BEGIN,
    AGENTS_MD_CREATED_MSG,
    AGENTS_MD_END,
    AGENTS_MD_SECTION,
    AGENTS_MD_UPDATED_MSG,
    EMPTY,
    ERROR_PREFIX,
    NEWLINE,
    NOT_A_DIRECTORY_MSG,
)


def apply_agents_md_section(path: Path) -> None:
    """Write the LAAW section between the `laaw:begin` / `laaw:end` markers.

    Replace the section if the markers exist; append it if the file exists
    without markers; create the file if it is missing.
    """
    if not path.parent.is_dir():
        _fail(NOT_A_DIRECTORY_MSG.format(target=path.parent))
    if not path.exists():
        path.write_text(AGENTS_MD_SECTION)
        print(AGENTS_MD_CREATED_MSG.format(path=path))
        return
    content = path.read_text()
    if AGENTS_MD_BEGIN in content and AGENTS_MD_END in content:
        path.write_text(_replaced(content))
        print(AGENTS_MD_UPDATED_MSG.format(path=path))
        return
    if content and not content.endswith(NEWLINE):
        content += NEWLINE
    path.write_text(content + AGENTS_MD_SECTION)
    print(AGENTS_MD_APPENDED_MSG.format(path=path))


def _replaced(content: str) -> str:
    start = content.index(AGENTS_MD_BEGIN)
    end = content.index(AGENTS_MD_END, start) + len(AGENTS_MD_END)
    prefix = content[:start].rstrip(NEWLINE)
    suffix = content[end:].lstrip(NEWLINE)
    if not prefix:
        return AGENTS_MD_SECTION + suffix
    return prefix + NEWLINE + AGENTS_MD_SECTION + (NEWLINE + suffix if suffix else EMPTY)


def _fail(message: str) -> None:
    sys.exit(ERROR_PREFIX.format(message=message))
