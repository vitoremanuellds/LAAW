---
name: plan-task
description: Use when the user asks to plan or create a task, or to plan a subtask of an existing supertask. Registers the task in the right table and creates its plan folder (task.md and notes.md). For new tasks, decides whether the task is simple or a supertask.
---

# Plan Task

Read `.ai/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Understand the task the user described. State your assumptions about scope, boundaries, edge cases, and non-goals explicitly, and iterate with the user until they confirm or correct them. Do this every time — a detailed prompt still leaves implicit decisions.
2. Gather context before touching the codebase:
   - Read `.ai/context/_index.md`. For each row, decide *relevant*, *not relevant*, or *unsure*, with a one-line reason. Read every relevant file; for *unsure* rows, check the file's first lines to resolve them.
   - Only after that, read codebase files — and only what you still cannot answer from context.
   - If no row is relevant, say so explicitly in the plan's Context section instead of silently jumping to code.
   - If the context is missing or stale for the task's scope, note it in the plan's Context section.
3. Decide what kind of planning this is:
   - **Subtask** — the user asks to plan a subtask of an existing supertask. Work inside the supertask's folder; do not create a new top-level task.
   - **New simple task / new supertask** — classify using the Simple vs supertask criteria below.
4. Compute the ID:
   - New task: from `.ai/tasks/_tasks.md`, `max(existing IDs) + 1`. If the table does not exist, create it with the table header.
   - Subtask: `t{0N}.{next}` (zero-padded, e.g. `t02.1`), read from the supertask's `subtasks.md`.
5. Register the task (add the row only; no status change yet):
   - New task: add a row to `_tasks.md` with ID, Status `not-planned`, Name, Description (≤ 180 chars), Type (`simple` or `supertask`), Dependencies.
   - Subtask: its row already exists in the supertask's `subtasks.md` (add it if missing) with Status `not-planned`.
6. Create the task folder and set the status to `planning`:
   - Simple task: `.ai/tasks/t{0N}_task-name/` with `task.md` and an empty `notes.md`. Set its status to `planning` in `_tasks.md`.
   - Supertask: `.ai/tasks/t{0N}_task-name/` with `task.md`, `subtasks.md` listing its subtasks, and an empty `notes.md`. Set its status to `planning` in `_tasks.md`. Do NOT create subtask folders or `staged.md` yet — subtask folders are only created when the user asks for them, and `staged.md` is created on first subtask propagation.
   - Subtask: `.ai/tasks/t{0N}_supertask-name/t{0N}.{n}_subtask-name/` with `task.md` and an empty `notes.md`. Set its status to `planning` in the supertask's `subtasks.md`, and set the owning supertask's status to `in-progress` in `_tasks.md` (if it is not already `in-progress`). That status change is the only touch on `_tasks.md` allowed when planning a subtask.
   - If the user asks to plan several subtasks at once, run this single-subtask procedure for each in order (IDs increment), and confirm with the user before creating more than one folder.
   - A `task.md` that outgrows 1000 words and must stay (a supertask's plan, a subtask plan, or a simple plan whose split proposal was rejected) is split into `task_{name}.md` attachment files with descriptive names, linked from `task.md` (see the Splitting rule).
7. `task.md` must contain these sections:
   - **Title** — one line, the task's name.
   - **Description** — what and why, kept short (~1–2 lines; aim for ≤ 180 chars), matching the table row.
   - **Context** — the relevant `.ai/context/` files **with their paths** (e.g. `../../context/auth-module.md`), then any codebase files worth reading up front; each with a one-line reason. No code excerpts, no retelling of their content. It is the direct door to context: whoever implements this task reads these files first, before touching the codebase. Note any missing/stale context from step 2.
   - **In scope / Out of scope** — explicit boundaries; out-of-scope lists what a tempting-but-wrong expansion would be.
   - **Steps** — ordered; each step states what it does and the resulting state of the project after it (that resulting state is the step's own validation); pseudocode where useful; the independent design decisions are visible here (they feed the sizing count).
   - **Validations** — end-of-task checks: concrete commands with expected output; human-only checks marked as such.
   - **Files touched** — the complete list of files the task will create, modify, or delete; the sizing estimate is derived from this list.
   - **Sizing estimate** — the per-stage session budget (see the Sizing section below) and the classification/split decision with reasoning, so the user can decide on a split proposal at the plan gate. It must name the concrete files the change lands in — an estimate without file names is not an estimate.
   - `notes.md` is required and starts empty.

## Simple vs supertask

Classification is about **complexity**, not about how long the plan file will be — plan-file size says nothing about task complexity. The agent works through the questions below as a heuristic to *recommend* a type; the user always has the final say and may override it (recording why).

### Classification questions

Work through each question in order. A **Yes** pushes toward supertask; a **No** is neutral or pushes toward simple.

| # | Question | Yes → | No → |
|---|---|---|---|
| 1 | Does the work touch **2+ modules/layers** defined in `.ai/context/`? | strong signal for supertask | neutral — single-module, lean toward simple |
| 2 | Does it require **design decisions the user must make that cannot be listed up front** in one plan? | strong signal for supertask | neutral — decisions are known, lean toward simple |
| 3 | Can it **not** be split into steps that each pass validation on their own (failing mid-task would leave the project failing its own validations)? | strong signal for supertask | neutral — steps are independently validatable, lean toward simple |
| 4 | Does it touch a **public API, persistence/migration, security, or wire format**? | leans supertask (or at least a split proposal) | neutral |
| 5 | Is the estimated change **> 200 lines net** (tests/fixtures counted), **> 5 files**, or **> 5 independent design decisions** (counted in the plan's Steps)? | present a split proposal (user decides) | neutral — within one-session budget, lean toward simple |
| 6 | Would the verification pass (tests/build) plausibly need **more than one fix round**? | leans supertask / split proposal | neutral — one fix round expected, lean toward simple |

**Reading the table:**
- A **Yes** on question 1, 2, or 3 is a *hard* signal for a supertask — recommend supertask and explain which question fired.
- A **Yes** only on 4, 5, or 6 (with No on 1–3) is a *soft* signal — recommend either a simple task with a split proposal, or a supertask; present the reasoning and let the user decide at the plan gate.
- All **No** → recommend a simple task.
- The recommendation is always presented to the user with the fired questions named; the user may override it and record why in the plan file.

### Sizing (separate concern from classification)

A task is sized to fit one 64k session — plan + implementation + propagation — and one honest review. This is independent of the simple/supertask decision: a simple task can still be large enough to warrant a split proposal, and a supertask's subtasks are each sized individually.

**Per-stage session budget** (order-of-magnitude estimates; adjust to the actual task):

| Stage | What it covers | Estimate |
|---|---|---|
| **1. Plan** | Read context index + relevant context files; read the codebase files the plan needs; write `task.md` (≤1000 words); iterate with the user until approved (~2–3 revision rounds) | **8–15k** |
| **2. Implement** | Re-read `task.md` + linked context (≈2–3k); read files to be edited in full (~5× changed lines); make the edits (~1–2× changed lines); run validations + diagnose + fix, ~2 rounds | **20–35k** |
| **3. Propagate** | Gather what the implementation created; read the target context files; write/update context files + index; present to user for approval (1 round) | **5–10k** |
| **Gate buffer** | The three human-approval conversations (plan gate, impl gate, context gate) + slack for unexpected re-reads | **5–8k** |
| **Total** | | **≈38–68k** |

The stages can be run in separate sessions if needed (e.g. plan in one session, implement in the next); the budget above is the *ideal* single-session total. When a task's estimated total exceeds the 64k budget, present a split proposal — the user decides at the plan gate.

- **Transparency:** always write the estimate with concrete file names — an estimate without file names is not an estimate — the per-stage budget above, and the decision with its reasoning into the plan file. The user always has the final say: every split proposal is a suggestion that the user reviews and decides on at the plan gate.
- A split, when it happens, must leave every subtask ending in a state that passes its own validations: verification loops must not stack.

## Rules

- Keep `task.md` under 1000 words. A file that must stay and outgrows 1000 words is split into `task_{name}.md` attachments linked from `task.md`. (Plan-file size alone does not determine simple vs supertask — see the classification questions above.)
- Subtask folders are only created when the user explicitly asks to plan that subtask — never on your own initiative.
- Context before codebase: read `.ai/context/_index.md` first, then only the files that look relevant to the task's scope, and only then read codebase files.
- Present the plan to the user. Iterate with the user until the plan is approved. Do not start implementing.
