#!/usr/bin/env python3
"""Compile and run every Rosetta Code CLU program with each PCLU oracle.

Usage: run_corpus.py <corpusdir> <rundir> [oracle ...] [--jobs N] [--only SLUG] [--timeout S]
Writes <rundir>/<oracle>/<slug>/<unit>/{src.clu,compile.log,prog,stdout.txt,stderr.txt}
and <rundir>/results.json (summarized by report.py). With --only or a subset of the
oracles, the new results replace the matching earlier ones in results.json; the
other results are kept.

A program gets the input prepared for it in corpus/input/<slug>/<unit>/, if any:
  stdin.txt   bytes for standard input (otherwise standard input is /dev/null)
  args.txt    command line arguments, one per line
  files/      files to put into the working directory
"""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root
ORACLES = {
    "oracle32":      {"CLUHOME": f"{R}/oracle32"},
    "oracle64-jon":  {"CLUHOME": f"{R}/oracle64-jon"},
    "oracle64-oclu": {"CLUHOME": f"{R}/oracle64-oclu", "HOME": f"{R}/deps",
                      "PATH": f"{R}/deps/bin:" + os.environ["PATH"]},
}
TIMEOUT_RUN, TIMEOUT_COMPILE = 20, 120
INPUT = os.path.join(R, "corpus", "input")


def fixture(slug, unit):
    """The input prepared for a program: (path of stdin.txt or None, arguments, path of files/ or None)."""
    d = os.path.join(INPUT, slug, unit)
    stdin, args, files = os.path.join(d, "stdin.txt"), os.path.join(d, "args.txt"), os.path.join(d, "files")
    arglist = open(args, encoding="utf-8").read().split("\n") if os.path.isfile(args) else []
    if arglist and arglist[-1] == "":
        arglist.pop()
    return (stdin if os.path.isfile(stdin) else None, arglist, files if os.path.isdir(files) else None)


def place_files(files, d):
    """Copy the prepared files of a program into its working directory."""
    for f in os.listdir(files) if files else []:
        target = os.path.join(d, f)
        if os.path.lexists(target):
            os.remove(target)
        shutil.copyfile(os.path.join(files, f), target)


def env_for(o):
    e = dict(os.environ)
    e.update(ORACLES[o])
    return e


def units(taskdir):
    """Split the code blocks of one task into compilable units.
    A block with start_up is a main program; blocks without it are helper modules
    that get added to every main program of the same task."""
    progs = sorted((f for f in os.listdir(taskdir) if re.fullmatch(r"prog\d+\.clu", f)),
                   key=lambda f: int(re.findall(r"\d+", f)[0]))
    srcs = {p: open(os.path.join(taskdir, p), encoding="utf-8").read() for p in progs}
    mains = [p for p in progs if re.search(r"^\s*start_up\s*=\s*proc", srcs[p], re.M)]
    helpers = [p for p in progs if p not in mains]
    return [(m[:-4], "\n".join([srcs[m]] + [srcs[h] for h in helpers])) for m in mains], len(helpers)


def norm(s):
    lines = [l.rstrip() for l in s.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def sh(cmd, cwd, env, timeout, stdin=subprocess.DEVNULL):
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, stdin=stdin, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        return "timeout", (e.stdout or b"").decode("utf-8", "replace"), (e.stderr or b"").decode("utf-8", "replace")


# Fallback ladder: plain compile; spec first (forward references); + misc.lib (bigint);
# + useful.lib (get_argv, log, ...); + lowlev.lib (set_argv, _local_time).  The first
# variant that links wins.
LADDER = [
    ("plain", []),
    ("spec", ["-spec", "src"]),
    ("misc", ["-merge", "~CLU/lib/misc", "-spec", "src"]),
    ("misc+useful", ["-merge", "~CLU/lib/misc", "-merge", "~CLU/lib/useful", "-spec", "src"]),
    ("misc+useful+lowlev", ["-merge", "~CLU/lib/misc", "-merge", "~CLU/lib/useful",
                            "-merge", "~CLU/lib/lowlev", "-spec", "src"]),
]


MAX_OUT = 16 * 1024 * 1024  # bytes of stdout/stderr per program (RLIMIT_FSIZE)
MAX_MEM = 2 * 1024 ** 3     # address space per program (RLIMIT_AS); the machine may be shared


def limits():
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_OUT, MAX_OUT))
    hard = resource.getrlimit(resource.RLIMIT_AS)[1]
    mem = MAX_MEM if hard == resource.RLIM_INFINITY else min(MAX_MEM, hard)
    resource.setrlimit(resource.RLIMIT_AS, (mem, mem))


def run_prog(d, env, timeout, stdin=None, args=()):
    """Run ./prog with stdout/stderr going to files instead of pipes, with size and memory limits."""
    with open(os.path.join(d, "stdout.txt"), "wb") as fo, open(os.path.join(d, "stderr.txt"), "wb") as fe, \
            open(stdin or os.devnull, "rb") as fi:
        try:
            rc = subprocess.run(["./prog", *args], cwd=d, env=env, stdin=fi, stdout=fo, stderr=fe,
                                timeout=timeout, preexec_fn=limits).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    rd = lambda f, n: open(os.path.join(d, f), "rb").read(n).decode("utf-8", "replace")
    return rc, rd("stdout.txt", 1024 * 1024), rd("stderr.txt", 4096)


def compile_unit(o, d, pre):
    env, home = env_for(o), ORACLES[o]["CLUHOME"]
    for f in os.listdir(d):
        if f != "src.clu" and not os.path.islink(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
    cmd = [f"{home}/exe/pclu"] + pre + ["-opt", "-compile", "src"]
    rc, out, err = sh(cmd, d, env, TIMEOUT_COMPILE)
    log = f"$ {' '.join(cmd)}\nrc={rc}\n{out}\n{err}"
    if not os.path.exists(os.path.join(d, "src.o")):
        return False, log
    rc2, out2, err2 = sh([f"{home}/exe/plink", "-opt", "-o", "prog", "src.o"], d, env, TIMEOUT_COMPILE)
    log += f"\n$ plink\nrc={rc2}\n{out2}\n{err2}"
    return os.path.exists(os.path.join(d, "prog")), log


def run_one(o, corpus, rundir, slug, unit, src):
    d = os.path.join(rundir, o, slug, unit)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "src.clu"), "w", encoding="utf-8").write(src)
    logs, ok, variant = [], False, None
    for name, pre in LADDER:
        ok, log = compile_unit(o, d, pre)
        logs.append(f"===== {name} =====\n{log}")
        if ok:
            variant = name
            break
    open(os.path.join(d, "compile.log"), "w").write("\n\n".join(logs))
    stdin, args, files = fixture(slug, unit)
    # reads_input: reads standard input and no input is prepared for it;
    # nondeterministic: depends on the clock, or on a command line that is not prepared
    res = {"oracle": o, "slug": slug, "unit": unit, "compiled": ok, "variant": variant,
           "merged_misc": variant not in (None, "plain", "spec"),
           "reads_input": bool(re.search(r"primary_input", src)) and stdin is None,
           "input": {"stdin": stdin is not None, "args": args, "files": sorted(os.listdir(files)) if files else []}}
    res["nondeterministic"] = bool(re.search(r"\bnow\s*\(|random\$seed|_get_runtime", src)
                                   or (re.search(r"get_argv", src) and not args))
    if ok:
        data = os.path.join(R, "corpus", "data")  # unixdict.txt etc., as assumed by Rosetta Code
        for f in os.listdir(data) if os.path.isdir(data) else []:
            if not os.path.exists(os.path.join(d, f)):
                os.symlink(os.path.join(data, f), os.path.join(d, f))
        place_files(files, d)
        rc, out, err = run_prog(d, env_for(o), TIMEOUT_RUN, stdin, args)
        res.update(rc=rc, stdout=norm(out), stderr_tail=err[-300:])
    return res


def main():
    args = sys.argv[1:]
    global TIMEOUT_RUN
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 6
    TIMEOUT_RUN = int(args[args.index("--timeout") + 1]) if "--timeout" in args else TIMEOUT_RUN
    only = args[args.index("--only") + 1] if "--only" in args else None
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--jobs", "--only", "--timeout"))]
    corpus, rundir, oracles = pos[0], pos[1], pos[2:] or list(ORACLES)
    work = []
    expected = {}
    for slug in sorted(os.listdir(corpus)):
        td = os.path.join(corpus, slug)
        if not os.path.isdir(td) or (only and slug != only):
            continue
        us, nhelp = units(td)
        exps = [norm(open(os.path.join(td, f), encoding="utf-8").read())
                for f in sorted(os.listdir(td), key=lambda f: (len(f), f)) if re.fullmatch(r"expected\d+\.txt", f)]
        expected[slug] = {"outputs": exps, "units": [u for u, _ in us], "helpers": nhelp}
        for unit, src in us:
            for o in oracles:
                work.append((o, corpus, rundir, slug, unit, src))
    print(f"{len(work)} compile+run jobs", flush=True)
    results = []
    with cf.ThreadPoolExecutor(jobs) as ex:
        for i, r in enumerate(ex.map(lambda w: run_one(*w), work), 1):
            results.append(r)
            if i % 50 == 0:
                print(f"  {i}/{len(work)}", flush=True)
    path = os.path.join(rundir, "results.json")
    # A partial run (one task or a subset of the oracles) replaces only its own results.
    if (only or set(oracles) != set(ORACLES)) and os.path.exists(path):
        old = json.load(open(path))
        done = {(r["oracle"], r["slug"], r["unit"]) for r in results}
        results = [r for r in old["results"] if (r["oracle"], r["slug"], r["unit"]) not in done] + results
        expected = {**old["expected"], **expected}
    json.dump({"expected": expected, "results": results}, open(path, "w"), indent=1)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
