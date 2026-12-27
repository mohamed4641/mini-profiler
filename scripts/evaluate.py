"""Performance evaluation of the profiler. Run from the project folder.

1. Overhead: time per call without profiler, with path profiles only,
   and with path profiles + event log.
2. Accuracy: call counts compared with gprof.
3. Use case: bubble sort against shell sort for growing inputs.

Results are written to results/evaluation/ as CSV files.
"""
import csv
import os
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from analyze import function_totals, read_paths      # noqa: E402
from run_profiler import profile                      # noqa: E402

OUT = Path("results/evaluation")
REPEATS = 11


def write_csv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([header, *rows])
    print(f"\n{name}\n" + "\n".join("  ".join(f"{c!s:>16}" for c in r) for r in [header, *rows]))


def run_bench(program, calls, work, max_events):
    env = dict(os.environ, PROF_MAX_EVENTS=str(max_events),
               PROF_PATHS=str(OUT / "tmp_paths.txt"), PROF_LOG=str(OUT / "tmp_log.txt"))
    result = subprocess.run([str(program), str(calls), str(work)], env=env, check=True,
                            capture_output=True, text=True)
    return float(result.stdout)


def overhead():
    source = Path("examples/overhead_bench.c")
    plain = (OUT / "plain.exe").resolve()
    subprocess.run(["gcc", "-O2", str(source), "-o", str(plain)], check=True)
    profile([source], OUT / "bench", ["10", "10"], quiet=True)
    profiled = (OUT / "bench" / "program.exe").resolve()
    rows = []
    for work in (10, 100, 1000, 10000, 100000):
        calls = min(200000, 200000000 // work)
        modes = {"plain": (plain, 0), "paths": (profiled, 0), "log": (profiled, 1000000)}
        times = {m: [] for m in modes}
        for _ in range(REPEATS):                 # modes take turns, to share any noise
            for mode, (program, events) in modes.items():
                times[mode].append(run_bench(program, calls, work, events))
        p, a, b = (statistics.median(times[m]) for m in modes)
        rows.append([work, calls, f"{p:.1f}", f"{a:.1f}", f"{b:.1f}",
                     f"{100 * (a / p - 1):.1f}", f"{100 * (b / p - 1):.1f}"])
    write_csv("overhead.csv", ["loop_iterations", "calls", "plain_ns", "paths_ns", "paths_log_ns",
                               "paths_overhead_%", "log_overhead_%"], rows)


def compare_with_gprof():
    build = OUT / "gprof"
    build.mkdir(exist_ok=True)
    program, numbers = (build / "sort_stats.exe").resolve(), Path("inputs/numbers.txt").resolve()
    try:
        subprocess.run(["gcc", "-pg", "-O0", "-no-pie", "examples/sort_stats.c", "-o",
                        str(program)], check=True)
        subprocess.run([str(program), str(numbers)], cwd=build, check=True,
                       stdout=subprocess.DEVNULL)
        text = subprocess.run(["gprof", "-b", "-p", str(program), "gmon.out"], cwd=build,
                              check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError):
        print("gprof is not available here, comparison skipped")
        return
    gprof = {}
    for line in text.splitlines():
        cells = line.split()
        if len(cells) >= 5 and cells[3].isdigit():       # rows that have a call count
            gprof[cells[-1]] = int(cells[3])
    profile(["examples/sort_stats.c"], OUT / "gprof_ours", [str(numbers)], quiet=True)
    ours = function_totals(read_paths(OUT / "gprof_ours" / "path_profiles.txt"))
    rows = [[name, values[0], gprof.get(name, "-"),
             "not counted by gprof" if name not in gprof else
             "same" if gprof[name] == values[0] else "DIFFERENT"]
            for name, values in ours.items()]
    write_csv("gprof_comparison.csv", ["function", "our_calls", "gprof_calls", "result"], rows)


def sorting():
    rows = []
    for size in (500, 1000, 2000, 4000, 8000):
        subprocess.run([sys.executable, "scripts/generate_inputs.py", "--numbers", str(size),
                        "--outdir", str(OUT / "sort_input")], check=True, stdout=subprocess.DEVNULL)
        bubble, shell = [], []
        for _ in range(5):
            # swap() is tiny and called very often, so it is not instrumented here.
            profile(["examples/sort_stats.c"], OUT / "sort_run",
                    [str(OUT / "sort_input" / "numbers.txt")], exclude=["swap"], quiet=True)
            totals = function_totals(read_paths(OUT / "sort_run" / "path_profiles.txt"))
            bubble.append(totals["bubble_sort"][1] / 1e6)
            shell.append(totals["shell_sort"][1] / 1e6)
        b, s = statistics.median(bubble), statistics.median(shell)
        rows.append([size, f"{b:.4f}", f"{s:.4f}", f"{b / s:.1f}"])
    write_csv("sorting.csv", ["numbers", "bubble_sort_ms", "shell_sort_ms", "ratio"], rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    overhead()
    compare_with_gprof()
    sorting()
    for item in OUT.iterdir():              # keep only the results
        if item.is_dir():
            shutil.rmtree(item)
        elif item.suffix != ".csv":
            item.unlink()
