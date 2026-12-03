# Bed 4, the per-arm bed: each arm on the rows where its own case occurs (2026-11-27)

Master plan T27 (supersedes [bed 3](2026-11-27-miss-bed-plan.md), whose pool, rules and power model it reuses). The developer
(2026-11-27): "find test sets that reflect, for each arm, the mechanism MIP can work on, where the plain model without MIP does badly,
so there is a gap in which MIP can prove it really helps." Nothing here ran a model: CPU only, on the laptop. Thai mirror below.

> **Corrected on 2026-11-28 by an audit** (section 11 says which findings the master agent checked and which the audit reports). Every testable-now row is a stored
> development row, so this bed finds and cannot claim, and all its rows but `swr` and one MATH row are one fixed computation, where the
> stack's question line steers the gold value: they measure the class "guided by software". The chances to pass are recomputed without
> the selecting miss and with control's rates on record (section 7); `st-closing-line` becomes "finds only"; `st-loop-trim`'s reach is
> corrected (a recording bug, fixed); the four-VM sketch is replaced by two options (section 8). A misread hazard of the expression
> readers, seen in the stack replays, is closed: every value reader refuses a decimal glued after what ends an operand (section 11).

Scripts (each states its rules in its docstring, written before any row was chosen): [`scripts/pc/bed4_reach.py`](../../scripts/pc/bed4_reach.py)
(the replay), [`bed4_read.py`](../../scripts/pc/bed4_read.py) (where each arm acted, the value of each act checked again),
[`bed4_jobs.py`](../../scripts/pc/bed4_jobs.py) (the answer sets W and R and the job list, `results/bed4/sets.json`, `jobs.json`),
[`bed4_rows.py`](../../scripts/pc/bed4_rows.py) (the rows), [`bed4_route_audit.py`](../../scripts/pc/bed4_route_audit.py) (the route's
written answers against the dataset's gold), [`bed4_power.py`](../../scripts/pc/bed4_power.py) (rows needed). Ids and counts:
[`results/bed4/`](../../results/bed4/); rows with question and gold outside the repository in `C:\Users\top00\mip-work\bed4\`
(`<arm>\rows-A.jsonl`, `rows-B.jsonl`, `firstpass\*.jsonl`; every replay's output in `reach\<arm>--<source>\`, the input of
`bed4_read.py` and `bed4_rows.py`; the drop rule's list `results/bed4/reached.json`).

## 0. What was wrong with bed 3, one line each

1. Every arm ran on the same 15 A1 rows, though each reaches different ones (closing line 9, verified close 10 by the stored reports).
2. Part B was a random sample of right answers, where most arms never act: the trade-off measured nothing.
3. Loops were not split by kind (`AGENTS.md`: each kind its own handling, measured per kind).
4. Arms with another purpose were dropped for "reach 0" on a pool that cannot show them (`convention`, the Sandbox arms, the hint
   comparisons).
5. The arms in which software writes the answer (`--system-route`, `--verified-close`) need an audit of the written answers, not a gain.
6. 31 of 40 rows were one fixed computation: they cannot show guidance of reasoning.

And one fault bed 3 could not see, found here by replay: **the trust gate refuses every write, close and wrong-path act on
`dm_div_big`** (its questions read as `route (a) verbal`, an untrusted form), on `dm_simplify_surd` (`fixed surd or power`) and on
`dm_swr_p_sequence` (not read). 9 of A1's 15 questions are `dm_div_big`; so `--verified-close`'s stored reach of 10 questions (8
`div_big`) is 0 today, and `--verified-candidate-close`, `--wrong-path` and `--system-route` cannot act on any A1 row but
`dm_mixed_longer-9951` and `dm_mul_div_longer-8068` (section 3).

## 1. What I ran and what I read

**Ran myself (laptop, CPU, no model):** the replay of 15 arms' exact flags through tir4b against the fake llama-server (the integration
gate's path) on 31 stored misses and 13 paired right answers (plus frozen10 a's 32 right answers; section 3); the stock
`tools/igc/sim_replay.py --recorded --rows` for every arm whose flags are `tir4b.Arm` fields, on the same answers (vllm_refused, stops);
the independent check of every act's value (`bed4_read.py`: exactexpr and `Fraction`, not the planner); the route (a) audit on 7,000
unseen DeepMind rows; the pairing of session 3 m1's final records (303 answers, 19 arms; extracted from `l4-session3/pull-m1/pc.tar.gz`
into the scratchpad, read with `python -I`); the loop kinds of m1's stuck answers (`loop_class.classify`); the grouping of T13's first
false lines; the power table; the row draws.
**Read, not rerun:** T13's map (`results/wrong-answers/2026-11-25.json`), the loop census (`results/loop-study/census.json`), round 9's
decide-layer files (`results/decide-layer-r9`), bed 3's pool (`mip-work/bed3/pool.json`), the fork bank (`results/token-channel/fork-bank-1126.json`),
the I6 live look and the stage-3 fork rates (master plan I6, bed 3 section 7), the catalog (`docs/benchmarks.md`).

## 2. The plain model's failures on record, by case (4B NVFP4 W4A8 only; builds never pooled)

Plain-model text on this machine is only session 3 m1's `control` (22 answers, 11 MATH L1-4 questions; Colab L4) and the card smokes;
round 9's control (PC layer) is here as ids and per-key outcomes only; every other trace is a MIP arm's text, labelled so below.

| Case (stated without a set's wording) | Evidence | Answers / distinct questions / families | Source |
|---|---|---|---|
| A thinking loop on a fixed computation that never closes (`stuck`) | round 9 control, 4B NVFP4 W4A8 · llama.cpp · PC layer | control 161 of 240 right, General 218; General alone right 62, control alone 5; when control was cut by the loop check General was right on 51 of 68 | `docs/benchmarks.md` (round 9) |
| the same, the questions on this machine (partial list: stuck, or wrong beside a General close) | same | 73 stuck + 64 wrong answers, 47 q: `div_big` 7, `simplify_surd` 7, `mixed_longer` 5, `swr_p_sequence` 4, `conversion` 3, `div_remainder` 3, `mul_div_longer` 2, MATH L5 16 (kept out) | `mip-work/bed3/pool.json` |
| ... by loop kind (the kind is General's close on the same key, read by hand; control's own loop on that key was not labelled) | same | A true equation re-checked 10 / 7 q; B doubt how the question reads 17 / 10 q; C form choice 7 / 6 q; D factor search 4 / 4 q; E token run 1 / 1 q; F contradiction 5 / 3 q (all MATH L5) | `results/decide-layer-r9` |
| A loop after the answer was found, on MATH L1-4 | session 3 m1 control, Colab L4 | 1 of 22 answers (1 q, L2), kind E (`I'll write the response.`) | m1 records |
| A slip, method error or reading on MATH L1-4 | session 3 m1 control | 0 of 22: **no gap** on a random MATH L1-4 draw | m1 records |
| The same loops on control's base with one point added (no closer) | session 3 m1, `convention` / `fence` / `tool` / `convsys` | 9 / 5 / 4 / 2 stuck of 14 / 15 / 17 / 10 (kinds C 7, F 6, E 5, A 1); never with the stack under them | m1 records |
| After a loop close the answer gives another form or a wrong value (MIP stack text) | token-channel, frozen10 | T13 class 5: 17 answers / 9 q; class 4 (form): 5 / 4 q | T13 |
| A slip at a place a reader reads (MIP stack text) | same | T13 class 2: 7 / 6 q; class 3 (nothing reads): 2 / 2 q | T13 |
| Method or reading with no false line (MIP stack text) | same | class 6: 4 answers / 2 q, both MATH L5 (out) | T13 |

Closed loops in the stored misses, by kind (loop census; DeepMind, MIP stack text): in the thinking A 5 answers / 4 q, B 3 / 2 q
(`simplify_surd`), C 6 / 5 q (`div_big`), E 3 / 2 q, F 9 / 4 q; in the answer A 3 / 3 q, C 6 / 4 q, D 1, E 3 / 3 q, F 3 / 2 q, G
(long division in the final answer) 4 / 3 q. Section 5 pairs each kind with the arms that handle it.

## 3. Reach by replay

**Method.** `bed4_reach.py` runs tir4b end to end with each arm's exact session-3 flags (`smoke_l4.arm_table()` plus the record-only
set, less any model-code part) against `scripts/pc/fake_llama_server.py`, which feeds the stored tokens through the MIP channel; every
act is recorded as it would be live. The stock `sim_replay.py` was run too (section 3.3): it drives `Rollout` with no MIP service, so
under `--channel` it cannot see a steered value, a stream action, a wrong path or a candidate close, and without `--channel` the
question line stops every answer at its first token. Limits: after any act the text is the stored text, not what the model would
write (a replay stops at the touch: it shows where an arm acts and whether its value is right, never what the act did to the
answer); the stand-in tokenizer's encode is greedy, so token counts of inserted text differ; the engine's signals are synthetic.

**The answers.** W = the misses of ten stored NVFP4 runs (token-channel dev1/dev2/miss1 a and b, PC layer; frozen10 a/a2/a3 and
p24 a/b/c, Colab L4), wrong by the exact scorer or not `stop`, MATH level 5 kept out: **31 answers, 15 questions, 5 families**
(`div_big` 9, `simplify_surd` 2, `swr_p_sequence` 2, `mixed_longer` 1, `mul_div_longer` 1). W is not every stored miss: it leaves out
the misses on `div_big` 535, 565 and 9520 in `l4-smoke/s2` and `l4-session2/2` (the audit reports). Its sources mix flag sets (checked
by the master agent): the token-channel `a` arms are text arms with no channel; p24 b already had `--relation-put --suppress-wrong` (so the miss on `simplify_surd-9937` was made with
`--relation-put` on); p24 c had `--execute --loop-block`. R = the right answers of those questions in
the same runs (13 answers, 11 q) and frozen10 a's right answers (32 answers, 16 q). `st-stream-act`, `st-glued-equals` and `st-two-eval` ran on 6-7 of the 10 sources before the replay was stopped (trade-off arms; `python scripts/pc/bed4_reach.py --jobs results/bed4/jobs.json --out C:\Users\top00\mip-work\bed4\reach` resumes them and
skips every job already done; `bx-route` ran on 3 sources and `best-route` on 1, both decided by route (a) at the first token).

### 3.1 Per arm (W: the misses; R: right answers; values checked again independently)

Every count is answers / distinct questions; W = 31 answers / 15 q, R = 45 answers / 27 q (13 paired + 32 of frozen10 a).
"Values" are the arm's own acts' values checked again by `bed4_read.py` (exactexpr and `Fraction`, the gold for an answer-level act).
Full lists: `results/bed4/reach.txt`, per answer `results/bed4/reach.json`.

| Arm | W acted | R acted | Values (right / wrong) | Where on W |
|---|---|---|---|---|
| `stack` | 31 / 15 | 45 / 27 | the audit reports: its evaluator read 17,575 values, 17,552 right, 0 wrong, 23 not read exactly (17 congruence forms, 6 transcendentals); the 86 this page first left unread (tracker facts, letter counts in prose) read by hand: all right; the 6 `long division factor` values first flagged, read in context: all right | everywhere; its own value lands on the first false line of 1 class-2 miss (`mixed_longer-9951`): the drop rule |
| `st-closing-line` | 19 / 9 (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1) | 25 / 17 | 44 / 0, every one the gold | at the loop close (T13 class 5 on 10 of the 19, class 4 on 3) |
| `st-suppress-wrong` | 7 / 7 (`div_big` 5, `mixed_longer` 1, `mul_div_longer` 1) | 20 / 15 | 284 / 0 | before the first false line on 1 q (`div_big-565`) |
| `st-relation-put` | 12 / 7 (`div_big` 4, `simplify_surd` 2, `mixed_longer` 1) | 22 / 16 | 227 / 0 | before the first false line on 4 q (3 after the drop rule) |
| `st-stream-act` (7 of 10 sources) | 13 / 8 of 16 / 10 by its loop detectors' acts (a 14th answer has only a `stream action refused`; the `algorithm_track` step backs are the stack's; section 11) | 21 / 16 of 40 / 23 | no value (a cut) | at the loop's onset, before the stack's close |
| `st-factor-fact` | 1 / 1 (`div_big-2783`) | 0 | 1 / 0 (and 1 cut) | after a loop close |
| `st-loop-trim` | 22 / 12 (`div_big` 7, `simplify_surd` 2, `mul_div_longer` 1, `swr_p_sequence` 1, `mixed_longer` 1) | 24 / 18 | no value (a trim) | at the loop close: on most DeepMind loop closes, right answers included (the first count, 2 / 1 and 0, missed every trim made before a question quote under `--channel`: a recording bug, fixed 2026-11-28) |
| `st-two-eval` (6 of 10 sources) | 1 / 1 of 16 / 10 (`div_big-535`) | 1 / 1 of 8 / 7 | a refusal | - |
| `st-glued-equals` (6 of 10 sources) | 0 of 16 / 10 | 0 of 8 / 7 | - | - |
| `st-verified-close` | **0** | **0** | - | the trust gate refused its write 4 times (`route (a) verbal`): 3 W answers / 3 q (`div_big` 5070, 2783, 1395) and 1 R answer (`div_big-1395#1`) |
| `bx-vcc` | **0** | 10 / 8 (`mixed_longer` 4, `mul_div_longer` 4) | 10 / 0 | - |
| `bx-wp-check` (and `silent`, `fact`, `sentence`: the same detector) | **0** | **0** | - | - |
| `bx-route` (deterministic: route (a) at the first token; replayed on 3 sources only) | 2 trusted q written, 13 refused: an inference from route (a)'s reading of the questions, not replayed on W | 20 / 10 written (f10-a's `mixed_longer` and `mul_div_longer`) | 20 / 0 | - |
| `best` (its PC part; the convention fires at every first token, not counted) | 0 | 10 / 8 (its `--verified-candidate-close`) | 10 / 0 | - |

No act on a right answer put a wrong value: every act on R is a value checked right, a cut, or a close at a verified candidate (the
gold). The audit read every own act of every point arm again: all right. One R answer (`dm_div_big-1395#1`) scores "cannot decide"
in the replay: its text diverged from the stored one (the audit reports both). **A misread hazard, closed 2026-11-28 (section 11)**, seen in every stack-base replay:
at `dm_div_big-2783#0` (tc-miss1-a) an approx put's expression `7.698423489 \times 10^{-5}.71 \times 10^{-5} / 2.22` joins software's
own earlier put to the stored continuation. The text is the fake server's, but the readers' reading of such a text is possible live
(0 on record; section 11), so under the "zero misreads" gate the readers now refuse it (section 11).

### 3.2 What the replay changed against the stored reports

- **The trust gate.** `dm_div_big` reads as `route (a) verbal`, `dm_simplify_surd` as `fixed surd or power`, `dm_swr_p_sequence` is not
  read: all untrusted (T22), so no write, close or wrong path acts there. 13 of W's 15 questions are in those families. Stored reach that
  no longer holds: `--verified-close` 10 q -> 0, `--verified-candidate-close` 4 q (L3) -> 0 on W, `--system-route` 13 q -> 2 q,
  `--wrong-path` 1 q -> 0.
- **What the stored reports missed.** `--suppress-wrong` (T13: 0) acts on 7 of the 15 W questions, `--relation-put` (T13: 0) on 7, the
  stream act on 8 of 10; all values right. T13 counted where a changed value could have changed the conclusion; the replay counts where
  the arm acts. These are reach, not gain: whether the act changes the answer is the live run's.
- **The closing line holds:** 9 q, as T13 said; every value the gold.
- **The drop rule** (a point's row is dropped where today's stack already steers a value at the first false line): 1 question,
  `dm_mixed_longer-9951` (the stack's `--closed-equation` steers the right factor on its false `230104 = 16 \times 28763`). The 7
  questions bed 3 said were missed only under the older flag set stay: the replay cannot say the current stack gets them right (a
  replay never shows a fix).

### 3.3 The stock `sim_replay.py`

`tools/igc/sim_replay.py --recorded --rows` (stand-in tokenizer) on the same 76 answers for every arm whose flags are `tir4b.Arm` fields
(`results/bed4/sim-replay.txt`): **`vllm_refused` 0 for every arm**; 0 values of "another value" (misread or slip) among the replayed
puts; the closing line at 46 of 76 answers; the route refused at the first token on 48 and written on 24; under control's runtime
(the record-only channel and the repeat check, no closer) 23 of these 76 MIP traces would end `stuck`. With `--channel` the stock
replay sees no steered value, stream action, candidate close or wrong path (they live in the MIP service), so the fake-server replay
above is the one this design reads.

## 4. The per-arm design

Classes: own = the model's own; guided = guided by software; written = written by software. "A" = the misses the arm reaches (its
gain rows) with the baseline it is compared to; "B" = right answers where it acts (its trade-off rows). Every row named here is a
development row (read before), so this bed finds and cannot claim; the claim comes from first-pass rows nobody has read (section 6).
All its rows but `swr_p_sequence` and one MATH row are one fixed computation, where the stack's question line steers the gold value:
they measure the class "guided by software", not guidance of reasoning (`AGENTS.md`, "The test bed must be able to show the claim").
Arms with the same flags share one row: `control` = `bx-control` = `final-control` = `bx-final-control`; `stack` = `bx-stack`;
`st-verified-close` = `bx-vclose`; `best` (its PC part) = `bx-best`; `best-route` (its PC part) = `bx-best-route`.

| Arm | Purpose · class | The case | Plain-model failure on record (this build) | Reach by replay: A (W) / B (R) | Rows and baseline | Status |
|---|---|---|---|---|---|---|
| `control` (= `bx-control`, `final-control`, `bx-final-control`) | the reference: the model alone through the channel | - | - | no act | - | reference |
| `stack` (= `bx-stack`) | do the inline values and the closers turn the plain model's misses right · guided, own | a thinking loop on a fixed computation that never closes; a doubt how the question reads; a slip at an `=` | round 9 control 73 stuck + 64 wrong answers, 47 q (31 DeepMind / 7 families); f 0.75 (51 of 68); m1 MATH L1-4: 1 of 22 | acts on W 31 / 31 (15 q); 17,575 values, 17,552 right, 0 wrong, 23 not read exactly, the 86 first unread read by hand: all right (the audit reports); the stock replay ends 23 of 76 of these traces `stuck` under control's runtime | A: the 18 plain misses whose text is here (`div_big` 5, `mixed_longer` 5, `simplify_surd` 3, `swr` 2, `mul_div_longer` 2, MATH L2 1) against `control`, 2 seeds; B: m1's 11 MATH questions, already measured (17 pairs, 0-0) | **testable, finds only**: about 0.8-0.98 to pass at 2 seeds (the audit: control's rates from `pool.json`, the stack's own misses on record; section 7), not the 1.00 first computed (control's p of 0.75 is contradicted by its record); development rows of one fixed computation, so it finds, in the guided class; claimable on FP-a's unread misses |
| `st-closing-line` | does the question's computed line before a loop close turn after-close misses right · guided | a loop close on a fixed computation after which the answer gives another form (C), a long division (G) or a wrong value | round 9 control on the same questions: kind C 7 / 6 q, kind D 4 / 4 q (`div_big`); on MIP text T13 class 5: 17 / 9 q; live look 3 of 5 (f 0.6) | W 19 / 9 q (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1); R 25 / 17 q; every value the gold | A: 8 q (`div_big` 2783, 4138, 5070, 535, 565, 9520, 9991; `mul_div_longer-8068`; `mixed_longer-9951` dropped: today's stack steers its false line) against `stack`, 4 seeds; B: 12 q where it acted on a right answer (`div_big` 4, `mixed_longer` 5, `mul_div_longer` 3) against `stack`, 2 seeds | **finds only**: 0.59 to pass at 4 seeds at f 0.6, 0.36 / 0.19 / 0.08 at f 0.45 / 0.3 / 0.15 (leave-one-out p, mean 0.38; section 7); f 0.6 has no paired control. 4 of its 8 rows (`div_big` 535, 565, 9520; `mul_div_longer-8068`) have no record of control failing, 3 of them are form misses (assumption 8), and 5070 and 9991 were missed only under the older flag set; a claim on FP-d |
| `st-verified-close` (= `bx-vclose`) | audit: zero wrong written answers; and the gain · written | an answer close cuts a loop after the thinking held the exact value; the box holds another form | T13: 10 q (8 `div_big`) on MIP text; frozen10 fork 3-4 of 5, all form, 0 under the hedge + decimal convention | W 0 / 31, R 0; the trust gate refused its write 4 times (`route (a) verbal`: 3 W answers / 3 q, 1 R answer) | none reachable: the stack's misses are in `div_big`, which the gate does not trust; in trusted families the stack missed 1 of frozen10's 40 answers | **not testable** on any row here; testable only where the stack misses a trusted-form question (FP-a with `stack`, or a widened trust gate, T22) |
| `st-loop-trim` | does trimming the repeated rounds before `</think>` keep the answer from continuing the loop · own | a loop close whose context still holds the loop, which the answer copies | stage-3 fork 15 -> 16 of 30 (f 0.07, mixed build) | W 22 / 12 q, R 24 / 18 q (the fixed record; the first count, W 2 / 1 q and R 0, missed every trim made before a question quote under `--channel`) | A: none (it acts on most DeepMind loop closes, so its rows are the stack's loop closes, misses and right answers alike); B: m1 2 q (live, 0 lost) | **trade-off and tokens only**: at f 0.07 no bed this size can pass (section 7); it trims on right answers too, so its trade-off is the question |
| `st-factor-fact` | does the gcd / smallest factor stated as a fact end a factor search · guided | a factor search to decide lowest terms or a divisor (kind D) | round 9 control kind D 4 / 4 q (`div_big`); T13 L5/G5 1 q on this build | W 1 / 1 q (`div_big-2783`), value right; R 0 | A: `div_big-2783` against `stack` (1 q: at most 4 pairs; 5 are the fewest that pass) | **a fork test (T11), not a bed**; a bed needs FP-d |
| `st-suppress-wrong` | does lowering a known-wrong value's tokens prevent the slip · guided | a slip at an `=` where software knows the value | T13 class 2 / 3 on MIP text: 9 answers / 8 q | W 7 / 7 q; R 20 / 15 q; every value right | A: 6 q (`div_big` 2783, 4138, 535, 565, 9991; `mul_div_longer-8068`) against `stack`; B: 12 DeepMind q, 2 seeds (m1: 2 MATH q live, 0 lost) | **finds only, cannot pass here**: by reach from the first false line it reaches 1 q (`div_big-565`), not 6; 0.26 at 4 seeds at f 0.5, 0.11 at f 0.3 (assumed f, leave-one-out p, mean 0.34); a test needs FP-d's rows |
| `st-relation-put` | does the value after a relation sign (`\equiv`, `mod`) steered stop a congruence slip · guided | a wrong residue or relation value | T13 congruence false lines 10 / 4 q (`div_big`), 2 consequential in 1 q | W 12 / 7 q; R 22 / 16 q; every value right | A: 6 q (`div_big` 2783, 4138, 565, 9520; `simplify_surd` 3480, 9937) against `stack`; B: 13 DeepMind q, 2 seeds (m1: 4 MATH q live, 0 lost) | **finds only, cannot pass here**: by reach from the first false line it reaches 4 q (3 after the drop rule), not 6; 0.25 at 4 seeds at f 0.5, 0.11 at f 0.3 (assumed f, leave-one-out p, mean 0.33); a test needs FP-d's rows |
| `st-stream-act` | do the stream loop detectors acting earlier save tokens without a right answer lost · own | the stack's close acts a median 800-2,000 tokens after a loop's onset (L11) | T13: 0 answers whose result a later close changed | W 13 / 8 q, R 21 / 16 q (7 of 10 sources replayed) | B: 12 DeepMind q; the 8 q where it acts on a miss, for tokens and right answers kept; m1: 2 MATH q live, 0 lost | **trade-off and tokens only** (no gain case on record); in no gain stage |
| `st-glued-equals` | a value after a glued `)=` token steered · guided | a slip after a glued `=` | T13: 0 consequential false lines at a glued `=` | 0 on 16 W and 8 R answers (6 of 10 sources) | B only | **trade-off only** |
| `st-two-eval` | refuse a put the second evaluator reads otherwise · safety | a put with two readings | T13: 14 puts with two readings, none caused a wrong answer | one refusal on W (`div_big-535`), one on R (6 of 10 sources) | B only (m1: 101 refusals, 0 lost) | **audit and trade-off only**; in no gain stage |
| `best` (= `bx-best` for its PC part) | the stack + the convention + `--verified-candidate-close` + `--wrong-path check` (+ the fence on MATH): the combination · all classes | the union of its points' cases | m1: 16 of 16, 0-0 against control and stack (MATH, no gap) | W 0 / 31; R 10 / 8 q (its vcc and wrong-path acts; the convention fires at the first token of every answer) | DeepMind: the trusted-form rows of FP-a; MATH: FP-c | **needs a first pass** |
| `best-route` (= `bx-best-route`) | `best` + `--system-route` · + written | as `best`, plus one fixed computation answered at once | as `best` | route (a) would write the 2 trusted W questions at once and be refused on the other 13 (an inference from route (a)'s reading, not replayed on W; the stock replay: 48 of 76 answers refused, 24 written) | as `best` | **needs a first pass** |
| `bx-route` | audit: zero wrong written answers; the gain is control's miss rate on the rows it writes · written | one fixed computation the plain model loops on or slips | round 9 control: `mixed_longer` 5 of 10 q, `mul_div_longer` 2 of 10 q | **audit: 6,000 of 6,000 unseen fixed-arithmetic rows written = gold, 0 wrong; 0 of 1,000 `linear_1d` rows answered** (`results/bed4/route-audit.txt`); on W: 2 q written, 13 refused (an inference: the fake-server replay ran on 3 sources only) | A: the 7 trusted-form plain misses here (`mixed_longer` 1391, 3480, 4125, 5053, 9951; `mul_div_longer` 1395, 5942) against `control`; then FP-a | **audit done (CPU)**; 0.89 to pass at 2 seeds (control leave-one-out, section 7); its live run on 7 rows is only a smoke (its gain is control's miss count) and the developer's call: the T21 waiver was for session 3 only and outside review round 5 has not run |
| `bx-vcc` | does a verified candidate closing the thinking end the plain model's loop on a value it already has · own | the model wrote the asked value, it checks true, and the loop goes on until `stuck` (kinds A, C) | round 9 control kind A 10 / 7 q, kind C 7 / 6 q; only 3 of those q are in a trusted form | W 0 / 31; R 10 / 8 q (right answers in `mixed_longer` / `mul_div_longer`, every candidate the gold): its B rows | A: the 7 trusted-form plain misses, reach unknown (their control text is on the developer's PC); B: 8 q; then FP-a + a CPU replay on control's text | **needs a first pass** (FP-a) |
| `bx-wp-check`, `bx-wp-silent`, `bx-wp-fact` | does stepping back on a path proved false (the check opened in the model's manner / silent / the fact alone) fix the slip · guided | a false closed equation or candidate in a trusted form that the model builds on | T13 D2 / D8: 1 q (`mixed_longer-9951`) on MIP text; control's own false lines unread (PC) | W 0 / 31 (`check`; `silent` and `fact` share its detector); it fired on no replayed answer here and "run only" in the integration gate, so its reach of 0 is not yet verified as a detector, not only a trust-gate effect | as `bx-vcc` | **needs a first pass** (FP-a), and a detector check on a constructed false line first |
| `bx-wp-sentence` | **hint comparison** against `bx-wp-check` (its token-stream twin), the last time (T26) | as `bx-wp-check` | as `bx-wp-check` | as `bx-wp-check` | the rows FP-a gives `bx-wp-check` | **comparison; needs a first pass**, or cut with T26 unrun (the developer's call) |
| `bx-conv` | the three points of `best` on control's base, DeepMind · all classes | the union | as `bx-vcc` | the convention fires at every first token; the rest as `bx-vcc` / `bx-wp-check` | as `bx-vcc` | **needs a first pass** |
| `bx-stack-all` | the nine single flags together on the stack: do they interact · all | - | - | the union of the `st-*` rows | the union of the `st-*` A rows (12 q) against `stack`, 2 seeds | **an interaction and trade-off check, in no gain stage**; waits on the read of the right answers `--loop-trim` trims (section 11) |
| `convention` | the writing convention: the readers' coverage on the thinking, and no right answer turned wrong · own | a reasoning step written in a form no reader reads | m1: on control's base 9 of 14 pairs lost (stuck, kinds C / F after the answer); with the stack under it (`best`) 0 of 16 lost; no plain miss on MATH L1-4 | fires at the first token of every answer (by construction) | needs reasoning rows where control misses: FP-c, FP-e; measured on the stack base (an `st-convention` arm, proposed, not built) | **needs a first pass**; a coverage and trade-off arm, not a gain arm |
| `convsys` | **hint comparison** against `convention` (its token-stream twin), the last time (T26) | as `convention` | m1: `convsys` 8 of 10, `convention` 5 of 14; paired 5 to 1 for the hint on 10 pairs (6 q): not beyond noise (6 of 6 needed), both on a base with no closer | - | measured once in m1 | **comparison: measured** (report to the developer under T26) |
| `tool`, `fence`, `open`, `open-cr` | the Sandbox (G9, G11): does a program the model writes (tool / fence) or a fence MIP opens (open; open-cr closes a repeated program) fix a step a hand method gets wrong · guided | a computation-heavy step (counting, enumeration, large arithmetic inside reasoning) the model's hand method gets wrong | none: m1 MATH L1-4 control 21 of 22; on control's base `tool` and `fence` lost 4 and 5 pairs (stuck meta-loops), `open` never opened (0 of 9), `open-cr` 0-0 | model code: not replayable here (never run on this PC); the Sandbox gate counted on m1 | FP-c, FP-e | **needs a first pass** |
| `final`, `bx-final` | the combination `select_best.py` chooses, against control on unread rows | - | - | - | `results/fresh-1127` is a random draw (its MATH 20 would be aced like m1's); replace by a miss-selected unread slice from FP-a / FP-c | **after the points are read** |
| `forced` | a block forced open with a sentence: a hint | - | - | - | - | **not run** (no hints; cut with T26) |

## 5. Loops, split by kind

Kinds as the loop census and the decide layer name them (`tools/igc/loop_class.py`). "Plain" = round 9's control misses where
General closed, by General's label on the same key (PC layer); "stored" = loops a close ended in the stored misses (MIP stack text).
Each kind gets the arm that handles it, and its rows are that kind's rows only.

| Kind | Plain model, round 9 (answers / q) | Stored misses, closed loops (answers / q) | Arm that handles it | Its rows in this bed |
|---|---|---|---|---|
| A, a true equation re-checked | 10 / 7 (`div_big` 5070, 5942, 9991; `div_remainder-5053`, `mixed_longer-5053`, `mul_div_longer-5942`; one L5) | thinking 5 / 4, answer 3 / 3 | the stack's loop close (against control); `bx-vcc` (a verified candidate closes it, control's base) | stack vs control: the A-kind plain misses here (4 q); `bx-vcc`: first pass FP-a (control's own text) |
| B, a doubt how the question reads | 17 / 10 (`simplify_surd` 4, `swr_p_sequence` 3, `conversion`, `div_big`, `mul_div_longer`) | thinking 3 / 2 (`simplify_surd`) | the stack's question line and quote; `--letter-count` for strings; L4 is not an arm (master plan L4: a fallback) | stack vs control (surd 3480, 9937, 2773; swr 3480, 9951) |
| C, a form choice for a value already found | 7 / 6 (`div_big` 1395, 1505, 2783, 4138; two L5) | thinking 6 / 5, answer 6 / 4 (`div_big`) | `st-closing-line` (the question's computed value before the close); `st-verified-close` would write the box but the trust gate refuses `div_big` | `st-closing-line` A (section 4) |
| D, a factor search | 4 / 4 (`div_big` 1395, 2783, 4138, 5070) | answer 1 / 1 | `st-factor-fact` (the gcd or smallest factor as a fact); the stack's `--algorithm-track` | `st-factor-fact` A (section 4) |
| E, a token run or a short sentence repeated | 1 / 1 (`simplify_surd-2773`); m1: control 1, the bare points 5 | thinking 3 / 2, answer 3 / 3 | the stack's early cycle and repeat check; `st-stream-act` acts earlier (tokens) | stack vs control (`stdmath-f615384f`, `surd-2773`); `st-stream-act` A and B (tokens, trade-off) |
| F, a contradiction or other | 5 / 3 (all MATH L5: out) | thinking 9 / 4, answer 3 / 2 | the loop close; `--wrong-path` where the contradiction is a false closed equation in a trusted form | none on this machine (L5 is the reserve; FP-e) |
| G, long division in the final answer | - (control has no answer close) | answer 4 / 3 (`div_big` 4138, 565, 9520) | the stack's answer close and `--answer-rewind`; `st-closing-line` puts the value before it | `st-closing-line` A |
| after the answer: a sentence about writing the reply | m1 control 1 of 22; the bare `convention`, `fence`, `tool`, `convsys` 20 of 56 | - | only the stack's closers (every arm with the stack lost 0 in m1) | not a point's case: it is why the points run on the stack base |

## 6. Where no stored row shows the gap: first passes

A row source with no record of the plain model failing is a hypothesis until a first pass measures it. Each first pass runs the
reference arm only, two seeds, and selects mechanically before any text is opened (bed 3 section 6: only the score bit and the
finish are read): a row enters an arm's part A when the reference missed it in at least one seed **and** a CPU replay of that arm's
flags on the reference's own text (`bed4_reach.py`, free) shows the arm acting there. This is the step bed 3 lacked: the arm's reach
is read on the plain model's text, not on MIP's. Costs on the L4 at 36 in flight: 163.7 tok/s, 3.95 CU per million tokens (session-3
plan 0b); tokens per answer are the stack's family means on record (`dm_mixed_longer` 7.3k, `dm_mul_div_longer` 10.9k, `dm_div_big`
17.2k, `dm_simplify_surd` 22.3k, `dm_swr_p_sequence` 8.2k; MATH L1-4 3.8k for control in m1), the same for control (an assumption:
round 9's control used 3.42 M tokens against General's 3.45 M on the same 240 answers).

| First pass | Source (on this machine?) | Reference, answers | Plain model's rate on record | Serves | Tokens, CU, L4 minutes |
|---|---|---|---|---|---|
| FP-a | unseen `dm_mixed_longer` 60 + `dm_mul_div_longer` 40 (module files kept by bed 2: yes), round 9's prompt line | `control`, 100 x 2 = 200 | round 9 control missed 5 of 10 `mixed_longer` and 2 of 10 `mul_div_longer` questions (with this prompt line) | stack vs control (unread rows), `bx-route` (route (a) writes every row of these two families at once: its gain is control's miss rate there, its risk the audit's), `bx-vcc`, `bx-wp-*`, `bx-conv`, `bx-best*`: every control-base arm needs a trusted form, and these two families are fixed arithmetic | 1.75 M, 6.9 CU, 178 min |
| FP-b | unseen `dm_linear_1d` 40 (yes), bed 2's neutral line | `control`, 80 | none (bed 2 never ran) | the only other trusted form; if control misses under 5 rows, linear equations are dropped as a gap source for `bx-vcc` / `bx-wp-*` | about 0.24 M (3k an answer, assumed), 0.9 CU, 24 min |
| FP-c | every unseen MATH-500 L3-L4 question (about 97; `math500/test.jsonl`: yes) | `control`, about 194 | m1: 1 of 22 at L1-4 (one loop after the answer) | `convention` (reader coverage, no right -> wrong), `tool` / `fence` / `open` / `open-cr` (G9: a program pays), `convsys` and their final stage; expected under 10 missed questions: then MATH-500 cannot carry these gains and FP-e is needed | about 1.0 M (5k), 3.9 CU, 102 min |
| FP-d | unseen `dm_div_big` 80 + `dm_simplify_surd` 15 + `dm_swr_p_sequence` 15 (**no**: needs the DeepMind tarball, 2.33 GB, md5 `c5f9590beaf2d2445b55240ce0dab9a5`; a network fetch, the developer's approval as for bed 2) | `stack`, 110 x 2 = 220 | the stack missed 4 of 15 `div_big` questions in frozen10; round 9 control missed 7 of 10 `div_big`, 7 of 10 `simplify_surd`, 4 of 10 `swr` | the stack-base points (`st-closing-line`, `st-factor-fact`, `st-loop-trim`, `st-suppress-wrong`, `st-relation-put`): their gain rows are the stack's misses, which sit in `div_big`; the claim slice of bed 3 section 6 | about 3.67 M, 14.5 CU, 374 min |
| FP-e | the same tarball's composed modules (e.g. `numbers__gcd_composed`, `numbers__div_remainder_composed`, `algebra__linear_2d_composed`, `polynomials__evaluate_composed`): multi-step questions with the generator's answer as an oracle that is not the code under test | `control`, 2 modules x 30 x 2 = 120 | none | reasoning questions for `convention`, the Sandbox arms and `--wrong-path` beyond one fixed computation; costs no second fetch | about 0.9 M (7.5k, assumed), 3.6 CU, 92 min |

FP-a, FP-b and FP-c need nothing new and can run in the next session; FP-d and FP-e wait on the tarball. MATH level 5 is never opened
(the reserve). A word-problem set where a program pays (for example GSM-Hard) is not on this machine; it is listed for the developer,
not fetched: installing or downloading needs his approval.

## 7. Size by power

`scripts/pc/bed4_power.py` (bed 3's model computed exactly: each (row, seed) pair draws the baseline's miss with p and the arm's with
p (1 - f); the rule is `select_best.py`'s, a lead of at least 2 and a one-sided sign test p < 0.05; output `results/bed4/power.txt`).
Rows needed for an 80 % chance to pass:

| p (baseline miss share on the rows) | 2 seeds: f = 0.07 / 0.3 / 0.5 / 0.6 / 0.75 | 4 seeds: same |
|---|---|---|
| 0.3 | >400 / 156 / 53 / 36 / 22 | >400 / 78 / 27 / 18 / 11 |
| 0.5 | >400 / 74 / 27 / 19 / 12 | >400 / 37 / 14 / 10 / 6 |
| 0.7 | >400 / 38 / 15 / 11 / 8 | 292 / 19 / 8 / 6 / 4 |
| 0.9 | 193 / 18 / 9 / 7 / 5 | 97 / 9 / 5 / 4 / 3 |

Fix rates on record (f), each with its source; where none exists the arm's row says "assumed":
- the stack against control: round 9, General right on 51 of 68 answers control left `stuck` (0.75; PC layer);
- `--closing-line`: the live look of 2026-11-25, 3 of 5 rows right where frozen10's answer was wrong (0.6 on 5 rows, no paired
  control; Colab L4);
- `--loop-trim`: stage-3 fork 3C, 15 -> 16 right of 30 (net +1 of 15 misses, 0.07; mixed build);
- `--answer-rewind` (in the stack): stage-3 fork 3B, 6 -> 7 of 16;
- `--verified-close`: frozen10 fork, 3-4 of 5 forced answers turned right, all form changes on `div_big`, 0 under the hedge + decimal
  convention; today the trust gate refuses those questions, so the rate does not apply.

**Each arm on its own rows, corrected (2026-11-28).** The first computation (`p_pass_rows` with the stored miss shares) gave the stack
1.00, `st-closing-line` 0.72, `st-suppress-wrong` 0.36 and `st-relation-put` 0.35 at 4 seeds and `bx-route` 1.00. Those are upper sides:
`p` keeps the miss that selected the row, so it has no regression to the mean, and control's p of 0.75 on round 9's rows is contradicted
by its record (checked by the master agent: `mip-work/bed3/pool.json` `r9_control_partial` has control `stuck` on 1 of 2 samples of
`mixed_longer` 1391, 3480, 4125 and 9951; its `wrong` field reaches 4 with 2 samples, so its meaning is unverified and only `stuck` is
used). The stack itself misses `div_big-4138` (8 of 10 answers), 5070 (3 of 4), 9991 (2 of 4) and `swr_p_sequence-3480` (2 of 4), and
`--closing-line`'s f 0.6 has no paired control on rows whose mean p is 0.47. Recomputed (the audit and the master agent report these figures;
`bed4_power.py` now prints the alternatives, `results/bed4/power.txt`):

| Arm | Chance to pass, recomputed |
|---|---|
| stack vs control, 2 seeds | 0.81-0.98 with control's rates from `pool.json` and the stack's own; at control miss 0.75 / 0.5 / 0.35 with the stack's measured rates: 2 seeds 0.99 / 0.59 / 0.18, 4 seeds 1.00 / 0.89 / 0.34 |
| `st-closing-line`, 4 seeds | 0.59 / 0.36 / 0.19 / 0.08 at f 0.6 / 0.45 / 0.3 / 0.15 (leave-one-out p) |
| `st-suppress-wrong` / `st-relation-put`, 4 seeds | 0.26 / 0.25 at f 0.5; 0.11 / 0.11 at f 0.3 (leave-one-out p) |
| `bx-route`, 2 seeds | 0.89 (control leave-one-out) |

`bed4_power.py` with the per-row inputs written in it gives the same `st-closing-line`, `st-suppress-wrong`, `st-relation-put` and
`bx-route` figures; for the stack it gives 0.79-0.96 (control from `pool.json`, leave-one-out to smoothed) and 0.99 / 0.58 / 0.15 at 2
seeds, 1.00 / 0.88 / 0.29 at 4: within 0.05 of the audit's, whose per-row stack inputs were not recorded; no conclusion changes.

The pass rule counts (row, seed) pairs, so at 4 seeds a pass can rest on 2 questions of one family. Constants with no sound source,
named: control's 0.75 (the share General fixed of control's stuck answers, used as control's miss share), `--closing-line`'s f 0.6 (3 of
5 rows, no paired control) and the drop rule's window of 8 tokens before to 40 after a first false line (written before any row was
chosen, but from no measurement). Every arm on first-pass rows is compared with a fresh reference on the same rows and seeds, never
with the first pass itself (selected misses regress to their mean; bed 3 section 6).

So: the stack against control is testable at about 0.8-0.98 and finds only (development rows); `st-closing-line` finds only; the
other points cannot pass on their stored rows; `st-loop-trim` at f 0.07 cannot pass on any bed this size and is measured for its
trade-off and tokens only; an arm with no rate on record is sized at f 0.5 (27 rows at p 0.5, 2 seeds).

## 8. One session for every ready test: two options (the developer has not chosen)

The four-VM sketch first written here is withdrawn (the audit, 2026-11-28): it spent about 14 CU on stages its own numbers say cannot
pass, ran the trade-off (L4-4) before any gain, had no gating between stages, and its L4-3 token total did not reproduce (the plan's own
family means give about 2.78 M, not 3.00 M). The rule (`AGENTS.md`, "One Colab session carries every test that is ready") stands: every
ready test in one session, in stages, the cheapest first, **each stage starting only if the one before passed**. Rates: the L4 at 36 in
flight, 163.7 tok/s, 3.95 CU per million tokens, 0.425 CU per 11-minute setup (section 6; session-3 plan 0b). Results are reported per
class of answer (the model's own, guided by software, written by software).

| Option | Stages, in order | Tokens | CU | L4 time | What it can say |
|---|---|---|---|---|---|
| **A** | `fb` (the fork bank: 6 stored prefixes x 3 arms x 4 samples); FP-b (control on 40 unseen `linear_1d`, 2 seeds); FP-a (control on 100 unseen `mixed_longer` / `mul_div_longer`, 2 seeds); the stack against control on the 18 stored plain misses, 2 seeds | 3.04 M | 12.4 | about 5.2 h on one L4, or about 2.6 h on two (+0.43 CU) | the first passes measure where the plain model fails; the stack part **finds only** (development rows, guided class) |
| **B** | `fb`; FP-b; FP-a; then, in the same session, the stack and a fresh control on FP-a's score-selected misses (about 38 q expected x 2 seeds x 2 arms) | 3.33 M | 13.6 | about 5.7 h | unread rows: a **claim slice**, of the guided class only |

Optional additions to either: FP-c (control on 97 unseen MATH L3-L4) +3.8 CU; a labelled "finds only" `st-closing-line` stage on its 8
rows +4.1 CU. Not in either: `st-suppress-wrong`, `st-relation-put`, `st-factor-fact` (they cannot pass on stored rows; FP-d), the
trade-off arms `st-stream-act`, `st-two-eval`, `st-glued-equals`, `st-loop-trim` and `bx-stack-all` (no gain stage; `st-loop-trim` and
`bx-stack-all` also wait on the read of the right answers it trims, section 11), `bx-route` live (an open decision, section 11).

**Option B's rules, fixed here before any text is read:**
- **Selection on the VM.** A stage selects FP-a's misses from the score bit and the finish only (no text is opened): a question enters
  when control missed it in at least one of its 2 seeds. This selection step does not exist yet and must be built and tested on the PC
  before the session.
- **Cut answers.** An answer still in flight when a stage's budget cuts it is biased toward loops, so it is neither dropped nor
  scored as it stands: it is rerun with `--resume`; if it is still unfinished at the stage budget, it counts as a miss and is reported
  apart (cut answers per arm, beside the score).
- **Minimum yield.** Fewer than 7 selected questions: the stack stage does not run and the VM stops; 7 to 12: it runs at 4 seeds; 13 or
  more: at 2 seeds. Source: `bed4_power.py` (`results/bed4/power.txt`, "Option B minimum yield"): the rows needed for an 80 % chance to
  pass at control miss share 0.48 (round 9 control's `stuck` share on the 7 trusted-form misses of these two families, leave-one-out)
  and the stack's f 0.75 (round 9, 51 of 68).
- **The claim rule.** A claim needs both the rule score and the API reader's corrected score (`tools/igc/answer_check.py`) to pass
  `select_best.py`'s rule; the reader runs on this PC after the pull, never on the VM.

Then, on this machine: `select_best.py`'s comparisons; the CPU replay of `bx-vcc`, `bx-wp-*`, `bx-route`, `st-closing-line` and
`convention` on FP-a / FP-b / FP-c's control text (free), which gives each control-base arm its own A rows; the API reader.

## 9. The nine-item report (draft, for whichever option the developer chooses; his approval before any run)

1. **How many:** per the option chosen (section 8). Option A: `fb` (6 fork rows x 3 arms x 4 samples), FP-b 80, FP-a 200, the stack
   against control 72 (18 stored questions x 2 seeds x 2 arms): 352 answers + `fb`. Option B: `fb`, FP-b 80, FP-a 200, then about 152
   (about 38 selected questions x 2 seeds x 2 arms; 4 seeds at 7 to 12 questions; not run under 7). FP-c adds 194, the `st-closing-line`
   stage 64 (8 x 4 x 2).
2. **Sets:** DeepMind Mathematics v1.0 module files already on this machine (`extrapolate/arithmetic__mixed_longer`,
   `extrapolate/arithmetic__mul_div_multiple_longer`, `interpolate/algebra__linear_1d`; unseen rows drawn by `bed4_rows.py`, seeds
   `bed4-fp-<module>`); MATH-500 levels 3-4, every question not in stored work (97); the stored development rows of round 9, token-channel,
   frozen10 and p24 (`dm_div_big`, `dm_simplify_surd`, `dm_swr_p_sequence`, `dm_mixed_longer`, `dm_mul_div_longer`) and one MATH L2
   question of session 3; ids in `results/bed4/ids.json`, rows in `C:\Users\top00\mip-work\bed4\`.
3. **Difficulty:** first passes: unseen rows of modules where round 9's control missed 50 % (`mixed_longer`) and 20 % (`mul_div_longer`)
   of the questions, `linear_1d` unmeasured, MATH L3-4; stored rows: questions the plain model or the stack missed on record.
4. **Kind:** arithmetic (one fixed computation: every DeepMind row but `swr_p_sequence`, which is probability on strings), linear
   equations, MATH L3-4 (algebra, number theory, counting, geometry, precalculus, intermediate algebra, prealgebra).
5. **Expected time:** Option A about 5.2 h of generation on one L4 (3.04 M tokens at 163.7 tok/s, the card smoke's rate at 36 in
   flight), or about 2.6 h on two; Option B about 5.7 h (3.33 M); plus 11 minutes of setup per VM; longer if control loops longer than
   the stack's family means (round 9's control ran close to them) or a VM is refused at start (session 3's m2-m4 were).
6. **Cards:** Colab L4 (sm_89, the W4A8 build), one or two; the L4 by the session-3 card rule (3.95 against the A100's 9.12 CU per
   million tokens). Expected: Option A 12.4 CU (+0.43 for a second VM), Option B 13.6 CU; FP-c +3.8, the `st-closing-line` stage +4.1.
7. **Engine and build:** llama.cpp `1deefcca3` + the MIP channel patch, built for sm_89 only; Qwen3.5-4B NVFP4 (AxionML) GGUF, KV q8_0,
   `--no-cache-idle-slots -cram 0 --prio 2`, a slot for every answer in flight; label **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**;
   the Python MathBackend on the VM (session 3, 0a).
8. **What and why:** (a) where the plain model fails on unseen rows of each arm's case (FP-a, FP-b; FP-c if added), so every arm of
   the next session gets rows where its case occurs, chosen by score bit and a CPU replay on the plain model's own text; (b) Option A:
   whether the stack turns the plain model's recorded misses right (18 stored rows: development, one fixed computation, so it finds,
   in the guided class); Option B: the same on FP-a's unread misses against a fresh control (a claim slice of the guided class);
   (c) the fork bank's trade-off on right answers; (d) if added, `st-closing-line` on its 8 rows, labelled "finds only". Every result
   is reported per class of answer (the model's own, guided by software, written by software), never pooled; a right answer lost stops
   an arm.
9. **Flags of every arm** (every arm also carries the record-only set `--channel --stream-detect --unified-detect --loop-onset
   --sandbox-gate --exact-score`, which only counts):
   - `control`: none (the model alone through the channel).
   - `stack`: `BEST_STACK`: inline values (`--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join
     --guard-progress`), the loop closers (`--loop-close` puts `</think>` on a thinking loop; `--answer-close` ends a loop in the
     answer; `--early-cycle --shape-cap 1024 --cover-cap 32768`), `--think-only` (steer in the thinking only), `--question-quote` and
     `--question-line` (the question's own words and its fixed computation in the thinking), `--approx-put`, `--answer-rewind 2`,
     `--letter-count`, `--long-value`, `--closed-equation`, `--algorithm-track`, `--repetend`, `--steer-needed`.
   - `st-closing-line`: `stack` + `--closing-line` (at a loop close the question's computation and its value as the last line of the
     thinking, then the close).
   - `st-suppress-wrong`: `stack` + `--suppress-wrong` (the tokens of a value software knows is wrong are lowered at an `=`).
   - `st-relation-put`: `stack` + `--relation-put` (the value after a relation sign steered).
   - `st-factor-fact`: `stack` + `--factor-fact` (a factor search gets the gcd or smallest factor as a fact).
   - `st-loop-trim`: `stack` + `--loop-trim` (repeated rounds trimmed before `</think>` at a loop close).
   - `st-stream-act`: `stack` + `--stream-act` (the stream's loop detectors act at the onset instead of only counting).
   - `st-two-eval`: `stack` + `--two-evaluators strict` (a put the second evaluator reads otherwise is refused).
   - `bx-stack-all`: `stack` + the nine single flags together (`--stream-act --glued-equals --closing-line --two-evaluators strict
     --relation-put --suppress-wrong --factor-fact --loop-trim --verified-close`).
   - `bx-route`: `--system-route` (a question that is one fixed computation read exactly is answered by software at once; a verified
     value written; a false answer sent back with its reason).
   - `fb` (`scripts/colab/run_fork_bank_1126.sh`, `B_ARMS='base treat write'`): each stored prefix cut at a verified candidate;
     `base` continues it unchanged, `treat` closes the thinking there (`--verified-candidate-close`: the model answers its own verified
     value), `write` has software write that value; the rest runs under the stored arm's own flags.

## 10. Assumptions (flagged)

1. Round 9's control misses come from a partial list (stuck answers, and wrong answers beside a General close); the loop kind of a
   control miss is General's close label on the same key, not a reading of control's own loop. Its records are on the developer's PC.
2. The replay's text after an act is the stored text of a MIP arm (or, for m1, of the arm itself): reach is where an arm can act on
   such text, not on the plain model's text, except where a first pass supplies that text (section 6).
3. The stand-in tokenizer (greedy encode) is used for the replay; an act's place is read with a 32-token margin (section 3).
4. Tokens per answer: the stack's family means on record, the same for control and every arm; the L4's 163.7 tok/s was measured on
   the MATH pilot's workload, at 36 in flight.
5. Fix rates: only the stack (0.75), `--closing-line` (0.6 on 5 rows, no paired control), `--loop-trim` (0.07) and `--answer-rewind`
   have one on record; every other arm is sized at an assumed 0.5.
6. The first passes' expected yields assume round 9's per-family miss rates (PC layer, the single-number prompt line) hold on unseen
   rows of the same modules on the Colab L4.
7. Development rows: every stored row named here was read before (T13 read every wrong answer; rules were written from token-channel and
   frozen10). Part A and B on them find gains and faults; a claim needs first-pass rows nobody has read.
8. `dm_div_big` 535, 565 and 9520 are form misses that the hedge + decimal convention scores right (bed 3): a gain there is a change of
   form, reported under the exact strict scorer and the convention side by side.
9. The route (a) audit draws rows the model never saw; it audits software's own answers against the generator's gold, not a model run.
10. Session 3 m1 is the final pull (303 answers; its `pc` stage ended `failed -15` with every arm cut): each arm finished 9 to 22 of
    its 40 answers, so its pairs are partial.
11. Constants with no sound source (section 7): control's 0.75, `--closing-line`'s f 0.6, the drop rule's window (8 tokens before, 40
    after a first false line). They size and select; no result rests on them.

## 11. The audit of 2026-11-28: what is checked, what is open

Provenance: "checked by the master agent" or "the audit reports", as each item says; the loop-trim recount, the record-only proof, the
stream-act definition and the approx-reader test were run by the agent that wrote this section (CPU, this laptop).

- **The loop trim's record (fixed).** Under `--loop-trim`, a trim made before a question quote steered under `--channel` (every
  question read as one fixed computation) left no event, so `bed4_read.py`, `bed4_rows.py` and `integration_gate.py` counted 2 W
  answers / 1 q and 0 R. `tir4b` now records it (`loop trim`, `cut_tokens`), every counter reads `tir4b.loop_trim_cut`, and a unit test
  fails on the old code. Record-only, proved: two jobs (`st-loop-trim--p24-a`, `--p24-b`, 4 answers) replayed with the old and the
  fixed `tir4b` on the same inputs give byte-identical text and out_ids; the fixed run adds one `loop trim` event to 3 answers and
  changes no other event. Over all 76 answers (the first replay against the fixed one, run while the CPU was also busy with two other
  replays and the unit suite), 72 are identical in text, out_ids and every event but `loop trim`. The two jobs that hold the other 4
  (tc-miss1-a, tc-miss1-b) were replayed again, the old code once more and the fixed code on a quiet CPU: `dm_div_big-5070#1` and
  `dm_mixed_longer-9951#0` are then identical (a channel plan had arrived late under load); `dm_div_big-5070#0` differs between two runs
  of the old code itself; `dm_div_big-1395#0` has no trim, so the changed lines never ran for it, and it parts at a stream step back
  (token 376 or 814) where the stack replay, without `--loop-trim`, also has 376. All four are the replay's timing, not the record. The
  recount on all ten sources: W 22 answers / 12 q and R 24 answers / 18 q, 23,747 tokens cut, 44 of the 46 trims recorded as `loop trim` events (2 on a plain `loop close`); `bed4_read.py` on the fixed replays gives the same (`results/bed4/reach.json`, `reach.txt`), and it equals (the master agent's own diff against the stack replay: W 22 / 12 q,
  R 24 / 18 q).
- **A gate on `st-loop-trim` and `bx-stack-all`.** The trims on right answers are acts on right answers: each must be read before
  either arm runs (`AGENTS.md`, the A100 gate's "every such act read and understood"). Their ids (answer text stays outside the
  repository): `dm_div_big` 245#0, 245#1, 5398#0, 5398#1, 8575#0, 8575#1, `dm_mixed_longer` 243#0, 243#1, 2628#0, 5377#1, 8538#1, `dm_mul_div_longer` 244#0, 2638#0, 2638#1, 7944#0, 7944#1 (frozen10 a); `dm_div_big-2783#0` (tc-dev1-b); `dm_div_big-5070#0` (tc-miss1-b); `dm_div_big-535#1`, `dm_mul_div_longer-8068#1` (frozen10 a2); `dm_div_big` 7616#0, 9520#0 (frozen10 a3); `dm_mixed_longer-9951#0` (tc-miss1-a); `dm_simplify_surd-9937#1` (p24 b).
  **Read 2026-11-28** (an Opus subagent, `mip-work/bed4/trim-read/`; the master agent spot-checked the dump): all 24 trims on right answers / 18 q (`div_big` 11 / 8, `mixed_longer` 6 / 5, `mul_div_longer` 6 / 4, `simplify_surd` 1 / 1) are `loop trim` events that cut only repeats: every removed character equals the one a loop period earlier (periods 26-654 characters, 5-41 rounds removed; the cut text rebuilt from the stack replay of the same answer), so nothing that one kept round does not hold was removed; the final value is in the kept text in 24 of 24 (in 4 answers / 4 q only in software's lines). Not shown by a replay: what the model writes after a trim (only a live paired run). Open: `dm_mixed_longer-9951#0`'s trim replay dropped the question line the older stack replay applied (aligned by a 65-token offset; cause not found). The gate is met for these 24. The integration gate passed on `d4efd8b` (2026-11-28, run by the master agent: 46 flag sets, 4,065 s, log `mip-work/gate-d4efd8b.log`).
- **`st-stream-act`'s count depends on the definition.** The `algorithm_track` step-back stream actions are the stack's: `stack` alone
  makes the same ones in the same replay (8 W and 18 R events on the 7 sources). The arm's own acts (a loop detector: `early_cycle`,
  `repeat_cycle`, `line_back`): W 13 answers / 8 q, plus 1 answer whose only act is a `stream action refused`; R 21 / 16 q. Counting
  every event of kind `stream action` instead gives W 14 / 9 and R 25 / 17 (the master agent's count), and with the refusals W 15 / 9.
- **Closed 2026-11-28, the misread hazard: every value reader now refuses a decimal glued after what ends an operand** (mip-research#27). The rule,
  from the notation: a decimal written with no digit before its point (`.5`) is a number only where an operand may begin (the start,
  after an operator, a relation or an opening bracket); right after a digit, a closing bracket, brace or bar, `\rfloor`, `\rceil`, a
  factorial's `!` or a degree sign, with or without a space, `X.5` has no single reading (a product with 0.5, digits glued to a power,
  a degree's number run on, or a full stop and a new number), so no value is put or checked on it. One shared point,
  `mathexpr.point_after_operand`, called by the mathexpr and exactexpr tokenisers (so the `=` reader, inline calc with and without
  `--mathbackend`, the approx reader, the closed-relation reader's evaluation) and by the start scans of `mathexpr.expression_before`
  and `unified_detect._start_refused` (so `(2+3) .5 + 1` does not fall through to the tail `.5 + 1`); `second_eval` holds its own copy
  (it shares no parsing code). Also closed: `90^\circ.5` was read 90.5 by mathexpr (the degree sign was dropped and the two numbers
  joined), and the second evaluator read `(2+3).5`, `\frac{1}{2} .5` and `|-2|.5` as products. Still read: `.5`, `-.5`, `x = .5`,
  `3 \cdot .5`, `(2+3) \cdot 0.5`, `|.5 - 1|`, `\sin .5`. Not covered by this rule and left as it was: `2^3.5` (a digit before the
  point; exactexpr reads the exponent 3.5). Test: `tools/test_igc_glued_point.py` (9 tests; on the old code 7 fail; the two that
  pass guard the forms still read and the closed-equation reader, which reads integers only). **The whole unit suite on the fixed tree
  is owed:** on the old code 1,780 tests pass (71 skipped); on the fixed tree the run was stopped by the harness for low memory with no
  failure up to then, and the test modules that reach the changed readers pass (32 modules that import them: 684 tests OK, 1 skipped; 40 further modules that reach them through tir4b and the other readers: 452 tests, 1 error, `test_i9_wiring` ClosingLine, whose stub lacks `queue_steer`, and which fails the same way on the old code when its module runs alone, so it does not come from this change); until the whole suite passes on the
  fixed tree, the gate before a stack stage is not met. Value events on record the rule refuses (the fixed tokenisers run on every stored expression):
  live runs 0 of 74,552 (`results/` 25,749 / 185 q, `keep-2026-11-25` 48,108 / 233 q, the 73,857 above; `l4-session3` pulls 695 / 5 q);
  CPU replays 10 of 236,795, all the one text of `dm_div_big-2783#0` in the ten tc-miss1-a replays.
  The replay (`bed4_reach.py`, job `stack--tc-miss1-a`, 10 answers; the old code at `646e592` and the fixed code, one after the
  other on this laptop): at `dm_div_big-2783#0` the put on the glued text is gone, and the stored text that follows (`0.77 \times 10^{-5} =`)
  gets its `=` value 0.0000077 (right; 1,648 events either way); the earlier join, software's approx value `7.698423489 \times 10^{-5}`
  followed by the stored `.71`, is still the fake server's text and is now read by nothing. 7 answers are identical in text and events;
  `dm_div_big-5070#0` and `#1` differ at approx puts on `1/\ln(1237763)` and `11294 / 2475526` (no glued point; the fixed reader reads
  both), where a channel plan arrived or did not (the fake server logged 32 and 45 missed plans; the old code's run also differs from
  its own earlier replay at `5070#0`): the replay's timing, not the rule (neither run's 5070 text has a position where the rule
  applies; the one extra event in the fixed run's `5070#0` is a steered value on the model's own `1/7`). Only `stack--tc-miss1-a`
  was replayed again; the other nine tc-miss1-a replays and `results/bed4/reach.*` still hold the old event. Inputs, outputs and
  scripts: `C:\Users\top00\mip-work\bed4\reach-gluedfix\`.
  The record of the finding, as first written: at `dm_div_big-2783#0`
  (tc-miss1-a), in every stack-base replay, the approx reader read `7.698423489 \times 10^{-5}.71 \times 10^{-5} / 2.22` and put a value
  on it. The text is the fake server's: after software's steered value, the one-step ban on a digit took the stored digit token and the
  server offered the next stored token, a `.` and digits, so software's value and the rest of the stored number were joined (the same
  join occurs earlier in that answer). The reading is the readers': tested on the PC, the approx reader reads `10^{-5}.71` as 7.1 x
  10^-6, `2^{3}.5` as 4 and `(2+3).5` as 2.5, and the `=` reader reads `(2+3).5 =` as 2.5; the ban after a value holds digits, `/` and
  scale words, not a `.`. Such a text has no standard reading, so a put on it breaks "true under every reading". **Possible live, 0 on
  record:** no value event in the 31 stored record files of live runs (`results/`, `keep-2026-11-25`; 73,857 value events with an
  expression) has an expression with a decimal glued after `}` or `)`. Whether it blocks is the master agent's call on that number; if
  it does, it gates every stage that runs the stack: Option A's stack against control, Option B's stack stage, and `fb` (it runs the
  stored stack flags), until the readers refuse a number glued after a closing brace or bracket (a fix from the notation, with a test)
  and the stack replays are read again.
- **Values (the audit reports).** Every own act of every point arm is right; stack 17,575 values, 17,552
  right, 0 wrong, 23 not read exactly by the audit's evaluator (17 congruence forms, 6 transcendentals); the 86 first left unread, read
  by hand: all right; the 6 `long division factor` values first flagged, read in context: all right.
- **Rows and W (the audit reports; the flag sets checked by the master agent).** Section 3 and section 4: every testable-now row is
  development; 4 of `st-closing-line`'s 8 A rows have no record of control failing; W leaves out the `l4-smoke/s2` and
  `l4-session2/2` misses on 535, 565, 9520; p24 b ran with `--channel --relation-put --suppress-wrong`, p24 c with `--channel --execute
  --loop-block`, the token-channel `a` arms with no channel.
- **Round 9's control records are not on this machine.** `results/round10/replay_gate.py` read them from the developer's other PC
  (`C:/Users/xenod/mip-work/a100`, `r9a-ctrl`, `r9b-ctrl`, ...). **Not available** (developer, 2026-11-28: that PC cannot be reached). So
  `bx-vcc`, `bx-wp-*` and `st-closing-line` are not replayed on control's own text, and control's miss rates come from the live control
  first pass (FP-a, FP-b) instead; until then the partial `stuck` list is the only stored control rate, and FP-a is sized without it.
- **Reachable again (2026-11-29, ERRATA MR-55):** the repository now runs on that PC; the records are at `C:/Users/xenod/mip-work/a100/pc/` (`r9a-ctrl`, `r9b-ctrl`, ...), so the replay on control's own text can run there.
- **Open decisions for the developer.**
  1. ~~Fetch the DeepMind tarball (2.33 GB) for FP-d and FP-e?~~ **Approved** (developer, 2026-11-28); streamed once, only the
     `interpolate/` and `extrapolate/` module files kept, outside the repository (`mip-work/dm-v1.0-full`, by `scripts/pc/dm_stream.py`): the stream's md5 matched
     (`c5f9590b...`, 2,333,082,954 bytes); 71 files (56 interpolate, 15 extrapolate, 53 MB, 17 `*_composed`), each sha256 in its
     `stream.log`; FP-d's three: `extrapolate/arithmetic__div_big` `c992096b...`, `interpolate/arithmetic__simplify_surd` `d3e4dbfc...`,
     `interpolate/probability__swr_p_sequence` `2d87d913...`; the files bed 2 used are byte-identical to its copies. **Drawn 2026-11-28**
     (`scripts/pc/bed4_fp_de.py`, its rules written before any row was read; ids, modules and counts only in
     `results/bed4/ids-fp-de.json`, the rows outside the repository in `mip-work/bed4/firstpass/fp-d`, `fp-e`; 706 stored ids excluded):
     FP-d `div_big` 80, `simplify_surd` 15, `swr_p_sequence` 15 (bed 2's neutral line: the stack's frozen10 misses were recorded under
     it). The trust gate trusts none of the 110 (`div_big` 80 `route (a) verbal`, `simplify_surd` 15 `fixed surd or power`,
     `swr_p_sequence` 15 `not read`) and route (a) answers none: on FP-d the stack-base points act, the gated acts cannot.
     FP-e: 30 rows of each of the four candidates, counted on the questions alone: in all four the gate reads every question as
     `not read` (0 trusted), route (a) answers 0, and the rule scorer reads every gold right. So the rule's last step (the most
     trusted rows) did not tell them apart, and its tie order chose `numbers__gcd_composed` and `numbers__div_remainder_composed`.
     **No gated act (`--wrong-path`, the closes) can act on FP-e as the gate stands**: FP-e serves `convention` and the Sandbox
     arms only; the plan's "`--wrong-path` beyond one fixed computation" use needs the gate to read a composed question first.
  2. Run `bx-route` live before review round 5? Live it is only a smoke; its gain is control's miss count on the rows it writes.
  3. Add FP-c (+3.8 CU)?
  And the choice between Options A and B (section 8).

---

# ชุดทดสอบที่ 4 ชุดแยกตาม arm: แต่ละ arm บนแถวที่กรณีของมันเกิดขึ้นจริง (2026-11-27)

แผนแม่บท T27 (แทน [ชุดที่ 3](2026-11-27-miss-bed-plan.md) โดยใช้กลุ่มข้อพลาด กฎ และแบบจำลอง power ของชุดที่ 3 ต่อ) ผู้พัฒนา (2026-11-27):
"หาชุดทดสอบที่สะท้อนกลไกที่ MIP ทำงานได้ของแต่ละ arm ที่ model เปล่าที่ไม่มี MIP ทำได้แย่ เพื่อให้มีช่องว่างที่ MIP พิสูจน์ได้ว่าช่วยจริง"
ไม่มีการรัน model ในหน้านี้: ใช้ CPU บน laptop เท่านั้น

> **แก้ไขเมื่อ 2026-11-28 ตาม audit** (หมวด 11 ระบุว่าข้อค้นพบใด master agent ตรวจแล้ว และข้อใด audit รายงาน) ทุกแถวที่ "ทดสอบได้ตอนนี้" เป็นแถว development ที่เก็บไว้
> ชุดนี้จึงหาได้แต่อ้างผลไม่ได้ และทุกแถวยกเว้น `swr` กับแถว MATH หนึ่งแถวเป็นการคำนวณตายตัวหนึ่งครั้ง ซึ่ง question line ของ stack steer ค่าเฉลย:
> แถวเหล่านี้วัด class "นำทางโดย software" โอกาสผ่านคำนวณใหม่โดยไม่รวมข้อพลาดที่ใช้เลือกแถว และใช้อัตราของ control ที่บันทึกไว้ (หมวด 7);
> `st-closing-line` กลายเป็น "หาได้เท่านั้น"; reach ของ `st-loop-trim` ถูกแก้ (bug การบันทึก แก้แล้ว); ร่างสี่ VM ถูกแทนด้วยสองทางเลือก
> (หมวด 8) อันตรายการอ่านผิดของตัวอ่านนิพจน์ ซึ่งพบใน replay ของ stack ปิดแล้ว: ตัวอ่านค่าทุกตัวปฏิเสธทศนิยมที่ติดหลังสิ่งที่ปิดตัวถูกดำเนินการ (หมวด 11)

Script (กฎของแต่ละตัวเขียนใน docstring ก่อนเลือกแถวใด): [`scripts/pc/bed4_reach.py`](../../scripts/pc/bed4_reach.py) (การ replay),
[`bed4_read.py`](../../scripts/pc/bed4_read.py) (arm แต่ละตัวทำงานที่ไหน และตรวจค่าของทุกการกระทำซ้ำ), [`bed4_rows.py`](../../scripts/pc/bed4_rows.py)
(แถว), [`bed4_route_audit.py`](../../scripts/pc/bed4_route_audit.py) (คำตอบที่ route เขียนเทียบเฉลยของชุดข้อมูล), [`bed4_power.py`](../../scripts/pc/bed4_power.py)
(จำนวนแถวที่ต้องใช้) id และจำนวน: [`results/bed4/`](../../results/bed4/) แถวที่มีโจทย์และเฉลยอยู่นอก repository ที่ `C:\Users\top00\mip-work\bed4\`
(`<arm>\rows-A.jsonl`, `rows-B.jsonl`, `firstpass\*.jsonl`; ผลของทุก replay ใน `reach\<arm>--<source>\` ซึ่งเป็นข้อมูลเข้าของ `bed4_read.py`
และ `bed4_rows.py`; รายการของกฎการตัดแถว `results/bed4/reached.json`) ชุดคำตอบ W และ R และรายการงาน: [`bed4_jobs.py`](../../scripts/pc/bed4_jobs.py)
(`results/bed4/sets.json`, `jobs.json`)

## 0. สิ่งที่ผิดในชุดที่ 3 ข้อละหนึ่งบรรทัด

1. ทุก arm รันบนแถว A1 15 แถวเดียวกัน ทั้งที่แต่ละ arm เข้าถึงแถวต่างกัน (closing line 9, verified close 10 ตามรายงานที่เก็บไว้)
2. ส่วน B สุ่มจากคำตอบที่ถูก ซึ่ง arm ส่วนใหญ่ไม่เคยทำงาน: การแลกเปลี่ยนจึงวัดอะไรไม่ได้
3. ไม่แยก loop ตามชนิด (`AGENTS.md`: แต่ละชนิดมีการจัดการของตัวเอง และวัดแยกตามชนิด)
4. arm ที่มีจุดประสงค์อื่นถูกตัดเพราะ "reach 0" บนกลุ่มข้อที่แสดงมันไม่ได้ (`convention`, arm ของ Sandbox, การเทียบ hint)
5. arm ที่ software เขียนคำตอบ (`--system-route`, `--verified-close`) ต้องตรวจคำตอบที่เขียน (audit) ไม่ใช่วัดการได้
6. 31 จาก 40 แถวเป็นการคำนวณตายตัวหนึ่งครั้ง: แสดงการนำทางการให้เหตุผลไม่ได้

และอีกข้อที่ชุดที่ 3 มองไม่เห็น ซึ่งการ replay ที่นี่พบ: **trust gate ปฏิเสธการเขียน การปิด และ wrong path ทุกครั้งบน `dm_div_big`**
(โจทย์ของมันถูกอ่านเป็น `route (a) verbal` ซึ่งเป็นรูปแบบที่ไม่ไว้ใจ) บน `dm_simplify_surd` (`fixed surd or power`) และบน `dm_swr_p_sequence`
(อ่านไม่ได้) 9 จาก 15 ข้อของ A1 เป็น `dm_div_big` ดังนั้น reach 10 ข้อของ `--verified-close` ตามรายงานเดิม (8 ข้อเป็น `div_big`) วันนี้เป็น 0 และ
`--verified-candidate-close`, `--wrong-path` และ `--system-route` ทำงานบนแถว A1 ไม่ได้เลยนอกจาก `dm_mixed_longer-9951` และ
`dm_mul_div_longer-8068` (หมวด 3)

## 1. สิ่งที่ผมรันเอง และสิ่งที่อ่าน

**รันเอง (laptop, CPU, ไม่มี model):** replay flag จริงของ 15 arm ผ่าน tir4b กับ fake llama-server (ทางเดียวกับ integration gate) บนข้อพลาดที่เก็บไว้
31 คำตอบและคำตอบถูกที่จับคู่ 13 คำตอบ (และคำตอบถูก 32 คำตอบของ frozen10 a; หมวด 3); `tools/igc/sim_replay.py --recorded --rows`
ตัวเดิมสำหรับทุก arm ที่ flag เป็น field ของ `tir4b.Arm` บนคำตอบชุดเดียวกัน (vllm_refused, จุดหยุด); การตรวจค่าของทุกการกระทำซ้ำอย่างอิสระ
(`bed4_read.py`: exactexpr และ `Fraction` ไม่ใช่ planner); audit ของ route (a) บนแถว DeepMind ที่ไม่เคยเห็น 7,000 แถว; การจับคู่ records สุดท้ายของ
m1 ใน session 3 (303 คำตอบ 19 arm; แตกจาก `l4-session3/pull-m1/pc.tar.gz` ลง scratchpad อ่านด้วย `python -I`); ชนิดของ loop ในคำตอบ stuck ของ
m1 (`loop_class.classify`); การจัดกลุ่มบรรทัดผิดบรรทัดแรกของ T13; ตาราง power; การสุ่มแถว
**อ่าน ไม่ได้รันซ้ำ:** แผนที่ของ T13 (`results/wrong-answers/2026-11-25.json`), loop census (`results/loop-study/census.json`), ไฟล์ decide layer ของรอบ 9
(`results/decide-layer-r9`), กลุ่มข้อของชุดที่ 3 (`mip-work/bed3/pool.json`), fork bank (`results/token-channel/fork-bank-1126.json`), การดูสดของ I6 และอัตราของ
fork ขั้น 3 (แผนแม่บท I6, ชุดที่ 3 หมวด 7), catalog (`docs/benchmarks.md`)

## 2. ความล้มเหลวของ model เปล่าที่มีบันทึก แยกตามกรณี (4B NVFP4 W4A8 เท่านั้น; ไม่รวม build)

ข้อความของ model เปล่าในเครื่องนี้มีเพียง `control` ของ m1 ใน session 3 (22 คำตอบ, MATH L1-4 11 ข้อ; Colab L4) และ card smoke; control ของรอบ 9
(PC layer) มีที่นี่แค่ id และผลต่อ key; trace อื่นทั้งหมดเป็นข้อความของ arm ของ MIP ซึ่งระบุไว้ด้านล่าง

| กรณี (เขียนโดยไม่ใช้ถ้อยคำของชุดใด) | หลักฐาน | คำตอบ / ข้อ / family | แหล่ง |
|---|---|---|---|
| loop ในช่วงคิดบนการคำนวณตายตัวที่ไม่เคยปิด (`stuck`) | control รอบ 9, 4B NVFP4 W4A8 · llama.cpp · PC layer | control ถูก 161 จาก 240, General 218; General ถูกฝ่ายเดียว 62, control ฝ่ายเดียว 5; เมื่อ control ถูกตัดด้วยการตรวจ loop General ถูก 51 จาก 68 | `docs/benchmarks.md` (รอบ 9) |
| กรณีเดียวกัน ข้อที่อยู่ในเครื่องนี้ (รายการบางส่วน: stuck หรือผิดข้าง close ของ General) | เดียวกัน | stuck 73 + ผิด 64 คำตอบ, 47 ข้อ: `div_big` 7, `simplify_surd` 7, `mixed_longer` 5, `swr_p_sequence` 4, `conversion` 3, `div_remainder` 3, `mul_div_longer` 2, MATH L5 16 (ไม่นำมาใช้) | `mip-work/bed3/pool.json` |
| ... แยกตามชนิด loop (ชนิดคือป้ายของ close ของ General บน key เดียวกันที่อ่านด้วยมือ; loop ของ control เองบน key นั้นไม่ได้ติดป้าย) | เดียวกัน | A สมการจริงถูกตรวจซ้ำ 10 / 7 ข้อ; B สงสัยการอ่านโจทย์ 17 / 10 ข้อ; C เลือกรูปแบบ 7 / 6 ข้อ; D ค้นหาตัวประกอบ 4 / 4 ข้อ; E token วนซ้ำ 1 / 1 ข้อ; F ขัดแย้ง 5 / 3 ข้อ (MATH L5 ทั้งหมด) | `results/decide-layer-r9` |
| loop หลังได้คำตอบแล้ว บน MATH L1-4 | control ของ m1, Colab L4 | 1 จาก 22 คำตอบ (1 ข้อ, L2) ชนิด E (`I'll write the response.`) | records ของ m1 |
| พลาดค่า ผิดวิธี หรืออ่านโจทย์ผิด บน MATH L1-4 | control ของ m1 | 0 จาก 22: **ไม่มีช่องว่าง** บนชุดสุ่ม MATH L1-4 | records ของ m1 |
| loop แบบเดียวกันบนฐานของ control ที่เพิ่ม point เดียว (ไม่มีตัวปิด) | m1, `convention` / `fence` / `tool` / `convsys` | stuck 9 / 5 / 4 / 2 จาก 14 / 15 / 17 / 10 (ชนิด C 7, F 6, E 5, A 1); ไม่เกิดเลยเมื่อมี stack อยู่ข้างใต้ | records ของ m1 |
| หลัง loop close คำตอบให้รูปแบบอื่นหรือค่าผิด (ข้อความของ stack ของ MIP) | token-channel, frozen10 | T13 class 5: 17 คำตอบ / 9 ข้อ; class 4 (รูปแบบ): 5 / 4 ข้อ | T13 |
| พลาดค่าในที่ที่ตัวอ่านอ่านได้ (ข้อความของ stack ของ MIP) | เดียวกัน | T13 class 2: 7 / 6 ข้อ; class 3 (ไม่มีอะไรอ่าน): 2 / 2 ข้อ | T13 |
| ผิดวิธีหรืออ่านโจทย์ผิดโดยไม่มีบรรทัดผิด (ข้อความของ stack ของ MIP) | เดียวกัน | class 6: 4 คำตอบ / 2 ข้อ ทั้งคู่ MATH L5 (ไม่นำมาใช้) | T13 |

loop ที่ถูกปิดในข้อพลาดที่เก็บไว้ แยกตามชนิด (loop census; DeepMind, ข้อความของ stack ของ MIP): ในช่วงคิด A 5 คำตอบ / 4 ข้อ, B 3 / 2 ข้อ
(`simplify_surd`), C 6 / 5 ข้อ (`div_big`), E 3 / 2 ข้อ, F 9 / 4 ข้อ; ในคำตอบ A 3 / 3 ข้อ, C 6 / 4 ข้อ, D 1, E 3 / 3 ข้อ, F 3 / 2 ข้อ, G (หารยาวในคำตอบ
สุดท้าย) 4 / 3 ข้อ หมวด 5 จับคู่แต่ละชนิดกับ arm ที่จัดการมัน

## 3. Reach จากการ replay

**วิธี** `bed4_reach.py` รัน tir4b ทั้งเส้นด้วย flag จริงของ session 3 ของแต่ละ arm (`smoke_l4.arm_table()` บวกชุดที่บันทึกอย่างเดียว ตัดส่วนที่รันโค้ด
ของ model) กับ `scripts/pc/fake_llama_server.py` ซึ่งป้อน token ที่เก็บไว้ผ่าน channel ของ MIP ทุกการกระทำถูกบันทึกเหมือนรันจริง ได้รัน
`sim_replay.py` ตัวเดิมด้วย (หมวด 3.3): มันขับ `Rollout` โดยไม่มี service ของ MIP ภายใต้ `--channel` จึงไม่เห็นค่าที่ steer, stream action,
wrong path หรือ candidate close และถ้าไม่มี `--channel` question line จะหยุดทุกคำตอบที่ token แรก ข้อจำกัด: หลังการกระทำใด ข้อความคือข้อความที่
เก็บไว้ ไม่ใช่สิ่งที่ model จะเขียน (replay หยุดที่การแตะ: แสดงว่า arm ทำงานที่ไหนและค่าของมันถูกหรือไม่ ไม่เคยแสดงว่าการกระทำทำอะไรกับคำตอบ);
encode ของ stand-in tokenizer เป็นแบบ greedy จำนวน token ของข้อความที่แทรกจึงต่างไป; สัญญาณของ engine เป็นของปลอม

**คำตอบที่ใช้** W = ข้อพลาดของการรัน NVFP4 ที่เก็บไว้สิบชุด (token-channel dev1/dev2/miss1 a และ b, PC layer; frozen10 a/a2/a3 และ p24 a/b/c,
Colab L4) ผิดตาม exact scorer หรือไม่จบแบบ `stop` ไม่รวม MATH ระดับ 5: **31 คำตอบ 15 ข้อ 5 family** (`div_big` 9, `simplify_surd` 2,
`swr_p_sequence` 2, `mixed_longer` 1, `mul_div_longer` 1) W ไม่ใช่ทุกข้อพลาดที่เก็บไว้: ขาดข้อพลาดของ `div_big` 535, 565 และ 9520 ใน
`l4-smoke/s2` และ `l4-session2/2` (audit รายงาน) และแหล่งของมันใช้ชุด flag ปนกัน (master agent ตรวจแล้ว): arm `a` ของ token-channel เป็น arm
ข้อความที่ไม่มี channel; p24 b มี `--relation-put --suppress-wrong` อยู่แล้ว (ข้อพลาดของ `simplify_surd-9937` จึงเกิดขณะเปิด `--relation-put`);
p24 c มี `--execute --loop-block` R = คำตอบถูกของข้อเหล่านั้นในการรันเดียวกัน (13 คำตอบ 11 ข้อ) และคำตอบถูกของ frozen10 a
(32 คำตอบ 16 ข้อ) `st-stream-act`, `st-glued-equals` และ `st-two-eval` รันได้ 6-7 จาก 10 แหล่งก่อนหยุด replay (เป็น arm การแลกเปลี่ยน;
`python scripts/pc/bed4_reach.py --jobs results/bed4/jobs.json --out C:\Users\top00\mip-work\bed4\reach` ทำต่อและข้ามงานที่เสร็จแล้ว; `bx-route`
รันบน 3 แหล่งและ `best-route` บน 1 ทั้งสองตัดสินด้วย route (a) ที่ token แรก)

### 3.1 แยกตาม arm (W: ข้อพลาด; R: คำตอบถูก; ตรวจค่าซ้ำอย่างอิสระ)

ทุกจำนวนคือ คำตอบ / ข้อ; W = 31 คำตอบ / 15 ข้อ, R = 45 คำตอบ / 27 ข้อ (จับคู่ 13 + frozen10 a 32) "ค่า" คือค่าของการกระทำของ arm เอง ตรวจซ้ำโดย
`bed4_read.py` (exactexpr และ `Fraction` และเทียบเฉลยสำหรับการกระทำระดับคำตอบ) รายการเต็ม: `results/bed4/reach.txt` รายคำตอบ `results/bed4/reach.json`

| Arm | W ที่ทำงาน | R ที่ทำงาน | ค่า (ถูก / ผิด) | ตำแหน่งบน W |
|---|---|---|---|---|
| `stack` | 31 / 15 | 45 / 27 | audit รายงาน: ตัวประเมินของมันอ่าน 17,575 ค่า ถูก 17,552 ผิด 0 อ่านแบบแม่นตรงไม่ได้ 23 (รูป congruence 17, transcendental 6); 86 ค่าที่หน้านี้เคยปล่อยว่าอ่านไม่ได้ (ข้อเท็จจริงของ tracker, การนับตัวอักษรที่เป็นประโยค) อ่านด้วยมือแล้ว: ถูกทั้งหมด; ค่า `long division factor` 6 ค่าที่ถูกทักตอนแรก อ่านในบริบทแล้ว: ถูกทั้งหมด | ทุกที่; ค่าของมันตกที่บรรทัดผิดบรรทัดแรกของข้อพลาด class 2 หนึ่งข้อ (`mixed_longer-9951`): กฎการตัดแถว |
| `st-closing-line` | 19 / 9 (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1) | 25 / 17 | 44 / 0 ทุกค่าเป็นเฉลย | ที่ loop close (T13 class 5 ใน 10 จาก 19, class 4 ใน 3) |
| `st-suppress-wrong` | 7 / 7 (`div_big` 5, `mixed_longer` 1, `mul_div_longer` 1) | 20 / 15 | 284 / 0 | ก่อนบรรทัดผิดบรรทัดแรก 1 ข้อ (`div_big-565`) |
| `st-relation-put` | 12 / 7 (`div_big` 4, `simplify_surd` 2, `mixed_longer` 1) | 22 / 16 | 227 / 0 | ก่อนบรรทัดผิดบรรทัดแรก 4 ข้อ (3 ข้อหลังกฎการตัดแถว) |
| `st-stream-act` (7 จาก 10 แหล่ง) | 13 / 8 จาก 16 / 10 นับจากการกระทำของ loop detector ของมัน (คำตอบที่ 14 มีเพียง `stream action refused`; step back ของ `algorithm_track` เป็นของ stack; หมวด 11) | 21 / 16 จาก 40 / 23 | ไม่มีค่า (การตัด) | ที่จุดเริ่ม loop ก่อน close ของ stack |
| `st-factor-fact` | 1 / 1 (`div_big-2783`) | 0 | 1 / 0 (และการตัด 1) | หลัง loop close |
| `st-loop-trim` | 22 / 12 (`div_big` 7, `simplify_surd` 2, `mul_div_longer` 1, `swr_p_sequence` 1, `mixed_longer` 1) | 24 / 18 | ไม่มีค่า (การตัดแต่ง) | ที่ loop close: บน loop close ส่วนใหญ่ของ DeepMind รวมคำตอบที่ถูก (การนับครั้งแรก 2 / 1 และ 0 พลาดทุกการตัดแต่งที่เกิดก่อน question quote ภายใต้ `--channel`: bug การบันทึก แก้แล้ว 2026-11-28) |
| `st-two-eval` (6 จาก 10 แหล่ง) | 1 / 1 จาก 16 / 10 (`div_big-535`) | 1 / 1 จาก 8 / 7 | การปฏิเสธ | - |
| `st-glued-equals` (6 จาก 10 แหล่ง) | 0 จาก 16 / 10 | 0 จาก 8 / 7 | - | - |
| `st-verified-close` | **0** | **0** | - | trust gate ปฏิเสธการเขียน 4 ครั้ง (`route (a) verbal`): W 3 คำตอบ / 3 ข้อ (`div_big` 5070, 2783, 1395) และ R 1 คำตอบ (`div_big-1395#1`) |
| `bx-vcc` | **0** | 10 / 8 (`mixed_longer` 4, `mul_div_longer` 4) | 10 / 0 | - |
| `bx-wp-check` (และ `silent`, `fact`, `sentence`: ตัวตรวจจับเดียวกัน) | **0** | **0** | - | - |
| `bx-route` (กำหนดได้แน่นอน: route (a) ที่ token แรก; replay บน 3 แหล่งเท่านั้น) | เขียน 2 ข้อที่ไว้ใจ ปฏิเสธ 13: เป็นการอนุมานจากการอ่านโจทย์ของ route (a) ไม่ได้ replay บน W | เขียน 20 / 10 (`mixed_longer` และ `mul_div_longer` ของ f10-a) | 20 / 0 | - |
| `best` (ส่วน PC; convention ทำงานที่ token แรกของทุกคำตอบ ไม่นับ) | 0 | 10 / 8 (`--verified-candidate-close` ของมัน) | 10 / 0 | - |

ไม่มีการกระทำบนคำตอบถูกใดที่ใส่ค่าผิด: ทุกการกระทำบน R เป็นค่าที่ตรวจแล้วถูก การตัด หรือการปิดที่ผู้สมัครที่ตรวจแล้ว (เฉลย) audit อ่านทุก
การกระทำของ point arm ทุกตัวซ้ำ: ถูกทั้งหมด คำตอบ R หนึ่งคำตอบ (`dm_div_big-1395#1`) ได้คะแนน "ตัดสินไม่ได้" ใน replay: ข้อความของมันแยกจากที่เก็บไว้
(audit รายงานทั้งสองข้อ) **อันตรายการอ่านผิด ปิดแล้ว 2026-11-28 (หมวด 11)** พบในทุก replay บนฐาน stack: ที่ `dm_div_big-2783#0` (tc-miss1-a) นิพจน์ของ approx put
`7.698423489 \times 10^{-5}.71 \times 10^{-5} / 2.22` ต่อค่าที่ software ใส่ไว้ก่อนหน้าเข้ากับข้อความที่เก็บไว้ ข้อความเป็นของ fake server แต่การอ่านข้อความแบบนี้
ของตัวอ่านเกิดได้ในการรันจริง (ไม่มีในบันทึก; หมวด 11) ภายใต้ gate "อ่านผิดเป็นศูนย์" ตัวอ่านจึงปฏิเสธมันแล้ว (หมวด 11)

### 3.2 สิ่งที่ replay เปลี่ยนจากรายงานที่เก็บไว้

- **trust gate** `dm_div_big` ถูกอ่านเป็น `route (a) verbal`, `dm_simplify_surd` เป็น `fixed surd or power`, `dm_swr_p_sequence` อ่านไม่ได้:
  ทั้งหมดไม่ไว้ใจ (T22) จึงไม่มีการเขียน การปิด หรือ wrong path ที่นั่น 13 จาก 15 ข้อของ W อยู่ใน family เหล่านี้ reach เดิมที่ไม่จริงแล้ว:
  `--verified-close` 10 ข้อ -> 0, `--verified-candidate-close` 4 ข้อ (L3) -> 0 บน W, `--system-route` 13 ข้อ -> 2 ข้อ, `--wrong-path` 1 ข้อ -> 0
- **สิ่งที่รายงานเดิมมองข้าม** `--suppress-wrong` (T13: 0) ทำงานบน 7 จาก 15 ข้อของ W, `--relation-put` (T13: 0) บน 7, stream act บน 8 จาก 10;
  ค่าถูกทั้งหมด T13 นับที่ที่ค่าที่เปลี่ยนอาจเปลี่ยนข้อสรุปได้ replay นับที่ที่ arm ทำงาน นี่คือ reach ไม่ใช่การได้: การกระทำเปลี่ยนคำตอบหรือไม่ต้องรอ
  การรันจริง
- **closing line ยังเหมือนเดิม:** 9 ข้อตามที่ T13 บอก ทุกค่าเป็นเฉลย
- **กฎการตัดแถว** (ตัดแถวของ point ที่ stack วันนี้ steer ค่าที่บรรทัดผิดบรรทัดแรกอยู่แล้ว): 1 ข้อ `dm_mixed_longer-9951` (`--closed-equation` ของ
  stack steer ตัวประกอบที่ถูกบน `230104 = 16 \times 28763` ที่ผิด) 7 ข้อที่ชุดที่ 3 บอกว่าพลาดเฉพาะภายใต้ชุด flag เก่ายังอยู่: replay บอกไม่ได้ว่า
  stack ปัจจุบันตอบถูก (replay ไม่เคยแสดงการแก้)

### 3.3 `sim_replay.py` ตัวเดิม

`tools/igc/sim_replay.py --recorded --rows` (stand-in tokenizer) บน 76 คำตอบเดียวกันสำหรับทุก arm ที่ flag เป็น field ของ `tir4b.Arm`
(`results/bed4/sim-replay.txt`): **`vllm_refused` เป็น 0 ทุก arm**; ค่า "another value" (อ่านผิดหรือพลาด) 0 ในค่าที่ใส่ที่ replay ได้; closing line ใน
46 จาก 76 คำตอบ; route ถูกปฏิเสธที่ token แรก 48 และเขียน 24; ภายใต้ runtime ของ control (channel ที่บันทึกอย่างเดียวและ repeat check ไม่มีตัวปิด)
trace ของ MIP 23 จาก 76 นี้จะจบ `stuck` ด้วย `--channel` replay ตัวเดิมไม่เห็นค่าที่ steer, stream action, candidate close หรือ wrong path
(อยู่ใน service ของ MIP) การออกแบบนี้จึงอ่านจาก replay ผ่าน fake server ข้างบน

## 4. การออกแบบแยกตาม arm

class: own = ของ model เอง; guided = นำทางโดย software; written = เขียนโดย software "A" = ข้อพลาดที่ arm เข้าถึง (แถวการได้ของมัน) พร้อม baseline
ที่เทียบ; "B" = คำตอบถูกที่ arm ทำงาน (แถวการแลกเปลี่ยน) ทุกแถวที่ระบุที่นี่เป็นแถว development (เคยถูกอ่าน) ชุดนี้จึงหาได้แต่อ้างผลไม่ได้; การอ้างผลมาจาก
แถวของรอบแรกที่ไม่มีใครอ่าน (หมวด 6) ทุกแถวยกเว้น `swr_p_sequence` และแถว MATH หนึ่งแถวเป็นการคำนวณตายตัวหนึ่งครั้ง ซึ่ง question line ของ stack
steer ค่าเฉลย: แถวเหล่านี้วัด class "นำทางโดย software" ไม่ใช่การนำทางการให้เหตุผล (`AGENTS.md` "The test bed must be able to show the claim")
arm ที่ flag เหมือนกันใช้แถวเดียวกัน: `control` = `bx-control` = `final-control` = `bx-final-control`;
`stack` = `bx-stack`; `st-verified-close` = `bx-vclose`; `best` (ส่วน PC) = `bx-best`; `best-route` (ส่วน PC) = `bx-best-route`

| Arm | จุดประสงค์ · class | กรณี | ความล้มเหลวของ model เปล่าที่บันทึกไว้ (build นี้) | reach จาก replay: A (W) / B (R) | แถวและ baseline | สถานะ |
|---|---|---|---|---|---|---|
| `control` (= `bx-control`, `final-control`, `bx-final-control`) | ตัวอ้างอิง: model เปล่าผ่าน channel | - | - | ไม่มีการกระทำ | - | ตัวอ้างอิง |
| `stack` (= `bx-stack`) | ค่า inline และตัวปิดทำให้ข้อพลาดของ model เปล่ากลายเป็นถูกหรือไม่ · guided, own | loop ในช่วงคิดบนการคำนวณตายตัวที่ไม่ปิด; สงสัยการอ่านโจทย์; พลาดที่ `=` | control รอบ 9 stuck 73 + ผิด 64 คำตอบ 47 ข้อ (DeepMind 31 / 7 family); f 0.75 (51 จาก 68); m1 MATH L1-4: 1 จาก 22 | ทำงานบน W 31 / 31 (15 ข้อ); 17,575 ค่า ถูก 17,552 ผิด 0 อ่านแบบแม่นตรงไม่ได้ 23 และ 86 ค่าที่เคยอ่านไม่ได้อ่านด้วยมือแล้ว: ถูกทั้งหมด (audit รายงาน); replay ตัวเดิมทำให้ trace เหล่านี้ 23 จาก 76 จบ `stuck` ภายใต้ runtime ของ control | A: ข้อพลาดของ model เปล่า 18 ข้อที่มีข้อความที่นี่ (`div_big` 5, `mixed_longer` 5, `simplify_surd` 3, `swr` 2, `mul_div_longer` 2, MATH L2 1) เทียบ `control` 2 seed; B: 11 ข้อ MATH ของ m1 วัดแล้ว (17 คู่ 0-0) | **ทดสอบได้ หาได้เท่านั้น**: โอกาสผ่านราว 0.8-0.98 ที่ 2 seed (audit: อัตราของ control จาก `pool.json` และข้อพลาดของ stack เองที่บันทึกไว้; หมวด 7) ไม่ใช่ 1.00 ที่คำนวณครั้งแรก (p 0.75 ของ control ขัดกับบันทึกของมัน); เป็นแถว development ของการคำนวณตายตัวหนึ่งครั้ง จึงหาได้ใน class นำทาง; อ้างผลได้บนข้อพลาดที่ไม่มีใครอ่านของ FP-a |
| `st-closing-line` | บรรทัดที่คำนวณของโจทย์ก่อน loop close ทำให้ข้อพลาดหลังการปิดกลายเป็นถูกหรือไม่ · guided | loop close บนการคำนวณตายตัว หลังจากนั้นคำตอบให้รูปแบบอื่น (C) หารยาว (G) หรือค่าผิด | control รอบ 9 บนข้อเดียวกัน: ชนิด C 7 / 6 ข้อ, ชนิด D 4 / 4 ข้อ (`div_big`); บนข้อความของ MIP T13 class 5: 17 / 9 ข้อ; การดูสด 3 จาก 5 (f 0.6) | W 19 / 9 ข้อ (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1); R 25 / 17 ข้อ; ทุกค่าเป็นเฉลย | A: 8 ข้อ (`div_big` 2783, 4138, 5070, 535, 565, 9520, 9991; `mul_div_longer-8068`; ตัด `mixed_longer-9951`: stack วันนี้ steer บรรทัดผิดของมัน) เทียบ `stack` 4 seed; B: 12 ข้อที่มันทำงานบนคำตอบถูก (`div_big` 4, `mixed_longer` 5, `mul_div_longer` 3) เทียบ `stack` 2 seed | **หาได้เท่านั้น**: โอกาสผ่าน 0.59 ที่ 4 seed ที่ f 0.6, 0.36 / 0.19 / 0.08 ที่ f 0.45 / 0.3 / 0.15 (p แบบ leave-one-out เฉลี่ย 0.38; หมวด 7); f 0.6 ไม่มี control คู่ 4 จาก 8 แถว (`div_big` 535, 565, 9520; `mul_div_longer-8068`) ไม่มีบันทึกว่า control พลาด 3 ในนั้นเป็นการพลาดเรื่องรูปแบบ (สมมติฐาน 8) และ 5070 กับ 9991 พลาดเฉพาะภายใต้ชุด flag เก่า; อ้างผลบน FP-d |
| `st-verified-close` (= `bx-vclose`) | audit: คำตอบที่เขียนผิดเป็นศูนย์; และการได้ · written | answer close ตัด loop หลังจากช่วงคิดมีค่าที่แน่นอนแล้ว; กล่องมีรูปแบบอื่น | T13: 10 ข้อ (`div_big` 8) บนข้อความของ MIP; fork ของ frozen10 3-4 จาก 5 ทั้งหมดเป็นเรื่องรูปแบบ 0 ภายใต้ convention hedge + decimal | W 0 / 31, R 0; trust gate ปฏิเสธการเขียน 4 ครั้ง (`route (a) verbal`: W 3 คำตอบ / 3 ข้อ, R 1 คำตอบ) | ไม่มีที่เข้าถึงได้: ข้อพลาดของ stack อยู่ใน `div_big` ซึ่ง gate ไม่ไว้ใจ; ใน family ที่ไว้ใจ stack พลาด 1 จาก 40 คำตอบของ frozen10 | **ทดสอบไม่ได้** บนแถวใดที่นี่; ทดสอบได้เฉพาะที่ stack พลาดข้อในรูปแบบที่ไว้ใจ (FP-a ด้วย `stack` หรือ trust gate ที่ขยาย, T22) |
| `st-loop-trim` | การตัดรอบที่ซ้ำก่อน `</think>` ทำให้คำตอบไม่ต่อ loop หรือไม่ · own | loop close ที่บริบทยังมี loop อยู่และคำตอบลอกต่อ | fork ขั้น 3 15 -> 16 จาก 30 (f 0.07, build ผสม) | W 22 / 12 ข้อ, R 24 / 18 ข้อ (บันทึกที่แก้แล้ว; การนับครั้งแรก W 2 / 1 ข้อ และ R 0 พลาดทุกการตัดแต่งที่เกิดก่อน question quote ภายใต้ `--channel`) | A: ไม่มี (มันทำงานบน loop close ส่วนใหญ่ของ DeepMind แถวของมันจึงเป็น loop close ของ stack ทั้งข้อพลาดและคำตอบถูก); B: m1 2 ข้อ (สด เสีย 0) | **การแลกเปลี่ยนและ token เท่านั้น**: ที่ f 0.07 ไม่มีชุดขนาดนี้ที่ผ่านได้ (หมวด 7); มันตัดแต่งคำตอบที่ถูกด้วย คำถามของมันจึงเป็นการแลกเปลี่ยน |
| `st-factor-fact` | gcd / ตัวประกอบที่เล็กที่สุดเป็นข้อเท็จจริงจบการค้นหาตัวประกอบหรือไม่ · guided | การค้นหาตัวประกอบเพื่อตัดสินเศษส่วนอย่างต่ำหรือตัวหาร (ชนิด D) | control รอบ 9 ชนิด D 4 / 4 ข้อ (`div_big`); T13 L5/G5 1 ข้อบน build นี้ | W 1 / 1 ข้อ (`div_big-2783`) ค่าถูก; R 0 | A: `div_big-2783` เทียบ `stack` (1 ข้อ: ไม่เกิน 4 คู่; ต้องอย่างน้อย 5 จึงผ่านได้) | **เป็น fork test (T11) ไม่ใช่ชุดทดสอบ**; ชุดทดสอบต้องใช้ FP-d |
| `st-suppress-wrong` | การลด token ของค่าที่รู้ว่าผิดป้องกันการพลาดหรือไม่ · guided | พลาดที่ `=` ที่ software รู้ค่า | T13 class 2 / 3 บนข้อความของ MIP: 9 คำตอบ / 8 ข้อ | W 7 / 7 ข้อ; R 20 / 15 ข้อ; ทุกค่าถูก | A: 6 ข้อ (`div_big` 2783, 4138, 535, 565, 9991; `mul_div_longer-8068`) เทียบ `stack`; B: DeepMind 12 ข้อ 2 seed (m1: MATH 2 ข้อสด เสีย 0) | **หาได้เท่านั้น ผ่านไม่ได้ที่นี่**: นับ reach จากบรรทัดผิดบรรทัดแรก มันเข้าถึง 1 ข้อ (`div_big-565`) ไม่ใช่ 6; 0.26 ที่ 4 seed ที่ f 0.5, 0.11 ที่ f 0.3 (f สมมติ, p แบบ leave-one-out เฉลี่ย 0.34); การทดสอบต้องใช้แถวของ FP-d |
| `st-relation-put` | การ steer ค่าหลังเครื่องหมายความสัมพันธ์ (`\equiv`, `mod`) หยุดการพลาดของ congruence หรือไม่ · guided | ค่าเศษหรือค่าความสัมพันธ์ผิด | T13 บรรทัดผิดแบบ congruence 10 / 4 ข้อ (`div_big`) มีผลต่อข้อสรุป 2 ใน 1 ข้อ | W 12 / 7 ข้อ; R 22 / 16 ข้อ; ทุกค่าถูก | A: 6 ข้อ (`div_big` 2783, 4138, 565, 9520; `simplify_surd` 3480, 9937) เทียบ `stack`; B: DeepMind 13 ข้อ 2 seed (m1: MATH 4 ข้อสด เสีย 0) | **หาได้เท่านั้น ผ่านไม่ได้ที่นี่**: นับ reach จากบรรทัดผิดบรรทัดแรก มันเข้าถึง 4 ข้อ (3 ข้อหลังกฎการตัดแถว) ไม่ใช่ 6; 0.25 ที่ 4 seed ที่ f 0.5, 0.11 ที่ f 0.3 (f สมมติ, p แบบ leave-one-out เฉลี่ย 0.33); การทดสอบต้องใช้แถวของ FP-d |
| `st-stream-act` | stream loop detector ที่ทำงานเร็วขึ้นประหยัด token โดยไม่เสียคำตอบถูกหรือไม่ · own | close ของ stack ทำงานช้ากว่าจุดเริ่ม loop มัธยฐาน 800-2,000 token (L11) | T13: 0 คำตอบที่ผลถูกเปลี่ยนด้วย close ที่มาช้า | W 13 / 8 ข้อ, R 21 / 16 ข้อ (replay 7 จาก 10 แหล่ง) | B: DeepMind 12 ข้อ; 8 ข้อที่มันทำงานบนข้อพลาด สำหรับ token และคำตอบถูกที่คงอยู่; m1: MATH 2 ข้อสด เสีย 0 | **การแลกเปลี่ยนและ token เท่านั้น** (ไม่มีกรณีการได้ในบันทึก); ไม่อยู่ในขั้นการได้ใด |
| `st-glued-equals` | steer ค่าหลัง token `)=` ที่ติดกัน · guided | พลาดหลัง `=` ที่ติดกัน | T13: 0 บรรทัดผิดที่มีผลที่ `=` ติดกัน | 0 บน W 16 และ R 8 คำตอบ (6 จาก 10 แหล่ง) | B เท่านั้น | **การแลกเปลี่ยนเท่านั้น** |
| `st-two-eval` | ปฏิเสธค่าที่ตัวประเมินที่สองอ่านต่าง · ความปลอดภัย | ค่าที่ใส่ที่อ่านได้สองแบบ | T13: 14 ค่าที่อ่านได้สองแบบ ไม่มีค่าใดทำให้คำตอบผิด | ปฏิเสธ 1 ครั้งบน W (`div_big-535`) 1 ครั้งบน R (6 จาก 10 แหล่ง) | B เท่านั้น (m1: ปฏิเสธ 101 ครั้ง เสีย 0) | **audit และการแลกเปลี่ยนเท่านั้น**; ไม่อยู่ในขั้นการได้ใด |
| `best` (= `bx-best` สำหรับส่วน PC) | stack + convention + `--verified-candidate-close` + `--wrong-path check` (+ fence บน MATH): การรวม · ทุก class | รวมกรณีของ point ทั้งหมด | m1: 16 จาก 16, 0-0 เทียบ control และ stack (MATH ไม่มีช่องว่าง) | W 0 / 31; R 10 / 8 ข้อ (การกระทำ vcc และ wrong path; convention ทำงานที่ token แรกของทุกคำตอบ) | DeepMind: แถวรูปแบบที่ไว้ใจของ FP-a; MATH: FP-c | **ต้องมีรอบแรก** |
| `best-route` (= `bx-best-route`) | `best` + `--system-route` · + written | เหมือน `best` และการคำนวณตายตัวที่ตอบทันที | เหมือน `best` | route (a) จะเขียน 2 ข้อที่ไว้ใจของ W ทันทีและถูกปฏิเสธอีก 13 (อนุมานจากการอ่านของ route (a) ไม่ได้ replay บน W; replay ตัวเดิม: ปฏิเสธ 48 จาก 76 คำตอบ เขียน 24) | เหมือน `best` | **ต้องมีรอบแรก** |
| `bx-route` | audit: คำตอบที่เขียนผิดเป็นศูนย์; การได้คือสัดส่วนที่ control พลาดบนแถวที่มันเขียน · written | การคำนวณตายตัวที่ model เปล่าวนหรือพลาด | control รอบ 9: `mixed_longer` 5 จาก 10 ข้อ, `mul_div_longer` 2 จาก 10 ข้อ | **audit: แถวเลขคณิตตายตัวที่ไม่เคยเห็น 6,000 จาก 6,000 เขียนเท่ากับเฉลย ผิด 0; แถว `linear_1d` ตอบ 0 จาก 1,000** (`results/bed4/route-audit.txt`); บน W: เขียน 2 ข้อ ปฏิเสธ 13 (อนุมาน: replay ผ่าน fake server รันบน 3 แหล่งเท่านั้น) | A: ข้อพลาดของ model เปล่าในรูปแบบที่ไว้ใจ 7 ข้อที่นี่ (`mixed_longer` 1391, 3480, 4125, 5053, 9951; `mul_div_longer` 1395, 5942) เทียบ `control`; แล้ว FP-a | **audit เสร็จแล้ว (CPU)**; โอกาสผ่าน 0.89 ที่ 2 seed (control แบบ leave-one-out, หมวด 7); การรันจริงบน 7 แถวเป็นเพียง smoke (การได้ของมันคือจำนวนข้อที่ control พลาด) และเป็นการตัดสินของผู้พัฒนา: การยกเว้น T21 ใช้กับ session 3 เท่านั้น และการตรวจภายนอกรอบ 5 ยังไม่ได้รัน |
| `bx-vcc` | ผู้สมัครที่ตรวจแล้วปิดช่วงคิดจบ loop ของ model เปล่าบนค่าที่มีอยู่แล้วหรือไม่ · own | model เขียนค่าที่ถามแล้ว ตรวจแล้วจริง แต่ loop ต่อจนจบ `stuck` (ชนิด A, C) | control รอบ 9 ชนิด A 10 / 7 ข้อ, ชนิด C 7 / 6 ข้อ; มีเพียง 3 ข้อในรูปแบบที่ไว้ใจ | W 0 / 31; R 10 / 8 ข้อ (คำตอบถูกใน `mixed_longer` / `mul_div_longer` ทุกผู้สมัครเป็นเฉลย): แถว B ของมัน | A: ข้อพลาดในรูปแบบที่ไว้ใจ 7 ข้อ reach ไม่ทราบ (ข้อความของ control อยู่ใน PC ของผู้พัฒนา); B: 8 ข้อ; แล้ว FP-a + replay ด้วย CPU บนข้อความของ control | **ต้องมีรอบแรก** (FP-a) |
| `bx-wp-check`, `bx-wp-silent`, `bx-wp-fact` | การถอยกลับบนทางที่พิสูจน์ว่าผิด (เปิดการตรวจแบบของ model / เงียบ / ข้อเท็จจริงอย่างเดียว) แก้การพลาดหรือไม่ · guided | สมการปิดหรือผู้สมัครที่ผิดในรูปแบบที่ไว้ใจที่ model ใช้ต่อ | T13 D2 / D8: 1 ข้อ (`mixed_longer-9951`) บนข้อความของ MIP; บรรทัดผิดของ control เองยังไม่ได้อ่าน (PC) | W 0 / 31 (`check`; `silent` และ `fact` ใช้ตัวตรวจจับเดียวกัน); ไม่ทำงานบนคำตอบใดที่ replay ที่นี่ และเป็น "run only" ใน integration gate reach 0 ของมันจึงยังไม่ได้ยืนยันในฐานะตัวตรวจจับ ไม่ใช่แค่ผลของ trust gate | เหมือน `bx-vcc` | **ต้องมีรอบแรก** (FP-a) และตรวจตัวตรวจจับบนบรรทัดผิดที่สร้างขึ้นก่อน |
| `bx-wp-sentence` | **การเทียบ hint** กับ `bx-wp-check` (คู่แฝงใน token stream) ครั้งสุดท้าย (T26) | เหมือน `bx-wp-check` | เหมือน `bx-wp-check` | เหมือน `bx-wp-check` | แถวที่ FP-a ให้ `bx-wp-check` | **การเทียบ; ต้องมีรอบแรก** หรือตัดด้วย T26 โดยไม่รัน (ผู้พัฒนาตัดสิน) |
| `bx-conv` | point ทั้งสามของ `best` บนฐาน control บน DeepMind · ทุก class | รวมกรณี | เหมือน `bx-vcc` | convention ทำงานที่ token แรกทุกคำตอบ ที่เหลือเหมือน `bx-vcc` / `bx-wp-check` | เหมือน `bx-vcc` | **ต้องมีรอบแรก** |
| `bx-stack-all` | flag เดี่ยวทั้งเก้ารวมกันบน stack: มีปฏิกิริยากันหรือไม่ · ทุก class | - | - | รวมแถวของ `st-*` | รวมแถว A ของ `st-*` (12 ข้อ) เทียบ `stack` 2 seed | **ตรวจปฏิกิริยาและการแลกเปลี่ยน ไม่อยู่ในขั้นการได้ใด**; รอการอ่านคำตอบถูกที่ `--loop-trim` ตัดแต่ง (หมวด 11) |
| `convention` | ธรรมเนียมการเขียน: ความครอบคลุมของตัวอ่านในช่วงคิด และไม่มีคำตอบถูกกลายเป็นผิด · own | ขั้นการให้เหตุผลที่เขียนในรูปที่ไม่มีตัวอ่านอ่านได้ | m1: บนฐาน control เสีย 9 จาก 14 คู่ (stuck ชนิด C / F หลังได้คำตอบ); เมื่อมี stack ข้างใต้ (`best`) เสีย 0 จาก 16; model เปล่าไม่พลาดบน MATH L1-4 | ทำงานที่ token แรกของทุกคำตอบ (โดยการสร้าง) | ต้องการแถวที่ต้องให้เหตุผลที่ control พลาด: FP-c, FP-e; วัดบนฐาน stack (arm `st-convention` เสนอไว้ ยังไม่สร้าง) | **ต้องมีรอบแรก**; เป็น arm ความครอบคลุมและการแลกเปลี่ยน ไม่ใช่ arm การได้ |
| `convsys` | **การเทียบ hint** กับ `convention` (คู่แฝงใน token stream) ครั้งสุดท้าย (T26) | เหมือน `convention` | m1: `convsys` 8 จาก 10, `convention` 5 จาก 14; จับคู่ 5 ต่อ 1 ให้ hint บน 10 คู่ (6 ข้อ): ไม่เกินระดับ noise (ต้อง 6 จาก 6) ทั้งคู่บนฐานที่ไม่มีตัวปิด | - | วัดแล้วครั้งเดียวใน m1 | **การเทียบ: วัดแล้ว** (รายงานผู้พัฒนาภายใต้ T26) |
| `tool`, `fence`, `open`, `open-cr` | Sandbox (G9, G11): โปรแกรมที่ model เขียน (tool / fence) หรือ fence ที่ MIP เปิด (open; open-cr ปิดโปรแกรมที่ซ้ำ) แก้ขั้นที่วิธีมือทำผิดหรือไม่ · guided | ขั้นที่คำนวณหนัก (นับ แจกแจง เลขใหญ่ในการให้เหตุผล) ที่วิธีมือของ model ทำผิด | ไม่มี: control ของ m1 บน MATH L1-4 ถูก 21 จาก 22; บนฐาน control `tool` และ `fence` เสีย 4 และ 5 คู่ (meta-loop แบบ stuck), `open` ไม่เคยเปิด (0 จาก 9), `open-cr` 0-0 | โค้ดของ model: replay ที่นี่ไม่ได้ (ไม่รันบน PC นี้); Sandbox gate นับไว้ใน m1 | FP-c, FP-e | **ต้องมีรอบแรก** |
| `final`, `bx-final` | การรวมที่ `select_best.py` เลือก เทียบ control บนแถวที่ไม่มีใครอ่าน | - | - | - | `results/fresh-1127` สุ่มแบบสุ่ม (MATH 20 ข้อจะถูกทำได้เกือบหมดเหมือน m1); แทนด้วยแถวที่เลือกจากข้อพลาดที่ไม่มีใครอ่านจาก FP-a / FP-c | **หลังอ่านผลของ point** |
| `forced` | block ที่บังคับเปิดด้วยประโยค: เป็น hint | - | - | - | - | **ไม่รัน** (ไม่มี hint; ตัดด้วย T26) |

## 5. Loop แยกตามชนิด

ชนิดตามที่ loop census และ decide layer ใช้ (`tools/igc/loop_class.py`) "model เปล่า" = ข้อพลาดของ control รอบ 9 ที่ General ปิด ตามป้ายของ General บน
key เดียวกัน (PC layer); "ที่เก็บไว้" = loop ที่ close ปิดในข้อพลาดที่เก็บไว้ (ข้อความของ stack ของ MIP) แต่ละชนิดได้ arm ที่จัดการมัน และแถวของมันคือแถวของ
ชนิดนั้นเท่านั้น

| ชนิด | model เปล่า รอบ 9 (คำตอบ / ข้อ) | ข้อพลาดที่เก็บไว้ loop ที่ถูกปิด (คำตอบ / ข้อ) | arm ที่จัดการ | แถวของมันในชุดนี้ |
|---|---|---|---|---|
| A สมการจริงถูกตรวจซ้ำ | 10 / 7 (`div_big` 5070, 5942, 9991; `div_remainder-5053`, `mixed_longer-5053`, `mul_div_longer-5942`; L5 หนึ่งข้อ) | ช่วงคิด 5 / 4, คำตอบ 3 / 3 | loop close ของ stack (เทียบ control); `bx-vcc` (ผู้สมัครที่ตรวจแล้วปิดมัน บนฐานของ control) | stack เทียบ control: ข้อพลาดชนิด A ที่อยู่ที่นี่ (4 ข้อ); `bx-vcc`: รอบแรก FP-a (ข้อความของ control เอง) |
| B สงสัยการอ่านโจทย์ | 17 / 10 (`simplify_surd` 4, `swr_p_sequence` 3, `conversion`, `div_big`, `mul_div_longer`) | ช่วงคิด 3 / 2 (`simplify_surd`) | question line และ quote ของ stack; `--letter-count` สำหรับสตริง; L4 ไม่ใช่ arm (แผนแม่บท L4: สำรอง) | stack เทียบ control (surd 3480, 9937, 2773; swr 3480, 9951) |
| C เลือกรูปแบบของค่าที่ได้แล้ว | 7 / 6 (`div_big` 1395, 1505, 2783, 4138; L5 สองข้อ) | ช่วงคิด 6 / 5, คำตอบ 6 / 4 (`div_big`) | `st-closing-line` (ค่าที่คำนวณของโจทย์ก่อนการปิด); `st-verified-close` จะเขียนกล่องแต่ trust gate ปฏิเสธ `div_big` | A ของ `st-closing-line` (หมวด 4) |
| D ค้นหาตัวประกอบ | 4 / 4 (`div_big` 1395, 2783, 4138, 5070) | คำตอบ 1 / 1 | `st-factor-fact` (gcd หรือตัวประกอบที่เล็กที่สุดเป็นข้อเท็จจริง); `--algorithm-track` ของ stack | A ของ `st-factor-fact` (หมวด 4) |
| E token วนหรือประโยคสั้นซ้ำ | 1 / 1 (`simplify_surd-2773`); m1: control 1, point เปล่า 5 | ช่วงคิด 3 / 2, คำตอบ 3 / 3 | early cycle และ repeat check ของ stack; `st-stream-act` ทำงานเร็วกว่า (token) | stack เทียบ control (`stdmath-f615384f`, `surd-2773`); `st-stream-act` A และ B (token, การแลกเปลี่ยน) |
| F ขัดแย้งหรืออื่น ๆ | 5 / 3 (MATH L5 ทั้งหมด: ไม่ใช้) | ช่วงคิด 9 / 4, คำตอบ 3 / 2 | loop close; `--wrong-path` เมื่อความขัดแย้งเป็นสมการปิดที่ผิดในรูปแบบที่ไว้ใจ | ไม่มีในเครื่องนี้ (L5 เป็นสำรอง; FP-e) |
| G หารยาวในคำตอบสุดท้าย | - (control ไม่มี answer close) | คำตอบ 4 / 3 (`div_big` 4138, 565, 9520) | answer close และ `--answer-rewind` ของ stack; `st-closing-line` ใส่ค่าก่อนหน้านั้น | A ของ `st-closing-line` |
| หลังได้คำตอบ: ประโยคเรื่องการเขียนคำตอบซ้ำ | control ของ m1 1 จาก 22; `convention`, `fence`, `tool`, `convsys` เปล่า 20 จาก 56 | - | ตัวปิดของ stack เท่านั้น (ทุก arm ที่มี stack เสีย 0 ใน m1) | ไม่ใช่กรณีของ point: เป็นเหตุที่ point รันบนฐาน stack |

## 6. ที่ไม่มีแถวที่เก็บไว้แสดงช่องว่าง: รอบแรก

แหล่งแถวที่ไม่มีบันทึกว่า model เปล่าล้มเหลวเป็นเพียงสมมติฐานจนกว่ารอบแรกจะวัด รอบแรกแต่ละรอบรันเฉพาะ arm อ้างอิง สอง seed และเลือกแบบกลไกก่อน
เปิดข้อความใด (ชุดที่ 3 หมวด 6: อ่านเฉพาะบิตคะแนนและการจบ): แถวเข้าส่วน A ของ arm เมื่อ arm อ้างอิงพลาดอย่างน้อยหนึ่ง seed **และ** การ replay ด้วย
CPU ของ flag ของ arm นั้นบนข้อความของ arm อ้างอิงเอง (`bed4_reach.py` ไม่เสียค่า) แสดงว่า arm ทำงานที่นั่น นี่คือขั้นที่ชุดที่ 3 ขาด: reach ของ arm อ่าน
บนข้อความของ model เปล่า ไม่ใช่ของ MIP ค่าใช้จ่ายบน L4 ที่ 36 คำตอบพร้อมกัน: 163.7 tok/s, 3.95 CU ต่อล้าน token (แผน session 3 หมวด 0b); token
ต่อคำตอบคือค่าเฉลี่ยตาม family ของ stack ที่บันทึกไว้ (`dm_mixed_longer` 7.3k, `dm_mul_div_longer` 10.9k, `dm_div_big` 17.2k, `dm_simplify_surd`
22.3k, `dm_swr_p_sequence` 8.2k; MATH L1-4 3.8k สำหรับ control ใน m1) ใช้กับ control ด้วย (สมมติฐาน: control รอบ 9 ใช้ 3.42 M token เทียบ General
3.45 M บน 240 คำตอบเดียวกัน)

| รอบแรก | แหล่ง (อยู่ในเครื่องนี้หรือไม่) | arm อ้างอิง, คำตอบ | อัตราของ model เปล่าที่บันทึกไว้ | ใช้กับ | token, CU, นาทีบน L4 |
|---|---|---|---|---|---|
| FP-a | `dm_mixed_longer` ที่ไม่เคยเห็น 60 + `dm_mul_div_longer` 40 (ไฟล์ module ที่ชุดที่ 2 เก็บไว้: มี) บรรทัด prompt ของรอบ 9 | `control`, 100 x 2 = 200 | control รอบ 9 พลาด 5 จาก 10 ข้อของ `mixed_longer` และ 2 จาก 10 ของ `mul_div_longer` (ด้วยบรรทัด prompt นี้) | stack เทียบ control (แถวที่ไม่มีใครอ่าน), `bx-route` (route (a) เขียนทุกแถวของสอง family นี้ทันที: การได้คือสัดส่วนที่ control พลาดที่นั่น ความเสี่ยงคือของ audit), `bx-vcc`, `bx-wp-*`, `bx-conv`, `bx-best*`: arm บนฐาน control ทุกตัวต้องการรูปแบบที่ไว้ใจ และสอง family นี้เป็นเลขคณิตตายตัว | 1.75 M, 6.9 CU, 178 นาที |
| FP-b | `dm_linear_1d` ที่ไม่เคยเห็น 40 (มี) บรรทัดกลางของชุดที่ 2 | `control`, 80 | ไม่มี (ชุดที่ 2 ไม่เคยรัน) | รูปแบบที่ไว้ใจอีกแบบเดียว; ถ้า control พลาดน้อยกว่า 5 แถว สมการเชิงเส้นถูกตัดออกจากแหล่งช่องว่างของ `bx-vcc` / `bx-wp-*` | ราว 0.24 M (3k ต่อคำตอบ สมมติ), 0.9 CU, 24 นาที |
| FP-c | MATH-500 L3-L4 ทุกข้อที่ไม่เคยเห็น (ราว 97; `math500/test.jsonl`: มี) | `control`, ราว 194 | m1: 1 จาก 22 ที่ L1-4 (loop หลังได้คำตอบหนึ่งครั้ง) | `convention` (ความครอบคลุมของตัวอ่าน, ไม่มีถูกกลายเป็นผิด), `tool` / `fence` / `open` / `open-cr` (G9: โปรแกรมคุ้ม), `convsys` และขั้นสุดท้ายของมัน; คาดว่าพลาดไม่ถึง 10 ข้อ: เมื่อนั้น MATH-500 รองรับการได้เหล่านี้ไม่ได้และต้องใช้ FP-e | ราว 1.0 M (5k), 3.9 CU, 102 นาที |
| FP-d | `dm_div_big` ที่ไม่เคยเห็น 80 + `dm_simplify_surd` 15 + `dm_swr_p_sequence` 15 (**ไม่มี**: ต้องใช้ tarball ของ DeepMind 2.33 GB md5 `c5f9590beaf2d2445b55240ce0dab9a5`; ดึงผ่านเครือข่าย ต้องได้รับอนุมัติจากผู้พัฒนาเหมือนชุดที่ 2) | `stack`, 110 x 2 = 220 | stack พลาด 4 จาก 15 ข้อของ `div_big` ใน frozen10; control รอบ 9 พลาด 7 จาก 10 ของ `div_big`, 7 จาก 10 ของ `simplify_surd`, 4 จาก 10 ของ `swr` | point บนฐาน stack (`st-closing-line`, `st-factor-fact`, `st-loop-trim`, `st-suppress-wrong`, `st-relation-put`): แถวการได้ของมันคือข้อที่ stack พลาด ซึ่งอยู่ใน `div_big`; ชุดอ้างผลของชุดที่ 3 หมวด 6 | ราว 3.67 M, 14.5 CU, 374 นาที |
| FP-e | module แบบ composed ใน tarball เดียวกัน (เช่น `numbers__gcd_composed`, `numbers__div_remainder_composed`, `algebra__linear_2d_composed`, `polynomials__evaluate_composed`): โจทย์หลายขั้นที่มีคำตอบของ generator เป็น oracle ที่ไม่ใช่โค้ดที่กำลังทดสอบ | `control`, 2 module x 30 x 2 = 120 | ไม่มี | โจทย์ที่ต้องให้เหตุผลสำหรับ `convention`, arm ของ Sandbox และ `--wrong-path` ที่มากกว่าการคำนวณตายตัวหนึ่งครั้ง; ไม่ต้องดึงซ้ำ | ราว 0.9 M (7.5k สมมติ), 3.6 CU, 92 นาที |

FP-a, FP-b และ FP-c ไม่ต้องใช้อะไรใหม่และรันใน session ถัดไปได้; FP-d และ FP-e รอ tarball ไม่เปิด MATH ระดับ 5 เลย (สำรอง) ชุดโจทย์ปัญหาที่โปรแกรมคุ้ม
(เช่น GSM-Hard) ไม่อยู่ในเครื่องนี้ ระบุไว้ให้ผู้พัฒนาพิจารณา ไม่ได้ดึงมา: การติดตั้งหรือดาวน์โหลดต้องได้รับอนุมัติ

## 7. ขนาดตาม power

`scripts/pc/bed4_power.py` (แบบจำลองของชุดที่ 3 คำนวณแบบแม่นตรง: แต่ละคู่ (แถว, seed) สุ่มการพลาดของ baseline ด้วย p และของ arm ด้วย p (1 - f); กฎคือของ
`select_best.py` นำอย่างน้อย 2 และ sign test ด้านเดียว p < 0.05; ผลที่ `results/bed4/power.txt`) จำนวนแถวที่ต้องใช้เพื่อโอกาสผ่าน 80 %:

| p (สัดส่วนที่ baseline พลาดบนแถว) | 2 seed: f = 0.07 / 0.3 / 0.5 / 0.6 / 0.75 | 4 seed: เหมือนกัน |
|---|---|---|
| 0.3 | >400 / 156 / 53 / 36 / 22 | >400 / 78 / 27 / 18 / 11 |
| 0.5 | >400 / 74 / 27 / 19 / 12 | >400 / 37 / 14 / 10 / 6 |
| 0.7 | >400 / 38 / 15 / 11 / 8 | 292 / 19 / 8 / 6 / 4 |
| 0.9 | 193 / 18 / 9 / 7 / 5 | 97 / 9 / 5 / 4 / 3 |

อัตราการแก้ที่บันทึกไว้ (f) พร้อมแหล่ง; ที่ไม่มี แถวของ arm ระบุว่า "สมมติ":
- stack เทียบ control: รอบ 9, General ถูก 51 จาก 68 คำตอบที่ control จบ `stuck` (0.75; PC layer);
- `--closing-line`: การดูสด 2026-11-25, ถูก 3 จาก 5 แถวที่คำตอบของ frozen10 ผิด (0.6 บน 5 แถว ไม่มี control คู่; Colab L4);
- `--loop-trim`: fork ขั้น 3 3C, ถูก 15 -> 16 จาก 30 (สุทธิ +1 จาก 15 ข้อพลาด, 0.07; build ผสม);
- `--answer-rewind` (อยู่ใน stack): fork ขั้น 3 3B, 6 -> 7 จาก 16;
- `--verified-close`: fork ของ frozen10 ถูก 3-4 จาก 5 คำตอบที่บังคับ ทั้งหมดเป็นการเปลี่ยนรูปแบบบน `div_big` และ 0 ภายใต้ convention hedge + decimal; วันนี้
  trust gate ปฏิเสธข้อเหล่านั้น อัตรานี้จึงใช้ไม่ได้

**แต่ละ arm บนแถวของตัวเอง แก้แล้ว (2026-11-28)** การคำนวณครั้งแรก (`p_pass_rows` ด้วยสัดส่วนการพลาดที่เก็บไว้) ให้ stack 1.00, `st-closing-line`
0.72, `st-suppress-wrong` 0.36 และ `st-relation-put` 0.35 ที่ 4 seed และ `bx-route` 1.00 ค่าเหล่านี้เป็นด้านบน: `p` รวมข้อพลาดที่ใช้เลือกแถว จึงไม่มีการ
ถอยกลับหาค่าเฉลี่ย และ p 0.75 ของ control บนแถวของรอบ 9 ขัดกับบันทึกของมัน (master agent ตรวจแล้ว: `r9_control_partial` ใน `mip-work/bed3/pool.json`
ให้ control `stuck` 1 จาก 2 sample บน `mixed_longer` 1391, 3480, 4125 และ 9951; field `wrong` ของมันขึ้นถึง 4 ทั้งที่มี 2 sample ความหมายจึงยังไม่ได้
ยืนยัน และใช้เฉพาะ `stuck`) stack เองพลาด `div_big-4138` (8 จาก 10 คำตอบ), 5070 (3 จาก 4), 9991 (2 จาก 4) และ `swr_p_sequence-3480` (2 จาก 4) และ
f 0.6 ของ `--closing-line` ไม่มี control คู่บนแถวที่ p เฉลี่ย 0.47 คำนวณใหม่ (audit และ master agent รายงานตัวเลขเหล่านี้; ตอนนี้ `bed4_power.py`
พิมพ์ทางเลือกเหล่านี้ด้วย `results/bed4/power.txt`):

| Arm | โอกาสผ่าน คำนวณใหม่ |
|---|---|
| stack เทียบ control, 2 seed | 0.81-0.98 ด้วยอัตราของ control จาก `pool.json` และของ stack เอง; ที่ control พลาด 0.75 / 0.5 / 0.35 กับอัตราที่วัดได้ของ stack: 2 seed 0.99 / 0.59 / 0.18, 4 seed 1.00 / 0.89 / 0.34 |
| `st-closing-line`, 4 seed | 0.59 / 0.36 / 0.19 / 0.08 ที่ f 0.6 / 0.45 / 0.3 / 0.15 (p แบบ leave-one-out) |
| `st-suppress-wrong` / `st-relation-put`, 4 seed | 0.26 / 0.25 ที่ f 0.5; 0.11 / 0.11 ที่ f 0.3 (p แบบ leave-one-out) |
| `bx-route`, 2 seed | 0.89 (control แบบ leave-one-out) |

`bed4_power.py` ด้วยค่าต่อแถวที่เขียนไว้ในตัวมันให้ตัวเลขของ `st-closing-line`, `st-suppress-wrong`, `st-relation-put` และ `bx-route` เท่ากัน;
สำหรับ stack ให้ 0.79-0.96 (control จาก `pool.json` แบบ leave-one-out ถึงแบบ smoothed) และ 0.99 / 0.58 / 0.15 ที่ 2 seed, 1.00 / 0.88 / 0.29
ที่ 4 seed: ต่างจากของ audit ไม่เกิน 0.05 ซึ่งไม่ได้บันทึกค่าต่อแถวของ stack ไว้; ไม่มีข้อสรุปใดเปลี่ยน

กฎการผ่านนับคู่ (แถว, seed) ดังนั้นที่ 4 seed การผ่านอาจอาศัยเพียง 2 ข้อของ family เดียว ค่าคงที่ที่ไม่มีแหล่งที่มั่นคง: 0.75 ของ control (สัดส่วนที่
General แก้คำตอบ stuck ของ control ซึ่งถูกใช้เป็นสัดส่วนการพลาดของ control), f 0.6 ของ `--closing-line` (3 จาก 5 แถว ไม่มี control คู่) และหน้าต่าง
ของกฎการตัดแถว 8 token ก่อนถึง 40 token หลังบรรทัดผิดบรรทัดแรก (เขียนก่อนเลือกแถวใด แต่ไม่ได้มาจากการวัด) ทุก arm บนแถวของรอบแรกเทียบกับตัวอ้างอิงที่
รันใหม่บนแถวและ seed เดียวกัน ไม่เคยเทียบกับรอบแรกเอง (ข้อพลาดที่ถูกเลือกถอยกลับหาค่าเฉลี่ย; ชุดที่ 3 หมวด 6)

ดังนั้น: stack เทียบ control ทดสอบได้ที่ราว 0.8-0.98 และหาได้เท่านั้น (แถว development); `st-closing-line` หาได้เท่านั้น; point อื่นผ่านไม่ได้บนแถว
ที่เก็บไว้ของมัน; `st-loop-trim` ที่ f 0.07 ผ่านไม่ได้บนชุดขนาดนี้ จึงวัดเฉพาะการแลกเปลี่ยนและ token; arm ที่ไม่มีอัตราบันทึกไว้คิดที่ f 0.5 (27 แถวที่
p 0.5, 2 seed)

## 8. session เดียวสำหรับทุกการทดสอบที่พร้อม: สองทางเลือก (ผู้พัฒนายังไม่ได้เลือก)

ร่างสี่ VM ที่เขียนไว้ตอนแรกถูกถอน (audit, 2026-11-28): มันใช้ราว 14 CU กับขั้นที่ตัวเลขของมันเองบอกว่าผ่านไม่ได้ รันการแลกเปลี่ยน (L4-4) ก่อนการได้ใด
ไม่มี gate ระหว่างขั้น และผลรวม token ของ L4-3 คำนวณซ้ำไม่ได้ (ค่าเฉลี่ยตาม family ของแผนเองให้ราว 2.78 M ไม่ใช่ 3.00 M) กฎ (`AGENTS.md` "One Colab
session carries every test that is ready") ยังคงอยู่: ทุกการทดสอบที่พร้อมใน session เดียว เป็นขั้น ถูกที่สุดก่อน **แต่ละขั้นเริ่มเฉพาะเมื่อขั้นก่อนหน้าผ่าน**
อัตรา: L4 ที่ 36 คำตอบพร้อมกัน 163.7 tok/s, 3.95 CU ต่อล้าน token, 0.425 CU ต่อ setup 11 นาที (หมวด 6; แผน session 3 หมวด 0b) ผลรายงานแยกตาม
class ของคำตอบ (ของ model เอง, นำทางโดย software, เขียนโดย software)

| ทางเลือก | ขั้น ตามลำดับ | token | CU | เวลาบน L4 | สิ่งที่บอกได้ |
|---|---|---|---|---|---|
| **A** | `fb` (fork bank: prefix ที่เก็บไว้ 6 อัน x 3 arm x 4 sample); FP-b (control บน `linear_1d` ที่ไม่เคยเห็น 40 ข้อ 2 seed); FP-a (control บน `mixed_longer` / `mul_div_longer` ที่ไม่เคยเห็น 100 ข้อ 2 seed); stack เทียบ control บนข้อพลาดของ model เปล่าที่เก็บไว้ 18 ข้อ 2 seed | 3.04 M | 12.4 | ราว 5.2 ชั่วโมงบน L4 หนึ่งเครื่อง หรือราว 2.6 ชั่วโมงบนสองเครื่อง (+0.43 CU) | รอบแรกวัดว่า model เปล่าล้มเหลวที่ไหน; ส่วนของ stack **หาได้เท่านั้น** (แถว development, class นำทาง) |
| **B** | `fb`; FP-b; FP-a; แล้วใน session เดียวกัน stack และ control ที่รันใหม่บนข้อพลาดของ FP-a ที่เลือกด้วยคะแนน (คาดราว 38 ข้อ x 2 seed x 2 arm) | 3.33 M | 13.6 | ราว 5.7 ชั่วโมง | แถวที่ไม่มีใครอ่าน: **ชุดอ้างผล** ของ class นำทางเท่านั้น |

ส่วนเพิ่มที่เลือกได้สำหรับทั้งสอง: FP-c (control บน MATH L3-L4 ที่ไม่เคยเห็น 97 ข้อ) +3.8 CU; ขั้น `st-closing-line` ที่ติดป้าย "หาได้เท่านั้น" บน 8 แถวของมัน
+4.1 CU ไม่อยู่ในทั้งสอง: `st-suppress-wrong`, `st-relation-put`, `st-factor-fact` (ผ่านไม่ได้บนแถวที่เก็บไว้; FP-d), arm การแลกเปลี่ยน `st-stream-act`,
`st-two-eval`, `st-glued-equals`, `st-loop-trim` และ `bx-stack-all` (ไม่มีขั้นการได้; `st-loop-trim` และ `bx-stack-all` ยังรอการอ่านคำตอบถูกที่มันตัดแต่ง
หมวด 11), `bx-route` แบบรันจริง (การตัดสินที่ยังเปิดอยู่ หมวด 11)

**กฎของทางเลือก B ที่กำหนดไว้ที่นี่ก่อนอ่านข้อความใด:**
- **การเลือกบน VM** ขั้นหนึ่งเลือกข้อพลาดของ FP-a จากบิตคะแนนและการจบเท่านั้น (ไม่เปิดข้อความใด): ข้อหนึ่งเข้าเมื่อ control พลาดอย่างน้อยหนึ่งใน 2 seed ขั้น
  เลือกนี้ยังไม่มี ต้องสร้างและทดสอบบน PC ก่อน session
- **คำตอบที่ถูกตัด** คำตอบที่ยังรันอยู่เมื่องบของขั้นตัดมันมีแนวโน้มเป็น loop จึงไม่ทิ้งและไม่ให้คะแนนตามสภาพ: รันใหม่ด้วย `--resume`; ถ้ายังไม่จบเมื่อถึงงบของขั้น
  นับเป็นข้อพลาดและรายงานแยก (จำนวนคำตอบที่ถูกตัดต่อ arm ข้างคะแนน)
- **ผลขั้นต่ำ** ข้อที่เลือกได้น้อยกว่า 7 ข้อ: ขั้น stack ไม่รันและหยุด VM; 7 ถึง 12: รันที่ 4 seed; 13 ขึ้นไป: ที่ 2 seed แหล่ง: `bed4_power.py`
  (`results/bed4/power.txt` "Option B minimum yield"): จำนวนแถวที่ต้องใช้เพื่อโอกาสผ่าน 80 % ที่สัดส่วนการพลาดของ control 0.48 (สัดส่วน `stuck` ของ control
  รอบ 9 บนข้อพลาดในรูปแบบที่ไว้ใจ 7 ข้อของสอง family นี้ แบบ leave-one-out) และ f 0.75 ของ stack (รอบ 9, 51 จาก 68)
- **กฎการอ้างผล** การอ้างผลต้องให้ทั้งคะแนนของ rule และคะแนนที่แก้แล้วของ API reader (`tools/igc/answer_check.py`) ผ่านกฎของ `select_best.py`; reader
  รันบน PC นี้หลังดึงผล ไม่เคยรันบน VM

จากนั้นบนเครื่องนี้: การเทียบของ `select_best.py`; replay ด้วย CPU ของ `bx-vcc`, `bx-wp-*`, `bx-route`, `st-closing-line` และ `convention` บนข้อความ
ของ control ใน FP-a / FP-b / FP-c (ไม่เสียค่า) ซึ่งให้แถว A ของ arm บนฐาน control แต่ละตัว; API reader

## 9. รายงาน 9 ข้อ (ร่าง สำหรับทางเลือกที่ผู้พัฒนาเลือก; ต้องได้รับอนุมัติก่อนรันใด)

1. **จำนวน:** ตามทางเลือกที่เลือก (หมวด 8) ทางเลือก A: `fb` (fork 6 แถว x 3 arm x 4 sample), FP-b 80, FP-a 200, stack เทียบ control 72 (ข้อที่เก็บไว้
   18 ข้อ x 2 seed x 2 arm): 352 คำตอบ + `fb` ทางเลือก B: `fb`, FP-b 80, FP-a 200 แล้วราว 152 (ข้อที่เลือกราว 38 ข้อ x 2 seed x 2 arm; 4 seed เมื่อได้
   7 ถึง 12 ข้อ; ไม่รันถ้าต่ำกว่า 7) FP-c เพิ่ม 194, ขั้น `st-closing-line` 64 (8 x 4 x 2)
2. **ชุด:** ไฟล์ module ของ DeepMind Mathematics v1.0 ที่อยู่ในเครื่องนี้แล้ว (`extrapolate/arithmetic__mixed_longer`,
   `extrapolate/arithmetic__mul_div_multiple_longer`, `interpolate/algebra__linear_1d`; แถวที่ไม่เคยเห็นสุ่มโดย `bed4_rows.py` seed
   `bed4-fp-<module>`); MATH-500 ระดับ 3-4 ทุกข้อที่ไม่อยู่ในงานที่เก็บไว้ (97); แถว development ที่เก็บไว้ของรอบ 9, token-channel, frozen10 และ p24
   (`dm_div_big`, `dm_simplify_surd`, `dm_swr_p_sequence`, `dm_mixed_longer`, `dm_mul_div_longer`) และ MATH L2 หนึ่งข้อของ session 3; id ใน
   `results/bed4/ids.json` แถวใน `C:\Users\top00\mip-work\bed4\`
3. **ความยาก:** รอบแรก: แถวที่ไม่เคยเห็นของ module ที่ control รอบ 9 พลาด 50 % (`mixed_longer`) และ 20 % (`mul_div_longer`) ของข้อ, `linear_1d` ยัง
   ไม่ได้วัด, MATH L3-4; แถวที่เก็บไว้: ข้อที่ model เปล่าหรือ stack พลาดในบันทึก
4. **ชนิด:** เลขคณิต (การคำนวณตายตัวหนึ่งครั้ง: ทุกแถวของ DeepMind ยกเว้น `swr_p_sequence` ซึ่งเป็นความน่าจะเป็นบนสตริง), สมการเชิงเส้น, MATH L3-4
   (พีชคณิต ทฤษฎีจำนวน การนับ เรขาคณิต precalculus พีชคณิตขั้นกลาง prealgebra)
5. **เวลาที่คาด:** ทางเลือก A ราว 5.2 ชั่วโมงของการสร้างบน L4 หนึ่งเครื่อง (3.04 M token ที่ 163.7 tok/s อัตราของ card smoke ที่ 36 คำตอบพร้อมกัน)
   หรือราว 2.6 ชั่วโมงบนสองเครื่อง; ทางเลือก B ราว 5.7 ชั่วโมง (3.33 M); บวก setup เครื่องละ 11 นาที; นานกว่านี้ถ้า control วนนานกว่าค่าเฉลี่ยตาม family
   ของ stack (control รอบ 9 ใกล้เคียงค่าเหล่านั้น) หรือ VM ถูกปฏิเสธตอนเริ่ม (m2-m4 ของ session 3 ถูกปฏิเสธ)
6. **การ์ด:** Colab L4 (sm_89, build W4A8) หนึ่งหรือสองเครื่อง; L4 ตามกฎการ์ดของ session 3 (3.95 เทียบ 9.12 CU ต่อล้าน token ของ A100) คาด:
   ทางเลือก A 12.4 CU (+0.43 สำหรับ VM ที่สอง), ทางเลือก B 13.6 CU; FP-c +3.8, ขั้น `st-closing-line` +4.1
7. **engine และ build:** llama.cpp `1deefcca3` + patch channel ของ MIP build เฉพาะ sm_89; Qwen3.5-4B NVFP4 (AxionML) GGUF, KV q8_0,
   `--no-cache-idle-slots -cram 0 --prio 2` หนึ่ง slot ต่อทุกคำตอบที่กำลังรัน; ป้าย **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**; MathBackend แบบ
   Python บน VM (session 3, 0a)
8. **ทดสอบอะไรและทำไม:** (a) model เปล่าล้มเหลวตรงไหนบนแถวที่ไม่เคยเห็นของกรณีของแต่ละ arm (FP-a, FP-b; FP-c ถ้าเพิ่ม) เพื่อให้ทุก arm ใน
   session ถัดไปได้แถวที่กรณีของมันเกิดขึ้น เลือกด้วยบิตคะแนนและ replay ด้วย CPU บนข้อความของ model เปล่าเอง; (b) ทางเลือก A: stack ทำให้ข้อพลาดที่บันทึกไว้
   ของ model เปล่ากลายเป็นถูกหรือไม่ (แถวที่เก็บไว้ 18 ข้อ: development การคำนวณตายตัวหนึ่งครั้ง จึงหาได้ใน class นำทาง); ทางเลือก B: เรื่องเดียวกันบนข้อพลาด
   ที่ไม่มีใครอ่านของ FP-a เทียบ control ที่รันใหม่ (ชุดอ้างผลของ class นำทาง); (c) การแลกเปลี่ยนของ fork bank บนคำตอบถูก; (d) ถ้าเพิ่ม `st-closing-line`
   บน 8 แถวของมัน ติดป้าย "หาได้เท่านั้น" ทุกผลรายงานแยกตาม class ของคำตอบ (ของ model เอง, นำทางโดย software, เขียนโดย software) ไม่รวมกัน; การเสียคำตอบ
   ถูกหยุด arm นั้น
9. **flag ของทุก arm** (ทุก arm มีชุดที่บันทึกอย่างเดียว `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score` ซึ่งนับ
   เท่านั้น):
   - `control`: ไม่มี (model เปล่าผ่าน channel)
   - `stack`: `BEST_STACK`: ค่า inline (`--inline-calc --mathbackend --inline-plain --inline-style general --no-digit-join --guard-progress`),
     ตัวปิด loop (`--loop-close` ใส่ `</think>` เมื่อช่วงคิดวน; `--answer-close` จบ loop ในคำตอบ; `--early-cycle --shape-cap 1024 --cover-cap 32768`),
     `--think-only` (steer ในช่วงคิดเท่านั้น), `--question-quote` และ `--question-line` (ถ้อยคำของโจทย์และการคำนวณตายตัวของมันในช่วงคิด),
     `--approx-put`, `--answer-rewind 2`, `--letter-count`, `--long-value`, `--closed-equation`, `--algorithm-track`, `--repetend`, `--steer-needed`
   - `st-closing-line`: `stack` + `--closing-line` (ที่ loop close ใส่การคำนวณของโจทย์และค่าของมันเป็นบรรทัดสุดท้ายของช่วงคิด แล้วจึงปิด)
   - `st-suppress-wrong`: `stack` + `--suppress-wrong` (ลด token ของค่าที่ software รู้ว่าผิดที่ `=`)
   - `st-relation-put`: `stack` + `--relation-put` (steer ค่าหลังเครื่องหมายความสัมพันธ์)
   - `st-factor-fact`: `stack` + `--factor-fact` (การค้นหาตัวประกอบได้ gcd หรือตัวประกอบที่เล็กที่สุดเป็นข้อเท็จจริง)
   - `st-loop-trim`: `stack` + `--loop-trim` (ตัดรอบที่ซ้ำก่อน `</think>` ที่ loop close)
   - `st-stream-act`: `stack` + `--stream-act` (loop detector ของ stream ทำงานที่จุดเริ่มแทนการนับอย่างเดียว)
   - `st-two-eval`: `stack` + `--two-evaluators strict` (ปฏิเสธค่าที่ตัวประเมินที่สองอ่านต่าง)
   - `bx-stack-all`: `stack` + flag เดี่ยวทั้งเก้ารวมกัน (`--stream-act --glued-equals --closing-line --two-evaluators strict --relation-put
     --suppress-wrong --factor-fact --loop-trim --verified-close`)
   - `bx-route`: `--system-route` (โจทย์ที่เป็นการคำนวณตายตัวหนึ่งครั้งที่อ่านได้แน่นอนถูกตอบโดย software ทันที; ค่าที่ตรวจแล้วถูกเขียน; คำตอบผิดถูกส่งกลับ
     พร้อมเหตุผล)
   - `fb` (`scripts/colab/run_fork_bank_1126.sh`, `B_ARMS='base treat write'`): prefix ที่เก็บไว้แต่ละอันตัดที่ผู้สมัครที่ตรวจแล้ว; `base` ต่อโดยไม่เปลี่ยน,
     `treat` ปิดช่วงคิดที่นั่น (`--verified-candidate-close`: model ตอบค่าที่ตรวจแล้วของตัวเอง), `write` ให้ software เขียนค่านั้น; ที่เหลือรันด้วย flag ของ
     arm ที่เก็บไว้

## 10. สมมติฐาน (ระบุไว้)

1. ข้อพลาดของ control รอบ 9 มาจากรายการบางส่วน (คำตอบ stuck และคำตอบผิดข้าง close ของ General); ชนิด loop ของข้อพลาดของ control คือป้ายของ close ของ
   General บน key เดียวกัน ไม่ใช่การอ่าน loop ของ control เอง records อยู่ใน PC ของผู้พัฒนา
2. ข้อความหลังการกระทำใน replay คือข้อความที่เก็บไว้ของ arm ของ MIP (หรือสำหรับ m1 ของ arm นั้นเอง): reach คือที่ที่ arm ทำงานได้บนข้อความแบบนั้น ไม่ใช่บน
   ข้อความของ model เปล่า ยกเว้นที่รอบแรกให้ข้อความนั้นมา (หมวด 6)
3. ใช้ stand-in tokenizer (encode แบบ greedy) ใน replay; ตำแหน่งของการกระทำอ่านด้วยระยะเผื่อ 32 token (หมวด 3)
4. token ต่อคำตอบ: ค่าเฉลี่ยตาม family ของ stack ที่บันทึกไว้ ใช้เท่ากันกับ control และทุก arm; 163.7 tok/s ของ L4 วัดบนงานของ pilot MATH ที่ 36 คำตอบพร้อมกัน
5. อัตราการแก้: มีบันทึกเฉพาะ stack (0.75), `--closing-line` (0.6 บน 5 แถว ไม่มี control คู่), `--loop-trim` (0.07) และ `--answer-rewind`; arm อื่นคิดที่ 0.5
   ซึ่งเป็นสมมติฐาน
6. ผลที่คาดของรอบแรกสมมติว่าอัตราการพลาดตาม family ของรอบ 9 (PC layer, บรรทัด prompt single number) ใช้ได้กับแถวที่ไม่เคยเห็นของ module เดียวกันบน
   Colab L4
7. แถว development: ทุกแถวที่เก็บไว้ที่ระบุที่นี่เคยถูกอ่านแล้ว (T13 อ่านทุกคำตอบผิด; กฎเขียนจาก token-channel และ frozen10) ส่วน A และ B บนแถวเหล่านี้หาการได้
   และข้อบกพร่อง การอ้างผลต้องใช้แถวของรอบแรกที่ไม่มีใครอ่าน
8. `dm_div_big` 535, 565 และ 9520 เป็นการพลาดเรื่องรูปแบบที่ convention hedge + decimal นับว่าถูก (ชุดที่ 3): การได้ที่นั่นคือการเปลี่ยนรูปแบบ รายงานทั้ง
   exact strict และ convention เคียงกัน
9. audit ของ route (a) สุ่มแถวที่ model ไม่เคยเห็น; เป็นการตรวจคำตอบของ software เองเทียบเฉลยของ generator ไม่ใช่การรัน model
10. m1 ของ session 3 คือการดึงครั้งสุดท้าย (303 คำตอบ; ขั้น `pc` จบ `failed -15` โดยทุก arm ถูกตัด): แต่ละ arm เสร็จ 9 ถึง 22 จาก 40 คำตอบ คู่ของมันจึงไม่ครบ
11. ค่าคงที่ที่ไม่มีแหล่งที่มั่นคง (หมวด 7): 0.75 ของ control, f 0.6 ของ `--closing-line`, หน้าต่างของกฎการตัดแถว (8 token ก่อน 40 token หลังบรรทัดผิด
    บรรทัดแรก) ใช้ในการกำหนดขนาดและการเลือก ไม่มีผลใดอาศัยค่าเหล่านี้

## 11. audit ของ 2026-11-28: สิ่งที่ตรวจแล้ว และสิ่งที่ยังเปิดอยู่

ที่มา: "master agent ตรวจแล้ว" หรือ "audit รายงาน" ตามที่แต่ละข้อระบุ; การนับ loop trim ใหม่ การพิสูจน์ว่าแก้เฉพาะบันทึก นิยามของ stream act และการทดสอบตัวอ่าน
approx รันโดย agent ที่เขียนหมวดนี้ (CPU บน laptop นี้)

- **บันทึกของ loop trim (แก้แล้ว)** ภายใต้ `--loop-trim` การตัดแต่งที่เกิดก่อน question quote ที่ steer ภายใต้ `--channel` (ทุกข้อที่อ่านเป็นการคำนวณตายตัว
  หนึ่งครั้ง) ไม่ทิ้ง event ไว้ `bed4_read.py`, `bed4_rows.py` และ `integration_gate.py` จึงนับได้ W 2 คำตอบ / 1 ข้อ และ R 0 ตอนนี้ `tir4b` บันทึกมัน
  (`loop trim`, `cut_tokens`) ตัวนับทุกตัวอ่านผ่าน `tir4b.loop_trim_cut` และมี unit test ที่ล้มบนโค้ดเดิม พิสูจน์แล้วว่าแก้เฉพาะบันทึก: สองงาน
  (`st-loop-trim--p24-a`, `--p24-b`, 4 คำตอบ) replay ด้วย `tir4b` เดิมและที่แก้แล้วบนข้อมูลเข้าเดียวกันให้ข้อความและ out_ids เหมือนกันทุก byte; การรันที่แก้แล้ว
  เพิ่ม event `loop trim` หนึ่งตัวใน 3 คำตอบ และไม่เปลี่ยน event อื่นเลย บนทั้ง 76 คำตอบ (replay ครั้งแรกเทียบครั้งที่แก้แล้ว ซึ่งรันขณะที่ CPU รัน replay
  อีกสองชุดและ unit suite ไปด้วย) 72 คำตอบเหมือนกันทั้งข้อความ out_ids และทุก event ยกเว้น `loop trim` สองงานที่มีอีก 4 คำตอบ (tc-miss1-a, tc-miss1-b)
  replay ซ้ำ ด้วยโค้ดเดิมอีกครั้งและโค้ดที่แก้แล้วบน CPU ที่ว่าง: `dm_div_big-5070#1` และ `dm_mixed_longer-9951#0` จึงเหมือนกัน (plan ของ channel มาช้าขณะ
  เครื่องมีงานหนัก); `dm_div_big-5070#0` ต่างกันระหว่างสองการรันของโค้ดเดิมเอง; `dm_div_big-1395#0` ไม่มีการตัดแต่ง บรรทัดที่เปลี่ยนจึงไม่เคยทำงานกับมัน และมัน
  แยกที่ stream step back (token 376 หรือ 814) ซึ่ง replay ของ stack ที่ไม่มี `--loop-trim` ก็เป็น 376 ทั้งสี่เป็นจังหวะเวลาของ replay ไม่ใช่บันทึก การนับใหม่บนทั้งสิบแหล่ง: W 22 คำตอบ / 12 ข้อ และ R 24 คำตอบ / 18 ข้อ ตัด 23,747 token การตัดแต่ง 44 จาก 46 ครั้งบันทึกเป็น event `loop trim` (2 ครั้งอยู่บน `loop close` ธรรมดา); `bed4_read.py` บน replay ที่แก้แล้วให้ค่าเดียวกัน (`results/bed4/reach.json`, `reach.txt`) และเท่ากับ (diff ของ master agent เองเทียบ replay ของ
  stack: W 22 / 12 ข้อ, R 24 / 18 ข้อ)
- **gate ของ `st-loop-trim` และ `bx-stack-all`** การตัดแต่งบนคำตอบถูกเป็นการกระทำบนคำตอบถูก: ต้องอ่านทุกตัวก่อน arm ใดในสองตัวนี้จะรัน (`AGENTS.md` gate ของ
  A100 "every such act read and understood") id ของมัน (ข้อความคำตอบอยู่นอก repository): `dm_div_big` 245#0, 245#1, 5398#0, 5398#1, 8575#0, 8575#1, `dm_mixed_longer` 243#0, 243#1, 2628#0, 5377#1, 8538#1, `dm_mul_div_longer` 244#0, 2638#0, 2638#1, 7944#0, 7944#1 (frozen10 a); `dm_div_big-2783#0` (tc-dev1-b); `dm_div_big-5070#0` (tc-miss1-b); `dm_div_big-535#1`, `dm_mul_div_longer-8068#1` (frozen10 a2); `dm_div_big` 7616#0, 9520#0 (frozen10 a3); `dm_mixed_longer-9951#0` (tc-miss1-a); `dm_simplify_surd-9937#1` (p24 b)
  **อ่านแล้ว 2026-11-28** (subagent Opus, `mip-work/bed4/trim-read/`; master agent สุ่มตรวจ dump แล้ว): การตัดแต่งบนคำตอบถูกทั้ง 24 คำตอบ / 18 ข้อ (`div_big` 11 / 8, `mixed_longer` 6 / 5, `mul_div_longer` 6 / 4, `simplify_surd` 1 / 1) เป็น event `loop trim` ที่ตัดเฉพาะส่วนซ้ำ: ทุกตัวอักษรที่ตัด เท่ากับตัวอักษรก่อนหน้าหนึ่งคาบของ loop (คาบ 26-654 ตัวอักษร ตัด 5-41 รอบ; สร้างข้อความที่ตัดจาก replay ของ stack บนคำตอบเดียวกัน) จึงไม่มีสิ่งใดหายไป ที่รอบที่เก็บไว้ไม่มี; ค่าสุดท้ายอยู่ในข้อความที่เก็บไว้ 24 จาก 24 (4 คำตอบ / 4 ข้อ อยู่เฉพาะในบรรทัดของ software) replay แสดงไม่ได้ว่า model เขียนอะไรหลังการตัด (ต้องรันจริงแบบคู่) ยังเปิด: replay ของการตัดแต่งบน `dm_mixed_longer-9951#0` ทิ้งบรรทัดโจทย์ที่ replay ของ stack รุ่นเก่าใส่ (จัดแนวด้วย offset 65 token; ยังหาสาเหตุไม่พบ) ครบ gate สำหรับ 24 คำตอบนี้ integration gate ผ่านบน `d4efd8b` (2026-11-28 master agent รันเอง: 46 ชุด flag 4,065 วินาที log `mip-work/gate-d4efd8b.log`)
- **จำนวนของ `st-stream-act` ขึ้นกับนิยาม** stream action แบบ step back ของ `algorithm_track` เป็นของ stack: `stack` เปล่าทำตัวเดียวกันใน replay เดียวกัน
  (W 8 และ R 18 event บน 7 แหล่ง) การกระทำของ arm เอง (loop detector: `early_cycle`, `repeat_cycle`, `line_back`): W 13 คำตอบ / 8 ข้อ บวก 1 คำตอบที่มีเพียง
  `stream action refused`; R 21 / 16 ข้อ ถ้านับทุก event ชนิด `stream action` ได้ W 14 / 9 และ R 25 / 17 (การนับของ master agent) และถ้ารวมการปฏิเสธได้ W 15 / 9
- **ปิดแล้ว 2026-11-28 อันตรายการอ่านผิด: ตัวอ่านค่าทุกตัวปฏิเสธทศนิยมที่ติดหลังสิ่งที่ปิดตัวถูกดำเนินการแล้ว** (mip-research#27) กฎจากสัญกรณ์:
  ทศนิยมที่เขียนโดยไม่มีหลักหน้าจุด (`.5`) เป็นตัวเลขได้เฉพาะที่ที่ตัวถูกดำเนินการเริ่มได้ (ต้นนิพจน์ หลังตัวดำเนินการ หลังความสัมพันธ์ หรือหลังวงเล็บเปิด);
  ถ้าอยู่ถัดจากหลักตัวเลข วงเล็บปิด ปีกกาปิด แท่งปิด `\rfloor` `\rceil` เครื่องหมาย `!` ของแฟกทอเรียล หรือเครื่องหมายองศา ไม่ว่าจะมีช่องว่างคั่นหรือไม่
  `X.5` ไม่มีการอ่านเดียว (การคูณกับ 0.5 ตัวเลขที่ติดกับเลขชี้กำลัง ตัวเลขขององศาที่ต่อกัน หรือจุดจบประโยคแล้วเริ่มตัวเลขใหม่) จึงไม่มีการใส่หรือตรวจค่าบนมัน
  จุดร่วมจุดเดียวคือ `mathexpr.point_after_operand` ซึ่ง tokeniser ของ mathexpr และ exactexpr เรียก (จึงครอบคลุมตัวอ่าน `=` inline calc ทั้งมีและไม่มี
  `--mathbackend` ตัวอ่าน approx และการประเมินของตัวอ่าน closed relation) และการไล่จุดเริ่มของ `mathexpr.expression_before` กับ
  `unified_detect._start_refused` เรียกด้วย (`(2+3) .5 + 1` จึงไม่หล่นไปอ่านหาง `.5 + 1`); `second_eval` มีสำเนาของตัวเอง (ไม่ใช้โค้ด parse ร่วม)
  ปิดด้วย: mathexpr เคยอ่าน `90^\circ.5` เป็น 90.5 (ตัดเครื่องหมายองศาแล้วตัวเลขสองตัวต่อกัน) และตัวประเมินตัวที่สองเคยอ่าน `(2+3).5`, `\frac{1}{2} .5`
  และ `|-2|.5` เป็นการคูณ ยังอ่านได้: `.5`, `-.5`, `x = .5`, `3 \cdot .5`, `(2+3) \cdot 0.5`, `|.5 - 1|`, `\sin .5` ไม่อยู่ในกฎนี้และคงเดิม: `2^3.5`
  (มีหลักหน้าจุด; exactexpr อ่านเลขชี้กำลัง 3.5) test: `tools/test_igc_glued_point.py` (9 test; บนโค้ดเดิมล้ม 7 สองตัวที่ผ่านคือตัวกันรูปที่ยังอ่านได้
  และตัวกันของตัวอ่าน closed equation ซึ่งอ่านเฉพาะจำนวนเต็ม) **ยังต้องรันชุด unit test ทั้งชุดบน tree ที่แก้แล้ว:** บนโค้ดเดิมผ่าน 1,780 test (ข้าม 71);
  บน tree ที่แก้แล้ว harness หยุดการรันเพราะหน่วยความจำเหลือน้อย ถึงจุดนั้นไม่มี test ล้ม และ module test ที่ถึงตัวอ่านที่แก้ผ่านหมด (32 module ที่ import ตัวอ่านเหล่านี้: 684 test ผ่าน ข้าม 1; อีก 40 module ที่ถึงตัวอ่านผ่าน tir4b และตัวอ่านอื่น: 452 test error 1 คือ `test_i9_wiring` ClosingLine ซึ่ง stub ไม่มี `queue_steer` และล้มแบบเดียวกันบนโค้ดเดิมเมื่อรัน module นั้นเดี่ยว จึงไม่ได้มาจากการแก้นี้)
  จนกว่าทั้งชุดจะผ่านบน tree ที่แก้แล้ว gate ก่อนขั้น stack ยังไม่ครบ
  event ค่าที่บันทึกไว้ที่กฎนี้ปฏิเสธ (รัน tokeniser ที่แก้แล้วบนทุกนิพจน์ที่เก็บไว้): การรันจริง 0 จาก 74,552 (`results/` 25,749 / 185 ข้อ, `keep-2026-11-25`
  48,108 / 233 ข้อ รวมเป็น 73,857 ข้างบน; pull ของ `l4-session3` 695 / 5 ข้อ); replay บน CPU 10 จาก 236,795 ทั้งหมดเป็นข้อความเดียวของ
  `dm_div_big-2783#0` ใน replay tc-miss1-a สิบตัว
  replay (`bed4_reach.py` งาน `stack--tc-miss1-a` 10 คำตอบ; โค้ดเดิมที่ `646e592` และโค้ดที่แก้ รันทีละตัวบน laptop นี้): ที่ `dm_div_big-2783#0`
  การใส่ค่าบนข้อความที่ติดกันหายไป และข้อความที่เก็บไว้ที่ตามมา (`0.77 \times 10^{-5} =`) ได้ค่าที่ `=` เป็น 0.0000077 (ถูก; event 1,648 ทั้งสองครั้ง);
  การต่อครั้งก่อนหน้า คือค่า approx ของ software `7.698423489 \times 10^{-5}` ตามด้วย `.71` ที่เก็บไว้ ยังเป็นข้อความของ fake server และตอนนี้ไม่มีตัวอ่านใดอ่านมัน
  7 คำตอบเหมือนเดิมทั้งข้อความและ event; `dm_div_big-5070#0` และ `#1` ต่างกันที่ approx put บน `1/\ln(1237763)` และ `11294 / 2475526` (ไม่มีจุดที่ติดกัน;
  ตัวอ่านที่แก้แล้วอ่านทั้งสอง) ตรงที่แผนของ channel มาถึงหรือไม่มา (fake server บันทึกแผนที่พลาด 32 และ 45 ครั้ง; การรันของโค้ดเดิมก็ต่างจาก replay
  ก่อนหน้าของตัวเองที่ `5070#0`): เป็นจังหวะเวลาของ replay ไม่ใช่กฎ (ข้อความ 5070 ของทั้งสองการรันไม่มีตำแหน่งที่กฎนี้ใช้;
  event ที่เกินมาหนึ่งตัวใน `5070#0` ของการรันที่แก้แล้วเป็น steered value บน `1/7` ของ model เอง) replay ใหม่เฉพาะ `stack--tc-miss1-a`;
  replay tc-miss1-a อีกเก้าตัวและ `results/bed4/reach.*` ยังมี event เดิม ข้อมูลเข้า ผลลัพธ์ และ script: `C:\Users\top00\mip-work\bed4\reach-gluedfix\`
  บันทึกของข้อค้นพบตามที่เขียนครั้งแรก: ที่ `dm_div_big-2783#0` (tc-miss1-a) ในทุก replay บนฐาน stack
  ตัวอ่าน approx อ่าน `7.698423489 \times 10^{-5}.71 \times 10^{-5} / 2.22` และใส่ค่าบนมัน ข้อความเป็นของ fake server: หลังค่าที่ software steer การห้าม
  ตัวเลขหนึ่งขั้นกินตัวเลขที่เก็บไว้ไป แล้ว server เสนอ token ถัดไปที่เก็บไว้ คือ `.` และตัวเลข ค่าของ software จึงต่อกับส่วนที่เหลือของตัวเลขที่เก็บไว้ (การต่อแบบ
  เดียวกันเกิดก่อนหน้านั้นในคำตอบเดียวกัน) การอ่านเป็นของตัวอ่าน: ทดสอบบน PC แล้ว ตัวอ่าน approx อ่าน `10^{-5}.71` เป็น 7.1 x 10^-6, `2^{3}.5` เป็น 4 และ
  `(2+3).5` เป็น 2.5 และตัวอ่าน `=` อ่าน `(2+3).5 =` เป็น 2.5; การห้ามหลังค่าห้ามตัวเลข `/` และคำบอกหลัก ไม่ห้าม `.` ข้อความแบบนี้ไม่มีการอ่านมาตรฐาน
  การใส่ค่าบนมันจึงผิด "จริงภายใต้ทุกการอ่าน" **เกิดได้ในการรันจริง แต่ไม่มีในบันทึก:** ไม่มี event ค่าใดในไฟล์ records 31 ไฟล์ของการรันจริงที่เก็บไว้
  (`results/`, `keep-2026-11-25`; event ค่าที่มีนิพจน์ 73,857 ตัว) ที่นิพจน์มีทศนิยมติดหลัง `}` หรือ `)` จะกั้นหรือไม่เป็นการตัดสินของ master agent บนตัวเลขนี้;
  ถ้ากั้น จะกั้นทุกขั้นที่รัน stack: stack เทียบ control ของทางเลือก A, ขั้น stack ของทางเลือก B และ `fb` (รันด้วย flag ของ stack ที่เก็บไว้) จนกว่าตัวอ่านจะ
  ปฏิเสธตัวเลขที่ติดหลังวงเล็บปิด (การแก้จากสัญกรณ์ พร้อม test) และอ่าน replay ของ stack ใหม่
- **ค่า (audit รายงาน)** ทุกการกระทำของ point arm ทุกตัวถูก; stack 17,575 ค่า ถูก 17,552 ผิด 0 ตัวประเมินของ audit อ่านแบบแม่นตรงไม่ได้
  23 (รูป congruence 17, transcendental 6); 86 ค่าที่เคยปล่อยว่าอ่านไม่ได้ อ่านด้วยมือ: ถูกทั้งหมด; ค่า `long division factor` 6 ค่าที่ถูกทักตอนแรก อ่านในบริบท:
  ถูกทั้งหมด
- **แถวและ W (audit รายงาน; ชุด flag master agent ตรวจแล้ว)** หมวด 3 และหมวด 4: ทุกแถวที่ทดสอบได้ตอนนี้เป็น development; 4 จาก 8 แถว A ของ
  `st-closing-line` ไม่มีบันทึกว่า control พลาด; W ขาดข้อพลาดของ `l4-smoke/s2` และ `l4-session2/2` บน 535, 565, 9520; p24 b รันด้วย `--channel
  --relation-put --suppress-wrong`, p24 c ด้วย `--channel --execute --loop-block`, arm `a` ของ token-channel ไม่มี channel
- **records ของ control รอบ 9 ไม่อยู่ในเครื่องนี้** `results/round10/replay_gate.py` อ่านมันจาก PC อีกเครื่องของผู้พัฒนา (`C:/Users/xenod/mip-work/a100`,
  `r9a-ctrl`, `r9b-ctrl`, ...) **ใช้ไม่ได้** (ผู้พัฒนา 2026-11-28: เข้าถึงเครื่องนั้นไม่ได้) จึงไม่ได้ replay
  `bx-vcc`, `bx-wp-*` และ `st-closing-line` บนข้อความของ control เอง อัตราการพลาดของ control จะมาจากรอบแรกของ control ที่รันจริง (FP-a, FP-b) แทน
  ระหว่างนี้รายการ `stuck` บางส่วนเป็นอัตราของ control ที่เก็บไว้เพียงอย่างเดียว และกำหนดขนาด FP-a โดยไม่มีมัน
- **เข้าถึงได้แล้ว (2026-11-29, ERRATA MR-55):** ตอนนี้ repo รันบนเครื่องนั้นแล้ว records อยู่ที่ `C:/Users/xenod/mip-work/a100/pc/` (`r9a-ctrl`, `r9b-ctrl`, ...) จึง replay บนข้อความของ control เองได้
- **การตัดสินที่ยังเปิดสำหรับผู้พัฒนา**
  1. ~~ดึง tarball ของ DeepMind (2.33 GB) สำหรับ FP-d และ FP-e หรือไม่?~~ **อนุมัติแล้ว** (ผู้พัฒนา 2026-11-28) อ่านแบบ stream ครั้งเดียว
     เก็บเฉพาะไฟล์ module ของ `interpolate/` และ `extrapolate/` ไว้นอก repo (`mip-work/dm-v1.0-full` ด้วย `scripts/pc/dm_stream.py`):
     md5 ของ stream ตรง (`c5f9590b...`, 2,333,082,954 byte); 71 ไฟล์ (interpolate 56, extrapolate 15, 53 MB, `*_composed` 17) sha256 ของแต่ละไฟล์อยู่ใน
     `stream.log`; สามไฟล์ของ FP-d: `extrapolate/arithmetic__div_big` `c992096b...`, `interpolate/arithmetic__simplify_surd` `d3e4dbfc...`,
     `interpolate/probability__swr_p_sequence` `2d87d913...`; ไฟล์ที่ชุดที่ 2 ใช้ตรงกับสำเนาเดิมทุก byte **สุ่มแล้ว 2026-11-28** (`scripts/pc/bed4_fp_de.py`
     กฎเขียนไว้ก่อนอ่านแถวใด; id, module และตัวนับเท่านั้นอยู่ใน `results/bed4/ids-fp-de.json` แถวอยู่นอก repo ที่ `mip-work/bed4/firstpass/fp-d`, `fp-e`;
     ตัด id ที่เคยเห็น 706): FP-d `div_big` 80, `simplify_surd` 15, `swr_p_sequence` 15 (บรรทัดกลางของชุดที่ 2 เพราะข้อพลาดของ stack ใน frozen10
     บันทึกภายใต้บรรทัดนั้น) trust gate ไม่ไว้ใจข้อใดเลยใน 110 ข้อ และ route (a) ไม่ตอบข้อใด: บน FP-d point บนฐาน stack ทำงานได้ แต่การกระทำที่ผ่าน gate ทำไม่ได้
     FP-e: สุ่ม 30 แถวจากทั้งสี่ module ที่เป็นตัวเลือก นับจากตัวโจทย์อย่างเดียว: ทั้งสี่ gate อ่านทุกข้อเป็น `not read` (ไว้ใจ 0) route (a) ตอบ 0 และตัวให้คะแนน
     อ่านเฉลยของตัวเองถูกทุกข้อ ขั้นสุดท้ายของกฎ (แถวที่ไว้ใจมากที่สุด) จึงแยกไม่ออก และลำดับเมื่อเสมอเลือก `numbers__gcd_composed` กับ
     `numbers__div_remainder_composed` **การกระทำที่ผ่าน gate (`--wrong-path`, การปิด) ทำงานบน FP-e ไม่ได้ตามที่ gate เป็นอยู่**: FP-e ใช้ได้กับ `convention`
     และ arm ของ Sandbox เท่านั้น การใช้ "`--wrong-path` ที่มากกว่าการคำนวณตายตัวหนึ่งครั้ง" ตามแผนต้องให้ gate อ่านโจทย์แบบ composed ได้ก่อน
  2. รัน `bx-route` จริงก่อนการตรวจรอบ 5 หรือไม่? แบบรันจริงเป็นเพียง smoke; การได้ของมันคือจำนวนข้อที่ control พลาดบนแถวที่มันเขียน
  3. เพิ่ม FP-c (+3.8 CU) หรือไม่?
  และการเลือกระหว่างทางเลือก A และ B (หมวด 8)
