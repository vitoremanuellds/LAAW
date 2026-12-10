"""Handler for the `laaw task` subcommand family."""

from __future__ import annotations

import argparse
from pathlib import Path

from ..constants import COMMAND_STATUS, DOT_LAAW_DIR, TASKS_FOLDER
from ..ledger import (
    TaskStore,
    add_task,
    delete_task,
    edit_task,
    render_views,
    row_for,
    set_status,
)
from ..sync import auto_push
from .types import TaskAddArgs, TaskDeleteArgs, TaskEditArgs, TaskStatusArgs, action_of


def handle(args: argparse.Namespace) -> None:
    """Dispatch a parsed `laaw task …` invocation."""
    store = TaskStore(Path().resolve() / DOT_LAAW_DIR / TASKS_FOLDER)
    action = action_of(args)
    if action == "add":
        _add(store, TaskAddArgs.from_namespace(args))
    elif action == "edit":
        _edit(store, TaskEditArgs.from_namespace(args))
    elif action == "delete":
        delete_task(store, TaskDeleteArgs.from_namespace(args).task_id)
        render_views(store)  # the deleted row must not linger in _tasks.md
    elif action == COMMAND_STATUS:
        _status(store, TaskStatusArgs.from_namespace(args))
    else:  # argparse enforces the required action; unreachable
        raise AssertionError(f"unhandled task action: {action}")
    store.flush()
    if action == COMMAND_STATUS:
        auto_push(Path().resolve())


def _add(store: TaskStore, parsed: TaskAddArgs) -> None:
    record = add_task(
        store,
        name=parsed.name,
        description=parsed.description,
        type=parsed.task_type,
        deps=list(parsed.deps),
        parent=parsed.parent,
    )
    render_views(store)
    print(row_for(store, record.id))


def _edit(store: TaskStore, parsed: TaskEditArgs) -> None:
    record = edit_task(
        store,
        task_id=parsed.task_id,
        name=parsed.name,
        description=parsed.description,
        type=parsed.task_type,
        add_dep=parsed.add_dep,
        remove_dep=parsed.remove_dep,
    )
    render_views(store)
    print(row_for(store, record.id))


def _status(store: TaskStore, parsed: TaskStatusArgs) -> None:
    record = set_status(store, parsed.task_id, parsed.status)
    render_views(store)
    print(row_for(store, record.id))
