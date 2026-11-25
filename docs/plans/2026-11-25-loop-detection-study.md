# Loop detection study: where a loop starts, how late each detector sees it, and the model leaving by itself (2026-11-25)

The developer's request: "Consider every loop we have met, and find how to detect each as early as possible, to save the tokens that
should not be spent, and make it usable in practice." Master plan section L (L11-L17). Thai mirror below
([ภาษาไทย](#การศึกษาการตรวจจับ-loop-ภาษาไทย)).

**Bottom line.** On stored answers, a loop can be marked tens of tokens after it starts, but not acted on there. Most of what the earliest
signals mark the model leaves by itself, and most of those answers finish right. On the held-out half, a stretch with no new fact
whose line was written a third time was left by the model 688 of 724 times on Colab L4 and 914 of 963 on the PC layer. Today's
`--early-cycle` fires 800-2,000 tokens after the onset, and it never fired on a stretch the model left (both builds, both halves). So
**an earlier act can only come from the kind's own exact statement**, not from a sooner repeat count: a known algorithm past its end, a
repetend already complete, a verified equation that is the question's own value. Each of those needs a fork test before it is a
mechanism. Tokens after onset in loops the model did not leave: 7-11 % of the tokens per build (an upper bound of any saving, not a
gain).

## 1. Sources (never pooled; distinct questions and families named)

| Source | Answers | Questions / families | Build label | Where the records are |
|---|---|---|---|---|
| token-channel dev1, dev2, miss1, arms a and b | 144 | 25 q / 6 fam | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer | repo |
| frozen10 a/a2/a3 + p24 a/b/c | 96 + 30 = 126 | 53 q / 4 fam | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | `C:\Users\top00\mip-work\keep-2026-11-25` (not in the repo) |
| stage-3 forks (3b, 3c; base and treat) | 92 | 11 q / 5 fam | mixed: prefix PC layer, continuation 4B NVFP4 W4A8 · llama.cpp · Colab L4; only loops after the fork point are counted | keep folder |
| arithmetic-mode pc4-base, pc9-handoff | 320 | 160 q / 4 fam | 4B bf16 GGUF · llama.cpp · 5060 Ti, no thinking, greedy, 4,096-token cap | repo (text only; ids re-encoded by `scripts/pc/bpe_encode.py`, exact on stored ids) |

Every source is arithmetic (DeepMind modules, plus 2 `stdmath` rows): each question is one fixed computation. This bed shows loops
in that kind of answer only (`AGENTS.md`, "the test bed must be able to show the claim"). Round 9's own records are not on this PC.

**Split.** Fixed before any reading: sha256(question id + `|loop-detection-study-2026-11-25`), first byte even = half A (development),
odd = half B (held out); a fork counts as its original question. Disclosure: before the split was applied, a debugging print showed
the episodes of 5 answers. One is in A (`dm_div_big-5070`, from which the trial-division and run-merge rules were fixed). Four are in
B (`dm_mul_div_longer-1505`, `dm_div_big-9977`, `dm_mixed_longer-9937`, `dm_swr_p_sequence-2773`); no rule was changed from them.

## 2. Where a loop starts, stated from structure (`tools/igc/loop_onset.py`)

A window is the thinking, or the answer after `</think>`. A line's **facts** are its numbers of two or more digits and, for every
clause with a relation sign (`=`, `\approx`, `\equiv`, `<`, `>`, `\neq`, `equals`), the ordered tuple of its numbers. A line **adds a
new fact** when one of its facts was not in the window before (the question's facts seed the thinking).

- **Relation onset (L2):** the first line of the stretch, a maximal run of lines with no new fact, that ends at the loop's end.
- **Surface onset:** the first token of the first rewrite of a line inside that stretch. A line is compared when it has 12 characters
  or more after markup and spaces are removed.
- **A loop:** a stretch in which some line is written a third time (k >= 2 rewrites). Also counted: a token run inside one line (a
  back-to-back cycle, period <= 32, 4 rounds, 32 tokens), and a known algorithm past its end (a long division whose partial dividend
  comes back past the dividend's digits; a trial division of N by d with d*d > N).
- **How it ended:** a close, named with the driver check that found it first in replay; or the model left it (a line with a new fact,
  its own `</think>`, the end of its answer); or the answer ran out (`length`, `stuck`).
- **Kind:** the decide layer's classes A-F, read at the loop's end (`loop_class.classify`), plus **G**, a long division written in the
  final answer.

**Should have caught** = a loop the model did not leave by itself: a close ended it, or the answer ran out. A loop the model left is
not a miss; a fire on it is the cost side.

### Constants and their sources

| Constant | Value | Source |
|---|---|---|
| rewrites that make a loop (`REWRITES`) | 2 | from the statement: one rewrite is a check; a check of the check with nothing new between adds nothing. The self-exit curve reads k = 1-16, so its cost is shown |
| line length compared (`UNIT_MIN`) | 12 characters | fixed before data (`p13_tokens.py`'s 12; line_back's 12-token line); not derived |
| numbers counted as facts | two digits or more | fixed before data (a single digit is a list or step marker as often as a value); not derived |
| token run (`RUN_PERIOD`, `RUN_ROUNDS_MIN`, `RUN_TOKENS_MIN`) | 32, 4, 32 | fixed before data; not derived |
| run merge gap | 64 tokens | fixed before data (2 x `RUN_TOKENS_MIN`); not derived |
| `token_run` detector rounds (`RUN_ROUNDS`) | 8 | fixed before data (the repeat check's own count past 512 tokens) |
| trial division divisors | 3, increasing | `algorithm_track.TRIAL_MIN`, unchanged |
| `copy_run` fire (`COPY_FIRE`) | 512 tokens | fixed before data (the existing long-cycle boundary: `external_score`'s 512, `EARLY_SPAN` 500); the curve reads 64-4,096 |
| copy context orders (`COPY_ORDERS`) | 32, 16, 8, 4 | cost: four table looks a token |
| copy runs kept (`COPY_KEEP`), rate window | 64, 256 | record size only; never a cut |
| census repeat-check step (`REPEAT_EVERY`) | 64 tokens | cost: the check costs 1.0 ms a token read every 16 (measured below); its first fire is late by 64 tokens at most |
| census shape / cover step | 256 tokens | cost |

## 3. The census (loops, by kind; held-out half B in its own line)

Loops by kind, thinking + answer, with the questions and families behind them:

| Kind | Colab L4, A | Colab L4, B | PC layer, A | PC layer, B | forks A / B |
|---|---|---|---|---|---|
| A equation re-checked | 355 (25 q / 4 fam) | 301 (21 q / 4 fam) | 292 (12 q / 5 fam) | 352 (10 q / 6 fam) | 83 / 16 |
| B doubt how the question reads | 33 (13 q) | 118 (13 q) | 96 (10 q) | 229 (10 q) | 16 / 40 |
| C form choice | 60 (10 q) | 57 (8 q) | 156 (12 q) | 78 (9 q) | 30 / 9 |
| D factor search / algorithm | 10 (7 q) | 14 (9 q) | 266 (8 q) | 6 (3 q) | 1 / 0 |
| E token run | 206 (22 q) | 123 (14 q) | 117 (12 q) | 115 (10 q) | 48 / 16 |
| F other / contradiction | 137 (20 q) | 117 (17 q) | 357 (12 q) | 181 (12 q) | 71 / 22 |
| G long division in the answer | 7 (3 q) | 4 (3 q) | 230 (4 q) | 8 (3 q) | 17 / 3 |
| **loops the model did not leave (should have caught)** | **42 (20 q / 4 fam)** | **36 (19 q / 4 fam)** | **62 (12 q / 5 fam)** | **49 (9 q / 5 fam)** | 50 / 16 |

Most "loops" at k >= 2 are left by the model; the should-have-caught row is the census of loops in the sense that matters. Tokens from
the surface onset to the end of loops the model did not leave (overlaps counted once; cut text added back): Colab L4 A 57,347 of
775,287 (7.4 %), B 56,469 of 670,290 (8.4 %); PC layer A 168,569 of 1,485,962 (11.3 %), B 81,156 of 1,041,934 (7.8 %); forks A 119,450
of 1,589,651, B 57,915 of 685,700. This is the most any earlier detection could save, before what the model writes after an act.

**The no-thinking runs** (bf16, greedy, 4,096 cap): 106 loops in 34 answers / 32 q, and only 1 the model did not leave. All 21
`length` finishes hit the cap. 6 of them have no loop by structure: read, all are work in progress cut by the cap (a long division of a
repeating decimal, a long multiplication), not loops.

**Hand read (half A, stratified: kind x left / not left, 2 a cell, 28 loops read in full):**
- Loop or not: the 14 loops the model did not leave are all real loops (14 of 14). Of the 14 it left, 5 are loops and 9 are a check
  or exploration that went on (19 of 28 agree).
- Kind: 16 of 28 agree; 9 of 14 among the loops not left. The misses are B doubts labelled F or G, C labelled E or D, and one A
  labelled F. G's override (an answer line naming a remainder) also catches doubt loops that mention a remainder. The classifier is
  `loop_class` as built (55 of 69 on round 9); this read is no new number for it.
- The long factor search is split into many short "left" stretches, because each new divisor is a new fact (`dm_div_big-1395#1`:
  k = 104 and 282 fragments). For kind D the stretch census undercounts; the algorithm reading (`algorithm_end`) is the census there.

## 4. The delay of today's detectors (tokens from the surface onset to the first fire, inside the loop)

Caught / should have caught per kind, with questions behind the caught; median delay (and the largest), half B (held out). Half A is
in `results/loop-study/` and agrees in shape.

| Detector | Colab L4, half B | PC layer, half B |
|---|---|---|
| `early_cycle` | A 14/16 (13 q) med 832; B 5/8 med 552; C 6/8 med 2,000; F 3/3 med 1,967 | A 8/9 med 939; B 19/22 med 1,245 (max 5,716); E 2/5; F 3/9 |
| repeat check (exact + counting) | A 3/16; B 2/8; C 1/8; F 1/3 | A 4/9; B 5/22 med 2,814; E 1/5; F 1/9 |
| `line_back` | A 12/16 med 598; B 7/8 med 859; C 3/8 med 1,595 | A 8/9 med 512; B 15/22 med 899; C 2/3; F 4/9 |
| shape cap, cover cap | 0 | 0 (half A: shape cap caught the 31k-token trial division, `dm_div_big-1395#1`) |
| the close that acted (onset to close) | A med 834; B 808; C 1,976; F 2,022 | A 901; B 1,124 (max 5,717); C 1,380; E 519 |

Fires on stretches the model left: `early_cycle` **0** on both builds and both halves. `line_back` 7 fires in 4 answers (4 right) on
L4 B, and 22 in 10 (10 right) on PC B. The repeat check 0 on B (1 answer on PC A). In the forks, 41 of 50 (A) and 14 of 16 (B) loops
ended in an answer close whose loop text was cut out of the stored answer, so no detector can be timed there.

## 5. The limit: the model leaving a loop by itself

Of the stretches with no new fact that reached k rewrites, how many the model left, and of those how many answers finished right.
Half B (held out):

| k reached | Colab L4 B: left / reached (right) | PC layer B: left / reached (right) |
|---|---|---|
| 1 | 1,251 / 1,287 (1,170) | 1,705 / 1,759 (1,662) |
| 2 | 688 / 724 (645) | 914 / 963 (892) |
| 4 | 323 / 358 (298) | 416 / 460 (402) |
| 8 | 86 / 121 (79) | 145 / 185 (139) |
| 12 | 21 / 51 (20) | 45 / 80 (44) |
| 16 | 6 / 31 (6) | 18 / 46 (18) |

By stretch length (tokens with no new fact), all kinds, half B: >= 1,024 tokens: L4 34/53 left, PC 55/77; >= 2,048: L4 9/18, PC 12/18;
>= 4,096: L4 2/2, PC 4/5. Half A has the same shape (L4 k8 84/120, k16 9/38; PC k16 341/365, of which D and G fragments 326).

Per kind (B, PC): B doubts at k8 49 of 71 left (all 49 right); C at k8 11/14; A at k8 50/57. **No repeat count and no length separates
loops from stretches the model leaves**: at every k, a third or more of the stretches still end by themselves, mostly in right
answers. A threshold read off this curve would be fitted to it. A trigger has to come from a kind's statement; the curve then checks
it.

## 6. The study's count-only detectors (`--loop-onset`), held-out half B

| Detector | Statement | L4 B: caught / should | PC B: caught / should | Delay (med) | Fires on stretches the model left (right answers) | Tokens after its fire, upper bound |
|---|---|---|---|---|---|---|
| `no_new_fact` (k = 2) | a line written the third time in a stretch with no new fact | 36/36 (19 q) | 48/49 (9 q) | 6-57 tokens | L4 687 fires, 40 right answers / 22 q; PC 913, 62 right / 12 q | 45,685; 54,373 |
| `recheck_true` (k = 2) | an equation software evaluates true, written the third time with nothing new | A 14/16 | A 8/9 | 172-284 | L4 40 fires, 14 right / 11 q; PC 39, 19 right / 8 q | 10,039; 6,128 |
| `algorithm_end` | a long division's partial dividend back past its digits; a trial division past the square root | 0/36 | 0/49 | - | L4 13 (9 right); PC 9 (5 right) | 0 |
| `token_run` (8 rounds) | a back-to-back cycle in one line | 0 (no run left open in B) | 0 | (half A, PC: E 2/3, med 77) | 0 | 0 |
| `copy_run` (512) | the next token is the one after the longest earlier match, 512 times in a row | A 3/16, B 2/8, C 2/8 | B 2/22 | 614-2,893 | L4 0; PC 1 (1 right); forks 1 (1 right) | 2,328; 518 |

"Tokens after its fire" is the sum over caught loops of the tokens from the fire to the loop's end. It is an upper bound that needs a
fork test: what the model writes after an act is unknown, and on stretches it left the act would cut work that ended in a right answer.

**Every fire on a stretch the model left in a right answer, read** (half B):
- `copy_run`: both fires read (`forks/3c_treat dm_simplify_surd-3480#0`, an enumeration `If the third term was +2k*sqrt(108)`, written a
  second time; `dev1/b dm_simplify_surd-9937#0`, `Wait, what if the term is ...` written 5+ times). Both are real loops that the model
  left and then answered right.
- `algorithm_end`: 20 fire-episode pairs are 15 distinct fires; 14 read (1 has no stored ids). 3 are right reads (3 q): a trial
  division truly past the square root (`191 / 17`, `157 / 13`, `176951 / 421 ... 449`). 11 are **misreads** (8 q): a simplification
  or a long division's partial steps (`2160 / 54`, `795 / 159`, `7912 / 989`) read as a trial. The trial part reads any `N / d` with increasing d; the algorithm's own definition
  (consecutive primes as divisors) is the fix. It is to be written from that statement and measured on rows this study did not read.
  As built, `algorithm_end` fails.
- `recheck_true`: 10 of 71 read at random. All 10 are right reads (a true equation such as `1/121 * (-44) = -4/11` or `168/60 = 2.8`
  written a third time), each in a stretch the model then left.
- `no_new_fact`: 10 of 1,614 read at random. All 10 are right reads of the statement (a re-check or re-reading circle), each left
  by the model.
- Fires outside any candidate stretch, run or algorithm episode: 0-2 per detector per build (the repeat check 426 in the fork
  prefixes of B is the prefix, not counted).

So the statements read what they say, except `algorithm_end`'s trial reader. But a statement true of a re-check is true of most
re-checks: they mark onsets early and cannot be acted on by themselves.

## 7. The earliest sound signal per kind, and its action (proposals; none acts)

| Kind | Earliest sound signal | Action paired to it | Status |
|---|---|---|---|
| A equation re-checked | `recheck_true` on an equation whose value is the question's own fixed computation, verified exactly (not any true equation: 19 right answers on PC B left such stretches) | I6, the closing line, then the close: the class "guided by software" | the conjunction is not built; count it on the census next, then the I6 fork test |
| B doubt how the question reads | `no_new_fact` with a quoted piece of the question in the stretch | L4: the question's text, verbatim, steered in the thinking (no close by itself: L9 cancelled) | proposal; B loops last longest (PC B close median 1,124, max 5,717) |
| C form choice | `no_new_fact` with two forms of one value (equal, or one the rounding of the other) | I1: the exact form; I2: the repetend | proposal |
| D factor search | trial division past the square root **with divisors the consecutive primes** (the fix above); Euclid after r = 0 | L5: steer the fact (`$N$ is prime` / the gcd) | `algorithm_end` as built misreads; rewrite from the statement |
| E token run, a repetend | the run inside a number whose value software knows: the repetend is complete after one period | I2: steer the repeating-decimal notation; outside a number: today's repeat check | `token_run` fires on 64-round repetends the model ends itself (L4 A 19 of 19 left) |
| F contradiction / other | none from software | today's close (`early_cycle`, `line_back`) | unchanged |
| G long division in the final answer | the answer's long division recognised (tracker), its period complete | the answer is not steered; the fix is upstream (I1, I2); the cheapest sound cut is the answer close at the period's end | proposal |
| any | `copy_run` >= 512: rarely left (L4 0 of 7 and 0 of 7, PC 3/6 and 1/3) | a second witness beside `early_cycle` before the close; not earlier than it | count-only |

The driver's own close still bypasses the arbiter (S9). Any of these that acts goes through `stream_detect.Arbiter`.

## 8. Usable in practice

**Cost per token** (this PC, the 4 longest stored answers, 268,213 tokens; two runs, the first with other jobs running, the second
quieter: `results/loop-study/cost.txt`):

| Detector | ms per token |
|---|---|
| repeat check (stream port, every 16 tokens) | 1.00 (first run only) |
| `early_cycle` | 0.24 (first run only) |
| `recheck_true` | 0.010-0.021 |
| shape + cover (every 256) | 0.010-0.014 |
| `algorithm_end` | 0.004-0.007 |
| `copy_run` | 0.004-0.006 |
| `no_new_fact` | 0.001-0.006 |
| `line_back` | 0.0004-0.002 |
| `token_run` | 0.001 |

**Flag off, and the flag alone:**
- `scripts/pc/stream_parity.py` from the base tree (`cuda-mathbackend` 9e2b803) and from this branch: byte-identical output (6,978
  bytes, 0 differences).
- `channel_parity.py` needs `transformers`, which this PC lacks, so it was not run.
- The preflight passed (a2 and b1 skipped: no checkout, no harness). Its end-to-end step with `--loop-onset` added also passed, with
  the same events as the base stack. The steered-value count varies run to run on the base stack too (256-266).

What each needs from an engine: all of them, token ids. The line readers also need text: `recheck_true` and `algorithm_end` call the
MathBackend reference and the tracker. None needs probabilities.

**Order for fork tests:**
1. A, the conjunction (`recheck_true` on the question's own verified value) with I6.
2. E and G repetends with I2.
3. D with the corrected trial reader and L5.
4. B with L4.

Expected tokens per answer are the upper bounds above divided by the answers, by kind. For example, on PC B, A: 6,128 / 76 answers ≈
80 tokens an answer, against 19 right answers on record where the signal fired on a stretch the model left. Only a fork test says
what is saved.

## 9. The model leaving a loop by itself, from its own probabilities (design; not measurable now)

Another agent adds per-token probabilities from the shim (capability `tokprob`: the chosen token's probability, the entropy, the top k,
and watched token ids).

**The quantity.** Inside a predicted cycle (the copy predictor's match, or an exact cycle of period P), at each token t let c_t be the
cycle's next token. The model's mass off the cycle there is q_t = 1 - p(c_t). Over one round of P tokens, the chance the model leaves
in that round is L = 1 - prod_t (1 - q_t). This is the model's own self-exit chance per round, the quantity Section 5 can only count
after the fact.

**How a detector would use it.** Waiting r more rounds costs r * P tokens. The chance of leaving within them is 1 - (1 - L)^r. A close
now is worth it when the expected tokens until the model leaves (about P / L rounds' worth) exceed the tokens a close costs, which is
the close's own continuation, measured per kind in fork tests. So the bound comes from tokens on both sides, a cost argument, not a
cut read off this census. A falling L over successive rounds is the signal that the loop locks.

**What a live run must record:**
- at every token inside a predicted cycle: p(chosen), p(the cycle's next token) when it is not the chosen one (a watched id), and the
  entropy;
- the cycle's start, period and round index, from the stream's predictor;
- the outcome: the model left at round r, or a close acted at round r.

Stored records hold no per-token probabilities, only `dist` at triggers, so none of this is measurable now. Row L12.

## 10. What is still unknown

- What the model writes after any act at these onsets. Every saving above is an upper bound until a fork test.
- The conjunction for A (a re-checked equation that is the question's own value) is not counted yet.
- The corrected trial reader (consecutive primes) is not built.
- No set here has questions that are not one fixed computation, so this study says nothing of loops in derivations (MATH-500 style).
- Round 9's records (69 hand-labelled closes) are not on this PC.

Scripts: `scripts/pc/loop_census.py` (resumable, one answer a line), `scripts/pc/loop_study.py` (`--half A|B`), `scripts/pc/loop_cost.py`.
Tables: `results/loop-study/` (ids, positions, kinds and counts only; no answer text).

---

# การศึกษาการตรวจจับ loop (ภาษาไทย)

คำขอของผู้พัฒนา: "พิจารณาทุก loop ที่เคยเจอ และหาวิธีตรวจจับแต่ละแบบให้เร็วที่สุด เพื่อประหยัด token ที่ไม่ควรใช้ และให้ใช้ได้จริง"
แผนแม่บทหมวด L (L11-L17)

**สรุป.** บนคำตอบที่เก็บไว้ เราทำเครื่องหมาย loop ได้ภายในไม่กี่สิบ token หลังจุดเริ่ม แต่ลงมือตรงนั้นไม่ได้ สิ่งที่สัญญาณเร็วที่สุดทำเครื่องหมายไว้นั้น
ส่วนใหญ่ model ออกเอง และคำตอบส่วนใหญ่ในนั้นถูก บนครึ่งที่กันไว้ ช่วงที่ไม่มีข้อเท็จจริงใหม่และมีบรรทัดถูกเขียนครั้งที่สาม model ออกเอง 688
จาก 724 ครั้งบน Colab L4 และ 914 จาก 963 บน PC layer ส่วน `--early-cycle` ทุกวันนี้ทำงานช้ากว่าจุดเริ่ม 800-2,000 token
และไม่เคยทำงานบนช่วงที่ model ออกเอง (ทั้งสอง build ทั้งสองครึ่ง) **การลงมือที่เร็วขึ้นจึงต้องมาจากข้อความที่แน่นอนของชนิดนั้นเอง**
ไม่ใช่จากการนับซ้ำที่น้อยลง: อัลกอริทึมที่เลยจุดจบ คาบซ้ำที่ครบแล้ว สมการที่ตรวจแล้วและเป็นค่าของโจทย์เอง แต่ละอย่างต้องผ่าน fork test
ก่อนจึงจะเป็นกลไก token หลังจุดเริ่มใน loop ที่ model ไม่ได้ออกเอง: 7-11 % ของ token ต่อ build (ขอบบนของการประหยัดใดๆ ไม่ใช่ผลได้)

## 1. แหล่งข้อมูล (ไม่รวมกัน และระบุจำนวนโจทย์และตระกูล)

| แหล่ง | คำตอบ | โจทย์ / ตระกูล | build | ที่เก็บ |
|---|---|---|---|---|
| token-channel dev1, dev2, miss1 arm a และ b | 144 | 25 / 6 | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer | repo |
| frozen10 a/a2/a3 + p24 a/b/c | 126 | 53 / 4 | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 | `C:\Users\top00\mip-work\keep-2026-11-25` (ไม่อยู่ใน repo) |
| fork ของ stage 3 | 92 | 11 / 5 | ผสม: prefix จาก PC layer ส่วนต่อเขียนบน Colab L4 นับเฉพาะ loop หลังจุด fork | โฟลเดอร์ keep |
| arithmetic-mode pc4-base, pc9-handoff | 320 | 160 / 4 | 4B bf16 GGUF · llama.cpp · 5060 Ti ไม่มีช่วงคิด greedy จำกัด 4,096 | repo (ข้อความอย่างเดียว encode ใหม่ด้วย `bpe_encode.py` ตรงกับ id ที่เก็บไว้ทุกตัว) |

ทุกแหล่งเป็นเลขคณิต (โมดูล DeepMind และแถว `stdmath` 2 แถว) แต่ละโจทย์เป็นการคำนวณตายตัวหนึ่งครั้ง จึงแสดง loop ได้เฉพาะในคำตอบแบบนี้
ไม่มีบันทึกของรอบ 9 ในเครื่องนี้

**การแบ่งครึ่ง** กำหนดก่อนอ่านใดๆ: sha256(รหัสโจทย์ + `|loop-detection-study-2026-11-25`) byte แรกเป็นเลขคู่ = ครึ่ง A (พัฒนา) เลขคี่ = ครึ่ง B
(กันไว้) fork นับเป็นโจทย์ต้นทาง เปิดเผยไว้ตรงนี้: ก่อนใช้การแบ่ง เคยพิมพ์ episode ของ 5 คำตอบออกมาเพื่อแก้บั๊ก หนึ่งคำตอบอยู่ใน A (`dm_div_big-5070`
ซึ่งเป็นที่มาของกฎการลองหารและการรวม run) อีกสี่คำตอบอยู่ใน B และไม่มีกฎใดถูกเปลี่ยนจากสี่คำตอบนั้น

## 2. จุดเริ่มของ loop นิยามจากโครงสร้าง (`tools/igc/loop_onset.py`)

หน้าต่างหนึ่งคือช่วงคิด หรือคำตอบหลัง `</think>` **ข้อเท็จจริง** ของบรรทัดคือตัวเลขที่มีสองหลักขึ้นไป และสำหรับทุกอนุประโยคที่มีเครื่องหมายความสัมพันธ์
คือ tuple ของตัวเลขในอนุประโยคนั้นตามลำดับ บรรทัด**เพิ่มข้อเท็จจริงใหม่**เมื่อมีข้อเท็จจริงที่ยังไม่เคยอยู่ในหน้าต่าง (ข้อเท็จจริงของโจทย์อยู่ในช่วงคิดตั้งแต่ต้น)

- **จุดเริ่มเชิงความสัมพันธ์ (L2):** บรรทัดแรกของช่วงที่ไม่มีข้อเท็จจริงใหม่ ซึ่งสิ้นสุดตรงที่ loop จบ
- **จุดเริ่มเชิงผิว:** token แรกของการเขียนซ้ำครั้งแรกในช่วงนั้น (เทียบเฉพาะบรรทัดยาว 12 ตัวอักษรขึ้นไปหลังตัด markup และช่องว่าง)
- **loop:** ช่วงที่มีบรรทัดถูกเขียนครั้งที่สาม (k >= 2) นับรวมด้วย: token run ในบรรทัดเดียว (คาบ <= 32, 4 รอบ, 32 token)
  และอัลกอริทึมที่เลยจุดจบ (หารยาวที่ตัวตั้งย่อยกลับมาหลังหมดหลัก การลองหาร N ด้วย d ที่ d*d > N)
- **จบอย่างไร:** การปิด (ระบุตัวตรวจของตัวขับที่เจอก่อนใน replay) หรือ model ออกเอง (บรรทัดที่มีข้อเท็จจริงใหม่ `</think>` ของมันเอง
  หรือจบคำตอบ) หรือคำตอบหมดก่อน (`length`, `stuck`)
- **ชนิด:** คลาส A-F ของ decide layer อ่านตอน loop จบ (`loop_class.classify`) เพิ่ม **G** การหารยาวที่เขียนในคำตอบสุดท้าย

**should have caught** = loop ที่ model ไม่ได้ออกเอง (มีการปิดมาจบ หรือคำตอบหมดก่อน) loop ที่ model ออกเองไม่นับเป็นการพลาด
การทำงานบน loop แบบนั้นคือฝั่งต้นทุน

ค่าคงที่ทุกตัวมีที่มาอยู่ข้างตัวเลข (ตารางภาษาอังกฤษด้านบน): k = 2 มาจากข้อความของกรณี ความยาว 12 ตัวอักษร ตัวเลขสองหลัก token run 32/4/32
ช่องว่างการรวม 64 รอบของ `token_run` 8 และจุดทำงานของ `copy_run` 512 กำหนดก่อนเห็นข้อมูลและไม่ได้มาจากการพิสูจน์ ขั้นการตรวจซ้ำทุก 64 token
และลำดับบริบทของ copy predictor มาจากต้นทุน

## 3. สำมะโน

ตารางจำนวน loop ต่อชนิดอยู่ในส่วนภาษาอังกฤษ แถวสำคัญคือ **loop ที่ model ไม่ได้ออกเอง**: Colab L4 A 42 (20 โจทย์ / 4 ตระกูล), B 36 (19 / 4)
PC layer A 62 (12 / 5), B 49 (9 / 5) fork A 50 / B 16

token ตั้งแต่จุดเริ่มเชิงผิวถึงจุดจบของ loop ที่ model ไม่ได้ออกเอง: Colab L4 A 7.4 %, B 8.4 % · PC layer A 11.3 %, B 7.8 %
นี่คือขอบบนที่การตรวจเร็วขึ้นจะประหยัดได้

รันแบบไม่มีช่วงคิด (bf16, greedy, จำกัด 4,096): 106 loop ใน 34 คำตอบ / 32 โจทย์ model ไม่ได้ออกเองเพียง 1 ครั้ง คำตอบ `length` ทั้ง 21 ชนเพดาน
และ 6 ข้อที่ไม่มี loop ตามโครงสร้างอ่านแล้วเป็นงานที่ยังทำอยู่แต่ถูกตัด ไม่ใช่ loop

**อ่านด้วยมือ (ครึ่ง A สุ่มแบบแบ่งชั้นตามชนิด x ออกเองหรือไม่ ชั้นละ 2 รวม 28):**
- loop หรือไม่: loop ที่ model ไม่ได้ออกเองเป็น loop จริงทั้ง 14 ใน 14 ที่มันออกเอง 14 ข้อ เป็น loop 5 ข้อ และเป็นการตรวจหรือการสำรวจ 9 ข้อ
  (ตรงกัน 19 จาก 28)
- ชนิด: ตรงกัน 16 จาก 28 และ 9 จาก 14 ในกลุ่มที่ model ไม่ได้ออกเอง ที่พลาดคือข้อสงสัย B ถูกติดเป็น F หรือ G, C ถูกติดเป็น E หรือ D
- การค้นหาตัวประกอบยาวๆ ถูกแบ่งเป็นช่วงสั้นจำนวนมากที่ "ออกเอง" เพราะตัวหารใหม่ทุกตัวเป็นข้อเท็จจริงใหม่ สำหรับชนิด D จึงต้องใช้การอ่านแบบอัลกอริทึมแทน

## 4. ความล่าช้าของตัวตรวจปัจจุบัน (ครึ่ง B)

- `early_cycle`: A 14/16 ค่ามัธยฐาน 832 token (Colab L4), A 8/9 ค่ามัธยฐาน 939 และ B 19/22 ค่ามัธยฐาน 1,245 (PC)
- `line_back`: ค่ามัธยฐาน 500-1,600 token
- การตรวจซ้ำ: จับได้น้อย
- shape cap และ cover cap: 0 ในครึ่ง B
- การปิดที่ลงมือจริง: ค่ามัธยฐาน 800-2,000 token หลังจุดเริ่ม
- **`early_cycle` ไม่เคยทำงานบนช่วงที่ model ออกเอง** ทั้งสอง build ทั้งสองครึ่ง ส่วน `line_back` ทำงานบนช่วงแบบนั้นในคำตอบถูก 4 ข้อ (L4 B)
  และ 10 ข้อ (PC B)

## 5. ขีดจำกัด: model ออกจาก loop เอง

ของช่วงที่ถึง k ครั้ง จำนวนที่ model ออกเอง (ครึ่ง B):

| k | Colab L4 | PC layer |
|---|---|---|
| 2 | 688/724 | 914/963 |
| 8 | 86/121 | 145/185 |
| 16 | 6/31 | 18/46 |

ส่วนใหญ่ของที่ออกเองจบในคำตอบที่ถูก แบ่งตามความยาว: ช่วงที่ยาว >= 2,048 token model ยังออกเอง 9/18 และ 12/18 **ไม่มีจำนวนการซ้ำหรือความยาวใดแยก
loop ออกจากช่วงที่ model ออกเองได้** เกณฑ์ที่อ่านจากเส้นโค้งนี้จะเป็นการ fit ตัวกระตุ้นต้องมาจากข้อความของชนิด แล้วจึงตรวจกับเส้นโค้ง

## 6. ตัวตรวจแบบนับอย่างเดียวของการศึกษานี้ (ครึ่ง B)

- `no_new_fact`: จับได้ 36/36 และ 48/49 ช้าเพียง 6-57 token แต่ทำงานบนช่วงที่ model ออกเองในคำตอบถูก 40 และ 62 ข้อ
- `recheck_true`: จับ A ได้ 14/16 และ 8/9 ค่ามัธยฐาน 172-284 token และทำงานบนช่วงที่ออกเองในคำตอบถูก 14 และ 19 ข้อ
- `algorithm_end`: จับได้ 0 อ่านแล้ว 14 ครั้ง (fire ที่ไม่ซ้ำ) ถูก 3 (3 โจทย์) และ**อ่านผิด 11** (8 โจทย์) (การทอนเศษส่วนหรือขั้นของการหารยาวถูกอ่านเป็นการลองหาร)
  สิ่งที่ต้องแก้คือใช้นิยามของอัลกอริทึมเอง (ตัวหารเป็นจำนวนเฉพาะที่เรียงติดกัน) เขียนจากนิยามแล้ววัดบนแถวที่การศึกษานี้ยังไม่ได้อ่าน
- `token_run`: ไม่มีกรณีในครึ่ง B ในครึ่ง A จับ run ที่ยาวไม่จบได้ 2/3 ค่ามัธยฐาน 77 token
- `copy_run`: จับได้น้อย ช้า 600-2,900 token และทำงานบนช่วงที่ออกเองในคำตอบถูก 2 ครั้ง อ่านแล้วทั้งสองเป็น loop จริงที่ model ออกเอง
- อ่าน `recheck_true` 10 ครั้งและ `no_new_fact` 10 ครั้งแบบสุ่ม: อ่านถูกตามข้อความทั้งหมด แต่เป็นการตรวจซ้ำที่ model ออกเองทั้งหมด

"token หลังจุดทำงาน" เป็นขอบบนที่ต้องมี fork test ไม่ใช่ผลได้

## 7. สัญญาณเร็วที่สุดที่ถูกต้องตามชนิดและการลงมือที่คู่กัน (ข้อเสนอ ยังไม่มีอันไหนลงมือ)

| ชนิด | สัญญาณ | การลงมือ |
|---|---|---|
| A สมการที่ตรวจซ้ำ | `recheck_true` บนสมการที่ค่าเป็นการคำนวณตายตัวของโจทย์เอง และตรวจแล้วว่าตรงพอดี | I6 บรรทัดปิด แล้วปิดช่วงคิด |
| B ข้อสงสัยว่าโจทย์อ่านอย่างไร | `no_new_fact` ที่มีชิ้นส่วนของโจทย์ถูกอ้างอิงในช่วงนั้น | L4 steer ข้อความของโจทย์ตามตัวอักษรในช่วงคิด |
| C การเลือกรูปแบบ | `no_new_fact` ที่มีค่าเดียวกันสองรูปแบบ | I1 รูปแบบที่ตรงพอดี และ I2 คาบซ้ำ |
| D การค้นหาตัวประกอบ | การลองหารที่เลยรากที่สอง (ตัวหารเป็นจำนวนเฉพาะเรียงติดกัน) | L5 steer ข้อเท็จจริงของ N |
| E token run หรือคาบซ้ำ | ในตัวเลขที่ software รู้ค่า คาบครบหลังหนึ่งรอบ | I2 steer สัญกรณ์ทศนิยมซ้ำ |
| F ขัดแย้งหรืออื่นๆ | ไม่มี | การปิดแบบเดิม |
| G หารยาวในคำตอบ | ตัวตามอัลกอริทึมรู้ว่าคาบครบ | แก้ต้นทาง (I1, I2) การตัดที่ถูกต้องและถูกที่สุดคือ answer close ตอนคาบครบ |

`copy_run` >= 512 แทบไม่เคยถูก model ออกเอง จึงใช้เป็นพยานคนที่สองข้าง `early_cycle` ได้ แต่ไม่เร็วกว่ามัน

## 8. ใช้ได้จริง

- **ต้นทุนต่อ token (สองรอบวัด):** การตรวจซ้ำ (port ใน stream) 1.0 ms · `early_cycle` 0.24 · `recheck_true` 0.010-0.021 · `algorithm_end`
  0.004-0.007 · `copy_run` 0.004-0.006 · `no_new_fact` 0.001-0.006 · `token_run` 0.001
- **ปิด flag:** `stream_parity.py` ได้ผลตรงกันทุก byte ระหว่าง base (9e2b803) กับ branch นี้ ส่วน `channel_parity.py` ต้องใช้ `transformers`
  ซึ่งเครื่องนี้ไม่มี จึงไม่ได้รัน preflight ผ่าน (a2 และ b1 ข้ามไป) และขั้น end to end ที่เพิ่ม `--loop-onset` ก็ผ่าน ได้เหตุการณ์เหมือนชุด flag ฐาน
- **ต้องการจาก engine:** ทุกตัวต้องการแค่ token id ตัวอ่านบรรทัดต้องการข้อความด้วย ไม่มีตัวไหนต้องการความน่าจะเป็น
- **ลำดับ fork test:** (1) A แบบเงื่อนไขร่วมกับ I6 (2) คาบซ้ำของ E และ G กับ I2 (3) D กับตัวอ่านการลองหารที่แก้แล้วและ L5 (4) B กับ L4

## 9. model ออกจาก loop เองดูจากความน่าจะเป็นของมันเอง (ออกแบบอย่างเดียว ตอนนี้วัดไม่ได้)

**ปริมาณที่ใช้:** ใน cycle ที่ทำนายไว้ ที่ token t ให้ c_t เป็น token ถัดไปของ cycle มวลความน่าจะเป็นนอก cycle คือ q_t = 1 - p(c_t)
ในหนึ่งรอบที่ยาว P token โอกาสที่ model จะออกในรอบนั้นคือ L = 1 - ผลคูณของ (1 - q_t)

**ตัวตรวจจะใช้อย่างไร:** การรอเพิ่ม r รอบเสีย r*P token โอกาสออกในช่วงนั้นคือ 1 - (1-L)^r ปิดทันทีเมื่อ token ที่คาดว่าต้องเสียกว่า model
จะออกเองมากกว่าต้นทุนของการปิด ซึ่งวัดจาก fork test ต่อชนิด นี่คือข้อโต้แย้งเชิงต้นทุน ไม่ใช่เกณฑ์ที่อ่านจาก census ค่า L ที่ลดลงจากรอบหนึ่งไปอีกรอบ
คือสัญญาณว่า loop กำลังล็อก

**สิ่งที่รันจริงต้องบันทึก:**
- ทุก token ใน cycle ที่ทำนายไว้: p ของ token ที่ถูกเลือก, p ของ token ถัดไปของ cycle (เป็น id ที่เฝ้าดู) และ entropy
- จุดเริ่ม คาบ และรอบของ cycle
- ผลลัพธ์: model ออกที่รอบใด หรือการปิดลงมือที่รอบใด

บันทึกที่เก็บไว้ไม่มีความน่าจะเป็นราย token (มีแค่ `dist` ที่ trigger) จึงวัดไม่ได้ตอนนี้ (แถว L12)

## 10. สิ่งที่ยังไม่รู้

- model เขียนอะไรหลังการลงมือ ณ จุดเริ่มเหล่านี้ การประหยัดทุกตัวเลขข้างบนเป็นขอบบนจนกว่าจะมี fork test
- เงื่อนไขร่วมของ A ยังไม่ได้นับ
- ตัวอ่านการลองหารที่แก้แล้วยังไม่ได้สร้าง
- ไม่มีชุดที่โจทย์ไม่ใช่การคำนวณตายตัว การศึกษานี้จึงไม่บอกอะไรเกี่ยวกับ loop ในการพิสูจน์
- บันทึกของรอบ 9 ไม่อยู่ในเครื่องนี้
