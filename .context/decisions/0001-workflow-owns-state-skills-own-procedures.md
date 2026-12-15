# 0001 — Workflow owns state/rules/format; skills own procedures

- **Date:** 26-12-15-1545
- **Status:** accepted

## Decision

Split the LAAW v2 material between `workflow/workflow.md` and the skills by one rule:

**The workflow owns state, rules, and format. The skills own procedures.**

- **Navigation** (reading state) and **format** live in the workflow — the agent must be able to
  navigate tasks and context, and know the file/Resume/frontmatter formats, without reading a skill.
- **Editing** (performing operations) lives in the skills — the step-by-step procedures for plan,
  implement, and trivial change.

### What stays in the workflow (shared core)

Purpose + principles · file layout · lifecycle (statuses, state machine, two gates) · IDs + scan
rules · frontmatter format · plan immutability · kind dispatch · notes-tag meanings · context
format (Resume block, `_index.md`, decisions) · notes folder · sync · CLI scope · setup overview.
Plus a rules-only sketch of the task loop (no step-by-step).

### What moves to skills (procedures)

- `plan` — task-loop plan steps, register+plan steps, classification + sizing procedure.
- `implement` — task-loop implement steps and the **context-propagation algorithm**.
- `quick-fix` — the trivial-lane checklist and flow.

## Context-propagation fold

The `propagate-context` skill is **folded into implementation**. Propagation is already defined as
"part of the implementation stage," so a separate skill is a redundant moving part.

- The **algorithm** (gather from `notes.md` + code diff, write per kind dispatch) lives in the
  `implement` skill.
- The **format** stays in the workflow (context files, Resume block, `_index.md`, decisions).
- Three placements to honor:
  1. **Supertask final propagation** — the *rule* (distribute `staged.md` when all subtasks are
     `done`) stays in the workflow's supertask section; the *algorithm* is a variant in `implement`
     that runs when closing a supertask.
  2. **Trivial lane** — propagates only if project state changed; a conditional one-liner in
     `quick-fix` referencing the workflow's format.
  3. **`bootstrap` / `gather-context` stay separate** — they write context through different
     operations (initial scaffolding / reading code in batches), not task learnings. They share the
     workflow's format but are not propagation.

## Skill renames

| Current | New |
|---|---|
| `plan-task` | `plan` |
| `implement-task` | `implement` |
| `trivial-change` | `quick-fix` |
| `bootstrap-project` | `bootstrap` |
| `gather-context` | `gather-context` |
| `propagate-context` | *(folded into `implement`; skill removed)* |

Five skills remain after the fold.

## Alternatives considered

- **Keep `propagate-context` as a separate skill** — rejected: propagation is part of implementation
  and approved at the same gate; a standalone skill duplicates that relationship and adds a moving
  part with no runtime benefit.
- **Put the propagation algorithm in the workflow** — rejected: the algorithm is a procedure (editing
  state), which belongs in a skill; only the format is shared and must stay in the workflow.
- **Longer skill names (`plan-task`, etc.)** — rejected in favor of terse verbs once the roles are
  clear from the workflow's shared-core model.

## Consequences

- `workflow/workflow.md` is restructured to the shared-core model (task 1541, still open/revising).
- Skills are renamed and `propagate-context` folded into `implement` (task 1542, redefined).
- The workflow no longer carries step-by-step procedures; it carries a rules-only task-loop sketch.