"""Test the evaluator for the calculator."""

from __future__ import annotations

import pytest

from calc.engine import CalculatorSession
from calc.errors import DivisionByZeroError, EvaluationError, UndefinedVariableError


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("2 + 2 * 3", "8"),
        ("(2 + 2) * 3", "12"),
        ("-2^2", "-4"),
        ("2^-2", "0.25"),
        ("0.1 + 0.2", "0.3"),
        ("0xFF + 0b1 + 0o10", "264"),
        ("10 // 3", "3"),
        ("10 % 3", "1"),
    ],
)
def test_core_arithmetic(session: CalculatorSession, source: str, expected: str) -> None:
    result = session.execute(source)

    assert result is not None
    assert result.display == expected


def test_variables_ans_and_user_defined_functions(session: CalculatorSession) -> None:
    assert session.execute("x = 5").display == "5"  # type: ignore[union-attr]
    assert session.execute("x + 3").display == "8"  # type: ignore[union-attr]
    assert session.execute("f(n) = n^2 + 1").display == "Defined function f(n)."  # type: ignore[union-attr]
    assert session.execute("f(4)").display == "17"  # type: ignore[union-attr]
    assert session.execute("ans + 1").display == "18"  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("sqrt(81)", "9"),
        ("pow(2, 8)", "256"),
        ("factorial(5)", "120"),
        ("gcd(54, 24)", "6"),
        ("min(7, 3, 9)", "3"),
        ("max(7, 3, 9)", "9"),
        ("floor(2.9)", "2"),
        ("ceil(2.1)", "3"),
    ],
)
def test_builtin_math_functions(session: CalculatorSession, source: str, expected: str) -> None:
    result = session.execute(source)

    assert result is not None
    assert result.display == expected


def test_trig_degree_mode(session: CalculatorSession) -> None:
    session.set_angle_mode("deg")

    assert session.execute("sin(90)").display == "1"  # type: ignore[union-attr]


def test_errors_are_custom_and_recoverable(session: CalculatorSession) -> None:
    with pytest.raises(DivisionByZeroError):
        session.execute("10 / 0")

    with pytest.raises(UndefinedVariableError):
        session.execute("missing + 1")

    with pytest.raises(EvaluationError):
        session.execute("sqrt(-1)")

    assert session.execute("2 + 2").display == "4"  # type: ignore[union-attr]

