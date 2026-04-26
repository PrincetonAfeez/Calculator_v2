"""Hand-written lexer for calculator input."""

from __future__ import annotations

from calc.errors import LexerError
from calc.tokens import Token, TokenType


class Lexer:
    """Convert source text into a stream of tokens.
    The lexer deliberately walks the source character by character. That keeps the
    behavior easy to reason about and avoids hiding parsing work in a regular
    expression.
    """

    def __init__(self, source: str) -> None:
        self.source = source
        self.start = 0
        self.current = 0
        self.tokens: list[Token] = []

    def tokenize(self) -> list[Token]:
        """Tokenize the entire source string."""
        while not self._is_at_end():
            self.start = self.current
            self._scan_token()

        self.tokens.append(Token(TokenType.EOF, "", len(self.source)))
        return self.tokens

    def _scan_token(self) -> None:
        """Scan a single token."""
        char = self._advance()

        if char.isspace() or char == "\ufeff":
            return

        if char.isdigit() or (char == "." and self._peek().isdigit()):
            self._number()
            return

        if char.isalpha() or char == "_":
            self._identifier()
            return

        match char:
            case "+":
                self._add(TokenType.PLUS)
            case "-":
                self._add(TokenType.MINUS)
            case "*":
                self._add(TokenType.POWER if self._match("*") else TokenType.STAR)
            case "/":
                self._add(TokenType.DOUBLE_SLASH if self._match("/") else TokenType.SLASH)
            case "%":
                self._add(TokenType.PERCENT)
            case "^":
                self._add(TokenType.POWER)
            case "(":
                self._add(TokenType.LEFT_PAREN)
            case ")":
                self._add(TokenType.RIGHT_PAREN)
            case ",":
                self._add(TokenType.COMMA)
            case "=":
                self._add(TokenType.EQUAL)
            case _:
                raise LexerError(f"Unexpected character {char!r}.", self.start)

    def _number(self) -> None:
        """Scan a number literal."""
        if self.source[self.start] == "0" and self._peek().lower() in {"x", "b", "o"}:
            self._base_number()
            return

        while self._peek().isdigit():
            self._advance()

        if self._peek() == ".":
            self._advance()
            while self._peek().isdigit():
                self._advance()

        if self._peek().lower() == "e":
            self._advance()
            if self._peek() in {"+", "-"}:
                self._advance()
            if not self._peek().isdigit():
                raise LexerError("Scientific notation requires digits after the exponent.", self.start)
            while self._peek().isdigit():
                self._advance()

        self._add(TokenType.NUMBER)

    def _base_number(self) -> None:
        """Scan a base-specific number literal."""
        prefix = self._advance().lower()
        allowed = {
            "x": "0123456789abcdefABCDEF",
            "b": "01",
            "o": "01234567",
        }[prefix]

        digit_start = self.current
        while self._peek() in allowed:
            self._advance()

        if self.current == digit_start:
            raise LexerError(f"Base-{prefix} literal requires at least one digit.", self.start)

        if self._peek().isalnum() or self._peek() == "_":
            raise LexerError("Invalid digit in number literal.", self.current)

        self._add(TokenType.NUMBER)

    def _identifier(self) -> None:
        """Scan an identifier."""
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        self._add(TokenType.IDENTIFIER)

    def _add(self, token_type: TokenType) -> None:
        """Add a token to the list of tokens."""
        self.tokens.append(Token(token_type, self.source[self.start : self.current], self.start))

    def _advance(self) -> str:
        """Advance the current position by one character."""
        char = self.source[self.current]
        self.current += 1
        return char

    def _match(self, expected: str) -> bool:
        """Check if the current character matches the expected character."""
        if self._is_at_end() or self.source[self.current] != expected:
            return False
        self.current += 1
        return True

    def _peek(self) -> str:
        """Get the next character in the source string."""
        if self._is_at_end():
            return "\0"
        return self.source[self.current]

    def _is_at_end(self) -> bool:
        """Check if the lexer has reached the end of the source string."""
        return self.current >= len(self.source)
