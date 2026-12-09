# LAAW Workflow

Read this file at the start of every session. It is the reference for how the agent works in this project.

The LAAW CLI is invoked as `laaw` — from `PATH`, one of the LAAW checkout's `bin/` scripts (`laaw` on Linux, `laaw.ps1` on Windows), or `PYTHONPATH=cli python3 -m laaw` from the checkout. Commands below are shown as `laaw …`.

LAAW is not a project management solution — it is a workflow for the user to work with the agent. Tasks are done sequentially, not in parallel, by a single agent. The tasks folder is git-ignored in the project repo (plans are working documents); the task ledger is shared across machines through the central-repo sync, so one project's tasks are identical on every machine that pulls them. The workflow folder is also git-ignored: it is a copy of the LAAW checkout's `workflow.md`, which stays the source of truth. If you want parallel agents, give each agent its own git worktree and bootstrap the project in each one.

## Principles

1. **Plan before code.** Every task gets a plan file; a human approves it before any implementation starts.
2. **Human gates.** The human approves the plan, then the implementation, then the propagated context. Never skip a gate.
3. **Notes are recorded by tag.** The task folder's `notes.md` holds tagged notes: deviations from the approved plan, gotchas, decisions, api changes, conventions, progression (where work stopped), and context-updates (what propagation needs to write).
4. **Context propagates.** After implementation, the information the task created is written back into the context files.
5. **Files stay small.** There is no hard word limit: when a file inside `.laaw/` grows large enough that the agent judges splitting would help, it proposes a split and reports the word count; the user decides. The entry point links unidirectionally to its children; children do not link back. Report the word count of every `.laaw/` file the agent writes or edits, so the user can judge whether a split is needed. This rule applies only to files inside `.laaw/`, not to project code, and does not apply to `workflow/workflow.md` itself — it is the session entry point and is always read in full.

## Layout

All agent-generated files live in `.laaw/`:

```
.laaw/
├── workflow/workflow.md    # this file
├── config.json             # optional central-repo pointer (git-ignored; written by `laaw setup`)
├── context/
│   ├── _index.md           # context index
│   └── {name}.md           # context files, descriptive names
└── tasks/                  # task ledger (git-ignored; synced to the central repo)
    ├── _tasks.md           # generated view (top-level tasks) — never hand-edit
    ├── records/            # one <id>.json per task — top-level and subtask, flat
    └── {id}__{slug}/       # working folder (created at planning, not registration)
        ├── task.md         # task plan
        ├── task_{name}.md # plan attachments (one per split piece)
        ├── notes.md        # tagged notes (deviations, gotchas, decisions, api,
        │                     # conventions, progression, context-updates); required, initially empty
        ├── notes_{N}.md    # notes overflow
        ├── _subtasks.md  # supertasks only: generated subtask view — never hand-edit
        ├── staged.md       # supertasks only: staging for subtask context
        ├── staged_{name}.md # staged overflow
        └── {id}__{slug}/  # subtask working folder (nested inside the parent's), same file set
```

## Task ledger (`.laaw/tasks/`)

The ledger is a flat `.laaw/tasks/records/` folder of one `<id>.json` record per task: `id`, `status`, `name`, `description`, `type`, `parent`, `dependencies`. Every record — top-level and subtask alike — lives in that one flat folder; a record's parent is read from its `parent` field, never inferred from the folder layout. The markdown files are **generated views** of the ledger — `_tasks.md` at the top level (top-level tasks) and `_subtasks.md` inside each supertask's folder (its subtasks). They are never hand-edited; the CLI regenerates them from the records in a heading-per-task format:

```
# Tasks

## 26-12-06-1210 · Add login

- **Status**: `done`
- **Type**: `simple`
- **Dependencies**: none
- **Description**: Adds a login endpoint.
- **Folder**: `26-12-06-1210__add-login`
```

- IDs are creation timestamps in the form `YY-MM-DD-HHMM` (year, month, day, hour, minute — local time, truncated to the minute). On collision the CLI advances one minute, carrying into hour/day/month/year. Lexicographic = chronological. `laaw task add` assigns the ID — no computing or scanning.
- **Register vs plan.** Registering a task (`laaw task add`) writes only the `<id>.json` record into `records/` — no working folder. Planning creates the `{id}__{slug}/` working folder + `notes.md` (and `_subtasks.md` for a supertask). The slug is the task name lowercased with non-alphanumerics as hyphens.
- Subtasks are registered under their parent (`laaw task add … --parent <id>`), which sets their `parent` field; their record still lands in the flat `records/` folder. They require the parent to be planned first (its working folder must exist).
- Description ≤ 180 characters. Type is `simple` or `supertask`.
- Rebuild the views from the ledger: `laaw tasks render`. Print the task tree to stdout (no file writes): `laaw tasks list [id]`.

### Statuses

Every task — simple task, supertask, or subtask — has a status, held in its `<id>.json` record in `records/`. Status changes go through `laaw task status <id> <status>` — it regenerates the views and auto-pushes to the central repo when `.laaw/config.json` exists (prints a skip note when it does not):

| Status | Meaning |
|---|---|
| `not-planned` | only registered in the ledger, no plan file exists |
| `planning` | the plan file exists and is being iterated with the user |
| `in-progress` | the plan is approved and the agent is implementing |
| `propagating-context` | the implementation is approved and the agent is propagating the context |
| `cancelled` | the user abandoned the task; work stopped (terminal state) |
| `done` | fully complete (terminal state) |

A dependency is satisfied only when its status is `done`.

## Task folder files

Every task — simple task, supertask, or subtask — has a `<id>.json` record in the flat `.laaw/tasks/records/` folder: `id`, `status`, `name`, `description`, `type`, `parent`, `dependencies`. The working folder is created at planning, not registration:

| File | When | Content |
|---|---|---|
| `records/<id>.json` | always (registration) | the ledger record: `id`, `status`, `name`, `description`, `type`, `parent`, `dependencies` |
| `{id}__{slug}/` folder | at planning | the working folder, created by the plan step |
| `task.md` | in the working folder | the plan: Title, Description, Context, In scope / Out of scope, Steps, Validations; for supertasks it also links `_subtasks.md`, `notes.md`, and (once created) `staged.md` |
| `task_{name}.md` | when the agent judges `task.md` would benefit from splitting (user decides) | plan attachments, one per split piece, linked from `task.md` |
| `notes.md` | in the working folder | tagged notes: deviations, gotchas, decisions, api, conventions, progression, context-updates; required, initially empty |
| `notes_{N}.md` | when `notes.md` overflows | notes overflow, numbered |
| `_subtasks.md` | supertasks only | the generated subtask view, like `_tasks.md` but for its subtasks; created at planning and kept current by the CLI |
| `staged.md` | supertasks, created on first subtask propagation | staging area for subtask context, appended to during propagation |
| `staged_{name}.md` | when `staged.md` overflows | staged overflow, descriptive names |

Subtask context does not live in the task file: it is staged in the supertask's `staged.md`.

### `notes.md` tags

Notes are recorded under these tags (one section per tag, as needed):

| Tag | What goes under it |
|---|---|
| `deviations` | Departures from the approved plan (what changed, why) |
| `gotchas` | Surprises, edge cases, non-obvious behaviors discovered during implementation |
| `decisions` | Design decisions made during implementation that were not in the plan |
| `api` | New or changed API surface (endpoints, function signatures, data shapes) |
| `conventions` | Patterns, naming, or style choices adopted that future tasks should follow |
| `progression` | Where the implementation stopped (which step, what state) — so a resumed session knows where to pick up |
| `context-updates` | What needs to be written into `.laaw/context/` during propagation (new modules, changed architecture, obsolete files) |

## Context files (`.laaw/context/`)

The project's wiki: architecture, mission, tech stack, modules, decisions. Descriptive filenames, no IDs.

`.laaw/context/_index.md` is a table; the agent reads the index first, then only the relevant files:

| Name | Description | Status |
|---|---|---|
| project.md | Mission and tech stack | valid |
| auth-module.md | Auth module: JWT service… | valid |

Context files describe the project's current state, not its history: they never mention task IDs, task names, or task files. If the agent judges `_index.md` has grown large enough to split (user decides), it overflows into `_index_{N}.md`, numbered.

### Structure

Every context file starts with a `## Resume` block — the triage surface: reading only it tells an agent whether to open the file.

```
## Resume
- Covers: <one line — what this file describes>
- Entry points: <files / commands / modules a reader starts from>
- State: <one line — what is true now; the triage fact>
```

- 3 required bullets; optional bullets allowed up to 8 lines total including the header.
- Every edit to a context file must keep its Resume accurate (Covers / Entry points / State).
- `## Resume` is the only mandatory section and always comes first. Body sections are free descriptive `##` names (e.g. `Structure`, `Command surface`, `Protocol`, `Conventions`) — no fixed list.
- Style: short one-fact bullets; tables for enumerations.
- Content: current state only — module boundaries, entry points, conventions, protocols, API surface, cross-file pointers (relative paths inside `.laaw/context/`). Never: task IDs/names/files, history, plans, one-off decisions not yet reflected in state.
- Keep small; split per the Splitting rule when the agent judges it helps (user decides); report the word count (entry links one-way to children).
- On every edit: update the file's Resume and its `_index.md` `Description` row — the `Description` column mirrors the file's Resume `Covers` line.

Keeping context current is part of propagation: files a task changed are updated; files a task made obsolete are marked not valid in the index. The `gather-context` skill builds or refreshes the context wiki by reading the project's code in batches; run it after bootstrap (for new projects) or whenever the code has changed significantly and the context is stale.

## Rules

- **Trivial changes skip the workflow.** A change that passes the `trivial-change` skill's checklist — no public API, persistence, security, or wire format; one module; no open design decision; 30 net lines or fewer across 3 files or fewer; reversible; validations green without a fix round — needs no ledger record, no plan file, and no gates: the agent names the checklist result, states the plan in conversation, implements it, and writes context only if project state changed. Any fired disqualifier, or a change that grows mid-flight, hands off to `plan-task`.
- **Dependencies gate implementation.** Never implement a task whose dependencies are not `done`. If asked, refuse and name the unsatisfied dependencies.
- **Registration ≠ planning.** Registering a task = `laaw task add` (the `<id>.json` record only — no working folder). Planning = creating the `{id}__{slug}/` working folder + `notes.md`, then writing the task's `task.md` plan file. For simple tasks and supertasks, do both in one swoop (and register a supertask's planned subtasks alongside it, via `--parent`). For subtasks, never in one swoop: their plan file is written only when the user explicitly asks to plan that subtask, and `staged.md` is never created ahead of time.
- **Approved plans are immutable.** After a plan is approved, the only mutable files in the task folder are `notes.md` (and the supertask's `_subtasks.md`, and only through the CLI). `staged.md` is the staging file and is appended to during propagation. If a plan turns out to be unimplementable, the agent stops, notifies the user, and the user must re-plan the whole task with the agent (the status goes back to `planning` — `laaw task status <id> planning`). When the re-planned task is approved again, the agent reports its dependent tasks so the user can check the new plan still satisfies them.
- **Ledger edits go through the CLI.** The ledger (the `<id>.json` records in `records/`) is edited only via `laaw task add|edit|delete|status`; never hand-edit the records or the generated views. Re-pointing a dependency is a ledger edit (`laaw task edit <id> --add-dep <new> --remove-dep <old>`).
- **Cancellation never unblocks.** A cancelled dependency can never become `done`, so its dependents are blocked forever unless the user acts on them. The agent never cascades cancellation: it reports the dependent tasks and the user decides for each (cancel it too, re-plan it without the dependency, or replace it with a new task).
- **Git.** `laaw setup` (and `laaw sync workflow`) add `.laaw/tasks/` and `.laaw/workflow/` to the project's `.gitignore`. Only `.laaw/context/` is committed. The task ledger is shared across machines through the central-repo sync (`laaw sync tasks push|pull`); the `.laaw/config.json` pointer is the only pointer to the central repo, and the ledger is never shared by `git push` — the CLI never runs `git push` itself.
- **Splitting.** No hard word limit: when the agent judges a `.laaw/` file has grown large enough that splitting would help, it proposes the split and reports the word count; the user has the final say (except `workflow/workflow.md`, which is always read in full); the entry point links one-way to the children. Split pieces are named per the layout above: `task_{name}.md` and `staged_{name}.md` have descriptive names; `notes_{N}.md` is numbered. One file per split piece. The generated views are rebuilt whole by the CLI, so they never overflow.
- **Simple vs supertask.** Classification is about complexity, not plan-file size. The agent works through the classification questions in `plan-task` (6 yes/no questions) to *recommend* a type; the user always has the final say and may override it (recording why). A Yes on questions 1–3 (2+ modules, design decisions that can't be listed up front, or steps that can't each pass validation on their own) is a hard signal for a supertask. A Yes only on questions 4–6 (public API/persistence/security/wire format, >200 lines / >5 files / >5 decisions, or >1 fix round) is a soft signal — present the reasoning and let the user decide at the plan gate. Plan-file size alone does not determine the type: a file that legitimately stays and grows large (a supertask's `task.md`, subtask folders, `staged.md`, or a simple plan whose split proposal was rejected) is split per **Splitting** only when the agent judges it helps and the user agrees.
- **Sizing.** A task is sized to fit one 64k session — plan + implementation + propagation — and one honest review. The three stages can be run in separate sessions if needed (e.g. plan in one session, implement in the next); the budget below is the *ideal* single-session total. Change size is measured in lines of code: a split proposal fires if **any** of: >200 lines of net change with tests and fixtures counted in full; >5 files; >5 independent design decisions (counted in the plan's Steps); a change touching a public API, persistence/migration, security, or wire format; a verification pass (tests, build) that plausibly needs more than one fix round. The estimate must name the concrete files the lines land in — an estimate without file names is not an estimate — and show the per-stage session budget (order-of-magnitude estimates):

  | Stage | What it covers | Estimate |
  |---|---|---|
  | **1. Plan** | Read context index + relevant context files; read the codebase files the plan needs; write `task.md` (keep small; split per Splitting if the agent judges it helps); iterate with the user until approved (~2–3 revision rounds) | **8–15k** |
  | **2. Implement** | Re-read `task.md` + linked context (≈2–3k); read files to be edited in full (~5× changed lines); make the edits (~1–2× changed lines); run validations + diagnose + fix, ~2 rounds | **20–35k** |
  | **3. Propagate** | Gather what the implementation created; read the target context files; write/update context files + index; present to user for approval (1 round) | **5–10k** |
  | **Gate buffer** | The three human-approval conversations (plan gate, impl gate, context gate) + slack for unexpected re-reads | **5–8k** |
  | **Total** | | **≈38–68k** |

  When a task's estimated total exceeds the 64k budget, present a split proposal — the user decides at the plan gate. A split must leave every subtask ending in a state that passes its own validations — verification loops must not stack.

## Bootstrap (new projects)

For a project that has no `.laaw/` skeleton yet, run `laaw setup <project>`: it copies the workflow files into `.laaw/workflow/`, the skills into `.agents/skills/`, maintains the LAAW marker section in the project's `AGENTS.md`, creates the central-repo project folder, and writes the `.laaw/config.json` pointer. Then run `bootstrap-project`:

1. Ground questions in the file tree + manifest/config files (if code exists); interview the user in batches of 2–3 questions (mission, stack, architecture, code design, paradigms).
2. Write high-level context to `.laaw/context/` (e.g. `project.md`, `architecture.md`).
3. Optionally register a roadmap of `not-planned` tasks (`laaw task add` — registration only, no plan files).

If the project has existing code that needs detailed module-level context beyond what the interview covers, run `gather-context` after bootstrap to read the actual code and fill in the context files.

## Loops

### Simple task (also applies to each subtask)

```
1. PLAN
   User asks to plan. Agent registers the task (`laaw task add <name>`, status
   `not-planned`). **Index-first is a hard precondition:** read `.laaw/context/_index.md`
   before any other context or codebase file. Read the skill's `task-template.md`
   before writing the plan. Write the plan into the task folder, and set the status to
   `planning` (`laaw task status <id> planning`).
   Iterate with the user until the plan is approved.

2. IMPLEMENT
   User asks to implement.
   If any dependency is not `done` → refuse, name the dependencies.
   Read context (task.md + Context-section files; for a subtask also the
   supertask's task.md, notes.md, staged.md). Set status to `in-progress`
   (`laaw task status <id> in-progress`).
   Implement the Steps in order: after each step, verify its resulting state and
   immediately write a progress note in notes.md under `progression`
   (one note per step, written to disk before the next step starts — not
   batched at the end).
   Iterate with the user until the implementation is approved.
   - User requests a change incompatible with the plan → note the deviation in notes.md under `deviations`.
   - Plan turns out unimplementable → stop, notify the user, note the deviation. The user re-plans the whole task (status back to `planning` via `laaw task status`).
   - User asks to abandon or cancel the task → `laaw task status <id> cancelled`, stop the work, and scan `_tasks.md` and all supertask `_subtasks.md` for tasks that depend on it. Report them to the user — they will never unblock — and let the user decide for each: cancel it too, re-plan it without the dependency, or replace it (re-point the dependency via `laaw task edit`). Never cancel dependents automatically.
   - Resuming a stopped implementation → read notes.md (`progression` tag) and, if git is available, `git diff` to reconcile; continue from the recorded step.

3. PROPAGATE CONTEXT
   Agent gathers information from the task's notes.md (context-updates, api,
   decisions, conventions tags) and the actual code changes — **the only sources of
   truth; never conversation memory**. Reads the context index first, then relevant
   context files. Writes the information back (kind dispatch is unmissable):
   - subtask → the supertask's `staged.md` only, **never** to `.laaw/context/`
   - simple task → the context files (create new, update existing, mark obsolete)
   Prevention: confirm the kind before writing; a subtask must not land in context
   files. Recovery: if a subtask's context was already written into context files,
   record the deviation in that subtask's notes.md and route it through the
   supertask's final propagation.
   Present the propagated changes and stop, waiting for the user's explicit
   approval in a later message. Only then: `laaw task status <id> done`.
```

### Supertask

```
1. PLAN the supertask: register it (`laaw task add <name> --type supertask` — record only),
   plan it (create the working folder + `notes.md` + `_subtasks.md`), and write the
   subtask overview in `task.md`. Iterate until approved.

2. For each subtask (in order):
   User explicitly asks to plan the subtask (default: one at a time; the user may
   ask to plan several or all in advance). Register it if not yet registered
   (`laaw task add <name> --parent <id>`). Planning a subtask sets the
   supertask's status to `in-progress` right away.
   Then run IMPLEMENT and PROPAGATE, with propagation going to the supertask's
   `staged.md`.

3. FINAL PROPAGATION:
   Move the `staged.md` content into the context files.
```

### Trivial change (off-ledger)

```
The `trivial-change` skill: checklist → stated plan → implement → validate →
propagate only if project state changed. No record, no task folder, no plan
file, no gates. Any fired disqualifier, or a change that grows mid-flight,
hands off to `plan-task`.
```

## Skills

Use the skills installed for this workflow:

- `trivial-change` — the off-ledger lane for small fixes: a checklist with hard disqualifiers, the plan stated in conversation, no record, no task folder, no plan file and no gates; context is written only when project state changed.
- `plan-task` — register and plan a task (via `laaw task add`), or plan a subtask of an existing supertask; index-first reading is a hard precondition, reads `task-template.md` before writing the plan; decides simple vs supertask.
- `implement-task` — check dependencies, read context, implement step-by-step with progress notes, record notes by tag, handle cancellation and resumption, run validations.
- `bootstrap-project` — for a new project: ground questions in file tree + manifest, interview the user in batches, write high-level context to `.laaw/context/`, optionally register a roadmap of `not-planned` tasks. Detailed code reading is deferred to `gather-context`.
- `gather-context` — build or refresh the `.laaw/context/` wiki: read file tree + manifest/config, ask the user (assumptions + questions), index-first before reading, read files in batches (~2k words), write context files, user approves.
- `propagate-context` — gather information from notes.md and code changes only (never conversation memory), read the context index first, write context back with an unmissable kind dispatch (staged.md for subtasks, never to context files; context files for simple tasks) plus a prevention check and recovery procedure, respect splitting limits, keep context task-agnostic, user approves before status → done.
