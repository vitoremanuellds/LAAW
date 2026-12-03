"""Orchestrates the `setup` command: workflow, skills, AGENTS.md, central linking."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from ..config import Config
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
    PROJECTS_HEADER,
    PROJECT_SELECT_PROMPT,
    SELECTED_PROJECT_MSG,
    SPACE,
)
from ..constants import CONFIG_KEY_CENTRAL_REPO, CONFIG_KEY_PROJECT
from ..paths import Paths
from ..sync.skills import SkillsSync
from ..sync.workflow import WorkflowSync
from .agents_md import AgentsMdSection
from .config_writer import ConfigWriter

if TYPE_CHECKING:
    from ..ledger.storage import TaskStore


class Setup:
    """Runs the full project bootstrap in order.

    Sequence: WorkflowSync -> SkillsSync -> AgentsMdSection (unless skipped)
    -> central linking (flag -> existing config -> prompt; project: flag ->
    numbered list / name prompt) -> ConfigWriter (folder, commit, pointer).
    User-facing prompts go through an injectable callable (default `input`).
    """

    _paths: Paths
    _prompt: Callable[[str], str]

    def __init__(self, paths: Paths, prompt: Callable[[str], str] | None = None) -> None:
        self._paths = paths
        self._prompt = prompt if prompt is not None else input

    def run(
        self,
        target: Path,
        workflow: str | None = None,
        skills: str | None = None,
        no_agents_md: bool = False,
        tasks_repo: str | None = None,
        tasks_dir: str | None = None,
        store: TaskStore | None = None,
    ) -> None:
        target = target.expanduser().resolve()
        if not target.is_dir():
            self._fail(NOT_A_DIRECTORY_MSG.format(target=target))

        WorkflowSync(self._paths).sync(target, Path(workflow) if workflow is not None else None, store=store)
        SkillsSync(self._paths).sync(target / (skills or DEFAULT_SKILLS_DEST))

        agents = target / AGENTS_MD_FILE
        if no_agents_md:
            print(AGENTS_MD_SKIPPED_MSG)
        else:
            AgentsMdSection(agents).apply()

        self._link_central(target, tasks_repo, tasks_dir, store)

    def _link_central(self, target: Path, tasks_repo: str | None, tasks_dir: str | None, store: TaskStore | None = None) -> None:
        if tasks_repo is not None:
            central = Path(tasks_repo).expanduser().resolve()
        elif (target / DOT_LAAW_DIR / CONFIG_FILE).is_file():
            central = Config(target).central_repo
        else:
            answer = self._prompt(CENTRAL_PATH_PROMPT).strip()
            if not answer:
                print(CENTRAL_SKIPPED_MSG)
                return
            central = Path(answer).expanduser().resolve()

        project = self._select_project(central, target, tasks_dir)
        ConfigWriter.create_project(central, project)
        ConfigWriter.commit_if_repo(central, project)
        if store is not None:
            pointer_path = target / DOT_LAAW_DIR / CONFIG_FILE
            data = {CONFIG_KEY_CENTRAL_REPO: str(central), CONFIG_KEY_PROJECT: project}
            store.write_file(pointer_path, json.dumps(data, indent=2) + "\n")
        else:
            ConfigWriter(target).write(central, project)
        print(POINTER_WRITTEN_MSG.format(path=target / DOT_LAAW_DIR / CONFIG_FILE))

    def _select_project(self, central: Path, target: Path, tasks_dir: str | None) -> str:
        if tasks_dir is not None:
            return tasks_dir
        projects = ConfigWriter.list_projects(central)
        if not projects:
            return self._new_project_name(target)
        print(PROJECTS_HEADER.format(central=central))
        for i, name in enumerate(projects, 1):
            print(SPACE.join((str(i), name)))
        answer = self._prompt(PROJECT_SELECT_PROMPT).strip()
        if answer.isdigit() and 1 <= int(answer) <= len(projects):
            project = projects[int(answer) - 1]
            print(SELECTED_PROJECT_MSG.format(project=project))
            return project
        return self._new_project_name(target)

    def _new_project_name(self, target: Path) -> str:
        answer = self._prompt(NEW_PROJECT_PROMPT.format(default=target.name)).strip()
        project = answer or target.name
        print(NEW_PROJECT_MSG.format(project=project))
        return project

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))
