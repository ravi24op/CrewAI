import ast
import math
import operator
from typing import cast

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class CalculationInput(BaseModel):
    operation: str = Field(..., description="A basic arithmetic expression")


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Mod: operator.mod}
UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def calculate(operation: str) -> float:
    if not operation.strip() or len(operation) > 128:
        raise ValueError("Enter a basic arithmetic expression of at most 128 characters")
    tree = ast.parse(operation.strip(), mode="eval")

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            result = float(cast(int | float, node.value))
        elif isinstance(node, ast.BinOp) and type(node.op) in OPS:
            result = OPS[type(node.op)](visit(node.left), visit(node.right))
        elif isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
            result = UNARY[type(node.op)](visit(node.operand))
        else:
            raise ValueError("Only numbers and basic arithmetic are supported")
        if not math.isfinite(result) or abs(result) > 1e15:
            raise ValueError("Result is out of range")
        return result

    return visit(tree.body)


class CalculatorTools(BaseTool):
    name: str = "Make a calculation"
    description: str = "Calculate arithmetic using numbers, parentheses, and +, -, *, /, %."
    args_schema: type[BaseModel] = CalculationInput

    def _run(self, operation: str) -> float | str:
        try:
            return calculate(operation)
        except (ValueError, SyntaxError, ArithmeticError):
            return "Enter a valid basic arithmetic expression; division by zero is not allowed."
