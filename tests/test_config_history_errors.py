"""Test configuration, history, and error handling."""

from __future__ import annotations

from pathlib import Path

from calc.config import load_config
from calc.errors import CalcError
from calc.history import HistoryManager


def test_config_loads_defaults_for_missing_or_bad_file(tmp_path: Path) -> None:
    missing = load_config(tmp_path / "missing.json")
    assert missing.precision == 28

    bad_path = tmp_path / ".calcrc"
    bad_path.write_text("{not-json", encoding="utf-8")
    bad = load_config(bad_path)
    assert bad.angle_mode == "rad"


def test_config_loads_and_validates_json(tmp_path: Path) -> None:
    path = tmp_path / ".calcrc"
    path.write_text(
        '{"precision": 500, "angle_mode": "DEG", "output_format": "fixed", "save_history": false}',
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.precision == 200
    assert config.angle_mode == "deg"
    assert config.output_format == "fixed"
    assert config.save_history is False


def test_config_ignores_invalid_typed_field_and_preserves_others(tmp_path: Path) -> None:
    path = tmp_path / ".calcrc"
    path.write_text(
        '{"precision": "not-a-number", "angle_mode": "DEG", "output_format": "scientific", "save_history": false}',
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.precision == 28
    assert config.angle_mode == "deg"
    assert config.output_format == "scientific"
    assert config.save_history is False


def test_history_saves_loads_and_clears(tmp_path: Path) -> None:
    path = tmp_path / "history.txt"
    history = HistoryManager(path=path, save_enabled=True)
    history.add("2 + 2", "4")
    history.save()

    restored = HistoryManager(path=path, save_enabled=True)
    assert restored.format() == "1. 2 + 2 => 4"

    restored.clear()
    assert restored.format() == "No history yet."
    assert not path.exists()


def test_error_render_includes_caret() -> None:
    error = CalcError("Something broke.", position=4)

    assert error.render("1 + * 2").splitlines() == [
        "CalcError: Something broke.",
        "1 + * 2",
        "    ^",
    ]

