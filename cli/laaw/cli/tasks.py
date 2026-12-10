"""Handlers for the `laaw tasks` subcommand family."""

from __future__ import annotations

import argparse
from pathlib import Path

from ..constants import DOT_LAAW_DIR, TASKS_FOLDER
from ..ledger import TaskStore, get, render_views, task_tree
from .types import TasksListArgs, action_of


def handle(args: argparse.Namespace) -> None:
    """Dispatch a parsed `laaw tasks …` invocation."""
    action = action_of(args)
    if action == "render":
        _render()
    elif action == "list":
        _list(TasksListArgs.from_namespace(args))
    else:  # argparse enforces the required action; unreachable
        raise AssertionError(f"unhandled tasks action: {action}")


def _render() -> None:
    store = TaskStore(Path().resolve() / DOT_LAAW_DIR / TASKS_FOLDER)
    render_views(store)
    store.flush()


def _list(parsed: TasksListArgs) -> None:
    store = TaskStore(Path().resolve() / DOT_LAAW_DIR / TASKS_FOLDER)
    records = store.all_records()
    if parsed.task_id is not None:
        get(store, parsed.task_id)  # exits with an error when the ID is unknown
    tree = task_tree(records, focus_id=parsed.task_id, include_finished=parsed.all_tasks)
    if tree:
        print(tree)
