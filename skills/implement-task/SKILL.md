---
name: implement-task
description: Use when the user asks to implement an approved task or subtask. Checks dependencies, implements the task following its plan file, records notes by tag, handles cancellation, and runs the validations.
---

# Implement Task

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Identify the task folder (folders are named `{id}__{slug}`):
   - Simple task / top-level supertask: `.laaw/tasks/{id}__{slug}/`
   - Subtask: `.laaw/tasks/{parent_id}__{parent_slug}/{id}__{slug}/` (nested inside the parent's folder). Verify the subtask belongs to this supertask by checking the supertask's `_subtasks.md`.
2. Check dependencies from the ledger (each task's record in `.laaw/tasks/records/<id>.json` — its `dependencies` field; the generated views are `_tasks.md` and the supertask's `_subtasks.md`). If any dependency is not `done`:
   - **Refuse to implement.** Tell the user which dependencies are unsatisfied. Stop.
3. Read your context, in this order:
   - First: the task's `task.md`, then every file listed in its Context section (context files first, then any codebase files listed there).
   - If implementing a **subtask**: also read the supertask's `task.md`, `notes.md`, and `staged.md` (if they exist) — they contain the overall plan, decisions, gotchas, and staged context from earlier subtasks that bear on this one.
   - Only after finishing the above may you read additional codebase files — and only what you need for the implementation.
4. Set the task's status to `in-progress` via `laaw task status <id> in-progress`, if it is not already `in-progress` (it regenerates the views).
5. Implement the Steps **in order**, staying inside In scope. After each step, before starting the next one:
   - Verify its stated resulting state is met before proceeding to the next. If a step's resulting state cannot be achieved, stop and report to the user (record in `notes.md` under `deviations`).
   - **Immediately write a progress note** in `notes.md` under `progression`: what was done in that step (files/modules created or changed, key outcomes), so a resumed session knows exactly where to pick up. Do this right after the step's resulting state is verified — not at the end of the implementation and not in one batch for all steps. The note must be written to disk (via the file tools) before you begin the next step; keeping it only in conversation memory does not count.
6. Iterate with the user until the implementation is approved:
   - If the user requests a change that is incompatible with the approved plan, apply it **and record the deviation** in the task folder's `notes.md` under `deviations`: what changed, and why.
   - If the plan turns out to be unimplementable (a premise is wrong, something is missing), **stop and notify the user**, and record the deviation in `notes.md` under `deviations`. The approved plan cannot be edited: the user must re-plan the whole task with the agent (status back to `planning`). When the re-planned task is approved again, report its dependent tasks so the user can check the new plan still satisfies them.
   - If the user asks to abandon or cancel the task, `laaw task status <id> cancelled`, and stop the work. Then scan `_tasks.md` and all supertask `_subtasks.md` files for tasks that depend on it — they are blocked forever now. Report them to the user and let the user decide for each: cancel it too, re-plan it without the dependency, or replace the dependency with a new task. Never cancel dependents automatically.
   - **Record notes by tag as you go.** Use these tags in `notes.md`:
     - `deviations` — departures from the approved plan (what changed, why).
     - `gotchas` — surprises, edge cases, non-obvious behaviors discovered during implementation.
     - `decisions` — design decisions made during implementation that were not in the plan.
     - `api` — new or changed API surface (endpoints, function signatures, data shapes).
     - `conventions` — patterns, naming, or style choices adopted that future tasks should follow.
     - `progression` — where the implementation stopped (which step, what state) — so a resumed session knows where to pick up.
     - `context-updates` — what needs to be written into `.laaw/context/` during propagation (new modules, changed architecture, obsolete files).
7. Run the Validations section. Run the agent-doable validations yourself; tell the user which validations are human-only so they can run them. If an agent-doable validation fails, diagnose and fix the issue, then re-run the validation. If it still fails after a reasonable number of attempts, stop and report to the user with the failure details.
8. Present the completed implementation to the user and **stop there**: end your turn with the summary and a question asking for approval. Do not change any status in the same turn as presenting — waiting for the user's reply is part of this step.
   - Only after the user explicitly approves (in a later message), set the task's status to `propagating-context` and tell the user to proceed with context propagation (`propagate-context`).
   - Silence or an unrelated next instruction is not approval.

## Resuming a previous implementation

If the user asks to resume an implementation that was stopped mid-task (status `in-progress`):
1. Read the task's `notes.md` — especially the `progression` tag — to find where the implementation left off.
2. If git is available, run `git diff` (or `git status`) to see what changes have already been made since the last commit, so you can reconcile the notes with the actual state of the codebase.
3. Continue from the step recorded in `progression`, re-verifying its resulting state before proceeding.

## Rules

- The approved plan is the contract and is immutable: after approval, the only mutable files in the task folder are `notes.md` (and the supertask's `_subtasks.md`, and only through the CLI). Any departure from the plan is a deviation and must be recorded in `notes.md` under `deviations`.
- A cancelled dependency never becomes `done`, so its dependents are blocked until the user acts on them. The `dependencies` list in each task's record (`.laaw/tasks/records/<id>.json`) is the mutable state ledger — re-pointing a dependency is a CLI edit (`laaw task edit <id> --add-dep <new> --remove-dep <old>`).
- Do not expand scope. If you discover work that is out of scope, note it in `notes.md` and tell the user; do not do it.
- Context comes from the plan's Context section first: read the linked `.laaw/context/` files before reading any other files from the codebase.
- Keep any new or edited project files consistent with the documented architecture in `.laaw/context/`.
