import ast
from argparse import ArgumentParser
from typing import Optional
from pathlib import Path
from json import loads

from colorama import init

from context import Flags, VisitorContext, LustreSuggestionList
from engine import LustreEngine


class LustreAnalyser:
    def __init__(self):
        self.arg_parser = ArgumentParser(prog='lustre', description='A small command line tool for cleaning up your python code')
        self.arg_parser.add_argument('path', type=Path, help='The file or directory to create suggestions for')
        self.arg_parser.add_argument('--ignore-rule', action='append', default=[], type=int, help='Ignores the given rule')
        self.arg_parser.add_argument('-opt', '--optimise', action='store_true',
            help='Suggestions will also appear for performance reasons')
        self.args = self.arg_parser.parse_args()

        self.suggestion_list = LustreSuggestionList()

    def analyse(self, path: Path):
        if path.is_dir():
            self.analyse_dir(path)
        else:
            self.analyse_file(path)

    def analyse_file(self, path: Path, flags: Optional[Flags] = None):
        flags = flags or Flags(opt=self.args.optimise, ignore_rules=self.args.ignore_rule)
        src = path.read_text()
        ast_program = ast.parse(src, path.as_posix())
        
        ctx = VisitorContext(flags=flags)
        engine = LustreEngine(path, self.suggestion_list, ctx, ast_program)
        engine.analyse()
    
    def analyse_dir(self, path: Path):
        lustre_json = path / 'lustre.json'
        if lustre_json.exists():
            if lustre_json.is_dir():
                self.arg_parser.error('cannot load a lustre.json file that is a directory')

            flags = self.flags_from_config(lustre_json)
        else:
            flags = None
        
        for file in path.rglob('*.py'):
            self.analyse_file(file, flags)

    def flags_from_config(self, path: Path):
        src = path.read_text()
        flags = Flags()
        config = loads(src) # TODO: error handling
        if (opt := config.get('opt')) is not None:
            if not isinstance(opt, bool):
                self.arg_parser.error('opt flag in config is not a boolean')

            flags.opt = opt

        if (ignore_rules := config.get('ignore-rules')) is not None:
            if not isinstance(ignore_rules, list) or (len(ignore_rules) > 0 and not isinstance(ignore_rules[0], int)):
                self.arg_parser.error('ignore-rules flag in config is not a list of integers')

            flags.ignore_rules = ignore_rules

        return flags

def main():
    init()

    analyser = LustreAnalyser()
    analyser.analyse(analyser.args.path)
    analyser.suggestion_list.output()


if __name__ == '__main__':
    main()
