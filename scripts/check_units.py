#!/usr/bin/env python3
"""Check the JVM implementation on the programs that consist of several units.

Usage: check_units.py <cases dir> --jar JAR [--jobs N] [--timeout S] [--diff N]

A case is a directory as for make_unit_golden.py: src.clu, lib/*.clu,
lib/*.equ, and optionally stdin.txt, args.txt, libs.txt and expected.txt.
Each case is

  - run four times: on the JVM ("java -jar JAR --lib <case>/lib <case>/src.clu")
    with a 32-bit and with a 64-bit int, and with scripts/pclu_run_units.sh on
    oracle32 and on oracle64-jon. The JVM must match the oracle of the same
    width byte for byte in stdout, stderr and exit status;
  - checked through its interfaces: "java -jar JAR --interface" writes the
    interface of every library unit. Then oracle32 must take these interfaces
    with "-spec" and compile the program against them, without the library
    units, and "java -jar JAR --check" must accept the program with the
    interfaces in place of the library units;
  - compared with expected.txt, if the case has one: an output computed
    independently of CLU, which the stdout of oracle32 must equal.

Exits 1 if any case fails.
"""
import concurrent.futures as cf, difflib, glob, os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_impl import ROOT, arg  # noqa: E402
from make_unit_golden import case_names, prepare, run_units  # noqa: E402
from pclu_verdict import errors  # noqa: E402

WIDTHS = ((32, "oracle32"), (64, "oracle64-jon"))


def interfaces(case, jar, bits, spcdir):
    """Write the interface of every library unit of the case to spcdir/<unit>_if.spc.
    Returns a list of problems."""
    problems = []
    lib = os.path.join(case, "lib")
    for unit in sorted(glob.glob(os.path.join(lib, "*.clu"))):
        p = subprocess.run(["java", "-XX:-UsePerfData", "-jar", jar, f"--int-bits={bits}", "--interface", unit,
                            "--lib", lib, "--lib", os.path.join(case, "src.clu")], capture_output=True)
        if p.returncode != 0:
            problems.append(f"--interface {os.path.basename(unit)}: {p.stderr.decode('utf-8', 'replace').strip()}")
            continue
        name = os.path.basename(unit)[:-len(".clu")] + "_if.spc"
        with open(os.path.join(spcdir, name), "wb") as f:
            f.write(p.stdout)
    return problems


def check_interfaces(case, jar):
    """The interface checks of a case, with a 32-bit int. Returns a list of problems."""
    with tempfile.TemporaryDirectory(prefix="clu-units-if-") as w:
        spcdir = os.path.join(w, "spc")
        os.makedirs(spcdir)
        problems = interfaces(case, jar, 32, spcdir)
        if problems:
            return problems
        # The JVM implementation: the program with interfaces in place of the library units.
        p = subprocess.run(["java", "-XX:-UsePerfData", "-jar", jar, "--check", "--lib", spcdir,
                            os.path.join(case, "src.clu")], capture_output=True)
        if p.returncode != 0 or p.stderr:
            problems.append("--check with the interfaces: " + p.stderr.decode("utf-8", "replace").strip())
        # The oracle: the interfaces as specifications, then the program alone.
        names = sorted(f[:-len(".spc")] for f in os.listdir(spcdir))
        for f in os.listdir(spcdir):
            shutil.copyfile(os.path.join(spcdir, f), os.path.join(w, f))
        shutil.copyfile(os.path.join(case, "src.clu"), os.path.join(w, "src.clu"))
        for f in glob.glob(os.path.join(case, "*.equ")):
            shutil.copyfile(f, os.path.join(w, os.path.basename(f)))
        home = os.path.join(ROOT, "oracle32")
        # The same libraries as pclu_run_units.sh, in the same order.
        for merge in ([], ["-merge", "~CLU/lib/misc"],
                      ["-merge", "~CLU/lib/misc", "-merge", "~CLU/lib/useful"]):
            if os.path.isfile(os.path.join(w, "src.o")):
                os.remove(os.path.join(w, "src.o"))
            p = subprocess.run([os.path.join(home, "exe", "pclu"), *merge, "-spec", *names, "src", "-opt",
                                "-compile", "src"], cwd=w, env={**os.environ, "CLUHOME": home}, capture_output=True)
            log = (p.stdout + p.stderr).decode("utf-8", "replace")
            if not errors(log) and os.path.isfile(os.path.join(w, "src.o")):
                break
        else:
            problems.append("oracle32 with the interfaces:\n" + log.strip())
    return problems


def main():
    args = sys.argv[1:]
    if "--jar" not in args:
        sys.exit(__doc__)
    jar = os.path.abspath(arg(args, "--jar", ""))
    jobs, timeout, ndiff = arg(args, "--jobs", 4), arg(args, "--timeout", 300), arg(args, "--diff", 0)
    cases = os.path.abspath(args[0])
    names = case_names(cases)
    runner = os.path.join(ROOT, "scripts", "pclu_run_units.sh")
    tmp = tempfile.mkdtemp(prefix="clu-checkunits-", dir=os.path.join(os.path.dirname(ROOT), "clu-scratch"))
    try:
        dirs = prepare(cases, names, tmp)
        failed = run_checks(names, dirs, jar, runner, jobs, timeout, ndiff)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{len(names) - failed} passed, {failed} failed, {len(names)} total")
    sys.exit(1 if failed else 0)


def run_checks(names, dirs, jar, runner, jobs, timeout, ndiff):
    def check(name):
        case = dirs[name]
        problems = []
        for bits, oracle in WIDTHS:
            want = run_units(case, [runner, oracle, case], timeout)[:3]
            got = run_units(case, ["java", "-XX:-UsePerfData", "-jar", jar, f"--int-bits={bits}", "--lib",
                                   os.path.join(case, "lib"), os.path.join(case, "src.clu")], timeout)[:3]
            if want[0] == 125:
                problems.append(f"{oracle} does not compile it:\n{want[2].decode('utf-8', 'replace')[-1500:]}")
                continue
            expected = os.path.join(case, "expected.txt")
            if oracle == "oracle32" and os.path.isfile(expected) and open(expected, "rb").read() != want[1]:
                problems.append("oracle32 stdout differs from expected.txt")
                if ndiff:
                    problems.extend(list(difflib.unified_diff(
                        open(expected, "rb").read().decode("utf-8", "replace").splitlines(),
                        want[1].decode("utf-8", "replace").splitlines(), "expected", oracle, lineterm="",
                        n=1))[:ndiff])
            for what, a, b in zip(("exit status", "stdout", "stderr"), want, got):
                if a != b:
                    problems.append(f"{bits}-bit: {what} differs")
                    if ndiff and what != "exit status":
                        problems.extend(list(difflib.unified_diff(
                            a.decode("utf-8", "replace").splitlines(), b.decode("utf-8", "replace").splitlines(),
                            oracle, "java", lineterm="", n=1))[:ndiff])
        problems.extend(check_interfaces(case, jar))
        return name, problems

    failed = 0
    with cf.ThreadPoolExecutor(jobs) as ex:
        for name, problems in ex.map(check, names):
            if problems:
                failed += 1
                print(f"FAIL {name}", flush=True)
                for p in problems:
                    print("     " + p.replace("\n", "\n     "))
            else:
                print(f"pass {name}", flush=True)
    return failed


if __name__ == "__main__":
    main()
