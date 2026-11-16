"""Unit tests for ConfigWriter (config pointer + central-repo folder setup)."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from laaw.constants import CONFIG_FILE, CONFIG_KEY_CENTRAL_REPO, CONFIG_KEY_PROJECT
from laaw.setup.config_writer import ConfigWriter


class ConfigWriterTest(unittest.TestCase):
    def test_given_base_when_write_then_pointer_file_with_shape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            ConfigWriter(base).write(Path("/central"), "proj")
            data: dict[str, str] = json.loads((base / ".laaw" / CONFIG_FILE).read_text())
            self.assertEqual(data[CONFIG_KEY_CENTRAL_REPO], "/central")
            self.assertEqual(data[CONFIG_KEY_PROJECT], "proj")

    def test_given_existing_pointer_when_write_then_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            writer = ConfigWriter(base)
            writer.write(Path("/c1"), "p1")
            writer.write(Path("/c2"), "p2")
            data: dict[str, str] = json.loads((base / ".laaw" / CONFIG_FILE).read_text())
            self.assertEqual(data[CONFIG_KEY_CENTRAL_REPO], "/c2")

    def test_given_central_with_mixed_dirs_when_listed_then_only_task_projects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            central = Path(tmp)
            (central / "a" / "tasks").mkdir(parents=True)
            (central / "b").mkdir()
            (central / "c" / "tasks").mkdir(parents=True)
            (central / "notadir").touch()
            projects = ConfigWriter.list_projects(central)
            self.assertEqual(projects, ["a", "c"])

    def test_given_missing_central_when_listed_then_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(ConfigWriter.list_projects(Path(tmp) / "nope"), [])

    def test_given_central_when_create_project_then_tasks_folder_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            central = Path(tmp)
            folder = ConfigWriter.create_project(central, "proj")
            self.assertTrue((central / "proj" / "tasks").is_dir())
            self.assertEqual(folder, central / "proj" / "tasks")

    def test_given_non_git_central_when_committed_then_no_git_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            central = Path(tmp) / "central"
            central.mkdir()
            ConfigWriter.create_project(central, "proj")
            ConfigWriter.commit_if_repo(central, "proj")
            self.assertFalse((central / ".git").exists())

    def test_given_git_central_with_changes_when_committed_then_commit_made(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            central = Path(tmp) / "central"
            central.mkdir()
            subprocess.run(("git", "init", "-q"), cwd=central, check=True, capture_output=True)
            subprocess.run(
                ("git", "config", "user.name", "t"), cwd=central, check=True, capture_output=True
            )
            subprocess.run(
                ("git", "config", "user.email", "t@t"), cwd=central, check=True, capture_output=True
            )
            (ConfigWriter.create_project(central, "proj") / "x").touch()
            ConfigWriter.commit_if_repo(central, "proj")
            log = subprocess.run(
                ("git", "log", "--oneline"), cwd=central, check=True, capture_output=True, text=True
            ).stdout
            self.assertIn("setup: create proj", log)

    def test_given_git_central_with_clean_staging_when_committed_then_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            central = Path(tmp) / "central"
            central.mkdir()
            subprocess.run(("git", "init", "-q"), cwd=central, check=True, capture_output=True)
            subprocess.run(
                ("git", "config", "user.name", "t"), cwd=central, check=True, capture_output=True
            )
            subprocess.run(
                ("git", "config", "user.email", "t@t"), cwd=central, check=True, capture_output=True
            )
            (ConfigWriter.create_project(central, "proj") / "x").touch()
            ConfigWriter.commit_if_repo(central, "proj")
            ConfigWriter.commit_if_repo(central, "proj")
            log = subprocess.run(
                ("git", "log", "--oneline"), cwd=central, check=True, capture_output=True, text=True
            ).stdout
            self.assertEqual(log.count("setup: create proj"), 1)


if __name__ == "__main__":
    import unittest

    unittest.main()
