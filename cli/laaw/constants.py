"""Shared string constants for the LAAW CLI."""

from __future__ import annotations

# Workflow source files copied into the target's .laaw/workflow/.
WORKFLOW_FILES = ("workflow.md",)

# Index template written when the .context/ skeleton is created.
CONTEXT_INDEX_TEMPLATE = """# Context index

Each context file starts with a `## Resume` block (Covers / Entry points / State).
The `Description` column mirrors each file's Resume `Covers` line.

| Name | Description | Status |
|---|---|---|
"""

# The single folder kept out of the target's repo by default.
GITIGNORE_ENTRIES = (".laaw/",)

# CLI program name, command names, and help texts.
PROG = "laaw"
COMMAND_SYNC = "sync"
COMMAND_WORKFLOW = "workflow"
COMMAND_SKILLS = "skills"
SYNC_HELP = "sync workflow files, skills, or tasks"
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

# File and folder names used by the sync and setup commands.
DOT_LAAW_DIR = ".laaw"
WORKFLOW_FOLDER = "workflow"
TASKS_FOLDER = "tasks"
NOTES_FOLDER = "notes"
CONTEXT_DIR = ".context"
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

# .laaw/config.json pointer (the only pointer to the central repo).
CONFIG_FILE = "config.json"
CONFIG_KEY_CENTRAL_REPO = "central_repo"
CONFIG_KEY_PROJECT = "project"

# Config error messages.
CONFIG_MISSING_MSG = "config file not found: {path} - run `laaw setup` to create it"
CONFIG_INVALID_JSON_MSG = "invalid JSON in config file: {path}"
CONFIG_MISSING_KEY_MSG = "config file missing key: {path} ({key})"

# sync tasks: push/pull against the central repo.
COMMAND_SYNC_TASKS = "tasks"
SYNC_TASKS_HELP = "sync .laaw/tasks/ with the central repo"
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
`.laaw/workflow/workflow.md` and follow it. For planning and implementation,
use the `plan` and `implement` skills; for trivial changes, use `quick-fix`.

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
laaw sync workflow . &&
laaw sync skills .agents/skills
```

Not — one unreadable line, and not with the operator leading:

```
laaw sync workflow . && laaw sync skills .agents/skills

laaw sync workflow .
&& laaw sync skills .agents/skills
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
GIT_COMMIT_MSG = "sync: {project} tasks"