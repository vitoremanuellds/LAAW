---
name: quick-fix
description: Use when a change is small enough to skip the task system and the gates — a typo, a rename, a one-line fix, a doc touch-up. States a short plan in conversation, implements it, and writes context only if project state changed.
---

# Quick Fix

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

The fast lane for small fixes: it plans in conversation, implements, and leaves no trace in the task system. It exists so a one-line fix does not pay for approvals. Anything that is not trivial goes to `plan`.

## Steps

1. Run the checklist and **name the result**: which items passed, and whether any disqualifier fired. Say it in your reply — a silent pass is not a pass.
2. Any failed item or fired disqualifier → stop, name the one that fired, and run `plan` instead.
3. State the plan in conversation, following the task template in compact form — no plan file:
   - **Description** — what changes and why, 1–2 lines.
   - **Steps** — one per step: what it does and the resulting state it leaves (`What:` / `Result:`).
   - **Files touched** — each file with its action (new/edit/delete) and expected size.
   - **Validations** — the narrowest check that covers the change.
   - If the user's first message already says "plan and implement X", proceed immediately after stating the plan; otherwise **wait for the user's confirmation**.
4. Implement it. Stay inside the stated files — touching a further file means the change grew, so stop and hand off.
5. Verify: run the project's validations, or the narrowest check that covers the change, and confirm they pass. A change that needs a fix round is not trivial.
6. Propagate only if project state changed:
   - Ask whether the change altered anything `.context/` describes — a module boundary, a command surface, a convention, an API shape.
   - If yes, follow the workflow's Context propagation rules: current state only, no task references, keep the file's `## Resume` accurate, update `_index.md`, report word counts. The lane does not stop for a separate propagation approval — the report shows what changed in context, and the user amends or reverts from there.
   - If nothing changed, say "nothing to propagate".
7. Report: what changed, the files touched, the verification you ran, and whether context was updated.

## Checklist

Every item must pass; the change is quick-fix only when all of them hold:

| # | Item |
|---|---|
| 1 | No public API, persistence schema or migration, security boundary, or wire format is touched. |
| 2 | One module or file area — not two layers. |
| 3 | No design decision is left open for the user. |
| 4 | 30 net lines or fewer, across 3 files or fewer. |
| 5 | Reversible by a revert, and reviewable in one sitting. |
| 6 | The project's validations pass without a fix round. |

## Disqualifiers

Any one of these fires the handoff, whatever the line count says:

- Deleting or overwriting data, or any change that is awkward to undo.
- Adding a dependency, changing configuration, or touching the build.
- Editing a generated or synced artifact by hand — a synced copy of the workflow, a mirrored index.
- A change you cannot describe in a few lines.
- A request ambiguous enough that you would be guessing at its scope.

## Rules

- Never create a task folder, a status, or a plan file — the lane leaves no trace by design.
- One change at a time; never batch several fixes into one pass.
- If the change grows mid-flight, stop and hand off to `plan`; do not finish it here.
- Write to `.context/` only when project state actually changed, and never for a change that touched no described behavior.
- Never touch `.laaw/tasks/` from here.