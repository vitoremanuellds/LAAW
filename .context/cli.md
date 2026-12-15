# CLI (`cli/laaw/`)

## Resume
- Covers: the `cli/laaw/` CLI — command surface (`setup` + `sync` only), module layering, the typed cli package, and the central-repo sync protocol.
- Entry points: `bin/laaw` / `bin/laaw.ps1` (or `PYTHONPATH=cli python3 -m laaw`), `cli/laaw/cli/__init__.py` (`run` / `main`).
- State: current — the CLI is an optional convenience; task state is frontmatter edited by the agent, not CLI-managed; `basedpyright cli` reports 0 errors and 0 warnings; 64 tests pass.

Python 3 package, standard library only; tests in `cli/tests/` (`unittest`). The CLI is optional — the workflow needs no tools. Entry points: `bin/laaw` (Linux) and `bin/laaw.ps1` (Windows), which set `PYTHONPATH` to the `cli/` directory and run `python -m laaw`; the manual equivalent from the checkout is `PYTHONPATH=cli python3 -m laaw`.

## Command surface (`cli/` package)

argparse dispatch; errors are `sys.exit("error: …")`. Two commands only:

| Command | Behavior |
|---|---|
| `sync workflow [path]` | copy the workflow files into `<path>/.laaw/workflow/`; create the skeleton — `.laaw/tasks/`, `.laaw/notes/`, `.context/_index.md` (with `CONTEXT_INDEX_TEMPLATE` when missing); add the single `.laaw/` gitignore entry |
| `sync skills <path>` | copy all skill folders into `<path>` (idempotent overwrite) |
| `sync tasks push` | copy the local `.laaw/tasks/` tree to the central repo; makes a local commit (`sync: {project} tasks`) when the central is a git repo; never pushes to a remote |
| `sync tasks pull [--force]` | copy the central `<project>/tasks/` into the local `.laaw/tasks/`; refuses a non-empty local tree without `--force` |
| `setup [project] [--workflow <path>] [--skills <path>] [--no-agents-md] [--tasks-repo <path>] [--tasks-dir <name>]` | bootstrap a project: skeleton + workflow + skills + AGENTS.md marker section + central-repo link + `.laaw/config.json` pointer; cancel at any prompt ⇒ nothing written |

The CLI does not manage task state: status lives in each `task.md`'s frontmatter and is edited by the agent directly, governed by the workflow rules and the human gates.

## Modules

- **`cli/`** — a package, not a module: `__init__.py` (`run(argv=None)`, `main()`), `parser.py` (`build_parser()` — only the `sync` and `setup` subparsers), `types.py` (frozen argument dataclasses `SyncWorkflowArgs` / `SyncSkillsArgs` / `SyncTasksArgs` / `SetupArgs` + `from_namespace` conversions, typed accessors `_string` / `_optional_string` / `_flag` / `_expanded_path`, dispatch helpers `command_of` / `action_of` — all namespace attribute reads live here), and the handlers `sync.py` / `setup.py`. No classes, no business logic — parsing, typed conversion, and dispatch only.
- **`sync/`** — plain functions: `sync_workflow(checkout_root, target)`, `sync_skills(skills_dir, dest)`, `push_tasks(central_repo, project, base)`, `pull_tasks(central_repo, project, base, force=False)`.
- **`setup/`** — plain functions: `run_setup(checkout_root, target, …)`, `apply_agents_md_section(path)`, `write_config_pointer(base, …)`, `list_projects(central_repo)`, `create_project(base, project, …)`, `commit_if_repo`.
- **`config.py`** — frozen dataclass `Config(path, central_repo, project)` + `load_config(base=Path())` (narrows via a private `_is_json_object` TypeIs helper); raises `ConfigError` on missing / malformed / incomplete, pointing at `laaw setup`.
- **`paths.py`** — frozen dataclass `CheckoutRoot(repo_root)` with `workflow_dir` / `skills_dir` properties + `checkout_root()` factory.
- **`constants.py`** — all string literals: `GITIGNORE_ENTRIES = (".laaw/",)`, `GIT_COMMIT_MSG`, the skeletons' templates, `AGENTS_MD_CONTENT` (the marker section `setup` writes), the `setup` prompts, help strings.
- **`__main__.py`**: the `python -m laaw` entry point.

## Central-repo sync protocol

- The pointer is the only link: `<project>/.laaw/config.json` (`{"central_repo": …, "project": …}`), gitignored, written by `laaw setup`.
- Central layout: `<central>/<project>/tasks/` — a copy of the local `.laaw/tasks/` tree.
- `sync tasks push | pull [--force]` are the explicit syncs; nothing syncs automatically — sync is user-initiated.
- Git policy: the CLI never runs `git init`, never adds remotes, never `git push`. The commit on `push` happens only when the central repo is already a git repository.

## Conventions

- CLI dispatch: `run()` parses → the handler converts the namespace via `<Args>.from_namespace(args)` → typed dataclasses only; `getattr(Namespace, …)` never appears outside `cli/types.py`.
- Parser dests are underscore identifiers: hyphenated flag-name constants must never be used as `dest` (commented in `parser.py`).
- `json.loads` output never flows untyped: config parsing extracts every field explicitly through typed helpers; `cast()` and explicit `Any` stay banned; no calls in parameter defaults (`reportCallInDefaultInitializer`).
- Typing: `basedpyright cli` must report 0 errors and 0 warnings. `reportAny` is disabled in `pyrightconfig.json` (upstream limitation — basedpyright issues #1235/#1131; user decision): all other strict diagnostics stay on, and unfixable warnings are reported for the user's decision, never contorted around.
- Errors: `sys.exit("error: …")`, annotated `NoReturn` where narrowing matters.
- Tests: `cd cli && python3 -m unittest discover -s tests` (64 tests, OK).