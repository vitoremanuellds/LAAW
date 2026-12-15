"""Argument parser construction for the LAAW CLI."""

from __future__ import annotations

import argparse

from ..constants import (
    ARG_ACTION,
    ARG_COMMAND,
    ARG_FORCE,
    ARG_NO_AGENTS_MD,
    ARG_PATH,
    ARG_SKILLS,
    ARG_SUBACTION,
    ARG_TASKS_DIR,
    ARG_TASKS_REPO,
    ARG_WORKFLOW,
    COMMAND_PULL,
    COMMAND_PUSH,
    COMMAND_SETUP,
    COMMAND_SKILLS,
    COMMAND_SYNC,
    COMMAND_SYNC_TASKS,
    COMMAND_WORKFLOW,
    DEFAULT_CURRENT_DIR,
    FORCE_HELP,
    NARGS_OPTIONAL,
    NO_AGENTS_MD_HELP,
    PATH_HELP_SKILLS,
    PATH_HELP_WORKFLOW,
    PROG,
    PULL_HELP,
    PUSH_HELP,
    SETUP_HELP,
    SETUP_PATH_HELP,
    SKILLS_HELP,
    SKILLS_OPT_HELP,
    STORE_TRUE,
    SYNC_HELP,
    SYNC_TASKS_HELP,
    TASKS_DIR_HELP,
    TASKS_REPO_HELP,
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