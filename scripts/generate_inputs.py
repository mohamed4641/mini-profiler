"""Create the input text files (always the same ones, the seed is fixed)."""
import argparse
import random
from pathlib import Path

WORDS = ("the program calls a function and measures time while profile path event "
         "log start end caller callee performance optimization instrumentation").split()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numbers", type=int, default=120)
    parser.add_argument("--lines", type=int, default=40)
    parser.add_argument("--seed", type=int, default=433)
    parser.add_argument("--outdir", default="inputs")
    a = parser.parse_args()
    rng = random.Random(a.seed)
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "numbers.txt").write_text(
        "".join(f"{rng.randint(0, 9999)}\n" for _ in range(a.numbers)))
    (out / "text.txt").write_text(
        "".join(" ".join(rng.choices(WORDS, k=rng.randint(4, 12))) + "\n" for _ in range(a.lines)))
    print(f"Wrote {out}/numbers.txt ({a.numbers} numbers) and {out}/text.txt ({a.lines} lines)")


if __name__ == "__main__":
    main()
