from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    source: str
    outcome: str

def default_history_path() -> Path:
    return Path.home() / ".calc_history"


class HistoryManager:
    def __init__(self, path: Path | None = None, save_enabled: bool = True) -> None:
        self.path = path or default_history_path()
        self.save_enabled = save_enabled
        self.entries: list[HistoryEntry] = []
        self._load()

    def add(self, source: str, outcome: str) -> None:
        self.entries.append(HistoryEntry(source=source, outcome=outcome))

    def clear(self) -> None:
        self.entries.clear()
        if self.path.exists():
            try:
                self.path.unlink()
            except OSError:
                pass

