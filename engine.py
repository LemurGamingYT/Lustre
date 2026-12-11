import ast
from typing import Any, TypeVar, Optional, cast
from pathlib import Path

from context import Position, Suggestion, VisitorContext, LustreSuggestionList, Suggestions
from ast_ext import (
    expr_to_var_name, is_all_binop_operands_strs, is_empty_node, all_methods_are_stubs, equals_name, is_any_binop_operands_strs
)


T = TypeVar('T', bound=ast.AST)
EXTRACT_PARAMETERS_TO_DATACLASS_THRESHOLD = 4

class LustreEngine:
    def __init__(self, file: Path, suggestion_list: LustreSuggestionList, ctx: VisitorContext, tree: ast.Module):
        self.suggestion_list = suggestion_list
        self.file = file
        self.tree = tree
        self.ctx = ctx

    def find_next_node(self, node_type: type[T], nodes: list[ast.stmt]) -> Optional[T]:
        for node in nodes:
            if not isinstance(node, node_type):
                continue

            return node

    def analyse(self):
        self.walk(self.tree)

    def walk(self, node: Any):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)):
            self.scan_block(node.body)
        
        # Recursively visit children that aren't in blocks (like If conditions)
        for child in ast.iter_child_nodes(node):
            method_name = f'check_{child.__class__.__name__}'
            method = getattr(self, method_name, None)
            if method is not None:
                method(child)
            
            self.walk(child)

    def check_BinOp(self, node: ast.BinOp):
        if (isinstance(node.op, ast.Mod) and is_any_binop_operands_strs(node))\
            or (isinstance(node.op, ast.Add) and is_all_binop_operands_strs(node)):
            self.suggestion_list.suggest(self.ctx, Suggestion(
                'consider using an f-string over manual formatting',
                self.file, Suggestions.FORMAT_WITH_FSTRING, (Position(node.lineno), Position(node.end_lineno or node.lineno))
            ))

    def check_FunctionDef(self, node: ast.FunctionDef):
        params = node.args.args
        if len(params) > 0 and params[0].arg == 'self':
            params = params[1:]
        
        if len(params) < EXTRACT_PARAMETERS_TO_DATACLASS_THRESHOLD:
            return
        
        self.suggestion_list.suggest(self.ctx, Suggestion(
            'consider extracting out the parameters into a dataclasses.dataclass class',
            self.file, Suggestions.PARAMETER_EXTRACTION, (Position(node.lineno), Position(node.end_lineno or node.lineno))
        ))

    def check_ClassDef(self, node: ast.ClassDef):
        has_ABC_base = any(equals_name(base, 'ABC', 'abc') for base in node.bases)
        has_Protocol_base = any(equals_name(base, 'Protocol', 'typing') for base in node.bases)
        if has_Protocol_base or not has_ABC_base or not all_methods_are_stubs(node):
            return

        self.suggestion_list.suggest(self.ctx, Suggestion(
            'replace abstract class stub with typing.Protocol',
            self.file, Suggestions.ABC_TO_PROTOCOL, (Position(node.lineno), Position(node.end_lineno or node.lineno))
        ))

    def check_Try(self, node: ast.Try):
        if not all(len(handler.body) == 1 and is_empty_node(handler.body[0]) for handler in node.handlers):
            return
        
        self.suggestion_list.suggest(self.ctx, Suggestion(
            'use contextlib.suppress instead of empty except bodies',
            self.file, Suggestions.SUPPRESS, (Position(node.lineno), Position(node.end_lineno or node.lineno))
        ))

    def for_loop_suggestions(self, i: int, node: ast.Assign, nodes: list[ast.stmt]):
        if len(node.targets) != 1:
           return # TODO: update to allow more targets
        
        var_name = expr_to_var_name(node.targets[0])
        if var_name is None:
            return

        siblings = cast(list[ast.stmt], nodes[i + 1:])
        for_loop = self.find_next_node(ast.For, siblings)
        if for_loop is None:
            return

        for_loop_var = expr_to_var_name(for_loop.target)
        if for_loop_var is None:
            return

        aug_assign = self.find_next_node(ast.AugAssign, for_loop.body)
        if aug_assign is None or not isinstance(aug_assign.target, ast.Name) or aug_assign.target.id != var_name:
            return

        if isinstance(aug_assign.value, ast.Constant) and aug_assign.value.value == 1:
            self.suggestion_list.suggest(self.ctx, Suggestion(
                f'variable \'{var_name}\' is used and incremented like an index variable, consider using enumerate() instead',
                self.file, Suggestions.ENUMERATE, (Position(node.lineno), Position(aug_assign.end_lineno or aug_assign.lineno))
            ))
        elif isinstance(aug_assign.value, ast.Name) and aug_assign.value.id == for_loop_var:
            position_tuple = (Position(node.lineno), Position(aug_assign.end_lineno or aug_assign.lineno))
            if self.ctx.flags.opt:
                self.suggestion_list.suggest(self.ctx, Suggestion(
                    f'variable \'{var_name}\' can use the sum formula n * (n - 1) / 2',
                    self.file, Suggestions.SUM_FORMULA, position_tuple
                ))
            else:
                self.suggestion_list.suggest(self.ctx, Suggestion(
                    f'variable \'{var_name}\' can be replaced with the sum() function',
                    self.file, Suggestions.SUM_FN, position_tuple
                ))

    def return_early_suggestion(self, i: int, node: ast.Assign, nodes: list[ast.stmt]):
        next_nodes = nodes[i + 1:]
        if len(next_nodes) != 1:
            return

        ret = next_nodes[0]
        if not isinstance(ret, ast.Return) or len(node.targets) != 1: # TODO: add support for more targets
            return
        
        var_name = expr_to_var_name(node.targets[0])
        if var_name is None:
            return

        if isinstance(ret.value, ast.Name) and ret.value.id == var_name:
            self.suggestion_list.suggest(self.ctx, Suggestion(
                f'\'{var_name}\' is returned immediately, return the expression directly',
                self.file, Suggestions.RETURN_EXPRESSION, (Position(node.lineno), Position(ret.end_lineno or ret.lineno))
            ))

    def scan_block(self, nodes: list[ast.stmt]):
        for i, node in enumerate(nodes):
            if not isinstance(node, ast.Assign):
                continue
            
            self.for_loop_suggestions(i, node, nodes)
            self.return_early_suggestion(i, node, nodes)
