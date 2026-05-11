"""Recursive-descent parser that produces calculator AST nodes."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from calc.ast_nodes import (
    ASTNode,
    AssignmentNode,
    BinaryOpNode,
    FunctionCallNode,
    FunctionDefinitionNode,
    NumberNode,
    UnaryOpNode,
    VariableNode,
)
from calc.errors import ParseError
from calc.tokens import Token, TokenType


class Parser:
    """Parse tokens according to the calculator grammar."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.current = 0

    def parse(self) -> ASTNode:
        """Parse one complete statement or expression."""

        if self._check(TokenType.EOF):
            raise ParseError("Expected an expression.", self._peek().position)

        if self._looks_like_function_definition():
            node = self._function_definition()
        elif self._check(TokenType.IDENTIFIER) and self._peek_next().type == TokenType.EQUAL:
            node = self._assignment()
        else:
            node = self._expression()

        self._consume(TokenType.EOF, "Unexpected token after expression.")
        return node

    def _function_definition(self) -> FunctionDefinitionNode:
        name = self._consume(TokenType.IDENTIFIER, "Expected function name.")
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after function name.")

        parameters: list[str] = []
        if not self._check(TokenType.RIGHT_PAREN):
            while True:
                parameter = self._consume(TokenType.IDENTIFIER, "Expected parameter name.")
                if parameter.lexeme in parameters:
                    raise ParseError(f"Duplicate parameter {parameter.lexeme!r}.", parameter.position)
                parameters.append(parameter.lexeme)
                if not self._match(TokenType.COMMA):
                    break

        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after parameters.")
        self._consume(TokenType.EQUAL, "Expected '=' in function definition.")
        body = self._expression()
        return FunctionDefinitionNode(position=name.position, name=name.lexeme, parameters=parameters, body=body)

    def _assignment(self) -> AssignmentNode:
        name = self._consume(TokenType.IDENTIFIER, "Expected variable name.")
        self._consume(TokenType.EQUAL, "Expected '=' after variable name.")
        expression = self._expression()
        return AssignmentNode(position=name.position, name=name.lexeme, expression=expression)

    def _expression(self) -> ASTNode:
        return self._addition()

    def _addition(self) -> ASTNode:
        node = self._multiplication()

        while self._match(TokenType.PLUS, TokenType.MINUS):
            operator = self._previous()
            right = self._multiplication()
            node = BinaryOpNode(position=operator.position, left=node, operator=operator, right=right)

        return node

    def _multiplication(self) -> ASTNode:
        node = self._unary()

        while self._match(TokenType.STAR, TokenType.SLASH, TokenType.DOUBLE_SLASH, TokenType.PERCENT):
            operator = self._previous()
            right = self._unary()
            node = BinaryOpNode(position=operator.position, left=node, operator=operator, right=right)

        return node

    def _unary(self) -> ASTNode:
        if self._match(TokenType.PLUS, TokenType.MINUS):
            operator = self._previous()
            operand = self._unary()
            return UnaryOpNode(position=operator.position, operator=operator, operand=operand)

        return self._power()

    def _power(self) -> ASTNode:
        node = self._primary()

        if self._match(TokenType.POWER):
            operator = self._previous()
            right = self._unary()
            node = BinaryOpNode(position=operator.position, left=node, operator=operator, right=right)

        return node

    def _primary(self) -> ASTNode:
        if self._match(TokenType.NUMBER):
            token = self._previous()
            return NumberNode(position=token.position, value=self._decimal_from_token(token))

        if self._match(TokenType.IDENTIFIER):
            name = self._previous()
            if self._match(TokenType.LEFT_PAREN):
                return self._function_call(name)
            return VariableNode(position=name.position, name=name.lexeme)

        if self._match(TokenType.LEFT_PAREN):
            expression = self._expression()
            self._consume(TokenType.RIGHT_PAREN, "Expected ')' after expression.")
            return expression

        token = self._peek()
        raise ParseError(f"Expected an expression, found {token.lexeme!r}.", token.position)

    def _function_call(self, name: Token) -> FunctionCallNode:
        arguments: list[ASTNode] = []
        if not self._check(TokenType.RIGHT_PAREN):
            while True:
                arguments.append(self._expression())
                if not self._match(TokenType.COMMA):
                    break

        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after arguments.")
        return FunctionCallNode(position=name.position, name=name.lexeme, arguments=arguments)

    def _decimal_from_token(self, token: Token) -> Decimal:
        text = token.lexeme
        try:
            if text.lower().startswith("0x"):
                return Decimal(int(text, 16))
            if text.lower().startswith("0b"):
                return Decimal(int(text, 2))
            if text.lower().startswith("0o"):
                return Decimal(int(text, 8))
            return Decimal(text)
        except (InvalidOperation, ValueError) as exc:
            raise ParseError(f"Invalid number literal {text!r}.", token.position) from exc

    def _looks_like_function_definition(self) -> bool:
        if not (self._check(TokenType.IDENTIFIER) and self._peek_next().type == TokenType.LEFT_PAREN):
            return False

        index = self.current + 2
        expect_parameter = True

        while index < len(self.tokens):
            token = self.tokens[index]
            if token.type == TokenType.RIGHT_PAREN:
                next_token = self.tokens[index + 1] if index + 1 < len(self.tokens) else None
                return next_token is not None and next_token.type == TokenType.EQUAL

            if expect_parameter:
                if token.type != TokenType.IDENTIFIER:
                    return False
                expect_parameter = False
            else:
                if token.type != TokenType.COMMA:
                    return False
                expect_parameter = True

            index += 1

        return False

    def _match(self, *types: TokenType) -> bool:
        for token_type in types:
            if self._check(token_type):
                self._advance()
                return True
        return False

    def _consume(self, token_type: TokenType, message: str) -> Token:
        if self._check(token_type):
            return self._advance()
        raise ParseError(message, self._peek().position)

    def _check(self, token_type: TokenType) -> bool:
        if self._is_at_end() and token_type != TokenType.EOF:
            return False
        return self._peek().type == token_type

    def _advance(self) -> Token:
        if not self._is_at_end():
            self.current += 1
        return self._previous()

    def _is_at_end(self) -> bool:
        return self._peek().type == TokenType.EOF

    def _peek(self) -> Token:
        return self.tokens[self.current]

    def _peek_next(self) -> Token:
        if self.current + 1 >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[self.current + 1]

    def _previous(self) -> Token:
        return self.tokens[self.current - 1]

