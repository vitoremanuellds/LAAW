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
  sync tasks <push|pull>  Push/pull the task ledger to/from the central repo
                        pointed at by .laaw/config.json. `pull` accepts
                        --force to replace a non-empty local tasks directory.
  task status <id> <status>  Set a task's status, regenerate the tables, and
                        auto-push to the central repo when .laaw/config.json
                        exists.
  setup [project]           Bootstrap a project: workflow files, skills,
                        AGENTS.md marker section, .laaw/config.json pointer,
                        central-repo project folder (created if needed).
                        Options: --workflow, --skills, --no-agents-md,
                        --tasks-repo, --tasks-dir.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .constants import (
    ADD_DEP_HELP,
    ARG_NO_AGENTS_MD,
    ARG_SKILLS,
    ARG_TASKS_DIR,
    ARG_TASKS_REPO,
    ARG_WORKFLOW,
    COMMAND_SETUP,
    NO_AGENTS_MD_HELP,
    SETUP_HELP,
    SETUP_PATH_HELP,
    SKILLS_OPT_HELP,
    TASKS_DIR_HELP,
    TASKS_REPO_HELP,
    WORKFLOW_OPT_HELP,
    AUTO_PUSH_SKIPPED_MSG,
    ARG_FORCE,
    ARG_STATUS,
    ARG_SUBACTION,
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
    COMMAND_PULL,
    COMMAND_PUSH,
    COMMAND_STATUS,
    COMMAND_SYNC_TASKS,
    COMMAND_TASK,
    COMMAND_TASKS,
    COMMAND_WORKFLOW,
    CONFIG_FILE,
    DOT_LAAW_DIR,
    DEFAULT_CURRENT_DIR,
    DESC_HELP,
    DEPS_HELP,
    EMPTY,
    ERROR_PREFIX,
    FORCE_HELP,
    ID_HELP,
    NAME_HELP,
    NARGS_OPTIONAL,
    PARENT_HELP,
    PATH_HELP_SKILLS,
    PULL_HELP,
    PUSH_HELP,
    PATH_HELP_WORKFLOW,
    PROG,
    REMOVE_DEP_HELP,
    SKILLS_HELP,
    STATUS_HELP,
    STORE_TRUE,
    SYNC_HELP,
    SYNC_TASKS_HELP,
    TASKS_FOLDER,
    TASK_ADD_HELP,
    TASK_DELETE_HELP,
    TASK_EDIT_HELP,
    TASKS_RENDER_HELP,
    TASK_STATUS_HELP,
    TYPE_HELP,
    WORKFLOW_HELP,
)
from .config import Config, ConfigError, load_config
from .ledger import TaskStore, add_task, delete_task, edit_task, render_views, row_for, set_status
from .paths import CheckoutRoot, checkout_root
from .sync import pull_tasks, push_tasks, sync_skills, sync_workflow
from .setup import run_setup


class Cli:
    """Argument parsing and command dispatch for the LAAW CLI.

    Entry points: `bin/laaw`, `bin/laaw.ps1`, and `python -m laaw`
    (with the `cli/` directory on `PYTHONPATH`).
    """

    _checkout_root: CheckoutRoot

    @staticmethod
    def _fail(message: str) -> None:
        sys.exit(ERROR_PREFIX.format(message=message))

    def __init__(self) -> None:
        self._checkout_root = checkout_root()

    def run(self, argv: list[str] | None = None) -> None:
        args = self._build_parser().parse_args(argv)
        if args.command == COMMAND_SYNC and args.action == COMMAND_WORKFLOW:
            target = Path(getattr(args, ARG_PATH)).expanduser().resolve()
            store = TaskStore(target / DOT_LAAW_DIR / TASKS_FOLDER)
            try:
                sync_workflow(self._checkout_root, target, store=store)
                store.flush()
            except SystemExit:
                raise
            return
        if args.command == COMMAND_SYNC and args.action == COMMAND_SKILLS:
            target = Path(getattr(args, ARG_PATH)).expanduser().resolve()
            sync_skills(self._checkout_root.skills_dir, target)
            return
        # Load the config once after command identification, for the commands that need it.
        try:
            if args.command == COMMAND_SYNC and args.action == COMMAND_SYNC_TASKS:
                self._dispatch_sync_tasks(args)
            elif args.command == COMMAND_TASK:
                store = TaskStore(Path().resolve() / ".laaw" / "tasks")
                try:
                    self._dispatch_task(args, store)
                    store.flush()
                except SystemExit:
                    raise
                if getattr(args, "action", None) == COMMAND_STATUS:
                    self._auto_push()
            elif args.command == COMMAND_TASKS:
                self._dispatch_tasks(args)
            elif args.command == COMMAND_SETUP:
                target = Path(getattr(args, ARG_PATH)).expanduser().resolve()
                store = TaskStore(target / DOT_LAAW_DIR / TASKS_FOLDER)
                try:
                    run_setup(
                        self._checkout_root,
                        target=target,
                        workflow=getattr(args, ARG_WORKFLOW),
                        skills=getattr(args, ARG_SKILLS),
                        no_agents_md=getattr(args, ARG_NO_AGENTS_MD),
                        tasks_repo=getattr(args, ARG_TASKS_REPO),
                        tasks_dir=getattr(args, ARG_TASKS_DIR),
                        store=store,
                    )
                    store.flush()
                except SystemExit:
                    raise
        except SystemExit:
            raise

    def _dispatch_task(self, args: argparse.Namespace, store: TaskStore) -> None:
        if args.action == "add":
            deps = [d.strip() for d in getattr(args, ARG_DEPS, EMPTY).split(",") if d.strip()] if getattr(args, ARG_DEPS) else []
            meta = add_task(
                store,
                name=getattr(args, ARG_NAME),
                description=getattr(args, ARG_DESCRIPTION, EMPTY),
                type=getattr(args, ARG_TYPE, "simple"),
                deps=deps,
                parent=getattr(args, ARG_PARENT),
            )
            render_views(store)
            print(row_for(store, meta.id))
        elif args.action == "edit":
            meta = edit_task(
                store,
                task_id=getattr(args, ARG_ID),
                name=getattr(args, ARG_NAME),
                description=getattr(args, ARG_DESCRIPTION),
                type=getattr(args, ARG_TYPE),
                add_dep=getattr(args, ARG_ADD_DEP),
                remove_dep=getattr(args, ARG_REMOVE_DEP),
            )
            render_views(store)
            print(row_for(store, meta.id))
        elif args.action == "delete":
            delete_task(store, getattr(args, ARG_ID))
        elif args.action == COMMAND_STATUS:
            meta = set_status(store, getattr(args, ARG_ID), getattr(args, ARG_STATUS))
            render_views(store)
            print(row_for(store, meta.id))

    def _dispatch_tasks(self, args: argparse.Namespace) -> None:
        if args.action == "render":
            store = TaskStore(Path().resolve() / ".laaw" / "tasks")
            render_views(store)
            store.flush()


    def _dispatch_sync_tasks(self, args: argparse.Namespace) -> None:
        config = self._load_config()
        base = Path().resolve()
        store = TaskStore(base / DOT_LAAW_DIR / TASKS_FOLDER)
        if args.subaction == COMMAND_PUSH:
            push_tasks(config.central_repo, config.project, base=base, store=store)
        else:
            pull_tasks(config.central_repo, config.project, base=base, store=store, force=getattr(args, ARG_FORCE))

    def _load_config(self) -> Config:
        try:
            return load_config(Path().resolve())
        except ConfigError as e:
            self._fail(str(e))
            raise AssertionError("unreachable")

    def _auto_push(self) -> None:
        config_path = Path().resolve() / DOT_LAAW_DIR / CONFIG_FILE
        if not config_path.is_file():
            print(AUTO_PUSH_SKIPPED_MSG.format(path=str(config_path)))
            return
        config = self._load_config()
        push_tasks(config.central_repo, config.project, Path().resolve())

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

        p_status = task_sub.add_parser(COMMAND_STATUS, help=TASK_STATUS_HELP)
        p_status.add_argument(ARG_ID, help=ID_HELP)
        p_status.add_argument(ARG_STATUS, help=STATUS_HELP)

        # tasks subcommand group
        p_tasks = sub.add_parser(COMMAND_TASKS, help="task table operations")
        tasks_sub = p_tasks.add_subparsers(dest="action", required=True)
        tasks_sub.add_parser("render", help=TASKS_RENDER_HELP)

        # sync tasks: push/pull against the central repo
        p_sync_tasks = sync_sub.add_parser(COMMAND_SYNC_TASKS, help=SYNC_TASKS_HELP)
        sync_tasks_sub = p_sync_tasks.add_subparsers(dest=ARG_SUBACTION, required=True)
        sync_tasks_sub.add_parser(COMMAND_PUSH, help=PUSH_HELP)
        p_pull = sync_tasks_sub.add_parser(COMMAND_PULL, help=PULL_HELP)
        p_pull.add_argument(
            f"--{ARG_FORCE}",
            dest=ARG_FORCE,
            action=STORE_TRUE,
            default=False,
            help=FORCE_HELP,
        )

        # setup subcommand
        p_setup = sub.add_parser(COMMAND_SETUP, help=SETUP_HELP)
        p_setup.add_argument(
            ARG_PATH,
            nargs=NARGS_OPTIONAL,
            default=DEFAULT_CURRENT_DIR,
            help=SETUP_PATH_HELP,
        )
        p_setup.add_argument(f"--{ARG_WORKFLOW}", dest=ARG_WORKFLOW, nargs="?", default=None, help=WORKFLOW_OPT_HELP)
        p_setup.add_argument(f"--{ARG_SKILLS}", dest=ARG_SKILLS, nargs="?", default=None, help=SKILLS_OPT_HELP)
        p_setup.add_argument(f"--{ARG_NO_AGENTS_MD}", dest=ARG_NO_AGENTS_MD, action=STORE_TRUE, default=False, help=NO_AGENTS_MD_HELP)
        p_setup.add_argument(f"--{ARG_TASKS_REPO}", dest=ARG_TASKS_REPO, nargs="?", default=None, help=TASKS_REPO_HELP)
        p_setup.add_argument(f"--{ARG_TASKS_DIR}", dest=ARG_TASKS_DIR, nargs="?", default=None, help=TASKS_DIR_HELP)

        return parser


def main() -> None:
    Cli().run()


if __name__ == "__main__":
    main()
