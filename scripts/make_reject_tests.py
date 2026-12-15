#!/usr/bin/env python3
"""Check a directory of compile-time test cases against a PCLU oracle and record its verdicts.

Usage: make_reject_tests.py <dir> <oracle> [--jobs N]
  e.g. make_reject_tests.py tests/reject oracle32
       make_reject_tests.py tests/reject64 oracle64-jon
       make_reject_tests.py tests/accept oracle32

Every <dir>/<group>/<name>.clu is one case. What the case expects is written in it:
  a line with the comment "% error"   the program is wrong; an implementation must report
                                      an error on that line (there may be several such lines)
  a line with the comment "% warn"    the program is accepted, but an implementation should
                                      warn on that line (PCLU is more lenient than the manual)
  neither                             the program is correct and must be accepted
The script stops with an error if the oracle disagrees with the case: a case with
"% error" that the oracle accepts, or a case without one that it rejects. A rejected case
whose first oracle error is not on a marked line is reported, but is kept: the marked line
is the specification, the line PCLU reports is for information.
Writes <dir>/expected.tsv: case, expected verdict (reject/warn/accept), marked lines,
line of the first oracle error, first oracle message.
"""
import argparse, concurrent.futures as cf, os, re, sys, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pclu_verdict import SCRATCH, verdict  # noqa: E402
from run_corpus import ORACLES  # noqa: E402

MARK = re.compile(r"%\s*(error|warn)\b")


def expectation(src):
    marks = {"error": [], "warn": []}
    for n, line in enumerate(src.split("\n"), 1):
        m = MARK.search(line)
        if m:
            marks[m.group(1)].append(n)
    if marks["error"]:
        return "reject", marks["error"]
    if marks["warn"]:
        return "warn", marks["warn"]
    return "accept", []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("oracle", choices=sorted(ORACLES))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    cases = sorted(os.path.relpath(os.path.join(d, f), a.dir)
                   for d, _, fs in os.walk(a.dir) for f in fs if f.endswith(".clu"))
    lock, slots, count = threading.Lock(), threading.local(), [0]
    run = os.path.join(SCRATCH, f"tests-{os.getpid()}")

    def one(case):
        if not hasattr(slots, "dir"):
            with lock:
                slots.dir = os.path.join(run, str(count[0]))
                count[0] += 1
        path = os.path.join(a.dir, case)
        src = open(path, encoding="utf-8", newline="").read()
        want, lines = expectation(src)
        ok, _, log, errs = verdict(a.oracle, src, slots.dir, os.path.dirname(os.path.abspath(path)))
        return case, want, lines, ok, log, errs

    rows, problems, notes = [], [], []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for case, want, lines, ok, log, errs in ex.map(one, cases):
            first = errs[0] if errs else ("-", "-")
            if want == "reject" and ok:
                problems.append(f"{case}: marked '% error', but {a.oracle} accepts it")
            elif want != "reject" and not ok:
                problems.append(f"{case}: {a.oracle} rejects it:\n{log}")
            elif want == "reject" and first[0] not in lines:
                notes.append(f"{case}: {a.oracle} reports line {first[0]} ({first[1]}), marked {lines}")
            rows.append([case, want, ",".join(map(str, lines)) or "-", str(first[0]),
                         str(first[1]).replace("\t", " ")])
    for n in notes:
        print("note:", n)
    if problems:
        for p in problems:
            print("ERROR:", p, file=sys.stderr)
        sys.exit(1)
    with open(os.path.join(a.dir, "expected.tsv"), "w", encoding="utf-8") as f:
        f.write("case\texpected\tmarked lines\toracle line\toracle message\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    print(f"{len(rows)} cases agree with {a.oracle}; {len(notes)} with the first oracle error on another line")


if __name__ == "__main__":
    main()
