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
    ADD_DEP_HELP,
    ARG_ADD_DEP,
    ARG_ACTION,
    ARG_COMMAND,
    ARG_DEPS,
    ARG_DESCRIPTION,
    ARG_ID,
    ARG_NAME,
    ARG_PARENT,
    ARG_PATH,
    ARG_REMOVE_DEP,
    ARG_TYPE,
    COMMAND_SKILLS,
    COMMAND_SYNC,
    COMMAND_TASK,
    COMMAND_TASKS,
    COMMAND_WORKFLOW,
    DEFAULT_CURRENT_DIR,
    DESC_HELP,
    DEPS_HELP,
    EMPTY,
    ID_HELP,
    NAME_HELP,
    NARGS_OPTIONAL,
    PARENT_HELP,
    PATH_HELP_SKILLS,
    PATH_HELP_WORKFLOW,
    PROG,
    REMOVE_DEP_HELP,
    SKILLS_HELP,
    SYNC_HELP,
    TASK_ADD_HELP,
    TASK_DELETE_HELP,
    TASK_EDIT_HELP,
    TASKS_RENDER_HELP,
    TYPE_HELP,
    WORKFLOW_HELP,
)
from .ledger import Ledger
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
        if args.command == COMMAND_SYNC:
            target = Path(getattr(args, ARG_PATH)).expanduser().resolve()
            if args.action == COMMAND_WORKFLOW:
                WorkflowSync(self._paths).sync(target)
            elif args.action == COMMAND_SKILLS:
                SkillsSync(self._paths).sync(target)
        elif args.command == COMMAND_TASK:
            self._dispatch_task(args)
        elif args.command == COMMAND_TASKS:
            self._dispatch_tasks(args)

    def _dispatch_task(self, args: argparse.Namespace) -> None:
        ledger = Ledger(Path().resolve() / ".laaw" / "tasks")
        if args.action == "add":
            deps = [d.strip() for d in getattr(args, ARG_DEPS, EMPTY).split(",") if d.strip()] if getattr(args, ARG_DEPS) else []
            ledger.create(
                name=getattr(args, ARG_NAME),
                description=getattr(args, ARG_DESCRIPTION, EMPTY),
                type=getattr(args, ARG_TYPE, "simple"),
                deps=deps,
                parent=getattr(args, ARG_PARENT),
            )
        elif args.action == "edit":
            ledger.update(
                task_id=getattr(args, ARG_ID),
                name=getattr(args, ARG_NAME),
                description=getattr(args, ARG_DESCRIPTION),
                type=getattr(args, ARG_TYPE),
                add_dep=getattr(args, ARG_ADD_DEP),
                remove_dep=getattr(args, ARG_REMOVE_DEP),
            )
        elif args.action == "delete":
            ledger.delete(getattr(args, ARG_ID))

    def _dispatch_tasks(self, args: argparse.Namespace) -> None:
        if args.action == "render":
            Ledger(Path().resolve() / ".laaw" / "tasks").render()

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

        # task subcommand group
        p_task = sub.add_parser(COMMAND_TASK, help="manage the task ledger")
        task_sub = p_task.add_subparsers(dest="action", required=True)

        p_add = task_sub.add_parser("add", help=TASK_ADD_HELP)
        p_add.add_argument(ARG_NAME, help=NAME_HELP)
        p_add.add_argument(f"--{ARG_DESCRIPTION}", dest=ARG_DESCRIPTION, nargs="?", default=EMPTY, help=DESC_HELP)
        p_add.add_argument(f"--{ARG_TYPE}", dest=ARG_TYPE, nargs="?", default="simple", help=TYPE_HELP)
        p_add.add_argument(f"--{ARG_DEPS}", dest=ARG_DEPS, nargs="?", default=EMPTY, help=DEPS_HELP)
        p_add.add_argument(f"--{ARG_PARENT}", dest=ARG_PARENT, nargs="?", default=None, help=PARENT_HELP)

        p_edit = task_sub.add_parser("edit", help=TASK_EDIT_HELP)
        p_edit.add_argument(ARG_ID, help=ID_HELP)
        p_edit.add_argument(f"--{ARG_NAME}", dest=ARG_NAME, nargs="?", default=None, help=NAME_HELP)
        p_edit.add_argument(f"--{ARG_DESCRIPTION}", dest=ARG_DESCRIPTION, nargs="?", default=None, help=DESC_HELP)
        p_edit.add_argument(f"--{ARG_TYPE}", dest=ARG_TYPE, nargs="?", default=None, help=TYPE_HELP)
        p_edit.add_argument(f"--{ARG_ADD_DEP}", dest=ARG_ADD_DEP, nargs="?", default=None, help=ADD_DEP_HELP)
        p_edit.add_argument(f"--{ARG_REMOVE_DEP}", dest=ARG_REMOVE_DEP, nargs="?", default=None, help=REMOVE_DEP_HELP)

        p_delete = task_sub.add_parser("delete", help=TASK_DELETE_HELP)
        p_delete.add_argument(ARG_ID, help=ID_HELP)

        # tasks subcommand group
        p_tasks = sub.add_parser(COMMAND_TASKS, help="task table operations")
        tasks_sub = p_tasks.add_subparsers(dest="action", required=True)
        tasks_sub.add_parser("render", help=TASKS_RENDER_HELP)

        return parser


def main() -> None:
    Cli().run()


if __name__ == "__main__":
    main()
