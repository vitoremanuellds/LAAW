"""Unit tests for AgentsMdSection (the AGENTS.md marker section)."""

from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import TestCase

from laaw.constants import AGENTS_MD_BEGIN, AGENTS_MD_CONTENT, AGENTS_MD_END
from laaw.setup.agents_md import apply_agents_md_section


class AgentsMdSectionTest(TestCase):
    def test_given_missing_file_when_applied_then_created_with_markers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            apply_agents_md_section(path)
            content = path.read_text()
            self.assertIn(AGENTS_MD_BEGIN, content)
            self.assertIn(AGENTS_MD_END, content)
            self.assertIn(AGENTS_MD_CONTENT.splitlines()[0], content)

    def test_given_file_without_markers_when_applied_then_appended(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            original = "# Project\n\nSome notes.\n"
            path.write_text(original)
            apply_agents_md_section(path)
            content = path.read_text()
            self.assertTrue(content.startswith(original))
            self.assertIn(AGENTS_MD_BEGIN, content)
            self.assertEqual(content.count(AGENTS_MD_BEGIN), 1)

    def test_given_file_with_markers_when_applied_then_section_replaced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            old = f"{AGENTS_MD_BEGIN}\nold section body\n{AGENTS_MD_END}\n"
            path.write_text(f"# Project\n\n{old}\n")
            apply_agents_md_section(path)
            content = path.read_text()
            self.assertNotIn("old section body", content)
            self.assertIn("Tool Usage Transparency", content)
            self.assertEqual(content.count(AGENTS_MD_BEGIN), 1)

    def test_given_replaced_file_when_applied_then_content_after_marker_intact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            tail = "\n## Extra section\n\nKeep me.\n"
            path.write_text(f"# Project\n\n{AGENTS_MD_BEGIN}\nold\n{AGENTS_MD_END}\n{tail}")
            apply_agents_md_section(path)
            content = path.read_text()
            self.assertTrue(content.endswith(tail))
            self.assertEqual(content.count(AGENTS_MD_BEGIN), 1)

    def test_given_applied_file_when_applied_again_then_section_not_duplicated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            apply_agents_md_section(path)
            apply_agents_md_section(path)
            content = path.read_text()
            self.assertEqual(content.count(AGENTS_MD_BEGIN), 1)
            self.assertEqual(content.count(AGENTS_MD_END), 1)

    def test_given_file_without_trailing_newline_when_applied_then_newline_added(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "AGENTS.md"
            path.write_text("no newline at end")
            apply_agents_md_section(path)
            content = path.read_text()
            self.assertIn("no newline at end\n", content)
            self.assertTrue(content.startswith("no newline at end\n"))
            self.assertIn(AGENTS_MD_BEGIN, content)
