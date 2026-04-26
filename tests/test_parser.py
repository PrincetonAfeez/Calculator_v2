"""Test the parser for the calculator."""

from __future__ import annotations

import pytest

from calc.ast_nodes import AssignmentNode, BinaryOpNode, FunctionDefinitionNode
from calc.errors import ParseError
from calc.lexer import Lexer
from calc.parser import Parser


def parse(source: str):
    return Parser(Lexer(source).tokenize()).parse()


def test_parser_builds_assignment_node() -> None:
    node = parse("x = 5 + 3")

    assert isinstance(node, AssignmentNode)
    assert node.name == "x"
    assert isinstance(node.expression, BinaryOpNode)


def test_parser_builds_function_definition_node() -> None:
    node = parse("f(x, y) = x^2 + y")

    assert isinstance(node, FunctionDefinitionNode)
    assert node.name == "f"
    assert node.parameters == ["x", "y"]


@pytest.mark.parametrize("source", ["3 + * 5", "(2 + 3", "f(x, x) = x"])
def test_parser_reports_invalid_syntax(source: str) -> None:
    with pytest.raises(ParseError):
        parse(source)

