"""Run with:  python3 tests/test_profiler.py"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "scripts")]
from analyze import (function_totals, hot_path, paths_from_log,  # noqa: E402
                     read_log, read_paths)
from generate_program import generate                            # noqa: E402
from instrument import InstrumentError, find_functions           # noqa: E402
from run_profiler import profile                                 # noqa: E402

# The event log printed on slide 30 of the lecture.
SLIDE = """0.00 Start main -|0.01 Start f1 main|0.02 Start cube f1|2.02 End cube f1
2.03 End f1 main|2.04 Start f2 main|2.05 Start square f2|3.05 End square f2
3.06 Start cube f2|5.06 End cube f2|5.07 End f2 main|5.08 Start cube main
7.08 End cube main|7.09 Start square main|8.09 End square main|8.10 End main -"""


class ProfilerTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def run_source(self, text, suffix=".c", **options):
        source = self.dir / f"test{suffix}"
        source.write_text(text)
        profile([source], self.dir / "out", quiet=True, **options)
        return read_paths(self.dir / "out" / "path_profiles.txt")

    def test_numbers_of_the_lecture(self):
        events = []
        for line in SLIDE.replace("|", "\n").splitlines():
            time, event, function, caller = line.split()
            events.append((round(float(time) * 100), event, function, caller))
        paths = paths_from_log(events)
        totals = function_totals(paths)       # in 1/100 s: calls, inclusive, exclusive
        self.assertEqual(totals, {"main": [1, 810, 5], "f1": [1, 202, 2], "f2": [1, 303, 3],
                                  "cube": [3, 600, 600], "square": [2, 200, 200]})
        self.assertEqual(hot_path(paths), ("main", "f2", "cube"))

    def test_random_programs_have_exact_call_counts(self):
        for seed in range(30):
            with self.subTest(seed=seed):
                source, expected = generate(seed)
                paths = self.run_source(source)      # also compares log and paths
                self.assertEqual({p: v[0] for p, v in paths.items()}, expected)
                self.assertTrue(all(v[2] >= 0 for v in paths.values()))

    def test_unusual_c_code_and_exit(self):
        paths = self.run_source((ROOT / "tests" / "edge_cases.c").read_text(),
                                cflags="-O2 -Wall -Werror")
        self.assertEqual({p: v[0] for p, v in paths.items()}, {
            ("main",): 1,
            ("main", "many_returns"): 3,
            ("main", "returns_pointer"): 1,
            ("main", "split_over_lines"): 1,
            ("main", "split_over_lines", "many_returns"): 1,
            ("main", "nested_exit"): 1,
            ("main", "nested_exit", "does_nothing"): 1})

    def test_program_output_does_not_change(self):
        source = ROOT / "examples" / "text_stats.c"
        text = ROOT / "tests" / "edge_cases.c"       # any text file will do
        plain = self.dir / "plain.exe"
        subprocess.run(["gcc", source, "-o", plain], check=True)
        before = subprocess.run([plain, text], capture_output=True, text=True).stdout
        profile([source], self.dir / "out", [str(text)], quiet=True)
        self.assertEqual((self.dir / "out" / "program_output.txt").read_text(), before)

    def test_simple_cpp(self):
        paths = self.run_source("#include <iostream>\nint twice(int x) { return 2 * x; }\n"
                                "int main() { std::cout << twice(2) << twice(3); }\n",
                                suffix=".cpp", cc="g++")
        self.assertEqual(paths["main", "twice"][0], 2)

    def test_truncated_log_keeps_complete_paths(self):
        source = ("static int s; void f(void) { s++; }\n"
                  "int main(void) { for (int i = 0; i < 100; i++) f(); return 0; }\n")
        paths = self.run_source(source, max_events=10)
        events, truncated = read_log(self.dir / "out" / "event_log.txt")
        self.assertEqual((len(events), truncated, paths["main", "f"][0]), (10, True, 100))

    def test_program_with_two_files(self):
        (self.dir / "helper.h").write_text("int helper(int x);\n")
        (self.dir / "helper.c").write_text('#include "helper.h"\nint helper(int x) { return x; }\n')
        (self.dir / "a.c").write_text('#include "helper.h"\nint main(void) { return helper(0); }\n')
        profile([self.dir / "a.c", self.dir / "helper.c"], self.dir / "out", quiet=True)
        paths = read_paths(self.dir / "out" / "path_profiles.txt")
        self.assertEqual(list(paths), [("main",), ("main", "helper")])

    def test_hot_path_stops_at_the_function_doing_the_work(self):
        paths = {("main",): [1, 100, 5], ("main", "f"): [1, 95, 65], ("main", "f", "g"): [9, 30, 30]}
        self.assertEqual(hot_path(paths), ("main", "f"))

    def test_excluded_function(self):
        paths = self.run_source("void f(void) {}\nint main(void) { f(); return 0; }\n",
                                exclude=["f"])
        self.assertEqual(list(paths), [("main",)])

    def test_unbalanced_braces_are_reported(self):
        with self.assertRaises(InstrumentError):
            find_functions("int main(void) { ")


if __name__ == "__main__":
    unittest.main()
