# CLI (`cli/laaw/`)

## Resume
- Covers: the `cli/laaw/` CLI — command surface, module layering (ledger, sync, setup), typed cli package, the read-only `doctor` integrity checks, and the central-repo sync protocol.
- Entry points: `bin/laaw` / `bin/laaw.ps1` (or `PYTHONPATH=cli python3 -m laaw`), `cli/laaw/cli/__init__.py` (`run` / `main`).
- State: current — only two classes (`TaskRecord`, `TaskStore`); batched I/O via typed buffered ops; the status ladder is enforced by the CLI, not just documented; ledger integrity is self-checkable with `laaw doctor`; `basedpyright cli` reports 0 errors and 0 warnings.

Python 3 package, standard library only; tests in `cli/tests/` (`unittest`). Entry points: `bin/laaw` (Linux) and `bin/laaw.ps1` (Windows), which set `PYTHONPATH` to the `cli/` directory and run `python -m laaw`; the manual equivalent from the checkout is `PYTHONPATH=cli python3 -m laaw`.

## Command surface (`cli/` package)

argparse dispatch; errors are `sys.exit("error: …")`. All task/setup/sync commands construct a shared `TaskStore`, run their body, then flush on success.

| Command | Behavior |
|---|---|
| `sync workflow [path]` | copy the workflow files into `<path>/.laaw/workflow/`; create the `.laaw/tasks/` + `.laaw/context/` skeleton (with `_tasks.md` / `_index.md` templates when missing); add the gitignore entries — all buffered on the store, flushed at end |
| `sync skills <path>` | copy all skill folders into `<path>` (idempotent overwrite; no store routing — destination not under `.laaw/`) |
| `sync tasks push` | flush the store, then push the local `.laaw/tasks/` to the central repo (`laaw sync tasks pull [--force]` pulls and rebuilds the store after replacing the local tree) |
| `task add <name> [--description] [--type] [--deps] [--parent]` | register a task: assign a `YY-MM-DD-HHMM` creation-timestamp ID (local time truncated to the minute; collisions advance one minute with carry), write only the `records/<id>.json` record (no working folder); re-render views + print the new task's entry; `--parent` requires the parent to be planned (parent is read from the record's `parent` field — no folder inference) |
| `task edit <id> [--name] [--description] [--type] [--add-dep] [--remove-dep]` | modify a record; rename re-slugs the working folder if one exists (the ID is immutable); demoting type is refused while subtasks exist; unknown dependency IDs are rejected; re-render + print the updated entry |
| `task delete <id>` | `cancelled` or `done` only — any other status → `error: task is not deletable: <id> (status=<status>)`; refused while a live dependent (not `done` / `cancelled`) exists, and while subtask records still exist (named in the error); removes the record and working folder (if present), then re-renders the views so the deleted row does not linger |
| `task status <id> <status>` | move the record along `constants.ALLOWED_TRANSITIONS`; any other edge → `error: invalid transition: <from> → <to>`, and a record holding a status outside the six → `error: record has an unknown status`. Entering `in-progress` also requires every dependency to be `done` → `error: dependencies not done: <ids>`; a dependency whose record is gone counts as not done. Refusals write nothing. Re-renders views, prints the entry, flushes, then auto-pushes when `.laaw/config.json` exists (else a skip note) |
| `tasks render` | regenerate `_tasks.md` and every planned supertask's `_subtasks.md` from `records/*.json` |
| `tasks list [id]` | read-only: print the nested task tree to stdout (no file writes, never renders views); `focus_id` narrows to that record + its subtree; unknown ID → `error: task not found: <id>` (exit 1); empty ledger → no output |
| `doctor` | read-only: take no arguments, run every ledger integrity check, print one line per finding under a `doctor: <n> finding(s)` header (`doctor: no findings` when clean), and exit 1 if there is any. Never writes, buffers, or flushes — a finding's cure is `tasks render` or a ledger edit |
| `setup [project] [--workflow <path>] [--skills <path>] [--no-agents-md] [--tasks-repo <path>] [--tasks-dir <name>]` | bootstrap a project — skeleton + config pointer written at flush time; cancel at any prompt ⇒ nothing written |

## Modules

- **`ledger/`** — four modules, package re-exports the public API (`__init__.py`):
  - `records.py` — `TaskRecord` dataclass, `make_id(existing=None, now=None)` (`now` injectable for deterministic tests), `slugify`, `record_from_dict(data: object) -> TaskRecord | None` (the typed record-JSON boundary: explicit per-field validation, invalid input → `None`).
  - `storage.py` — `TaskStore`: in-memory load (scans `<root>/records/*.json`), `record_path(task_id)` → `<root>/records/<id>.json`, working-folder names `{id}__{slug}`; buffers typed disk ops — frozen dataclasses `CreateFolder`, `MoveFolder`, `RemoveFolder`, `WriteRecord`, `WriteFile`, `DeleteFile` — only `flush()` touches disk, in explicit order: folders → records → files.
  - `operations.py` — business rules as plain `(store, …)` functions: `add_task`, `edit_task`, `delete_task`, `set_status`, `plan_task`, `is_planned`, `get`, `row_for`; validation rules (type change, circular dependency, delete/plan guards) live here, not in `TaskStore`. `set_status` is the only status writer and enforces the transition graph plus the dependency gate, so no path can move a status around them.
  - `render.py` — heading-per-task view builders: `task_entry(record, parent_folder=None, include_type=False)`, `task_list(records, …)`, `render_views(store)` (files), `task_tree(records, focus_id=None)` (stdout). Views: `## {id} · {name}` + bold-label field lines (`Status`, `Type` [_tasks.md only], `Dependencies`, `Description`, `Folder`); status/type/IDs/folder backticked; empty deps render as `none`; entries sorted by ID. Tree: descendants indented two spaces with `###` headings, no Description lines, Folder paths relative to `tasks/`, `Type` line only for supertasks.
- **`cli/`** — a package, not a module: `__init__.py` (`run(argv=None)`, `main()`), `parser.py` (`build_parser()`), `types.py` (frozen argument dataclasses + `from_namespace` conversions, typed accessors `_string` / `_optional_string` / `_flag` / `_expanded_path`, dispatch helpers `command_of` / `action_of` — all namespace attribute reads live here), and per-command handlers `task.py`, `tasks.py`, `sync.py`, `setup.py`, `doctor.py` (the last takes no arguments, so it has no args dataclass and calls `doctor.findings` directly). No classes, no business logic — parsing, typed conversion, and dispatch only.
- **`doctor.py`** — ledger integrity checks: `findings(store)` runs four pure checks and returns one-line strings naming the offending IDs. `check_record_identity` (each `records/*.json` parses, and its `id` equals its filename), `check_views` (recomputes what `task_list` would render for `_tasks.md` and for every planned supertask's `_subtasks.md`, skipping supertasks with no folder exactly as `render_views` does), `check_folders` (every record past `not-planned` has a `{id}__{slug}` folder matching `slugify(name)`; a drifted slug is found by ID prefix), `check_parents` (a `parent` is registered, of type supertask, and planned). Read-only by construction: no op is ever buffered, so repairs belong to another command.
- **`config.py`** — frozen dataclass `Config(path, central_repo, project)` + `load_config(base=Path())` (narrows via a private `_is_json_object` TypeIs helper); raises `ConfigError` on missing / malformed / incomplete, pointing at `laaw setup`.
- **`sync/`** — plain functions: `sync_workflow(checkout_root, target, dest=None, store=None)`, `sync_skills(skills_dir, dest)`, `push_tasks(central_repo, project, base, store=None)` / `pull_tasks(…, force=False)`, `auto_push(base)` (status-change auto-push; lives here, not in `cli/`, to avoid an import cycle).
- **`setup/`** — plain functions: `run_setup(checkout_root, target, …)`, `apply_agents_md_section(path)`, `write_config_pointer(base, …)`, `list_projects(central_repo)`, `create_project(base, project, …)`, `commit_if_repo`.
- **`paths.py`** — frozen dataclass `CheckoutRoot(repo_root)` with `workflow_dir` / `skills_dir` properties + `checkout_root()` factory.
- **`constants.py`** — all string literals: `RECORDS_FOLDER = "records"`, `FOLDER_SEP = "__"`, template / gitignore content, the status list and the `ALLOWED_TRANSITIONS` map (status → allowed targets), help strings, the AGENTS.md marker section, the `setup` prompts. `CONTEXT_INDEX_TEMPLATE` seeds a missing `_index.md` (never regenerates an existing one).
- **`__main__.py`**: the `python -m laaw` entry point.

## Batching

All `.laaw/` writes (records, views, working folders, skeleton, gitignore, config pointer) buffer on a shared `TaskStore` as typed ops and flush once at end of command. A failed or cancelled command (`sys.exit`) leaves the tasks tree untouched — nothing is written. Two commands never write at all: `tasks list` and `doctor` only read, and a `doctor` run leaves every path, size, and mtime under `.laaw/tasks/` identical. `sync skills` is the only command that bypasses the store entirely (its destination is not under `.laaw/`).

## Central-repo sync protocol

- The pointer is the only link: `<project>/.laaw/config.json`, gitignored, written by `laaw setup`.
- Central layout: `<central>/<project>/tasks/` — a copy of the local `.laaw/tasks/` tree.
- `task status` auto-pushes (after the end-of-command flush) when the pointer exists; `sync tasks push | pull [--force]` are the explicit syncs. Push flushes before copying; pull rebuilds the store after replacing the local tree.
- Git policy: the CLI never runs `git init`, never adds remotes, never `git push`. The commit on `push` happens only when the central repo is already a git repository and staging is dirty.

## Conventions

- Only two stateful classes: `TaskRecord` and `TaskStore` (plus data-only `Config` / `CheckoutRoot` / op dataclasses and the `ConfigError` exception). Everything else is a function module — no business logic on objects.
- CLI dispatch: `run()` parses → the command module converts the namespace via `<Args>.from_namespace(args)` → handlers receive only typed dataclasses; `getattr(Namespace, …)` never appears outside `cli/types.py`. Domain logic stays out of `cli/`: the checks are pure functions in `laaw/doctor.py`, the handler there only prints and sets the exit code.
- Parser dests are underscore identifiers: hyphenated flag-name constants must never be used as `dest` (commented in `parser.py`).
- `json.loads` output never flows untyped: record and config parsing extract every field explicitly through typed helpers; `cast()` and explicit `Any` stay banned; no calls in parameter defaults (`reportCallInDefaultInitializer`).
- Typing: `basedpyright cli` must report 0 errors and 0 warnings. `reportAny` is disabled in `pyrightconfig.json` (upstream limitation — basedpyright issues #1235/#1131; user decision): all other strict diagnostics stay on, and unfixable warnings are reported for the user's decision, never contorted around.
- Errors: `sys.exit("error: …")` via `_fail` in `operations.py`, annotated `NoReturn` so callers stay narrowed after a failure — a refused transition must never fall through to the write. The six statuses (`constants.STATUSES`) are the workflow's vocabulary; `constants.ALLOWED_TRANSITIONS` is the single definition of their edges.
- Store is always optional (`store: TaskStore | None = None`) in sync/setup modules; the CLI always passes one for task/setup/sync commands. `TYPE_CHECKING` guard used for `TaskStore` imports in `sync/` to avoid circular imports.
- Tests that assert disk state must call `store.flush()` first; `cli/tests/test_types.py` is the parse→convert matrix regression check for parser-dest/attribute consistency, `cli/tests/ledger/test_status.py` sweeps the whole transition graph — every allowed edge and every refused one — as the regression check for the gate, and `cli/tests/test_doctor.py` gives every integrity check a pass case and a fail case. Working-folder paths in tests come from `store.planned_folder(record)`, never `record.folder` (the record's JSON path); folder creation buffers a `CreateFolder` op, so a test that touches the directory on disk must `flush()` first.