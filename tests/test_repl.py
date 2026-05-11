"""Test the REPL for the calculator."""

from __future__ import annotations

import builtins

from calc.engine import CalculatorSession
from calc.repl import REPL


def test_repl_commands(session: CalculatorSession) -> None:
    repl = REPL(session)

    assert "Available commands" in repl._handle_command("help")
    assert repl._handle_command("set precision 12") == "Precision set to 12."
    assert repl._handle_command("set PRECISION 10") == "Precision set to 10."
    assert repl._handle_command("set angle deg") == "Angle mode set to deg."
    assert repl._handle_command("set ANGLE rad") == "Angle mode set to rad."
    assert repl._handle_command("set format scientific") == "Output format set to scientific."
    assert repl._handle_command("set FORMAT fixed") == "Output format set to fixed."
    assert repl._handle_command("set nonsense value") == "Unknown setting. Use precision, angle, or format."
    assert "Usage:" in repl._handle_command("set precision")

    session.execute("x = 5")
    assert "x =" in repl._handle_command("vars")
    assert repl._handle_command("history") != "No history yet."
    assert repl._handle_command("clear history") == "History cleared."
    assert repl._handle_command("clear") == "Environment cleared."
    assert repl._handle_command("quit") == "Goodbye."
    assert repl.running is False


def test_repl_handle_line_prints_results_and_errors(session: CalculatorSession, capsys) -> None:
    repl = REPL(session)

    repl._handle_line("2 + 2")
    repl._handle_line("3 + * 5")

    output = capsys.readouterr().out
    assert "4" in output
    assert "ParseError" in output
    assert "^" in output


def test_repl_run_exits_cleanly(
    session: CalculatorSession,
    monkeypatch,
    capsys,
) -> None:
    inputs = iter(["2 + 2", "exit"])

    def fake_input(prompt: str) -> str:
        print(prompt, end="")
        return next(inputs)

    monkeypatch.setattr(builtins, "input", fake_input)

    exit_code = REPL(session).run()

    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Calculator" in output
    assert "4" in output
    assert "Goodbye." in output

