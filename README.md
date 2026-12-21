# CLU oracle harness

Frozen builds of the Portable CLU compiler (PCLU), a corpus of CLU programs from
Rosetta Code, and golden outputs. They are the reference ("oracle") for
differential testing of an independent CLU implementation on the JVM.

The reference semantics are those of the CLU Reference Manual (MIT/LCS/TR-225,
1979) with a 32-bit `int`. Where PCLU deviates from the manual in `int`
arithmetic, and in the bit operations and real functions of its library, `oracle32` is patched
(`oracle-patches/oracle32/`, see `docs/pclu-notes.md`). The 64-bit builds carry the same fixes
(`oracle-patches/oracle64-*/`); `oracle64-jon` is the reference for a 64-bit
`int` (`golden64/`).

## Layout

| Path | Contents | In git |
|---|---|---|
| `scripts/` | build, fetch, run, report, golden and check scripts | yes |
| `corpus/rosetta/` | one directory per Rosetta Code task: `progN.clu`, `expectedN.txt` (output shown on the page), `section.wiki`, `task.txt` | yes |
| `corpus/data/` | data files the programs expect in their working directory (`unixdict.txt`) | yes |
| `corpus/input/` | input prepared for single programs: `stdin.txt`, `args.txt` (one argument per line), `files/` | yes |
| `golden/` | expected stdout/stderr/exit status from `oracle32`, one directory per case | yes |
| `golden64/` | the same from `oracle64-jon`, for a 64-bit `int` | yes |
| `tests/spec/` | conformance tests whose expected output comes from a specification, not from an implementation: the manual (`gen_int_tests.py`, `gen_array_tests.py`) and, for the bit operations and hash routines, `docs/pclu-notes.md` (`gen_bit_tests.py`); bigint arithmetic against Python's integers (`gen_bigint_tests.py`) | yes |
| `tests/spec64/` | the same for a 64-bit `int` (`gen_int_tests.py --bits 64`, `gen_bit_tests.py --bits 64`, `gen_array_tests.py tests/spec64`) | yes |
| `tests/lib/`, `tests/lib64/` | tests of the libraries `misc.lib` and `useful.lib` and of `stream`; expected output from `oracle32` and `oracle64-jon` (`make_lib_tests.py`) | yes |
| `tests/reject/`, `tests/reject64/` | wrong programs, each line with an error marked `% error` (a line that deserves a warning: `% warn`); `expected.tsv` has the verdict of `oracle32` or `oracle64-jon` (`make_reject_tests.py`) | yes |
| `tests/accept/`, `tests/accept64/` | correct programs at the edges of the compile-time rules, checked the same way | yes |
| `tasks/` | the Rosetta Code tasks without a CLU solution (`open.tsv`), their classification (`candidates.tsv`) and the tasks drawn for new solutions, with the decision on each (`selection.tsv`); see `tasks/README.md` | yes |
| `solutions/` | new CLU solutions of Rosetta Code tasks (see `tasks/`): `prog.clu`, `task.txt`, `expected.txt` where the output reproduces the task page exactly, and `libs.txt` where the solution uses libraries | yes |
| `libraries/` | CLU libraries that several solutions share (CLU word32, CLU digest), with their interfaces and the text of their Rosetta Code pages; see `libraries/README.md` | yes |
| `golden-solutions/`, `golden64-solutions/` | the solutions as golden cases from `oracle32` and `oracle64-jon` (`make_solution_golden.py`) | yes |
| `tests/units/` | programs that consist of several units: `src.clu` and the library units `lib/*.clu` or the libraries named in `libs.txt`, compiled in one session by `pclu_run_units.sh`; `expected.txt`, where present, is an output computed independently of CLU (`make_word32_vectors.py`, `make_digest_vectors.py`) | yes |
| `golden-units/`, `golden64-units/` | these programs as golden cases from `oracle32` and `oracle64-jon` (`make_unit_golden.py`); `check_units.py` compares the JVM implementation with both oracles and checks the interfaces it writes | yes |
| `tests/units-reject/` | wrong programs of several units, the lines with an error marked `% error`; `expected.tsv` has the verdict of `oracle32` (`unit_verdicts.py`), which accepts some of them | yes |
| `oracle-patches/oracle32/` | patch series applied to jon2allen/pclu `master` for `oracle32` | yes |
| `oracle-patches/oracle64-jon/`, `oracle-patches/oracle64-oclu/` | patch series for the 64-bit builds | yes |
| `docs/pclu-notes.md` | PCLU behavior a compatible implementation has to reproduce | yes |
| `ORACLES.txt` | exact repositories, branches and commits of the oracle builds | yes |
| `oracle32/`, `oracle64-jon/`, `oracle64-oclu/` | the PCLU builds | no (rebuilt by `build_oracles.sh`) |
| `deps/` | Boehm GC and a gcc wrapper for `oracle64-oclu` | no |
| `runs/`, `logs/`, `work/` | output of corpus runs and builds, scratch clones | no |

## The oracles

| Name | Source | Notes |
|---|---|---|
| `oracle32` | jon2allen/pclu `master` (8951bc7) plus `oracle-patches/oracle32/*.patch` (branch `oracle`) | **Reference.** 32-bit (`-m32`), SSE2 floating point, `int` arithmetic as in the manual; see `docs/pclu-notes.md` |
| `oracle64-jon` | jon2allen/pclu, branch `64_bit_branch`, plus `oracle-patches/oracle64-jon/*.patch` | **Reference for a 64-bit `int`.** LP64, `int` arithmetic as in the manual |
| `oracle64-oclu` | OpenCLU/pclu, branch `default`, plus `oracle-patches/oracle64-oclu/*.patch` | LP64, 64-bit `int`, `int` arithmetic as in the manual; built with `-std=gnu17` and relaxed errors for gcc 15 |

## Requirements

Ubuntu (tested on 26.04, gcc 15.2) with
`gcc gcc-multilib make git wget file python3`.

## Usage

```sh
scripts/build_oracles.sh                          # all three, or name them: oracle32 ...
scripts/fetch_rosetta.py corpus/rosetta           # refresh the corpus (resumable, ~1 request/s)
scripts/run_corpus.py corpus/rosetta runs --timeout 180   # compile + run with every oracle
scripts/report.py runs                            # runs/summary.md, runs/classification.tsv
scripts/make_golden.py runs golden                # freeze oracle32 outputs as golden files
scripts/make_golden.py runs golden64 --oracle oracle64-jon --compare oracle32
```

Run a single program with an oracle:

```sh
scripts/pclu_run.sh oracle32 hello.clu
```

Run the conformance tests (any implementation; here the reference):

```sh
scripts/check_impl.py tests/spec --cmd "$PWD/scripts/pclu_run.sh oracle32 {src}"
scripts/check_impl.py tests/spec64 --cmd "$PWD/scripts/pclu_run.sh oracle64-jon {src}"
scripts/make_lib_tests.py tests/lib oracle32      # record the expected output of the library tests
scripts/make_lib_tests.py tests/lib64 oracle64-jon
```

Compile-time checking (see `docs/pclu-notes.md`, "Compile-time checking"):

```sh
scripts/pclu_verdict.py oracle32 prog.clu         # accept or reject, with the compiler output
scripts/make_reject_tests.py tests/reject oracle32 # check the cases, write expected.tsv
scripts/make_reject_tests.py tests/accept oracle32
scripts/make_reject_tests.py tests/reject64 oracle64-jon
scripts/make_reject_tests.py tests/accept64 oracle64-jon
scripts/make_mutants.py corpus ~/clu-scratch/mutants            # 4,900 variants, fixed seed
scripts/run_verdicts.py ~/clu-scratch/mutants oracle32 --jobs 6 # verdicts-oracle32.tsv
```

Differential testing with random programs (their output, recorded from an
oracle, is compared with an implementation's):

```sh
scripts/make_random_programs.py ~/clu-scratch/random32 --bits 32 --seed 1
scripts/make_lib_tests.py ~/clu-scratch/random32 oracle32
scripts/make_random_programs.py ~/clu-scratch/random64 --bits 64 --seed 2
scripts/make_lib_tests.py ~/clu-scratch/random64 oracle64-jon
```

Check another implementation against the golden files. The command template
gets `{src}` (the source file) and `{dir}` (its work directory). It runs with
`{dir}` as the current directory, so use absolute paths in it:

```sh
scripts/check_impl.py golden --cmd 'java -jar /path/to/clu.jar {src}' --diff 20
```

Self-test: `--cmd "$PWD/scripts/pclu_run.sh oracle32 {src}" --exact-status --stderr`
passes all 221 cases. With `oracle64-jon`, the cases that depend on the width
of `int` fail (`oracle64_jon` = `differs` in `golden/index.tsv`). The same
self-test with `oracle64-jon` passes all 223 cases of `golden64/`.

## Golden files

`golden/<task>/<unit>/` holds `src.clu`, `stdout.txt`, `stderr.txt` and
`case.json` (exit status, PCLU flags, runtime, whether the output matches the
Rosetta Code page and whether `oracle64-jon` agrees). `golden/index.tsv`
lists all cases. A case of a program with prepared input also holds that input:
`stdin.txt`, `args.txt` and `files/`; `check_impl.py` feeds it to the implementation.
`golden/excluded.tsv` lists the programs left out and why:
reading standard input or the command line without prepared input, depending on the clock, missing
input files, timeouts, unbounded output.

`golden64/` has the same layout; its `index.tsv` and `case.json` compare
with `oracle32` instead (`oracle32` = `same`, `differs` or `n/a`).

Every golden case was run twice by `make_golden.py` and produced identical
output both times.

A case whose `page_output` is `differs` is not a defect of the oracle: most of
these programs were written for a 64-bit PCLU and overflow on 32 bits. They
are useful precisely because the JVM implementation has to fail in the same
way.

## License

Unless noted below, the files of this repository are licensed under the
Apache License, Version 2.0 (`LICENSE`).

The patches in `oracle-patches/` modify Portable CLU, which is copyright 1995
Massachusetts Institute of Technology. They are distributed under the same
terms as PCLU; see `COPYRIGHT-PCLU`.

The programs and outputs in `corpus/rosetta/` were taken from
[Rosetta Code](https://rosettacode.org/wiki/Category:CLU) and are available
under the GNU Free Documentation License 1.3; `golden/*/*/src.clu` and
`golden64/*/*/src.clu` are copies of them. See `corpus/README.md`.
