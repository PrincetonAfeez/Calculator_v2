from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol, TypeVar

from calc.tokens import Token

T = TypeVar("T")

class ASTVisitor(Protocol[T]):
    def visit_number(self, node: NumberNode) -> T: ...

    def visit_binary(self, node: BinaryOpNode) -> T: ...

    def visit_unary(self, node: UnaryOpNode) -> T: ...

    def visit_variable(self, node: VariableNode) -> T: ...

    def visit_function_call(self, node: FunctionCallNode) -> T: ...

    def visit_assignment(self, node: AssignmentNode) -> T: ...

    def visit_function_definition(self, node: FunctionDefinitionNode) -> T: ...


@dataclass(frozen=True, slots=True)
class ASTNode:
    position: int

    def accept(self, visitor: ASTVisitor[T]) -> T:
        raise NotImplementedError

@dataclass(frozen=True, slots=True)
class NumberNode(ASTNode):

    value: Decimal

    def accept(self, visitor: ASTVisitor[T]) -> T:
        return visitor.visit_number(self)


@dataclass(frozen=True, slots=True)
class BinaryOpNode(ASTNode):
    left: ASTNode
    operator: Token
    right: ASTNode

    def accept(self, visitor: ASTVisitor[T]) -> T:
        return visitor.visit_binary(self)

@dataclass(frozen=True, slots=True)
class UnaryOpNode(ASTNode):
    operator: Token
    operand: ASTNode

    def accept(self, visitor: ASTVisitor[T]) -> T:
        return visitor.visit_unary(self)


@dataclass(frozen=True, slots=True)
class VariableNode(ASTNode):
    name: str

    def accept(self, visitor: ASTVisitor[T]) -> T:
        return visitor.visit_variable(self)

@dataclass(frozen=True, slots=True)
class FunctionCallNode(ASTNode):
    name: str
    arguments: list[ASTNode]

    def accept(self, visitor: ASTVisitor[T]) -> T:
        return visitor.visit_function_call(self)

@dataclass(frozen=True, slots=True)
class AssignmentNode(ASTNode):
    name: str
    expression: ASTNode

    def accept(self, visitor: ASTVisitor[T]) -> T:
        return visitor.visit_assignment(self)

@dataclass(frozen=True, slots=True)
class FunctionDefinitionNode(ASTNode):
    name: str
    parameters: list[str]
    body: ASTNode

    def accept(self, visitor: ASTVisitor[T]) -> T:
        return visitor.visit_function_definition(self)

