# Skills

## Resume
- Covers: the five LAAW skills — the trivial lane (`quick-fix`), the task-loop skills (`plan`, `implement`), and optional `bootstrap` / `gather-context`.
- Entry points: `skills/<name>/SKILL.md` (canonical), synced to `.agents/skills/`; each starts by reading `.laaw/workflow/workflow.md`.
- State: current — five skills; propagation is a step of `implement`; the skills own procedures while the workflow owns state, rules, and format.

LAAW ships five skills under `skills/`, synced into a project with `laaw sync skills <path>` (or `laaw setup <path>`; e.g. `<project>/.agents/skills` or `~/.agents/skills`). Every skill starts by reading `.laaw/workflow/workflow.md` if not yet read this session. The workflow owns state, rules, and format; the skills own the procedures. A skill folder can hold auxiliary files beyond `SKILL.md` (e.g. `plan/task-template.md`), read on demand when the skill fires.

Trivial lane (off the task loop):

## quick-fix

Used when a change is simple enough to skip the task system: a typo, a rename, a one-line fix, a doc touch-up.

- Runs the workflow's eligibility rules and **names the result in its reply**; any failed rule hands off to `plan`.
- Off the loop by design: no task folder, no plan file, no gates — the plan is stated in conversation, shaped like the template (Description / Steps with What-Result / Files touched / Validations).
- Stays inside the stated files; a change that grows mid-flight stops and hands off rather than finishing in the lane.
- Writes to `.context/` only when project state changed; otherwise it reports "nothing to propagate". Subtask context never travels through this lane.
- Closes with a report: what changed, files touched, the verification run, and whether context was updated.

Task-loop skills:

## plan

Used when the user asks to plan a task or a subtask of an existing supertask.

- Iterates with the user on assumptions about scope, boundaries, edge cases, and non-goals.
- **Index-first is a hard precondition:** reads `.context/_index.md` before any other context or codebase file; classifies rows relevant / not relevant / unsure, then reads only relevant files and codebase.
- Reads the skill's `task-template.md` (same folder) before writing any `task.md`.
- Planning creates the task: scans `.laaw/tasks/` folder names for the next `YY-MM-DD-HHMM` ID, creates the `{id}__{slug}/` folder with `task.md` (frontmatter + plan) and `notes.md`, status `open`.
- Subtasks nest inside the parent's folder with `parent` set to the supertask ID; planning a supertask creates each subtask's folder — full plan when the design is settled, stub otherwise, finalized at the subtask's own plan gate.
- `task.md` follows the skill's `task-template.md`: fixed section order, short one-fact lines, nested sub-bullets, boundaries-only In scope, verifiable steps, named files.
- Classifies simple vs supertask via 6 yes/no questions: hard signals 1–3, soft signals 4–6 — present reasoning, user decides.
- Sizing: the estimate covers implementation + validations + propagation; 64k is a guideline; over-budget produces a split proposal at the plan gate.
- Presents the plan and iterates until approved (the plan gate); never starts implementing.

## implement

Used when the user asks to implement an approved task or subtask.

- Refuses if any dependency is not `done` (frontmatter `deps`), naming the unsatisfied ones.
- Read order: `task.md`, then the Context-section files (context files first, then listed codebase files); for subtasks also the supertask's `task.md`, `notes.md`, `staged.md`; only then additional codebase files.
- Sets status `implementing` (the plan freezes here), then implements the Steps in order; after each step it verifies the stated resulting state and immediately writes a `progression` note to `notes.md` on disk before the next step.
- Records notes by tag in `notes.md`: `deviations`, `gotchas`, `decisions`, `api`, `conventions`, `progression`, `context-updates`.
- The approved plan is immutable: incompatible user changes are deviations (recorded); an unimplementable plan stops work and the user re-plans the whole task (status back to `open`).
- Cancellation: mark `cancelled`, stop, scan for dependents (they never unblock), and let the user decide for each.
- Runs Validations; agent-doable ones itself, human-only ones flagged for the user.
- Propagates context as part of the stage: sources are `notes.md` and the actual code changes (never conversation memory); kind dispatch — subtask → the supertask's `staged.md`, simple task → `.context/` files; final propagation (all subtasks `done`) distributes `staged.md`.
- Presents the implementation and the propagated context together and stops — status `done` only after explicit approval in a later message.
- Resuming a stopped implementation: read `progression` notes + `git diff` and continue from the recorded step.

Optional (standalone, not part of the task loop):

## bootstrap

Used when starting LAAW on a new project. Verifies the `.laaw/` skeleton exists (or tells the user to run `laaw setup <project>`). If code exists, grounds questions in the file tree + manifest/config files. Interviews the user in batches of 2–3 questions in order: mission, tech stack, architecture, code design, paradigms. Writes high-level context to `.context/` (unknowns marked `unknown`), optionally plans a roadmap as tasks. Detailed module-level context is deferred to `gather-context`.

## gather-context

Used to build or refresh the `.context/` wiki for a project with existing code. Reads the file tree + manifest/config files and entry point only (no source code yet), presents assumptions + questions to the user, waits for answers, then builds an ordered read queue in `.laaw/notes/queue.md` (entry point → config → core modules in dependency order → utilities), reads files in ~2k-word batches writing provisional context files per batch, marks queue progress, does a final reconciliation pass, deletes the queue, and presents the index + summary for approval.

Both optional skills write only to `.laaw/` and `.context/`; they never plan tasks or touch project code.