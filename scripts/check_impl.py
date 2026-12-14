#!/usr/bin/env python3
"""Check a CLU implementation against the golden files.

Usage: check_impl.py <goldendir> --cmd TEMPLATE [--only SUBSTRING] [--jobs N]
                     [--timeout S] [--exact-status] [--stderr] [--diff N]

TEMPLATE is a shell command that compiles and runs one CLU program. In it,
{src} is replaced by the path of the program's source file and {dir} by its
work directory. The command runs with {dir} as the current directory; the
files in corpus/data are linked into {dir}. If the case has them, stdin.txt is
the standard input (otherwise /dev/null), the lines of args.txt are appended to
the command as arguments, and the files in files/ are copied into {dir}. The
library units of a case that consists of several units (lib/) are copied to
{dir}/lib.

Examples:
  check_impl.py golden --cmd 'java -jar ~/clu-jvm/clu.jar {src}'
  check_impl.py golden --cmd 'scripts/pclu_run.sh oracle64-jon {src}'

A case passes when stdout matches byte for byte and the exit status matches:
by default only zero versus non-zero, with --exact-status the exact value.
With --stderr, standard error must match as well. --diff N prints the first
N lines of a unified diff for each failing case. Exits 1 if any case fails.
"""
import concurrent.futures as cf, difflib, json, os, shlex, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "corpus", "data")
LIBRARIES = os.path.join(ROOT, "libraries")


def arg(args, name, default):
    return type(default)(args[args.index(name) + 1]) if name in args else default


def read_names(path):
    """The names in a file such as libs.txt: one per line; blank lines and lines that
    start with # are skipped. A missing file holds no names."""
    if not os.path.isfile(path):
        return []
    lines = (line.strip() for line in open(path, encoding="utf-8"))
    return [line for line in lines if line and not line.startswith("#")]


def library_names(src_dir):
    """The libraries a program in src_dir uses: those its libs.txt names and, transitively,
    those they name in libraries/<name>/requires.txt. Each library comes after the libraries
    it requires. Raises ValueError for an unknown library or a cycle."""
    order, state = [], {}

    def visit(name, path):
        if state.get(name) == "done":
            return
        if state.get(name) == "busy":
            raise ValueError("libraries require each other: " + " -> ".join(path + [name]))
        lib = os.path.join(LIBRARIES, name)
        if not os.path.isfile(os.path.join(lib, name + ".clu")):
            raise ValueError(f"no library {name} (looked for {lib}/{name}.clu)")
        state[name] = "busy"
        for required in read_names(os.path.join(lib, "requires.txt")):
            visit(required, path + [name])
        state[name] = "done"
        order.append(name)

    for name in read_names(os.path.join(src_dir, "libs.txt")):
        visit(name, [])
    return order


def materialize_libs(src_dir, case_dir):
    """Copy the sources of the libraries the program in src_dir uses (see library_names)
    to case_dir/lib/<name>.clu. Returns their names."""
    names = library_names(src_dir)
    if names:
        os.makedirs(os.path.join(case_dir, "lib"), exist_ok=True)
    for name in names:
        shutil.copyfile(os.path.join(LIBRARIES, name, name + ".clu"), os.path.join(case_dir, "lib", name + ".clu"))
    return names


def run_case(case_dir, template, timeout):
    with tempfile.TemporaryDirectory(prefix="clu-check-") as w:
        src = os.path.join(w, "src.clu")
        with open(os.path.join(case_dir, "src.clu"), "rb") as i, open(src, "wb") as o:
            o.write(i.read())
        for f in os.listdir(case_dir):  # equate files for # include
            if f.endswith(".equ"):
                shutil.copyfile(os.path.join(case_dir, f), os.path.join(w, f))
        if os.path.isdir(os.path.join(case_dir, "lib")):  # library units, for {dir}/lib
            shutil.copytree(os.path.join(case_dir, "lib"), os.path.join(w, "lib"))
        for f in os.listdir(DATA) if os.path.isdir(DATA) else []:
            os.symlink(os.path.join(DATA, f), os.path.join(w, f))
        files = os.path.join(case_dir, "files")
        for f in os.listdir(files) if os.path.isdir(files) else []:
            target = os.path.join(w, f)
            if os.path.lexists(target):
                os.remove(target)
            with open(os.path.join(files, f), "rb") as i, open(target, "wb") as o:
                o.write(i.read())
        cmd = template.replace("{src}", shlex.quote(src)).replace("{dir}", shlex.quote(w))
        args = os.path.join(case_dir, "args.txt")
        if os.path.isfile(args):
            lines = open(args, encoding="utf-8").read().split("\n")
            cmd += "".join(" " + shlex.quote(a) for a in (lines[:-1] if lines[-1] == "" else lines))
        stdin = os.path.join(case_dir, "stdin.txt")
        try:
            with open(stdin if os.path.isfile(stdin) else os.devnull, "rb") as fi:
                p = subprocess.run(cmd, shell=True, cwd=w, stdin=fi, capture_output=True, timeout=timeout)
            return p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            return "timeout", e.stdout or b"", e.stderr or b""


def main():
    args = sys.argv[1:]
    if not args or "--cmd" not in args:
        sys.exit(__doc__)
    template = arg(args, "--cmd", "")
    only = arg(args, "--only", "")
    jobs, timeout, ndiff = arg(args, "--jobs", 4), arg(args, "--timeout", 300), arg(args, "--diff", 0)
    exact_status, with_stderr = "--exact-status" in args, "--stderr" in args
    golden = args[0]
    cases = sorted(os.path.join(golden, s, u) for s in os.listdir(golden) if os.path.isdir(os.path.join(golden, s))
                   for u in os.listdir(os.path.join(golden, s)) if only in f"{s}/{u}")

    def check(case_dir):
        meta = json.load(open(os.path.join(case_dir, "case.json")))
        want_out = open(os.path.join(case_dir, "stdout.txt"), "rb").read()
        want_err = open(os.path.join(case_dir, "stderr.txt"), "rb").read()
        rc, out, err = run_case(case_dir, template, timeout)
        problems = []
        if rc == "timeout":
            problems.append("timeout")
        elif exact_status and rc != meta["exit_status"]:
            problems.append(f"exit status {rc}, expected {meta['exit_status']}")
        elif not exact_status and (rc == 0) != (meta["exit_status"] == 0):
            problems.append(f"exit status {rc}, expected {'zero' if meta['exit_status'] == 0 else 'non-zero'}")
        if out != want_out:
            problems.append("stdout differs")
        if with_stderr and err != want_err:
            problems.append("stderr differs")
        diff = []
        if out != want_out and ndiff:
            diff = list(difflib.unified_diff(want_out.decode("utf-8", "replace").splitlines(),
                                             out.decode("utf-8", "replace").splitlines(),
                                             "expected", "actual", lineterm="", n=1))[:ndiff]
        if rc != 0 and problems and ndiff and err:
            diff.append("stderr: " + err.decode("utf-8", "replace").strip()[-300:])
        return os.path.relpath(case_dir, golden), problems, diff

    failed = 0
    with cf.ThreadPoolExecutor(jobs) as ex:
        for name, problems, diff in ex.map(check, cases):
            if problems:
                failed += 1
                print(f"FAIL {name}: {', '.join(problems)}", flush=True)
                for line in diff:
                    print("     " + line)
            else:
                print(f"pass {name}", flush=True)
    print(f"\n{len(cases) - failed} passed, {failed} failed, {len(cases)} total")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
