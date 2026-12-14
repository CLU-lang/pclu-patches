#!/usr/bin/env python3
"""Record what an oracle does with the wrong programs of several units.

Usage: unit_verdicts.py <cases dir> [--oracle NAME]

Each case (see tests/units-reject/README.md) is compiled and linked with
scripts/pclu_run_units.sh; the program is run, but its output is ignored.
Writes <cases dir>/expected.tsv: "reject" if the program does not compile,
otherwise "accept".
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_impl import ROOT, arg  # noqa: E402
from make_unit_golden import case_names, run_units  # noqa: E402


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("--"):
        sys.exit(__doc__)
    oracle = arg(args, "--oracle", "oracle32")
    cases = os.path.abspath(args[0])
    runner = os.path.join(ROOT, "scripts", "pclu_run_units.sh")
    rows = []
    for name in case_names(cases):
        rc = run_units(os.path.join(cases, name), [runner, oracle, os.path.join(cases, name)], 300)[0]
        rows.append((name, "reject" if rc == 125 else "accept"))
        print(*rows[-1], sep="\t")
    with open(os.path.join(cases, "expected.tsv"), "w") as f:
        f.write(f"case\t{oracle}\n")
        f.writelines("\t".join(r) + "\n" for r in rows)


if __name__ == "__main__":
    main()
