"""Turn the event log and the path profiles into a readable report.

Usage:  python3 src/analyze.py path_profiles.txt event_log.txt

Everything is computed twice, once from each file, and compared.
Times are handled as whole nanoseconds, so the comparison is exact.
"""
import sys
from collections import defaultdict


def to_ns(text):
    seconds, fraction = text.split(".")
    return int(seconds) * 10**9 + int(fraction)


def sec(ns):
    return f"{ns / 1e9:.6f}"


def read_paths(filename):
    """Return {path tuple: [calls, inclusive ns, exclusive ns]}."""
    paths = {}
    with open(filename, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            calls, inclusive, exclusive, path = line.split(None, 3)
            key = tuple(path.strip().split(" -> "))
            paths[key] = [int(calls), to_ns(inclusive), to_ns(exclusive)]
    return paths


def read_log(filename):
    """Return ([(time ns, event, function, caller)], truncated?)."""
    events, truncated = [], False
    with open(filename, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                truncated = truncated or "TRUNCATED" in line
                continue
            time, event, function, caller = line.split()
            events.append((to_ns(time), event, function, caller))
    return events, truncated


def paths_from_log(events):
    """Rebuild the path profiles from the log with a call stack.

    This is Algorithm 1 of the lecture, extended with exclusive time.
    """
    paths = {}
    stack = []                                # [function, start, child time]
    for time, event, function, caller in events:
        if event == "Start":
            expected = stack[-1][0] if stack else "-"
            if caller != expected:
                raise ValueError(f"{function}: caller {caller}, expected {expected}")
            stack.append([function, time, 0])
            entry = paths.setdefault(tuple(s[0] for s in stack), [0, 0, 0])
            entry[0] += 1
        else:
            key = tuple(s[0] for s in stack)
            name, start, child_time = stack.pop()
            if name != function:
                raise ValueError(f"End of {function}, but {name} is running")
            elapsed = time - start
            paths[key][1] += elapsed
            paths[key][2] += elapsed - child_time
            if stack:
                stack[-1][2] += elapsed
    if stack:
        raise ValueError("the log ends before all functions ended")
    return paths


def function_totals(paths):
    totals = defaultdict(lambda: [0, 0, 0])
    for path, values in paths.items():
        for i, value in enumerate(values):
            totals[path[-1]][i] += value
    return dict(totals)


def caller_callee(paths):
    edges = defaultdict(int)
    for path, (calls, _, _) in paths.items():
        if len(path) > 1:
            edges[path[-2], path[-1]] += calls
    return dict(edges)


def hot_path(paths):
    """From the root, always follow the child with the most inclusive time.
    Stop at a function that spends more time in its own code than in any child.

    Inclusive time already contains the children, so it is never added up
    along the path (that would count the same time several times).
    """
    path = max((p for p in paths if len(p) == 1), key=lambda p: paths[p][1])
    while True:
        children = [p for p in paths if len(p) == len(path) + 1 and p[:-1] == path]
        if not children:
            return path
        heaviest = max(children, key=lambda p: paths[p][1])
        if paths[path][2] > paths[heaviest][1]:
            return path
        path = heaviest


def make_report(paths, log_note):
    total = sum(v[1] for p, v in paths.items() if len(p) == 1) or 1
    totals = function_totals(paths)
    out = ["FUNCTION SUMMARY (slowest first, by exclusive time)",
           f"{'Function':<24}{'Calls':>10}{'Inclusive(s)':>15}{'Exclusive(s)':>15}{'Excl. %':>10}"]
    for name, (calls, inc, exc) in sorted(totals.items(), key=lambda x: -x[1][2]):
        out.append(f"{name:<24}{calls:>10}{sec(inc):>15}{sec(exc):>15}{100 * exc / total:>10.1f}")

    out += ["", "WHO CALLED WHOM", f"{'Caller':<24}{'Callee':<24}{'Calls':>10}"]
    for (caller, callee), calls in caller_callee(paths).items():
        out.append(f"{caller:<24}{callee:<24}{calls:>10}")

    out += ["", "CALL TREE (calls, inclusive time, share of the run)"]
    for path, (calls, inc, _) in paths.items():
        label = "    " * (len(path) - 1) + path[-1]
        out.append(f"{label:<44}{calls:>9}{sec(inc):>13}{100 * inc / total:>8.1f}%")

    hot = hot_path(paths)
    slowest = max(totals, key=lambda n: totals[n][2])
    out += ["", "HOT PATH",
            f"{' -> '.join(hot)}   ({sec(paths[hot][1])} s, {100 * paths[hot][1] / total:.1f}% of the run)",
            f"Function to optimize first: {slowest} "
            f"({100 * totals[slowest][2] / total:.1f}% of the run is spent inside it)"]

    if any(len(set(p)) < len(p) for p in paths):
        out += ["", "WARNING: recursion found. Inclusive times per function are too high."]
    out += ["", "CHECK", log_note]
    return "\n".join(out) + "\n"


def analyze(paths_file, log_file):
    paths = read_paths(paths_file)
    events, truncated = read_log(log_file)
    if truncated:
        note = f"Event log was truncated ({len(events)} events kept), so it was not compared."
    elif paths_from_log(events) == paths:
        note = f"OK: event log ({len(events)} events) and path profiles give identical results."
    else:
        raise ValueError("event log and path profiles do not agree")
    return make_report(paths, note)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(analyze(sys.argv[1], sys.argv[2]), end="")
