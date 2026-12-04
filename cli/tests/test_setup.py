"""Unit tests for the Setup orchestrator."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from laaw.constants import (
    AGENTS_MD_BEGIN,
    CENTRAL_PATH_PROMPT,
    CONFIG_FILE,
    DOT_LAAW_DIR,
    TASKS_FOLDER,
    TASKS_INDEX_FILE,
    WORKFLOW_FOLDER,
)
from laaw.ledger.storage import TaskStore
from laaw.paths import CheckoutRoot
from laaw.setup.setup import run_setup


def _fake_checkout(root: Path) -> CheckoutRoot:
    (root / "workflow").mkdir(parents=True)
    (root / "workflow" / "workflow.md").write_text("workflow source\n")
    (root / "skills" / "demo").mkdir(parents=True)
    (root / "skills" / "demo" / "SKILL.md").write_text("# demo\n")
    return CheckoutRoot(repo_root=root)


def _read_pointer(target: Path) -> dict[str, str]:
    return json.loads((target / DOT_LAAW_DIR / CONFIG_FILE).read_text())


class SetupTest(unittest.TestCase):
    def test_given_flags_when_run_then_all_artifacts_created(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            central = root / "central"

            run_setup(paths, target, tasks_repo=str(central), prompt=lambda q: "myproj")

            self.assertTrue((target / DOT_LAAW_DIR / WORKFLOW_FOLDER / "workflow.md").is_file())
            self.assertTrue((target / DOT_LAAW_DIR / "tasks" / TASKS_INDEX_FILE).is_file())
            self.assertTrue((target / DOT_LAAW_DIR / "context" / "_index.md").is_file())
            self.assertTrue((target / ".agents" / "skills" / "demo" / "SKILL.md").is_file())
            self.assertIn(AGENTS_MD_BEGIN, (target / "AGENTS.md").read_text())
            self.assertTrue((central / "myproj" / "tasks").is_dir())
            pointer = _read_pointer(target)
            self.assertEqual(pointer["project"], "myproj")
            self.assertEqual(Path(pointer["central_repo"]), central)

    def test_given_setup_project_when_run_again_then_markers_once_and_config_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            central = root / "central"

            run_setup(paths, target, tasks_repo=str(central), prompt=lambda q: "myproj")
            pointer_before = (target / DOT_LAAW_DIR / CONFIG_FILE).read_text()
            run_setup(paths, target, tasks_repo=str(central), prompt=lambda q: "myproj")

            content = (target / "AGENTS.md").read_text()
            self.assertEqual(content.count(AGENTS_MD_BEGIN), 1)
            self.assertEqual((target / DOT_LAAW_DIR / CONFIG_FILE).read_text(), pointer_before)

    def test_given_skip_prompt_when_run_then_no_config_written(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()

            run_setup(paths, target, prompt=lambda q: "")

            self.assertFalse((target / DOT_LAAW_DIR / CONFIG_FILE).exists())
            self.assertTrue((target / "AGENTS.md").is_file())

    def test_given_workflow_flag_when_run_then_custom_dest_used(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            central = root / "central"

            run_setup(paths, target, workflow=str(target / "wf"), tasks_repo=str(central), prompt=lambda q: "p")

            self.assertTrue((target / "wf" / "workflow.md").is_file())
            self.assertFalse((target / DOT_LAAW_DIR / WORKFLOW_FOLDER).exists())

    def test_given_no_agents_md_when_run_then_no_agents_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            central = root / "central"

            run_setup(paths, target, no_agents_md=True, tasks_repo=str(central), prompt=lambda q: "p")

            self.assertFalse((target / "AGENTS.md").exists())

    def test_given_existing_project_when_run_then_pick_by_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            central = root / "central"
            (central / "existing" / "tasks").mkdir(parents=True)

            run_setup(paths, target, tasks_repo=str(central), prompt=lambda q: "1")

            self.assertEqual(_read_pointer(target)["project"], "existing")

    def test_given_tasks_dir_flag_when_run_then_no_project_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            central = root / "central"

            def prompt(question: str) -> str:
                raise AssertionError("prompt not expected: " + question)

            run_setup(paths, target, tasks_repo=str(central), tasks_dir="fixed", prompt=prompt)

            self.assertEqual(_read_pointer(target)["project"], "fixed")
            self.assertTrue((central / "fixed" / "tasks").is_dir())

    def test_given_existing_config_when_run_then_no_central_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            (target / DOT_LAAW_DIR).mkdir(parents=True)
            (target / DOT_LAAW_DIR / CONFIG_FILE).write_text(json.dumps({"central_repo": str(root / "central"), "project": "p"}))
            central = root / "central"
            (central / "p" / "tasks").mkdir(parents=True)

            def prompt(question: str) -> str:
                if question == CENTRAL_PATH_PROMPT:
                    raise AssertionError("central path prompt was asked: " + question)
                return "1"

            run_setup(paths, target, prompt=prompt)

            self.assertEqual(_read_pointer(target)["project"], "p")


class SetupStoreTests(unittest.TestCase):
    def test_given_store_when_cancel_at_central_then_skeleton_written_config_absent(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            store = TaskStore(target / DOT_LAAW_DIR / TASKS_FOLDER)
            # Act: prompt returns empty (cancel at central path)
            run_setup(paths, target, prompt=lambda q: "", store=store)
            store.flush()
            # Assert: skeleton written by workflow sync
            self.assertTrue((target / DOT_LAAW_DIR / TASKS_FOLDER / TASKS_INDEX_FILE).is_file())
            self.assertTrue((target / DOT_LAAW_DIR / "context" / "_index.md").is_file())
            # But config pointer NOT written (cancel before that step)
            self.assertFalse((target / DOT_LAAW_DIR / CONFIG_FILE).exists())

    def test_given_store_when_full_setup_then_config_written_via_store(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = _fake_checkout(root)
            target = root / "project"
            target.mkdir()
            central = root / "central"
            store = TaskStore(target / DOT_LAAW_DIR / TASKS_FOLDER)
            # Act
            run_setup(paths, target, tasks_repo=str(central), store=store, prompt=lambda q: "myproj")
            store.flush()
            # Assert: config pointer written via store
            self.assertTrue((target / DOT_LAAW_DIR / CONFIG_FILE).is_file())
            ptr = _read_pointer(target)
            self.assertEqual(ptr["project"], "myproj")
            self.assertEqual(Path(ptr["central_repo"]), central)


if __name__ == "__main__":
    unittest.main()
