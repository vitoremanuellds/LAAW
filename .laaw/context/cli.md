# CLI (`cli/laaw/`)

## Resume
- Covers: the `cli/laaw/` CLI — command surface, modules, and the central-repo sync protocol.
- Entry points: `bin/laaw` / `bin/laaw.ps1` (or `PYTHONPATH=cli python3 -m laaw`), `cli/laaw/cli.py` (`Cli` dispatch).
- State: stable — stdlib-only; `CONTEXT_INDEX_TEMPLATE` now carries the Resume/index-mirror note for new projects.

Python 3 package, standard library only, one public class per file; tests in `cli/tests/` (`unittest`). Entry points: `bin/laaw` (Linux) and `bin/laaw.ps1` (Windows), which set `PYTHONPATH` to the `cli/` directory and run `python -m laaw`; the manual equivalent from the checkout is `PYTHONPATH=cli python3 -m laaw`.

## Command surface (`cli.py` — `Cli`)

argparse dispatch; errors are `sys.exit("error: …")`.

| Command | Behavior |
|---|---|
| `sync workflow [path]` | copy the workflow files into `<path>/.laaw/workflow/`; create the `.laaw/tasks/` + `.laaw/context/` skeleton (with `_tasks.md` / `_index.md` templates when missing); add the gitignore entries |
| `sync skills <path>` | copy all skill folders into `<path>` (idempotent overwrite) |
| `sync tasks push` | push the local `.laaw/tasks/` to the central repo (`laaw sync tasks pull [--force]` pulls) |
| `task add <name> [--description] [--type] [--deps] [--parent]` | register a task: assign a base36 epoch-ms ID, create `{id}_{slug}/` with `meta.json` (status `not-planned`) + `notes.md` (+ `_subtasks.md` for a supertask); `--parent` nests under a supertask |
| `task edit <id> [--name] [--description] [--type] [--add-dep] [--remove-dep]` | modify a task; rename re-slugs the folder (the ID is immutable); demoting type is refused while subtasks exist; unknown dependency IDs are rejected |
| `task delete <id>` | cancelled tasks only; refused while a live dependent (not `done` / `cancelled`) exists; deletes the folder tree |
| `task status <id> <status>` | set one of the six workflow statuses, regenerate the tables, then auto-push when `.laaw/config.json` exists (else a skip note) |
| `tasks render` | regenerate `_tasks.md` and every `_subtasks.md` from `meta.json` |
| `setup [project] [--workflow <path>] [--skills <path>] [--no-agents-md] [--tasks-repo <path>] [--tasks-dir <name>]` | bootstrap a project (pipeline below) |

## Modules

- **`ledger.py` — `Ledger(tasks_dir)`**: `scan()`, `get(id)`, `create(name, description, type, deps, parent)`, `update(id, …)`, `set_status(id, status)`, `delete(id)`, `render()`. Helpers: `make_id(existing)` — base36 epoch-ms, 8 chars, advances 1 ms on collision; `slugify(name)`. `TaskMeta` dataclass: `id, status, name, description, type, dependencies, folder` (`folder` is resolved, never serialized).
- **`config.py` — `Config(base)`**: reads the `.laaw/config.json` pointer (`{"central_repo": <path>, "project": <folder>}`); raises `ConfigError` on missing / malformed / incomplete, with a message pointing at `laaw setup`.
- **`sync/tasks.py` — `TasksSync(central_repo, project, base)`**: `push()` — replace `<central>/<project>/tasks/` with a copy of the local tasks tree, then commit if the central repo is a git repo and staging is dirty. `pull(force)` — refuse a non-empty local tasks folder without `--force`; with `force`, rmtree + copy.
- **`paths.py` — `Paths`**: resolves the LAAW checkout root and the source locations (`workflow/`, `skills/`).
- **`constants.py`**: all string literals — the `meta.json` / template / gitignore content, status list, help strings, the AGENTS.md marker section, the `setup` prompts. `CONTEXT_INDEX_TEMPLATE` seeds a missing `_index.md` (never regenerates an existing one) and carries a note that context files start with a `## Resume` block and the index `Description` column mirrors each file's Resume `Covers` line.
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
