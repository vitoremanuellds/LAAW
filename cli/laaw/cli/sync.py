"""Handlers for the `laaw sync` subcommand family."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..config import Config, ConfigError, load_config
from ..constants import (
    COMMAND_PULL,
    COMMAND_PUSH,
    COMMAND_SKILLS,
    COMMAND_SYNC_TASKS,
    COMMAND_WORKFLOW,
    DOT_LAAW_DIR,
    ERROR_PREFIX,
    TASKS_FOLDER,
)
from ..ledger import TaskStore
from ..paths import CheckoutRoot
from ..sync import pull_tasks, push_tasks, sync_skills, sync_workflow
from .types import SyncSkillsArgs, SyncTasksArgs, SyncWorkflowArgs, action_of


def handle(args: argparse.Namespace, checkout: CheckoutRoot) -> None:
    """Dispatch a parsed `laaw sync …` invocation."""
    action = action_of(args)
    if action == COMMAND_WORKFLOW:
        _workflow(SyncWorkflowArgs.from_namespace(args), checkout)
    elif action == COMMAND_SKILLS:
        _skills(SyncSkillsArgs.from_namespace(args), checkout)
    elif action == COMMAND_SYNC_TASKS:
        _sync_tasks(SyncTasksArgs.from_namespace(args))
    else:  # argparse enforces the required subaction; unreachable
        _fail(f"unknown sync action: {action}")


def _workflow(parsed: SyncWorkflowArgs, checkout: CheckoutRoot) -> None:
    store = TaskStore(parsed.path / DOT_LAAW_DIR / TASKS_FOLDER)
    sync_workflow(checkout, parsed.path, store=store)
    store.flush()


def _skills(parsed: SyncSkillsArgs, checkout: CheckoutRoot) -> None:
    sync_skills(checkout.skills_dir, parsed.path)


def _sync_tasks(parsed: SyncTasksArgs) -> None:
    config = _load_config()
    base = Path().resolve()
    store = TaskStore(base / DOT_LAAW_DIR / TASKS_FOLDER)
    if parsed.subaction == COMMAND_PUSH:
        push_tasks(config.central_repo, config.project, base=base, store=store)
    elif parsed.subaction == COMMAND_PULL:
        pull_tasks(config.central_repo, config.project, base=base, store=store, force=parsed.force)
    else:  # argparse enforces the required subaction; unreachable
        _fail(f"unknown sync tasks subaction: {parsed.subaction}")


def _load_config() -> Config:
    try:
        return load_config(Path().resolve())
    except ConfigError as e:
        _fail(str(e))
        raise AssertionError("unreachable")


def _fail(message: str) -> None:
    sys.exit(ERROR_PREFIX.format(message=message))
