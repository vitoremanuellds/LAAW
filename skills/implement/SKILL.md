---
name: implement
description: Use when the user asks to implement an approved task or subtask. Checks dependencies, implements the plan step-by-step, propagates context, records notes by tag, handles cancellation and resumption, and runs the validations.
---

# Implement

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

State, rules, and formats live in the workflow; this skill is the procedure — implementation and context propagation together, approved at one gate.

## Steps

1. Identify the task folder (folders are named `{id}__{slug}`):
   - Top-level: `.laaw/tasks/{id}__{slug}/`; subtask: nested inside the parent's folder.
   - Verify a subtask's `parent:` frontmatter points at the owning supertask.
2. Check dependencies from frontmatter:
   - Read each dep ID from `deps:`; open each dep's `task.md`; every one must be `status: done`.
   - Any unsatisfied dependency → refuse to implement, name them, stop.
3. Read context, in this order:
   - The task's `task.md`, then every file listed in its Context section (context files first, then codebase files).
   - Subtask: also the supertask's `task.md`, `notes.md`, and `staged.md` (if it exists) — the overall plan, decisions, gotchas, and staged context from earlier subtasks.
   - Only then additional codebase files — and only what the implementation needs.
4. Set `status: implementing` in the task's frontmatter (this records that the plan gate passed).
5. Implement the Steps **in order**, staying inside In scope:
   - After each step, verify its resulting state; if unreachable, stop, report, and record a `deviations` note.
   - **Immediately write a `progression` note to `notes.md` on disk** before starting the next step — not batched, not kept in memory.
   - Record notes by tag as you go: `deviations`, `gotchas`, `decisions`, `api`, `conventions`, `progression`, `context-updates`.
6. **Propagate context** — part of this stage, approved at the same gate:
   - Sources of truth: `notes.md` (especially `context-updates`, `api`, `decisions`, `conventions`) and the actual code changes (Files touched / `git diff`) — **never conversation memory**.
   - Prevention check first: confirm the task's kind; dispatch decides where everything lands.
   - **Subtask** → append to the supertask's `staged.md` (create it if missing and link it from the supertask's `task.md`); **never** to `.context/` in this pass. If a subtask's context was already written into `.context/`, record the deviation and route it through the supertask's final propagation.
   - **Simple task** → read `.context/_index.md` first, then the relevant files; update existing files, create new ones with descriptive names, mark obsolete files not valid, refresh the index; keep every `## Resume` block accurate; the index `Description` column mirrors each file's `Covers` line.
   - Context describes current state, never history: no task IDs, names, or files inside `.context/`.
   - **Supertask final propagation** (all subtasks `done`): distribute the `staged.md` content into the context files.
   - Report the word count of every context file written or edited.
7. Run the Validations:
   - Agent-doable ones yourself; diagnose and fix failures, then re-run; if still failing, stop and report with the details.
   - Human-only ones: flag them for the user.
8. Present the implementation **and** the propagated context, then stop and ask for approval:
   - Do not change status in the same turn as presenting; `done` only on the user's explicit approval in a later message.
   - Requested changes keep the task `implementing`; a change incompatible with the plan is applied **and recorded** as a `deviations` note.
   - An unimplementable plan: stop, record the deviation; the user re-plans the whole task (status back to `open`) and reports its dependents.
   - Silence or an unrelated next instruction is never approval.

## Cancellation

On abandonment: set `status: cancelled` and stop. Scan all task frontmatter for tasks whose `deps:` contain this ID and report them — they never unblock. The user decides each: cancel it too, re-plan it without the dependency, or replace the dependency with a new task. Never cancel dependents automatically.

## Resuming

1. Read the task's `notes.md` — especially the `progression` tag — for where the work stopped.
2. If git is available, run `git diff`/`git status` to reconcile the notes with the codebase.
3. Continue from the recorded step, re-verifying its resulting state first.

## Rules

- The approved plan is the contract: while `implementing`, `task.md` is frozen; only `notes.md` is mutable.
- Do not expand scope — work discovered out of scope goes to a `notes.md` note and to the user, not into the diff.
- Context comes from the plan's Context section first: the linked `.context/` files before any other codebase files.
- Keep new or edited project files consistent with the architecture documented in `.context/`.