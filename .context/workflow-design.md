# Workflow design

## Resume
- Covers: summary of `workflow.md`'s mechanisms — frontmatter task plans, four statuses, two human gates, scanning instead of generated views, propagation inside implement, supertask staging.
- Entry points: `workflow/workflow.md` (source of truth; always read in full), the Task lifecycle and Planning sections within it.
- State: current — the task plan's frontmatter is the single source of truth; IDs come from scanning folder names; the workflow owns state/rules/format and the skills own procedures (`.context/decisions/0001`).

Summary of the mechanisms in `workflow.md` (source of truth; always read in full). LAAW organizes agent work as a per-task loop with human gates.

## Principles

1. **Plan before code.** Every task gets a plan from birth; a human approves it before implementation starts.
2. **Two human gates.** The plan gate approves the plan; the implementation gate approves the implementation and the propagated context together. Gates are never skipped and pass only on explicit user approval in a later message.
3. **Notes are recorded by tag.** The task folder's `notes.md` holds tagged notes: deviations, gotchas, decisions, api, conventions, progression, context-updates.
4. **Context propagates.** Propagation is part of the implement stage: what the work created is written back into `.context/` (or staged for a supertask).
5. **Files stay small.** No hard word limit: when the agent judges splitting would help, it proposes a split and reports word counts; the user decides. `workflow/workflow.md` is exempt (always read in full).

## Task structure

- `.laaw/tasks/` is a folder of task folders named `{id}__{slug}` (double underscore); subtask folders nest inside the parent's folder.
- IDs are `YY-MM-DD-HHMM` creation timestamps, assigned by scanning the folder names — lexicographic order is chronological, never computed by hand.
- Each task folder has `task.md` (YAML frontmatter + plan body) and `notes.md`. Frontmatter is the single source of truth: `name`, `description`, `status`, `type` (`simple` or `supertask`), `deps`, `parent` (the supertask ID; `null` for top-level).
- Task state is edited by the agent directly in the frontmatter — there is no CLI command for status and no transition table in code; the human gates govern the moves.
- Supertasks additionally carry `staged.md` (staging for subtask context, created on first subtask propagation) and subtask folders. The supertask's `task.md` carries a descriptive subtask overview; planning a supertask creates each subtask's folder with a plan — full when the design is settled, a stub otherwise, finalized at the subtask's own plan gate.
- A task plan can split into overflow files (`task_{name}.md`, `notes_{N}.md`) when the agent proposes a split and the user agrees.

## Statuses

Four statuses: `open` (planned, not started), `implementing` (approved, being implemented and propagated), `done` (approved — terminal), `cancelled` (abandoned — terminal). A dependency is satisfied only when its status is `done`; a dependency that no longer exists counts as not done. `cancelled` exists so a task abandoned before or during planning never blocks its dependents' accounting.

## The loop

1. **PLAN** — create the task folder and write `task.md` (frontmatter + plan) + `notes.md`; status `open`. Two hard preconditions: **index-first** — read `.context/_index.md` before any other context or codebase file — and **template reading** — read the skill's `task-template.md` before writing the plan. Iterate with the user until the plan is approved (the plan gate, which leaves no status footprint while the task stays `open`). Once the task enters `implementing` the plan freezes: only `notes.md` changes. An unimplementable plan returns the task to `open` and the whole task is re-planned.
2. **IMPLEMENT** — check dependencies are `done` (refuse otherwise, naming them); set `implementing`; implement the Steps in order, verifying each step's stated result and writing a `progression` note to disk after each; deviations go under `deviations`. Propagate context as part of this stage (see below). Run Validations — agent-doable ones itself, human-only ones flagged. Present the implementation and the propagated context together; only explicit approval sets `done`.
3. Cancellation at any point: mark `cancelled`, stop, report dependent tasks (they never unblock); the user decides for each: cancel, re-plan without the dependency, or replace it. Resuming: read `progression` notes + `git diff` and continue.

## Context propagation

- Sources of truth: the task's `notes.md` and the actual code changes — never conversation memory. Current state only; never task IDs, names, or files in context files.
- Kind dispatch: a subtask's context goes to the supertask's `staged.md` only — never directly to `.context/`; a simple task's context goes to the context files. At final propagation (all subtasks `done`) `staged.md` is distributed into the context files.
- Reads `.context/_index.md` first; updates existing files, creates new ones with descriptive names, refreshes the index.
- Every context file starts with a mandatory `## Resume` block — 3 required bullets (`Covers` / `Entry points` / `State`), 8 lines max including the header — the triage surface. Body sections are free descriptive names; on every edit the Resume stays accurate and its `Covers` line is mirrored into `_index.md`.

## Simple vs supertask

Classification is about complexity, not plan-file size. The `plan` skill runs 6 yes/no classification questions and *recommends* a type; the user decides. A yes on any of questions 1–3 (2+ modules, unlistable design decisions, steps that can't each pass validation) is a hard signal for supertask; yes on 4–6 (public API/persistence/security/wire format, >200 lines / >5 files / >5 decisions, >1 fix round) is a soft signal.

## Sizing

A task is sized to fit one 64k session. The estimate covers implementation, validations, and propagation only — the plan is human-validated and needs no token budget. 64k is a guideline, not a hard cap; an over-budget estimate produces a split proposal at the plan gate, and the user decides. A split must leave every subtask able to pass its own validations.

## Trivial lane

`quick-fix` handles changes that pass the eligibility checklist (small, reversible, single-module; ≤30 net lines across ≤3 files; no public API/persistence/security/wire-format concerns): a conversational plan shaped like the template, no task folder, no plan file, no gates; context is written only when project state changed. Any fired disqualifier, or a change that grows mid-flight, hands off to the loop.

## Decisions

Significant rationale lives in `.context/decisions/NNNN-{slug}.md`; `_index.md` points there.