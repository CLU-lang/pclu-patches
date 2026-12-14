#!/usr/bin/env python3
"""Freeze the outputs of the new Rosetta Code solutions as golden files.

Usage: make_solution_golden.py <solutions dir> <goldendir> [--oracle NAME]
                               [--jobs N] [--timeout S]

Each solution (<solutions dir>/<slug>/prog.clu, with stdin.txt, args.txt and
files/ if it has them) is run twice with the oracle (default: oracle32)
through scripts/pclu_run.sh. A solution whose golden case already exists
with the same program and inputs keeps that case and is not run again, so
the recorded times do not change from one run to the next. A solution becomes a golden case only if both
runs agree byte for byte and the program compiled; the layout is that of
make_golden.py, so check_impl.py can use it:

  <goldendir>/<slug>/main/src.clu, stdout.txt, stderr.txt, case.json
                                  (case.json: exit status and the seconds the
                                  faster run took, compiling included, except
                                  for a solution that uses libraries)
  <goldendir>/<slug>/main/stdin.txt, args.txt, files/   if the solution has them
  <goldendir>/<slug>/main/lib/<name>.clu   the libraries the solution names in
                                  libs.txt (compiled with scripts/pclu_run_units.sh)
  <goldendir>/index.tsv, excluded.tsv
"""
import concurrent.futures as cf, json, os, shutil, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_impl import ROOT, arg, run_case  # noqa: E402
from check_solution import case_dir, has_units  # noqa: E402
from make_golden import oracle_commits  # noqa: E402


def timed_run(case, cmd, timeout):
    """run_case, plus the seconds it took: compiling included, but for a case with library
    units (scripts/pclu_run_units.sh) the run of the program alone."""
    with tempfile.NamedTemporaryFile(prefix="clu-seconds-", delete=False) as f:
        seconds = f.name
    try:
        t0 = time.monotonic()
        result = run_case(case, f"CLU_RUN_SECONDS={seconds} {cmd}", timeout)
        elapsed = time.monotonic() - t0
        text = open(seconds).read().strip()
        return (*result, float(text) if text else elapsed)
    finally:
        os.remove(seconds)


def same_tree(a, b):
    """Do the directories a and b hold the same files with the same bytes?"""
    if not os.path.isdir(a) or not os.path.isdir(b):
        return False
    fa, fb = sorted(os.listdir(a)), sorted(os.listdir(b))
    if fa != fb:
        return False
    for f in fa:
        pa, pb = os.path.join(a, f), os.path.join(b, f)
        if os.path.isdir(pa):
            if not same_tree(pa, pb):
                return False
        elif not os.path.isfile(pb) or open(pa, "rb").read() != open(pb, "rb").read():
            return False
    return True


def unchanged(case, old):
    """Is the golden case old made from the same program and inputs as case?"""
    if not os.path.isfile(os.path.join(old, "case.json")):
        return False
    inputs = [f for f in os.listdir(old) if f not in ("stdout.txt", "stderr.txt", "case.json")]
    if sorted(inputs) != sorted(os.listdir(case)):
        return False
    for f in inputs:
        a, b = os.path.join(case, f), os.path.join(old, f)
        if os.path.isdir(a):
            if not same_tree(a, b):
                return False
        elif open(a, "rb").read() != open(b, "rb").read():
            return False
    return True


def main():
    args = sys.argv[1:]
    oracle = arg(args, "--oracle", "oracle32")
    jobs, timeout = arg(args, "--jobs", 8), arg(args, "--timeout", 900)
    opts = {"--oracle", "--jobs", "--timeout"}
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in opts)]
    sols, golden = pos[0], pos[1]
    slugs = sorted(s for s in os.listdir(sols) if os.path.isfile(os.path.join(sols, s, "prog.clu")))
    cmd = f"{os.path.join(ROOT, 'scripts', 'pclu_run.sh')} {oracle} {{src}}"
    units_cmd = f"{os.path.join(ROOT, 'scripts', 'pclu_run_units.sh')} {oracle} {{dir}}"
    commits = oracle_commits()
    tmp = tempfile.mkdtemp(prefix="clu-solgolden-", dir=os.path.join(os.path.dirname(ROOT), "clu-scratch"))
    try:
        cases = {s: case_dir(os.path.join(sols, s), tmp) for s in slugs}
        keep = {s for s in slugs if unchanged(cases[s], os.path.join(golden, s, "main"))}
        kept = tempfile.mkdtemp(prefix="kept-", dir=tmp)
        for s in keep:
            shutil.copytree(os.path.join(golden, s, "main"), os.path.join(kept, s))
        todo = [s for s in slugs if s not in keep]
        with cf.ThreadPoolExecutor(jobs) as ex:
            runs = {(s, k): ex.submit(timed_run, cases[s], units_cmd if has_units(cases[s]) else cmd, timeout)
                    for s in todo for k in (1, 2)}
            results = {key: f.result() for key, f in runs.items()}
        if os.path.isdir(golden):
            shutil.rmtree(golden)
        os.makedirs(golden)
        index, excluded = [], []
        for s in slugs:
            if s in keep:
                shutil.copytree(os.path.join(kept, s), os.path.join(golden, s, "main"))
                status = json.load(open(os.path.join(golden, s, "main", "case.json")))["exit_status"]
                index.append((s, "main", str(status)))
                continue
            (rc, out, err, secs), second = results[(s, 1)], results[(s, 2)]
            if rc == "timeout":
                excluded.append((s, "timeout"))
                continue
            if rc == 125:
                excluded.append((s, "does not compile"))
                continue
            if (rc, out, err) != second[:3]:
                excluded.append((s, "second run differs"))
                continue
            g = os.path.join(golden, s, "main")
            shutil.copytree(cases[s], g)
            open(os.path.join(g, "stdout.txt"), "wb").write(out)
            open(os.path.join(g, "stderr.txt"), "wb").write(err)
            title, url = (open(os.path.join(sols, s, "task.txt"), encoding="utf-8").read().split("\n") + ["", ""])[:2]
            case = {"task": title, "url": url, "unit": "main", "oracle": oracle,
                    **({"oracle_commit": commits[oracle]["commit"]} if oracle in commits else {}),
                    "exit_status": rc, "seconds": round(min(secs, second[3]), 2)}
            with open(os.path.join(g, "case.json"), "w") as f:
                json.dump(case, f, indent=1)
                f.write("\n")
            index.append((s, "main", str(rc)))
        with open(os.path.join(golden, "index.tsv"), "w") as f:
            f.write("slug\tunit\texit_status\n")
            f.writelines("\t".join(r) + "\n" for r in index)
        with open(os.path.join(golden, "excluded.tsv"), "w") as f:
            f.write("slug\treason\n")
            f.writelines("\t".join(r) + "\n" for r in excluded)
        print(f"golden: {len(index)} ({len(keep)} kept unchanged), excluded: {len(excluded)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
