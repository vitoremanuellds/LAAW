---
name: propagate-context
description: Use after a task or subtask implementation is approved. Writes the information the implementation created back to the supertask's staged.md staging file (for subtasks) or to the context files (for simple tasks).
---

# Propagate Context

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Identify the task and its kind — **this dispatch is unmissable; it decides where everything lands**:
   - **Subtask** (folder lives inside a supertask folder) → propagate to the supertask's `staged.md` staging file. **Never** to `.laaw/context/`.
   - **Simple task** (top-level, not nested in a supertask) → propagate to the context files in `.laaw/context/`.

2. Gather the information the implementation created — **the only sources of truth are `notes.md` and the actual code changes, never conversation memory**:
   - The task's `notes.md` — especially the `context-updates`, `api`, `decisions`, and `conventions` tags.
   - The files listed in the plan's **Files touched** section (or `git diff` if available) to verify what was actually created or changed.
   - Describe the project's **current state**, not what a task did. Ignore trivia — context is for what a future agent needs.

3. Read `.laaw/context/_index.md` first, then the relevant existing context files, to decide where the new information belongs.

4. Write it back — **prevention check first**: confirm the task's kind from step 1; a subtask's context goes to the supertask's `staged.md` only, and must never be written into `.laaw/context/` files in this pass.
   - **Subtask:** append the information to the supertask's `staged.md`. If the file does not exist, create it and link it from the **supertask's** `task.md`.
   - **Recovery (deviation):** if a subtask's context was already written into `.laaw/context/` files (a deviation from the rule above), record the deviation in that subtask's `notes.md` under `deviations`, and route the content through the supertask's final propagation so it is reconciled — do not leave it stranded in the context files.
   - **Simple task:**
     - If the information belongs to an existing context file → update that file.
     - If it is genuinely new (a new module, a new decision) → create a new context file with a descriptive name (e.g. `auth-module.md`).
     - Every file created or updated carries a current `## Resume` block (`Covers` / `Entry points` / `State`) — create it if missing, keep it accurate if present.
     - Update `.laaw/context/_index.md`: add rows for new files, refresh descriptions of updated files (the `Description` column mirrors each file's Resume `Covers` line), and set the Status column to `valid` for any file that was previously marked not valid but has now been rewritten.
     - If the task made a context file obsolete → mark its Status as not valid (or rewrite it to reflect the new reality).
   - **Supertask final propagation** (when all subtasks are done): take the content of the supertask's `staged.md` and distribute it into the context files as above.

5. Keep `.laaw/` files small: when the agent judges a context file has grown large enough that splitting would help, propose the split (the user decides) and keep the entry point linking one-way to the children. Report the word count of every file written or edited. `_index.md` overflows into numbered `_index_{N}.md` files; `staged.md` overflows into `staged_{name}.md` files with descriptive names.

6. Keep context agnostic to tasks: never mention task IDs, task names, or task files inside `.laaw/context/` files (including the index). If a context file already contains such references, drop them while you are there.

7. Present the changes to the user and **stop there**: end your turn with the propagation summary and a question asking for approval. Do not continue working, do not run further steps, and **do not set the status to `done` in the same turn as presenting the changes** — waiting for the user's reply is part of this step.
   - Only after the user explicitly approves (in a later message), set the task's status to `done` via `laaw task status <id> done`.
   - If the user requests changes, apply them, re-present, and stop again. Silence or an unrelated next instruction is not approval.

## Rules

- Read the context index before writing: read `.laaw/context/_index.md` first, then only the relevant existing context files.
- The source of truth for what was created is the task's `notes.md` (especially `context-updates`) and the actual code changes — not memory of the implementation conversation.
- Context describes the project's current state, not its history: never mention task IDs, task names, or task files inside `.laaw/context/` files.
