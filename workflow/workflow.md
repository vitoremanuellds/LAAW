# LAAW Workflow

Read this file at the start of every session. It is the reference for how the agent works in this project.

LAAW (Local AI Agent Workflow) structures an AI agent's work on a codebase into small, reviewable, human-gated steps, targeting small models (9b–35b) with a ~64k token context window. It is a workflow for a user to work with the agent — not a project-management solution. Tasks are done sequentially by a single agent.

**The workflow needs no tools.** It runs on the agent + harness alone, plus the skills and this workflow file. Every step is expressible as agent file operations and text scanning. The CLI (`laaw`) is an optional convenience for `setup` and `sync` only — never a requirement. When you want it, invoke it as `laaw` (from `PATH`, a checkout's `bin/` script — `laaw` on Linux, `laaw.ps1` on Windows — or `PYTHONPATH=cli python3 -m laaw` from the checkout).

## Principles

1. **Plan before code.** Every task gets a plan file; a human approves it before any implementation starts.
2. **Human gates.** Two gates, never skipped: review the plan, then review the implementation (which includes the propagated context). A gate passes only on the user's explicit approval, given in a later message.
3. **Notes are recorded by tag.** The task folder's `notes.md` holds tagged notes: deviations, gotchas, decisions, api, conventions, progression, context-updates.
4. **Context propagates.** After implementation, the information the task created is written back into the context files. Propagation is part of the implementation stage, approved at the same gate as the implementation.
5. **The workflow needs no tools.** Every step is expressible as agent file operations and text scanning. The CLI only automates setup and sync.

## File layout

```
project/
├── AGENTS.md                  # LAAW marker section (workflow pointer)
├── .context/                  # committed docs — user may gitignore if they wish
│   ├── _index.md              # context index (table: Name | Description | Status)
│   ├── {name}.md              # context files, descriptive names, Resume block
│   └── decisions/             # rationale records
│       └── NNNN-{slug}.md
└── .laaw/                     # ENTIRELY git-ignored — agent-local workspace
    ├── workflow/workflow.md   # synced copy of the workflow (source of truth: workflow/)
    ├── config.json            # central-repo pointer (written by setup)
    ├── tasks/                 # {id}__{slug}/ folders
    │   └── {id}__{slug}/
    │       ├── task.md        # frontmatter + plan body
    │       ├── notes.md       # tagged notes; required, initially empty
    │       ├── staged.md      # supertasks only: staging for subtask context
    │       └── {id}__{slug}/  # subtask folders, nested inside the parent's
    └── notes/                 # ephemeral agent workspace/memory — local only
```

- **`.laaw/` is one gitignore entry** — workflow copy, tasks, config, and notes are all machine-local agent state.
- **`.context/` is committed by default** (it is project documentation); the user may gitignore it if they do not want to share it.
- The single source of truth for the workflow is `workflow/workflow.md`; `.laaw/workflow/workflow.md` is a synced copy.

## Task lifecycle

### Statuses

Four statuses, held in each task plan's frontmatter:

| Status | Meaning |
|---|---|
| `open` | the task exists with a plan; implementation has not started. The plan is being iterated with the user, or approved and awaiting the go-ahead. |
| `implementing` | the plan is approved and the user has asked for implementation; the agent is implementing and propagating. |
| `done` | implementation and context are approved. Terminal. |
| `cancelled` | the user abandoned the task. Terminal. |

A dependency is satisfied only when its status is `done`.

### State machine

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

- **create → `open`**: registering and planning are one step (see Register + plan).
- **`open` → `implementing`**: only on the user's explicit request to implement, and only when every dependency is `done`. This request is the durable record that the plan gate passed.
- **`implementing` → `done`**: only on the user's explicit approval of the implementation and the propagated context.
- **`open`/`implementing` → `cancelled`**: the user abandons the task. Terminal.
- **`implementing` → `open`**: the plan turns out unimplementable; the agent stops, records a deviation, and the user re-plans. The plan becomes mutable again.
- `done` and `cancelled` are terminal. Only the user may reopen a terminal task by editing its frontmatter directly.

### The two gates

- **Plan gate** — conversational, no status footprint. The agent presents the plan; the user approves it in a later message. While the task is `open`, `task.md` is mutable, so "approve" and "revise" both happen in `open`. The transition to `implementing` (on the user's request) is what records approval durably. If a resumed session is asked to implement a task with no approval on record, the agent asks the user to confirm the plan rather than assuming.
- **Implementation gate** — one approval covering the implementation **and** the propagated context. The agent presents both; the user approves in a later message; only then does the task go `done`. Requested changes keep the task `implementing` until approved.

Silence or an unrelated next instruction is never approval.

## Register + plan (one step)

Registering and planning are merged. Creating a task writes, in one move:

- the working folder `tasks/{id}__{slug}/`;
- `task.md` — frontmatter plus the plan body;
- `notes.md` — empty, required;
- status `open`.

There is no separate "plan" step: a task always has a plan from birth. The initial plan may be a stub that is revisited while the task is `open` (the plan-gate conversation); it freezes when the task enters `implementing`.

## Task frontmatter

`task.md` begins with YAML frontmatter. It replaces the generated index views entirely.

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

Fields: `name`, `description` (≤ 180 chars), `status`, `type` (`simple` | `supertask`), `deps`, `parent`. The task **ID lives in the folder name** (`{id}__{slug}`), not duplicated in frontmatter.

## IDs

IDs are creation timestamps `YY-MM-DD-HHMM` (year, month, day, hour, minute — local time, truncated to the minute). Lexicographic order = chronological order. On collision the next free minute is used (carrying into hour/day/month/year). The agent assigns an ID by scanning the existing `{id}__{slug}` folder names and picking the next free minute — no CLI, no ledger.

## Scanning replaces generated views

There are no generated index views (`_tasks.md`, `_subtasks.md`), no render step, and no `doctor` integrity checks — nothing is derived, so nothing drifts. The agent uses scan rules instead:

- **List work:** grep `status:` across `tasks/*/task.md` (and nested subtask folders).
- **Check dependencies:** read each dep ID from frontmatter, open each dep's `task.md`, confirm `status: done`.
- **Enumerate subtasks:** grep `parent: {id}` across task folders.
- **Assign an ID:** scan folder names for the next free minute.

These are explicit rules in this workflow file, not tooling.

## Plan immutability

The approved plan is the contract. Once the task enters `implementing`, `task.md` is frozen:

- The only mutable file in the task folder is `notes.md`.
- A user change incompatible with the plan is applied **and recorded** as a deviation in `notes.md`.
- An unimplementable plan stops the work; the user re-plans the whole task (status back to `open`), and the agent reports the task's dependents so the user can check the new plan still satisfies them.

While the task is `open`, `task.md` is mutable — that is the plan-gate iteration phase.

## The task loop (rules only)

The workflow carries the task loop's **rules**; the step-by-step procedures live in the skills
(`plan`, `implement`, `quick-fix`). The rules:

- **Plan** — iterate the plan with the user (assumptions, scope, boundaries, edge cases, non-goals)
  until confirmed; gather context index-first; classify `simple` vs `supertask` and size the task;
  then register (see Register + plan) and present the plan at the plan gate. Do not implement before
  approval. *Procedure: `plan` skill.*
- **Implement** — check deps (`done`), read context, set `implementing`, implement step-by-step
  staying in scope, recording a `progression` note after each step; propagate context as part of this
  stage (see Context propagation); run validations; present the implementation **and** the propagated
  context, then stop for approval. Status moves to `done` only on explicit approval. *Procedure:
  `implement` skill.*
- **Cancellation** — set `cancelled`, stop, scan for dependents, report them; never cancel dependents
  automatically; the user decides each. *Procedure: `implement` skill.*
- **Resuming** — reconcile from `notes.md` (`progression`) and `git diff`/`git status`; continue from
  the recorded step, re-verifying its state first. *Procedure: `implement` skill.*

## notes.md tags

Notes are recorded under these tags (one section per tag, as needed):

| Tag | What goes under it |
|---|---|
| `deviations` | Departures from the approved plan (what changed, why) |
| `gotchas` | Surprises, edge cases, non-obvious behaviors discovered during implementation |
| `decisions` | Design decisions made during implementation that were not in the plan |
| `api` | New or changed API surface (endpoints, function signatures, data shapes) |
| `conventions` | Patterns, naming, or style choices adopted that future tasks should follow |
| `progression` | Where the implementation stopped (which step, what state) — so a resumed session knows where to pick up |
| `context-updates` | What needs to be written into `.context/` during propagation (new modules, changed architecture, obsolete files) |

## Simple vs supertask

### Classification

Classification is about complexity, not plan-file size. Six yes/no questions; a **Yes** on 1–3 is a hard signal for a supertask, a **Yes** only on 4–6 is a soft signal (user decides). The user always has the final say and may override, recording why.

| # | Question | Yes → |
|---|---|---|
| 1 | Touches 2+ modules/layers defined in `.context/`? | strong signal for supertask |
| 2 | Requires design decisions that cannot be listed up front in one plan? | strong signal for supertask |
| 3 | Cannot be split into steps that each pass validation on their own? | strong signal for supertask |
| 4 | Touches a public API, persistence/migration, security, or wire format? | leans supertask / split proposal |
| 5 | > 200 lines net, > 5 files, or > 5 independent design decisions? | split proposal (user decides) |
| 6 | Verification would plausibly need more than one fix round? | leans supertask / split proposal |

A **Yes** on 1, 2, or 3 is a hard signal — recommend a supertask and name the fired question. A **Yes** only on 4–6 is a soft signal — present the reasoning and let the user decide at the plan gate. All **No** → a simple task.

### Sizing

A task should fit one honest review.

**Guideline:** each task's implementation and validation should fit into one 64k session. This is a guideline, not a hard rule — a rule of thumb for when to propose a split.

While planning, estimate the stages still ahead — implementation, validation, and context propagation — not the plan itself: the plan is being written now, so there is nothing to estimate about it.

Propose a split if any of: > 200 lines net (tests/fixtures counted); > 5 files; > 5 independent design decisions; a change touching a public API, persistence/migration, security, or wire format; a verification pass needing more than one fix round. The estimate must name the concrete files the change lands in — an estimate without file names is not an estimate. A split must leave every subtask able to pass its own validations — verification loops must not stack.

### Supertasks

- The supertask's `task.md` carries a **descriptive** subtask overview (plan content, reviewed at the plan gate). The actual subtask registry is the `parent` frontmatter field — there is no `_subtasks.md`.
- Each subtask is planned and implemented one at a time (the user may ask to plan several in advance). Subtask plan files exist only when the user asks to plan that subtask.
- The supertask enters `implementing` when its first subtask does.
- Subtask context is staged in the supertask's `staged.md` (created on first subtask propagation), never written directly to `.context/`.
- **Final propagation:** when all subtasks are `done`, the `staged.md` content is distributed into the context files; the supertask goes `done` only after the user approves.

## Context propagation (rules)

Propagation is part of the implementation stage and is approved at the implementation gate. The
**algorithm** (gathering and writing) lives in the `implement` skill; the workflow carries the rules
and the format:

- **Sources of truth:** the task's `notes.md` (especially `context-updates`, `api`, `decisions`,
  `conventions`) and the actual code changes (Files touched / `git diff`). **Never conversation
  memory.**
- **Kind dispatch:** a subtask's context goes to the supertask's `staged.md` only — never to
  `.context/`. A simple task's context goes to the `.context/` files. If a subtask's context was
  already written into `.context/`, record the deviation and route it through the supertask's final
  propagation.
- **Context describes current state, not history:** never mention task IDs, names, or files inside
  `.context/` files.
- **Format:** the target format is the context-file format below (Resume block, `_index.md` index,
  decisions folder); propagation updates those files to current state.
- The supertask's **final propagation** (distribute `staged.md` when all subtasks are `done`) is a
  `implement` variant run when closing a supertask.

## Context files (`.context/`)

The project's wiki: architecture, mission, tech stack, modules, conventions. Descriptive filenames, no IDs. Every file starts with a mandatory `## Resume` block — the triage surface:

```
## Resume
- Covers: <one line — what this file describes>
- Entry points: <files / commands / modules a reader starts from>
- State: <one line — what is true now; the triage fact>
```

- 3 required bullets; optional bullets allowed up to 8 lines total including the header.
- Every edit keeps the Resume accurate; the `_index.md` `Description` column mirrors the `Covers` line.
- `## Resume` is the only mandatory section and always comes first; body sections are free descriptive `##` names.
- Style: short one-fact bullets; tables for enumerations.
- Content: current state only — module boundaries, entry points, conventions, protocols, API surface, cross-file pointers. Never task IDs/names/files, history, plans, or one-off decisions not yet reflected in state.
- Keep small; split when the agent judges it helps (the user decides) and report word counts; the entry point links one-way to its children.

`.context/_index.md` is a table (Name | Description | Status); the agent reads the index first, then only the relevant files.

### Decisions folder

`.context/decisions/` holds rationale records — the "why" that the state wiki deliberately excludes.

- One record per decision: `NNNN-{slug}.md` (sequential, zero-padded; sorts cleanly).
- Contents: date, the decision, the rationale, alternatives considered, and status (`accepted` / `superseded-by NNNN`).
- Decision records **may** reference tasks and are dated — they are history, unlike context files.
- **Boundary rule:** files directly under `.context/` are the state wiki (current state, task-agnostic, no history); `.context/decisions/` is the rationale log (dated, task refs allowed).
- `_index.md` indexes the wiki files and points at `decisions/` once, without listing individual records.

## Notes folder (`.laaw/notes/`)

`.laaw/notes/` is the agent's ephemeral workspace and memory — things to remember later, loose observations, gotchas, open questions, conventions-in-flux.

- Local only: git-ignored (via the `.laaw/` entry) and never synced.
- **Lifecycle — staging area:** at propagation, the agent promotes whatever has hardened into `.context/` (state) or `.context/decisions/` (rationale) and drops the rest. This gives the scratch folder a clear purpose and explains why notes need no sync: their durable residue already lives in `.context/`.

## Sync protocol

- **Tasks** ↔ central repo: `.laaw/tasks/` is pushed/pulled to a central repo pointed at by `.laaw/config.json`. This is the only shared task state; one project's tasks are identical on every machine that pulls them.
- **`.context/`** is shared via git (committed), so fresh agent sessions or other people start with the right context.
- **Notes** are local only.
- The CLI never runs `git init`, never adds remotes, never `git push`. Sync stays user-initiated; the agent may *offer* to sync when a task hits `done`, but sync is never automatic.

## Setup

`laaw setup <project>` (optional convenience) scaffolds the project:

- creates `.laaw/` (`workflow/`, `tasks/`, `notes/`) and `.context/` (with `_index.md`);
- adds the single `.laaw/` entry to the project's `.gitignore`;
- maintains the LAAW marker section in the project's `AGENTS.md` (workflow pointer);
- writes the `.laaw/config.json` central-repo pointer;
- creates the central-repo project folder.

Every step is also doable by hand (the workflow needs no CLI); `setup` just automates it.

## CLI scope

The CLI is optional and shrinks to:

| Command | Purpose |
|---|---|
| `setup [project]` | scaffold a project |
| `sync workflow [path]` | copy the workflow files into `<path>/.laaw/workflow/` |
| `sync skills <path>` | copy the skill folders into `<path>` |
| `sync tasks push` / `pull [--force]` | sync `.laaw/tasks/` with the central repo |

The CLI does not manage task state — there is no `task`, `tasks`, or `doctor` command. Task state lives in frontmatter and is edited by the agent directly; status moves are governed by the workflow rules and the human gates, not by a transition table in code.

## Trivial lane

The fast lane for small fixes, kept outside the task system. It still plans — planning steers the model — but writes no files and leaves no trace. The **checklist and flow** live in the `quick-fix` skill; the workflow carries the rules:

- **Eligibility:** the change must stay small, reversible, single-module, and free of public API/persistence/security/wire-format concerns; any failed item or disqualifier hands off to the plan loop. (The checklist itself is in `quick-fix`.)
- **No trace:** never a task folder, a status, or a plan file.
- **Context:** written only when project state changed, following the propagation rules; otherwise reported as "nothing to propagate".

*Procedure: `quick-fix` skill.*

## Skills

The workflow owns state, rules, and format; the skills own procedures. Five skills:

- `plan` — the plan procedure: register+plan in one step (folder + `task.md` + `notes.md`), index-first reading, classification + sizing, present at the plan gate.
- `implement` — the implement procedure: check deps, read context, implement step-by-step with progression notes, record notes by tag, handle cancellation/resumption, run validations, and propagate context (the propagation algorithm lives here).
- `quick-fix` — the trivial-lane procedure: the eligibility checklist with hard disqualifiers, the plan stated in conversation, no task folder and no gates.
- `bootstrap` — for a new project: ground questions in the file tree + manifest, interview the user in batches, write high-level context to `.context/`.
- `gather-context` — build or refresh the `.context/` wiki by reading the project's code in batches.

(`propagate-context` is folded into `implement` — propagation is part of the implementation stage.)