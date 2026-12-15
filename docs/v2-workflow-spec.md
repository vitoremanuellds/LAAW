# LAAW Workflow v2 — Design Spec

> **Status:** draft for review. This document specifies LAAW v2, a simplification of the
> workflow currently described in `workflow/workflow.md` (v1). It is the source of truth for
> the v2 redesign; implementation follows once this spec is approved.

## 1. Purpose

LAAW (Local AI Agent Workflow) structures an AI agent's work on a codebase into small,
reviewable, human-gated steps, targeting small models (9b–35b) with a ~64k token context
window. It is a workflow for a user to work with the agent — not a project-management
solution. Tasks are done sequentially by a single agent.

v2 keeps v1's core contract — plan before code, human gates, deviations recorded, context
propagates — and removes machinery that the human gates already make redundant.

## 2. Goals

- **No runtime dependency.** The workflow runs on the agent + harness alone, plus the skills
  and the workflow file. The CLI is an optional convenience, never a requirement.
- **Fewer moving parts.** Four statuses instead of six; two gates instead of three; no
  generated index views; no ledger-render or integrity tooling.
- **One source of truth per task.** The task plan carries its own frontmatter; nothing is
  derived or regenerated.
- **Cleaner separation of state.** Committed project documentation lives at the repo root;
  agent-local working state lives in a single git-ignored `.laaw/` folder.

## 3. Principles

1. **Plan before code.** Every task gets a plan file; a human approves it before any
   implementation starts.
2. **Human gates.** Two gates, never skipped: review the plan, then review the implementation
   (which includes the propagated context). A gate passes only on the user's explicit
   approval, given in a later message.
3. **Notes are recorded by tag.** The task folder's `notes.md` holds tagged notes: deviations,
   gotchas, decisions, api, conventions, progression, context-updates.
4. **Context propagates.** After implementation, the information the task created is written
   back into the context files. Propagation is part of the implementation stage, approved at
   the same gate as the implementation.
5. **The workflow needs no tools.** Every step is expressible as agent file operations and
   text scanning. The CLI only automates setup and sync.

## 4. Task lifecycle

### 4.1 Statuses

Four statuses, held in each task plan's frontmatter:

| Status | Meaning |
|---|---|
| `open` | the task exists with a plan; implementation has not started. The plan is being iterated with the user, or approved and awaiting the go-ahead. |
| `implementing` | the plan is approved and the user has asked for implementation; the agent is implementing and propagating. |
| `done` | implementation and context are approved. Terminal. |
| `cancelled` | the user abandoned the task. Terminal. |

A dependency is satisfied only when its status is `done`.

### 4.2 State machine

```
        create (folder + task.md + notes.md, status open)
                    │
                    ▼
               ┌─────────┐   plan gate: iterate task.md while open
               │   open   │◄──────────────────────────────┐
               └────┬─────┘   (task.md mutable)           │ unimplementable
                    │                                     │ → stop, re-plan
      user: "implement" (deps all done)                   │
                    │                                     │
                    ▼                                     │
            ┌───────────────┐                             │
            │  implementing │──────────── cancelled ──────┤  (user abandons;
            └───────┬───────┘                             │   terminal)
                    │                                     │
   user: "approved" │  (implementation + context together)│
                    ▼                                     │
                 ┌──────┐                                 │
                 │ done │◄────────────────────────────────┘
                 └──────┘   (cancelled also reachable from open)
```

Transitions:

- **create → `open`**: registering and planning are one step (see §5).
- **`open` → `implementing`**: only on the user's explicit request to implement, and only when
  every dependency is `done`. This request is the durable record that the plan gate passed.
- **`implementing` → `done`**: only on the user's explicit approval of the implementation and
  the propagated context.
- **`open`/`implementing` → `cancelled`**: the user abandons the task. Terminal.
- **`implementing` → `open`**: the plan turns out unimplementable; the agent stops, records a
  deviation, and the user re-plans. The plan becomes mutable again.
- `done` and `cancelled` are terminal. Only the user may reopen a terminal task by editing its
  frontmatter directly.

### 4.3 The two gates

- **Plan gate** — conversational, no status footprint. The agent presents the plan; the user
  approves it in a later message. While the task is `open`, `task.md` is mutable, so "approve"
  and "revise" both happen in `open`. The transition to `implementing` (on the user's request)
  is what records approval durably. The one state that cannot be distinguished is "plan
  approved, not yet requested" vs "not yet approved" — both are `open`, and both are harmless,
  since nothing can happen in `open` without the user asking. If a resumed session is asked to
  implement a task with no approval on record, the agent asks the user to confirm the plan
  rather than assuming.
- **Implementation gate** — one approval covering the implementation **and** the propagated
  context. The agent presents both; the user approves in a later message; only then does the
  task go `done`. Requested changes keep the task `implementing` until approved.

Silence or an unrelated next instruction is never approval.

## 5. Register + plan (one step)

Registering and planning are merged. Creating a task writes, in one move:

- the working folder `tasks/{id}__{slug}/`;
- `task.md` — frontmatter (§6) plus the plan body;
- `notes.md` — empty, required;
- status `open`.

There is no `not-planned` and no separate "plan" step: a task always has a plan from birth.
The initial plan may be a stub that is revisited while the task is `open` (the plan-gate
conversation); it freezes when the task enters `implementing`.

## 6. Task frontmatter

`task.md` begins with YAML frontmatter. It replaces the generated `_tasks.md` and
`_subtasks.md` views entirely.

```yaml
---
name: Add login
description: Adds a login endpoint with JWT issuance.
status: open
type: simple          # simple | supertask
deps: []              # list of task IDs; empty when none
parent: null          # supertask ID for a subtask; null for top-level
---
```

Fields: `name`, `description` (≤ 180 chars), `status`, `type` (`simple` | `supertask`),
`deps`, `parent`. The task **ID lives in the folder name** (`{id}__{slug}`), not duplicated in
frontmatter.

## 7. IDs

IDs are creation timestamps `YY-MM-DD-HHMM` (year, month, day, hour, minute — local time,
truncated to the minute). Lexicographic order = chronological order. On collision the next free
minute is used (carrying into hour/day/month/year). The agent assigns an ID by scanning the
existing `{id}__{slug}` folder names and picking the next free minute — no CLI, no ledger.

## 8. No generated views — scanning replaces them

`_tasks.md`, `_subtasks.md`, the render step, and the `doctor` integrity checks are removed.
There is nothing derived, so nothing drifts. The agent uses scan rules instead:

- **List work:** grep `status:` across `tasks/*/task.md` (and nested subtask folders).
- **Check dependencies:** read each dep ID from frontmatter, open each dep's `task.md`, confirm
  `status: done`.
- **Enumerate subtasks:** grep `parent: {id}` across task folders.
- **Assign an ID:** scan folder names for the next free minute (§7).

These are explicit rules in the workflow file, not tooling.

## 9. Plan immutability

The approved plan is the contract. Once the task enters `implementing`, `task.md` is frozen:

- The only mutable file in the task folder is `notes.md`.
- A user change incompatible with the plan is applied **and recorded** as a deviation in
  `notes.md`.
- An unimplementable plan stops the work; the user re-plans the whole task (status back to
  `open`), and the agent reports the task's dependents so the user can check the new plan still
  satisfies them.

While the task is `open`, `task.md` is mutable — that is the plan-gate iteration phase.

## 10. The task loop

### 10.1 Plan

1. Understand the task; state assumptions about scope, boundaries, edge cases, non-goals;
   iterate with the user until confirmed.
2. Gather context **index-first**: read `.context/_index.md` before any other context or
   codebase file; read only relevant context files, then only the codebase files still needed.
3. Classify `simple` vs `supertask` (§11) and size the task (§11.2).
4. Create the task (§5): folder + `task.md` (frontmatter + plan) + `notes.md`, status `open`.
5. Present the plan; iterate until the user approves (plan gate). Do not implement.

### 10.2 Implement (propagation folded in)

1. Check dependencies — all `done`; refuse and name any that are not.
2. Read context: `task.md`, then its Context-section files (context files first, then listed
   codebase files). For a subtask, also the supertask's `task.md`, `notes.md`, `staged.md`.
3. Set status `implementing` (this is the plan-gate record).
4. Implement the steps in order, staying in scope. After each step, verify its resulting state
   and **immediately write a `progression` note to `notes.md` on disk** before the next step.
5. **Propagate context** as part of this stage (see §12): gather from `notes.md` tags and the
   actual code changes — never conversation memory — and write back to the context files (or the
   supertask's `staged.md` for a subtask).
6. Record notes by tag as you go: `deviations`, `gotchas`, `decisions`, `api`, `conventions`,
   `progression`, `context-updates`.
7. Run the Validations; agent-doable ones yourself, human-only ones flagged for the user.
8. Present the implementation **and** the propagated context; stop and ask for approval. Do not
   change status in the same turn as presenting. Only on explicit approval (a later message):
   status `done`.

### 10.3 Cancellation

On abandonment: set status `cancelled`, stop, and scan all task frontmatter for tasks that
depend on it. Report them — they never unblock — and let the user decide for each: cancel it
too, re-plan it without the dependency, or replace the dependency with a new task. Never cancel
dependents automatically.

### 10.4 Resuming

Read `notes.md` (`progression` tag) and, if git is available, `git diff`/`git status` to
reconcile; continue from the recorded step, re-verifying its resulting state first.

## 11. Simple vs supertask

### 11.1 Classification

Classification is about complexity, not plan-file size. Six yes/no questions; a **Yes** on 1–3
is a hard signal for a supertask, a **Yes** only on 4–6 is a soft signal (user decides). The
user always has the final say and may override, recording why.

| # | Question | Yes → |
|---|---|---|
| 1 | Touches 2+ modules/layers defined in `.context/`? | strong signal for supertask |
| 2 | Requires design decisions that cannot be listed up front in one plan? | strong signal for supertask |
| 3 | Cannot be split into steps that each pass validation on their own? | strong signal for supertask |
| 4 | Touches a public API, persistence/migration, security, or wire format? | leans supertask / split proposal |
| 5 | > 200 lines net, > 5 files, or > 5 independent design decisions? | split proposal (user decides) |
| 6 | Verification would plausibly need more than one fix round? | leans supertask / split proposal |

### 11.2 Sizing

A task should fit one honest review.

**Guideline:** each task's implementation and validation should fit into one 64k session. This is
a guideline, not a hard rule — a rule of thumb for when to propose a split.

While planning, estimate the stages still ahead — implementation, validation, and context
propagation — not the plan itself: the plan is being written now, so there is nothing to estimate
about it.

Propose a split if any of: > 200 lines net (tests/fixtures counted); > 5 files; > 5 independent
design decisions; a change touching a public API, persistence/migration, security, or wire format;
a verification pass needing more than one fix round. The estimate must name the concrete files the
change lands in. A split must leave every subtask able to pass its own validations — verification
loops must not stack.

### 11.3 Supertasks

- The supertask's `task.md` carries a **descriptive** subtask overview (plan content, reviewed
  at the plan gate). The actual subtask registry is the `parent` frontmatter field — there is no
  `_subtasks.md`.
- Each subtask is planned and implemented one at a time (the user may ask to plan several in
  advance). Subtask plan files exist only when the user asks to plan that subtask.
- The supertask enters `implementing` when its first subtask does.
- Subtask context is staged in the supertask's `staged.md` (created on first subtask
  propagation), never written directly to `.context/`.
- **Final propagation:** when all subtasks are `done`, the `staged.md` content is distributed
  into the context files; the supertask goes `done` only after the user approves.

## 12. Context propagation

Propagation is part of the implementation stage and is approved at the implementation gate.

- **Sources of truth:** the task's `notes.md` (especially `context-updates`, `api`, `decisions`,
  `conventions`) and the actual code changes (Files touched / `git diff`). **Never conversation
  memory.**
- **Kind dispatch:** a subtask's context goes to the supertask's `staged.md` only — never to
  `.context/`. A simple task's context goes to the `.context/` files. Confirm the kind before
  writing; if a subtask's context was already written into `.context/`, record the deviation and
  route it through the supertask's final propagation.
- **Context describes current state, not history:** never mention task IDs, names, or files
  inside `.context/` files.
- Read `.context/_index.md` first, then relevant files; update existing files, create new ones
  with descriptive names, mark obsolete files not valid, refresh the index.
- Keep every context file's `## Resume` block accurate (§14) and mirror its `Covers` line into
  the `_index.md` `Description` column.

## 13. File layout

```
project/
├── AGENTS.md                  # LAAW marker section (workflow pointer)
├── .context/                  # committed docs — user may gitignore if they wish
│   ├── _index.md              # context index (table: Name | Description | Status)
│   ├── {name}.md              # context files, descriptive names, Resume block (§14)
│   └── decisions/             # rationale records (§15)
│       └── NNNN-{slug}.md
└── .laaw/                     # ENTIRELY git-ignored — agent-local workspace
    ├── workflow/workflow.md   # synced copy of the workflow (source of truth: workflow/)
    ├── config.json            # central-repo pointer (written by setup)
    ├── tasks/                 # {id}__{slug}/ folders
    │   └── {id}__{slug}/
    │       ├── task.md        # frontmatter (§6) + plan body
    │       ├── notes.md       # tagged notes; required, initially empty
    │       ├── staged.md      # supertasks only: staging for subtask context
    │       └── {id}__{slug}/  # subtask folders, nested inside the parent's
    └── notes/                 # ephemeral agent workspace/memory — local only (§16)
```

- **`.laaw/` is one gitignore entry** — workflow copy, tasks, config, and notes are all
  machine-local agent state.
- **`.context/` is committed by default** (it is project documentation); the user may gitignore
  it if they do not want to share it.
- The single source of truth for the workflow remains `workflow/workflow.md`; `.laaw/workflow/
  workflow.md` is a synced copy.

## 14. Context files

Every `.context/` file starts with a mandatory `## Resume` block — the triage surface:

```
## Resume
- Covers: <one line — what this file describes>
- Entry points: <files / commands / modules a reader starts from>
- State: <one line — what is true now; the triage fact>
```

- 3 required bullets; optional bullets allowed up to 8 lines total including the header.
- Every edit keeps the Resume accurate; the `_index.md` `Description` column mirrors the
  `Covers` line.
- `## Resume` is the only mandatory section and always comes first; body sections are free
  descriptive `##` names.
- Style: short one-fact bullets; tables for enumerations.
- Content: current state only — module boundaries, entry points, conventions, protocols, API
  surface, cross-file pointers. Never task IDs/names/files, history, plans, or one-off decisions
  not yet reflected in state.
- Keep small; split when the agent judges it helps (the user decides) and report word counts;
  the entry point links one-way to its children.

## 15. Decisions folder

`.context/decisions/` holds rationale records — the "why" that the state wiki deliberately
excludes.

- One record per decision: `NNNN-{slug}.md` (sequential, zero-padded; sorts cleanly).
- Contents: date, the decision, the rationale, alternatives considered, and status
  (`accepted` / `superseded-by NNNN`).
- Decision records **may** reference tasks and are dated — they are history, unlike context
  files.
- **Boundary rule:** files directly under `.context/` are the state wiki (current state,
  task-agnostic, no history); `.context/decisions/` is the rationale log (dated, task refs
  allowed). The workflow must state this boundary explicitly.
- `_index.md` indexes the wiki files and points at `decisions/` once, without listing individual
  records.

## 16. Notes folder

`.laaw/notes/` is the agent's ephemeral workspace and memory — things to remember later,
loose observations, gotchas, open questions, conventions-in-flux.

- Local only: git-ignored (via the `.laaw/` entry) and never synced.
- **Lifecycle — staging area:** at propagation, the agent promotes whatever has hardened into
  `.context/` (state) or `.context/decisions/` (rationale) and drops the rest. This gives the
  scratch folder a clear purpose instead of becoming a junk drawer, and explains why notes need
  no sync: their durable residue already lives in `.context/`.

## 17. Sync protocol

- **Tasks** ↔ central repo: `.laaw/tasks/` is pushed/pulled to a central repo pointed at by
  `.laaw/config.json`. This is the only shared task state; one project's tasks are identical on
  every machine that pulls them.
- **`.context/`** is shared via git (committed), so fresh agent sessions or other people start
  with the right context.
- **Notes** are local only.
- The CLI never runs `git init`, never adds remotes, never `git push`. A commit on push happens
  only when the central repo is already a git repository and staging is dirty.
- With the CLI no longer auto-pushing on status change, the central repo can lag until someone
  syncs; the workflow may have the agent *offer* to sync when a task hits `done`, but sync
  stays user-initiated.

## 18. Setup

`laaw setup <project>` (optional convenience) scaffolds the project:

- creates `.laaw/` (`workflow/`, `tasks/`, `notes/`) and `.context/` (with `_index.md`);
- adds the single `.laaw/` entry to the project's `.gitignore`;
- maintains the LAAW marker section in the project's `AGENTS.md` (workflow pointer);
- writes the `.laaw/config.json` central-repo pointer;
- creates the central-repo project folder.

Every step is also doable by hand (the workflow needs no CLI); `setup` just automates it.

## 19. CLI scope in v2

The CLI is optional and shrinks to:

| Command | Purpose |
|---|---|
| `setup [project]` | scaffold a project (§18) |
| `sync workflow [path]` | copy the workflow files into `<path>/.laaw/workflow/` |
| `sync skills <path>` | copy the skill folders into `<path>` |
| `sync tasks push` / `pull [--force]` | sync `.laaw/tasks/` with the central repo |

**Removed from v1:** `task add|edit|delete|status`, `tasks render`, `tasks list`, `doctor`, and
the ledger machinery behind them (`records/`, `TaskStore`, status-transition enforcement). Task
state lives in frontmatter and is edited by the agent directly; status moves are governed by the
workflow rules and the human gates, not by a transition table in code.

## 20. Trivial lane

The off-ledger fast lane for small fixes. It still plans — planning steers the model — but
writes no files and leaves no trace.

- **Entry:** the change passes the checklist (no public API/persistence/security/wire format;
  one module; no open design decision; ≤ 30 net lines across ≤ 3 files; reversible; validations
  green without a fix round). Any failed item or fired disqualifier hands off to the plan loop.
- **Default flow:** the user says "do X" → the agent runs the checklist, names the result,
  states the plan **in chat only** (no writes) → **waits for the user's confirmation** →
  implements → validates → propagates only if project state changed (reported, not gated) →
  report.
- **Fast path:** if the user's first message already says "plan and implement X", the agent
  states the plan and proceeds immediately, without waiting.
- **Never:** a ledger record, a task folder, a status, or a plan file.
- Context is written only when project state changed, following the propagation rules (§12);
  otherwise the agent reports "nothing to propagate".

## 21. Changes from v1

| Area | v1 | v2 |
|---|---|---|
| Runtime dependency | CLI for task state | agent + harness; CLI optional (setup/sync) |
| Statuses | `not-planned`, `planning`, `in-progress`, `propagating-context`, `done`, `cancelled` | `open`, `implementing`, `done`, `cancelled` |
| Gates | plan, implementation, propagated context (three) | plan, implementation+context (two) |
| Task index | generated `_tasks.md` / `_subtasks.md` | frontmatter in `task.md`; scanning replaces views |
| Register vs plan | separate (record, then folder) | merged — one step creates folder + plan |
| Task state store | `records/<id>.json` ledger + `TaskStore` | frontmatter in `task.md`; agent edits directly |
| Context location | `.laaw/context/` (committed) | `.context/` at repo root (committed; user may ignore) |
| Decisions | propagated into context files | `.context/decisions/` rationale records |
| Project notes | none | `.laaw/notes/` ephemeral, local, promoted at propagation |
| `.laaw/` git policy | tasks + workflow ignored, context committed | entirely ignored (one entry) |
| Propagation | separate stage + gate | part of implementation, one gate |
| CLI commands | `task`, `tasks`, `sync`, `setup`, `doctor` | `setup`, `sync` only |

## 22. Open questions / future work

- Exact wording of the v2 `workflow.md` and the revised skills (this spec is the contract; the
  prose follows).
- Whether `setup` should scan task frontmatter (e.g. to report task counts or validate
  parseability) — optional.
- Migration path for an existing v1 project: converting `records/*.json` + `_tasks.md` into
  frontmatter `task.md` files, and moving `.laaw/context/` to `.context/`.
- Whether the trivial-lane checklist thresholds (≤ 30 lines, ≤ 3 files) stay as-is in v2.