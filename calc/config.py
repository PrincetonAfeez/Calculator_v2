from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


VALID_ANGLE_MODES = {"rad", "deg"}
VALID_OUTPUT_FORMATS = {"auto", "fixed", "scientific"}


@dataclass(slots=True)
class CalcConfig:
    precision: int = 28
    angle_mode: str = "rad"
    output_format: str = "auto"
    save_history: bool = True

    def validate(self) -> None:
        self.precision = max(1, min(int(self.precision), 200))
        if self.angle_mode not in VALID_ANGLE_MODES:
            self.angle_mode = "rad"
        if self.output_format not in VALID_OUTPUT_FORMATS:
            self.output_format = "auto"

def default_config_path() -> Path:
    return Path.home() / ".calcrc"
