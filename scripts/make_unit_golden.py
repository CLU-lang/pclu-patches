#!/usr/bin/env python3
"""Freeze the outputs of the programs that consist of several units as golden files.

Usage: make_unit_golden.py <cases dir> <goldendir> [--oracle NAME] [--jobs N] [--timeout S]

A case (<cases dir>/<name>/) holds the program src.clu, the library units
lib/*.clu, equate files lib/*.equ for them, and optionally stdin.txt and
args.txt. Libraries from libraries/ that the case names in libs.txt are added
to lib/ (with the libraries they require); expected.txt, if present, is the
output the program must print (see check_units.py). Each case is compiled and run twice with the oracle (default:
oracle32) through scripts/pclu_run_units.sh. It becomes a golden case only if
the program compiled and both runs agree byte for byte:

  <goldendir>/<name>/main/src.clu, lib/, stdin.txt, args.txt   the case as it is,
                              with the libraries of libs.txt in lib/
  <goldendir>/<name>/main/stdout.txt, stderr.txt, case.json
                              (case.json: exit status and the seconds the
                              faster run of the program took, compiling
                              not included)
  <goldendir>/index.tsv, excluded.tsv
"""
import concurrent.futures as cf, json, os, shlex, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_impl import ROOT, arg, materialize_libs  # noqa: E402
from make_golden import oracle_commits  # noqa: E402


def arguments(case):
    """The program arguments of a case: the lines of args.txt."""
    path = os.path.join(case, "args.txt")
    if not os.path.isfile(path):
        return []
    lines = open(path, encoding="utf-8").read().split("\n")
    return lines[:-1] if lines[-1] == "" else lines


def run_units(case, command, timeout):
    """Run command (a list) with the arguments and the standard input of the case, in an
    empty directory. Returns (exit status or "timeout", stdout, stderr, seconds). The
    seconds are those of the program alone if the command (scripts/pclu_run_units.sh)
    reports them, else those of the whole command."""
    stdin = os.path.join(case, "stdin.txt")
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="clu-units-") as w:
        seconds = os.path.join(w, ".seconds")
        env = {**os.environ, "CLU_RUN_SECONDS": seconds}
        try:
            with open(stdin if os.path.isfile(stdin) else os.devnull, "rb") as fi:
                p = subprocess.run(command + arguments(case), cwd=w, stdin=fi, capture_output=True,
                                   timeout=timeout, env=env)
            elapsed = time.monotonic() - t0
            if os.path.isfile(seconds) and open(seconds).read().strip():
                elapsed = float(open(seconds).read().strip())
            return p.returncode, p.stdout, p.stderr, elapsed
        except subprocess.TimeoutExpired as e:
            return "timeout", e.stdout or b"", e.stderr or b"", time.monotonic() - t0


def case_names(cases):
    return sorted(c for c in os.listdir(cases) if os.path.isfile(os.path.join(cases, c, "src.clu")))


def prepare(cases, names, tmp):
    """The directory of each case, ready to run: a case with libs.txt is copied to tmp,
    without libs.txt, and the libraries it names are added to its lib/."""
    dirs = {}
    for n in names:
        case = os.path.join(cases, n)
        if not os.path.isfile(os.path.join(case, "libs.txt")):
            dirs[n] = case
            continue
        d = os.path.join(tmp, n)
        shutil.copytree(case, d, ignore=shutil.ignore_patterns("libs.txt"))
        materialize_libs(case, d)
        dirs[n] = d
    return dirs


def main():
    args = sys.argv[1:]
    oracle = arg(args, "--oracle", "oracle32")
    jobs, timeout = arg(args, "--jobs", 4), arg(args, "--timeout", 300)
    opts = {"--oracle", "--jobs", "--timeout"}
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in opts)]
    if len(pos) != 2:
        sys.exit(__doc__)
    cases, golden = os.path.abspath(pos[0]), pos[1]
    names = case_names(cases)
    runner = os.path.join(ROOT, "scripts", "pclu_run_units.sh")
    commits = oracle_commits()
    tmp = tempfile.mkdtemp(prefix="clu-unitgolden-", dir=os.path.join(os.path.dirname(ROOT), "clu-scratch"))
    try:
        dirs = prepare(cases, names, tmp)
        with cf.ThreadPoolExecutor(jobs) as ex:
            runs = {(n, k): ex.submit(run_units, dirs[n], [runner, oracle, dirs[n]], timeout)
                    for n in names for k in (1, 2)}
            results = {key: f.result() for key, f in runs.items()}
        write(golden, names, dirs, results, oracle, commits)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def write(golden, names, dirs, results, oracle, commits):
    if os.path.isdir(golden):
        shutil.rmtree(golden)
    os.makedirs(golden)
    index, excluded = [], []
    for n in names:
        (rc, out, err, secs), second = results[(n, 1)], results[(n, 2)]
        if rc == "timeout":
            excluded.append((n, "timeout"))
            continue
        if rc == 125:
            excluded.append((n, "does not compile"))
            print(f"{n} does not compile:\n{err.decode('utf-8', 'replace')[-1500:]}", file=sys.stderr)
            continue
        if (rc, out, err) != second[:3]:
            excluded.append((n, "second run differs"))
            continue
        g = os.path.join(golden, n, "main")
        shutil.copytree(dirs[n], g)
        open(os.path.join(g, "stdout.txt"), "wb").write(out)
        open(os.path.join(g, "stderr.txt"), "wb").write(err)
        case = {"unit": "main", "oracle": oracle,
                **({"oracle_commit": commits[oracle]["commit"]} if oracle in commits else {}),
                "exit_status": rc, "seconds": round(min(secs, second[3]), 2)}
        with open(os.path.join(g, "case.json"), "w") as f:
            json.dump(case, f, indent=1)
            f.write("\n")
        index.append((n, "main", str(rc)))
    with open(os.path.join(golden, "index.tsv"), "w") as f:
        f.write("slug\tunit\texit_status\n")
        f.writelines("\t".join(r) + "\n" for r in index)
    with open(os.path.join(golden, "excluded.tsv"), "w") as f:
        f.write("slug\treason\n")
        f.writelines("\t".join(r) + "\n" for r in excluded)
    print(f"golden: {len(index)}, excluded: {len(excluded)}")
    sys.exit(1 if excluded else 0)


if __name__ == "__main__":
    main()
