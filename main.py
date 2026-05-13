import ast # TODO: replace with libcst.CSTVisitor
from contextlib import contextmanager
from argparse import ArgumentParser
from dataclasses import replace
# from pprint import pprint
from pathlib import Path

from colorama import init

from context import Flags, Position, Suggestion, VisitorContext, LustreSuggestionList
from ast_ext import equals_name, all_methods_are_stubs, is_empty_node


EXTRACT_PARAMETERS_TO_DATACLASS_THRESHOLD = 4
NUM_RULES = 4

class LustrePatternMatcher(ast.NodeVisitor):
    def __init__(self, file: Path, suggestion_list: LustreSuggestionList, ctx: VisitorContext):
        self.suggestion_list = suggestion_list
        self.ctx = ctx
        self.file = file

    @contextmanager
    def child_ctx(self, **kwargs):
        old_ctx = self.ctx
        self.ctx = replace(self.ctx, **kwargs, parent=self.ctx)
        yield
        self.ctx = old_ctx

    def scan_block(self, nodes: list[ast.stmt]):
        for i, node in enumerate(nodes):
            self.generic_visit(node)
            if i + 1 >= len(nodes):
                continue

            next_node = nodes[i + 1]
            if not isinstance(node, ast.Assign) or not isinstance(next_node, ast.Return):
                continue

            self.check_temp_return(node, next_node)

    def check_temp_return(self, assign: ast.Assign, ret: ast.Return):
        if len(assign.targets) != 1 or not isinstance(assign.targets[0], ast.Name):
            return

        var_name = assign.targets[0].id
        if not isinstance(ret.value, ast.Name) or ret.value.id != var_name:
            return

        self.suggestion_list.suggest(self.ctx, Suggestion(
            f'\'{var_name}\' is returned immediately, return the expression directly',
            self.file, 3, (Position(assign.lineno), Position(ret.end_lineno or ret.lineno))
        ))

    def can_replace_try_handler(self, handler: ast.ExceptHandler):
        if len(handler.body) != 1:
            return False

        return is_empty_node(handler.body[0])

    def visit_Try(self, node: ast.Try):
        if all(self.can_replace_try_handler(handler) for handler in node.handlers):
            self.suggestion_list.suggest(self.ctx, Suggestion(
                'use contextlib.suppress instead of empty except bodies',
                self.file, 1, (Position(node.lineno), Position(node.end_lineno or node.lineno))
            ))

        return self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        has_ABC_base = any(equals_name(base, 'ABC', 'abc') for base in node.bases)
        has_Protocol_base = any(equals_name(base, 'Protocol', 'typing') for base in node.bases)
        if has_Protocol_base or not has_ABC_base or not all_methods_are_stubs(node):
            return self.generic_visit(node)

        self.suggestion_list.suggest(self.ctx, Suggestion(
            'replace abstract class stub with typing.Protocol',
            self.file, 4, (Position(node.lineno), Position(node.end_lineno or node.lineno))
        ))
        
        return self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        params = node.args.args
        if len(params) > 0 and params[0].arg == 'self':
            params = params[1:]
        
        if len(params) >= EXTRACT_PARAMETERS_TO_DATACLASS_THRESHOLD:
            self.suggestion_list.suggest(self.ctx, Suggestion(
                'consider extracting out the parameters into a dataclasses.dataclass class',
                self.file, 2, (Position(node.lineno), Position(node.end_lineno or node.lineno))
            ))

        self.scan_block(node.body)
        return self.generic_visit(node)


def main():
    init()
    
    arg_parser = ArgumentParser(prog='lustre', description='A simple tool for code cleanliness in Python')
    arg_parser.add_argument('file', help='The file or directory to create suggestions for')
    arg_parser.add_argument('--ignore-rule', action='append', default=[], type=int)
    args = arg_parser.parse_args()
    
    file = Path(args.file)
    if file.is_dir():
        arg_parser.error('file should not be a directory')

    src = file.read_text()
    ast_program = ast.parse(src, file.as_posix())
    # pprint(ast.dump(ast_program, indent=4))

    flags = Flags(ignore_rules=args.ignore_rule)
    
    suggestion_list = LustreSuggestionList()
    ctx = VisitorContext(flags=flags)
    pattern_matcher = LustrePatternMatcher(file, suggestion_list, ctx)
    pattern_matcher.visit(ast_program)
    suggestion_list.output()


if __name__ == '__main__':
    main()
