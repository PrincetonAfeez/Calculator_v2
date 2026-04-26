"""In-memory and optional on-disk REPL history."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    """One calculation recorded in history."""

    source: str
    outcome: str


def default_history_path() -> Path:
    """Return the default history file path."""

    return Path.home() / ".calc_history"


class HistoryManager:
    """Track calculations for the current session and optional persistence."""

    def __init__(self, path: Path | None = None, save_enabled: bool = True) -> None:
        """Initialize the history manager."""
        self.path = path or default_history_path()
        self.save_enabled = save_enabled
        self.entries: list[HistoryEntry] = []
        self._load()

    def add(self, source: str, outcome: str) -> None:
        """Record one completed command."""

        self.entries.append(HistoryEntry(source=source, outcome=outcome))

    def clear(self) -> None:
        """Clear in-memory history and the saved history file."""

        self.entries.clear()
        if self.path.exists():
            try:
                self.path.unlink()
            except OSError:
                pass

    def save(self) -> None:
        """Persist history as plain text."""
        if not self.save_enabled:
            return
        try:
            lines = [f"{entry.source} => {entry.outcome}" for entry in self.entries[-500:]]
            self.path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        except OSError:
            pass

    def format(self) -> str:
        """Return a numbered history listing."""
        if not self.entries:
            return "No history yet."
        return "\n".join(
            f"{index}. {entry.source} => {entry.outcome}"
            for index, entry in enumerate(self.entries, start=1)
        )

    def _load(self) -> None:
        """Load history from the saved file."""
        if not self.save_enabled or not self.path.exists():
            return
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return

        for line in lines[-500:]:
            source, separator, outcome = line.partition(" => ")
            if separator:
                self.entries.append(HistoryEntry(source=source, outcome=outcome))

