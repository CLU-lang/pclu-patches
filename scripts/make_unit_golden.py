#!/usr/bin/env python3
"""Freeze the outputs of the programs that consist of several units as golden files.

Usage: make_unit_golden.py <cases dir> <goldendir> [--oracle NAME] [--jobs N] [--timeout S]

A case (<cases dir>/<name>/) holds the program src.clu, the library units
lib/*.clu, equate files lib/*.equ for them, and optionally stdin.txt and
args.txt. Each case is compiled and run twice with the oracle (default:
oracle32) through scripts/pclu_run_units.sh. It becomes a golden case only if
the program compiled and both runs agree byte for byte:

  <goldendir>/<name>/main/src.clu, lib/, stdin.txt, args.txt   the case as it is
  <goldendir>/<name>/main/stdout.txt, stderr.txt, case.json
                              (case.json: exit status and the seconds the
                              faster run took, compiling included)
  <goldendir>/index.tsv, excluded.tsv
"""
import concurrent.futures as cf, json, os, shlex, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_impl import ROOT, arg  # noqa: E402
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
    empty directory. Returns (exit status or "timeout", stdout, stderr, seconds)."""
    stdin = os.path.join(case, "stdin.txt")
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="clu-units-") as w:
        try:
            with open(stdin if os.path.isfile(stdin) else os.devnull, "rb") as fi:
                p = subprocess.run(command + arguments(case), cwd=w, stdin=fi, capture_output=True,
                                   timeout=timeout)
            return p.returncode, p.stdout, p.stderr, time.monotonic() - t0
        except subprocess.TimeoutExpired as e:
            return "timeout", e.stdout or b"", e.stderr or b"", time.monotonic() - t0


def case_names(cases):
    return sorted(c for c in os.listdir(cases) if os.path.isfile(os.path.join(cases, c, "src.clu")))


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
    with cf.ThreadPoolExecutor(jobs) as ex:
        runs = {(n, k): ex.submit(run_units, os.path.join(cases, n), [runner, oracle, os.path.join(cases, n)],
                                  timeout) for n in names for k in (1, 2)}
        results = {key: f.result() for key, f in runs.items()}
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
        shutil.copytree(os.path.join(cases, n), g)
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
