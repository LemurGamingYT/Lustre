import ast
from typing import Any, TypeVar
from pathlib import Path

from ast_ext import expr_to_var_name, is_empty_node, all_methods_are_stubs, equals_name
from context import Position, Suggestion, VisitorContext, LustreSuggestionList


T = TypeVar('T', bound=ast.AST)
EXTRACT_PARAMETERS_TO_DATACLASS_THRESHOLD = 4

class LustreEngine:
    def __init__(self, file: Path, suggestion_list: LustreSuggestionList, ctx: VisitorContext, tree: ast.Module):
        self.suggestion_list = suggestion_list
        self.ctx = ctx
        self.file = file
        self.tree = tree

    def find_next_node(self, node_type: type[T], nodes: list[ast.stmt]) -> T | None:
        for node in nodes:
            if not isinstance(node, node_type):
                continue

            return node

    def analyse(self):
        self.walk(self.tree)

    def walk(self, node: Any):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)):
            self.scan_block(node.body)

        if isinstance(node, ast.Try):
            self.suppress_suggestion(node)

        if isinstance(node, ast.FunctionDef):
            self.use_dataclass_as_parameters_suggestion(node)

        if isinstance(node, ast.ClassDef):
            self.check_for_abstract_class_suggestion(node)
        
        # Recursively visit children that aren't in blocks (like If conditions)
        for child in ast.iter_child_nodes(node):
            self.walk(child)

    def use_dataclass_as_parameters_suggestion(self, node: ast.FunctionDef):
        params = node.args.args
        if len(params) > 0 and params[0].arg == 'self':
            params = params[1:]
        
        if len(params) >= EXTRACT_PARAMETERS_TO_DATACLASS_THRESHOLD:
            self.suggestion_list.suggest(self.ctx, Suggestion(
                'consider extracting out the parameters into a dataclasses.dataclass class',
                self.file, 2, (Position(node.lineno), Position(node.end_lineno or node.lineno))
            ))

    def check_for_abstract_class_suggestion(self, node: ast.ClassDef):
        has_ABC_base = any(equals_name(base, 'ABC', 'abc') for base in node.bases)
        has_Protocol_base = any(equals_name(base, 'Protocol', 'typing') for base in node.bases)
        if has_Protocol_base or not has_ABC_base or not all_methods_are_stubs(node):
            return

        self.suggestion_list.suggest(self.ctx, Suggestion(
            'replace abstract class stub with typing.Protocol',
            self.file, 4, (Position(node.lineno), Position(node.end_lineno or node.lineno))
        ))

    def suppress_suggestion(self, node: ast.Try):
        if all(len(handler.body) == 1 and is_empty_node(handler.body[0]) for handler in node.handlers):
            self.suggestion_list.suggest(self.ctx, Suggestion(
                'use contextlib.suppress instead of empty except bodies',
                self.file, 1, (Position(node.lineno), Position(node.end_lineno or node.lineno))
            ))

    def for_loop_suggestions(self, i: int, node: ast.Assign, nodes: list[ast.stmt]):
        if len(node.targets) != 1:
           return # TODO: update to allow more targets
        
        var_name = expr_to_var_name(node.targets[0])
        if var_name is None:
            return

        siblings = nodes[i + 1:]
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
                self.file, 5, (Position(node.lineno), Position(aug_assign.end_lineno or aug_assign.lineno))
            ))
        elif isinstance(aug_assign.value, ast.Name) and aug_assign.value.id == for_loop_var:
            position_tuple = (Position(node.lineno), Position(aug_assign.end_lineno or aug_assign.lineno))
            if self.ctx.flags.opt:
                self.suggestion_list.suggest(self.ctx, Suggestion(
                    f'variable \'{var_name}\' can use the sum formula n * (n - 1) / 2',
                    self.file, 7, position_tuple
                ))
            else:
                self.suggestion_list.suggest(self.ctx, Suggestion(
                    f'variable \'{var_name}\' can be replaced with the sum() function',
                    self.file, 6, position_tuple
                ))

    def return_early_suggestion(self, i: int, node: ast.Assign, nodes: list[ast.stmt]):
        next_nodes = nodes[i + 1:]
        if len(next_nodes) != 1:
            return

        ret = next_nodes[0]
        if not isinstance(ret, ast.Return):
            return

        if len(node.targets) != 1:
            return # TODO: support more targets
        
        var_name = expr_to_var_name(node.targets[0])
        if var_name is None:
            return

        if isinstance(ret.value, ast.Name) and ret.value.id == var_name:
            self.suggestion_list.suggest(self.ctx, Suggestion(
                f'\'{var_name}\' is returned immediately, return the expression directly',
                self.file, 3, (Position(node.lineno), Position(ret.end_lineno or ret.lineno))
            ))

    def scan_block(self, nodes: list[ast.stmt]):
        for i, node in enumerate(nodes):
            if isinstance(node, ast.Assign):
                self.for_loop_suggestions(i, node, nodes)
                self.return_early_suggestion(i, node, nodes)
