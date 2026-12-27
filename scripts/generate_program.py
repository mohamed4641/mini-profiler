"""Generate a random C program whose call paths and call counts are known.

Function f3 only calls functions with a higher number, so there is never any
recursion. The correct answer is computed here, without the profiler.
"""
import argparse
import random


def generate(seed, functions=8, max_calls=20000):
    """Return (C source, {path tuple: calls})."""
    rng = random.Random(seed)
    while True:
        calls = {}                          # function -> [(callee, repetitions)]
        for i in range(functions):
            later = range(i + 1, functions)
            chosen = rng.sample(later, min(len(later), rng.randint(0, 3)))
            if i == 0 and not chosen:
                chosen = [1]
            calls[i] = [(j, rng.randint(1, 4)) for j in chosen]
        expected = {}
        walk(calls, 0, ("main",), 1, expected)
        if sum(expected.values()) <= max_calls:
            return to_c(calls, functions, rng), expected


def walk(calls, function, path, count, expected):
    expected[path] = expected.get(path, 0) + count
    for callee, times in calls[function]:
        walk(calls, callee, path + (f"f{callee}",), count * times, expected)


def to_c(calls, functions, rng):
    out = ["#include <stdio.h>", "static volatile int sink;"]
    out += [f"int f{i}(int x);" for i in range(1, functions)]
    for i in range(functions):
        out.append("int main(void)\n{\n    int i, x = 1;" if i == 0
                   else f"int f{i}(int x)\n{{\n    int i;")
        out.append(f'    const char *text = "}} {{ in f{i}"; /* }} not code {{ */')
        out.append("    sink += text[0];")
        for callee, times in calls[i]:
            out.append(f"    for (i = 0; i < {times}; i++) x += f{callee}(i);")
        out.append(f"    for (i = 0; i < {rng.randint(1, 300)}; i++) sink += i;")
        if i == 0:
            out.append('    printf("%d\\n", x);\n    return 0;\n}')
        else:
            out.append("    if (x % 2) return x + 1;\n    return x;\n}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--functions", type=int, default=8)
    parser.add_argument("-o", "--output", default="inputs/generated.c")
    a = parser.parse_args()
    if a.functions < 2:
        parser.error("--functions must be at least 2")
    source, expected = generate(a.seed, a.functions)
    with open(a.output, "w", encoding="utf-8") as f:
        f.write(source)
    print(f"Wrote {a.output}. Expected calls per path:")
    for path, count in expected.items():
        print(f"{count:>8}  {' -> '.join(path)}")
