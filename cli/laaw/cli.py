"""LAAW CLI — bootstrap the LAAW workflow into a project.

Subcommands:
  sync workflow [path]  Copy the workflow files into .laaw/workflow/ of the
                        target project. `path` defaults to the current
                        directory. Also creates the .laaw/tasks/ and
                        .laaw/context/ skeleton with their tables (_tasks.md,
                        _index.md), and makes sure .laaw/tasks/ and
                        .laaw/workflow/ are git-ignored.
  sync skills <path>    Copy the skills from the LAAW skills/ folder into the
                        given path.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .constants import (
    ARG_ACTION,
    ARG_COMMAND,
    ARG_PATH,
    COMMAND_SKILLS,
    COMMAND_SYNC,
    COMMAND_WORKFLOW,
    DEFAULT_CURRENT_DIR,
    NARGS_OPTIONAL,
    PATH_HELP_SKILLS,
    PATH_HELP_WORKFLOW,
    PROG,
    SKILLS_HELP,
    SYNC_HELP,
    WORKFLOW_HELP,
)
from .paths import Paths
from .setup.skills import SkillsSync
from .setup.workflow import WorkflowSync


class Cli:
    """Argument parsing and command dispatch for the LAAW CLI.

    Entry points: `bin/laaw.sh`, `bin/laaw.ps1`, and `python -m laaw`
    (with the `cli/` directory on `PYTHONPATH`).
    """

    _paths: Paths

    def __init__(self) -> None:
        self._paths = Paths()

    def run(self, argv: list[str] | None = None) -> None:
        args = self._build_parser().parse_args(argv)
        target = Path(getattr(args, ARG_PATH)).expanduser().resolve()
        if args.command == COMMAND_SYNC and args.action == COMMAND_WORKFLOW:
            WorkflowSync(self._paths).sync(target)
        elif args.command == COMMAND_SYNC and args.action == COMMAND_SKILLS:
            SkillsSync(self._paths).sync(target)

    def _build_parser(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(prog=PROG)
        sub = parser.add_subparsers(dest=ARG_COMMAND, required=True)

        p_sync = sub.add_parser(COMMAND_SYNC, help=SYNC_HELP)
        sync_sub = p_sync.add_subparsers(dest=ARG_ACTION, required=True)

        p_workflow = sync_sub.add_parser(COMMAND_WORKFLOW, help=WORKFLOW_HELP)
        p_workflow.add_argument(
            ARG_PATH,
            nargs=NARGS_OPTIONAL,
            default=DEFAULT_CURRENT_DIR,
            help=PATH_HELP_WORKFLOW,
        )

        p_skills = sync_sub.add_parser(COMMAND_SKILLS, help=SKILLS_HELP)
        p_skills.add_argument(ARG_PATH, help=PATH_HELP_SKILLS)
        return parser


def main() -> None:
    Cli().run()


if __name__ == "__main__":
    main()
