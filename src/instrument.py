"""Add profiling code to every function of a C source file.

Usage:  python3 src/instrument.py program.c -o program_instrumented.c

It finds the function definitions and inserts PROF_FUNCTION(); right after
the opening brace of each one. The original file is not changed.
"""
import argparse
import re
import sys


class InstrumentError(Exception):
    pass


# Comments, strings, character constants and preprocessor lines can contain
# braces that are not code.
NOT_CODE = re.compile(
    r"""/\*.*?\*/                              # block comment
      | //(?:\\\n|[^\n])*                      # line comment
      | "(?:\\.|[^"\\\n])*"                    # string
      | '(?:\\.|[^'\\\n])*'                    # character constant
      | ^[ \t]*\#(?:\\\n|/\*.*?\*/|[^\n])*     # preprocessor line
    """,
    re.VERBOSE | re.DOTALL | re.MULTILINE,
)


def hide_non_code(text):
    """Replace non-code by spaces, so every position stays the same."""
    return NOT_CODE.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)


def function_name(code, brace):
    """Name of the function whose body opens at `brace`, or None."""
    end = len(code[:brace].rstrip())
    if end == 0 or code[end - 1] != ")":
        return None                      # struct, enum, array initializer...
    depth, i = 0, end - 1
    while i >= 0:                        # go back to the matching "("
        if code[i] == ")":
            depth += 1
        elif code[i] == "(":
            depth -= 1
            if depth == 0:
                break
        i -= 1
    match = re.search(r"([A-Za-z_]\w*)\s*$", code[:max(i, 0)])
    return match.group(1) if match else None


def find_functions(text):
    """Return [(name, position just after the opening brace)]."""
    code = hide_non_code(text)
    found, depth = [], 0
    for i, char in enumerate(code):
        if char == "{":
            if depth == 0:
                name = function_name(code, i)
                if name:
                    found.append((name, i + 1))
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                break
    if depth != 0:
        raise InstrumentError("braces do not match (or #if splits a function)")
    return found


def instrument(text, filename="program.c", exclude=()):
    """Return (instrumented text, names of the instrumented functions)."""
    functions = [f for f in find_functions(text) if f[0] not in exclude]
    out, last = [], 0
    for _, position in functions:
        out += [text[last:position], " PROF_FUNCTION();"]
        last = position
    out.append(text[last:])
    # #line keeps compiler messages pointing at the original file.
    safe = str(filename).replace("\\", "/").replace('"', '\\"')
    header = f'#include "prof.h"\n#line 1 "{safe}"\n'
    return header + "".join(out), [name for name, _ in functions]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument("--exclude", default="", help="functions to skip, comma separated")
    args = parser.parse_args()
    with open(args.source, encoding="utf-8") as f:
        text = f.read()
    try:
        result, names = instrument(text, args.source, args.exclude.split(","))
    except InstrumentError as error:
        sys.exit(f"{args.source}: {error}")
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(result)
    print(f"Instrumented {len(names)} functions: {', '.join(names)}")


if __name__ == "__main__":
    main()
