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

## Findings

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

## The solutions

In draw order. "Page output" marks the 44 solutions whose output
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
