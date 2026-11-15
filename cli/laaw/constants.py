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

# Task command names and help texts.
COMMAND_TASK = "task"
TASK_ADD_HELP = "create a new task"
TASK_EDIT_HELP = "edit an existing task"
TASK_DELETE_HELP = "delete a cancelled task"
COMMAND_TASKS = "tasks"
TASKS_RENDER_HELP = "regenerate _tasks.md and _subtasks.md from meta.json"

# Task argument names.
ARG_ID = "id"
ARG_NAME = "name"
ARG_DESCRIPTION = "description"
ARG_TYPE = "type"
ARG_DEPS = "deps"
ARG_PARENT = "parent"
ARG_ADD_DEP = "add-dep"
ARG_REMOVE_DEP = "remove-dep"

# Task help texts.
NAME_HELP = "task name (used for the folder slug)"
DESC_HELP = "task description"
TYPE_HELP = "task type: simple or supertask"
DEPS_HELP = "comma-separated dependency IDs"
PARENT_HELP = "parent task ID (makes this a subtask)"
ID_HELP = "task ID"
ADD_DEP_HELP = "dependency ID to add"
REMOVE_DEP_HELP = "dependency ID to remove"

# Task message templates.
CREATED_TASK_MSG = "created {folder}"
UPDATED_TASK_MSG = "updated {id}"
DELETED_TASK_MSG = "deleted {folder}"
RENDERED_MSG = "rendered {path}"

# Ledger error messages and file names.
NOT_FOUND_MSG = "task not found: {task_id}"
PARENT_NOT_SUPERTASK_MSG = "parent is not a supertask: {parent}"
CANNOT_DEMOTE_MSG = "cannot demote to simple: has {count} subtask(s)"
DEP_NOT_PRESENT_MSG = "dependency not present: {dep}"
NOT_CANCELLED_MSG = "task is not cancelled: {task_id} (status={status})"
STILL_DEPENDENT_MSG = "still depended on by: {ids}"

# Ledger file names.
META_FILE = "meta.json"
NOTES_FILE = "notes.md"
SUBTASKS_FILE = "_subtasks.md"

# Ledger defaults, type values, and status values.
DEFAULT_TYPE = "simple"
SUPERTASK_TYPE = "supertask"
DEFAULT_STATUS = "not-planned"
DONE_STATUS = "done"
CANCELLED_STATUS = "cancelled"

# Formatting pieces used by the ledger.
HYPHEN = "-"
COMMA_SPACE = ", "
TABLE_ROW = "| {id} | {status} | {name} | {description} | {type} | {deps} |\n"

# Ledger table header (shared by _tasks.md and _subtasks.md).
TABLE_HEADER = (
    "| ID | Status | Name | Description | Type | Dependencies |\n"
    "|---|---|---|---|---|---|\n"
)
NOTES_TEMPLATE = "# Notes\n"

# Base36 alphabet for ID generation.
BASE36_DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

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

# .laaw/config.json pointer (the only pointer to the central repo).
CONFIG_FILE = "config.json"
CONFIG_KEY_CENTRAL_REPO = "central_repo"
CONFIG_KEY_PROJECT = "project"

# Config error messages.
CONFIG_MISSING_MSG = "config file not found: {path} - run `laaw setup` to create it"
CONFIG_INVALID_JSON_MSG = "invalid JSON in config file: {path}"
CONFIG_MISSING_KEY_MSG = "config file missing key: {path} ({key})"
AUTO_PUSH_SKIPPED_MSG = "skipped sync push: {path} not found"

# Task status command and the six accepted workflow statuses.
COMMAND_STATUS = "status"
TASK_STATUS_HELP = "set a task's status"
ARG_STATUS = "status"
STATUSES = (DEFAULT_STATUS, "planning", "in-progress", "propagating-context", DONE_STATUS, CANCELLED_STATUS)
STATUS_SET_MSG = "status of {id} -> {status}"
INVALID_STATUS_MSG = "invalid status: {status} (expected one of: {statuses})"

# sync tasks: push/pull against the central repo.
COMMAND_SYNC_TASKS = "tasks"
SYNC_TASKS_HELP = "push/pull the task ledger to/from the central repo"
ARG_SUBACTION = "subaction"
STORE_TRUE = "store_true"
COMMAND_PUSH = "push"
COMMAND_PULL = "pull"
PUSH_HELP = "push the local tasks to the central repo"
PULL_HELP = "pull tasks from the central repo"
ARG_FORCE = "force"
FORCE_HELP = "replace a non-empty local tasks directory"

# sync tasks messages.
CENTRAL_MISSING_MSG = "central repo not found: {path} - create it with `laaw setup`"
CENTRAL_TASKS_MISSING_MSG = "central tasks directory not found: {path}"
LOCAL_TASKS_MISSING_MSG = "no local tasks directory: {path}"
PULL_REFUSED_MSG = "local tasks directory is not empty: {path} - use --force to replace it"
PUSHED_MSG = "pushed {project} -> {central}"
PULLED_MSG = "pulled {central} -> {project}"
GIT_COMMIT_MSG = "sync: {project} task ledger"
STATUS_HELP = f"one of: {COMMA_SPACE.join(STATUSES)}"
