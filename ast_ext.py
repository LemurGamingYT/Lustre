import ast
from types import EllipsisType
from typing import Optional


def is_ellipsis(node: ast.AST):
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, EllipsisType)

def is_empty_node(node: ast.AST):
    return isinstance(node, ast.Pass) or is_ellipsis(node)

def equals_name(node: ast.AST, name: str, library_name: Optional[str] = None):
    if isinstance(node, ast.Name):
        return node.id == name

    if isinstance(node, ast.Attribute) and library_name is not None:
        if not isinstance(node.value, ast.Name):
            return False

        return node.attr == name and node.value.id == library_name

    return False

def expr_to_var_name(node: ast.expr):
    if isinstance(node, ast.Name):
        return node.id

def all_methods_are_stubs(node: ast.ClassDef):
    for member in node.body:
        if not isinstance(member, ast.FunctionDef):
            continue

        if len(member.body) != 1 or not is_empty_node(member.body[0]):
            return False

    return True

def is_string(node: ast.AST):
    return (isinstance(node, ast.Constant) and isinstance(node.value, str))\
        or (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'str')

def is_any_binop_operands_strs(node: ast.BinOp):
    return is_string(node.left) or is_string(node.right)

def is_all_binop_operands_strs(node: ast.BinOp):
    return is_string(node.left) and is_string(node.right)
