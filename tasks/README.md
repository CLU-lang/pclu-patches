# New Rosetta Code solutions

266 Rosetta Code tasks without a CLU solution, drawn at random, solved in CLU
and checked on the JVM implementation, `oracle32` and `oracle64-jon`: a first
set of 100, a second set of 100 drawn on in the same order by the same
rules, a third set of 50 drawn on in the same way, and a fourth set of 16,
the accepted ones among the 61 candidates that were left. Then 26 of the 27
drawn tasks that had been rejected for their computing time (see the
section on them). Then solutions written outside the draw (see the last
section).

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
   draw order, until 100 are accepted (then another 100, then another 50,
   then the rest of the candidates):
   the task must be solvable with the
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
| drawn and judged, first set (draws 1 to 212) | 212 |
| accepted, first set | 100 |
| drawn and judged, second set (draws 213 to 527) | 315 |
| accepted, second set | 100 |
| drawn and judged, third set (draws 528 to 627) | 100 |
| accepted, third set | 50 |
| drawn and judged, fourth set (draws 628 to 688, the last candidates) | 61 |
| accepted, fourth set | 16 |

All 688 candidates are drawn and judged; 266 of them (39%) are accepted.
The reasons for rejecting a drawn task, in all sets: trivial 249,
floating point precision beyond single precision `real` 42, a demonstration
of a language feature 41, too much computation for the interpreted JVM
implementation 29, graphics 22, platform services 21, data not on the page
10, unsigned 64-bit arithmetic 4, others 4.

## Findings

### First set

Writing the 100 solutions found no difference between the JVM
implementation and PCLU in the language itself: every program ran byte for
byte the same on both, with a 32-bit and with a 64-bit int, and the mistakes
made while writing them (an equate after a statement, a multiple assignment
to array elements, a nested procedure, a reserved word as a name, a local
name that hides a cluster operation, a non-ASCII character in a comment, an
int overflow, a two-valued invocation in a return) were reported alike. The
findings were in PCLU's libraries and in the oracles, and all are patched in
the three oracles (`oracle-patches/`) and described in `docs/pclu-notes.md`:

- `sqrt`, `exp` and `sin` were not implemented (the calls reached the C
  library functions of the same name with the wrong calling convention), and
  `cos` and `tan` were built on `sin`. Found before the first solution, as
  many tasks need them; `tests/lib/lib_math`.
- `bigint$div` gave wrong quotients and `bigint$mod` some wrong remainders,
  when a quotient or remainder had its top digit near the sign bit or the
  divisor's top half-digit was at least 2^13. The JVM implementation runs
  the same `bigint.clu` and had the same results, so no comparison could
  show it; the Square form factorization solution did, as its factors were
  known from the task page. `tests/spec/bigint_arith` now checks bigint
  against Python's integers.
- The garbage collector of `oracle64-jon` printed warnings about large
  blocks to standard error, depending on timing and memory, so a golden case
  (Ukkonen's suffix tree) could not be reproduced. The oracles now ignore the
  collector's warnings.

The JVM implementation is an interpreter: most solutions ran 3 to 5 times
slower than with PCLU's native code, Peaceful chess queen armies about 16
times slower (26 seconds against 7 minutes).

### Second set

The second 100 solutions found no difference between the JVM
implementation and PCLU at all, neither in the language nor in the
libraries: every program ran byte for byte the same, with both int widths,
and every mistake was rejected alike, among them the reserved words `own`,
`has` and `where` as names, a recursive equate, `resignal` after the end of
a procedure, an `except` arm that should have covered a whole block, a
`continue` in the `except` of a loop, and `array[t]$copy` on a type
parameter without `copy`. The one behavior that differed was a resource
limit: a program caught in a loop that grows a string without end stopped
on `oracle32` with `failure: huge allocation request`, while the JVM
implementation went on until its time ran out.

Two solutions were cut back so that the JVM implementation stays well
inside the 20 second limit of the golden tests: Factorial primes stops at
the 19th factorial prime, and Lucas-Lehmer test at exponent 300.

### Third set

The third 50 solutions ran byte for byte the same on the JVM
implementation and on the oracles, with both int widths. One program
compiled on the JVM implementation but not with PCLU: a procedure named
`div` at the top level becomes a C function of that name, which clashes
with `div` of the C library, so the C compiler stops (`conflicting types
for 'div'`). The JVM implementation has no such restriction. The solution
(Continued fraction/Arithmetic/G) names its operations `cf_add`, `cf_sub`,
`cf_mul` and `cf_div` instead.

One task page is wrong: Berlekamp-Massey algorithm says that the
sequence 0 0 1 1 0 1 0 over GF(2) has the connection polynomial
1 + x + x^3, but that LFSR continues 0 0 1 1 1; the shortest LFSRs for
the sequence have length 4 (the Python solution on the page gets length 3
because it skips the first element). The solution explains this in its
comment.

### Fourth set

The last 16 solutions ran byte for byte the same on the JVM implementation
and on the oracles, with both int widths; they found nothing new. The
longest is Boustrophedon transform (10 seconds on `oracle32`): the 1000th
terms of its six sequences need half a million additions of bigints with
about 2400 digits each.

The solutions on the Autogram checker page disagree about the third
sentence; counted with its punctuation, as the task asks, it is an
autogram (the FreeBASIC solution says that the count of c is wrong; it is
not).

## Libraries

Seven solutions shared the arithmetic of 32-bit words, three of them SHA-256
and two RIPEMD-160. These parts are now the libraries CLU word32 and
CLU digest (`libraries/`), and the solutions name them in `libs.txt`:

| Solution | Libraries | Uses |
|---|---|---|
| `MD4`, `MD5`, `MD5_Implementation`, `SHA-1` | CLU word32, CLU digest | words, padding, hexadecimal output |
| `SHA-256`, `Bitcoin_address_validation` | CLU digest | `digest$sha256` |
| `RIPEMD-160` | CLU digest | `digest$ripemd160` |
| `Bitcoin_public_point_to_address` | CLU digest | `digest$sha256`, `digest$ripemd160` |

The tasks SHA-256 and RIPEMD-160 allow a library, so their solutions call it.
The output of all seven is byte for byte what it was before, on both oracles
and on the JVM implementation with either width of `int`. MD5/Implementation,
from the fourth set, uses the two libraries in the same way.

## The solutions

In draw order. "Page output" marks the 119 solutions whose output
reproduces the output shown on the task page byte for byte (their
`expected.txt`); the others solve the task with output of their own (for
example their own random generator, ASCII instead of Unicode, or more test
cases).

| # | Task | Directory | Page output |
|---|---|---|---|
| 1 | [Numbers which are not the sum of distinct squares](https://rosettacode.org/wiki/Numbers_which_are_not_the_sum_of_distinct_squares) | `Numbers_which_are_not_the_sum_of_distinct_squares` | yes |
| 2 | [Subtractive generator](https://rosettacode.org/wiki/Subtractive_generator) | `Subtractive_generator` | yes |
| 3 | [Doubly-linked list/Definition](https://rosettacode.org/wiki/Doubly-linked_list/Definition) | `Doubly-linked_list_Definition` |  |
| 4 | [Set, the card game](https://rosettacode.org/wiki/Set%2C_the_card_game) | `Set_the_card_game` |  |
| 5 | [Esthetic numbers](https://rosettacode.org/wiki/Esthetic_numbers) | `Esthetic_numbers` | yes |
| 6 | [Fraction reduction](https://rosettacode.org/wiki/Fraction_reduction) | `Fraction_reduction` | yes |
| 7 | [Four is the number of letters in the ...](https://rosettacode.org/wiki/Four_is_the_number_of_letters_in_the_...) | `Four_is_the_number_of_letters_in_the` | yes |
| 8 | [Nonoblock](https://rosettacode.org/wiki/Nonoblock) | `Nonoblock` |  |
| 9 | [Gaussian primes](https://rosettacode.org/wiki/Gaussian_primes) | `Gaussian_primes` |  |
| 10 | [Latin Squares in reduced form/Randomizing using Jacobson and Matthews' technique](https://rosettacode.org/wiki/Latin_Squares_in_reduced_form/Randomizing_using_Jacobson_and_Matthews%27_technique) | `Latin_Squares_in_reduced_form_Randomizing_using_Jacobson_and_Matthews_technique` |  |
| 11 | [Continued fraction/Arithmetic/Construct from rational number](https://rosettacode.org/wiki/Continued_fraction/Arithmetic/Construct_from_rational_number) | `Continued_fraction_Arithmetic_Construct_from_rational_number` |  |
| 12 | [Anaprimes](https://rosettacode.org/wiki/Anaprimes) | `Anaprimes` |  |
| 13 | [Vampire number](https://rosettacode.org/wiki/Vampire_number) | `Vampire_number` |  |
| 14 | [Achilles numbers](https://rosettacode.org/wiki/Achilles_numbers) | `Achilles_numbers` | yes |
| 15 | [Functional coverage tree](https://rosettacode.org/wiki/Functional_coverage_tree) | `Functional_coverage_tree` |  |
| 16 | [Rosetta Code/Fix code tags](https://rosettacode.org/wiki/Rosetta_Code/Fix_code_tags) | `Rosetta_Code_Fix_code_tags` |  |
| 17 | [Langton's ant](https://rosettacode.org/wiki/Langton%27s_ant) | `Langton_s_ant` |  |
| 18 | [Numbers k such that the last letter of k is the same as the first letter of k+1](https://rosettacode.org/wiki/Numbers_k_such_that_the_last_letter_of_k_is_the_same_as_the_first_letter_of_k%2B1) | `Numbers_k_such_that_the_last_letter_of_k_is_the_same_as_the_first_letter_of_k_1` |  |
| 19 | [Teacup rim text](https://rosettacode.org/wiki/Teacup_rim_text) | `Teacup_rim_text` | yes |
| 20 | [Elementary cellular automaton](https://rosettacode.org/wiki/Elementary_cellular_automaton) | `Elementary_cellular_automaton` |  |
| 21 | [Eertree](https://rosettacode.org/wiki/Eertree) | `Eertree` |  |
| 22 | [Stirling numbers of the second kind](https://rosettacode.org/wiki/Stirling_numbers_of_the_second_kind) | `Stirling_numbers_of_the_second_kind` | yes |
| 23 | [Long multiplication](https://rosettacode.org/wiki/Long_multiplication) | `Long_multiplication` |  |
| 24 | [Zeckendorf arithmetic](https://rosettacode.org/wiki/Zeckendorf_arithmetic) | `Zeckendorf_arithmetic` |  |
| 25 | [Stirling numbers of the first kind](https://rosettacode.org/wiki/Stirling_numbers_of_the_first_kind) | `Stirling_numbers_of_the_first_kind` | yes |
| 26 | [Pancake numbers](https://rosettacode.org/wiki/Pancake_numbers) | `Pancake_numbers` |  |
| 27 | [P-Adic square roots](https://rosettacode.org/wiki/P-Adic_square_roots) | `P-Adic_square_roots` |  |
| 28 | [Knapsack problem/Unbounded](https://rosettacode.org/wiki/Knapsack_problem/Unbounded) | `Knapsack_problem_Unbounded` |  |
| 29 | [Word ladder](https://rosettacode.org/wiki/Word_ladder) | `Word_ladder` | yes |
| 30 | [Duffinian numbers](https://rosettacode.org/wiki/Duffinian_numbers) | `Duffinian_numbers` | yes |
| 31 | [Percolation/Bond percolation](https://rosettacode.org/wiki/Percolation/Bond_percolation) | `Percolation_Bond_percolation` |  |
| 32 | [Sort an outline at every level](https://rosettacode.org/wiki/Sort_an_outline_at_every_level) | `Sort_an_outline_at_every_level` |  |
| 33 | [Ludic numbers](https://rosettacode.org/wiki/Ludic_numbers) | `Ludic_numbers` | yes |
| 34 | [Fermat pseudoprimes](https://rosettacode.org/wiki/Fermat_pseudoprimes) | `Fermat_pseudoprimes` | yes |
| 35 | [Sequence: nth number with exactly n divisors](https://rosettacode.org/wiki/Sequence%3A_nth_number_with_exactly_n_divisors) | `Sequence_nth_number_with_exactly_n_divisors` | yes |
| 36 | [French Republican calendar](https://rosettacode.org/wiki/French_Republican_calendar) | `French_Republican_calendar` |  |
| 37 | [Hopcroft-Karp Algorithm](https://rosettacode.org/wiki/Hopcroft-Karp_Algorithm) | `Hopcroft-Karp_Algorithm` | yes |
| 38 | [Kosaraju](https://rosettacode.org/wiki/Kosaraju) | `Kosaraju` | yes |
| 39 | [Parsing/Shunting-yard algorithm](https://rosettacode.org/wiki/Parsing/Shunting-yard_algorithm) | `Parsing_Shunting-yard_algorithm` |  |
| 40 | [World Cup group stage](https://rosettacode.org/wiki/World_Cup_group_stage) | `World_Cup_group_stage` | yes |
| 41 | [Knapsack problem/0-1](https://rosettacode.org/wiki/Knapsack_problem/0-1) | `Knapsack_problem_0-1` |  |
| 42 | [Lah numbers](https://rosettacode.org/wiki/Lah_numbers) | `Lah_numbers` | yes |
| 43 | [Universal Lambda Machine](https://rosettacode.org/wiki/Universal_Lambda_Machine) | `Universal_Lambda_Machine` |  |
| 44 | [Composite numbers k with no single digit factors whose factors are all substrings of k](https://rosettacode.org/wiki/Composite_numbers_k_with_no_single_digit_factors_whose_factors_are_all_substrings_of_k) | `Composite_numbers_k_with_no_single_digit_factors_whose_factors_are_all_substrings_of_k` | yes |
| 45 | [Magic numbers](https://rosettacode.org/wiki/Magic_numbers) | `Magic_numbers` | yes |
| 46 | [Engel expansion](https://rosettacode.org/wiki/Engel_expansion) | `Engel_expansion` | yes |
| 47 | [Mayan calendar](https://rosettacode.org/wiki/Mayan_calendar) | `Mayan_calendar` | yes |
| 48 | [SHA-1](https://rosettacode.org/wiki/SHA-1) | `SHA-1` |  |
| 49 | [Natural sorting](https://rosettacode.org/wiki/Natural_sorting) | `Natural_sorting` |  |
| 50 | [Tupper's self-referential formula](https://rosettacode.org/wiki/Tupper%27s_self-referential_formula) | `Tupper_s_self-referential_formula` |  |
| 51 | [Compiler/lexical analyzer](https://rosettacode.org/wiki/Compiler/lexical_analyzer) | `Compiler_lexical_analyzer` |  |
| 52 | [Heronian triangles](https://rosettacode.org/wiki/Heronian_triangles) | `Heronian_triangles` | yes |
| 53 | [Closest-pair problem](https://rosettacode.org/wiki/Closest-pair_problem) | `Closest-pair_problem` |  |
| 54 | [Peaceful chess queen armies](https://rosettacode.org/wiki/Peaceful_chess_queen_armies) | `Peaceful_chess_queen_armies` | yes |
| 55 | [Knapsack problem/Bounded](https://rosettacode.org/wiki/Knapsack_problem/Bounded) | `Knapsack_problem_Bounded` |  |
| 56 | [Solve a Hidato puzzle](https://rosettacode.org/wiki/Solve_a_Hidato_puzzle) | `Solve_a_Hidato_puzzle` |  |
| 57 | [Spelling of ordinal numbers](https://rosettacode.org/wiki/Spelling_of_ordinal_numbers) | `Spelling_of_ordinal_numbers` |  |
| 58 | [Determine if two triangles overlap](https://rosettacode.org/wiki/Determine_if_two_triangles_overlap) | `Determine_if_two_triangles_overlap` |  |
| 59 | [Bitcoin/public point to address](https://rosettacode.org/wiki/Bitcoin/public_point_to_address) | `Bitcoin_public_point_to_address` |  |
| 60 | [S-expressions](https://rosettacode.org/wiki/S-expressions) | `S-expressions` |  |
| 61 | [Solve the no connection puzzle](https://rosettacode.org/wiki/Solve_the_no_connection_puzzle) | `Solve_the_no_connection_puzzle` |  |
| 62 | [Deming's funnel](https://rosettacode.org/wiki/Deming%27s_funnel) | `Deming_s_funnel` |  |
| 63 | [Convex hull](https://rosettacode.org/wiki/Convex_hull) | `Convex_hull` | yes |
| 64 | [One-two primes](https://rosettacode.org/wiki/One-two_primes) | `One-two_primes` |  |
| 65 | [Arithmetic numbers](https://rosettacode.org/wiki/Arithmetic_numbers) | `Arithmetic_numbers` | yes |
| 66 | [Calkin-Wilf sequence](https://rosettacode.org/wiki/Calkin-Wilf_sequence) | `Calkin-Wilf_sequence` | yes |
| 67 | [Hex dump](https://rosettacode.org/wiki/Hex_dump) | `Hex_dump` |  |
| 68 | [Sphenic numbers](https://rosettacode.org/wiki/Sphenic_numbers) | `Sphenic_numbers` | yes |
| 69 | [Curzon numbers](https://rosettacode.org/wiki/Curzon_numbers) | `Curzon_numbers` | yes |
| 70 | [Holidays related to Easter](https://rosettacode.org/wiki/Holidays_related_to_Easter) | `Holidays_related_to_Easter` | yes |
| 71 | [Anagrams/Deranged anagrams](https://rosettacode.org/wiki/Anagrams/Deranged_anagrams) | `Anagrams_Deranged_anagrams` | yes |
| 72 | [RSA code](https://rosettacode.org/wiki/RSA_code) | `RSA_code` |  |
| 73 | [I'm a software engineer, get me out of here](https://rosettacode.org/wiki/I%27m_a_software_engineer%2C_get_me_out_of_here) | `I_m_a_software_engineer_get_me_out_of_here` | yes |
| 74 | [Ray-casting algorithm](https://rosettacode.org/wiki/Ray-casting_algorithm) | `Ray-casting_algorithm` | yes |
| 75 | [JSON pointer](https://rosettacode.org/wiki/JSON_pointer) | `JSON_pointer` |  |
| 76 | [Factorial base numbers indexing permutations of a collection](https://rosettacode.org/wiki/Factorial_base_numbers_indexing_permutations_of_a_collection) | `Factorial_base_numbers_indexing_permutations_of_a_collection` |  |
| 77 | [Same fringe](https://rosettacode.org/wiki/Same_fringe) | `Same_fringe` |  |
| 78 | [Elementary cellular automaton/Infinite length](https://rosettacode.org/wiki/Elementary_cellular_automaton/Infinite_length) | `Elementary_cellular_automaton_Infinite_length` |  |
| 79 | [Ukkonen’s suffix tree construction](https://rosettacode.org/wiki/Ukkonen%E2%80%99s_suffix_tree_construction) | `Ukkonen_s_suffix_tree_construction` |  |
| 80 | [Minimum positive multiple in base 10 using only 0 and 1](https://rosettacode.org/wiki/Minimum_positive_multiple_in_base_10_using_only_0_and_1) | `Minimum_positive_multiple_in_base_10_using_only_0_and_1` | yes |
| 81 | [Wavelet Matrix](https://rosettacode.org/wiki/Wavelet_Matrix) | `Wavelet_Matrix` | yes |
| 82 | [Four is magic](https://rosettacode.org/wiki/Four_is_magic) | `Four_is_magic` | yes |
| 83 | [Johnson's algorithm](https://rosettacode.org/wiki/Johnson%27s_algorithm) | `Johnson_s_algorithm` |  |
| 84 | [Lychrel numbers](https://rosettacode.org/wiki/Lychrel_numbers) | `Lychrel_numbers` |  |
| 85 | [Permutations/Derangements](https://rosettacode.org/wiki/Permutations/Derangements) | `Permutations_Derangements` | yes |
| 86 | [MD4](https://rosettacode.org/wiki/MD4) | `MD4` |  |
| 87 | [24 game/Solve](https://rosettacode.org/wiki/24_game/Solve) | `24_game_Solve` |  |
| 88 | [Latin Squares in reduced form](https://rosettacode.org/wiki/Latin_Squares_in_reduced_form) | `Latin_Squares_in_reduced_form` | yes |
| 89 | [Square form factorization](https://rosettacode.org/wiki/Square_form_factorization) | `Square_form_factorization` | yes |
| 90 | [Bron–Kerbosch algorithm](https://rosettacode.org/wiki/Bron%E2%80%93Kerbosch_algorithm) | `Bron_Kerbosch_algorithm` | yes |
| 91 | [Long primes](https://rosettacode.org/wiki/Long_primes) | `Long_primes` | yes |
| 92 | [Faulhaber's formula](https://rosettacode.org/wiki/Faulhaber%27s_formula) | `Faulhaber_s_formula` | yes |
| 93 | [Intersecting number wheels](https://rosettacode.org/wiki/Intersecting_number_wheels) | `Intersecting_number_wheels` |  |
| 94 | [LZW compression](https://rosettacode.org/wiki/LZW_compression) | `LZW_compression` |  |
| 95 | [Magic squares of singly even order](https://rosettacode.org/wiki/Magic_squares_of_singly_even_order) | `Magic_squares_of_singly_even_order` |  |
| 96 | [Twelve statements](https://rosettacode.org/wiki/Twelve_statements) | `Twelve_statements` |  |
| 97 | [Pseudo-random numbers/Combined recursive generator MRG32k3a](https://rosettacode.org/wiki/Pseudo-random_numbers/Combined_recursive_generator_MRG32k3a) | `Pseudo-random_numbers_Combined_recursive_generator_MRG32k3a` | yes |
| 98 | [Permutations by swapping](https://rosettacode.org/wiki/Permutations_by_swapping) | `Permutations_by_swapping` |  |
| 99 | [Jordan-Pólya numbers](https://rosettacode.org/wiki/Jordan-P%C3%B3lya_numbers) | `Jordan-P_lya_numbers` | yes |
| 100 | [Kirkpatrick–Seidel algorithm](https://rosettacode.org/wiki/Kirkpatrick%E2%80%93Seidel_algorithm) | `Kirkpatrick_Seidel_algorithm` |  |
| 101 | [Modular arithmetic](https://rosettacode.org/wiki/Modular_arithmetic) | `Modular_arithmetic` |  |
| 102 | [Compiler/code generator](https://rosettacode.org/wiki/Compiler/code_generator) | `Compiler_code_generator` | yes |
| 103 | [Pisano period](https://rosettacode.org/wiki/Pisano_period) | `Pisano_period` | yes |
| 104 | [Jaro-Winkler distance](https://rosettacode.org/wiki/Jaro-Winkler_distance) | `Jaro-Winkler_distance` | yes |
| 105 | [Cut a rectangle](https://rosettacode.org/wiki/Cut_a_rectangle) | `Cut_a_rectangle` |  |
| 106 | [Determinant and permanent](https://rosettacode.org/wiki/Determinant_and_permanent) | `Determinant_and_permanent` |  |
| 107 | [Paraffins](https://rosettacode.org/wiki/Paraffins) | `Paraffins` |  |
| 108 | [Algebraic data types](https://rosettacode.org/wiki/Algebraic_data_types) | `Algebraic_data_types` | yes |
| 109 | [Metallic ratios](https://rosettacode.org/wiki/Metallic_ratios) | `Metallic_ratios` | yes |
| 110 | [Statistics/Normal distribution](https://rosettacode.org/wiki/Statistics/Normal_distribution) | `Statistics_Normal_distribution` |  |
| 111 | [Borůvka algorithm](https://rosettacode.org/wiki/Bor%C5%AFvka_algorithm) | `Bor_vka_algorithm` |  |
| 112 | [Wilson primes of order n](https://rosettacode.org/wiki/Wilson_primes_of_order_n) | `Wilson_primes_of_order_n` | yes |
| 113 | [Rhonda numbers](https://rosettacode.org/wiki/Rhonda_numbers) | `Rhonda_numbers` | yes |
| 114 | [Set puzzle](https://rosettacode.org/wiki/Set_puzzle) | `Set_puzzle` |  |
| 115 | [Burrows–Wheeler transform](https://rosettacode.org/wiki/Burrows%E2%80%93Wheeler_transform) | `Burrows_Wheeler_transform` | yes |
| 116 | [Cistercian numerals](https://rosettacode.org/wiki/Cistercian_numerals) | `Cistercian_numerals` | yes |
| 117 | [Vogel's approximation method](https://rosettacode.org/wiki/Vogel%27s_approximation_method) | `Vogel_s_approximation_method` |  |
| 118 | [Isograms and heterograms](https://rosettacode.org/wiki/Isograms_and_heterograms) | `Isograms_and_heterograms` | yes |
| 119 | [JSON](https://rosettacode.org/wiki/JSON) | `JSON` |  |
| 120 | [Balanced ternary](https://rosettacode.org/wiki/Balanced_ternary) | `Balanced_ternary` |  |
| 121 | [Bioinformatics/Sequence mutation](https://rosettacode.org/wiki/Bioinformatics/Sequence_mutation) | `Bioinformatics_Sequence_mutation` |  |
| 122 | [Cyclops numbers](https://rosettacode.org/wiki/Cyclops_numbers) | `Cyclops_numbers` | yes |
| 123 | [Zumkeller numbers](https://rosettacode.org/wiki/Zumkeller_numbers) | `Zumkeller_numbers` | yes |
| 124 | [Schieber-Vishkin algorithm](https://rosettacode.org/wiki/Schieber-Vishkin_algorithm) | `Schieber-Vishkin_algorithm` |  |
| 125 | [Earliest difference between prime gaps](https://rosettacode.org/wiki/Earliest_difference_between_prime_gaps) | `Earliest_difference_between_prime_gaps` | yes |
| 126 | [Legendre prime counting function](https://rosettacode.org/wiki/Legendre_prime_counting_function) | `Legendre_prime_counting_function` | yes |
| 127 | [Numerical and alphabetical suffixes](https://rosettacode.org/wiki/Numerical_and_alphabetical_suffixes) | `Numerical_and_alphabetical_suffixes` |  |
| 128 | [Zebra puzzle](https://rosettacode.org/wiki/Zebra_puzzle) | `Zebra_puzzle` |  |
| 129 | [Extensible prime generator](https://rosettacode.org/wiki/Extensible_prime_generator) | `Extensible_prime_generator` |  |
| 130 | [Ordered partitions](https://rosettacode.org/wiki/Ordered_partitions) | `Ordered_partitions` |  |
| 131 | [ASCII art diagram converter](https://rosettacode.org/wiki/ASCII_art_diagram_converter) | `ASCII_art_diagram_converter` | yes |
| 132 | [Parse an IP Address](https://rosettacode.org/wiki/Parse_an_IP_Address) | `Parse_an_IP_Address` |  |
| 133 | [Factorial primes](https://rosettacode.org/wiki/Factorial_primes) | `Factorial_primes` |  |
| 134 | [Display an outline as a nested table](https://rosettacode.org/wiki/Display_an_outline_as_a_nested_table) | `Display_an_outline_as_a_nested_table` | yes |
| 135 | [Strassen's algorithm](https://rosettacode.org/wiki/Strassen%27s_algorithm) | `Strassen_s_algorithm` | yes |
| 136 | [Multiplicative order](https://rosettacode.org/wiki/Multiplicative_order) | `Multiplicative_order` |  |
| 137 | [Bernoulli numbers](https://rosettacode.org/wiki/Bernoulli_numbers) | `Bernoulli_numbers` |  |
| 138 | [UPC](https://rosettacode.org/wiki/UPC) | `UPC` | yes |
| 139 | [Greedy algorithm for Egyptian fractions](https://rosettacode.org/wiki/Greedy_algorithm_for_Egyptian_fractions) | `Greedy_algorithm_for_Egyptian_fractions` |  |
| 140 | [Multi-base primes](https://rosettacode.org/wiki/Multi-base_primes) | `Multi-base_primes` |  |
| 141 | [Anagram generator](https://rosettacode.org/wiki/Anagram_generator) | `Anagram_generator` | yes |
| 142 | [Taxicab numbers](https://rosettacode.org/wiki/Taxicab_numbers) | `Taxicab_numbers` |  |
| 143 | [Stable marriage problem](https://rosettacode.org/wiki/Stable_marriage_problem) | `Stable_marriage_problem` | yes |
| 144 | [Check Machin-like formulas](https://rosettacode.org/wiki/Check_Machin-like_formulas) | `Check_Machin-like_formulas` | yes |
| 145 | [Untouchable numbers](https://rosettacode.org/wiki/Untouchable_numbers) | `Untouchable_numbers` | yes |
| 146 | [Aho–Corasick algorithm](https://rosettacode.org/wiki/Aho%E2%80%93Corasick_algorithm) | `Aho_Corasick_algorithm` | yes |
| 147 | [Bitwise IO](https://rosettacode.org/wiki/Bitwise_IO) | `Bitwise_IO` |  |
| 148 | [Chaocipher](https://rosettacode.org/wiki/Chaocipher) | `Chaocipher` | yes |
| 149 | [Inverted index](https://rosettacode.org/wiki/Inverted_index) | `Inverted_index` |  |
| 150 | [Cocke–Younger–Kasami (CYK) Algorithm](https://rosettacode.org/wiki/Cocke%E2%80%93Younger%E2%80%93Kasami_%28CYK%29_Algorithm) | `Cocke_Younger_Kasami_CYK_Algorithm` |  |
| 151 | [Sorting algorithms/Patience sort](https://rosettacode.org/wiki/Sorting_algorithms/Patience_sort) | `Sorting_algorithms_Patience_sort` |  |
| 152 | [Bitcoin/address validation](https://rosettacode.org/wiki/Bitcoin/address_validation) | `Bitcoin_address_validation` |  |
| 153 | [Bernstein basis polynomials](https://rosettacode.org/wiki/Bernstein_basis_polynomials) | `Bernstein_basis_polynomials` |  |
| 154 | [Brace expansion](https://rosettacode.org/wiki/Brace_expansion) | `Brace_expansion` | yes |
| 155 | [Tree datastructures](https://rosettacode.org/wiki/Tree_datastructures) | `Tree_datastructures` |  |
| 156 | [ADFGVX cipher](https://rosettacode.org/wiki/ADFGVX_cipher) | `ADFGVX_cipher` |  |
| 157 | [Primes - allocate descendants to their ancestors](https://rosettacode.org/wiki/Primes_-_allocate_descendants_to_their_ancestors) | `Primes_-_allocate_descendants_to_their_ancestors` |  |
| 158 | [Colorful numbers](https://rosettacode.org/wiki/Colorful_numbers) | `Colorful_numbers` | yes |
| 159 | [Knight's tour](https://rosettacode.org/wiki/Knight%27s_tour) | `Knight_s_tour` |  |
| 160 | [Nonogram solver](https://rosettacode.org/wiki/Nonogram_solver) | `Nonogram_solver` | yes |
| 161 | [Matrix chain multiplication](https://rosettacode.org/wiki/Matrix_chain_multiplication) | `Matrix_chain_multiplication` | yes |
| 162 | [Arithmetic evaluation](https://rosettacode.org/wiki/Arithmetic_evaluation) | `Arithmetic_evaluation` | yes |
| 163 | [Lucas-Lehmer test](https://rosettacode.org/wiki/Lucas-Lehmer_test) | `Lucas-Lehmer_test` |  |
| 164 | [Quine–McCluskey algorithm](https://rosettacode.org/wiki/Quine%E2%80%93McCluskey_algorithm) | `Quine_McCluskey_algorithm` |  |
| 165 | [RIPEMD-160](https://rosettacode.org/wiki/RIPEMD-160) | `RIPEMD-160` |  |
| 166 | [Faces from a mesh](https://rosettacode.org/wiki/Faces_from_a_mesh) | `Faces_from_a_mesh` | yes |
| 167 | [Minimal steps down to 1](https://rosettacode.org/wiki/Minimal_steps_down_to_1) | `Minimal_steps_down_to_1` | yes |
| 168 | [Compiler/virtual machine interpreter](https://rosettacode.org/wiki/Compiler/virtual_machine_interpreter) | `Compiler_virtual_machine_interpreter` |  |
| 169 | [Dijkstra's algorithm](https://rosettacode.org/wiki/Dijkstra%27s_algorithm) | `Dijkstra_s_algorithm` |  |
| 170 | [Ulam spiral (for primes)](https://rosettacode.org/wiki/Ulam_spiral_%28for_primes%29) | `Ulam_spiral_for_primes` | yes |
| 171 | [Pi](https://rosettacode.org/wiki/Pi) | `Pi` |  |
| 172 | [N-smooth numbers](https://rosettacode.org/wiki/N-smooth_numbers) | `N-smooth_numbers` | yes |
| 173 | [Narcissistic decimal number](https://rosettacode.org/wiki/Narcissistic_decimal_number) | `Narcissistic_decimal_number` | yes |
| 174 | [Polynomial regression](https://rosettacode.org/wiki/Polynomial_regression) | `Polynomial_regression` | yes |
| 175 | [Super-Poulet numbers](https://rosettacode.org/wiki/Super-Poulet_numbers) | `Super-Poulet_numbers` | yes |
| 176 | [Bioinformatics/Global alignment](https://rosettacode.org/wiki/Bioinformatics/Global_alignment) | `Bioinformatics_Global_alignment` |  |
| 177 | [Brazilian numbers](https://rosettacode.org/wiki/Brazilian_numbers) | `Brazilian_numbers` | yes |
| 178 | [Update a configuration file](https://rosettacode.org/wiki/Update_a_configuration_file) | `Update_a_configuration_file` |  |
| 179 | [Palindromic gapful numbers](https://rosettacode.org/wiki/Palindromic_gapful_numbers) | `Palindromic_gapful_numbers` | yes |
| 180 | [P-Adic numbers, basic](https://rosettacode.org/wiki/P-Adic_numbers%2C_basic) | `P-Adic_numbers_basic` | yes |
| 181 | [Imaginary base numbers](https://rosettacode.org/wiki/Imaginary_base_numbers) | `Imaginary_base_numbers` |  |
| 182 | [Iterated digits squaring](https://rosettacode.org/wiki/Iterated_digits_squaring) | `Iterated_digits_squaring` |  |
| 183 | [AVL tree](https://rosettacode.org/wiki/AVL_tree) | `AVL_tree` |  |
| 184 | [Compiler/AST interpreter](https://rosettacode.org/wiki/Compiler/AST_interpreter) | `Compiler_AST_interpreter` | yes |
| 185 | [List rooted trees](https://rosettacode.org/wiki/List_rooted_trees) | `List_rooted_trees` |  |
| 186 | [Permutations/Rank of a permutation](https://rosettacode.org/wiki/Permutations/Rank_of_a_permutation) | `Permutations_Rank_of_a_permutation` |  |
| 187 | [SHA-256](https://rosettacode.org/wiki/SHA-256) | `SHA-256` |  |
| 188 | [Cycles of a permutation](https://rosettacode.org/wiki/Cycles_of_a_permutation) | `Cycles_of_a_permutation` | yes |
| 189 | [MD5](https://rosettacode.org/wiki/MD5) | `MD5` |  |
| 190 | [URL parser](https://rosettacode.org/wiki/URL_parser) | `URL_parser` |  |
| 191 | [Cheryl's birthday](https://rosettacode.org/wiki/Cheryl%27s_birthday) | `Cheryl_s_birthday` | yes |
| 192 | [Pierpont primes](https://rosettacode.org/wiki/Pierpont_primes) | `Pierpont_primes` | yes |
| 193 | [Boyer-Moore string search](https://rosettacode.org/wiki/Boyer-Moore_string_search) | `Boyer-Moore_string_search` | yes |
| 194 | [Almkvist-Giullera formula for pi](https://rosettacode.org/wiki/Almkvist-Giullera_formula_for_pi) | `Almkvist-Giullera_formula_for_pi` | yes |
| 195 | [Zhang-Suen thinning algorithm](https://rosettacode.org/wiki/Zhang-Suen_thinning_algorithm) | `Zhang-Suen_thinning_algorithm` | yes |
| 196 | [Compiler/Simple file inclusion pre processor](https://rosettacode.org/wiki/Compiler/Simple_file_inclusion_pre_processor) | `Compiler_Simple_file_inclusion_pre_processor` |  |
| 197 | [Percolation/Site percolation](https://rosettacode.org/wiki/Percolation/Site_percolation) | `Percolation_Site_percolation` |  |
| 198 | [Wasteful, equidigital and frugal numbers](https://rosettacode.org/wiki/Wasteful%2C_equidigital_and_frugal_numbers) | `Wasteful_equidigital_and_frugal_numbers` | yes |
| 199 | [Bifid cipher](https://rosettacode.org/wiki/Bifid_cipher) | `Bifid_cipher` | yes |
| 200 | [Number names](https://rosettacode.org/wiki/Number_names) | `Number_names` | yes |
| 201 | [Largest number divisible by its digits](https://rosettacode.org/wiki/Largest_number_divisible_by_its_digits) | `Largest_number_divisible_by_its_digits` | yes |
| 202 | [Prime conspiracy](https://rosettacode.org/wiki/Prime_conspiracy) | `Prime_conspiracy` |  |
| 203 | [Weird numbers](https://rosettacode.org/wiki/Weird_numbers) | `Weird_numbers` | yes |
| 204 | [Miller-Rabin primality test](https://rosettacode.org/wiki/Miller-Rabin_primality_test) | `Miller-Rabin_primality_test` |  |
| 205 | [Deconvolution/1D](https://rosettacode.org/wiki/Deconvolution/1D) | `Deconvolution_1D` | yes |
| 206 | [CRC-32](https://rosettacode.org/wiki/CRC-32) | `CRC-32` |  |
| 207 | [Align columns](https://rosettacode.org/wiki/Align_columns) | `Align_columns` | yes |
| 208 | [Continued fraction/Arithmetic/G(matrix ng, continued fraction n1, continued fraction n2)](https://rosettacode.org/wiki/Continued_fraction/Arithmetic/G(matrix_ng%2C_continued_fraction_n1%2C_continued_fraction_n2)) | `Continued_fraction_Arithmetic_G_matrix_ng_continued_fraction_n1_continued_fraction_n2` |  |
| 209 | [Arithmetic/Rational](https://rosettacode.org/wiki/Arithmetic/Rational) | `Arithmetic_Rational` | yes |
| 210 | [Execute SNUSP](https://rosettacode.org/wiki/Execute_SNUSP) | `Execute_SNUSP` |  |
| 211 | [Solve a Hopido puzzle](https://rosettacode.org/wiki/Solve_a_Hopido_puzzle) | `Solve_a_Hopido_puzzle` |  |
| 212 | [Smith–Waterman algorithm](https://rosettacode.org/wiki/Smith%E2%80%93Waterman_algorithm) | `Smith_Waterman_algorithm` | yes |
| 213 | [IBAN](https://rosettacode.org/wiki/IBAN) | `IBAN` |  |
| 214 | [Lucky and even lucky numbers](https://rosettacode.org/wiki/Lucky_and_even_lucky_numbers) | `Lucky_and_even_lucky_numbers` |  |
| 215 | [Pell numbers](https://rosettacode.org/wiki/Pell_numbers) | `Pell_numbers` |  |
| 216 | [Vigenère cipher/Cryptanalysis](https://rosettacode.org/wiki/Vigen%C3%A8re_cipher/Cryptanalysis) | `Vigen_re_cipher_Cryptanalysis` |  |
| 217 | [Formal power series](https://rosettacode.org/wiki/Formal_power_series) | `Formal_power_series` |  |
| 218 | [Rational calculator](https://rosettacode.org/wiki/Rational_calculator) | `Rational_calculator` |  |
| 219 | [Solve a Numbrix puzzle](https://rosettacode.org/wiki/Solve_a_Numbrix_puzzle) | `Solve_a_Numbrix_puzzle` | yes |
| 220 | [Gauss-Jordan matrix inversion](https://rosettacode.org/wiki/Gauss-Jordan_matrix_inversion) | `Gauss-Jordan_matrix_inversion` |  |
| 221 | [Elliptic Curve Digital Signature Algorithm](https://rosettacode.org/wiki/Elliptic_Curve_Digital_Signature_Algorithm) | `Elliptic_Curve_Digital_Signature_Algorithm` |  |
| 222 | [Straddling checkerboard](https://rosettacode.org/wiki/Straddling_checkerboard) | `Straddling_checkerboard` |  |
| 223 | [Pentomino tiling](https://rosettacode.org/wiki/Pentomino_tiling) | `Pentomino_tiling` |  |
| 224 | [Hamming numbers](https://rosettacode.org/wiki/Hamming_numbers) | `Hamming_numbers` | yes |
| 225 | [Greatest prime dividing the n-th cubefree number](https://rosettacode.org/wiki/Greatest_prime_dividing_the_n-th_cubefree_number) | `Greatest_prime_dividing_the_n-th_cubefree_number` | yes |
| 226 | [Knuth's power tree](https://rosettacode.org/wiki/Knuth%27s_power_tree) | `Knuth_s_power_tree` |  |
| 227 | [Huffman coding](https://rosettacode.org/wiki/Huffman_coding) | `Huffman_coding` |  |
| 228 | [Playfair cipher](https://rosettacode.org/wiki/Playfair_cipher) | `Playfair_cipher` |  |
| 229 | [EKG sequence convergence](https://rosettacode.org/wiki/EKG_sequence_convergence) | `EKG_sequence_convergence` | yes |
| 230 | [K-d tree](https://rosettacode.org/wiki/K-d_tree) | `K-d_tree` |  |
| 231 | [Berlekamp–Massey algorithm](https://rosettacode.org/wiki/Berlekamp%E2%80%93Massey_algorithm) | `Berlekamp_Massey_algorithm` |  |
| 232 | [Percolation/Mean cluster density](https://rosettacode.org/wiki/Percolation/Mean_cluster_density) | `Percolation_Mean_cluster_density` |  |
| 233 | [Pythagorean triples](https://rosettacode.org/wiki/Pythagorean_triples) | `Pythagorean_triples` |  |
| 234 | [Tonelli-Shanks algorithm](https://rosettacode.org/wiki/Tonelli-Shanks_algorithm) | `Tonelli-Shanks_algorithm` | yes |
| 235 | [Parsing/RPN to infix conversion](https://rosettacode.org/wiki/Parsing/RPN_to_infix_conversion) | `Parsing_RPN_to_infix_conversion` | yes |
| 236 | [Tarjan](https://rosettacode.org/wiki/Tarjan) | `Tarjan` |  |
| 237 | [Sum to 100](https://rosettacode.org/wiki/Sum_to_100) | `Sum_to_100` |  |
| 238 | [Graph colouring](https://rosettacode.org/wiki/Graph_colouring) | `Graph_colouring` |  |
| 239 | [Hamiltonian Cycle via Chvátal Closure](https://rosettacode.org/wiki/Hamiltonian_Cycle_via_Chv%C3%A1tal_Closure) | `Hamiltonian_Cycle_via_Chv_tal_Closure` |  |
| 240 | [Mian-Chowla sequence](https://rosettacode.org/wiki/Mian-Chowla_sequence) | `Mian-Chowla_sequence` | yes |
| 241 | [Textonyms](https://rosettacode.org/wiki/Textonyms) | `Textonyms` |  |
| 242 | [Sum and product puzzle](https://rosettacode.org/wiki/Sum_and_product_puzzle) | `Sum_and_product_puzzle` |  |
| 243 | [Own digits power sum](https://rosettacode.org/wiki/Own_digits_power_sum) | `Own_digits_power_sum` | yes |
| 244 | [Word search](https://rosettacode.org/wiki/Word_search) | `Word_search` |  |
| 245 | [Held–Karp algorithm](https://rosettacode.org/wiki/Held%E2%80%93Karp_algorithm) | `Held_Karp_algorithm` |  |
| 246 | [Christofides algorithm](https://rosettacode.org/wiki/Christofides_algorithm) | `Christofides_algorithm` |  |
| 247 | [Erdös-Selfridge categorization of primes](https://rosettacode.org/wiki/Erd%C3%B6s-Selfridge_categorization_of_primes) | `Erd_s-Selfridge_categorization_of_primes` | yes |
| 248 | [Solve a Holy Knight's tour](https://rosettacode.org/wiki/Solve_a_Holy_Knight%27s_tour) | `Solve_a_Holy_Knight_s_tour` | yes |
| 249 | [Faulhaber's triangle](https://rosettacode.org/wiki/Faulhaber%27s_triangle) | `Faulhaber_s_triangle` | yes |
| 250 | [Blossom algorithm](https://rosettacode.org/wiki/Blossom_algorithm) | `Blossom_algorithm` |  |
| 251 | [MD5/Implementation](https://rosettacode.org/wiki/MD5/Implementation) | `MD5_Implementation` | yes |
| 252 | [Topological sort](https://rosettacode.org/wiki/Topological_sort) | `Topological_sort` |  |
| 253 | [Fermat numbers](https://rosettacode.org/wiki/Fermat_numbers) | `Fermat_numbers` |  |
| 254 | [Non-transitive dice](https://rosettacode.org/wiki/Non-transitive_dice) | `Non-transitive_dice` |  |
| 255 | [Find largest left truncatable prime in a given base](https://rosettacode.org/wiki/Find_largest_left_truncatable_prime_in_a_given_base) | `Find_largest_left_truncatable_prime_in_a_given_base` |  |
| 256 | [Last letter-first letter](https://rosettacode.org/wiki/Last_letter-first_letter) | `Last_letter-first_letter` | yes |
| 257 | [State name puzzle](https://rosettacode.org/wiki/State_name_puzzle) | `State_name_puzzle` | yes |
| 258 | [Find palindromic numbers in both binary and ternary bases](https://rosettacode.org/wiki/Find_palindromic_numbers_in_both_binary_and_ternary_bases) | `Find_palindromic_numbers_in_both_binary_and_ternary_bases` | yes |
| 259 | [Execute Computer/Zero](https://rosettacode.org/wiki/Execute_Computer/Zero) | `Execute_Computer_Zero` | yes |
| 260 | [Compiler/syntax analyzer](https://rosettacode.org/wiki/Compiler/syntax_analyzer) | `Compiler_syntax_analyzer` | yes |
| 261 | [Autogram checker](https://rosettacode.org/wiki/Autogram_checker) | `Autogram_checker` |  |
| 262 | [Truth table](https://rosettacode.org/wiki/Truth_table) | `Truth_table` | yes |
| 263 | [Continued fraction/Arithmetic/G(matrix ng, continued fraction n)](https://rosettacode.org/wiki/Continued_fraction/Arithmetic/G(matrix_ng%2C_continued_fraction_n)) | `Continued_fraction_Arithmetic_G_matrix_ng_continued_fraction_n` |  |
| 264 | [Wolstenholme numbers](https://rosettacode.org/wiki/Wolstenholme_numbers) | `Wolstenholme_numbers` | yes |
| 265 | [Boustrophedon transform](https://rosettacode.org/wiki/Boustrophedon_transform) | `Boustrophedon_transform` | yes |
| 266 | [Calendar](https://rosettacode.org/wiki/Calendar) | `Calendar` |  |

## Tasks once rejected for their computing time

When the two sets were drawn, the JVM implementation was an interpreter, and
27 drawn tasks were rejected because they needed too much computation for
it. With the bytecode back end they were judged again by a rule of their own
(`compute.tsv`): the task proper must run, and a stretch goal is solved too
if it fits; the budget is about two minutes for a run of `oracle32`. 26 tasks
are solved; Parallel brute force stays rejected (12 million SHA-256 hashes: without unsigned 32-bit arithmetic each needs thousands of operations on split words, far beyond the time budget; and CLU has no threads).

"Page output": yes if the output is that of a solution on the task page,
byte for byte; part if it is a part of such an output (without timings, or
without the stretch goals left out). The time is that of `oracle32`, with
compiling, as recorded in the golden case.

| Task | Directory | Page output | Seconds | Scope |
|---|---|---|---|---|
| [Chernick's Carmichael numbers](https://rosettacode.org/wiki/Chernick%27s_Carmichael_numbers) | `Chernick_s_Carmichael_numbers` | yes | 0.5 | a(3) to a(9); the optional a(10) needs m = 3.2 * 10^12 |
| [Smarandache-Wellin primes](https://rosettacode.org/wiki/Smarandache-Wellin_primes) | `Smarandache-Wellin_primes` |  | 0.6 | first three S-W primes and the stretch goal of twenty derived primes; the fourth to eighth S-W primes (355 to 5719 digits) left out |
| [Quad-power prime seeds](https://rosettacode.org/wiki/Quad-power_prime_seeds) | `Quad-power_prime_seeds` | yes | 28.4 | with the stretch goal up to 10 million, by a residue sieve |
| [Erdős-Nicolas numbers](https://rosettacode.org/wiki/Erd%C5%91s-Nicolas_numbers) | `Erd_s-Nicolas_numbers` | part | 0.6 | the first eight need a divisor sieve up to 2,000,000 only |
| [Sequence of primorial primes](https://rosettacode.org/wiki/Sequence_of_primorial_primes) | `Sequence_of_primorial_primes` | part | 1.4 | the first ten; the optional twenty need primorials of 1400 digits |
| [Penta-power prime seeds](https://rosettacode.org/wiki/Penta-power_prime_seeds) | `Penta-power_prime_seeds` | yes | 4.4 | with the stretch goal up to 10 million, by a residue sieve |
| [Self numbers](https://rosettacode.org/wiki/Self_numbers) | `Self_numbers` | yes | 9.1 | a ring of 128 marks instead of a sieve up to 10^9 |
| [Circular primes](https://rosettacode.org/wiki/Circular_primes) | `Circular_primes` | part | 103.1 | the first 19 and the next 4 repunits, up to R(1031), with Montgomery multiplication; the stretch goal left out |
| [Home primes](https://rosettacode.org/wiki/Home_primes) | `Home_primes` | yes | 0.4 | 2 to 20; the stretch goal HP65 needs 17-digit factors of 33-digit numbers |
| [Ramanujan primes/twins](https://rosettacode.org/wiki/Ramanujan_primes/twins) | `Ramanujan_primes_twins` | part | 5.8 | the 100,000th and 1,000,000th, with pi(x) from a bit table |
| [First perfect square in base n with n unique digits](https://rosettacode.org/wiki/First_perfect_square_in_base_n_with_n_unique_digits) | `First_perfect_square_in_base_n_with_n_unique_digits` | part | 0.7 | bases 2 to 16 (with the optional 13 to 16), squares kept as digits in base n |
| [Cullen and Woodall numbers](https://rosettacode.org/wiki/Cullen_and_Woodall_numbers) | `Cullen_and_Woodall_numbers` | yes | 1.0 | of the stretch goal the first 2 Cullen and 12 Woodall primes; the third Cullen prime has 1423 digits |
| [Euclid-Mullin sequence](https://rosettacode.org/wiki/Euclid-Mullin_sequence) | `Euclid-Mullin_sequence` | yes | 1.3 | the first 16 terms, by trial division up to 60,000,000 from a segmented sieve; the stretch goal left out |
| [Erdős–Woods numbers](https://rosettacode.org/wiki/Erd%C5%91s%E2%80%93Woods_numbers) | `Erd_s_Woods_numbers` |  | 1.2 | the first 20; the extra credit needs more than 31 primes per set |
| [Ruth-Aaron numbers](https://rosettacode.org/wiki/Ruth-Aaron_numbers) | `Ruth-Aaron_numbers` | yes | 3.9 | with the stretch goal, by a segmented factor sieve |
| [Fortunate numbers](https://rosettacode.org/wiki/Fortunate_numbers) | `Fortunate_numbers` | yes | 23.1 | the first 50 with bigints, for the primes up to 379 |
| [Prime triangle](https://rosettacode.org/wiki/Prime_triangle) | `Prime_triangle` | part | 2.4 | the backtracking of the C solution counts all arrangements up to S = 20 |
| [Sisyphus sequence](https://rosettacode.org/wiki/Sisyphus_sequence) | `Sisyphus_sequence` | yes | 5.2 | with the stretch goal up to the 100,000,000th term, by a segmented prime sieve; the extreme stretch goal left out |
| [Cyclotomic polynomial](https://rosettacode.org/wiki/Cyclotomic_polynomial) | `Cyclotomic_polynomial` | yes | 0.5 | Phi(n) as a power series, one pass per divisor |
| [Unprimeable numbers](https://rosettacode.org/wiki/Unprimeable_numbers) | `Unprimeable_numbers` | yes | 0.5 | with both optional parts |
| [Ormiston triples](https://rosettacode.org/wiki/Ormiston_triples) | `Ormiston_triples` | part | 9.4 | the first 25 and the count below 10^9; the stretch goal (10^10) is beyond a 32-bit int |
| [Left factorials](https://rosettacode.org/wiki/Left_factorials) | `Left_factorials` | yes | 0.9 | decimal numbers in groups of four digits instead of bigints |
| [Rare numbers](https://rosettacode.org/wiki/Rare_numbers) | `Rare_numbers` |  | 11.8 | the first 8 (the optional part), by choosing the differences and sums of digit pairs; values kept as two ints |
| [Prime numbers whose neighboring pairs are tetraprimes](https://rosettacode.org/wiki/Prime_numbers_whose_neighboring_pairs_are_tetraprimes) | `Prime_numbers_whose_neighboring_pairs_are_tetraprimes` | yes | 0.6 | with the stretch goal up to 10,000,000 |
| [Topswops](https://rosettacode.org/wiki/Topswops) | `Topswops` | yes | 0.3 | the backward search of the C solution |
| [Superpermutation minimisation](https://rosettacode.org/wiki/Superpermutation_minimisation) | `Superpermutation_minimisation` | part | 0.3 | the construction of the C solution for n = 0 .. 9, checked to contain every permutation for n = 1 .. 7 |

## Solutions outside the draw

Tasks solved on their own, not drawn by the rules above (the trivial ones
among them were excluded from the candidates). Each is checked and turned
into golden cases like the others.

| Task | Directory | Page output | Shows |
|---|---|---|---|
| [Abstract type](https://rosettacode.org/wiki/Abstract_type) | `Abstract_type` | no | a cluster as an abstract type whose rep is hidden; a `where` clause as the interface, and procedures with that clause as the partially implemented type |
| [Anonymous recursion](https://rosettacode.org/wiki/Anonymous_recursion) | `Anonymous_recursion` | no | the recursive helper as an operation missing from the cluster's header, so its name stays private; the argument check runs once and signals `negative` |
| [Base64 decode data](https://rosettacode.org/wiki/Base64_decode_data) | `Base64_decode_data` | no | a bit accumulator of six bits per character, with the padding cases; the draw rejected the task as trivial |
| [Binomial transform](https://rosettacode.org/wiki/Binomial_transform) | `Binomial_transform` | no | both transforms in one procedure, with `bigint` sums and the binomials updated as k runs; the draw rejected the task as trivial |
| [Bitmap](https://rosettacode.org/wiki/Bitmap) | `Bitmap` | no | a cluster keeping the pixels row by row in one array of immutable color structs; access outside the bitmap signals `bounds` |
| [Church numerals](https://rosettacode.org/wiki/Church_numerals) | `Church_numerals` | no | closures made explicit: a oneof of the lambdas with their captured values, interpreted by `apply`; the operations named `add`, `mul` and `power` give `+`, `*` and `**`; the draw rejected the task as needing closures |
| [Constrained genericity](https://rosettacode.org/wiki/Constrained_genericity) | `Constrained_genericity` | no | a `where` clause on a cluster that never calls the operation it requires; two unrelated eatable types, and a routine that does call `eat` under the same clause |
| [Conway's Game of Life](https://rosettacode.org/wiki/Conway%27s_Game_of_Life) | `Conway_s_Game_of_Life` | no | cells beyond the edge handled by `except when bounds`; the blinker and a glider, the generations side by side |
| [Cramer's rule](https://rosettacode.org/wiki/Cramer%27s_rule) | `Cramer_s_rule` | yes | exact integer determinants by expansion along the first row, a quotient shown as a fraction when it is not whole; the draw rejected the task as trivial |
| [Deconvolution/2D+](https://rosettacode.org/wiki/Deconvolution/2D%2B) | `Deconvolution_2D` | no | arrays of any dimension as a shape and a flat array, parsed from the nested lists of the test data; h solved element by element, then checked by convolving it back |
| [Exceptions/Catch an exception thrown in a nested call](https://rosettacode.org/wiki/Exceptions/Catch_an_exception_thrown_in_a_nested_call) | `Exceptions_Catch_an_exception_thrown_in_a_nested_call` | no | exceptions as part of a procedure's type: `bar` resignals both, `foo` handles only `u0`, so `u1` becomes a `failure` that `start_up` catches; the call count in an `own` variable; the draw rejected the task as trivial |
| [Fast Fourier transform](https://rosettacode.org/wiki/Fast_Fourier_transform) | `Fast_Fourier_transform` | no | recursive Cooley-Tukey with a `complex` cluster whose `add`, `sub` and `mul` give the operators; three decimals, so that the single-precision results agree; the draw rejected the task for its real precision |
| [Iterators](https://rosettacode.org/wiki/Iterators) | `Iterators` | yes | a procedure that takes an iterator as an `itertype` argument, used on an array and a linked-list cluster in both directions; the list's backward iterator is recursive |
| [Man or boy test](https://rosettacode.org/wiki/Man_or_boy_test) | `Man_or_boy_test` | yes | Knuth's test without closures: B's activation record is an explicit mutable record in a cluster, shared by every copy of the argument; the draw rejected the task as needing closures |
| [Multiple distinct objects](https://rosettacode.org/wiki/Multiple_distinct_objects) | `Multiple_distinct_objects` | no | `array$fill` sharing one object against `array$fill_copy` and a generic constructor loop, told apart by `=`, which is identity for arrays |
| [Parametric polymorphism](https://rosettacode.org/wiki/Parametric_polymorphism) | `Parametric_polymorphism` | yes | a parameterized cluster (a binary tree) whose `insert` has a `where` clause of its own, and a procedure `map[a, b]` with two type parameters |
| [Tropical algebra overloading](https://rosettacode.org/wiki/Tropical_algebra_overloading) | `Tropical_algebra_overloading` | no | a cluster whose `add`, `mul`, `power` and `equal` give `+`, `*`, `**` and `=`, with -Inf as a tag of its oneof rep; the draw rejected the task as trivial |
