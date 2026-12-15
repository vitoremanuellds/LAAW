# Task template

`task.md` = YAML frontmatter + plan body. Section order is fixed; `Behavior` is optional.

## Frontmatter

```yaml
---
name: Add login
description: Adds a login endpoint with JWT issuance.
status: open
type: simple          # simple | supertask
deps: []              # task IDs; empty when none
parent: null          # supertask ID for a subtask; null for top-level
---
```

Matches the workflow's Task frontmatter section exactly. The task ID lives in the folder name (`{id}__{slug}`), never in frontmatter.

## Style rules

- Short lines; one fact per bullet.
- Prefer bullets over prose; to elaborate, nest indented sub-bullets — never lengthen the line.
- `In scope` / `Out of scope` list boundaries only — a bullet that reads like a mechanism belongs in `Behavior` or `Steps`.
- Every `Behavior` bullet must be verifiable by observing the finished project.
- No code excerpts in `Context` — file paths plus one-line reasons.
- `Sizing` names the concrete files the change lands in.
- `Out of scope` entries carry an ownership hint (`— task {id}` / `— later task`).

## Sections

1. **Title** — `# {Name}`, one line.
2. **`## Description`** — what and why, 1–2 lines; mirrors the frontmatter `description` (≤ 180 chars).
3. **`## Decisions`** — one line per plan-gate decision: `topic: chosen option`; unconfirmed items get an `unconfirmed: ...` line.
4. **`## Context`** — the direct door to context; whoever implements reads these first. Bullet lead-ins:
   - `Context files:` — `.context/` files with relative paths, one-line reason each; note missing/stale context.
   - `Codebase:` — codebase files worth reading up front, one-line reason each.
   - `Stale:` — `none`, or which context files are outdated and what supersedes them.
5. **`## Behavior`** *(optional)* — the spec of the finished project, before any code: interface surface (flags, outputs, exit codes, files created), state and rules (order, idempotency, prompts, refusals), interaction with existing parts, never-contracts. Group under `###` subtopics by concern. Omit for behavior-light tasks — the Steps' `Result` lines then carry the verifiable state.
6. **`## In scope`** — coarse boundaries: what the task covers.
7. **`## Out of scope`** — tempting-but-wrong expansions; each with an ownership hint.
8. **`## Steps`** — ordered; one `### N. <name> (<files>)` per step, each with:
   - `What:` what the step does.
   - `Result:` the resulting state of the project after it — the step's own validation.
9. **`## Validations`** — end-of-task checks, grouped:
   - `### Automated` — concrete commands with expected output.
   - `### Manual` — human-only checks, marked as such.
10. **`## Files touched`** — table: File | Action (new/edit/delete/sync) | Lines.
11. **`## Sizing`** — totals line (lines net across N files); the estimate of the stages ahead (implementation, validation, propagation) with the concrete file names, against the 64k-per-session guideline; one decision line: split or not, with the reason. No plan-stage estimate — the plan is being written now.

## Kind markers

- **Simple task** — no extras.
- **Subtask** — folder nests inside the supertask's; `parent:` set; `Context` lists the supertask's `task.md`, `notes.md`, and `staged.md` (if it exists).
- **Supertask** — `Steps` is a descriptive subtask overview; planning the supertask creates each subtask's folder with a plan — full when the design is settled, a stub otherwise, finalized at the subtask's own plan gate; the registry is `parent:` frontmatter; `staged.md` is created on first subtask propagation and linked from `task.md`.