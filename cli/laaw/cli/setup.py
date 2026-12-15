"""Handler for the `laaw setup` subcommand."""

from __future__ import annotations

import argparse

from ..paths import CheckoutRoot
from ..setup import run_setup
from .types import SetupArgs


def handle(args: argparse.Namespace, checkout: CheckoutRoot) -> None:
    """Dispatch a parsed `laaw setup …` invocation."""
    parsed = SetupArgs.from_namespace(args)
    run_setup(
        checkout,
        target=parsed.path,
        workflow=parsed.workflow,
        skills=parsed.skills,
        no_agents_md=parsed.no_agents_md,
        tasks_repo=parsed.tasks_repo,
        tasks_dir=parsed.tasks_dir,
    )