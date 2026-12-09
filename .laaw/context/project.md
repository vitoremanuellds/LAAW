# Project

## Resume
- Covers: LAAW's mission, tech stack, repository layout, and sync/git policy.
- Entry points: `workflow/workflow.md` (session entry point), `cli/laaw/` (the CLI package), `skills/` (the five skills).
- State: stable — Python 3 stdlib CLI plus markdown workflow/skills; `.laaw/context/` is the only committed part of `.laaw/`.

LAAW (Local AI Agent Workflow) is a workflow for local AI agents running on limited hardware. It targets models of 9b–35b with a 64k token context window and structures the agent's work into small, reviewable, human-gated steps so a small model can reliably work on a codebase.

It is not a project management solution — it is a way for a user to work with the agent. Tasks are done sequentially, by a single agent. Trivial changes (a typo, a one-line fix) skip the workflow entirely.

## Tech stack

- Python 3 CLI package (`cli/laaw/`), stdlib only — no manifest, no dependencies; tests in `cli/tests/`. Entry points: `bin/laaw` / `bin/laaw.ps1`, or `PYTHONPATH=cli python3 -m laaw` from the checkout.
- Everything else is markdown: `workflow.md` (source of truth), `skills/` (skill definitions), `README.md` (user documentation).

## Repository layout

| Path | What it is |
|---|---|
| `cli/` | The `laaw` CLI package (`cli/laaw/`) + tests (`cli/tests/`) |
| `bin/` | CLI entry points: `laaw` (Linux), `laaw.ps1` (Windows) |
| `workflow/workflow.md` | Source of truth for the workflow; read by the agent at the start of every session |
| `skills/` | The five LAAW skills (canonical source) |
| `README.md` | User-facing documentation |
| `pyrightconfig.json` | Type-checker config |
| `.laaw/context/` | This wiki; the only `.laaw/` part that is committed |
| `.laaw/workflow/`, `.laaw/tasks/` | Per-machine, git-ignored; `.laaw/workflow/workflow.md` is a synced copy of `workflow/workflow.md`; `.laaw/tasks/` contains a flat `records/` folder (one `<id>.json` record per task) alongside `{id}__{slug}` working folders |
| `.laaw/config.json` | Optional central-repo pointer (written by `laaw setup`); git-ignored |
| `.agents/skills/` | Synced copy of `skills/` for the local agent; git-ignored |
| `.pi/extensions/pi-permission-system/` | User-local permission config; not project content |

Git policy: `.laaw/tasks/` and `.laaw/workflow/` are git-ignored (plans are working documents; the ledger syncs to a central repo); `.laaw/context/` is committed so fresh agent sessions or other people start with the right context. `.laaw/config.json` (the central-repo pointer) is git-ignored. Parallel agents run in separate git worktrees, each with its own bootstrapped `.laaw/`.

## Workflow overview

`workflow.md` is the source of truth and the session entry point — it is always read in full. See `workflow-design.md` for a summary of its mechanisms.

## Skills

The five skills live in `skills/` and are synced into a project (`.agents/skills/` or `~/.agents/skills/`) with `laaw sync skills <path>` (or `laaw setup <path>`). See `skills.md`.

## CLI

The `laaw` CLI provides `sync` (workflow / skills / tasks), `task` (add / edit / delete / status), `tasks render`, and `setup`. See `cli.md` for details.
