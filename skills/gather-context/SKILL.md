---
name: gather-context
description: Use to build or refresh the .context/ wiki of an existing project. Analyzes the file tree (and manifest/config files if needed), asks the user questions in small batches, then reads files in dependency order and writes the context files.
---

# Gather Context

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Verify the skeleton exists: `.laaw/workflow/workflow.md`, `.laaw/tasks/`, `.context/_index.md`.
   - If not, stop and tell the user to run `laaw setup <project>` (or create the folders by hand).
2. Read **the file tree** of the project (e.g. `rg --files`, `find . -type f`). You may also read **manifest/config files** (package.json, pyproject.toml, Cargo.toml, Makefile, etc.) and the **entry point** to resolve structural questions — these are metadata, not implementation code.
   - Do **not** read implementation/source file contents before the user answers the questions in step 3.
   - Refresh: if `.context/` already has content, read the existing context files first and identify likely-stale ones from the tree; the queue prioritizes stale or missing coverage over well-covered files.
3. From the tree (and metadata files), list your **assumptions** (structure, stack, entry points, module boundaries) and your **questions** (what you don't know); present both to the user.
   - Assumptions are provisional until confirmed or corrected. **Do not proceed until the user has answered.**
4. Create the queue `.laaw/notes/queue.md`: one path per line, ordered the way a person would read the project, top-down along the dependency tree:
   1. Entry point (main/CLI/server startup; for a library or monorepo, the public API surface or the most-referenced module instead).
   2. Configuration (manifests, settings, build files).
   3. Core modules, dependency order.
   4. Utility files last.
   Skip files `.context/` already covers well.
5. **Index-first is a hard precondition:** read `.context/_index.md` and the relevant existing context files before building the queue or processing any batch. Then process the queue **in batches**:
   - Pick the next batch totaling roughly **2k words** (estimate by line count × ~1.5 words/line); a single file larger than that is its own batch.
   - Read the batch's files; per file decide update-existing vs create-new.
   - Write a **provisional** version of the affected context files — drafts, not final; later batches may revise them.
   - New files start with a `## Resume` block (`Covers` / `Entry points` / `State`); updates keep existing Resumes accurate.
   - Update `.context/_index.md` for new or changed files (the `Description` column mirrors each file's `Covers` line).
   - **Mark the batch's files as read in the queue** (prefix `[x]`, or move them to a `## Read` section) so a resumed session knows where to pick up.
   - Repeat until the queue is exhausted.
6. When exhausted, do a **final pass**: re-read the provisional context files, reconcile them (resolve contradictions, merge overlaps, keep every `## Resume` accurate), delete `.laaw/notes/queue.md`, and present the index plus a short summary. The user approves the context; only after approval is it complete.

## Rules

- Steps 2–3 are tree-and-metadata-only: no implementation/source file contents before the user answers.
- Never write task references (IDs, names, task files) into `.context/`.
- Do not edit project code: this skill reads code and writes only `.context/` and the queue file.
- Context approval is a human gate: the context is complete only once the user approves it.