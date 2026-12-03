# CLI (`cli/laaw/`)

## Resume
- Covers: the `cli/laaw/` CLI — command surface, modules (batched ledger, sync, setup), and the central-repo sync protocol.
- Entry points: `bin/laaw` / `bin/laaw.ps1` (or `PYTHONPATH=cli python3 -m laaw`), `cli/laaw/cli.py` (`Cli` dispatch).
- State: batched I/O — all `.laaw/` writes buffer on a shared `TaskStore`, flushed once at end of command; failed/cancelled commands leave disk untouched.

Python 3 package, standard library only, one public class per file; tests in `cli/tests/` (`unittest`). Entry points: `bin/laaw` (Linux) and `bin/laaw.ps1` (Windows), which set `PYTHONPATH` to the `cli/` directory and run `python -m laaw`; the manual equivalent from the checkout is `PYTHONPATH=cli python3 -m laaw`.

## Command surface (`cli.py` — `Cli`)

argparse dispatch; errors are `sys.exit("error: …")`. All task/setup/sync commands construct a shared `TaskStore`, run their body, then flush on success.

| Command | Behavior |
|---|---|
| `sync workflow [path]` | copy the workflow files into `<path>/.laaw/workflow/`; create the `.laaw/tasks/` + `.laaw/context/` skeleton (with `_tasks.md` / `_index.md` templates when missing); add the gitignore entries — all buffered on the store, flushed at end |
| `sync skills <path>` | copy all skill folders into `<path>` (idempotent overwrite; no store routing — destination not under `.laaw/`) |
| `sync tasks push` | flush the store (writes any pending state), then push the local `.laaw/tasks/` to the central repo (`laaw sync tasks pull [--force]` pulls and rebuilds the store after replacing the local tree) |
| `task add <name> [--description] [--type] [--deps] [--parent]` | register a task: assign a `LLLL-NNNNN` creation-timestamp ID (4 letters = days since epoch in base26 A–Z, 5 digits = seconds of day), write only the `<id>.json` record (no working folder); re-render tables + print the new task's row; `--parent` nests in the parent's `meta/` (parent must be planned) |
| `task edit <id> [--name] [--description] [--type] [--add-dep] [--remove-dep]` | modify a task's record; rename re-slugs the working folder if one exists (the ID is immutable); demoting type is refused while subtasks exist; unknown dependency IDs are rejected; re-render + print the updated row |
| `task delete <id>` | cancelled tasks only; refused while a live dependent (not `done` / `cancelled`) exists; removes the record, working folder (if present), and nested `meta/` records |
| `task status <id> <status>` | set one of the six workflow statuses in the record, re-render tables, print the updated row, flush, then auto-push when `.laaw/config.json` exists (else a skip note) |
| `tasks render` | regenerate `_tasks.md` and every `_subtasks.md` from `meta/` records (`**/meta/*.json`) |
| `setup [project] [--workflow <path>] [--skills <path>] [--no-agents-md] [--tasks-repo <path>] [--tasks-dir <name>]` | bootstrap a project — skeleton + config pointer written at flush time; cancel at any prompt ⇒ nothing written |

## Modules

- **`ledger/`** — `records.py` (`TaskMeta`, `make_id`, `slugify`), `tables.py` (`row_for` / `table` builders), `storage.py` (`TaskStore`: in-memory load, buffered ops — `write_meta`, `create_folder`, `move_folder`, `delete_folder`, `write_file`, `delete_file`; `flush()` applies in order: folders → records → files; `get(id)` reads memory), `ledger.py` (in-memory `Ledger` facade over `TaskStore`; accepts a `TaskStore` or tasks-dir `Path`; public API: `create`, `update`, `delete`, `set_status`, `plan`, `is_planned`, `row_for`, `render`). Package re-exports all.
- **`config.py` — `Config(base)`**: reads the `.laaw/config.json` pointer (`{"central_repo": <path>, "project": <folder>}`); raises `ConfigError` on missing / malformed / incomplete, with a message pointing at `laaw setup`.
- **`sync/`** — `tasks.py` (`TasksSync(central_repo, project, base, store=None)`: push flushes before copy + commits if git; pull replaces local tree + rebuilds store), `workflow.py` (`WorkflowSync.sync(target, dest=None, store=None)`: workflow files + skeleton + gitignore; optional store buffers writes), `skills.py` (`SkillsSync`: copies skill folders; no store routing). Package exports all three.
- **`setup/`** — `setup.py` (`Setup.run(…, store=None)`: workflow → skills → AGENTS.md (skipped by `--no-agents-md`) → central link → pointer write; optional store buffers config-pointer write), `agents_md.py` (`AgentsMdSection.apply()`), `config_writer.py` (`ConfigWriter`: pointer, `list_projects`, `create_project`, `commit_if_repo`). Package exports all three.
- **`paths.py` — `Paths`**: resolves the LAAW checkout root and the source locations (`workflow/`, `skills/`).
- **`constants.py`**: all string literals — the `meta/` folder name (`META_FOLDER = "meta"`), template / gitignore content, status list, help strings, `PARENT_NOT_PLANNED_MSG`, the AGENTS.md marker section, the `setup` prompts. `CONTEXT_INDEX_TEMPLATE` seeds a missing `_index.md` (never regenerates an existing one) and carries a note that context files start with a `## Resume` block and the index `Description` column mirrors each file's Resume `Covers` line.
- **`__main__.py`**: the `python -m laaw` entry point.

## Batching

All `.laaw/` writes (records, tables, working folders, skeleton, gitignore, config pointer) buffer on a shared `TaskStore` and flush once at end of command. A failed or cancelled command (`sys.exit`) leaves the tasks tree untouched — nothing is written. `sync skills` is the only command that bypasses the store (its destination is not under `.laaw/`).

## Central-repo sync protocol

- The pointer is the only link: `<project>/.laaw/config.json`, gitignored, written by `laaw setup`.
- Central layout: `<central>/<project>/tasks/` — a copy of the local `.laaw/tasks/` tree.
- `task status` auto-pushes (after the end-of-command flush) when the pointer exists; `sync tasks push | pull [--force]` are the explicit syncs. Push flushes before copying; pull rebuilds the store after replacing the local tree.
- Git policy: the CLI never runs `git init`, never adds remotes, never `git push`. The commit on `push` happens only when the central repo is already a git repository and staging is dirty.

## Conventions

- Errors: `sys.exit("error: …")` (a `_fail` static helper in `Ledger` / `TasksSync`).
- The pointer keys are `central_repo` (path) and `project` (folder name); a project with several pointer entries is ambiguous and must be re-setup.
- The six statuses (`constants.STATUSES`) are the workflow's status vocabulary.
- Store is always optional (`store: TaskStore | None = None`) in sync/setup modules; the CLI always passes one for task/setup/sync commands. `TYPE_CHECKING` guard used for `TaskStore` imports in `sync/` to avoid circular imports.
- Tests that assert disk state must call `store.flush()` first (or seed via a flushed ledger); CLI-level tests need no changes because the CLI always flushes on success.
