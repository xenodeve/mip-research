# Bed 4, the per-arm bed: each arm on the rows where its own case occurs (2026-11-27)

Master plan T27 (supersedes [bed 3](2026-11-27-miss-bed-plan.md), whose pool, rules and power model it reuses). The developer
(2026-11-27): "find test sets that reflect, for each arm, the mechanism MIP can work on, where the plain model without MIP does badly,
so there is a gap in which MIP can prove it really helps." Nothing here ran a model: CPU only, on the laptop. Thai mirror below.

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

**The answers.** W = every stored miss of the NVFP4 stack runs (token-channel dev1/dev2/miss1 a and b, PC layer; frozen10 a/a2/a3 and
p24 a/b/c, Colab L4), wrong by the exact scorer or not `stop`, MATH level 5 kept out: **31 answers, 15 questions, 5 families**
(`div_big` 9, `simplify_surd` 2, `swr_p_sequence` 2, `mixed_longer` 1, `mul_div_longer` 1). R = the right answers of those questions in
the same runs (13 answers, 11 q) and frozen10 a's right answers (32 answers, 16 q). `st-stream-act`, `st-glued-equals` and `st-two-eval` ran on 6-7 of the 10 sources before the replay was stopped (trade-off arms; `python scripts/pc/bed4_reach.py --jobs results/bed4/jobs.json --out C:\Users\top00\mip-work\bed4\reach` resumes them and
skips every job already done; `bx-route` ran on 3 sources and `best-route` on 1, both decided by route (a) at the first token).

### 3.1 Per arm (W: the misses; R: right answers; values checked again independently)

Every count is answers / distinct questions; W = 31 answers / 15 q, R = 45 answers / 27 q (13 paired + 32 of frozen10 a).
"Values" are the arm's own acts' values checked again by `bed4_read.py` (exactexpr and `Fraction`, the gold for an answer-level act).
Full lists: `results/bed4/reach.txt`, per answer `results/bed4/reach.json`.

| Arm | W acted | R acted | Values (right / wrong) | Where on W |
|---|---|---|---|---|
| `stack` | 31 / 15 | 45 / 27 | 17,489 / 0 (86 unread: tracker facts and letter counts in prose) | everywhere; its own value lands on the first false line of 1 class-2 miss (`mixed_longer-9951`): the drop rule |
| `st-closing-line` | 19 / 9 (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1) | 25 / 17 | 44 / 0, every one the gold | at the loop close (T13 class 5 on 10 of the 19, class 4 on 3) |
| `st-suppress-wrong` | 7 / 7 (`div_big` 5, `mixed_longer` 1, `mul_div_longer` 1) | 20 / 15 | 284 / 0 | before the first false line on 1 q (`div_big-565`) |
| `st-relation-put` | 12 / 7 (`div_big` 4, `simplify_surd` 2, `mixed_longer` 1) | 22 / 16 | 227 / 0 | before the first false line on 4 q |
| `st-stream-act` (7 of 10 sources) | 14 / 8 of 16 / 10 | 21 / 16 of 40 / 23 | no value (a cut) | at the loop's onset, before the stack's close |
| `st-factor-fact` | 1 / 1 (`div_big-2783`) | 0 | 1 / 0 (and 1 cut) | after a loop close |
| `st-loop-trim` | 2 / 1 (`swr_p_sequence-3480`) | 0 | no value (a trim) | at the loop close |
| `st-two-eval` (6 of 10 sources) | 1 / 1 of 16 / 10 (`div_big-535`) | 1 / 1 of 8 / 7 | a refusal | - |
| `st-glued-equals` (6 of 10 sources) | 0 of 16 / 10 | 0 of 8 / 7 | - | - |
| `st-verified-close` | **0** | **0** | - | the trust gate refused its write 3 times (`route (a) verbal`) |
| `bx-vcc` | **0** | 10 / 8 (`mixed_longer` 4, `mul_div_longer` 4) | 10 / 0 | - |
| `bx-wp-check` (and `silent`, `fact`, `sentence`: the same detector) | **0** | **0** | - | - |
| `bx-route` (deterministic: route (a) at the first token) | the 2 trusted q written, 13 refused | 20 / 10 written (f10-a's `mixed_longer` and `mul_div_longer`) | 20 / 0 | - |
| `best` (its PC part; the convention fires at every first token, not counted) | 0 | 10 / 8 (its `--verified-candidate-close`) | 10 / 0 | - |

No act on a right answer put a wrong value: every act on R is a value checked right, a cut, or a close at a verified candidate (the
gold).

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
Arms with the same flags share one row: `control` = `bx-control` = `final-control` = `bx-final-control`; `stack` = `bx-stack`;
`st-verified-close` = `bx-vclose`; `best` (its PC part) = `bx-best`; `best-route` (its PC part) = `bx-best-route`.

| Arm | Purpose · class | The case | Plain-model failure on record (this build) | Reach by replay: A (W) / B (R) | Rows and baseline | Status |
|---|---|---|---|---|---|---|
| `control` (= `bx-control`, `final-control`, `bx-final-control`) | the reference: the model alone through the channel | - | - | no act | - | reference |
| `stack` (= `bx-stack`) | do the inline values and the closers turn the plain model's misses right · guided, own | a thinking loop on a fixed computation that never closes; a doubt how the question reads; a slip at an `=` | round 9 control 73 stuck + 64 wrong answers, 47 q (31 DeepMind / 7 families); f 0.75 (51 of 68); m1 MATH L1-4: 1 of 22 | acts on W 31 / 31 (15 q); 17,489 values checked right, 0 wrong (86 unread); the stock replay ends 23 of 76 of these traces `stuck` under control's runtime | A: the 18 plain misses whose text is here (`div_big` 5, `mixed_longer` 5, `simplify_surd` 3, `swr` 2, `mul_div_longer` 2, MATH L2 1) against `control`, 2 seeds; B: m1's 11 MATH questions, already measured (17 pairs, 0-0) | **testable now**: 1.00 to pass at 2 seeds (f 0.75, p 0.74 assumed from round 9's "missed"; development rows, so it finds); claimable on FP-a |
| `st-closing-line` | does the question's computed line before a loop close turn after-close misses right · guided | a loop close on a fixed computation after which the answer gives another form (C), a long division (G) or a wrong value | round 9 control on the same questions: kind C 7 / 6 q, kind D 4 / 4 q (`div_big`); on MIP text T13 class 5: 17 / 9 q; live look 3 of 5 (f 0.6) | W 19 / 9 q (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1); R 25 / 17 q; every value the gold | A: 8 q (`div_big` 2783, 4138, 5070, 535, 565, 9520, 9991; `mul_div_longer-8068`; `mixed_longer-9951` dropped: today's stack steers its false line) against `stack`, 4 seeds; B: 12 q where it acted on a right answer (`div_big` 4, `mixed_longer` 5, `mul_div_longer` 3) against `stack`, 2 seeds | **testable now**: 0.72 to pass at 4 seeds (0.35 at 2; `bed4_power.py`, f 0.6, mean p 0.47); of its 8 rows, `div_big` 535, 565 and 9520 are form misses (assumption 8) and 5070 and 9991 were missed only under the older flag set; a claim on FP-d |
| `st-verified-close` (= `bx-vclose`) | audit: zero wrong written answers; and the gain · written | an answer close cuts a loop after the thinking held the exact value; the box holds another form | T13: 10 q (8 `div_big`) on MIP text; frozen10 fork 3-4 of 5, all form, 0 under the hedge + decimal convention | W 0 / 31, R 0; the trust gate refused its write 3 times (`route (a) verbal`) | none reachable: the stack's misses are in `div_big`, which the gate does not trust; in trusted families the stack missed 1 of frozen10's 40 answers | **not testable** on any row here; testable only where the stack misses a trusted-form question (FP-a with `stack`, or a widened trust gate, T22) |
| `st-loop-trim` | does trimming the repeated rounds before `</think>` keep the answer from continuing the loop · own | a loop close whose context still holds the loop, which the answer copies | stage-3 fork 15 -> 16 of 30 (f 0.07, mixed build) | W 2 / 1 q (`swr_p_sequence-3480`); R 0 | A: `swr_p_sequence-3480` against `stack`; B: m1 2 q (live, 0 lost) | **trade-off and tokens only**: at f 0.07 no bed this size can pass (section 7) |
| `st-factor-fact` | does the gcd / smallest factor stated as a fact end a factor search · guided | a factor search to decide lowest terms or a divisor (kind D) | round 9 control kind D 4 / 4 q (`div_big`); T13 L5/G5 1 q on this build | W 1 / 1 q (`div_big-2783`), value right; R 0 | A: `div_big-2783` against `stack` (1 q: at most 4 pairs; 5 are the fewest that pass) | **a fork test (T11), not a bed**; a bed needs FP-d |
| `st-suppress-wrong` | does lowering a known-wrong value's tokens prevent the slip · guided | a slip at an `=` where software knows the value | T13 class 2 / 3 on MIP text: 9 answers / 8 q | W 7 / 7 q; R 20 / 15 q; every value right | A: 6 q (`div_big` 2783, 4138, 535, 565, 9991; `mul_div_longer-8068`) against `stack`; B: 12 DeepMind q, 2 seeds (m1: 2 MATH q live, 0 lost) | **finds only, cannot pass here**: 0.36 at 4 seeds (f 0.5 assumed, mean p 0.43); a test needs FP-d's rows |
| `st-relation-put` | does the value after a relation sign (`\equiv`, `mod`) steered stop a congruence slip · guided | a wrong residue or relation value | T13 congruence false lines 10 / 4 q (`div_big`), 2 consequential in 1 q | W 12 / 7 q; R 22 / 16 q; every value right | A: 6 q (`div_big` 2783, 4138, 565, 9520; `simplify_surd` 3480, 9937) against `stack`; B: 13 DeepMind q, 2 seeds (m1: 4 MATH q live, 0 lost) | **finds only, cannot pass here**: 0.35 at 4 seeds (f 0.5 assumed, mean p 0.42); a test needs FP-d's rows |
| `st-stream-act` | do the stream loop detectors acting earlier save tokens without a right answer lost · own | the stack's close acts a median 800-2,000 tokens after a loop's onset (L11) | T13: 0 answers whose result a later close changed | W 14 / 8 q, R 21 / 16 q (7 of 10 sources replayed) | A: the 8 q where it acts on a miss (tokens and right answers kept), B: 12 DeepMind q; m1: 2 MATH q live, 0 lost | **trade-off and tokens only** (no gain case on record) |
| `st-glued-equals` | a value after a glued `)=` token steered · guided | a slip after a glued `=` | T13: 0 consequential false lines at a glued `=` | 0 on 16 W and 8 R answers (6 of 10 sources) | B only | **trade-off only** |
| `st-two-eval` | refuse a put the second evaluator reads otherwise · safety | a put with two readings | T13: 14 puts with two readings, none caused a wrong answer | one refusal on W (`div_big-535`), one on R (6 of 10 sources) | B only (m1: 101 refusals, 0 lost) | **audit and trade-off only** |
| `best` (= `bx-best` for its PC part) | the stack + the convention + `--verified-candidate-close` + `--wrong-path check` (+ the fence on MATH): the combination · all classes | the union of its points' cases | m1: 16 of 16, 0-0 against control and stack (MATH, no gap) | W 0 / 31; R 10 / 8 q (its vcc and wrong-path acts; the convention fires at the first token of every answer) | DeepMind: the trusted-form rows of FP-a; MATH: FP-c | **needs a first pass** |
| `best-route` (= `bx-best-route`) | `best` + `--system-route` · + written | as `best`, plus one fixed computation answered at once | as `best` | route (a) writes the 2 trusted W questions at once and is refused on the other 13 (deterministic; the stock replay: 48 of 76 answers refused, 24 written) | as `best` | **needs a first pass** |
| `bx-route` | audit: zero wrong written answers; the gain is control's miss rate on the rows it writes · written | one fixed computation the plain model loops on or slips | round 9 control: `mixed_longer` 5 of 10 q, `mul_div_longer` 2 of 10 q | **audit: 6,000 of 6,000 unseen fixed-arithmetic rows written = gold, 0 wrong; 0 of 1,000 `linear_1d` rows answered** (`results/bed4/route-audit.txt`); on W: 2 q written, 13 refused | A: the 7 trusted-form plain misses here (`mixed_longer` 1391, 3480, 4125, 5053, 9951; `mul_div_longer` 1395, 5942) against `control`; then FP-a | **audit done (CPU)**; its live run on 7 rows is the developer's call: the T21 waiver was for session 3 only and outside review round 5 has not run |
| `bx-vcc` | does a verified candidate closing the thinking end the plain model's loop on a value it already has · own | the model wrote the asked value, it checks true, and the loop goes on until `stuck` (kinds A, C) | round 9 control kind A 10 / 7 q, kind C 7 / 6 q; only 3 of those q are in a trusted form | W 0 / 31; R 10 / 8 q (right answers in `mixed_longer` / `mul_div_longer`, every candidate the gold): its B rows | A: the 7 trusted-form plain misses, reach unknown (their control text is on the developer's PC); B: 8 q; then FP-a + a CPU replay on control's text | **needs a first pass** (FP-a) |
| `bx-wp-check`, `bx-wp-silent`, `bx-wp-fact` | does stepping back on a path proved false (the check opened in the model's manner / silent / the fact alone) fix the slip · guided | a false closed equation or candidate in a trusted form that the model builds on | T13 D2 / D8: 1 q (`mixed_longer-9951`) on MIP text; control's own false lines unread (PC) | W 0 / 31 (`check`; `silent` and `fact` share its detector); it fired on no replayed answer here and "run only" in the integration gate, so its reach of 0 is not yet verified as a detector, not only a trust-gate effect | as `bx-vcc` | **needs a first pass** (FP-a), and a detector check on a constructed false line first |
| `bx-wp-sentence` | **hint comparison** against `bx-wp-check` (its token-stream twin), the last time (T26) | as `bx-wp-check` | as `bx-wp-check` | as `bx-wp-check` | the rows FP-a gives `bx-wp-check` | **comparison; needs a first pass**, or cut with T26 unrun (the developer's call) |
| `bx-conv` | the three points of `best` on control's base, DeepMind · all classes | the union | as `bx-vcc` | the convention fires at every first token; the rest as `bx-vcc` / `bx-wp-check` | as `bx-vcc` | **needs a first pass** |
| `bx-stack-all` | the nine single flags together on the stack: do they interact · all | - | - | the union of the `st-*` rows | the union of the `st-*` A rows (12 q) against `stack`, 2 seeds | **testable now** (an interaction check, not a gain) |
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

Each arm on its own rows (`bed4_power.py`, `p_pass_rows`, exact; `results/bed4/power.txt`): the stack against control on its 18 rows 1.00 at
2 seeds; `st-closing-line` on 8 rows 0.72 at 4 seeds; `st-suppress-wrong` and `st-relation-put` on 6 rows each 0.36 and 0.35 at 4
seeds (f assumed); `bx-route` 1.00 (its writes are right by the audit). Every arm on first-pass rows is compared with a fresh
reference on the same rows and seeds, never with the first pass itself (selected misses regress to their mean; bed 3 section 6).

So: the stack against control (p about 0.7-0.9 on selected plain misses, f 0.75) passes with 5-8 rows at 2 seeds; `st-closing-line`
(p about 0.47 on its rows, f 0.6) needs about 10 rows at 4 seeds; `st-loop-trim` at f 0.07 cannot pass on any bed this size and is
measured for its trade-off and tokens only; an arm with no rate on record is sized at f 0.5 (27 rows at p 0.5, 2 seeds).

## 8. One session for every ready test (sketch)

The rule (`AGENTS.md`, "One Colab session carries every test that is ready"): every test that is ready runs in one session; the
form the developer chose for session 3 is several L4 VMs at once. The card by the rule of section 0b of the session-3 plan: the L4
(3.95 CU per million tokens against the A100's 9.12 on the same workload). Each VM fills its 36 slots from the start. What is ready
now: the three first passes on this machine's files, the stack against control on the stored plain misses, the stack-base points on
their own stored rows, the interaction check, and the fork bank `fb`, which never ran. What is not ready: every control-base point
(`bx-vcc`, `bx-wp-*`, `bx-conv`, `bx-route` beyond its 7 rows, `bx-best*`), `convention` and the Sandbox arms, the final stages: they
wait for this session's first passes and their CPU replay; FP-d and FP-e wait for the tarball.

| VM | Stage | Rows x seeds x arms = answers | Tokens (family means) | CU | L4 minutes |
|---|---|---|---|---|---|
| L4-1 `fp` | FP-a (`control` on 100 unseen `mixed_longer` / `mul_div_longer`) and FP-b (`control` on 40 unseen `linear_1d`) | 140 x 2 x 1 = 280 | 1.99 M | 7.9 | 203 |
| L4-2 `pv` | the stack against control on the 18 stored plain misses; `bx-route` and `control` on the 7 trusted-form plain misses (shared `control` answers; `bx-route` only if the developer allows a write arm before review round 5, T21); FP-c (`control` on 97 unseen MATH L3-L4); `fb` (the regated fork bank: 6 stored prefixes of right answers in trusted forms, kind B, `--verified-candidate-close` at its place, arms base / treat / write, 4 samples: a behaviour and trade-off test) | 18 x 2 x 2 + 7 x 2 x 1 + 97 x 2 x 1 + fb = 72 + 14 + 194 + fb | 0.93 + 0.11 + 0.97 + 0.12 = 2.13 M | 8.4 | 217 |
| L4-3 `pt-a` | the stack-base points' gain rows: `stack` on the union of their A rows (12 q), and each point on its own A rows (`st-closing-line` 8, `st-suppress-wrong` 6, `st-relation-put` 6, `st-stream-act` 8, `st-factor-fact` 1, `st-loop-trim` 1, `st-two-eval` 1), 4 seeds | 48 + 124 = 172 | 3.00 M | 11.8 | 305 |
| L4-4 `pt-b` | their trade-off rows: each point on its own B rows (DeepMind; the MATH ones were measured in m1) and `stack` on those not in the A union (16 q), 2 seeds; `bx-stack-all` on the A union, 2 seeds | 154 | 2.10 M | 8.3 | 213 |
| **total** | | 886 + `fb` | 9.22 M | 36.4 (+ 1.7 CU for four setups of 11 minutes) | wall about 5-5.5 h, four VMs at once |

A smaller core, if the developer wants one: L4-1, L4-2 and L4-3 only (the trade-off part in the next session): 732 answers + `fb`,
7.12 M tokens, 28.1 CU + 1.3. `st-factor-fact`, `st-loop-trim` and `st-two-eval` have 1 row each: they are observed, not tested (5
discordant pairs are the fewest that can pass); their test is a fork test (T11) or FP-d.

The longest stored answer in L4-3's rows is 72,580 tokens (`dm_div_big-2783`); at about 4.5 tok/s an answer with 36 in flight it alone takes about 270
minutes, so L4-3's wall time is set by it, not by its total. Then, on this machine: `select_best.py`'s comparisons for the points that
ran; the CPU replay of `bx-vcc`, `bx-wp-*`, `bx-route`, `st-closing-line` and `convention` on FP-a / FP-b / FP-c's control text (free),
which gives each control-base arm its own A rows; the API reader. The next session runs those arms on their rows, the stack against
control on FP-a's selected rows (the claim slice), and the final stage on a miss-selected unread slice.

## 9. The nine-item report (draft, for the developer's approval before any run)

1. **How many:** 886 answers + `fb` on four VMs (section 8): L4-1 280 (FP-a 200, FP-b 80); L4-2 280 + `fb` (stack vs control 72,
   `bx-route` 14, FP-c 194; `fb` 6 fork rows x 3 arms x 4 samples); L4-3 172; L4-4 154. 36 stored questions (and the fork bank's 6 prefixes), 237 unseen ones.
2. **Sets:** DeepMind Mathematics v1.0 module files already on this machine (`extrapolate/arithmetic__mixed_longer`,
   `extrapolate/arithmetic__mul_div_multiple_longer`, `interpolate/algebra__linear_1d`; unseen rows drawn by `bed4_rows.py`, seeds
   `bed4-fp-<module>`); MATH-500 levels 3-4, every question not in stored work (97); the stored development rows of round 9, token-channel,
   frozen10 and p24 (`dm_div_big`, `dm_simplify_surd`, `dm_swr_p_sequence`, `dm_mixed_longer`, `dm_mul_div_longer`) and one MATH L2
   question of session 3; ids in `results/bed4/ids.json`, rows in `C:\Users\top00\mip-work\bed4\`.
3. **Difficulty:** first passes: unseen rows of modules where round 9's control missed 50 % (`mixed_longer`) and 20 % (`mul_div_longer`)
   of the questions, `linear_1d` unmeasured, MATH L3-4; stored rows: questions the plain model or the stack missed on record.
4. **Kind:** arithmetic (one fixed computation: every DeepMind row but `swr_p_sequence`, which is probability on strings), linear
   equations, MATH L3-4 (algebra, number theory, counting, geometry, precalculus, intermediate algebra, prealgebra).
5. **Expected time:** L4-1 203, L4-2 217, L4-3 305, L4-4 213 minutes of generation at 163.7 tok/s (the card smoke's rate at 36 in flight),
   plus 11 minutes of setup each; L4-3's wall time at least 270 minutes (its longest stored answer, 72,580 tokens, at about 4.5 tok/s);
   longer if control loops longer than the stack's family means (round 9's control ran close to them) or a VM is refused at start
   (session 3's m2-m4 were).
6. **Cards:** four Colab L4 (sm_89, the W4A8 build) at once; the L4 by the session-3 card rule (3.95 against the A100's 9.12 CU per
   million tokens). Expected 36.4 CU plus about 1.7 CU of setup (the core: 28.1 + 1.3).
7. **Engine and build:** llama.cpp `1deefcca3` + the MIP channel patch, built for sm_89 only; Qwen3.5-4B NVFP4 (AxionML) GGUF, KV q8_0,
   `--no-cache-idle-slots -cram 0 --prio 2`, a slot for every answer in flight; label **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**;
   the Python MathBackend on the VM (session 3, 0a).
8. **What and why:** (a) where the plain model fails on unseen rows of each arm's case (FP-a, FP-b, FP-c), so every arm of the next
   session gets rows where its case occurs, chosen by score bit and a CPU replay on the plain model's own text; (b) whether the stack
   turns the plain model's recorded misses right (stack against control, 18 rows) and whether the route's at-once answers hold on 7
   rows (it writes all 7; the audit says 6,000 of 6,000 right); (c) whether each stack-base point fixes the misses it reaches
   (`st-closing-line` 8 rows, `st-suppress-wrong` 6, `st-relation-put` 6, `st-stream-act` 8, `st-factor-fact`, `st-loop-trim` and `st-two-eval` 1 each) and costs no
   right answer where it acts (B rows), and whether the nine flags together interact (`bx-stack-all`); (d) the fork bank's trade-off
   on right answers. Every stored row is development: a lead there sends a point to the claim slice; a right answer lost stops it.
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

---

# ชุดทดสอบที่ 4 ชุดแยกตาม arm: แต่ละ arm บนแถวที่กรณีของมันเกิดขึ้นจริง (2026-11-27)

แผนแม่บท T27 (แทน [ชุดที่ 3](2026-11-27-miss-bed-plan.md) โดยใช้กลุ่มข้อพลาด กฎ และแบบจำลอง power ของชุดที่ 3 ต่อ) ผู้พัฒนา (2026-11-27):
"หาชุดทดสอบที่สะท้อนกลไกที่ MIP ทำงานได้ของแต่ละ arm ที่ model เปล่าที่ไม่มี MIP ทำได้แย่ เพื่อให้มีช่องว่างที่ MIP พิสูจน์ได้ว่าช่วยจริง"
ไม่มีการรัน model ในหน้านี้: ใช้ CPU บน laptop เท่านั้น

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

**คำตอบที่ใช้** W = ทุกข้อพลาดที่เก็บไว้ของการรัน stack บน NVFP4 (token-channel dev1/dev2/miss1 a และ b, PC layer; frozen10 a/a2/a3 และ p24 a/b/c,
Colab L4) ผิดตาม exact scorer หรือไม่จบแบบ `stop` ไม่รวม MATH ระดับ 5: **31 คำตอบ 15 ข้อ 5 family** (`div_big` 9, `simplify_surd` 2,
`swr_p_sequence` 2, `mixed_longer` 1, `mul_div_longer` 1) R = คำตอบถูกของข้อเหล่านั้นในการรันเดียวกัน (13 คำตอบ 11 ข้อ) และคำตอบถูกของ frozen10 a
(32 คำตอบ 16 ข้อ) `st-stream-act`, `st-glued-equals` และ `st-two-eval` รันได้ 6-7 จาก 10 แหล่งก่อนหยุด replay (เป็น arm การแลกเปลี่ยน;
`python scripts/pc/bed4_reach.py --jobs results/bed4/jobs.json --out C:\Users\top00\mip-work\bed4\reach` ทำต่อและข้ามงานที่เสร็จแล้ว; `bx-route`
รันบน 3 แหล่งและ `best-route` บน 1 ทั้งสองตัดสินด้วย route (a) ที่ token แรก)

### 3.1 แยกตาม arm (W: ข้อพลาด; R: คำตอบถูก; ตรวจค่าซ้ำอย่างอิสระ)

ทุกจำนวนคือ คำตอบ / ข้อ; W = 31 คำตอบ / 15 ข้อ, R = 45 คำตอบ / 27 ข้อ (จับคู่ 13 + frozen10 a 32) "ค่า" คือค่าของการกระทำของ arm เอง ตรวจซ้ำโดย
`bed4_read.py` (exactexpr และ `Fraction` และเทียบเฉลยสำหรับการกระทำระดับคำตอบ) รายการเต็ม: `results/bed4/reach.txt` รายคำตอบ `results/bed4/reach.json`

| Arm | W ที่ทำงาน | R ที่ทำงาน | ค่า (ถูก / ผิด) | ตำแหน่งบน W |
|---|---|---|---|---|
| `stack` | 31 / 15 | 45 / 27 | 17,489 / 0 (อ่านไม่ได้ 86: ข้อเท็จจริงของ tracker และการนับตัวอักษรที่เป็นประโยค) | ทุกที่; ค่าของมันตกที่บรรทัดผิดบรรทัดแรกของข้อพลาด class 2 หนึ่งข้อ (`mixed_longer-9951`): กฎการตัดแถว |
| `st-closing-line` | 19 / 9 (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1) | 25 / 17 | 44 / 0 ทุกค่าเป็นเฉลย | ที่ loop close (T13 class 5 ใน 10 จาก 19, class 4 ใน 3) |
| `st-suppress-wrong` | 7 / 7 (`div_big` 5, `mixed_longer` 1, `mul_div_longer` 1) | 20 / 15 | 284 / 0 | ก่อนบรรทัดผิดบรรทัดแรก 1 ข้อ (`div_big-565`) |
| `st-relation-put` | 12 / 7 (`div_big` 4, `simplify_surd` 2, `mixed_longer` 1) | 22 / 16 | 227 / 0 | ก่อนบรรทัดผิดบรรทัดแรก 4 ข้อ |
| `st-stream-act` (7 จาก 10 แหล่ง) | 14 / 8 จาก 16 / 10 | 21 / 16 จาก 40 / 23 | ไม่มีค่า (การตัด) | ที่จุดเริ่ม loop ก่อน close ของ stack |
| `st-factor-fact` | 1 / 1 (`div_big-2783`) | 0 | 1 / 0 (และการตัด 1) | หลัง loop close |
| `st-loop-trim` | 2 / 1 (`swr_p_sequence-3480`) | 0 | ไม่มีค่า (การตัดแต่ง) | ที่ loop close |
| `st-two-eval` (6 จาก 10 แหล่ง) | 1 / 1 จาก 16 / 10 (`div_big-535`) | 1 / 1 จาก 8 / 7 | การปฏิเสธ | - |
| `st-glued-equals` (6 จาก 10 แหล่ง) | 0 จาก 16 / 10 | 0 จาก 8 / 7 | - | - |
| `st-verified-close` | **0** | **0** | - | trust gate ปฏิเสธการเขียน 3 ครั้ง (`route (a) verbal`) |
| `bx-vcc` | **0** | 10 / 8 (`mixed_longer` 4, `mul_div_longer` 4) | 10 / 0 | - |
| `bx-wp-check` (และ `silent`, `fact`, `sentence`: ตัวตรวจจับเดียวกัน) | **0** | **0** | - | - |
| `bx-route` (กำหนดได้แน่นอน: route (a) ที่ token แรก) | เขียน 2 ข้อที่ไว้ใจ ปฏิเสธ 13 | เขียน 20 / 10 (`mixed_longer` และ `mul_div_longer` ของ f10-a) | 20 / 0 | - |
| `best` (ส่วน PC; convention ทำงานที่ token แรกของทุกคำตอบ ไม่นับ) | 0 | 10 / 8 (`--verified-candidate-close` ของมัน) | 10 / 0 | - |

ไม่มีการกระทำบนคำตอบถูกใดที่ใส่ค่าผิด: ทุกการกระทำบน R เป็นค่าที่ตรวจแล้วถูก การตัด หรือการปิดที่ผู้สมัครที่ตรวจแล้ว (เฉลย)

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
แถวของรอบแรกที่ไม่มีใครอ่าน (หมวด 6) arm ที่ flag เหมือนกันใช้แถวเดียวกัน: `control` = `bx-control` = `final-control` = `bx-final-control`;
`stack` = `bx-stack`; `st-verified-close` = `bx-vclose`; `best` (ส่วน PC) = `bx-best`; `best-route` (ส่วน PC) = `bx-best-route`

| Arm | จุดประสงค์ · class | กรณี | ความล้มเหลวของ model เปล่าที่บันทึกไว้ (build นี้) | reach จาก replay: A (W) / B (R) | แถวและ baseline | สถานะ |
|---|---|---|---|---|---|---|
| `control` (= `bx-control`, `final-control`, `bx-final-control`) | ตัวอ้างอิง: model เปล่าผ่าน channel | - | - | ไม่มีการกระทำ | - | ตัวอ้างอิง |
| `stack` (= `bx-stack`) | ค่า inline และตัวปิดทำให้ข้อพลาดของ model เปล่ากลายเป็นถูกหรือไม่ · guided, own | loop ในช่วงคิดบนการคำนวณตายตัวที่ไม่ปิด; สงสัยการอ่านโจทย์; พลาดที่ `=` | control รอบ 9 stuck 73 + ผิด 64 คำตอบ 47 ข้อ (DeepMind 31 / 7 family); f 0.75 (51 จาก 68); m1 MATH L1-4: 1 จาก 22 | ทำงานบน W 31 / 31 (15 ข้อ); ตรวจค่าแล้วถูก 17,489 ผิด 0 (อ่านไม่ได้ 86); replay ตัวเดิมทำให้ trace เหล่านี้ 23 จาก 76 จบ `stuck` ภายใต้ runtime ของ control | A: ข้อพลาดของ model เปล่า 18 ข้อที่มีข้อความที่นี่ (`div_big` 5, `mixed_longer` 5, `simplify_surd` 3, `swr` 2, `mul_div_longer` 2, MATH L2 1) เทียบ `control` 2 seed; B: 11 ข้อ MATH ของ m1 วัดแล้ว (17 คู่ 0-0) | **ทดสอบได้ตอนนี้**: โอกาสผ่าน 1.00 ที่ 2 seed (f 0.75, p 0.74 สมมติจาก "พลาด" ของรอบ 9; แถว development จึงหาได้); อ้างผลได้บน FP-a |
| `st-closing-line` | บรรทัดที่คำนวณของโจทย์ก่อน loop close ทำให้ข้อพลาดหลังการปิดกลายเป็นถูกหรือไม่ · guided | loop close บนการคำนวณตายตัว หลังจากนั้นคำตอบให้รูปแบบอื่น (C) หารยาว (G) หรือค่าผิด | control รอบ 9 บนข้อเดียวกัน: ชนิด C 7 / 6 ข้อ, ชนิด D 4 / 4 ข้อ (`div_big`); บนข้อความของ MIP T13 class 5: 17 / 9 ข้อ; การดูสด 3 จาก 5 (f 0.6) | W 19 / 9 ข้อ (`div_big` 7, `mixed_longer` 1, `mul_div_longer` 1); R 25 / 17 ข้อ; ทุกค่าเป็นเฉลย | A: 8 ข้อ (`div_big` 2783, 4138, 5070, 535, 565, 9520, 9991; `mul_div_longer-8068`; ตัด `mixed_longer-9951`: stack วันนี้ steer บรรทัดผิดของมัน) เทียบ `stack` 4 seed; B: 12 ข้อที่มันทำงานบนคำตอบถูก (`div_big` 4, `mixed_longer` 5, `mul_div_longer` 3) เทียบ `stack` 2 seed | **ทดสอบได้ตอนนี้**: โอกาสผ่าน 0.72 ที่ 4 seed (0.35 ที่ 2; `bed4_power.py`, f 0.6, p เฉลี่ย 0.47); ใน 8 แถว `div_big` 535, 565 และ 9520 เป็นการพลาดเรื่องรูปแบบ (สมมติฐาน 8) และ 5070 กับ 9991 พลาดเฉพาะภายใต้ชุด flag เก่า; อ้างผลบน FP-d |
| `st-verified-close` (= `bx-vclose`) | audit: คำตอบที่เขียนผิดเป็นศูนย์; และการได้ · written | answer close ตัด loop หลังจากช่วงคิดมีค่าที่แน่นอนแล้ว; กล่องมีรูปแบบอื่น | T13: 10 ข้อ (`div_big` 8) บนข้อความของ MIP; fork ของ frozen10 3-4 จาก 5 ทั้งหมดเป็นเรื่องรูปแบบ 0 ภายใต้ convention hedge + decimal | W 0 / 31, R 0; trust gate ปฏิเสธการเขียน 3 ครั้ง (`route (a) verbal`) | ไม่มีที่เข้าถึงได้: ข้อพลาดของ stack อยู่ใน `div_big` ซึ่ง gate ไม่ไว้ใจ; ใน family ที่ไว้ใจ stack พลาด 1 จาก 40 คำตอบของ frozen10 | **ทดสอบไม่ได้** บนแถวใดที่นี่; ทดสอบได้เฉพาะที่ stack พลาดข้อในรูปแบบที่ไว้ใจ (FP-a ด้วย `stack` หรือ trust gate ที่ขยาย, T22) |
| `st-loop-trim` | การตัดรอบที่ซ้ำก่อน `</think>` ทำให้คำตอบไม่ต่อ loop หรือไม่ · own | loop close ที่บริบทยังมี loop อยู่และคำตอบลอกต่อ | fork ขั้น 3 15 -> 16 จาก 30 (f 0.07, build ผสม) | W 2 / 1 ข้อ (`swr_p_sequence-3480`); R 0 | A: `swr_p_sequence-3480` เทียบ `stack`; B: m1 2 ข้อ (สด เสีย 0) | **การแลกเปลี่ยนและ token เท่านั้น**: ที่ f 0.07 ไม่มีชุดขนาดนี้ที่ผ่านได้ (หมวด 7) |
| `st-factor-fact` | gcd / ตัวประกอบที่เล็กที่สุดเป็นข้อเท็จจริงจบการค้นหาตัวประกอบหรือไม่ · guided | การค้นหาตัวประกอบเพื่อตัดสินเศษส่วนอย่างต่ำหรือตัวหาร (ชนิด D) | control รอบ 9 ชนิด D 4 / 4 ข้อ (`div_big`); T13 L5/G5 1 ข้อบน build นี้ | W 1 / 1 ข้อ (`div_big-2783`) ค่าถูก; R 0 | A: `div_big-2783` เทียบ `stack` (1 ข้อ: ไม่เกิน 4 คู่; ต้องอย่างน้อย 5 จึงผ่านได้) | **เป็น fork test (T11) ไม่ใช่ชุดทดสอบ**; ชุดทดสอบต้องใช้ FP-d |
| `st-suppress-wrong` | การลด token ของค่าที่รู้ว่าผิดป้องกันการพลาดหรือไม่ · guided | พลาดที่ `=` ที่ software รู้ค่า | T13 class 2 / 3 บนข้อความของ MIP: 9 คำตอบ / 8 ข้อ | W 7 / 7 ข้อ; R 20 / 15 ข้อ; ทุกค่าถูก | A: 6 ข้อ (`div_big` 2783, 4138, 535, 565, 9991; `mul_div_longer-8068`) เทียบ `stack`; B: DeepMind 12 ข้อ 2 seed (m1: MATH 2 ข้อสด เสีย 0) | **หาได้เท่านั้น ผ่านไม่ได้ที่นี่**: 0.36 ที่ 4 seed (สมมติ f 0.5, p เฉลี่ย 0.43); การทดสอบต้องใช้แถวของ FP-d |
| `st-relation-put` | การ steer ค่าหลังเครื่องหมายความสัมพันธ์ (`\equiv`, `mod`) หยุดการพลาดของ congruence หรือไม่ · guided | ค่าเศษหรือค่าความสัมพันธ์ผิด | T13 บรรทัดผิดแบบ congruence 10 / 4 ข้อ (`div_big`) มีผลต่อข้อสรุป 2 ใน 1 ข้อ | W 12 / 7 ข้อ; R 22 / 16 ข้อ; ทุกค่าถูก | A: 6 ข้อ (`div_big` 2783, 4138, 565, 9520; `simplify_surd` 3480, 9937) เทียบ `stack`; B: DeepMind 13 ข้อ 2 seed (m1: MATH 4 ข้อสด เสีย 0) | **หาได้เท่านั้น ผ่านไม่ได้ที่นี่**: 0.35 ที่ 4 seed (สมมติ f 0.5, p เฉลี่ย 0.42); การทดสอบต้องใช้แถวของ FP-d |
| `st-stream-act` | stream loop detector ที่ทำงานเร็วขึ้นประหยัด token โดยไม่เสียคำตอบถูกหรือไม่ · own | close ของ stack ทำงานช้ากว่าจุดเริ่ม loop มัธยฐาน 800-2,000 token (L11) | T13: 0 คำตอบที่ผลถูกเปลี่ยนด้วย close ที่มาช้า | W 14 / 8 ข้อ, R 21 / 16 ข้อ (replay 7 จาก 10 แหล่ง) | A: 8 ข้อที่มันทำงานบนข้อพลาด (token และคำตอบถูกคงอยู่), B: DeepMind 12 ข้อ; m1: MATH 2 ข้อสด เสีย 0 | **การแลกเปลี่ยนและ token เท่านั้น** (ไม่มีกรณีการได้ในบันทึก) |
| `st-glued-equals` | steer ค่าหลัง token `)=` ที่ติดกัน · guided | พลาดหลัง `=` ที่ติดกัน | T13: 0 บรรทัดผิดที่มีผลที่ `=` ติดกัน | 0 บน W 16 และ R 8 คำตอบ (6 จาก 10 แหล่ง) | B เท่านั้น | **การแลกเปลี่ยนเท่านั้น** |
| `st-two-eval` | ปฏิเสธค่าที่ตัวประเมินที่สองอ่านต่าง · ความปลอดภัย | ค่าที่ใส่ที่อ่านได้สองแบบ | T13: 14 ค่าที่อ่านได้สองแบบ ไม่มีค่าใดทำให้คำตอบผิด | ปฏิเสธ 1 ครั้งบน W (`div_big-535`) 1 ครั้งบน R (6 จาก 10 แหล่ง) | B เท่านั้น (m1: ปฏิเสธ 101 ครั้ง เสีย 0) | **audit และการแลกเปลี่ยนเท่านั้น** |
| `best` (= `bx-best` สำหรับส่วน PC) | stack + convention + `--verified-candidate-close` + `--wrong-path check` (+ fence บน MATH): การรวม · ทุก class | รวมกรณีของ point ทั้งหมด | m1: 16 จาก 16, 0-0 เทียบ control และ stack (MATH ไม่มีช่องว่าง) | W 0 / 31; R 10 / 8 ข้อ (การกระทำ vcc และ wrong path; convention ทำงานที่ token แรกของทุกคำตอบ) | DeepMind: แถวรูปแบบที่ไว้ใจของ FP-a; MATH: FP-c | **ต้องมีรอบแรก** |
| `best-route` (= `bx-best-route`) | `best` + `--system-route` · + written | เหมือน `best` และการคำนวณตายตัวที่ตอบทันที | เหมือน `best` | route (a) เขียน 2 ข้อที่ไว้ใจของ W ทันทีและถูกปฏิเสธอีก 13 (กำหนดได้แน่นอน; replay ตัวเดิม: ปฏิเสธ 48 จาก 76 คำตอบ เขียน 24) | เหมือน `best` | **ต้องมีรอบแรก** |
| `bx-route` | audit: คำตอบที่เขียนผิดเป็นศูนย์; การได้คือสัดส่วนที่ control พลาดบนแถวที่มันเขียน · written | การคำนวณตายตัวที่ model เปล่าวนหรือพลาด | control รอบ 9: `mixed_longer` 5 จาก 10 ข้อ, `mul_div_longer` 2 จาก 10 ข้อ | **audit: แถวเลขคณิตตายตัวที่ไม่เคยเห็น 6,000 จาก 6,000 เขียนเท่ากับเฉลย ผิด 0; แถว `linear_1d` ตอบ 0 จาก 1,000** (`results/bed4/route-audit.txt`); บน W: เขียน 2 ข้อ ปฏิเสธ 13 | A: ข้อพลาดของ model เปล่าในรูปแบบที่ไว้ใจ 7 ข้อที่นี่ (`mixed_longer` 1391, 3480, 4125, 5053, 9951; `mul_div_longer` 1395, 5942) เทียบ `control`; แล้ว FP-a | **audit เสร็จแล้ว (CPU)**; การรันจริงบน 7 แถวเป็นการตัดสินของผู้พัฒนา: การยกเว้น T21 ใช้กับ session 3 เท่านั้น และการตรวจภายนอกรอบ 5 ยังไม่ได้รัน |
| `bx-vcc` | ผู้สมัครที่ตรวจแล้วปิดช่วงคิดจบ loop ของ model เปล่าบนค่าที่มีอยู่แล้วหรือไม่ · own | model เขียนค่าที่ถามแล้ว ตรวจแล้วจริง แต่ loop ต่อจนจบ `stuck` (ชนิด A, C) | control รอบ 9 ชนิด A 10 / 7 ข้อ, ชนิด C 7 / 6 ข้อ; มีเพียง 3 ข้อในรูปแบบที่ไว้ใจ | W 0 / 31; R 10 / 8 ข้อ (คำตอบถูกใน `mixed_longer` / `mul_div_longer` ทุกผู้สมัครเป็นเฉลย): แถว B ของมัน | A: ข้อพลาดในรูปแบบที่ไว้ใจ 7 ข้อ reach ไม่ทราบ (ข้อความของ control อยู่ใน PC ของผู้พัฒนา); B: 8 ข้อ; แล้ว FP-a + replay ด้วย CPU บนข้อความของ control | **ต้องมีรอบแรก** (FP-a) |
| `bx-wp-check`, `bx-wp-silent`, `bx-wp-fact` | การถอยกลับบนทางที่พิสูจน์ว่าผิด (เปิดการตรวจแบบของ model / เงียบ / ข้อเท็จจริงอย่างเดียว) แก้การพลาดหรือไม่ · guided | สมการปิดหรือผู้สมัครที่ผิดในรูปแบบที่ไว้ใจที่ model ใช้ต่อ | T13 D2 / D8: 1 ข้อ (`mixed_longer-9951`) บนข้อความของ MIP; บรรทัดผิดของ control เองยังไม่ได้อ่าน (PC) | W 0 / 31 (`check`; `silent` และ `fact` ใช้ตัวตรวจจับเดียวกัน); ไม่ทำงานบนคำตอบใดที่ replay ที่นี่ และเป็น "run only" ใน integration gate reach 0 ของมันจึงยังไม่ได้ยืนยันในฐานะตัวตรวจจับ ไม่ใช่แค่ผลของ trust gate | เหมือน `bx-vcc` | **ต้องมีรอบแรก** (FP-a) และตรวจตัวตรวจจับบนบรรทัดผิดที่สร้างขึ้นก่อน |
| `bx-wp-sentence` | **การเทียบ hint** กับ `bx-wp-check` (คู่แฝงใน token stream) ครั้งสุดท้าย (T26) | เหมือน `bx-wp-check` | เหมือน `bx-wp-check` | เหมือน `bx-wp-check` | แถวที่ FP-a ให้ `bx-wp-check` | **การเทียบ; ต้องมีรอบแรก** หรือตัดด้วย T26 โดยไม่รัน (ผู้พัฒนาตัดสิน) |
| `bx-conv` | point ทั้งสามของ `best` บนฐาน control บน DeepMind · ทุก class | รวมกรณี | เหมือน `bx-vcc` | convention ทำงานที่ token แรกทุกคำตอบ ที่เหลือเหมือน `bx-vcc` / `bx-wp-check` | เหมือน `bx-vcc` | **ต้องมีรอบแรก** |
| `bx-stack-all` | flag เดี่ยวทั้งเก้ารวมกันบน stack: มีปฏิกิริยากันหรือไม่ · ทุก class | - | - | รวมแถวของ `st-*` | รวมแถว A ของ `st-*` (12 ข้อ) เทียบ `stack` 2 seed | **ทดสอบได้ตอนนี้** (ตรวจปฏิกิริยา ไม่ใช่การได้) |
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

แต่ละ arm บนแถวของตัวเอง (`bed4_power.py`, `p_pass_rows` แบบแม่นตรง; `results/bed4/power.txt`): stack เทียบ control บน 18 แถว 1.00 ที่
2 seed; `st-closing-line` บน 8 แถว 0.72 ที่ 4 seed; `st-suppress-wrong` และ `st-relation-put` บน 6 แถวแต่ละตัว 0.36 และ 0.35 ที่ 4 seed (f สมมติ);
`bx-route` 1.00 (การเขียนของมันถูกตาม audit) ทุก arm บนแถวของรอบแรกเทียบกับตัวอ้างอิงที่รันใหม่บนแถวและ seed เดียวกัน ไม่เคยเทียบกับรอบแรกเอง
(ข้อพลาดที่ถูกเลือกถอยกลับหาค่าเฉลี่ย; ชุดที่ 3 หมวด 6)

ดังนั้น: stack เทียบ control (p ราว 0.7-0.9 บนข้อพลาดที่เลือก, f 0.75) ผ่านด้วย 5-8 แถวที่ 2 seed; `st-closing-line` (p ราว 0.47 บนแถวของมัน, f 0.6) ต้องใช้
ราว 10 แถวที่ 4 seed; `st-loop-trim` ที่ f 0.07 ผ่านไม่ได้บนชุดขนาดนี้ จึงวัดเฉพาะการแลกเปลี่ยนและ token; arm ที่ไม่มีอัตราบันทึกไว้คิดที่ f 0.5 (27 แถวที่ p 0.5,
2 seed)

## 8. session เดียวสำหรับทุกการทดสอบที่พร้อม (ร่าง)

กฎ (`AGENTS.md` "One Colab session carries every test that is ready"): ทุกการทดสอบที่พร้อมรันใน session เดียว; รูปแบบที่ผู้พัฒนาเลือกให้ session 3
คือ VM L4 หลายเครื่องพร้อมกัน การ์ดตามกฎของหมวด 0b ในแผน session 3: L4 (3.95 CU ต่อล้าน token เทียบ 9.12 ของ A100 บนงานเดียวกัน) แต่ละ VM ใช้ 36 slot
เต็มตั้งแต่เริ่ม ที่พร้อมตอนนี้: รอบแรกทั้งสามบนไฟล์ในเครื่องนี้, stack เทียบ control บนข้อพลาดของ model เปล่าที่เก็บไว้, point บนฐาน stack บนแถวที่เก็บไว้ของ
แต่ละตัว, การตรวจปฏิกิริยา และ fork bank `fb` ซึ่งไม่เคยรัน ที่ยังไม่พร้อม: point บนฐาน control ทุกตัว (`bx-vcc`, `bx-wp-*`, `bx-conv`, `bx-route` นอก
7 แถวของมัน, `bx-best*`), `convention` และ arm ของ Sandbox, ขั้นสุดท้าย: รอรอบแรกของ session นี้และ replay ด้วย CPU; FP-d และ FP-e รอ tarball

| VM | ขั้น | แถว x seed x arm = คำตอบ | token (ค่าเฉลี่ยตาม family) | CU | นาทีบน L4 |
|---|---|---|---|---|---|
| L4-1 `fp` | FP-a (`control` บน `mixed_longer` / `mul_div_longer` ที่ไม่เคยเห็น 100) และ FP-b (`control` บน `linear_1d` ที่ไม่เคยเห็น 40) | 140 x 2 x 1 = 280 | 1.99 M | 7.9 | 203 |
| L4-2 `pv` | stack เทียบ control บนข้อพลาดของ model เปล่าที่เก็บไว้ 18 ข้อ; `bx-route` และ `control` บนข้อพลาดในรูปแบบที่ไว้ใจ 7 ข้อ (ใช้คำตอบ `control` ร่วมกัน; `bx-route` เฉพาะเมื่อผู้พัฒนาอนุญาต arm ที่เขียนคำตอบก่อนการตรวจรอบ 5, T21); FP-c (`control` บน MATH L3-L4 ที่ไม่เคยเห็น 97); `fb` (fork bank ที่ผ่าน gate ซ้ำ: prefix ที่เก็บไว้ 6 อันของคำตอบถูกในรูปแบบที่ไว้ใจ ชนิด B, `--verified-candidate-close` ณ ที่ของมัน, arm base / treat / write, 4 sample: ทดสอบพฤติกรรมและการแลกเปลี่ยน) | 18 x 2 x 2 + 7 x 2 x 1 + 97 x 2 x 1 + fb = 72 + 14 + 194 + fb | 0.93 + 0.11 + 0.97 + 0.12 = 2.13 M | 8.4 | 217 |
| L4-3 `pt-a` | แถวการได้ของ point บนฐาน stack: `stack` บนแถว A รวมของพวกมัน (12 ข้อ) และแต่ละ point บนแถว A ของตัวเอง (`st-closing-line` 8, `st-suppress-wrong` 6, `st-relation-put` 6, `st-stream-act` 8, `st-factor-fact` 1, `st-loop-trim` 1, `st-two-eval` 1) 4 seed | 48 + 124 = 172 | 3.00 M | 11.8 | 305 |
| L4-4 `pt-b` | แถวการแลกเปลี่ยน: แต่ละ point บนแถว B ของตัวเอง (DeepMind; ของ MATH วัดแล้วใน m1) และ `stack` บนแถวที่ไม่อยู่ในแถว A รวม (16 ข้อ) 2 seed; `bx-stack-all` บนแถว A รวม 2 seed | 154 | 2.10 M | 8.3 | 213 |
| **รวม** | | 886 + `fb` | 9.22 M | 36.4 (+ 1.7 CU สำหรับ setup สี่ครั้ง ครั้งละ 11 นาที) | ราว 5-5.5 ชั่วโมงตามเวลาจริง สี่ VM พร้อมกัน |

แกนที่เล็กกว่า ถ้าผู้พัฒนาต้องการ: L4-1, L4-2 และ L4-3 เท่านั้น (ส่วนการแลกเปลี่ยนไป session ถัดไป): 732 คำตอบ + `fb`, 7.12 M token, 28.1 CU + 1.3
`st-factor-fact`, `st-loop-trim` และ `st-two-eval` มีแถวละ 1: เป็นการสังเกต ไม่ใช่การทดสอบ (ต้องมีคู่ไม่ตรงกันอย่างน้อย 5 จึงผ่านได้); การทดสอบของพวกมันคือ
fork test (T11) หรือ FP-d

คำตอบที่ยาวที่สุดที่เก็บไว้ในแถวของ L4-3 คือ 72,580 token (`dm_div_big-2783`); ที่ราว 4.5 tok/s ต่อคำตอบเมื่อมี 36 คำตอบพร้อมกัน คำตอบนี้คำตอบเดียวใช้ราว
270 นาที เวลาจริงของ L4-3 จึงถูกกำหนดด้วยคำตอบนี้ ไม่ใช่ด้วยผลรวม จากนั้นบนเครื่องนี้: การเทียบของ `select_best.py` สำหรับ point ที่รันแล้ว; replay ด้วย CPU
ของ `bx-vcc`, `bx-wp-*`, `bx-route`, `st-closing-line` และ `convention` บนข้อความของ control ใน FP-a / FP-b / FP-c (ไม่เสียค่า) ซึ่งให้แถว A ของ arm บน
ฐาน control แต่ละตัว; API reader session ถัดไปรัน arm เหล่านั้นบนแถวของมัน stack เทียบ control บนแถวที่เลือกของ FP-a (ชุดอ้างผล) และขั้นสุดท้ายบนแถวที่
เลือกจากข้อพลาดที่ไม่มีใครอ่าน

## 9. รายงาน 9 ข้อ (ร่าง เพื่อให้ผู้พัฒนาอนุมัติก่อนรันใด)

1. **จำนวน:** 886 คำตอบ + `fb` บนสี่ VM (หมวด 8): L4-1 280 (FP-a 200, FP-b 80); L4-2 280 + `fb` (stack เทียบ control 72, `bx-route` 14, FP-c 194;
   `fb` 6 fork x 3 arm x 4 sample); L4-3 172; L4-4 154 ข้อที่เก็บไว้ 36 ข้อ (และ prefix 6 อันของ fork bank) ข้อที่ไม่เคยเห็น 237 ข้อ
2. **ชุด:** ไฟล์ module ของ DeepMind Mathematics v1.0 ที่อยู่ในเครื่องนี้แล้ว (`extrapolate/arithmetic__mixed_longer`,
   `extrapolate/arithmetic__mul_div_multiple_longer`, `interpolate/algebra__linear_1d`; แถวที่ไม่เคยเห็นสุ่มโดย `bed4_rows.py` seed
   `bed4-fp-<module>`); MATH-500 ระดับ 3-4 ทุกข้อที่ไม่อยู่ในงานที่เก็บไว้ (97); แถว development ที่เก็บไว้ของรอบ 9, token-channel, frozen10 และ p24
   (`dm_div_big`, `dm_simplify_surd`, `dm_swr_p_sequence`, `dm_mixed_longer`, `dm_mul_div_longer`) และ MATH L2 หนึ่งข้อของ session 3; id ใน
   `results/bed4/ids.json` แถวใน `C:\Users\top00\mip-work\bed4\`
3. **ความยาก:** รอบแรก: แถวที่ไม่เคยเห็นของ module ที่ control รอบ 9 พลาด 50 % (`mixed_longer`) และ 20 % (`mul_div_longer`) ของข้อ, `linear_1d` ยัง
   ไม่ได้วัด, MATH L3-4; แถวที่เก็บไว้: ข้อที่ model เปล่าหรือ stack พลาดในบันทึก
4. **ชนิด:** เลขคณิต (การคำนวณตายตัวหนึ่งครั้ง: ทุกแถวของ DeepMind ยกเว้น `swr_p_sequence` ซึ่งเป็นความน่าจะเป็นบนสตริง), สมการเชิงเส้น, MATH L3-4
   (พีชคณิต ทฤษฎีจำนวน การนับ เรขาคณิต precalculus พีชคณิตขั้นกลาง prealgebra)
5. **เวลาที่คาด:** L4-1 203, L4-2 217, L4-3 305, L4-4 213 นาทีของการสร้างที่ 163.7 tok/s (อัตราของ card smoke ที่ 36 คำตอบพร้อมกัน) บวก setup
   เครื่องละ 11 นาที; เวลาจริงของ L4-3 อย่างน้อย 270 นาที (คำตอบที่ยาวที่สุด 72,580 token ที่ราว 4.5 tok/s); นานกว่านี้ถ้า control วนนานกว่าค่าเฉลี่ยตาม
   family ของ stack (control รอบ 9 ใกล้เคียงค่าเหล่านั้น) หรือ VM ถูกปฏิเสธตอนเริ่ม (m2-m4 ของ session 3 ถูกปฏิเสธ)
6. **การ์ด:** Colab L4 สี่เครื่องพร้อมกัน (sm_89, build W4A8); L4 ตามกฎการ์ดของ session 3 (3.95 เทียบ 9.12 CU ต่อล้าน token ของ A100) คาด 36.4 CU
   บวก setup ราว 1.7 CU (แกน: 28.1 + 1.3)
7. **engine และ build:** llama.cpp `1deefcca3` + patch channel ของ MIP build เฉพาะ sm_89; Qwen3.5-4B NVFP4 (AxionML) GGUF, KV q8_0,
   `--no-cache-idle-slots -cram 0 --prio 2` หนึ่ง slot ต่อทุกคำตอบที่กำลังรัน; ป้าย **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**; MathBackend แบบ
   Python บน VM (session 3, 0a)
8. **ทดสอบอะไรและทำไม:** (a) model เปล่าล้มเหลวตรงไหนบนแถวที่ไม่เคยเห็นของกรณีของแต่ละ arm (FP-a, FP-b, FP-c) เพื่อให้ทุก arm ใน session ถัดไปได้แถวที่
   กรณีของมันเกิดขึ้น เลือกด้วยบิตคะแนนและ replay ด้วย CPU บนข้อความของ model เปล่าเอง; (b) stack ทำให้ข้อพลาดที่บันทึกไว้ของ model เปล่ากลายเป็นถูก
   หรือไม่ (stack เทียบ control 18 แถว) และคำตอบทันทีของ route ใช้ได้บน 7 แถวหรือไม่ (มันเขียนทั้ง 7; audit บอก 6,000 จาก 6,000 ถูก); (c) point บนฐาน
   stack แต่ละตัวแก้ข้อพลาดที่มันเข้าถึงหรือไม่ (`st-closing-line` 8 แถว, `st-suppress-wrong` 6, `st-relation-put` 6, `st-stream-act` 8, `st-factor-fact`,
   `st-loop-trim` และ `st-two-eval` อย่างละ 1) และไม่เสียคำตอบถูกที่มันทำงาน (แถว B) และ flag ทั้งเก้ามีปฏิกิริยากันหรือไม่ (`bx-stack-all`); (d) การ
   แลกเปลี่ยนของ fork bank บนคำตอบถูก ทุกแถวที่เก็บไว้เป็น development: การนำที่นั่นส่ง point ไปชุดอ้างผล; การเสียคำตอบถูกหยุดมัน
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
