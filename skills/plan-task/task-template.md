# Task template

Plan files (`task.md`) follow this template. Section order is fixed; `Behavior` is optional.

## Style rules

- Short lines; one fact per bullet.
- Prefer bullets over prose.
- To elaborate a bullet, nest indented sub-bullets — never lengthen the line.
- `In scope` / `Out of scope` list boundaries only — a bullet that reads like a mechanism belongs in `Behavior` or `Steps`.
- Every `Behavior` bullet must be verifiable by observing the finished project.
- No code excerpts in `Context` — file paths plus one-line reasons.
- `Sizing` names the concrete files the change lands in.
- `Out of scope` entries carry an ownership hint (which task owns the excluded work).

## Sections

1. **Title** — `# tNN — Name`, one line.
2. **`## Description`** — what and why, 1–2 lines; the table row stays ≤ 180 chars and matches it.
3. **`## Decisions`** — one line per plan-gate decision: `topic: chosen option`. Unconfirmed items get an `unconfirmed: ...` line.
4. **`## Context`** — the direct door to context; whoever implements reads these first. Bullet lead-ins:
   - `Context files:` — `.laaw/context/` files with relative paths, one-line reason each; note missing/stale context.
   - `Codebase:` — codebase files worth reading up front, one-line reason each.
   - `Stale:` — `none`, or which context files are outdated and what supersedes them.
5. **`## Behavior`** *(optional)* — the spec of the finished project, before any code: interface surface (flags, outputs, exit codes, files created), state and rules (order, idempotency, prompts, refusals), interaction with existing parts, never-contracts. Group under `###` subtopics by concern. Omit for behavior-light tasks — the Steps' `Result` lines then carry the verifiable state.
6. **`## In scope`** — coarse boundaries: what the task covers.
7. **`## Out of scope`** — tempting-but-wrong expansions; each with an ownership hint (`— tX.Y` / `— later task`).
8. **`## Steps`** — ordered; one `### N. <name> (<files>)` per step, each with:
   - `What:` what the step does.
   - `Result:` the resulting state of the project after it — the step's own validation.
9. **`## Validations`** — end-of-task checks, grouped:
   - `### Automated` — concrete commands with expected output.
   - `### Manual` — human-only checks, marked as such.
10. **`## Files touched`** — table: File | Action (new/edit/delete/sync) | Lines. Sizing is derived from this list.
11. **`## Sizing`** — totals line (lines net across N files), the per-stage budget table (Plan / Implement / Propagate / Gate buffer / Total), and one decision line: split or not, with the reason.

## Kind markers

- **Simple task** — no extras.
- **Subtask** — `Context` lists the supertask's `task.md`, `notes.md`, and `staged.md` (if it exists).
- **Supertask** — `task.md` links `_subtasks.md` (and `staged.md` once created); `Steps` is a subtask overview; subtask plan files exist only when the user asks to plan them.
