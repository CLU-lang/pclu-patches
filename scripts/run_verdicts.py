#!/usr/bin/env python3
"""Decide with a PCLU oracle whether it accepts each program of a directory.

Usage: run_verdicts.py <dir> <oracle> [--jobs N]

Takes the ids from <dir>/manifest.tsv (as written by make_mutants.py) and decides
<dir>/<id>.clu with pclu_verdict.verdict. Writes <dir>/verdicts-<oracle>.tsv:
  id, verdict (accept/reject), ladder step, line of the first error (or -),
  first error message (or -)
and the compiler output of every rejected program to <dir>/logs-<oracle>/<id>.log.
Ids already in the verdict file are skipped, so an interrupted run can be continued.
"""
import argparse, concurrent.futures as cf, os, shutil, sys, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pclu_verdict import SCRATCH, verdict  # noqa: E402
from run_corpus import ORACLES  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("oracle", choices=sorted(ORACLES))
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    ids = [l.split("\t")[0] for l in open(os.path.join(a.dir, "manifest.tsv"), encoding="utf-8")][1:]
    out = os.path.join(a.dir, f"verdicts-{a.oracle}.tsv")
    logs = os.path.join(a.dir, f"logs-{a.oracle}")
    os.makedirs(logs, exist_ok=True)
    done = set()
    if os.path.exists(out):
        done = {l.split("\t")[0] for l in open(out, encoding="utf-8")}
    else:
        open(out, "w").write("id\tverdict\tstep\tline\tmessage\n")
    todo = [i for i in ids if i not in done]
    print(f"{len(todo)} of {len(ids)} programs to decide", flush=True)
    lock, slots, count = threading.Lock(), threading.local(), [0]
    run = os.path.join(SCRATCH, f"run-{os.getpid()}")

    def one(mid):
        if not hasattr(slots, "dir"):
            with lock:
                slots.dir = os.path.join(run, str(count[0]))
                count[0] += 1
        src = open(os.path.join(a.dir, mid + ".clu"), encoding="utf-8", newline="").read()
        ok, step, log, errs = verdict(a.oracle, src, slots.dir)
        line, msg = (str(errs[0][0]), errs[0][1].replace("\t", " ")) if errs else ("-", "-")
        if not ok:
            open(os.path.join(logs, mid + ".log"), "w", encoding="utf-8").write(log)
        row = "\t".join([mid, "accept" if ok else "reject", step or "-", line, msg])
        with lock:
            with open(out, "a", encoding="utf-8") as f:
                f.write(row + "\n")
        return ok

    accepted = n = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for ok in ex.map(one, todo):
            n += 1
            accepted += ok
            if n % 200 == 0:
                print(f"{n}/{len(todo)} decided, {accepted} accepted", flush=True)
    shutil.rmtree(run, ignore_errors=True)
    print(f"DONE: {n} decided, {accepted} accepted", flush=True)


if __name__ == "__main__":
    main()
