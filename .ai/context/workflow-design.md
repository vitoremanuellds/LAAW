# Workflow design

Summary of the mechanisms in `workflow.md` (source of truth; always read in full). LAAW organizes agent work as a per-task loop with human gates.

## Principles

1. **Plan before code.** Every task gets a plan file; a human approves it before implementation starts.
2. **Human gates.** The human approves the plan, the implementation, and the propagated context. Gates are never skipped.
3. **Notes are recorded by tag.** The task folder's `notes.md` holds tagged notes: deviations, gotchas, decisions, api, conventions, progression, context-updates.
4. **Context propagates.** After implementation, what the task created is written back into `.ai/context/`.
5. **Files stay small.** Any file inside `.ai/` over 1000 words is split; the entry point links one-way to its children. Does not apply to project code or to `workflow.md` itself.

## Task structure

- Top-level tasks are rows in `.ai/tasks/_tasks.md`: ID (sequential), status, name, description (≤180 chars), type (`simple` or `supertask`), dependencies.
- Every task has a folder: `task.md` (the plan), `notes.md` (always, initially empty), and overflow files (`task_{name}.md`, `notes_{N}.md`) when a file outgrows 1000 words.
- Supertasks additionally have `subtasks.md` (subtask table), `staged.md` (staging for subtask context, created on first subtask propagation), and subtask folders. Subtask context is staged, not written to context directly.

## Statuses

`not-planned` → `planning` → `in-progress` → `propagating-context` → `done`; plus `cancelled` (terminal, like `done`). A dependency is satisfied only when `done`.

## The loop

1. **PLAN** — register the task (row in `_tasks.md`), create the folder, status `planning`; iterate with the user until the plan is approved. Approved plans are immutable — after approval, only `notes.md` (and `subtasks.md` for supertasks) is mutable. If a plan turns out unimplementable, the user re-plans the whole task (status back to `planning`).
2. **IMPLEMENT** — check dependencies are `done` (refuse otherwise); implement the steps in order; write a `progression` note in `notes.md` after each step, to disk before the next step. Deviations go under `deviations`. Cancellation: mark `cancelled`, stop, report dependent tasks (they never unblock; the user decides for each: cancel, re-plan without the dependency, or replace it). Resuming: read `progression` notes + `git diff` and continue.
3. **PROPAGATE CONTEXT** — gather from `notes.md` (context-updates, api, decisions, conventions) and the code changes; write into the supertask's `staged.md` (subtask) or the context files (simple task); present to the user; only explicit approval sets status `done`.

## Simple vs supertask

Classification is about complexity, not plan-file size. The `plan-task` skill runs 6 yes/no classification questions and *recommends* a type; the user decides. A yes on any of questions 1–3 (2+ modules, unlistable design decisions, steps that can't each pass validation) is a hard signal for supertask; yes on 4–6 (public API/persistence/security/wire format, >200 lines / >5 files / >5 decisions, >1 fix round) is a soft signal.

## Sizing

A task is sized to fit one 64k session: plan (8–15k) + implement (20–35k) + propagate (5–10k) + gate buffer (5–8k) ≈ 38–68k total. If the estimate exceeds budget, a split proposal is presented; the user decides at the plan gate. A split must leave every subtask able to pass its own validations.
