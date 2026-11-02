---
name: gather-context
description: Use to build or refresh the .ai/context/ wiki of an existing project. Analyzes the file tree (and manifest/config files if needed), asks the user questions in small batches, then reads files in dependency order and writes the context files.
---

# Gather Context

Read `.ai/workflow/workflow.md` first if you have not read it this session.

## Steps

1. Verify the `.ai/` skeleton exists (`.ai/workflow/`, `.ai/tasks/_tasks.md`, `.ai/context/_index.md`). If not, stop and tell the user to run `laaw.py sync workflow <project>`.
2. Read **the file tree** of the project (e.g. `rg --files`, `find . -type f`). You may also read **manifest/config files** (package.json, pyproject.toml, Cargo.toml, Makefile, etc.) and the **entry point** to resolve structural questions — these are metadata, not implementation code. Do **not** read implementation/source file contents before the user answers the questions in step 3.
   - If `.ai/context/` already has content (a **refresh**), read the existing context files first and identify which are likely stale based on the file tree. The queue in step 4 should prioritize stale or missing coverage over re-reading well-covered files.
3. From the tree (and manifest/config/entry-point files), list your **assumptions** (what you believe based on the tree — structure, stack, entry points, module boundaries) and your **questions** (what you don't know). Present both to the user. Assumptions are provisional until the user confirms or corrects them; questions must be answered before proceeding. **Do not proceed until the user has answered.**
4. Create the queue file `.ai/.queue.md`: one path per line, ordered the way a person would read the project, top-down along the dependency tree:
   1. Entry point (main/CLI/server startup). If there is no single clear entry point (e.g. a library, a monorepo), start from the public API surface or the most-imported/most-referenced module instead.
   2. Configuration (manifests, settings, build files).
   3. Core modules, dependency order.
   4. Utility files last.
   Skip files the existing `.ai/context/` already covers well.
5. Before reading the queue, read `.ai/context/_index.md` and the relevant existing context files to understand what is already documented. Then process the queue **in batches**:
   - Pick the next batch of queued files whose combined size adds up to roughly **2k words** total (estimate by line count × ~1.5 words/line, or by file size if known). If a single file is larger than 2k words, make it its own batch.
   - Read the batch's files.
   - For each file in the batch, decide whether its information belongs in an existing context file (update it) or a new one (create it). Write a **provisional** version of the affected context file(s) — this is a draft, not final; later batches may revise it.
   - Update `.ai/context/_index.md` for any new or changed context files.
   - **Mark the batch's files as read in `.ai/.queue.md`** (e.g. prefix each line with `[x]`, or move them to a `## Read` section at the bottom of the file) so a resumed session knows where to pick up.
   - Repeat until the queue is exhausted.
   Follow the context rules: descriptive names, no IDs, task-agnostic, current state only; split any context file that would pass 1000 words.
6. When the queue is exhausted, do a **final pass**: re-read all the provisional context files written during the batches and reconcile them (resolve contradictions, merge overlapping sections, ensure consistency). Then delete `.ai/.queue.md` and present the updated `.ai/context/_index.md` (the map of context files) and a short summary of what was created or updated. Point the user to the individual context files for detail. The user approves the context; only after approval is it complete.

## Rules

- Step 2–3 are tree-and-metadata-only: no implementation/source file contents before the user answers the questions. Manifest/config files and the entry point may be read to resolve structural questions.
- Never write task references (IDs, names, task files) into `.ai/context/`.
- Do not edit project code: this skill reads code and writes only `.ai/context/` and `.ai/.queue.md`.
- Context approval is a human gate: the context is complete only once the user approves it.
