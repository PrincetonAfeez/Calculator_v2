"""pytest configuration for the calculator package."""

from __future__ import annotations

from pathlib import Path

import pytest

from calc.config import CalcConfig
from calc.engine import CalculatorSession
from calc.history import HistoryManager


@pytest.fixture()
def session(tmp_path: Path) -> CalculatorSession:
    history = HistoryManager(path=tmp_path / "history.txt", save_enabled=False)
    return CalculatorSession(config=CalcConfig(save_history=False), history=history)

