from dataclasses import dataclass, field
from typing import Union, Any
from enum import Enum, auto
from pathlib import Path

from colorama import Fore, Style


class Suggestions(Enum):
    SUPPRESS = auto()
    PARAMETER_EXTRACTION = auto()
    RETURN_EXPRESSION = auto()
    ABC_TO_PROTOCOL = auto()
    ENUMERATE = auto()
    SUM_FN = auto()
    SUM_FORMULA = auto()
    FORMAT_WITH_FSTRING = auto()

@dataclass(slots=True)
class Position:
    line: int
    col: int = 0

@dataclass(slots=True)
class Suggestion:
    # TODO: add a highlight range field
    
    message: str
    file: Path
    rule: Suggestions
    line_range: tuple[Position, Position]

@dataclass(slots=True)
class Variable:
    name: str
    level: int
    value: Any = None

@dataclass(slots=True)
class Flags:
    opt: bool = False
    ignore_rules: list[int] = field(default_factory=list)

@dataclass(slots=True)
class VisitorContext:
    parent: Union['VisitorContext', None] = None
    vars: dict[str, Variable] = field(default_factory=dict)
    inside_for_loop: bool = False
    level: int = 0
    flags: Flags = field(default_factory=Flags)

    def __post_init__(self):
        if self.parent is not None:
            self.level += self.parent.level + 1
            
            self.vars = self.parent.vars.copy()


class LustreSuggestionList:
    def __init__(self):
        self.suggestion_list: list[Suggestion] = []

    def suggest(self, ctx: VisitorContext, suggestion: Suggestion):
        if suggestion.rule.value in ctx.flags.ignore_rules:
            return
        
        self.suggestion_list.append(suggestion)

    def output(self):
        for suggestion in self.suggestion_list:
            file_src = suggestion.file.read_text()
            file_lines = file_src.splitlines()

            start_pos, end_pos = suggestion.line_range
            suggestion_lines = file_lines[start_pos.line - 1:end_pos.line]
            print('\n'.join(suggestion_lines))

            # TODO: implement use of column number
            file_pos_str = f'line {start_pos.line}-{end_pos.line}'
            rule_str = f'rule #{suggestion.rule.value}'
            print(f"""{Style.BRIGHT}{Fore.YELLOW}{suggestion.file} ({file_pos_str}) {rule_str}: {suggestion.message}
To disable this rule, pass in --ignore-rule {suggestion.rule.value}{Style.RESET_ALL}""")
