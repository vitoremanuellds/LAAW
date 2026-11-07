# laaw.py CLI

`laaw.py` is the single-file Python 3 CLI (stdlib only) that bootstraps LAAW into a project. `LAAW_ROOT` is the parent of the script, so it works from any checkout.

## Subcommands

### `laaw.py sync workflow [path]`

`path` defaults to the current directory. Copies the workflow files (currently just `workflow.md`) from the LAAW checkout into `<path>/.ai/workflow/`. Also:

- Creates the `.ai/tasks/` and `.ai/context/` skeleton, writing `_tasks.md` (empty task table template) and `_index.md` (empty context index template) only if they do not already exist (existing indexes are kept).
- Appends `.ai/tasks/` and `.ai/workflow/` to the target's `.gitignore` if missing.

### `laaw.py sync skills <path>`

Copies every skill folder from `skills/` into the given path (e.g. `<project>/.agents/skills` or `~/.agents/skills`) using `shutil.copytree` with `dirs_exist_ok=True`, so re-syncing is idempotent/overwriting.

## Notes

- The workflow files list is a module constant `WORKFLOW_FILES = ("workflow.md",)`; adding more files is a one-line change.
- The index templates are module constants (`TASKS_INDEX_TEMPLATE`, `CONTEXT_INDEX_TEMPLATE`) — the markdown table headers for `_tasks.md` and `_index.md`.
- Errors exit with `sys.exit(f"error: …")`.
