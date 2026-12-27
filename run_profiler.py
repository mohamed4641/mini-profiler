"""Profile a C program: instrument, compile, run, analyze.

Example:
  python3 run_profiler.py examples/sort_stats.c -o results/sort_stats --args inputs/numbers.txt
"""
import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
from analyze import analyze                              # noqa: E402
from instrument import InstrumentError, instrument      # noqa: E402


def profile(sources, outdir, program_args=(), exclude=(), cc="gcc",
            cflags="-O2", max_events=None, quiet=False):
    """Profile the program and return the exit code of the program."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    generated, include = [], []
    for source in map(Path, sources):
        text, names = instrument(source.read_text(encoding="utf-8"), source, exclude)
        target = outdir / f"{source.stem}_instrumented{source.suffix}"
        target.write_text(text, encoding="utf-8")
        generated.append(str(target))
        include += ["-I", str(source.parent)]            # for the program's own headers
        if not quiet:
            print(f"{source}: instrumented {', '.join(names) or 'nothing'}")

    program = (outdir / "program.exe").resolve()
    subprocess.run([cc, *shlex.split(cflags), "-I", str(HERE / "src"), *include,
                    *generated, str(HERE / "src" / "prof.c"), "-o", str(program), "-lm"],
                   check=True)

    paths, log = outdir / "path_profiles.txt", outdir / "event_log.txt"
    for old in (paths, log):
        old.unlink(missing_ok=True)
    env = dict(os.environ, PROF_PATHS=str(paths.resolve()), PROF_LOG=str(log.resolve()))
    if max_events is not None:
        env["PROF_MAX_EVENTS"] = str(max_events)
    with open(outdir / "program_output.txt", "w", encoding="utf-8") as out:
        code = subprocess.run([str(program), *program_args], stdout=out, env=env).returncode
    if not paths.exists():
        raise RuntimeError(f"the program wrote no profile (exit code {code}); did it crash?")

    report = analyze(paths, log)
    (outdir / "report.txt").write_text(report, encoding="utf-8")
    if not quiet:
        if code:
            print(f"Note: the program ended with exit code {code}")
        print(f"\n{report}\nAll files are in {outdir}")
    return code


def main():
    parser = argparse.ArgumentParser(description="Profile a C program.")
    parser.add_argument("sources", nargs="+", help="C source files")
    parser.add_argument("-o", "--outdir", default="results/run")
    parser.add_argument("--exclude", default="", help="functions to skip, comma separated")
    parser.add_argument("--cc", default="gcc")
    parser.add_argument("--cflags", default="-O2")
    parser.add_argument("--max-events", type=int, help="size limit of the event log")
    parser.add_argument("--args", nargs=argparse.REMAINDER, default=[],
                        help="arguments for the profiled program (must come last)")
    a = parser.parse_args()
    if a.max_events is not None and a.max_events < 1:
        parser.error("--max-events must be at least 1")
    try:
        profile(a.sources, a.outdir, a.args, a.exclude.split(","), a.cc, a.cflags, a.max_events)
    except (InstrumentError, OSError, RuntimeError, ValueError) as error:
        sys.exit(f"Error: {error}")
    except subprocess.CalledProcessError:
        sys.exit("Error: the instrumented program did not compile (see the messages above)")


if __name__ == "__main__":
    main()
