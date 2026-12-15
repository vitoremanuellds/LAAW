"""Orchestrates the `setup` command: workflow, skills, AGENTS.md, central linking."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

from ..config import load_config
from ..constants import (
    AGENTS_MD_FILE,
    AGENTS_MD_SKIPPED_MSG,
    CENTRAL_PATH_PROMPT,
    CENTRAL_SKIPPED_MSG,
    CONFIG_FILE,
    DEFAULT_SKILLS_DEST,
    DOT_LAAW_DIR,
    ERROR_PREFIX,
    NEW_PROJECT_MSG,
    NEW_PROJECT_PROMPT,
    NOT_A_DIRECTORY_MSG,
    POINTER_WRITTEN_MSG,
    PROJECT_SELECT_PROMPT,
    PROJECTS_HEADER,
    SELECTED_PROJECT_MSG,
    SPACE,
)
from ..paths import CheckoutRoot
from ..sync.skills import sync_skills
from ..sync.workflow import sync_workflow
from .agents_md import apply_agents_md_section
from .config_writer import (
    commit_if_repo,
    create_project,
    list_projects,
    write_config_pointer,
)


def run_setup(
    checkout_root: CheckoutRoot,
    target: Path,
    workflow: str | None = None,
    skills: str | None = None,
    no_agents_md: bool = False,
    tasks_repo: str | None = None,
    tasks_dir: str | None = None,
    prompt: Callable[[str], str] = input,
) -> None:
    """Run the full project bootstrap in order.

    Sequence: workflow sync -> skills sync -> AGENTS.md section (unless
    skipped) -> central linking (flag -> existing config -> prompt; project:
    flag -> numbered list / name prompt) -> folder setup + commit + pointer.
    User-facing prompts go through an injectable callable (default `input`).
    """
    target = target.expanduser().resolve()
    if not target.is_dir():
        _fail(NOT_A_DIRECTORY_MSG.format(target=target))

    sync_workflow(
        checkout_root,
        target,
        Path(workflow) if workflow is not None else None,
    )
    sync_skills(checkout_root.skills_dir, target / (skills or DEFAULT_SKILLS_DEST))

    agents = target / AGENTS_MD_FILE
    if no_agents_md:
        print(AGENTS_MD_SKIPPED_MSG)
    else:
        apply_agents_md_section(agents)

    _link_central(target, tasks_repo, tasks_dir, prompt)


def _link_central(
    target: Path,
    tasks_repo: str | None,
    tasks_dir: str | None,
    prompt: Callable[[str], str],
) -> None:
    if tasks_repo is not None:
        central = Path(tasks_repo).expanduser().resolve()
    elif (target / DOT_LAAW_DIR / CONFIG_FILE).is_file():
        central = load_config(target).central_repo
    else:
        answer = prompt(CENTRAL_PATH_PROMPT).strip()
        if not answer:
            print(CENTRAL_SKIPPED_MSG)
            return
        central = Path(answer).expanduser().resolve()

    project = _select_project(central, target, tasks_dir, prompt)
    create_project(central, project)
    commit_if_repo(central, project)
    write_config_pointer(target, central, project)
    print(POINTER_WRITTEN_MSG.format(path=target / DOT_LAAW_DIR / CONFIG_FILE))


def _select_project(
    central: Path, target: Path, tasks_dir: str | None, prompt: Callable[[str], str]
) -> str:
    if tasks_dir is not None:
        return tasks_dir
    projects = list_projects(central)
    if not projects:
        return _new_project_name(target, prompt)
    print(PROJECTS_HEADER.format(central=central))
    for i, name in enumerate(projects, 1):
        print(SPACE.join((str(i), name)))
    answer = prompt(PROJECT_SELECT_PROMPT).strip()
    if answer.isdigit() and 1 <= int(answer) <= len(projects):
        project = projects[int(answer) - 1]
        print(SELECTED_PROJECT_MSG.format(project=project))
        return project
    return _new_project_name(target, prompt)


def _new_project_name(target: Path, prompt: Callable[[str], str]) -> str:
    answer = prompt(NEW_PROJECT_PROMPT.format(default=target.name)).strip()
    project = answer or target.name
    print(NEW_PROJECT_MSG.format(project=project))
    return project


def _fail(message: str) -> None:
    sys.exit(ERROR_PREFIX.format(message=message))
