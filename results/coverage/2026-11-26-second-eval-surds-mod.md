# The second evaluator reads surds and `mod` (2026-11-26)

`tools/igc/second_eval.py` (master plan I9), widened as the developer agreed on 2026-11-26: surds exact, `mod` with a minus before its
first operand, congruences with their modulus, a value spelled `E \approx d`. What it reads now and what it refuses:
[compute](../../docs/compute.md#second-evaluator-i9-what-it-reads). All runs below are on this PC's CPU; no engine, no model. Development
rows only: nothing here measures a gain in answers.

## What it shares with the first evaluator

Nothing in code. It imports `decimal`, `fractions`, `math`, `re` only (the unit test `Independence` checks the import list); it does not
import `mathexpr`, `exactexpr` or `ambiguity`. What the two have in common is the mathematics, not the code: both hold a surd as a
rational combination of square roots of squarefree integers (exactexpr's `Value`, the second evaluator's `Surd`, written apart), and the
radicand bound 10^12 by trial division to 10^6 is the same number for the same reason (stated in each module).

## Oracle: SymPy on generated cases (`tools/igc/test_second_eval_oracle.py`)

Seeds and sizes fixed in the file before any case was run; SymPy decides equality exactly (radsimp, expand, then the minimal polynomial).
Counts in [`2026-11-26-second-eval-oracle.json`](2026-11-26-second-eval-oracle.json).

| Set | Cases | Read | Agree with SymPy | Disagree | Not read, by kind |
|---|---|---|---|---|---|
| Surd expressions (half LaTeX: `2\sqrt{3}`, `2 \sqrt{3}`, `2 \cdot \sqrt{3}`, `\frac{\sqrt{6}}{2}`, `\sqrt{12}`, `\sqrt{\frac{p}{q}}`, `\sqrt[3]{-125}`, `\sqrt[4]{9}`, `√7`, nested roots; half plain: `sqrt(12)`, `**`) | 4,000 | 3,645 | 3,645 values; 7,290 verdicts (a right and a wrong written value each, SymPy's own LaTeX) | 0 | 331 a root of a root that does not denest; 21 a bracketed fraction (Legendre symbol); 2 a number before a fraction; 1 a radical sign before a product |
| Residues `a mod m`, `a \bmod m`, `a \pmod{m}` | 961 | 828 | 828 | 0 | 133 `a + b mod m` (two readings) |
| Congruence lines `a \equiv b \pmod{m}` (6 spellings of the modulus, `≡`) and congruence values `N \equiv b \pmod{m}` | 1,847 | 1,847 | 1,139 true, 708 false | 0 | 0 |

The first run had 69 "disagreements": all were the generator's plain spelling `x/2*sqrt(3)`, which the second evaluator reads strictly left
to right as (x/2) sqrt 3 while the generator meant x/(2 sqrt 3); the generator now brackets `(2*sqrt(3))`. No case was dropped.

## Agreement with the first evaluator on stored values (`scripts/pc/second_eval_agree.py`, the old file at 80f2458 against today's)

| Records | Values | Before: agree / differ / not read | After: agree / differ / not read | Verdicts changed |
|---|---|---|---|---|
| `results/**/records.json` (the I9 replay's 25,749; **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** token-channel arms and pc9 **4B bf16 GGUF · llama.cpp · 5060 Ti**) | 25,749 | 25,724 / 11 / 14 | 25,725 / 11 / 13 | 1: `\sqrt{11.7^2 - 9^2}` = `\frac{9\sqrt{69}}{10} \approx 7.4760` (stdmath-fbf10ed4#0), not read -> agree |
| `keep-2026-11-25` (PC, outside the repo): frozen10 (f10res), p24, the stage 3b/3c fork runs, the two L4 sessions; the `loopstudy` copy of the repo's records left out | 22,359 | 22,164 / 6 / 189 | 22,311 / 6 / 42 | 147, all not read -> agree: 146 values with `sqrt(...)` in 4 surd questions (dm_simplify_surd 3381 67, 5378 70, 7915 4, 9937 5) and `-6 mod 53` = 47 (dm_div_big-8575#0) |

Distinct questions behind the values with a root that agree now: 7 questions in 2 families in the repo's records (dm_simplify_surd,
stdmath), 6 in 2 in the keep records (dm_simplify_surd, dm_div_big). Of the repo's values, 2,143 agreed before by 60-digit decimals:
1,981 with a root now agree exactly, the other 162 hold pi or a trig function and are still compared in decimals. No verdict went from
agree to anything else, and no `differ` appeared or went: of the 11 + 6 that differ, 16 are `a / b \times 10^k` read left to right where
the first evaluator read one scientific number (the known two readings, `docs/compute.md`), and 1 is the `\sin(45)` put of
`docs/inject.md` (an angle written with no unit).

The three refusals of the L4 session of 2026-11-26 (`results/token-channel/session2-l4-2026-11-25.txt`, dm_div_big-535), replayed from
the session's own `records.json` events: `1 * 4 + 5` = `9 ≡ 2` (#0 at 8192), `-647 mod 7` = `4` (#1 at 7168 and 8192): all 3 now agree
(1 distinct question). The first is read on its left side only (9 = 1 * 4 + 5): the value carries no modulus, so its residue 2 is not
checked by the second evaluator.

Not read now in the keep records (42): `6.6e9 / 6` and other e notation (34), a value holding an equation `9378403 = 53 \times 176951`
(4), `6 * 10 mod 7` (3, a product before `mod`: the module keeps it refused), `-1 + 1/6(-1)` (1, an implicit product after a division).

## The surd questions on record

Six distinct DeepMind `simplify_surd` questions have their text on this PC (2773, 3381, 3480, 5378, 7915, 9937: the rows files, and the
prompts of `ids.jsonl` decoded with the Qwen tokenizer in scratch). For each, the first evaluator's value of the question (exactexpr,
spelled as tir4b writes it) and the gold: before, the second evaluator read none of the 12 (`sqrt(...)` was "a letter or function"); now
all 12 agree. So a surd question can now take the system route and have its verified value written: `Simplify sqrt(12) + sqrt(3).` is
answered `3\sqrt{3}` at once, and round 9's dm_simplify_surd-3480#1 box is rewritten to the gold `884016 - 103680\sqrt{3}` (unit tests).
Six more ids appear on record without their text on this PC (1391, 1501, 5053, 5920, 926, 9951: labels and census rows only).

## Found in the evaluators

- **Second evaluator, before this change:** a value with a root was compared in 60-digit decimals with a relative margin of 1e-40, so a
  value smaller than 1e-40 was called equal to 0: `(\sqrt{2} - 1)^{110}` (about 8e-43) agreed with `0`. Now exact (a unit test). No
  stored value was affected: the 1,981 such agreements all hold exactly.
- **First evaluator:** its two readers differ on a negative modulus: `7 mod -3` is -2 in mathexpr (floor) and 1 in exactexpr
  (Euclidean), `-7 mod -3` -1 and 2. Two conventions, so by the General Style neither value is true under every reading; the second
  evaluator refuses both. exactexpr also reads `\sqrt 12` as 2 sqrt 3 (TeX reads sqrt(1) 2) and `(-8)^{1/3}` as -2 (the principal value
  is 1 + i sqrt 3); the second evaluator refuses both. None of them occurs in the stored values above.
- **The guard's interface:** a `≡` put (`9 ≡ 2`) reaches the guard without its modulus, so its residue cannot be checked; passing the
  line's modulus with the value (tir4b, out of this change) would let the second evaluator check it.

## Tests run

`python -m unittest tools.igc.test_second_eval tools.igc.test_second_eval_oracle` (46 tests, all pass, 20 s); the whole suite
`python -m unittest discover -s tools -p "test_*.py" -t .`: 1,695 tests, 91 skipped, 12 errors and 1 failure all from modules this PC
lacks (`safetensors`, `transformers`), the same before this work; two tests that asserted the old refusal of surds were changed to
assert the write (`test_igc_tir4b` ExactAnswer, `test_system_route` SecondEvaluator).
