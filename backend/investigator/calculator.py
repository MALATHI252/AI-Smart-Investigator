import ast
import operator
# Supported mathematical operations
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
def calculate(expression):
    if len(expression) > 100:
        raise ValueError("Expression is too long.")
    def evaluate(node):
        if isinstance(node, ast.Constant):
            if type(node.value) not in (int, float):
                raise ValueError("Only numbers are allowed.")
            return node.value
        elif isinstance(node, ast.BinOp):
            operation = OPERATORS.get(type(node.op))
            if operation is None:
                raise ValueError("Unsupported operation.")
            left = evaluate(node.left)
            right = evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("Exponent is too large.")
            return operation(left, right)
        elif isinstance(node, ast.UnaryOp):
            value = evaluate(node.operand)
            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.UAdd):
                return value
        raise ValueError("Invalid mathematical expression.")
    try:
        tree = ast.parse(expression, mode='eval')
        return evaluate(tree.body)
    except ZeroDivisionError:
        raise ValueError("Cannot divide by zero.")
    except (SyntaxError, OverflowError):
        raise ValueError("Invalid mathematical expression.")
