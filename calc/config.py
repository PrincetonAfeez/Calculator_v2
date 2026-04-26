from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


VALID_ANGLE_MODES = {"rad", "deg"}
VALID_OUTPUT_FORMATS = {"auto", "fixed", "scientific"}

