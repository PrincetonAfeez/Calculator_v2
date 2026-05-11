"""Test additional engine, CLI, and error handling features."""

from __future__ import annotations

from calc.cli import main
from calc.engine import CalculatorSession
from calc.errors import EvaluationError


def test_engine_settings_and_clear(session: CalculatorSession) -> None:
    session.set_precision(5)
    session.set_output_format("fixed")
    session.execute("x = 1.2")

    assert session.variable_listing() == "ans = 1.20000\nx = 1.20000"

    session.clear_environment()
    assert session.variable_listing() == "ans = 0.00000"


def test_engine_rejects_invalid_settings(session: CalculatorSession) -> None:
    for action in (
        lambda: session.set_precision(0),
        lambda: session.set_angle_mode("turns"),
        lambda: session.set_output_format("compact"),
    ):
        try:
            action()
        except ValueError:
            pass
        else:
            raise AssertionError("Expected ValueError")


def test_evaluator_domain_and_definition_errors(session: CalculatorSession) -> None:
    for source in ("pi = 3", "sqrt(x) = x"):
        try:
            session.execute(source)
        except EvaluationError:
            pass
        else:
            raise AssertionError(f"Expected EvaluationError for {source}")

    assert session.execute("f(x) = x + 1").display == "Defined function f(x)."  # type: ignore[union-attr]

    for source in ("f()", "log(-1)", "pow(2, 10001)"):
        try:
            session.execute(source)
        except EvaluationError:
            pass
        else:
            raise AssertionError(f"Expected EvaluationError for {source}")


def test_cli_reports_bad_expression(capsys) -> None:
    exit_code = main(["3 + * 5"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "ParseError" in captured.err


def test_cli_reports_missing_script(capsys) -> None:
    exit_code = main(["-f", "does-not-exist.calc"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Could not read" in captured.err
