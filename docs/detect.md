# Detection

Detection is everything that decides **where a calculation is, or is about to be**: the stop at `=` and the reader that takes the
expression before it, the reader of the question itself, the engine's own token-level parser and the way it intercepts the decode
loop (including the MTP draft), the natural-language levels a parser cannot see, and the signals that see a calculation coming
before it is written (the MoE router). What is done with a detected value (the form
it is spelled in, the notes, the closers) is in the inject and antiloop pages.

**The detectors are meant to be used together; each covers another's blind spot** (developer, 2026-11-10). The text readers see
only what is written, and only once it is written: the `=` stop misses a value written with no `=`, the question reader sees only
what the question states, the loop checks see the shape of a repeat but not what is repeated. The drafter's draft tokens show the
next few tokens before they are verified; the MoE router shows a calculation coming before its first token. Hidden-state probes are dropped (developer, 2026-11-25) [^dropprobe].
Full effect comes from combining them (the latent signals arm, an exact parse acts: [`UnifiedDetector`](#unifieddetector-fusion)),
not from picking one as best. **Not yet used live:** the drafter's draft as a reading (the engine only drops drafts after a put),
and the MoE router (offline: 83 % at k = 2 on Qwen3.6). Each detector is judged inside its own condition, and every one has a
status in the arm being run: [detection coverage plan](plans/2026-11-10-detection-coverage-plan.md). The router is the next step, with the move to **Qwen3.6-35B-A3B**; the
4B is dense and has none.

| Mechanism | What it does (one line) | Runs on | In best config? | Best measured result | Status |
|---|---|---|---|---|---|
| [`=` stop and expression reader](#the--stop-and-the-expression-reader) | Every request stops at a token that is `=`; `mathexpr` takes the longest exact expression that ends the line | tir4b (vLLM/llama-server) | yes | H3 fresh set: 94.4 % of plain-arithmetic `=` read (30,194 / 31,996) | in best config |
| [MathBackend-aware reader](#mathbackend-aware-reader) | Also reads general function calls (`\gcd`, `\binom`, `comb(`, `\det` ...) before `=` | tir4b (vLLM/llama-server) | yes (`--mathbackend`) | not separately measured | in best config |
| [Question reader](#question-reader-catch-point-1) | Reads the computation a question states, before the model starts | tir4b (llama-server) | yes, as `--question-line` (in `stack`: the question's one computation as `expr = value` at the start of the thinking); arithmetic mode's `--question-value` no | 160 / 160 DeepMind questions read to gold's exact value; widened to any request wording and LaTeX (2026-11-11, [D19](failures.md)): MATH-500 6 reads, 6 gold, GSM8K 0 of 1,319 | in best config (`--question-line`); `--question-value` kept as option |
| [Engine parser `parse_inline`](#engine-parser-parse_inline) | Finds `A op B =` on token ids inside Strata's decode loop | Strata engine (xeno/mip-sandbox, not in main) | no | 48 / 48 long-number word problems, 249 against 457 tokens per answer | engine only |
| [Engine interception and MTP draft drop](#engine-interception-before-the-kv-cache-and-the-mtp-draft) | The token after `=` is replaced before it is fed back; drafts after it are dropped; the value goes in as one window | Strata engine (xeno/mip-sandbox, not in main) | no | 5-digit multiplication: 137, 142 against 491, 522 tokens per answer (ABBA) | engine only |
| [Natural-language levels 0 / 1 / 2](#natural-language-levels-0--1--2) | Labels each computed number by where its operands are | offline tool | no | GSM8K: level 0 29 %, 1 30 %, 2 41 % of 293 labelled numbers | built, measured, kept as option |
| [Sidecar (natural-language firing)](#sidecar-natural-language-firing) | A small model proposes operation + operand pointers at a number the parser cannot read | Strata engine (xeno/mip-sandbox, not in main) + offline training | no | none (see note) | engine only |
| [The MoE router](#predictive-probes-and-the-moe-router) | The router's expert picks as a signal that a calculation or a re-check starts within k tokens (hidden-state probes dropped 2026-11-25) [^dropprobe] | offline tool (A100, HF weights) | no | k = 2: router 83 %, text 53 % of 3,176 onsets | built, measured, deferred until an engine exposes it |
| [`UnifiedDetector` fusion](#unifieddetector-fusion) | Latent signals may only arm; any act needs the exact parse | offline tool | no | — | built, not measured yet |
| [Readiness classifier](#readiness-classifier) | A head on the final 2,560-wide activation: is this a calculation-ready point? | Strata engine (xeno/mip-sandbox, not in main), diagnostic | no | none presented (cut 2026-11-25) [^dropready] | cut 2026-11-25 |
| [Hand-value check reader](#hand-value-check-reader---check-hand) | Reads every relation on a finished line and flags a value that is wrong | tir4b (vLLM/llama-server) | no | no coverage number yet (see note) | built, measured, kept as option |
| [Catch-point map](#catch-point-map) | The 12 places in the pipeline where a calculation can be noticed, ranked | plan | — | — | spec only |
| [Coverage tool](#coverage-tool) | caught / should-have-caught per mechanism from a run's ids | offline tool | — | — | built, measured, kept as option |
| [Closed-equation reader (D8)](#readers-built-2026-11-25-not-wired-closed-equation-algorithm-tracker-repeating-decimal) | Reads a finished line of the division algorithm, a factor pair or a factorization as true / false / unknown under every reading | tir4b `--closed-equation` (with `--stream-detect`) | yes (`stack`) | 144 stored answers: 829 false lines, 2 acts, both values right; no measurement of its own apart from `stack` | in best config |
| [Algorithm tracker (S6, L5)](#readers-built-2026-11-25-not-wired-closed-equation-algorithm-tracker-repeating-decimal) | Holds the trace of Euclid, trial division or long division and knows every later step | tir4b `--algorithm-track` (with `--stream-detect`) | yes (`stack`) | 144 stored answers: 841 acts; on 823 lines where D8 also acts the values agree; no measurement of its own apart from `stack` | in best config |
| [Candidate check (G1)](plans/2026-11-26-candidate-check-design.md) | Judges a value the model states as its result against the question, exactly: a fixed computation or a named operation in words (remainder, units digit, digit sum, inverse mod m, least n, G6's enumerations) by equality, conditions in symbols (defined functions put in, exact sides, vectors with dot and cross products) by substitution, an expression to rewrite by identity; true / false / unknown with the fact | `tools/igc/candidate_check.py` (B and C read it) | no | census 100 MATH-500 questions (development): 10 read, V = 26: 8; held-out 100 (read once): 10 read, gold true 9 at `4e5ffd4`, 8 since the review's R6 fix of 2026-11-26 (one condition not evaluated as written at the gold: unknown, the safe side), false 0; stored answers: 0 wrong verdicts against the gold | built, tested on generated cases (sympy the oracle) |
| [Verified candidate close (B)](plans/2026-11-26-candidate-check-design.md) | Closes the thinking at the first stated candidate checked true and the whole answer; writes no value (the model's own class) | tir4b `--verified-candidate-close` (with `--stream-detect`) | no | replay: wrong answers reached, token-channel 5 / 3 questions, frozen10 3 / 2 (4B NVFP4 W4A8 · llama.cpp(+MIP)) | built, off; fork bank built (21 prefixes), not run |
| [Wrong path (C)](plans/2026-11-26-candidate-check-design.md) | Steps back where software knows a value is false and not what is right (a stated candidate under conditions, identity or vectors; a false decomposition of N with no number fixed): `silent` lowers the false value's first tokens, `fact` steers the fact, `reason` adds one fixed sentence; where software knows the right value it steers that as before | tir4b `--wrong-path {silent,fact,reason}` (with `--stream-detect`) | no | replay: 1 false line on a wrong answer, 1 on a right answer; fork bank built (2 prefixes) | built, off; fork test planned |
| [Repeating-decimal reader (I2)](#readers-built-2026-11-25-not-wired-closed-equation-algorithm-tracker-repeating-decimal) | The pre-period, repetend and period of a quotient, four notations | tir4b `--repetend` (with `--channel --inline-calc`) | yes (`stack`) | 144 stored answers: 3 acts within the bound; no measurement of its own apart from `stack` | in best config |
| [Stream detectors, the conflict rule, per-detector counts](#stream-detectors-the-conflict-rule-and-per-detector-counts-built-2026-11-25) | The loop detectors read every token inside the channel service; one rule for two findings at one step; every detector reports its counts | channel service (tir4b `--channel`) | records on every arm, `stack` and control included (`--stream-detect`, no act); acting (`--stream-act`) no | replay parity on 144 stored answers: 0 differences | built, replayed; acting (`--stream-act`) tested with a fake shim only |

## The `=` stop and the expression reader

- **Trigger.** `tir4b` builds `ids.equals`, every token whose text stripped is `=`, from the tokenizer itself
  ([`../tools/igc/tir4b.py`](../tools/igc/tir4b.py):128), so it runs unchanged on another model's tokenizer. With `--inline-calc`
  (or `--logit-value`) every request in thinking and in the answer stops on those tokens (`tir4b.py`:935); on llama-server they
  become the stop word `=` (`stop_words`, `tir4b.py`:1671).
- **What is read.** The text before the `=`, last line only. `mathexpr.expression_before`
  ([`../tools/igc/mathexpr.py`](../tools/igc/mathexpr.py):355) tries each start from the left; the first that reads whole and holds an
  operator wins. It reads ASCII, LaTeX at any depth and Unicode, keeps `12,510,204 \times 100` whole, and refuses a symbol, a word, a
  mixed number (`2\frac{1}{3}`), a root or power that is not exact and a value too large to be a step.
- **Rules that skip a start** (each from a case in the traces, `mathexpr.py`:363-370): a minus after a symbol is binary, `- ` opening a
  line is a bullet; a factor beside a number (`3^3 5^1`) or a function's argument (`\sin 84^\circ`) has no value of its own; the tail of
  a longer expression (`Z / (7/3)`, `\sum (1/4 \times 1/4)`) is not a value.
- **Lines with no value true under every reading** (2026-12-02, #30, [failures D20](failures.md#detection)): a minus spaced on both
  sides after a word (`2,400 head - 150`: the quantity in words is its left operand; a sign glued to its number, `is -3`, is still a
  sign), and, in the `--mathbackend` reader, a number, a space and a bracket of two bare integers joined by `/` or by a dash that reads
  as a range (`150 (2001/2003)`, `40 (2018-2019)`, `40 (1914-18)`: a mixed number, a date, a range or a label besides a product). No
  start that holds such a mark, or follows it in the same statement (no relation, `;` or sentence end between), gives a value
  (`mathexpr.refused_by_marks`, `unified_detect._unread_marks`). Replay: F's 480 Search control answers 13 puts, 0 misreads, unchanged;
  stored math (140 questions) 65,862 puts, none changed.
- **What is done.** The expression and its exact value go to the put (inject page). If nothing reads, nothing is put and the model
  writes its own value.
- **Measured** on H3, 1,526 traces of models and sources no rule was written from (Qwen3-235B-A22B OpenThoughts4 math 303, Gemini
  thinking s1K-1.1 about 1,000, DeepSeek-R1 s1K-1.1 non-math 123, DeepSeek-R1 OpenThoughts science 100), code `1d573ae3`, measured once
  before anyone read H3: plain-arithmetic `=` caught / should catch **94.4 % (30,194 / 31,996)**; the two development sets gave 96.4 %
  and 96.0 % (mip-research#19). What H3 still does not read, 1,052 of the 31,996: unbalanced tails (mostly named points and matrix rows)
  342, roots 95, `...` decimals 89, huge powers refused by design 87, fractions 70, spaced factors 52, fractional powers 52, pi in
  degrees 52 (mip-research#19).
- On the round-1 A100 arms (**4B bf16 · vLLM · A100**, 120 fresh questions), software computed **19,546 of 19,636** `=` (mip-research#19).
- Where it lives: [`../tools/igc/mathexpr.py`](../tools/igc/mathexpr.py), `inline_found` / `_inline_general` in
  [`../tools/igc/tir4b.py`](../tools/igc/tir4b.py):302-347.

## MathBackend-aware reader

- With `--mathbackend`, `_inline_general` reads through `unified_detect.expression_before_with_mathbackend`
  ([`../tools/igc/unified_detect.py`](../tools/igc/unified_detect.py):495), which takes `mathexpr`'s expression and, ahead of it, a
  longer one that holds a call (`\sqrt{2} \cdot 4 + 1` is not 5).
- **Calls it reads** (`_FUNC_CALL`, `unified_detect.py`:65): `\gcd`, `\lcm`, `\varphi`, `\det`, `\operatorname{...}`, and plain `gcd`,
  `lcm`, `totient`, `modinv`, `catalan`, `derangements`, `bell`, `partition`, `stirling1/2`, `lucas`, `fibonacci`, `comb`, `perm`;
  `\binom{n}{k}`; LaTeX matrices for a determinant only when `\det`, `determinant` or vertical bars say so.
- **The resulting rules** [^p23]:
  - only general primitives reach the inline path; ops named after one problem stay in the backend, out of the inline path;
  - bare `C(` and `P(` are not read: points are named P and C (`unified_detect.py`:83, :173), and `P(n, k)` with k > n is a point (:198);
  - Greek letters other than `\varphi` are not read (`\sigma(1)`, `\tau(2)`, `\mu` name other things, `unified_detect.py`:68-69);
  - arguments past a size bound are refused before computing (`unified_detect.py`:70-71);
  - the tail of a longer expression has no value of its own (`C(9, 3) + gcd(15, 25)` is not 5).

## Question reader (catch point 1)

- `question_read.read(question)` ([`../tools/igc/question_read.py`](../tools/igc/question_read.py)) returns the expression in plain
  notation and its exact value, or None. It reads an expression (`What is 20*(-8)/(-60)*329?`) or its English (`Subtract 3 from 7`,
  `What is 3 less than 7?`, `the product of 2 and 5`). None for a word problem, two candidate expressions, or symbols.
- Used by `--question-value` (`tir4b.py`:1247): when the model's copy of the question's computation gives another value, the question's
  value is put. Also used by `--loop-value` before a loop close (`tir4b.py`:1200).
- **Measured** offline on the 160 DeepMind rows: **160 / 160 equal gold's exact value, 0 wrong**, including the 4 rows the model copied
  wrong (Strata-xeno#298). In run pc9 it fired on 4 of 4 copy errors (Strata-xeno#298). [^qread]
- To use it: pass `--question-value` (arithmetic mode in the README); it acts only where the question states one computation.
- `question_read.read_exact(question)` (2026-11-10, first for `--exact-answer`, withdrawn as a model fix, ERRATA MR-35; now the trigger of `--question-quote`): as `read`, and also a question whose one computation has
  square roots (`Simplify (6*(-3*(3 + (sqrt(108) + ...)*-5 + 4) + 5))**2.`), computed exactly by `exactexpr` as `a + b\sqrt{n}`. Any
  letter beyond `sqrt` and the lead word, and it reads nothing. Round 9 read none of the 10 `simplify_surd` questions, and 3 General
  answers there were lost to loops on the parentheses ([plan](plans/2026-11-10-round9-fixes.md)). **Checked** offline against gold
  (`results/exact-answer-r9/reader_check.py`, frozen9, fresh, eval, lb1, pc9-dev rows): 84 of 379 rows read (every `div_big`,
  `mixed_longer`, `mul_div_longer`, `simplify_surd` row; no word problem, contest or MATH row), **84 of 84 equal gold, 0 wrong**.

## The question grammar: a question is read only when all of it is consumed (2026-11-26)

Two outside reviews in a row (R1-R20, then G1-G14) found the readers that decide software may **write** an answer or **certify** one
as the whole answer accepting a question by a bag of allowed words and by stripping what they did not understand (closing punctuation,
prose outside `$...$`, a trailing clause). The acceptance is now closed by construction: on every write or certify path, a question is
read only when a strict grammar consumes its WHOLE text. Nothing is stripped, skipped or ignored; a character no named part takes
refuses the read. What is refused now that was read before: a `!` that ends an expression (`Can you calculate 5 + 3!?`), yes/no and
count questions (`Is there a solution to $2x+3=7$?`, `the number of $x$ that satisfies ...`), anything after a named request (`...,
then add 1`), LaTeX spacing anywhere in a formula (`2\,\frac12`), a number right after a bracket or a factorial (`(a)b`, `3!4`), any
character outside ASCII and `× ÷ −` (a non-breaking space, a zero-width space, look-alikes), a formula ending in `;` or `:`, and `one`
or any other word outside the phrases below.

| Path | Module, function | The grammar (each part named; anything else refuses) |
|---|---|---|
| route (a), `--exact-answer`, `--verified-close`, the fixed route | `question_read.read_exact` (`read`, `raw_expression`) | the first line, then only answer-format lines (`FORMAT_LINE`); `[greeting] [head] body [tail] [= ?] [? or .]`; head: one phrase of `HEADS` (`what is`, `calculate`, `can you compute`, `tell me the value of`, ...); body: one expression of the tokens `_ETOK` (ASCII digits in valid groups, `+ - * / ^ ** ( ) [ ] { } × ÷ −`, `!` after a number or bracket and never last or twice, `\times \cdot \div \frac \sqrt \left \right`, `sqrt(`), or one `VERBAL` form; no two readings (`two_readings`) |
| the second evaluator, value questions | `second_eval.read_question` | written apart (word tuples and a character set, no regular expression over phrases, no import): `_Q_PREFIXES` / `_Q_WHAT_PREFIXES` + expression (`_Q_CHARS`, `_Q_COMMANDS`) + `_Q_SUFFIXES` / `_Q_WHAT_ENDS` + terminator; `divide a by b`, `a W b` with W an infix word; a plain-text expression's power with two readings refused (`_q_power_refusal`) |
| route (b), equations | `second_eval.confirm_question_equations` | the prose, each formula `@`, is one of `_Q_EQ_SENTENCES` (`Solve @ for @.`, `If @, what is @?`, `Find @ if @.`, ...): every one asks for THE value of one unknown; the unknown's `@` one letter, every other `@` an equation in it; a question with no `$` split by its own `_q_plain` (plain-text formulas, `_q_plain_refusal`) |
| route (b), `--verified-candidate-close` (B), `--wrong-path` (C), `--system-route (c)` | `candidate_check.read_question` | `question_body` (ASCII and `× ÷ −` only; format lines only at the end), `grammar_prose` (each formula `@`, a final `.` or `,` moved out, no spacing, no `;` `:` at a formula's end), then ONE of `FORMS` and any of `FORMATS`, every `@` in its role: U the unknown asked (a letter or a tuple of letters), C a relation, E an expression, D a definition, V the vector asked; a body with no `$` split by `plain_formulas` (plain-text formulas, `_plain_two_readings`) |
| the named operations | `candidate_check._read_named`, `enumeration_read.read` | whole-text forms: the remainder, the units digit, the digit sum, the inverse modulo m with at most one range sentence (`_INV_FORM`), the least positive integer; the enumerations' own forms on the whole text (no paragraph dropped, no mark stripped) |

What each form asks is part of the grammar (`FORMS[kind]`): `fixed` (the value of a fixed expression), `value` (THE value of the
unknown under the conditions), `all` (every solution), `pair` (an ordered tuple), `roots`, `identity` (with its verb), `vectors`.
`how many`, `is there`, `true or false`, `which is larger`, `the sum of the roots`, `x + y` are in no form, so they are refused.

**Plain-text formulas (2026-11-26, the developer: "widen the grammar now").** The case, stated without any set's wording: a question
may write its formula in ASCII inside the sentence, with no `$` (`Solve 3*x + 2 = 11 for x.`, `Calculate (4 - 6)/2.`, `What is x if
2*x = 5?`). Such a formula is read exactly where it has one meaning, and refused everywhere else. The statement below is implemented
by every reader on the certify / write path with its own code (route (a) `question_read`, `second_eval`, `candidate_check`, the
gate's `trust_gate`):

- **When.** Only a question body (after the answer-format lines are taken off) with no `$`, no `\`, no `{` `}` `[` `]` and no `@`:
  a question that mixes a `$` formula with a plain one is not read as plain text (a plain letter beside `$x$` stays prose, as before).
- **The formula characters.** ASCII digits; `+ - * / ^ ( ) = < >` (`**` is two of them); a letter that stands alone (its run of
  letters and apostrophes is one letter long: `x` in `3*x`, never the `s` of `x's`); `.` only between two digits (a decimal point);
  a space only between two formula characters. Anything else is prose: a word of two or more letters, `,` `;` `:` `?` `!`, a `.` that
  is not between two digits (a sentence period, also right after a number: `= 4.` ends the sentence).
- **The extent.** A formula is a maximal run of formula characters, its spaces at both ends taken off. So the formulas of `Solve 3*x
  + 2 = 11 for x.` are `3*x + 2 = 11` (between the request word and the word `for`) and `x` (between `for` and the final period); in
  `What is 2 + 3?` it is `2 + 3`. A run that is a bare number (digits and a decimal point only) is not a formula: it stays in the
  prose, which no form of the grammar holds, so such a question is refused as it was (`the remainder when 2^100 is divided by 7`).
  The prose is the text with each formula replaced by `@`; the grammar must then consume the whole prose exactly as for `$` formulas
  (`solve @ for @.`), so nothing is stripped or skipped.
- **The readings.** `^` and `**` are powers; `*` is the explicit product; `/` divides, left to right with `*` (the convention already
  read inside `$`); a minus at the start, after `(`, a relation or another operator is unary. Juxtaposition only where its reading is
  one: a number directly before a letter or `(` (`3x`, `2(x + 1)`), as already in the linear form.
- **Refused, each a notation with two readings or a product written without its sign** (in every reader, for plain text; the `$`
  rules are unchanged): a space between two operands (`2 x`, `x 3`, `a 2*x`: an English `a` before a formula); a digit, a letter or
  `(` right after a letter (`x2`, `x(`: a function or a product; `xy` is a word) or right after `)` (`(x)2`, `(x)(y)`, `(x)y`); a
  product juxtaposed right after a `/` and its number (`1/2x`, `1/2(x + 1)`: (1/2)x or 1/(2x)); a power tower (`2^3^2`, `2**3**2`:
  right or left association); a unary minus before a power (`-2^2`, `-x^2`, `-(2)^2`: -(2^2) or (-2)^2, refused as `ambiguity`
  refuses it inside `$`); two signs side by side (`4 +- 1`: plus or minus written in ASCII; `--`: a dash; `4 - -1` with its space
  is read); and every refusal of the reader the formula then goes through (a chained division with a letter, `x/2/2`).
- **Unchanged.** Which forms are trusted (`fixed arithmetic`, `linear equation`), grammar A and grammar L, the canonical candidate.
  A plain-text question in a trusted form is the same question as its `$` spelling, so it gets the same reading and the same acts; in
  an untrusted form it is read for the record and never acts. Route (a) already read plain arithmetic (its `body` was `$`-optional):
  only the refusals above are added there, so `What is 4 +- 1?` (answered 3 at once before: grammar A takes `+ -1`) and `What is
  -2^2?` are no longer read in plain text. Inside `$`, `-2^2` is read as before; two signs side by side are refused inside `$` too
  since `5f069e2` (`$4 +- 1$` had been answered 3 at once; route (a) refuses it and the gate reads it as untrusted; ERRATA MR-50).
- **Reach (I ran it, 2026-11-26, PC, no model).** Test bed 2 (`results/bed2/`): the 'linear equation' form reads 20 of the 20
  `linear_1d` rows in the dataset's own plain text (0 before); the gold passes `close` and `write` on all 20, gold + 1 passes
  `wrong_path` and `return` on all 20; the 20 fixed-arithmetic rows are unchanged (20 of 20 answered by route (a), all equal to
  the gold). `scripts/pc/route_reach.py` on `review-round2/questions.json` (301 distinct questions) and
  `scripts/pc/candidate_reach.py --census-only --heldout` (census 105, held-out 100): the output before and after is identical,
  line for line (route (a) answers no new question; the MATH questions use `$`). The guards: `tools/test_plain_text_grammar.py`
  (both spellings of 200 generated linear equations and 200 fixed computations read the same in every reader, the value the
  oracle's; the two-reading notations refused by every reader), `RouteBPlain` in the mutation guard, the plain sentences in the
  differential fuzzer.

**The whole answer (`unique`) is a proof, not a sample.** A candidate equal to the value is certified the whole answer only when it is
written as a value (`_value_form`: an integer, a decimal, a reduced fraction, a surd in simplest radical form; and the form the format
sentences ask: `a common fraction`, `simplest radical form`). An identity is certified only in the form its verb asks (`_asked_form`:
expand, an expanded polynomial; simplify, that or one monomial; factor, a product over Z of factors irreducible over Q by a proof). A
vector system is certified only when it is proved affine (it vanishes, less its linear part, on the grid {0..k}^n, k the times v is
written: a degree bound) and of full rank by exact elimination.

**What the two evaluators share:** the question's text and the value's text, and the specification both grammars were written from
(AGENTS.md's rulings on what software may write). No code, no pattern, no list: `second_eval` imports only `math`, `re`, `decimal`,
`fractions`. A fault in the specification itself would be common to both; the mutation guard below is the check against that.

**The standing guard:** `tools/test_question_grammar_mutation.py`, 200 accepted questions per form (route (a), route (b), the named
operations, expand), six mutants each (inserted, appended or substituted words, punctuation, LaTeX spacing, a second sentence or line,
digits, operators, unicode look-alikes). Every mutant is refused, or its written or certified value equals the oracle's reading (an
oracle written in the test: the template it generated around arithmetic it evaluates with Fraction and math.factorial, or sympy).
On this tree (I ran it): route (a) 1,198 mutants, 1,124 refused, 74 written and equal to the oracle; route (b) 1,200, 1,191, 9; named
1,200, 1,191, 9; expand 1,199, 1,184, 15; 0 failures. A larger run (1,500 questions and 12 mutants each per form, about 72,000
mutants) also gave 0 failures after the fixes it led to (a product without its sign, unicode spaces, `;` in a formula, the named
operations' slots).

**Reach before and after** (`results/token-channel/route-reach-round2.txt`, `results/token-channel/candidate-reach.txt`): route (a)
writes the same questions on every source as before (token-channel 16 of 25 questions, frozen10 48 of 48, stage3-forks 7 of 11, the
L4 looks 6 of 6, census 1, held-out 1); the candidate checker reads the same questions on the census (10) and the held-out set (10);
the held-out golds certified whole 6 -> 5 (`\frac 59` is not read as a value); on the stored answers, the lines refused as not
asserted grew (a subject before the answer, a rejection after the box) and B's acts on wrong answers went 3 -> 2 (`30436 +
1042/1159` is not a value). [^grammar-heldout]

[^grammar-heldout]: The held-out set was read once on 2026-11-26 before this change, and its read questions were looked at while the
grammar was written (its forms are standard English requests, but the set is no longer a fresh measure of the grammar's reach).

## Trusted forms: one gate before every act on a certified value (the third review, 2026-11-26)

Three outside reviews in a row found blockers where software certifies or writes an answer (20 findings; then 14, 7 blockers; then
12, 7 blockers: H1-H12 on `d7ada7a`, `tools/test_review_gemini_1126_r3.py`). Fixing each round did not converge, so the acts are now
gated by **form**. `tools/igc/trust_gate.py` holds one registry (`FORMS`, `TRUSTED_FORMS`) of every form or route that certifies or
acts, and one function, `act_allowed(act, question, value_text)`, that every act calls at the point of the act:

| Act | Where it asks the gate |
|---|---|
| `certify` (`unique=True`) | `candidate_check.check` (`gate=True`, the default; `gate=False` is the form's own certificate, for the record and the forms' class tests, read by no act) |
| `close` (B, `--verified-candidate-close`) and `wrong_path` (C) on a stated candidate | `stream_readers.CandidateReader.line` (`self.gate`) |
| `wrong_path` (C) on a false line of the thinking | `stream_readers.ClosedEquationReader._wrong_path` (`line_form='closed line decomposition'`) |
| `answer_now` (`--system-route` (a)) and `write` (route (b), `--verified-close`, `--exact-answer`, `--hand-off`'s box) | `tir4b.Rollout.final_write_ok`, which every `write_final` passes first |
| `close` (B) and `wrong_path` (C) where the stream action is applied | `tir4b.Rollout.take_stream_action`, asked again before the cut (a finding from a service or a reader built elsewhere is not trusted to have asked) |
| `return` (`--system-route` (c)) | `tir4b.Rollout.return_false_answer` |
| `close` (`--code-check`, PY4 (a)) and `answer_now` (`--code-answer`, PY4 (c)) on a code_output question | `trust_gate.program_act_allowed` (the form `program output`: the program re-cut from the question, PY1's static refusal again, the box record's two runs, the candidate by `ast.literal_eval` and `==`), through `tir4b.Rollout.gate(..., program=record)` in `take_stream_action` and `code_answer_at_start`. **Trusted** (added 2026-12-02; moved to trusted by the developer the same day: "treat it exactly as math and antiloop, the sandbox the computer"; no outside round has read it): every such act is live under the usual gates (a paired run against control; a right answer turned wrong or a wrong value written by software stops the mechanism) |
| `close`, `write`, `wrong_path` in the fork bank's arms | `fork_probe.build_rollout` (every act arm; a refused act raises) |

**One chokepoint (round 4, 2026-11-26).** Round 3's claim "every act point asks the gate" did not hold: `--hand-off` boxed and ended
the answer through `inject` + `done` (J1), and the fork probe's close and wrong-path arms never asked (J2), because the test read the
source for one name. Now the acts cannot bypass the gate by construction: `Rollout.gate(act, ...)` asks `act_allowed` and gives a
licence for one put of that act; `Rollout.inject` refuses (`trust_gate.GateBypass`) a put of an act kind (`trust_gate.ACT_KINDS`: a
value in the final box, an answer ended, the thinking closed on a certified candidate, a final answer sent back, a wrong-path line)
without that licence, or with any event in between, and refuses a box (`\boxed{`) opened by any other put except a program's own
output; `Rollout.queue_steer` does the same for a plan handed to the channel. `tools/test_act_points.py` walks the syntax tree of
every module of `tools/igc` and fails on a site (a put, an end, a queued plan) that is not on the registry
`tools/igc/act_points.py`, on a registry entry the source no longer has, and on an `act` site that does not ask the gate earlier in
its own function. The registry, with each site's class and reason (generated by `act_points.table()`, checked by the test):

<!-- act-points table: generated by tools/igc/act_points.py table(); tools/test_act_points.py checks it -->
| module | function | call | kind | class | reason |
|---|---|---|---|---|---|
| fork_probe | `build_rollout` | `inject` | factor fact | value | --factor-fact fork arm: software's factorization of an integer the model wrote, in the thinking |
| fork_probe | `build_rollout` | `inject` | verified candidate close | act | B's close (treat and write arms): r.gate('close', ...) first; refused: ValueError |
| fork_probe | `build_rollout` | `write_final` | verified close | act | the write arm, the live route (b)'s path: final_write_ok on every check (the gate's `write`, the second evaluator) |
| fork_probe | `build_rollout` | `inject` | <expr> | act | C's check / fact / sentence arms (kind from _WRONG_PATH_KIND): r.gate('wrong_path', ...) first; refused: ValueError |
| fork_probe | `build_code_rollout` | `queue_steer` | code raise | value | PY4 (b) V2 fork arm (ruling 13): the box value (checked again against its record) raised among the model's own candidates at the output slot the fork is cut at, in the thinking; mode raise, never inserted |
| fork_probe | `build_search_rollout` | `queue_steer` | call open | no claim | SE3 arm (b), a labelled comparison: the opening token of the call alone raised (call-bias) or forced (call-force) at the fork point; the model writes the name and the query; recorded `call open` |
| tir4b | `Rollout.inject` | `out +=` | - | chokepoint | the one put; an act kind needs the gate's licence, no other put may open a box |
| tir4b | `Rollout.write_final` | `inject` | <expr> | chokepoint | the one write of a final answer; its put is an act kind, licensed by final_write_ok in every caller |
| tir4b | `Rollout.write_final` | `out.append` | - | chokepoint | the end of turn of the template in hand after a licensed write |
| tir4b | `Rollout.write_final` | `done` | stop | chokepoint | the answer ends after a licensed write |
| tir4b | `Rollout.queue_steer` | `steer_queue.append` | - | chokepoint | the one way a plan reaches the channel; a plan of an act kind needs the gate's licence |
| tir4b | `Rollout.route_at_start` | `write_final` | exact answer | act | --system-route (a): final_write_ok('system route (a)') = the gate's `answer_now`, then the second evaluator |
| tir4b | `Rollout.code_answer_at_start` | `write_final` | exact answer | act | --code-answer (PY4 (c)): final_write_ok(..., program=record) = the gate's answer_now, trust_gate.program_act_allowed on the form program output (trusted: moved by the developer 2026-12-02); the box's two runs are the second evaluator |
| tir4b | `Rollout.return_false_answer` | `inject` | answer returned | act | --system-route (c): self.gate('return', ...) before the answer is cut and the fact put |
| tir4b | `Rollout.return_false_code` | `inject` | code answer returned | act | --code-return (PY4d): self.gate('return', ..., program=record) = trust_gate.program_act_allowed on the form program output (a literal not equal to the box value) before the answer is cut and the false side put; the return re-arms (a)'s one-act latch for one more check act (`CodeCheck.reopened`: at most 1 + ROUTE_RETURNS check acts an answer) |
| tir4b | `Rollout.take_stream_action` | `queue_steer` | <expr> | act | a stream action's plan: a wrong-path plan is gated (self.gate('wrong_path')) before the cut and licensed here; any other plan is a computed value (closed equation, quote) and needs no licence |
| tir4b | `Rollout.take_stream_action` | `inject` | verified candidate close | act | B (--verified-candidate-close): self.gate('close', ...) asked again where the act is applied, before the cut |
| tir4b | `Rollout.take_stream_action` | `write_final` | verified close | act | --system-route (b): final_write_ok on every check of the second evaluator, the bare value (written_value) |
| tir4b | `Rollout.close_answer` | `write_final` | verified close | act | --verified-close at the answer cue: final_write_ok('verified close') |
| tir4b | `Rollout.close_answer` | `write_final` | exact answer | act | --exact-answer at the answer cue: final_write_ok('exact answer') |
| tir4b | `Rollout.exact_box` | `inject` | exact answer | act | --exact-answer in the last box: final_write_ok('exact answer') before the box is rewritten |
| tir4b | `Rollout.check_candidate_line` | `inject` | candidate close | act | --candidate-close: the thinking closed when the model's own candidate repeats across its own methods; self.gate('close', ...) on the question and the value first (the developer's ruling of 2026-11-26); refused: no close, the event `trust gate refused` |
| tir4b | `Rollout._hand_off_write` | `write_final` | <expr> | act | --hand-off's box (J1): final_write_ok('hand-off') against the question's own computation (route_read); none read, or refused: nothing is written and the model writes on |
| tir4b | `Rollout.__init__` | `inject` | question line | value | --question-line: the question's one fixed computation read exactly, its value as the thinking's first line |
| tir4b | `Rollout.__init__` | `inject` | question work | value | --question-work (2026-11-15, off): the question line’s working, one true `a op b = c` per operation, computed exactly |
| tir4b | `Rollout.__init__` | `inject` | question close | no claim | --question-close (2026-11-15, off: 3 right -> wrong): the thinking closed after the question line; the model writes the final answer and its value |
| tir4b | `Rollout.put_search_fact` | `inject` | search result | value | --search-bound (2026-11-15, off): a trial division of N gone past sqrt(N), N’s factorization stated exactly, then the phase’s close |
| tir4b | `Rollout.__init__` | `inject` | letter count | value | --letter-count: software's count of the letters of the string the question names |
| tir4b | `Rollout.take` | `inject` | inline value | value | --inline-calc: the value of the arithmetic before `=`, computed exactly |
| tir4b | `Rollout.approx_value` | `inject` | approx value | value | --approx-put: a true approximation after `\approx`, to 10 significant digits |
| tir4b | `Rollout.put_loop_value` | `inject` | loop value | value | --loop-value: the question's computation and its exact value, on its own line, at a loop |
| tir4b | `Rollout.copy_cut` | `queue_steer` | question quote | value | --question-quote: the question's own expression, steered where the model copied it wrong |
| tir4b | `Rollout.copy_cut` | `inject` | question quote | value | --question-quote, as text without the channel |
| tir4b | `Rollout.factor_check` | `queue_steer` | factor fact | value | --factor-fact: the factorization of an integer the model wrote, steered |
| tir4b | `Rollout.factor_check` | `inject` | factor fact | value | --factor-fact, as text without the channel |
| tir4b | `Rollout.quote_at_loop` | `queue_steer` | question quote | value | the question's own expression steered before a loop close |
| tir4b | `Rollout.quote_at_loop` | `inject` | question quote | value | the same, as text without the channel |
| tir4b | `Rollout.closing_line_at_loop` | `queue_steer` | closing line | value | --closing-line: the question's computation and its exact value steered before a loop close |
| tir4b | `Rollout.whole_line` | `inject` | inline value | value | --whole-hint: the value of the whole expression on the model's line |
| tir4b | `Rollout.check_line` | `inject` | hand check | value | --check-hand: the exact value of a relation the model wrote wrong (a profile option's correction line) |
| tir4b | `Rollout.run_pending` | `queue_steer` | block output | value | the model's own program's printed output, steered (class: guided by software) |
| tir4b | `Rollout.__init__` | `inject` | write convention | no claim | the writing convention in the first person at the thinking's start (the developer, 2026-11-26) |
| tir4b | `Rollout.__init__` | `inject` | whole hint | no claim | a hint line of a profile option (outside the General Style arm); it names no value |
| tir4b | `Rollout.take` | `inject` | loop close | no claim | the anti-loop closes the thinking on a loop; the model answers with its own value (AGENTS.md, loops of several kinds); after the steered quote line |
| tir4b | `Rollout.take` | `inject` | end of turn in thinking, closed it | no claim | the model ended its turn inside the thinking after a block: closed so the model answers itself |
| tir4b | `Rollout.take` | `inject` | verify gate | no claim | --verify-gate: a hint line of a profile option (outside the General Style arm); it names no value |
| tir4b | `Rollout.take` | `inject` | forced open | no claim | a block forced open with a sentence: a hint line of a profile option (outside the General Style arm); it names no value |
| tir4b | `Rollout.take` | `inject` | block too long | no claim | the fence closed on an over-long block, with its notice |
| tir4b | `Rollout.on_loop` | `inject` | line end | no claim | a line end |
| tir4b | `Rollout.on_loop` | `queue_steer` | fence open | no claim | detection opens the Sandbox: the fence alone, the model writes the program (the developer, 2026-11-26) |
| tir4b | `Rollout.on_loop` | `inject` | loop hint | no claim | --loop-hint: a hint line of a profile option (outside the General Style arm); it names no value |
| tir4b | `Rollout.on_loop` | `inject` | loop nudge | no claim | a nudge at a loop with no live candidate; names no value |
| tir4b | `Rollout.on_loop` | `inject` | loop close | no claim | the anti-loop closes the thinking on a loop; the model answers with its own value (AGENTS.md, loops of several kinds) |
| tir4b | `Rollout.quote_at_loop` | `inject` | line end | no claim | a line end |
| tir4b | `Rollout.closing_line_at_loop` | `inject` | line end | no claim | a line end |
| tir4b | `Rollout.tool_livelock` | `inject` | livelock close | no claim | a tool livelock (TL-gap) on a call in the thinking: `</think>` before the answer cue; the model writes the value |
| tir4b | `Rollout.queued_line_lost` | `inject` | loop close | no claim | the anti-loop closes the thinking on a loop; the model answers with its own value (AGENTS.md, loops of several kinds); the plain close after a lost line |
| tir4b | `Rollout.close_answer` | `inject` | answer close | no claim | --answer-close: the cue `The final answer is $\boxed` with no value; the model writes the value |
| tir4b | `Rollout.restated` | `inject` | hand-off | no claim | --hand-off: `So the answer is ` after a line that only restated a value is cut; the model writes the value |
| tir4b | `Rollout.hint_due` | `inject` | hint open | no claim | --hint-calc: a hint line of a profile option (outside the General Style arm); it names no value |
| tir4b | `Rollout.tool_reply` | `inject` | tool response | no claim | the reply of a tool the model called (the tool's turn) |
| tir4b | `Rollout.run_pending` | `inject` | repeated program close | no claim | the thinking closed after the model ran the same program again; the model answers |
| tir4b | `Rollout.run_pending` | `inject` | output | no claim | the model's own program's printed output (its turn) |
| tir4b | `Rollout.run_pending` | `inject` | trust hint | no claim | --trust: a hint line of a profile option (outside the General Style arm); it names no value |
| tir4b | `Rollout.run_pending` | `inject` | close after a fitting result | no claim | --trust: the thinking closed after a program output that fits; the model answers |
| tir4b | `Rollout._request` | `done` | length | finish | no room left in the context |
| tir4b | `Rollout.take` | `done` | length | finish | no room left in the context |
| tir4b | `Rollout.take` | `done` | stop | finish | the model's own end of turn, or the model's own value after the answer cue (nothing software wrote) |
| tir4b | `Rollout.on_loop` | `done` | stuck | finish | a loop no mechanism handles: stopped, no answer written |
| tir4b | `Rollout.tool_livelock` | `done` | stuck | finish | a tool livelock (TL-gap) with no --answer-close: stopped as the bench guard stops a loop, no answer written |
| tir4b | `Rollout.take_stream_action` | `done` | length | finish | no room left in the context |
| tir4b | `drive_http.one` | `done` | length | finish | nothing came back at the limit |
| tir4b | `Rollout.take` | `out +=` | - | model | the model's generated tokens |
| tir4b | `Rollout.exact_box` | `out.append` | - | model | the model's own end of turn, taken off and put back |

Sites: 74 (act 15, chokepoint 5, value 19, no claim 26, finish 7, model 2).
<!-- end act-points table -->

The classes: **act** (licensed by the gate in the same function, refused at run time without it); **chokepoint** (the chokepoint's
own lines); **value** (a value software computed exactly, or the question's own words, put or steered in the thinking: outside the
gate's scope by the rules, the model writes the answer); **no claim** (a put that asserts nothing about the answer's value: the
anti-loop's closes, the answer cue, a fence, a line end, a profile option's hint); **finish** (an end with nothing written by
software); **model** (the model's own tokens). `--candidate-close` (a close on the model's own repeated candidate, a heuristic, not
an exact check) is an **act** (the developer's ruling, 2026-11-26): it closes only when the gate licenses `close` on the question and
the value; refused, nothing closes and the event `trust gate refused` (by `candidate close`) records it.

An untrusted form may still be read and judged true / false / unknown for the record; it never acts. The gate does not trust the
readers it guards: for a trusted form it reads the question and the candidate again with its own small parsers, computes the answer
with `Fraction`, and acts only when its reading and the readers' agree.

| Form | Status | Why |
|---|---|---|
| fixed arithmetic | **trusted** | route (a) and the fixed route on grammar A: integers and decimals (no comma, no leading zero), `+ - * /`, `\times`, `\cdot`, brackets, `\frac`; no juxtaposition, no power, no root, no `\div`. LL(1), one parse; `*` `/` of one level left to right is its only convention, and without powers `-a*b` has one value. No blocker in round 3 |
| linear equation | **trusted** | one equation of degree 1 in one letter (not `e`, `i`), grammar A plus the letter and a coefficient before the letter or a bracket, never after `/`; one of seven request sentences, no restricting word, no format sentence, no function. One root, computed by the gate. No blocker in round 3 |
| route (a) verbal | untrusted | H11 |
| fixed surd or power; value forms with surds | untrusted | H5, H6a |
| fixed other (`\div`, the checker's own closed reader) | untrusted | outside grammar A |
| function substitution | untrusted | H4 |
| named operations; enumeration | untrusted | H5; H3 |
| conditions (other); conditions restricted; all / roots; pair | untrusted | H1 (and not reviewed as their own form) |
| identity expand / factor / simplify | untrusted | H6b |
| vectors | untrusted | H2 |
| closed line decomposition (C on a false line) | untrusted | not reviewed as its own form |
| setup; not read | untrusted | a check against the model's own setup never closes nor writes |

**The candidate an act reads** (`trust_gate.canonical`): matched `$...$` or `$$...$$` and one `\boxed{}` around it (for the linear
equation also `x =`), ASCII spaces only, then an integer, a terminating decimal with no trailing zero (true acts only: a decimal never
makes a path false), or a reduced fraction `p/q` or `\frac{p}{q}` (q > 1, the sign before it). A double sign, a zero term, an
unreduced fraction, a surd, a word, an unmatched `$` or a no-break space acts on nothing. A false act (`wrong_path`, `return`) is
also refused on an integer reading of a non-integer answer (`trust_gate.integer_readings`: its floor, ceiling, truncation, or a
correct rounding half up or half even, which together are its floor and its ceiling: `0` and `1` for 1/3, `3` and `4` for 23/6,
`-4` and `-3` for -7/2): such an integer is "unknown", never false (the developer's rulings of 2026-11-26; the ceiling and the
roundings were added by the second ruling of that day; `candidate_check`'s fixed route judges them unknown too). A write (`write`, `answer_now`) takes the bare value
(`written_value` takes `$` and one box off first) and is refused on a value that still holds a box or a `$`, so a box is written
once (J2, J5 of round 4).

**A form leaves the untrusted list only when an outside review round finds no blocker in it,** and the developer moves it (master plan
T22). The tests: `tools/test_trust_gate.py` (the best case of every untrusted form, read true by its own reader, produces no act on
any path; every act point calls the gate; mutations leave the trusted forms) and the standing differential fuzzer
`tools/test_certify_differential.py` (trusted forms: questions and candidates generated from a tree, every unique and every allowed
act compared with sympy on the tree, 0 disagreements; untrusted templates: no act).

**Reach under the gate** (I ran it on the PC; replays, never a gain): route (a) writes token-channel 7 of 25 questions (16 before), frozen10 30 of 48 (48), stage-3 forks 1 of 11 (7), the L4 looks 2 of 6 (6), census 0 (1), held-out 0 (1): the verbal `divided by` questions and the surd questions are no longer answered by software. The candidate checker certifies 0 golds whole on the census and the held-out set (6 and 6 before); B (the close) on the stored wrong answers: 0 on every source. Session 3's fork bank, regated in round 4 (`scripts/pc/fork_bank_1126.py --regate`; the bank lists only rows the gate allows, `fork_probe.row_allowed`): B 6 of 18 prefixes (fixed arithmetic; all six are right answers, so they measure the trade-off only), C 0 of 2 (closed line decompositions).

What the gate does not cover: the steered values of the `=` reader and the closed-equation step back (a value software computes is
steered into the thinking, never certified as the answer), and the Sandbox's own runs; they are not acts on a certified value.

## Engine parser `parse_inline`

The engine's reader works on token ids, not text, inside the decode loop.

- **Trigger.** The last written token closes an expression: `=`, ` =`, or one more `=` token (`closes_expression`,
  Strata-xeno xeno/mip-sandbox: include/strata/core/igc_inline.hpp:102).
- **What is read.** `parse_inline` (igc_inline.hpp:362) walks back over at most 128 tokens: digits, operators, spaces, `(`/`)` by depth,
  LaTeX `\times` / `\cdot` / `\div` as two tokens, `%`, `$`. The body is parsed by precedence climbing (`InlineParser`) into a postfix
  program; numbers are read right to left (`read_number`, igc_inline.hpp:234). Values come only from the device executors (integer,
  rational, integer-extended power).
- **Refusal rules** (each a misread found in a run) [^half] [^sentence]:
  - a `.` then a space ends a sentence, not a decimal: the walk stops there (igc_inline.hpp:374);
  - a word that scales the next number refuses the expression: half, third(s), quarter(s), fifth to tenth, twice, double, triple, or a
    number before ` of` (`1/4 of 20 + 5 =`) (`scales_next`, igc_inline.hpp:217). `sum of 68 + 10 =`, `total 68 + 10 =`, `25% of 40 + 3 =` still run;
  - a comma that does not split thousands is a list (`[6,9+4=` is not 69) (igc_inline.hpp:234-249);
  - a sign before the first number belongs to words the parser cannot see (igc_inline.hpp:391);
  - binding tokens: a start glued to a token that ties it to something before (`d12^2=`, `sin60^3=`, `a1 +1 =` are names) is refused
    (`binds_next`, `number_may_follow`, igc_inline.hpp:400-401; the table `igc_binding_tokens.hpp` is written by
    [`../tools/igc/binding_tokens.py`](../tools/igc/binding_tokens.py));
  - `**` after a value is a power, at a line start it is bold;
  - LaTeX with more than one product term shows its steps (`2 \times 6 + 4 \times 1.5 = 12 + 6`) and is refused (igc_inline.hpp:412);
  - 1 to 15 operations only (igc_inline.hpp:415);
  - percent only as a factor: `100 - 30%` is 70 to a reader and 99.7 to arithmetic (igc_inline.hpp:416).
- **Flags.** `--igc-result-bridge`; `--igc-inline-exec` (turns both on) (Strata-xeno xeno/mip-sandbox: src/program/generate.cpp:2818-2819);
  `--igc-no-reply` keeps values out of the visible answer (built, not run [^half]). The engine is built with
  `STRATA_IGC_NATIVE_DIAGNOSTIC`.
- **Measured** on 48 word problems with long numbers ([`../tools/igc/natural_problems.py`](../tools/igc/natural_problems.py), not a
  benchmark), engine build `a4b6e4521ee5c0ec`: MIP off 48 / 48 at 457 tokens and 6.58 s per answer; MIP on (parser ownership fix) 48 / 48 at 249 tokens
  and 4.21 s (Strata-xeno#276, comment `igc:engine-sidecar-20261031`). The full set of engine results is on the inject and bench pages.
- Where it lives: Strata-xeno xeno/mip-sandbox only. To use it: build that branch with the IGC diagnostic and pass `--igc-inline-exec`.

## Engine interception before the KV cache, and the MTP draft

The parse runs after every accepted token; the delivery is arranged so that neither the model's own token after `=` nor a draft
written after it reaches the cache.

- **One request (solo path).** After the verify window, each accepted token goes through `inline_token`
  (Strata-xeno xeno/mip-sandbox: include/strata/program/igc_learned_diagnostic.hpp:378; the parse is at :563). When it fires,
  the accepted prefix is cut at that token: `if (called) { a = i; break; }   // the rest of the window follows a value it never saw`
  (src/program/generate.cpp:14704). While a value is being delivered:
  - the window is the value itself: `T = min(bridge_left, S_mtp)` and `window[i] = bridge_ahead(i - 1)` (generate.cpp:14488, :14528),
    so a value goes in as one forced window rather than one token a round;
  - the suffix draft and the lookup chain are not proposed (`!igc_delivering`, generate.cpp:14495, :14505), the MTP speculative
    distribution is not set (:14566), and draft statistics skip these windows (:14710);
  - each sampled output is replaced by the next value token (`bridge_sample`, generate.cpp:14688-14691; igc_learned_diagnostic.hpp:656).
- **Batched slots (`--batch`).** `slot_token` (igc_learned_diagnostic.hpp:341) swaps in the slot's own reasoning state, replaces the
  sampled token `outb[i]` with the delivery and reports `forced` while a delivery runs. It is called before
  `commit_slot_prefixes` (generate.cpp:11961), and a forced token drops the MTP proposal that follows it:
  `if (igc_forced && batch_mtp) tok[i + 1] = -1;` (generate.cpp:11965), so `keep` is 1 for that slot.
- Where it lives: generate.cpp and igc_learned_diagnostic.hpp on xeno/mip-sandbox; it comes with `--igc-inline-exec`.
- **Measured.** ABBA on1 / off1 / off2 / on2, same session, Gyro-M D2x, greedy, `--igc-result-bridge --igc-inline-exec` against the
  same build with both off (Strata-xeno#276, comment `igc:abba-20261031`):

  | Suite | right, on | right, off | tokens per answer, on | tokens per answer, off | seconds, on | seconds, off |
  |---|---|---|---|---|---|---|
  | 5-digit multiplication (40) | 39, 39 | 40, 39 | 137, 142 | 491, 522 | 2.80, 2.82 | 6.25, 6.61 |
  | 3-digit multiplication (40) | 40, 40 | 40, 40 | 74, 72 | 118, 120 | 1.75, 1.68 | 1.87, 1.90 |
  | MATH-500 (60) | 58, 58 | 58, 57 | 854, 874 | 1035, 1085 | 15.7, 15.3 | 16.6, 17.5 |

  This table is shared with the inject and bench pages. [^abba] [^window]

## Natural-language levels 0 / 1 / 2

- **Levels** (spec Strata-xeno xeno/mip-sandbox: docs/plans/2026-10-31-mip-sidecar-spec.md): level 0, an expression before `=` that a
  parser reads (`68824 * 42716 =`); level 1, operands in the same sentence (`half of 180 is`, `5 pies * 8 pieces each`); level 2,
  operands earlier in the context or an earlier result (`the remaining apples cost`); level 3, a result with no working (out of scope).
- **Labelling.** [`../tools/igc/auto_label.py`](../tools/igc/auto_label.py) labels by value, not by wording: a new number is `computed`
  when exactly one short program over earlier numbers gives it; the level is where those numbers sit.
- **Measured** on MIP-off traces of Gyro-M, after filtering (spec, Strata-xeno xeno/mip-sandbox:
  docs/plans/2026-10-31-mip-sidecar-spec.md) [^levels]:

  | Off traces | Labelled numbers | Level 0 | Level 1 | Level 2 |
  |---|---:|---:|---:|---:|
  | GSM8K | 293 | 29 % | 30 % | 41 % |
  | MATH-500 | 184 | 28 % | 30 % | 42 % |

  The `=` parsers above see level 0 only.
- To use it: run `auto_label.py` on stored traces; it feeds the sidecar data and level counts, it does not act in a run.

## Sidecar (natural-language firing)

- **Mechanism.** At a *slot*, a sampled token that starts a number, a small model (`--igc-sidecar <file>`) proposes an operation and
  pointers into a quantity table of numbers written in the prompt and the text. It never predicts a value. In the engine
  (`NaturalFirer`, Strata-xeno xeno/mip-sandbox: include/strata/core/igc_natural.hpp, called from `inline_token`,
  igc_learned_diagnostic.hpp:388-395) the two leading digits stay the model's and must agree with the computed value; a later digit that
  differs is replaced and the rest delivered. A number closing an expression the parser reads is the parser's.
- **Planned fusion and veto** (spec only): parser and sidecar each propose (the activation probe named in the spec is dropped as of 2026-11-25); any disagreement does not fire; the
  model's per-digit probabilities can veto.
- Files: [`../tools/igc/sidecar_data.py`](../tools/igc/sidecar_data.py), `sidecar_traces.py`, `sidecar_fit.py`, `sidecar_eval.py`,
  `sidecar_export.py`, `rule_pointer.py` (the floor), and the engine headers above.
- Status: built, opt-in, off. To use it: train a sidecar, export it, pass `--igc-sidecar`. [^sidecar]

## Predictive probes and the MoE router

The hidden-state (residual-stream) probes are dropped as a detection signal (developer, 2026-11-25: troublesome and not effective enough); they are not built further and are in no arm. What stays is the MoE router below. [^dropprobe]

- **What is read.** For every token position of stored traces: the residual stream after layer L (a linear probe), the MoE router's
  expert picks (Qwen3.6 only), the next-token mass on digits and operators (a stand-in for MTP drafts), and a logistic regression on the
  last 12 tokens of text. Events are found in the text alone with `mathexpr`: a computation starts (the first token of an expression
  before `=`), a re-check starts (`wait`, `hmm` ...), a loop starts.
- **Script.** [`../tools/igc/probe/detect_cov2.py`](../tools/igc/probe/detect_cov2.py); modes: 3-fold by trace, `--train-traces` to fit
  on control traces and read an arm, `--check` (the state at t predicts token t+1: 93.5 % on the 4B, 91.1 % on Qwen3.6), and
  `--ood-split` (`livebench-` against `contest-` suites). See [`../tools/igc/probe/README.md`](../tools/igc/probe/README.md).
- **Measured** on an A100: 46 control traces written by **4B bf16 · vLLM · A100**, read with **4B bf16 · HF transformers** (no MIP in them, up to 30,000 tokens each, 1.16 M tokens), read by
  the 4B and by Qwen3.6-35B-A3B; 3 folds by trace; threshold set so 1 % of positions alarm; caught = an alarm in the k tokens before the
  onset (Strata-xeno#298):

  | Signal | Computation starts (3,176), k = 2 | k = 8 | k = 32 |
  |---|---:|---:|---:|
  | MoE router, Qwen3.6 | **2,639 (83 %)** | 2,184 (69 %) | 2,225 (70 %) |
  | text only | 1,690 (53 %) | 1,357 (43 %) | 1,350 (43 %) |
  | random at this alarm rate | 64 | 245 | 873 |

  Re-check starts (4,419 onsets), k = 2: next-token mass of re-check starters 3,443 (78 %) on the 4B and 3,102 (70 %) on Qwen3.6;
  router 2,443 (55 %); text 695 (16 %).
- What it is for: a 2-token lead cannot hold the value (software computes once the expression is written), but it can prepare.
- To use it: the router needs an engine that exposes it (Qwen3.6-35B-A3B). Nothing acts on this signal yet. [^weak] The developer,
  2026-11-25: the router is used as a signal only on a mixture-of-experts model. The channel's side is built (the `router` signal,
  `tools/igc/channel_signals.py`, a fake router in `scripts/pc/fake_llama_server.py --moe`); the llama.cpp side is designed, not
  built (master plan S17: `ffn_moe_topk-<il>` of `build_moe_ffn`, the same top-8 picks per layer the offline tool read from HF's
  `router_logits`).

## `UnifiedDetector` fusion

- `UnifiedDetector` ([`../tools/igc/unified_detect.py`](../tools/igc/unified_detect.py):832) fuses `probe_L24`, `probe_L31`, `router`,
  `next` and `text_lr` with fixed weights into three gates (computation, re-check, wrong value). Thresholds are fitted on the training
  split only. Latent stages may only set `armed`; any put or replacement needs the exact parse (`can_intervene_exact`) of the text
  before `=`.
- Design: Strata-xeno xeno/mip-sandbox: docs/plans/2026-11-05-mip-unified-detection-pipeline.md (five stages: question and end of
  prompt, latent lookahead, onset, exact verifier, audit). Out-of-distribution metrics: `detect_cov2.py --ood-split`,
  [`../tools/igc/probe/ood_metrics.py`](../tools/igc/probe/ood_metrics.py).
- The probe inputs (`probe_L24`, `probe_L31`) are dropped as of 2026-11-25; the detector runs on its other inputs only (`router`, `next`, `text_lr`, `entropy`, `digit_conf`) and its exact gate. The weights in the code still list the probes and are not changed.
- Status: unit-tested (tests on Strata-xeno xeno/mip-sandbox), not wired into `tir4b` as a latent fusion, no fused coverage number. To use it: feed it the
  signal features of a run and wire its `armed` state into `tir4b` or the engine. [^ufa]

## Readiness classifier

Cut 2026-11-25 (developer: the whole hidden-state group is cut; it needs a head trained per model and an engine that exposes activations). The description below is a record only, not a capability. [^dropready]

- **Mechanism.** A readout on the final 2,560-wide activation at the answer start of Gyro-M decides whether the request is at a
  calculation it can execute. Head: 2560 → 128 GELU → 2 (328,066 parameters); a 2560 → 2 linear control. Native port: `ReadinessMapper`
  (Strata-xeno xeno/mip-sandbox: include/strata/core/igc_readiness.hpp, src/kernels/igc_readiness.cu, tests/igc/readiness_probe.cpp),
  artifact kind3. Fit: `../tools/igc/readiness_corpus.py`, `readiness_fit.py`, `readiness_refit.py`,
  `readiness_mapping.py`.
- **Measured** on 320 real activations of Gyro-M (144 matched calculation / copy-or-quotation pairs and 32 negatives; 208 fit, 112
  template- and pair-disjoint development), CPU fit, fixed rubric (Strata-xeno xeno/mip-sandbox:
  docs/reports/2026-10-29-igc-readiness-pairs.md): MLP 208 / 208 fit, development positives 47 / 48, false calls 0 / 64; linear 48 / 48
  and 1 / 64. Both 111 / 112. The CUDA port matches all 320 saved decisions (docs/reports/2026-10-29-igc-native-readiness.md).
- Status: diagnostic only; the report says it cannot be enabled in production by passing numerical tests. It belongs to the learned
  (latent) path; see that page. [^ready]

## Hand-value check reader (`--check-hand`)

- **Mechanism.** With `--check-hand`, every line in thinking and answer is a stop (`tir4b.py`:938); the finished line's relations are
  read by `mathexpr.wrong_relations` and each value that is not the exact value is flagged (`tir4b.py`:1339-1348). What is done with a
  flag (a correction line) is on the inject page.
- **Rules that came from misreads on H3** (mip-research#20) — a line is not flagged when:
  - thousands are grouped with a space or a LaTeX thin space (`90,090, 989`, `90,\!090,\!991`);
  - `≈` is followed by e-notation (`3^9≈2e4`) or `~` follows `=` (the written precision is the slack);
  - `6^{-1} = 11 mod13` is an inverse mod m;
  - a spaced `/` groups a product (`9*7 / 14*6 = 63 / 84`), or a tail sits inside `\frac`;
  - long-division notes put the divisor first; algebra goes on after the value (`9² =9² +8² -2*9*8 cosx`); an operand is words
    (`cube root of 1/2`); a factor is split by place value (`1152 * 34650 = 1152 * 30000 = …`);
  - a chain the model states to reject (`, which is false`, `impossible`), a side that goes on with a symbol, a factor after a space,
    and superscripts lost in a copy (`2.8×10−3`, the line is left unread).
  - A value followed by `?` is still checked: sparing it lost real slips (`= 3475360?`).
- Status: not in the best config. To use it: pass `--check-hand`. [^hand]

## Readers built 2026-11-25, not wired: closed equation, algorithm tracker, repeating decimal

**Status (2026-12-01): wired as `--closed-equation`, `--algorithm-track` and `--repetend`, all three in the best config `stack` (bed 4); no measurement of any of them apart from `stack`.** (Built 2026-11-25 and first tested on generated cases and stored answers.) All three read one finished line or a short run of lines and say what follows; none writes a value to the
model's text by itself (the call points are `LineReader` and `TokenReader` in `tools/igc/stream_detect.py`). Development rows (144 stored
answers, **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**) found bugs (5 misread kinds found and fixed); no rule was set from them. Each passes
the generated cases of `tools/igc/reader_cases.py` (exact arithmetic as the oracle, near misses that must stay unknown; 3 seeds x 1,000
rounds, 0 failures). Source: commits `07bd1f9`, `c630abf`, `ad2085e`; simulation `scripts/reader_sim.py`.

- **Closed equation (D8)**, `tools/igc/closed_equation.py`: the division algorithm, a factor pair, a full factorization; true, false or
  unknown; the single wrong number and its value when unique. Acting policy in [inject](inject.md#closed-equation-steering-and-the-repeating-decimal-built-2026-11-25-not-wired).
  Over the 144 answers: 829 false lines, 2 acts. Test: `tools/test_closed_equation_policy.py`.
- **Algorithm tracker (S6, L5)**, `tools/igc/algorithm_track.py`: Euclid (two linked steps or `\gcd(a, b) = \gcd(b, r)`), trial division
  (three increasing divisors, the fact in `factor_fact.py`'s form), long division (two linked steps). A step that does not link ends the
  state. Over the 144 answers 841 acts; on the 823 lines where D8's reader and the tracker both act they agree on the value. The
  827 false trial divisions in the records change no conclusion, so the tracker is for the search's cost, not for the slips (master plan L5).
- **Repeating decimal (I2)**, `tools/igc/repeating_decimal.py`: see [inject](inject.md#closed-equation-steering-and-the-repeating-decimal-built-2026-11-25-not-wired).

## Stream detectors, the conflict rule and per-detector counts (built 2026-11-25)

**Status: built, tested and replayed on stored answers; `--stream-act` (the driver acts on a finding) is tested with the fake shim only;**
all flags off by default. Source: `tools/igc/stream_detect.py`, `tools/igc/detect_report.py`, commits `b19aca4` and `02ebb7b`, the
[channel gap audit](plans/2026-11-25-channel-gap-audit.md). **4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer**, 144 stored answers.

- **Detectors per token inside the service (S2):** `EarlyCycle`, `RepeatCycle`, `LineBack` (the driver's `early_cycle`, `repeating`'s exact
  cycle and counting, `line_back` as a running count) and `UnifiedWatch` (D6, `UnifiedDetector` read-only). Flags `--stream-detect`
  (counted only), `--stream-act`, `--unified-detect`; `--glued-equals` registers `)=`, `}=`, `|=` as `=` triggers (527 places, 18 where a
  value is computed). Replay parity (`results/token-channel/stream-parity.txt`): 0 differences at 105,477 line ends (early cycle) and at
  267,495 repeat-check points. The shape cap and the cover cap are not ported.
- **The conflict rule (S9)**, `stream_detect.Arbiter`: a read-only detector never acts; findings at one step make one action; a value
  being steered or a queued plan defers the action to the plan's end; the driver's own close still acts without the rule (1 case in the
  stored channel answers, harmless).
- **Per-detector counts (D5)**, `detect_report.py`: `report.json` gains `detectors`, every mechanism of the arm `on` or `off: <reason>` with
  read / held / acted / declined-by-reason. No live run has produced one yet.

## MIP-Search: the moment of a guessed name (SE1, read offline 2026-12-02)

Where a factual answer starts a name the model does not hold, the token probabilities at the name's first token show it. Read
offline on control's stored `tokprob` (top 64 before temperature) of Search's first pass F (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer,
RTX 5060 Ti), by `scripts/pc/se1_locate.py`, the rule and the analysis committed before any read. PopQA, tune side: AUROC (not right
against stopped right) p 0.887, margin 0.841, entropy 0.893, out-of-top-64 0.900; the Youden thresholds fixed on tune, read once on
check: 75-96 of 107 stuck answers marked (45-55 of 61 q), 0-7 of 7 stopped-right answers marked (out-of-top-64 0). The mark comes a
median of about 640-670 tokens before the first repeated line. It reads the hesitating guess; the confident wrong answer is the backlog's SE10.
Record [`se1-detect.json`](../results/modules-1201/se1-detect.json); it is the trigger of `--search-steer` (built, not measured);
the rest of Search's stages: [benchmarks](benchmarks.md#modules-on-the-pc-layer-tools-the-python-mini-sandbox-search-4b-nvfp4-w4a8--llamacppmip--pc-layer-2026-12-0203).

## Catch-point map

The plan (Strata-xeno xeno/mip-sandbox: docs/plans/2026-11-04-mip-catch-points.md) lists every point where MIP can notice a
calculation, each judged by lead time, caught / should-have-caught and false alarms, and, if it acts, by right answers lost.

| # | Point | Current state |
|---|---|---|
| 1 | The question itself | [Question reader](#question-reader-catch-point-1) |
| 2 | The hand-off (did the model use the value) | inject page (`--hand-off`) |
| 3 | The confirmed window (fix before the text goes out) | engine verify window; inject page |
| 4 | The shape of the thinking (loops, repeated `Wait`) | antiloop page |
| 5 | Next-token confidence on digits | measured [^weak] |
| 6 | The MoE router | [measured](#predictive-probes-and-the-moe-router), 83 % at k = 2 |
| 7 | The raw MTP draft trend | stand-in measured (next-token mass) [^weak]; the real MTP head is not measured |
| 8 | Hidden state during decode | dropped 2026-11-25 [^dropprobe] |
| 9 | Hidden state at the end of the prompt | dropped 2026-11-25 [^dropprobe] |
| 10 | The final answer, substituted back | not built |
| 11 | The text layers (operators, `=`, fences, hand values) | [`=` reader](#the--stop-and-the-expression-reader), [check-hand](#hand-value-check-reader---check-hand) |
| 12 | Attention (copying a number against making one) | not built |

## Coverage tool

[`../tools/igc/coverage.py`](../tools/igc/coverage.py) `OUT [OUT ...] --model M` prints, per arm, what each mechanism caught out of what
it should have caught, from a run's `ids.jsonl`: computable `=` (put by software, taken back for a program, or left to the hand), hand
values the parser calls wrong (corrected or not), loops (and how many got a program), and programs by who opened them. A count of
firings is never reported alone; the denominator is always shown.

[^p23]: หมายเหตุ: these rules come from mip-research#14 (found 2026-11-05): `P(2, 3) =` and `C(4, 6) =` (points) got `0` put in, and a
    regex for rectangles in a regular n-gon put the gold answer 315 of `livebench-c3cc0058` after the question's own wording. Fixed in
    `4dc5e546`; each case is a test in Strata-xeno xeno/mip-sandbox: tools/test_unified_detect.py. Ops written from single target questions (`disphenoid_inradius`,
    `quartic_double_tangent`, `triangle_wave_intersections`, `polar_triangle_chain`) were taken out of the inline path.
[^qread]: หมายเหตุ: on LiveBench the reader finds a stated computation in 0 of 568 questions (math AMPS_Hard 0/150, math_comp 0/146,
    olympiad 0/72; reasoning zebra_puzzle 0/100, spatial 0/50 ...) (Strata-xeno#298). It applies where the question is a calculation.
    The DeepMind numbers are from **4B bf16 GGUF · llama.cpp · 5060 Ti**, not the Strata engine.
[^half]: หมายเหตุ: `scales_next` comes from mip-research#4: `half of 68 + 10 =` was read as `68 + 10` and 78 delivered in a reply
    (gold 54); with MIP on, 2 of 4 runs did not recover. After the fix (exe `50118d973e127e78`) six rounds of that question were all right
    and none wrote 78. `--igc-no-reply` is built and has not been run.
[^sentence]: หมายเหตุ: the sentence-end rule comes from `909. 59,237*900,000 =`, where the walk crossed the sentence end, the parse
    was refused and the model's wrong `53,333,300,000` stood (Strata-xeno#276). The README's Flash-Next numbers were measured on a build
    before the binding-token and letter-adjacency fixes.
[^abba]: หมายเหตุ: greedy runs on this PC do not repeat token for token, so arms are compared as totals. Accuracy did not move: on GSM8K
    (100) on 94, 93 against off 95, 94, at equal tokens, and GSM8K took 0.5-0.6 s longer per case (+10 %) with MIP on, not explained in
    that comment. Natural-language firing was not in this build, and the `100 - 30%` and EOS-in-thinking fixes were not either
    (Strata-xeno#276).
[^window]: หมายเหตุ: the one-window delivery (commit `3f2fd480`) was checked on 145 greedy cases (two-digit add, subtract, multiply
    40 / 40 each; GSM8K 24 / 25) with no paired run; the ceiling of the change was computed from timeline spans (15.24 against 16.10 ms
    per token), not measured (Strata-xeno#276). An earlier claim that one-token windows "did not change the total" was withdrawn because
    the edit had not been applied.
[^levels]: หมายเหตุ: approximate; ambiguous numbers are dropped. Reading 30 random labels showed 3 to 5 chance matches before angles,
    coordinates and approximations were filtered, so level 2 may be high. The earlier read before that filter (Strata-xeno#276, comment
    `igc:auto-label-rule-baseline`) differs by one to six points per level.
[^sidecar]: หมายเหตุ: sidecar results are withdrawn and none is presented here. Offline precision did not predict live firing: the live
    on15 arm (GSM8K 300 + MATH-500 150) fired three times at confidence 0.73 to 0.79, one followed by a wrong answer, while a replay of
    another arm's text found no firing at the engine's threshold; it stays out of the comparison arms (Strata-xeno#276). The rule-pointer
    floor (`rule_pointer.py`, corrected scoring) is a negative result: GSM8K 21 / 293 precision with recall 7 / 197, MATH-500 41 / 530
    with recall 2 / 105.
[^dropprobe]: หมายเหตุ: the hidden-state probes were dropped on 2026-11-25 (developer: troublesome and not effective enough). Their last measured numbers, for the record only (Strata-xeno#298, 46 control traces, 3 folds by trace, alarm at 1 % of positions, computation starts k = 2 / 8 / 32 of 3,176): residual probe on Qwen3.5-4B (L24, L24, L31) 2,813 (89 %) / 2,293 (72 %) / 2,064 (65 %); on Qwen3.6-35B-A3B (L30, L38, L38) 2,769 (87 %) / 2,265 (71 %) / 2,089 (66 %); re-check starts at k = 2: best probe 3,256 (74 %) / 3,026 (68 %).
[^dropready]: หมายเหตุ: the readiness classifier was cut on 2026-11-25. Its last measured numbers, for the record only: 320 real activations of Gyro-M (144 matched calculation / copy-or-quotation pairs and 32 negatives; 208 fit, 112 development), MLP 208 / 208 fit, development positives 47 / 48, false calls 0 / 64; linear 48 / 48 and 1 / 64; both 111 / 112; the CUDA port matched all 320 saved decisions.
[^probes]: หมายเหตุ: alarm precision (alarms followed by an onset within k) for probe layer 24 on computations was 65 % / 83 % / 94 % at
    k = 2 / 8 / 32, measured on the A100 `inline` arm (48 LiveBench/AIME rows, Qwen3.5-4B thinking, detectors fitted on the 48 `ctrlb`
    traces). On that arm, with software's spans dropped and traces 2.4 times longer, computation onsets seen by the probe were 80 % /
    59 % / 50 % (Strata-xeno#298). The traces are the 4B's text read by both models; arithmetic `=` only, no code.
[^weak]: หมายเหตุ: what detection sees badly (Strata-xeno#298, 46-trace study): a wrong value, AUROC 0.705 (4B) and 0.668 (Qwen3.6) for
    the digit's confidence, 0.735 / 0.798 for a probe before the first digit (2,965 values, 115 wrong), and 0.666 on the `inline` arm; a
    loop, 24 onsets only (router 11 of 24 at k = 2); the end of the prompt, 0.52-0.69 against "this trace ends wrong" on 36 traces;
    the next-token mass of digits and operators (the MTP stand-in) sees 165 / 171 of 3,176 computation onsets at k = 2. A last-layer
    probe of "working by hand" on 277 windows of 19 LiveCodeBench questions (`../tools/igc/hidpos_probe.py`,
    `STRATA_HIDPOS`) gave AUROC 0.58-0.635 against 0.72 for text features (mip-research#8).
[^ufa]: หมายเหตุ: a claim of "0 destructive false alarms" for this gate (Strata-xeno#298) was contradicted by mip-research#14 (see the
    note on the MathBackend-aware reader); the exact parse was exact about numbers, not about what the text meant. The 43/48 and 0/96 figures reported with this
    pipeline are retracted.
[^ready]: หมายเหตุ: neither head met the predeclared all-development gate: the MLP misses `(19) - (19)` with a new template, the linear
    head admits the unsupported `Find the quotient 29 / 7.` More fit data (624 rows) made it worse, 110 / 112. Results of the latent
    bundles this classifier feeds are retracted.
[^hand]: หมายเหตุ: no caught / should-catch number holds yet. In a replay of stored control answers, 6 of 6 corrections were false
    (mip-research#18). On H3, flagged lines fell from 432 to 303 after the two rounds of fixes (mip-research#20); those are counts of
    flags, not a measure of accuracy, and the rest are still being read.
