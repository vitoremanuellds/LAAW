# Workflow design

## Resume
- Covers: summary of `workflow.md`'s mechanisms — flat record-model ledger (`records/` folder, timestamp IDs), generated views, task loop, statuses, context-file structure, sizing.
- Entry points: `workflow/workflow.md` (source of truth; always read in full), the Loops and Rules sections within it.
- State: current — flat `records/` ledger with `YY-MM-DD-HHMM` IDs; record model (register = record only, plan = working folder); judgment-based splitting; includes the Resume-block context spec, the hardened preconditions, and the off-ledger fast lane.

Summary of the mechanisms in `workflow.md` (source of truth; always read in full). LAAW organizes agent work as a per-task loop with human gates.

## Principles

1. **Plan before code.** Every task gets a plan file; a human approves it before implementation starts.
2. **Human gates.** The human approves the plan, the implementation, and the propagated context. Gates are never skipped.
3. **Notes are recorded by tag.** The task folder's `notes.md` holds tagged notes: deviations, gotchas, decisions, api, conventions, progression, context-updates.
4. **Context propagates.** After implementation, what the task created is written back into `.laaw/context/`.
5. **Files stay small.** No hard word limit: when the agent judges splitting would help, it proposes a split and reports word counts; the user decides. The entry point links one-way to its children. Does not apply to project code; `workflow/workflow.md` is exempt (always read in full).

## Task structure

- The ledger is a flat `.laaw/tasks/records/` folder of one `<id>.json` record per task — top-level and subtask alike: ID (a `YY-MM-DD-HHMM` creation timestamp assigned by `laaw task add` — local time truncated to the minute; collisions advance one minute with carry; never computed by hand), status, name, description (≤180 chars), type (`simple` or `supertask`), dependencies, parent (subtask's supertask ID; `null` for top-level — always read from the field, never inferred from folder layout). Lexicographic ID order = chronological.
- **Register vs plan.** Register (`laaw task add`) writes only the `records/<id>.json` record — no working folder. Plan creates the `{id}__{slug}/` working folder (double underscore) + `notes.md` (+ `_subtasks.md` for a supertask). Subtask registration requires the parent to be planned first; subtask working folders nest inside the parent's.
- `_tasks.md` and each planned supertask's `_subtasks.md` are generated views of the ledger — never hand-edited; heading-per-task markdown (`## {id} · {name}` + bold-label field lines; `none` for empty dependencies; entries sorted by ID). Edits go through `laaw task add|edit|delete|status`; `laaw tasks render` regenerates the views from `records/*.json`; `laaw tasks list [id] [--all]` prints the task tree to stdout — live work only by default, `--all` for the full set, while the views themselves stay the complete ledger.
- Every working folder has `notes.md` (created at planning, initially empty), plus `task.md` once planned and overflow files (`task_{name}.md`, `notes_{N}.md`) when splitting would help (agent proposes, user decides).
- Supertasks additionally have `_subtasks.md` (generated subtask table), `staged.md` (staging for subtask context, created on first subtask propagation), and subtask working folders. Subtask context is staged, not written to context directly.

## Statuses

Six statuses: `not-planned`, `planning`, `in-progress`, `propagating-context`, `done`, `cancelled`. The CLI enforces the ladder (`constants.ALLOWED_TRANSITIONS`) rather than merely describing it — a task may only move along these edges:

- `not-planned` → `planning`, `cancelled`
- `planning` → `in-progress`, `cancelled`
- `in-progress` → `planning`, `propagating-context`, `cancelled`
- `propagating-context` → `planning`, `in-progress`, `done`, `cancelled`
- `done` and `cancelled` are terminal.

Two consequences: `done` is unreachable from `in-progress`, so propagation can never be skipped; and `not-planned` has no incoming edge — it is minted by `task add`, never a target of a status change, so an abandoned registration is cancelled or deleted rather than un-planned. Entering `in-progress` requires every dependency to be `done`; a dependency whose record no longer exists counts as not done.

## The loop

1. **PLAN** — register the task (`laaw task add` — record only), plan it (create the working folder + `notes.md`), write the plan in `task.md`, status `planning` (via `laaw task status`); iterate with the user until the plan is approved. Approved plans are immutable — after approval, only `notes.md` (and the supertask's `_subtasks.md`, and only through the CLI) is mutable. If a plan turns out unimplementable, the user re-plans the whole task (status back to `planning`).
2. **IMPLEMENT** — check dependencies are `done` (refuse otherwise); implement the steps in order; write a `progression` note in `notes.md` after each step, to disk before the next step. Deviations go under `deviations`. Cancellation: `laaw task status <id> cancelled`, stop, report dependent tasks (they never unblock; the user decides for each: cancel, re-plan without the dependency, or replace it). Resuming: read `progression` notes + `git diff` and continue.
3. **PROPAGATE CONTEXT** — gather from `notes.md` (context-updates, api, decisions, conventions) and the actual code changes — **the only sources of truth; never conversation memory**. Reads the context index first. Writes back with an unmissable kind dispatch: subtask → the supertask's `staged.md` only (never to `.laaw/context/`); simple task → the context files. A prevention check confirms the kind before writing; a recovery procedure routes any subtask context already written into context files through final propagation. Present to the user; only explicit approval sets status `done` (via `laaw task status` — which auto-pushes the ledger when a central-repo pointer exists).

The PLAN step also carries two hard preconditions: **index-first** — read `.laaw/context/_index.md` before any other context or codebase file — and **template reading** — read the skill's `task-template.md` before writing the plan.

Off-ledger: a change passing the `trivial-change` skill's checklist bypasses the loop entirely — no record, no task folder, no plan file, no gates; the plan is stated in conversation and context is written only when project state changed. Any fired disqualifier, or a change that grows mid-flight, hands off to the loop.

## Context files structure

Every `.laaw/context/` file starts with a mandatory `## Resume` block — 3 required bullets (`Covers` / `Entry points` / `State`), up to 5 optional, 8 lines max including the header. It is the triage surface: reading only it tells an agent whether to open the file. `## Resume` is the only mandatory section and always comes first; body sections are free descriptive names. Style: short one-fact bullets, tables for enumerations. Content: current state only (module boundaries, entry points, conventions, protocols, API surface, cross-file pointers) — never task IDs/names/files, history, plans, or one-off decisions not yet reflected in state. No hard word cap: the agent proposes splits when it judges them helpful and reports counts; the user decides. On every edit: keep the Resume accurate and mirror its `Covers` line into the `_index.md` `Description` column.

## Simple vs supertask

Classification is about complexity, not plan-file size. The `plan-task` skill runs 6 yes/no classification questions and *recommends* a type; the user decides. A yes on any of questions 1–3 (2+ modules, unlistable design decisions, steps that can't each pass validation) is a hard signal for supertask; yes on 4–6 (public API/persistence/security/wire format, >200 lines / >5 files / >5 decisions, >1 fix round) is a soft signal.

## Sizing

A task is sized to fit one 64k session: plan (8–15k) + implement (20–35k) + propagate (5–10k) + gate buffer (5–8k) ≈ 38–68k total. If the estimate exceeds budget, a split proposal is presented; the user decides at the plan gate. A split must leave every subtask able to pass its own validations.
