#!/usr/bin/env python3
"""Freeze the outputs of the reference oracle as golden files.

Usage: make_golden.py <rundir> <goldendir> [--oracle NAME] [--compare NAME] [--timeout S] [--jobs N]

Takes the cases that the oracle (default: oracle32) compiled and ran in <rundir>
(see run_corpus.py) and leaves out those that read standard input or the command
line without input being prepared for them in corpus/input, depend on the clock or
a time-based seed, were killed by a signal or a timeout, hit the output size limit,
or failed to open a missing input file. Each remaining program is run once more;
only cases whose second run reproduces stdout, stderr and the exit status byte
for byte become golden files:

  <goldendir>/<slug>/<unit>/src.clu     the program (main block + helper blocks)
  <goldendir>/<slug>/<unit>/stdout.txt  expected standard output
  <goldendir>/<slug>/<unit>/stderr.txt  expected standard error
  <goldendir>/<slug>/<unit>/case.json   exit status, compile flags, provenance
  <goldendir>/<slug>/<unit>/stdin.txt   standard input, if the case has one
  <goldendir>/<slug>/<unit>/args.txt    command line arguments, one per line, if any
  <goldendir>/<slug>/<unit>/files/      files for the working directory, if any
  <goldendir>/index.tsv                 one line per golden case
  <goldendir>/excluded.tsv              every case left out, with the reason

--compare names a second oracle (default: oracle64-jon). Its result for each case
is recorded as "same", "differs" or "n/a" (did not compile) in the column of the
same name (with "_" for "-") in index.tsv and case.json.
"""
import concurrent.futures as cf, json, os, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_corpus import LADDER, MAX_OUT, R, env_for, fixture, limits, norm, place_files  # noqa: E402

SLOW = 30  # seconds; such cases are marked "slow" in index.tsv


def arg(args, name, default):
    return type(default)(args[args.index(name) + 1]) if name in args else default


def oracle_commits():
    out = {}
    path = os.path.join(R, "ORACLES.txt")
    for line in open(path) if os.path.exists(path) else []:
        f = line.split()
        if f and not f[0].startswith("#"):
            out[f[0]] = {"repository": f[1], "branch": f[2], "commit": f[3]}
    return out


def page_match(expected, slug, unit, out):
    outs, units = expected[slug]["outputs"], expected[slug]["units"]
    if not outs:
        return "none"
    cands = [outs[units.index(unit)]] if len(outs) == len(units) else outs
    if any(out == o for o in cands):
        return "exact"
    if any(" ".join(out.split()) == " ".join(o.split()) for o in cands):
        return "whitespace"
    return "differs"


def rerun(d, oracle, timeout, stdin, args, files):
    """Run the already linked program again; return (rc, stdout, stderr, seconds)."""
    with tempfile.TemporaryDirectory(prefix="clu-golden-") as t:
        fo, fe = os.path.join(t, "out"), os.path.join(t, "err")
        place_files(files, d)
        t0 = time.monotonic()
        with open(fo, "wb") as o, open(fe, "wb") as e, open(stdin or os.devnull, "rb") as i:
            try:
                rc = subprocess.run(["./prog", *args], cwd=d, env=env_for(oracle), stdin=i,
                                    stdout=o, stderr=e, timeout=timeout, preexec_fn=limits).returncode
            except subprocess.TimeoutExpired:
                rc = "timeout"
        secs = time.monotonic() - t0
        return rc, open(fo, "rb").read(), open(fe, "rb").read(), secs


def main():
    args = sys.argv[1:]
    oracle = arg(args, "--oracle", "oracle32")
    timeout = arg(args, "--timeout", 300)
    jobs = arg(args, "--jobs", 6)
    compare = arg(args, "--compare", "oracle64-jon")
    column = compare.replace("-", "_")
    opts = {"--oracle", "--compare", "--timeout", "--jobs"}
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in opts)]
    rundir, golden = pos[0], pos[1]
    data = json.load(open(os.path.join(rundir, "results.json")))
    expected, results = data["expected"], data["results"]
    other = {(r["slug"], r["unit"]): r for r in results if r["oracle"] == compare}
    commits = oracle_commits()
    flags = dict(LADDER)

    excluded, todo = [], []
    for r in sorted((r for r in results if r["oracle"] == oracle), key=lambda r: (r["slug"], r["unit"])):
        d = os.path.join(rundir, oracle, r["slug"], r["unit"])
        reason = None
        if not r["compiled"]:
            reason = "does not compile"
        elif r["reads_input"]:
            reason = "reads standard input, no input prepared"
        elif r["nondeterministic"]:
            reason = "uses clock, time-based seed or unprepared command line"
        elif r["rc"] == "timeout":
            reason = "timeout in corpus run"
        elif r["rc"] < 0:
            reason = f"killed by signal {-r['rc']}"
        elif os.path.getsize(os.path.join(d, "stdout.txt")) >= MAX_OUT:
            reason = "output size limit"
        elif b"failure: not_possible" in open(os.path.join(d, "stderr.txt"), "rb").read():
            reason = "needs a file that is not in corpus/data"
        if reason:
            excluded.append((r["slug"], r["unit"], reason))
        else:
            todo.append((r, d))

    def check(item):
        r, d = item
        rc, out, err, secs = rerun(d, oracle, timeout, *fixture(r["slug"], r["unit"]))
        same = (rc == r["rc"] and out == open(os.path.join(d, "stdout.txt"), "rb").read()
                and err == open(os.path.join(d, "stderr.txt"), "rb").read())
        return r, d, rc, out, err, secs, same

    print(f"{len(todo)} candidates, re-running each once", flush=True)
    with cf.ThreadPoolExecutor(jobs) as ex:
        checked = list(ex.map(check, todo))

    if os.path.isdir(golden):
        shutil.rmtree(golden)
    index = []
    for r, d, rc, out, err, secs, same in checked:
        slug, unit = r["slug"], r["unit"]
        if not same:
            excluded.append((slug, unit, "second run differs"))
            continue
        g = os.path.join(golden, slug, unit)
        os.makedirs(g)
        shutil.copyfile(os.path.join(d, "src.clu"), os.path.join(g, "src.clu"))
        open(os.path.join(g, "stdout.txt"), "wb").write(out)
        open(os.path.join(g, "stderr.txt"), "wb").write(err)
        stdin, args, files = fixture(slug, unit)
        if stdin:
            shutil.copyfile(stdin, os.path.join(g, "stdin.txt"))
        if args:
            open(os.path.join(g, "args.txt"), "w", encoding="utf-8").write("".join(a + "\n" for a in args))
        if files:
            shutil.copytree(files, os.path.join(g, "files"))
        title, url = (open(os.path.join(R, "corpus", "rosetta", slug, "task.txt")).read().split("\n") + ["", ""])[:2]
        o2 = other.get((slug, unit))
        case = {
            "task": title, "url": url, "unit": unit,
            "oracle": oracle, **({"oracle_commit": commits[oracle]["commit"]} if oracle in commits else {}),
            "pclu_flags": flags[r["variant"]],
            "exit_status": rc,
            "seconds": round(secs, 2),
            "page_output": page_match(expected, slug, unit, norm(out.decode("utf-8", "replace"))),
            column: "n/a" if not o2 or not o2["compiled"] else
                    ("same" if o2.get("stdout") == r.get("stdout") and o2.get("rc") == rc else "differs"),
        }
        json.dump(case, open(os.path.join(g, "case.json"), "w"), indent=1)
        open(os.path.join(g, "case.json"), "a").write("\n")
        index.append((slug, unit, rc, case["page_output"], case[column],
                      "slow" if secs > SLOW else "", " ".join(case["pclu_flags"])))

    with open(os.path.join(golden, "index.tsv"), "w") as f:
        f.write(f"slug\tunit\texit_status\tpage_output\t{column}\tslow\tpclu_flags\n")
        for row in sorted(index):
            f.write("\t".join(map(str, row)) + "\n")
    with open(os.path.join(golden, "excluded.tsv"), "w") as f:
        f.write("slug\tunit\treason\n")
        for row in sorted(excluded):
            f.write("\t".join(row) + "\n")
    print(f"golden: {len(index)}, excluded: {len(excluded)}")


if __name__ == "__main__":
    main()
