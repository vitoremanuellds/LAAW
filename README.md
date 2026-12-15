# LAAW — Local AI Agent Workflow

LAAW is a workflow for local AI agents running on limited hardware. It targets models of 9b–35b with a 64k token context window, and structures the agent's work into small, reviewable, human-gated steps so a small model can reliably work on a codebase.

The workflow needs no tools: it runs on the agent + harness alone, plus the skills and the workflow file. The CLI (`laaw`) is an optional convenience for `setup` and `sync` only — never a requirement.

## LAAW in a nutshell

1. **Plan** — the agent writes a plan for the task; you approve it before any code is touched (the plan gate).
2. **Implement** — the agent works through the approved plan step by step, recording notes as it goes, and writes what the work created back into the project's context wiki; you approve the result — implementation and propagated context together (the implementation gate).

Two human gates, never skipped, passed only on your explicit approval. Files stay small — the agent proposes splits and you decide — and deviations from the approved plan are recorded.

LAAW is not a project management solution — it is a workflow for the user to work with the agent. Tasks are done sequentially, not in parallel, by a single agent. The tasks folder is git-ignored in the project repo (plans are working documents); tasks are shared across machines through the central-repo sync, so one project's tasks are identical on every machine that pulls them. If you want parallel agents, give each agent its own git worktree and bootstrap the project in each one.

**Trivial changes skip the task system.** When a change is simple enough — a typo, a rename, a one-line fix — the agent uses the `quick-fix` lane: it states a short plan in conversation, makes the change, and leaves no trace (no task folder, no plan file, no gates). The workflow exists for non-trivial work; don't pay its gates for work that doesn't need them.

## Repository contents

| File | Purpose |
|---|---|
| `cli/` | The `laaw` CLI (Python package, stdlib only) + `cli/tests/` |
| `bin/` | Entry points: `laaw` (Linux), `laaw.ps1` (Windows) |
| `workflow/workflow.md` | Condensed workflow reference, read by the agent at the start of every session |
| `skills/` | The workflow skills: `plan`, `implement`, `quick-fix`; plus optional `bootstrap` and `gather-context` |
| `docs/v2-workflow-spec.md` | The design record of the v2 workflow |
| `.context/` | This repo's context wiki (committed) |
| `README.md` | This documentation |

## Using the CLI

The CLI is invoked as `laaw` — from `PATH` (if you added the checkout's `bin/` to it), the checkout's `bin/laaw` (Linux) or `bin/laaw.ps1` (Windows), or `PYTHONPATH=cli python3 -m laaw` from the checkout.

| Command | What it does |
|---|---|
| `laaw setup [project]` | Bootstrap a project: workflow files, skills, AGENTS.md section, central-repo link, config pointer |
| `laaw sync workflow [path]` | Copy the workflow files into a project's `.laaw/workflow/` (also creates the skeleton and gitignores) |
| `laaw sync skills <path>` | Copy the skills into a path (e.g. `.agents/skills` or `~/.agents/skills`) |
| `laaw sync tasks push\|pull [--force]` | Push/pull the `.laaw/tasks/` tree to/from the central repo |

The CLI does not manage task state: task state lives in each task plan's frontmatter and is edited by the agent directly, governed by the workflow rules and the human gates.

## Bootstrap a project

```sh
laaw setup /path/to/project
```

`setup` bootstraps a project fully: copies the workflow files into `.laaw/workflow/`, the skills into `.agents/skills/`, creates `.laaw/tasks/` and `.laaw/notes/` and `.context/` (with its index), adds the single `.laaw/` entry to the project's `.gitignore`, maintains the LAAW marker section in the project's `AGENTS.md` (skipped with `--no-agents-md`), creates the central-repo project folder, and writes the `.laaw/config.json` pointer. It asks for the central-repo path (empty to skip) and which project folder to use; `--workflow <path>` and `--skills <path>` override install locations, `--tasks-repo <path>` and `--tasks-dir <name>` skip the prompts.

This creates:

```
project/
├── .laaw/                       # entirely git-ignored — agent-local workspace
│   ├── workflow/workflow.md    # the agent's workflow reference (synced copy)
│   ├── config.json             # central-repo pointer (skipped if you skipped linking)
│   ├── tasks/                  # task folders: {id}__{slug}/ with task.md + notes.md
│   └── notes/                  # ephemeral agent workspace/memory — local only
├── .context/
│   └── _index.md               # context index (committed by default)
├── .agents/skills/             # the LAAW skills
└── AGENTS.md                   # with the LAAW marker section
```

### Just the skills, or just the workflow

```sh
laaw sync skills ~/.agents/skills     # skills only (e.g. a global install)
laaw sync workflow /path/to/project   # workflow files only (+ skeleton, gitignore)
```

## Tell the agent about the workflow

`laaw setup` does this for you: it maintains a marker section in the project's `AGENTS.md` — creating the file if it is missing, replacing the section if the markers already exist, appending if not. With `--no-agents-md` the section is skipped; add it by hand in that case (the section `setup` writes also includes a `## Tool Usage Transparency` part):

```markdown
## Workflow

This project uses LAAW. Before doing any task work, read
`.laaw/workflow/workflow.md` and follow it. For planning and implementation,
use the `plan` and `implement` skills; for trivial changes, use `quick-fix`.
```

Installed the workflow or the skills somewhere else? See [Non-default install locations](#non-default-install-locations).

## Non-default install locations

`workflow.md` and the skills use the default locations as their vocabulary: they refer to `.laaw/workflow/workflow.md`, `.laaw/tasks/`, and `.context/`, and expect the skills under `.agents/skills` (or `~/.agents/skills` for a global install). If you installed the workflow files or the skills somewhere else, the agent cannot discover that on its own — add the mapping to the `Workflow` section in `AGENTS.md`:

```markdown
LAAW locations in this project:
- workflow reference: `.laaw/workflow/workflow.md` → `<actual>/workflow.md`
- tasks: `.laaw/tasks/` → `<actual>/tasks/`
- context: `.context/` → `<actual>/context/`
- skills: installed at `<actual>/skills/`
```

Any file a skill creates under `.laaw/` (for example `gather-context`'s `.laaw/notes/queue.md`) follows the same mapping.

Note: `laaw setup` and `laaw sync workflow` only create the default `.laaw/` layout; any other layout is set up by hand, which is exactly why the agent needs the mapping.

## How a task flows

1. **Plan** — you ask to plan a task. The agent creates the task folder and writes its plan: `task.md` (YAML frontmatter + plan body) and `notes.md`. You iterate until the plan is good — the plan gate.
2. **Implement** — you ask to implement it. The agent checks dependencies, sets the task `implementing`, implements step by step, records notes by tag, and propagates what the work created into the context files — propagation is part of this stage. You approve the implementation and the context together — the implementation gate.

You can abandon a task at any point; it is then marked `cancelled`, and the agent reports the tasks that depended on it, so you can decide what to do with them (cancel them too, re-plan, or replace the dependency).

Once the task is `implementing` the plan is frozen: only `notes.md` can change, and user changes incompatible with the plan are recorded as deviations. If a plan turns out to be unimplementable, the task goes back to `open` and you re-plan the whole task with the agent.

Big tasks become **supertasks**: the supertask's `task.md` carries a descriptive subtask overview, and planning it creates each subtask's folder with a plan — full when the design is settled, a stub otherwise, finalized at the subtask's own plan gate. Subtasks are implemented one at a time. Subtask context lands in the supertask's `staged.md` staging file and is distributed into the context files at final propagation, when all subtasks are done.

### Task statuses

Four statuses, held in each task plan's frontmatter: `open` (planned, not started), `implementing` (approved, being implemented and propagated), `done` (approved — terminal), `cancelled` (abandoned — terminal). A dependency is satisfied only when its status is `done`. The agent edits the frontmatter directly — there is no CLI command for status; the human gates govern the moves.

## Task sync (central repo)

Tasks are shared across machines through a central repo:

- **The pointer:** `<project>/.laaw/config.json` (`{"central_repo": "<path>", "project": "<folder>"}`) — the only pointer to the central repo; written by `laaw setup`, git-ignored.
- **Central layout:** `<central>/<project>/tasks/` — a copy of the project's `.laaw/tasks/` tree.
- `laaw sync tasks push` — replace the central copy with the local tasks tree (commits if the central is a git repo).
- `laaw sync tasks pull` — copy the central tasks into the local `.laaw/tasks/` (refuses a non-empty local tree without `--force`).
- Nothing syncs automatically — the agent may offer to sync when a task hits `done`, but sync is user-initiated.
- The CLI never runs `git push` — the central repo's remote is yours to manage by hand.

## Git

- `.laaw/` is **entirely git-ignored** (one entry; `setup` adds it for you) — the workflow copy, tasks, config, and notes are machine-local agent state; plans are working documents, not repo content.
- `.context/` **should be committed** — it is the project's documentation for agents, and sharing it means a fresh agent session (or another person's agent) starts with the right context. You may gitignore it if you prefer.
- `.laaw/config.json` is git-ignored (via the `.laaw/` entry) — it points at a local path that differs per machine.
- `.laaw/notes/` is local only — never synced; at propagation the agent promotes whatever has hardened into `.context/` and drops the rest.
- Tasks are shared through the central-repo sync above, not by committing them.