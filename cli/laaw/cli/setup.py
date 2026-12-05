"""Handler for the `laaw setup` subcommand."""

from __future__ import annotations

import argparse

from ..constants import DOT_LAAW_DIR, TASKS_FOLDER
from ..ledger import TaskStore
from ..paths import CheckoutRoot
from ..setup import run_setup
from .types import SetupArgs


def handle(args: argparse.Namespace, checkout: CheckoutRoot) -> None:
    """Dispatch a parsed `laaw setup …` invocation."""
    parsed = SetupArgs.from_namespace(args)
    store = TaskStore(parsed.path / DOT_LAAW_DIR / TASKS_FOLDER)
    run_setup(
        checkout,
        target=parsed.path,
        workflow=parsed.workflow,
        skills=parsed.skills,
        no_agents_md=parsed.no_agents_md,
        tasks_repo=parsed.tasks_repo,
        tasks_dir=parsed.tasks_dir,
        store=store,
    )
    store.flush()
