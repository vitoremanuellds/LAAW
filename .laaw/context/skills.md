# Skills

LAAW ships five skills under `skills/`, synced into a project with `laaw.py sync skills <path>` (e.g. `<project>/.agents/skills` or `~/.agents/skills`). Every skill starts by reading `.ai/workflow/workflow.md` if not yet read this session. All write only to `.ai/` and stop at a human gate. A skill folder can hold auxiliary files beyond `SKILL.md` (e.g. `plan-task/task-template.md`), read on demand when the skill fires.

Core (part of the task loop):

## plan-task

Used when the user asks to plan a task or a subtask of an existing supertask.

- Iterates with the user on assumptions about scope, boundaries, edge cases, and non-goals.
- Context before codebase: reads `.ai/context/_index.md`, classifies each row as relevant / not relevant / unsure, reads relevant files, and only then reads codebase files.
- Computes the ID (next top-level ID, or `t{0N}.{n}` for subtasks), registers the row (`not-planned`), creates the task folder with `task.md` and an empty `notes.md`, and sets status to `planning`.
- For subtasks: creates the subtask folder only when the user asks; sets the subtask `planning` in `subtasks.md` and the owning supertask to `in-progress` in `_tasks.md` — the only `_tasks.md` touch allowed. Subtask folders and `staged.md` are never created ahead of time.
- `task.md` follows the skill's `task-template.md` (same folder): fixed section order Title → Sizing (incl. Decisions, optional Behavior, grouped Validations, Files touched table), style rules (short one-fact lines, nested sub-bullets for elaboration, boundaries-only In scope, verifiable Behavior bullets, named files in Sizing), and kind markers for simple/subtask/supertask.
- Classifies simple vs supertask via 6 yes/no questions: yes on 1–3 (2+ modules, unlistable design decisions, steps not independently validatable) is a hard signal for supertask; yes only on 4–6 (public API/persistence/security/wire format, >200 lines / >5 files / >5 decisions, >1 fix round) is soft — present reasoning, user decides. The user may override.
- Sizing is separate from classification: per-stage budget (plan 8–15k, implement 20–35k, propagate 5–10k, gate buffer 5–8k, ≈38–68k total) written into the plan with concrete file names; a split proposal is presented at the plan gate if the budget is exceeded.
- Presents the plan and iterates until approved; never starts implementing.

## implement-task

Used when the user asks to implement an approved task or subtask.

- Refuses if any dependency is not `done`, naming the unsatisfied ones.
- Read order: `task.md`, then the Context-section files (context files first, then listed codebase files); for subtasks also the supertask's `task.md`, `notes.md`, `staged.md`; only then additional codebase files.
- Sets status to `in-progress`, then implements the Steps in order; after each step it verifies the stated resulting state and immediately writes a `progression` note to `notes.md` on disk before the next step.
- Records notes by tag in `notes.md`: `deviations`, `gotchas`, `decisions`, `api`, `conventions`, `progression`, `context-updates`.
- The approved plan is immutable: incompatible user changes are deviations (recorded); an unimplementable plan stops work and the user re-plans the whole task.
- Cancellation: mark `cancelled`, stop, scan for dependents (they never unblock), and let the user decide for each.
- Runs Validations; agent-doable ones itself, human-only ones flagged for the user.
- Presents the result and stops — status changes only after explicit approval in a later message, then to `propagating-context`.
- Resuming a stopped implementation: read `progression` notes + `git diff` and continue from the recorded step.

## propagate-context

Used after an implementation is approved.

- Subtask → appends to the supertask's `staged.md`; simple task → writes to `.ai/context/`; supertask final propagation (all subtasks done) distributes `staged.md` into the context files.
- Sources: the task's `notes.md` (context-updates, api, decisions, conventions) and the actual code changes (Files touched list or `git diff`) — not conversation memory.
- Describes current state, not task history; never mentions task IDs, names, or files in `.ai/context/`.
- Reads `_index.md` and relevant context files first; updates existing files, creates new ones with descriptive names, marks obsolete files not valid, and refreshes the index.
- Respects the 1000-word limit (split into `staged_{name}.md` / `_index_{N}.md` overflows).
- Presents the changes and stops; status goes to `done` only after explicit approval in a later message.

Optional (standalone, not part of the task loop):

## bootstrap-project

Used when starting LAAW on a new project. Verifies the `.ai/` skeleton exists (or tells the user to run `laaw.py sync workflow <project>`). If code exists, grounds questions in the file tree + manifest/config files. Interviews the user in batches of 2–3 questions in order: mission, tech stack, architecture, code design, paradigms. Writes high-level context to `.ai/context/` (unknowns marked `unknown`), optionally registers a roadmap of `not-planned` rows in `_tasks.md` (registration only — no plan files or folders). Detailed module-level context is deferred to `gather-context`.

## gather-context

Used to build or refresh the `.ai/context/` wiki for a project with existing code. Reads the file tree + manifest/config files and entry point only (no source code yet), presents assumptions + questions to the user, waits for answers, then builds an ordered read queue in `.ai/.queue.md` (entry point → config → core modules in dependency order → utilities), reads files in ~2k-word batches writing provisional context files per batch, marks queue progress, does a final reconciliation pass, deletes the queue, and presents the index + summary for approval.

Both optional skills write only to `.ai/`; they never plan tasks or touch project code.
