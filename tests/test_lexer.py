"""Test the lexer for the calculator."""

from __future__ import annotations

import pytest

from calc.errors import LexerError
from calc.lexer import Lexer
from calc.tokens import TokenType


def token_types(source: str) -> list[TokenType]:
    return [token.type for token in Lexer(source).tokenize()]


def test_lexer_tokenizes_numbers_identifiers_and_operators() -> None:
    assert token_types("x = 0xFF + 3.14e-2 // 0b10") == [
        TokenType.IDENTIFIER,
        TokenType.EQUAL,
        TokenType.NUMBER,
        TokenType.PLUS,
        TokenType.NUMBER,
        TokenType.DOUBLE_SLASH,
        TokenType.NUMBER,
        TokenType.EOF,
    ]


@pytest.mark.parametrize("source", ["@", "3e", "0b102"])
def test_lexer_reports_bad_input(source: str) -> None:
    with pytest.raises(LexerError):
        Lexer(source).tokenize()

