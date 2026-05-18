import ast
from pprint import pprint


def main():
    src = """x = "testing %s 123" % 3
"""
    ast_program = ast.parse(src)
    pprint(ast.dump(ast_program, indent=4), compact=True, indent=0, underscore_numbers=True)

if __name__ == '__main__':
    main()
