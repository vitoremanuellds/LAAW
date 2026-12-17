---
name: plan
description: Use when the user asks to plan or create a task, or to plan a subtask of an existing supertask. Creates the task folder and writes its plan; planning a supertask creates its subtasks' plans. For new tasks, decides whether the task is simple or a supertask.
---

# Plan

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

State, rules, and formats (statuses, frontmatter, scan rules) live in the workflow; this skill is the procedure, including the classification questions and sizing heuristics.

## Steps

1. Understand the task the user described:
   - State assumptions about scope, boundaries, edge cases, and non-goals explicitly.
   - Iterate with the user until they confirm or correct them — every time; a detailed prompt still leaves implicit decisions.
2. Gather context — **index-first is a hard precondition**:
   - Read `.context/_index.md` **first**, before any other context file or codebase file.
   - For each row decide *relevant* / *not relevant* / *unsure* with a one-line reason; read every relevant file; resolve *unsure* rows from the file's first lines.
   - Only then read codebase files — and only what context cannot answer.
   - If no row is relevant, say so in the plan's Context section; if context is missing or stale, note it there.
3. Decide the kind of planning:
   - **Subtask** — plan a subtask of an existing supertask: its folder nests inside the supertask's, with `parent:` set to the supertask ID. The folder may already exist as a stub from the supertask's planning — revisit and flesh out its plan.
   - **New task** — classify simple vs supertask with the Classification questions below: a Yes on 1–3 is a hard signal for a supertask; a Yes only on 4–6 is soft (the user decides); the user always has the final say.
4. Create the task:
   - Assign the ID: scan `.laaw/tasks/` folder names and pick the next free `YY-MM-DD-HHMM` minute (collision → next free minute).
   - Create the folder `{id}__{slug}/` (nested inside the parent's for a subtask).
   - Read `task-template.md` (same folder) before writing `task.md`.
   - Write `task.md`: frontmatter (`name`, `description` ≤ 180 chars, `status: open`, `type`, `deps`, `parent`) + the plan body per the template.
   - Write `notes.md`: required, initially empty.
   - Subtask: set the owning supertask to `implementing` if it is not already — the only touch on the supertask allowed when planning a subtask.
   - **Supertask:** planning a supertask creates its subtasks too:
     - for each subtask: assign an ID, create the nested folder, write frontmatter + plan + empty `notes.md`;
     - full plan when the subtask's design is settled, otherwise a stub plan (description + rough steps) to be revisited at the subtask's own plan gate;
     - the supertask's `task.md` keeps the descriptive subtask overview for the plan-gate conversation.
5. Size the task per the Sizing section below:
   - Estimate the stages still ahead — implementation, validation, propagation — with the concrete file names; an estimate without file names is not an estimate.
   - 64k per session is a guideline, not a hard rule; propose a split when the estimate or a trigger fires — the user decides at the gate.
6. Present the plan; iterate until the user approves (plan gate). Do not implement.
   - While `open`, `task.md` is mutable; it freezes when the task enters `implementing`.
   - Report the plan's word count.

## Classification

Classification is about complexity, not plan-file size. Six yes/no questions; a **Yes** on 1–3 is a hard signal for a supertask, a **Yes** only on 4–6 is a soft signal (user decides). The user always has the final say and may override, recording why.

| # | Question | Yes → |
|---|---|---|
| 1 | Touches 2+ modules/layers defined in `.context/`? | strong signal for supertask |
| 2 | Requires design decisions that cannot be listed up front in one plan? | strong signal for supertask |
| 3 | Cannot be split into steps that each pass validation on their own? | strong signal for supertask |
| 4 | Touches a public API, persistence/migration, security, or wire format? | leans supertask / split proposal |
| 5 | > 200 lines net, > 5 files, or > 5 independent design decisions? | split proposal (user decides) |
| 6 | Verification would plausibly need more than one fix round? | leans supertask / split proposal |

A **Yes** on 1, 2, or 3 is a hard signal — recommend a supertask and name the fired question. A **Yes** only on 4–6 is a soft signal — present the reasoning and let the user decide at the plan gate. All **No** → a simple task.

## Sizing

A task should fit one honest review.

**Guideline:** each task's implementation and validation should fit into one 64k session. This is a guideline, not a hard rule — a rule of thumb for when to propose a split.

While planning, estimate the stages still ahead — implementation, validation, and context propagation — not the plan itself: the plan is being written now, so there is nothing to estimate about it.

Propose a split if any of: > 200 lines net (tests/fixtures counted); > 5 files; > 5 independent design decisions; a change touching a public API, persistence/migration, security, or wire format; a verification pass needing more than one fix round. The estimate must name the concrete files the change lands in — an estimate without file names is not an estimate. A split must leave every subtask able to pass its own validations — verification loops must not stack.

## Rules

- Create exactly what the user asked for: a new task, a subtask's plan, or a supertask — whose planning also creates its subtasks' plans.
- A stub plan is a draft: it is fleshed out and approved at the subtask's own plan gate before the subtask can implement.
- `task.md` stays small; a plan that must stay and grows large is split into descriptive attachment files linked from `task.md` (the agent proposes, the user decides).
- The plan's Context section is the direct door to context: whoever implements reads those files first, before touching the codebase.
- Present and iterate until approved — the plan gate is not skippable.