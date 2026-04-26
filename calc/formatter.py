"""Output formatting strategies for Decimal results."""

from __future__ import annotations

from decimal import Decimal, localcontext

from calc.config import VALID_OUTPUT_FORMATS


class Formatter:
    """Format Decimal values using a selected display strategy."""

    def __init__(self, precision: int = 28, output_format: str = "auto") -> None:
        self.precision = precision
        self.output_format = output_format

    def format(self, value: Decimal) -> str:
        """Format a Decimal according to current settings."""

        if not value.is_finite():
            return str(value)

        match self.output_format:
            case "fixed":
                return self._fixed(value)
            case "scientific":
                return self._scientific(value)
            case _:
                return self._auto(value)

    def set_output_format(self, output_format: str) -> None:
        """Change output formatting strategy."""

        if output_format not in VALID_OUTPUT_FORMATS:
            raise ValueError(f"Unsupported output format: {output_format}")
        self.output_format = output_format

    def _auto(self, value: Decimal) -> str:
        if value.is_zero():
            return "0"

        adjusted = value.adjusted()
        if adjusted >= self.precision or adjusted <= -6:
            return self._strip_number(self._scientific(value))

        with localcontext() as context:
            context.prec = max(self.precision, len(value.as_tuple().digits))
            normalized = value.normalize(context)
        return self._strip_number(format(normalized, "f"))

    def _fixed(self, value: Decimal) -> str:
        return format(value, f".{self.precision}f")

    def _scientific(self, value: Decimal) -> str:
        places = max(0, self.precision - 1)
        return format(value, f".{places}E")

    def _strip_number(self, text: str) -> str:
        if "E" in text:
            mantissa, exponent = text.split("E", 1)
            mantissa = mantissa.rstrip("0").rstrip(".")
            return f"{mantissa}E{exponent}"

        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text or "0"

