"""Session state for variables, constants, and user-defined functions."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from calc.ast_nodes import ASTNode
from calc.errors import EvaluationError, UndefinedVariableError


CONSTANTS: dict[str, Decimal] = {
    "pi": Decimal("3.1415926535897932384626433832795028841971693993751"),
    "e": Decimal("2.7182818284590452353602874713526624977572470937000"),
    "tau": Decimal("6.2831853071795864769252867665590057683943387987502"),
    "inf": Decimal("Infinity"),
}


@dataclass(slots=True)
class UserFunction:
    """A simple user-defined function stored as an AST body."""

    parameters: list[str]
    body: ASTNode


class Environment:
    """Mutable calculator environment."""

    def __init__(self, precision: int = 28, angle_mode: str = "rad") -> None:
        self.precision = precision
        self.angle_mode = angle_mode
        self.variables: dict[str, Decimal] = {"ans": Decimal("0")}
        self.functions: dict[str, UserFunction] = {}

    @property
    def constants(self) -> dict[str, Decimal]:
        """Return built-in constants."""

        return CONSTANTS

    def get_variable(self, name: str, position: int | None = None) -> Decimal:
        """Read a variable or constant by name."""

        if name in self.variables:
            return self.variables[name]
        if name in self.constants:
            return self.constants[name]
        raise UndefinedVariableError(f"Undefined variable {name!r}.", position)

    def set_variable(self, name: str, value: Decimal, position: int | None = None) -> None:
        """Store a user variable."""

        if name in self.constants:
            raise EvaluationError(f"Cannot assign to constant {name!r}.", position)
        self.variables[name] = value

    def set_answer(self, value: Decimal) -> None:
        """Update the automatic ``ans`` variable."""

        self.variables["ans"] = value

    def set_function(self, name: str, function: UserFunction, position: int | None = None) -> None:
        """Store a user-defined function."""

        if name in self.constants:
            raise EvaluationError(f"Cannot define a function named {name!r}.", position)
        self.functions[name] = function

    def clear(self) -> None:
        """Reset user state while keeping built-in constants."""

        self.variables = {"ans": Decimal("0")}
        self.functions.clear()

    def visible_variables(self) -> dict[str, Decimal]:
        """Return variables that should appear in the REPL ``vars`` command."""

        return dict(self.variables)

