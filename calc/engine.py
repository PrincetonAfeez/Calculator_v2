"""High-level calculation session shared by CLI modes and the REPL."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from calc.config import CalcConfig, VALID_ANGLE_MODES, VALID_OUTPUT_FORMATS
from calc.environment import Environment
from calc.evaluator import Evaluator, FunctionDefinitionResult
from calc.formatter import Formatter
from calc.history import HistoryManager
from calc.lexer import Lexer
from calc.parser import Parser


@dataclass(frozen=True, slots=True)
class CalculationResult:
    """User-facing result for one calculation."""

    source: str
    value: Decimal | None = None
    message: str | None = None

    @property
    def display(self) -> str:
        """Return the printable result string."""

        if self.message is not None:
            return self.message
        return "" if self.value is None else str(self.value)


class CalculatorSession:
    """Owns calculator state and runs the lexer/parser/evaluator pipeline."""

    def __init__(self, config: CalcConfig | None = None, history: HistoryManager | None = None) -> None:
        self.config = config or CalcConfig()
        self.config.validate()
        self.environment = Environment(
            precision=self.config.precision,
            angle_mode=self.config.angle_mode,
        )
        self.evaluator = Evaluator(self.environment)
        self.formatter = Formatter(
            precision=self.config.precision,
            output_format=self.config.output_format,
        )
        self.history = history or HistoryManager(save_enabled=self.config.save_history)

    def execute(self, source: str, *, record_history: bool = True) -> CalculationResult | None:
        """Evaluate one source line and return a user-facing result."""

        clean_source = source.strip()
        if not clean_source:
            return None

        tokens = Lexer(clean_source).tokenize()
        ast = Parser(tokens).parse()
        evaluation = self.evaluator.evaluate(ast)

        if isinstance(evaluation, Decimal):
            self.environment.set_answer(evaluation)
            display = self.formatter.format(evaluation)
            result = CalculationResult(source=clean_source, value=evaluation, message=display)
        elif isinstance(evaluation, FunctionDefinitionResult):
            signature = ", ".join(evaluation.parameters)
            result = CalculationResult(
                source=clean_source,
                message=f"Defined function {evaluation.name}({signature}).",
            )
        else:
            result = CalculationResult(source=clean_source, message=str(evaluation))

        if record_history:
            self.history.add(clean_source, result.display)

        return result

    def set_precision(self, precision: int) -> None:
        """Update Decimal and display precision for the session."""

        if precision < 1 or precision > 200:
            raise ValueError("Precision must be between 1 and 200.")
        self.config.precision = precision
        self.environment.precision = precision
        self.formatter.precision = precision

    def set_angle_mode(self, mode: str) -> None:
        """Set trigonometry angle mode."""

        normalized = mode.lower()
        if normalized not in VALID_ANGLE_MODES:
            raise ValueError("Angle mode must be 'rad' or 'deg'.")
        self.config.angle_mode = normalized
        self.environment.angle_mode = normalized

    def set_output_format(self, output_format: str) -> None:
        """Set output format strategy."""

        normalized = output_format.lower()
        if normalized not in VALID_OUTPUT_FORMATS:
            raise ValueError("Output format must be auto, fixed, or scientific.")
        self.config.output_format = normalized
        self.formatter.set_output_format(normalized)

    def clear_environment(self) -> None:
        """Clear variables and user functions."""

        self.environment.clear()

    def variable_listing(self) -> str:
        """Return a formatted variable list for the REPL."""

        variables = self.environment.visible_variables()
        if not variables:
            return "No variables defined."
        return "\n".join(
            f"{name} = {self.formatter.format(value)}" for name, value in sorted(variables.items())
        )

