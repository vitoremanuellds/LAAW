"""Task ledger storage: all .laaw/ file I/O for the ledger, buffered.

TaskStore owns every path under the tasks root (records/, working folders,
notes, views). `load()` reads records into memory; mutations are recorded as
typed pending ops and applied only by `flush()`, so a failed command leaves
disk untouched.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from ..constants import (
    DEFAULT_TYPE,
    EMPTY,
    FOLDER_SEP,
    NEWLINE,
    RECORDS_FOLDER,
)
from .records import TaskRecord, slugify


@dataclass
class CreateFolder:
    """Create a working folder with its initial files."""

    folder: Path
    files: dict[str, str]


@dataclass
class MoveFolder:
    """Rename/move a working folder."""

    src: Path
    dst: Path


@dataclass
class RemoveFolder:
    """Remove a working folder tree."""

    folder: Path


@dataclass
class WriteRecord:
    """Write one record JSON into the flat records/ folder."""

    record: TaskRecord


@dataclass
class WriteFile:
    """Write a plain file (views, notes, config pointer)."""

    path: Path
    content: str


@dataclass
class DeleteFile:
    """Remove a single file (a record JSON)."""

    path: Path


Op = CreateFolder | MoveFolder | RemoveFolder | WriteRecord | WriteFile | DeleteFile


class TaskStore:
    """Reads the flat records/ ledger into memory; writes buffered state on flush."""

    root: Path
    _records: dict[str, TaskRecord]
    _ops: list[Op]

    def __init__(self, root: Path) -> None:
        self.root = root
        self._records = {}
        self._ops = []
        self.load()

    # --- path helpers ---

    def record_path(self, task_id: str) -> Path:
        """The records/<id>.json path — one flat folder for every task."""
        return self.root / RECORDS_FOLDER / f"{task_id}.json"

    def planned_folder(self, record: TaskRecord) -> Path:
        """The working folder path for a task (may not exist yet)."""
        base = self._base_for(record.parent)
        return base / f"{record.id}{FOLDER_SEP}{slugify(record.name)}"

    # --- core API ---

    def load(self) -> list[TaskRecord]:
        """Read all records from the flat records/ folder into memory."""
        self._records = {}
        records_dir = self.root / RECORDS_FOLDER
        if not records_dir.is_dir():
            return []
        for path in sorted(records_dir.glob("*.json")):
            record = self._load_record(path)
            if record is not None:
                self._records[record.id] = record
        return list(self._records.values())

    def get(self, task_id: str) -> TaskRecord:
        """Find a task by ID in the in-memory set. Raises KeyError."""
        return self._records[task_id]

    def all_records(self) -> list[TaskRecord]:
        """All in-memory records as a list."""
        return list(self._records.values())

    def record_ids(self) -> set[str]:
        """All in-memory record IDs."""
        return set(self._records)

    def add_record(self, record: TaskRecord) -> None:
        """Add a record to the in-memory set (no disk write)."""
        self._records[record.id] = record

    def remove_record(self, task_id: str) -> None:
        """Remove a record from the in-memory set."""
        del self._records[task_id]

    def children_of(self, parent_id: str) -> list[TaskRecord]:
        """Records whose parent is the given ID."""
        return [r for r in self._records.values() if r.parent == parent_id]

    # --- buffered mutations (applied on flush) ---

    def write_record(self, record: TaskRecord) -> None:
        """Buffer a record write (creates the records/ dir on flush)."""
        self._ops.append(WriteRecord(record))

    def create_folder(self, folder: Path, files: dict[str, str]) -> None:
        """Buffer working-folder creation with its initial files."""
        self._ops.append(CreateFolder(folder, files))

    def move_folder(self, src: Path, dst: Path) -> None:
        """Buffer a working-folder rename/move."""
        self._ops.append(MoveFolder(src, dst))

    def delete_folder(self, folder: Path) -> None:
        """Buffer a working-folder removal."""
        self._ops.append(RemoveFolder(folder))

    def write_file(self, path: Path, content: str) -> None:
        """Buffer a plain file write (views, notes)."""
        self._ops.append(WriteFile(path, content))

    def delete_file(self, path: Path) -> None:
        """Buffer a single-file removal (a record JSON)."""
        self._ops.append(DeleteFile(path))

    def flush(self) -> None:
        """Apply all buffered ops in order: folders first, then records, then files."""
        for op in sorted(self._ops, key=lambda o: _ORDER[type(o)]):
            self._apply(op)
        self._ops = []

    # --- private helpers ---

    def _apply(self, op: Op) -> None:
        """Apply a single typed buffered op."""
        if isinstance(op, CreateFolder):
            op.folder.mkdir(parents=True, exist_ok=False)
            for name, content in op.files.items():
                (op.folder / name).write_text(content)
        elif isinstance(op, MoveFolder):
            shutil.move(str(op.src), str(op.dst))
        elif isinstance(op, RemoveFolder):
            shutil.rmtree(op.folder)
        elif isinstance(op, WriteRecord):
            path = self.record_path(op.record.id)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(self._record_json(op.record))
        elif isinstance(op, WriteFile):
            op.path.parent.mkdir(parents=True, exist_ok=True)
            op.path.write_text(op.content)
        else:
            op.path.unlink()

    def _base_for(self, parent_id: str | None) -> Path:
        """The directory that contains a task's working folder (or its records)."""
        if parent_id is None:
            return self.root
        parent = self.get(parent_id)
        return self._base_for(parent.parent) / f"{parent.id}{FOLDER_SEP}{slugify(parent.name)}"

    def _load_record(self, path: Path) -> TaskRecord | None:
        try:
            data = json.loads(path.read_text())
            return TaskRecord(
                id=data["id"],
                status=data["status"],
                name=data["name"],
                description=data.get("description", EMPTY),
                type=data.get("type", DEFAULT_TYPE),
                dependencies=data.get("dependencies", []),
                parent=data.get("parent"),
                folder=path,
            )
        except (json.JSONDecodeError, KeyError):
            return None

    def _record_json(self, record: TaskRecord) -> str:
        data = {
            "id": record.id,
            "status": record.status,
            "name": record.name,
            "description": record.description,
            "type": record.type,
            "dependencies": record.dependencies,
            "parent": record.parent,
        }
        return json.dumps(data, indent=2) + NEWLINE


_ORDER: dict[type[Op], int] = {
    CreateFolder: 0,
    MoveFolder: 1,
    RemoveFolder: 2,
    WriteRecord: 3,
    WriteFile: 4,
    DeleteFile: 5,
}
