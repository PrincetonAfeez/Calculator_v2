"""Test the command-line interface for the calculator."""

from __future__ import annotations

from pathlib import Path

from calc.cli import main


def test_cli_single_expression(capsys) -> None:
    exit_code = main(["2 + 2"])

    assert exit_code == 0
    assert capsys.readouterr().out.strip() == "4"


def test_cli_script_mode(tmp_path: Path, capsys) -> None:
    script = tmp_path / "script.calc"
    script.write_text("x = 10\nx * 3\n", encoding="utf-8")

    exit_code = main(["-f", str(script)])

    assert exit_code == 0
    assert capsys.readouterr().out.splitlines() == ["10", "30"]

