# New Rosetta Code solutions

100 Rosetta Code tasks without a CLU solution, drawn at random, solved in CLU
and checked on the JVM implementation, `oracle32` and `oracle64-jon`.

## Procedure

1. `scripts/fetch_open_tasks.py ~/clu-scratch/rosetta-open tasks/open.tsv`
   lists the members of `Category:Programming_Tasks` that are not in
   `Category:CLU` (draft tasks are left out) and fetches their pages. The
   pages are not kept in git; `open.tsv` records the revision of each and
   the date.
2. `scripts/classify_tasks.py ~/clu-scratch/rosetta-open tasks/open.tsv
   tasks/candidates.tsv` excludes tasks that need a platform the CLU
   libraries do not offer (graphics, GUI, sound, networking, threads,
   terminal control, file system services), games, trivial tasks (in
   "Basic language learning" or "Simple", or less than 40 code lines in the
   larger of the Java and C solutions), tasks without a Java, C or Python
   solution to port, and tasks without shown output. The rest are
   candidates.
3. `scripts/draw_tasks.py tasks/candidates.tsv tasks/selection.tsv` shuffles
   the candidates with a fixed seed. The drawn tasks are judged by hand, in
   draw order, until 100 are accepted: the task must be solvable with the
   CLU language and libraries (no threads, no regular expression library,
   no Unicode, `real` is single precision), its output must be
   deterministic, and it must be more than a formula or a demonstration of a
   language feature. `selection.tsv` gives the reason for each rejection.
   As every drawn task is judged, the accepted tasks are a uniform random
   sample of the candidates that pass the judgment.
4. Each solution (`solutions/<slug>/`) is checked with
   `scripts/check_solution.py`: no error or warning from the JVM checker,
   accepted by `oracle32`, and byte-identical output on the JVM and the
   oracle of the same `int` width. `scripts/make_solution_golden.py` turns
   the solutions into golden cases (`golden-solutions/` from `oracle32`,
   `golden64-solutions/` from `oracle64-jon`).

```sh
scripts/check_solution.py solutions/* --jar <clu-jvm.jar>
scripts/make_solution_golden.py solutions golden-solutions --oracle oracle32
scripts/make_solution_golden.py solutions golden64-solutions --oracle oracle64-jon
```

## Figures

| Step | Tasks |
|---|---|
| regular tasks on Rosetta Code (2026-12-14) | 1364 |
| with a CLU solution | 204 |
| without a CLU solution (`open.tsv`) | 1160 |
| excluded automatically: platform / game / trivial / no reference | 159 / 32 / 276 / 5 |
| candidates | 688 |
| drawn and judged | 212 |
| accepted | 100 |
