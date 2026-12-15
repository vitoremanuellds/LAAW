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
    """The top-level command chosen on the `laaw` parser (sync, setup)."""
    value: str = getattr(args, "command")
    return value


def action_of(args: argparse.Namespace) -> str:
    """The subcommand action within a command family (workflow, skills, tasks; push, pull)."""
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