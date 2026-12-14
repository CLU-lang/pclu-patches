#!/usr/bin/env python3
"""Record the expected output of the library tests from an oracle.

The library tests check the routines and types of the PCLU libraries misc.lib
and useful.lib and the stream operations beyond plain text input and output.
Unlike tests/spec, their expected output comes from an oracle, not from the
manual: the reference for these libraries is the PCLU source.

Each test is a directory <testdir>/<name>/main/ with src.clu. This script runs
src.clu with the oracle (scripts/pclu_run.sh, which adds -merge flags as
needed) and writes stdout.txt, stderr.txt and case.json, the layout
scripts/check_impl.py expects. It runs every test twice and stops if the two
runs differ.

Usage: make_lib_tests.py <testdir> <oracle>
  tests/lib    is made with oracle32     (32-bit int)
  tests/lib64  is made with oracle64-jon (64-bit int)
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = {
    "lib_bits": "i_and, i_or, i_xor, i_not, i_shift, i_rotate, i_get, i_set, "
                "i_get1, i_set1, i_first1, i_last1, hash_int",
    "lib64_bits": "the bit operations and hash_int on values beyond 32 bits",
    "lib_strings": "string_ops, strim, scase, split_line, parse_line, "
                   "string_lindexs, unify_spacing, hash",
    "lib_sort": "QuickSort, LQSort, SISort, quick_sort, heap",
    "lib_containers": "table, maybe, xref, array_replace",
    "lib_numbers": "isqrt, i_hparse, i_hunparse, i_oparse, i_ounparse, time, "
                   "date_parse, date_sub",
    "lib_include": "# include of equate files, with and without a suffix",
    "lib_file_spec": "file_spec: create, parse, unparse, parts, equal, bad_format",
    "lib_print": "pstream and the print operations of the built-in and library types",
    "lib64_print": "int$print with a 64-bit int",
    "lib_math": "sqrt, exp, sin, cos, tan and log, shown exactly",
    "lib_real_edges": "real$mantissa, real$exponent, e_form, f_form and g_form of 0.0, -0.0, infinities and NaN; real$parse without a number",
    "lib_array_bounds": "array bounds that would leave the int range: failure; int$parse: bad_format before overflow",
    "lib64_array_bounds": "the same with a 64-bit int",
    "lib_istream": "istream: the file format, encode and decode of the built-in and library types, bad data",
    "lib_streams": "stream scripts, image input and output, buffering and eof "
                   "flags, terminal operations, abort, _open_streams, _close_all",
}


def run(oracle, src):
    with tempfile.TemporaryDirectory(prefix="clu-lib-") as w:
        p = subprocess.run([os.path.join(ROOT, "scripts", "pclu_run.sh"), oracle, src],
                           cwd=w, stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
    if p.returncode == 125:
        sys.exit(f"{src} does not compile with {oracle}:\n{p.stderr.decode(errors='replace')}")
    return p.returncode, p.stdout, p.stderr


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    testdir, oracle = sys.argv[1], sys.argv[2]
    for name in sorted(os.listdir(testdir)):
        d = os.path.join(testdir, name, "main")
        src = os.path.abspath(os.path.join(d, "src.clu"))
        if not os.path.isfile(src):
            continue
        first = run(oracle, src)
        if run(oracle, src) != first:
            sys.exit(f"{name}: two runs with {oracle} differ")
        rc, out, err = first
        open(os.path.join(d, "stdout.txt"), "wb").write(out)
        open(os.path.join(d, "stderr.txt"), "wb").write(err)
        meta = {"test": name, "source": f"{oracle} (scripts/make_lib_tests.py)",
                "note": NOTES.get(name, ""), "exit_status": rc}
        with open(os.path.join(d, "case.json"), "w") as f:
            json.dump(meta, f, indent=1)
            f.write("\n")
        print(f"{name}: exit {rc}, {out.count(b'\n')} lines")


if __name__ == "__main__":
    main()
