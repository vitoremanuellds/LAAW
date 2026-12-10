"""Argument parser construction for the LAAW CLI."""

from __future__ import annotations

import argparse

from ..constants import (
    ADD_DEP_HELP,
    ARG_ACTION,
    ARG_ADD_DEP,
    ARG_ALL,
    ARG_COMMAND,
    ARG_DEPS,
    ARG_DESCRIPTION,
    ARG_FORCE,
    ARG_ID,
    ARG_NAME,
    ARG_NO_AGENTS_MD,
    ARG_PARENT,
    ARG_PATH,
    ARG_REMOVE_DEP,
    ARG_SKILLS,
    ARG_STATUS,
    ARG_SUBACTION,
    ARG_TASKS_DIR,
    ARG_TASKS_REPO,
    ARG_TYPE,
    ARG_WORKFLOW,
    COMMAND_DOCTOR,
    COMMAND_PULL,
    COMMAND_PUSH,
    COMMAND_SETUP,
    COMMAND_SKILLS,
    COMMAND_STATUS,
    COMMAND_SYNC,
    COMMAND_SYNC_TASKS,
    COMMAND_TASK,
    COMMAND_TASKS,
    COMMAND_WORKFLOW,
    DEFAULT_CURRENT_DIR,
    DEPS_HELP,
    DESC_HELP,
    DOCTOR_HELP,
    EMPTY,
    FORCE_HELP,
    ID_HELP,
    NAME_HELP,
    NARGS_OPTIONAL,
    NO_AGENTS_MD_HELP,
    PARENT_HELP,
    PATH_HELP_SKILLS,
    PATH_HELP_WORKFLOW,
    PROG,
    PULL_HELP,
    PUSH_HELP,
    REMOVE_DEP_HELP,
    SETUP_HELP,
    SETUP_PATH_HELP,
    SKILLS_HELP,
    SKILLS_OPT_HELP,
    STATUS_HELP,
    STORE_TRUE,
    SYNC_HELP,
    SYNC_TASKS_HELP,
    TASK_ADD_HELP,
    TASK_DELETE_HELP,
    TASK_EDIT_HELP,
    TASK_STATUS_HELP,
    TASKS_DIR_HELP,
    TASKS_LIST_ALL_HELP,
    TASKS_LIST_HELP,
    TASKS_RENDER_HELP,
    TASKS_REPO_HELP,
    TYPE_HELP,
    WORKFLOW_HELP,
    WORKFLOW_OPT_HELP,
)


def build_parser() -> argparse.ArgumentParser:
    """Return the full `laaw` parser (one subparser per command)."""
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
    p_add.add_argument(
        f"--{ARG_DESCRIPTION}",
        dest=ARG_DESCRIPTION,
        nargs="?",
        default=EMPTY,
        help=DESC_HELP,
    )
    p_add.add_argument(
        f"--{ARG_TYPE}", dest=ARG_TYPE, nargs="?", default="simple", help=TYPE_HELP
    )
    p_add.add_argument(
        f"--{ARG_DEPS}", dest=ARG_DEPS, nargs="?", default=EMPTY, help=DEPS_HELP
    )
    p_add.add_argument(
        f"--{ARG_PARENT}", dest=ARG_PARENT, nargs="?", default=None, help=PARENT_HELP
    )

    p_edit = task_sub.add_parser("edit", help=TASK_EDIT_HELP)
    p_edit.add_argument(ARG_ID, help=ID_HELP)
    p_edit.add_argument(
        f"--{ARG_NAME}", dest=ARG_NAME, nargs="?", default=None, help=NAME_HELP
    )
    p_edit.add_argument(
        f"--{ARG_DESCRIPTION}",
        dest=ARG_DESCRIPTION,
        nargs="?",
        default=None,
        help=DESC_HELP,
    )
    p_edit.add_argument(
        f"--{ARG_TYPE}", dest=ARG_TYPE, nargs="?", default=None, help=TYPE_HELP
    )
    p_edit.add_argument(
        f"--{ARG_ADD_DEP}", dest="add_dep", nargs="?", default=None, help=ADD_DEP_HELP
    )
    p_edit.add_argument(
        f"--{ARG_REMOVE_DEP}",
        dest="remove_dep",
        nargs="?",
        default=None,
        help=REMOVE_DEP_HELP,
    )

    p_delete = task_sub.add_parser("delete", help=TASK_DELETE_HELP)
    p_delete.add_argument(ARG_ID, help=ID_HELP)

    p_status = task_sub.add_parser(COMMAND_STATUS, help=TASK_STATUS_HELP)
    p_status.add_argument(ARG_ID, help=ID_HELP)
    p_status.add_argument(ARG_STATUS, help=STATUS_HELP)

    # tasks subcommand group
    p_tasks = sub.add_parser(COMMAND_TASKS, help="task table operations")
    tasks_sub = p_tasks.add_subparsers(dest="action", required=True)
    tasks_sub.add_parser("render", help=TASKS_RENDER_HELP)
    p_list = tasks_sub.add_parser("list", help=TASKS_LIST_HELP)
    p_list.add_argument("id", nargs=NARGS_OPTIONAL, default=None, help=ID_HELP)
    p_list.add_argument(
        f"--{ARG_ALL}",
        dest="all_tasks",
        action=STORE_TRUE,
        default=False,
        help=TASKS_LIST_ALL_HELP,
    )

    # doctor takes no arguments: it checks the whole ledger and reports.
    sub.add_parser(COMMAND_DOCTOR, help=DOCTOR_HELP)

    # sync tasks: push/pull against the central repo
    p_sync_tasks = sync_sub.add_parser(COMMAND_SYNC_TASKS, help=SYNC_TASKS_HELP)
    sync_tasks_sub = p_sync_tasks.add_subparsers(dest=ARG_SUBACTION, required=True)
    p_push = sync_tasks_sub.add_parser(COMMAND_PUSH, help=PUSH_HELP)
    p_push.add_argument(
        f"--{ARG_FORCE}",
        dest="force",
        action=STORE_TRUE,
        default=False,
        help=FORCE_HELP,
    )
    p_pull = sync_tasks_sub.add_parser(COMMAND_PULL, help=PULL_HELP)
    p_pull.add_argument(
        f"--{ARG_FORCE}",
        dest="force",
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
    p_setup.add_argument(
        f"--{ARG_WORKFLOW}",
        dest=ARG_WORKFLOW,
        nargs="?",
        default=None,
        help=WORKFLOW_OPT_HELP,
    )
    p_setup.add_argument(
        f"--{ARG_SKILLS}",
        dest=ARG_SKILLS,
        nargs="?",
        default=None,
        help=SKILLS_OPT_HELP,
    )
    # dests are underscore identifiers: the conversions read args.no_agents_md etc.
    p_setup.add_argument(
        f"--{ARG_NO_AGENTS_MD}",
        dest="no_agents_md",
        action=STORE_TRUE,
        default=False,
        help=NO_AGENTS_MD_HELP,
    )
    p_setup.add_argument(
        f"--{ARG_TASKS_REPO}",
        dest="tasks_repo",
        nargs="?",
        default=None,
        help=TASKS_REPO_HELP,
    )
    p_setup.add_argument(
        f"--{ARG_TASKS_DIR}",
        dest="tasks_dir",
        nargs="?",
        default=None,
        help=TASKS_DIR_HELP,
    )

    return parser
