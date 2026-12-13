# PCLU behavior relevant to a compatible implementation

Observations from the oracle builds (see `ORACLES.txt`), gcc 15.2, Ubuntu 26.04.
"oracle32" is the reference; the 64-bit builds are mentioned where they differ.

## Building the 32-bit oracle: x87 excess precision

With the stock 32-bit flags gcc uses the x87 FPU. `_unparse_real` in the
runtime keeps the mantissa in a `float` and compares it with `0.1`; with x87
excess precision this comparison goes wrong for some values, so for example
`f_form(1.0, 2, 3)` returns `"0.000"`. The local commit on branch `oracle`
adds `-msse2 -mfpmath=sse` wherever `-m32` appears (`Makefile`,
`Makefile.linux`, `cc(opt|dbg).cmd.linux`, `exe/plink`). The 64-bit builds use
SSE anyway and are not affected.

## Output formats

| Expression | Output (all oracles) |
|---|---|
| `real$unparse(1.0/3.0)` | `3.333333e-01` |
| `real$unparse(100.0)` | `1.000000e+02` |
| `f_form(1.0/3.0, 2, 10)` | `0.3333333130` |
| `bigint$unparse(bigint$i2bi(12345))` | `     12345` (leading blanks) |

`real` values are doubles, but digit generation works in single precision:
`real$unparse` prints 7 significant digits, and the digits `f_form` prints
beyond the 7th are not those of the double value.

## Integers

- `int` is 32 bits on oracle32 and 64 bits on the 64-bit builds. Arithmetic
  that leaves the range signals `overflow`.
- Exception: `int$power` (`**`) never signals `overflow` in practice. The
  runtime (`code/sysasm/Opt/int.c`, `intOPpower`) computes `pow()` in
  `double`, converts the result to `long` and checks only `errno`. On
  oracle32, results outside the 32-bit range come out as `-2147483648` (what
  x86 produces for an out-of-range conversion): `111113**2` yields
  `-2147483648`, and the golden files of Population count, Middle-square
  method and "1s appended with a 3" depend on this. Note that Java's
  `(int) double` saturates to `Integer.MAX_VALUE` for large positive values,
  so emulating this needs an explicit range check. On the 64-bit builds the
  same code is exact only up to 2^53.
- An integer literal outside the 32-bit range is not rejected by the oracle32
  compiler; it wraps silently. `int$unparse(393900588225)` prints
  `-1236403007`. This is arguably a compiler bug; an implementation may reject
  such literals instead and record the difference.
- Rosetta Code programs whose golden output depends on the width of `int`
  (oracle32 output differs from `oracle64-jon`):
  Digital root (literal wrap), Eban numbers, Fibonacci sequence,
  Kaprekar numbers, Population count, Pseudo-random numbers/Middle-square
  method, Show the decimal value of a number of 1s appended with a 3 then
  squared, Summation of primes, Zsigmondy numbers.
  Chowla numbers and Arbitrary-precision integers (included) also need 64 bits
  or a lot of time; they are excluded from the golden files as timeouts.

## Unhandled signals

A signal that reaches `start_up` unhandled prints `failure: <name>` on
standard error and the program exits with status 255. Output written to
`primary_output` before that point is kept.

## Random numbers

With the default seed, `random$next(1000000)` returns `379134`, then
`365477` on oracle32 and `oracle64-jon`. `oracle64-oclu` returns `120958`,
`107301`: its `random.c` keeps the generator state in 64-bit words and no
longer reproduces the original sequence. An implementation should follow
oracle32 bit for bit.

## Compiling programs

`pclu` needs extra flags for some programs. `run_corpus.py` and
`pclu_run.sh` try, in this order, and keep the first that links:

1. `pclu -opt -compile src`
2. `pclu -spec src -opt -compile src` (forward references between modules)
3. `pclu -merge ~CLU/lib/misc -spec src ...` (`bigint` and other library types)
4. `pclu -merge ~CLU/lib/misc -merge ~CLU/lib/useful -spec src ...` (`get_argv`, `log`, ...)

Then `plink -opt -o prog src.o`. The flags each golden case needed are in its
`case.json`.

## Sources of nondeterminism

Excluded from the golden files: `now()`, seeding `random` from the clock,
`_get_runtime`, `get_argv`, and reading `primary_input`. Hash values that are
derived from object addresses can change between runs as well; every golden
case was therefore run twice.

## Performance

`bigint` arithmetic is slow on oracle32; `5**4**3**2` does not finish within
180 s, while `oracle64-jon` computes it. A few golden cases take more than
30 s on oracle32 (marked `slow` in `golden/index.tsv`).
