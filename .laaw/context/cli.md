# CLI (`cli/laaw/`)

## Resume
- Covers: the `cli/laaw/` CLI — command surface, modules (record-model ledger), and the central-repo sync protocol.
- Entry points: `bin/laaw` / `bin/laaw.ps1` (or `PYTHONPATH=cli python3 -m laaw`), `cli/laaw/cli.py` (`Cli` dispatch).
- State: record model — ledger is nested `meta/` folders of `<id>.json`; register writes a record only, plan creates the working folder; CLI prints the affected row on add/status/edit.

Python 3 package, standard library only, one public class per file; tests in `cli/tests/` (`unittest`). Entry points: `bin/laaw` (Linux) and `bin/laaw.ps1` (Windows), which set `PYTHONPATH` to the `cli/` directory and run `python -m laaw`; the manual equivalent from the checkout is `PYTHONPATH=cli python3 -m laaw`.

## Command surface (`cli.py` — `Cli`)

argparse dispatch; errors are `sys.exit("error: …")`.

| Command | Behavior |
|---|---|
| `sync workflow [path]` | copy the workflow files into `<path>/.laaw/workflow/`; create the `.laaw/tasks/` + `.laaw/context/` skeleton (with `_tasks.md` / `_index.md` templates when missing); add the gitignore entries |
| `sync skills <path>` | copy all skill folders into `<path>` (idempotent overwrite) |
| `sync tasks push` | push the local `.laaw/tasks/` to the central repo (`laaw sync tasks pull [--force]` pulls) |
| `task add <name> [--description] [--type] [--deps] [--parent]` | register a task: assign a `LLLL-NNNNN` creation-timestamp ID (4 letters = days since epoch in base26 A–Z, 5 digits = seconds of day), write only the `<id>.json` record (no working folder); re-render tables + print the new task's row; `--parent` nests in the parent's `meta/` (parent must be planned) |
| `task edit <id> [--name] [--description] [--type] [--add-dep] [--remove-dep]` | modify a task's record; rename re-slugs the working folder if one exists (the ID is immutable); demoting type is refused while subtasks exist; unknown dependency IDs are rejected; re-render + print the updated row |
| `task delete <id>` | cancelled tasks only; refused while a live dependent (not `done` / `cancelled`) exists; removes the record, working folder (if present), and nested `meta/` records |
| `task status <id> <status>` | set one of the six workflow statuses in the record, re-render tables, print the updated row, then auto-push when `.laaw/config.json` exists (else a skip note) |
| `tasks render` | regenerate `_tasks.md` and every `_subtasks.md` from `meta/` records (`**/meta/*.json`) |
| `setup [project] [--workflow <path>] [--skills <path>] [--no-agents-md] [--tasks-repo <path>] [--tasks-dir <name>]` | bootstrap a project (pipeline below) |

## Modules

- **`ledger.py` — `Ledger(tasks_dir)`**: `scan()` (walks `**/meta/*.json`), `get(id)`, `create(name, description, type, deps, parent)` (record only, no working folder), `plan(task_id)` (creates the working folder + `notes.md` + `_subtasks.md` if supertask; idempotency guard), `is_planned(task_id)` (inferred from working-folder existence), `update(id, …)`, `set_status(id, status)`, `row_for(id)` (single-row table string), `delete(id)`, `render()` (builds tables from scanned records). Helpers: `make_id(existing)` — `LLLL-NNNNN` creation timestamp (base26 A–Z days since epoch + zero-padded seconds of day), advances the seconds value by 1 on collision (wrapping past 86399 into the next day); `slugify(name)`. `TaskMeta` dataclass: `id, status, name, description, type, dependencies, parent, folder` (`folder` is the resolved record path, never serialized). Records live in nested `meta/` folders: top-level in `.laaw/tasks/meta/<id>.json`, subtasks in `<parent_folder>/meta/<id>.json`.
- **`config.py` — `Config(base)`**: reads the `.laaw/config.json` pointer (`{"central_repo": <path>, "project": <folder>}`); raises `ConfigError` on missing / malformed / incomplete, with a message pointing at `laaw setup`.
- **`sync/tasks.py` — `TasksSync(central_repo, project, base)`**: `push()` — replace `<central>/<project>/tasks/` with a copy of the local tasks tree, then commit if the central repo is a git repo and staging is dirty. `pull(force)` — refuse a non-empty local tasks folder without `--force`; with `force`, rmtree + copy.
- **`paths.py` — `Paths`**: resolves the LAAW checkout root and the source locations (`workflow/`, `skills/`).
- **`constants.py`**: all string literals — the `meta/` folder name (`META_FOLDER = "meta"`), template / gitignore content, status list, help strings (record-model wording: `TASKS_RENDER_HELP` = "regenerate _tasks.md and _subtasks.md from meta/ records", `CREATED_TASK_MSG` = "created {record}", `DELETED_TASK_MSG` = "deleted {record}"), `PARENT_NOT_PLANNED_MSG`, the AGENTS.md marker section, the `setup` prompts. `CONTEXT_INDEX_TEMPLATE` seeds a missing `_index.md` (never regenerates an existing one) and carries a note that context files start with a `## Resume` block and the index `Description` column mirrors each file's Resume `Covers` line.
- **`setup/`** — `WorkflowSync` (workflow files + skeleton + gitignore; `sync(target, dest=None)` — `dest` overrides the copy target for `--workflow`), `SkillsSync`, `AgentsMdSection.apply()` (marker section: replace between markers if present, append if the file has no markers, create the file if absent), `ConfigWriter` (write the pointer, `list_projects`, `create_project`, `commit_if_repo`), `Setup` (orchestrates `setup`: workflow → skills → AGENTS.md (skipped by `--no-agents-md`) → central-repo link → pointer write).
- **`__main__.py`**: the `python -m laaw` entry point.

## Central-repo sync protocol

- The pointer is the only link: `<project>/.laaw/config.json`, gitignored, written by `laaw setup`.
- Central layout: `<central>/<project>/tasks/` — a copy of the local `.laaw/tasks/` tree.
- `task status` auto-pushes when the pointer exists; `sync tasks push | pull [--force]` are the explicit syncs.
- Git policy: the CLI never runs `git init`, never adds remotes, never `git push`. The commit on `push` happens only when the central repo is already a git repository and staging is dirty.

## Conventions

- Errors: `sys.exit("error: …")` (a `_fail` static helper in `Ledger` / `TasksSync`).
- The pointer keys are `central_repo` (path) and `project` (folder name); a project with several pointer entries is ambiguous and must be re-setup.
- The six statuses (`constants.STATUSES`) are the workflow's status vocabulary.
