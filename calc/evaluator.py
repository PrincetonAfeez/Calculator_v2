"""Tree-walking evaluator for calculator AST nodes."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import (
    Decimal,
    DivisionByZero as DecimalDivisionByZero,
    InvalidOperation,
    ROUND_CEILING,
    ROUND_FLOOR,
    localcontext,
)
from typing import Callable

from calc.ast_nodes import (
    AssignmentNode,
    BinaryOpNode,
    FunctionCallNode,
    FunctionDefinitionNode,
    NumberNode,
    UnaryOpNode,
    VariableNode,
)
from calc.environment import Environment, UserFunction
from calc.errors import DivisionByZeroError, EvaluationError
from calc.tokens import TokenType


BuiltinFunction = Callable[[list[Decimal], int], Decimal]


@dataclass(frozen=True, slots=True)
class FunctionDefinitionResult:
    """Returned after a user-defined function is stored."""

    name: str
    parameters: list[str]


EvaluationResult = Decimal | FunctionDefinitionResult


class Evaluator:
    """Evaluate AST nodes against an environment."""

    def __init__(self, environment: Environment) -> None:
        self.environment = environment
        self._local_scopes: list[dict[str, Decimal]] = []
        self.builtins: dict[str, BuiltinFunction] = {
            "abs": self._fn_abs,
            "round": self._fn_round,
            "floor": self._fn_floor,
            "ceil": self._fn_ceil,
            "sqrt": self._fn_sqrt,
            "pow": self._fn_pow,
            "min": self._fn_min,
            "max": self._fn_max,
            "factorial": self._fn_factorial,
            "gcd": self._fn_gcd,
            "log": self._fn_log,
            "log10": self._fn_log10,
            "log2": self._fn_log2,
            "sin": self._fn_sin,
            "cos": self._fn_cos,
            "tan": self._fn_tan,
        }

    def evaluate(self, node: object) -> EvaluationResult:
        """Evaluate an AST node."""

        return node.accept(self)  # type: ignore[attr-defined]

    def visit_number(self, node: NumberNode) -> Decimal:
        return node.value

    def visit_binary(self, node: BinaryOpNode) -> Decimal:
        left = self._ensure_decimal(node.left.accept(self), node.position)
        right = self._ensure_decimal(node.right.accept(self), node.position)

        try:
            with localcontext() as context:
                context.prec = self.environment.precision
                match node.operator.type:
                    case TokenType.PLUS:
                        return left + right
                    case TokenType.MINUS:
                        return left - right
                    case TokenType.STAR:
                        return left * right
                    case TokenType.SLASH:
                        self._guard_zero(right, node.operator.position)
                        return left / right
                    case TokenType.DOUBLE_SLASH:
                        self._guard_zero(right, node.operator.position)
                        return left // right
                    case TokenType.PERCENT:
                        self._guard_zero(right, node.operator.position)
                        return left % right
                    case TokenType.POWER:
                        return self._power(left, right, node.operator.position)
        except DecimalDivisionByZero as exc:
            raise DivisionByZeroError("Division by zero.", node.operator.position) from exc
        except (InvalidOperation, OverflowError, ValueError) as exc:
            raise EvaluationError(str(exc) or "Invalid arithmetic operation.", node.position) from exc

        raise EvaluationError(f"Unsupported operator {node.operator.lexeme!r}.", node.operator.position)

    def visit_unary(self, node: UnaryOpNode) -> Decimal:
        value = self._ensure_decimal(node.operand.accept(self), node.position)
        if node.operator.type == TokenType.MINUS:
            return -value
        if node.operator.type == TokenType.PLUS:
            return value
        raise EvaluationError(f"Unsupported unary operator {node.operator.lexeme!r}.", node.position)

    def visit_variable(self, node: VariableNode) -> Decimal:
        for scope in reversed(self._local_scopes):
            if node.name in scope:
                return scope[node.name]
        return self.environment.get_variable(node.name, node.position)

    def visit_function_call(self, node: FunctionCallNode) -> Decimal:
        arguments = [self._ensure_decimal(argument.accept(self), node.position) for argument in node.arguments]

        if node.name in self.builtins:
            return self.builtins[node.name](arguments, node.position)

        if node.name in self.environment.functions:
            return self._call_user_function(node.name, self.environment.functions[node.name], arguments, node)

        raise EvaluationError(f"Undefined function {node.name!r}.", node.position)

    def visit_assignment(self, node: AssignmentNode) -> Decimal:
        value = self._ensure_decimal(node.expression.accept(self), node.position)
        self.environment.set_variable(node.name, value, node.position)
        return value

    def visit_function_definition(self, node: FunctionDefinitionNode) -> FunctionDefinitionResult:
        if node.name in self.builtins:
            raise EvaluationError(f"Cannot redefine built-in function {node.name!r}.", node.position)

        self.environment.set_function(
            node.name,
            UserFunction(parameters=node.parameters, body=node.body),
            node.position,
        )
        return FunctionDefinitionResult(name=node.name, parameters=node.parameters)

    def _call_user_function(
        self,
        name: str,
        function: UserFunction,
        arguments: list[Decimal],
        node: FunctionCallNode,
    ) -> Decimal:
        if len(arguments) != len(function.parameters):
            raise EvaluationError(
                f"Function {name!r} expects {len(function.parameters)} argument(s), "
                f"got {len(arguments)}.",
                node.position,
            )

        local_scope = dict(zip(function.parameters, arguments, strict=True))
        self._local_scopes.append(local_scope)
        try:
            return self._ensure_decimal(function.body.accept(self), node.position)
        finally:
            self._local_scopes.pop()

    def _power(self, left: Decimal, right: Decimal, position: int) -> Decimal:
        if right.is_finite() and right == right.to_integral_value():
            exponent = int(right)
            if abs(exponent) > 10_000:
                raise EvaluationError("Exponent is too large.", position)
            return left**exponent

        if not left.is_finite() or not right.is_finite():
            raise EvaluationError("Non-integer powers require finite numbers.", position)
        if left <= 0:
            raise EvaluationError("Non-integer powers require a positive base.", position)

        with localcontext() as context:
            context.prec = self.environment.precision + 8
            result = (right * left.ln()).exp()
            context.prec = self.environment.precision
            return +result

    def _guard_zero(self, value: Decimal, position: int) -> None:
        if value.is_zero():
            raise DivisionByZeroError("Division by zero.", position)

    def _ensure_decimal(self, value: EvaluationResult, position: int) -> Decimal:
        if isinstance(value, Decimal):
            return value
        raise EvaluationError("Expected a numeric expression.", position)

    def _require_arity(self, name: str, arguments: list[Decimal], expected: int, position: int) -> None:
        if len(arguments) != expected:
            raise EvaluationError(f"{name} expects {expected} argument(s).", position)

    def _require_range(
        self,
        name: str,
        arguments: list[Decimal],
        minimum: int,
        maximum: int,
        position: int,
    ) -> None:
        if not minimum <= len(arguments) <= maximum:
            raise EvaluationError(f"{name} expects between {minimum} and {maximum} argument(s).", position)

    def _require_minimum(self, name: str, arguments: list[Decimal], minimum: int, position: int) -> None:
        if len(arguments) < minimum:
            raise EvaluationError(f"{name} expects at least {minimum} argument(s).", position)

    def _as_int(self, value: Decimal, name: str, position: int) -> int:
        if not value.is_finite() or value != value.to_integral_value():
            raise EvaluationError(f"{name} requires integer arguments.", position)
        return int(value)

    def _positive_decimal(self, value: Decimal, name: str, position: int) -> Decimal:
        if value <= 0:
            raise EvaluationError(f"{name} domain error: value must be positive.", position)
        return value

    def _decimal_pi(self) -> Decimal:
        return self.environment.constants["pi"]

    def _angle_as_decimal_radians(self, value: Decimal) -> Decimal:
        if self.environment.angle_mode == "deg":
            return value * self._decimal_pi() / Decimal(180)
        return value

    def _normalize_radians(self, radians: Decimal) -> Decimal:
        tau = self.environment.constants["tau"]
        with localcontext() as context:
            context.prec = self.environment.precision + 8
            normalized = radians % tau
            if normalized > self._decimal_pi():
                normalized -= tau
            context.prec = self.environment.precision
            return +normalized

    def _decimal_sin(self, radians: Decimal, position: int) -> Decimal:
        x = self._normalize_radians(radians)
        with localcontext() as context:
            context.prec = self.environment.precision + 8
            epsilon = Decimal(10) ** (-(self.environment.precision + 4))
            term = x
            result = x
            n = 1
            while True:
                denominator = Decimal((2 * n) * (2 * n + 1))
                term = -term * x * x / denominator
                result += term
                if abs(term) < epsilon:
                    break
                n += 1
                if n > 2000:
                    raise EvaluationError("sin did not converge.", position)
            context.prec = self.environment.precision
            return +result

    def _decimal_cos(self, radians: Decimal, position: int) -> Decimal:
        x = self._normalize_radians(radians)
        with localcontext() as context:
            context.prec = self.environment.precision + 8
            epsilon = Decimal(10) ** (-(self.environment.precision + 4))
            term = Decimal(1)
            result = Decimal(1)
            n = 1
            while True:
                denominator = Decimal((2 * n - 1) * (2 * n))
                term = -term * x * x / denominator
                result += term
                if abs(term) < epsilon:
                    break
                n += 1
                if n > 2000:
                    raise EvaluationError("cos did not converge.", position)
            context.prec = self.environment.precision
            return +result

    def _fn_abs(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("abs", arguments, 1, position)
        return abs(arguments[0])

    def _fn_round(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_range("round", arguments, 1, 2, position)
        if len(arguments) == 1:
            return Decimal(round(arguments[0]))
        places = self._as_int(arguments[1], "round", position)
        return Decimal(round(arguments[0], places))

    def _fn_floor(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("floor", arguments, 1, position)
        return arguments[0].to_integral_value(rounding=ROUND_FLOOR)

    def _fn_ceil(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("ceil", arguments, 1, position)
        return arguments[0].to_integral_value(rounding=ROUND_CEILING)

    def _fn_sqrt(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("sqrt", arguments, 1, position)
        if arguments[0] < 0:
            raise EvaluationError("sqrt domain error: value must be non-negative.", position)
        with localcontext() as context:
            context.prec = self.environment.precision
            return arguments[0].sqrt()

    def _fn_pow(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("pow", arguments, 2, position)
        return self._power(arguments[0], arguments[1], position)

    def _fn_min(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_minimum("min", arguments, 1, position)
        return min(arguments)

    def _fn_max(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_minimum("max", arguments, 1, position)
        return max(arguments)

    def _fn_factorial(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("factorial", arguments, 1, position)
        value = self._as_int(arguments[0], "factorial", position)
        if value < 0:
            raise EvaluationError("factorial requires a non-negative integer.", position)
        return Decimal(math.factorial(value))

    def _fn_gcd(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_minimum("gcd", arguments, 2, position)
        values = [self._as_int(argument, "gcd", position) for argument in arguments]
        result = abs(values[0])
        for value in values[1:]:
            result = math.gcd(result, abs(value))
        return Decimal(result)

    def _fn_log(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_range("log", arguments, 1, 2, position)
        value = self._positive_decimal(arguments[0], "log", position)
        with localcontext() as context:
            context.prec = self.environment.precision + 8
            if len(arguments) == 2:
                base = self._positive_decimal(arguments[1], "log", position)
                if base == 1:
                    raise EvaluationError("log base cannot be 1.", position)
                result = value.ln() / base.ln()
            else:
                result = value.ln()
            context.prec = self.environment.precision
            return +result

    def _fn_log10(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("log10", arguments, 1, position)
        value = self._positive_decimal(arguments[0], "log10", position)
        with localcontext() as context:
            context.prec = self.environment.precision + 8
            result = value.log10()
            context.prec = self.environment.precision
            return +result

    def _fn_log2(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("log2", arguments, 1, position)
        value = self._positive_decimal(arguments[0], "log2", position)
        with localcontext() as context:
            context.prec = self.environment.precision + 8
            result = value.ln() / Decimal(2).ln()
            context.prec = self.environment.precision
            return +result

    def _fn_sin(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("sin", arguments, 1, position)
        radians = self._angle_as_decimal_radians(arguments[0])
        return self._decimal_sin(radians, position)

    def _fn_cos(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("cos", arguments, 1, position)
        radians = self._angle_as_decimal_radians(arguments[0])
        return self._decimal_cos(radians, position)

    def _fn_tan(self, arguments: list[Decimal], position: int) -> Decimal:
        self._require_arity("tan", arguments, 1, position)
        radians = self._angle_as_decimal_radians(arguments[0])
        with localcontext() as context:
            context.prec = self.environment.precision + 8
            sine = self._decimal_sin(radians, position)
            cosine = self._decimal_cos(radians, position)
            self._guard_zero(cosine, position)
            result = sine / cosine
            context.prec = self.environment.precision
            return +result

