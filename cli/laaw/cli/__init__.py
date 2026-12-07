"""LAAW CLI — command surface dispatch.

Subcommands:
  sync workflow [path]  Copy the workflow files into .laaw/workflow/ of the
                        target project. `path` defaults to the current
                        directory. Also creates the .laaw/tasks/ and
                        .laaw/context/ skeleton with their tables (_tasks.md,
                        _index.md), and makes sure .laaw/tasks/ and
                        .laaw/workflow/ are git-ignored.
  sync skills <path>    Copy the skills from the LAAW skills/ folder into the
                        given path.
  sync tasks <push|pull>  Push/pull the task ledger to/from the central repo
                        pointed at by .laaw/config.json. `pull` accepts
                        --force to replace a non-empty local tasks directory.
  task add|edit|delete|status  Manage the task ledger.
  tasks <render|list>   Regenerate the generated views, or print the task
                        tree to stdout.
  setup [project]       Bootstrap a project: workflow files, skills,
                        AGENTS.md marker section, .laaw/config.json pointer,
                        central-repo project folder (created if needed).
                        Options: --workflow, --skills, --no-agents-md,
                        --tasks-repo, --tasks-dir.
"""

from __future__ import annotations

from ..constants import COMMAND_SETUP, COMMAND_SYNC, COMMAND_TASK, COMMAND_TASKS
from ..paths import CheckoutRoot, checkout_root
from . import setup, sync, task, tasks
from .parser import build_parser
from .types import command_of


def main() -> None:
    """Entry point for `bin/laaw` and `python -m laaw`."""
    run()


def run(argv: list[str] | None = None) -> None:
    """Parse `argv` (defaults to sys.argv) and dispatch to the command handler."""
    checkout = checkout_root()
    args = build_parser().parse_args(argv)
    command = command_of(args)
    if command == COMMAND_SYNC:
        sync.handle(args, checkout)
    elif command == COMMAND_TASK:
        task.handle(args)
    elif command == COMMAND_TASKS:
        tasks.handle(args)
    elif command == COMMAND_SETUP:
        setup.handle(args, checkout)
