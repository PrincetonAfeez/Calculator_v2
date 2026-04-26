from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    source: str
    outcome: str

def default_history_path() -> Path:
    return Path.home() / ".calc_history"

