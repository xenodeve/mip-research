# Constants of the detectors and readers, with their sources (2026-11-25)

This page lists every numeric constant in the run-time modules under `tools/igc/` that were added or changed between `e24f230~40` and
`9e2b803`, with the source the code gives for it. The rule (AGENTS.md, "Evidence before mechanisms"): "Every constant has its source
beside it. A number in a detector or reader (a repeat count, a length, a bound, a period) is either derived from the mathematics, the
notation or a cost argument, written where the number is, or it is listed as fixed before any data was read. A number with neither is a
threshold fitted by hand."

Scope: the new files `second_eval.py`, `stream_detect.py`, `stream_readers.py`, `algorithm_track.py`, `closed_equation.py`,
`closed_relation.py`, `repeating_decimal.py`, `symbolic_check.py`, `ambiguity.py`, `factor_fact.py`, `relation_put.py`, `answer_class.py`,
and only the added or changed lines of `exactexpr.py`, `mathexpr.py`, `approx_put.py`, `mip_planner.py`, `mip_channel.py`,
`token_trie.py`, `unified_detect.py`, `mathbackend/symbolic.py`, `mathbackend/algebra.py` and `tir4b.py`. Line numbers are at `9e2b803`.
Not listed: 0, 1, -1 as indices or steps; slice offsets of a literal's own length; list positions; truncations of logged or displayed
text (`[:30]`, `[:200]`, `[:300]`, `round(p, 6)`); counted regex quantifiers of thousands groups (`\d{3}`, `\d{1,3}`).

No numeric constant in the added lines of: `answer_class.py`, `token_trie.py`, `unified_detect.py` (docstrings and comments only),
`mathbackend/algebra.py` (reuses `ISOLATE_WORK`, no new number). No numeric flag default was added to `tir4b.py` in the range (all new
flags are switches; `--two-evaluators` takes a word).

Skipped: the tests (`test_ambiguity.py`, `test_i9_wiring.py`, `test_second_eval.py`) and fixtures (`reader_cases.py`, `relation_cases.py`,
`symbolic_check_cases.py`); the offline analysis and report tools (`coverage_matrix.py`, `coverage_judge.py`, `detect_report.py`,
`ambiguity_diff.py`, `fork_probe.py`, `symbolic_check_sim.py`): no run-time detector imports them (tir4b imports `detect_report` only to
print counts); the tooling `preflight_stamp.py` (a 30 s timeout on `git rev-parse`), `stand_in_tokenizer.py` and `vocab_json.py` (the
GPT-2 byte map, 256): no detector or reader. `ambiguity.py` is listed as asked, but at `9e2b803` only `ambiguity_diff.py` and
`test_ambiguity.py` import it.

Source kinds used below:
- **derived**: the code (a comment, the docstring of the function or the module) states the mathematics or notation the number comes from.
- **definition**: the number is the mathematical or notational definition the line implements (a prime is >= 2, a decimal digit is 0-9,
  thousands groups of 3, half a unit in rounding, a root index >= 2); the code does not say so, and the label is this page's, not the
  code's.
- **cost**: the code states a cost argument.
- **inherited**: the code says the number is ported or copied from another module; its source must be read there.
- **reason stated, not derived**: the code gives a reason that is a claim about what the model writes, neither derived nor a cost.
- **fixed before data**: listed as fixed before any data was read (none found).
- **no source found**: nothing in the code says why the number is that number. A comment that restates the number is not a source.

The column "note" is this page's, never the code's.

## second_eval.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 22 | `_CTX = Context(prec=60)` | 60 | decimal digits of a comparison with a non-rational value | **no source found** | docstring line 8 restates "60-digit decimals" |
| 212 | `q_ >= 3 and q_ % 2 == 1` | 3, odd | a bracketed fraction refused as a possible Legendre / Jacobi symbol | derived: notation (comment line 211, "the Legendre / Jacobi symbol (q odd >= 3)") | |
| 306 | `not 0 <= a <= 200` | 200 | largest n of `n!` evaluated | **no source found** | |
| 322 | `a > 10000` | 10000 | largest set size of C(a, b), P(a, b) | **no source found** | |
| 327 | `a > 10000` | 10000 | largest n of `\binom{n}{k}` | **no source found** | |
| 349 | `abs(b) > 256` | 256 | largest exponent of an exact power | **no source found** | message "not a small integer one" restates |
| 366 | `_PI` | 100 decimals | pi used in the 60-digit evaluation | **no source found** | covers prec 60 + 20 guard digits |
| 411 | `abs(b) > 256` | 256 | largest exponent in the decimal evaluation | **no source found** | |
| 419 | `abs(x) > 10 ** 6` | 10^6 | largest angle of sin/cos/tan/cot | **no source found** | |
| 422 | `c.prec += 20` | 20 | guard digits of the trig series | **no source found** | docstring "with 20 guard digits" restates |
| 427 | `eps = 10 ** -(c.prec + 2)` | prec + 2 | where the trig series stops | **no source found** | |
| 441 | `abs(bottom) < 10 ** -40` | 10^-40 | tan / cot taken as at a pole | **no source found** | |
| 592 | `check_approx(..., digits=10)` | 10 | significant digits of an `\approx` value | **no source found** | equals approx_put's DIGITS = 10; the code does not give that as the reason |
| 606 | `half = 5 * 10 ** (x.adjusted() - digits)` | half a unit | tolerance of an approximation | derived: rounding (docstring 593-594: "half a unit in the digits-th significant place ... x rounded") | |
| 624 | `n > 10 ** 12` | 10^12 | largest n of a checked `N is prime` | **no source found** | message names it "the trial-division bound"; trial division runs to 10^6 |

## stream_detect.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 37 | `CHECK_EVERY` | 16 | tokens between two repeat checks inside a line | inherited: "the engine checks every 16" | |
| 38 | `WINDOW = 4096 * 8` | 32,768 | tokens a repeat test reads back | derived: the largest read of the two ported tests (period 4,096 over 8 rounds; counting 128 x 64) | |
| 39 | `LINE_IDS` | (198, 271) | newline token ids | inherited: external_score.line_back and counting ("the 4B's own ids") | tokenizer ids of Qwen3.5-4B |
| 68 | `exact_cycle(longest=4096)` | 4096 | longest period of an exact cycle | inherited: external_score.repeating (module docstring: ported, proven against the driver by scripts/pc/stream_parity.py) | |
| 68 | `exact_cycle(rounds=20)` | 20 | rounds of an exact cycle | inherited: as above | |
| 72-74 | `period * 8`, `period <= 512` | 8, 512 | rounds past a period of 512 | inherited: as above | |
| 83 | `masked_counting(longest=128, rounds=64)` | 128, 64 | longest period and rounds of the digit-masked cycle | inherited: external_score.counting | |
| 83 | `new_share=7 / 8` | 7/8 | share of new rounds that lets a cycle go (--guard-progress) | inherited: external_score.counting | |
| 87 | `15 <= t <= 24` | ids 15-24 | tokens masked as digits | inherited: external_score.counting | the 4B's ids of the digits 0-9 |
| 128 | `LineBack(shortest=12, rounds=16)` | 12, 16 | line length and repeat count of line_back | inherited: external_score.line_back | |
| 173 | `TokenReader(tail=512)` | 512 | tokens decoded for a token reader | **no source found** | |
| 190 | `UnifiedWatch(tail=512)` | 512 | tokens decoded at a `=` | **no source found** | |

## stream_readers.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 35 | `MAX_ACTS` | 16 | step backs in one answer | **no source found** | the comment says it is a guard "never reached on the stored answers": a check after the fact, not a reason for 16 |
| 166 | `+ 2` | 2 characters | slack after a steered value's span | **no source found** | |
| 250 | `n > 10 ** 7` | 10^7 | largest n `_prime` tests | cost: "a divisor above 10^7 is no candidate of a search by hand (False, never slow)" | |

## algorithm_track.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 50 | `LINK_WINDOW` | 8 | lines across which two steps link | **no source found** | comment restates |
| 51 | `TRIAL_MIN` | 3 | distinct increasing divisors that make a trial division | **no source found** | docstring restates "three distinct divisors" |
| 52 | `MIN_N, MAX_N` | 100, 10^15 | range of a trial-divided N | inherited: "factor_fact's range" | no source in factor_fact either |
| 149, 152, 302 | `2 <= d < n` | 2 | a divisor that is not trivial | definition | |
| 180 | `len(rest) + 400` | 400 | long-division steps computed past the dividend's digits | **no source found** | |
| 241 | `self.lines[-200:]` | 200 lines | text searched for the dividend | **no source found** | |
| 271 | `0 <= n - 10 * pr <= 9` | 0-9 | the digit brought down | derived: the algorithm's definition (docstring line 21, "X2 = 10 r1 + c, 0 <= c <= 9") | |
| 357 | `self.recent[-12:]` | 12 | steps kept for recognising an algorithm | **no source found** | |

## factor_fact.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 10 | `MIN_N` | 100 | smallest N of a trial-division loop | **no source found** | |
| 11 | `MAX_N` | 10^15 | largest N | **no source found** | |
| 12 | `DIV_WINDOW` | 24 | trailing lines whose divisors count | **no source found** | |
| 13 | `PAIR_WINDOW` | 40 | trailing lines read for a gcd partner | **no source found** | |
| 14 | `MIN_DIVS` | 5 | distinct divisors tried | **no source found** | |
| 15 | `MIN_PRIMES` | 4 | of them prime | **no source found** | |
| 16 | `MIN_NON_DIVS` | 3 | of them not dividing N | **no source found** | |
| 104 | `len(p_divs) < 2` | 2 | divisors a partner needs | **no source found** | |
| 107 | `shared >= 2`, `len(p_divs) >= 2` | 2 | ranking of gcd partners | **no source found** | |

## relation_put.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 29 | `_MOD_LINES` | 6 | lines back the modulus is read from | **no source found** | comment restates |
| 30 | `_MOD_SAME` | 3 | last moduli named that must agree | **no source found** | the comment gives why they must agree ("two moduli in view is two readings"), not why 3 |
| 50 | `m >= 2` | 2 | a modulus | definition | |

## repeating_decimal.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 42 | `MAX_PERIOD` | 60 | longest repetend offered | derived and cost: module docstring 17-22 (every q <= 61 has period <= 60; past it the bound is one on the denominator; one digit a token, one line of thinking) | |
| 43 | `MAX_PRE` | 60 | longest terminating part offered | derived: named under the same "Why 60" (docstring 17) | reasons (1)-(3) speak of the period only |
| 76 | `> 10 ** 6` | 10^6 | longest expansion computed at all | **no source found** | |
| 109 | `2 * len(e.rep)`, `3` | twice, 3 digits | the `...` notation's written digits | **no source found** | docstring 14 restates |
| 231 | `(scaled * 2 + 1) // 2` | 1/2 | rounding half up | definition | |
| 246 | `text[-400:]` | 400 characters | text read by `at_end` | **no source found** | |

## mathbackend/symbolic.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 35 | `MAX_PRODUCTS` | 400,000 | monomial products one operation may form | cost: `_charge` docstring (counted in work, not wall time; `(x+y+z+w)^200` formed 967,527 products in 9-20 s) | the argument shows why a budget, not why 400,000; `PEAK` is "read by a calibration run" |

## closed_equation.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 59 | `MAX_ABS` | 10^30 | largest number read | reason stated, not derived: "no line of thinking writes it" | |
| 60 | `MAX_EXP` | 200 | largest exponent read or searched | **no source found** | |
| 247 | `n >= 2` | 2 | a prime | definition | |
| 264 | `t < 10 ** 300` | 10^300 | float estimate of an integer root | **no source found** | the float range ends near 1.8 x 10^308 |
| 275 | `abs(base) < 2` | 2 | a base with a unique exponent | definition | |
| 304-306 | `3` | 3 digits | thousands groups when a value is written back | definition (docstring of `_fmt`: "thousands separators kept") | |
| 421 | `Fraction(1, 2)` | 1/2 | nearest-integer reading of a quotient | definition (docstring of `_judge_quot`: "the nearest-integer reading") | |

## closed_relation.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 80 | `MOST_BITS` | 2,000,000 | bits of an integer built | **no source found** | comment restates |
| 81 | `MOST_EXP` | 10^6 | largest exponent read | **no source found** | |
| 82 | `DIGITS` | (30, 80, 200) | decimal places of the interval bounds tried | **no source found** | docstring 24 restates |
| 466-470 | `u / 2` | half a unit | the interval a lone decimal stands for | derived: docstring 28-30 (rounded `[d - u/2, d + u/2]`, cut `[d, d + u]`, their union) | |

## symbolic_check.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 77 | `BUDGET` | 200,000 | work units per logical line | **no source found** | the docstring says work is counted, not wall time; the value itself is not argued |
| 78 | `MAX_NUMBER_DIGITS` | 40 | digits of one written number | **no source found** | comment restates |
| 79 | `MAX_CONST_BITS` | 20,000 | bits of a rational power of a number | **no source found** | comment restates |
| 80 | `MAX_SOLVE_DEGREE` | 40 | degree of a numerator whose roots are solved | **no source found** | comment restates |
| 81 | `EQUATION_WINDOW` | 3 | text lines back a concluded `x = v` looks for its equation | **no source found** | comment restates |
| 197-199 | `,\d{3}` | 3 digits | a comma read as a thousands separator (refused) | definition | |
| 334 | `len(run) <= 4` | 4 letters | adjacent letters in math read as a product | **no source found** | |
| 336 | `len(run) == 2` | 2 letters | adjacent letters in plain text read as a product (`2xy`) | **no source found** | |
| 603 | `ix.val < 2` | 2 | root index | definition | |
| 671 | `// 64 + 1` | 64 bits | work charged per power of a number | **no source found** | |
| 689 | `n > 60` | 60 | largest power of a sum | **no source found** | |
| 803 | `range(8)` | 8 | rounds of the zero test | **no source found** | |
| 1026 | `> 60` lines | 60 | lines a display block is held open | **no source found** | |
| 1411 | `len(num) ** 3` | cube | work charged for solving a polynomial | **no source found** | |
| 1554 | `self.multi_eqs[-20:]` | 20 | equations in several unknowns kept | **no source found** | |
| 1567 | `parts[-1][-80:]` | 80 characters | unfinished sentence read at a line end | **no source found** | |

## mip_planner.py (added lines)

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 243 | `text.rstrip()[-400:]` | 400 characters | text read for `p/q =` before a repetend plan | **no source found** | same 400 as repeating_decimal.at_end |

## mip_channel.py (added lines)

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 426, 428 | `stream.tokens[-8:]` | 8 tokens | tail handed to the arbiter with an action | **no source found** | |

## approx_put.py (added lines)

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 30 | `WORK_BITS` | (96, 192, 384, 768, 1536) | interval scales tried before giving up | **no source found** | comment restates |
| 57 | `-4 <= top < 10` | 10^-4, 10^10 | where `_spelled10` switches to `d.ddd \times 10^{k}` | inherited: approx_spelled's rule (docstring line 23) | |
| 89 | `text[-3000:]` | 3,000 characters | text searched for a degree context | inherited: "the rule `unified_detect` already uses for `=`" (docstring 18-19) | |

## exactexpr.py (added lines)

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 446 | `range(2)` | 2 | braceless `\frac` arguments | definition (comment line 445: one digit is one argument) | |
| 856 | `MOST_BARS` | 10 | plain bars (`\|`) paired | **no source found** | the pairings tried are 2^n |
| 897 | `>= 3 and % 2 == 1` | 3, odd | standalone `(\frac{a}{n})` refused | derived: notation (comment 850-851: Legendre/Jacobi symbol) | |
| 905 | `>= 3` bars | 3 | when bars are paired by enumeration | **no source found** | two bars pair one way only |
| 1116 | `rel_tol=1e-12` | 10^-12 | float agreement of `either` readings | **no source found** | |
| 1238 | `_MOST_BITS` | 3400 | largest value (about 10^1000) | reason stated, not derived: "a value is no step of a calculation" | |
| 1318 | `k > 64` | 64 | largest root index | **no source found** | |
| 1330, 1345, 1365 | `lru_cache(maxsize=64)` | 64 | cached widths of atan, pi, ln 2 | **no source found** | |
| 1337-1349 | 5, 239, 16, 4 | Machin's formula | pi | derived: docstring "Machin: pi = 16 atan(1/5) - 4 atan(1/239)" | |
| 1342, 1362, 1411, 1435 | `- 2`, `+ 2` | 2 units of 2^-w | outward widening of a series sum | derived: the docstrings' tail bounds ("what it leaves out is under its next term") | the count 2 is not spelled out |
| 1367 | `Fraction(1, 3)` | 1/3 | ln 2 = 2 atanh(1/3) | definition | |
| 1399 | `x > 2300` | 2300 | largest argument of e^x | **no source found** | |
| 1402 | `Fraction(1, 16)` | 1/16 | reduced argument of the e^x series | derived: docstring 1392 (the tail is then under 16/15 of the next term) | why 1/16 rather than another value is not stated |
| 1423, 1434 | `\|d\| <= 4`, `k > 9` | 4, 9 | sin/cos series and where its tail bound holds | derived: docstring 1423-1424 ("past the 9th power the terms fall and alternate") | |
| 1442 | `abs(mid) > 10 ** 6` | 10^6 | largest angle of the interval sin/cos | **no source found** | |
| 1448 | `4 << w` | 4 | angle after reduction | derived: docstring 1439 ("moved ... to within pi of 0") | pi < 4 |
| 1563 | `abs(q) <= 4096` | 4096 | integer exponent of an interval power | **no source found** | comment: the result's size is bounded by `_check` |
| 1565 | `denominator <= 64`, `numerator <= 4096` | 64, 4096 | rational exponent | **no source found** | |
| 1581 | `q > 64` | 64 | power of a trig function | **no source found** | |
| 1591 | `180` | 180 | degrees to radians | definition | |

## mathexpr.py (added lines)

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 144 | `range(2)` | 2 | braceless `\frac` arguments | definition (docstring 141-142) | |
| 388 | `n > 1000` | 1000 | largest n of a binomial | **no source found** | |
| 427 | `>= 3 and % 2 == 1` | 3, odd | standalone `(\frac{a}{n})` refused | derived: notation (comment line 419) | |
| 541 | `text[-6000:]` | 6,000 characters | text read for an open aligned environment | **no source found** | |

## ambiguity.py

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 77 | `MOST_RUNS` | 4096 | parses enumerated | **no source found** | |
| 78 | `MOST_BITS` | 4000 | bits of a coefficient | reason stated, not derived: "a coefficient past 2^4000 is no step of a calculation" | |
| 79 | `MOST_TERMS` | 64 | terms of a value | **no source found** | |
| 80 | `MOST_FACTORIAL` | 400 | largest n of `n!`, `n!!` | **no source found** | |
| 81 | `MOST_FACTOR` | 10^12 | largest cofactor left after trial division | **no source found** | |
| 100 | `n > 10 ** 30` | 10^30 | largest number factored | **no source found** | |
| 103-113 | (2, 3, 5), 7, (4, 2, 4, 2, 4, 6, 2, 6) | wheel | trial division by a 2-3-5 wheel | definition | |
| 109 | `d <= 10 ** 6` | 10^6 | last trial divisor | **no source found** | docstring of `_factor` restates |
| 130-131 | 131, 1000003, 997, 1013, 0.5, 0.0137 | hash constants | the float a free letter takes | **no source found** | |
| 259 | `range(12)` | 12 | square roots rationalised in a denominator | **no source found** | |
| 296 | `abs(n) > 64` | 64 | largest power of a sum | **no source found** | |
| 359 | `1e-9 * max(...)` | 10^-9 relative | floats that prove two values differ | **no source found** | docstring line 18 restates |
| 690-695, 990, 1005 | `3`, `1000` | 3 digits | a thousands separator reading | definition | |
| 956 | `n >= 3 and n % 2 == 1` | 3, odd | Legendre/Jacobi reading of a fraction | definition | READINGS names the symbol |
| 984 | `abs(k) > 400` | 400 | exponent of scientific notation | **no source found** | |
| 1024-1026 | `range(1, 4)`, `2 * k` | 1-3 digits, shown twice | a decimal before dots read as repeating | **no source found** | |
| 1229-1298 | 24, 12, 6, 15 | multiples of pi/12 | exact sin/cos/tan and arc values | definition | |
| 1361, 1364 | `% 8 in (3, 5)`, `% 4 == 3` | rules of the symbol | Jacobi symbol | definition | |
| 1425, 1427 | 1/100, 1/180 | 1/100, pi/180 | percent, degrees | definition | |
| 1433 | `abs(f) < 1e-9` | 10^-9 | sign of a value left unknown | **no source found** | |
| 1443 | `n > 10 ** 6` | 10^6 | largest n of prime counting | **no source found** | |
| 1472 | `n > 2000` | 2000 | largest n of a binomial | **no source found** | |
| 1481 | `i < 2` | 2 | root index | definition | |
| 1658 | `vals[:200]` | 200 | readings compared to name the forks | **no source found** | |

## tir4b.py (added lines)

| line | constant | value | bounds | source | note |
|---|---|---|---|---|---|
| 764 | `\d{3,}` | 3 digits | dividend of a written long-division layout `114)62838630` | **no source found** | |
| 2475 | `post_waiting(tries=120, wait=30)` | 120 x 30 s | retries while llama-server reports a full context | **no source found** | the docstring says why it retries, and restates "an hour at 30 s" |

## Summary

139 constants.

| source | count |
|---|---|
| derived | 14 |
| definition | 20 |
| cost | 2 |
| inherited | 12 |
| reason stated, not derived | 3 |
| fixed before data | 0 |
| **no source found** | **88** |

`MAX_PERIOD` (derived and cost) is counted once, under derived.

The 88 with no source found:

- second_eval.py: 22 `prec=60`, 306 factorial 200, 322 C/P 10000, 327 binom 10000, 349 power 256, 366 `_PI` 100 decimals, 411 power 256,
  419 trig angle 10^6, 422 guard digits 20, 427 eps prec + 2, 441 pole 10^-40, 592 `digits=10`, 624 primality 10^12
- stream_detect.py: 173 `TokenReader tail=512`, 190 `UnifiedWatch tail=512`
- stream_readers.py: 35 `MAX_ACTS` 16, 166 span slack 2
- algorithm_track.py: 50 `LINK_WINDOW` 8, 51 `TRIAL_MIN` 3, 180 steps + 400, 241 200 lines, 357 12 steps
- factor_fact.py: 10 `MIN_N` 100, 11 `MAX_N` 10^15, 12 `DIV_WINDOW` 24, 13 `PAIR_WINDOW` 40, 14 `MIN_DIVS` 5, 15 `MIN_PRIMES` 4,
  16 `MIN_NON_DIVS` 3, 104 partner divisors 2, 107 ranking 2
- relation_put.py: 29 `_MOD_LINES` 6, 30 `_MOD_SAME` 3
- repeating_decimal.py: 76 10^6, 109 dots twice / 3 digits, 246 400 characters
- closed_equation.py: 60 `MAX_EXP` 200, 264 10^300
- closed_relation.py: 80 `MOST_BITS` 2,000,000, 81 `MOST_EXP` 10^6, 82 `DIGITS` (30, 80, 200)
- symbolic_check.py: 77 `BUDGET` 200,000, 78 `MAX_NUMBER_DIGITS` 40, 79 `MAX_CONST_BITS` 20,000, 80 `MAX_SOLVE_DEGREE` 40,
  81 `EQUATION_WINDOW` 3, 334 letter run 4, 336 letter run 2, 671 64 bits, 689 power 60, 803 8 rounds, 1026 60 lines, 1411 cube,
  1554 20 equations, 1567 80 characters
- mip_planner.py: 243 400 characters
- mip_channel.py: 426/428 tail 8 tokens
- approx_put.py: 30 `WORK_BITS`
- exactexpr.py: 856 `MOST_BARS` 10, 905 three bars, 1116 `rel_tol` 1e-12, 1318 root index 64, 1330/1345/1365 cache 64, 1399 e^x 2300,
  1442 angle 10^6, 1563 exponent 4096, 1565 exponent 64 / 4096, 1581 trig power 64
- mathexpr.py: 388 binomial 1000, 541 6,000 characters
- ambiguity.py: 77 `MOST_RUNS` 4096, 79 `MOST_TERMS` 64, 80 `MOST_FACTORIAL` 400, 81 `MOST_FACTOR` 10^12, 100 10^30, 109 10^6,
  130-131 hash constants, 259 12 roots, 296 power 64, 359 1e-9, 984 exponent 400, 1024 repetend 1-3 digits, 1433 1e-9, 1443 10^6,
  1472 binomial 2000, 1658 200 readings
- tir4b.py: 764 `\d{3,}`, 2475 `tries=120, wait=30`

The 12 inherited constants (stream_detect's repeat checks and line ids, algorithm_track's N range, approx_put's spelling rule and degree
window) carry the source of their origin: `external_score.py` (outside this range), `factor_fact.py` (its range has no source),
`approx_put.approx_spelled` and `unified_detect`.

---

# ค่าคงที่ของตัวตรวจจับและตัวอ่าน พร้อมที่มา (2026-11-25)

หน้านี้แสดงค่าคงที่ที่เป็นตัวเลขทุกตัวในโมดูลที่ใช้ตอนรันใต้ `tools/igc/` ที่ถูกเพิ่มหรือแก้ระหว่าง `e24f230~40` ถึง `9e2b803` พร้อมที่มาที่โค้ดให้ไว้
กฎ (AGENTS.md, "Evidence before mechanisms"): "ค่าคงที่ทุกตัวมีที่มาของมันอยู่ข้าง ๆ ตัวเลขในตัวตรวจจับหรือตัวอ่าน (จำนวนครั้งที่ซ้ำ ความยาว ขอบเขต คาบ)
ต้องได้มาจากคณิตศาสตร์ สัญกรณ์ หรือเหตุผลเรื่องต้นทุน โดยเขียนไว้ตรงที่ตัวเลขอยู่ หรือถูกระบุว่ากำหนดไว้ก่อนอ่านข้อมูลใด ๆ ตัวเลขที่ไม่มีทั้งสองอย่างคือ
เกณฑ์ที่ปรับด้วยมือ"

ขอบเขต: ไฟล์ใหม่ `second_eval.py`, `stream_detect.py`, `stream_readers.py`, `algorithm_track.py`, `closed_equation.py`, `closed_relation.py`,
`repeating_decimal.py`, `symbolic_check.py`, `ambiguity.py`, `factor_fact.py`, `relation_put.py`, `answer_class.py` และเฉพาะบรรทัดที่เพิ่มหรือแก้ของ
`exactexpr.py`, `mathexpr.py`, `approx_put.py`, `mip_planner.py`, `mip_channel.py`, `token_trie.py`, `unified_detect.py`, `mathbackend/symbolic.py`,
`mathbackend/algebra.py` และ `tir4b.py` เลขบรรทัดอ้างที่ `9e2b803` ไม่นับ: 0, 1, -1 ที่เป็นดัชนีหรือขั้น; offset ของการตัดสตริงที่เท่าความยาวของ literal เอง;
ตำแหน่งในลิสต์; การตัดข้อความเพื่อบันทึกหรือแสดง (`[:30]`, `[:200]`, `[:300]`, `round(p, 6)`); ตัวนับใน regex ของกลุ่มหลักพัน (`\d{3}`, `\d{1,3}`)

ไม่มีค่าคงที่ตัวเลขในบรรทัดที่เพิ่มของ: `answer_class.py`, `token_trie.py`, `unified_detect.py` (มีแต่ docstring และคอมเมนต์), `mathbackend/algebra.py`
(ใช้ `ISOLATE_WORK` เดิม ไม่มีตัวเลขใหม่) ไม่มีค่าเริ่มต้นของแฟล็กตัวเลขใหม่ใน `tir4b.py` ในช่วงนี้ (แฟล็กใหม่ทั้งหมดเป็นสวิตช์; `--two-evaluators` รับคำ)

ข้าม: เทสต์ (`test_ambiguity.py`, `test_i9_wiring.py`, `test_second_eval.py`) และ fixture (`reader_cases.py`, `relation_cases.py`,
`symbolic_check_cases.py`); เครื่องมือวิเคราะห์และรายงานแบบออฟไลน์ (`coverage_matrix.py`, `coverage_judge.py`, `detect_report.py`, `ambiguity_diff.py`,
`fork_probe.py`, `symbolic_check_sim.py`): ไม่มีตัวตรวจจับตอนรันตัวใด import มัน (tir4b import `detect_report` เพื่อพิมพ์ตัวนับเท่านั้น); เครื่องมือ
`preflight_stamp.py` (timeout 30 วินาทีของ `git rev-parse`), `stand_in_tokenizer.py` และ `vocab_json.py` (byte map ของ GPT-2, 256): ไม่ใช่ตัวตรวจจับหรือตัวอ่าน
`ambiguity.py` ใส่ไว้ตามที่ขอ แต่ที่ `9e2b803` มีเพียง `ambiguity_diff.py` และ `test_ambiguity.py` ที่ import มัน

ชนิดของที่มาที่ใช้ด้านล่าง:
- **derived (ได้มาจากคณิตศาสตร์/สัญกรณ์)**: โค้ด (คอมเมนต์ docstring ของฟังก์ชันหรือของโมดูล) ระบุคณิตศาสตร์หรือสัญกรณ์ที่ตัวเลขมาจาก
- **definition (นิยาม)**: ตัวเลขคือนิยามทางคณิตศาสตร์หรือสัญกรณ์ที่บรรทัดนั้นทำตาม (จำนวนเฉพาะ >= 2, เลขโดดฐานสิบ 0-9, กลุ่มหลักพันละ 3, ครึ่งหน่วยในการปัดเศษ,
  ดัชนีราก >= 2) โค้ดไม่ได้เขียนไว้ และป้ายนี้เป็นของหน้านี้ ไม่ใช่ของโค้ด
- **cost (ต้นทุน)**: โค้ดระบุเหตุผลเรื่องต้นทุน
- **inherited (รับมา)**: โค้ดบอกว่าตัวเลขยกมาหรือคัดลอกจากโมดูลอื่น ที่มาต้องอ่านที่นั่น
- **reason stated, not derived (ให้เหตุผล แต่ไม่ได้มาจากการคำนวณ)**: โค้ดให้เหตุผลที่เป็นข้ออ้างเรื่องสิ่งที่โมเดลเขียน ไม่ใช่ทั้งการได้มาและต้นทุน
- **fixed before data (กำหนดก่อนอ่านข้อมูล)**: ระบุว่ากำหนดไว้ก่อนอ่านข้อมูลใด ๆ (ไม่พบเลย)
- **no source found (ไม่พบที่มา)**: ไม่มีอะไรในโค้ดบอกว่าทำไมตัวเลขเป็นค่านั้น คอมเมนต์ที่แค่พูดซ้ำว่าตัวเลขคืออะไรไม่นับเป็นที่มา

คอลัมน์ "หมายเหตุ" เป็นของหน้านี้ ไม่ใช่ของโค้ด

## second_eval.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 22 | `_CTX = Context(prec=60)` | 60 | จำนวนหลักทศนิยมในการเทียบค่าที่ไม่เป็นจำนวนตรรกยะ | **ไม่พบที่มา** | docstring บรรทัด 8 พูดซ้ำ "60-digit decimals" |
| 212 | `q_ >= 3 and q_ % 2 == 1` | 3, คี่ | เศษส่วนในวงเล็บที่ถูกปฏิเสธเพราะอาจเป็นสัญลักษณ์ Legendre / Jacobi | derived: สัญกรณ์ (คอมเมนต์บรรทัด 211) | |
| 306 | `not 0 <= a <= 200` | 200 | n ที่ใหญ่สุดของ `n!` ที่คำนวณ | **ไม่พบที่มา** | |
| 322 | `a > 10000` | 10000 | ขนาดเซตที่ใหญ่สุดของ C(a, b), P(a, b) | **ไม่พบที่มา** | |
| 327 | `a > 10000` | 10000 | n ที่ใหญ่สุดของ `\binom{n}{k}` | **ไม่พบที่มา** | |
| 349 | `abs(b) > 256` | 256 | เลขชี้กำลังที่ใหญ่สุดของกำลังแบบแม่นตรง | **ไม่พบที่มา** | ข้อความ "not a small integer one" พูดซ้ำ |
| 366 | `_PI` | 100 ตำแหน่ง | ค่า pi ในการคำนวณ 60 หลัก | **ไม่พบที่มา** | ครอบคลุม prec 60 + guard 20 หลัก |
| 411 | `abs(b) > 256` | 256 | เลขชี้กำลังที่ใหญ่สุดในการคำนวณทศนิยม | **ไม่พบที่มา** | |
| 419 | `abs(x) > 10 ** 6` | 10^6 | มุมที่ใหญ่สุดของ sin/cos/tan/cot | **ไม่พบที่มา** | |
| 422 | `c.prec += 20` | 20 | guard digits ของอนุกรมตรีโกณ | **ไม่พบที่มา** | docstring "with 20 guard digits" พูดซ้ำ |
| 427 | `eps = 10 ** -(c.prec + 2)` | prec + 2 | จุดที่อนุกรมตรีโกณหยุด | **ไม่พบที่มา** | |
| 441 | `abs(bottom) < 10 ** -40` | 10^-40 | ถือว่า tan / cot อยู่ที่ขั้ว | **ไม่พบที่มา** | |
| 592 | `check_approx(..., digits=10)` | 10 | จำนวนเลขนัยสำคัญของค่าหลัง `\approx` | **ไม่พบที่มา** | เท่ากับ DIGITS = 10 ของ approx_put แต่โค้ดไม่ได้ให้สิ่งนั้นเป็นเหตุผล |
| 606 | `half = 5 * 10 ** (x.adjusted() - digits)` | ครึ่งหน่วย | ค่าคลาดเคลื่อนที่ยอมของค่าประมาณ | derived: การปัดเศษ (docstring 593-594) | |
| 624 | `n > 10 ** 12` | 10^12 | n ที่ใหญ่สุดของ `N is prime` ที่ตรวจ | **ไม่พบที่มา** | ข้อความเรียกว่า "the trial-division bound"; การหารทดลองไปถึง 10^6 |

## stream_detect.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 37 | `CHECK_EVERY` | 16 | จำนวนโทเค็นระหว่างการตรวจการซ้ำสองครั้งภายในบรรทัด | inherited: "the engine checks every 16" | |
| 38 | `WINDOW = 4096 * 8` | 32,768 | จำนวนโทเค็นที่การตรวจการซ้ำอ่านย้อนหลัง | derived: การอ่านที่ยาวที่สุดของสองการตรวจที่ยกมา (คาบ 4,096 x 8 รอบ; counting 128 x 64) | |
| 39 | `LINE_IDS` | (198, 271) | id ของโทเค็นขึ้นบรรทัดใหม่ | inherited: external_score.line_back และ counting ("the 4B's own ids") | id ของ tokenizer Qwen3.5-4B |
| 68 | `exact_cycle(longest=4096)` | 4096 | คาบที่ยาวที่สุดของวงซ้ำแบบตรงตัว | inherited: external_score.repeating (docstring ของโมดูล: ยกมา พิสูจน์เทียบกับ driver ด้วย scripts/pc/stream_parity.py) | |
| 68 | `exact_cycle(rounds=20)` | 20 | จำนวนรอบของวงซ้ำแบบตรงตัว | inherited: เช่นเดียวกัน | |
| 72-74 | `period * 8`, `period <= 512` | 8, 512 | จำนวนรอบเมื่อคาบเกิน 512 | inherited: เช่นเดียวกัน | |
| 83 | `masked_counting(longest=128, rounds=64)` | 128, 64 | คาบยาวสุดและจำนวนรอบของวงซ้ำที่ปิดตัวเลข | inherited: external_score.counting | |
| 83 | `new_share=7 / 8` | 7/8 | สัดส่วนรอบใหม่ที่ปล่อยวงซ้ำไป (--guard-progress) | inherited: external_score.counting | |
| 87 | `15 <= t <= 24` | id 15-24 | โทเค็นที่ถูกปิดเป็นตัวเลข | inherited: external_score.counting | id ของเลข 0-9 ใน 4B |
| 128 | `LineBack(shortest=12, rounds=16)` | 12, 16 | ความยาวบรรทัดและจำนวนครั้งซ้ำของ line_back | inherited: external_score.line_back | |
| 173 | `TokenReader(tail=512)` | 512 | จำนวนโทเค็นที่ถอดให้ตัวอ่านโทเค็น | **ไม่พบที่มา** | |
| 190 | `UnifiedWatch(tail=512)` | 512 | จำนวนโทเค็นที่ถอดที่ `=` | **ไม่พบที่มา** | |

## stream_readers.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 35 | `MAX_ACTS` | 16 | จำนวนการถอยกลับในหนึ่งคำตอบ | **ไม่พบที่มา** | คอมเมนต์บอกว่าเป็นตัวกัน "never reached on the stored answers": เป็นการตรวจภายหลัง ไม่ใช่เหตุผลของ 16 |
| 166 | `+ 2` | 2 ตัวอักษร | ระยะเผื่อหลังช่วงของค่าที่ถูก steer | **ไม่พบที่มา** | |
| 250 | `n > 10 ** 7` | 10^7 | n ที่ใหญ่สุดที่ `_prime` ตรวจ | cost: "a divisor above 10^7 is no candidate of a search by hand (False, never slow)" | |

## algorithm_track.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 50 | `LINK_WINDOW` | 8 | จำนวนบรรทัดที่สองขั้นตอนเชื่อมกันได้ | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 51 | `TRIAL_MIN` | 3 | ตัวหารต่างกันที่เพิ่มขึ้นที่ทำให้เป็นการหารทดลอง | **ไม่พบที่มา** | docstring พูดซ้ำ "three distinct divisors" |
| 52 | `MIN_N, MAX_N` | 100, 10^15 | ช่วงของ N ที่ถูกหารทดลอง | inherited: "factor_fact's range" | ใน factor_fact ก็ไม่มีที่มา |
| 149, 152, 302 | `2 <= d < n` | 2 | ตัวหารที่ไม่ใช่ตัวหารชัดแจ้ง | definition | |
| 180 | `len(rest) + 400` | 400 | ขั้นการหารยาวที่คำนวณเกินหลักของตัวตั้ง | **ไม่พบที่มา** | |
| 241 | `self.lines[-200:]` | 200 บรรทัด | ข้อความที่ค้นหาตัวตั้ง | **ไม่พบที่มา** | |
| 271 | `0 <= n - 10 * pr <= 9` | 0-9 | หลักที่ดึงลงมา | derived: นิยามของขั้นตอนวิธี (docstring บรรทัด 21) | |
| 357 | `self.recent[-12:]` | 12 | จำนวนขั้นที่เก็บไว้เพื่อจำขั้นตอนวิธี | **ไม่พบที่มา** | |

## factor_fact.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 10 | `MIN_N` | 100 | N ที่เล็กสุดของวงการหารทดลอง | **ไม่พบที่มา** | |
| 11 | `MAX_N` | 10^15 | N ที่ใหญ่สุด | **ไม่พบที่มา** | |
| 12 | `DIV_WINDOW` | 24 | จำนวนบรรทัดท้ายที่นับตัวหาร | **ไม่พบที่มา** | |
| 13 | `PAIR_WINDOW` | 40 | จำนวนบรรทัดท้ายที่อ่านหาคู่ของ gcd | **ไม่พบที่มา** | |
| 14 | `MIN_DIVS` | 5 | จำนวนตัวหารต่างกันที่ลอง | **ไม่พบที่มา** | |
| 15 | `MIN_PRIMES` | 4 | ในนั้นที่เป็นจำนวนเฉพาะ | **ไม่พบที่มา** | |
| 16 | `MIN_NON_DIVS` | 3 | ในนั้นที่หาร N ไม่ลงตัว | **ไม่พบที่มา** | |
| 104 | `len(p_divs) < 2` | 2 | ตัวหารที่คู่ต้องมี | **ไม่พบที่มา** | |
| 107 | `shared >= 2`, `len(p_divs) >= 2` | 2 | การจัดอันดับคู่ของ gcd | **ไม่พบที่มา** | |

## relation_put.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 29 | `_MOD_LINES` | 6 | จำนวนบรรทัดย้อนหลังที่อ่านมอดุลัส | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 30 | `_MOD_SAME` | 3 | จำนวนมอดุลัสล่าสุดที่ต้องตรงกัน | **ไม่พบที่มา** | คอมเมนต์ให้เหตุผลว่าทำไมต้องตรงกัน ไม่ใช่ทำไมเป็น 3 |
| 50 | `m >= 2` | 2 | มอดุลัส | definition | |

## repeating_decimal.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 42 | `MAX_PERIOD` | 60 | ส่วนซ้ำที่ยาวที่สุดที่เสนอ | derived และ cost: docstring ของโมดูล 17-22 (ทุก q <= 61 มีคาบ <= 60; เกินนั้นขอบเขตเป็นขอบเขตของตัวส่วน; หนึ่งหลักต่อโทเค็น หนึ่งบรรทัดของการคิด) | |
| 43 | `MAX_PRE` | 60 | ส่วนที่จบที่ยาวที่สุดที่เสนอ | derived: อยู่ใต้ "Why 60" เดียวกัน (docstring 17) | เหตุผล (1)-(3) พูดถึงคาบเท่านั้น |
| 76 | `> 10 ** 6` | 10^6 | การกระจายที่ยาวที่สุดที่คำนวณ | **ไม่พบที่มา** | |
| 109 | `2 * len(e.rep)`, `3` | สองรอบ, 3 หลัก | หลักที่เขียนในสัญกรณ์ `...` | **ไม่พบที่มา** | docstring 14 พูดซ้ำ |
| 231 | `(scaled * 2 + 1) // 2` | 1/2 | การปัดครึ่งขึ้น | definition | |
| 246 | `text[-400:]` | 400 ตัวอักษร | ข้อความที่ `at_end` อ่าน | **ไม่พบที่มา** | |

## mathbackend/symbolic.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 35 | `MAX_PRODUCTS` | 400,000 | จำนวนผลคูณ monomial ที่หนึ่งการดำเนินการสร้างได้ | cost: docstring ของ `_charge` (นับเป็นงาน ไม่ใช่เวลา; `(x+y+z+w)^200` สร้าง 967,527 ผลคูณใน 9-20 วินาที) | เหตุผลบอกว่าทำไมต้องมีงบ ไม่ใช่ทำไมเป็น 400,000; `PEAK` "read by a calibration run" |

## closed_equation.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 59 | `MAX_ABS` | 10^30 | จำนวนที่ใหญ่สุดที่อ่าน | ให้เหตุผล แต่ไม่ได้มาจากการคำนวณ: "no line of thinking writes it" | |
| 60 | `MAX_EXP` | 200 | เลขชี้กำลังที่ใหญ่สุดที่อ่านหรือค้นหา | **ไม่พบที่มา** | |
| 247 | `n >= 2` | 2 | จำนวนเฉพาะ | definition | |
| 264 | `t < 10 ** 300` | 10^300 | การประมาณรากจำนวนเต็มด้วย float | **ไม่พบที่มา** | ช่วงของ float สิ้นสุดราว 1.8 x 10^308 |
| 275 | `abs(base) < 2` | 2 | ฐานที่มีเลขชี้กำลังเดียว | definition | |
| 304-306 | `3` | 3 หลัก | กลุ่มหลักพันเมื่อเขียนค่ากลับ | definition (docstring ของ `_fmt`: "thousands separators kept") | |
| 421 | `Fraction(1, 2)` | 1/2 | การอ่านผลหารแบบจำนวนเต็มที่ใกล้ที่สุด | definition (docstring ของ `_judge_quot`) | |

## closed_relation.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 80 | `MOST_BITS` | 2,000,000 | จำนวนบิตของจำนวนเต็มที่สร้าง | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 81 | `MOST_EXP` | 10^6 | เลขชี้กำลังที่ใหญ่สุดที่อ่าน | **ไม่พบที่มา** | |
| 82 | `DIGITS` | (30, 80, 200) | ตำแหน่งทศนิยมของขอบช่วงที่ลอง | **ไม่พบที่มา** | docstring 24 พูดซ้ำ |
| 466-470 | `u / 2` | ครึ่งหน่วย | ช่วงที่ทศนิยมตัวเดียวแทน | derived: docstring 28-30 (ปัด `[d - u/2, d + u/2]`, ตัด `[d, d + u]`, ยูเนียน) | |

## symbolic_check.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 77 | `BUDGET` | 200,000 | หน่วยงานต่อหนึ่งบรรทัดตรรกะ | **ไม่พบที่มา** | docstring บอกว่านับเป็นงาน ไม่ใช่เวลา แต่ไม่ได้ให้เหตุผลของค่านี้ |
| 78 | `MAX_NUMBER_DIGITS` | 40 | จำนวนหลักของตัวเลขหนึ่งตัวที่เขียน | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 79 | `MAX_CONST_BITS` | 20,000 | จำนวนบิตของกำลังตรรกยะของจำนวน | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 80 | `MAX_SOLVE_DEGREE` | 40 | ดีกรีของตัวเศษที่หาราก | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 81 | `EQUATION_WINDOW` | 3 | จำนวนบรรทัดย้อนหลังที่ `x = v` ที่สรุปแล้วค้นหาสมการของมัน | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 197-199 | `,\d{3}` | 3 หลัก | จุลภาคที่อ่านเป็นตัวคั่นหลักพัน (ปฏิเสธ) | definition | |
| 334 | `len(run) <= 4` | 4 ตัวอักษร | ตัวอักษรติดกันในคณิตที่อ่านเป็นผลคูณ | **ไม่พบที่มา** | |
| 336 | `len(run) == 2` | 2 ตัวอักษร | ตัวอักษรติดกันในข้อความธรรมดาที่อ่านเป็นผลคูณ (`2xy`) | **ไม่พบที่มา** | |
| 603 | `ix.val < 2` | 2 | ดัชนีราก | definition | |
| 671 | `// 64 + 1` | 64 บิต | งานที่คิดต่อการยกกำลังของจำนวน | **ไม่พบที่มา** | |
| 689 | `n > 60` | 60 | กำลังที่ใหญ่สุดของผลบวก | **ไม่พบที่มา** | |
| 803 | `range(8)` | 8 | จำนวนรอบของการทดสอบว่าเป็นศูนย์ | **ไม่พบที่มา** | |
| 1026 | `> 60` บรรทัด | 60 | จำนวนบรรทัดที่บล็อก display เปิดค้างได้ | **ไม่พบที่มา** | |
| 1411 | `len(num) ** 3` | กำลังสาม | งานที่คิดสำหรับการแก้พหุนาม | **ไม่พบที่มา** | |
| 1554 | `self.multi_eqs[-20:]` | 20 | จำนวนสมการหลายตัวแปรที่เก็บ | **ไม่พบที่มา** | |
| 1567 | `parts[-1][-80:]` | 80 ตัวอักษร | ประโยคที่ยังไม่จบที่อ่านท้ายบรรทัด | **ไม่พบที่มา** | |

## mip_planner.py (บรรทัดที่เพิ่ม)

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 243 | `text.rstrip()[-400:]` | 400 ตัวอักษร | ข้อความที่อ่านหา `p/q =` ก่อนแผนส่วนซ้ำ | **ไม่พบที่มา** | 400 เดียวกับ repeating_decimal.at_end |

## mip_channel.py (บรรทัดที่เพิ่ม)

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 426, 428 | `stream.tokens[-8:]` | 8 โทเค็น | ส่วนท้ายที่ส่งให้ arbiter พร้อมการกระทำ | **ไม่พบที่มา** | |

## approx_put.py (บรรทัดที่เพิ่ม)

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 30 | `WORK_BITS` | (96, 192, 384, 768, 1536) | สเกลของช่วงที่ลองก่อนยอมแพ้ | **ไม่พบที่มา** | คอมเมนต์พูดซ้ำ |
| 57 | `-4 <= top < 10` | 10^-4, 10^10 | จุดที่ `_spelled10` เปลี่ยนเป็น `d.ddd \times 10^{k}` | inherited: กฎของ approx_spelled (docstring บรรทัด 23) | |
| 89 | `text[-3000:]` | 3,000 ตัวอักษร | ข้อความที่ค้นหาบริบทองศา | inherited: "the rule `unified_detect` already uses for `=`" (docstring 18-19) | |

## exactexpr.py (บรรทัดที่เพิ่ม)

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 446 | `range(2)` | 2 | อาร์กิวเมนต์ของ `\frac` ที่ไม่มีวงเล็บปีกกา | definition (คอมเมนต์บรรทัด 445) | |
| 856 | `MOST_BARS` | 10 | เส้น (`\|`) ที่จับคู่ | **ไม่พบที่มา** | การจับคู่ที่ลองมี 2^n แบบ |
| 897 | `>= 3 and % 2 == 1` | 3, คี่ | `(\frac{a}{n})` ที่ยืนเดี่ยวถูกปฏิเสธ | derived: สัญกรณ์ (คอมเมนต์ 850-851: สัญลักษณ์ Legendre/Jacobi) | |
| 905 | `>= 3` เส้น | 3 | เมื่อใดจับคู่เส้นด้วยการไล่ทุกแบบ | **ไม่พบที่มา** | สองเส้นจับคู่ได้แบบเดียว |
| 1116 | `rel_tol=1e-12` | 10^-12 | ความตรงกันแบบ float ของการอ่าน `either` | **ไม่พบที่มา** | |
| 1238 | `_MOST_BITS` | 3400 | ค่าที่ใหญ่สุด (ราว 10^1000) | ให้เหตุผล แต่ไม่ได้มาจากการคำนวณ: "a value is no step of a calculation" | |
| 1318 | `k > 64` | 64 | ดัชนีรากที่ใหญ่สุด | **ไม่พบที่มา** | |
| 1330, 1345, 1365 | `lru_cache(maxsize=64)` | 64 | ความกว้างที่แคชของ atan, pi, ln 2 | **ไม่พบที่มา** | |
| 1337-1349 | 5, 239, 16, 4 | สูตรของ Machin | pi | derived: docstring "Machin: pi = 16 atan(1/5) - 4 atan(1/239)" | |
| 1342, 1362, 1411, 1435 | `- 2`, `+ 2` | 2 หน่วยของ 2^-w | การขยายออกของผลรวมอนุกรม | derived: ขอบเขตหางใน docstring ("what it leaves out is under its next term") | ไม่ได้เขียนว่าทำไมเป็น 2 |
| 1367 | `Fraction(1, 3)` | 1/3 | ln 2 = 2 atanh(1/3) | definition | |
| 1399 | `x > 2300` | 2300 | อาร์กิวเมนต์ที่ใหญ่สุดของ e^x | **ไม่พบที่มา** | |
| 1402 | `Fraction(1, 16)` | 1/16 | อาร์กิวเมนต์ที่ลดแล้วของอนุกรม e^x | derived: docstring 1392 (หางจึงน้อยกว่า 16/15 ของพจน์ถัดไป) | ไม่ได้บอกว่าทำไมเลือก 1/16 แทนค่าอื่น |
| 1423, 1434 | `\|d\| <= 4`, `k > 9` | 4, 9 | อนุกรม sin/cos และจุดที่ขอบเขตหางใช้ได้ | derived: docstring 1423-1424 ("past the 9th power the terms fall and alternate") | |
| 1442 | `abs(mid) > 10 ** 6` | 10^6 | มุมที่ใหญ่สุดของ sin/cos แบบช่วง | **ไม่พบที่มา** | |
| 1448 | `4 << w` | 4 | มุมหลังการลด | derived: docstring 1439 ("to within pi of 0") | pi < 4 |
| 1563 | `abs(q) <= 4096` | 4096 | เลขชี้กำลังจำนวนเต็มของกำลังแบบช่วง | **ไม่พบที่มา** | คอมเมนต์: ขนาดผลถูกจำกัดโดย `_check` |
| 1565 | `denominator <= 64`, `numerator <= 4096` | 64, 4096 | เลขชี้กำลังตรรกยะ | **ไม่พบที่มา** | |
| 1581 | `q > 64` | 64 | กำลังของฟังก์ชันตรีโกณ | **ไม่พบที่มา** | |
| 1591 | `180` | 180 | องศาเป็นเรเดียน | definition | |

## mathexpr.py (บรรทัดที่เพิ่ม)

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 144 | `range(2)` | 2 | อาร์กิวเมนต์ของ `\frac` ที่ไม่มีวงเล็บปีกกา | definition (docstring 141-142) | |
| 388 | `n > 1000` | 1000 | n ที่ใหญ่สุดของสัมประสิทธิ์ทวินาม | **ไม่พบที่มา** | |
| 427 | `>= 3 and % 2 == 1` | 3, คี่ | `(\frac{a}{n})` ที่ยืนเดี่ยวถูกปฏิเสธ | derived: สัญกรณ์ (คอมเมนต์บรรทัด 419) | |
| 541 | `text[-6000:]` | 6,000 ตัวอักษร | ข้อความที่อ่านหา aligned environment ที่ยังเปิด | **ไม่พบที่มา** | |

## ambiguity.py

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 77 | `MOST_RUNS` | 4096 | จำนวนการแจงที่ไล่ | **ไม่พบที่มา** | |
| 78 | `MOST_BITS` | 4000 | จำนวนบิตของสัมประสิทธิ์ | ให้เหตุผล แต่ไม่ได้มาจากการคำนวณ: "a coefficient past 2^4000 is no step of a calculation" | |
| 79 | `MOST_TERMS` | 64 | จำนวนพจน์ของค่า | **ไม่พบที่มา** | |
| 80 | `MOST_FACTORIAL` | 400 | n ที่ใหญ่สุดของ `n!`, `n!!` | **ไม่พบที่มา** | |
| 81 | `MOST_FACTOR` | 10^12 | ตัวประกอบร่วมที่ใหญ่สุดที่เหลือหลังหารทดลอง | **ไม่พบที่มา** | |
| 100 | `n > 10 ** 30` | 10^30 | จำนวนที่ใหญ่สุดที่แยกตัวประกอบ | **ไม่พบที่มา** | |
| 103-113 | (2, 3, 5), 7, (4, 2, 4, 2, 4, 6, 2, 6) | wheel | การหารทดลองด้วย wheel 2-3-5 | definition | |
| 109 | `d <= 10 ** 6` | 10^6 | ตัวหารทดลองตัวสุดท้าย | **ไม่พบที่มา** | docstring ของ `_factor` พูดซ้ำ |
| 130-131 | 131, 1000003, 997, 1013, 0.5, 0.0137 | ค่าคงที่ของ hash | ค่า float ที่ตัวอักษรอิสระได้รับ | **ไม่พบที่มา** | |
| 259 | `range(12)` | 12 | จำนวนรากที่สองที่ทำให้ตัวส่วนเป็นตรรกยะ | **ไม่พบที่มา** | |
| 296 | `abs(n) > 64` | 64 | กำลังที่ใหญ่สุดของผลบวก | **ไม่พบที่มา** | |
| 359 | `1e-9 * max(...)` | 10^-9 สัมพัทธ์ | float ที่พิสูจน์ว่าสองค่าต่างกัน | **ไม่พบที่มา** | docstring บรรทัด 18 พูดซ้ำ |
| 690-695, 990, 1005 | `3`, `1000` | 3 หลัก | การอ่านเป็นตัวคั่นหลักพัน | definition | |
| 956 | `n >= 3 and n % 2 == 1` | 3, คี่ | การอ่านเศษส่วนเป็นสัญลักษณ์ Legendre/Jacobi | definition | READINGS ระบุสัญลักษณ์นี้ |
| 984 | `abs(k) > 400` | 400 | เลขชี้กำลังของสัญกรณ์วิทยาศาสตร์ | **ไม่พบที่มา** | |
| 1024-1026 | `range(1, 4)`, `2 * k` | 1-3 หลัก, ปรากฏสองรอบ | ทศนิยมก่อนจุดไข่ปลาที่อ่านเป็นทศนิยมซ้ำ | **ไม่พบที่มา** | |
| 1229-1298 | 24, 12, 6, 15 | พหุคูณของ pi/12 | ค่า sin/cos/tan และ arc แบบแม่นตรง | definition | |
| 1361, 1364 | `% 8 in (3, 5)`, `% 4 == 3` | กฎของสัญลักษณ์ | สัญลักษณ์ Jacobi | definition | |
| 1425, 1427 | 1/100, 1/180 | 1/100, pi/180 | เปอร์เซ็นต์ องศา | definition | |
| 1433 | `abs(f) < 1e-9` | 10^-9 | เครื่องหมายของค่าที่ถือว่าไม่ทราบ | **ไม่พบที่มา** | |
| 1443 | `n > 10 ** 6` | 10^6 | n ที่ใหญ่สุดของการนับจำนวนเฉพาะ | **ไม่พบที่มา** | |
| 1472 | `n > 2000` | 2000 | n ที่ใหญ่สุดของสัมประสิทธิ์ทวินาม | **ไม่พบที่มา** | |
| 1481 | `i < 2` | 2 | ดัชนีราก | definition | |
| 1658 | `vals[:200]` | 200 | การอ่านที่นำมาเทียบเพื่อระบุจุดแยก | **ไม่พบที่มา** | |

## tir4b.py (บรรทัดที่เพิ่ม)

| บรรทัด | ค่าคงที่ | ค่า | สิ่งที่จำกัด | ที่มา | หมายเหตุ |
|---|---|---|---|---|---|
| 764 | `\d{3,}` | 3 หลัก | ตัวตั้งของรูปแบบการหารยาวที่เขียน `114)62838630` | **ไม่พบที่มา** | |
| 2475 | `post_waiting(tries=120, wait=30)` | 120 x 30 วินาที | การส่งซ้ำขณะ llama-server แจ้งว่า context เต็ม | **ไม่พบที่มา** | docstring บอกว่าทำไมส่งซ้ำ และพูดซ้ำ "an hour at 30 s" |

## สรุป

ค่าคงที่ 139 ตัว

| ที่มา | จำนวน |
|---|---|
| derived (ได้มาจากคณิตศาสตร์/สัญกรณ์) | 14 |
| definition (นิยาม) | 20 |
| cost (ต้นทุน) | 2 |
| inherited (รับมา) | 12 |
| ให้เหตุผล แต่ไม่ได้มาจากการคำนวณ | 3 |
| กำหนดก่อนอ่านข้อมูล | 0 |
| **ไม่พบที่มา** | **88** |

`MAX_PERIOD` (derived และ cost) นับครั้งเดียว ในกลุ่ม derived

88 ตัวที่ไม่พบที่มา:

- second_eval.py: 22 `prec=60`, 306 แฟกทอเรียล 200, 322 C/P 10000, 327 binom 10000, 349 กำลัง 256, 366 `_PI` 100 ตำแหน่ง, 411 กำลัง 256,
  419 มุมตรีโกณ 10^6, 422 guard digits 20, 427 eps prec + 2, 441 ขั้ว 10^-40, 592 `digits=10`, 624 การเป็นจำนวนเฉพาะ 10^12
- stream_detect.py: 173 `TokenReader tail=512`, 190 `UnifiedWatch tail=512`
- stream_readers.py: 35 `MAX_ACTS` 16, 166 ระยะเผื่อช่วง 2
- algorithm_track.py: 50 `LINK_WINDOW` 8, 51 `TRIAL_MIN` 3, 180 ขั้น + 400, 241 200 บรรทัด, 357 12 ขั้น
- factor_fact.py: 10 `MIN_N` 100, 11 `MAX_N` 10^15, 12 `DIV_WINDOW` 24, 13 `PAIR_WINDOW` 40, 14 `MIN_DIVS` 5, 15 `MIN_PRIMES` 4,
  16 `MIN_NON_DIVS` 3, 104 ตัวหารของคู่ 2, 107 การจัดอันดับ 2
- relation_put.py: 29 `_MOD_LINES` 6, 30 `_MOD_SAME` 3
- repeating_decimal.py: 76 10^6, 109 จุดไข่ปลาสองรอบ / 3 หลัก, 246 400 ตัวอักษร
- closed_equation.py: 60 `MAX_EXP` 200, 264 10^300
- closed_relation.py: 80 `MOST_BITS` 2,000,000, 81 `MOST_EXP` 10^6, 82 `DIGITS` (30, 80, 200)
- symbolic_check.py: 77 `BUDGET` 200,000, 78 `MAX_NUMBER_DIGITS` 40, 79 `MAX_CONST_BITS` 20,000, 80 `MAX_SOLVE_DEGREE` 40,
  81 `EQUATION_WINDOW` 3, 334 ตัวอักษรติดกัน 4, 336 ตัวอักษรติดกัน 2, 671 64 บิต, 689 กำลัง 60, 803 8 รอบ, 1026 60 บรรทัด, 1411 กำลังสาม,
  1554 20 สมการ, 1567 80 ตัวอักษร
- mip_planner.py: 243 400 ตัวอักษร
- mip_channel.py: 426/428 ส่วนท้าย 8 โทเค็น
- approx_put.py: 30 `WORK_BITS`
- exactexpr.py: 856 `MOST_BARS` 10, 905 สามเส้น, 1116 `rel_tol` 1e-12, 1318 ดัชนีราก 64, 1330/1345/1365 แคช 64, 1399 e^x 2300,
  1442 มุม 10^6, 1563 เลขชี้กำลัง 4096, 1565 เลขชี้กำลัง 64 / 4096, 1581 กำลังตรีโกณ 64
- mathexpr.py: 388 ทวินาม 1000, 541 6,000 ตัวอักษร
- ambiguity.py: 77 `MOST_RUNS` 4096, 79 `MOST_TERMS` 64, 80 `MOST_FACTORIAL` 400, 81 `MOST_FACTOR` 10^12, 100 10^30, 109 10^6,
  130-131 ค่าคงที่ของ hash, 259 12 ราก, 296 กำลัง 64, 359 1e-9, 984 เลขชี้กำลัง 400, 1024 ส่วนซ้ำ 1-3 หลัก, 1433 1e-9, 1443 10^6,
  1472 ทวินาม 2000, 1658 200 การอ่าน
- tir4b.py: 764 `\d{3,}`, 2475 `tries=120, wait=30`

ค่าคงที่ที่รับมา 12 ตัว (การตรวจการซ้ำและ id ขึ้นบรรทัดของ stream_detect, ช่วงของ N ใน algorithm_track, กฎการเขียนและหน้าต่างองศาของ approx_put)
มีที่มาอยู่ที่ต้นทาง: `external_score.py` (อยู่นอกช่วงนี้), `factor_fact.py` (ช่วงของมันไม่มีที่มา), `approx_put.approx_spelled` และ `unified_detect`
