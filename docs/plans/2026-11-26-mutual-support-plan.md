# The two parts cover each other: the exchanges between the model and software (2026-11-26)

The developer, 2026-11-26: "our work is to merge software into the model at the deepest level, so the two support each other and
cover each other's weak points: an LLM can reason but can reason wrongly; software cannot think for itself but can be used, and its
value comes out the same every time"; "even with the aim of a deep merge it must still work with every model and be as easy to
integrate as our design is now"; "work where software can intervene during the thinking, so that the thinking goes the right way,
counts as allowed". Rules: `AGENTS.md`, "The aim" (the bullets dated 2026-11-26) and "Evidence before mechanisms". Master plan:
section X ([master plan](2026-11-25-math-master-plan.md)).

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#สองฝ่ายปิดจุดอ่อนของกันและกัน-การแลกเปลี่ยนระหว่าง-model-กับ-software-2026-11-26)).

**Status.** A plan, no code. Updated for the developer's rulings of 2026-11-26 (`AGENTS.md` at `adf6037`): the final answer in
three tiers (section 2), the writing convention allowed (section 2c), and what the changed rules unlock (section 9). Every reach number is a count on development rows: it says where an act could land, never a gain
(only a fork test or a paired live run says that). Numbers computed for this page are marked **(computed here)** and come from two
scripts in the agent's scratch folder, run on this PC with no model: a count of loops by kind on the wrong answers of the loop census
(`results/loop-study/census.json`), and `symbolic_check.SymbolicReader` fed the thinking of the 20 stored MATH answers of
`results/token-channel` (ids and counts only). Everything else is read from the report named beside it.

## 0. Words used here

- **An exchange** is one point where the model gives software something or software gives the model something, in the thinking.
- **Engine points** (`AGENTS.md`, "The engine's seven points"): (1) tokenizer and chat template, (2) logits before the sampler, (3) the
  sampler chain, (4) slot and KV state, (5) finish reason, (6) drafter, (7) MoE router. **The base channel** is what every mechanism
  may use: tokens in; force, ban and bias out; a continuation from a cut text. Points 2, 3, 6, 7 and a slot rollback (S5) are
  **optional signals**: a mechanism must still work without them.
- **Classes of answer:** the model's own; guided by software; written by software (`AGENTS.md`).
- **Sources are never pooled:** token-channel (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer, 144 answers, 25 questions, 6 families);
  frozen10 (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, 96 answers, 48 questions, 4 families); the stage3 forks (prefix PC layer,
  continuation Colab L4); arithmetic-mode (4B bf16 GGUF · llama.cpp · 5060 Ti, thinking off); the L4 looks of 2026-11-25/26.

## 1. The map of exchanges

Each exchange: what weakness it covers and whose; what exists (file and function, flag, master-plan row) and its status; what is
missing; reach on record (distinct questions and families); portability (engine points, what depends on the model and where it is
read from, what happens with no optional signal); the class of its answers.

### Model to software

**(a) The question put into symbols in the model's own setup lines** ("Let x be ..., then 2x + 3 = 11"), read by software as conditions.
- Covers: software's weakness (it cannot turn words into mathematics); in return software holds the model to what it set up, which
  covers the model's weakness (a later slip against its own setup).
- Exists: `symbolic_check.SymbolicReader` registers equations, bindings (`values`) and definitions (`functions`) line by line and
  judges later lines against them (identity, value through a binding, a solution put back); it is used live only inside
  `sandbox_gate.SandboxGate`'s `verify` output (`--sandbox-gate`, count only). The question's own symbolic conditions:
  `candidate_check.read_question` (reads 6 of 100 census questions). A copy of the question checked against the question:
  `question_quote.copy_differs` (`--question-quote`, a fixed expression only) and `letters.letter_case` (`--letter-count`, a string).
  Master plan D3, D13, M2 (reader built, not wired).
- Missing: telling a setup line (a condition of the question in the model's symbols) from an intermediate equation; the setup checked
  against the question where the question states symbols; the verdict as a contradiction with its reason and as memory, **never a
  close and never called "verified"** (ruled 2026-11-26).
- Reach on record: **(computed here)** all 20 stored MATH answers (5 questions, all level 5, token-channel `miss1`) register at least
  one equation or binding in the thinking (2 to 397 equations an answer; functions in 2 answers, both `stdmath-97b18f58`), and
  `symbolic_check` judges none of their lines false (true and unknown only). T13: `symbolic_check` is the first false line of 0 of
  the 129 wrong answers on record (the json lists `eq_strict` 61, `closed_equation` 32, `closed_relation` 22 as checkers). So the
  setup is written and readable, and **0 wrong answers on record** are reached by a contradiction with it. Copies of the question
  (the nearest exchange that exists): `--letter-count` 2 questions, L4 (doubt how the question reads) 4 questions (T13). The 4B's
  thinking on MATH levels 1-4 is not on record: **needs model text** (the next session's control arm on MATH, G9's pilot).
- Portability: point 1 only (the decoded text and the thinking marks, from the chat template); a contradiction line goes out by
  force (base channel). Nothing per model: the reader is notation. With no optional signal it works unchanged.
- Class: a contradiction line carries software's computed values: an answer whose final value follows from it is guided by software;
  otherwise the model's own, the line counted as a touch.

**(b) The choice of what to compute:** an expression at an `=`, a named operation, a Sandbox block the model writes.
- Covers: software cannot choose what to compute; the model slips while computing.
- Exists: the `=` reader (`mathexpr`, `exactexpr`, `unified_detect.expression_before_exact`), steered through the channel
  (`mip_channel`, `mip_planner`; `--channel`, I-rows, S-rows), checked by a second evaluator (`second_eval.py`, `--two-evaluators`, I9);
  relation words and `\equiv` (`relation_put.py`, `--relation-put`); closed relations (`closed_relation.check_line`, W4); a block the
  model writes runs (`--execute`), its value counted guided (`answer_class._printed_values`, G7).
- Missing: an operation named in words (M7, old D14); the typed form (M7); a block the 4B opens by itself (G9 measures availability).
- Reach on record: 25,749 stored puts from 185 questions in 10 families: 0 wrong values left after C6/C7 (4 were wrong and are now
  refused, C7). 92.3 % of 300 steered values were already the model's first choice (S3); session 2: 744 of 788 at rank 1. On wrong
  answers: class 2 (a reader reads the place, not acted) 6 answers / 5 questions in token-channel, in the final answer or with the
  reader off. Blocks: the 4B opened 2 in 82 rows with no tool, 0 of 9 with the tool alone (4B bf16 · vLLM · A100).
- Portability: points 1 and the base channel (force); the rank of a steered value is recorded from point 2 when present (I8) and
  nothing changes when it is absent. The tool format (tool mode of G9) is read from the chat template.
- Class: guided by software (the value is software's), the run's value guided (G7).

**(c) The choice of an algorithm the model carries out by hand,** which software then follows.
- Covers: the model's slips in long, regular work; software cannot pick the algorithm.
- Exists: `algorithm_track.Tracker` (`Euclid`, `TrialDivision`, `LongDivision`), `--algorithm-track` (S6), `factor_fact.detect`
  (`--factor-fact`), steps steered and facts offered only from established inputs (D8's ledger). Count only: `sandbox_gate` `execute`.
- Missing: the library of G5 (repeated squaring, extended Euclid, base conversion, ...); the trial reader of `algorithm_end` failed
  (L15: 11 misreads of 14).
- Reach on record: L5 / G5 6 questions (1 NVFP4: `dm_div_big-1395`; 5 in the thinking-off arithmetic arm, 4B bf16). Tracker step
  plans on the 144 stored answers 116, all right.
- Portability: point 1, force; nothing per model. Class: guided by software.

**(d) Definitions the model makes** (a function, a named quantity) that software then evaluates from.
- Exists: `SymbolicReader.functions` (a value claim `f(3) = 10` after `f(x) = ...`), in the same count-only place as (a). The `=`
  reader refuses a function the text defined (M3).
- Reach on record: **(computed here)** functions registered in 2 of the 20 stored MATH answers (1 question), no false verdict.
  **Needs model text.** Folded into row X2 with (a).
- Portability and class: as (a).

**(e) A candidate answer.**
- Covers: the model reaches a value and doubts it, or reaches a wrong one; software cannot find the value but can check it.
- Exists: `candidate_check.check` (true / false / unknown with its fact), `candidate_check.stated` (the strict reader of a stated
  candidate), `stream_readers.CandidateReader`; acts `--verified-candidate-close` (G12) and `--wrong-path {silent,fact,reason}`
  (G10, G13), all off by default; being built and measured by another agent (G1, G10, G12, G13, D2).
- Missing: the fork tests ([candidate check](2026-11-26-candidate-check-design.md)); the question reader reaches 4 of the census's
  26 questions with a check (22 in words, functions, vectors).
- Reach on record (`results/token-channel/candidate-reach.txt`): a verified candidate before a wrong answer: token-channel 5 answers /
  3 questions, frozen10 3 / 2, the first L4 look 1 / 1: **6 questions, all `dm_div_big`**; on right answers token-channel 21 / 9,
  frozen10 42 / 30 (the trade-off sample). A false candidate: 1 answer / 1 question.
- Portability: point 1, force and bias (base). Class: the close is the model's own; a fact line can make it guided.

**(f) The model's own doubt** (doubt words, a low token probability, a re-check) as the trigger for software to verify there.
- Exists, in pieces: hypothesis and rejection words make a line "not asserted" (`closed_equation._asserted`,
  `candidate_check.stated`; token-channel refuses 187 candidate lines under such a word); loop kinds B and C (`loop_class.classify`);
  `signal_detect.DigitProb` (D11, built, not registered); per-token probabilities recorded (`tokprob`, S14); the rank of a steered
  value recorded (I8). The old `--suppress-recheck` (lowering re-check words) presses on the reasoning and is outside the General Style.
- Finding: **doubt as a trigger adds no reach to an exact check.** Software's readers already read every line (host cost 0.20-0.25 ms
  a token), so a doubt does not reveal a value software would otherwise miss; it can only (1) order the places no reader covers yet
  (D11), and (2) time a loop act (L12). Both need probabilities that the cut stage 2 lost.
- Reach on record: none (L12 and D11 have no record). No new row: D11 and L12 hold it, in the backlog.
- Portability: point 2 is an optional signal; with it absent the trigger is absent and nothing else changes.

**(g) A case split or an enumeration the model plans,** whose completeness software can check on a finite set.
- Exists: completeness of a "find all" answer by the degree count (`candidate_check._unique`); `enumeration_read.read` (G6, the
  question side, check only); `--verify-gate` (a program forced with a sentence: a hint, profile only).
- Missing: reading the model's planned cases (`Case 1: x \ge 0`, a list of residues, a range) and checking they cover the set.
- Reach on record: none. The census names 2 "find all" questions where substitution would miss a missing solution
  (`fee18d5e`, `e3263989`). Idea: row X5.

**(h) The interpretation of a computed result** (which root is valid, the unit, the rounding the question asks).
- Exists: restricting words kept as conditions (`positive`, `integer`, ...; `candidate_check`), the exact scorer's forms (T14).
- Missing: the facts for each option offered in the thinking (each root put into every stated condition and the domain).
- Reach on record: T13's G1 row, 2 questions (`stdmath-e3263989`, `stdmath-97b18f58`, the model's own class); the 4 answers of
  `e3263989` are refused only under one convention of arccot, so software may not act there (two readings). Idea: row X5.

### Software to model

**(i) A value at an `=`.** Exists and is the base (I-rows, S-rows; `--channel`). Reach as (b). On frozen10, 89 of 90 right answers
are guided by software; T13 finds 0 wrong values put in the General Style runs. Widening it further reaches few wrong answers
(section 4).

**(ii) Every number of a hand algorithm.** `--algorithm-track` (S6): 116 step plans on stored answers, all right; reach L5 / G5 6
questions (above, c). Missing: G5's library and a live run.

**(iii) True on a candidate checked against the question, and the close.** G12 `--verified-candidate-close` (the model's own);
`--verified-close` writes the box (written by software, outside the General Style); `--candidate-close` closes on the model's
agreement with itself, with no exact check (`unified_detect.CandidateAnswerTracker`). Reach: 6 questions on wrong answers (e).

**(iv) False with its reason, and the step back.** G10 / G13 `--wrong-path` (a candidate), D8 + D2 `--closed-equation` (a closed
equation; `closed_equation.Ledger` decides which number may be stepped back). Reach: a false candidate 1 question; D8's acting lines 2
acts on 144 answers (1 on a wrong answer, `dm_mixed_longer-9951`). The step back costs a new request (S5, S13: no rollback hook).

**(v) Unknown: silence, and a count toward coverage.** Every reader returns unknown and acts on nothing there; counts by reason exist
per reader (`candidate_check` reasons, `detect_report` declined-by-reason, D5), and coverage by cell in M5 (85 of 422 reference
relations read). Missing: one count of unknown per exchange in every report (row X1).

**(vi) A memory of verified facts that never changes ("anchors").** What exists: `closed_equation.Ledger` holds **established
integers** (the question's, steered values, results of lines verified true from established numbers); it decides which number of a
false line may be stepped back, but it holds no relation, answers no re-check and flags no contradiction except through a later
line's own arithmetic. `SymbolicReader` holds bindings and equations, and forgets a binding under a hypothesis. `loop_onset.RecheckTrue`
(`recheck_true`, L14, count only) sees a true equation written the third time. Since every plan is applied (I8), a re-check of a
closed arithmetic fact at an `=` already gets the same value. **New:** relations as anchors (a candidate verified against the
question, `gcd(a, b) = 1`, a root put back, a binding checked), a later asserted line that contradicts an anchor judged false at
once with the anchor as its reason (where the contradiction is exact), and the anchored re-check as the trigger of the kind-A loop
act (the loop study's proposed conjunction: `recheck_true` on the question's own verified value, then I6). Reach: row X3.

**(vii) Loop detection and the act per kind.** Exists: `early_cycle`, `line_back`, the repeat check (`stream_detect`), the count-only
onset readers (`loop_onset`, L11-L17), `loop_class.classify`, `--loop-close`, `--answer-close`, I6 `--closing-line`. Reach: 17 of 29
token-channel wrong answers (9 questions) follow a close; the detectors acting earlier reach 0 (T13). Missing per kind: L4 (B), I1/I2
(C, E, G), L5 (D), the anchor trigger (A, X3).

**(viii) The moment to open the Sandbox, and a run's output returned as tokens.** Exists: `sandbox_gate.SandboxGate` (G8, count
only), `sandbox_gate.SandboxOpen` with `--sandbox-open {bias,force}` (G11; the output comes back through the channel, `via: channel`),
`--sandbox-available tool|fence` (G9, prepared, not run). Reach: a ceiling of 71 of 100 census questions computable once the
computation is chosen; G8's `block would pay` 85 points on 37 stored answers (DeepMind-heavy); the fence's probability (point 2) is in
no record; no block has run on a MATH answer of this build. Portability: fence tokens from the tokenizer (point 1), bias (base); the
tool format from the chat template.

**(ix) Whether a line follows from the one before (symbolic check).** Exists: `symbolic_check` rewrite links (an identity check), count
only in G8's `verify`; M2, D13 open. Reach: 0 on record (no first false line in 129 wrong answers; 0 false on the 20 stored MATH
answers, computed here; 0 false of 85 read reference relations in the census).

**(x) The forms of a value software knows,** offered in the thinking before the answer. Exists: I2 `--repetend`
(`repeating_decimal.notations`); I6's closing line states the value in one form. Missing: I1 (the class of equal forms), I6 with a
second fact (lowest terms, the mixed number, the repetend). Reach: I6 + fact 8 questions, I1 8 questions (all `dm_div_big`), I2 3.

**(xi) Completeness facts** (extra roots, domain, all solutions listed). See (g) and (h); row X5. `candidate_check._unique` certifies
completeness only by the degree count.

**(xii) The final answer.** Ruled 2026-11-26 (`AGENTS.md`, "What software can do at once, software does; who writes the answer is
no longer a restriction"): software answers at once a fixed computation it reads exactly; software may write as the final answer a
value the model reached and software verified exactly against the question; an answer the model wrote that software proves false
may be sent back to the thinking with the reason. The result reported is the system's (model + MIP); the classes stay as a
diagnostic, "written by software" split into "the model's verified value" and "software's own computation". Section 2.

## 2. The final answer: three tiers, as ruled

### 2.1 What exists today, exactly (read in `tools/igc/tir4b.py`)

- `--exact-answer` (withdrawn 2026-11-11, ERRATA MR-35 to MR-37; the ban lifted 2026-11-26): when the question states one
  computation (`question_read.read_exact`), the answer-close cue ends with its exact value, and a rounded, cut or integer-part box of
  it is rewritten. It still lets the model think first; it acts at the answer.
- `--verified-close` (test only): at an answer close on a question that is one fixed computation, the box holds the model's own
  value that equals software's computation, in its spelling.
- `--verified-candidate-close` (G12): at the line where a stated candidate is checked true against the question and certified the
  whole answer, the thinking is closed; the model writes the answer.
- `--answer-close` (`Rollout.close_answer`): a loop in the answer is cut to one round, the cue `The final answer is $\boxed` is put,
  and the model writes one value. It checks nothing.
- `--answer-rewind N` (`Rollout.rewind_answer`): a loop in the answer is cut out whole and the model writes on with another seed, at
  most N times. It stays in the answer and checks nothing.
- I6 `--closing-line`: before `</think>` at a loop close, the question's fixed computation and its value are steered as one line of
  the thinking. It never looks at the answer.

None of them answers before the thinking, and none reads the answer the model wrote and goes back into the thinking.

### 2.2 Tier 0, the fast path: a fixed computation software reads exactly is answered at once, with no thinking (row X9)

- **Act.** Before any thinking: when `read_exact` reads the question as one fixed computation, with one reading only, software
  computes it and writes the final answer (the thinking closed at once from the chat template's own marks, or no request at all).
  The form: the exact value in the form the question asks where the question names one, otherwise `question_read.as_answer`'s form;
  a question whose asked form software does not read is not answered at once. Class: written by software, "software's own
  computation".
- **The reader today and its reach (D19):** "one computation" in 80 of 80 DeepMind questions and in 0 of 80 asked `{e} = ?` or `Can you
  calculate {e} for me?`; widened from the case's statement, 8 new wordings (the reader of 2026-11-11; since `760c5aa` it reads 3 of the 8, ERRATA MR-70) and LaTeX 80 of 80, 10 meaning-changing wordings 0 of 80,
  MATH-500 6 reads all gold, GSM8K 0 of 1,319. On the census (100 MATH-500, levels 1-4) it reads 1 of 100 (value = the gold). The
  closing line uses the same computation: 46 of 46 (144 stored answers) and 49 of 49 (frozen10) values were the gold.
- **The saving, on record (computed here, from `results/loop-study/census.json`; 4 fixed-computation families, all read by
  `read_exact` on the miss1 rows):** token-channel (PC layer) 100 answers on 16 fixed questions spent **1,781,444 tokens** (median
  12,762, at most 83,960; the thinking closed at a median of 11,610), 84 right, 16 wrong (8 questions); frozen10 (Colab L4) 96 answers
  on 48 questions spent **905,169 tokens** (median 9,858, at most 33,034), 90 right, 6 wrong (5 questions); p24 (Colab L4) 30 answers on
  5 questions, 540,408 tokens, 6 wrong (3 questions). The fast path spends a few tokens of answer on each. Wrong answers it reaches:
  every wrong answer on these questions, **13 distinct questions across token-channel and frozen10** (whether its own value is right
  is the reader's accuracy: 0 wrong of 95 closing-line values on record).
- **The gate, because a misread question is now a wrong answer written with confidence:** (1) two readers agree on the reading and
  the value (`read_exact`'s value and `second_eval`, I9's rule), else no fast path; (2) a question with two readings is refused (the
  ambiguity grammar, C8; `a/bc`, `2 x 3`, a comma); (3) the asked form is read from the question or the question is refused; (4) tested
  D19's way on wordings and sets it was not written from, with a list fixed before the run, reach per family, **0 wrong readings**;
  (5) every answer it writes is checked again against the gold in every run; one wrong answer written by software stops it.
- **Portability:** point 1 only (the chat template's thinking marks); no engine hook at all when no request is made. Every model.
- **What it does to the test bed:** a set of fixed computations (frozen10, the DeepMind rows) now measures software's reader, not the
  model; any claim about the model-side exchanges needs questions that are not one fixed computation (item 5 of section 9.3).

### 2.3 Tier 1: software writes the model's verified value (row X7)

- **Act.** When the model has stated a value in its thinking and software has verified it exactly **against the question** (never
  against the model's own setup alone, X2) and certified it the whole answer (`candidate_check._unique`), software writes it as the
  final answer: the value exactly as the model wrote it on the verified line (its spelling, read with one reading only), no
  reformatting beyond that; with two verified spellings of one value, the first. This joins `--verified-close` (at the answer close,
  fixed computations only) and the verified-candidate close (G12, at the verified line) into one act at the verified line. Class:
  written by software, "the model's verified value".
- **On record:** `--verified-close` on frozen10 (rule score): A 90, B 93 of 96, B alone right 3, A alone 0, p = 0.125, 0 right to
  wrong; by the exact scorer every answer B alone got right turned a form (a hedge or a decimal of the gold's value) into one box,
  never a value (with both conventions A 94 / B 94). A verified candidate in the thinking before a wrong answer: token-channel 5 / 3,
  frozen10 3 / 2, L4 smoke 1 / 1: 6 questions, **all fixed computations, which tier 0 answers first**. On questions that are not one
  fixed computation: none on record (the candidate checker reads 6 of 100 census questions; no 4B MATH thinking of levels 1-4 here).
- **Gate:** 0 wrong values written (each checked again against the gold by an evaluator apart from `candidate_check`); a fork test at
  the verified line: tier 1 against the thinking going on, compared on tokens from the act to the end, right answers by every scorer,
  right to wrong.
- **Portability:** point 1, point 5, force. No optional signal.

### 2.4 Tier 2, the fallback: the answer checked and sent back to the thinking (row X4)

When software knows only that the written answer is false (no verified value of the model's to write): the answer is discarded,
generation goes back to before the close of the thinking, a fact line is put there (the answer written and why it fails, with both
values; or the decimal repeats with period p, with the exact value), the thinking is closed again and the model writes the answer
again. Once per answer (the statement of the act, not a fitted count). Never on unknown, a notation with two readings, or a hedge
whose forms are all true. Class: the model's own, or guided by software when the fact line carries a value software computed.
Portability: point 1, point 5, a continuation from a cut text and force.

**Thinks right, answers wrong, on record, by kind** (the thinking held the exact value; read from `results/wrong-answers/2026-11-25.md`
and `results/token-channel/session2-l4-2026-11-25.txt`):

| Kind | token-channel (PC layer) | frozen10 (Colab L4) | L4 session 2 (Colab L4) |
|---|---|---|---|
| K1 another form of the right value: a rounded decimal, the integer part (`dev1/b 2783#1`, `miss1/a 2783#1`, `miss1/b 4138#0`) | 3 answers / 2 questions | 0 | 0 |
| K2 a decimal with wrong digits, which no rounding or cut of the value gives (`miss1/a 2783#0`, `5070#0`, `5070#1`, `miss1/b 5070#1`) | 4 / 2 | 0 | 0 |
| K3 a runaway repeating decimal in a box that never closed (`miss1/a 4138#0`, `#1`, `miss1/b 4138#1`, `9991#0`, `#1`; L4 `9520#0`, `#1`) | 5 / 2 | 0 | 2 / 1 |
| K4 the right value the rule did not read: a mixed number, a hedge of two equal forms (`565#0`, `9520#1`, `535#0`, `565#1`): a scoring matter, not the model's error | 0 | 4 / 3 | 0 |
| K5 a slip in the answer's own computation after the thinking held software's value (`7616#1`) | 0 | 1 / 1 | 0 |
| K6 another reading of the question chosen at the end, against the steered line (`8068#0`, 17 for 34) | 0 | 1 / 1 | 0 |

In token-channel all 12 are `dm_div_big` (4 questions); 11 follow a doubt loop and a close. **Every one is a fixed computation.**

**Which tier reaches which kind** (reach, not gain): tier 0 reaches all of them before any thinking (K4 depends on the form the fast
path writes and the scoring conventions, T14). Where tier 0 refuses a question, tier 1 reaches the kinds with a verified candidate
(token-channel 5 / 3, frozen10 3 / 2, L4 1 / 1), the closing line (I6) every kind after a loop close (token-channel 11 / 4,
frozen10 4), tier 2 K2 (4 / 2), K3 (5 / 2; L4 2 / 1), K5 (1 / 1), K6 (1 / 1): token-channel 9 / 4, frozen10 2 / 2, L4 2 / 1, 7 distinct
questions; K1 only by a ruling (below); K4 never. The scoring conventions reach K4 only (4 / 3).

**What this means for the order.** Every reach on record of tiers 1 and 2, I6, I1 (forms), G12 and `--verified-close` lies on fixed
computations, which tier 0 answers first. On the routing as ruled, their reach on record is 0 until records of questions that need
reasoning exist; they stay built, as the path for those questions and as the fallback where tier 0 refuses.

**Ruling still needed (tier 2):** whether a correctly rounded decimal or the integer part, where the question asks for the exact
value, counts as "not the verified value" (`candidate_check` calls both **unknown** today, so without it K1 is out of reach).

**What stays unreachable:** a slip after `</think>` that no exact check can call false (a rounding the question did not fix, a unit, a
word answer); a hedge of two true forms (scoring); a value with two readings; a second failure after the one return.

## 2c. P2 (the developer, 2026-11-26; ruled allowed, `AGENTS.md` at `adf6037`): the model writes its mathematics in a form MIP reads

**Ruled:** the convention line, labelled lines and the canonical-notation bias are in the General Style; a LoRA is a profile option;
the gate: no right answer turned wrong beyond noise against a paired control, with the readers' coverage on the thinking beside it;
an arm with the convention line joins the next session's pilot. The analysis written before the ruling follows.

Aim: widen coverage, with no training and for every model. **None of (a)-(c) rests on an exact check** (they are about form), so the
2026-11-26 rule that an intervention resting on an exact check is inside the aim does not cover them: each needs its own ruling.

| Option | What it is | Risk under "never lower the model's ability" | Portability |
|---|---|---|---|
| (a) a system line of writing convention | one system line that states only a convention: each relation on its own line in LaTeX; an unknown introduced as `Let $x$ = ...`; the candidate stated as `$x = v$`; no method, no question kind | a format the model was not trained on may cost right answers; on record a prompt line already did harm: the DeepMind rows' "single number" is cited in the `div_big` form loops (T13) | the chat template's system turn (point 1); any model |
| (b) labelled slots | software opens a slot at a moment it chooses by forcing a label only (`Setup:` after the model has described the situation in words; `Candidate:` before a close), the model fills it; software's replies on a labelled line too: a small shared protocol of lines | an inserted label is inserted text: it may read as an invitation; the label's moment is software's choice of the model's next step | force (base channel); labels in plain text, any model |
| (c) a bias toward a canonical notation | at a point where the model is choosing between equivalent notations (`\frac{a}{b}` for `a/b`), a bias toward the one a reader reads; never a change of content | presses on tokens that are not a value (as L18's nudge does): the General Style forbids it for value steering unless ruled | bias (base channel); the notation pairs from the tokenizer (point 1) |
| (d) a LoRA | a fine-tune to the convention | per model, so a profile only (`AGENTS.md`, "Deep, and still for every model") | not the base |

- **What it would add:** today the strict readers judge 20 % of the relations of 100 reference solutions (85 of 422) and the candidate
  checker reads 6 of 100 census questions. On the 4B's own thinking (**computed here**, the 20 stored MATH answers, 5 questions, level
  5, 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer): `symbolic_check` judges 680 of 9,731 lines that hold symbols (7.0 %). Which part of
  the unjudged lines is form (a convention could fix) and which is outside the readers' class (functions, words, vectors) is not
  counted. The 4B's thinking on MATH levels 1-4 is not on this laptop: the number needs the next session's control arm.
- **Measurement:** an arm of the next session's G9 pilot that adds only (a) (the same 20 questions, 1 seed; about 1 CU at the pilot's
  own assumption of 5,000 tokens an answer, unmeasured), read for reader coverage on the thinking (lines judged, setups registered,
  candidates read, against control) and for accuracy against control. Gate: 0 right to wrong beyond noise against the paired control
  (on 20 pairs only a large loss can show; a loss there stops (a)); a coverage gain alone is not a reason to adopt. (b) and (c) wait
  for (a)'s result (all three are ruled allowed); (d) is a profile.

## 3. The cycle: the design's spine

0. **Route first:** can software answer at once (one fixed computation read exactly, under X9's gate)? Then it does and no
   thinking runs (tier 0). Otherwise the model thinks and the cycle below runs; a value verified against the question ends it at once
   (tier 1, X7); a written answer proved false goes back to the thinking (tier 2, X4).
1. **The model proposes**: a setup in symbols, an expression at an `=`, a hand algorithm, a program, a candidate, a final answer.
2. **Software answers** with one of three verdicts, exact or nothing:
   - **true**: the value is steered where the model writes it; a verified fact is kept as an anchor (X3); a re-check of an anchor is
     answered with the same value; a candidate checked **against the question** (never against the model's own setup) is written as the
     answer by software (tier 1, X7; G12's close, the model writing, stays as its fallback arm);
   - **false**: a step back with the reason (G10, G13, D2), a contradiction with the setup named with its reason (X2, no close), or the
     answer returned to the thinking (X4, if ruled);
   - **unknown**: nothing is done; it is counted toward coverage (M5, X1).
3. **The result returns in the next tokens** of the thinking: a steered value, a fact line, a close, a fence, a run's output.

**Precedence when several acts want the same step.** What the repo does (`stream_detect.Arbiter`, read 2026-11-26): a read-only
detector never acts; a hard or queued plan defers a close and declines a step back; several acting findings at one step make one
action by `ORDER = ('early_cycle', 'repeat_cycle', 'line_back')`, **and every other detector by name after them**
(`algorithm_track`, `candidate_check`, `closed_equation`, `sandbox_gate`). So today, at one step, a loop close outranks a wrong-path
step back and a verified-candidate close, by the alphabet; and the driver's own loop close bypasses the arbiter (S9, 1 case in the
stored channel answers). **Proposed (new, row X6):** (1) a value being steered finishes first (as now); (2) a step back on an exact
false (the most specific fact: closing on a false path keeps the false value); (3) a verified-candidate close (it ends on a checked
value of the model's own); (4) at a loop close, the closing line and then the close; (5) the Sandbox open (its gate is a cost
prediction, not a verdict); read-only detectors never act; in the answer, X4 after the box ends. The driver's close goes through the
arbiter. Gate: the replay counts same-step collisions on stored answers before any change; unit tests on constructed collisions.

**The four numbers every exchange reports** (row X1), per run and per class of answer, with distinct questions and families:
1. **offered**: how often the model gave software this exchange (lines with an `=`, setups, candidates, blocks, answers);
2. **answered**: how often software could answer true or false, not unknown (unknown counted by reason);
3. **right**: was software's answer right, checked again by an evaluator apart from the one that made it, split by answers that
   finished right and wrong;
4. **changed**: did the final answer change: only from a fork test or a paired run; "not measured" otherwise, never a replay.

## 4. The gaps, made complete: new master-plan rows

Each row is stated in mathematics, with its gate, its reach and its portability. A row without a reach number is an **idea** and
goes to the backlog (`AGENTS.md`).

| Id | Item | Reach on record | Status | Gate | Portability |
|---|---|---|---|---|---|
| X1 | The exchange map in every report: each acting mechanism names its exchange; `detect_report` and the run reader (T15) print the four numbers per exchange and class | a reporting rule (as M9); no reach needed | open, backlog with T15 | no report without the four numbers; "changed" only from a fork test or paired run | report side only |
| X2 | The model's setup read as conditions (exchanges a and d): the model's equations, bindings and definitions that restate the question in its symbols are held as conditions; a later asserted line exactly false under them is a contradiction, named with its reason, kept as memory; never a close, never "verified". Where the question states symbols, the setup is checked against them (a copy check, as `--question-quote` does for a fixed expression) | **idea.** Computed here: 20 of 20 stored MATH answers (5 questions, level 5) register setup lines; 0 false verdicts; 0 of 129 wrong answers have their first false line read by `symbolic_check`. Needs model text: the count on the next session's MATH control thinking (levels 1-4) | idea (the count is a reading stage of the next session) | the count first: per answer, setup lines registered, how many are the question's own conditions, contradictions found and each read by hand; for an act: 0 false verdicts on human solutions (the census's 422 relations) and on generated near misses (T8) | point 1, force; notation only; no optional signal |
| X3 | Anchors: a memory of verified relations that never changes (a candidate checked against the question, `gcd(a, b) = 1`, a root put back, a closed equation verified). (1) A later asserted line that contradicts an anchor exactly is false, its reason the anchor; (2) an anchored relation re-checked with nothing new is the kind-A loop's trigger: the closing line with the anchor, then the close (I6). Extends D8's ledger (integers only) and L14 | Computed here, loops the model did not leave (kind A, equation re-checked) on wrong answers: token-channel 4 answers / 3 questions (`dm_div_big-2783`, `-9991`, `dm_mixed_longer-9951`), frozen10 1 / 1 (`dm_div_big-535`), forks 4 / 2 (`dm_mixed_longer-9951`, `stdmath-97b18f58`): **5 distinct questions, 3 families** (NVFP4); with `recheck_true` fired in the loop: 3 questions. Trade-off: on right answers token-channel 18 / 10, frozen10 25 / 22. Contradictions with an anchor: not counted | open | simulation: the conjunction counted on the census (half B held out), each fire read; then a fork test with I6 at those onsets; 0 acts on a stretch the model left in a right answer before any live use | point 1, force; no optional signal |
| X4 | Tier 2: the answer checked and sent back to the thinking (section 2.4), the fallback when no verified value exists | token-channel 9 answers / 4 questions, frozen10 2 / 2, L4 session 2 2 / 1: 7 distinct questions, **all fixed computations, routed first (0 under the routing)**; +3 answers with the rounding ruling | ruled allowed (2026-11-26); the rounding question open | simulation, 0 acts on a right answer (K4 included); fork test at the box | point 1, 5; cut-text continuation and force |
| X5 | Completeness and interpretation facts (exchanges g, h, xi): each candidate root put into every stated condition and the domain; a planned case split checked to cover a finite set; facts offered for each option, never the choice | **idea.** On record: G1's 2 questions (one has two readings, so 0 actable); needs model text (MATH levels 1-4) | idea, backlog | 0 false facts on generated cases with an oracle apart (T8); refused on two readings | point 1, force |
| X6 | The precedence of acts at one step (section 3), and the driver's close through the arbiter | a correctness rule for mechanisms already built; collisions not yet counted | open, backlog | replay count of same-step collisions first; unit tests | none |
| X7 | Tier 1: software writes as the final answer a value the model reached and software verified against the question and certified whole (section 2.3); joins `--verified-close` and G12's trigger; class written by software, "the model's verified value" | 6 distinct questions on wrong answers, **all fixed computations, routed first**; on reasoning questions none on record | ruled allowed (2026-11-26) | simulation, 0 wrong values written; fork test tier 1 / G12 close / none at the verified line | points 1, 5; force |
| X8 | P2: the model writes its mathematics in a form MIP reads (section 2c): (a) a system line of convention, (b) labelled lines, (c) a canonical-notation bias, (d) a LoRA (profile) | coverage baseline computed here: 680 of 9,731 symbolic lines judged (7.0 %, 5 questions); a gain needs model text | ruled allowed (2026-11-26); (a) as an arm of the next pilot | no right answer turned wrong beyond noise against a paired control, coverage beside it | (a) point 1; (b) force; (c) bias; (d) profile |
| X9 | Tier 0, the router: a question that is one fixed computation read exactly is answered by software at once, no thinking (section 2.2); class written by software, "software's own computation" | every fixed-computation question on record: wrong answers on 13 distinct questions (token-channel 8, frozen10 5); 1,781,444 + 905,169 + 540,408 tokens spent on such questions on record (computed here) | ruled allowed (2026-11-26); not built (`--exact-answer`'s reader acts at the answer close today) | two readers agree; two readings refused; the asked form read or refused; D19's test on unseen wordings with 0 wrong readings; every written answer checked against the gold; one wrong answer stops it | point 1 only; no request at all |
| X10 | Software solves what the model sets up (section 9.2, upgrade 5): equations or a finite set the model wrote are solved or enumerated by software, the result steered into the thinking (not the final answer) | **idea.** Ceiling on the census: 71 of 100 computable from the statement, 29 after modelling; on model text not counted | idea, backlog until the pilot | the setup read exactly (X2's reader), the solution set complete (degree certificate) or the enumeration inside its budget; 0 wrong values on generated cases | point 1, force |
| X11 | A hand algorithm the model starts is completed by software in one put (section 9.2, upgrade 4) | 316,953 tokens after 111 `execute` points on 38 token-channel answers (G8's replay), **all fixed computations, routed first**; on reasoning questions none on record | idea until the pilot | G5's gate; the put checked again; `execute` misreads 2 of 111 today | point 1, force |

## 5. What moves down

Nothing is cancelled. These rows serve no exchange with a reach number under this frame, and stay in the backlog with the reason:

- **Widening arithmetic `=` readers:** D9 (glued `=`, 18 places, 0 wrong answers reached), D12 (the lexer), D17 (the number-end
  check), M4 (values known ahead), S4's force-against-bias experiment, S12 item 2. Reason: exchange (i)'s values are 0 wrong and 92.3 %
  are the model's first choice already; T13 gives "the stream detectors acting earlier" and G6 0 questions. D12 stays the census's
  instrument for M5 when that census is run.
- **Engine signals no mechanism uses yet:** S15 (sampler chain), S16 (drafter), S17 (router, MoE only). S14 (`tokprob`) stays: L12 and
  D11 record from it.
- **S5 / S13 (a slot rollback):** a cost item; the step backs it would speed act 2 times in 144 answers.
- **L1 (the decide layer's gate), L8 (the cover cap's run), L7 (a close too early):** no reach number on record.
- **D6 (`--unified-detect`), D18 (shadow mode):** count-only instruments; useful once X1 names what each counts.
- **I3 (approximation as an interval):** `--approx-put` reaches 1 question.
- **(f) as a trigger:** no new row (section 1, f).
- **The fallback rows** (I1, I2, I4, I6, L3, L4, L6, G12): behind the router and tier 1, their reach on record falls to 0 (section 9.1).

The safety items stay where they are: I9 (two evaluators), C6-C8, T19 (constants) guard the "right" number of every exchange.

## 6. The proposed "Next up"

Superseded by the rulings of 2026-11-26: the corrected list is section 9.3.

## 7. What still needs the developer's ruling

1. Tier 2 (X4): whether a correctly rounded decimal or an integer part, where the question asks for the exact value, counts as
   "not the verified value".
2. X6: the proposed precedence (a step back on an exact false before tier 1 before a loop close).
3. X2: may a contradiction with the model's own setup be stepped back on (G10's silent form), or only named (G13's line)?
4. X10: software's solution of the model's setup steered into the thinking (a value computed from the model's own setup, not
   checked against the question): inside the rule "a check against the model's own setup is not a check against the question"
   as long as it is never written as the answer?

Ruled on 2026-11-26 and so no longer here: the answer check and return (X4), software writing the model's verified value (X7),
the router (X9), the writing convention and labelled lines (X8).

## 8. What was verified, and how

**Read in the code by this agent** (2026-11-26, tip `49df10e`): `symbolic_check.SymbolicReader` (bindings, functions, equations,
`context`) and its only live user `sandbox_gate.SandboxGate`; `closed_equation.Ledger` (integers only); `stream_detect.Arbiter` and
`ORDER` (the loop detectors only); the finding names `closed_equation`, `algorithm_track`, `candidate_check` in `stream_readers.py`;
`candidate_check.check`, `stated`, `_unique`, `WRONG_PATH_SENTENCE`; `algorithm_track.Tracker` and its three algorithms;
`loop_onset.RecheckTrue`; `question_quote.copy_differs`; `letters.letter_case`; `repeating_decimal.notations`;
`signal_detect.DigitProb`; `mip_planner.closing_line`; `unified_detect.CandidateAnswerTracker`; `tir4b.py`'s flags (help texts of
`--answer-close`, `--answer-rewind`, `--verified-close`, `--suppress-recheck`, `--verify-gate`, `--question-quote`, `--letter-count`,
`--relation-put`, `--candidate-close`, ...) and `Rollout.rewind_answer`, `Rollout.close_answer`, `ANSWER_CLOSE`.

**Run by this agent (computed here):** the loop census split by kind on wrong and right answers (loops the model did not leave);
`SymbolicReader` over the thinking of the 20 stored MATH answers (its own counts of lines with symbols and lines judged); the checker names in `results/wrong-answers/2026-11-25.json`.

**Taken from documents, not rerun:** every number from `results/wrong-answers/2026-11-25.md` (T13 classes and the mechanism table),
`results/token-channel/candidate-reach.txt`, `results/coverage/2026-11-26-math-question-ceiling.md`, the session 2 report, the master
plan rows (S3's 92.3 %, I9's 25,749 puts, the tracker's 116 plans, G8's replay), and the loop study's tables.

**Not verified:** that the flags `--verified-candidate-close`, `--wrong-path`, `--sandbox-open` behave as their design says (another
agent's tests; not run here); the K1-K6 split is read from the T13 report's text, not from the records; "registered setup" counts
every equation the reader registers, including intermediate ones, so it is an upper bound on setup lines.

## 9. What the changed rules unlock (the developer's rulings of 2026-11-26)

`AGENTS.md` at `adf6037`: "What software can do at once, software does; who writes the answer is no longer a restriction" withdraws, as
restrictions, "nothing writes the final answer for the model", "steer never in the final answer" and the ban on `--exact-answer`; "The
model may be led to write its mathematics in a form MIP reads" allows the convention line, labelled lines and a canonical-notation
bias. Kept, and confirmed by the developer: the result is the system's (model + MIP); the classes are a diagnostic; software writes only
on an exact reading or an exact check. **Not withdrawn:** a block forced open **with a sentence** is still a hint (the 2026-11-25 ruling
"stands", `AGENTS.md`); "no inserted notes" is amended only for the wrong-path line (G13) and the labelled lines.

**The finding that orders everything below.** Every wrong answer on record that a model-side mechanism reaches lies on a question
that is one fixed computation (token-channel 16 of 25 questions; frozen10 48 of 48; p24 5 of 5; the forks 7 of 11), which the router
now answers before any thinking. The only records of questions that need reasoning are 20 answers on 5 MATH questions of level 5.
So under the new routing almost every reach number on record moves to the router, and the mechanisms for the model's own reasoning
have **no reach on record** until the next session's MATH pilot gives the 4B's thinking on such questions.

### 9.1 Every row of the master plan, against the withdrawn rules

Rows shaped by a withdrawn rule, and what changes:

| Row | Shaped by | Change |
|---|---|---|
| I1 forms | "the loop kind form choice has no handling since `--exact-answer` was withdrawn" | **moved to fallback.** On a fixed computation the router writes the form; on a verified value tier 1 writes it (9.2, upgrade 3); I1 stays for a value the model writes itself, unverified. Its 8 questions on record are all fixed computations |
| I2 repetend | steering in the thinking only, the model writing the box | **moved to fallback** for the same reason (3 questions on record, all fixed computations); kept for a repeating value the model reaches in reasoning |
| I4 the answer-close cue | software could not write the answer | **moved to fallback** (tier 2's neighbour): only where nothing is verified |
| I5 the inject page | docs | **simplified:** document `--exact-answer` as the router's reader, `--verified-close` as tier 1 |
| I6 closing line | "the model writes the final answer itself" (class guided) | **moved to fallback:** on record it acts only on fixed computations (49 of 49 frozen10 closes), which the router answers; it stays for the case the router refuses. Its fork test (T11) loses priority |
| I7 classes | classes as a limit | **changed:** a diagnostic; "written by software" splits into "the model's verified value" and "software's own computation", and each answer carries its route |
| L3 close on a verified value, the model answers | the model must write the answer | **replaced** by X7 (tier 1: software writes the verified value); 4 questions on record, all fixed computations |
| L4 doubt how the question reads, value written | the model must write the answer | **simplified:** on a fixed computation, routed; on reasoning questions unchanged (the question's own words steered) |
| L6 P13, 60-70k-token loops with the right closing value | no way to end with the value | **replaced** by tier 1 (once the value is verified) and the router (fixed computations) |
| G12 verified-candidate close | the model must write the answer | **merged into X7:** the same trigger, software writes the value; G12's close (the model writes) stays as an arm of the fork test |
| T1 `--verified-close` adoption | "adoption is the developer's", the class written by software was a limit | **unlocked:** adopted as part of X7; frozen10's 3 gains are form changes (T14), so its gate is the exact scorer, not the rule |
| T3 / T17 the next frozen set | sets of fixed computations measured the model | **changed:** a set reports the share of each route; a set of fixed computations now measures the router's reader; the next frozen set must hold questions that need reasoning |
| T5 round 10's full run | arms defined before the router | **to restate** before any approval: each arm with or without the router |
| T6 bf16 best config against plain | the best config had no router | **to restate:** the router answers the fixed computations of both builds alike; the bf16 measurement is meaningful on reasoning questions |
| T10 preflight | — | **extended:** the router's flag alone and in the stack |
| T11 fork bank | built from `div_big` loop closes | **reordered:** prefixes on fixed computations are now fallback tests; the bank's first rows come from the MATH pilot |
| T12 power | control near all right on fixed rows | **changed:** power is computed per route; the router's route has no model in it |
| T13 wrong-answer classes | — | **extended:** a new class "written by software, wrong" (a stop); every wrong answer carries its route |
| T14 scorer | the rule misread forms of the model | **simplified on the router's route** (software chooses the form the question asks); the conventions still matter for the model's own answers |
| T15 run reader | — | **extended:** route shares, cost per route, the audit sample (9.3) |
| M4 values known ahead | steering only, never answering | **joined to the router:** the sub-question form (9.2, upgrade 1) |
| M8 the limit | "software computes, the model reasons" as a ceiling | **moved:** the modelling step stays the model's; after it, software can solve what the model set up (upgrade 5) |
| S6 / G5 the tracker, the executor | steering number by number | **simplified:** software may complete a hand algorithm in one put (upgrade 4) |
| G6 the enumerator | "software's value only checks the model's value" (decided 2026-11-25 on the risk of misreading words) | **may join the router** under the router's gate; the reason of the 2026-11-25 decision (misreading) stays, so only with two readings agreeing and D19's test; reach 0 on record (the reader reads none of 25) |
| C6, C8, I9 (two readings, two evaluators) | — | **unchanged in design, more important:** they are the router's gate against a confident wrong answer |

Rows **not** shaped by a withdrawn rule, unchanged, with the reason:
- **The channel and the engine (S0-S5, S7-S17):** they carry tokens; who writes the answer does not change them. S5 (rollback) still costs a request per step back.
- **Detection (D1-D13, D17, D18) and the step back (D2, D8):** they act in the thinking; their gates are exact checks. D3 and D13's "never put a symbolic form" rests on a measurement (207 differ), not on a withdrawn rule.
- **I3, I8, I9:** an interval, a record of need, the second evaluator: not about the answer's writer.
- **Loops (L1, L2, L5, L7, L8, L10-L17):** loop detection and its kinds are unchanged; on fixed computations the router makes most of these loops not happen. **L9** (settle line) was cancelled on a measurement too (7 of 49 loops), so it stays cancelled. **L18** (the nudge) still needs its ruling; the notation bias now allowed is a precedent for a bias on a token that is not a value, not a ruling on the nudge.
- **Coverage (M1-M3, M5-M7, M9):** unchanged; they matter more, since the router and upgrade 5 need readers.
- **The backend (C1-C5, C7):** unchanged.
- **The Sandbox (G1, G2, G3, G4, G7-G11, G13):** G2 and G4 rest on the forced-block ruling, which **stands**; G1 and G10 are checks; G9 gains a convention-line arm (P2, ruled); G13 rests on its own amendment.
- **Tests (T2, T4, T7, T8, T9, T16, T18, T19):** housekeeping and gates, not about the writer.

### 9.2 Upgrades, each with its reach or marked an idea

1. **The router at the start** (row X9, section 2.2): reach every fixed-computation question on record; wrong answers 13 distinct
   questions (token-channel 8, frozen10 5); tokens on record 1,781,444 (token-channel, 100 answers), 905,169 (frozen10, 96), 540,408
   (p24, 30), computed here. **A sub-question form inside the thinking** (when a line of the thinking names one fixed sub-computation,
   software writes its value at once and the model goes on): **idea.** The nearest record: 25,749 steered values, 92.3 % already the
   model's first choice (S3), so the value itself is rarely the gain; the tokens the model spends working a sub-computation before
   its `=` are not counted anywhere.
2. **The fallback rows shrink** (9.1): I1, I2, I4, I6, L3, L4, L6, G12 move behind the router and tier 1. Their reach on record falls to 0
   under the routing (all on fixed computations); they stay built for questions that need reasoning.
3. **Software renders a verified value in its exact canonical form** (in the form the question asks, else lowest terms or the
   integer), instead of the model's spelling: it would remove the scoring kind K4 (frozen10 4 answers / 3 questions) and the form
   kinds K1-K2 (token-channel 7 / 3). On record all are fixed computations, so the router does it first; on reasoning questions:
   **idea.** Risk: a canonical form that the question did not ask for (T14 reads it; the gate is 0 right to wrong by the exact scorer).
4. **A hand algorithm the model starts is completed by software in one put** of its result (or its trace), not number by number.
   On record (G8's replay, token-channel, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer): 111 `execute` points on 38 answers, **316,953 tokens
   (13.1 % of the tokens) spent after the point** on that algorithm (long division 82, trial division 29); L5/G5's wrong answers 6
   questions. All of these answers are fixed computations, so under the routing their reach is 0; on reasoning questions: **idea**
   (needs the pilot's thinking). Gate: the algorithm read only where the line names its own numbers (G5's gate); the put's numbers
   checked again; misreads of `execute` today 2 of 111.
5. **Software solves what the model sets up** (row X10): once the model's setup lines are read as equations in symbols or a finite
   set, software computes the solution set or the enumeration and steers it into the thinking (a value computed from what the model
   wrote; not the final answer, since the setup is the model's; the answer then goes through tier 1 only if checked against the
   question). Ceiling (the census, questions, not answers): formula 28, solve 21, enumerate 22 of 100 computable from the statement,
   and the 29 that need modelling are a one-line program once the modelling is done (median). On the model's text: the 20 stored
   MATH answers register equations (computed here), how many are solvable setups is not counted. **Idea until the pilot.**
   `SymbolicReader` already computes the solution set of an equation in one symbol (its `solutions`, `MAX_SOLVE_DEGREE` 40).
6. **The early exit** (row X7, tier 1): the answer the moment a candidate is verified against the question and certified whole. On
   record 6 questions, all fixed computations (routed first); on reasoning questions **idea**.
7. **Measurement.** The headline of every run: the system's right answers **and** its cost (tokens and seconds per answer) against
   control, **per route** (answered at once; verified and written; the model's own, with guided inside it), with the share of each
   route stated for every set; never a pooled number across routes without the split beside it. A mixed test bed (fixed
   computations and questions that need reasoning) states its mixture. **The PC-layer gate** should read: "the system (model + MIP)
   gets more answers right than control beyond noise (one-sided sign test p < 0.05, by the rule and by the API reader), its cost per
   answer beside it, and the result restated with the router's route removed"; a gain that lives only on the router's route measures
   the reader and is reported as that.
8. **Stop rules the new freedom needs:** (a) one wrong answer written by software stops that route until it is read and fixed (the
   rule kept in `AGENTS.md`); (b) the router's precision on wordings it was not written from (D19's method, the list fixed before the
   run): 0 wrong readings, reported per family; (c) an audit each round: every written answer checked against the gold by the exact
   scorer, and a hand read of the written answers, all of them up to 20 per route and a seeded random 20 beyond (fixed before data;
   a cost argument: about an hour of reading a round); (d) a router answer whose second evaluator does not read the notation is not
   written (I9's strict rule).
9. **Items to revisit:** `--exact-answer` (its D19 figures above) becomes the router's reader, now answering before the thinking
   rather than at the answer close; `--verified-close` is adopted inside X7 (T1); the ` (exact)` source note stays out: the plain-value
   rule rests on a measurement (it drew re-checks on the 4B), not on a withdrawn rule; the prompt's "single number" line, cited in the
   `div_big` form loops (T13), no longer reaches those rows once they are routed.

### 9.3 Corrected "Next up" (at most five; replaces section 6)

1. **The router (X9), built and gated on the PC, no model:** the wording list fixed first (D19's method), two readers agreeing, the
   asked form read or refused, every stored question replayed (reading and value against the gold). Reach: 13 distinct questions
   with wrong answers on record; about 3.2 million tokens spent on fixed computations on record.
2. **The next staged Colab session:** a short router smoke on fixed rows (answers written at once, no thinking); the G9 pilot on MATH
   levels 1-4 with control, tool, fence and the convention line (P2 a, ruled); the first records of the 4B's thinking on questions
   that need reasoning. Out of this session: the G12 / G13 fork tests on `div_big` prefixes and the stage 2 rerun on `div_big` rows
   (fixed computations the router now answers), kept as fallback tests for later.
3. **The pilot read on the PC:** reach numbers for X2 (setups), X10 (setups software can solve), X3 (anchors), X5 (completeness),
   upgrade 4 (hand algorithms), G8's precision, and the P2 gate (coverage beside right to wrong against control).
4. **The measurement and its stop rules** (T15 extended, 9.2 items 7-8): routes, cost per route, the written-answer audit: needed before
   the first system result is reported.
5. **The mixed test bed** (M5, T12, T17), its mixture stated, sized by the pilot's rates.

---

# สองฝ่ายปิดจุดอ่อนของกันและกัน: การแลกเปลี่ยนระหว่าง model กับ software (2026-11-26)

ผู้พัฒนา 2026-11-26: "งานของเราคือรวม software เข้ากับ model ให้ลึกที่สุด ให้สองฝ่ายช่วยกันและปิดจุดอ่อนของกันและกัน LLM ให้เหตุผลได้แต่
ให้เหตุผลผิดได้ software คิดเองไม่ได้แต่ใช้งานได้ และค่าของมันออกมาเหมือนเดิมทุกครั้ง"; "แม้จะมุ่งรวมให้ลึก ก็ต้องยังใช้ได้กับทุก model และ
ต่อเข้าได้ง่ายเท่าที่การออกแบบของเราเป็นอยู่ตอนนี้"; "งานที่ software แทรกระหว่างการคิดได้ เพื่อให้การคิดไปถูกทาง นับว่าอนุญาต" กฎ: `AGENTS.md`
"The aim" (ข้อที่ลงวันที่ 2026-11-26) และ "Evidence before mechanisms" แผนแม่บท: หมวด X

**สถานะ** เป็นแผน ไม่มีโค้ด ปรับตามคำตัดสินของผู้พัฒนา 2026-11-26 (`AGENTS.md` ที่ `adf6037`): คำตอบสุดท้ายสามชั้น (หมวด 2) แบบแผนการเขียน
ที่อนุญาต (หมวด 2c) และสิ่งที่กฎที่เปลี่ยนไปเปิดให้ทำได้ (หมวด 9) ตัวเลขขอบเขตทุกตัวนับบนแถวพัฒนา บอกว่าการกระทำจะไปตกที่ไหน ไม่ใช่ผลได้ (มีแต่ fork test หรือ run จับคู่สดที่บอกได้)
ตัวเลขที่คำนวณสำหรับหน้านี้มีเครื่องหมาย **(คำนวณที่นี่)** มาจากสอง script ในโฟลเดอร์ scratch ของ agent รันบน PC นี้โดยไม่มี model: การนับ loop
ตามชนิดบนคำตอบผิดใน loop census (`results/loop-study/census.json`) และ `symbolic_check.SymbolicReader` อ่านช่วงคิดของคำตอบ MATH 20 คำตอบที่เก็บใน
`results/token-channel` (เฉพาะ id และจำนวน) ที่เหลืออ่านจากรายงานที่ระบุไว้ข้าง ๆ

## 0. คำที่ใช้

- **การแลกเปลี่ยน** คือจุดหนึ่งที่ model ให้บางอย่างแก่ software หรือ software ให้บางอย่างแก่ model ในช่วงคิด
- **จุดของ engine** (`AGENTS.md`): (1) tokenizer และ chat template (2) logits ก่อน sampler (3) sampler chain (4) slot และ KV (5) finish reason
  (6) drafter (7) MoE router **channel พื้นฐาน** ที่ทุกกลไกใช้ได้: token เข้า; force ban bias ออก; ต่อจากข้อความที่ตัด จุด 2, 3, 6, 7 และการย้อน
  slot (S5) เป็น **สัญญาณเสริม** กลไกต้องทำงานได้แม้ไม่มี
- **คลาสของคำตอบ:** ของ model เอง; guided by software; written by software
- **แหล่งข้อมูลไม่รวมกัน:** token-channel (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer, 144 คำตอบ, 25 โจทย์, 6 ตระกูล); frozen10 (4B NVFP4 W4A8 ·
  llama.cpp+MIP · Colab L4, 96 คำตอบ, 48 โจทย์, 4 ตระกูล); stage3 forks (prefix จาก PC layer ต่อบน Colab L4); arithmetic-mode (4B bf16 GGUF ·
  llama.cpp · 5060 Ti, ปิดการคิด); การดูบน L4 ของ 2026-11-25/26

## 1. แผนที่การแลกเปลี่ยน

แต่ละข้อ: ปิดจุดอ่อนอะไรของใคร; สิ่งที่มีอยู่ (ไฟล์และฟังก์ชัน flag แถวในแผนแม่บท) และสถานะ; สิ่งที่ขาด; ขอบเขตที่มีบันทึก (จำนวนโจทย์และตระกูล);
การพกพา (จุดของ engine, ส่วนที่ขึ้นกับ model และอ่านจากไหน, ทำอะไรเมื่อไม่มีสัญญาณเสริม); คลาสของคำตอบ

### จาก model ไป software

**(a) โจทย์ที่ model เขียนเป็นสัญลักษณ์ในบรรทัดตั้งต้นของตัวเอง** ("ให้ x เป็น ... แล้ว 2x + 3 = 11") ซึ่ง software อ่านเป็นเงื่อนไข
- ปิดจุดอ่อนของ software (แปลงคำเป็นคณิตศาสตร์ไม่ได้); กลับกัน software ยึด model ไว้กับสิ่งที่มันตั้งเอง ปิดจุดอ่อนของ model (พลาดทีหลังขัดกับที่ตั้งไว้)
- มีอยู่: `symbolic_check.SymbolicReader` ลงทะเบียนสมการ การผูกค่า (`values`) และนิยาม (`functions`) ทีละบรรทัด และตัดสินบรรทัดหลังเทียบกับสิ่งเหล่านั้น
  (เอกลักษณ์ ค่าผ่านการผูก คำตอบแทนกลับ) ใช้สดเฉพาะใน output `verify` ของ `sandbox_gate.SandboxGate` (`--sandbox-gate` นับอย่างเดียว) เงื่อนไขเชิงสัญลักษณ์
  ของโจทย์เอง: `candidate_check.read_question` (อ่านได้ 6 จาก 100 โจทย์ของ census) สำเนาของโจทย์เทียบกับโจทย์: `question_quote.copy_differs`
  (`--question-quote` เฉพาะนิพจน์ตายตัว) และ `letters.letter_case` (`--letter-count` สตริง) แผนแม่บท D3, D13, M2 (ตัวอ่านสร้างแล้ว ยังไม่ต่อสาย)
- ขาด: แยกบรรทัดตั้งต้น (เงื่อนไขของโจทย์ในสัญลักษณ์ของ model) ออกจากสมการระหว่างทาง; ตรวจการตั้งต้นกับโจทย์เมื่อโจทย์ให้สัญลักษณ์; คำตัดสินเป็นความขัดแย้ง
  พร้อมเหตุผลและเก็บเป็นความจำ **ไม่ปิดช่วงคิด และไม่เรียกว่า "verified"** (ตัดสิน 2026-11-26)
- ขอบเขตที่มีบันทึก: **(คำนวณที่นี่)** คำตอบ MATH ที่เก็บไว้ทั้ง 20 คำตอบ (5 โจทย์ ระดับ 5 ทั้งหมด token-channel `miss1`) ลงทะเบียนสมการหรือการผูกค่าอย่างน้อย
  หนึ่งรายการในช่วงคิด (2 ถึง 397 สมการต่อคำตอบ; ฟังก์ชันใน 2 คำตอบ ทั้งคู่ `stdmath-97b18f58`) และ `symbolic_check` ไม่ตัดสินบรรทัดใดว่าเท็จ (จริงและ unknown
  เท่านั้น) T13: `symbolic_check` เป็นบรรทัดเท็จแรกของคำตอบผิด 0 จาก 129 คำตอบที่มีบันทึก (json ระบุตัวตรวจ `eq_strict` 61, `closed_equation` 32,
  `closed_relation` 22) สรุป: การตั้งต้นถูกเขียนและอ่านได้ แต่ **คำตอบผิดที่บันทึกไว้ 0 คำตอบ** ที่ความขัดแย้งกับการตั้งต้นเข้าถึง สำเนาโจทย์ (การแลกเปลี่ยน
  ที่ใกล้ที่สุดที่มีอยู่): `--letter-count` 2 โจทย์, L4 (สงสัยว่าโจทย์อ่านอย่างไร) 4 โจทย์ (T13) ช่วงคิดของ 4B บน MATH ระดับ 1-4 ไม่มีบันทึก: **ต้องการข้อความ
  ของ model** (แขน control บน MATH ของ session ถัดไป, pilot ของ G9)
- การพกพา: จุด 1 เท่านั้น (ข้อความที่ถอดรหัสและเครื่องหมายช่วงคิดจาก chat template); บรรทัดความขัดแย้งออกด้วย force (channel พื้นฐาน) ไม่มีอะไรต่อ model
  ตัวอ่านคือสัญกรณ์ ไม่มีสัญญาณเสริมก็ทำงานเหมือนเดิม
- คลาส: บรรทัดความขัดแย้งมีค่าที่ software คำนวณ: คำตอบที่ค่าสุดท้ายมาจากบรรทัดนั้นเป็น guided by software; มิฉะนั้นเป็นของ model เอง นับบรรทัดเป็นการแตะ

**(b) การเลือกว่าจะคำนวณอะไร:** นิพจน์ที่ `=` การดำเนินการที่ตั้งชื่อ บล็อก Sandbox ที่ model เขียน
- ปิดจุดอ่อน: software เลือกไม่ได้ว่าจะคำนวณอะไร; model พลาดระหว่างคำนวณ
- มีอยู่: ตัวอ่าน `=` (`mathexpr`, `exactexpr`, `unified_detect.expression_before_exact`) steer ผ่าน channel (`mip_channel`, `mip_planner`; `--channel`,
  แถว I และ S) ตรวจด้วยตัวประเมินที่สอง (`second_eval.py`, `--two-evaluators`, I9); คำแสดงความสัมพันธ์และ `\equiv` (`relation_put.py`, `--relation-put`);
  ความสัมพันธ์ปิด (`closed_relation.check_line`, W4); บล็อกที่ model เขียนถูกรัน (`--execute`) ค่าของมันนับเป็น guided (`answer_class._printed_values`, G7)
- ขาด: การดำเนินการที่บอกเป็นคำ (M7, D14 เดิม); รูปแบบมีชนิด (M7); บล็อกที่ 4B เปิดเอง (G9 วัดการมีให้ใช้)
- ขอบเขตที่มีบันทึก: ค่าที่ใส่ 25,749 ครั้งจาก 185 โจทย์ 10 ตระกูล: ค่าผิดเหลือ 0 หลัง C6/C7 (4 ค่าผิดและตอนนี้ถูกปฏิเสธ, C7) 92.3 % ของค่าที่ steer 300 ค่าเป็น
  ตัวเลือกแรกของ model อยู่แล้ว (S3); session 2: 744 จาก 788 อยู่อันดับ 1 บนคำตอบผิด: คลาส 2 (ตัวอ่านอ่านตำแหน่งนั้นได้แต่ไม่ได้ทำ) 6 คำตอบ / 5 โจทย์ใน
  token-channel อยู่ในคำตอบสุดท้ายหรือตัวอ่านปิดอยู่ บล็อก: 4B เปิด 2 ใน 82 แถวเมื่อไม่มีเครื่องมือ, 0 ใน 9 เมื่อมีเครื่องมืออย่างเดียว (4B bf16 · vLLM · A100)
- การพกพา: จุด 1 และ channel พื้นฐาน (force); อันดับของค่าที่ steer บันทึกจากจุด 2 เมื่อมี (I8) และไม่มีอะไรเปลี่ยนเมื่อไม่มี รูปแบบเครื่องมือ (โหมด tool ของ G9)
  อ่านจาก chat template
- คลาส: guided by software (ค่าเป็นของ software) ค่าจากการรันเป็น guided (G7)

**(c) การเลือกอัลกอริทึมที่ model ทำด้วยมือ** ซึ่ง software ตามไปด้วย
- ปิดจุดอ่อน: model พลาดในงานยาวที่มีแบบแผน; software เลือกอัลกอริทึมไม่ได้
- มีอยู่: `algorithm_track.Tracker` (`Euclid`, `TrialDivision`, `LongDivision`), `--algorithm-track` (S6), `factor_fact.detect` (`--factor-fact`) steer ขั้น
  และให้ข้อเท็จจริงจาก input ที่ยืนยันแล้วเท่านั้น (ledger ของ D8) นับอย่างเดียว: `execute` ของ `sandbox_gate`
- ขาด: คลังของ G5 (ยกกำลังซ้ำ, Euclid แบบขยาย, เปลี่ยนฐาน, ...); ตัวอ่าน trial ของ `algorithm_end` ล้มเหลว (L15: อ่านผิด 11 จาก 14)
- ขอบเขตที่มีบันทึก: L5 / G5 6 โจทย์ (NVFP4 1: `dm_div_big-1395`; 5 ในแขน arithmetic ที่ปิดการคิด 4B bf16) แผนขั้นของ tracker บนคำตอบที่เก็บ 144 คำตอบ
  116 ถูกทั้งหมด
- การพกพา: จุด 1, force; ไม่มีอะไรต่อ model คลาส: guided by software

**(d) นิยามที่ model สร้าง** (ฟังก์ชัน ปริมาณที่ตั้งชื่อ) ซึ่ง software ใช้คำนวณต่อ
- มีอยู่: `SymbolicReader.functions` (การอ้างค่า `f(3) = 10` หลัง `f(x) = ...`) อยู่ที่เดียวกับ (a) แบบนับอย่างเดียว ตัวอ่าน `=` ปฏิเสธฟังก์ชันที่ข้อความนิยาม (M3)
- ขอบเขตที่มีบันทึก: **(คำนวณที่นี่)** ฟังก์ชันที่ลงทะเบียนใน 2 จาก 20 คำตอบ MATH ที่เก็บ (1 โจทย์) ไม่มีคำตัดสินเท็จ **ต้องการข้อความของ model** รวมเข้าแถว X2
  กับ (a)
- การพกพาและคลาส: เหมือน (a)

**(e) ค่าคำตอบที่เสนอ (candidate)**
- ปิดจุดอ่อน: model ได้ค่าแล้วสงสัย หรือได้ค่าผิด; software หาค่าไม่ได้แต่ตรวจได้
- มีอยู่: `candidate_check.check` (true / false / unknown พร้อมข้อเท็จจริง), `candidate_check.stated` (ตัวอ่านค่าที่เสนอแบบเข้มงวด),
  `stream_readers.CandidateReader`; การกระทำ `--verified-candidate-close` (G12) และ `--wrong-path {silent,fact,reason}` (G10, G13) ปิดเป็นค่าเริ่มต้นทั้งหมด
  agent อีกตัวกำลังสร้างและวัด (G1, G10, G12, G13, D2)
- ขาด: fork test; ตัวอ่านคำถามเข้าถึง 4 จาก 26 โจทย์ของ census ที่มีการตรวจ (22 เป็นคำ ฟังก์ชัน เวกเตอร์)
- ขอบเขตที่มีบันทึก (`results/token-channel/candidate-reach.txt`): ค่าที่ตรวจแล้วจริงก่อนคำตอบผิด: token-channel 5 คำตอบ / 3 โจทย์, frozen10 3 / 2, L4 ครั้งแรก 1 / 1:
  **6 โจทย์ ทั้งหมด `dm_div_big`**; บนคำตอบถูก token-channel 21 / 9, frozen10 42 / 30 (ตัวอย่าง trade-off) ค่าที่เสนอซึ่งเท็จ: 1 คำตอบ / 1 โจทย์
- การพกพา: จุด 1, force และ bias (พื้นฐาน) คลาส: การปิดเป็นของ model เอง; บรรทัดข้อเท็จจริงอาจทำให้เป็น guided

**(f) ความสงสัยของ model เอง** (คำแสดงความสงสัย ความน่าจะเป็นของ token ต่ำ การตรวจซ้ำ) เป็นตัวกระตุ้นให้ software ตรวจตรงนั้น
- มีอยู่เป็นชิ้น ๆ: คำสมมุติและคำปฏิเสธทำให้บรรทัด "ไม่ยืนยัน" (`closed_equation._asserted`, `candidate_check.stated`; token-channel ปฏิเสธบรรทัดค่าที่เสนอ 187 บรรทัด
  ภายใต้คำเช่นนี้); ชนิด loop B และ C (`loop_class.classify`); `signal_detect.DigitProb` (D11 สร้างแล้ว ยังไม่ลงทะเบียน); ความน่าจะเป็นต่อ token บันทึกได้ (`tokprob`,
  S14); อันดับของค่าที่ steer บันทึกไว้ (I8) `--suppress-recheck` เดิม (กดคำตรวจซ้ำ) กดดันการให้เหตุผล อยู่นอก General Style
- ข้อค้นพบ: **ความสงสัยเป็นตัวกระตุ้นไม่เพิ่มขอบเขตให้การตรวจแบบแม่นตรง** ตัวอ่านของ software อ่านทุกบรรทัดอยู่แล้ว (ต้นทุน host 0.20-0.25 ms ต่อ token) ความสงสัย
  จึงไม่เผยค่าที่ software จะพลาด มันทำได้เพียง (1) จัดลำดับตำแหน่งที่ยังไม่มีตัวอ่าน (D11) และ (2) กำหนดจังหวะการกระทำกับ loop (L12) ทั้งสองต้องใช้ความน่าจะเป็นที่
  stage 2 ที่ถูกตัดทำหาย
- ขอบเขตที่มีบันทึก: ไม่มี (L12 และ D11 ไม่มีบันทึก) ไม่มีแถวใหม่: D11 และ L12 ถืออยู่ใน backlog
- การพกพา: จุด 2 เป็นสัญญาณเสริม ไม่มีก็ไม่มีตัวกระตุ้น อย่างอื่นไม่เปลี่ยน

**(g) การแยกกรณีหรือการไล่นับที่ model วางแผน** ซึ่ง software ตรวจความครบได้บนเซตจำกัด
- มีอยู่: ความครบของคำตอบ "หาทั้งหมด" ด้วยการนับดีกรี (`candidate_check._unique`); `enumeration_read.read` (G6 ฝั่งโจทย์ ตรวจอย่างเดียว); `--verify-gate`
  (โปรแกรมที่บังคับพร้อมประโยค: hint ใช้เป็น profile เท่านั้น)
- ขาด: อ่านกรณีที่ model วางแผน (`Case 1: x \ge 0`, รายการเศษ, ช่วง) และตรวจว่าครอบคลุมเซต
- ขอบเขตที่มีบันทึก: ไม่มี census ระบุ 2 โจทย์ "หาทั้งหมด" ที่การแทนค่าจะพลาดคำตอบที่ขาดไป (`fee18d5e`, `e3263989`) แนวคิด: แถว X5

**(h) การตีความผลที่คำนวณได้** (รากไหนใช้ได้ หน่วย การปัดเศษที่โจทย์ขอ)
- มีอยู่: คำจำกัด (`positive`, `integer`, ...) เก็บเป็นเงื่อนไข (`candidate_check`), รูปแบบของ exact scorer (T14)
- ขาด: ข้อเท็จจริงของแต่ละทางเลือกในช่วงคิด (แต่ละรากแทนลงทุกเงื่อนไขและโดเมน)
- ขอบเขตที่มีบันทึก: แถว G1 ของ T13 2 โจทย์ (`stdmath-e3263989`, `stdmath-97b18f58` คลาสของ model เอง); 4 คำตอบของ `e3263989` ถูกปฏิเสธภายใต้ convention
  หนึ่งของ arccot เท่านั้น software จึงทำไม่ได้ (อ่านได้สองแบบ) แนวคิด: แถว X5

### จาก software ไป model

**(i) ค่าที่ `=`** มีอยู่และเป็นฐาน (แถว I, S; `--channel`) ขอบเขตเหมือน (b) บน frozen10 คำตอบถูก 89 จาก 90 เป็น guided by software; T13 พบค่าผิดที่ใส่ใน
General Style 0 การขยายต่ออีกเข้าถึงคำตอบผิดน้อย (หมวด 4)

**(ii) ทุกตัวเลขของอัลกอริทึมมือ** `--algorithm-track` (S6): แผนขั้น 116 บนคำตอบที่เก็บ ถูกทั้งหมด; ขอบเขต L5 / G5 6 โจทย์ (c) ขาด: คลังของ G5 และ run สด

**(iii) จริงบนค่าที่ตรวจกับโจทย์แล้ว และการปิด** G12 `--verified-candidate-close` (ของ model เอง); `--verified-close` เขียน box (written by software นอก
General Style); `--candidate-close` ปิดเมื่อ model เห็นด้วยกับตัวเอง ไม่มีการตรวจแบบแม่นตรง (`unified_detect.CandidateAnswerTracker`) ขอบเขต: 6 โจทย์บนคำตอบผิด (e)

**(iv) เท็จพร้อมเหตุผล และการถอยกลับ** G10 / G13 `--wrong-path` (ค่าที่เสนอ), D8 + D2 `--closed-equation` (สมการปิด; `closed_equation.Ledger` ตัดสินว่าตัวเลขใด
ถอยได้) ขอบเขต: ค่าที่เสนอซึ่งเท็จ 1 โจทย์; บรรทัดที่ D8 ทำ 2 ครั้งใน 144 คำตอบ (1 บนคำตอบผิด `dm_mixed_longer-9951`) การถอยกลับต้องใช้ request ใหม่ (S5, S13:
ไม่มี hook ย้อน slot)

**(v) Unknown: เงียบ และนับเข้าความครอบคลุม** ตัวอ่านทุกตัวคืน unknown และไม่ทำอะไรที่นั่น; มีการนับตามเหตุต่อตัวอ่าน (เหตุของ `candidate_check`, declined-by-reason
ของ `detect_report`, D5) และความครอบคลุมตาม cell ใน M5 (อ่านได้ 85 จาก 422 ความสัมพันธ์อ้างอิง) ขาด: การนับ unknown ต่อการแลกเปลี่ยนในทุกรายงาน (แถว X1)

**(vi) ความจำของข้อเท็จจริงที่ตรวจแล้วซึ่งไม่เปลี่ยน ("anchors")** สิ่งที่มี: `closed_equation.Ledger` เก็บ **จำนวนเต็มที่ยืนยันแล้ว** (ของโจทย์, ค่าที่ steer, ผลของบรรทัดที่ตรวจ
แล้วจริงจากจำนวนที่ยืนยันแล้ว) มันตัดสินว่าตัวเลขใดของบรรทัดเท็จถอยได้ แต่ไม่เก็บความสัมพันธ์ ไม่ตอบการตรวจซ้ำ และไม่ชี้ความขัดแย้ง นอกจากผ่านเลขคณิตของบรรทัดหลังเอง
`SymbolicReader` เก็บการผูกค่าและสมการ และลืมการผูกภายใต้สมมุติฐาน `loop_onset.RecheckTrue` (`recheck_true`, L14 นับอย่างเดียว) เห็นสมการจริงที่เขียนครั้งที่สาม
เพราะทุกแผนถูกใช้ (I8) การตรวจซ้ำข้อเท็จจริงเลขคณิตปิดที่ `=` ได้ค่าเดิมอยู่แล้ว **ใหม่:** ความสัมพันธ์เป็น anchor (ค่าที่ตรวจกับโจทย์แล้ว `gcd(a, b) = 1` รากที่แทนกลับ
การผูกที่ตรวจแล้ว), บรรทัดยืนยันภายหลังที่ขัดกับ anchor ถูกตัดสินเท็จทันทีโดยมี anchor เป็นเหตุ (เมื่อความขัดแย้งแม่นตรง) และการตรวจซ้ำ anchor เป็นตัวกระตุ้นการกระทำกับ
loop ชนิด A (ข้อเสนอของการศึกษา loop: `recheck_true` บนค่าของโจทย์เองที่ตรวจแล้ว ตามด้วย I6) ขอบเขต: แถว X3

**(vii) การตรวจจับ loop และการกระทำตามชนิด** มีอยู่: `early_cycle`, `line_back`, repeat check (`stream_detect`), ตัวอ่านจุดเริ่มแบบนับอย่างเดียว (`loop_onset`, L11-L17),
`loop_class.classify`, `--loop-close`, `--answer-close`, I6 `--closing-line` ขอบเขต: คำตอบผิด 17 จาก 29 ของ token-channel (9 โจทย์) ตามหลังการปิด; ตัวตรวจที่ทำ
เร็วขึ้นเข้าถึง 0 (T13) ขาดตามชนิด: L4 (B), I1/I2 (C, E, G), L5 (D), ตัวกระตุ้นจาก anchor (A, X3)

**(viii) จังหวะเปิด Sandbox และผลการรันที่คืนเป็น token** มีอยู่: `sandbox_gate.SandboxGate` (G8 นับอย่างเดียว), `sandbox_gate.SandboxOpen` กับ
`--sandbox-open {bias,force}` (G11; ผลคืนผ่าน channel, `via: channel`), `--sandbox-available tool|fence` (G9 เตรียมแล้ว ยังไม่รัน) ขอบเขต: เพดาน 71 จาก 100 โจทย์
ของ census คำนวณได้เมื่อเลือกการคำนวณแล้ว; `block would pay` ของ G8 85 จุดบน 37 คำตอบที่เก็บ (ส่วนใหญ่ DeepMind); ความน่าจะเป็นของ fence (จุด 2) ไม่มีในบันทึกใด;
ยังไม่มีบล็อกรันบนคำตอบ MATH ของ build นี้ การพกพา: token ของ fence จาก tokenizer (จุด 1), bias (พื้นฐาน); รูปแบบเครื่องมือจาก chat template

**(ix) บรรทัดตามมาจากบรรทัดก่อนหรือไม่ (ตรวจเชิงสัญลักษณ์)** มีอยู่: ลิงก์ rewrite ของ `symbolic_check` (ตรวจเอกลักษณ์) นับอย่างเดียวใน `verify` ของ G8; M2, D13 เปิด
ขอบเขต: 0 ที่มีบันทึก (ไม่มีบรรทัดเท็จแรกใน 129 คำตอบผิด; เท็จ 0 บนคำตอบ MATH 20 คำตอบที่คำนวณที่นี่; เท็จ 0 จาก 85 ความสัมพันธ์อ้างอิงที่อ่านใน census)

**(x) รูปแบบของค่าที่ software รู้** เสนอในช่วงคิดก่อนคำตอบ มีอยู่: I2 `--repetend` (`repeating_decimal.notations`); บรรทัดปิดของ I6 บอกค่าในรูปเดียว ขาด: I1
(คลาสของรูปที่เท่ากัน), I6 พร้อมข้อเท็จจริงที่สอง (อยู่ในรูปต่ำสุด จำนวนคละ ทศนิยมซ้ำ) ขอบเขต: I6 + ข้อเท็จจริง 8 โจทย์, I1 8 โจทย์ (ทั้งหมด `dm_div_big`), I2 3

**(xi) ข้อเท็จจริงเรื่องความครบ** (รากเกิน โดเมน คำตอบครบทุกตัว) ดู (g) และ (h); แถว X5 `candidate_check._unique` รับรองความครบด้วยการนับดีกรีเท่านั้น

**(xii) คำตอบสุดท้าย** ตัดสินแล้ว 2026-11-26 (`AGENTS.md`, "What software can do at once, software does; who writes the answer is no longer
a restriction"): software ตอบการคำนวณตายตัวที่อ่านได้แม่นตรงทันที; software เขียนเป็นคำตอบสุดท้ายได้ด้วยค่าที่ model ได้และ software ตรวจกับโจทย์แบบแม่นตรงแล้ว;
คำตอบที่ model เขียนซึ่ง software พิสูจน์ว่าเท็จ ส่งกลับไปช่วงคิดพร้อมเหตุผลได้ ผลที่รายงานเป็นของระบบ (model + MIP) คลาสยังอยู่เป็นเครื่องวินิจฉัย และ "written by
software" แยกเป็น "ค่าของ model ที่ตรวจแล้ว" กับ "การคำนวณของ software เอง" หมวด 2

## 2. คำตอบสุดท้าย: สามชั้นตามคำตัดสิน

### 2.1 สิ่งที่มีวันนี้ ตรงตามโค้ด (อ่านใน `tools/igc/tir4b.py`)

- `--exact-answer` (ถอน 2026-11-11, ERRATA MR-35 ถึง MR-37; ยกเลิกข้อห้าม 2026-11-26): เมื่อโจทย์ระบุการคำนวณเดียว (`question_read.read_exact`) cue ของ answer
  close จบด้วยค่าแม่นตรง และ box ที่เป็นค่าปัด ค่าตัด หรือส่วนจำนวนเต็มถูกเขียนใหม่ ยังให้ model คิดก่อน แล้วทำที่คำตอบ
- `--verified-close` (ทดสอบเท่านั้น): ที่ answer close บนโจทย์การคำนวณตายตัว box ใส่ค่าของ model เองที่เท่ากับการคำนวณของ software ในการสะกดของมัน
- `--verified-candidate-close` (G12): ที่บรรทัดที่ค่าที่เสนอตรวจกับโจทย์แล้วจริงและรับรองว่าครบ ช่วงคิดถูกปิด model เขียนคำตอบ
- `--answer-close` (`Rollout.close_answer`): loop ในคำตอบถูกตัดเหลือรอบเดียว ใส่ cue `The final answer is $\boxed` แล้ว model เขียนค่าเดียว ไม่ตรวจอะไร
- `--answer-rewind N` (`Rollout.rewind_answer`): loop ในคำตอบถูกตัดออกทั้งก้อน model เขียนต่อด้วย seed อื่น ไม่เกิน N ครั้ง อยู่ในคำตอบและไม่ตรวจอะไร
- I6 `--closing-line`: ก่อน `</think>` ที่ loop close การคำนวณตายตัวของโจทย์และค่าของมันถูก steer เป็นหนึ่งบรรทัดในช่วงคิด ไม่เคยดูคำตอบ

ไม่มีตัวใดตอบก่อนช่วงคิด และไม่มีตัวใดอ่านคำตอบที่ model เขียนแล้วกลับเข้าช่วงคิด

### 2.2 ชั้น 0 ทางด่วน: การคำนวณตายตัวที่ software อ่านได้แม่นตรงถูกตอบทันที ไม่มีช่วงคิด (แถว X9)

- **การกระทำ** ก่อนการคิดใด ๆ: เมื่อ `read_exact` อ่านโจทย์เป็นการคำนวณตายตัวหนึ่งครั้งที่อ่านได้แบบเดียว software คำนวณและเขียนคำตอบสุดท้าย (ปิดช่วงคิดทันทีด้วย
  เครื่องหมายของ chat template เอง หรือไม่ส่ง request เลย) รูป: ค่าแม่นตรงในรูปที่โจทย์ขอเมื่อโจทย์ระบุ มิฉะนั้นรูปของ `question_read.as_answer`; โจทย์ที่ software อ่าน
  รูปที่ขอไม่ได้ ไม่ตอบทันที คลาส: written by software "การคำนวณของ software เอง"
- **ตัวอ่านวันนี้และขอบเขต (D19):** "การคำนวณเดียว" ใน 80 จาก 80 โจทย์ DeepMind และ 0 จาก 80 ที่ถามว่า `{e} = ?` หรือ `Can you calculate {e} for me?`; ขยายจาก
  ข้อความของกรณีแล้ว อ่านถ้อยคำใหม่ 8 แบบ (ตัวอ่านของ 2026-11-11 ตั้งแต่ `760c5aa` อ่านได้ 3 จาก 8 แบบ ดู ERRATA MR-70) และ LaTeX 80 จาก 80, ถ้อยคำที่เปลี่ยนความหมาย 10 แบบ 0 จาก 80, MATH-500 อ่าน 6 ข้อ เป็น gold ทั้งหมด, GSM8K 0 จาก 1,319
  บน census (MATH-500 100 ข้อ ระดับ 1-4) อ่านได้ 1 จาก 100 (ค่าเท่ากับ gold) บรรทัดปิดใช้การคำนวณเดียวกัน: ค่า 46 จาก 46 (คำตอบที่เก็บ 144) และ 49 จาก 49 (frozen10)
  เป็น gold
- **การประหยัดที่มีบันทึก (คำนวณที่นี่ จาก `results/loop-study/census.json`; 4 ตระกูลการคำนวณตายตัว ทั้งหมด `read_exact` อ่านได้บนแถว miss1):** token-channel (PC
  layer) 100 คำตอบบน 16 โจทย์ตายตัวใช้ **1,781,444 token** (มัธยฐาน 12,762 สูงสุด 83,960; ช่วงคิดปิดที่มัธยฐาน 11,610) ถูก 84 ผิด 16 (8 โจทย์); frozen10 (Colab L4)
  96 คำตอบบน 48 โจทย์ใช้ **905,169 token** (มัธยฐาน 9,858 สูงสุด 33,034) ถูก 90 ผิด 6 (5 โจทย์); p24 (Colab L4) 30 คำตอบบน 5 โจทย์ 540,408 token ผิด 6 (3 โจทย์)
  ทางด่วนใช้ token คำตอบเพียงไม่กี่ตัวต่อข้อ คำตอบผิดที่เข้าถึง: ทุกคำตอบผิดบนโจทย์เหล่านี้ **13 โจทย์ใน token-channel และ frozen10** (ค่าของมันเองถูกหรือไม่คือความแม่น
  ของตัวอ่าน: ค่าของบรรทัดปิดที่มีบันทึกผิด 0 จาก 95)
- **เกต เพราะโจทย์ที่อ่านผิดตอนนี้กลายเป็นคำตอบผิดที่เขียนอย่างมั่นใจ:** (1) ตัวอ่านสองตัวเห็นตรงกันทั้งการอ่านและค่า (ค่าของ `read_exact` และ `second_eval` ตามกฎ I9)
  มิฉะนั้นไม่ใช้ทางด่วน; (2) โจทย์ที่อ่านได้สองแบบถูกปฏิเสธ (ไวยากรณ์ความกำกวม C8; `a/bc`, `2 x 3`, จุลภาค); (3) อ่านรูปที่ขอจากโจทย์ได้ หรือปฏิเสธโจทย์; (4) ทดสอบ
  แบบ D19 บนถ้อยคำและชุดที่ไม่ได้ใช้เขียน พร้อมรายการที่กำหนดก่อนรัน ขอบเขตต่อตระกูล **อ่านผิด 0**; (5) ทุกคำตอบที่มันเขียนตรวจซ้ำกับ gold ในทุก run คำตอบผิดที่ software
  เขียนหนึ่งข้อหยุดมัน
- **การพกพา:** จุด 1 เท่านั้น (เครื่องหมายช่วงคิดของ chat template); ไม่ต้องใช้ hook ของ engine เลยเมื่อไม่ส่ง request ทุก model
- **ผลต่อชุดทดสอบ:** ชุดของการคำนวณตายตัว (frozen10 แถว DeepMind) ตอนนี้วัดตัวอ่านของ software ไม่ใช่ model; ข้ออ้างใดเกี่ยวกับการแลกเปลี่ยนฝั่ง model ต้องใช้โจทย์ที่ไม่ใช่
  การคำนวณตายตัว (ข้อ 5 ของหมวด 9.3)

### 2.3 ชั้น 1: software เขียนค่าของ model ที่ตรวจแล้ว (แถว X7)

- **การกระทำ** เมื่อ model ระบุค่าในช่วงคิดและ software ตรวจแบบแม่นตรง **กับโจทย์** แล้ว (ไม่ใช่กับการตั้งต้นของ model อย่างเดียว X2) และรับรองว่าเป็นคำตอบครบ
  (`candidate_check._unique`) software เขียนเป็นคำตอบสุดท้าย: ค่าตรงตามที่ model เขียนบนบรรทัดที่ตรวจแล้ว (การสะกดของมัน อ่านได้แบบเดียว) ไม่จัดรูปเกินกว่านั้น; ถ้ามีการสะกด
  ที่ตรวจแล้วสองแบบของค่าเดียว ใช้แบบแรก รวม `--verified-close` (ที่ answer close เฉพาะการคำนวณตายตัว) กับการปิดเมื่อค่าตรวจแล้ว (G12 ที่บรรทัดที่ตรวจ) เป็นการกระทำเดียว
  ที่บรรทัดที่ตรวจแล้ว คลาส: written by software "ค่าของ model ที่ตรวจแล้ว"
- **ที่มีบันทึก:** `--verified-close` บน frozen10 (คะแนน rule): A 90, B 93 จาก 96, B ถูกฝ่ายเดียว 3, A ฝ่ายเดียว 0, p = 0.125, ถูกกลายเป็นผิด 0; ตาม exact scorer ทุกคำตอบที่
  B ถูกฝ่ายเดียวเปลี่ยนรูป (การตอบเผื่อหรือทศนิยมของค่า gold) เป็น box เดียว ไม่เคยเปลี่ยนค่า (ใช้ทั้งสอง convention ได้ A 94 / B 94) ค่าที่ตรวจแล้วในช่วงคิดก่อนคำตอบผิด:
  token-channel 5 / 3, frozen10 3 / 2, L4 smoke 1 / 1: 6 โจทย์ **ทั้งหมดเป็นการคำนวณตายตัว ซึ่งชั้น 0 ตอบก่อน** บนโจทย์ที่ไม่ใช่การคำนวณตายตัว: ไม่มีบันทึก (ตัวตรวจอ่าน
  โจทย์ census ได้ 6 จาก 100; ไม่มีช่วงคิด MATH ระดับ 1-4 ของ 4B ที่นี่)
- **เกต:** ค่าที่เขียนผิด 0 (ตรวจซ้ำกับ gold ด้วยตัวประเมินแยกจาก `candidate_check`); fork test ที่บรรทัดที่ตรวจแล้ว: ชั้น 1 เทียบกับการคิดต่อ เทียบ token จากการกระทำถึงจบ
  คำตอบถูกตามทุกตัวให้คะแนน ถูกกลายเป็นผิด
- **การพกพา:** จุด 1, จุด 5, force ไม่มีสัญญาณเสริม

### 2.4 ชั้น 2 ทางสำรอง: ตรวจคำตอบแล้วส่งกลับไปช่วงคิด (แถว X4)

เมื่อ software รู้เพียงว่าคำตอบที่เขียนเท็จ (ไม่มีค่าของ model ที่ตรวจแล้วให้เขียน): คำตอบถูกทิ้ง ย้อนไปก่อนการปิดช่วงคิด ใส่บรรทัดข้อเท็จจริง (คำตอบที่เขียนและเหตุที่ไม่ผ่าน
พร้อมค่าทั้งสอง; หรือทศนิยมซ้ำด้วยคาบ p พร้อมค่าแม่นตรง) ปิดช่วงคิดอีกครั้ง แล้ว model เขียนคำตอบใหม่ ครั้งเดียวต่อคำตอบ (นิยามของการกระทำ ไม่ใช่ค่าที่ปรับจากข้อมูล)
ไม่ทำเมื่อ unknown สัญกรณ์สองความหมาย หรือการตอบเผื่อที่ทุกรูปจริง คลาส: ของ model เอง หรือ guided by software เมื่อบรรทัดมีค่าที่ software คำนวณ การพกพา: จุด 1, จุด 5,
ต่อจากข้อความที่ตัด และ force

**คิดถูก ตอบผิด ที่มีบันทึก แยกตามชนิด** (ช่วงคิดมีค่าแม่นตรง; อ่านจาก `results/wrong-answers/2026-11-25.md` และ `results/token-channel/session2-l4-2026-11-25.txt`):

| ชนิด | token-channel (PC layer) | frozen10 (Colab L4) | L4 session 2 (Colab L4) |
|---|---|---|---|
| K1 รูปอื่นของค่าที่ถูก: ทศนิยมที่ปัด ส่วนจำนวนเต็ม (`dev1/b 2783#1`, `miss1/a 2783#1`, `miss1/b 4138#0`) | 3 คำตอบ / 2 โจทย์ | 0 | 0 |
| K2 ทศนิยมที่หลักผิด ซึ่งไม่มีการปัดหรือตัดใดของค่าให้ได้ (`miss1/a 2783#0`, `5070#0`, `5070#1`, `miss1/b 5070#1`) | 4 / 2 | 0 | 0 |
| K3 ทศนิยมซ้ำไหลไม่หยุดใน box ที่ไม่เคยปิด (`miss1/a 4138#0`, `#1`, `miss1/b 4138#1`, `9991#0`, `#1`; L4 `9520#0`, `#1`) | 5 / 2 | 0 | 2 / 1 |
| K4 ค่าที่ถูกแต่ rule อ่านไม่ได้: จำนวนคละ การตอบเผื่อสองรูปที่เท่ากัน (`565#0`, `9520#1`, `535#0`, `565#1`): เรื่องการให้คะแนน ไม่ใช่ความผิดของ model | 0 | 4 / 3 | 0 |
| K5 พลาดในการคำนวณของคำตอบเองหลังช่วงคิดมีค่าของ software (`7616#1`) | 0 | 1 / 1 | 0 |
| K6 เลือกการอ่านโจทย์แบบอื่นตอนท้าย ขัดกับบรรทัดที่ steer (`8068#0`, 17 แทน 34) | 0 | 1 / 1 | 0 |

ใน token-channel ทั้ง 12 เป็น `dm_div_big` (4 โจทย์); 11 ตามหลัง loop ของความสงสัยและการปิด **ทุกข้อเป็นการคำนวณตายตัว**

**ชั้นใดเข้าถึงชนิดใด** (ขอบเขต ไม่ใช่ผลได้): ชั้น 0 เข้าถึงทั้งหมดก่อนการคิดใด ๆ (K4 ขึ้นกับรูปที่ทางด่วนเขียนและ convention การให้คะแนน T14) ตรงที่ชั้น 0 ปฏิเสธโจทย์ ชั้น 1
เข้าถึงชนิดที่มีค่าที่ตรวจแล้ว (token-channel 5 / 3, frozen10 3 / 2, L4 1 / 1), บรรทัดปิด (I6) ทุกชนิดหลัง loop close (token-channel 11 / 4, frozen10 4), ชั้น 2 เข้าถึง
K2 (4 / 2), K3 (5 / 2; L4 2 / 1), K5 (1 / 1), K6 (1 / 1): token-channel 9 / 4, frozen10 2 / 2, L4 2 / 1 รวม 7 โจทย์; K1 เฉพาะเมื่อมีคำตัดสิน (ด้านล่าง); K4 ไม่เลย
convention การให้คะแนนเข้าถึง K4 เท่านั้น (4 / 3)

**ความหมายต่อลำดับงาน** ขอบเขตที่มีบันทึกทั้งหมดของชั้น 1 และ 2, I6, I1 (รูป), G12 และ `--verified-close` อยู่บนการคำนวณตายตัว ซึ่งชั้น 0 ตอบก่อน ตามเส้นทางที่ตัดสินแล้ว
ขอบเขตที่มีบันทึกของพวกมันเป็น 0 จนกว่าจะมีบันทึกของโจทย์ที่ต้องให้เหตุผล; พวกมันยังคงสร้างไว้ เป็นเส้นทางของโจทย์เหล่านั้นและเป็นทางสำรองเมื่อชั้น 0 ปฏิเสธ

**คำตัดสินที่ยังต้องการ (ชั้น 2):** ทศนิยมที่ปัดถูกหรือส่วนจำนวนเต็ม เมื่อโจทย์ขอค่าแม่นตรง นับว่า "ไม่ใช่ค่าที่ตรวจแล้ว" หรือไม่ (`candidate_check` วันนี้เรียกทั้งสองว่า
**unknown** ถ้าไม่มีคำตัดสินนี้ K1 อยู่นอกขอบเขต)

**สิ่งที่เข้าไม่ถึง:** ความพลาดหลัง `</think>` ที่ไม่มีการตรวจแม่นตรงใดเรียกว่าเท็จได้ (การปัดที่โจทย์ไม่ได้กำหนด หน่วย คำตอบเป็นคำ); การตอบเผื่อสองรูปที่จริง (การให้คะแนน);
ค่าที่อ่านได้สองแบบ; ความพลาดครั้งที่สองหลังการกลับหนึ่งครั้ง

## 2c. P2 (ผู้พัฒนา 2026-11-26 ตัดสินอนุญาตแล้ว `AGENTS.md` ที่ `adf6037`): model เขียนคณิตศาสตร์ในรูปที่ MIP อ่านได้

**ตัดสินแล้ว:** บรรทัดแบบแผน บรรทัดที่มีป้าย และ bias สัญกรณ์มาตรฐานอยู่ใน General Style; LoRA เป็นทางเลือก profile; เกต: ถูกกลายเป็นผิด 0 เกิน noise
เทียบ control จับคู่ พร้อมความครอบคลุมของตัวอ่านบนช่วงคิดอยู่ข้าง ๆ; แขนบรรทัดแบบแผนเข้าร่วม pilot ของ session ถัดไป การวิเคราะห์ที่เขียนก่อนคำตัดสินอยู่ด้านล่าง

เป้าหมาย: ขยายความครอบคลุม ไม่ฝึก และใช้ได้ทุก model **(a)-(c) ไม่มีข้อใดอาศัยการตรวจแบบแม่นตรง** (เป็นเรื่องรูปแบบ) กฎ 2026-11-26 ที่ว่าการแทรกแซงที่อาศัยการตรวจแบบ
แม่นตรงอยู่ในเป้าหมายจึงไม่ครอบคลุม: แต่ละข้อต้องได้คำตัดสินของตัวเอง

| ทางเลือก | คืออะไร | ความเสี่ยงต่อ "ไม่ลดความสามารถของ model" | การพกพา |
|---|---|---|---|
| (a) system line บอกแบบแผนการเขียน | system line หนึ่งบรรทัดที่บอกเพียงแบบแผน: ความสัมพันธ์ละบรรทัดใน LaTeX; ตัวไม่รู้ค่าเปิดด้วย `Let $x$ = ...`; ค่าที่เสนอเขียน `$x = v$`; ไม่บอกวิธี ไม่บอกชนิดโจทย์ | รูปแบบที่ model ไม่ได้ฝึกอาจทำให้เสียคำตอบถูก; ในบันทึกมีบรรทัด prompt ที่สร้างความเสียหายแล้ว: "single number" ของแถว DeepMind ถูกอ้างใน loop เรื่องรูปของ `div_big` (T13) | system turn ของ chat template (จุด 1); ทุก model |
| (b) ช่องที่มีป้าย | software เปิดช่องตามจังหวะที่เลือก โดย force เฉพาะป้าย (`Setup:` หลัง model อธิบายสถานการณ์เป็นคำ; `Candidate:` ก่อนการปิด) model เติมเอง; คำตอบของ software อยู่บนบรรทัดที่มีป้ายเช่นกัน: protocol บรรทัดขนาดเล็กที่ใช้ร่วมกัน | ป้ายที่แทรกคือข้อความที่แทรก อาจอ่านเป็นคำเชิญ; จังหวะของป้ายคือ software เลือกขั้นถัดไปของ model | force (พื้นฐาน); ป้ายเป็นข้อความธรรมดา ทุก model |
| (c) bias ไปหาสัญกรณ์มาตรฐาน | ตรงจุดที่ model เลือกระหว่างสัญกรณ์ที่เทียบเท่ากัน (`\frac{a}{b}` แทน `a/b`) bias ไปหาแบบที่ตัวอ่านอ่านได้; ไม่เปลี่ยนเนื้อหา | กดดัน token ที่ไม่ใช่ค่า (แบบ nudge ของ L18): General Style ห้ามสำหรับการ steer ค่า เว้นแต่ได้รับคำตัดสิน | bias (พื้นฐาน); คู่สัญกรณ์จาก tokenizer (จุด 1) |
| (d) LoRA | fine-tune ให้ใช้แบบแผน | ต่อ model จึงเป็น profile เท่านั้น (`AGENTS.md`) | ไม่ใช่ฐาน |

- **จะเพิ่มอะไร:** วันนี้ตัวอ่านเข้มงวดตัดสิน 20 % ของความสัมพันธ์ในเฉลยอ้างอิง 100 ข้อ (85 จาก 422) และตัวตรวจค่าที่เสนออ่านโจทย์ census ได้ 6 จาก 100 บนช่วงคิดของ 4B เอง
  (**คำนวณที่นี่** คำตอบ MATH ที่เก็บ 20 คำตอบ 5 โจทย์ ระดับ 5, 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer): `symbolic_check` ตัดสิน 680 จาก 9,731 บรรทัดที่มีสัญลักษณ์
  (7.0 %) ส่วนไหนของบรรทัดที่ไม่ได้ตัดสินเป็นเรื่องรูป (แบบแผนแก้ได้) และส่วนไหนอยู่นอกขอบเขตของตัวอ่าน (ฟังก์ชัน คำ เวกเตอร์) ยังไม่ได้นับ ช่วงคิดของ 4B บน MATH ระดับ 1-4
  ไม่มีบนแล็ปท็อปนี้: ตัวเลขต้องรอแขน control ของ session ถัดไป
- **การวัด:** แขนหนึ่งใน pilot ของ G9 ใน session ถัดไปที่เพิ่มเฉพาะ (a) (20 โจทย์เดิม 1 seed; ประมาณ 1 CU ตามสมมุติฐานของ pilot เองที่ 5,000 token ต่อคำตอบ ยังไม่ได้วัด)
  อ่านความครอบคลุมของตัวอ่านบนช่วงคิด (บรรทัดที่ตัดสิน การตั้งต้นที่ลงทะเบียน ค่าที่เสนอที่อ่านได้ เทียบ control) และความถูกต้องเทียบ control เกต: ถูกกลายเป็นผิด 0 เกินระดับ
  noise เทียบ control จับคู่ (บน 20 คู่ แสดงได้เฉพาะความเสียหายใหญ่; ถ้าเสียที่นั่น (a) หยุด); ความครอบคลุมที่เพิ่มอย่างเดียวไม่ใช่เหตุผลให้นำไปใช้ (b) และ (c) รอผลของ (a)
  (ทั้งสามข้อได้รับอนุญาตแล้ว); (d) เป็น profile

## 3. วงจร: กระดูกสันหลังของการออกแบบ

0. **เลือกเส้นทางก่อน:** software ตอบได้ทันทีหรือไม่ (การคำนวณตายตัวหนึ่งครั้งที่อ่านได้แม่นตรง ภายใต้เกตของ X9)? ถ้าได้ ก็ตอบและไม่มีช่วงคิด (ชั้น 0)
   มิฉะนั้น model คิดและวงจรด้านล่างทำงาน; ค่าที่ตรวจกับโจทย์แล้วจบทันที (ชั้น 1, X7); คำตอบที่เขียนซึ่งพิสูจน์ว่าเท็จกลับไปช่วงคิด (ชั้น 2, X4)
1. **model เสนอ**: การตั้งต้นเป็นสัญลักษณ์ นิพจน์ที่ `=` อัลกอริทึมมือ โปรแกรม ค่าที่เสนอ คำตอบสุดท้าย
2. **software ตอบ** ด้วยหนึ่งในสามคำตัดสิน แม่นตรงหรือไม่ทำอะไร:
   - **จริง**: steer ค่าตรงที่ model เขียน; ข้อเท็จจริงที่ตรวจแล้วเก็บเป็น anchor (X3); การตรวจซ้ำ anchor ได้ค่าเดิม; ค่าที่เสนอซึ่งตรวจ **กับโจทย์** (ไม่ใช่กับการตั้งต้นของ
     model เอง) software เขียนเป็นคำตอบ (ชั้น 1, X7; การปิดของ G12 ที่ model เขียน คงเป็นแขนสำรอง)
   - **เท็จ**: ถอยกลับพร้อมเหตุผล (G10, G13, D2), บอกความขัดแย้งกับการตั้งต้นพร้อมเหตุผล (X2 ไม่ปิด) หรือคืนคำตอบกลับไปช่วงคิด (X4 ถ้าได้รับอนุญาต)
   - **unknown**: ไม่ทำอะไร นับเข้าความครอบคลุม (M5, X1)
3. **ผลกลับมาใน token ถัดไป** ของช่วงคิด: ค่าที่ steer บรรทัดข้อเท็จจริง การปิด fence ผลการรัน

**ลำดับก่อนหลังเมื่อหลายการกระทำต้องการขั้นเดียวกัน** สิ่งที่ repo ทำ (`stream_detect.Arbiter` อ่าน 2026-11-26): ตัวตรวจอ่านอย่างเดียวไม่เคยทำ; แผน hard หรือ queued
เลื่อนการปิดและปฏิเสธการถอยกลับ; ข้อค้นพบหลายตัวในขั้นเดียวได้การกระทำเดียวตาม `ORDER = ('early_cycle', 'repeat_cycle', 'line_back')` **และตัวตรวจอื่นทั้งหมด
เรียงตามชื่อต่อจากนั้น** (`algorithm_track`, `candidate_check`, `closed_equation`, `sandbox_gate`) ดังนั้นวันนี้ในขั้นเดียวกัน การปิด loop ชนะการถอยกลับ
wrong-path และการปิดเมื่อค่าตรวจแล้ว ตามตัวอักษร; และการปิด loop ของ driver เองข้าม arbiter (S9, 1 กรณีในคำตอบ channel ที่เก็บ) **เสนอ (ใหม่ แถว X6):** (1) ค่าที่
กำลัง steer จบก่อน (เหมือนเดิม); (2) ถอยกลับบนคำตัดสินเท็จแม่นตรง (ข้อเท็จจริงเจาะจงที่สุด: ปิดบนทางที่เท็จจะคงค่าเท็จไว้); (3) การปิดเมื่อค่าตรวจแล้ว (จบบนค่าของ model
เองที่ตรวจแล้ว); (4) ที่ loop close บรรทัดปิดแล้วจึงปิด; (5) การเปิด Sandbox (เกตของมันเป็นการทำนายต้นทุน ไม่ใช่คำตัดสิน); ตัวตรวจอ่านอย่างเดียวไม่ทำ; ในคำตอบ
X4 หลัง box จบ การปิดของ driver ผ่าน arbiter เกต: replay นับการชนในขั้นเดียวกันบนคำตอบที่เก็บก่อนเปลี่ยนใด ๆ; unit test บนการชนที่สร้างขึ้น

**สี่ตัวเลขที่ทุกการแลกเปลี่ยนรายงาน** (แถว X1) ต่อ run และต่อคลาสของคำตอบ พร้อมจำนวนโจทย์และตระกูล:
1. **เสนอ**: model ให้การแลกเปลี่ยนนี้กี่ครั้ง (บรรทัดที่มี `=` การตั้งต้น ค่าที่เสนอ บล็อก คำตอบ)
2. **ตอบได้**: software ตอบจริงหรือเท็จได้กี่ครั้ง ไม่ใช่ unknown (unknown นับตามเหตุ)
3. **ถูก**: คำตอบของ software ถูกหรือไม่ ตรวจซ้ำด้วยตัวประเมินที่แยกจากตัวที่สร้าง แยกตามคำตอบที่จบถูกและผิด
4. **เปลี่ยน**: คำตอบสุดท้ายเปลี่ยนหรือไม่: จาก fork test หรือ run จับคู่เท่านั้น; มิฉะนั้น "ยังไม่วัด" ไม่ใช่ replay

## 4. ช่องว่าง ทำให้ครบ: แถวใหม่ในแผนแม่บท

ทุกแถวระบุเป็นคณิตศาสตร์ พร้อมเกต ขอบเขต และการพกพา แถวที่ไม่มีตัวเลขขอบเขตเป็น **แนวคิด** และไปอยู่ใน backlog (`AGENTS.md`)

| Id | รายการ | ขอบเขตที่มีบันทึก | สถานะ | เกต | การพกพา |
|---|---|---|---|---|---|
| X1 | แผนที่การแลกเปลี่ยนในทุกรายงาน: ทุกกลไกที่ลงมือระบุการแลกเปลี่ยนของมัน; `detect_report` และตัวอ่าน run (T15) พิมพ์สี่ตัวเลขต่อการแลกเปลี่ยนและคลาส | กฎการรายงาน (เหมือน M9) ไม่ต้องมีขอบเขต | เปิด, backlog คู่กับ T15 | ไม่มีรายงานใดที่ไม่มีสี่ตัวเลข; "เปลี่ยน" จาก fork test หรือ run จับคู่เท่านั้น | ฝั่งรายงานเท่านั้น |
| X2 | การตั้งต้นของ model อ่านเป็นเงื่อนไข (การแลกเปลี่ยน a และ d): สมการ การผูกค่า และนิยามที่ model เขียนโจทย์ใหม่ด้วยสัญลักษณ์ของมัน เก็บเป็นเงื่อนไข; บรรทัดยืนยันภายหลังที่เท็จแม่นตรงภายใต้เงื่อนไขเหล่านี้คือความขัดแย้ง บอกพร้อมเหตุผล เก็บเป็นความจำ; ไม่ปิด ไม่เรียก "verified" เมื่อโจทย์ให้สัญลักษณ์ ตรวจการตั้งต้นกับสัญลักษณ์นั้น (ตรวจสำเนา แบบที่ `--question-quote` ทำกับนิพจน์ตายตัว) | **แนวคิด** คำนวณที่นี่: คำตอบ MATH ที่เก็บ 20 จาก 20 (5 โจทย์ ระดับ 5) ลงทะเบียนบรรทัดตั้งต้น; คำตัดสินเท็จ 0; คำตอบผิด 0 จาก 129 มีบรรทัดเท็จแรกที่ `symbolic_check` อ่าน ต้องการข้อความของ model: การนับบนช่วงคิดของ control บน MATH ใน session ถัดไป (ระดับ 1-4) | แนวคิด (การนับเป็นขั้นอ่านผลของ session ถัดไป) | นับก่อน: ต่อคำตอบ บรรทัดตั้งต้นที่ลงทะเบียน กี่บรรทัดเป็นเงื่อนไขของโจทย์เอง ความขัดแย้งที่พบ แต่ละอันอ่านด้วยมือ; สำหรับการกระทำ: คำตัดสินเท็จ 0 บนเฉลยของมนุษย์ (422 ความสัมพันธ์ของ census) และบนกรณีเกือบถูกที่สร้างขึ้น (T8) | จุด 1, force; สัญกรณ์เท่านั้น; ไม่มีสัญญาณเสริม |
| X3 | Anchors: ความจำของความสัมพันธ์ที่ตรวจแล้วซึ่งไม่เปลี่ยน (ค่าที่ตรวจกับโจทย์แล้ว `gcd(a, b) = 1` รากที่แทนกลับ สมการปิดที่ตรวจแล้ว) (1) บรรทัดยืนยันภายหลังที่ขัดกับ anchor แบบแม่นตรงเป็นเท็จ เหตุคือ anchor; (2) ความสัมพันธ์ที่ anchor ไว้ถูกตรวจซ้ำโดยไม่มีอะไรใหม่ เป็นตัวกระตุ้นของ loop ชนิด A: บรรทัดปิดพร้อม anchor แล้วปิด (I6) ขยาย ledger ของ D8 (จำนวนเต็มเท่านั้น) และ L14 | คำนวณที่นี่ loop ที่ model ไม่ออกเอง (ชนิด A ตรวจสมการซ้ำ) บนคำตอบผิด: token-channel 4 คำตอบ / 3 โจทย์ (`dm_div_big-2783`, `-9991`, `dm_mixed_longer-9951`), frozen10 1 / 1 (`dm_div_big-535`), forks 4 / 2 (`dm_mixed_longer-9951`, `stdmath-97b18f58`): **5 โจทย์ 3 ตระกูล** (NVFP4); ที่ `recheck_true` ทำงานใน loop: 3 โจทย์ trade-off: บนคำตอบถูก token-channel 18 / 10, frozen10 25 / 22 ความขัดแย้งกับ anchor: ยังไม่นับ | เปิด | simulation: นับการเชื่อมบน census (ครึ่ง B กันไว้) อ่านทุกครั้งที่ทำงาน; แล้ว fork test กับ I6 ที่จุดเริ่มเหล่านั้น; ทำบนช่วงที่ model ออกเองในคำตอบถูก 0 ครั้งก่อนใช้สด | จุด 1, force; ไม่มีสัญญาณเสริม |
| X4 | ชั้น 2: ตรวจคำตอบแล้วส่งกลับไปช่วงคิด (หมวด 2.4) ทางสำรองเมื่อไม่มีค่าที่ตรวจแล้ว | token-channel 9 คำตอบ / 4 โจทย์, frozen10 2 / 2, L4 session 2 2 / 1: 7 โจทย์ **ทั้งหมดเป็นการคำนวณตายตัว router ตอบก่อน (0 ภายใต้เส้นทางใหม่)**; +3 คำตอบถ้ามีคำตัดสินเรื่องการปัด | ตัดสินอนุญาตแล้ว (2026-11-26); คำถามเรื่องการปัดยังเปิด | simulation ทำบนคำตอบถูก 0 ครั้ง (รวม K4); fork test ตรง box | จุด 1, 5; ต่อจากข้อความที่ตัดและ force |
| X5 | ข้อเท็จจริงเรื่องความครบและการตีความ (การแลกเปลี่ยน g, h, xi): แต่ละรากแทนลงทุกเงื่อนไขและโดเมน; การแยกกรณีที่วางแผนไว้ตรวจว่าครอบคลุมเซตจำกัด; ข้อเท็จจริงของแต่ละทางเลือก ไม่ใช่การเลือก | **แนวคิด** ที่มีบันทึก: 2 โจทย์ของ G1 (หนึ่งอ่านได้สองแบบ ทำได้ 0); ต้องการข้อความของ model (MATH ระดับ 1-4) | แนวคิด, backlog | ข้อเท็จจริงเท็จ 0 บนกรณีที่สร้างขึ้นโดย oracle แยก (T8); ปฏิเสธเมื่ออ่านได้สองแบบ | จุด 1, force |
| X6 | ลำดับก่อนหลังของการกระทำในขั้นเดียว (หมวด 3) และการปิดของ driver ผ่าน arbiter | กฎความถูกต้องสำหรับกลไกที่สร้างแล้ว; ยังไม่นับการชน | เปิด, backlog | replay นับการชนในขั้นเดียวก่อน; unit test | ไม่มี |
| X7 | ชั้น 1: software เขียนเป็นคำตอบสุดท้ายด้วยค่าที่ model ได้และ software ตรวจกับโจทย์และรับรองว่าครบ (หมวด 2.3); รวม `--verified-close` กับตัวกระตุ้นของ G12; คลาส written by software "ค่าของ model ที่ตรวจแล้ว" | 6 โจทย์บนคำตอบผิด **ทั้งหมดเป็นการคำนวณตายตัว router ตอบก่อน**; บนโจทย์ที่ต้องให้เหตุผลไม่มีบันทึก | ตัดสินอนุญาตแล้ว (2026-11-26) | simulation ค่าที่เขียนผิด 0; fork test ชั้น 1 / การปิดของ G12 / ไม่ทำ ที่บรรทัดที่ตรวจแล้ว | จุด 1, 5; force |
| X8 | P2: model เขียนคณิตศาสตร์ในรูปที่ MIP อ่านได้ (หมวด 2c): (a) system line บอกแบบแผน (b) บรรทัดที่มีป้าย (c) bias สัญกรณ์มาตรฐาน (d) LoRA (profile) | ฐานความครอบคลุมคำนวณที่นี่: ตัดสิน 680 จาก 9,731 บรรทัดเชิงสัญลักษณ์ (7.0 %, 5 โจทย์); ผลได้ต้องการข้อความของ model | ตัดสินอนุญาตแล้ว (2026-11-26); (a) เป็นแขนของ pilot ถัดไป | ถูกกลายเป็นผิด 0 เกิน noise เทียบ control จับคู่ ความครอบคลุมอยู่ข้าง ๆ | (a) จุด 1; (b) force; (c) bias; (d) profile |
| X9 | ชั้น 0 router: โจทย์ที่เป็นการคำนวณตายตัวที่อ่านได้แม่นตรง software ตอบทันที ไม่มีช่วงคิด (หมวด 2.2); คลาส written by software "การคำนวณของ software เอง" | ทุกโจทย์การคำนวณตายตัวในบันทึก: คำตอบผิดบน 13 โจทย์ (token-channel 8, frozen10 5); token ที่ใช้กับโจทย์เช่นนี้ในบันทึก 1,781,444 + 905,169 + 540,408 (คำนวณที่นี่) | ตัดสินอนุญาตแล้ว (2026-11-26); ยังไม่สร้าง (ตัวอ่านของ `--exact-answer` วันนี้ทำที่ answer close) | ตัวอ่านสองตัวตรงกัน; ปฏิเสธเมื่ออ่านได้สองแบบ; อ่านรูปที่ขอได้หรือปฏิเสธ; ทดสอบแบบ D19 บนถ้อยคำที่ไม่เคยเห็น อ่านผิด 0; ทุกคำตอบที่เขียนตรวจกับ gold; ผิดหนึ่งข้อหยุด | จุด 1 เท่านั้น; ไม่ต้องส่ง request |
| X10 | software แก้สิ่งที่ model ตั้ง (หมวด 9.2 ข้อ 5): สมการหรือเซตจำกัดที่ model เขียน software แก้หรือไล่นับ แล้ว steer ผลเข้าช่วงคิด (ไม่ใช่คำตอบสุดท้าย) | **แนวคิด** เพดานบน census: 71 จาก 100 คำนวณได้จากโจทย์ 29 หลังสร้างแบบจำลอง; บนข้อความของ model ยังไม่ได้นับ | แนวคิด backlog จนกว่าจะมี pilot | อ่านการตั้งต้นแม่นตรง (ตัวอ่านของ X2) เซตคำตอบครบ (ใบรับรองดีกรี) หรือการไล่นับอยู่ในงบงาน; ค่าผิด 0 บนกรณีที่สร้างขึ้น | จุด 1, force |
| X11 | อัลกอริทึมมือที่ model เริ่ม software ทำให้จบในการใส่ครั้งเดียว (หมวด 9.2 ข้อ 4) | 316,953 token หลังจุด `execute` 111 จุดบน 38 คำตอบของ token-channel (replay ของ G8) **ทั้งหมดเป็นการคำนวณตายตัว router ตอบก่อน**; บนโจทย์ที่ต้องให้เหตุผลไม่มีบันทึก | แนวคิดจนกว่าจะมี pilot | เกตของ G5; ตรวจการใส่ซ้ำ; `execute` อ่านผิด 2 จาก 111 วันนี้ | จุด 1, force |

## 5. สิ่งที่เลื่อนลง

ไม่มีอะไรถูกยกเลิก แถวเหล่านี้ไม่รับใช้การแลกเปลี่ยนใดที่มีตัวเลขขอบเขตภายใต้กรอบนี้ และอยู่ใน backlog พร้อมเหตุผล:

- **ขยายตัวอ่าน `=` เลขคณิต:** D9 (`=` ติด, 18 ตำแหน่ง, คำตอบผิดที่เข้าถึง 0), D12 (lexer), D17 (ตรวจที่ท้ายตัวเลข), M4 (ค่าที่รู้ล่วงหน้า), การทดลอง force เทียบ bias ของ S4,
  S12 ข้อ 2 เหตุผล: ค่าของการแลกเปลี่ยน (i) ผิด 0 และ 92.3 % เป็นตัวเลือกแรกของ model อยู่แล้ว; T13 ให้ "ตัวตรวจ stream ทำเร็วขึ้น" และ G6 0 โจทย์ D12 ยังเป็นเครื่องมือของ
  census M5 เมื่อจะรัน census นั้น
- **สัญญาณของ engine ที่ยังไม่มีกลไกใช้:** S15 (sampler chain), S16 (drafter), S17 (router, MoE เท่านั้น) S14 (`tokprob`) คงอยู่: L12 และ D11 บันทึกจากมัน
- **S5 / S13 (ย้อน slot):** เป็นเรื่องต้นทุน; การถอยกลับที่มันจะเร่งเกิด 2 ครั้งใน 144 คำตอบ
- **L1 (เกตของ decide layer), L8 (run ของ cover cap), L7 (ปิดเร็วเกิน):** ไม่มีตัวเลขขอบเขตในบันทึก
- **D6 (`--unified-detect`), D18 (shadow mode):** เครื่องมือนับอย่างเดียว มีประโยชน์เมื่อ X1 ระบุว่าแต่ละตัวนับอะไร
- **I3 (การประมาณเป็นช่วง):** `--approx-put` เข้าถึง 1 โจทย์
- **(f) เป็นตัวกระตุ้น:** ไม่มีแถวใหม่ (หมวด 1, f)
- **แถวทางสำรอง** (I1, I2, I4, I6, L3, L4, L6, G12): อยู่หลัง router และชั้น 1 ขอบเขตในบันทึกตกเป็น 0 (หมวด 9.1)

รายการด้านความปลอดภัยอยู่ที่เดิม: I9 (ตัวประเมินสองตัว), C6-C8, T19 (ค่าคงที่) เฝ้าตัวเลข "ถูก" ของทุกการแลกเปลี่ยน

## 6. "Next up" ที่เสนอ

ถูกแทนด้วยคำตัดสิน 2026-11-26: รายการที่แก้แล้วอยู่ในหมวด 9.3

## 7. สิ่งที่ยังต้องการคำตัดสินของผู้พัฒนา

1. ชั้น 2 (X4): ทศนิยมที่ปัดถูกหรือส่วนจำนวนเต็ม เมื่อโจทย์ขอค่าแม่นตรง นับว่า "ไม่ใช่ค่าที่ตรวจแล้ว" หรือไม่
2. X6: ลำดับก่อนหลังที่เสนอ (ถอยกลับบนเท็จแม่นตรง ก่อนชั้น 1 ก่อนการปิด loop)
3. X2: ความขัดแย้งกับการตั้งต้นของ model เองถอยกลับได้ (แบบเงียบของ G10) หรือบอกได้เท่านั้น (บรรทัดของ G13)?
4. X10: คำตอบที่ software แก้จากการตั้งต้นของ model แล้ว steer เข้าช่วงคิด (ค่าที่คำนวณจากการตั้งต้นของ model เอง ไม่ได้ตรวจกับโจทย์) อยู่ในกฎ "การตรวจกับ
   การตั้งต้นของ model ไม่ใช่การตรวจกับโจทย์" ตราบที่ไม่เคยเขียนเป็นคำตอบหรือไม่?

ตัดสินแล้ว 2026-11-26 จึงไม่อยู่ที่นี่อีก: ตรวจคำตอบแล้วกลับ (X4), software เขียนค่าของ model ที่ตรวจแล้ว (X7), router (X9), แบบแผนการเขียนและบรรทัดที่มีป้าย (X8)

## 8. สิ่งที่ตรวจแล้ว และอย่างไร

**อ่านในโค้ดโดย agent นี้** (2026-11-26, tip `49df10e`): `symbolic_check.SymbolicReader` (การผูกค่า ฟังก์ชัน สมการ `context`) และผู้ใช้สดตัวเดียว
`sandbox_gate.SandboxGate`; `closed_equation.Ledger` (จำนวนเต็มเท่านั้น); `stream_detect.Arbiter` และ `ORDER` (เฉพาะตัวตรวจ loop); ชื่อข้อค้นพบ `closed_equation`,
`algorithm_track`, `candidate_check` ใน `stream_readers.py`; `candidate_check.check`, `stated`, `_unique`, `WRONG_PATH_SENTENCE`; `algorithm_track.Tracker` และสาม
อัลกอริทึม; `loop_onset.RecheckTrue`; `question_quote.copy_differs`; `letters.letter_case`; `repeating_decimal.notations`; `signal_detect.DigitProb`;
`mip_planner.closing_line`; `unified_detect.CandidateAnswerTracker`; flag ของ `tir4b.py` (ข้อความ help ของ `--answer-close`, `--answer-rewind`, `--verified-close`,
`--suppress-recheck`, `--verify-gate`, `--question-quote`, `--letter-count`, `--relation-put`, `--candidate-close`, ...) และ `Rollout.rewind_answer`,
`Rollout.close_answer`, `ANSWER_CLOSE`

**รันโดย agent นี้ (คำนวณที่นี่):** loop census แยกตามชนิดบนคำตอบผิดและถูก (loop ที่ model ไม่ออกเอง); `SymbolicReader` บนช่วงคิดของคำตอบ MATH 20 คำตอบที่เก็บ (จำนวนบรรทัดที่มีสัญลักษณ์และบรรทัดที่ตัดสินจากตัวนับของมันเอง);
ชื่อตัวตรวจใน `results/wrong-answers/2026-11-25.json`

**นำมาจากเอกสาร ไม่ได้รันซ้ำ:** ตัวเลขทุกตัวจาก `results/wrong-answers/2026-11-25.md` (คลาสของ T13 และตารางกลไก), `results/token-channel/candidate-reach.txt`,
`results/coverage/2026-11-26-math-question-ceiling.md`, รายงาน session 2, แถวของแผนแม่บท (92.3 % ของ S3, ค่าที่ใส่ 25,749 ของ I9, แผน 116 ของ tracker, replay ของ G8)
และตารางของการศึกษา loop

**ยังไม่ได้ตรวจ:** ว่า flag `--verified-candidate-close`, `--wrong-path`, `--sandbox-open` ทำงานตามที่ออกแบบ (เทสต์ของ agent อื่น ไม่ได้รันที่นี่); การแยก K1-K6 อ่านจาก
ข้อความของรายงาน T13 ไม่ได้อ่านจาก records; "บรรทัดตั้งต้นที่ลงทะเบียน" นับทุกสมการที่ตัวอ่านลงทะเบียน รวมสมการระหว่างทาง จึงเป็นขอบบนของบรรทัดตั้งต้น

## 9. สิ่งที่กฎที่เปลี่ยนไปเปิดให้ทำได้ (คำตัดสินของผู้พัฒนา 2026-11-26)

`AGENTS.md` ที่ `adf6037`: "What software can do at once, software does; who writes the answer is no longer a restriction" ถอนข้อจำกัด "ไม่มีอะไรเขียน
คำตอบสุดท้ายแทน model", "ไม่ steer ในคำตอบสุดท้าย" และข้อห้าม `--exact-answer`; "The model may be led to write its mathematics in a form MIP reads" อนุญาต
บรรทัดแบบแผน บรรทัดที่มีป้าย และ bias ไปหาสัญกรณ์มาตรฐาน คงไว้และผู้พัฒนายืนยัน: ผลเป็นของระบบ (model + MIP); คลาสเป็นเครื่องวินิจฉัย; software เขียนเฉพาะบนการอ่าน
แม่นตรงหรือการตรวจแม่นตรง **ไม่ได้ถอน:** บล็อกที่บังคับเปิด **พร้อมประโยค** ยังเป็น hint (คำตัดสิน 2026-11-25 "ยังคงอยู่" ใน `AGENTS.md`); "ไม่แทรกโน้ต" แก้เฉพาะ
บรรทัด wrong-path (G13) และบรรทัดที่มีป้าย

**ข้อค้นพบที่จัดลำดับทุกอย่างด้านล่าง** คำตอบผิดทุกข้อที่มีบันทึกซึ่งกลไกฝั่ง model เข้าถึง อยู่บนโจทย์ที่เป็นการคำนวณตายตัว (token-channel 16 จาก 25 โจทย์; frozen10
48 จาก 48; p24 5 จาก 5; forks 7 จาก 11) ซึ่งตอนนี้ router ตอบก่อนการคิดใด ๆ บันทึกของโจทย์ที่ต้องให้เหตุผลมีเพียง 20 คำตอบบนโจทย์ MATH ระดับ 5 จำนวน 5 ข้อ ดังนั้น
ภายใต้เส้นทางใหม่ ตัวเลขขอบเขตเกือบทั้งหมดที่มีบันทึกย้ายไปที่ router และกลไกสำหรับการให้เหตุผลของ model เอง **ไม่มีขอบเขตในบันทึก** จนกว่า pilot MATH ของ session
ถัดไปจะให้ช่วงคิดของ 4B บนโจทย์เช่นนั้น

### 9.1 ทุกแถวของแผนแม่บท เทียบกับกฎที่ถอน

แถวที่ถูกกำหนดโดยกฎที่ถอน และสิ่งที่เปลี่ยน:

| แถว | ถูกกำหนดโดย | การเปลี่ยน |
|---|---|---|
| I1 รูป | "loop ชนิดเลือกรูปไม่มีการจัดการตั้งแต่ถอน `--exact-answer`" | **ย้ายเป็นทางสำรอง** บนการคำนวณตายตัว router เขียนรูป; บนค่าที่ตรวจแล้ว ชั้น 1 เขียน (9.2 ข้อ 3); I1 คงไว้สำหรับค่าที่ model เขียนเองโดยไม่ได้ตรวจ 8 โจทย์ในบันทึกเป็นการคำนวณตายตัวทั้งหมด |
| I2 ทศนิยมซ้ำ | steer ในช่วงคิดเท่านั้น model เขียน box | **ย้ายเป็นทางสำรอง** ด้วยเหตุเดียวกัน (3 โจทย์ในบันทึก ทั้งหมดตายตัว); คงไว้สำหรับค่าซ้ำที่ model ได้จากการให้เหตุผล |
| I4 cue ของ answer close | software เขียนคำตอบไม่ได้ | **ย้ายเป็นทางสำรอง** (ข้าง ๆ ชั้น 2): เฉพาะที่ไม่มีอะไรตรวจแล้ว |
| I5 หน้า inject | เอกสาร | **ง่ายขึ้น:** บันทึก `--exact-answer` เป็นตัวอ่านของ router, `--verified-close` เป็นชั้น 1 |
| I6 บรรทัดปิด | "model เขียนคำตอบสุดท้ายเอง" (คลาส guided) | **ย้ายเป็นทางสำรอง:** ในบันทึกทำเฉพาะบนการคำนวณตายตัว (49 จาก 49 การปิดของ frozen10) ซึ่ง router ตอบ; คงไว้สำหรับกรณีที่ router ปฏิเสธ fork test (T11) ลดลำดับ |
| I7 คลาส | คลาสเป็นข้อจำกัด | **เปลี่ยน:** เป็นเครื่องวินิจฉัย; "written by software" แยกเป็น "ค่าของ model ที่ตรวจแล้ว" และ "การคำนวณของ software เอง" และทุกคำตอบมีเส้นทางกำกับ |
| L3 ปิดเมื่อค่าตรวจแล้ว model ตอบ | model ต้องเขียนคำตอบ | **แทนที่** ด้วย X7 (ชั้น 1: software เขียนค่าที่ตรวจแล้ว); 4 โจทย์ในบันทึก ทั้งหมดตายตัว |
| L4 สงสัยว่าโจทย์อ่านอย่างไร เขียนค่าแล้ว | model ต้องเขียนคำตอบ | **ง่ายขึ้น:** บนการคำนวณตายตัวไปทาง router; บนโจทย์ที่ต้องให้เหตุผลไม่เปลี่ยน (steer ถ้อยคำของโจทย์เอง) |
| L6 P13 loop 60-70k token ที่ค่าปิดถูก | ไม่มีทางจบด้วยค่า | **แทนที่** ด้วยชั้น 1 (เมื่อค่าตรวจแล้ว) และ router (การคำนวณตายตัว) |
| G12 ปิดเมื่อค่าที่เสนอตรวจแล้ว | model ต้องเขียนคำตอบ | **รวมเข้า X7:** ตัวกระตุ้นเดิม software เขียนค่า; การปิดของ G12 (model เขียน) คงเป็นแขนหนึ่งของ fork test |
| T1 การนำ `--verified-close` มาใช้ | "การนำมาใช้เป็นของผู้พัฒนา" คลาส written by software เป็นข้อจำกัด | **เปิด:** นำมาใช้เป็นส่วนของ X7; ผลได้ 3 ของ frozen10 เป็นการเปลี่ยนรูป (T14) เกตของมันจึงเป็น exact scorer ไม่ใช่ rule |
| T3 / T17 ชุด frozen ถัดไป | ชุดการคำนวณตายตัววัด model | **เปลี่ยน:** ชุดรายงานสัดส่วนของแต่ละเส้นทาง; ชุดการคำนวณตายตัวตอนนี้วัดตัวอ่านของ router; ชุด frozen ถัดไปต้องมีโจทย์ที่ต้องให้เหตุผล |
| T5 run เต็มของ round 10 | แขนนิยามก่อนมี router | **ต้องระบุใหม่** ก่อนการอนุมัติใด ๆ: แต่ละแขนมีหรือไม่มี router |
| T6 config ที่ดีที่สุดเทียบ plain บน bf16 | config ที่ดีที่สุดไม่มี router | **ต้องระบุใหม่:** router ตอบการคำนวณตายตัวของทั้งสอง build เหมือนกัน; การวัด bf16 มีความหมายบนโจทย์ที่ต้องให้เหตุผล |
| T10 preflight | — | **ขยาย:** flag ของ router เดี่ยวและใน stack |
| T11 คลัง fork | สร้างจาก loop close ของ `div_big` | **จัดลำดับใหม่:** prefix บนการคำนวณตายตัวเป็นการทดสอบทางสำรอง; แถวแรกของคลังมาจาก pilot MATH |
| T12 power | control เกือบถูกหมดบนแถวตายตัว | **เปลี่ยน:** คำนวณ power ต่อเส้นทาง; เส้นทางของ router ไม่มี model อยู่ |
| T13 คลาสคำตอบผิด | — | **ขยาย:** คลาสใหม่ "written by software ผิด" (หยุด); ทุกคำตอบผิดมีเส้นทางกำกับ |
| T14 ตัวให้คะแนน | rule อ่านรูปของ model ผิด | **ง่ายขึ้นบนเส้นทางของ router** (software เลือกรูปที่โจทย์ขอ); convention ยังสำคัญสำหรับคำตอบของ model เอง |
| T15 ตัวอ่าน run | — | **ขยาย:** สัดส่วนเส้นทาง ต้นทุนต่อเส้นทาง ตัวอย่างตรวจสอบ (9.3) |
| M4 ค่าที่รู้ล่วงหน้า | steer อย่างเดียว ไม่ตอบ | **รวมกับ router:** รูปแบบคำถามย่อย (9.2 ข้อ 1) |
| M8 ขีดจำกัด | "software คำนวณ model ให้เหตุผล" เป็นเพดาน | **ย้าย:** ขั้นสร้างแบบจำลองยังเป็นของ model; หลังจากนั้น software แก้สิ่งที่ model ตั้งได้ (ข้อ 5) |
| S6 / G5 tracker, ตัวทำอัลกอริทึม | steer ทีละตัวเลข | **ง่ายขึ้น:** software ทำอัลกอริทึมมือให้จบในการใส่ครั้งเดียวได้ (ข้อ 4) |
| G6 ตัวไล่นับ | "ค่าของ software ใช้ตรวจค่าของ model เท่านั้น" (ตัดสิน 2026-11-25 เพราะเสี่ยงอ่านคำผิด) | **เข้าร่วม router ได้** ภายใต้เกตของ router; เหตุผลของคำตัดสิน 2026-11-25 (อ่านผิด) ยังอยู่ จึงต้องการการอ่านสองแบบที่ตรงกันและการทดสอบแบบ D19; ขอบเขตในบันทึก 0 (ตัวอ่านอ่านได้ 0 จาก 25) |
| C6, C8, I9 (สองความหมาย ตัวประเมินสองตัว) | — | **การออกแบบไม่เปลี่ยน แต่สำคัญขึ้น:** เป็นเกตของ router ต่อคำตอบผิดที่เขียนอย่างมั่นใจ |

แถวที่ **ไม่ได้** ถูกกำหนดโดยกฎที่ถอน ไม่เปลี่ยน พร้อมเหตุผล:
- **channel และ engine (S0-S5, S7-S17):** พา token; ใครเขียนคำตอบไม่เปลี่ยนมัน S5 (ย้อน slot) ยังมีต้นทุนหนึ่ง request ต่อการถอยกลับ
- **การตรวจจับ (D1-D13, D17, D18) และการถอยกลับ (D2, D8):** ทำในช่วงคิด เกตเป็นการตรวจแม่นตรง "ไม่ใส่รูปเชิงสัญลักษณ์" ของ D3 และ D13 อาศัยการวัด (ต่างกัน 207) ไม่ใช่กฎที่ถอน
- **I3, I8, I9:** ช่วง ค่าที่บันทึกความจำเป็น ตัวประเมินที่สอง: ไม่เกี่ยวกับผู้เขียนคำตอบ
- **Loop (L1, L2, L5, L7, L8, L10-L17):** การตรวจจับ loop และชนิดของมันไม่เปลี่ยน; บนการคำนวณตายตัว router ทำให้ loop ส่วนใหญ่เหล่านี้ไม่เกิด **L9** (settle line) ถูกยกเลิก
  จากการวัดด้วย (7 จาก 49 loop) จึงยังยกเลิก **L18** (nudge) ยังต้องการคำตัดสิน; bias สัญกรณ์ที่อนุญาตแล้วเป็นแบบอย่างของ bias บน token ที่ไม่ใช่ค่า ไม่ใช่คำตัดสินเรื่อง nudge
- **ความครอบคลุม (M1-M3, M5-M7, M9):** ไม่เปลี่ยน; สำคัญขึ้น เพราะ router และข้อ 5 ต้องการตัวอ่าน
- **backend (C1-C5, C7):** ไม่เปลี่ยน
- **Sandbox (G1, G2, G3, G4, G7-G11, G13):** G2 และ G4 อาศัยคำตัดสินเรื่องบล็อกที่บังคับ ซึ่ง **ยังคงอยู่**; G1 และ G10 เป็นการตรวจ; G9 ได้แขนบรรทัดแบบแผน (P2 ตัดสินแล้ว);
  G13 อาศัยการแก้กฎของตัวเอง
- **การทดสอบ (T2, T4, T7, T8, T9, T16, T18, T19):** งานดูแลและเกต ไม่เกี่ยวกับผู้เขียน

### 9.2 การยกระดับ แต่ละข้อมีขอบเขตหรือระบุว่าเป็นแนวคิด

1. **router ที่จุดเริ่ม** (แถว X9 หมวด 2.2): ขอบเขตคือทุกโจทย์การคำนวณตายตัวในบันทึก; คำตอบผิด 13 โจทย์ (token-channel 8, frozen10 5); token ในบันทึก 1,781,444
   (token-channel 100 คำตอบ), 905,169 (frozen10 96), 540,408 (p24 30) คำนวณที่นี่ **รูปแบบคำถามย่อยในช่วงคิด** (เมื่อบรรทัดของช่วงคิดระบุการคำนวณย่อยตายตัวหนึ่งครั้ง
   software เขียนค่าทันทีแล้ว model คิดต่อ): **แนวคิด** บันทึกที่ใกล้ที่สุด: ค่าที่ steer 25,749 ค่า 92.3 % เป็นตัวเลือกแรกของ model อยู่แล้ว (S3) ตัวค่าเองจึงไม่ค่อยเป็นผลได้;
   token ที่ model ใช้ทำการคำนวณย่อยก่อน `=` ยังไม่ได้นับที่ใดเลย
2. **แถวทางสำรองหดลง** (9.1): I1, I2, I4, I6, L3, L4, L6, G12 ย้ายไปอยู่หลัง router และชั้น 1 ขอบเขตในบันทึกตกเป็น 0 ภายใต้เส้นทางใหม่ (ทั้งหมดบนการคำนวณตายตัว)
   ยังคงสร้างไว้สำหรับโจทย์ที่ต้องให้เหตุผล
3. **software แสดงค่าที่ตรวจแล้วในรูปมาตรฐานแม่นตรง** (ในรูปที่โจทย์ขอ มิฉะนั้นเศษส่วนต่ำสุดหรือจำนวนเต็ม) แทนการสะกดของ model: จะลบชนิดการให้คะแนน K4 (frozen10
   4 คำตอบ / 3 โจทย์) และชนิดรูป K1-K2 (token-channel 7 / 3) ในบันทึกทั้งหมดเป็นการคำนวณตายตัว router ทำก่อน; บนโจทย์ที่ต้องให้เหตุผล: **แนวคิด** ความเสี่ยง: รูปมาตรฐาน
   ที่โจทย์ไม่ได้ขอ (T14 อ่าน; เกตคือถูกกลายเป็นผิด 0 ตาม exact scorer)
4. **อัลกอริทึมมือที่ model เริ่ม software ทำให้จบในการใส่ครั้งเดียว** (ผลลัพธ์หรือ trace) ไม่ใช่ทีละตัวเลข ในบันทึก (replay ของ G8, token-channel, 4B NVFP4 W4A8 ·
   llama.cpp+MIP · PC layer): จุด `execute` 111 จุดบน 38 คำตอบ **ใช้ไป 316,953 token (13.1 % ของ token) หลังจุดนั้น** กับอัลกอริทึมนั้น (หารยาว 82 trial division 29);
   คำตอบผิดของ L5/G5 6 โจทย์ คำตอบเหล่านี้ทั้งหมดเป็นการคำนวณตายตัว ภายใต้เส้นทางใหม่ขอบเขตจึงเป็น 0; บนโจทย์ที่ต้องให้เหตุผล: **แนวคิด** (ต้องการช่วงคิดของ pilot)
   เกต: อ่านอัลกอริทึมเฉพาะเมื่อบรรทัดระบุตัวเลขของมันเอง (เกตของ G5); ตัวเลขที่ใส่ตรวจซ้ำ; การอ่านผิดของ `execute` วันนี้ 2 จาก 111
5. **software แก้สิ่งที่ model ตั้ง** (แถว X10): เมื่ออ่านบรรทัดตั้งต้นของ model เป็นสมการเชิงสัญลักษณ์หรือเซตจำกัดได้ software คำนวณเซตคำตอบหรือการไล่นับ แล้ว steer
   เข้าช่วงคิด (ค่าที่คำนวณจากสิ่งที่ model เขียน; ไม่ใช่คำตอบสุดท้าย เพราะการตั้งต้นเป็นของ model; คำตอบผ่านชั้น 1 ได้ต่อเมื่อตรวจกับโจทย์แล้วเท่านั้น) เพดาน (census
   นับโจทย์ ไม่ใช่คำตอบ): formula 28, solve 21, enumerate 22 จาก 100 คำนวณได้จากโจทย์ และ 29 ข้อที่ต้องสร้างแบบจำลองเป็นโปรแกรมบรรทัดเดียวเมื่อสร้างแบบจำลองแล้ว
   (มัธยฐาน) บนข้อความของ model: คำตอบ MATH ที่เก็บ 20 คำตอบลงทะเบียนสมการ (คำนวณที่นี่) แต่กี่อันเป็นการตั้งต้นที่แก้ได้ยังไม่ได้นับ **แนวคิดจนกว่าจะมี pilot**
   `SymbolicReader` คำนวณเซตคำตอบของสมการตัวแปรเดียวได้อยู่แล้ว (`solutions`, `MAX_SOLVE_DEGREE` 40)
6. **ออกก่อน** (แถว X7 ชั้น 1): ตอบทันทีที่ค่าที่เสนอตรวจกับโจทย์และรับรองว่าครบ ในบันทึก 6 โจทย์ ทั้งหมดตายตัว (router ทำก่อน); บนโจทย์ที่ต้องให้เหตุผล **แนวคิด**
7. **การวัด** หัวข้อหลักของทุก run: คำตอบถูกของระบบ **และ** ต้นทุน (token และวินาทีต่อคำตอบ) เทียบ control **ต่อเส้นทาง** (ตอบทันที; ตรวจแล้วเขียน; ของ model เอง โดยมี
   guided อยู่ภายใน) พร้อมสัดส่วนของแต่ละเส้นทางในทุกชุด; ไม่มีตัวเลขรวมข้ามเส้นทางโดยไม่มีการแยกอยู่ข้าง ๆ ชุดทดสอบผสม (การคำนวณตายตัวและโจทย์ที่ต้องให้เหตุผล) ระบุ
   ส่วนผสม **เกตของ PC layer** ควรอ่านว่า: "ระบบ (model + MIP) ได้คำตอบถูกมากกว่า control เกินระดับ noise (sign test ด้านเดียว p < 0.05 ทั้งตาม rule และ API reader)
   ต้นทุนต่อคำตอบอยู่ข้าง ๆ และผลระบุใหม่เมื่อเอาเส้นทางของ router ออก"; ผลได้ที่อยู่บนเส้นทางของ router อย่างเดียววัดตัวอ่าน และรายงานเช่นนั้น
8. **กฎหยุดที่อิสระใหม่ต้องการ:** (a) คำตอบผิดที่ software เขียนหนึ่งข้อหยุดเส้นทางนั้นจนกว่าจะอ่านและแก้ (กฎที่คงไว้ใน `AGENTS.md`); (b) ความแม่นของ router บนถ้อยคำที่
   ไม่ได้ใช้เขียน (วิธีของ D19 รายการกำหนดก่อนรัน): อ่านผิด 0 รายงานต่อตระกูล; (c) ตรวจสอบทุกรอบ: ทุกคำตอบที่เขียนตรวจกับ gold ด้วย exact scorer และอ่านด้วยมือ ทั้งหมดถ้า
   ไม่เกิน 20 ต่อเส้นทาง และสุ่มด้วย seed 20 ข้อถ้าเกิน (กำหนดก่อนเห็นข้อมูล; เหตุผลด้านต้นทุน: อ่านประมาณหนึ่งชั่วโมงต่อรอบ); (d) คำตอบของ router ที่ตัวประเมินที่สองอ่าน
   สัญกรณ์ไม่ได้ ไม่เขียน (กฎ strict ของ I9)
9. **รายการที่ต้องทบทวน:** `--exact-answer` (ตัวเลข D19 ข้างบน) กลายเป็นตัวอ่านของ router ตอบก่อนช่วงคิดแทนที่จะตอบที่ answer close; `--verified-close` นำมาใช้ใน X7 (T1);
   source note ` (exact)` ยังอยู่นอก: กฎค่าเปล่าอาศัยการวัด (มันทำให้ 4B ตรวจซ้ำ) ไม่ใช่กฎที่ถอน; บรรทัด "single number" ของ prompt ที่ถูกอ้างใน loop เรื่องรูปของ `div_big`
   (T13) ไม่ไปถึงแถวเหล่านั้นอีกเมื่อมันไปทาง router

### 9.3 "Next up" ที่แก้แล้ว (ไม่เกินห้า; แทนหมวด 6)

1. **router (X9) สร้างและผ่านเกตบน PC ไม่ใช้ model:** กำหนดรายการถ้อยคำก่อน (วิธี D19) ตัวอ่านสองตัวตรงกัน อ่านรูปที่ขอได้หรือปฏิเสธ replay ทุกโจทย์ที่เก็บ (การอ่านและค่าเทียบ gold)
   ขอบเขต: 13 โจทย์ที่มีคำตอบผิดในบันทึก; ประมาณ 3.2 ล้าน token ที่ใช้กับการคำนวณตายตัวในบันทึก
2. **session Colab ถัดไปแบบเป็นขั้น:** smoke สั้นของ router บนแถวตายตัว (เขียนคำตอบทันที ไม่มีช่วงคิด); pilot G9 บน MATH ระดับ 1-4 พร้อม control, tool, fence และบรรทัดแบบแผน
   (P2 a ตัดสินแล้ว); บันทึกแรกของช่วงคิดของ 4B บนโจทย์ที่ต้องให้เหตุผล ไม่อยู่ใน session นี้: fork test ของ G12 / G13 บน prefix `div_big` และการรัน stage 2 ใหม่บนแถว
   `div_big` (การคำนวณตายตัวที่ router ตอบแล้ว) เก็บไว้เป็นการทดสอบทางสำรองภายหลัง
3. **อ่าน pilot บน PC:** ตัวเลขขอบเขตของ X2 (การตั้งต้น), X10 (การตั้งต้นที่ software แก้ได้), X3 (anchors), X5 (ความครบ), ข้อ 4 (อัลกอริทึมมือ), ความแม่นของ G8 และเกตของ P2
   (ความครอบคลุมคู่กับถูกกลายเป็นผิดเทียบ control)
4. **การวัดและกฎหยุด** (T15 ขยาย, 9.2 ข้อ 7-8): เส้นทาง ต้นทุนต่อเส้นทาง การตรวจสอบคำตอบที่เขียน: ต้องมีก่อนรายงานผลแรกของระบบ
5. **ชุดทดสอบผสม** (M5, T12, T17) ระบุส่วนผสม ขนาดตามอัตราของ pilot
