---
name: bootstrap
description: Use when starting LAAW on a new project. Interviews the user about the project (mission, stack, architecture, design, paradigms), writes the answers into .context/, and optionally creates a roadmap of stub tasks.
---

# Bootstrap

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Verify the skeleton exists: `.laaw/workflow/workflow.md`, `.laaw/tasks/`, `.context/_index.md`.
   - If it does not, stop and tell the user to run `laaw setup <project>` (or copy the workflow files and create the folders by hand).
2. Before interviewing, read the file tree and manifest/config files if the project already has code (to ground your questions). Greenfield (no code yet) → interview purely from the user's description.
   - Interview the user in batches of 2–3 questions, in this order: (1) mission, (2) tech stack, (3) architecture, (4) code design, (5) paradigms. Adapt follow-up questions to the answers.
   - Record answers as given; do not invent facts. Mark unknowns as `unknown` in the context file — they will be filled in by `gather-context` or by a future task.
3. Write the answers into `.context/` (e.g. `project.md`, `architecture.md`) and update `.context/_index.md`.
   - Context rules apply: descriptive names, no IDs, no task references, current state only, every file starts with a `## Resume` block, the index `Description` column mirrors each file's `Covers` line.
   - Re-bootstrap: read `_index.md` and the existing context files first, then update or replace them from the interview; fresh bootstrap: create new files.
   - This skill writes **high-level** context; module-level detail from reading the code comes from `gather-context`.
4. Ask the user whether they want a roadmap.
   - **Yes:** break the project into sequential milestones and create one **stub task** per milestone:
     - assign IDs by scanning `.laaw/tasks/` folder names (next free `YY-MM-DD-HHMM` minute);
     - create `{id}__{slug}/task.md` with frontmatter (`status: open`, `deps` as the user confirms, `type` provisional) + a stub plan body (one-line Description, empty Steps), and an empty `notes.md`;
     - full plans come from `plan` when the user asks — one task at a time, or batched if the user prefers.
   - **No:** stop here.
5. Stop. This skill never implements.

## Rules

- Write only to `.context/` and stub task folders.
- The roadmap creates stub plans; full plans come from `plan`.
- Do not start any implementation work.