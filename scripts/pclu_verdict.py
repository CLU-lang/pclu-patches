#!/usr/bin/env python3
"""Decide whether a PCLU oracle accepts a CLU program: compile and link it, do not run it.

Usage: pclu_verdict.py <oracle> <file.clu>
Prints "accept" or "reject"; for a rejected program the compiler output follows.
Exit status: 0 accept, 1 reject, 2 usage error.

A program is accepted if a step of the compile ladder of run_corpus.py that has
"-spec src" compiles and links it. The first step of that ladder, without "-spec", is
left out: there the compiler does not know the routines defined later in the file and
skips some checks. A procedure defined later and invoked by a for statement, for
example, is compiled as if it were an iterator (and the program crashes). With
"-spec src" every routine of the file is known, as in a complete type check. The
messages of a rejected program are taken from the last step, which also knows the misc
and useful libraries.
Equate files (*.equ) next to the source are made available for "# include".
"""
import os, re, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_corpus import LADDER, ORACLES, R, compile_unit  # noqa: E402

SCRATCH = os.path.join(os.path.dirname(R), "clu-scratch", "verdict")
ERROR_LINE = re.compile(r"^(\d+):\t(.*)$", re.M)
# The steps of the compile ladder that check a program completely (see above).
VERDICT_LADDER = [step for step in LADDER if "-spec" in step[1]]
# The only warning of the PCLU checker (cmpclu/cdefn1.clu); all other messages are errors.
WARNINGS = ("no own variables initialized?",)


def errors(log):
    """The (line, message) pairs of the error messages in the compiler output, in order."""
    return [(int(m.group(1)), m.group(2).strip()) for m in ERROR_LINE.finditer(log)
            if m.group(2).strip() not in WARNINGS]


def verdict(oracle, src, workdir, equ_dir=None):
    """Compile src with the oracle in workdir (emptied first).
    Returns (accepted, name of the ladder step or None, log of the last step, errors)."""
    os.makedirs(workdir, exist_ok=True)
    for f in os.listdir(workdir):
        p = os.path.join(workdir, f)
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p)
        else:
            os.remove(p)
    with open(os.path.join(workdir, "src.clu"), "w", encoding="utf-8", newline="") as f:
        f.write(src)
    # compile_unit removes every file but src.clu and symbolic links before each step.
    for f in os.listdir(equ_dir) if equ_dir else []:
        if f.endswith(".equ"):
            os.symlink(os.path.abspath(os.path.join(equ_dir, f)), os.path.join(workdir, f))
    log = ""
    for name, pre in VERDICT_LADDER:
        ok, log = compile_unit(oracle, workdir, pre)
        if ok:
            return True, name, log, []
    return False, None, log, errors(log)


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ORACLES:
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        sys.exit(2)
    oracle, path = sys.argv[1], sys.argv[2]
    src = open(path, encoding="utf-8", newline="").read()
    os.makedirs(SCRATCH, exist_ok=True)
    work = tempfile.mkdtemp(dir=SCRATCH)
    try:
        ok, step, log, _ = verdict(oracle, src, work, os.path.dirname(os.path.abspath(path)))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if ok:
        print("accept")
        sys.exit(0)
    print("reject")
    print(log)
    sys.exit(1)


if __name__ == "__main__":
    main()
