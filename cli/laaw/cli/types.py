"""Typed argument dataclasses for the LAAW CLI.

Each argparse subcommand converts its namespace into a frozen dataclass via
`from_namespace`; handlers receive these dataclasses and never touch the
raw namespace.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path


def _string(args: argparse.Namespace, name: str) -> str:
    """Read a required string attribute from a parsed namespace."""
    value: str = getattr(args, name)
    return value


def _optional_string(args: argparse.Namespace, name: str) -> str | None:
    """Read an optional string attribute (None when unset) from a parsed namespace."""
    value: str | None = getattr(args, name)
    return value


def _flag(args: argparse.Namespace, name: str) -> bool:
    """Read a boolean flag attribute from a parsed namespace, coerced with bool()."""
    return bool(getattr(args, name))


def _expanded_path(args: argparse.Namespace, name: str) -> Path:
    """Read a path attribute, expanding `~` and resolving against the cwd."""
    value: str = getattr(args, name)
    return Path(value).expanduser().resolve()


def command_of(args: argparse.Namespace) -> str:
    """The top-level command chosen on the `laaw` parser (sync, task, tasks, doctor, setup)."""
    value: str = getattr(args, "command")
    return value


def action_of(args: argparse.Namespace) -> str:
    """The subcommand action within a command family (add, edit, render, …)."""
    value: str = getattr(args, "action")
    return value


@dataclass(frozen=True)
class SyncWorkflowArgs:
    """`laaw sync workflow [path]`."""

    path: Path

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> SyncWorkflowArgs:
        return SyncWorkflowArgs(path=_expanded_path(args, "path"))


@dataclass(frozen=True)
class SyncSkillsArgs:
    """`laaw sync skills <path>`."""

    path: Path

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> SyncSkillsArgs:
        return SyncSkillsArgs(path=_expanded_path(args, "path"))


@dataclass(frozen=True)
class SyncTasksArgs:
    """`laaw sync tasks push|pull [--force]`."""

    subaction: str
    force: bool = False

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> SyncTasksArgs:
        return SyncTasksArgs(subaction=_string(args, "subaction"), force=_flag(args, "force"))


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
        raw_deps = _string(args, "deps") or ""
        deps = tuple(d.strip() for d in raw_deps.split(",") if d.strip())
        return TaskAddArgs(
            name=_string(args, "name"),
            description=_string(args, "description"),
            task_type=_string(args, "type"),
            deps=deps,
            parent=_optional_string(args, "parent"),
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
            task_id=_string(args, "id"),
            name=_optional_string(args, "name"),
            description=_optional_string(args, "description"),
            task_type=_optional_string(args, "type"),
            add_dep=_optional_string(args, "add_dep"),
            remove_dep=_optional_string(args, "remove_dep"),
        )


@dataclass(frozen=True)
class TaskDeleteArgs:
    """`laaw task delete <id>`."""

    task_id: str

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TaskDeleteArgs:
        return TaskDeleteArgs(task_id=_string(args, "id"))


@dataclass(frozen=True)
class TaskStatusArgs:
    """`laaw task status <id> <status>`."""

    task_id: str
    status: str

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TaskStatusArgs:
        return TaskStatusArgs(task_id=_string(args, "id"), status=_string(args, "status"))


@dataclass(frozen=True)
class TasksListArgs:
    """`laaw tasks list [id] [--all]`."""

    task_id: str | None
    all_tasks: bool = False

    @staticmethod
    def from_namespace(args: argparse.Namespace) -> TasksListArgs:
        return TasksListArgs(
            task_id=_optional_string(args, "id"),
            all_tasks=_flag(args, "all_tasks"),
        )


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
            path=_expanded_path(args, "path"),
            workflow=_optional_string(args, "workflow"),
            skills=_optional_string(args, "skills"),
            no_agents_md=_flag(args, "no_agents_md"),
            tasks_repo=_optional_string(args, "tasks_repo"),
            tasks_dir=_optional_string(args, "tasks_dir"),
        )
