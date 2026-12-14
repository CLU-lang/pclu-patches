#!/usr/bin/env python3
"""Check new Rosetta Code solutions on the JVM implementation and the oracles.

Usage: check_solution.py <solution dir>... --jar JAR [--jobs N] [--timeout S]
                         [--diff N] [--keep DIR]

A solution directory holds prog.clu and, as in a golden case, optionally
stdin.txt, args.txt and files/; expected.txt is the output the task page
shows, where the solution reproduces it exactly.

Each solution is
  - checked: "java -jar JAR --check" reports no error and no warning, and
    pclu_verdict.py accepts it on oracle32;
  - run four times: on the JVM with 32-bit and with 64-bit int, on oracle32
    and on oracle64-jon.
It passes when the JVM matches the oracle of the same int width byte for byte
in stdout, stderr and exit status. Differences between the two widths and
from expected.txt are reported but do not fail the check.

With --keep DIR the outputs are written to DIR/<slug>/<run>.{out,err,rc}.
Exits 1 if any solution fails.
"""
import concurrent.futures as cf, difflib, os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_impl import ROOT, arg, run_case  # noqa: E402

RUNS = ("java32", "oracle32", "java64", "oracle64")


def commands(jar):
    pclu = os.path.join(ROOT, "scripts", "pclu_run.sh")
    return {"java32": f"java -XX:-UsePerfData -jar {jar} {{src}}",
            "java64": f"java -XX:-UsePerfData -jar {jar} --int-bits=64 {{src}}",
            "oracle32": f"{pclu} oracle32 {{src}}",
            "oracle64": f"{pclu} oracle64-jon {{src}}"}


def case_dir(sol, tmp):
    """A golden-style case directory for run_case: src.clu plus the inputs."""
    d = os.path.join(tmp, os.path.basename(sol.rstrip("/")))
    os.makedirs(d)
    shutil.copyfile(os.path.join(sol, "prog.clu"), os.path.join(d, "src.clu"))
    for f in os.listdir(sol):
        p = os.path.join(sol, f)
        if f in ("stdin.txt", "args.txt") or f.endswith(".equ"):
            shutil.copyfile(p, os.path.join(d, f))
        elif f == "files":
            shutil.copytree(p, os.path.join(d, f))
    return d


def static_checks(sol, jar):
    problems = []
    src = os.path.join(sol, "prog.clu")
    p = subprocess.run(["java", "-XX:-UsePerfData", "-jar", jar, "--check", src], capture_output=True, text=True)
    if p.returncode != 0 or p.stdout.strip() or p.stderr.strip():
        problems.append("JVM check: " + (p.stdout + p.stderr).strip().replace("\n", " | ")[:400])
    p = subprocess.run([os.path.join(ROOT, "scripts", "pclu_verdict.py"), "oracle32", src],
                       capture_output=True, text=True)
    if p.returncode != 0:
        problems.append("oracle32 verdict: " + p.stdout.strip().replace("\n", " | ")[:400])
    return problems


def diff(a, b, n, la, lb):
    return list(difflib.unified_diff(a.decode("utf-8", "replace").splitlines(),
                                     b.decode("utf-8", "replace").splitlines(),
                                     la, lb, lineterm="", n=1))[:n]


def main():
    args = sys.argv[1:]
    if "--jar" not in args:
        sys.exit(__doc__)
    jar = os.path.abspath(arg(args, "--jar", ""))
    jobs, timeout, ndiff = arg(args, "--jobs", 8), arg(args, "--timeout", 600), arg(args, "--diff", 12)
    keep = arg(args, "--keep", "")
    sols, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a in ("--jar", "--jobs", "--timeout", "--diff", "--keep"):
            skip = True
        else:
            sols.append(a)
    cmds = commands(jar)
    tmp = tempfile.mkdtemp(prefix="clu-solution-", dir=os.path.join(os.path.dirname(ROOT), "clu-scratch"))
    try:
        cases = {s: case_dir(s, tmp) for s in sols}
        with cf.ThreadPoolExecutor(jobs) as ex:
            checks = {s: ex.submit(static_checks, s, jar) for s in sols}
            runs = {(s, r): ex.submit(run_case, cases[s], cmds[r], timeout) for s in sols for r in RUNS}
            failed = 0
            for s in sols:
                name = os.path.basename(s.rstrip("/"))
                res = {r: runs[(s, r)].result() for r in RUNS}
                problems, notes, lines = list(checks[s].result()), [], []
                for j, o in (("java32", "oracle32"), ("java64", "oracle64")):
                    (jrc, jout, jerr), (orc, oout, oerr) = res[j], res[o]
                    if "timeout" in (jrc, orc):
                        problems.append(f"{j if jrc == 'timeout' else o} timed out")
                        continue
                    if jrc != orc:
                        problems.append(f"{j} exit {jrc}, {o} exit {orc}")
                    if jout != oout:
                        problems.append(f"{j} stdout differs from {o}")
                        lines += diff(oout, jout, ndiff, o, j)
                    if jerr != oerr:
                        problems.append(f"{j} stderr differs from {o}")
                        lines += diff(oerr, jerr, ndiff, o, j)
                if res["oracle32"][:3] != res["oracle64"][:3]:
                    notes.append("32-bit and 64-bit runs differ")
                exp = os.path.join(s, "expected.txt")
                if os.path.isfile(exp) and open(exp, "rb").read() != res["oracle32"][1]:
                    notes.append("output differs from expected.txt")
                    lines += diff(open(exp, "rb").read(), res["oracle32"][1], ndiff, "expected", "oracle32")
                if res["oracle32"][0] not in (0, "timeout"):
                    notes.append(f"oracle32 exit {res['oracle32'][0]}: "
                                 + res["oracle32"][2].decode("utf-8", "replace").strip()[-200:])
                if keep:
                    d = os.path.join(keep, name)
                    os.makedirs(d, exist_ok=True)
                    for r in RUNS:
                        rc, out, err = res[r]
                        open(os.path.join(d, r + ".out"), "wb").write(out)
                        open(os.path.join(d, r + ".err"), "wb").write(err)
                        open(os.path.join(d, r + ".rc"), "w").write(f"{rc}\n")
                failed += bool(problems)
                print(f"{'FAIL' if problems else 'pass'} {name}" +
                      "".join(f"\n     problem: {p}" for p in problems) +
                      "".join(f"\n     note: {n}" for n in notes), flush=True)
                for line in lines:
                    print("       " + line)
        print(f"\n{len(sols) - failed} passed, {failed} failed, {len(sols)} total")
        sys.exit(1 if failed else 0)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
