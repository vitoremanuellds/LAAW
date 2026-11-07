"""Shared string constants for the LAAW CLI."""

from __future__ import annotations

# Workflow source files copied into the target's .laaw/workflow/.
WORKFLOW_FILES = ("workflow.md",)

# Index templates written when the skeleton folders are created.
TASKS_INDEX_TEMPLATE = """# Task table

| ID | Status | Name | Description | Type | Dependencies |
|---|---|---|---|---|---|
"""

CONTEXT_INDEX_TEMPLATE = """# Context index

| Name | Description | Status |
|---|---|---|
"""

# Per-user folders kept out of the target's repo by default.
GITIGNORE_ENTRIES = (".laaw/tasks/", ".laaw/workflow/")

# CLI program name, command names, and help texts.
PROG = "laaw"
COMMAND_SYNC = "sync"
COMMAND_WORKFLOW = "workflow"
COMMAND_SKILLS = "skills"
SYNC_HELP = "sync workflow files or skills"
WORKFLOW_DEST = ".laaw/workflow/"
WORKFLOW_HELP = f"copy the workflow files into {WORKFLOW_DEST} of a project"
SKILLS_HELP = "copy the skills into a path"

# Argument names, options, and defaults.
ARG_PATH = "path"
ARG_COMMAND = "command"
ARG_ACTION = "action"
NARGS_OPTIONAL = "?"
DEFAULT_CURRENT_DIR = "."
PATH_HELP_WORKFLOW = "path to the project to bootstrap (default: current directory)"
PATH_HELP_SKILLS = "path to copy the skills into (e.g. .agents/skills or ~/.agents/skills)"

# File and folder names used by the sync commands.
DOT_LAAW_DIR = ".laaw"
WORKFLOW_FOLDER = "workflow"
TASKS_FOLDER = "tasks"
CONTEXT_FOLDER = "context"
TASKS_INDEX_FILE = "_tasks.md"
CONTEXT_INDEX_FILE = "_index.md"
GITIGNORE_FILE = ".gitignore"

# Text formatting pieces.
NEWLINE = "\n"
EMPTY = ""
SPACE = " "
SLASH = "/"

# Message templates printed by the sync commands.
COPIED_MSG = "copied  {name} -> {dest}"
KEPT_MSG = "kept    {path}"
CREATED_MSG = "created {path}"
WORKFLOW_SYNCED_MSG = "workflow synced into {target}"
SKILLS_SYNCED_MSG = "{count} skill(s) synced into {dest}"
ERROR_PREFIX = "error: {message}"
NOT_A_DIRECTORY_MSG = "{target} is not a directory"
NOT_IN_CHECKOUT_MSG = "{src} not found in the LAAW checkout"
NO_SKILLS_MSG = "no skills found in {src}"
GITIGNORE_UPDATED_MSG = "updated {path} (+ {entries})"
