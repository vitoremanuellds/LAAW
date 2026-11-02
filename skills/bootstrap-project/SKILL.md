---
name: bootstrap-project
description: Use when starting LAAW on a new project. Interviews the user about the project (mission, stack, architecture, design, paradigms), writes the answers into .ai/context/, and optionally registers a roadmap of not-planned tasks.
---

# Bootstrap Project

Read `.ai/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Verify the `.ai/` skeleton exists (`.ai/workflow/`, `.ai/tasks/_tasks.md`, `.ai/context/_index.md`). If it does not, stop and tell the user to run `laaw.py sync workflow <project>`.
2. Before interviewing, read the file tree and manifest/config files if the project already has code (to ground your questions). If the project is greenfield (no code yet), skip this and interview purely from the user's description.
   - Interview the user in batches of 2–3 questions, in this order: (1) mission, (2) tech stack, (3) architecture, (4) code design, (5) paradigms. Adapt follow-up questions based on the user's answers.
   - Record answers as given. Do not invent facts; mark unknowns as `unknown` in the context file — they will be filled in by `gather-context` or by a future task.
3. Write the answers into `.ai/context/` (e.g. `project.md`, `architecture.md`) and update the `.ai/context/_index.md` table. Follow the context rules: descriptive names, no IDs, no task references, current state only, no file over 1000 words.
   - If `.ai/context/` already has content (a **re-bootstrap**), read `_index.md` and the existing context files first, then update or replace them based on the interview. If it's a fresh bootstrap, create new files.
   - This skill writes **high-level** context from the interview (mission, stack, architecture). For detailed module-level context from reading the actual code, the user should run `gather-context` separately.
4. Ask the user whether they want a roadmap.
   - **Yes:** break the project into sequential milestones and add one row per task to `.ai/tasks/_tasks.md` with Status `not-planned`, Type (provisional simple/supertask based on the question table in `plan-task`; confirmed during planning), and Dependencies as the user confirms. **Never create plan files or task folders.** Tell the user to ask for planning, one task at a time (or batch several if desired).
   - **No:** stop here.
5. Stop. This skill never plans or implements.

## Rules

- Write only to `.ai/context/` and `.ai/tasks/_tasks.md`.
- Never create or edit task plan files — the roadmap is registration only.
- All context rules from `workflow.md` apply (1000-word split, one-way links, task-agnostic).
- Do not start any implementation work.
