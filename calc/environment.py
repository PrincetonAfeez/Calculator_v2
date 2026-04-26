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
    parameters: list[str]
    body: ASTNode

