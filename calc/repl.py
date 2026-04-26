"""Interactive Read-Eval-Print Loop."""

from __future__ import annotations

from calc import __version__
from calc.engine import CalculatorSession
from calc.errors import CalcError


HELP_TEXT = """Available commands:
help                  Show this help text
history               Show previous calculations
clear history         Clear saved and in-memory history
vars                  List current variables
clear                 Reset variables and user-defined functions
set precision N       Set Decimal precision from 1 to 200
set angle deg|rad     Toggle trigonometry mode
set format auto|fixed|scientific
quit / exit           Leave the calculator

Examples:
2 + 2 * 3
x = 5
f(x) = x^2 + 1
f(10)
sqrt(81) + gcd(54, 24)

Built-in functions:
abs(x), round(x, places), floor(x), ceil(x), sqrt(x), pow(x, y)
min(...), max(...), factorial(n), gcd(a, b, ...)
log(x), log(x, base), log10(x), log2(x)
sin(x), cos(x), tan(x)
"""


class REPL:
    """User-facing interactive calculator."""

    def __init__(self, session: CalculatorSession) -> None:
        self.session = session
        self.running = True

    def run(self) -> int:
        """Start the REPL."""

        print(f"Calculator {__version__}. Type help for commands.")
        while self.running:
            try:
                line = input("calc> ")
            except KeyboardInterrupt:
                print("\nInput canceled.")
                continue
            except EOFError:
                print()
                break

            self._handle_line(line)

        self.session.history.save()
        return 0

    def _handle_line(self, line: str) -> None:
        stripped = line.strip()
        if not stripped:
            return

        command_output = self._handle_command(stripped)
        if command_output is not None:
            if command_output:
                print(command_output)
            return

        try:
            result = self.session.execute(stripped)
        except CalcError as error:
            print(error.render(stripped))
            return

        if result is not None and result.display:
            print(result.display)

    def _handle_command(self, line: str) -> str | None:
        lower = line.lower()

        if lower in {"quit", "exit"}:
            self.running = False
            return "Goodbye."

        if lower == "help":
            return HELP_TEXT

        if lower == "history":
            return self.session.history.format()

        if lower in {"history clear", "clear history"}:
            self.session.history.clear()
            return "History cleared."

        if lower == "vars":
            return self.session.variable_listing()

        if lower == "clear":
            self.session.clear_environment()
            return "Environment cleared."

        if lower.startswith("set "):
            return self._handle_set_command(line)

        return None

    def _handle_set_command(self, line: str) -> str:
        parts = line.split()
        if len(parts) != 3:
            return "Usage: set precision N, set angle deg|rad, or set format auto|fixed|scientific."

        _, key, value = parts
        key = key.lower()

        try:
            if key == "precision":
                self.session.set_precision(int(value))
                return f"Precision set to {value}."
            if key == "angle":
                self.session.set_angle_mode(value)
                return f"Angle mode set to {value.lower()}."
            if key == "format":
                self.session.set_output_format(value)
                return f"Output format set to {value.lower()}."
        except ValueError as error:
            return str(error)

        return "Unknown setting. Use precision, angle, or format."
