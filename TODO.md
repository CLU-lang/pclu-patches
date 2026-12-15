# Open work on the oracles

## Patch the three `any` bugs of PCLU

The language allows these conversions to `any`, but PCLU does not translate
them correctly (all three oracles, see "The type any" in `docs/pclu-notes.md`):

1. A multiple assignment from an invocation to variables of type `any`,
   as in `i, s: any := pair()`: the program crashes (segmentation fault).
2. The variables of a `for` statement of type `any` for values of another
   type, as in `for i: any in int$from_to(1, 3)`: the program crashes.
3. A value of a type parameter converted to `any`, as in
   `wrap = proc [t: type] (v: t) returns (any)`: the program does not link
   (undefined reference to `t_ops`).

What to do:

- Fix the code generator of the compiler (`code/cmp`, `cmpclu/*.clu`) and
  bootstrap it again, as for the earlier compiler patches; add the fix to the
  patch series of all three oracles in `oracle-patches/`.
- Add the three cases to `tests/spec/any_force` (32 and 64 bits) and
  regenerate the expected output; the JVM implementation already runs them
  (`AnyTest`), so its output is the expected behavior to confirm.
- Update "The type any" in `docs/pclu-notes.md` and copy it to the JVM
  repository's `testdata/`.
- Optional: remove the debug lines `TIME to fix ANYS` and
  `test_pb: force: others` that the compiler prints.

## Patch the multiple-assignment crash of PCLU

The compiler of all three oracles stops with `failure: bounds` when a source
of a multiple assignment names a target at a position from 2 up to its own,
as in `a, b, c := x, b, x` (see "Multiple assignment" in
`docs/pclu-notes.md`). Found with the solution of Ruth-Aaron numbers, which
now uses single assignments.

What to do:

- Find the cause in the compiler (`cmpclu/*.clu`, the code for multiple
  assignments) and bootstrap it again; add the fix to the patch series of all
  three oracles.
- Add a spec case with all orders of three and four targets (32 and 64 bits)
  and compare it with the JVM implementation.
- Update "Multiple assignment" in `docs/pclu-notes.md` and copy it to the JVM
  repository's `testdata/`.
