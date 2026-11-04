# LAAW Workflow

Read this file at the start of every session. It is the reference for how the agent works in this project.

LAAW is not a project management solution — it is a workflow for the user to work with the agent. Tasks are done sequentially, not in parallel, by a single agent. The tasks folder is git-ignored for that reason, so tasks and IDs are unique per user. The workflow folder is also git-ignored: it is a copy of the LAAW checkout's `workflow.md`, which stays the source of truth. If you want parallel agents, give each agent its own git worktree and bootstrap the project in each one.

## Principles

1. **Plan before code.** Every task gets a plan file; a human approves it before any implementation starts.
2. **Human gates.** The human approves the plan, then the implementation, then the propagated context. Never skip a gate.
3. **Notes are recorded by tag.** The task folder's `notes.md` holds tagged notes: deviations from the approved plan, gotchas, decisions, api changes, conventions, progression (where work stopped), and context-updates (what propagation needs to write).
4. **Context propagates.** After implementation, the information the task created is written back into the context files.
5. **Files stay small.** Any file inside `.ai/` larger than 1000 words is split into smaller files (roughly 1250 tokens, an order-of-magnitude estimate). The entry point links unidirectionally to its children; children do not link back. This rule applies only to files inside `.ai/`, not to project code, and does not apply to `workflow/workflow.md` itself — it is the session entry point and is always read in full.

## Layout

All agent-generated files live in `.ai/`:

```
.ai/
├── workflow/workflow.md    # this file
├── context/
│   ├── _index.md           # context index
│   ├── _index_{N}.md       # index overflow (one file per split piece)
│   └── {name}.md           # context files, descriptive names
└── tasks/                  # task plans (git-ignored by default)
    ├── _tasks.md           # master task table (top-level tasks)
    ├── _tasks_{N}.md       # task table overflow
    └── t02_add-auth/       # task folder (simple and supertask alike)
        ├── task.md         # task plan
        ├── task_{name}.md  # plan attachments (one per split piece)
        ├── notes.md        # tagged notes (deviations, gotchas, decisions, api,
        │                     # conventions, progression, context-updates); required, initially empty
        ├── notes_{N}.md    # notes overflow
        ├── subtasks.md     # supertasks only: subtask table
        ├── staged.md       # supertasks only: staging for subtask context
        ├── staged_{name}.md # staged overflow
        └── t02.1_jwt-service/  # subtask folder
            ├── task.md
            ├── task_{name}.md
            ├── notes.md
            └── notes_{N}.md
```

## Task table (`.ai/tasks/_tasks.md`)

A markdown table with one row per **top-level** task (subtasks are listed in their supertask's `subtasks.md`):

| ID | Status | Name | Description | Type | Dependencies |
|---|---|---|---|---|---|
| t01 | done | Add login | Adds a login endpoint… | simple | — |
| t02 | in-progress | Add auth | Full authentication module… | supertask | — |

- IDs are sequential: next ID = `max(existing) + 1`.
- Description ≤ 180 characters.
- Type is `simple` or `supertask`.

### Statuses

Every task — simple task, supertask, or subtask — has a status. Subtasks keep their status in the supertask's `subtasks.md`, top-level tasks in `_tasks.md`:

| Status | Meaning |
|---|---|
| `not-planned` | only registered in the table, no plan file exists |
| `planning` | the plan file exists and is being iterated with the user |
| `in-progress` | the plan is approved and the agent is implementing |
| `propagating-context` | the implementation is approved and the agent is propagating the context |
| `cancelled` | the user abandoned the task; work stopped (terminal state) |
| `done` | fully complete (terminal state) |

A dependency is satisfied only when its status is `done`.

## Task folder files

Every task folder — simple task, supertask, or subtask — contains:

| File | When | Content |
|---|---|---|
| `task.md` | always | the plan: Title, Description, Context, In scope / Out of scope, Steps, Validations; for supertasks it also links `subtasks.md`, `notes.md`, and (once created) `staged.md` |
| `task_{name}.md` | when `task.md` outgrows 1000 words | plan attachments, one per split piece, linked from `task.md` |
| `notes.md` | always | tagged notes: deviations, gotchas, decisions, api, conventions, progression, context-updates; required, initially empty |
| `notes_{N}.md` | when `notes.md` overflows | notes overflow, numbered |
| `subtasks.md` | supertasks only | the subtask table, like `_tasks.md` but for its subtasks |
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
| `context-updates` | What needs to be written into `.ai/context/` during propagation (new modules, changed architecture, obsolete files) |

## Context files (`.ai/context/`)

The project's wiki: architecture, mission, tech stack, modules, decisions. Descriptive filenames, no IDs.

`.ai/context/_index.md` is a table; the agent reads the index first, then only the relevant files:

| Name | Description | Status |
|---|---|---|
| project.md | Mission and tech stack | valid |
| auth-module.md | Auth module: JWT service… | valid |

Context files describe the project's current state, not its history: they never mention task IDs, task names, or task files. If `_index.md` outgrows 1000 words it overflows into `_index_{N}.md`, numbered.

Keeping context current is part of propagation: files a task changed are updated; files a task made obsolete are marked not valid in the index. The `gather-context` skill builds or refreshes the context wiki by reading the project's code in batches; run it after bootstrap (for new projects) or whenever the code has changed significantly and the context is stale.

## Rules

- **Dependencies gate implementation.** Never implement a task whose dependencies are not `done`. If asked, refuse and name the unsatisfied dependencies.
- **Registering ≠ planning.** Registering a task = adding its row to `_tasks.md`. Planning = creating its folder. For simple tasks and supertasks, do both in one swoop. For subtasks, never: a subtask folder is only created when the user explicitly asks.
- **Approved plans are immutable.** After a plan is approved, the only mutable files in the task folder are `notes.md` (and, for supertasks, `subtasks.md`). `staged.md` is the staging file and is appended to during propagation. If a plan turns out to be unimplementable, the agent stops, notifies the user, and the user must re-plan the whole task with the agent (the status goes back to `planning`). When the re-planned task is approved again, the agent reports its dependent tasks so the user can check the new plan still satisfies them.
- **Cancellation never unblocks.** A cancelled dependency can never become `done`, so its dependents are blocked forever unless the user acts on them. The agent never cascades cancellation: it reports the dependent tasks and the user decides for each (cancel it too, re-plan it without the dependency, or replace the dependency with a new task). Dependencies live in the table's Dependencies column, which is the mutable state ledger — re-pointing a dependency is a table edit.
- **Git.** `laaw.py sync workflow` adds `.ai/tasks/` and `.ai/workflow/` to `.gitignore`. Only `.ai/context/` is committed.
- **Splitting.** Any `.ai/` file over 1000 words (≈1250 tokens, an order-of-magnitude estimate) is split (except `workflow/workflow.md`, which is always read in full); the entry point links one-way to the children. Split pieces are named per the layout above: `_tasks_{N}.md` and `_index_{N}.md` are numbered; `task_{name}.md` and `staged_{name}.md` have descriptive names; `notes_{N}.md` is numbered. One file per split piece.
- **Simple vs supertask.** Classification is about complexity, not plan-file size. The agent works through the classification questions in `plan-task` (6 yes/no questions) to *recommend* a type; the user always has the final say and may override it (recording why). A Yes on questions 1–3 (2+ modules, design decisions that can't be listed up front, or steps that can't each pass validation on their own) is a hard signal for a supertask. A Yes only on questions 4–6 (public API/persistence/security/wire format, >200 lines / >5 files / >5 decisions, or >1 fix round) is a soft signal — present the reasoning and let the user decide at the plan gate. Plan-file size alone does not determine the type: a file that legitimately stays and outgrows 1000 words (a supertask's `task.md`, subtask folders, `staged.md`, or a simple plan whose split proposal was rejected) is split per **Splitting**.
- **Sizing.** A task is sized to fit one 64k session — plan + implementation + propagation — and one honest review. The three stages can be run in separate sessions if needed (e.g. plan in one session, implement in the next); the budget below is the *ideal* single-session total. Change size is measured in lines of code: a split proposal fires if **any** of: >200 lines of net change with tests and fixtures counted in full; >5 files; >5 independent design decisions (counted in the plan's Steps); a change touching a public API, persistence/migration, security, or wire format; a verification pass (tests, build) that plausibly needs more than one fix round. The estimate must name the concrete files the lines land in — an estimate without file names is not an estimate — and show the per-stage session budget (order-of-magnitude estimates):

  | Stage | What it covers | Estimate |
  |---|---|---|
  | **1. Plan** | Read context index + relevant context files; read the codebase files the plan needs; write `task.md` (≤1000 words); iterate with the user until approved (~2–3 revision rounds) | **8–15k** |
  | **2. Implement** | Re-read `task.md` + linked context (≈2–3k); read files to be edited in full (~5× changed lines); make the edits (~1–2× changed lines); run validations + diagnose + fix, ~2 rounds | **20–35k** |
  | **3. Propagate** | Gather what the implementation created; read the target context files; write/update context files + index; present to user for approval (1 round) | **5–10k** |
  | **Gate buffer** | The three human-approval conversations (plan gate, impl gate, context gate) + slack for unexpected re-reads | **5–8k** |
  | **Total** | | **≈38–68k** |

  When a task's estimated total exceeds the 64k budget, present a split proposal — the user decides at the plan gate. A split must leave every subtask ending in a state that passes its own validations — verification loops must not stack.

## Bootstrap (new projects)

For a project that has no `.ai/` skeleton yet, run `bootstrap-project` first:
1. Verify the skeleton exists (run `laaw.py sync workflow <project>` if not).
2. Ground questions in the file tree + manifest/config files (if code exists); interview the user in batches of 2–3 questions (mission, stack, architecture, code design, paradigms).
3. Write high-level context to `.ai/context/` (e.g. `project.md`, `architecture.md`).
4. Optionally register a roadmap of `not-planned` tasks in `_tasks.md`.

If the project has existing code that needs detailed module-level context beyond what the interview covers, run `gather-context` after bootstrap to read the actual code and fill in the context files.

## Loops

### Simple task (also applies to each subtask)

```
1. PLAN
   User asks to plan. Agent registers the task in _tasks.md (status `not-planned`),
   creates the folder, and sets the status to `planning`.
   Iterate with the user until the plan is approved.

2. IMPLEMENT
   User asks to implement.
   If any dependency is not completed → refuse, name the dependencies.
   Read context (task.md + Context-section files; for a subtask also the
   supertask's task.md, notes.md, staged.md). Set status to `in-progress`.
   Implement the Steps in order: after each step, verify its resulting state and
   immediately write a progress note in notes.md under `progression`
   (one note per step, written to disk before the next step starts — not
   batched at the end).
   Iterate with the user until the implementation is approved.
   - User requests a change incompatible with the plan → note the deviation in notes.md under `deviations`.
   - Plan turns out unimplementable → stop, notify the user, note the deviation. The user re-plans the whole task (status back to `planning`).
   - User asks to abandon or cancel the task → mark it `cancelled` in _tasks.md (or the supertask's subtasks.md), stop the work, and scan _tasks.md and all supertask subtask tables for tasks that depend on it. Report them to the user — they will never unblock — and let the user decide for each: cancel it too, re-plan it without the dependency, or replace the dependency with a new task. Never cancel dependents automatically.
   - Resuming a stopped implementation → read notes.md (`progression` tag) and, if git is available, `git diff` to reconcile; continue from the recorded step.

3. PROPAGATE CONTEXT
   Agent gathers information from the task's notes.md (context-updates, api,
   decisions, conventions tags) and the actual code changes; reads the context
   index and relevant context files; writes the information back:
   - subtask → the supertask's `staged.md`
   - simple task → the context files (create new, update existing, mark obsolete)
   Present the propagated changes and stop, waiting for the user's explicit
   approval in a later message. Only then: status → done.
```

### Supertask

```
1. PLAN the supertask: register in _tasks.md, create folder with task.md and subtasks.md.
   Iterate until approved.

2. For each subtask (in order):
   User explicitly asks to plan the subtask (default: one at a time; the user may
   ask to plan several or all in advance). Planning a subtask sets the
   supertask's row in _tasks.md to `in-progress` right away.
   Then run IMPLEMENT and PROPAGATE, with propagation going to the supertask's
   `staged.md`.

3. FINAL PROPAGATION:
   Move the `staged.md` content into the context files.
```

## Skills

Use the skills installed for this workflow:

- `plan-task` — register and plan a task, or plan a subtask of an existing supertask; decides simple vs supertask.
- `implement-task` — check dependencies, read context, implement step-by-step with progress notes, record notes by tag, handle cancellation and resumption, run validations.
- `bootstrap-project` — for a new project: ground questions in file tree + manifest, interview the user in batches, write high-level context to `.ai/context/`, optionally register a roadmap of `not-planned` tasks. Detailed code reading is deferred to `gather-context`.
- `gather-context` — build or refresh the `.ai/context/` wiki: read file tree + manifest/config, ask the user (assumptions + questions), read files in batches (~2k words), write context files, user approves.
- `propagate-context` — gather information from notes.md and code changes, read the context index, write context back (staged.md for subtasks, context files for simple tasks), respect splitting limits, keep context task-agnostic, user approves before status → done.
