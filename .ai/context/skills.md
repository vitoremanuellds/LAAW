# Skills

LAAW ships five skills under `skills/`, synced into a project with `laaw.py sync skills <path>`.

Core (part of the task loop):

| Skill | When | What it does |
|---|---|---|
| `plan-task` | User asks to plan | Registers the task, creates the plan file, decides simple vs supertask, subtask planning sets the supertask `in-progress` in the index, context before codebase |
| `implement-task` | User asks to implement an approved task | Checks dependencies, implements, records deviations, handles cancellation, runs validations |
| `propagate-context` | After implementation is approved | Writes the task's information back into `.ai/context/` (or the supertask's `staged.md`) |

Optional (standalone, not part of the task loop):

| Skill | When | What it does |
|---|---|---|
| `bootstrap-project` | Starting LAAW on a new project | Grounds questions in file tree + manifest (if code exists), interviews the user in batches (mission, stack, architecture, design, paradigms), writes high-level context to `.ai/context/`, optionally registers a roadmap of `not-planned` tasks; detailed code reading is deferred to `gather-context` |
| `gather-context` | Building or refreshing context for an existing project | File-tree + manifest/config analysis, user Q&A gate (assumptions + questions), ordered read queue in `.ai/.queue.md`, then writes `.ai/context/` |

Both optional skills write only to `.ai/`; they never plan tasks or touch project code.
