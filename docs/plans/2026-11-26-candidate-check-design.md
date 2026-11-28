# The candidate check, and the three acts that stand on it (the developer's rulings of 2026-11-26)

Master plan G1, G8, D2 (and G7 for the run's value). Code: [`tools/igc/candidate_check.py`](../../tools/igc/candidate_check.py),
`tools/igc/stream_readers.py` (`CandidateReader`, the closed-equation reader's C form), `tools/igc/sandbox_gate.py` (`SandboxOpen`),
`tools/igc/mip_planner.py` (the one-step bias plans), `tools/igc/tir4b.py` (the flags and the driver's acts). Tests:
`tools/test_candidate_check.py`, `tools/test_candidate_wiring.py`. Reach (stated before the wiring): `scripts/pc/candidate_reach.py`,
[`results/token-channel/candidate-reach.txt`](../../results/token-channel/candidate-reach.txt).

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#ตัวตรวจคำตอบที่เสนอ-ภาษาไทย)).

## What the developer ruled (2026-11-26)

- **A. Detection opens the Sandbox.** Where the Sandbox gate (G8) reads from the token stream that a block the model writes would pay,
  MIP may open the block: by a bias on the tokens that open a code fence at a line start (the model still decides), or by forcing the
  fence alone, with no sentence. Software chooses the moment; the model writes the program; the run's value comes back through the
  channel (G7); the answer is "guided by software" when its value came from the run.
- **B. A verified candidate closes the thinking.** When an exact check says the value the model reached satisfies the question's
  conditions, MIP closes the thinking so the model answers with its own value. Class: the model's own, the touch counted.
- **C. A path proved wrong gets an intervention with its reason.** When a candidate or a line is proved false by an exact check, MIP
  steps back to before it and puts, in the thinking only, a line saying the path is wrong and why: a fact software computed and can
  check again (the condition that fails with both sides' values at the candidate, or the false line with its two values). Never a
  method, never the right value, never on "unknown", never where the notation has two readings. Three variants behind one flag,
  for a fork test: `silent`, `fact`, `reason`.

## The candidate check

`check(question, value) -> true / false / unknown`, exact, with the fact that shows it, built from the statement of the case:

| The question | The check | True when | False, with the fact |
|---|---|---|---|
| one fixed computation (`question_read.read_exact`) | equality with software's value under the question's reading | equal | `expr \neq v` |
| conditions in symbols on named unknowns (`If $2x+3=7$, what is $x$?`, `Solve ...`, `Find all solutions to ...`, `the roots of p(x)`) | substitution into every stated condition (equations, `<`, `>`, `\le`, `\ge`, `\ne`, chains), exact in symbolic_check's class | every condition holds | the first condition that fails, with both sides' values at the candidate (`At $x = 3$: $2x + 3 = 9$ and $7$, and $9 \neq 7$.`) |
| one expression to rewrite (`Simplify`, `Expand`, `Factor`) | candidate minus the expression identically zero | zero | not zero |

Unknown, and never acting: a word around the symbols that may change what is asked (`sum`, `how many`, `nearest`, a story; the
allowed words are the grammar of asking and of answer-format sentences, listed in the code); a symbol that is not one letter, a
function, a transcendental operation; a notation with two readings (`ambiguity.ambiguous`, the parsers' own refusals: `a/bc`,
`2 x 3`, `1,000`, a mixed number `30436 \frac{1042}{1159}`); a decimal that may be the value rounded or cut (a decimal written alone
stands for both, `sandbox_gate._same_value`'s reading); an integer that is the floor, the ceiling, the truncation or a correct
rounding (half up, half even) of a division's value (the same division read as an integer division, or its value rounded: the
stored answers' `So the answer is 0.` for -8/-9378403; the ceiling and the roundings by the developer's ruling of 2026-11-26,
`trust_gate.integer_readings`).

**The whole answer, certified, never solved** (`unique`, what B needs): a fixed computation or an identity when true; for conditions,
a condition of degree 1 in the one unknown, or a `find all` question whose distinct values given are as many as the degree of a
condition's squarefree numerator. A restricting word (`positive`, `integer`, `smallest`, `real`, ...) keeps true and false (a value
that fails a stated condition fails the restricted question too) and turns `unique` off.

**The reader of a stated candidate** (`stated(line, qr, before)`), strict: a `\boxed{}`, `the (final) answer is v`, or, for a
question with one named unknown, `x = v` on a line that is only the binding or opens with a conclusion word. Refused, counted by
reason: a `?`, a quotation (`"`, a backtick), an approximation, a hypothesis or rejection word before the value, `or`, and a line
that opens with `then` when one of the two lines before holds a hypothesis or a question (the stored answers: `Let's assume the
question meant 1.` / `Then the answer is $-4$.`).

## The acts, behind which flags

All off by default; each needs `--channel --stream-detect` (they are readers on the token stream in the channel's service, acting
through the driver as `--closed-equation` does: a cut still needs a request).

| Flag | Act | Class of the answer | Events (`records.json`) |
|---|---|---|---|
| `--verified-candidate-close` (B) | at the line end of the first candidate checked true and the whole answer: the text after the line is dropped and `</think>` written; once an answer | the model's own (the close carries no value); the act is counted | `stream action` (by `candidate_check`, info: value, route, line), `verified candidate close` |
| `--wrong-path silent` (C) | back to the false value's place (the last clean token boundary before it); the tokens that can begin any spelling of it are lowered by 10^4 nats for one step (a ban stated as the protocol's finite bias) | the model's own | `stream action` (info: `wrong_path`, fact), `steered value` (what `wrong path (silent)`, a bias alone) |
| `--wrong-path fact` (C) | back to the start of the line; the fact line steered | the model's own | as above, what `wrong path (fact)`; `applied` true / false (I6's mark) |
| `--wrong-path reason` (C) | the fact line and the one fixed sentence `So this value is not the answer, and this path is wrong; another path is to be tried.` (fixed before any data was read, `candidate_check.WRONG_PATH_SENTENCE`) | the model's own | what `wrong path (reason)` |
| `--sandbox-open bias` (A) | at a `block would pay` point (predicted hand tokens H over the smallest block's cost C): the fence-opening tokens get +ln(H / C) for the one step at the next line start; at most 3 opens an answer (`LOOP_HINTS`); needs `--execute` | guided by software when the final value is a value the run printed (G7) | `stream action` (by `sandbox_open`, info: H, C, bias), `steered value` (`fence bias`), `output` (`via: channel`), `steered value` (`block output`) |
| `--sandbox-open force` (A) | the fence alone (` ```python `) steered at that line start | as above | `fence open` |

With `--closed-equation`, `--wrong-path` also takes D8's acting lines (asserted, false, the slip changes what follows): in place of
D8's steered number, `silent` lowers the wrong number's first tokens, `fact` / `reason` step back to the line's start and steer
`$230104$ and $16 \times 28763 = 460208$, and $230104 \neq 460208$.` (never the number that makes the line true). A line whose sides
do not evaluate (`q rem r`) is declined, counted.

**How B differs from what exists.** `--candidate-close` (CandidateAnswerTracker) closes on a reflection starter (`Wait`, `Let me
double-check`) once the same final value was reached by independent methods: a heuristic about the model's methods, with no check of
the value against the question. `--verified-close` acts only at the answer close (a loop in the answer), when the question is one fixed
computation, and writes the box itself with the model's own spelling: class written by software. B closes the thinking at the first
line where a stated candidate is checked true against the question and certified the whole answer, in the thinking, and writes no
value: the model's own class. Reused: `--closing-line`'s close text, `question_read.read_exact`, the closed-equation reader's step back
and established numbers, the arbiter (a close is placed by its own position, as a step back: declined across a value being steered).

**What A cannot do today, and why it stops there.** The gate's precision is the bound: H > C is necessary for a block to pay, not
sufficient (the 4B wrote 40 of 82 forced blocks too long); the gate's execute points were misread 2 of 111 on the stored answers. The
shim applies a one-step `bias` and a DAG (both in the patch's `caps`), so no patch change is needed; the act lands only after the
request returns (no `back` in the shim: the text after the line end is generated and dropped). The fence's own probability at a line
start (signal 7) is not in any record, so whether `bias` moves the model at all is unknown until a run records it. A block runs only
with `--execute` on a throwaway VM, or in the box (`--box`) on this PC with the developer's approval: the PC integration gate does not
run A (as `--loop-block`); its tests use a fake kernel.

## Reach, stated before the wiring (development rows; a replay shows where an act lands, never a gain)

See `results/token-channel/candidate-reach.txt` for every number with its build label; the counts below are distinct questions.

- **The census (100 MATH-500 questions, levels 1-4):** the question reader reads 6 (1 fixed computation, 4 conditions, 1 identity).
  The gold passes on 5 (certified the whole answer 4); 0 golds called false. Of the census's 200 plausible wrong candidates, 9 false
  (7 facts confirmed by sympy, 2 not read by the converter), 190 unknown, 1 true without the certificate (`{3, 7}` for the roots
  3, 5, 7: a partial list satisfies the conditions; B never acts on it); 0 certified wrongly. **Against the census's V = 26:** 4 read
  (`1c084e43` identity, `5b1d584c` roots, `a4a92af3` linear, `bdd43ed0` inequality chain). The gap of 22 by kind: conditions stated in
  words or by a named object (a sequence, divisors, digits, consecutive integers, a sphere, a circle, a modular inverse) 11; a function
  or an operation outside the reader's class (f(x), log, an exponent or a root holding the unknown) 5; vectors and matrices 3; symbols
  that are not letters, or subscripts 2; the quantity asked is an expression of the unknown 1. None of the 7 "V after modelling" is read
  (the modelling step is the model's, M8).
- **Stored answers** (sources never pooled): candidates stated in the thinking and judged, with **0 wrong verdicts against the gold**
  (sympy) and every fact of a false verdict confirmed by sympy. The questions read are the fixed computations (DeepMind); none of the 9
  MATH or letter questions of token-channel is read.
- **B's reach on wrong answers** (a candidate checked true and whole in the thinking, then the answer went wrong): token-channel 5
  answers / 3 questions (`dm_div_big` 2783, 5070, 4138; all after a loop close), frozen10 3 / 2 (565, 9520), the first L4 look 1 / 1
  (535); stage3 forks 8 / 2. On right answers B would act on token-channel 21 / 9, frozen10 42 / 30: the act lands on most answers of a
  fixed computation, so the trade-off sample of right answers is as large as the misses.
- **C's reach:** on a stated candidate proved false, token-channel 1 answer / 1 question (`miss1/b dm_div_big-9991#0`, `The answer is
  -551216.315789...` for -551216.0526...); on D8's lines, token-channel 1 right + 1 wrong (1 question each), frozen10 1 right, stage3 4
  + 4 (one prefix). C reaches almost nothing on these rows: the false values the model writes are mostly under a hypothesis (refused,
  counted) or decimals that may be rounded.

## The developer's answers (2026-11-26, second pass), and what changed

1. **The fact of a false line** as built (the model's own expression evaluated, and `\neq` the number it wrote) is accepted.
2. **Precedence: where software knows the right value it steers that value as before.** `--wrong-path` acts only where software knows
   a value is false and not what is right: a stated candidate under the conditions, identity or vector routes, and a false closed
   equation that is a decomposition of N with no number fixed and no remainder, which the line does not reject itself. A fixed
   computation's or a named operation's false candidate is left to the steered value (the question line, the closing line); D8's acting
   lines keep D8's steered number; an evaluation (`a \times b = N`, `N / d = q`) is the `=` reader's. `silent` needs one false number,
   so it is declined on a decomposition with none fixed (counted). Tests: `tools/test_candidate_wiring.py`, class `WrongPath`.
3. `WRONG_PATH_SENTENCE` is approved as written. 4. B landing on many right answers is accepted as the act; the fork test shows the
   trade-off. The A bias (+ln(H/C)) and the 3 opens stand for the first test.
5. **The adoption rule for C** (AGENTS.md, "A path proved false may be named false"): in the first measurement each variant
   (`silent`, `fact`, `reason`) is reported as its own arm beside the arm without it; a variant that turns a right answer wrong is not
   adopted; if `fact` does as well as `reason`, `fact` is the General Style's and the sentence a profile option; otherwise the sentence
   is adopted with it, every use counted.

**Reach under the precedence** (development rows, `results/token-channel/candidate-reach.txt`): C lands on a false decomposition on 1
wrong answer (token-channel `miss1/a dm_mixed_longer-9951#1`, `604023 = 21 \times 86289`) and 1 right answer (frozen10
`dm_div_big-8575#1`, `22683683 = 2 \times 2062153 \times 11`); no false candidate outside a fixed computation is on record. B unchanged.

## The widening of the condition reader (2026-11-26, second pass)

Each kind is built from the statement of its case, in the order of the census gap, with generated cases and sympy as the oracle
(`tools/test_candidate_widen.py`); unknown stays the answer wherever the wording could change what is asked (the question must be the
request around the reader's form, nothing else):

| Kind | What is read | Route |
|---|---|---|
| a named operation in words | the remainder when A is divided by B; the units digit of A; the sum of the digits of A; the inverse of a modulo m (a residue only when the question states the range; otherwise any inverse has the property and none is certified); the least positive integer with a condition in symbols (a congruence or an algebraic relation, enumerated up to 100,000, a work bound); enumeration_read's finite questions (G6) | `named`: software knows the value; B may close on it, C never acts |
| a defined function | `f(x) = ...` put in at every use, nested uses too (`f(q(1))`) | the route of what is left (fixed, conditions) |
| a closed expression exactexpr evaluates | a logarithm of a power of its base (braced subscript), roots, rational exponents; trigonometry stays out (degrees or radians: two readings) | `fixed` |
| a condition outside the algebra class | an exponent or a root holding the unknown: the candidate put in and both sides evaluated exactly by exactexpr | `conditions`, never certified whole |
| vectors in coordinates | named columns, one unknown vector, equations in +, -, scalars, dot and 3-entry cross products | `vectors`: whole when the conditions are affine with full rank |

**Reach (I ran it; `scripts/pc/candidate_reach.py`).**
- Census (100 MATH-500 questions, levels 1-4, seen before the widening, so development rows): read 10 (conditions 3, conditions with
  exact sides 3, conditions through a defined function 1, identity 1, fixed 1, vectors 1). Against V = 26: **8** read with the gold
  passing (was 4): the 4 before plus `44174d8b` and `fee18d5e` (exact sides), `8ee8640f` (a function), `fdc8aba1` (vectors). The gap of
  18: conditions in words or by a named object 11 (the named-operation reader reads none of them: each is a story or a property, not
  the request form), vectors and matrices 2, a function or an operation outside the class 2 (`\log_264`, an unbraced subscript the
  evaluator refuses, and a domain question), symbols that are not letters 2, an expression of the unknown asked 1. Wrong verdicts 0.
- **Held-out set** (100 MATH-500 questions, levels 1-4, not in the census, drawn by `scripts/pc/heldout_1126.py` with a fixed seed
  before any was read; ids in `results/coverage/heldout-1126-ids.json`; no rule written from it; read once at the end): read 10
  (fixed 4, conditions 2, conditions with exact sides 2, named: an enumeration 1, a units digit 1). Gold true 9 (certified whole 7),
  **false 0**, unknown 1. Perturbed candidates (gold + 1 and 2 gold + 1, made mechanically) 166: false 12 (facts confirmed by sympy
  6; the other 6 the sympy converter does not read, so not confirmed), true 0, unknown 154.

## Fork-test plan (T11): the bank built, not run

Built from development rows only (`scripts/pc/fork_bank_1126.py`); the prefix file is outside the repository
(`~/mip-work/fork-bank-1126/forks.jsonl`), the manifest with ids, cut positions, the act's value, its independent checks and the token
estimates is `results/token-channel/fork-bank-1126.json`; the VM stage is `scripts/colab/run_fork_bank_1126.sh` (MODE smoke / full,
stage 3's conventions; `tools/igc/fork_probe.py` kinds `verified_close` and `wrong_path`). The act is applied once at the cut as text
(no channel on the fork VM, as stage 3's forks), and the rest runs under the stored arm's own flags with the loop and answer closes.

1. **B** (`verified_close`, arms `base` and `treat`): 21 prefixes / 17 questions: all 9 wrong answers B reaches (6 questions, all
   `dm_div_big`; token-channel 5, frozen10 3, L4 smoke 1) and 12 right answers drawn with a fixed seed, stratified by where the act
   lands (early, middle, late third), one per question first; 1 left out (a surd the sympy converter does not read). Every candidate
   checked again against the gold and against question_read's exact value by sympy. 4 continuations per prefix and arm, the same
   seeds: 168. Compared: rule, exact scorer and API reader; the form of the final value; the class; tokens to the end; a loop close.
2. **C** (`wrong_path`, arms `base`, `fact`, `reason`; `silent` has no single number to lower on these lines): 2 prefixes / 2
   questions, cut at the false line's start; both sides recomputed by sympy. 6 continuations per prefix and arm: 36. Reported per the
   adoption rule above: each variant its own arm beside `base`.
3. **A**: no fork test until a run records signal 7 and blocks run on a VM.

**Tokens after the cut** (the stored answers): B `base` median 6,887, worst 38,031 (the thinking's rest); B `treat` median 986, worst
5,356 (the stored answer part, an estimate of an answer only); C median 9,359, worst 9,735 in each arm; about 1.12M tokens for the
plan's continuations in all. **PC dry run** (`scripts/pc/fork_bank_dry_run.py`, the fake server, 1 sample per prefix and arm): every
arm wrote its records (21, 21, 2, 2, 2), the act on every treated prefix and none in `base`, no failure; it measures nothing (the fake
replays stored text from its start).

## The system route (the developer, 2026-11-26: "what software can do at once, software does")

Who writes the final answer is no longer a restriction (AGENTS.md). `--system-route` (off by default; needs `--channel --stream-detect`,
`tools/igc/tir4b.py`, tests `tools/test_system_route.py`) routes each question:

- **(a) answered at once.** A question `question_read.read_exact` reads as one fixed computation, which the candidate checker reads
  the same way (`read_question` gives the fixed route with the same expression: no notation with two readings, the two evaluators
  agree, no word that may change what is asked), gets `</think>` and `The final answer is $\boxed{v}$.` before any token of thinking
  (class: written by software, `software_computation`). Generated cases (sympy the oracle): 60 computations x 8 request wordings fixed
  before the test (`What is e?`, `e = ?`, `Calculate e.`, `Can you calculate e for me?`, `Evaluate e.`, `Compute e, please.`, `What do you
  get when you compute e?`, `Work out e.`): 480 answered, 480 values equal to the oracle, 0 wrong. 9 wordings that change what is asked
  or carry two readings (`Round 7/3 to the nearest integer.`, `What is the remainder when 17 is divided by 5?`, `Is 17*3 - 2 prime?`,
  `What is twice the result of 3*4?`, `What is 6/2(1+2)?`, a word problem, `... in decimal form?`, ...): none answered.
- **(b) a verified value written.** When B's reader finds a stated candidate checked true against the question and certified the
  whole answer, the thinking closes and the box holds the value as the model wrote it (`verified close`, class written by software,
  `model_verified_value`). Never on a candidate true but not certified whole; never on a check against the model's own setup (the
  checker reads only the question).
- **(c) a false answer sent back.** When the final answer the model wrote is proved false by the checker (never on unknown), the answer
  is discarded, the text goes back to before `</think>`, and the fact line is put in the thinking (`answer returned`, no value); at most
  `ROUTE_RETURNS = 2` times (the stack's `--answer-rewind 2` bound, a cost bound fixed before any data), then the answer stands.
- `answer_class`: `written_sub` gives `software_computation` or `model_verified_value`; `summarize_system` gives the system's total
  (report.json `system`), the classes kept as a diagnostic.

**Reach on the stored answers** (`results/token-channel/candidate-reach.txt`, section iv; development rows, every source apart; a
replay shows where an act lands, never a gain):

| Source | (a) answers / questions / families | tokens the stored answers spent there | (a) values vs gold (sympy) | (b) alone: answers / questions | (c) alone: answers / questions |
|---|---|---|---|---|---|
| token-channel (PC layer) | 100 / 16 / 4 (84 right, 16 wrong before); 80 / 13 / 3 with the second evaluator | 1,679,688; 1,209,915 | 100 equal | 26 / 10 (5 wrong before) | 7 / 5 (facts confirmed 7) |
| frozen10 (Colab L4) | 96 / 48 / 4 (90 right, 6 wrong); 90 / 45 / 3 with the second evaluator | 904,981; 834,741 | 96 equal | 45 / 31 (3 wrong) | 2 / 2 (2) |
| stage3 forks | 60 / 7 / 3 (37 right, 23 wrong) | 1,345,633 | 60 equal | 12 / 2 (8 wrong) | 12 / 4 (12) |
| first L4 smoke | 10 / 6 / 3 | 111,707 | 10 equal | 5 / 4 | 0 |
| second L4 session | 11 / 6 / 3 | 107,339 | 11 equal | 2 / 1 | 0 |

Within the system mode, (b) and (c) land on none of these rows: every question they reach here is a fixed computation (a) answers
first. Their reach is on questions with conditions (the census and the held-out set), where no stored answer exists yet. The tokens
of (b) alone are estimated by the share of characters after the verified line (token-channel 160,892, frozen10 319,180).

**Fork plan, extended:** B's bank has three arms, the verified value written (`write`, `--system-route` (b): no tokens), the close
only (`treat`) and nothing (`base`), 21 prefixes x 4 samples each; `scripts/colab/run_fork_bank_1126.sh` runs them; the PC dry run
wrote all 21 `write` records, each with its `verified close`.

## The route's one path (the withdrawn-items review, 2026-11-26)

- **Every value software writes into a final answer goes through the second evaluator** (`tools/igc/second_eval.py`), always, not
  only under `--two-evaluators`: written only when the two agree; a value the second does not read is not written (`Rollout.final_write_ok`;
  a refusal is the event `two evaluators refused`). This covers route (a), route (b) (the question's computation for a fixed one, each
  stated equation with the candidate put in for one unknown; an inequality, a named operation, an identity or a vector has nothing the
  second evaluator reads, so the thinking only closes and the model answers), `--exact-answer`'s cue and box, and `--verified-close`.
  The second evaluator reads no surd, so a surd question is no longer written by software (`tools/test_igc_tir4b.py`, the surd test
  restated). Reach of (a) on the stored answers falls to token-channel 80 answers / 13 questions / 3 families (1,209,915 tokens spent
  there), frozen10 90 / 45 / 3 (834,741), stage3 forks 44 / 6 / 2, the L4 looks 10 / 6 / 3 and 11 / 6 / 3; every value equal to the gold.
- **One path.** `--exact-answer` and `--verified-close` are the route's reader and write: `Rollout.route_read` (read_exact kept only
  when candidate_check reads the question the same way) and `Rollout.write_final` (one write, its event and sub-label). `--exact-answer`'s
  box rewrite does not act under `--system-route`: one finding (the model's box is not the question's value), one act, and the route
  decides (a question read exactly is answered at once, with no thinking; a false answer goes back to the thinking).
- **`--loop-block` is `--sandbox-open force`'s loop moment** (one act, one code path): `--sandbox-open force` opens the fence alone at
  the gate's `block would pay` point and at a thinking loop; `--loop-block` stays as the name of the loop moment alone.
- **What the fork bank measures after the act** (`scripts/pc/fork_bank_read.py`): beside the final answer (paired with `base`: right to
  wrong, wrong to right), the continuation after the act: re-check words per 1,000 words (`tir4b.RECHECK_WORDS`, the act's own text
  removed), the share with a re-check word in the first 100 words, loop acts after the cut (loop close, answer close, rewind, stuck),
  the false line written again (C), the class and the written sub-label. The record on inserted text (the ` (exact)` note +22 to +24
  points of re-check words, a fixed sentence +27 to +35) makes `reason` the most suspect variant and `silent` the favoured one; these
  measures are what can tell them apart. The PC dry run of the reading (on the fake server's replay, which measures nothing) runs.

## The wrong-path act as the model's own thinking (the developer, 2026-11-26)

"Not an insertion as if someone came and told it, but an intervention on the token stream, as if the model itself thought it was
wrong" (AGENTS.md, "An intervention is written as the model's own thinking"). `--wrong-path` has four values now:

| Value | What MIP does after the step back | Role |
|---|---|---|
| `check` | steers the opening of a check in the model's own manner (its last opener in this answer, `candidate_check.check_opener`: a line that starts, after a list mark or bold, with `Let me` / `Let's` / `Let us` and check, verify, re-check or double-check, or with the bare word and a colon; the opener alone, the model's characters; none in the answer: only the mathematics), then the failing side with the candidate put in, `=` its computed value (`Let me check: $2\cdot (3) + 3 = 9$`; a false decomposition: `$21 \times 86289 = 1812069$`), with no line end: the model writes on and draws the conclusion. The same false value asserted again is lowered as `silent` (once) | the General Style's candidate |
| `silent` | the false value's first tokens lowered for one step (as built) | the favoured of the record on inserted text |
| `fact` | the bare fact line (as built) | comparison |
| `sentence` | the fact and `WRONG_PATH_SENTENCE` in software's voice (was `reason`, renamed so no arm is called reason) | comparison only |

No tag, bracket or label marks software's tokens in the text; the events (`stream action` with `info.wrong_path`, `opener`, `check`;
`steered value` with `what: wrong path (check)`) mark them. Tests: `tools/test_wrong_path_check.py`.

**The order at one step** (the arbiter, `stream_detect._act_rank`): the write of a verified value (a close), the step back on a path
proved false, a steered value, a loop close; within a rank the loop detectors' ORDER, then the name. Before, a loop went first.
**The checker**: a correctly rounded decimal or the integer part of a value that is not an integer (rational or not) is unknown,
never false; so is a correctly rounded integer (the floor, ceiling, truncation or a rounding half up or half even: the developer's
ruling of 2026-11-26, checked on the fixed route and in the trust gate's false acts). **The model's own setup**: `candidate_check.read_setup(lines, var)` takes conditions from the model's setup lines; its
verdicts carry the route `setup` and are never certified whole, so they never close the thinking (the interface only; solving the
model's setup and steering the solution waits for the pilot's thinking text).

**The fork bank's C arms now**: `base`, `check`, `fact`, `sentence` (2 prefixes x 6 samples; `silent` has no single number to lower on
these decompositions), each reported as its own arm beside `base` with the answer and, read by `scripts/pc/fork_bank_read.py`, the
re-check words per 1,000 words and in the first 100 words after the act, loop acts after the cut, the false line written again.
Dry run on the fake server: every arm wrote its records with its act (`check` 2 of 2).

## Fork-test plan as first drafted (superseded by the bank above)

Built from development rows only; every act's value and fact checked again by sympy before the run (done in the reach replay).

1. **B.** Prefixes: each stored answer where B would act, cut after the verified line. All the wrong answers B reaches (token-channel
   5, frozen10 3, L4 1: 9 answers, 6 questions, all `dm_div_big`) and a stratified sample of right answers of the same families for the
   trade-off (12 answers over 9 questions, the first verified line early, middle and late in the thinking). Per prefix 4
   continuations with the close and 4 without (the thinking goes on), the same seeds; the smoke stack plus `--closing-line` in both arms.
   Compared: rule, exact scorer (T14's four) and API reader; the form of the final value (fraction, decimal, mixed number, hedge); the
   class of the answer; tokens to the end; whether a loop close still comes. 21 prefixes x 8 = 168 continuations; the closed arm's
   continuations are answers only (a few hundred tokens), the open arm's are the thinking's rest (the stored answers: 4k-40k tokens).
2. **C.** Prefixes: the false candidate of `miss1/b dm_div_big-9991#0` and D8's acting lines (`230104 = 16 \times 28763` in
   `miss1/a dm_mixed_longer-9951#1`, the right answers' `2160 = 2^5 \times 3^3 \times 5`), cut at the act's place. Four arms from each
   prefix: nothing, `silent`, `fact`, `reason` (and D8's steered number where D8 acts), 6 continuations each, the same seeds. Compared:
   whether the false value comes back within the next 20 lines, the final answer (three scorers), tokens to the end, the class. 3 to 4
   prefixes x 5 arms x 6 = 90 to 120 continuations; the answer says whether the act works on these cases, never a rate.
3. **A.** No fork test until a run records the fence's probability at line starts (signal 7) and blocks run on a VM: the stored
   answers hold no block of the model's own after a `block would pay` point to continue from. The first live look: the 37 answers
   where the gate's condition held (sandbox gate replay), both modes, on a throwaway VM, the run's output steered back.

## ตัวตรวจคำตอบที่เสนอ (ภาษาไทย)

แผนแม่บท G1, G8, D2 (และ G7 สำหรับค่าจากการรันโปรแกรม). โค้ด: `tools/igc/candidate_check.py`, `tools/igc/stream_readers.py`
(`CandidateReader` และรูปแบบ C ของตัวอ่านสมการปิด), `tools/igc/sandbox_gate.py` (`SandboxOpen`), `tools/igc/mip_planner.py`
(แผน bias ขั้นเดียว), `tools/igc/tir4b.py` (flag และการกระทำของ driver). เทสต์: `tools/test_candidate_check.py`,
`tools/test_candidate_wiring.py`. ขอบเขตการเข้าถึง (ระบุก่อนต่อสาย): `scripts/pc/candidate_reach.py`,
`results/token-channel/candidate-reach.txt`.

### สิ่งที่ผู้พัฒนาตัดสิน (2026-11-26)

- **A. การตรวจจับเปิด Sandbox** ที่ Sandbox gate (G8) อ่านจาก token stream ว่าบล็อกที่ model เขียนจะคุ้ม MIP เปิดบล็อกได้: ด้วย bias
  บน token ที่เปิด code fence ที่ต้นบรรทัด (model ยังตัดสินเอง) หรือบังคับ fence อย่างเดียวโดยไม่มีประโยค software เลือกจังหวะ
  model เขียนโปรแกรม ค่าจากการรันกลับมาทาง channel (G7) คำตอบเป็น "guided by software" เมื่อค่ามาจากการรัน
- **B. คำตอบที่ตรวจแล้วปิดช่วงคิด** เมื่อการตรวจแบบแม่นตรงบอกว่าค่าที่ model ได้ตรงตามเงื่อนไขของคำถาม MIP ปิดช่วงคิดให้ model ตอบด้วย
  ค่าของตัวเอง คลาส: ของ model เอง นับการแตะไว้
- **C. ทางที่พิสูจน์ว่าผิดได้รับการแทรกแซงพร้อมเหตุผล** เมื่อค่าที่เสนอหรือบรรทัดหนึ่งถูกพิสูจน์ว่าเท็จด้วยการตรวจแบบแม่นตรง MIP ถอยไปก่อน
  หน้านั้นและใส่บรรทัดในช่วงคิดเท่านั้นว่าทางนี้ผิดเพราะอะไร: ข้อเท็จจริงที่ software คำนวณและตรวจซ้ำได้ (เงื่อนไขที่ไม่เป็นจริงพร้อมค่าทั้งสอง
  ข้างที่ค่าที่เสนอ หรือบรรทัดเท็จพร้อมค่าทั้งสองข้าง) ไม่บอกวิธี ไม่บอกค่าที่ถูก ไม่ทำเมื่อ "unknown" ไม่ทำเมื่อสัญกรณ์อ่านได้สองแบบ
  สามแบบหลัง flag เดียวสำหรับ fork test: `silent`, `fact`, `reason`

### ตัวตรวจ

`check(question, value) -> true / false / unknown` แบบแม่นตรง พร้อมข้อเท็จจริงที่แสดง สร้างจากข้อความของกรณี:
คำถามที่เป็นการคำนวณตายตัวหนึ่งครั้ง ตรวจด้วยความเท่ากับค่าของ software (เท็จ: `expr \neq v`); คำถามที่ระบุเงื่อนไขเป็นสัญลักษณ์บนตัวไม่รู้ค่า
ที่ตั้งชื่อไว้ ตรวจด้วยการแทนค่าลงทุกเงื่อนไข (เท็จ: เงื่อนไขแรกที่ไม่จริงพร้อมค่าทั้งสองข้าง); คำถามให้จัดรูปนิพจน์ (Simplify, Expand,
Factor) ตรวจว่าผลต่างเป็นศูนย์โดยเอกลักษณ์ อย่างอื่นเป็น unknown และไม่ทำอะไร: คำที่อาจเปลี่ยนสิ่งที่ถาม, สัญลักษณ์ที่ไม่ใช่ตัวอักษรเดียว,
ฟังก์ชัน, สัญกรณ์สองความหมาย, ทศนิยมที่อาจเป็นค่าปัดหรือค่าตัด, จำนวนเต็มที่เป็น floor หรือ truncation ของผลหาร (การหารอ่านเป็นการหารจำนวนเต็ม)

**คำตอบครบ รับรองโดยไม่แก้สมการ** (`unique` ที่ B ต้องใช้): การคำนวณตายตัวหรือเอกลักษณ์เมื่อจริง; เงื่อนไขดีกรี 1 ในตัวไม่รู้ค่าเดียว
หรือคำถาม "หาทั้งหมด" ที่ค่าต่างกันที่ให้มีจำนวนเท่าดีกรีของตัวเศษ squarefree คำที่จำกัด (positive, integer, smallest, real ...)
ยังคง true/false แต่ปิด `unique`

**ตัวอ่านค่าที่เสนอ** เข้มงวด: `\boxed{}`, `the (final) answer is v` หรือ `x = v` บนบรรทัดที่เป็นการผูกค่าล้วนหรือเปิดด้วยคำสรุป
ปฏิเสธและนับตามเหตุ: `?`, การอ้างคำพูด (`"`, backtick), การประมาณ, คำสมมุติหรือคำปฏิเสธก่อนค่า, `or`, บรรทัดที่ขึ้นต้นด้วย `then`
เมื่อสองบรรทัดก่อนหน้ามีสมมุติฐานหรือคำถาม

### การกระทำและ flag

ทั้งหมดปิดเป็นค่าเริ่มต้น ต้องใช้ `--channel --stream-detect`:
`--verified-candidate-close` (B) ปิดช่วงคิดที่ท้ายบรรทัดของค่าที่ตรวจแล้วจริงและครบ ครั้งเดียวต่อคำตอบ คลาสของ model เอง;
`--wrong-path silent` (C) ถอยไปที่ค่าเท็จ ลด token ที่เริ่มค่านั้นลง 10^4 nats หนึ่งขั้น; `fact` ถอยไปต้นบรรทัดแล้ว steer บรรทัดข้อเท็จจริง;
`reason` ข้อเท็จจริงและประโยคคงที่หนึ่งประโยค (`candidate_check.WRONG_PATH_SENTENCE` กำหนดก่อนอ่านข้อมูลใดๆ);
`--sandbox-open bias` (A) ที่จุด `block would pay` token ที่เปิด fence ได้ +ln(H/C) หนึ่งขั้น ไม่เกิน 3 ครั้งต่อคำตอบ ต้องใช้ `--execute`;
`--sandbox-open force` steer fence อย่างเดียว ผลการรันกลับมาทาง channel คำตอบที่ค่ามาจากการรันเป็น guided by software
เมื่อใช้คู่กับ `--closed-equation` แล้ว `--wrong-path` รับบรรทัดที่ D8 จะทำแทนการ steer ตัวเลขที่ถูก: `silent` ลด token ของตัวเลขที่ผิด
`fact`/`reason` ถอยไปต้นบรรทัดแล้ว steer ค่าทั้งสองข้างของบรรทัด (ไม่ใช่ตัวเลขที่ทำให้บรรทัดจริง)

**B ต่างจากของเดิมอย่างไร:** `--candidate-close` ปิดเมื่อเจอคำเริ่มทบทวนหลังได้ค่าเดียวกันจากหลายวิธี (ฮิวริสติกเรื่องวิธี ไม่ตรวจค่ากับคำถาม);
`--verified-close` ทำที่ answer close เท่านั้นและเขียน box เอง (written by software); B ปิดช่วงคิดที่บรรทัดแรกที่ค่าที่เสนอตรวจแล้วจริงและครบ
ไม่เขียนค่าใดเลย (คลาสของ model เอง)

**สิ่งที่ A ทำไม่ได้วันนี้:** ความแม่นของ gate คือขอบเขต (H > C จำเป็นแต่ไม่พอ: 4B เขียน 40 ใน 82 บล็อกที่บังคับยาวเกิน); shim รองรับ bias
และ DAG แล้วจึงไม่ต้องแก้ patch แต่การกระทำเกิดหลัง request จบ (shim ไม่มี `back`); ความน่าจะเป็นของ fence ที่ต้นบรรทัด (สัญญาณ 7)
ไม่มีในบันทึกใด จึงยังไม่รู้ว่า bias ขยับ model ได้หรือไม่; บล็อกรันได้เฉพาะ `--execute` บน VM ทิ้งได้ หรือใน box (`--box`) บน PC เมื่อผู้พัฒนาอนุมัติ
integration gate บน PC จึงไม่รัน A (เหมือน `--loop-block`) เทสต์ใช้ kernel ปลอม

### ขอบเขตการเข้าถึง (แถวพัฒนา; replay บอกที่ที่การกระทำตก ไม่ใช่ผลได้)

- **Census (MATH-500 100 ข้อ ระดับ 1-4):** อ่านคำถามได้ 6 ข้อ gold ผ่าน 5 (รับรองครบ 4) gold ถูกเรียกว่าเท็จ 0; ค่าผิดของ census 200 ค่า:
  false 9 (ยืนยันด้วย sympy 7, แปลงไม่ได้ 2), unknown 190, true แบบไม่รับรองครบ 1 (รายการไม่ครบ B ไม่ทำ) รับรองผิด 0
  **เทียบ V = 26 ของ census:** อ่านได้ 4; ช่องว่าง 22 ตามชนิด: เงื่อนไขเป็นคำหรือวัตถุที่ตั้งชื่อ 11, ฟังก์ชันหรือการดำเนินการนอกขอบเขต 5,
  เวกเตอร์และเมทริกซ์ 3, สัญลักษณ์ที่ไม่ใช่ตัวอักษรหรือ subscript 2, สิ่งที่ถามเป็นนิพจน์ของตัวไม่รู้ค่า 1; "V หลังการสร้างแบบจำลอง" 7 ข้ออ่านไม่ได้เลย (M8)
- **คำตอบที่เก็บไว้:** คำตัดสินผิดเทียบ gold 0 ทุกแหล่ง ข้อเท็จจริงของคำตัดสินเท็จยืนยันด้วย sympy ทั้งหมด คำถามที่อ่านได้คือการคำนวณตายตัว
  (DeepMind) คำถาม MATH และตัวอักษร 9 ข้อของ token-channel อ่านไม่ได้
- **ขอบเขตของ B บนคำตอบผิด:** token-channel 5 คำตอบ / 3 คำถาม (dm_div_big 2783, 5070, 4138 ทั้งหมดหลัง loop close), frozen10 3 / 2,
  L4 ครั้งแรก 1 / 1; บนคำตอบถูก token-channel 21 / 9, frozen10 42 / 30
- **ขอบเขตของ C:** ค่าที่เสนอซึ่งพิสูจน์ว่าเท็จ token-channel 1 คำตอบ / 1 คำถาม; บรรทัดของ D8 token-channel ถูก 1 ผิด 1, frozen10 ถูก 1
  C เข้าถึงแทบไม่มีบนแถวเหล่านี้: ค่าเท็จที่ model เขียนส่วนใหญ่อยู่ใต้สมมุติฐาน (ปฏิเสธและนับ) หรือเป็นทศนิยมที่อาจเป็นค่าปัด

### คำตอบของผู้พัฒนา (2026-11-26 รอบสอง) และสิ่งที่เปลี่ยน

1. ข้อเท็จจริงของบรรทัดเท็จตามที่สร้าง (นิพจน์ของ model เองที่คำนวณแล้ว และ `\neq` ตัวเลขที่เขียน) ได้รับการยอมรับ
2. **ลำดับก่อนหลัง: ที่ software รู้ค่าที่ถูก software steer ค่านั้นเหมือนเดิม** `--wrong-path` ทำเฉพาะที่ software รู้ว่าค่าเท็จแต่ไม่รู้ค่าที่ถูก:
   ค่าที่เสนอในเส้นทาง conditions, identity, vectors และสมการปิดที่เป็นการแยกตัวประกอบของ N ที่เท็จโดยไม่มีตัวเลขใดถูกกำหนด ไม่มีเศษ และบรรทัดไม่ได้ปฏิเสธตัวเอง
   ค่าที่เสนอของการคำนวณตายตัวหรือการดำเนินการที่ตั้งชื่อปล่อยให้ค่าที่ steer; บรรทัดที่ D8 ทำยัง steer ตัวเลขของ D8; `silent` ไม่ทำเมื่อไม่มีตัวเลขเดียว (นับไว้)
3. `WRONG_PATH_SENTENCE` อนุมัติตามที่เขียน 4. B ตกบนคำตอบถูกจำนวนมากยอมรับเป็นการกระทำ fork test แสดงการแลกเปลี่ยน bias ของ A และ 3 ครั้งใช้ในการทดสอบแรก
5. **กฎการรับ C:** ในการวัดครั้งแรกแต่ละแบบ (`silent`, `fact`, `reason`) รายงานเป็นแขนของตัวเองข้างแขนที่ไม่มี; แบบที่ทำให้คำตอบถูกกลายเป็นผิดไม่รับ;
   ถ้า `fact` ทำได้เท่า `reason` ให้ `fact` เป็นของ General Style และประโยคเป็นตัวเลือกของ profile

**ขอบเขตภายใต้ลำดับก่อนหลัง:** C ตกบนการแยกตัวประกอบที่เท็จในคำตอบผิด 1 (token-channel `dm_mixed_longer-9951#1`) และคำตอบถูก 1 (frozen10); B ไม่เปลี่ยน

### การขยายตัวอ่านเงื่อนไข (2026-11-26 รอบสอง)

แต่ละชนิดสร้างจากข้อความของกรณี ตามลำดับช่องว่างของ census พร้อมกรณีที่สร้างขึ้นและ sympy เป็น oracle (`tools/test_candidate_widen.py`):
การดำเนินการที่ตั้งชื่อเป็นคำ (เศษเหลือ หลักหน่วย ผลรวมหลัก ตัวผกผันมอดุโล m จำนวนเต็มบวกน้อยสุดที่ตรงเงื่อนไข การนับของ G6; เส้นทาง `named` software รู้ค่า C ไม่ทำ),
ฟังก์ชันที่นิยาม (แทนทุกครั้งที่ใช้), นิพจน์ปิดที่ exactexpr คำนวณได้ (log ของกำลังของฐาน ราก เลขชี้กำลังตรรกยะ ไม่รวมตรีโกณมิติ),
เงื่อนไขนอกขอบเขตพีชคณิต (เลขชี้กำลังหรือรากที่มีตัวไม่รู้ค่า แทนค่าแล้วคำนวณแบบแม่นตรง ไม่รับรองครบ), เวกเตอร์ในพิกัด (dot และ cross รับรองครบเมื่อ affine และ rank เต็ม)

**ขอบเขต (ฉันรันเอง):** census V = 26 อ่านได้และ gold ผ่าน **8** (เดิม 4) ช่องว่าง 18: เงื่อนไขเป็นคำหรือวัตถุที่ตั้งชื่อ 11 (ตัวอ่านการดำเนินการที่ตั้งชื่ออ่านไม่ได้เลย
เพราะเป็นเรื่องเล่าหรือสมบัติ ไม่ใช่รูปคำขอ) เวกเตอร์และเมทริกซ์ 2 ฟังก์ชันหรือการดำเนินการนอกขอบเขต 2 สัญลักษณ์ที่ไม่ใช่ตัวอักษร 2 ถามนิพจน์ 1 คำตัดสินผิด 0
**ชุด held-out** (MATH-500 100 ข้อ ระดับ 1-4 ไม่อยู่ใน census กำหนดด้วย seed ก่อนอ่าน ไม่เขียนกฎจากมัน อ่านครั้งเดียวตอนจบ): อ่านได้ 10 gold จริง 9 (8 ตั้งแต่การแก้ R6 ของการตรวจทาน 2026-11-26)
(รับรองครบ 7) **เท็จ 0** unknown 1 ค่าที่รบกวน 166: false 12 (sympy ยืนยัน 6 แปลงไม่ได้ 6) true 0

### fork bank (T11) สร้างแล้ว ยังไม่รัน

ไฟล์ prefix อยู่นอก repository manifest (`results/token-channel/fork-bank-1126.json`) มี id ตำแหน่งตัด ค่าของการกระทำ การตรวจซ้ำ และประมาณ token;
สคริปต์ VM `scripts/colab/run_fork_bank_1126.sh`; การกระทำใส่เป็นข้อความครั้งเดียวที่จุดตัด ไม่มี channel บน VM ของ fork (เหมือน stage 3)
1. **B:** 21 prefix / 17 คำถาม (คำตอบผิดทั้งหมด 9 ที่ B เข้าถึง และคำตอบถูก 12 สุ่มด้วย seed คงที่แบ่งตามตำแหน่ง) แขน base, treat ต่อ 4 ครั้ง = 168
2. **C:** 2 prefix / 2 คำถาม แขน base, fact, reason ต่อ 6 ครั้ง = 36 รายงานตามกฎการรับ
3. **A:** ยังไม่มี fork test จนกว่าจะบันทึกสัญญาณ 7 และบล็อกรันบน VM
token หลังจุดตัด: B base มัธยฐาน 6,887 สูงสุด 38,031; B treat มัธยฐาน 986 สูงสุด 5,356; C มัธยฐาน 9,359 สูงสุด 9,735; รวมประมาณ 1.12M token
dry run บน PC กับ fake server ผ่านทุกแขน (ไม่ได้วัดอะไร: fake เล่นข้อความที่เก็บไว้ซ้ำจากต้น)

### เส้นทางของระบบ (ผู้พัฒนา 2026-11-26: "สิ่งที่ software ทำได้ทันที software ทำ")

ใครเขียนคำตอบสุดท้ายไม่เป็นข้อจำกัดอีกต่อไป `--system-route` (ปิดเป็นค่าเริ่มต้น ต้องใช้ `--channel --stream-detect`):
(a) คำถามที่ `read_exact` อ่านเป็นการคำนวณตายตัวหนึ่งเดียว และตัวตรวจอ่านแบบเดียวกัน ได้คำตอบทันทีโดยไม่มีช่วงคิด (written by software,
`software_computation`); กรณีที่สร้างขึ้น 60 การคำนวณ x 8 รูปคำขอ ตอบ 480 ค่าเท่ากับ oracle ทั้ง 480 ผิด 0; รูปคำที่เปลี่ยนสิ่งที่ถาม
หรืออ่านได้สองแบบ 9 แบบ ไม่ตอบเลย (b) ค่าที่เสนอที่ตรวจแล้วจริงและครบ ปิดช่วงคิดและเขียนค่าตามที่ model เขียนลงใน box (`model_verified_value`)
ไม่ทำเมื่อจริงแต่ไม่รับรองครบ ไม่ทำบนการตรวจเทียบการตั้งของ model เอง (c) คำตอบสุดท้ายที่พิสูจน์ว่าเท็จถูกทิ้ง ข้อความกลับไปก่อน `</think>` พร้อมบรรทัด
ข้อเท็จจริง ไม่เกิน `ROUTE_RETURNS = 2` ครั้ง แล้วคำตอบคงอยู่ `answer_class` แยก written by software เป็น `software_computation` และ
`model_verified_value` และ report.json มี `system` (ผลรวมของระบบ) คลาสยังคงเป็นเครื่องวินิจฉัย

**ขอบเขตบนคำตอบที่เก็บไว้** (replay บอกที่ที่การกระทำตก ไม่ใช่ผลได้): (a) token-channel 100 คำตอบ / 16 คำถาม / 4 ตระกูล (token ที่ใช้ 1,679,688)
frozen10 96 / 48 / 4 (904,981) ค่าเท่ากับ gold ด้วย sympy ทุกค่า; ภายในโหมดระบบ (b) และ (c) ไม่ตกบนแถวเหล่านี้เลย เพราะทุกคำถามที่เข้าถึงเป็น
การคำนวณตายตัวที่ (a) ตอบก่อน **แผน fork ขยาย:** bank ของ B มีสามแขน write (ไม่มี token), treat (ปิดอย่างเดียว), base แต่ละแขน 21 prefix x 4

### เส้นทางเดียวของ route (การทบทวนรายการที่ถอนไว้ 2026-11-26)

- **ทุกค่าที่ software เขียนลงในคำตอบสุดท้ายผ่าน second evaluator เสมอ:** เขียนเฉพาะเมื่อทั้งสองตรงกัน ค่าที่ตัวที่สองอ่านไม่ได้ไม่เขียน ครอบคลุม route (a), (b),
  `--exact-answer` และ `--verified-close` คำถามแบบ surd จึงไม่ถูกเขียนโดย software อีก ขอบเขตของ (a) ลดเหลือ token-channel 80 คำตอบ / 13 คำถาม,
  frozen10 90 / 45 ทุกค่าเท่ากับ gold
- **เส้นทางเดียว:** `--exact-answer` และ `--verified-close` เป็นตัวอ่าน (`route_read`) และการเขียน (`write_final`) ของ route; การเขียนทับ box ของ
  `--exact-answer` ไม่ทำภายใต้ `--system-route` (route ตัดสิน)
- **`--loop-block` คือจังหวะ loop ของ `--sandbox-open force`** (การกระทำเดียว เส้นทางโค้ดเดียว)
- **สิ่งที่ fork bank วัดหลังการกระทำ** (`scripts/pc/fork_bank_read.py`): นอกจากคำตอบสุดท้าย (จับคู่กับ base) ยังวัดคำทบทวนต่อ 1,000 คำ สัดส่วนที่มีคำทบทวน
  ใน 100 คำแรก การกระทำต่อ loop หลังจุดตัด และบรรทัดเท็จที่เขียนซ้ำ เพราะบันทึกเรื่องข้อความที่แทรกทำให้ `reason` น่าสงสัยที่สุดและ `silent` ได้เปรียบ

### การกระทำของ wrong path เป็นความคิดของ model เอง (ผู้พัฒนา 2026-11-26)

`--wrong-path` มีสี่ค่า: `check` (ตัวเลือกของ General Style: หลังถอยกลับ steer การเปิดการตรวจในแบบของ model เอง จากคำเปิดการตรวจที่ model เคยเขียนในคำตอบเดียวกัน
ถ้าไม่มีใช้คณิตศาสตร์ล้วน แล้วตามด้วยข้างที่มีตัวไม่รู้ค่าแทนค่าแล้ว `=` ค่าที่คำนวณ ไม่มีขึ้นบรรทัดใหม่ ให้ model เขียนต่อและสรุปเอง; ถ้ายืนยันค่าเท็จซ้ำ ลด token แบบ silent หนึ่งครั้ง),
`silent` (ตามที่สร้าง), `fact` (บรรทัดข้อเท็จจริงเปล่า เปรียบเทียบ), `sentence` (เดิม `reason` ประโยคคงที่ในเสียงของ software เป็นแขนเปรียบเทียบเท่านั้น)
ไม่มีป้ายหรือวงเล็บกำกับ token ของ software ในข้อความ บันทึกใน events แทน **ลำดับในขั้นเดียว:** เขียนค่าที่ตรวจแล้ว ถอยบนทางที่พิสูจน์ว่าผิด ค่าที่ steer แล้วจึงปิด loop
**ตัวตรวจ:** ทศนิยมที่ปัดถูกหรือส่วนจำนวนเต็มของค่าที่ไม่ใช่จำนวนเต็มเป็น unknown ไม่ใช่ false **การตั้งของ model เอง:** `read_setup` รับเงื่อนไขจากบรรทัดตั้งโจทย์ของ model
ไม่เคยรับรองครบ จึงไม่ปิดช่วงคิด **fork bank แขน C:** base, check, fact, sentence วัดคำตอบ คำทบทวน และ loop หลังการกระทำ

### แผน fork test เดิม (T11, ก่อนรอบสอง, แทนที่ด้วยด้านบน)

1. **B:** prefix คือคำตอบที่ B จะทำ ตัดหลังบรรทัดที่ตรวจแล้ว: คำตอบผิดทั้งหมดที่ B เข้าถึง (9 คำตอบ 6 คำถาม dm_div_big ทั้งหมด)
   และตัวอย่างคำตอบถูกตระกูลเดียวกัน 12 คำตอบ 9 คำถาม; ต่อ prefix ต่อ 4 ครั้งแบบปิดและ 4 ครั้งแบบไม่ปิด seed เดียวกัน stack ของ smoke
   บวก `--closing-line` ทั้งสองแขน; เทียบ rule, exact scorer, API reader, รูปของค่าสุดท้าย, คลาส, token ถึงจบ, loop close; 21 x 8 = 168 ครั้ง
2. **C:** prefix คือค่าเท็จของ `miss1/b dm_div_big-9991#0` และบรรทัดของ D8 ตัดที่ตำแหน่งการกระทำ สี่แขน: ไม่ทำอะไร, `silent`, `fact`,
   `reason` (และตัวเลขที่ D8 steer ที่ D8 ทำ) แขนละ 6 ครั้ง; เทียบว่าค่าเท็จกลับมาใน 20 บรรทัดหรือไม่ คำตอบสุดท้าย token และคลาส; 90-120 ครั้ง
   บอกว่าการกระทำใช้ได้กับกรณีเหล่านี้หรือไม่ ไม่ใช่อัตรา
3. **A:** ยังไม่มี fork test จนกว่า run จะบันทึกความน่าจะเป็นของ fence ที่ต้นบรรทัด (สัญญาณ 7) และบล็อกรันบน VM
