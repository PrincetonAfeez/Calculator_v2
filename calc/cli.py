"""Command-line interface for the calculator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable

from calc import __version__
from calc.config import CalcConfig, load_config
from calc.engine import CalculatorSession
from calc.errors import CalcError
from calc.repl import REPL


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""

    parser = argparse.ArgumentParser(
        prog="calc",
        description="Enterprise-grade Decimal CLI calculator with hand-built parsing.",
    )
    parser.add_argument("expression", nargs="*", help="Expression to evaluate.")
    parser.add_argument("-f", "--file", type=Path, help="Run expressions from a script file.")
    parser.add_argument("--precision", type=int, help="Decimal precision to use.")
    parser.add_argument("--angle", choices=["rad", "deg"], help="Trigonometry angle mode.")
    parser.add_argument(
        "--format",
        choices=["auto", "fixed", "scientific"],
        dest="output_format",
        help="Output formatting style.",
    )
    parser.add_argument("--version", action="version", version=f"calc {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the calculator CLI."""

    args = build_parser().parse_args(argv)
    config = _config_from_args(args)
    session = CalculatorSession(config=config)

    if args.file is not None:
        return _run_file(session, args.file)

    if args.expression:
        return _run_one(session, " ".join(args.expression))

    if not sys.stdin.isatty():
        return _run_lines(session, sys.stdin.read().splitlines())

    return REPL(session).run()


def _config_from_args(args: argparse.Namespace) -> CalcConfig:
    config = load_config()
    if args.precision is not None:
        config.precision = args.precision
    if args.angle is not None:
        config.angle_mode = args.angle
    if args.output_format is not None:
        config.output_format = args.output_format
    config.validate()
    return config


def _run_one(session: CalculatorSession, expression: str) -> int:
    try:
        result = session.execute(expression, record_history=False)
    except CalcError as error:
        print(error.render(expression), file=sys.stderr)
        return 1

    if result is not None and result.display:
        print(result.display)
    return 0


def _run_file(session: CalculatorSession, path: Path) -> int:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        print(f"Could not read {path}: {error}", file=sys.stderr)
        return 1

    return _run_lines(session, lines)


def _run_lines(session: CalculatorSession, lines: Iterable[str]) -> int:
    exit_code = 0

    for line_number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        try:
            result = session.execute(stripped, record_history=False)
        except CalcError as error:
            print(f"Line {line_number}:", file=sys.stderr)
            print(error.render(stripped), file=sys.stderr)
            exit_code = 1
            continue

        if result is not None and result.display:
            print(result.display)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

