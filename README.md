# Mini Profiler for C programs

Project for CSE433/CSE423 Software Performance Evaluation.

The profiler adds instrumentation code to every function of a C program,
runs the program, and saves two text files:

- `path_profiles.txt`: calls, inclusive time and exclusive time of every call path
- `event_log.txt`: every function start and end, with its caller

It then writes `report.txt` with a function summary, who called whom, the call
tree and the hot path.

## Requirements

- Python 3.8 or newer
- GCC or Clang (Linux, macOS, or WSL/MinGW on Windows)
- Optional: `gprof` for the comparison, `pip install matplotlib` for the figures

Developed and tested on Ubuntu 24.04 with GCC 13.3 and Python 3.13.

## Quick start

```
python3 run_profiler.py examples/lecture_example.c -o results/lecture_example
python3 run_profiler.py examples/sort_stats.c -o results/sort_stats --args inputs/numbers.txt
```

Options: `--exclude swap,mean` skips functions, `--max-events N` limits the event
log (default 1,000,000), `--cflags "-O0 -g"` and `--cc clang` change the compiler.
`--args` must come last.

## Replicate all results

```
python3 run_all.py
```

This takes about one minute. It creates the inputs, runs the tests, profiles the
three examples, runs the performance evaluation and draws the figures. Call counts
will be identical to ours. Times depend on the computer.

Each step can also be run alone, from this folder:

| Command | Purpose |
|---|---|
| `python3 scripts/generate_inputs.py --numbers 1000` | create the input text files |
| `python3 scripts/generate_program.py --seed 5 -o inputs/generated.c` | create a random C program with known call counts |
| `python3 tests/test_profiler.py` | run the automatic tests |
| `python3 scripts/evaluate.py` | measure overhead, compare with gprof, compare the sorts |
| `python3 scripts/make_figures.py` | draw the figures (after `evaluate.py`) |

## Folders

| Path | Content |
|---|---|
| `run_profiler.py` | instrument, compile, run and analyze one program |
| `src/instrument.py` | finds the functions and inserts `PROF_FUNCTION();` |
| `src/prof.h`, `src/prof.c` | C code that records the events and writes the text files |
| `src/analyze.py` | reads both text files and writes the report |
| `examples/` | C programs to profile |
| `inputs/` | input text files |
| `results/` | output text files, instrumented code, evaluation, figures |

## Instrumenting by hand

`PROF_FUNCTION();` can also be written by hand as the first line of a function:

```c
#include "prof.h"
int square(int x) { PROF_FUNCTION(); return x * x; }
int main(void)    { PROF_FUNCTION(); return square(2) - 4; }
```

```
gcc -Isrc my_program.c src/prof.c -o my_program
./my_program        # writes path_profiles.txt and event_log.txt here
```

## Limitations

- Recursion and object-oriented code are not supported, as the assignment allows.
- Single-threaded programs only.
- Nothing is saved if the program crashes.
- Very small functions that are called very often look slower than they are.
