# MIP Math: what mathematics MIP covers, and the plan for the rest

Written 2026-11-25 on the developer's aim of that day: **cover every form of mathematics**, anchored on mathematics itself, not on a test
set or a model. This page measures where MIP stands against school-to-early-university mathematics and orders the work for what it does
not cover. It is a plan: nothing here is built, and no rule may be written from the census below (`AGENTS.md`, "Fix the case the structure
allows, never the test set"). The master plan ([2026-11-25-math-master-plan.md](2026-11-25-math-master-plan.md)) stays the one list of open
work; this page is the sub-plan its items C1, D1-D3, G1, I1-I3 and T8 point into once the developer accepts it.

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#ภาษาไทย)).

## The short of it

- **The matrix:** 158 cells of object x operation over 20 areas. **37 covered** (the operation in its own notation is read and computed
  today), **92 computed but unreachable** (the MathBackend or exactexpr computes it, no reader in the model's text reaches it), **29 not
  computed**. In 35 of the 121 cells that are not covered, the step is still read once the model has written it as a closed number
  expression (`\sqrt{(4-1)^2+(6-2)^2}`, `\frac{2+4+9}{3}`): MIP computes the arithmetic of a formula, not the operation on the object.
- **Every covered cell is single-valued.** Of the 121 others, 76 are single-valued (a value that could be steered), 18 many-formed (an
  expression with many true forms: check only), 19 a set of values, 8 a truth value.
- **The census** (a magnifying glass, not a rule source): in 144 stored thinkings (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) today's readers
  give a value at 26,114 of 51,443 `=` (65.9 % on the 124 arithmetic answers, 13.5 % on the 20 competition answers) and 939 of 1,831
  `\approx`; the 2,746 order, `\ne`, `\in` and `\implies` relations have no reader. In the 500 human-written MATH-500 solutions, 573 of
  3,150 `=` (18.2 %), from 4.9 % in Precalculus to 53.8 % in Counting & Probability. Most refusals are a free symbol (1,012) or a name
  being bound (850); 240 are aligned chains (`&=`) whose left side is on the line before.
- **Found false when run:** the docs say pi outside an angle and a root of a root are refused; both are read today (`\pi \cdot 5^2` ->
  `25\pi`, `\sqrt{3+2\sqrt2}` -> `1+\sqrt2`). The bug C6 is real (`8/4 * 10^2` -> 0.02). "18 reachable operations" counts registry calls only;
  exactexpr reaches far more on its own (roots, exact trig, logs, sums, powers mod m, base numerals), so reach is counted per cell here.
- **First steps:** fix C6; turn this matrix into the case generator (T8); then the decimal of an irrational closed expression after
  `\approx` (472 refusals in the stored thinking, at least 397 of them computable by code that exists); then the notation gaps inside
  covered cells; then a checker for closed relations other than `=`.

## How this page was made

- **The taxonomy** (section 1) is written from mathematics: the areas a school-to-early-university problem can involve, each broken into
  objects, operations and notations. No set's modules or wording were used to choose the cells.
- **The matrix** (section 2): for each cell, one call of the backend operation on a small input (to confirm it computes), then the readers
  called on two to four example strings in plain, LaTeX and where it applies Unicode notation, the string ending where the relation would be
  written. Readers: the `=` reader of the General Style with the MathBackend (`tir4b.inline_found(before, use_mathbackend=True)`, the
  function `Rollout.put_value` calls), the `\approx` reader (`approx_put.approx_found`), the `\equiv` reader (`relation_put.equiv_value`)
  and the question reader (`question_read.read`). What each returned is in the column "Probe"; "none" means the reader returned nothing.
  Run 2026-11-25 on branch `cuda-mathbackend` at `741301f`, CPU only.
- **Status words.** *covered*: the operation in its own notation (`\binom{10}{3}`, `\gcd(84,126)`, `\sin 30^\circ`, `\sum_{k=0}^{9}`) is
  read and the value is right. *computed, unreachable*: a registry operation or exactexpr computes it, and no reader takes it from the
  text. *not computed*: neither. A covered cell can still have notations the reader refuses; they are listed in the probe column and
  collected in "Notation gaps inside covered cells".
- **Ids.** A cell is written A.1 to T.3; M1 to M11 are the mechanisms of section 4, W0 to W13 the steps of section 5. An id with no dot
  (C6, D1, D8, G1, I2, T8) is an item of the master plan.
- **Value class.** S: single-valued, so it can be steered (a number, or one canonical tuple). M: many-formed (an expanded polynomial, a
  factor list, an antiderivative), so it can only be checked. SET: a set of values (roots, solutions). T: a truth value (a claim).
- **The census** (section 3) was run by scripts in the session's scratchpad, not committed (this page is the only file this work adds);
  their rules are stated in section 3 so they can be rerun, and committing them is step W1 below.

## 1. The taxonomy: areas, objects, operations, notations

| Area | Objects | Operations | Notations to read |
|---|---|---|---|
| A. Arithmetic and number forms | integers, fractions, decimals, mixed numbers, powers, roots, nested roots, absolute value, floor and ceiling, scientific notation, repeating decimals, percent, numerals in base b, factorials, logarithms | + - x /, quotient and remainder, simplify, rationalise, denest, convert between forms, round, compare, approximate | `17 x 23`, `17 \times 23`, `17·23`, `\frac{a}{b}`, `\dfrac`, brace-less `\frac12`, `a/b`, `2\frac13`, `2^{10}`, `8^{2/3}`, `\sqrt{72}`, `\sqrt[3]{54}`, `√72`, `\lfloor\rfloor`, `\|x\|`, `3\times10^{4}`, `3e4`, `0.\overline{3}`, `15\%`, `1011_2`, `5!`, `7!!`, `\log_2 32`, `\ln`, `\approx` |
| B. Number theory | integers, residues, congruences and their systems, primes, divisors, digits, Diophantine equations, quadratic forms, continued fractions | gcd, lcm, factorise, test primality, count and sum divisors, totient, Mobius, reduce mod m, inverse mod m, solve congruences (CRT), valuation, digit functions, order, primitive root, discrete log, Pell, sums of squares | `\gcd(a,b)`, `\operatorname{lcm}`, `\text{lcm}`, `a \bmod m`, `a \equiv b \pmod m`, `a^{-1} \pmod m`, `\varphi(n)`, `\phi(n)`, `\tau(n)`, `d(n)`, `\sigma(n)`, `\mu(n)`, `p \mid n`, `N = d x q + r`, `N = a x b`, words: "remainder", "divisible" |
| C. Algebra: expressions | expressions in symbols, polynomials, rational expressions, expressions with pi and e | expand, factor, simplify, substitute bound values, check an identity, evaluate exactly | `(x+1)(x+2)`, `x^2-5x+6`, `\frac{x^2-1}{x-1}`, `x = 3` then `x^2+1`, `\pi r^2`, `e^2`, `\ln e^3` |
| D. Algebra: equations, inequalities, systems | linear, quadratic, polynomial, radical, rational, absolute-value, exponential, logarithmic and trigonometric equations; linear and nonlinear systems; inequalities | solve, check a candidate, find the discriminant, find the solution set as intervals, bound an expression | `2x+3=11`, `x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}`, `x^2-5x+6=0 \implies x = 2, 3`, `\begin{cases}`, `<`, `\le`, `\ge`, `\in (a,b)`, `\cup` |
| E. Algebra: polynomials | polynomials over Q and over F_p | evaluate, divide, gcd, resultant, Vieta sums, power sums, interpolate | `p(3)`, `p(x) = (x-1)q(x) + r`, `r_1 + r_2 + r_3`, `\sum r_i^2` |
| F. Algebra: functions | functions given by a formula, by pieces, by a graph | evaluate, compose, invert, domain and range, zeros, vertex, asymptotes, monotonicity | `f(3)`, `f(g(x))`, `f^{-1}(x)`, `\begin{cases}`, `-\frac{b}{2a}` |
| G. Sequences and series | arithmetic and geometric sequences, named sequences, recurrences, finite and infinite sums and products | n-th term, partial sum, closed form, infinite sum, guess the rule | `a_n`, `a_{n+1} = ...`, `F_{10}`, `\sum_{k=1}^{n}`, `\sum_{k=0}^{\infty}`, `\prod`, `1 + 2 + \cdots + n` |
| H. Counting | binomial coefficients, permutations, multisets, named numbers, counts by a rule, counts of a condition, graphs and boards | evaluate, count by a rule, enumerate | `\binom{n}{k}`, `{n \choose k}`, `C(n,k)`, `_nC_k`, `^nP_k`, `P(n,k)`, `\frac{n!}{k!(n-k)!}`, `C_n`, `S(n,k)`, `!n`, `D_n` |
| I. Probability | probabilities as numbers, events, distributions, random variables, Markov chains | arithmetic, P of an event, pmf, cdf, expectation, variance, Bayes, absorption | `P(A)`, `P(A \mid B)`, `\Pr`, `E[X]`, `\mathbb{E}`, `\operatorname{Var}`, `\binom{n}{k}p^k(1-p)^{n-k}` |
| J. Statistics | data lists, paired data | mean, median, mode, range, quartiles, variance, standard deviation, regression, correlation | `\bar{x}`, `\frac{\sum x_i}{n}`, `\sigma`, `s`, `r` |
| K. Geometry: plane | triangles, polygons, circles, angles, regular polygons, lattice points | area, perimeter, missing side, angles, centres, radii, power of a point, tangents, counts | `[ABC]`, `\triangle ABC`, `\angle ABC`, `AB = 5`, `\overline{AB}`, `\pi r^2`, `\frac{60}{360}\pi r^2`, `^\circ` |
| L. Geometry: coordinate | points, lines, circles, conics, polygons by vertices | distance, midpoint, slope, line through points, intersections, shoelace area, point-line distance, reflections, centre and radius from an equation | `(x_1, y_1)`, `d(P,Q)`, `\sqrt{(x_2-x_1)^2+(y_2-y_1)^2}`, `y = mx + b`, `(x-h)^2+(y-k)^2=r^2` |
| M. Geometry: solid | prisms, pyramids, spheres, cylinders, cones, points in space | volume, surface area, distances, planes | `V = \frac13 Bh`, `\frac43\pi r^3`, `(x,y,z)` |
| N. Trigonometry | trig and inverse trig functions, angles, triangles with numbers, trig expressions and equations | exact value at special angles, decimal value, law of sines and cosines, identities, solve, degrees and radians | `\sin 30^\circ`, `\cos\frac{\pi}{3}`, `\tan^{-1}`, `\arcsin`, `\sin^2 x + \cos^2 x`, `°` |
| O. Vectors and matrices | vectors, matrices, linear systems in matrix form | dot, cross, magnitude, add and scale, determinant, product, power, inverse, eigenvalues, rank, null space, solve | `\langle a,b \rangle`, `(a,b,c)`, `\vec v`, `\mathbf{v}`, `\|v\|`, `\begin{pmatrix}`, `\det`, `\begin{vmatrix}`, `A^{-1}` |
| P. Complex numbers | complex numbers, the imaginary unit, roots of polynomials over C | + - x /, modulus, conjugate, argument, powers of i, polar form, De Moivre, roots of unity | `a+bi`, `\|z\|`, `\bar z`, `\overline{z}`, `i^{2023}`, `re^{i\theta}`, `\operatorname{cis}` |
| Q. Calculus | functions of one variable, sequences, differential equations | limit, derivative, derivative at a point, antiderivative, definite integral, Taylor polynomial, extremum, initial value problem | `\lim_{x \to a}`, `f'(x)`, `\frac{d}{dx}`, `\int`, `\int_a^b ... \, dx`, `\sum_{n=0}^{\infty}` |
| R. Logic and sets | finite sets, elements, propositions, statements | union, intersection, difference, cardinality, membership, truth value, implication | `\{1,2,3\}`, `\cup`, `\cap`, `\setminus`, `\|A\|`, `\in`, `\implies`, `\iff`, `\neg` |
| S. Units, rates, time | quantities with units, rates, mixtures, interest, clock and calendar times | arithmetic with units, convert, the value from a stated rule, add times, day of week | `60 \text{ km/h}`, `\$12.50`, `3:45`, words |
| T. Discrete optimisation and graphs (missing from the list asked for; school contests use it) | weighted graphs, linear and integer programs, coins, knapsacks | shortest path, spanning tree, flow, assignment, optimum, count of ways | words and tables, rarely a formula |

## 2. The coverage matrix

### Totals

| | Cells | Covered | Computed, unreachable | Not computed |
|---|---|---|---|---|
| All areas | **158** | **37** (23 %) | **92** (58 %) | **29** (18 %) |
| by value class: single-valued (S) | 113 | 37 | 58 | 18 |
| many-formed (M) | 18 | 0 | 15 | 3 |
| a set of values (SET) | 19 | 0 | 14 | 5 |
| a truth value (T) | 8 | 0 | 5 | 3 |
| not covered, yet read once written as a closed number expression | 35 | | 28 | 7 |

| Area | Cells | Covered | Computed, unreachable | Not computed |
|---|---|---|---|---|
| A. Arithmetic and number forms | 26 | 19 | 7 | 0 |
| B. Number theory | 17 | 5 | 12 | 0 |
| C. Algebra: expressions | 7 | 1 | 6 | 0 |
| D. Algebra: equations, inequalities, systems | 12 | 1 | 7 | 4 |
| E. Algebra: polynomials | 6 | 0 | 6 | 0 |
| F. Algebra: functions | 7 | 0 | 3 | 4 |
| G. Sequences and series | 7 | 2 | 5 | 0 |
| H. Counting | 7 | 4 | 3 | 0 |
| I. Probability | 7 | 1 | 5 | 1 |
| J. Statistics | 4 | 0 | 4 | 0 |
| K. Geometry: plane | 8 | 0 | 7 | 1 |
| L. Geometry: coordinate | 7 | 0 | 6 | 1 |
| M. Geometry: solid | 3 | 0 | 1 | 2 |
| N. Trigonometry | 7 | 3 | 1 | 3 |
| O. Vectors and matrices | 8 | 1 | 6 | 1 |
| P. Complex numbers | 5 | 0 | 1 | 4 |
| Q. Calculus | 8 | 0 | 7 | 1 |
| R. Logic and sets | 5 | 0 | 2 | 3 |
| S. Units, rates, time | 4 | 0 | 0 | 4 |
| T. Discrete optimisation and graphs | 3 | 0 | 3 | 0 |

What the totals say: MIP covers the arithmetic of closed number expressions very widely (19 of 26 cells in area A, with exact roots,
pi, trig at special angles, logs that come out, sums over a range, bases, repeating decimals), a handful of named number functions
(gcd, lcm, totient, divisors, Mobius, binomials, permutations, Catalan, Stirling, Bell, Fibonacci, a determinant), and nothing whose
input is an object other than a number (a list, a set, a point, a polynomial, a function, an equation). The backend already computes most
of the rest: 92 cells wait only for a reader.

### The matrix, cell by cell

#### A. Arithmetic and number forms (26 cells: 19 covered, 7 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| A.1 | integers | + - x | S | `numbers.add/sub/mul`; mathexpr | `=` (mathexpr) | covered | yes | `17 \times 23 + 5` -> 396 (plain, LaTeX, Unicode) |
| A.2 | integers | division with remainder | S | `numbers.div`; divmod | `=` (`q rem r` where a remainder is worked) | covered | yes | `100 \div 7` -> `14 \text{ rem } 2` |
| A.3 | integers | uneven quotient | S | Fraction | `=` | covered | yes | `22/7` -> `3.1428...` |
| A.4 | fractions | + - x / | S | Fraction | `=` | covered | yes | `\frac34+\frac56` -> 19/12; brace-less `\frac12 \cdot \frac12` -> none |
| A.5 | decimals | + - x / | S | Fraction | `=` | covered | yes | `0.25 \times 1.6` -> 0.4 |
| A.6 | mixed numbers | arithmetic | S | Fraction | refused on purpose (juxtaposition also reads as a product) | computed, unreachable | - | `2\frac13 + 1\frac12` -> none |
| A.7 | powers | integer exponent | S | `numbers.pow_int` | `=` | covered | yes | `2^{10}+1` -> 1025; `2^{-3}\cdot 4` -> 0.5 |
| A.8 | powers | rational exponent | S | `numbers.pow_rational`; exactexpr | `=` | covered | yes | `8^{2/3}` -> 4; `4^{\frac{3}{2}}` -> none |
| A.9 | square roots | simplify, add, rationalise | S | exactexpr (Q(sqrt 2, sqrt 3, ...)) | `=` | covered | yes | `\sqrt{72}` -> `6\sqrt{2}`; `\frac{1}{2-\sqrt3}` -> `2+\sqrt3` |
| A.10 | n-th roots | evaluate | S | `numbers.iroot`; exactexpr | `=` (a cut decimal when it does not come out) | covered | yes | `\sqrt[3]{27}+1` -> 4; `\sqrt[3]{54}` -> `3.7797...` |
| A.11 | nested roots | denest | S | exactexpr `_denest` | `=` | covered | yes | `\sqrt{3+2\sqrt2}` -> `1+\sqrt2`; `\sqrt{\sqrt{16}}` -> 2 |
| A.12 | absolute value, floor, ceiling | evaluate | S | `numbers.rat_floor`; mathexpr | `=` | covered | yes | `\|3-8\|` -> 5; `\lceil \frac{17}{5} \rceil` -> 4 |
| A.13 | scientific notation | arithmetic | S | mathexpr | `=` | covered | yes | `(3\times10^{4})(2\times10^{3})` -> 60000000; **`8/4 * 10^2` -> 0.02 (wrong, C6)** |
| A.14 | repeating decimals | to a fraction | S | exactexpr; `numbers.repeating_to_fraction` | `=` | covered | yes | `0.1\overline{6}` -> 1/6 |
| A.15 | fractions | to a repeating decimal (repetend, period) | S | `numbers.repeating_decimal`, `decimal_period` | none (`\approx` gives 10 digits) | computed, unreachable | - | `\frac17` -> none |
| A.16 | rational closed expression | decimal approximation | S | approx_put | `\approx` | covered | yes | `1.01^{30} \approx` -> 1.347848915 |
| A.17 | irrational closed expression (surd, pi, log, trig) | decimal approximation | S | `symbolic.evaluate_numeric`; exactexpr `decimal_value` | none: the `\approx` reader is mathexpr only | computed, unreachable | - | `\sqrt2 \cdot 3`, `\ln 2`, `\sin 20^\circ`, `\pi \cdot 25` before `\approx` -> none |
| A.18 | two numbers | compare (<, >, <=) | T | evaluation of both sides | none (no reader for an order relation) | computed, unreachable | - | no reader |
| A.19 | a number | round to n places | S | `numbers.rat_round` | none | computed, unreachable | - | `3.14159 rounded to two places` -> none |
| A.20 | factorials | evaluate | S | `numbers.factorial`, `double_factorial` | `=` | covered | yes | `\frac{10!}{8!}` -> 90; `7!!` -> 105 |
| A.21 | logarithms | exact value | S | exactexpr | `=` | covered | yes | `\log_2 32` -> 5; `\ln e^3`, `log2(32)` -> none |
| A.22 | logarithms | a product or quotient that comes out only as a whole (change of base) | S | `symbolic.evaluate` | none | computed, unreachable | - | `\log_2 5\cdot\log_5 8`, `\frac{\log 27}{\log 3}` -> none; `symbolic.evaluate(log(8)/log(2))` -> 3 |
| A.23 | percent | of a number, change | S | mathexpr (`\%` as /100) | `=` | covered | yes | `15\% \times 80` -> 12; `15% of 80` -> none |
| A.24 | numerals in base b | to base 10 | S | exactexpr | `=` | covered | yes | `97_{16}` -> 151 |
| A.25 | integers | to base b | S | `numbers.base_convert` | none | computed, unreachable | - | `11 in base 2` -> none |
| A.26 | a question that states one computation | its value before the thinking | S | question_read; mathexpr | question reader | covered | - | `What is 3 less than 7?` -> 4; `Compute $\frac34+\frac16$.` -> none |

#### B. Number theory (17 cells: 5 covered, 12 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| B.1 | integers | gcd, lcm | S | `numbers.gcd`, `lcm` | `=` (named call) | covered | yes | `\gcd(84,126)` -> 42; `\operatorname{lcm}(4,6)` -> 12; `\text{lcm}(4,6)` -> none |
| B.2 | an integer | prime factorisation | M | `numbers.factorint` | none | computed, unreachable | - | no reader (the factor list has many orders) |
| B.3 | an integer | primality, next and n-th prime, pi(x) | T | `numbers.is_prime`, `next_prime`, `nth_prime`, `prime_pi` | none (`--factor-fact` states a loop's factorisation, not a reader) | computed, unreachable | - | no reader |
| B.4 | an integer | number and sum of divisors | S | `numbers.num_divisors`, `sigma` | `=` (`\tau`, `\sigma` only where the text names the function) | covered | yes | `\tau(360)` -> 24 after "number of divisors"; `d(360)` -> none |
| B.5 | an integer | totient, Mobius | S | `numbers.totient`, `moebius` | `=` (`\varphi`; `\phi`, `\mu` gated) | covered | yes | `\varphi(36)` -> 12; bare `\phi(36)` -> none |
| B.6 | residues | reduce mod m, power mod m | S | `numbers.powmod`; exactexpr | `=` and `\equiv` | covered | yes | `2^{100} \bmod 7` -> 2; `2^{10} \equiv` (mod 7 named) -> 2 |
| B.7 | residues | modular inverse | S | `numbers.modinv` | `=` | covered | yes | `3^{-1} \pmod{7}` -> 5 |
| B.8 | a linear congruence | solve | SET | `numbers.lincong` | none | computed, unreachable | - | `3x \equiv 4 \pmod 7 \implies x =` -> none |
| B.9 | a system of congruences | Chinese remainder theorem | SET | `numbers.crt` | none | computed, unreachable | - | no reader |
| B.10 | an integer | digits, digit sum, digital root, number of digits | S | `numbers.digits`, `digit_sum`, `digital_root`, `num_digits` | none | computed, unreachable | yes | `the digit sum of 1024` -> none; `1+0+2+4` -> 7 |
| B.11 | an integer, a factorial | p-adic valuation, trailing zeros | S | `numbers.valuation`, `factorial_valuation`, `factorial_trailing_zeros` | none | computed, unreachable | yes | Legendre's sum written `\lfloor 100/5\rfloor+\lfloor 100/25\rfloor` -> 24 |
| B.12 | a linear Diophantine equation | solve, count, Frobenius number | SET | `numbers.lin_diophantine`, `lin_diophantine_nonneg_count`, `frobenius` | none | computed, unreachable | - | no reader |
| B.13 | a rational number | decimal period, n-th digit | S | `numbers.decimal_period`, `decimal_digit` | none | computed, unreachable | - | no reader |
| B.14 | quadratic forms | Pell, sums of two and four squares, Pythagorean triples | SET | `numbers.pell*`, `two_squares`, `four_squares`, `r2`, `pythagorean_triples` | none | computed, unreachable | - | no reader |
| B.15 | residues | order, primitive root, discrete log, Legendre and Jacobi symbols, square root mod p | S | `numbers.order`, `primitive_root`, `discrete_log`, `legendre`, `jacobi`, `sqrt_mod` | none | computed, unreachable | - | no reader |
| B.16 | real numbers | continued fraction, convergents, best approximation | S | `numbers.cf_*`, `best_approx` | none | computed, unreachable | - | no reader |
| B.17 | a line `N = d x q + r` or `N = a x b` | truth and the one right completion (D8) | T | divmod | none in the stream (D1 read it offline) | computed, unreachable | - | D1: 870 false lines of this form in 144 answers |

#### C. Algebra: expressions (7 cells: 1 covered, 6 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| C.1 | a polynomial expression | expand | M | `symbolic.expand`, `algebra.poly_mul` | none (measured, not built: 207 differ out of sample) | computed, unreachable | - | `(x+1)(x+2)` -> none |
| C.2 | a polynomial | factor over Q | M | `algebra.factor_z` | none | computed, unreachable | - | `x^2-5x+6` -> none |
| C.3 | a rational expression | simplify, partial fractions | M | `symbolic.simplify`, `apart`, `rational_form` | none | computed, unreachable | - | `\frac{x^2-1}{x-1}` -> none |
| C.4 | an expression whose symbols the text bound earlier | value | S | `symbolic.evaluate`, `substitute` | none (D3) | computed, unreachable | yes | `x = 3` then `x^2+1` -> none; `3^2+1` -> 10 |
| C.5 | two expressions | identity: equal for every value | T | `symbolic.equal` (polynomial and rational; trig not shown) | none | computed, unreachable | - | `equal((a+b)^2, a^2+2ab+b^2)` -> True; `sin^2+cos^2 = 1` -> not covered |
| C.6 | an expression with pi | exact value | S | exactexpr Q(sqrt)[pi, 1/pi] | `=` | covered | yes | `\pi \cdot 5^2` -> `25\pi`; `\pi^2`, `\pi (5)^2` -> none |
| C.7 | an expression with e or ln | exact value | S | `symbolic.evaluate` (when rational) | none | computed, unreachable | - | `e^2`, `\ln e^3`, `e^{\ln 5}` -> none |

#### D. Algebra: equations, inequalities, systems (12 cells: 1 covered, 7 computed but unreachable, 4 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| D.1 | a linear equation in one unknown | solve | SET | `symbolic.solve`, `algebra.solve_linear_str` | none | computed, unreachable | - | `2x+3=11 \implies x =` -> none; backend -> [4] |
| D.2 | a quadratic | the formula with numbers (+-) | S | exactexpr (two values, written back as P +- Q) | `=` (`+-` reader) | covered | yes | `\frac{-5 \pm \sqrt{25-24}}{2}` -> `\frac{-5 \pm 1}{2}` |
| D.3 | a quadratic equation | roots from the equation | SET | `algebra.quadratic_roots`, `symbolic.solve` | none | computed, unreachable | - | `x^2-5x+6=0 \implies x =` -> none |
| D.4 | a polynomial | discriminant from its coefficients | S | `algebra.discriminant` | none | computed, unreachable | yes | `(-5)^2-4\cdot1\cdot6` -> 1 |
| D.5 | a polynomial equation of degree >= 3 | rational, real and complex roots | SET | `solve_polynomial`, `rational_roots`, `real_roots`, `complex_roots` | none | computed, unreachable | - | no reader |
| D.6 | radical, rational, absolute-value, exponential equations | solve, extraneous roots dropped | SET | `symbolic.solve` (checks each root) | none | computed, unreachable | - | backend: `sqrt(x+2)=x` -> [2]; `\|x-3\|=5` -> [-2, 8]; `2^x=32` -> [5] |
| D.7 | a trigonometric equation | solve | SET | none (`symbolic.solve` refuses trig) | none | not computed | - | `sin(x)=1/2` -> NotCovered |
| D.8 | a linear system | solve | SET | `solve_linear_str`, `mat_solve` | none | computed, unreachable | - | no reader |
| D.9 | a nonlinear system | solve | SET | none (`resultant` is a part) | none | not computed | - | no operation |
| D.10 | an equation and a candidate value | put it back: true or false | T | `symbolic.evaluate` | none (G1) | computed, unreachable | - | no reader |
| D.11 | an inequality in one unknown | solution set (intervals) | SET | none (real roots and Sturm counts are the parts) | none | not computed | - | no operation |
| D.12 | an expression on a domain | extremum, best bound (AM-GM, Cauchy) | S | none for continuous domains | none | not computed | - | no operation |

#### E. Algebra: polynomials (6 cells: 0 covered, 6 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| E.1 | a polynomial the text defined | value at a number | S | `algebra.poly_eval` | none (a function the text defined is refused) | computed, unreachable | yes | `p(x) = x^2-2` then `p(3)` -> none |
| E.2 | polynomials | division, remainder | M | `algebra.poly_divmod` | none | computed, unreachable | - | no reader |
| E.3 | a polynomial | Vieta sums, power sums of the roots | S | `algebra.vieta`, `power_sums` | none | computed, unreachable | yes | no reader |
| E.4 | polynomials | gcd, lcm, resultant | M | `poly_gcd`, `poly_lcm`, `resultant` | none | computed, unreachable | - | no reader |
| E.5 | points, a sequence | interpolating polynomial, finite differences | M | `interpolate`, `interpolate_eval`, `finite_differences` | none | computed, unreachable | - | no reader |
| E.6 | polynomials over F_p | arithmetic, roots, factors | M | `polymod_*` | none | computed, unreachable | - | no reader |

#### F. Algebra: functions (7 cells: 0 covered, 3 computed but unreachable, 4 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| F.1 | a function the text defined | value at a point | S | `symbolic.substitute`, `evaluate` | none | computed, unreachable | yes | `f(y) = 2y+1` then `f(3)` -> none |
| F.2 | functions | composition | M | `poly_compose`, `symbolic.substitute` | none | computed, unreachable | - | no reader |
| F.3 | a function | inverse | M | none | none | not computed | - | no operation |
| F.4 | a function | domain, range | SET | none | none | not computed | - | no operation |
| F.5 | a piecewise function | value at a point | S | none | none | not computed | - | no operation |
| F.6 | a function | zeros, intercepts | SET | `real_roots`, `symbolic.solve` | none | computed, unreachable | - | no reader |
| F.7 | a function | asymptotes, monotonicity, vertex, symmetry | S | none as one operation (`symbolic.limit`, `diff` are parts) | none | not computed | yes | `-\frac{-4}{2\cdot1}` -> 2 |

#### G. Sequences and series (7 cells: 2 covered, 5 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| G.1 | a finite sum or product in sigma / pi notation | value | S | exactexpr; `symbolic.sum_range` | `=` | covered | yes | `\sum_{k=0}^{9} 2^k` -> 1023; `\prod_{k=1}^{5} k` -> 120 |
| G.2 | an arithmetic or geometric sequence | n-th term, partial sum from its definition | S | `symbolic.sum_closed`, `algebra.recurrence_nth` | none | computed, unreachable | yes | `3+(20-1)\cdot4` -> 79 |
| G.3 | an infinite series | sum | S | `symbolic.sum_closed` (geometric, telescoping); `search.series_sum` (numeric) | none (an infinite bound is refused) | computed, unreachable | yes | `\sum_{k=0}^{\infty} (1/2)^k` -> none; `\frac{1}{1-\frac12}` -> 2 |
| G.4 | a sum with a symbolic bound | closed form | M | `symbolic.sum_closed` | none | computed, unreachable | - | no reader |
| G.5 | named sequences (Fibonacci, Lucas) | n-th term | S | `numbers.fibonacci`, `lucas` | `=` (plain call) | covered | - | `fibonacci(10)` -> 55; `F_{10}` -> none |
| G.6 | a linear recurrence | n-th term, closed form | S | `recurrence_nth`, `recurrence_closed_form` | none | computed, unreachable | - | no reader |
| G.7 | a list of terms | the rule (shortest recurrence) | M | `recurrence_guess` | none | computed, unreachable | - | no reader |

#### H. Counting (7 cells: 4 covered, 3 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| H.1 | binomial coefficient | value | S | `numbers.binomial` | `=` (`\binom`, `comb`; `C(n,k)` gated) | covered | yes | `\binom{10}{3}` -> 120; `{10 \choose 3}`, `_{10}C_3` -> none |
| H.2 | permutations | value | S | `numbers.falling_factorial` | `=` (`perm`, factorials; `P(n,k)` gated) | covered | yes | `\frac{10!}{7!}` -> 720; `P(10,3)` after "permutations" -> 720 |
| H.3 | multiset arrangements | multinomial | S | `numbers.multinomial` | `=` (as factorials) | covered | yes | `\frac{11!}{4!\,4!\,2!}` -> 34650 |
| H.4 | named numbers: Catalan, Stirling, Bell, derangements, partitions | value | S | `counting.catalan`, `derangements`, `numbers.stirling1/2`, `bell`, ... | `=` (plain call only) | covered | - | `catalan(5)+derangements(4)` -> 51; `C_5`, `S(5,2)`, `!5` -> none |
| H.5 | a count by a rule | stars and bars, inclusion-exclusion, surjections, compositions, necklaces, lattice paths | S | `counting.stars_and_bars`, `union_size`, `surjections`, `compositions_count`, `necklace_count`, `lattice_paths`, ... | none | computed, unreachable | yes | no reader |
| H.6 | a count of a stated condition | enumeration | S | `search.csp_count`, `counting.brute_count`, `predicate_histogram`, `sat_count` | none | computed, unreachable | - | no reader |
| H.7 | graphs and boards | spanning trees, matchings, colourings, tilings | S | `counting.spanning_trees`, `perfect_matchings`, `chromatic_polynomial`, `domino_tilings`, ... | none | computed, unreachable | - | no reader |

#### I. Probability (7 cells: 1 covered, 5 computed but unreachable, 1 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| I.1 | probabilities as numbers | arithmetic | S | Fraction | `=` | covered | yes | `\binom{5}{2}\cdot(0.3)^2\cdot(0.7)^3` -> 0.3087; with no `\cdot`: none |
| I.2 | an event written P(.) | value | S | none (needs the sample space) | none | not computed | - | `P(A \cap B)` -> none |
| I.3 | named distributions | pmf, cdf (binomial, geometric, hypergeometric, Poisson, normal) | S | `search.binomial_pmf/cdf`, `hypergeom_*`, `poisson_*`, `normal_cdf/ppf`, ... | none | computed, unreachable | yes | no reader |
| I.4 | a random variable given by a table | expectation, variance | S | `counting.dist_stats`, `search.mean` | none | computed, unreachable | yes | `E[X]` -> none; the weighted sum written -> read |
| I.5 | conditional probability | Bayes | S | `counting.bayes_posterior` | none | computed, unreachable | yes | no reader |
| I.6 | Markov chains, walks | absorption, stationary law, hitting time, ruin | S | `counting.markov_*`, `gamblers_ruin`, `walk_distribution` | none | computed, unreachable | - | no reader |
| I.7 | dice, birthdays, coupons, patterns | distributions and waiting times | S | `counting.dice_*`, `birthday_probability`, `coupon_collector*`, `expected_wait_pattern` | none | computed, unreachable | - | no reader |

#### J. Statistics (4 cells: 0 covered, 4 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| J.1 | a data list | mean | S | `search.mean` | none (`mean(...)` refused) | computed, unreachable | yes | `\frac{2+4+9}{3}` -> 5 |
| J.2 | a data list | median, mode, range, quartiles | S | `search.median`, `mode` (quartiles: none) | none | computed, unreachable | - | no reader |
| J.3 | a data list | variance, standard deviation | S | `search.variance`, `stdev` | none | computed, unreachable | yes | `\sqrt{\frac{9+1+...+16}{8}}` -> 2 |
| J.4 | paired data | regression, correlation, covariance | S | `search.linear_regression`, `correlation`, `covariance` | none | computed, unreachable | - | no reader |

#### K. Geometry: plane (8 cells: 0 covered, 7 computed but unreachable, 1 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| K.1 | a triangle or polygon | area, perimeter from its parts | S | `geometry.triangle_area`, `triangle_from_sides`, `polygon_perimeter` | none | computed, unreachable | yes | `\frac12\cdot6\cdot8` -> 24; Heron `\sqrt{9\cdot3\cdot4\cdot2}` -> `6\sqrt6` |
| K.2 | a right triangle | the missing side | S | `geometry.dist` | none | computed, unreachable | yes | `\sqrt{3^2+4^2}` -> 5 |
| K.3 | angles | angle sums, polygon angles | S | `geometry.regular_ngon_basic` (interior and central angles) | none | computed, unreachable | yes | `\frac{(8-2)\cdot180^\circ}{8}` -> 135 |
| K.4 | a circle | area, circumference, arc, sector | S | none as an operation (exactexpr computes the value with pi once written) | none | not computed | yes | `\frac{60}{360}\cdot\pi\cdot6^2` -> `6\pi`; `\pi r^2` -> none |
| K.5 | a triangle by its vertices or sides | centres, inradius, circumradius, angles | S | `incenter`, `circumcenter`, `orthocenter`, `inradius`, `circumradius`, `triangle_angles_numeric` | none | computed, unreachable | yes | no reader |
| K.6 | circles and lines | power of a point, tangent length, intersections | S | `power_of_point`, `tangent_length`, `circle_line_intersection`, `circle_circle_intersection` | none | computed, unreachable | yes | no reader |
| K.7 | regular polygons | side, diagonals, area, counts of figures | S | `regular_ngon_*` | none (removed from the stream: written from one question) | computed, unreachable | - | no reader |
| K.8 | lattice points | count in a polygon, circle, on a segment; Pick | S | `lattice_points_*`, `pick_area` | none | computed, unreachable | - | no reader |

#### L. Geometry: coordinate (7 cells: 0 covered, 6 computed but unreachable, 1 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| L.1 | two points | distance | S | `geometry.dist` | none (`d(P,Q)` refused) | computed, unreachable | yes | `\sqrt{(4-1)^2+(6-2)^2}` -> 5 |
| L.2 | two points | midpoint, slope | S | `geometry.midpoint` | none | computed, unreachable | yes | `((1+4)/2, (2+6)/2)` -> `(2.5, 4)`; `\frac{6-2}{4-1}` -> 4/3 |
| L.3 | points | the line through them, its equation | M | `geometry.line_through` | none | computed, unreachable | - | no reader |
| L.4 | lines, circles | intersection points | SET | `line_intersection`, `circle_line_intersection`, `segment_intersection` | none | computed, unreachable | - | no reader |
| L.5 | a polygon by its vertices | area (shoelace), centroid, convexity | S | `polygon_area`, `polygon_centroid`, `is_convex` | none | computed, unreachable | yes | the absolute sum written -> 6 |
| L.6 | a point and a line | distance, reflection, rotation | S | `dist_point_line`, `reflect_point_line`, `rotate_point_*` | none | computed, unreachable | yes | `\frac{\|3\cdot1+4\cdot2-5\|}{\sqrt{3^2+4^2}}` -> 1.2 |
| L.7 | a conic given by an equation | centre, radius, foci, axes | S | none | none | not computed | - | no operation |

#### M. Geometry: solid (3 cells: 0 covered, 1 computed but unreachable, 2 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| M.1 | a solid | volume, surface area without pi | S | none as an operation | none | not computed | yes | `\frac13\cdot9\cdot4` -> 12 |
| M.2 | a sphere, cylinder, cone | volume, surface area with pi | S | none as an operation (exactexpr computes the value with pi once written) | none | not computed | yes | `\frac43\pi\cdot3^3` -> `36\pi`; `\frac43\pi (3)^3` -> none |
| M.3 | points in space | volume, distances, planes, coplanarity | S | `tetrahedron_volume*`, `plane_through`, `dist_point_plane2`, `skew_lines_dist2`, `coplanar` | none | computed, unreachable | - | no reader |

#### N. Trigonometry (7 cells: 3 covered, 1 computed but unreachable, 3 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| N.1 | trig functions | exact value at a special angle | S | exactexpr (multiples of 15 and 36 degrees) | `=` | covered | yes | `\sin 30^\circ` -> 0.5; `\cos(\frac{\pi}{3})` -> 0.5; `\tan 135^\circ` -> -1 |
| N.2 | trig functions | value at another angle (decimal) | S | `symbolic.evaluate_numeric` | none | computed, unreachable | - | `\sin 20^\circ` before `=` or `\approx` -> none |
| N.3 | inverse trig functions | value | M | none (degrees or radians: two true forms) | none | not computed | - | `\arcsin(\frac12)` -> none |
| N.4 | a triangle with numbers | law of sines and cosines | S | exactexpr | `=` once substituted | covered | yes | `\sqrt{5^2+7^2-2\cdot5\cdot7\cos 60^\circ}` -> `\sqrt{39}` |
| N.5 | trig expressions | identity | T | none (`symbolic.equal` does not show trig identities) | none | not computed | - | `equal(tan x, sin x/cos x)` -> not covered |
| N.6 | a sum of trig values at non-special angles that comes out | exact value | S | none | none | not computed | - | `\cos 20^\circ + \cos 100^\circ + \cos 140^\circ` -> none |
| N.7 | angles | degrees and radians | S | exactexpr | `=` | covered | yes | `60\cdot\frac{\pi}{180}` -> `\frac{\pi}{3}` |

#### O. Vectors and matrices (8 cells: 1 covered, 6 computed but unreachable, 1 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| O.1 | vectors | dot product | S | `geometry.dot` | none (a tuple product is refused) | computed, unreachable | yes | `(1,2,3)\cdot(4,5,6)` -> none; `1\cdot4+2\cdot5+3\cdot6` -> 32 |
| O.2 | vectors | cross product | S | `geometry.cross` | none | computed, unreachable | - | `(1,0,0)\times(0,1,0)` -> none |
| O.3 | a vector | magnitude, unit vector | S | exactexpr (root of a sum) | none for `\\|v\\|` | computed, unreachable | yes | `\\|(1,2,2)\\|` -> none; `\sqrt{1^2+2^2+2^2}` -> 3 |
| O.4 | vectors | add, scale | S | none as an operation | none | not computed | - | `(1,2)+3(4,5)` -> none |
| O.5 | a square matrix | determinant | S | `algebra.mat_det` | `=` (`\det`, `vmatrix`) | covered | yes | `\det\begin{pmatrix}1&2\\3&4\end{pmatrix}` -> -2 |
| O.6 | matrices | product, power, inverse, transpose | S | `mat_mul`, `mat_pow`, `mat_inverse` | none | computed, unreachable | - | a pmatrix product -> none |
| O.7 | a matrix | eigenvalues, rank, null space, trace, char. polynomial | SET | `mat_eigen`, `mat_rank`, `mat_nullspace`, `mat_trace`, `mat_charpoly` | none | computed, unreachable | - | no reader |
| O.8 | a linear system in matrix form | solve, RREF | SET | `mat_solve`, `mat_rref` | none | computed, unreachable | - | no reader |

#### P. Complex numbers (5 cells: 0 covered, 1 computed but unreachable, 4 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| P.1 | complex numbers | + - x / | S | none (`symbolic` treats i as a symbol) | none | not computed | - | `(2+3i)(1-i)` -> none |
| P.2 | a complex number | modulus, conjugate, argument | S | none | none | not computed | yes | `\|3+4i\|` -> none; `\sqrt{3^2+4^2}` -> 5 |
| P.3 | the imaginary unit | powers of i | S | none | none | not computed | - | `i^{2023}` -> none |
| P.4 | complex numbers | polar form, De Moivre, roots of unity | M | none (`cyclotomic` is a part) | none | not computed | - | no operation |
| P.5 | a polynomial | complex roots | SET | `algebra.complex_roots` (decimal), `quadratic_roots` (exact) | none | computed, unreachable | - | no reader |

#### Q. Calculus (8 cells: 0 covered, 7 computed but unreachable, 1 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| Q.1 | a function | limit at a point or at infinity | S | `symbolic.limit` | none | computed, unreachable | - | `\lim_{x\to0}\frac{\sin x}{x}` -> none; backend -> 1 |
| Q.2 | a function | derivative (an expression) | M | `symbolic.diff`, `poly_derivative` | none | computed, unreachable | - | `\frac{d}{dx}(x^3)` -> none |
| Q.3 | a function | derivative at a point | S | `symbolic.diff` then `evaluate`; `search.derivative` (numeric) | none | computed, unreachable | - | `f'(2)` -> none |
| Q.4 | a function | antiderivative | M | `symbolic.integrate` (checked by differentiating back) | none | computed, unreachable | - | `\int x^2\,dx` -> none |
| Q.5 | a function on an interval | definite integral | S | `symbolic.integrate_definite`, `poly_integral`, `search.integrate` (numeric) | none | computed, unreachable | yes | `\int_0^1 x^2\,dx` -> none; backend -> 1/3 |
| Q.6 | a function | Taylor polynomial, series coefficients | M | `symbolic.taylor`, `series_coefficients` | none | computed, unreachable | - | no reader |
| Q.7 | a function on a domain | extremum by calculus | S | none as one operation | none | not computed | - | no operation |
| Q.8 | a differential equation | solve (an initial value problem, numeric) | S | `search.ode_ivp` | none | computed, unreachable | - | no reader |

#### R. Logic and sets (5 cells: 0 covered, 2 computed but unreachable, 3 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| R.1 | finite sets | union, intersection, difference, complement | SET | none | none | not computed | - | `\{1,2,3\}\cup\{3,4\}` -> none |
| R.2 | finite sets | cardinality, inclusion-exclusion | S | `counting.union_size` | none | computed, unreachable | yes | `\|A\cup B\|` -> none; `10+8-3` -> 15 |
| R.3 | an element and a set | membership (x in S) | T | none | none (no reader for `\in`) | not computed | - | no reader |
| R.4 | propositions | truth value, satisfiability, count of models | S | `search.sat_solve`, `sat_count` | none | computed, unreachable | - | no reader |
| R.5 | two statements | implication, equivalence | T | none | none (no reader for `\implies`) | not computed | - | no reader |

#### S. Units, rates, time (4 cells: 0 covered, 0 computed but unreachable, 4 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| S.1 | quantities with units | arithmetic | S | none (no unit algebra) | `=` refuses unit words (money `\$` is read) | not computed | yes | `60 \text{ km/h}\times2\text{ h}` -> none; `\$12.50\times4` -> 50 |
| S.2 | quantities with units | convert units | S | none | none | not computed | - | `3 \text{ km}` -> none |
| S.3 | rates, work, mixtures, interest | the value from the stated rule | S | none as an operation | none | not computed | yes | `1000(1.05)^{10}` -> 1628.894626777... |
| S.4 | clock and calendar times | add, difference, day of week | S | none (mod arithmetic exists) | none | not computed | - | `3:45 + 2:30` -> none |

#### T. Discrete optimisation and graphs (3 cells: 0 covered, 3 computed but unreachable, 0 not computed)

| Id | Object | Operation | Value | Backend | Reader today | Status | Read once written as numbers | Probe (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| T.1 | weighted graphs | shortest path, spanning tree, flow, assignment | S | `search.shortest_path`, `mst`, `max_flow`, `assignment` | none | computed, unreachable | - | no reader |
| T.2 | linear and integer programs | optimum | S | `search.lp_solve`, `ilp_solve`, `csp_optimize` | none | computed, unreachable | - | no reader |
| T.3 | coins, knapsacks, subset sums | count, optimum | S | `coin_change_count/min`, `knapsack`, `subset_sum` | none | computed, unreachable | - | no reader |
### Notation gaps inside covered cells

Each is a notation of a covered operation that the reader refused in the probe. The mathematics is computed already; only the reading is
missing. They are listed here, not counted as cells.

| Cell | Notation refused | Read instead |
|---|---|---|
| A.4, A.12, I.1 | brace-less fractions `\frac12`, `\frac58` | `\frac{1}{2}` |
| A.8 | a fraction as exponent `4^{\frac{3}{2}}` | `8^{2/3}` |
| A.21 | `\ln e^3`, `log2(32)`, `e^{\ln 5}` | `\log_2 32`, `\log_{10} 1000` |
| A.23 | `15% of 80` (the word "of") | `15\% \times 80` |
| A.26 | a LaTeX question `Compute $\frac34+\frac16$.` | a plain question |
| B.1 | `\text{lcm}(4,6)` | `\operatorname{lcm}(4,6)`, `lcm(4,6)` |
| B.4 | `d(360)` | `\tau(360)` where the text names the divisor count |
| H.1 | `{10 \choose 3}`, `_{10}C_3` | `\binom{10}{3}`, `comb(10,3)` |
| H.4, G.5 | `C_5`, `S(5,2)`, `!5`, `F_{10}` | `catalan(5)`, `fibonacci(10)` |
| C.6 | `\pi^2`, `\pi (5)^2`, `\frac43\pi (3)^3`; `\pi\cdot 5^2-\pi\cdot 3^2` with no spaces | `\pi \cdot 5^2`, the same difference with spaces |
| I.1 | a product of decimal powers with no sign `10 (0.3)^2` | the same with `\cdot` |
| every cell (MATH-500 style) | an aligned chain `&= ...`, whose left side is the line before | a chain on one line |

A mixed number (A.6) is refused on purpose: `2\frac13` also reads as a product, so no value is true under every reading. That refusal stays.

### Claims in the docs found false when run

| Where | Claim | What the code does on 2026-11-25 |
|---|---|---|
| `docs/compute.md`, "Inline bridge" (and the docstring of `tools/igc/exactexpr.py`) | "pi outside an angle, a root of a root, a cube root that does not come out ... is refused" | pi is read: `\pi \cdot 5^2` -> `25\pi`, `60\cdot\frac{\pi}{180}` -> `\frac{\pi}{3}` (exactexpr works in Q(sqrt)[pi, 1/pi]). Roots of roots denest: `\sqrt{3+2\sqrt2}` -> `1+\sqrt2`, `\sqrt{2+\sqrt3}` -> `\frac{\sqrt2+\sqrt6}{2}`. A cube root that does not come out gets a cut decimal: `\sqrt[3]{54}` -> `3.7797...` (as `docs/inject.md` says) |
| master plan C6 | `8/4 * 10^2` gives 1/50 | confirmed: the `=` reader puts `0.02`; `100000/12989 * 10^-5` -> `10000000000/12989`. In LaTeX, `\frac{8}{4} \cdot 10^2` -> 200 (right) |
| `docs/compute.md`, master plan C1 | 387 operations, 18 reachable from the text | both counts confirmed (`registry()` 387; `_CALLS`, `_GATED_OP` and `mat_det` name 18 distinct operations). But exactexpr reaches much more on its own code, outside the registry (roots, trig, logs, sums, products, powers mod m, factorials, binomials, base numerals, repeating decimals, pi), so the number of registry operations reached understates what the text reaches. This page counts reach per cell instead |
| `tools/igc/unified_detect.py` docstring | "the 6-module mathbackend with 382 operations" | 387 |

These need an errata row and a fix in the docs; that is outside this page's scope (one new document only) and is listed in "Order of work", W0.

## 3. The census on real text (a magnifying glass only)

**What was counted.** Every line with a relation: `=`, `\approx` / `≈`, `\equiv` / `≡`, an order relation (`<`, `>`, `\le`, `\ge`, `≤`,
`≥`), `\ne`, `\in`, `\implies` / `\Rightarrow` / `\iff`. Each relation was read the way the stream would read it, with the whole text before
it (the last 6,000 characters), by today's reader for that relation; there is no reader for the last four kinds. A line is put in one class
of the taxonomy by the first notation it holds, in a fixed order (calculus, vectors and matrices, complex, trigonometry, sets and logic,
counting, probability, statistics, sequences, number theory, geometry, coordinates, logs, units and percent, functions, polynomials and
equations, other symbols, plain numbers). When a reader returns nothing, the span between the previous relation and this one gives the
reason, in this order: an aligned chain (`&=`), a boxed answer, a lone number, calculus notation, set notation, a tuple / vector / matrix,
words, a name alone (a binding or a definition: `x`, `a_n`, `f(x)`, `AB`), a free symbol in an expression, the unit `i` alone, pi or a
function with no exact value there, an ellipsis, and last a closed number expression that a rule of the reader refused.

**Caveats.** The class and the reason are read from notation by keyword, so they are approximate: `i` used as an index lands in
"complex", a quote mark (`'n'`) in "calculus notation". The stored thinking already holds the values MIP steered, so its reads include
MIP's own puts. A read is not checked here for agreement with what was written next; the audit does that (`docs/compute.md`). MATH-500's
subjects contain no calculus. None of this may shape a rule.

### The stored thinking (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; `results/token-channel/{dev1,dev2,miss1}/{a,b}`)

144 answers: 124 arithmetic questions and 20 competition questions (MATH-500 level 5); thinking only, before `</think>`.

| Relation | All 144: total | read | 124 arithmetic: total | read | 20 competition: total | read |
|---|---|---|---|---|---|---|
| `=` | 51,443 | 26,114 (50.8 %) | 36,607 | 24,106 (65.9 %) | 14,836 | 2,008 (13.5 %) |
| `\approx` | 1,831 | 939 (51.3 %) | 965 | 826 | 866 | 113 |
| `\equiv` | 128 | 33 | 126 | 33 | 2 | 0 |
| `<`, `\le`, `>`, `\ge` | 1,243 | no reader | 69 | | 1,174 | |
| `\ne` | 523 | no reader | 33 | | 490 | |
| `\in` | 513 | no reader | 9 | | 504 | |
| `\implies`, `\iff` | 467 | no reader | 57 | | 410 | |

Why the `=` reader gave nothing (25,329 refusals):

| Reason | All | 124 arithmetic | 20 competition |
|---|---|---|---|
| a name alone: a binding or a definition (`q =`, `f(x) =`) | 10,150 | 5,099 | 5,051 |
| a free symbol in an expression | 8,609 | 2,476 | 6,133 |
| a lone number (nothing to compute) | 2,435 | 2,372 | 63 |
| a closed number expression a rule refused (echo, decomposition, long-division digit, the tail of a longer expression) | 1,139 | 962 | 177 |
| nothing before the relation | 851 | 789 | 62 |
| words | 743 | 539 | 204 |
| pi or a function with no exact value there (`\cot^{-1}(-1)`, `\sin(2.8)`) | 427 | 1 | 426 |
| a tuple, vector or matrix | 327 | 1 | 326 |
| the unit `i` with numbers | 305 | 0 | 305 |
| calculus notation (most in the arithmetic answers are quote marks) | 167 | 126 | 41 |
| set notation, an ellipsis, other | 176 | 136 | 40 |

By class, `=` read / total: arithmetic 22,572 / 27,481; other symbols 2,550 / 13,779; trigonometry 190 / 3,189; complex 14 / 2,219;
polynomials and equations 69 / 1,545; probability 56 / 568; sequences 146 / 483; number theory 270 / 458; geometry 10 / 433; vectors and
matrices 38 / 414; counting 153 / 352; units 29 / 89; coordinates 8 / 69; calculus 0 / 59; logs 3 / 46; functions 3 / 40.

**The `\approx` refusals.** Of 892, 472 have a closed left side with a root, pi, a log or a trig function (`\sqrt{989}`, `24\sqrt{17}`,
`\pi - 0.34`, `\ln(1.01)`, `\sin(2.8)`): the `\approx` reader is mathexpr only. Of the 472, exactexpr gives an exact interval for 276 (roots
and pi), `symbolic.evaluate_numeric` a value for 121 more after a plain rewrite, and 75 need inverse trig or degrees read (`\tan^{-1}(5.8)`,
`\sin(20^\circ)`). This is the largest single-valued class the census shows that code which exists can already compute.

### MATH-500 reference solutions (human-written, 500 problems; read only, nothing copied)

| Subject | Solutions | `=` | read | share |
|---|---|---|---|---|
| Prealgebra | 82 | 254 | 104 | 40.9 % |
| Algebra | 124 | 735 | 160 | 21.8 % |
| Number Theory | 62 | 184 | 98 | 53.3 % |
| Counting & Probability | 38 | 104 | 56 | 53.8 % |
| Geometry | 41 | 368 | 56 | 15.2 % |
| Intermediate Algebra | 97 | 992 | 74 | 7.5 % |
| Precalculus | 56 | 513 | 25 | 4.9 % |
| **All** | **500** | **3,150** | **573** | **18.2 %** |

Refusals of `=` (2,577): a free symbol 1,012; a name alone 850; an aligned chain (`&=`) 240; words 161; a tuple, vector or matrix 102; a
lone number 77; a closed number expression refused by a rule 71 (brace-less `\frac12`, mixed numbers, `\cancel`, `{6 \choose 2}`, products of
trig values that only come out together); pi or a function with no exact value 31 (`\cos 20^\circ + \cos 100^\circ + \cos 140^\circ`, `\log_2 5 \cdot \log_5 8`);
the unit `i` 12; other 21. Other relations: 327 order relations, 78 `\equiv` (7 read), 69 `\implies`, 16 `\ne`, 13 `\in`, 8 `\approx` (1 read).

By class, `=` read / total: other symbols 69 / 565; polynomials and equations 32 / 431; trigonometry 33 / 314; number theory 93 / 266;
geometry 76 / 240; coordinates 28 / 237; arithmetic 70 / 227; functions 31 / 173; complex 9 / 134; sequences 13 / 132; units and percent
35 / 124; vectors and matrices 3 / 104; counting 47 / 97; probability 14 / 35; statistics 15 / 28; logs 4 / 20; sets 1 / 17.

**What the census says, and only that.** Where the text is closed numbers, MIP reads it (two thirds of `=` in arithmetic thinking, half
in human solutions of the subjects that are mostly numbers). Where the mathematics is about objects other than numbers, the left of `=` is
a symbol or a name in three of four cases, and there the question is not reading but what software can know: a value bound earlier
(the binding table, D3), an identity (true for all values), an equation's solution set, or a step's equivalence. The relations other than
`=` (order relations, `
e`, `in`, `implies`: 2,746 in the thinking, 425 in the solutions) have no reader at all.

## 4. For each uncovered class, the mechanism that could cover it

Every mechanism below is stated in mathematics: what software can know exactly, and what MIP would do with it. Three kinds of act:

- **steer**: the result is single-valued (one number, or one canonical tuple); MIP steers the tokens that spell it in the thinking, as
  today.
- **check**: the line is a claim (an identity, a relation, a step); software finds it true, false or unknown, and acts only on "false"
  under every reading, by the 2026-11-25 rule: step back to the false line and steer the value that is wrong (D2). A many-formed result is
  only ever checked.
- **verify by its own program**: software writes and runs its own check (roots put back, an identity at random points, a claim on small
  cases); no model code runs (G1).

The common gate, for every mechanism: (1) cases generated per object x operation x notation from the notation's grammar, with the
MathBackend as the oracle (T8), every case right or refused; (2) a replay on stored text (`tools/igc/sim_replay.py`): zero misreads, every
act read by hand, none on a line the model only tried (`?`, "if", "maybe"), `vllm_refused` 0; (3) a fork test at the act (the same prefix,
with and without, sampled); (4) a frozen set, measured once.

| # | Mechanism | Cells | What software knows exactly | Act |
|---|---|---|---|---|
| M1 | The decimal of an irrational closed expression | A.17, N.2, A.22 | the value as an interval, to any digits (exactexpr's Q(sqrt)[pi] interval; `evaluate_numeric` for logs and trig) | steer after `\approx` |
| M2 | Notation widening inside covered cells | the gaps table above; C.7 (`\ln e^k`, `e^{\ln a}`) | the same values as today | steer |
| M3 | Closed relations other than `=` | A.18, B.17, R.3, the `\equiv` claims | truth of `a < b`, `a \ne b`, `a \equiv b \pmod m`, `x \in [p, q]`, `N = d x q + r` | check |
| M4 | Named operations on explicit numbers and written objects | A.15, A.19, A.25, B.2, B.3, B.10, B.11, B.13-B.16, D.4, E.3, E.5, E.6, G.2, G.6, G.7, J.1-J.4, K.1-K.3, K.5-K.8, L.1, L.2, L.4-L.6, M.3, O.1-O.3, O.6-O.8, Q.8, R.2 | the value of `mean(2,4,9)`, `d((1,2),(4,6))`, `(1,2,3)\cdot(4,5,6)`, a matrix product, the digit sum of 1024, 1/7 as `0.\overline{142857}` | steer (S); check a factorisation claim (M) |
| M5 | Gaussian numbers: exact complex arithmetic | P.1-P.3, part of P.4, P.5 | `(2+3i)(1-i) = 5+i`, `\|3+4i\| = 5`, `i^{2023} = -i` in Q(sqrt)(i) | steer, canonical `a+bi` |
| M6 | Calculus with a bound variable | Q.1, Q.3, Q.5, G.3 | the number a closed limit, definite integral, infinite sum or derivative at a point equals | steer the exact value when it is in the field, else after `\approx` |
| M7 | Solution sets | B.8, B.9, B.12, D.1, D.3, D.5, D.6, D.8, D.10, F.6, P.5 | the set of solutions (`symbolic.solve` checks each by substitution) | verify: put the model's roots back; steer a unique solution |
| M8 | Identities and equivalent steps | C.1-C.3, C.5, E.2, E.4, F.2, G.4, L.3, Q.2, Q.4, Q.6 | whether `A = B` holds for every value; whether two equations have the same solution set | check, verify at random points |
| M9 | Values bound in the text | C.4, E.1, F.1 | the value of an expression once each symbol has the one value the text bound | check first; steer only after a measured gate |
| M10 | New operations in the backend | D.7, D.9, D.11, D.12, F.3-F.5, F.7, I.2, K.4, L.7, M.1, M.2, N.3, N.5, N.6, O.4, P.1-P.4, Q.7, R.1, R.5, S.1-S.4 | per operation, below | per operation |
| M11 | Objects the model states in words, tables or code-like lists | H.5-H.7, I.3-I.7, R.4, T.1-T.3 | a count, probability or optimum of a finite object once the object is written out formally (a constraint list, an edge list, a distribution with its parameters) | verify by its own program (an independent count, small cases); steer only a named distribution with written parameters |

**M1. The decimal of an irrational closed expression.** *Mathematics:* a closed expression with roots, pi, logs or trig at a numeric
argument has one real value; an interval of width 10^-30 fixes its first 10 significant digits unless the value sits on a rounding edge,
where none is put. A 10-significant-digit decimal after `\approx` is true under every reading of `\approx`, the rule `--approx-put` already
follows. *Recognise:* the closed expression before `\approx` that exactexpr reads, plus inverse trig and decimal degrees. *Refuse:* a free
symbol; a value whose digits do not settle; an expression the model only tried. *Risks:* the model may mean a cruder estimate
(`\approx 34000`): still true. Radians or degrees: the degree sign or a text in degrees decides, as for exact trig today; with neither, a
decimal angle is radians. *Gate:* generated cases against `evaluate_numeric` at 40 digits; the replay on the 472 refusals counted above.

**M2. Notation widening.** *Mathematics:* each gap is a notation of an operation already computed; the reading must be the one notation
fixes (brace-less `\frac12` is 1/2; `{n \choose k}` and `_nC_k` are the binomial; `\ln e^k = k`; `\text{lcm}` is lcm). *Refuse:* `C_5` and
`S(5,2)` unless the text names the Catalan or Stirling numbers (the same gate as `C(n,k)` today: a letter with an index names other things);
`!5` only at the start of a term; an aligned chain only when the previous line ends with a right side and this line starts with `&=`.
*Risks:* the chain reading takes the previous line's right side as this line's left: a wrong join puts a wrong value. *Gate:* generated
cases per notation; the replay must show 0 changed values on every stored put that was already read.

**M3. Closed relations other than `=`.** *Mathematics:* for closed numbers a and b, `a < b`, `a \le b`, `a \ne b` are decided exactly; `a
\equiv b \pmod m` by m dividing a - b; `N = d x q + r` with `0 \le r < d` has one right (q, r); `x \in [p, q]` by two comparisons. *Act:* check
only; a relation has no value to steer, and a false one goes to D2 (step back and steer the number that is wrong, only on the forms D8
defines). *Recognise:* both sides closed; the modulus named once on the line or nearby (the `\equiv` reader's rule). *Refuse:* a side with a
symbol; a hypothesis (`if`, `suppose`, `?`); a chain `a < b < c` read pairwise. *Risks:* D1 showed that a false line is often only tried, so the
verdict needs "asserted". *Gate:* D1's replay extended to these relations: count false, read each, before any act.

**M4. Named operations on explicit numbers.** *Mathematics:* the mean, median, variance of a written list; the distance and midpoint of
written points; dot and cross products of written tuples; a matrix product, power or inverse of written matrices; the digit sum of a
written integer; the decimal expansion of a fraction with its repetend (I2); a number in base b. All are single-valued; a factorisation is
many-formed in order, so `360 = 2^3 \cdot 3^2 \cdot 5` is checked (the product is N and each factor is prime). *Recognise:* the operation's
notation with every argument a closed number. *Refuse:* a name alone (`\bar{x}` without the list on the line), points named by letters whose
coordinates are elsewhere (that is M9), a tuple that may be an interval (`(1, 2)` after "interval" or with `\in`). *Risks:* `(1,2,3)\cdot(4,5,6)`
is the dot product only between vectors; a tuple written as a point and multiplied is rare but the reader must see two tuples. *Gate:* the
common gate; the census mass is small (vectors and matrices 414 `=` in 20 answers), so generated cases carry most of the proof.

**M5. Gaussian numbers.** *Mathematics:* Q(sqrt 2, sqrt 3, ...)(i) is a field; every closed expression in it has one canonical form
`a + bi` with a, b in the real field, so it can be steered. `|a+bi| = sqrt(a^2+b^2)`, `\bar z`, powers of i by n mod 4. *Recognise:* `i` as a
number only where the text has made i the imaginary unit (`i^2 = -1`, "complex", "imaginary", `a + bi` with numbers). *Refuse:* `i` as an
index (`\sum_{i=1}`, `\prod_{i}`, `x_i`), `i` bound to a value. *Risks:* the census shows `\prod_{i` and `\sum_{i` lines in the same answers as
complex arithmetic; the gate on the index use is the whole risk. *Gate:* generated cases against `complex` with Fraction parts; the replay
counts every `i` read as a number and reads each.

**M6. Calculus with a bound variable.** *Mathematics:* in `\int_a^b f(x)\,dx`, `\lim_{x\to a} f(x)`, `\sum_{k=0}^{\infty} t_k` and `f'(a)`
with f written out, the variable is bound by the operator, not free: the expression is closed, and its value is one number. The backend
computes it (`integrate_definite`, `limit`, `sum_closed`, `diff` then `evaluate`). *Act:* steer the exact value when it lies in exactexpr's
field (`\frac13`, `\frac{\pi}{4}`); a value outside it (`\ln 2`, `e`) is steered only as a decimal after `\approx`, and after `=` only checked,
since its spelling is a choice. *Recognise:* the operator's scope (the integrand up to `dx`, the limit's argument). *Refuse:* `f` defined by
the text unless M9 holds; an improper integral that diverges; a limit that does not exist (the backend says so: nothing is put).
*Risks:* there is almost no calculus in the stored text (59 `=` in 20 answers; MATH-500 has none), so the proof rests on generated cases.
*Gate:* generated cases with the backend's own check (an antiderivative is differentiated back); then a set with calculus, drawn fresh.

**M7. Solution sets.** *Mathematics:* a polynomial, radical, rational, absolute-value or exponential equation in one unknown has a finite
set of real solutions that the backend finds exactly (each checked by substitution); a linear system has a unique solution, a line of
them, or none; a linear congruence has one class mod m/g. *Act:* verify: when the model writes `x = v`, put v back into the equation
(exact); a value that does not satisfy it is false under every reading. Steer only a unique solution (a linear equation, a system with a
unique solution, a congruence's class); a set is never steered as a whole, since the order and the form of the list are the model's.
*Recognise:* the equation is on the same line or the last lines, in one unknown, closed otherwise. *Refuse:* a root the model writes as one
of several (`x = 2` or `x = 3`): check each, never complete the list. *Risks:* an extraneous root the model has not yet discarded is not
a slip; the check reports "not a solution", and the act waits for D2's form. *Gate:* generated equations per family; the replay counts
`x =` lines after an equation in the competition answers.

**M8. Identities and equivalent steps.** *Mathematics:* two polynomial or rational expressions are equal as functions exactly when their
canonical forms agree (`symbolic.equal`); for other expressions, a difference at a random rational point proves "not an identity", and
agreement at many points is evidence, not proof. A step between two equations is equivalent when their solution sets agree. *Act:* check
only; a many-formed result is never steered (the 207 differences measured out of sample, `AGENTS.md`). *Recognise:* a chain of rewriting
(`expr = expr = expr`) in which no side is a single name. *Refuse:* an equation being solved (`x^2 - 5x + 6 = 0` is a condition, not an
identity); a definition (`f(x) = ...`); a line with a bound value in play. *Risks:* this is the hardest reading: the same `=` is an identity,
a condition or a definition, and only the reasoning says which. "False" is acted on only when the line is a rewriting chain started from an
earlier expression. *Gate:* C2 (a work budget for `canon`) first; generated identities with one planted slip; the replay counts verdicts by
kind and reads every "false".

**M9. Values bound in the text.** *Mathematics:* once the text binds each symbol of an expression to one value (`x = 3`, `f(y) = 2y + 1`),
the expression has one value. *Act:* check first (D3); steering a value here was measured and is not built for substitution on the same
line; a value for `f(3)` after a definition is a different case, and whether it may be steered is a developer decision after a replay.
*Refuse:* a symbol bound twice, a binding inside a case (`if x = 3`), a function redefined or defined by pieces (the 114 that differed in
`docs/compute.md` include functions the text had redefined). *Gate:* the replay counts agreements with what the model wrote next, in and
out of sample, as for every new put form.

**M4, the rest of its cells.** The same act covers an operation the backend has whose arguments the model writes out: the discriminant or
Vieta sums of a polynomial whose coefficients are on the line, a linear recurrence with its terms, a regression of a written table, the
area of a triangle from written sides or vertices, a Pell equation with its number, the eigenvalues of a written matrix. The reading is the
whole work: the object must be on the line, complete, in a notation the generator covers.

**M11. Objects the model states in words, tables or lists.** *Mathematics:* a count of arrangements under stated conditions, a
probability over a finite sample space, a shortest path, an optimum of a small program: each is one number once the object is fixed, and
the backend computes it (`csp_count`, `markov_*`, `shortest_path`, `lp_solve`). *What is not software's:* turning the words into the object
is the model's reading (section 6). *Act:* when the model writes the object formally (a list of constraints, an edge list,
`X \sim \text{Bin}(5, 0.3)`), software counts it by its own program and checks the model's number; a named distribution with written parameters is
single-valued and can be steered. *Refuse:* any object software would have to infer from the story. *Risks:* a count of the wrong object is
computed right; the check says only that the count of what was written is right. *Gate:* the common gate, with small cases enumerated as the
oracle.

**M10. New operations in the backend.** Not computed today; each is mathematics with an exact answer:

| Cell | Operation | Exact answer | Kind |
|---|---|---|---|
| D.11 | solution set of a polynomial or rational inequality | union of intervals between the real roots, signs from Sturm counts (`isolate_real_roots` exists) | SET: check membership, verify the endpoints |
| D.7, N.3, N.5, N.6 | trig equations, inverse trig values, trig identities, sums like `\cos 20^\circ + \cos 100^\circ + \cos 140^\circ` | angles as rational multiples of pi; identities by rewriting in `e^{ix}` (a rational function in one variable) | M and S: check; steer a principal value only where the question fixes degrees or radians |
| D.9 | nonlinear systems | resultants eliminate one unknown (exists), then roots | SET: verify |
| D.12, Q.7, F.7 | extremum, vertex, monotonicity | critical points are real roots of the derivative (polynomials and rational functions exact) | S: steer the extreme value; check a claimed bound |
| F.3, F.4, F.5 | inverse, domain and range, piecewise value | exact for rational functions and pieces with closed conditions | M / SET / S |
| I.2 | P(event) | only when the sample space is a finite list the text wrote; otherwise it is the model's reading | S: rarely reachable |
| K.4, M.1, M.2 | area and volume formulas of named figures | the formula is mathematics; the value is arithmetic already read once written | S: low value, the arithmetic is covered |
| L.7 | centre, radius, foci from a conic's equation | completing the square, exact | S |
| O.4, R.1 | vector add and scale; set union, intersection, difference | componentwise; set algebra on finite rosters | S, SET (check) |
| P.1-P.4 | complex arithmetic, polar form | see M5 | S / M |
| S.1, S.2 | quantities with units | a table of units and exact conversion factors; dimensions checked | S: steer value and unit together, decision needed |
| S.3, S.4 | rates, interest, time and calendar | the stated rule; times mod 60 and 24, weekdays mod 7 | S |
| R.5 | implication | decidable only when both sides are closed relations | T: check |

## 5. Order of work

Ordered by how much mathematics each step opens, what it depends on, and what is cheapest to prove or disprove first. **[decide]** marks a
step that needs the developer's decision before it is built.

| Step | What | Why here | Depends on |
|---|---|---|---|
| W0 | Fix C6 (refuse `a/b x 10^k` where the readings differ) and replay every stored put; correct `docs/compute.md` and the exactexpr docstring (pi and denesting are read), with an errata row | a known wrong value in the reader every later step leans on; cheapest | nothing |
| W1 | Commit the probe and the census as scripts; turn the 158 cells into the case generator T8 (object x operation x notation, the backend as oracle), and report coverage per cell in every run | every gate below starts with generated cases; the matrix becomes a test that cannot drift | W0 |
| W2 | M1: the decimal of an irrational closed expression after `\approx` | single-valued, true under every reading, the rule exists (`--approx-put`), 472 refusals in the stored thinking, 397 computable by code that exists; cheapest to prove or disprove with a replay | W1 |
| W3 | M2: notation gaps inside covered cells, the aligned chain last | opens values already computed; each gap is small; the chain is the one with a real misread risk | W1 |
| W4 | M3: closed relations other than `=`, as checks, joined to D1 / D8 / D2 | 2,746 relations in the thinking and 425 in the solutions have no reader; check-only, so the risk is in the act, which D2 already gates | D1's "asserted", D8 |
| W5 | M4: named operations on explicit numbers (mean, distance, dot and cross, matrix product, digit sum, base b, the repetend I2) | 43 cells the backend computes; arguments are numbers or written objects, so the reading is closed | W1 |
| W6 | M5: Gaussian numbers **[decide: when `i` is the imaginary unit]** | 5 cells, 2,219 `=` in the complex class of 20 competition answers (the class is approximate); the gate on `i` as an index is the whole risk | W1 |
| W7 | M6: calculus with a bound variable | 7 cells the backend computes; no stored text to replay, so it needs a fresh set with calculus | W1, a set with calculus |
| W8 | M7: solution sets, verified by putting roots back (G1) **[decide: steer a unique solution, or check only]** | 10 cells; the check is exact and needs no reading of the model's method | W4's act rule |
| W9 | M8: identities and equivalent steps, check only | the largest mass in human solutions (free symbols 1,012 of 2,577 refusals) but the hardest reading; needs C2's work budget | C2, W4 |
| W10 | M9: values bound in the text **[decide: steer `f(3)` after a definition, or check only]** | a name alone is 10,150 refusals in the thinking and 850 in the solutions; measured once out of sample before any put | D3, W1 |
| W11 | M10: new backend operations, in this order: inequalities (D.11), extremum of polynomials (D.12, Q.7), conics (L.7), set algebra (R.1), times and calendars (S.4), trig identities and equations (N.5, D.7), units **[decide: a value with its unit]** | each opens one family; inequalities first, as the parts exist and order relations are the largest relation without a reader | W1, W4 |
| W12 | M11: objects written out formally, verified by software's own count | needs the model to write the object, so its reach is uncertain; G1's program is the same | G1, W1 |
| W13 | C1 (master plan): what the uncovered cells would have computed in the wrong answers of MATH-500 | says which cells matter for answers, not only for lines; can run beside W2-W5 on the CPU | W1 |

## 6. What this approach cannot cover

MIP computes values and checks claims that software can decide exactly. It does not reason, and these stay the model's:

- **The choice of method.** Which identity to use, which substitution, which case to split on, whether to count directly or by the
  complement. Software can check every step of a method; it cannot pick it.
- **The reading of a word problem.** Which quantity is asked, which numbers belong together, what "at least" or "each" binds, what a unit
  means in the story. The question reader reads only a question that states one computation; everything else is a model's reading.
- **A proof.** "For all n", "there exists", "is minimal", "is irrational": software can test a claim on small cases or random points and find
  a counterexample, which is a true and useful fact, but agreement on cases is not a proof, and MIP never presents it as one.
- **What the answer's form should be.** Whether the question wants a fraction, a decimal, a mixed number or degrees is read from the
  question (I1), not computed.
- **A figure.** Where a point lies, which angles are equal, what a diagram shows: once the model writes coordinates or lengths, software
  computes; the configuration itself is the model's.
- **A value whose spelling is a choice.** A many-formed result (an expanded polynomial, an antiderivative, a list of roots in some order)
  is never steered, only checked; a value outside the exact field is steered only as a decimal after `\approx`.

What this page leaves out: the D-items of the master plan (the checker of `=` lines) are the operational side of M3 and M8 and are not
repeated; the loop work (L) is not about coverage.

---

## ภาษาไทย

**MIP Math: MIP ครอบคลุมคณิตศาสตร์แค่ไหน และแผนสำหรับส่วนที่เหลือ**

เขียนเมื่อ 2026-11-25 ตามเป้าหมายของผู้พัฒนาในวันนั้น: **ครอบคลุมคณิตศาสตร์ทุกรูปแบบ** โดยยึดคณิตศาสตร์เป็นหลัก ไม่ยึดชุดทดสอบหรือโมเดล
หน้านี้วัดว่า MIP อยู่ตรงไหนเมื่อเทียบกับคณิตศาสตร์ระดับโรงเรียนถึงต้นมหาวิทยาลัย และเรียงลำดับงานสำหรับส่วนที่ยังไม่ครอบคลุม
หน้านี้เป็นแผน ยังไม่มีอะไรในนี้ถูกสร้าง และห้ามเขียนกฎจากการสำรวจด้านล่าง (`AGENTS.md`, "Fix the case the structure allows, never the
test set") แผนแม่บท ([2026-11-25-math-master-plan.md](2026-11-25-math-master-plan.md)) ยังเป็นรายการเดียวของงานที่เปิดอยู่ หน้านี้คือแผนย่อยที่
รายการ C1, D1-D3, G1, I1-I3 และ T8 ของแผนแม่บทจะชี้มาเมื่อผู้พัฒนารับแผนนี้

### สรุปสั้น

- **ตาราง:** 158 ช่องของ วัตถุ x การดำเนินการ ใน 20 สาขา **ครอบคลุม 37 ช่อง** (อ่านการดำเนินการในสัญกรณ์ของมันเองและคำนวณได้วันนี้)
  **คำนวณได้แต่เข้าไม่ถึง 92 ช่อง** (MathBackend หรือ exactexpr คำนวณได้ แต่ไม่มีตัวอ่านใดในข้อความของโมเดลไปถึง) **ยังคำนวณไม่ได้ 29 ช่อง**
  ใน 35 จาก 121 ช่องที่ไม่ครอบคลุม ขั้นนั้นยังถูกอ่านได้เมื่อโมเดลเขียนเป็นนิพจน์จำนวนปิดแล้ว (`\sqrt{(4-1)^2+(6-2)^2}`, `\frac{2+4+9}{3}`)
  คือ MIP คำนวณเลขคณิตของสูตร ไม่ได้คำนวณการดำเนินการบนวัตถุ
- **ทุกช่องที่ครอบคลุมมีค่าเดียว** ใน 121 ช่องที่เหลือ 76 ช่องมีค่าเดียว (steer ได้) 18 ช่องมีหลายรูป (นิพจน์ที่เขียนได้ถูกหลายแบบ: ตรวจได้อย่างเดียว)
  19 ช่องเป็นเซตของค่า 8 ช่องเป็นค่าความจริง
- **การสำรวจ** (แว่นขยาย ไม่ใช่แหล่งของกฎ): ในความคิดที่เก็บไว้ 144 คำตอบ (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) ตัวอ่านวันนี้ให้ค่าที่
  26,114 จาก 51,443 `=` (65.9 % ใน 124 คำตอบเลขคณิต 13.5 % ใน 20 คำตอบโจทย์แข่งขัน) และ 939 จาก 1,831 `\approx` ส่วนความสัมพันธ์อันดับ
  `\ne` `\in` และ `\implies` 2,746 แห่งไม่มีตัวอ่านเลย ในเฉลยที่มนุษย์เขียนของ MATH-500 500 ข้อ อ่านได้ 573 จาก 3,150 `=` (18.2 %) ตั้งแต่ 4.9 %
  ใน Precalculus ถึง 53.8 % ใน Counting & Probability การปฏิเสธส่วนใหญ่คือมีตัวแปรอิสระ (1,012) หรือเป็นชื่อที่กำลังถูกผูกค่า (850) และ 240 แห่ง
  เป็นสายสมการจัดแนว (`&=`) ที่ด้านซ้ายอยู่บรรทัดก่อน
- **สิ่งที่พบว่าไม่จริงเมื่อลองรัน:** เอกสารบอกว่า pi นอกมุมและรากซ้อนถูกปฏิเสธ แต่วันนี้อ่านได้ทั้งคู่ (`\pi \cdot 5^2` -> `25\pi`,
  `\sqrt{3+2\sqrt2}` -> `1+\sqrt2`) บั๊ก C6 มีจริง (`8/4 * 10^2` -> 0.02) ส่วน "18 การดำเนินการที่ข้อความเข้าถึง" นับเฉพาะการเรียก registry แต่
  exactexpr เข้าถึงได้มากกว่านั้นด้วยโค้ดของมันเอง (ราก ตรีโกณค่าแม่นตรง ลอการิทึม ผลบวก กำลังมอดุโล เลขฐาน) หน้านี้จึงนับการเข้าถึงต่อช่อง
- **ขั้นแรก:** แก้ C6; เปลี่ยนตารางนี้เป็นตัวสร้างกรณีทดสอบ (T8); แล้วค่าทศนิยมของนิพจน์ปิดค่าอตรรกยะหลัง `\approx` (ถูกปฏิเสธ 472 แห่งในความคิด
  ที่เก็บไว้ อย่างน้อย 397 แห่งคำนวณได้ด้วยโค้ดที่มีอยู่แล้ว); แล้วช่องโหว่ของสัญกรณ์ภายในช่องที่ครอบคลุม; แล้วตัวตรวจความสัมพันธ์ปิดอื่นนอกจาก `=`

### หน้านี้ทำอย่างไร

- **อนุกรมวิธาน** (ส่วนที่ 1) เขียนจากคณิตศาสตร์: สาขาที่โจทย์ระดับโรงเรียนถึงต้นมหาวิทยาลัยอาจเกี่ยวข้อง แต่ละสาขาแยกเป็นวัตถุ การดำเนินการ
  และสัญกรณ์ ไม่ได้ใช้โมดูลหรือถ้อยคำของชุดทดสอบใดในการเลือกช่อง
- **ตาราง** (ส่วนที่ 2): แต่ละช่องเรียกการดำเนินการของ backend หนึ่งครั้งกับอินพุตเล็ก ๆ (ยืนยันว่าคำนวณได้) แล้วเรียกตัวอ่านกับสตริงตัวอย่าง
  2-4 สตริงในสัญกรณ์ธรรมดา LaTeX และ Unicode ถ้าใช้ได้ สตริงจบตรงที่ความสัมพันธ์จะถูกเขียน ตัวอ่านที่ใช้: ตัวอ่าน `=` ของ General Style พร้อม
  MathBackend (`tir4b.inline_found(before, use_mathbackend=True)` ฟังก์ชันที่ `Rollout.put_value` เรียก) ตัวอ่าน `\approx`
  (`approx_put.approx_found`) ตัวอ่าน `\equiv` (`relation_put.equiv_value`) และตัวอ่านโจทย์ (`question_read.read`) ผลที่แต่ละตัวคืนอยู่ในคอลัมน์
  "ผลทดลอง" คำว่า "none" หมายถึงตัวอ่านไม่คืนอะไร รันเมื่อ 2026-11-25 บน branch `cuda-mathbackend` ที่ `741301f` ใช้ CPU อย่างเดียว
- **คำสถานะ** *ครอบคลุม*: การดำเนินการในสัญกรณ์ของมันเอง (`\binom{10}{3}`, `\gcd(84,126)`, `\sin 30^\circ`, `\sum_{k=0}^{9}`) ถูกอ่านและค่าถูก
  *คำนวณได้ แต่ข้อความเข้าไม่ถึง*: การดำเนินการใน registry หรือ exactexpr คำนวณได้ แต่ไม่มีตัวอ่านรับมันจากข้อความ *ยังคำนวณไม่ได้*: ไม่มีทั้งสองอย่าง
  ช่องที่ครอบคลุมอาจยังมีสัญกรณ์ที่ตัวอ่านปฏิเสธ ซึ่งระบุไว้ในคอลัมน์ผลทดลองและรวมไว้ใน "ช่องโหว่ของสัญกรณ์ภายในช่องที่ครอบคลุม"
- **รหัส** ช่องเขียนเป็น A.1 ถึง T.3; M1 ถึง M11 คือกลไกในส่วนที่ 4 และ W0 ถึง W13 คือขั้นในส่วนที่ 5 รหัสที่ไม่มีจุด (C6, D1, D8, G1,
  I2, T8) คือรายการของแผนแม่บท
- **ชนิดของค่า** S: ค่าเดียว จึง steer ได้ (จำนวนหนึ่งจำนวน หรือ tuple รูปมาตรฐานหนึ่งตัว) M: หลายรูป (พหุนามที่กระจายแล้ว รายการตัวประกอบ
  ปฏิยานุพันธ์) จึงตรวจได้อย่างเดียว SET: เซตของค่า (ราก คำตอบ) T: ค่าความจริง (ข้อกล่าวอ้าง)
- **การสำรวจ** (ส่วนที่ 3) รันด้วยสคริปต์ใน scratchpad ของ session ไม่ได้ commit (งานนี้เพิ่มไฟล์เดียวคือหน้านี้) กฎของสคริปต์ระบุไว้ในส่วนที่ 3
  เพื่อรันซ้ำได้ และการ commit สคริปต์คือขั้น W1 ด้านล่าง

### 1. อนุกรมวิธาน: สาขา วัตถุ การดำเนินการ สัญกรณ์

| สาขา | วัตถุ | การดำเนินการ | สัญกรณ์ที่ต้องอ่าน |
|---|---|---|---|
| A. เลขคณิตและรูปแบบของจำนวน | จำนวนเต็ม เศษส่วน ทศนิยม จำนวนคละ เลขยกกำลัง ราก รากซ้อน ค่าสัมบูรณ์ ฟังก์ชันพื้นและเพดาน สัญกรณ์วิทยาศาสตร์ ทศนิยมซ้ำ ร้อยละ เลขฐาน b แฟกทอเรียล ลอการิทึม | บวก ลบ คูณ หาร ผลหารและเศษ ทำให้อย่างง่าย ทำส่วนเป็นตรรกยะ ถอดรากซ้อน แปลงรูป ปัดเศษ เปรียบเทียบ ประมาณค่า | `17 x 23`, `17 \times 23`, `17·23`, `\frac{a}{b}`, `\dfrac`, `\frac12` แบบไม่มีวงเล็บปีกกา, `a/b`, `2\frac13`, `2^{10}`, `8^{2/3}`, `\sqrt{72}`, `\sqrt[3]{54}`, `√72`, `\lfloor\rfloor`, `\|x\|`, `3\times10^{4}`, `3e4`, `0.\overline{3}`, `15\%`, `1011_2`, `5!`, `7!!`, `\log_2 32`, `\ln`, `\approx` |
| B. ทฤษฎีจำนวน | จำนวนเต็ม เศษเหลือ สมภาคและระบบสมภาค จำนวนเฉพาะ ตัวหาร หลัก สมการไดโอแฟนไทน์ รูปแบบกำลังสอง เศษส่วนต่อเนื่อง | ห.ร.ม. ค.ร.น. แยกตัวประกอบ ทดสอบจำนวนเฉพาะ นับและรวมตัวหาร ฟังก์ชันออยเลอร์ เมอบิอุส ลดมอดุโล ตัวผกผันมอดุโล แก้สมภาค (CRT) กำลังของ p ฟังก์ชันของหลัก อันดับ รากปฐมฐาน ลอการิทึมไม่ต่อเนื่อง เพลล์ ผลบวกกำลังสอง | `\gcd(a,b)`, `\operatorname{lcm}`, `\text{lcm}`, `a \bmod m`, `a \equiv b \pmod m`, `a^{-1} \pmod m`, `\varphi(n)`, `\phi(n)`, `\tau(n)`, `d(n)`, `\sigma(n)`, `\mu(n)`, `p \mid n`, `N = d x q + r`, `N = a x b`, คำ: "remainder", "divisible" |
| C. พีชคณิต: นิพจน์ | นิพจน์ที่มีตัวแปร พหุนาม นิพจน์ตรรกยะ นิพจน์ที่มี pi และ e | กระจาย แยกตัวประกอบ ทำให้อย่างง่าย แทนค่าที่ผูกไว้ ตรวจเอกลักษณ์ หาค่าแม่นตรง | `(x+1)(x+2)`, `x^2-5x+6`, `\frac{x^2-1}{x-1}`, `x = 3` แล้ว `x^2+1`, `\pi r^2`, `e^2`, `\ln e^3` |
| D. พีชคณิต: สมการ อสมการ ระบบ | สมการเชิงเส้น กำลังสอง พหุนาม กรณฑ์ ตรรกยะ ค่าสัมบูรณ์ เอกซ์โพเนนเชียล ลอการิทึม และตรีโกณมิติ ระบบเชิงเส้นและไม่เชิงเส้น อสมการ | แก้ ตรวจค่าที่เสนอ หาดิสคริมิแนนต์ หาเซตคำตอบเป็นช่วง หาขอบเขตของนิพจน์ | `2x+3=11`, `x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}`, `x^2-5x+6=0 \implies x = 2, 3`, `\begin{cases}`, `<`, `\le`, `\ge`, `\in (a,b)`, `\cup` |
| E. พีชคณิต: พหุนาม | พหุนามบน Q และบน F_p | หาค่า หาร ห.ร.ม. รีซัลแทนต์ ผลบวกวิเอตา ผลบวกกำลัง ประมาณค่าในช่วง | `p(3)`, `p(x) = (x-1)q(x) + r`, `r_1 + r_2 + r_3`, `\sum r_i^2` |
| F. พีชคณิต: ฟังก์ชัน | ฟังก์ชันจากสูตร จากหลายช่วง จากกราฟ | หาค่า ประกอบ ผกผัน โดเมนและเรนจ์ ราก จุดยอด เส้นกำกับ การเพิ่มลด | `f(3)`, `f(g(x))`, `f^{-1}(x)`, `\begin{cases}`, `-\frac{b}{2a}` |
| G. ลำดับและอนุกรม | ลำดับเลขคณิตและเรขาคณิต ลำดับที่มีชื่อ ความสัมพันธ์เวียนเกิด ผลบวกและผลคูณจำกัดและอนันต์ | พจน์ที่ n ผลบวกย่อย รูปปิด ผลบวกอนันต์ เดากฎ | `a_n`, `a_{n+1} = ...`, `F_{10}`, `\sum_{k=1}^{n}`, `\sum_{k=0}^{\infty}`, `\prod`, `1 + 2 + \cdots + n` |
| H. การนับ | สัมประสิทธิ์ทวินาม การเรียงสับเปลี่ยน มัลติเซต จำนวนที่มีชื่อ การนับตามกฎ การนับตามเงื่อนไข กราฟและกระดาน | หาค่า นับตามกฎ แจกแจง | `\binom{n}{k}`, `{n \choose k}`, `C(n,k)`, `_nC_k`, `^nP_k`, `P(n,k)`, `\frac{n!}{k!(n-k)!}`, `C_n`, `S(n,k)`, `!n`, `D_n` |
| I. ความน่าจะเป็น | ความน่าจะเป็นเป็นจำนวน เหตุการณ์ การแจกแจง ตัวแปรสุ่ม ลูกโซ่มาร์คอฟ | คำนวณ P ของเหตุการณ์ pmf cdf ค่าคาดหมาย ความแปรปรวน เบย์ การดูดกลืน | `P(A)`, `P(A \mid B)`, `\Pr`, `E[X]`, `\mathbb{E}`, `\operatorname{Var}`, `\binom{n}{k}p^k(1-p)^{n-k}` |
| J. สถิติ | ชุดข้อมูล ข้อมูลคู่ | ค่าเฉลี่ย มัธยฐาน ฐานนิยม พิสัย ควอร์ไทล์ ความแปรปรวน ส่วนเบี่ยงเบนมาตรฐาน การถดถอย สหสัมพันธ์ | `\bar{x}`, `\frac{\sum x_i}{n}`, `\sigma`, `s`, `r` |
| K. เรขาคณิตระนาบ | สามเหลี่ยม รูปหลายเหลี่ยม วงกลม มุม รูปหลายเหลี่ยมด้านเท่า จุดแลตทิซ | พื้นที่ ความยาวรอบรูป ด้านที่ไม่ทราบ มุม จุดศูนย์กลาง รัศมี กำลังของจุด เส้นสัมผัส การนับ | `[ABC]`, `\triangle ABC`, `\angle ABC`, `AB = 5`, `\overline{AB}`, `\pi r^2`, `\frac{60}{360}\pi r^2`, `^\circ` |
| L. เรขาคณิตวิเคราะห์ | จุด เส้นตรง วงกลม ภาคตัดกรวย รูปหลายเหลี่ยมจากจุดยอด | ระยะทาง จุดกึ่งกลาง ความชัน เส้นผ่านจุด จุดตัด พื้นที่แบบเชือกผูกรองเท้า ระยะจุดถึงเส้น การสะท้อน จุดศูนย์กลางและรัศมีจากสมการ | `(x_1, y_1)`, `d(P,Q)`, `\sqrt{(x_2-x_1)^2+(y_2-y_1)^2}`, `y = mx + b`, `(x-h)^2+(y-k)^2=r^2` |
| M. เรขาคณิตสามมิติ | ปริซึม พีระมิด ทรงกลม ทรงกระบอก กรวย จุดในปริภูมิ | ปริมาตร พื้นที่ผิว ระยะ ระนาบ | `V = \frac13 Bh`, `\frac43\pi r^3`, `(x,y,z)` |
| N. ตรีโกณมิติ | ฟังก์ชันตรีโกณและตรีโกณผกผัน มุม สามเหลี่ยมที่มีตัวเลข นิพจน์และสมการตรีโกณ | ค่าแม่นตรงที่มุมพิเศษ ค่าทศนิยม กฎของไซน์และโคไซน์ เอกลักษณ์ การแก้สมการ องศาและเรเดียน | `\sin 30^\circ`, `\cos\frac{\pi}{3}`, `\tan^{-1}`, `\arcsin`, `\sin^2 x + \cos^2 x`, `°` |
| O. เวกเตอร์และเมทริกซ์ | เวกเตอร์ เมทริกซ์ ระบบเชิงเส้นรูปเมทริกซ์ | ผลคูณจุด ผลคูณไขว้ ขนาด บวกและคูณสเกลาร์ ดีเทอร์มิแนนต์ ผลคูณ กำลัง ตัวผกผัน ค่าเฉพาะ แรงก์ ปริภูมิศูนย์ การแก้ระบบ | `\langle a,b \rangle`, `(a,b,c)`, `\vec v`, `\mathbf{v}`, `\|v\|`, `\begin{pmatrix}`, `\det`, `\begin{vmatrix}`, `A^{-1}` |
| P. จำนวนเชิงซ้อน | จำนวนเชิงซ้อน หน่วยจินตภาพ รากของพหุนามบน C | บวก ลบ คูณ หาร ขนาด สังยุค อาร์กิวเมนต์ กำลังของ i รูปเชิงขั้ว เดอมัวร์ รากของหนึ่ง | `a+bi`, `\|z\|`, `\bar z`, `\overline{z}`, `i^{2023}`, `re^{i\theta}`, `\operatorname{cis}` |
| Q. แคลคูลัส | ฟังก์ชันตัวแปรเดียว ลำดับ สมการเชิงอนุพันธ์ | ลิมิต อนุพันธ์ อนุพันธ์ที่จุด ปฏิยานุพันธ์ อินทิกรัลจำกัดเขต พหุนามเทย์เลอร์ ค่าสุดขีด ปัญหาค่าเริ่มต้น | `\lim_{x \to a}`, `f'(x)`, `\frac{d}{dx}`, `\int`, `\int_a^b ... \, dx`, `\sum_{n=0}^{\infty}` |
| R. ตรรกศาสตร์และเซต | เซตจำกัด สมาชิก ประพจน์ ข้อความ | ยูเนียน อินเตอร์เซกชัน ผลต่าง จำนวนสมาชิก การเป็นสมาชิก ค่าความจริง การแจงผล | `\{1,2,3\}`, `\cup`, `\cap`, `\setminus`, `\|A\|`, `\in`, `\implies`, `\iff`, `\neg` |
| S. หน่วย อัตรา เวลา | ปริมาณที่มีหน่วย อัตรา ของผสม ดอกเบี้ย เวลาและปฏิทิน | คำนวณพร้อมหน่วย แปลงหน่วย ค่าจากกฎที่ระบุ บวกเวลา วันในสัปดาห์ | `60 \text{ km/h}`, `\$12.50`, `3:45`, คำ |
| T. การหาค่าที่ดีที่สุดแบบไม่ต่อเนื่องและกราฟ (ไม่อยู่ในรายการที่ขอ แต่โจทย์แข่งขันระดับโรงเรียนใช้) | กราฟถ่วงน้ำหนัก กำหนดการเชิงเส้นและจำนวนเต็ม เหรียญ เป้ | เส้นทางสั้นสุด ต้นไม้แผ่ทั่ว การไหล การมอบหมาย ค่าที่ดีที่สุด จำนวนวิธี | คำและตาราง ไม่ค่อยเป็นสูตร |

### 2. ตารางความครอบคลุม

#### ยอดรวม

| | ช่อง | ครอบคลุม | คำนวณได้ แต่เข้าไม่ถึง | ยังคำนวณไม่ได้ |
|---|---|---|---|---|
| ทุกสาขา | **158** | **37** (23 %) | **92** (58 %) | **29** (18 %) |
| ตามชนิดค่า: ค่าเดียว (S) | 113 | 37 | 58 | 18 |
| หลายรูป (M) | 18 | 0 | 15 | 3 |
| เซตของค่า (SET) | 19 | 0 | 14 | 5 |
| ค่าความจริง (T) | 8 | 0 | 5 | 3 |
| ไม่ครอบคลุม แต่ยังอ่านได้เมื่อเขียนเป็นนิพจน์จำนวนปิดแล้ว | 35 | | 28 | 7 |

| สาขา | ช่อง | ครอบคลุม | คำนวณได้ แต่เข้าไม่ถึง | ยังคำนวณไม่ได้ |
|---|---|---|---|---|
| A. เลขคณิตและรูปแบบของจำนวน | 26 | 19 | 7 | 0 |
| B. ทฤษฎีจำนวน | 17 | 5 | 12 | 0 |
| C. พีชคณิต: นิพจน์ | 7 | 1 | 6 | 0 |
| D. พีชคณิต: สมการ อสมการ ระบบ | 12 | 1 | 7 | 4 |
| E. พีชคณิต: พหุนาม | 6 | 0 | 6 | 0 |
| F. พีชคณิต: ฟังก์ชัน | 7 | 0 | 3 | 4 |
| G. ลำดับและอนุกรม | 7 | 2 | 5 | 0 |
| H. การนับ | 7 | 4 | 3 | 0 |
| I. ความน่าจะเป็น | 7 | 1 | 5 | 1 |
| J. สถิติ | 4 | 0 | 4 | 0 |
| K. เรขาคณิตระนาบ | 8 | 0 | 7 | 1 |
| L. เรขาคณิตวิเคราะห์ | 7 | 0 | 6 | 1 |
| M. เรขาคณิตสามมิติ | 3 | 0 | 1 | 2 |
| N. ตรีโกณมิติ | 7 | 3 | 1 | 3 |
| O. เวกเตอร์และเมทริกซ์ | 8 | 1 | 6 | 1 |
| P. จำนวนเชิงซ้อน | 5 | 0 | 1 | 4 |
| Q. แคลคูลัส | 8 | 0 | 7 | 1 |
| R. ตรรกศาสตร์และเซต | 5 | 0 | 2 | 3 |
| S. หน่วย อัตรา เวลา | 4 | 0 | 0 | 4 |
| T. การหาค่าที่ดีที่สุดแบบไม่ต่อเนื่องและกราฟ | 3 | 0 | 3 | 0 |

ยอดรวมบอกว่า: MIP ครอบคลุมเลขคณิตของนิพจน์จำนวนปิดได้กว้างมาก (19 จาก 26 ช่องในสาขา A พร้อมรากแม่นตรง pi ตรีโกณที่มุมพิเศษ ลอการิทึม
ที่ลงตัว ผลบวกบนช่วง เลขฐาน ทศนิยมซ้ำ) ฟังก์ชันจำนวนที่มีชื่อจำนวนหนึ่ง (ห.ร.ม. ค.ร.น. ฟังก์ชันออยเลอร์ ตัวหาร เมอบิอุส ทวินาม การเรียงสับเปลี่ยน
คาตาลัน สเตอร์ลิง เบลล์ ฟีโบนัชชี ดีเทอร์มิแนนต์หนึ่งตัว) และไม่ครอบคลุมสิ่งใดที่อินพุตเป็นวัตถุอื่นนอกจากจำนวน (รายการ เซต จุด พหุนาม ฟังก์ชัน
สมการ) backend คำนวณส่วนที่เหลือได้เกือบหมดแล้ว 92 ช่องรอเพียงตัวอ่าน

#### ตาราง ทีละช่อง

คอลัมน์ Backend ตัวอ่านวันนี้ และผลทดลอง เป็นชื่อในโค้ดและผลที่ได้จริง จึงคงไว้ตามที่โค้ดคืน ("none" คือตัวอ่านไม่คืนอะไร "->" คือค่าที่คืน)

##### A. เลขคณิตและรูปแบบของจำนวน (26 ช่อง: ครอบคลุม 19, คำนวณได้แต่เข้าไม่ถึง 7, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| A.1 | จำนวนเต็ม | บวก ลบ คูณ | S | `numbers.add/sub/mul`; mathexpr | `=` (mathexpr) | ครอบคลุม | ได้ | `17 \times 23 + 5` -> 396 (plain, LaTeX, Unicode) |
| A.2 | จำนวนเต็ม | หารมีเศษ | S | `numbers.div`; divmod | `=` (`q rem r` where a remainder is worked) | ครอบคลุม | ได้ | `100 \div 7` -> `14 \text{ rem } 2` |
| A.3 | จำนวนเต็ม | ผลหารไม่ลงตัว | S | Fraction | `=` | ครอบคลุม | ได้ | `22/7` -> `3.1428...` |
| A.4 | เศษส่วน | บวก ลบ คูณ หาร | S | Fraction | `=` | ครอบคลุม | ได้ | `\frac34+\frac56` -> 19/12; brace-less `\frac12 \cdot \frac12` -> none |
| A.5 | ทศนิยม | บวก ลบ คูณ หาร | S | Fraction | `=` | ครอบคลุม | ได้ | `0.25 \times 1.6` -> 0.4 |
| A.6 | จำนวนคละ | คำนวณ | S | Fraction | refused on purpose (juxtaposition also reads as a product) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `2\frac13 + 1\frac12` -> none |
| A.7 | เลขยกกำลัง | เลขชี้กำลังจำนวนเต็ม | S | `numbers.pow_int` | `=` | ครอบคลุม | ได้ | `2^{10}+1` -> 1025; `2^{-3}\cdot 4` -> 0.5 |
| A.8 | เลขยกกำลัง | เลขชี้กำลังตรรกยะ | S | `numbers.pow_rational`; exactexpr | `=` | ครอบคลุม | ได้ | `8^{2/3}` -> 4; `4^{\frac{3}{2}}` -> none |
| A.9 | รากที่สอง | ทำให้อย่างง่าย บวก ทำส่วนให้เป็นตรรกยะ | S | exactexpr (Q(sqrt 2, sqrt 3, ...)) | `=` | ครอบคลุม | ได้ | `\sqrt{72}` -> `6\sqrt{2}`; `\frac{1}{2-\sqrt3}` -> `2+\sqrt3` |
| A.10 | รากที่ n | หาค่า | S | `numbers.iroot`; exactexpr | `=` (a cut decimal when it does not come out) | ครอบคลุม | ได้ | `\sqrt[3]{27}+1` -> 4; `\sqrt[3]{54}` -> `3.7797...` |
| A.11 | รากซ้อน | ถอดรากซ้อน | S | exactexpr `_denest` | `=` | ครอบคลุม | ได้ | `\sqrt{3+2\sqrt2}` -> `1+\sqrt2`; `\sqrt{\sqrt{16}}` -> 2 |
| A.12 | ค่าสัมบูรณ์ ฟังก์ชันพื้น เพดาน | หาค่า | S | `numbers.rat_floor`; mathexpr | `=` | ครอบคลุม | ได้ | `\|3-8\|` -> 5; `\lceil \frac{17}{5} \rceil` -> 4 |
| A.13 | สัญกรณ์วิทยาศาสตร์ | คำนวณ | S | mathexpr | `=` | ครอบคลุม | ได้ | `(3\times10^{4})(2\times10^{3})` -> 60000000; **`8/4 * 10^2` -> 0.02 (wrong, C6)** |
| A.14 | ทศนิยมซ้ำ | แปลงเป็นเศษส่วน | S | exactexpr; `numbers.repeating_to_fraction` | `=` | ครอบคลุม | ได้ | `0.1\overline{6}` -> 1/6 |
| A.15 | เศษส่วน | แปลงเป็นทศนิยมซ้ำ (ชุดซ้ำ คาบ) | S | `numbers.repeating_decimal`, `decimal_period` | none (`\approx` gives 10 digits) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\frac17` -> none |
| A.16 | นิพจน์ปิดค่าตรรกยะ | ค่าประมาณทศนิยม | S | approx_put | `\approx` | ครอบคลุม | ได้ | `1.01^{30} \approx` -> 1.347848915 |
| A.17 | นิพจน์ปิดค่าอตรรกยะ (กรณฑ์ pi ลอการิทึม ตรีโกณ) | ค่าประมาณทศนิยม | S | `symbolic.evaluate_numeric`; exactexpr `decimal_value` | none: the `\approx` reader is mathexpr only | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\sqrt2 \cdot 3`, `\ln 2`, `\sin 20^\circ`, `\pi \cdot 25` before `\approx` -> none |
| A.18 | จำนวนสองจำนวน | เปรียบเทียบ | T | evaluation of both sides | none (no reader for an order relation) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| A.19 | จำนวน | ปัดเศษ n ตำแหน่ง | S | `numbers.rat_round` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `3.14159 rounded to two places` -> none |
| A.20 | แฟกทอเรียล | หาค่า | S | `numbers.factorial`, `double_factorial` | `=` | ครอบคลุม | ได้ | `\frac{10!}{8!}` -> 90; `7!!` -> 105 |
| A.21 | ลอการิทึม | ค่าแม่นตรง | S | exactexpr | `=` | ครอบคลุม | ได้ | `\log_2 32` -> 5; `\ln e^3`, `log2(32)` -> none |
| A.22 | ลอการิทึม | ผลคูณหรือผลหารที่ลงตัวเมื่อรวมกัน (เปลี่ยนฐาน) | S | `symbolic.evaluate` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\log_2 5\cdot\log_5 8`, `\frac{\log 27}{\log 3}` -> none; `symbolic.evaluate(log(8)/log(2))` -> 3 |
| A.23 | ร้อยละ | ร้อยละของจำนวน การเปลี่ยนแปลง | S | mathexpr (`\%` as /100) | `=` | ครอบคลุม | ได้ | `15\% \times 80` -> 12; `15% of 80` -> none |
| A.24 | เลขฐาน b | แปลงเป็นฐานสิบ | S | exactexpr | `=` | ครอบคลุม | ได้ | `97_{16}` -> 151 |
| A.25 | จำนวนเต็ม | แปลงเป็นฐาน b | S | `numbers.base_convert` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `11 in base 2` -> none |
| A.26 | โจทย์ที่ระบุการคำนวณเดียว | ค่าของมันก่อนเริ่มคิด | S | question_read; mathexpr | question reader | ครอบคลุม | - | `What is 3 less than 7?` -> 4; `Compute $\frac34+\frac16$.` -> none |

##### B. ทฤษฎีจำนวน (17 ช่อง: ครอบคลุม 5, คำนวณได้แต่เข้าไม่ถึง 12, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| B.1 | จำนวนเต็ม | ห.ร.ม. ค.ร.น. | S | `numbers.gcd`, `lcm` | `=` (named call) | ครอบคลุม | ได้ | `\gcd(84,126)` -> 42; `\operatorname{lcm}(4,6)` -> 12; `\text{lcm}(4,6)` -> none |
| B.2 | จำนวนเต็ม | แยกตัวประกอบเฉพาะ | M | `numbers.factorint` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader (the factor list has many orders) |
| B.3 | จำนวนเต็ม | ทดสอบจำนวนเฉพาะ จำนวนเฉพาะถัดไป/ลำดับที่ n | T | `numbers.is_prime`, `next_prime`, `nth_prime`, `prime_pi` | none (`--factor-fact` states a loop's factorisation, not a reader) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| B.4 | จำนวนเต็ม | จำนวนและผลรวมตัวหาร | S | `numbers.num_divisors`, `sigma` | `=` (`\tau`, `\sigma` only where the text names the function) | ครอบคลุม | ได้ | `\tau(360)` -> 24 after "number of divisors"; `d(360)` -> none |
| B.5 | จำนวนเต็ม | ฟังก์ชันออยเลอร์ เมอบิอุส | S | `numbers.totient`, `moebius` | `=` (`\varphi`; `\phi`, `\mu` gated) | ครอบคลุม | ได้ | `\varphi(36)` -> 12; bare `\phi(36)` -> none |
| B.6 | เศษเหลือ | ลดมอดุโล ยกกำลังมอดุโล | S | `numbers.powmod`; exactexpr | `=` and `\equiv` | ครอบคลุม | ได้ | `2^{100} \bmod 7` -> 2; `2^{10} \equiv` (mod 7 named) -> 2 |
| B.7 | เศษเหลือ | ตัวผกผันมอดุโล | S | `numbers.modinv` | `=` | ครอบคลุม | ได้ | `3^{-1} \pmod{7}` -> 5 |
| B.8 | สมภาคเชิงเส้น | แก้ | SET | `numbers.lincong` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `3x \equiv 4 \pmod 7 \implies x =` -> none |
| B.9 | ระบบสมภาค | ทฤษฎีบทเศษเหลือของจีน | SET | `numbers.crt` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| B.10 | จำนวนเต็ม | หลัก ผลรวมหลัก รากดิจิทัล จำนวนหลัก | S | `numbers.digits`, `digit_sum`, `digital_root`, `num_digits` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `the digit sum of 1024` -> none; `1+0+2+4` -> 7 |
| B.11 | จำนวนเต็ม แฟกทอเรียล | กำลังของ p ที่หารลงตัว เลขศูนย์ท้าย | S | `numbers.valuation`, `factorial_valuation`, `factorial_trailing_zeros` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | Legendre's sum written `\lfloor 100/5\rfloor+\lfloor 100/25\rfloor` -> 24 |
| B.12 | สมการไดโอแฟนไทน์เชิงเส้น | แก้ นับ จำนวนโฟรเบเนียส | SET | `numbers.lin_diophantine`, `lin_diophantine_nonneg_count`, `frobenius` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| B.13 | จำนวนตรรกยะ | คาบทศนิยม หลักที่ n | S | `numbers.decimal_period`, `decimal_digit` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| B.14 | รูปแบบกำลังสอง | เพลล์ ผลบวกกำลังสอง สามสิ่งพีทาโกรัส | SET | `numbers.pell*`, `two_squares`, `four_squares`, `r2`, `pythagorean_triples` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| B.15 | เศษเหลือ | อันดับ รากปฐมฐาน ลอการิทึมไม่ต่อเนื่อง สัญลักษณ์เลอฌ็องดร์ | S | `numbers.order`, `primitive_root`, `discrete_log`, `legendre`, `jacobi`, `sqrt_mod` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| B.16 | จำนวนจริง | เศษส่วนต่อเนื่อง ค่าลู่เข้า ค่าประมาณดีที่สุด | S | `numbers.cf_*`, `best_approx` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| B.17 | บรรทัด `N = d x q + r` หรือ `N = a x b` | ความจริงและค่าที่ถูกเพียงค่าเดียว (D8) | T | divmod | none in the stream (D1 read it offline) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | D1: 870 false lines of this form in 144 answers |

##### C. พีชคณิต: นิพจน์ (7 ช่อง: ครอบคลุม 1, คำนวณได้แต่เข้าไม่ถึง 6, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| C.1 | นิพจน์พหุนาม | กระจาย | M | `symbolic.expand`, `algebra.poly_mul` | none (measured, not built: 207 differ out of sample) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `(x+1)(x+2)` -> none |
| C.2 | พหุนาม | แยกตัวประกอบบน Q | M | `algebra.factor_z` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `x^2-5x+6` -> none |
| C.3 | นิพจน์ตรรกยะ | ทำให้อย่างง่าย เศษส่วนย่อย | M | `symbolic.simplify`, `apart`, `rational_form` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\frac{x^2-1}{x-1}` -> none |
| C.4 | นิพจน์ที่ตัวแปรถูกกำหนดค่าไว้ก่อน | ค่า | S | `symbolic.evaluate`, `substitute` | none (D3) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `x = 3` then `x^2+1` -> none; `3^2+1` -> 10 |
| C.5 | นิพจน์สองนิพจน์ | เอกลักษณ์: เท่ากันทุกค่า | T | `symbolic.equal` (polynomial and rational; trig not shown) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `equal((a+b)^2, a^2+2ab+b^2)` -> True; `sin^2+cos^2 = 1` -> not covered |
| C.6 | นิพจน์ที่มี pi | ค่าแม่นตรง | S | exactexpr Q(sqrt)[pi, 1/pi] | `=` | ครอบคลุม | ได้ | `\pi \cdot 5^2` -> `25\pi`; `\pi^2`, `\pi (5)^2` -> none |
| C.7 | นิพจน์ที่มี e หรือ ln | ค่าแม่นตรง | S | `symbolic.evaluate` (when rational) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `e^2`, `\ln e^3`, `e^{\ln 5}` -> none |

##### D. พีชคณิต: สมการ อสมการ ระบบสมการ (12 ช่อง: ครอบคลุม 1, คำนวณได้แต่เข้าไม่ถึง 7, ยังคำนวณไม่ได้ 4)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| D.1 | สมการเชิงเส้นตัวแปรเดียว | แก้ | SET | `symbolic.solve`, `algebra.solve_linear_str` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `2x+3=11 \implies x =` -> none; backend -> [4] |
| D.2 | สมการกำลังสอง | สูตรที่แทนค่าแล้ว (+-) | S | exactexpr (two values, written back as P +- Q) | `=` (`+-` reader) | ครอบคลุม | ได้ | `\frac{-5 \pm \sqrt{25-24}}{2}` -> `\frac{-5 \pm 1}{2}` |
| D.3 | สมการกำลังสอง | รากจากสมการ | SET | `algebra.quadratic_roots`, `symbolic.solve` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `x^2-5x+6=0 \implies x =` -> none |
| D.4 | พหุนาม | ดิสคริมิแนนต์จากสัมประสิทธิ์ | S | `algebra.discriminant` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `(-5)^2-4\cdot1\cdot6` -> 1 |
| D.5 | สมการพหุนามดีกรี >= 3 | รากตรรกยะ รากจริง รากเชิงซ้อน | SET | `solve_polynomial`, `rational_roots`, `real_roots`, `complex_roots` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| D.6 | สมการกรณฑ์ ตรรกยะ ค่าสัมบูรณ์ เอกซ์โพเนนเชียล | แก้ ตัดรากเกิน | SET | `symbolic.solve` (checks each root) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | backend: `sqrt(x+2)=x` -> [2]; `\|x-3\|=5` -> [-2, 8]; `2^x=32` -> [5] |
| D.7 | สมการตรีโกณมิติ | แก้ | SET | none (`symbolic.solve` refuses trig) | none | ยังคำนวณไม่ได้ | - | `sin(x)=1/2` -> NotCovered |
| D.8 | ระบบสมการเชิงเส้น | แก้ | SET | `solve_linear_str`, `mat_solve` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| D.9 | ระบบสมการไม่เชิงเส้น | แก้ | SET | none (`resultant` is a part) | none | ยังคำนวณไม่ได้ | - | no operation |
| D.10 | สมการและค่าที่เสนอ | แทนกลับ: จริงหรือเท็จ | T | `symbolic.evaluate` | none (G1) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| D.11 | อสมการตัวแปรเดียว | เซตคำตอบ (ช่วง) | SET | none (real roots and Sturm counts are the parts) | none | ยังคำนวณไม่ได้ | - | no operation |
| D.12 | นิพจน์บนโดเมน | ค่าสุดขีด ขอบเขตดีที่สุด | S | none for continuous domains | none | ยังคำนวณไม่ได้ | - | no operation |

##### E. พีชคณิต: พหุนาม (6 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 6, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| E.1 | พหุนามที่โจทย์นิยาม | ค่าที่จุด | S | `algebra.poly_eval` | none (a function the text defined is refused) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `p(x) = x^2-2` then `p(3)` -> none |
| E.2 | พหุนาม | การหาร เศษ | M | `algebra.poly_divmod` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| E.3 | พหุนาม | ผลบวกวิเอตา ผลบวกกำลังของราก | S | `algebra.vieta`, `power_sums` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | no reader |
| E.4 | พหุนาม | ห.ร.ม. ค.ร.น. รีซัลแทนต์ | M | `poly_gcd`, `poly_lcm`, `resultant` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| E.5 | จุด ลำดับ | พหุนามประมาณค่าในช่วง ผลต่างจำกัด | M | `interpolate`, `interpolate_eval`, `finite_differences` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| E.6 | พหุนามบน F_p | คำนวณ ราก ตัวประกอบ | M | `polymod_*` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### F. พีชคณิต: ฟังก์ชัน (7 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 3, ยังคำนวณไม่ได้ 4)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| F.1 | ฟังก์ชันที่โจทย์นิยาม | ค่าที่จุด | S | `symbolic.substitute`, `evaluate` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `f(y) = 2y+1` then `f(3)` -> none |
| F.2 | ฟังก์ชัน | ฟังก์ชันประกอบ | M | `poly_compose`, `symbolic.substitute` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| F.3 | ฟังก์ชัน | ฟังก์ชันผกผัน | M | none | none | ยังคำนวณไม่ได้ | - | no operation |
| F.4 | ฟังก์ชัน | โดเมน เรนจ์ | SET | none | none | ยังคำนวณไม่ได้ | - | no operation |
| F.5 | ฟังก์ชันหลายช่วง | ค่าที่จุด | S | none | none | ยังคำนวณไม่ได้ | - | no operation |
| F.6 | ฟังก์ชัน | ราก จุดตัดแกน | SET | `real_roots`, `symbolic.solve` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| F.7 | ฟังก์ชัน | เส้นกำกับ การเพิ่มลด จุดยอด สมมาตร | S | none as one operation (`symbolic.limit`, `diff` are parts) | none | ยังคำนวณไม่ได้ | ได้ | `-\frac{-4}{2\cdot1}` -> 2 |

##### G. ลำดับและอนุกรม (7 ช่อง: ครอบคลุม 2, คำนวณได้แต่เข้าไม่ถึง 5, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| G.1 | ผลบวกหรือผลคูณจำกัดในสัญกรณ์ซิกมา/พาย | ค่า | S | exactexpr; `symbolic.sum_range` | `=` | ครอบคลุม | ได้ | `\sum_{k=0}^{9} 2^k` -> 1023; `\prod_{k=1}^{5} k` -> 120 |
| G.2 | ลำดับเลขคณิต เรขาคณิต | พจน์ที่ n ผลบวกย่อยจากนิยาม | S | `symbolic.sum_closed`, `algebra.recurrence_nth` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `3+(20-1)\cdot4` -> 79 |
| G.3 | อนุกรมอนันต์ | ผลบวก | S | `symbolic.sum_closed` (geometric, telescoping); `search.series_sum` (numeric) | none (an infinite bound is refused) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\sum_{k=0}^{\infty} (1/2)^k` -> none; `\frac{1}{1-\frac12}` -> 2 |
| G.4 | ผลบวกที่มีขอบเขตเป็นตัวแปร | รูปปิด | M | `symbolic.sum_closed` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| G.5 | ลำดับที่มีชื่อ (ฟีโบนัชชี ลูคัส) | พจน์ที่ n | S | `numbers.fibonacci`, `lucas` | `=` (plain call) | ครอบคลุม | - | `fibonacci(10)` -> 55; `F_{10}` -> none |
| G.6 | ความสัมพันธ์เวียนเกิดเชิงเส้น | พจน์ที่ n รูปปิด | S | `recurrence_nth`, `recurrence_closed_form` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| G.7 | รายการพจน์ | กฎ (ความสัมพันธ์เวียนเกิดสั้นที่สุด) | M | `recurrence_guess` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### H. การนับ (7 ช่อง: ครอบคลุม 4, คำนวณได้แต่เข้าไม่ถึง 3, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| H.1 | สัมประสิทธิ์ทวินาม | ค่า | S | `numbers.binomial` | `=` (`\binom`, `comb`; `C(n,k)` gated) | ครอบคลุม | ได้ | `\binom{10}{3}` -> 120; `{10 \choose 3}`, `_{10}C_3` -> none |
| H.2 | การเรียงสับเปลี่ยน | ค่า | S | `numbers.falling_factorial` | `=` (`perm`, factorials; `P(n,k)` gated) | ครอบคลุม | ได้ | `\frac{10!}{7!}` -> 720; `P(10,3)` after "permutations" -> 720 |
| H.3 | การจัดเรียงของมัลติเซต | สัมประสิทธิ์พหุนาม | S | `numbers.multinomial` | `=` (as factorials) | ครอบคลุม | ได้ | `\frac{11!}{4!\,4!\,2!}` -> 34650 |
| H.4 | จำนวนที่มีชื่อ: คาตาลัน สเตอร์ลิง เบลล์ การจัดผิดที่ ผลแบ่งกั้น | ค่า | S | `counting.catalan`, `derangements`, `numbers.stirling1/2`, `bell`, ... | `=` (plain call only) | ครอบคลุม | - | `catalan(5)+derangements(4)` -> 51; `C_5`, `S(5,2)`, `!5` -> none |
| H.5 | การนับตามกฎ | ดาวและแท่ง หลักการเพิ่มเข้าตัดออก ฟังก์ชันทั่วถึง สร้อยคอ ทางเดินแลตทิซ | S | `counting.stars_and_bars`, `union_size`, `surjections`, `compositions_count`, `necklace_count`, `lattice_paths`, ... | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | no reader |
| H.6 | การนับตามเงื่อนไข | แจกแจง | S | `search.csp_count`, `counting.brute_count`, `predicate_histogram`, `sat_count` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| H.7 | กราฟและกระดาน | ต้นไม้แผ่ทั่ว การจับคู่ การระบายสี การปูกระเบื้อง | S | `counting.spanning_trees`, `perfect_matchings`, `chromatic_polynomial`, `domino_tilings`, ... | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### I. ความน่าจะเป็น (7 ช่อง: ครอบคลุม 1, คำนวณได้แต่เข้าไม่ถึง 5, ยังคำนวณไม่ได้ 1)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| I.1 | ความน่าจะเป็นเป็นจำนวน | คำนวณ | S | Fraction | `=` | ครอบคลุม | ได้ | `\binom{5}{2}\cdot(0.3)^2\cdot(0.7)^3` -> 0.3087; with no `\cdot`: none |
| I.2 | เหตุการณ์ที่เขียน P(.) | ค่า | S | none (needs the sample space) | none | ยังคำนวณไม่ได้ | - | `P(A \cap B)` -> none |
| I.3 | การแจกแจงที่มีชื่อ | pmf cdf | S | `search.binomial_pmf/cdf`, `hypergeom_*`, `poisson_*`, `normal_cdf/ppf`, ... | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | no reader |
| I.4 | ตัวแปรสุ่มที่ให้เป็นตาราง | ค่าคาดหมาย ความแปรปรวน | S | `counting.dist_stats`, `search.mean` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `E[X]` -> none; the weighted sum written -> read |
| I.5 | ความน่าจะเป็นแบบมีเงื่อนไข | เบย์ | S | `counting.bayes_posterior` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | no reader |
| I.6 | ลูกโซ่มาร์คอฟ การเดินสุ่ม | การดูดกลืน การแจกแจงคงที่ เวลาถึง | S | `counting.markov_*`, `gamblers_ruin`, `walk_distribution` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| I.7 | ลูกเต๋า วันเกิด คูปอง รูปแบบ | การแจกแจงและเวลารอ | S | `counting.dice_*`, `birthday_probability`, `coupon_collector*`, `expected_wait_pattern` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### J. สถิติ (4 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 4, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| J.1 | ชุดข้อมูล | ค่าเฉลี่ย | S | `search.mean` | none (`mean(...)` refused) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\frac{2+4+9}{3}` -> 5 |
| J.2 | ชุดข้อมูล | มัธยฐาน ฐานนิยม พิสัย ควอร์ไทล์ | S | `search.median`, `mode` (quartiles: none) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| J.3 | ชุดข้อมูล | ความแปรปรวน ส่วนเบี่ยงเบนมาตรฐาน | S | `search.variance`, `stdev` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\sqrt{\frac{9+1+...+16}{8}}` -> 2 |
| J.4 | ข้อมูลคู่ | การถดถอย สหสัมพันธ์ | S | `search.linear_regression`, `correlation`, `covariance` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### K. เรขาคณิตระนาบ (8 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 7, ยังคำนวณไม่ได้ 1)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| K.1 | สามเหลี่ยม รูปหลายเหลี่ยม | พื้นที่ ความยาวรอบรูปจากส่วนประกอบ | S | `geometry.triangle_area`, `triangle_from_sides`, `polygon_perimeter` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\frac12\cdot6\cdot8` -> 24; Heron `\sqrt{9\cdot3\cdot4\cdot2}` -> `6\sqrt6` |
| K.2 | สามเหลี่ยมมุมฉาก | ด้านที่ไม่ทราบ | S | `geometry.dist` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\sqrt{3^2+4^2}` -> 5 |
| K.3 | มุม | ผลบวกมุม มุมของรูปหลายเหลี่ยม | S | `geometry.regular_ngon_basic` (interior and central angles) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\frac{(8-2)\cdot180^\circ}{8}` -> 135 |
| K.4 | วงกลม | พื้นที่ เส้นรอบวง ส่วนโค้ง เซกเตอร์ | S | none as an operation (exactexpr computes the value with pi once written) | none | ยังคำนวณไม่ได้ | ได้ | `\frac{60}{360}\cdot\pi\cdot6^2` -> `6\pi`; `\pi r^2` -> none |
| K.5 | สามเหลี่ยมจากจุดยอดหรือด้าน | จุดศูนย์กลาง รัศมีวงใน วงล้อม มุม | S | `incenter`, `circumcenter`, `orthocenter`, `inradius`, `circumradius`, `triangle_angles_numeric` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | no reader |
| K.6 | วงกลมและเส้นตรง | กำลังของจุด ความยาวเส้นสัมผัส จุดตัด | S | `power_of_point`, `tangent_length`, `circle_line_intersection`, `circle_circle_intersection` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | no reader |
| K.7 | รูปหลายเหลี่ยมด้านเท่า | ด้าน เส้นทแยง พื้นที่ จำนวนรูป | S | `regular_ngon_*` | none (removed from the stream: written from one question) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| K.8 | จุดแลตทิซ | นับในรูป ในวงกลม บนส่วนของเส้นตรง พิก | S | `lattice_points_*`, `pick_area` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### L. เรขาคณิตวิเคราะห์ (7 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 6, ยังคำนวณไม่ได้ 1)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| L.1 | จุดสองจุด | ระยะทาง | S | `geometry.dist` | none (`d(P,Q)` refused) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\sqrt{(4-1)^2+(6-2)^2}` -> 5 |
| L.2 | จุดสองจุด | จุดกึ่งกลาง ความชัน | S | `geometry.midpoint` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `((1+4)/2, (2+6)/2)` -> `(2.5, 4)`; `\frac{6-2}{4-1}` -> 4/3 |
| L.3 | จุด | เส้นตรงที่ผ่าน สมการของมัน | M | `geometry.line_through` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| L.4 | เส้นตรง วงกลม | จุดตัด | SET | `line_intersection`, `circle_line_intersection`, `segment_intersection` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| L.5 | รูปหลายเหลี่ยมจากจุดยอด | พื้นที่ (เชือกผูกรองเท้า) จุดเซนทรอยด์ | S | `polygon_area`, `polygon_centroid`, `is_convex` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | the absolute sum written -> 6 |
| L.6 | จุดกับเส้นตรง | ระยะ การสะท้อน การหมุน | S | `dist_point_line`, `reflect_point_line`, `rotate_point_*` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\frac{\|3\cdot1+4\cdot2-5\|}{\sqrt{3^2+4^2}}` -> 1.2 |
| L.7 | ภาคตัดกรวยจากสมการ | จุดศูนย์กลาง รัศมี โฟกัส แกน | S | none | none | ยังคำนวณไม่ได้ | - | no operation |

##### M. เรขาคณิตสามมิติ (3 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 1, ยังคำนวณไม่ได้ 2)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| M.1 | รูปทรงสามมิติ | ปริมาตร พื้นที่ผิว ไม่มี pi | S | none as an operation | none | ยังคำนวณไม่ได้ | ได้ | `\frac13\cdot9\cdot4` -> 12 |
| M.2 | ทรงกลม ทรงกระบอก กรวย | ปริมาตร พื้นที่ผิว มี pi | S | none as an operation (exactexpr computes the value with pi once written) | none | ยังคำนวณไม่ได้ | ได้ | `\frac43\pi\cdot3^3` -> `36\pi`; `\frac43\pi (3)^3` -> none |
| M.3 | จุดในปริภูมิ | ปริมาตร ระยะ ระนาบ | S | `tetrahedron_volume*`, `plane_through`, `dist_point_plane2`, `skew_lines_dist2`, `coplanar` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### N. ตรีโกณมิติ (7 ช่อง: ครอบคลุม 3, คำนวณได้แต่เข้าไม่ถึง 1, ยังคำนวณไม่ได้ 3)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| N.1 | ฟังก์ชันตรีโกณมิติ | ค่าแม่นตรงที่มุมพิเศษ | S | exactexpr (multiples of 15 and 36 degrees) | `=` | ครอบคลุม | ได้ | `\sin 30^\circ` -> 0.5; `\cos(\frac{\pi}{3})` -> 0.5; `\tan 135^\circ` -> -1 |
| N.2 | ฟังก์ชันตรีโกณมิติ | ค่าที่มุมอื่น (ทศนิยม) | S | `symbolic.evaluate_numeric` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\sin 20^\circ` before `=` or `\approx` -> none |
| N.3 | ฟังก์ชันตรีโกณมิติผกผัน | ค่า | M | none (degrees or radians: two true forms) | none | ยังคำนวณไม่ได้ | - | `\arcsin(\frac12)` -> none |
| N.4 | สามเหลี่ยมที่มีตัวเลข | กฎของไซน์และโคไซน์ | S | exactexpr | `=` once substituted | ครอบคลุม | ได้ | `\sqrt{5^2+7^2-2\cdot5\cdot7\cos 60^\circ}` -> `\sqrt{39}` |
| N.5 | นิพจน์ตรีโกณมิติ | เอกลักษณ์ | T | none (`symbolic.equal` does not show trig identities) | none | ยังคำนวณไม่ได้ | - | `equal(tan x, sin x/cos x)` -> not covered |
| N.6 | ผลบวกค่าตรีโกณที่มุมไม่พิเศษแต่ลงตัว | ค่าแม่นตรง | S | none | none | ยังคำนวณไม่ได้ | - | `\cos 20^\circ + \cos 100^\circ + \cos 140^\circ` -> none |
| N.7 | มุม | องศาและเรเดียน | S | exactexpr | `=` | ครอบคลุม | ได้ | `60\cdot\frac{\pi}{180}` -> `\frac{\pi}{3}` |

##### O. เวกเตอร์และเมทริกซ์ (8 ช่อง: ครอบคลุม 1, คำนวณได้แต่เข้าไม่ถึง 6, ยังคำนวณไม่ได้ 1)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| O.1 | เวกเตอร์ | ผลคูณจุด | S | `geometry.dot` | none (a tuple product is refused) | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `(1,2,3)\cdot(4,5,6)` -> none; `1\cdot4+2\cdot5+3\cdot6` -> 32 |
| O.2 | เวกเตอร์ | ผลคูณไขว้ | S | `geometry.cross` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `(1,0,0)\times(0,1,0)` -> none |
| O.3 | เวกเตอร์ | ขนาด เวกเตอร์หนึ่งหน่วย | S | exactexpr (root of a sum) | none for `\\|v\\|` | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\\|(1,2,2)\\|` -> none; `\sqrt{1^2+2^2+2^2}` -> 3 |
| O.4 | เวกเตอร์ | บวก คูณสเกลาร์ | S | none as an operation | none | ยังคำนวณไม่ได้ | - | `(1,2)+3(4,5)` -> none |
| O.5 | เมทริกซ์จัตุรัส | ดีเทอร์มิแนนต์ | S | `algebra.mat_det` | `=` (`\det`, `vmatrix`) | ครอบคลุม | ได้ | `\det\begin{pmatrix}1&2\\3&4\end{pmatrix}` -> -2 |
| O.6 | เมทริกซ์ | ผลคูณ กำลัง ตัวผกผัน | S | `mat_mul`, `mat_pow`, `mat_inverse` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | a pmatrix product -> none |
| O.7 | เมทริกซ์ | ค่าเฉพาะ แรงก์ ปริภูมิศูนย์ รอย | SET | `mat_eigen`, `mat_rank`, `mat_nullspace`, `mat_trace`, `mat_charpoly` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| O.8 | ระบบเชิงเส้นรูปเมทริกซ์ | แก้ รูปขั้นบันได | SET | `mat_solve`, `mat_rref` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### P. จำนวนเชิงซ้อน (5 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 1, ยังคำนวณไม่ได้ 4)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| P.1 | จำนวนเชิงซ้อน | บวก ลบ คูณ หาร | S | none (`symbolic` treats i as a symbol) | none | ยังคำนวณไม่ได้ | - | `(2+3i)(1-i)` -> none |
| P.2 | จำนวนเชิงซ้อน | ขนาด สังยุค อาร์กิวเมนต์ | S | none | none | ยังคำนวณไม่ได้ | ได้ | `\|3+4i\|` -> none; `\sqrt{3^2+4^2}` -> 5 |
| P.3 | หน่วยจินตภาพ | กำลังของ i | S | none | none | ยังคำนวณไม่ได้ | - | `i^{2023}` -> none |
| P.4 | จำนวนเชิงซ้อน | รูปเชิงขั้ว เดอมัวร์ รากของหนึ่ง | M | none (`cyclotomic` is a part) | none | ยังคำนวณไม่ได้ | - | no operation |
| P.5 | พหุนาม | รากเชิงซ้อน | SET | `algebra.complex_roots` (decimal), `quadratic_roots` (exact) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### Q. แคลคูลัส (8 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 7, ยังคำนวณไม่ได้ 1)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| Q.1 | ฟังก์ชัน | ลิมิตที่จุดหรือที่อนันต์ | S | `symbolic.limit` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\lim_{x\to0}\frac{\sin x}{x}` -> none; backend -> 1 |
| Q.2 | ฟังก์ชัน | อนุพันธ์ (นิพจน์) | M | `symbolic.diff`, `poly_derivative` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\frac{d}{dx}(x^3)` -> none |
| Q.3 | ฟังก์ชัน | อนุพันธ์ที่จุด | S | `symbolic.diff` then `evaluate`; `search.derivative` (numeric) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `f'(2)` -> none |
| Q.4 | ฟังก์ชัน | ปฏิยานุพันธ์ | M | `symbolic.integrate` (checked by differentiating back) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | `\int x^2\,dx` -> none |
| Q.5 | ฟังก์ชันบนช่วง | อินทิกรัลจำกัดเขต | S | `symbolic.integrate_definite`, `poly_integral`, `search.integrate` (numeric) | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\int_0^1 x^2\,dx` -> none; backend -> 1/3 |
| Q.6 | ฟังก์ชัน | พหุนามเทย์เลอร์ สัมประสิทธิ์อนุกรม | M | `symbolic.taylor`, `series_coefficients` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| Q.7 | ฟังก์ชันบนโดเมน | ค่าสุดขีดด้วยแคลคูลัส | S | none as one operation | none | ยังคำนวณไม่ได้ | - | no operation |
| Q.8 | สมการเชิงอนุพันธ์ | แก้ (ปัญหาค่าเริ่มต้น เชิงตัวเลข) | S | `search.ode_ivp` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |

##### R. ตรรกศาสตร์และเซต (5 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 2, ยังคำนวณไม่ได้ 3)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| R.1 | เซตจำกัด | ยูเนียน อินเตอร์เซกชัน ผลต่าง | SET | none | none | ยังคำนวณไม่ได้ | - | `\{1,2,3\}\cup\{3,4\}` -> none |
| R.2 | เซตจำกัด | จำนวนสมาชิก เพิ่มเข้าตัดออก | S | `counting.union_size` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | ได้ | `\|A\cup B\|` -> none; `10+8-3` -> 15 |
| R.3 | สมาชิกกับเซต | การเป็นสมาชิก | T | none | none (no reader for `\in`) | ยังคำนวณไม่ได้ | - | no reader |
| R.4 | ประพจน์ | ค่าความจริง ความสอดคล้อง จำนวนแบบจำลอง | S | `search.sat_solve`, `sat_count` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| R.5 | ประพจน์สองประพจน์ | การแจงผล การสมมูล | T | none | none (no reader for `\implies`) | ยังคำนวณไม่ได้ | - | no reader |

##### S. หน่วย อัตรา เวลา (4 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 0, ยังคำนวณไม่ได้ 4)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| S.1 | ปริมาณที่มีหน่วย | คำนวณ | S | none (no unit algebra) | `=` refuses unit words (money `\$` is read) | ยังคำนวณไม่ได้ | ได้ | `60 \text{ km/h}\times2\text{ h}` -> none; `\$12.50\times4` -> 50 |
| S.2 | ปริมาณที่มีหน่วย | แปลงหน่วย | S | none | none | ยังคำนวณไม่ได้ | - | `3 \text{ km}` -> none |
| S.3 | อัตรา งาน ของผสม ดอกเบี้ย | ค่าจากกฎที่ระบุ | S | none as an operation | none | ยังคำนวณไม่ได้ | ได้ | `1000(1.05)^{10}` -> 1628.894626777... |
| S.4 | เวลาและปฏิทิน | บวก ผลต่าง วันในสัปดาห์ | S | none (mod arithmetic exists) | none | ยังคำนวณไม่ได้ | - | `3:45 + 2:30` -> none |

##### T. การหาค่าที่ดีที่สุดแบบไม่ต่อเนื่องและกราฟ (3 ช่อง: ครอบคลุม 0, คำนวณได้แต่เข้าไม่ถึง 3, ยังคำนวณไม่ได้ 0)

| Id | วัตถุ | การดำเนินการ | ค่า | Backend | ตัวอ่านวันนี้ | สถานะ | อ่านได้เมื่อเขียนเป็นตัวเลขแล้ว | ผลทดลอง (2026-11-25) |
|---|---|---|---|---|---|---|---|---|
| T.1 | กราฟถ่วงน้ำหนัก | เส้นทางสั้นสุด ต้นไม้แผ่ทั่ว การไหล การมอบหมาย | S | `search.shortest_path`, `mst`, `max_flow`, `assignment` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| T.2 | กำหนดการเชิงเส้นและจำนวนเต็ม | ค่าที่ดีที่สุด | S | `search.lp_solve`, `ilp_solve`, `csp_optimize` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
| T.3 | เหรียญ เป้ ผลบวกเซตย่อย | นับ ค่าที่ดีที่สุด | S | `coin_change_count/min`, `knapsack`, `subset_sum` | none | คำนวณได้ แต่ข้อความเข้าไม่ถึง | - | no reader |
#### ช่องโหว่ของสัญกรณ์ภายในช่องที่ครอบคลุม

แต่ละรายการคือสัญกรณ์ของการดำเนินการที่ครอบคลุมแล้ว แต่ตัวอ่านปฏิเสธในการทดลอง คณิตศาสตร์คำนวณได้อยู่แล้ว ขาดเพียงการอ่าน รายการเหล่านี้
ไม่นับเป็นช่อง

| ช่อง | สัญกรณ์ที่ถูกปฏิเสธ | ที่อ่านได้แทน |
|---|---|---|
| A.4, A.12, I.1 | เศษส่วนแบบไม่มีวงเล็บปีกกา `\frac12`, `\frac58` | `\frac{1}{2}` |
| A.8 | เลขชี้กำลังเป็นเศษส่วน `4^{\frac{3}{2}}` | `8^{2/3}` |
| A.21 | `\ln e^3`, `log2(32)`, `e^{\ln 5}` | `\log_2 32`, `\log_{10} 1000` |
| A.23 | `15% of 80` (คำว่า "of") | `15\% \times 80` |
| A.26 | โจทย์แบบ LaTeX `Compute $\frac34+\frac16$.` | โจทย์แบบธรรมดา |
| B.1 | `\text{lcm}(4,6)` | `\operatorname{lcm}(4,6)`, `lcm(4,6)` |
| B.4 | `d(360)` | `\tau(360)` เมื่อข้อความระบุว่าเป็นจำนวนตัวหาร |
| H.1 | `{10 \choose 3}`, `_{10}C_3` | `\binom{10}{3}`, `comb(10,3)` |
| H.4, G.5 | `C_5`, `S(5,2)`, `!5`, `F_{10}` | `catalan(5)`, `fibonacci(10)` |
| C.6 | `\pi^2`, `\pi (5)^2`, `\frac43\pi (3)^3`; `\pi\cdot 5^2-\pi\cdot 3^2` แบบไม่เว้นวรรค | `\pi \cdot 5^2`, ผลต่างเดียวกันแบบเว้นวรรค |
| I.1 | ผลคูณของกำลังทศนิยมที่ไม่มีเครื่องหมาย `10 (0.3)^2` | แบบเดียวกันที่มี `\cdot` |
| ทุกช่อง (แบบเฉลย MATH-500) | สายสมการจัดแนว `&= ...` ที่ด้านซ้ายอยู่บรรทัดก่อน | สายสมการในบรรทัดเดียว |

จำนวนคละ (A.6) ถูกปฏิเสธโดยตั้งใจ: `2\frac13` อ่านเป็นผลคูณได้ด้วย จึงไม่มีค่าที่จริงในทุกการอ่าน การปฏิเสธนี้คงไว้

#### ข้อความในเอกสารที่พบว่าไม่จริงเมื่อลองรัน

| ที่ | ข้อความ | สิ่งที่โค้ดทำเมื่อ 2026-11-25 |
|---|---|---|
| `docs/compute.md` หัวข้อ "Inline bridge" (และ docstring ของ `tools/igc/exactexpr.py`) | "pi นอกมุม รากของราก รากที่สามที่ไม่ลงตัว ... ถูกปฏิเสธ" | pi ถูกอ่าน: `\pi \cdot 5^2` -> `25\pi`, `60\cdot\frac{\pi}{180}` -> `\frac{\pi}{3}` (exactexpr ทำงานใน Q(sqrt)[pi, 1/pi]) รากซ้อนถูกถอด: `\sqrt{3+2\sqrt2}` -> `1+\sqrt2`, `\sqrt{2+\sqrt3}` -> `\frac{\sqrt2+\sqrt6}{2}` รากที่สามที่ไม่ลงตัวได้ทศนิยมตัด: `\sqrt[3]{54}` -> `3.7797...` (ตรงกับที่ `docs/inject.md` เขียน) |
| แผนแม่บท C6 | `8/4 * 10^2` ได้ 1/50 | ยืนยัน: ตัวอ่าน `=` ใส่ `0.02`; `100000/12989 * 10^-5` -> `10000000000/12989` ในแบบ LaTeX `\frac{8}{4} \cdot 10^2` -> 200 (ถูก) |
| `docs/compute.md` แผนแม่บท C1 | 387 การดำเนินการ เข้าถึงจากข้อความได้ 18 | ยืนยันทั้งสองตัวเลข (`registry()` 387; `_CALLS`, `_GATED_OP` และ `mat_det` ระบุ 18 การดำเนินการที่ต่างกัน) แต่ exactexpr เข้าถึงได้มากกว่านั้นด้วยโค้ดของมันเองนอก registry (ราก ตรีโกณ ลอการิทึม ผลบวก ผลคูณ กำลังมอดุโล แฟกทอเรียล ทวินาม เลขฐาน ทศนิยมซ้ำ pi) จำนวนการดำเนินการใน registry ที่เข้าถึงได้จึงต่ำกว่าสิ่งที่ข้อความเข้าถึงจริง หน้านี้จึงนับการเข้าถึงต่อช่องแทน |
| docstring ของ `tools/igc/unified_detect.py` | "6-module mathbackend with 382 operations" | 387 |

รายการเหล่านี้ต้องมีแถว errata และแก้เอกสาร ซึ่งอยู่นอกขอบเขตของหน้านี้ (เพิ่มเอกสารใหม่ได้ฉบับเดียว) และอยู่ใน "ลำดับงาน" ขั้น W0

### 3. การสำรวจบนข้อความจริง (แว่นขยายเท่านั้น)

**นับอะไร** ทุกบรรทัดที่มีความสัมพันธ์: `=`, `\approx` / `≈`, `\equiv` / `≡`, ความสัมพันธ์อันดับ (`<`, `>`, `\le`, `\ge`, `≤`, `≥`), `\ne`,
`\in`, `\implies` / `\Rightarrow` / `\iff` แต่ละความสัมพันธ์ถูกอ่านแบบที่ stream จะอ่าน คือใช้ข้อความทั้งหมดก่อนหน้า (6,000 อักขระสุดท้าย)
ด้วยตัวอ่านของวันนี้สำหรับความสัมพันธ์นั้น สี่ชนิดหลังไม่มีตัวอ่าน แต่ละบรรทัดถูกจัดเข้าหนึ่งกลุ่มของอนุกรมวิธานตามสัญกรณ์แรกที่พบ เรียงตามลำดับตายตัว
(แคลคูลัส เวกเตอร์และเมทริกซ์ เชิงซ้อน ตรีโกณ เซตและตรรกะ การนับ ความน่าจะเป็น สถิติ ลำดับ ทฤษฎีจำนวน เรขาคณิต พิกัด ลอการิทึม หน่วยและร้อยละ
ฟังก์ชัน พหุนามและสมการ สัญลักษณ์อื่น จำนวนล้วน) เมื่อตัวอ่านไม่คืนอะไร ช่วงระหว่างความสัมพันธ์ก่อนหน้ากับความสัมพันธ์นี้ให้เหตุผล ตามลำดับนี้:
สายสมการจัดแนว (`&=`) คำตอบในกล่อง จำนวนเดี่ยว สัญกรณ์แคลคูลัส สัญกรณ์เซต tuple / เวกเตอร์ / เมทริกซ์ คำ ชื่ออย่างเดียว (การผูกค่าหรือนิยาม:
`x`, `a_n`, `f(x)`, `AB`) ตัวแปรอิสระในนิพจน์ หน่วย `i` อย่างเดียว pi หรือฟังก์ชันที่ไม่มีค่าแม่นตรงที่นั่น จุดไข่ปลา และสุดท้ายนิพจน์จำนวนปิดที่กฎ
ของตัวอ่านปฏิเสธ

**ข้อควรระวัง** กลุ่มและเหตุผลอ่านจากสัญกรณ์ด้วยคำสำคัญ จึงเป็นค่าประมาณ: `i` ที่ใช้เป็นดัชนีตกไปอยู่ใน "เชิงซ้อน" เครื่องหมายคำพูด (`'n'`)
ตกไปอยู่ใน "สัญกรณ์แคลคูลัส" ความคิดที่เก็บไว้มีค่าที่ MIP steer อยู่แล้ว การอ่านในนั้นจึงรวมค่าที่ MIP ใส่เอง การอ่านในที่นี้ไม่ได้ตรวจว่าตรงกับค่าที่
เขียนถัดไป การตรวจนั้นทำโดย audit (`docs/compute.md`) สาขาของ MATH-500 ไม่มีแคลคูลัส ห้ามใช้สิ่งใดในส่วนนี้กำหนดกฎ

#### ความคิดที่เก็บไว้ (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti; `results/token-channel/{dev1,dev2,miss1}/{a,b}`)

144 คำตอบ: โจทย์เลขคณิต 124 ข้อ และโจทย์แข่งขัน 20 ข้อ (MATH-500 ระดับ 5) ใช้เฉพาะความคิดก่อน `</think>`

| ความสัมพันธ์ | ทั้ง 144: ทั้งหมด | อ่านได้ | เลขคณิต 124: ทั้งหมด | อ่านได้ | แข่งขัน 20: ทั้งหมด | อ่านได้ |
|---|---|---|---|---|---|---|
| `=` | 51,443 | 26,114 (50.8 %) | 36,607 | 24,106 (65.9 %) | 14,836 | 2,008 (13.5 %) |
| `\approx` | 1,831 | 939 (51.3 %) | 965 | 826 | 866 | 113 |
| `\equiv` | 128 | 33 | 126 | 33 | 2 | 0 |
| `<`, `\le`, `>`, `\ge` | 1,243 | ไม่มีตัวอ่าน | 69 | | 1,174 | |
| `\ne` | 523 | ไม่มีตัวอ่าน | 33 | | 490 | |
| `\in` | 513 | ไม่มีตัวอ่าน | 9 | | 504 | |
| `\implies`, `\iff` | 467 | ไม่มีตัวอ่าน | 57 | | 410 | |

ทำไมตัวอ่าน `=` ไม่ให้ค่า (ปฏิเสธ 25,329 แห่ง):

| เหตุผล | ทั้งหมด | เลขคณิต 124 | แข่งขัน 20 |
|---|---|---|---|
| ชื่ออย่างเดียว: การผูกค่าหรือนิยาม (`q =`, `f(x) =`) | 10,150 | 5,099 | 5,051 |
| ตัวแปรอิสระในนิพจน์ | 8,609 | 2,476 | 6,133 |
| จำนวนเดี่ยว (ไม่มีอะไรให้คำนวณ) | 2,435 | 2,372 | 63 |
| นิพจน์จำนวนปิดที่กฎปฏิเสธ (echo การแยกส่วน หลักของการหารยาว หางของนิพจน์ที่ยาวกว่า) | 1,139 | 962 | 177 |
| ไม่มีอะไรก่อนความสัมพันธ์ | 851 | 789 | 62 |
| คำ | 743 | 539 | 204 |
| pi หรือฟังก์ชันที่ไม่มีค่าแม่นตรงที่นั่น (`\cot^{-1}(-1)`, `\sin(2.8)`) | 427 | 1 | 426 |
| tuple เวกเตอร์ หรือเมทริกซ์ | 327 | 1 | 326 |
| หน่วย `i` กับตัวเลข | 305 | 0 | 305 |
| สัญกรณ์แคลคูลัส (ในคำตอบเลขคณิตส่วนใหญ่เป็นเครื่องหมายคำพูด) | 167 | 126 | 41 |
| สัญกรณ์เซต จุดไข่ปลา อื่น ๆ | 176 | 136 | 40 |

ตามกลุ่ม `=` อ่านได้ / ทั้งหมด: เลขคณิต 22,572 / 27,481; สัญลักษณ์อื่น 2,550 / 13,779; ตรีโกณ 190 / 3,189; เชิงซ้อน 14 / 2,219;
พหุนามและสมการ 69 / 1,545; ความน่าจะเป็น 56 / 568; ลำดับ 146 / 483; ทฤษฎีจำนวน 270 / 458; เรขาคณิต 10 / 433; เวกเตอร์และเมทริกซ์
38 / 414; การนับ 153 / 352; หน่วย 29 / 89; พิกัด 8 / 69; แคลคูลัส 0 / 59; ลอการิทึม 3 / 46; ฟังก์ชัน 3 / 40

**การปฏิเสธ `\approx`** จาก 892 แห่ง 472 แห่งมีด้านซ้ายปิดที่มีราก pi ลอการิทึม หรือฟังก์ชันตรีโกณ (`\sqrt{989}`, `24\sqrt{17}`, `\pi - 0.34`,
`\ln(1.01)`, `\sin(2.8)`) เพราะตัวอ่าน `\approx` ใช้ mathexpr อย่างเดียว ใน 472 แห่งนี้ exactexpr ให้ช่วงค่าแม่นตรงได้ 276 แห่ง (รากและ pi)
`symbolic.evaluate_numeric` ให้ค่าได้อีก 121 แห่งหลังเขียนใหม่เป็นแบบธรรมดา และ 75 แห่งต้องอ่านตรีโกณผกผันหรือองศาก่อน (`\tan^{-1}(5.8)`,
`\sin(20^\circ)`) นี่คือกลุ่มค่าเดียวที่ใหญ่ที่สุดที่การสำรวจแสดงว่าโค้ดที่มีอยู่คำนวณได้แล้ว

#### เฉลยอ้างอิงของ MATH-500 (มนุษย์เขียน 500 ข้อ; อ่านอย่างเดียว ไม่ได้คัดลอกอะไร)

| วิชา | เฉลย | `=` | อ่านได้ | สัดส่วน |
|---|---|---|---|---|
| Prealgebra | 82 | 254 | 104 | 40.9 % |
| Algebra | 124 | 735 | 160 | 21.8 % |
| Number Theory | 62 | 184 | 98 | 53.3 % |
| Counting & Probability | 38 | 104 | 56 | 53.8 % |
| Geometry | 41 | 368 | 56 | 15.2 % |
| Intermediate Algebra | 97 | 992 | 74 | 7.5 % |
| Precalculus | 56 | 513 | 25 | 4.9 % |
| **ทั้งหมด** | **500** | **3,150** | **573** | **18.2 %** |

การปฏิเสธ `=` (2,577 แห่ง): ตัวแปรอิสระ 1,012; ชื่ออย่างเดียว 850; สายสมการจัดแนว (`&=`) 240; คำ 161; tuple เวกเตอร์ หรือเมทริกซ์ 102;
จำนวนเดี่ยว 77; นิพจน์จำนวนปิดที่กฎปฏิเสธ 71 (`\frac12` แบบไม่มีปีกกา จำนวนคละ `\cancel` `{6 \choose 2}` ผลคูณค่าตรีโกณที่ลงตัวเมื่อรวมกันเท่านั้น);
pi หรือฟังก์ชันที่ไม่มีค่าแม่นตรง 31 (`\cos 20^\circ + \cos 100^\circ + \cos 140^\circ`, `\log_2 5 \cdot \log_5 8`); หน่วย `i` 12; อื่น ๆ 21 ความสัมพันธ์อื่น:
ความสัมพันธ์อันดับ 327, `\equiv` 78 (อ่านได้ 7), `\implies` 69, `\ne` 16, `\in` 13, `\approx` 8 (อ่านได้ 1)

ตามกลุ่ม `=` อ่านได้ / ทั้งหมด: สัญลักษณ์อื่น 69 / 565; พหุนามและสมการ 32 / 431; ตรีโกณ 33 / 314; ทฤษฎีจำนวน 93 / 266; เรขาคณิต 76 / 240;
พิกัด 28 / 237; เลขคณิต 70 / 227; ฟังก์ชัน 31 / 173; เชิงซ้อน 9 / 134; ลำดับ 13 / 132; หน่วยและร้อยละ 35 / 124; เวกเตอร์และเมทริกซ์
3 / 104; การนับ 47 / 97; ความน่าจะเป็น 14 / 35; สถิติ 15 / 28; ลอการิทึม 4 / 20; เซต 1 / 17

**การสำรวจบอกอะไร และบอกแค่นั้น** ที่ใดที่ข้อความเป็นจำนวนปิด MIP อ่านได้ (สองในสามของ `=` ในความคิดเชิงเลขคณิต ครึ่งหนึ่งในเฉลยของวิชาที่ส่วนใหญ่
เป็นตัวเลข) ที่ใดที่คณิตศาสตร์เกี่ยวกับวัตถุอื่นนอกจากจำนวน ด้านซ้ายของ `=` เป็นสัญลักษณ์หรือชื่อในสามจากสี่กรณี และที่นั่นปัญหาไม่ใช่การอ่าน แต่เป็นว่า
software รู้อะไรได้: ค่าที่ผูกไว้ก่อน (ตารางการผูกค่า D3) เอกลักษณ์ (จริงทุกค่า) เซตคำตอบของสมการ หรือความสมมูลของขั้นตอน ความสัมพันธ์อื่น
นอกจาก `=` (ความสัมพันธ์อันดับ `\ne` `\in` `\implies`: 2,746 แห่งในความคิด 425 แห่งในเฉลย) ไม่มีตัวอ่านเลย

### 4. กลไกที่อาจครอบคลุมแต่ละกลุ่มที่ยังไม่ครอบคลุม

ทุกกลไกด้านล่างระบุด้วยคณิตศาสตร์: software รู้อะไรได้แม่นตรง และ MIP จะทำอะไรกับมัน การกระทำมีสามแบบ:

- **steer**: ผลมีค่าเดียว (จำนวนหนึ่งตัว หรือ tuple รูปมาตรฐานหนึ่งตัว) MIP steer token ที่สะกดค่านั้นในความคิด เหมือนวันนี้
- **ตรวจ (check)**: บรรทัดเป็นข้อกล่าวอ้าง (เอกลักษณ์ ความสัมพันธ์ ขั้นตอน) software บอกว่าจริง เท็จ หรือไม่ทราบ และทำอะไรเฉพาะเมื่อ "เท็จ" ในทุก
  การอ่าน ตามกฎ 2026-11-25: ถอยกลับไปที่บรรทัดที่เท็จแล้ว steer ค่าที่ผิด (D2) ผลที่มีหลายรูปตรวจได้อย่างเดียวเสมอ
- **พิสูจน์ด้วยโปรแกรมของตัวเอง (verify)**: software เขียนและรันการตรวจของตัวเอง (แทนรากกลับ ทดสอบเอกลักษณ์ที่จุดสุ่ม ทดสอบข้อกล่าวอ้างกับกรณีเล็ก)
  ไม่มีโค้ดของโมเดลรัน (G1)

ด่านร่วมของทุกกลไก: (1) กรณีที่สร้างตาม วัตถุ x การดำเนินการ x สัญกรณ์ จากไวยากรณ์ของสัญกรณ์ โดยมี MathBackend เป็น oracle (T8) ทุกกรณีถูก
หรือถูกปฏิเสธ; (2) replay บนข้อความที่เก็บไว้ (`tools/igc/sim_replay.py`): อ่านผิดเป็นศูนย์ ทุกการกระทำอ่านด้วยมือ ไม่มีการกระทำบนบรรทัดที่โมเดล
แค่ลอง (`?`, "if", "maybe") `vllm_refused` เป็น 0; (3) fork test ที่จุดกระทำ (prefix เดียวกัน มีและไม่มี สุ่มตัวอย่าง); (4) frozen set วัดครั้งเดียว

| # | กลไก | ช่อง | software รู้อะไรได้แม่นตรง | การกระทำ |
|---|---|---|---|---|
| M1 | ทศนิยมของนิพจน์ปิดค่าอตรรกยะ | A.17, N.2, A.22 | ค่าเป็นช่วง ละเอียดกี่หลักก็ได้ (ช่วงใน Q(sqrt)[pi] ของ exactexpr; `evaluate_numeric` สำหรับลอการิทึมและตรีโกณ) | steer หลัง `\approx` |
| M2 | ขยายสัญกรณ์ภายในช่องที่ครอบคลุม | ตารางช่องโหว่ด้านบน; C.7 (`\ln e^k`, `e^{\ln a}`) | ค่าเดียวกับวันนี้ | steer |
| M3 | ความสัมพันธ์ปิดอื่นนอกจาก `=` | A.18, B.17, R.3, ข้อกล่าวอ้าง `\equiv` | ความจริงของ `a < b`, `a \ne b`, `a \equiv b \pmod m`, `x \in [p, q]`, `N = d x q + r` | ตรวจ |
| M4 | การดำเนินการที่มีชื่อบนจำนวนและวัตถุที่เขียนออกมา | A.15, A.19, A.25, B.2, B.3, B.10, B.11, B.13-B.16, D.4, E.3, E.5, E.6, G.2, G.6, G.7, J.1-J.4, K.1-K.3, K.5-K.8, L.1, L.2, L.4-L.6, M.3, O.1-O.3, O.6-O.8, Q.8, R.2 | ค่าของ `mean(2,4,9)`, `d((1,2),(4,6))`, `(1,2,3)\cdot(4,5,6)` ผลคูณเมทริกซ์ ผลรวมหลักของ 1024, 1/7 เป็น `0.\overline{142857}` | steer (S); ตรวจข้อกล่าวอ้างการแยกตัวประกอบ (M) |
| M5 | จำนวนเกาส์: เลขคณิตเชิงซ้อนแม่นตรง | P.1-P.3 บางส่วนของ P.4, P.5 | `(2+3i)(1-i) = 5+i`, `\|3+4i\| = 5`, `i^{2023} = -i` ใน Q(sqrt)(i) | steer รูปมาตรฐาน `a+bi` |
| M6 | แคลคูลัสที่มีตัวแปรผูก | Q.1, Q.3, Q.5, G.3 | จำนวนที่ลิมิตปิด อินทิกรัลจำกัดเขต ผลบวกอนันต์ หรืออนุพันธ์ที่จุดมีค่าเท่ากับ | steer ค่าแม่นตรงเมื่ออยู่ในฟิลด์ ไม่เช่นนั้นหลัง `\approx` |
| M7 | เซตคำตอบ | B.8, B.9, B.12, D.1, D.3, D.5, D.6, D.8, D.10, F.6, P.5 | เซตคำตอบ (`symbolic.solve` ตรวจแต่ละคำตอบโดยแทนค่า) | verify: แทนรากของโมเดลกลับ; steer คำตอบที่มีเพียงหนึ่ง |
| M8 | เอกลักษณ์และขั้นตอนที่สมมูล | C.1-C.3, C.5, E.2, E.4, F.2, G.4, L.3, Q.2, Q.4, Q.6 | `A = B` จริงทุกค่าหรือไม่; สมการสองสมการมีเซตคำตอบเดียวกันหรือไม่ | ตรวจ verify ที่จุดสุ่ม |
| M9 | ค่าที่ผูกไว้ในข้อความ | C.4, E.1, F.1 | ค่าของนิพจน์เมื่อทุกสัญลักษณ์มีค่าเดียวที่ข้อความผูกไว้ | ตรวจก่อน; steer หลังผ่านด่านที่วัดแล้วเท่านั้น |
| M10 | การดำเนินการใหม่ใน backend | D.7, D.9, D.11, D.12, F.3-F.5, F.7, I.2, K.4, L.7, M.1, M.2, N.3, N.5, N.6, O.4, P.1-P.4, Q.7, R.1, R.5, S.1-S.4 | ตามการดำเนินการ ด้านล่าง | ตามการดำเนินการ |
| M11 | วัตถุที่โมเดลระบุเป็นคำ ตาราง หรือรายการ | H.5-H.7, I.3-I.7, R.4, T.1-T.3 | จำนวนนับ ความน่าจะเป็น หรือค่าที่ดีที่สุดของวัตถุจำกัด เมื่อวัตถุถูกเขียนอย่างเป็นทางการ (รายการเงื่อนไข รายการเส้นเชื่อม การแจกแจงพร้อมพารามิเตอร์) | verify ด้วยโปรแกรมของตัวเอง (นับอิสระ กรณีเล็ก); steer เฉพาะการแจกแจงที่มีชื่อพร้อมพารามิเตอร์ที่เขียน |

**M1. ทศนิยมของนิพจน์ปิดค่าอตรรกยะ** *คณิตศาสตร์:* นิพจน์ปิดที่มีราก pi ลอการิทึม หรือตรีโกณที่อาร์กิวเมนต์เป็นตัวเลขมีค่าจริงค่าเดียว ช่วงกว้าง
10^-30 กำหนดเลขนัยสำคัญ 10 ตัวแรกได้ เว้นแต่ค่าอยู่บนขอบของการปัด ซึ่งจะไม่ใส่ค่า ทศนิยม 10 หลักนัยสำคัญหลัง `\approx` จริงในทุกการอ่านของ
`\approx` ซึ่งเป็นกฎที่ `--approx-put` ใช้อยู่แล้ว *ต้องอ่าน:* นิพจน์ปิดก่อน `\approx` ที่ exactexpr อ่านได้ บวกตรีโกณผกผันและองศาทศนิยม *ต้องปฏิเสธ:*
ตัวแปรอิสระ ค่าที่หลักยังไม่นิ่ง นิพจน์ที่โมเดลแค่ลอง *ความเสี่ยง:* โมเดลอาจหมายถึงค่าประมาณหยาบกว่า (`\approx 34000`) ก็ยังจริง เรเดียนหรือองศา:
เครื่องหมายองศาหรือข้อความที่ทำงานเป็นองศาเป็นตัวตัดสิน เหมือนตรีโกณแม่นตรงวันนี้ ถ้าไม่มีทั้งสองอย่าง มุมทศนิยมเป็นเรเดียน *ด่าน:* กรณีที่สร้าง
เทียบกับ `evaluate_numeric` ที่ 40 หลัก; replay บน 472 แห่งที่ถูกปฏิเสธที่นับไว้ข้างบน

**M2. ขยายสัญกรณ์** *คณิตศาสตร์:* ช่องโหว่แต่ละแห่งคือสัญกรณ์ของการดำเนินการที่คำนวณได้แล้ว การอ่านต้องเป็นแบบที่สัญกรณ์กำหนด (`\frac12` แบบไม่มี
ปีกกาคือ 1/2; `{n \choose k}` และ `_nC_k` คือทวินาม; `\ln e^k = k`; `\text{lcm}` คือ ค.ร.น.) *ต้องปฏิเสธ:* `C_5` และ `S(5,2)` เว้นแต่ข้อความระบุว่า
เป็นจำนวนคาตาลันหรือสเตอร์ลิง (ด่านเดียวกับ `C(n,k)` วันนี้: ตัวอักษรที่มีดัชนีหมายถึงอย่างอื่นได้) `!5` เฉพาะที่ต้นพจน์ สายสมการจัดแนวเฉพาะเมื่อ
บรรทัดก่อนจบด้วยด้านขวาและบรรทัดนี้ขึ้นต้นด้วย `&=` *ความเสี่ยง:* การอ่านสายสมการใช้ด้านขวาของบรรทัดก่อนเป็นด้านซ้ายของบรรทัดนี้ ต่อผิดจะใส่ค่าผิด
*ด่าน:* กรณีที่สร้างต่อสัญกรณ์; replay ต้องแสดงว่าค่าที่ใส่ไว้แล้วทุกค่าที่เก็บไว้ไม่เปลี่ยนเลย

**M3. ความสัมพันธ์ปิดอื่นนอกจาก `=`** *คณิตศาสตร์:* สำหรับจำนวนปิด a และ b, `a < b`, `a \le b`, `a \ne b` ตัดสินได้แม่นตรง; `a \equiv b \pmod m`
ตัดสินโดย m หาร a - b ลงตัว; `N = d x q + r` ที่ `0 \le r < d` มี (q, r) ที่ถูกเพียงคู่เดียว; `x \in [p, q]` ตัดสินด้วยการเปรียบเทียบสองครั้ง
*การกระทำ:* ตรวจอย่างเดียว ความสัมพันธ์ไม่มีค่าให้ steer และความสัมพันธ์ที่เท็จไปที่ D2 (ถอยกลับและ steer ตัวเลขที่ผิด เฉพาะรูปที่ D8 นิยาม)
*ต้องอ่าน:* ทั้งสองด้านปิด modulus ถูกระบุครั้งเดียวในบรรทัดหรือใกล้ ๆ (กฎของตัวอ่าน `\equiv`) *ต้องปฏิเสธ:* ด้านที่มีสัญลักษณ์ สมมติฐาน (`if`,
`suppose`, `?`) สายอสมการ `a < b < c` ที่อ่านทีละคู่ *ความเสี่ยง:* D1 แสดงว่าบรรทัดเท็จมักเป็นแค่การลอง คำตัดสินจึงต้องมี "ยืนยันแล้ว"
*ด่าน:* replay ของ D1 ที่ขยายไปยังความสัมพันธ์เหล่านี้: นับเท็จ อ่านทุกแห่ง ก่อนกระทำใด ๆ

**M4. การดำเนินการที่มีชื่อบนจำนวนที่เขียนออกมา** *คณิตศาสตร์:* ค่าเฉลี่ย มัธยฐาน ความแปรปรวนของรายการที่เขียน ระยะทางและจุดกึ่งกลางของจุดที่
เขียน ผลคูณจุดและผลคูณไขว้ของ tuple ที่เขียน ผลคูณ กำลัง ตัวผกผันของเมทริกซ์ที่เขียน ผลรวมหลักของจำนวนเต็มที่เขียน การกระจายทศนิยมของเศษส่วน
พร้อมชุดซ้ำ (I2) จำนวนในฐาน b ทั้งหมดมีค่าเดียว การแยกตัวประกอบมีหลายรูปตามลำดับ จึงตรวจ `360 = 2^3 \cdot 3^2 \cdot 5` (ผลคูณเท่ากับ N และ
ทุกตัวประกอบเป็นจำนวนเฉพาะ) *ต้องอ่าน:* สัญกรณ์ของการดำเนินการที่ทุกอาร์กิวเมนต์เป็นจำนวนปิด *ต้องปฏิเสธ:* ชื่ออย่างเดียว (`\bar{x}` ที่ไม่มีรายการ
ในบรรทัด) จุดที่ตั้งชื่อด้วยตัวอักษรซึ่งพิกัดอยู่ที่อื่น (นั่นคือ M9) tuple ที่อาจเป็นช่วง (`(1, 2)` หลังคำว่า "interval" หรือกับ `\in`) *ความเสี่ยง:*
`(1,2,3)\cdot(4,5,6)` เป็นผลคูณจุดเฉพาะระหว่างเวกเตอร์ ตัวอ่านต้องเห็น tuple สองตัว *ด่าน:* ด่านร่วม มวลในการสำรวจน้อย (เวกเตอร์และเมทริกซ์
414 `=` ใน 20 คำตอบ) กรณีที่สร้างจึงรับภาระการพิสูจน์ส่วนใหญ่

**M5. จำนวนเกาส์** *คณิตศาสตร์:* Q(sqrt 2, sqrt 3, ...)(i) เป็นฟิลด์ ทุกนิพจน์ปิดในนั้นมีรูปมาตรฐานเดียว `a + bi` ที่ a, b อยู่ในฟิลด์จริง จึง steer ได้
`|a+bi| = sqrt(a^2+b^2)`, `\bar z`, กำลังของ i ตาม n mod 4 *ต้องอ่าน:* `i` เป็นจำนวนเฉพาะที่ข้อความทำให้ i เป็นหน่วยจินตภาพแล้ว (`i^2 = -1`,
"complex", "imaginary", `a + bi` ที่มีตัวเลข) *ต้องปฏิเสธ:* `i` เป็นดัชนี (`\sum_{i=1}`, `\prod_{i}`, `x_i`) `i` ที่ถูกผูกค่า *ความเสี่ยง:* การสำรวจพบ
บรรทัด `\prod_{i` และ `\sum_{i` ในคำตอบเดียวกับเลขคณิตเชิงซ้อน ด่านเรื่อง `i` ที่เป็นดัชนีคือความเสี่ยงทั้งหมด *ด่าน:* กรณีที่สร้างเทียบกับ `complex`
ที่ส่วนประกอบเป็น Fraction; replay นับทุก `i` ที่ถูกอ่านเป็นจำนวนและอ่านทุกแห่ง

**M6. แคลคูลัสที่มีตัวแปรผูก** *คณิตศาสตร์:* ใน `\int_a^b f(x)\,dx`, `\lim_{x\to a} f(x)`, `\sum_{k=0}^{\infty} t_k` และ `f'(a)` ที่เขียน f ออกมา
ตัวแปรถูกผูกโดยตัวดำเนินการ ไม่ใช่ตัวแปรอิสระ นิพจน์จึงปิดและมีค่าเป็นจำนวนเดียว backend คำนวณได้ (`integrate_definite`, `limit`,
`sum_closed`, `diff` แล้ว `evaluate`) *การกระทำ:* steer ค่าแม่นตรงเมื่ออยู่ในฟิลด์ของ exactexpr (`\frac13`, `\frac{\pi}{4}`) ค่านอกฟิลด์ (`\ln 2`, `e`)
steer เฉพาะเป็นทศนิยมหลัง `\approx` และหลัง `=` ทำได้แค่ตรวจ เพราะการสะกดเป็นทางเลือก *ต้องอ่าน:* ขอบเขตของตัวดำเนินการ (ตัวถูกอินทิเกรตถึง `dx`
อาร์กิวเมนต์ของลิมิต) *ต้องปฏิเสธ:* `f` ที่ข้อความนิยาม เว้นแต่ M9 ผ่าน อินทิกรัลไม่ตรงแบบที่ลู่ออก ลิมิตที่ไม่มีอยู่ (backend บอกได้ จึงไม่ใส่อะไร)
*ความเสี่ยง:* ข้อความที่เก็บไว้แทบไม่มีแคลคูลัส (59 `=` ใน 20 คำตอบ; MATH-500 ไม่มีเลย) การพิสูจน์จึงพึ่งกรณีที่สร้าง *ด่าน:* กรณีที่สร้างพร้อม
การตรวจของ backend เอง (ปฏิยานุพันธ์ถูกหาอนุพันธ์กลับ) แล้วชุดที่มีแคลคูลัสซึ่งสุ่มใหม่

**M7. เซตคำตอบ** *คณิตศาสตร์:* สมการพหุนาม กรณฑ์ ตรรกยะ ค่าสัมบูรณ์ หรือเอกซ์โพเนนเชียลตัวแปรเดียว มีเซตคำตอบจริงจำกัดที่ backend หาได้แม่นตรง
(แต่ละคำตอบตรวจด้วยการแทนค่า) ระบบเชิงเส้นมีคำตอบเดียว หนึ่งเส้น หรือไม่มี สมภาคเชิงเส้นมีหนึ่งชั้นมอดุโล m/g *การกระทำ:* verify: เมื่อโมเดล
เขียน `x = v` แทน v กลับในสมการ (แม่นตรง) ค่าที่ไม่สอดคล้องเท็จในทุกการอ่าน steer เฉพาะคำตอบที่มีเพียงหนึ่ง (สมการเชิงเส้น ระบบที่มีคำตอบเดียว
ชั้นของสมภาค) ไม่ steer เซตทั้งเซต เพราะลำดับและรูปของรายการเป็นของโมเดล *ต้องอ่าน:* สมการอยู่ในบรรทัดเดียวกันหรือไม่กี่บรรทัดก่อน มีตัวแปรเดียว
นอกนั้นปิด *ต้องปฏิเสธ:* รากที่โมเดลเขียนเป็นหนึ่งในหลายราก (`x = 2` หรือ `x = 3`): ตรวจแต่ละตัว ไม่เติมรายการให้ครบ *ความเสี่ยง:* รากเกินที่
โมเดลยังไม่ตัดทิ้งไม่ใช่ความผิดพลาด การตรวจรายงาน "ไม่ใช่คำตอบ" และการกระทำรอรูปของ D2 *ด่าน:* สมการที่สร้างต่อตระกูล; replay นับบรรทัด
`x =` หลังสมการในคำตอบโจทย์แข่งขัน

**M8. เอกลักษณ์และขั้นตอนที่สมมูล** *คณิตศาสตร์:* นิพจน์พหุนามหรือตรรกยะสองนิพจน์เท่ากันเป็นฟังก์ชันก็ต่อเมื่อรูปมาตรฐานตรงกัน (`symbolic.equal`)
สำหรับนิพจน์อื่น ผลต่างที่จุดตรรกยะสุ่มพิสูจน์ "ไม่ใช่เอกลักษณ์" ได้ และการตรงกันที่หลายจุดเป็นหลักฐาน ไม่ใช่การพิสูจน์ ขั้นระหว่างสมการสองสมการ
สมมูลเมื่อเซตคำตอบตรงกัน *การกระทำ:* ตรวจอย่างเดียว ผลที่มีหลายรูปไม่ถูก steer (ผลต่าง 207 แห่งที่วัดนอกตัวอย่าง `AGENTS.md`) *ต้องอ่าน:*
สายการเขียนใหม่ (`expr = expr = expr`) ที่ไม่มีด้านใดเป็นชื่ออย่างเดียว *ต้องปฏิเสธ:* สมการที่กำลังแก้ (`x^2 - 5x + 6 = 0` เป็นเงื่อนไข ไม่ใช่
เอกลักษณ์) นิยาม (`f(x) = ...`) บรรทัดที่มีค่าที่ผูกไว้เกี่ยวข้อง *ความเสี่ยง:* นี่คือการอ่านที่ยากที่สุด: `=` ตัวเดียวกันเป็นเอกลักษณ์ เงื่อนไข หรือ
นิยามก็ได้ และมีแต่การให้เหตุผลที่บอกว่าเป็นแบบใด จะกระทำเมื่อ "เท็จ" เฉพาะเมื่อบรรทัดเป็นสายการเขียนใหม่ที่เริ่มจากนิพจน์ก่อนหน้า *ด่าน:* C2
(งบงานของ `canon`) ก่อน; เอกลักษณ์ที่สร้างพร้อมฝังความผิดหนึ่งแห่ง; replay นับคำตัดสินตามชนิดและอ่านทุก "เท็จ"

**M9. ค่าที่ผูกไว้ในข้อความ** *คณิตศาสตร์:* เมื่อข้อความผูกทุกสัญลักษณ์ของนิพจน์กับค่าเดียว (`x = 3`, `f(y) = 2y + 1`) นิพจน์มีค่าเดียว
*การกระทำ:* ตรวจก่อน (D3) การ steer ค่าที่นี่ถูกวัดแล้วและไม่สร้างสำหรับการแทนค่าในบรรทัดเดียวกัน ค่าของ `f(3)` หลังนิยามเป็นอีกกรณีหนึ่ง และจะ
steer ได้หรือไม่เป็นการตัดสินใจของผู้พัฒนาหลัง replay *ต้องปฏิเสธ:* สัญลักษณ์ที่ถูกผูกสองครั้ง การผูกภายในกรณี (`if x = 3`) ฟังก์ชันที่ถูกนิยามใหม่หรือ
นิยามเป็นช่วง (114 แห่งที่ต่างกันใน `docs/compute.md` รวมฟังก์ชันที่ข้อความนิยามใหม่) *ด่าน:* replay นับการตรงกับค่าที่โมเดลเขียนถัดไป ทั้งในและ
นอกตัวอย่าง เหมือนทุกรูปการใส่ค่าใหม่

**M4 ช่องที่เหลือ** การกระทำเดียวกันครอบคลุมการดำเนินการที่ backend มีและโมเดลเขียนอาร์กิวเมนต์ออกมา: ดิสคริมิแนนต์หรือผลบวกวิเอตาของพหุนามที่
สัมประสิทธิ์อยู่ในบรรทัด ความสัมพันธ์เวียนเกิดเชิงเส้นพร้อมพจน์ การถดถอยของตารางที่เขียน พื้นที่สามเหลี่ยมจากด้านหรือจุดยอดที่เขียน สมการเพลล์พร้อม
จำนวน ค่าเฉพาะของเมทริกซ์ที่เขียน การอ่านคืองานทั้งหมด: วัตถุต้องอยู่ในบรรทัด ครบ และอยู่ในสัญกรณ์ที่ตัวสร้างกรณีครอบคลุม

**M11. วัตถุที่โมเดลระบุเป็นคำ ตาราง หรือรายการ** *คณิตศาสตร์:* จำนวนการจัดเรียงภายใต้เงื่อนไขที่ระบุ ความน่าจะเป็นบนปริภูมิตัวอย่างจำกัด เส้นทาง
สั้นสุด ค่าที่ดีที่สุดของกำหนดการเล็ก ๆ: แต่ละอย่างเป็นจำนวนเดียวเมื่อวัตถุถูกกำหนดแล้ว และ backend คำนวณได้ (`csp_count`, `markov_*`,
`shortest_path`, `lp_solve`) *สิ่งที่ไม่ใช่ของ software:* การแปลงคำเป็นวัตถุคือการอ่านของโมเดล (ส่วนที่ 6) *การกระทำ:* เมื่อโมเดลเขียนวัตถุอย่าง
เป็นทางการ (รายการเงื่อนไข รายการเส้นเชื่อม `X \sim \text{Bin}(5, 0.3)`) software นับด้วยโปรแกรมของตัวเองและตรวจจำนวนของโมเดล การแจกแจงที่มี
ชื่อพร้อมพารามิเตอร์ที่เขียนมีค่าเดียวและ steer ได้ *ต้องปฏิเสธ:* วัตถุใดที่ software ต้องอนุมานจากเรื่อง *ความเสี่ยง:* จำนวนนับของวัตถุที่ผิดก็ถูก
คำนวณถูก การตรวจบอกเพียงว่าจำนวนนับของสิ่งที่เขียนถูกต้อง *ด่าน:* ด่านร่วม โดยแจกแจงกรณีเล็กเป็น oracle

**M10. การดำเนินการใหม่ใน backend** วันนี้คำนวณไม่ได้ แต่ละอย่างเป็นคณิตศาสตร์ที่มีคำตอบแม่นตรง:

| ช่อง | การดำเนินการ | คำตอบแม่นตรง | ชนิด |
|---|---|---|---|
| D.11 | เซตคำตอบของอสมการพหุนามหรือตรรกยะ | ยูเนียนของช่วงระหว่างรากจริง เครื่องหมายจากการนับของ Sturm (`isolate_real_roots` มีแล้ว) | SET: ตรวจการเป็นสมาชิก verify จุดปลาย |
| D.7, N.3, N.5, N.6 | สมการตรีโกณ ค่าตรีโกณผกผัน เอกลักษณ์ตรีโกณ ผลบวกอย่าง `\cos 20^\circ + \cos 100^\circ + \cos 140^\circ` | มุมเป็นพหุคูณตรรกยะของ pi; เอกลักษณ์โดยเขียนใหม่ใน `e^{ix}` (ฟังก์ชันตรรกยะตัวแปรเดียว) | M และ S: ตรวจ; steer ค่าหลักเฉพาะเมื่อโจทย์กำหนดองศาหรือเรเดียน |
| D.9 | ระบบไม่เชิงเส้น | รีซัลแทนต์กำจัดตัวแปรหนึ่งตัว (มีแล้ว) แล้วหาราก | SET: verify |
| D.12, Q.7, F.7 | ค่าสุดขีด จุดยอด การเพิ่มลด | จุดวิกฤตคือรากจริงของอนุพันธ์ (แม่นตรงสำหรับพหุนามและฟังก์ชันตรรกยะ) | S: steer ค่าสุดขีด; ตรวจขอบเขตที่อ้าง |
| F.3, F.4, F.5 | ฟังก์ชันผกผัน โดเมนและเรนจ์ ค่าของฟังก์ชันหลายช่วง | แม่นตรงสำหรับฟังก์ชันตรรกยะและช่วงที่มีเงื่อนไขปิด | M / SET / S |
| I.2 | P(เหตุการณ์) | เฉพาะเมื่อปริภูมิตัวอย่างเป็นรายการจำกัดที่ข้อความเขียน ไม่เช่นนั้นเป็นการอ่านของโมเดล | S: เข้าถึงได้น้อย |
| K.4, M.1, M.2 | สูตรพื้นที่และปริมาตรของรูปที่มีชื่อ | สูตรเป็นคณิตศาสตร์ ค่าเป็นเลขคณิตที่อ่านได้อยู่แล้วเมื่อเขียนออกมา | S: คุณค่าน้อย เลขคณิตครอบคลุมแล้ว |
| L.7 | จุดศูนย์กลาง รัศมี โฟกัสจากสมการภาคตัดกรวย | ทำเป็นกำลังสองสมบูรณ์ แม่นตรง | S |
| O.4, R.1 | บวกและคูณสเกลาร์เวกเตอร์; ยูเนียน อินเตอร์เซกชัน ผลต่างของเซต | ทีละส่วนประกอบ; พีชคณิตเซตบนรายการจำกัด | S, SET (ตรวจ) |
| P.1-P.4 | เลขคณิตเชิงซ้อน รูปเชิงขั้ว | ดู M5 | S / M |
| S.1, S.2 | ปริมาณที่มีหน่วย | ตารางหน่วยและตัวคูณแปลงหน่วยแม่นตรง ตรวจมิติ | S: steer ค่าพร้อมหน่วย ต้องตัดสินใจ |
| S.3, S.4 | อัตรา ดอกเบี้ย เวลาและปฏิทิน | กฎที่ระบุ; เวลา mod 60 และ 24 วันในสัปดาห์ mod 7 | S |
| R.5 | การแจงผล | ตัดสินได้เฉพาะเมื่อทั้งสองข้างเป็นความสัมพันธ์ปิด | T: ตรวจ |

### 5. ลำดับงาน

เรียงตามว่าแต่ละขั้นเปิดคณิตศาสตร์ได้มากแค่ไหน ขึ้นกับอะไร และอะไรพิสูจน์หรือหักล้างได้ถูกที่สุดก่อน **[ตัดสินใจ]** หมายถึงขั้นที่ต้องให้ผู้พัฒนา
ตัดสินใจก่อนสร้าง

| ขั้น | อะไร | ทำไมอยู่ตรงนี้ | ขึ้นกับ |
|---|---|---|---|
| W0 | แก้ C6 (ปฏิเสธ `a/b x 10^k` ที่การอ่านต่างกัน) และ replay ทุกค่าที่ใส่ที่เก็บไว้; แก้ `docs/compute.md` และ docstring ของ exactexpr (pi และการถอดรากซ้อนอ่านได้) พร้อมแถว errata | ค่าที่ผิดซึ่งรู้แล้วในตัวอ่านที่ทุกขั้นถัดไปพึ่ง; ถูกที่สุด | ไม่มี |
| W1 | commit สคริปต์ทดลองและสคริปต์สำรวจ; เปลี่ยน 158 ช่องเป็นตัวสร้างกรณี T8 (วัตถุ x การดำเนินการ x สัญกรณ์ โดย backend เป็น oracle) และรายงานความครอบคลุมต่อช่องในทุกการรัน | ทุกด่านด้านล่างเริ่มจากกรณีที่สร้าง; ตารางกลายเป็นการทดสอบที่ไม่คลาดเคลื่อน | W0 |
| W2 | M1: ทศนิยมของนิพจน์ปิดค่าอตรรกยะหลัง `\approx` | ค่าเดียว จริงในทุกการอ่าน กฎมีอยู่แล้ว (`--approx-put`) ถูกปฏิเสธ 472 แห่งในความคิดที่เก็บไว้ 397 แห่งคำนวณได้ด้วยโค้ดที่มีอยู่; พิสูจน์หรือหักล้างด้วย replay ได้ถูกที่สุด | W1 |
| W3 | M2: ช่องโหว่ของสัญกรณ์ภายในช่องที่ครอบคลุม สายสมการจัดแนวทำสุดท้าย | เปิดค่าที่คำนวณได้อยู่แล้ว; แต่ละช่องโหว่เล็ก; สายสมการคือแห่งเดียวที่มีความเสี่ยงอ่านผิดจริง | W1 |
| W4 | M3: ความสัมพันธ์ปิดอื่นนอกจาก `=` เป็นการตรวจ เชื่อมกับ D1 / D8 / D2 | 2,746 ความสัมพันธ์ในความคิด และ 425 ในเฉลยไม่มีตัวอ่าน; ตรวจอย่างเดียว ความเสี่ยงจึงอยู่ที่การกระทำ ซึ่ง D2 มีด่านอยู่แล้ว | "ยืนยันแล้ว" ของ D1, D8 |
| W5 | M4: การดำเนินการที่มีชื่อบนจำนวนที่เขียน (ค่าเฉลี่ย ระยะทาง ผลคูณจุดและไขว้ ผลคูณเมทริกซ์ ผลรวมหลัก ฐาน b ชุดซ้ำ I2) | 43 ช่องที่ backend คำนวณได้; อาร์กิวเมนต์เป็นจำนวนหรือวัตถุที่เขียนออกมา การอ่านจึงปิด | W1 |
| W6 | M5: จำนวนเกาส์ **[ตัดสินใจ: เมื่อใด `i` เป็นหน่วยจินตภาพ]** | 5 ช่อง 2,219 `=` ในกลุ่มเชิงซ้อนของ 20 คำตอบโจทย์แข่งขัน (กลุ่มเป็นค่าประมาณ); ด่านเรื่อง `i` เป็นดัชนีคือความเสี่ยงทั้งหมด | W1 |
| W7 | M6: แคลคูลัสที่มีตัวแปรผูก | 7 ช่องที่ backend คำนวณได้; ไม่มีข้อความที่เก็บไว้ให้ replay จึงต้องมีชุดใหม่ที่มีแคลคูลัส | W1 ชุดที่มีแคลคูลัส |
| W8 | M7: เซตคำตอบ verify โดยแทนรากกลับ (G1) **[ตัดสินใจ: steer คำตอบเดียว หรือตรวจอย่างเดียว]** | 10 ช่อง; การตรวจแม่นตรงและไม่ต้องอ่านวิธีของโมเดล | กฎการกระทำของ W4 |
| W9 | M8: เอกลักษณ์และขั้นตอนที่สมมูล ตรวจอย่างเดียว | มวลใหญ่ที่สุดในเฉลยมนุษย์ (ตัวแปรอิสระ 1,012 จาก 2,577 การปฏิเสธ) แต่อ่านยากที่สุด; ต้องมีงบงานของ C2 | C2, W4 |
| W10 | M9: ค่าที่ผูกไว้ในข้อความ **[ตัดสินใจ: steer `f(3)` หลังนิยาม หรือตรวจอย่างเดียว]** | ชื่ออย่างเดียวคือ 10,150 การปฏิเสธในความคิด และ 850 ในเฉลย; วัดนอกตัวอย่างหนึ่งครั้งก่อนใส่ค่าใด ๆ | D3, W1 |
| W11 | M10: การดำเนินการใหม่ใน backend ตามลำดับนี้: อสมการ (D.11) ค่าสุดขีดของพหุนาม (D.12, Q.7) ภาคตัดกรวย (L.7) พีชคณิตเซต (R.1) เวลาและปฏิทิน (S.4) เอกลักษณ์และสมการตรีโกณ (N.5, D.7) หน่วย **[ตัดสินใจ: ค่าพร้อมหน่วย]** | แต่ละอย่างเปิดหนึ่งตระกูล; อสมการก่อน เพราะชิ้นส่วนมีแล้ว และความสัมพันธ์อันดับเป็นความสัมพันธ์ที่ไม่มีตัวอ่านที่ใหญ่ที่สุด | W1, W4 |
| W12 | M11: วัตถุที่เขียนอย่างเป็นทางการ verify ด้วยการนับของ software เอง | ต้องให้โมเดลเขียนวัตถุ การเข้าถึงจึงไม่แน่นอน; โปรแกรมเดียวกับ G1 | G1, W1 |
| W13 | C1 (แผนแม่บท): ช่องที่ไม่ครอบคลุมจะคำนวณอะไรได้ในคำตอบผิดของ MATH-500 | บอกว่าช่องใดสำคัญต่อคำตอบ ไม่ใช่แค่ต่อบรรทัด; รันคู่กับ W2-W5 บน CPU ได้ | W1 |

### 6. สิ่งที่แนวทางนี้ครอบคลุมไม่ได้เลย

MIP คำนวณค่าและตรวจข้อกล่าวอ้างที่ software ตัดสินได้แม่นตรง มันไม่ให้เหตุผล และสิ่งเหล่านี้ยังเป็นของโมเดล:

- **การเลือกวิธี** ใช้เอกลักษณ์ใด แทนค่าแบบไหน แยกกรณีอย่างไร นับตรงหรือนับส่วนเติมเต็ม software ตรวจทุกขั้นของวิธีได้ แต่เลือกวิธีไม่ได้
- **การอ่านโจทย์ปัญหา** ถามปริมาณใด ตัวเลขใดไปด้วยกัน "อย่างน้อย" หรือ "แต่ละ" ผูกกับอะไร หน่วยหมายถึงอะไรในเรื่อง ตัวอ่านโจทย์อ่านเฉพาะโจทย์ที่
  ระบุการคำนวณเดียว นอกนั้นเป็นการอ่านของโมเดล
- **การพิสูจน์** "สำหรับทุก n" "มีอยู่" "น้อยที่สุด" "เป็นอตรรกยะ": software ทดสอบข้อกล่าวอ้างกับกรณีเล็กหรือจุดสุ่มและหาตัวอย่างค้านได้ ซึ่งเป็นข้อเท็จจริง
  ที่จริงและมีประโยชน์ แต่การตรงกันในหลายกรณีไม่ใช่การพิสูจน์ และ MIP ไม่เคยนำเสนอว่าเป็นการพิสูจน์
- **รูปของคำตอบ** โจทย์ต้องการเศษส่วน ทศนิยม จำนวนคละ หรือองศา อ่านจากโจทย์ (I1) ไม่ได้คำนวณ
- **รูปภาพ** จุดอยู่ที่ไหน มุมใดเท่ากัน แผนภาพแสดงอะไร: เมื่อโมเดลเขียนพิกัดหรือความยาวแล้ว software คำนวณได้ แต่รูปแบบของรูปเป็นของโมเดล
- **ค่าที่การสะกดเป็นทางเลือก** ผลที่มีหลายรูป (พหุนามที่กระจายแล้ว ปฏิยานุพันธ์ รายการรากในลำดับใดลำดับหนึ่ง) ไม่ถูก steer มีแต่ตรวจ ค่านอกฟิลด์
  แม่นตรงถูก steer เฉพาะเป็นทศนิยมหลัง `\approx`

สิ่งที่หน้านี้ไม่ได้รวม: รายการ D ของแผนแม่บท (ตัวตรวจบรรทัด `=`) เป็นด้านปฏิบัติการของ M3 และ M8 จึงไม่ทำซ้ำ งานเรื่อง loop (L) ไม่เกี่ยวกับความครอบคลุม
