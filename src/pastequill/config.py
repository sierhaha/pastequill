"""Configuration handling for PasteQuill.

Effective configuration = built-in defaults + ``<data_dir>/config.json``.
The data directory is ``%LOCALAPPDATA%\\PasteQuill`` on Windows, or the
directory named by the ``PASTEQUILL_HOME`` environment variable.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

APP_NAME = "PasteQuill"
ENV_HOME = "PASTEQUILL_HOME"


class ConfigError(ValueError):
    """Raised when the configuration file cannot be read or is invalid."""


@dataclass
class Config:
    """User-tunable settings. All fields are documented in the README."""

    # Maximum number of clips kept. Pinned clips count toward this budget but are
    # never pruned. The newest unpinned clip is always kept, so the store can
    # exceed max_items when pinned clips fill the budget. 0 disables count-based
    # pruning.
    max_items: int = 2000
    # Unpinned clips older than this are deleted. 0 disables age-based pruning.
    retention_days: int = 90
    # Any single clip longer than this is skipped ("max_chars": 200_000 by default).
    max_chars: int = 200_000
    # How often the watcher checks the Windows clipboard sequence number.
    poll_interval_ms: int = 250
    # Global hotkey that opens the search palette, e.g. "win+alt+v", "ctrl+shift+v".
    hotkey: str = "win+alt+v"
    # Regular expressions; clips matching any of them are not saved.
    ignore_patterns: list[str] = field(default_factory=list)
    # When true, choosing an entry re-focuses the previous window and sends Ctrl+V.
    auto_paste: bool = False
    # How many entries the search palette shows at most.
    palette_limit: int = 50

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_INT_RANGES: dict[str, tuple[int, int]] = {
    "max_items": (0, 10_000_000),
    "retention_days": (0, 36_500),
    "max_chars": (1, 100_000_000),
    "poll_interval_ms": (50, 60_000),
    "palette_limit": (1, 200),
}


def validate_config(cfg: Config) -> Config:
    """Validate a Config instance in place and return it."""
    for name, (low, high) in _INT_RANGES.items():
        value = getattr(cfg, name)
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"'{name}' must be an integer, got {value!r}")
        if not low <= value <= high:
            raise ConfigError(f"'{name}' must be between {low} and {high}, got {value}")

    if not isinstance(cfg.hotkey, str):
        raise ConfigError("'hotkey' must be a string such as 'win+alt+v' (or '' to disable)")
    if cfg.hotkey.strip():
        from .hotkey import parse_hotkey

        try:
            parse_hotkey(cfg.hotkey)
        except ValueError as exc:
            raise ConfigError(
                f"'hotkey' is not valid: {cfg.hotkey!r} ({exc}); "
                "use e.g. 'win+alt+v' or '' to disable"
            ) from exc
    if not isinstance(cfg.auto_paste, bool):
        raise ConfigError("'auto_paste' must be true or false")
    if not isinstance(cfg.ignore_patterns, list) or not all(
        isinstance(p, str) for p in cfg.ignore_patterns
    ):
        raise ConfigError("'ignore_patterns' must be a list of regular expression strings")
    for pattern in cfg.ignore_patterns:
        try:
            re.compile(pattern)
        except re.error as exc:
            raise ConfigError(f"Invalid regular expression in ignore_patterns: {pattern!r} ({exc})") from exc
    return cfg


def data_home() -> Path:
    """Return the data directory (honours ``PASTEQUILL_HOME``)."""
    override = os.environ.get(ENV_HOME)
    if override:
        return Path(override).expanduser()
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / APP_NAME
        return Path.home() / "AppData" / "Local" / APP_NAME
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "pastequill"


def config_path(home: Path | None = None) -> Path:
    return (Path(home) if home is not None else data_home()) / "config.json"


def db_path(home: Path | None = None) -> Path:
    return (Path(home) if home is not None else data_home()) / "clips.db"


def pid_path(home: Path | None = None) -> Path:
    return (Path(home) if home is not None else data_home()) / "daemon.pid"


def ensure_home(home: Path | None = None) -> Path:
    """Create the data directory if needed and return it."""
    path = Path(home) if home is not None else data_home()
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_config(home: Path | None = None) -> Config:
    """Load and validate configuration. Missing file means built-in defaults."""
    path = config_path(home)
    if not path.exists():
        return Config()
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError(f"{path} must contain a JSON object")
    known = {f.name for f in fields(Config)}
    unknown = sorted(set(raw) - known)
    if unknown:
        raise ConfigError(f"Unknown setting(s) in {path}: {', '.join(unknown)}")
    try:
        cfg = Config(**raw)
    except TypeError as exc:  # defensive; unknown keys are checked above
        raise ConfigError(f"Invalid settings in {path}: {exc}") from exc
    return validate_config(cfg)
