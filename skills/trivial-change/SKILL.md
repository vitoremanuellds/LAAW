---
name: trivial-change
description: Use when a change is small enough to skip the ledger and the plan gates — a typo, a rename, a one-line fix, a doc touch-up. States a short plan in conversation, implements it, and writes context only if project state changed.
---

# Trivial Change

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

The fast lane: no ledger record, no task folder, no plan file, no plan gate. It exists so a one-line fix does not pay for three approvals. Everything that is not trivial goes through `plan-task` — never bend a task into this lane to make a gate disappear.

## Steps

1. Run the checklist below and **name the result**: which items passed, and whether any disqualifier fired. Say it in your reply — a silent pass is not a pass.
2. Any failed item or fired disqualifier → stop. Name the one that fired and run `plan-task` instead.
3. State the plan in conversation, in a few lines: what changes, which files, how you will verify it. Write no plan file.
4. Implement it. Stay inside the stated files — touching a fourth file means the change grew, so stop and hand off.
5. Verify: run the project's validations, or the narrowest check that covers the change, and confirm they pass. A change that needs a fix round is not trivial.
6. Propagate only if project state changed. Ask whether the change altered anything `.laaw/context/` describes — a module boundary, a command surface, a convention, an API shape. If yes, follow `propagate-context`'s rules: current state only, no task references, keep the file's `## Resume` accurate, update `_index.md`, report word counts. The lane does not stop for a separate propagation approval: the report in step 7 shows what changed in context, and the user amends or reverts from there. If nothing changed, say "nothing to propagate" and stop.
7. Report: what changed, the files touched, the verification you ran, and whether context was updated.

## Checklist

Every item must pass. The change is trivial only when all of them hold:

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
- Editing a generated artifact by hand — a ledger record, a rendered view, a synced copy.
- A change you cannot describe in a few lines.
- A request ambiguous enough that you would be guessing at its scope.

## Rules

- Never create a ledger record, a task folder, or a plan file — the lane leaves no trace by design.
- One change at a time; never batch several fixes into one pass.
- If the change grows mid-flight, stop and hand off to `plan-task`; do not finish it here.
- Write to `.laaw/context/` only when project state actually changed, and never for a change that touched no described behavior.
- Context writes follow `propagate-context`'s rules; this lane does not relax them.
- Never edit `.laaw/tasks/` from here — that is the CLI's job.