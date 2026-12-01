"""Task ledger storage: all .laaw/ file I/O for the ledger, buffered.

TaskStore owns every path under .laaw/ (meta/ records, working folders, notes,
tables). `load()` reads records into memory; mutations are recorded as pending
ops and applied only by `flush()`, so a failed command leaves disk untouched.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import cast

from ..constants import (
    DEFAULT_TYPE,
    EMPTY,
    HYPHEN,
    META_FOLDER,
    NEWLINE,
)
from .records import TaskMeta, slugify


class TaskStore:
    """Reads the nested meta/ ledger into memory; writes buffered state on flush."""

    root: Path
    _metas: dict[str, TaskMeta]
    _ops: list[tuple[str, object]]  # (kind, payload) — applied in order by flush()

    def __init__(self, root: Path) -> None:
        self.root = root
        self._metas = {}
        self._ops = []
        self.load()

    # --- path helpers ---

    def meta_dir_for(self, parent_id: str | None) -> Path:
        """The meta/ folder that holds records for tasks with the given parent.

        Top-level tasks live in <root>/meta/; a subtask's record lives in its
        parent's working folder under meta/ (the parent must be planned).
        """
        if parent_id is None:
            return self.root / META_FOLDER
        parent = self._find(parent_id)
        base = self._base_for(parent.parent)  # top-level -> root, else parent's folder
        return base / f"{parent.id}_{slugify(parent.name)}" / META_FOLDER

    def record_path(self, task_id: str, parent_id: str | None) -> Path:
        """The <id>.json path for a task with the given parent."""
        return self.meta_dir_for(parent_id) / f"{task_id}.json"

    def planned_folder(self, meta: TaskMeta) -> Path:
        """The working folder path for a task (may not exist yet)."""
        base = self._base_for(meta.parent)
        return base / f"{meta.id}_{slugify(meta.name)}"

    # --- core API ---

    def load(self) -> list[TaskMeta]:
        """Walk every meta/ folder and read all TaskMeta records into memory."""
        self._metas = {}
        if not self.root.is_dir():
            return []
        for path in sorted(self.root.rglob(f"**/{META_FOLDER}/*.json")):
            meta = self._load_meta(path)
            if meta is not None:
                self._metas[meta.id] = meta
        return list(self._metas.values())

    def get(self, task_id: str) -> TaskMeta:
        """Find a task by ID in the in-memory set. Raises KeyError."""
        return self._find(task_id)

    def all_metas(self) -> list[TaskMeta]:
        """All in-memory records as a list."""
        return list(self._metas.values())

    def meta_ids(self) -> set[str]:
        """All in-memory record IDs."""
        return set(self._metas)

    def add_meta(self, meta: TaskMeta) -> None:
        """Add a record to the in-memory set (no disk write)."""
        self._metas[meta.id] = meta

    def remove_meta(self, task_id: str) -> None:
        """Remove a record from the in-memory set."""
        del self._metas[task_id]

    def children_of(self, parent_id: str) -> list[TaskMeta]:
        """Records whose parent is the given ID."""
        return [m for m in self._metas.values() if m.parent == parent_id]

    # --- buffered mutations (applied on flush) ---

    def write_meta(self, meta: TaskMeta) -> None:
        """Buffer a record write (creates the parent meta/ dir on flush)."""
        self._ops.append(("write_record", meta))

    def create_folder(self, folder: Path, files: dict[str, str]) -> None:
        """Buffer working-folder creation with its initial files."""
        self._ops.append(("mkdir", (folder, files)))

    def move_folder(self, src: Path, dst: Path) -> None:
        """Buffer a working-folder rename/move."""
        self._ops.append(("move", (src, dst)))

    def delete_folder(self, folder: Path) -> None:
        """Buffer a working-folder removal (including nested meta/ records)."""
        self._ops.append(("rmtree", folder))

    def write_file(self, path: Path, content: str) -> None:
        """Buffer a plain file write (tables, notes)."""
        self._ops.append(("write_file", (path, content)))

    def delete_file(self, path: Path) -> None:
        """Buffer a single-file removal (a record JSON)."""
        self._ops.append(("unlink", path))

    def flush(self) -> None:
        """Apply all buffered ops in order: folders first, then records, then files.

        Ordering guarantees: working-folder create/move/delete run before record
        writes and table writes, so paths always exist when they are written.
        """
        for kind, payload in sorted(self._ops, key=lambda op: _ORDER[op[0]]):
            self._apply(kind, payload)
        self._ops = []

    def _apply(self, kind: str, payload: object) -> None:
        """Apply a single buffered op, narrowing the payload by kind."""
        if kind == "mkdir":
            folder, files = cast(tuple[Path, dict[str, str]], payload)
            folder.mkdir(parents=True, exist_ok=False)
            for name, content in files.items():
                (folder / name).write_text(content)
        elif kind == "move":
            src, dst = cast(tuple[Path, Path], payload)
            shutil.move(str(src), str(dst))
        elif kind == "rmtree":
            shutil.rmtree(cast(Path, payload))
        elif kind == "write_record":
            meta = cast(TaskMeta, payload)
            path = self.record_path(meta.id, meta.parent)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(self._record_json(meta))
        elif kind == "write_file":
            path, content = cast(tuple[Path, str], payload)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        elif kind == "unlink":
            cast(Path, payload).unlink()

    # --- private helpers ---

    def _find(self, task_id: str) -> TaskMeta:
        """Find a task by ID in the in-memory set. Raises KeyError."""
        return self._metas[task_id]

    def _base_for(self, parent_id: str | None) -> Path:
        """The directory that contains a task's working folder (or its meta/)."""
        if parent_id is None:
            return self.root
        parent = self._find(parent_id)
        return self._base_for(parent.parent) / f"{parent.id}_{slugify(parent.name)}"

    def _load_meta(self, path: Path) -> TaskMeta | None:
        try:
            data = json.loads(path.read_text())
            parent = data.get("parent")
            if parent is None and path.parent != self.root / META_FOLDER:
                # infer parent from the enclosing working folder's ID prefix
                parent = path.parent.parent.name.split(HYPHEN, 1)[0]
            return TaskMeta(
                id=data["id"],
                status=data["status"],
                name=data["name"],
                description=data.get("description", EMPTY),
                type=data.get("type", DEFAULT_TYPE),
                dependencies=data.get("dependencies", []),
                parent=parent,
                folder=path,
            )
        except (json.JSONDecodeError, KeyError):
            return None

    def _record_json(self, meta: TaskMeta) -> str:
        data = {
            "id": meta.id,
            "status": meta.status,
            "name": meta.name,
            "description": meta.description,
            "type": meta.type,
            "dependencies": meta.dependencies,
            "parent": meta.parent,
        }
        return json.dumps(data, indent=2) + NEWLINE


_ORDER: dict[str, int] = {"mkdir": 0, "move": 1, "rmtree": 2, "write_record": 3, "write_file": 4, "unlink": 5}
