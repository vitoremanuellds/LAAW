"""Reads the .laaw/config.json central-repo pointer from the current directory."""

from __future__ import annotations

import json
from dataclasses import dataclass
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


@dataclass(frozen=True)
class Config:
    """The central-repo pointer stored at .laaw/config.json in a project.

    Shape: {"central_repo": "<path>", "project": "<folder>"}.
    The config file is the only pointer — there is no flag fallback.
    """

    path: Path
    central_repo: Path
    project: str


def load_config(base: Path = Path()) -> Config:
    """Read and validate the config pointer at <base>/.laaw/config.json."""
    path = base / DOT_LAAW_DIR / CONFIG_FILE
    if not path.is_file():
        raise ConfigError(CONFIG_MISSING_MSG.format(path=path))
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise ConfigError(CONFIG_INVALID_JSON_MSG.format(path=path)) from e
    if not isinstance(data, dict):
        raise ConfigError(CONFIG_INVALID_JSON_MSG.format(path=path))
    for key in (CONFIG_KEY_CENTRAL_REPO, CONFIG_KEY_PROJECT):
        if key not in data:
            raise ConfigError(CONFIG_MISSING_KEY_MSG.format(path=path, key=key))
    return Config(
        path=path,
        central_repo=Path(str(data[CONFIG_KEY_CENTRAL_REPO])).expanduser(),
        project=str(data[CONFIG_KEY_PROJECT]),
    )
