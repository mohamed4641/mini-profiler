"""Repeat the complete work: inputs, tests, examples, evaluation, figures."""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

STEPS = [
    ["scripts/generate_inputs.py"],
    ["tests/test_profiler.py"],
    ["run_profiler.py", "examples/lecture_example.c", "-o", "results/lecture_example"],
    ["run_profiler.py", "examples/sort_stats.c", "-o", "results/sort_stats",
     "--args", "inputs/numbers.txt"],
    ["run_profiler.py", "examples/text_stats.c", "-o", "results/text_stats",
     "--args", "inputs/text.txt"],
    ["scripts/evaluate.py"],
]

if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    if importlib.util.find_spec("matplotlib"):
        STEPS.append(["scripts/make_figures.py"])
    else:
        print("matplotlib is not installed: the figures will be skipped")
    for step in STEPS:
        print(f"\n=== {' '.join(step)}", flush=True)
        subprocess.run([sys.executable, *step], check=True)
