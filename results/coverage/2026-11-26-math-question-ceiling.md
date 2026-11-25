# What software could do on MATH questions: a ceiling read from the questions, 2026-11-26

Master plan M5 and M8; `AGENTS.md`, "Evidence before mechanisms". **This is a ceiling, not a gain.** It counts the questions where
software could compute the answer, check a candidate, or check a line of the reference solution. It does not show that MIP would
change a single answer. No model ran; this was done on the PC only. Records: `2026-11-26-math-question-ceiling.json` (ids, subject,
level and classes only). The census programs, the per-question records and the questions are outside the repository
(`~/mip-work/math500/census/`: `sample.py`, `auto.py`, `run_cv.py`, `prog/batch01-05.py`, `stored_check.py`, `aggregate.py`), because
they hold question text.

## The sample

- **Set:** MATH-500 (`HuggingFaceH4/MATH-500`, test split, 500 questions). **Population:** levels 1-4, 366 questions, after the
  exclusions below.
- **Level 5 is excluded whole.** The stored work on this laptop names only 42 of the 134 level 5 ids (the rule of
  `scripts/a100/frozen_rows.py`, run over the repository and `~/mip-work`). The master plan (T17) says 49 are unused, so about 85
  were used: the frozen sets' rows live in WORK on another machine. Which 49 are unused cannot be told safely here, so no level 5
  question was opened, apart from the 5 below.
- **The draw:** 100 questions, stratified by subject x level in proportion (largest remainder), seed 20261126, written in `sample.py`.
  The ids were written to `sample_ids.json` before any question was read. By subject: Algebra 26, Prealgebra 17, Intermediate
  Algebra 16, Number Theory 13, Precalculus 13, Counting & Probability 8, Geometry 7. By level: L1 12, L2 25, L3 28, L4 35.
- **Apart, labelled:** the 5 `stdmath-*` questions of `results/token-channel/miss1/rows.jsonl` (all level 5:
  `370853d3` Geometry, `97b18f58` Intermediate Algebra, `e3263989` Precalculus, `45fa3ef2` Algebra, `fbf10ed4` Precalculus). They
  are in no table of the sample.

## What was measured, and how

- **F, one fixed computation:** `tools.igc.question_read.read_exact(problem)` was run on every question.
- **C, software computes the answer from the statement:** the census author wrote the shortest program they could (sympy, exact
  arithmetic, or brute force), ran it with a 120 s timeout, and compared it with the gold (`sympy.simplify` of the difference, or
  equal sets or strings). Each program got one kind:
  - `formula`: it evaluates what the question writes, including the definition of an object the question names (a distance, a
    projection, a unit conversion, a base);
  - `solve`: the equations the question states go to a solver (a Groebner basis, an inequality solver);
  - `enumerate`: brute force over a finite set the question defines;
  - `needs-modelling`: a program exists only after a step the census author had to do. That step is a word situation turned into
    equations, a figure read into coordinates, or a method the question does not name (an inequality, a theorem, the
    insight that the answer does not depend on a parameter). That step is the model's part, not software's;
  - `none`: no program at all.
- **V, a candidate checked exactly without solving:** `yes` means the candidate is substituted into the stated conditions, or
  checked by a certificate (a root count against the degree, an orthogonality condition), or by a short enumeration below it (for
  "smallest"). `yes-after-modelling` is the same, but only after the modelling step. `by-solving` means the only check is to compute
  C and compare. `no` means no exact check exists. Each `yes` was tested: the gold passes and two plausible wrong candidates fail.
  All 33 tests (`yes` and `yes-after-modelling`) passed.
- **S, the reference solution's relations that today's readers judge:** the solution is cut into its math segments (`$...$`,
  `$$...$$`, `\[...\]`, align rows). Every segment that holds a relation sign (`=`, `\equiv`, `<`, `>`, `\le`, `\ge`, `\ne`,
  `\approx`) is one relation. It is "read" when any strict reader gives a verdict, true or false: the `=` reader of
  `tools/igc/mathexpr.py` (a link whose two sides both evaluate; false from `wrong_relations`), `closed_equation.check_line`,
  `closed_relation.check_line`, or `symbolic_check.read_text`. These are the readers T13's `scripts/pc/wrong_answers.py` uses. This
  is coverage on text MIP's rules were not written from.

## The numbers (100 questions, levels 1-4)

| | Questions |
|---|---|
| F: `read_exact` reads one fixed computation | **1** of 100 (Algebra L1; its value equals the gold) |
| C: software computes the answer with no modelling step (`formula` + `solve` + `enumerate`) | **71** of 100 (28 + 21 + 22) |
| C: a program only after the modelling step (`needs-modelling`) | **29** of 100 (word situation 16, figure 7, method 6) |
| C: no program (`none`) | 0 |
| V: candidate check without solving (`yes`) | **26** of 100 |
| V: the same, after the modelling step | 7 |
| V: only by solving (C, no modelling) | 45 |
| V: only by solving, after the modelling step | 18 |
| V: no exact check | 4 (3 extrema over the reals, 1 trigonometric identity in degrees) |
| S: relations read | **85 of 422** (20 %), in 49 of the 95 solutions that write a relation; 0 judged false |

All 100 programs gave the gold (C ok 100 of 100, including the `needs-modelling` ones). The median program is 1-3 lines (median
lines: formula 1, solve 3, enumerate 1, needs-modelling 1). For a `needs-modelling` question the program that follows the modelling
is usually one line, so the modelling is nearly all the work. S verdicts by reader (a relation can have more than one):
`symbolic_check` 37, the `=` reader 36, `closed_relation` 12, `closed_equation` 6.

### By subject

C (questions; the needs-modelling column splits word / figure / method):

| Subject | n | F | formula | solve | enumerate | **no modelling** | needs-modelling (w / f / m) | none |
|---|---|---|---|---|---|---|---|---|
| Algebra | 26 | 1 | 9 | 7 | 6 | **22** | 4 (3 / 1 / 0) | 0 |
| Counting & Probability | 8 | 0 | 1 | 0 | 4 | **5** | 3 (2 / 1 / 0) | 0 |
| Geometry | 7 | 0 | 2 | 2 | 0 | **4** | 3 (2 / 0 / 1) | 0 |
| Intermediate Algebra | 16 | 0 | 3 | 6 | 1 | **10** | 6 (1 / 1 / 4) | 0 |
| Number Theory | 13 | 0 | 6 | 0 | 5 | **11** | 2 (2 / 0 / 0) | 0 |
| Prealgebra | 17 | 0 | 3 | 2 | 5 | **10** | 7 (6 / 1 / 0) | 0 |
| Precalculus | 13 | 0 | 4 | 4 | 1 | **9** | 4 (0 / 3 / 1) | 0 |
| **all** | 100 | 1 | 28 | 21 | 22 | **71** | 29 (16 / 7 / 6) | 0 |

V (questions):

| Subject | n | yes | yes after modelling | by solving | by solving after modelling | no |
|---|---|---|---|---|---|---|
| Algebra | 26 | 10 | 3 | 12 | 1 | 0 |
| Counting & Probability | 8 | 0 | 0 | 5 | 3 | 0 |
| Geometry | 7 | 1 | 1 | 3 | 2 | 0 |
| Intermediate Algebra | 16 | 3 | 0 | 7 | 3 | 3 |
| Number Theory | 13 | 4 | 1 | 7 | 1 | 0 |
| Prealgebra | 17 | 4 | 2 | 6 | 5 | 0 |
| Precalculus | 13 | 4 | 0 | 5 | 3 | 1 |
| **all** | 100 | 26 | 7 | 45 | 18 | 4 |

S (relations read / relations; solutions with at least one read / solutions with a relation; relations judged false):

| Subject | n | relations read | solutions | false |
|---|---|---|---|---|
| Algebra | 26 | 32 / 100 | 19 / 24 | 0 |
| Counting & Probability | 8 | 6 / 12 | 3 / 7 | 0 |
| Geometry | 7 | 2 / 28 | 2 / 7 | 0 |
| Intermediate Algebra | 16 | 14 / 132 | 7 / 16 | 0 |
| Number Theory | 13 | 17 / 30 | 8 / 12 | 0 |
| Prealgebra | 17 | 11 / 40 | 7 / 16 | 0 |
| Precalculus | 13 | 3 / 80 | 3 / 13 | 0 |
| **all** | 100 | 85 / 422 | 49 / 95 | 0 |

### By level

| Level | n | F | formula | solve | enumerate | **no modelling** | needs-modelling (w / f / m) | none |
|---|---|---|---|---|---|---|---|---|
| 1 | 12 | 1 | 5 | 2 | 1 | **8** | 4 (4 / 0 / 0) | 0 |
| 2 | 25 | 0 | 10 | 9 | 1 | **20** | 5 (4 / 1 / 0) | 0 |
| 3 | 28 | 0 | 7 | 3 | 11 | **21** | 7 (2 / 2 / 3) | 0 |
| 4 | 35 | 0 | 6 | 7 | 9 | **22** | 13 (6 / 4 / 3) | 0 |

| Level | n | V yes | yes after modelling | by solving | by solving after modelling | no | S read / relations | false |
|---|---|---|---|---|---|---|---|---|
| 1 | 12 | 0 | 3 | 8 | 1 | 0 | 11 / 27 | 0 |
| 2 | 25 | 9 | 0 | 11 | 5 | 0 | 22 / 87 | 0 |
| 3 | 28 | 10 | 1 | 11 | 5 | 1 | 17 / 107 | 0 |
| 4 | 35 | 7 | 3 | 15 | 7 | 3 | 35 / 201 | 0 |

## What it says for the order of the levers (inference, not measured)

- **Value steering on a fixed question (F) reaches almost nothing in MATH:** 1 of 100. MATH questions are not one fixed
  computation as written.
- **Computing the answer (C) reaches 71 of 100 with no modelling step.** But nearly all of those programs need a choice that no
  reader makes today: which equation to solve, what set to enumerate, which named definition to use. Software holds that value
  only when something turns the question into the program. A Sandbox run of the model's own program does that, and its answer is
  in the class "guided by software". A reader of the question would have to be built for each cell.
- **The candidate check (V) is the narrowest exact lever:** 26 of 100 without modelling. Most questions are checked only by solving
  (45 + 18).
- **The reference solutions' relations are read at 20 % (85 of 422), with 0 false verdicts.** The readers are strongest on Algebra
  and Number Theory and weakest on Geometry (2 of 28) and Precalculus (3 of 80).
- **The limit (M8):** 29 of 100 questions need the modelling step before any software lever has a value to work with: 16 word
  situations, 7 figures, 6 method steps. In 4 questions no exact check exists at all. Those 29 are the part no software lever
  reaches without the model's reasoning. They grow with the level: 4 of 12 at L1, 13 of 35 at L4.

## The 5 stored-answer questions (level 5, apart)

| Question | Subject | F | C | V | S read / relations |
|---|---|---|---|---|---|
| `stdmath-370853d3` | Geometry | no | needs-modelling (figure) | by solving after modelling | 0 / 5 |
| `stdmath-97b18f58` | Intermediate Algebra | no | needs-modelling (method) | no | 0 / 12 |
| `stdmath-e3263989` | Precalculus | no | solve | yes | 1 / 13 |
| `stdmath-45fa3ef2` | Algebra | no | needs-modelling (word) | by solving after modelling | 0 / 0 |
| `stdmath-fbf10ed4` | Precalculus | no | formula | by solving | 1 / 8 |

Each of the 10 stored wrong answers (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer, token-channel `miss1`) beside its T13 class
(`results/wrong-answers/2026-11-25.md`). The column says whether a candidate check would have refused the final answer, and by
which route:

| Answer | T13 class | Refused? | Route |
|---|---|---|---|
| `miss1/a:stdmath-e3263989#0` | 6 | yes, under one reading | V by substitution; under the (0, pi) convention for arccot the answer passes |
| `miss1/a:stdmath-e3263989#1` | 6 | yes, under one reading | the same |
| `miss1/b:stdmath-e3263989#0` | 5 | yes, under one reading | the same |
| `miss1/b:stdmath-e3263989#1` | 6 | yes, under one reading | the same |
| `miss1/a:stdmath-370853d3#0` | 6 | only after modelling | compared with C, which exists only after the figure is modelled |
| `miss1/b:stdmath-370853d3#0` | 5 | only after modelling | the same |
| `miss1/b:stdmath-370853d3#1` | 5 | - | no final answer (the box never closed) |
| `miss1/a:stdmath-97b18f58#0` | 5 | only after modelling | compared with C after the method step; no exact V |
| `miss1/b:stdmath-45fa3ef2#0` | 2 | only after modelling | compared with C after the word situation is modelled |
| `miss1/a:stdmath-fbf10ed4#1` | 3 | yes | compared with C (`formula`, by solving) |

So 1 answer (1 question) is refused by software with no modelling and no second reading. The 4 answers of `e3263989` are refused
only under sympy's convention for arccot, `(-pi/2, pi/2]`. Under the other common convention, `(0, pi)`, the extra values the model
gave are solutions too. A check that would act there has to refuse that notation (`AGENTS.md`: a put must be true under every
reading), so it would not act. 4 answers (3 questions) are refused only after a modelling step that is the model's, and 1 has no
answer to check.

## Limits

- **Questions, not answers.** The ceiling says where software could act, not how often the model goes wrong there or whether an
  act would change the answer. Only a fork test or a paired live run shows that.
- **The census author is not a 4B model.** A program the author wrote, with the gold in view, is not one the model would write in
  its thinking. The `formula`, `solve` and `enumerate` kinds also count the step of picking the named definition, which the model
  would have to take.
- **The `needs-modelling` line is a judgment.** It was made per question by the census author and is stated in each record. It was
  drawn strictly: any word situation counts as modelling. One question (`ee7c7225`) shows why: the author's first program read
  "4 daps = 7 yaps" as counts, not as unit values, and got it wrong.
- **100 questions, levels 1-4.** Each subject x level cell holds 1-10 questions, so per-cell shares carry wide errors. Level 5 was
  not sampled (see above). The 5 stored-answer questions are level 5 and 2 of 5 can be computed with no modelling.
- **Reference solutions are not the model's text.** S measures the readers on short human solutions with few displayed lines, which
  is not how the model writes. M5's census on the model's own text is still to be done.
- **V `yes` for "find all" questions** certifies completeness only where a certificate was written (`5b1d584c`: the root count
  against the degree). For `fee18d5e` and `e3263989` the check is substitution: it refuses wrong values, but it would not catch a
  missing solution.
