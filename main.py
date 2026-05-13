import ast
from argparse import ArgumentParser
from pathlib import Path

from colorama import init

from context import Flags, VisitorContext, LustreSuggestionList
from engine import LustreEngine


def main():
    init()
    
    arg_parser = ArgumentParser(prog='lustre', description='A simple tool for code cleanliness in Python')
    arg_parser.add_argument('file', help='The file or directory to create suggestions for')
    arg_parser.add_argument('--ignore-rule', action='append', default=[], type=int, help='Ignores the given rule')
    arg_parser.add_argument('-opt', '--optimise', action='store_true', help='Suggestions will also appear for performance reasons')
    args = arg_parser.parse_args()
    
    file = Path(args.file)
    if file.is_dir():
        arg_parser.error('file should not be a directory')

    src = file.read_text()
    ast_program = ast.parse(src, file.as_posix())

    flags = Flags(opt=args.optimise, ignore_rules=args.ignore_rule)
    
    suggestion_list = LustreSuggestionList()
    ctx = VisitorContext(flags=flags)
    engine = LustreEngine(file, suggestion_list, ctx, ast_program)
    engine.analyse()
    suggestion_list.output()


if __name__ == '__main__':
    main()
