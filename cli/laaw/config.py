"""Reads the .laaw/config.json central-repo pointer from the current directory."""

from __future__ import annotations

import json
from pathlib import Path

from .constants import (
    CONFIG_FILE,
    CONFIG_INVALID_JSON_MSG,
    CONFIG_KEY_CENTRAL_REPO,
    CONFIG_KEY_PROJECT,
    CONFIG_MISSING_KEY_MSG,
    CONFIG_MISSING_MSG,
    DOT_LAAW_DIR,
)


class ConfigError(Exception):
    """Raised when the config file is missing, invalid JSON, or missing keys."""


class Config:
    """The central-repo pointer stored at .laaw/config.json in a project.

    Shape: {"central_repo": "<path>", "project": "<folder>"}.
    The config file is the only pointer — there is no flag fallback.
    """

    path: Path
    central_repo: Path
    project: str

    def __init__(self, base: Path = Path()) -> None:
        self.path = base / DOT_LAAW_DIR / CONFIG_FILE
        if not self.path.is_file():
            raise ConfigError(CONFIG_MISSING_MSG.format(path=self.path))
        try:
            data = json.loads(self.path.read_text())
        except json.JSONDecodeError as e:
            raise ConfigError(CONFIG_INVALID_JSON_MSG.format(path=self.path)) from e
        if not isinstance(data, dict):
            raise ConfigError(CONFIG_INVALID_JSON_MSG.format(path=self.path))
        for key in (CONFIG_KEY_CENTRAL_REPO, CONFIG_KEY_PROJECT):
            if key not in data:
                raise ConfigError(CONFIG_MISSING_KEY_MSG.format(path=self.path, key=key))
        self.central_repo = Path(data[CONFIG_KEY_CENTRAL_REPO]).expanduser()
        self.project = str(data[CONFIG_KEY_PROJECT])
