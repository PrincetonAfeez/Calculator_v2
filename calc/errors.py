"""Custom exception hierarchy for calculator failures."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class CalcError(Exception):
    """Base class for all user-facing calculator errors.

    Attributes:
        message: Human-readable explanation.
        position: Zero-based character offset in the input, when known.
    """

    message: str
    position: int | None = None

    def __str__(self) -> str:
        return self.message

    def render(self, source: str | None = None) -> str:
        """Return a friendly error message with an optional caret pointer."""

        label = self.__class__.__name__
        lines = [f"{label}: {self.message}"]

        if source is not None and self.position is not None:
            caret_at = max(0, min(self.position, len(source)))
            lines.append(source)
            lines.append(" " * caret_at + "^")

        return "\n".join(lines)


class LexerError(CalcError):
    """Raised when raw text cannot be converted into tokens."""


class ParseError(CalcError):
    """Raised when tokens do not match the calculator grammar."""


class EvaluationError(CalcError):
    """Raised when a valid expression cannot be evaluated."""


class DivisionByZeroError(EvaluationError):
    """Raised when a division-like operation receives zero as the divisor."""


class UndefinedVariableError(EvaluationError):
    """Raised when a variable name is not available in the environment."""

