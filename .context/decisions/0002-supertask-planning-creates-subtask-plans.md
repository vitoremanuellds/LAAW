# 0002 — Planning a supertask creates its subtasks' plans

- **Date:** 2026-12-15
- **Status:** decided (supersedes spec §11.3's "subtask plan files exist only when the user asks")

## Decision

Planning a supertask creates every subtask's folder (`{id}__{slug}/` nested inside the
supertask's) with `task.md` and `notes.md`, status `open`:

- full plan when the subtask's design is settled;
- otherwise a stub plan (description + rough steps), revisited and approved at the subtask's
  own plan gate before it can implement.

The supertask's `task.md` keeps the descriptive subtask overview for the plan-gate
conversation.

## Rationale

- With register + plan merged into one step, a subtask without a folder does not exist as far
  as scans are concerned: the supertask's prose overview is not machine-readable, and `deps:`
  cannot reference a subtask that has no folder.
- "A task always has a plan from birth" then holds for subtasks too.
- Stub-by-default avoids premature detail for subtasks whose design matures as earlier
  subtasks land; each stub is still frozen at its own plan gate.
- Matches how 26-12-15-1540 was actually run: subtask folders and plans were created
  together with the supertask.

## Consequences

- `plan` skill: the supertask branch creates subtask folders (stub or full plans).
- Workflow: section "Register + plan (one step)" renamed "Planning" (the merge is v1 history;
  the model needs to know about planning only); Supertasks bullet updated; task-loop and
  skills-list references updated.
- Spec §5 renamed "Planning"; §11.3 bullet updated.
- `task-template.md` supertask kind marker updated.
- Mentions of excluded machinery ("no CLI", "no ledger", "no `_subtasks.md`", "never write
  full plans") dropped from skills and workflow — a fresh model has this context only via the
  files, and negative mentions of absent machinery confuse it.