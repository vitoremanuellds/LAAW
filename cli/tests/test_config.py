"""Tests for the Config class."""

import tempfile
import unittest
from pathlib import Path

from laaw.config import Config, ConfigError, load_config
from laaw.constants import CONFIG_FILE, DOT_LAAW_DIR


class ConfigTests(unittest.TestCase):
    def _write_config(self, tmp: Path, text: str) -> Path:
        (tmp / DOT_LAAW_DIR).mkdir(parents=True)
        config_path = tmp / DOT_LAAW_DIR / CONFIG_FILE
        config_path.write_text(text)
        return config_path

    def test_given_valid_config_when_loaded_then_exposes_pointer(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._write_config(target, '{"central_repo": "/c/central", "project": "proj-a"}')
            # Act
            config = load_config(target)
            # Assert
            self.assertEqual(config.central_repo, Path("/c/central"))
            self.assertEqual(config.project, "proj-a")
            self.assertEqual(config.path, target / DOT_LAAW_DIR / CONFIG_FILE)

    def test_given_missing_file_when_loaded_then_raises_config_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # Act
            with self.assertRaises(ConfigError) as ctx:
                load_config(target)
            # Assert
            self.assertIn("config file not found", str(ctx.exception))

    def test_given_invalid_json_when_loaded_then_raises_config_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._write_config(target, "{not json")
            # Act
            with self.assertRaises(ConfigError) as ctx:
                load_config(target)
            # Assert
            self.assertIn("invalid JSON", str(ctx.exception))

    def test_given_missing_key_when_loaded_then_raises_config_error_naming_key(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._write_config(target, '{"project": "proj-a"}')
            # Act
            with self.assertRaises(ConfigError) as ctx:
                load_config(target)
            # Assert
            self.assertIn("central_repo", str(ctx.exception))

    def test_given_non_dict_json_when_loaded_then_raises_config_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._write_config(target, "[1, 2, 3]")
            # Act
            with self.assertRaises(ConfigError) as ctx:
                load_config(target)
            # Assert
            self.assertIn("invalid JSON", str(ctx.exception))

    def test_given_non_string_value_when_loaded_then_raises_config_error(self) -> None:
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            self._write_config(target, '{"central_repo": 42, "project": "proj-a"}')
            # Act
            with self.assertRaises(ConfigError) as ctx:
                load_config(target)
            # Assert
            self.assertIn("invalid JSON", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
