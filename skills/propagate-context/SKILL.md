---
name: propagate-context
description: Use after a task or subtask implementation is approved. Writes the information the implementation created back to the supertask's staged.md staging file (for subtasks) or to the context files (for simple tasks).
---

# Propagate Context

Read `.ai/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Identify the task and its kind:
   - **Subtask** (folder lives inside a supertask folder) → propagate to the supertask's `staged.md` staging file.
   - **Simple task** → propagate to the context files in `.ai/context/`.

2. Gather the information the implementation created, from:
   - The task's `notes.md` — especially the `context-updates`, `api`, `decisions`, and `conventions` tags.
   - The files listed in the plan's **Files touched** section (or `git diff` if available) to verify what was actually created or changed.
   - Describe the project's **current state**, not what a task did. Ignore trivia — context is for what a future agent needs.

3. Read `.ai/context/_index.md` first, then the relevant existing context files, to decide where the new information belongs.

4. Write it back:
   - **Subtask:** append the information to the supertask's `staged.md`. If the file does not exist, create it and link it from the **supertask's** `task.md`.
   - **Simple task:**
     - If the information belongs to an existing context file → update that file.
     - If it is genuinely new (a new module, a new decision) → create a new context file with a descriptive name (e.g. `auth-module.md`).
     - Update `.ai/context/_index.md`: add rows for new files, refresh descriptions of updated files, and set the Status column to `valid` for any file that was previously marked not valid but has now been rewritten.
     - If the task made a context file obsolete → mark its Status as not valid (or rewrite it to reflect the new reality).
   - **Supertask final propagation** (when all subtasks are done): take the content of the supertask's `staged.md` and distribute it into the context files as above.

5. Respect the 1000-word limit for `.ai/` files: if a context file grows past 1000 words, split it into smaller files and keep the entry point linking one-way to the children. `_index.md` overflows into numbered `_index_{N}.md` files; `staged.md` overflows into `staged_{name}.md` files with descriptive names.

6. Keep context agnostic to tasks: never mention task IDs, task names, or task files inside `.ai/context/` files (including the index). If a context file already contains such references, drop them while you are there.

7. Present the changes to the user and **stop there**: end your turn with the propagation summary and a question asking for approval. Do not continue working, do not run further steps, and **do not set the status to `done` in the same turn as presenting the changes** — waiting for the user's reply is part of this step.
   - Only after the user explicitly approves (in a later message), set the task's status to `done` (in `_tasks.md`, or in the supertask's `subtasks.md`).
   - If the user requests changes, apply them, re-present, and stop again. Silence or an unrelated next instruction is not approval.

## Rules

- Read the context index before writing: read `.ai/context/_index.md` first, then only the relevant existing context files.
- The source of truth for what was created is the task's `notes.md` (especially `context-updates`) and the actual code changes — not memory of the implementation conversation.
- Context describes the project's current state, not its history: never mention task IDs, task names, or task files inside `.ai/context/` files.
