"""Configuration loading for the calculator."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


VALID_ANGLE_MODES = {"rad", "deg"}
VALID_OUTPUT_FORMATS = {"auto", "fixed", "scientific"}


@dataclass(slots=True)
class CalcConfig:
    """Runtime configuration for a calculator session."""

    precision: int = 28
    angle_mode: str = "rad"
    output_format: str = "auto"
    save_history: bool = True

    def validate(self) -> None:
        """Clamp or normalize values that come from user-editable config."""

        self.precision = max(1, min(int(self.precision), 200))
        if self.angle_mode not in VALID_ANGLE_MODES:
            self.angle_mode = "rad"
        if self.output_format not in VALID_OUTPUT_FORMATS:
            self.output_format = "auto"


def default_config_path() -> Path:
    """Return the default JSON config path."""

    return Path.home() / ".calcrc"


def load_config(path: Path | None = None) -> CalcConfig:
    """Load configuration from JSON, falling back to defaults.

    A bad config file should not stop the calculator from launching. This function
    intentionally treats invalid JSON the same as a missing file.
    """

    config_path = path or default_config_path()
    config = CalcConfig()

    if not config_path.exists():
        return config

    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return config

    if isinstance(raw, dict):
        _apply_dict(config, raw)

    config.validate()
    return config


def _apply_dict(config: CalcConfig, raw: dict[str, Any]) -> None:
    """Apply dictionary values to the config object."""
    if "precision" in raw:
        try:
            config.precision = int(raw["precision"])
        except (TypeError, ValueError):
            pass
    if "angle_mode" in raw:
        config.angle_mode = str(raw["angle_mode"]).lower()
    if "output_format" in raw:
        config.output_format = str(raw["output_format"]).lower()
    if "save_history" in raw:
        config.save_history = bool(raw["save_history"])

