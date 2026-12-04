"""Setup operations: project bootstrap orchestration."""

from .agents_md import apply_agents_md_section
from .config_writer import (
    commit_if_repo,
    create_project,
    list_projects,
    write_config_pointer,
)
from .setup import run_setup

__all__ = [
    "apply_agents_md_section",
    "commit_if_repo",
    "create_project",
    "list_projects",
    "run_setup",
    "write_config_pointer",
]
