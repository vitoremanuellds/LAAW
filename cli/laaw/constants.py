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

Each context file starts with a `## Resume` block (Covers / Entry points / State).
The `Description` column mirrors each file's Resume `Covers` line.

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
TASK_DELETE_HELP = "delete a cancelled or done task"
COMMAND_TASKS = "tasks"
TASKS_RENDER_HELP = "regenerate _tasks.md and _subtasks.md from the records folder"
TASKS_LIST_HELP = "print the task tree to stdout (live tasks only; narrowed to <id> and its subtree when given)"
TASKS_LIST_ALL_HELP = "include done and cancelled tasks"
ARG_ALL = "all"

# Doctor command: a read-only ledger integrity check.
COMMAND_DOCTOR = "doctor"
DOCTOR_HELP = "check the ledger for integrity problems (read-only; never repairs)"
DOCTOR_CLEAN_MSG = "doctor: no findings"
DOCTOR_FOUND_MSG = "doctor: {count} finding(s)"
DOCTOR_FINDING_MSG = "  - {finding}"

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
CREATED_TASK_MSG = "created {record}"
UPDATED_TASK_MSG = "updated {id}"
DELETED_TASK_MSG = "deleted {record}"
RENDERED_MSG = "rendered {path}"

# Ledger error messages and file names.
NOT_FOUND_MSG = "task not found: {task_id}"
PARENT_NOT_SUPERTASK_MSG = "parent is not a supertask: {parent}"
PARENT_NOT_PLANNED_MSG = "parent must be planned before adding subtasks: {parent}"
CANNOT_DEMOTE_MSG = "cannot demote to simple: has {count} subtask(s)"
DEP_NOT_PRESENT_MSG = "dependency not present: {dep}"
NOT_DELETABLE_MSG = "task is not deletable: {task_id} (status={status})"
STILL_DEPENDENT_MSG = "still depended on by: {ids}"
SUPERTASK_HAS_SUBTASKS_MSG = "supertask has subtask records:\n       {ids}\n       (delete them first)"

# Ledger folder/file names.
RECORDS_FOLDER = "records"
FOLDER_SEP = "__"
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
TABLE_ROW = "| {id} | {status} | {name} | {description} | {type} | {deps} |"

# Ledger table header (shared by _tasks.md and _subtasks.md).
TABLE_HEADER = (
    "| ID | Status | Name | Description | Type | Dependencies |\n"
    "|---|---|---|---|---|---|\n"
)
NOTES_TEMPLATE = "# Notes\n"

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
PLANNING_STATUS = "planning"
IN_PROGRESS_STATUS = "in-progress"
PROPAGATING_STATUS = "propagating-context"
STATUSES = (DEFAULT_STATUS, PLANNING_STATUS, IN_PROGRESS_STATUS, PROPAGATING_STATUS, DONE_STATUS, CANCELLED_STATUS)
# The two terminal statuses: live work is everything else. `tasks list` shows the
# live ones by default and widens to the full set with --all.
FINISHED_STATUSES = (DONE_STATUS, CANCELLED_STATUS)

# Allowed status transitions: a status may only move along these edges.
# `done` and `cancelled` are terminal; `not-planned` is initial-only — minted by
# `task add`, never a target of a status change.
ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    DEFAULT_STATUS: (PLANNING_STATUS, CANCELLED_STATUS),
    PLANNING_STATUS: (IN_PROGRESS_STATUS, CANCELLED_STATUS),
    IN_PROGRESS_STATUS: (PLANNING_STATUS, PROPAGATING_STATUS, CANCELLED_STATUS),
    PROPAGATING_STATUS: (PLANNING_STATUS, IN_PROGRESS_STATUS, DONE_STATUS, CANCELLED_STATUS),
    DONE_STATUS: (),
    CANCELLED_STATUS: (),
}

STATUS_SET_MSG = "status of {id} -> {status}"
INVALID_STATUS_MSG = "invalid status: {status} (expected one of: {statuses})"
INVALID_TRANSITION_MSG = "invalid transition: {source} \u2192 {target}"
UNKNOWN_STATUS_MSG = "record has an unknown status: {task_id} (status={status})"
DEPS_NOT_DONE_MSG = "dependencies not done: {ids}"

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

# setup command.
COMMAND_SETUP = "setup"
SETUP_HELP = "bootstrap a project: workflow, skills, AGENTS.md, config pointer, central repo"
SETUP_PATH_HELP = "path to the project to set up (default: current directory)"
ARG_WORKFLOW = "workflow"
WORKFLOW_OPT_HELP = "workflow destination (default: .laaw/workflow/)"
ARG_SKILLS = "skills"
SKILLS_OPT_HELP = "skills destination (default: .agents/skills)"
ARG_NO_AGENTS_MD = "no-agents-md"
NO_AGENTS_MD_HELP = "skip the AGENTS.md marker section"
ARG_TASKS_REPO = "tasks-repo"
TASKS_REPO_HELP = "central repo path (created if missing)"
ARG_TASKS_DIR = "tasks-dir"
TASKS_DIR_HELP = "project folder in the central repo (skips project selection)"
DEFAULT_SKILLS_DEST = ".agents/skills"

# AGENTS.md marker section.
AGENTS_MD_FILE = "AGENTS.md"
AGENTS_MD_BEGIN = "<!-- laaw:begin -->"
AGENTS_MD_END = "<!-- laaw:end -->"
AGENTS_MD_CONTENT = """## Workflow

This project uses LAAW. Before doing any task work, read
`.laaw/workflow/workflow.md` and follow it. For planning, implementation, and
context propagation, use the `plan-task`, `implement-task`, and
`propagate-context` skills.

## Tool Usage Transparency

Before executing a tool call, briefly explain:

- **Reason:** Why the tool is necessary.
- **Action:** What the tool will do.
- **Expected outcome:** What information or result you expect, if predictable.

After executing a tool call, briefly explain:

- **Result:** What the tool returned and what it means.
- **Evaluation:** Whether the result matched expectations.
- **Issues:** Any errors, unexpected behavior, or limitations.

### Guidelines

- Keep explanations concise and factual. Prefer 1\u20133 sentences.
- Do not narrate obvious or trivial operations.
- For multiple related tool calls, a single explanation may cover the entire batch.
- Do not invent expected outcomes when they are uncertain.
- If a tool fails or returns unexpected results, explain the issue before deciding how to proceed.
- Use tool results to determine the next action rather than blindly following the original plan.
- Avoid repeating information already communicated.

### Bash command readability

- One command per line, so each step is legible in an approval prompt.
- Chain with the operator at the END of the line, next command on the following line. No backslash needed.
- Never start a line with `&&`, `||`, or `|` — that is a syntax error, not just bad style.
- Use `\\` only to split one command's own arguments across lines.
- Never pack unrelated commands onto one line with `;`.

Good:

```
laaw task status 26-12-10-1905 planning &&
laaw doctor
```

Not — one unreadable line, and not with the operator leading:

```
laaw task status 26-12-10-1905 planning && laaw doctor

laaw task status 26-12-10-1905 planning
&& laaw doctor
```
"""
AGENTS_MD_SECTION = f"{AGENTS_MD_BEGIN}{NEWLINE}{AGENTS_MD_CONTENT}{NEWLINE}{AGENTS_MD_END}{NEWLINE}"
AGENTS_MD_CREATED_MSG = "created {path} with the LAAW section"
AGENTS_MD_UPDATED_MSG = "updated LAAW section in {path}"
AGENTS_MD_APPENDED_MSG = "appended LAAW section to {path}"
AGENTS_MD_SKIPPED_MSG = "AGENTS.md skipped (not requested)"

# setup central prompts and messages.
CENTRAL_PATH_PROMPT = "central repo path (empty to skip): "
PROJECTS_HEADER = "existing projects in {central}:"
PROJECT_SELECT_PROMPT = "pick a number, or 0 for a new project: "
NEW_PROJECT_PROMPT = "new project name (default {default}): "
SELECTED_PROJECT_MSG = "selected project: {project}"
NEW_PROJECT_MSG = "new project: {project}"
CENTRAL_SKIPPED_MSG = "central setup skipped (no config pointer written)"
PROJECT_CREATED_MSG = "central project created: {path}"
POINTER_WRITTEN_MSG = "config pointer written: {path}"
SETUP_COMMIT_MSG = "setup: create {project}"
COMMIT_MADE_MSG = "committed central repo: {path}"
COMMIT_SKIPPED_MSG = "staging clean: commit skipped"
NO_GIT_COMMIT_MSG = "not a git repo: no commit ({path})"

CENTRAL_TASKS_MISSING_MSG = "central tasks directory not found: {path}"
LOCAL_TASKS_MISSING_MSG = "no local tasks directory: {path}"
PULL_REFUSED_MSG = "local tasks directory is not empty: {path} - use --force to replace it"
PUSHED_MSG = "pushed {project} -> {central}"
PULLED_MSG = "pulled {central} -> {project}"
GIT_COMMIT_MSG = "sync: {project} task ledger"
STATUS_HELP = f"one of: {COMMA_SPACE.join(STATUSES)}"
