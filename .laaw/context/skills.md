# Skills

## Resume
- Covers: the six LAAW skills — the off-ledger fast lane (trivial-change), core task-loop skills (plan-task, implement-task, propagate-context), and optional bootstrap/gather-context.
- Entry points: `skills/<name>/SKILL.md` (canonical), synced to `.agents/skills/`; each starts by reading `.laaw/workflow/workflow.md`.
- State: current — six skills, including the fast lane that bypasses the ledger; they describe the flat `records/` model (`YY-MM-DD-HHMM` IDs, `{id}__{slug}` folders); hardened preconditions in force (index-first, template reading, staged-vs-direct prevention/recovery, source-of-truth).

LAAW ships six skills under `skills/`, synced into a project with `laaw sync skills <path>` (or `laaw setup <path>`; e.g. `<project>/.agents/skills` or `~/.agents/skills`). Every skill starts by reading `.laaw/workflow/workflow.md` if not yet read this session. The loop and optional skills write only to `.laaw/` and stop at a human gate; the fast lane writes to `.laaw/context/` only when project state changed and stops at no gate. A skill folder can hold auxiliary files beyond `SKILL.md` (e.g. `plan-task/task-template.md`), read on demand when the skill fires.

Fast lane (off-ledger — bypasses the task loop):

## trivial-change

Used when a change is small enough to skip the ledger and the gates: a typo, a rename, a one-line fix, a doc touch-up.

- Runs a 6-item checklist and a 5-item disqualifier list, and **names the result in its reply**; any failed item or fired disqualifier hands off to `plan-task`.
- Off-ledger by design: no record, no task folder, no plan file, no gates — the plan is stated in conversation.
- Stays inside the stated files; a change that grows mid-flight (a fourth file, a fix round) stops and hands off rather than finishing in the lane.
- Writes to `.laaw/context/` only when project state changed, following `propagate-context`'s rules; otherwise it reports "nothing to propagate".
- Closes with a report: what changed, files touched, the verification run, and whether context was updated.

Core (part of the task loop):

## plan-task

Used when the user asks to plan a task or a subtask of an existing supertask.

- Iterates with the user on assumptions about scope, boundaries, edge cases, and non-goals.
- **Index-first is a hard precondition:** reads `.laaw/context/_index.md` before any other context or codebase file; classifies rows relevant / not relevant / unsure, then reads only relevant files and codebase.
- Reads the skill's `task-template.md` (same folder) before writing any `task.md`; steps are a contiguous 1–7.
- Registers with `laaw task add <name>` — no ID computation: the CLI assigns a `YY-MM-DD-HHMM` creation-timestamp ID (local time truncated to the minute; collisions advance one minute with carry) and writes only the `records/<id>.json` record (status `not-planned`, no working folder); planning creates the `{id}__{slug}/` folder + `notes.md` (+ `_subtasks.md` for supertasks) — then writes `task.md` and sets status to `planning` via `laaw task status`.
- Subtasks register via `laaw task add <name> --parent <supertask-id>` (record lands in the flat `records/` folder; parent must be planned first) and set status `planning` via `laaw task status`, which also sets the owning supertask `in-progress` — the only supertask touch allowed. Subtask plan files and `staged.md` are never created ahead of time.
- `task.md` follows the skill's `task-template.md` (same folder): fixed section order Title → Sizing (incl. Decisions, optional Behavior, grouped Validations, Files touched table), style rules (short one-fact lines, nested sub-bullets for elaboration, boundaries-only In scope, verifiable Behavior bullets, named files in Sizing), and kind markers for simple/subtask/supertask.
- Classifies simple vs supertask via 6 yes/no questions: yes on 1–3 (2+ modules, unlistable design decisions, steps not independently validatable) is a hard signal for supertask; yes only on 4–6 (public API/persistence/security/wire format, >200 lines / >5 files / >5 decisions, >1 fix round) is soft — present reasoning, user decides. The user may override.
- Sizing: per-stage budget (plan 8–15k, implement 20–35k, propagate 5–10k, gate buffer 5–8k, ≈38–68k total) written into the plan with concrete file names; split proposal at the plan gate if exceeded.
- Presents the plan and iterates until approved; never starts implementing.

## implement-task

Used when the user asks to implement an approved task or subtask.

- Refuses if any dependency is not `done`, naming the unsatisfied ones (dependencies live in each task's `records/<id>.json` record; the views are generated markdown).
- Read order: `task.md`, then the Context-section files (context files first, then listed codebase files); for subtasks also the supertask's `task.md`, `notes.md`, `staged.md`; only then additional codebase files.
- Sets status to `in-progress` via `laaw task status`, then implements the Steps in order; after each step it verifies the stated resulting state and immediately writes a `progression` note to `notes.md` on disk before the next step.
- Records notes by tag in `notes.md`: `deviations`, `gotchas`, `decisions`, `api`, `conventions`, `progression`, `context-updates`.
- The approved plan is immutable: incompatible user changes are deviations (recorded); an unimplementable plan stops work and the user re-plans the whole task.
- Cancellation: mark `cancelled`, stop, scan for dependents (they never unblock), and let the user decide for each.
- Runs Validations; agent-doable ones itself, human-only ones flagged for the user.
- Presents the result and stops — status changes only after explicit approval in a later message, then to `propagating-context`.
- Resuming a stopped implementation: read `progression` notes + `git diff` and continue from the recorded step.

## propagate-context

Used after an implementation is approved.

- **Unmissable kind dispatch + prevention check:** subtask → the supertask's `staged.md` only (never `.laaw/context/`); simple task → `.laaw/context/`; final propagation distributes `staged.md` into context files. A **recovery procedure** routes any subtask context already in context files through final propagation.
- **Source of truth:** the task's `notes.md` and the actual code changes (Files touched / `git diff`) — never conversation memory.
- Describes current state, not task history; never mentions task IDs, names, or files in `.laaw/context/`.
- Reads `_index.md` and relevant context files first; updates existing files, creates new ones with descriptive names, marks obsolete files not valid, and refreshes the index.
- Keeps files small: judgment-based splits (no hard cap) — the agent proposes and reports word counts, the user decides.
- Presents changes and stops; status → `done` only after explicit approval.

Optional (standalone, not part of the task loop):

## bootstrap-project

Used when starting LAAW on a new project. Verifies the `.laaw/` skeleton exists (or tells the user to run `laaw setup <project>`). If code exists, grounds questions in the file tree + manifest/config files. Interviews the user in batches of 2–3 questions in order: mission, tech stack, architecture, code design, paradigms. Writes high-level context to `.laaw/context/` (unknowns marked `unknown`), optionally registers a roadmap via `laaw task add` (registration only — no plan files). Detailed module-level context is deferred to `gather-context`.

## gather-context

Used to build or refresh the `.laaw/context/` wiki for a project with existing code. Reads the file tree + manifest/config files and entry point only (no source code yet), presents assumptions + questions to the user, waits for answers, then builds an ordered read queue in `.laaw/.queue.md` (entry point → config → core modules in dependency order → utilities), reads files in ~2k-word batches writing provisional context files per batch, marks queue progress, does a final reconciliation pass, deletes the queue, and presents the index + summary for approval.

Both optional skills write only to `.laaw/`; they never plan tasks or touch project code.
