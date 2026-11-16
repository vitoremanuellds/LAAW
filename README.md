# LAAW — Local AI Agent Workflow

LAAW is a workflow for local AI agents running on limited hardware. It targets models of 9b–35b with a 64k token context window, and structures the agent's work into small, reviewable, human-gated steps so a small model can reliably work on a codebase.

## LAAW in a nutshell

1. **Plan** — the agent writes a plan for the task; you approve it before any code is touched.
2. **Implement** — the agent works through the approved plan step by step, recording notes as it goes; you approve the result.
3. **Propagate context** — the agent writes what the work created back into the project's context wiki, which it reads before every task.

Files stay small (anything over 1000 words is split), deviations from the approved plan are recorded, and trivial changes skip the workflow entirely.

LAAW is not a project management solution — it is a workflow for the user to work with the agent. Tasks are done sequentially, not in parallel, by a single agent. The tasks folder is git-ignored in the project repo (plans are working documents); the task ledger is shared across machines through the central-repo sync, so one project's tasks are identical on every machine that pulls them. If you want parallel agents, give each agent its own git worktree and bootstrap the project in each one.

**Trivial changes skip the workflow.** When a change is simple enough — a typo, a rename, a one-line fix — there is no need to plan, register, or propagate. Just say "do it" and the agent does it. The workflow exists for non-trivial work; don't pay its gates for work that doesn't need them.

## Repository contents

| File | Purpose |
|---|---|
| `cli/` | The `laaw` CLI (Python package, stdlib only) + `cli/tests/` |
| `bin/` | Entry points: `laaw.sh` (Linux), `laaw.ps1` (Windows) |
| `workflow/workflow.md` | Condensed workflow reference, read by the agent at the start of every session |
| `skills/` | The workflow skills: `plan-task`, `implement-task`, `propagate-context`; plus optional `bootstrap-project` and `gather-context` |
| `README.md` | This documentation |

## Using the CLI

The CLI is invoked as `laaw` — from `PATH` (if you added the checkout's `bin/` to it), the checkout's `bin/laaw.sh` (Linux) or `bin/laaw.ps1` (Windows), or `PYTHONPATH=cli python3 -m laaw` from the checkout.

| Command | What it does |
|---|---|
| `laaw setup [project]` | Bootstrap a project: workflow files, skills, AGENTS.md section, central-repo link, config pointer |
| `laaw sync workflow [path]` | Copy the workflow files into a project's `.laaw/workflow/` (also creates the skeleton and gitignores) |
| `laaw sync skills <path>` | Copy the skills into a path (e.g. `.agents/skills` or `~/.agents/skills`) |
| `laaw task add <name>` | Register a task: assigns the ID, creates the folder + `meta.json` + `notes.md` (+ `_subtasks.md` for `--type supertask`) |
| `laaw task edit <id>` | Rename, change description/type, add/remove dependencies |
| `laaw task status <id> <status>` | Set a task's status; regenerates the tables; auto-pushes to the central repo when the config pointer exists |
| `laaw task delete <id>` | Delete a `cancelled` task (refuses while other tasks still depend on it) |
| `laaw tasks render` | Regenerate `_tasks.md` and `_subtasks.md` from the `meta.json` ledger |
| `laaw sync tasks push\|pull [--force]` | Push/pull the task ledger to/from the central repo |

## Bootstrap a project

```sh
laaw setup /path/to/project
```

`setup` bootstraps a project fully: copies the workflow files into `.laaw/workflow/`, the skills into `.agents/skills/`, maintains the LAAW marker section in the project's `AGENTS.md` (skipped with `--no-agents-md`), creates the central-repo project folder, and writes the `.laaw/config.json` pointer. It asks for the central-repo path (empty to skip) and which project folder to use; `--workflow <path>` and `--skills <path>` override install locations, `--tasks-repo <path>` and `--tasks-dir <name>` skip the prompts.

This creates:

```
project/
├── .laaw/
│   ├── workflow/workflow.md   # the agent's workflow reference
│   ├── config.json            # central-repo pointer (git-ignored; skipped if you skipped linking)
│   ├── tasks/_tasks.md        # task table (git-ignored; the ledger is synced to the central repo)
│   └── context/_index.md      # context index
├── .agents/skills/            # the LAAW skills
└── AGENTS.md                  # with the LAAW marker section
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
`.laaw/workflow/workflow.md` and follow it. For planning, implementation, and
context propagation, use the `plan-task`, `implement-task`, and
`propagate-context` skills.
```

Installed the workflow or the skills somewhere else? See [Non-default install locations](#non-default-install-locations).

## Non-default install locations

`workflow.md` and the skills use the default locations as their vocabulary: they refer to `.laaw/workflow/workflow.md`, `.laaw/tasks/`, and `.laaw/context/`, and expect the skills under `.agents/skills` (or `~/.agents/skills` for a global install). If you installed the workflow files or the skills somewhere else, the agent cannot discover that on its own — add the mapping to the `Workflow` section in `AGENTS.md`:

```markdown
LAAW locations in this project:
- workflow reference: `.laaw/workflow/workflow.md` → `<actual>/workflow.md`
- tasks: `.laaw/tasks/` → `<actual>/tasks/`
- context: `.laaw/context/` → `<actual>/context/`
- skills: installed at `<actual>/skills/`
```

Any file a skill creates under `.laaw/` (for example `gather-context`'s `.laaw/.queue.md`) follows the same mapping.

Note: `laaw setup` and `laaw sync workflow` only create the default `.laaw/` layout; any other layout is set up by hand, which is exactly why the agent needs the mapping.

## How a task flows

1. **Plan** — you ask to plan a task. The agent registers it (`laaw task add`) and writes its plan in the task folder. You iterate until the plan is good.
2. **Implement** — you ask to implement it. The agent checks dependencies, implements, and you iterate until the implementation is good. Deviations from the plan are recorded. You can abandon the task at any point; it is then marked `cancelled` (`laaw task status`), and the agent reports the tasks that depended on it, so you can decide what to do with them (cancel them too, re-plan, or replace the dependency).
3. **Propagate context** — the agent writes what the task created back into `.laaw/context/` (or into the supertask's `staged.md`, for subtasks). You approve it.

Once a plan is approved it is frozen: only `notes.md` (and the generated `_subtasks.md`, for supertasks, via the CLI) can change. If a plan turns out to be unimplementable, you re-plan the whole task with the agent.

Big tasks become **supertasks**: one folder with a `task.md` and a generated `_subtasks.md` table, plus separate subtask folders (nested inside the parent's), each planned and implemented one at a time (you can ask to plan several in advance). Subtask context lands in the supertask's `staged.md` staging file and is moved into the context files when all subtasks are done.

### Task statuses

Every task moves through: `not-planned` → `planning` → `in-progress` → `propagating-context` → `done`. A task can also be `cancelled` if you abandon it (terminal, like `done`). A task's dependencies must be `done` before it can be implemented. Status changes go through `laaw task status <id> <status>`.

The ledger lives in each task folder's `meta.json`; the `_tasks.md` / `_subtasks.md` tables are generated views of it — never hand-edited.

## Task sync (central repo)

The task ledger is shared across machines through a central repo:

- **The pointer:** `<project>/.laaw/config.json` (`{"central_repo": "<path>", "project": "<folder>"}`) — the only pointer to the central repo; written by `laaw setup`, git-ignored.
- **Central layout:** `<central>/<project>/tasks/` — a copy of the project's `.laaw/tasks/` tree.
- `laaw sync tasks push` — copy the local tasks to the central repo (commits if the central is a git repo).
- `laaw sync tasks pull` — copy the central tasks into an empty local `.laaw/tasks/` (refuses a non-empty one without `--force`).
- `laaw task status` auto-pushes after a status change when the pointer exists.
- The CLI never runs `git push` — the central repo's remote is yours to manage by hand.

## Git

- `.laaw/tasks/` and `.laaw/workflow/` are git-ignored (`setup` adds the entries for you) — plans are working documents, not repo content.
- `.laaw/context/` **should be committed** — it is the project's documentation for agents, and sharing it means a fresh agent session (or another person's agent) starts with the right context.
- `.laaw/config.json` is git-ignored — it points at a local path that differs per machine.
- The task ledger is shared through the central-repo sync above, not by committing it.
