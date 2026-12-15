# Context Index

Start here. This is the triage surface for LAAW's context wiki: the table below says which file covers what, so an agent can open only the files it needs.

LAAW organizes agent work as per-task loops with human gates. Every context file starts with a `## Resume` block (3 required bullets, 8 lines max including the header) — reading just that block tells you whether the file is relevant. Context describes current state, not history; it never names tasks, task files, or task IDs.

| File | Description | Status |
|---|---|---|
| `project.md` | LAAW's mission, tech stack, repository layout, and sync/git policy. | current |
| `workflow-design.md` | Summary of `workflow.md`'s mechanisms — frontmatter task plans, four statuses, two gates, scanning instead of views, propagation inside implement, supertask staging. | current |
| `cli.md` | The `cli/laaw/` CLI — command surface (`setup` + `sync` only), module layering, and the central-repo sync protocol. | current |
| `skills.md` | The five LAAW skills — the quick-fix lane, plan, implement, and optional bootstrap/gather-context. | current |

## Decisions

Significant design rationale lives in `.context/decisions/`, one file per decision: `.context/decisions/NNNN-{slug}.md` (e.g. `0001-workflow-owns-state-skills-own-procedures.md`, `0002-supertask-planning-creates-subtask-plans.md`). Each records the decision, the alternatives considered, and the reasoning. This folder is part of the wiki: agents read it when they need to understand why the workflow is shaped the way it is, and record new decisions there as they are made. `_index.md` does not table them — read the folder directly.