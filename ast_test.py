import ast
from pprint import pprint


def main():
    src = """x = 0
for i in range(20):
    x += 1
"""
    ast_program = ast.parse(src)
    pprint(ast.dump(ast_program, indent=4), compact=True, indent=0, underscore_numbers=True)

if __name__ == '__main__':
    main()
