"""Test the formatter for the calculator."""

from __future__ import annotations

from decimal import Decimal

from calc.formatter import Formatter


def test_auto_formatting_strips_trailing_zeroes() -> None:
    formatter = Formatter(precision=10)

    assert formatter.format(Decimal("12.3400")) == "12.34"
    assert formatter.format(Decimal("0.00000012")) == "1.2E-7"


def test_fixed_and_scientific_formatting() -> None:
    formatter = Formatter(precision=3, output_format="fixed")
    assert formatter.format(Decimal("2.5")) == "2.500"

    formatter.set_output_format("scientific")
    assert formatter.format(Decimal("2500")) == "2.50E+3"
