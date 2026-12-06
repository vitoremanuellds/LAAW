---
name: gather-context
description: Use to build or refresh the .laaw/context/ wiki of an existing project. Analyzes the file tree (and manifest/config files if needed), asks the user questions in small batches, then reads files in dependency order and writes the context files.
---

# Gather Context

Read `.laaw/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Verify the `.laaw/` skeleton exists (`.laaw/workflow/`, `.laaw/tasks/_tasks.md`, `.laaw/context/_index.md`). If not, stop and tell the user to run `laaw setup <project>` (or `laaw sync workflow <project>` for the workflow files alone).
2. Read **the file tree** of the project (e.g. `rg --files`, `find . -type f`). You may also read **manifest/config files** (package.json, pyproject.toml, Cargo.toml, Makefile, etc.) and the **entry point** to resolve structural questions — these are metadata, not implementation code. Do **not** read implementation/source file contents before the user answers the questions in step 3.
   - If `.laaw/context/` already has content (a **refresh**), read the existing context files first and identify which are likely stale based on the file tree. The queue in step 4 should prioritize stale or missing coverage over re-reading well-covered files.
3. From the tree (and manifest/config/entry-point files), list your **assumptions** (what you believe based on the tree — structure, stack, entry points, module boundaries) and your **questions** (what you don't know). Present both to the user. Assumptions are provisional until the user confirms or corrects them; questions must be answered before proceeding. **Do not proceed until the user has answered.**
4. Create the queue file `.laaw/.queue.md`: one path per line, ordered the way a person would read the project, top-down along the dependency tree:
   1. Entry point (main/CLI/server startup). If there is no single clear entry point (e.g. a library, a monorepo), start from the public API surface or the most-imported/most-referenced module instead.
   2. Configuration (manifests, settings, build files).
   3. Core modules, dependency order.
   4. Utility files last.
   Skip files the existing `.laaw/context/` already covers well.
5. **Index-first is a hard precondition:** before building the queue or processing any batch, read `.laaw/context/_index.md` first, then the relevant existing context files, to understand what is already documented. Then process the queue **in batches**:
   - Pick the next batch of queued files whose combined size adds up to roughly **2k words** total (estimate by line count × ~1.5 words/line, or by file size if known). If a single file is larger than 2k words, make it its own batch.
   - Read the batch's files.
   - For each file in the batch, decide whether its information belongs in an existing context file (update it) or a new one (create it). Write a **provisional** version of the affected context file(s) — this is a draft, not final; later batches may revise it. New files start with a `## Resume` block (`Covers` / `Entry points` / `State`); updates keep existing Resumes accurate.
   - Update `.laaw/context/_index.md` for any new or changed context files (the `Description` column mirrors each file's Resume `Covers` line).
   - **Mark the batch's files as read in `.laaw/.queue.md`** (e.g. prefix each line with `[x]`, or move them to a `## Read` section at the bottom of the file) so a resumed session knows where to pick up.
   - Repeat until the queue is exhausted.
   Follow the context rules: descriptive names, no IDs, task-agnostic, current state only; keep files small — split when the agent judges it helps (the user decides) and report the word count of each file written.
6. When the queue is exhausted, do a **final pass**: re-read all the provisional context files written during the batches and reconcile them (resolve contradictions, merge overlapping sections, ensure consistency, and keep every file's `## Resume` block accurate to its final content). Then delete `.laaw/.queue.md` and present the updated `.laaw/context/_index.md` (the map of context files) and a short summary of what was created or updated. Point the user to the individual context files for detail. The user approves the context; only after approval is it complete.

## Rules

- Step 2–3 are tree-and-metadata-only: no implementation/source file contents before the user answers the questions. Manifest/config files and the entry point may be read to resolve structural questions.
- Never write task references (IDs, names, task files) into `.laaw/context/`.
- Do not edit project code: this skill reads code and writes only `.laaw/context/` and `.laaw/.queue.md`.
- Context approval is a human gate: the context is complete only once the user approves it.
