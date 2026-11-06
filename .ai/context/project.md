# Project

LAAW (Local AI Agent Workflow) is a workflow for local AI agents running on limited hardware. It targets models of 9b–35b with a 64k token context window and structures the agent's work into small, reviewable, human-gated steps so a small model can reliably work on a codebase.

It is not a project management solution — it is a way for a user to work with the agent. Tasks are done sequentially, by a single agent. Trivial changes (a typo, a one-line fix) skip the workflow entirely.

## Tech stack

- Single-file Python 3 CLI (`laaw.py`), stdlib only — no manifest, no dependencies.
- Everything else is markdown: `workflow.md` (source of truth), `skills/` (skill definitions), `README.md` (user documentation).

## Repository layout

| Path | What it is |
|---|---|
| `laaw.py` | CLI entry point; bootstraps the workflow into a project |
| `workflow.md` | Source of truth for the workflow; read by the agent at the start of every session |
| `skills/` | The five LAAW skills (canonical source) |
| `README.md` | User-facing documentation |
| `.ai/context/` | This wiki; the only `.ai/` part that is committed |
| `.ai/workflow/`, `.ai/tasks/`, `.ai/workbench/` | Per-user, git-ignored; `.ai/workflow/workflow.md` is a synced copy of the root `workflow.md` |
| `.agents/skills/` | Synced copy of `skills/` for the local agent; git-ignored |
| `.pi/extensions/pi-permission-system/` | User-local permission config; not project content |

Git policy: `.ai/tasks/` and `.ai/workflow/` are git-ignored (plans are working documents, IDs are unique per user); `.ai/context/` is committed so fresh agent sessions or other people start with the right context. Parallel agents run in separate git worktrees, each with its own bootstrapped `.ai/`.

## Workflow overview

`workflow.md` is the source of truth and the session entry point — it is always read in full. See `workflow-design.md` for a summary of its mechanisms.

## Skills

The five skills live in `skills/` and are synced into a project (`.agents/skills/` or `~/.agents/skills/`) with `laaw.py sync skills <path>`. See `skills.md`.

## CLI

`laaw.py` provides two subcommands. See `cli.md` for details.
