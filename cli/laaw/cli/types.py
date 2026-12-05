"""Typed argument dataclasses for the LAAW CLI.

Each argparse subcommand converts its namespace into a frozen dataclass via
`from_namespace`; handlers receive these dataclasses and never touch the
raw namespace.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SyncWorkflowArgs:
    """`laaw sync workflow [path]`."""

    path: Path

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> SyncWorkflowArgs:
        return SyncWorkflowArgs(path=Path(args.path).expanduser().resolve())


@dataclass(frozen=True)
class SyncSkillsArgs:
    """`laaw sync skills <path>`."""

    path: Path

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> SyncSkillsArgs:
        return SyncSkillsArgs(path=Path(args.path).expanduser().resolve())


@dataclass(frozen=True)
class SyncTasksArgs:
    """`laaw sync tasks push|pull [--force]`."""

    subaction: str
    force: bool = False

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> SyncTasksArgs:
        return SyncTasksArgs(subaction=args.subaction, force=bool(getattr(args, "force", False)))


@dataclass(frozen=True)
class TaskAddArgs:
    """`laaw task add <name> [options]`."""

    name: str
    description: str
    task_type: str
    deps: tuple[str, ...]
    parent: str | None

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TaskAddArgs:
        raw_deps = args.deps or ""
        deps = tuple(d.strip() for d in raw_deps.split(",") if d.strip())
        return TaskAddArgs(
            name=args.name,
            description=args.description,
            task_type=args.type,
            deps=deps,
            parent=args.parent,
        )


@dataclass(frozen=True)
class TaskEditArgs:
    """`laaw task edit <id> [options]`."""

    task_id: str
    name: str | None
    description: str | None
    task_type: str | None
    add_dep: str | None
    remove_dep: str | None

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TaskEditArgs:
        return TaskEditArgs(
            task_id=args.id,
            name=args.name,
            description=args.description,
            task_type=args.type,
            add_dep=args.add_dep,
            remove_dep=args.remove_dep,
        )


@dataclass(frozen=True)
class TaskDeleteArgs:
    """`laaw task delete <id>`."""

    task_id: str

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TaskDeleteArgs:
        return TaskDeleteArgs(task_id=args.id)


@dataclass(frozen=True)
class TaskStatusArgs:
    """`laaw task status <id> <status>`."""

    task_id: str
    status: str

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TaskStatusArgs:
        return TaskStatusArgs(task_id=args.id, status=args.status)


@dataclass(frozen=True)
class TasksListArgs:
    """`laaw tasks list [id]`."""

    task_id: str | None

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TasksListArgs:
        return TasksListArgs(task_id=args.id)


@dataclass(frozen=True)
class SetupArgs:
    """`laaw setup [path] [options]`."""

    path: Path
    workflow: str | None
    skills: str | None
    no_agents_md: bool
    tasks_repo: str | None
    tasks_dir: str | None

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> SetupArgs:
        return SetupArgs(
            path=Path(args.path).expanduser().resolve(),
            workflow=args.workflow,
            skills=args.skills,
            no_agents_md=bool(args.no_agents_md),
            tasks_repo=args.tasks_repo,
            tasks_dir=args.tasks_dir,
        )
