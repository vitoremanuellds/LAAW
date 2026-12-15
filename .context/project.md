# Project

## Resume
- Covers: LAAW's mission, tech stack, repository layout, and sync/git policy.
- Entry points: `workflow/workflow.md` (session entry point), `cli/laaw/` (the CLI package), `skills/` (the five skills).
- State: current — markdown workflow + skills with an optional Python 3 stdlib CLI; `.context/` committed at the repo root; `.laaw/` entirely git-ignored.

LAAW (Local AI Agent Workflow) is a workflow for local AI agents running on limited hardware. It targets models of 9b–35b with a 64k token context window and structures the agent's work into small, reviewable, human-gated steps so a small model can reliably work on a codebase.

The workflow needs no tools: it runs on the agent + harness alone, plus the skills and the workflow file. The CLI is an optional convenience for `setup` and `sync` only.

It is not a project management solution — it is a way for a user to work with the agent. Tasks are done sequentially, by a single agent. Trivial changes take the `quick-fix` lane: a conversational plan, no task folder, no gates.

## Tech stack

- Everything is markdown: `workflow/workflow.md` (source of truth), `skills/` (skill definitions), `README.md` (user documentation), `docs/v2-workflow-spec.md` (design record).
- Optional: Python 3 CLI package (`cli/laaw/`), stdlib only — no manifest, no dependencies; tests in `cli/tests/`. Entry points: `bin/laaw` / `bin/laaw.ps1`, or `PYTHONPATH=cli python3 -m laaw` from the checkout.

## Repository layout

| Path | What it is |
|---|---|
| `cli/` | The `laaw` CLI package (`cli/laaw/`) + tests (`cli/tests/`) |
| `bin/` | CLI entry points: `laaw` (Linux), `laaw.ps1` (Windows) |
| `workflow/workflow.md` | Source of truth for the workflow; read by the agent at the start of every session |
| `skills/` | The five LAAW skills (canonical source) |
| `docs/v2-workflow-spec.md` | The design record of the v2 workflow |
| `.context/` | This wiki — committed at the repo root by default |
| `.laaw/` | Entirely git-ignored per-machine state: `workflow/workflow.md` (synced copy), `tasks/`, `notes/`, `config.json` |
| `.agents/skills/` | Synced copy of `skills/` for the local agent; git-ignored |
| `pyrightconfig.json` | Type-checker config |
| `.pi/extensions/pi-permission-system/` | User-local permission config; not project content |

Git policy: `.laaw/` is entirely git-ignored (one entry; `setup` adds it) — the workflow copy, tasks, config, and notes are machine-local agent state. `.context/` is committed so fresh agent sessions or other people start with the right context. Tasks are shared across machines through the central-repo sync, not by committing them. Parallel agents run in separate git worktrees, each with its own bootstrapped `.laaw/`.

## Workflow overview

`workflow/workflow.md` is the source of truth and the session entry point — it is always read in full. See `workflow-design.md` for a summary of its mechanisms.

## Skills

The five skills live in `skills/` and are synced into a project (`.agents/skills/` or `~/.agents/skills/`) with `laaw sync skills <path>` (or `laaw setup <path>`). See `skills.md`.

## CLI

The `laaw` CLI provides `setup` and `sync` (workflow / skills / tasks) — an optional convenience, never a requirement; it does not manage task state. See `cli.md` for details.