# Design: MIP on the token stream: the engine hands MIP every token, MIP steers the values it can compute (2026-11-12)

Status (corrected 2026-11-25 from the code and `results/token-channel/`; master plan S11): **phases 0 and 1 are built and passed
gates 1-3** (the shim `third_party/llama.cpp/mip-channel.patch`, the service `tools/igc/mip_channel.py`, the planner
`tools/igc/mip_planner.py`, the driver's `--channel` in `drive_http`; "Phase 1 results" below). **Parts of phases 2-4 are built**
(`--relation-put`, `--suppress-wrong`, `--loop-block`; replayed and smoke-tested, "Phases 2-4" below) and round 10's arm CH runs on
the channel. **Not built:** a bias softer than force or ban, a plan that ends the request, the probabilities with each ask (S1), a slot
rollback (S5), the module interface for sub-models. The loop detectors run in the driver on text by chunk; since 2026-11-25 they can
also read every token in the service (`tools/igc/stream_detect.py`, `--stream-detect`, counted only unless `--stream-act`). What the
design promised against what the code does, mechanism by mechanism: [channel gap audit](2026-11-25-channel-gap-audit.md). Phase 1 was
written at builder detail; later phases were directions. Every item marked *(my call)* is the writer's decision, open to the developer.

## Intent (the developer's words, 2026-11-12)

- "Every case that still has no mechanism, or has one that does not pass, gets a mechanism, without turning a right answer wrong.
  These cases can happen to any model, not only this model or this test set. Never refer to the test set: fix the root cause, the
  structure." This includes mechanisms that were tested and did not help, where software should be able to do it.
- "Software's value must be able to act on the probabilities of the tokens: make the model sure of the right path and drop the wrong
  one. That is using software to the full: intervening in the model's work with fixed data that is always right, as a guideline."
- "Only in the thinking. The final answer is not touched, except the anti-loop taking the answer already in the reasoning out when it
  finds a loop with an answer already written."
- "If the reasoning was intervened in and the answer is still wrong, it stays wrong. If software already knew the answer and let the
  LLM think on until it is right, that is no different from cheating. And if software knows the answer, why make the LLM think?"
- "A question written in symbols, like `2x240`, software reads and computes at once, and sends the value to the LLM: a fixed question,
  not against the rule. Whether to send only the value or the working too is the next stage: first the value; once the system is
  settled, test how well the model goes on from the value alone; if badly, send the working too."
- "The engine sends its data to MIP, and MIP stays a plugin as before." "No hints: a hint provokes; the intervention is at the step
  that generates the token." "If the right token is not among the candidates before the choice, the right token is added and its
  probability raised."
- "Software sees everything, but intervenes only in what MIP supports, such as arithmetic, never in the LLM's reasoning: that is the
  model's job."
- "With every token and the whole generation in MIP, sub-models can be added under MIP for other work than math, such as coding or the
  Sandbox. Every intervention is in MIP alone, so it is easier to manage. Even for coding or logic, MIP can raise the probability that
  the model uses the Sandbox to simulate and test a hypothesis in detail, without the risk of making the model re-check or loop."
- First engine: llama.cpp (the PC layer). Round 10 runs together with the new intervention system.

## Why, in numbers (measured 2026-11-12, `results/cuda-mathbackend/pause/`)

4B NVFP4 W4A8 · llama.cpp `build-w4a8` · RTX 4070 SUPER and · RTX 5060 Ti, reported apart; tir4b General flags, 12 answers in flight:

| Share of an answer's wall time | 4070 SUPER | 5060 Ti |
|---|---|---|
| generating | 86-89 % | 86 % |
| the server reading again after a stop (a put, a cut, a close) | 7-8 % | 8.5-9 % |
| HTTP, queueing, the rest | 4-5 % | 5 % |
| MIP's own host work | 0.4 % | 0.3 % |

So **the case for the channel is capability, not speed**: stops and resumes cost 12-14 % of wall time, a gain, but the reason is what
a stop cannot do: act mid-line, act where tir4b has no stop word, lower a wrong value's tokens, add a token the sampler filtered out,
and steer without inserting text.

## Goals

1. A channel by which llama-server hands MIP every token of every answer (the prompt at a request's start, then each sampled token)
   and MIP answers with a plan the sampler applies: nothing, bias token ids, force a token (adding it if the filters removed it), or
   end the request so the driver can do what only a request can (cut, rewind, run a Sandbox block). At the head of the chain the shim
  sees the whole vocabulary before any filter (`set_logits` fills `cur_p` with every token), so the developer's "add the right token if
  it is not among the candidates" is met by making its logit high enough to survive top-k, top-p and min-p *(builder check, taken)*.
2. MIP's math values in the thinking delivered through that channel instead of text puts, under the rules below.
3. A coverage table: every open failure pattern gets a mechanism or a measured reason why software cannot reach it.
4. The channel general enough that later modules (loops, Sandbox steering, coding, sub-models) plug into the same place.

## Rules (the developer's, applied to this design)

- **Local truths, never the answer.** What MIP steers toward is always a fact true where it stands: the value of an expression the
  model itself wrote, a count or a quote of the question's own text. Never the question's answer reached by analysis. The one
  exception, set by the developer: a question that is one fixed computation in symbols (read by the question reader) may have its
  value delivered: software computes it and steers it straight into the thinking, the model writing `2 x 240 = 480` as its first
  step under the channel; the thinking is not closed for it, and the model writes the final answer itself (the developer, 2026-11-12:
  "there is no reason for the model to reason it out itself when software already can"). Every arm counts the answers whose final value
  software computed and reports one-computation questions apart (most DeepMind rows are one computation).
- **The thinking only, in every arm from now on: the next step of the General Style** (the developer, 2026-11-12). Today's puts in
  the answer phase (`--inline-calc`, `--approx-put`, `phase in ('think', 'answer')`) end with it; a replay counts the answer-phase
  puts this removes before any live run. Nothing steers inside the final answer. The anti-loop may take the final answer out of the reasoning when it
  finds a loop with an answer already written: the model's own value, right or wrong. A wrong value is never corrected at extraction;
  it is fixed upstream or left wrong.
- **What "steering" means** (the developer, 2026-11-12): the tokens that can still spell the right value, in any tokenization the
  vocabulary allows, are made the most probable, and the model chooses among them; at the least, the right path's probability is the
  highest. Not a fixed token sequence from tir4b's own encoding (I4, joined digits). The plan therefore carries, per step, the set of
  tokens consistent with the value's remaining text (a prefix tree over its tokenizations), not one id.
- **Quotes and counts are not hints** (the developer, 2026-11-12): the question's own words (`--question-quote`) and the letter counts of
  its string (`--letter-count`) are always-true facts; they go through the channel as steered tokens, not inserted text.
- **Only what MIP supports.** MIP sees the whole stream but steers only values its computers make (arithmetic, MathBackend ops, letter
  counts, the question's quotes, later the Sandbox's output). It never steers the reasoning: no pressure on `Wait`, re-check words or
  the choice of method. (I14, re-check hold-down, made answers worse; this rule keeps it out.)
- **No hints.** No inserted notes or invitations. The model sees only tokens it wrote under the sampler's choice.
- **Never lower the model's ability; fix the case the structure allows; simulation, then PC layer, then A100; full context; sampled
  with two or more seeds; every touch checked right or wrong** (`AGENTS.md`).

## What the token channel changes, and what it does not (read before believing a gain)

A token forced through the logits and the same token put as plain text (`--inline-plain`, today) leave **the same context**: the model's
next step cannot tell them apart. Today's plain put already carries no sign of an outside source, and I10 still saw re-checks rise with
it. So a forced value is not by itself a new effect. What the channel adds, each a hypothesis to measure:

| Difference | Today (stops, text puts) | Channel |
|---|---|---|
| a pause | ~220-280 ms a put, a new request | none: the plan is applied at the next sample |
| strength | a put is a fact on the page | a bias (soft: the model may still write its own digit) or a force |
| where it can act | only at a stop word (`=`, `\approx`, a line end) | any position: mid-line, `\equiv`, the 621 points D2 leaves unput |
| a wrong value | the model's wrong digits stand until a reader sees them | the wrong digit's token lowered as it is chosen |
| tokenization | the put is encoded by tir4b (the model may join digits, I4) | the model's own token choice among the right ones |

`--logit-value` at +8 (I13) was a soft bias on the value's tokens through stops: 19 / 48 against 21 / 48, 2.8x the wall time. The first
experiment of phase 1 changes one variable against it: **force instead of +8** at the same positions, with no stop (so the
wall-time cost goes, and the effect of strength alone is seen). Group C (a value given and not used, I11, S12, I15) is a hypothesis
here, not a promise: if a value written by the model itself under force is re-checked as much as a put, the channel does not fix it.

## Architecture (phase 1)

**Transport, not a new brain** *(the advisor's shape, taken)*. MIP's logic stays tir4b's `Rollout` (the reference, its rules and golden
tests); a third driver joins vLLM's and `drive_http`. llama.cpp gets a thin sampler.

- **The shim:** a `llama_sampler` (`include/llama.h` `struct llama_sampler_i`, llama.cpp `1deefcca3`) added at the head of the chain
  in `common_sampler_init` (`common/sampling.cpp`), so it sees every logit of the vocabulary before penalties, top-k, top-p, min-p and
  temperature. `accept()` receives every token: the whole prompt when a request starts (`server-context.cpp` feeds
  `prompt.tokens` through `common_sampler_accept` at sampler init) and each sampled token after. `apply()` applies the current plan.
- **When the shim asks MIP:** only after a trigger token (the stop ids tir4b computes today: `=`, `\approx`, line ends, and the ones
  phase 2 adds). Between triggers it asks nothing. Sampling for every slot runs on llama-server's main thread (`update_slots`,
  `common_sampler_sample` per slot), so a blocking call stalls every answer. *(my call)* The shim sends the event at `accept` of the
  trigger and waits only at the next `apply`, so MIP works while the GPU decodes the step; a plan not ready in a set time (e.g. 20 ms)
  is skipped, counted and logged, never waited on.
- **The plan:** a short list the shim applies by itself token by token: for each of the next k positions, a token id to force (its logit
  set above all others, so it survives every filter after the shim) or a bias map; or "end the request here" with a reason. MIP
  keeps state per answer; the shim keeps none beyond the current plan.
- **The link:** *(my call)* a loopback socket between the shim (C++, Winsock, in llama-server) and a MIP service in Python (stdlib
  `socket`), one connection per server, messages tagged by slot and request id. No new library: linking Python into llama-server (an
  embed) is a dependency and needs a conversation first (`AGENTS.md`). The cost to check in phase 1: a round trip on loopback against
  MIP's 2.5-3.6 ms a consult.
- **The driver:** tir4b sends one request per answer segment with an id the shim reports back; the MIP service runs the answer's
  `Rollout` on the streamed tokens, and returns plans. Mechanisms that need a request (below) end the request; the driver then does
  what `drive_http` does today and starts the next.
- **Where the patch lives** *(my call)*: a branch of the local llama.cpp clone (`C:/AI/llama.cpp`, MIT) with the patch kept in this repo
  (`third_party/llama.cpp/mip-sampler.patch`, the notice and base commit recorded), built as `build-w4a8-mip` (sm_89, same flags). Build
  label: **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**.

## Every mechanism against what a sampler can do

| Mechanism (round 10 flags) | Channel can do it | Needs a request (stays on stops) |
|---|---|---|
| `--inline-calc --mathbackend --inline-plain` (a value after `=`) | force / bias the value's tokens | — |
| `--no-digit-join` | bias (today's logit bias, per token) | — |
| `--approx-put` (10 digits after `\approx`) | force the digits | — |
| `--question-quote` (the question's words when the copy differs) | steer the quote's tokens (not a hint: the developer, 2026-11-12). **Built 2026-11-13:** the driver finds the wrong copy line at a chunk's end and cuts after it, as the text arm; the quote is handed to the service and steered at the next request's first sample. At a thinking loop's close the close waits one line for the steered quote, then `</think>` (closed anyway if the model wrote something else) | the cut |
| `--letter-count` (counts at the start) | steer the counts' tokens (not a hint). **Built 2026-11-13:** in the start plan with the fixed-question line, nothing inserted | — |
| detectors: `--guard-progress`, `--early-cycle`, `--shape-cap`, `--cover-cap`, the repeat check | read the stream, no action of their own | — |
| `--loop-close` (`</think>` on a thinking loop) | force `</think>` | the cut of the loop's text (`cut_tokens`) |
| `--answer-close` (cut the answer loop, then the cue) | force the cue's tokens | the cut |
| `--answer-rewind 2` (cut and resample with another seed) | — | all of it |
| `--execute --box --loop-hint --verify-gate` (Sandbox) | force the fence's opening (a forced block, as today) | running the block (seconds) and resuming |

A cut cannot be done by a sampler: the text is in the KV cache. The anti-loop keeps its request path (end the request, cut, resume)
until a later phase gives the shim a server hook to roll a slot back.

## Phases

**Phase 0: two measurements before any patch.**
1. *Done:* the share of wall time stops cost (above).
2. *Proposed, a GPU run:* an `n_probs` probe on stored prefixes at put positions (round 9's traces, llama-server, the PC layer): the
   rank and probability of the right value's first token where tir4b put it. It sets soft against forced and how often "add the token"
   is needed. Reported with the nine items and run only on the developer's go-ahead.

Gates 1-3 below are accepted as written (the developer, 2026-11-12).

**Phase 1: the channel and math values through it.**
- Plan type "steer a line at the start of the thinking" for a fixed-question value, besides the steered value after `=`.
- The shim, the link, the MIP service, the driver; math values (`--inline-calc` and `--approx-put`) steered at the same positions as
  today's puts in the thinking (the answer-phase puts end, rule above); everything else on its request path as today.
- Gates, in order:
  1. **MIP off = stock:** the patched server with the shim attached and no plan reproduces the stock build's greedy tokens (3 questions x
     400 tokens, as the 2026-11-08 card check), and its sampled tokens for a fixed seed.
  2. **Replay parity:** on round 9's stored traces, the MIP service's plan at every stored put position equals the recorded put (value
     and position), 0 differences; a value it would steer that today's reader did not put is listed and read.
  3. **Every touch right:** each forced value checked again independently (`analyze.py` / `hand_values.py`).
  4. A 5-minute smoke through the launcher, then the live comparison: arms on the **same patched binary** (today's text puts with the
     channel off, against values through the channel), the same rows and seeds, read by the rules of round 10 (below).
- First experiment's variable: force against `--logit-value`'s +8 at the same positions.

**Phase 2: coverage, in the detection and on the stream.** The gaps where software does not see the case: D2 (the 621 unput points,
split by cause), D3 (`\equiv` and the rest of `\approx`), D4 (forms the reader cannot read: unbalanced tails, roots, `...` decimals,
fractions, spaced factors, fractional powers, pi in degrees), D14 (a name as an operand), D16 (`--check-hand` false flags: long
multiplication carries, chain splits), the question reader on (D1), and fixed-question values. Each built from the case's statement,
tested on wordings it was not written from, replay-gated (`docs/failures.md`, "How a pattern is fixed"). This phase needs no GPU and can
start beside phase 1.

**Phase 3: loops through the channel.** P13 (loops of 60-70k tokens even with the right closing value: measure where the tokens go
first), L7 / P12 (the close too early, an unfinished step boxed), LD (a factor search: the gcd of the numbers the model divided, a local
fact), I8 (the third-repeat close cutting work), I17 (closers' own early closes), and wrong-value suppression: a digit token that makes
the value wrong lowered where MIP knows the value.

**Phase 4: the Sandbox and other modules on the channel.** Raise the probability of opening a block at signals software sees for
certain (a loop found, a question asking for all solutions), never at a guess that the model is unsure; the hypothesis, the code and its
reading stay the model's. S4 (a forced `print(` gives a blind constant), S7 (blocks too long on the 4B) and S10 (calls on a made-up
premise) apply to a forced fence as they do today. Then the module interface for sub-models (coding; hidden-state probes dropped 2026-11-25),
with a rule for conflicts between modules (a value being steered when the anti-loop wants to close). Then vLLM (a logits processor,
in-process on the A100) and Strata-xeno through the same plan format.

## Phase 1 results (2026-11-12, 4B NVFP4 W4A8 · llama.cpp · RTX 5060 Ti)

- **Phase 0 probe** (`results/token-channel/rank_probe.txt`, stock server, 300 puts): the right value's first token is the model's rank 1
  at 92.3 % of puts, rank 2-20 at 7.3 %, outside the top 50 at 0.3 %; the misses are mostly another form (`\frac`, a bracket, no leading
  space), not another value.
- **Gate 1:** the patched server with no `mip_id` reproduces the stock build's tokens, 6 / 6 (`gate1.txt`).
- **Gate 2:** on round 9's traces, 29,645 of 29,645 puts planned with the same text, 0 different, none extra (`gate2.txt`).
- **Gate 3 and the live comparison** (`results/token-channel/dev2/`, launcher `scripts/pc/channel_compare.sh`, commit `85f5194`, shim
  `eae8e9a01`): 10 development rows x 2 seeds, arm A General text puts and arm B General through the channel, both `--think-only` and
  `MIP_EXPR_DEVICE=cuda` on the same patched binary. Rule and API reader agree on every answer: A 20 / 20, B 19 / 20. Every touch: 2,911
  planned values, on answers that finished right 2,909 right and 0 wrong, on the one that finished wrong 2 right and 0 wrong; 2,910 written
  as steered, 1 not (its ask was one of the shim's 4 misses in 7,944 asks at the 50 ms wait). Needed: under the mask nothing shows what
  the model would have written; the probe above is the estimate (the model's own first choice at 92.3 % of puts). Helped: 1 pair where
  only one arm is right, and it is A's; a sign test needs more such pairs than 20 answers give, so this run neither shows a gain nor a
  loss. Its pair was read (`dm_simplify_surd-9937`, sample 0): the two texts part at character 172, before the first steered value (token
  5,306), so the difference is path noise; B steered 2 values, both right, then spent the thinking re-reading the question's brackets
  until the loop close (token 13,350), and the slip (`-939940` for `-899940`) is in the final answer, which nothing steers. The
  fixed-question line was steered on all 12 answers whose question has a rational value (`div_big`, `mixed_longer`, `mul_div_longer`),
  all right in both arms; surd questions get none (the planner gives a question value only for a rational result). Tokens are noise at
  this size (footnote in `docs/inject.md`).
- **Found and fixed while running it:** the value DAG cost ~36 ms a line against the 50 ms wait (a character trie: under 5 ms,
  `a831a82`); an ask read after the driver took the reply double-counted the request and misplaced one event of 2,474 (the value itself
  steered in the right place; `055c05d`); gate 3 now checks surds, powers and `P(n, k)` by sympy (426 values had been left unread).
- **Found by the whole-branch review and fixed:** a value cut inside by the driver (a loop cut or a close) could be resumed at the
  next request, after `</think>` or after changed text; a resume now needs the text before the value unchanged and the thinking open
  (0 such cases in dev1); `--channel` with `--whole-hint` is refused; a plan replaced before it finished is counted dropped. In the
  shim (`eae8e9a01`, live test 4 / 4 on the RTX 5060 Ti): a reconnect that could hang the server thread, a ~2 s connect when the
  service is down (now a 100 ms non-blocking connect; a request then finishes in under 1 s), and a plan's node indexes checked.
- **Gate 3 itself:** it now reads `gcd(a, b)` and `\div`, and decodes 200 tokens at an event, not 40 (a long question line written a
  digit a token had been cut short and shown as differing); 0 values unchecked in dev1 and dev2.
- **On rows the model misses** (`results/token-channel/miss1/`, 2026-11-13, same binary, flags and launcher; development rows): 16 rows
  where round 9's PC-layer General arm was wrong on at least one seed (`frozen9a-stay`, `frozen9b`; 4 dropped where the API reader judged
  every miss right), x 2 seeds: DeepMind `div_big` 5, `mul_div_longer` 2, `swr_p_sequence` 2, `simplify_surd` 1, `mixed_longer` 1, and
  5 MATH-500 level 5. Rule: A 19 / 32, B 18 / 32. API reader: A 19 / 32, B 21 / 32; the two disagree on 7 answers, all read, and the reader
  is right on each (a boxed `-1.9887` the rule took; exact fractions and 40-digit repeating decimals the rule refused). Pairs where only one
  arm is right: reader B 7, A 5, one-sided sign test p = 0.39; rule B 7, A 8, p = 0.50. **No gain beyond noise.** Where the texts part:
  8 of the reader's 12 such pairs part before B's first steered value (path noise: all 5 of A's, 3 of B's). The other 4 part at
  character 0, all B's, all on the 16 answers whose question has a rational value, where B's first steer is the fixed-question line:
  there the reader gives A 9 / 16 and B 13 / 16, 4 to 0 (p = 0.06). Arm A has no question line (`--question-value` off), so these 4
  measure the question line and the channel together. After the question line the model closed its thinking itself on 4 of the 16
  (34-49 thinking tokens): 3 right, 1 boxed a rounded decimal (`div_big-5070` sample 1). Tokens: on the 16 question-line answers B
  249,601 against A 318,552 (median 11,557 against 14,407, B shorter on 11); on the other 16, B 368,750 against A 344,420.
- **Every touch in miss1:** 5,699 steered values. On answers that finished right, 3,517 passed gate 3, of which 2 are wrong (read
  again 2026-11-25: `171 / 2221234 * 10^5` steered as 171/222123400000 and `171/2.221234 * 10^-6` as 85500000000000/1110617, `dm_div_big-2783`
  samples 0 and 1; gate 3 read them with the evaluator that put them, see ERRATA MR-39, MR-40) and 3,515 right; on answers that
  finished wrong, 2,180 right and 0 wrong; 2 not read by gate 3, checked by hand: `\sqrt{11.7^2 - 9^2} = \frac{9\sqrt{69}}{10}` is right,
  and `\sin(45) = \frac{\sqrt{2}}{2}` is true in degrees (the model's next line writes `\sin(45^\circ)`) but not if the bare 45 is read as
  radians. MIP reads an angle with no unit as degrees when the text works in degrees (`tools/igc/unified_detect.py:348`); whether that
  holds the General Style's "true under every reading" is open for the developer. 5,665 values were written as steered; the other 34 are
  `cut`: steered into looping text that the loop close then cut and replaced with `</think>` and the answer (2 answers); nothing was
  steered after the close. 7 asks missed the 50 ms wait (2 in the first attempt, 5 of 11,933 after the resume), none at a steered value.
- **Found while running miss1:** under `-kvu` the server's `-c` is one KV pool shared by every slot, not a window per answer. With 12
  answers in flight (one at 84k tokens) the 262,144 pool filled at minute 47, the server answered 12 requests with "Context size has been
  exceeded" (HTTP 500) and both arms stopped. The launcher now takes `CTX` (a 393,216 pool is 12.4 GB on the RTX 5060 Ti, ~21.5 KB a
  token); tir4b still caps each answer at 262,144 (`CONTEXT`), and the server reports `n_ctx_slot = 262144`. The run went on with
  `--resume` (A kept 12 finished answers, B 10) at 3 answers per arm in flight. Gate 3 now reads pi, trig, `\pm` and tuples by sympy,
  leaves a trig function of a bare number unread, and counts values at or past a loop close as `cut`; dev1 and dev2 read as before.
- **miss1's wrong answers, read in full** (B's 11; 2026-11-13): 3 copied the question's letter string wrong (`swr_p_sequence`), which
  `--letter-count` reads right but was off, and under the channel it must be a steered start line like the question line, not
  inserted text (not built); 1 wrote `1.01^{30} \approx 1.3448888` (`stdmath-45fa3ef2`), which `--approx-put` (off in miss1) and the
  new cut put at `=` ([failures](../failures.md#p11-the-models-own-approx-value)) cover; 1 looped on a factor search of 12301 past
  `</think>` (`div_big-1395#0`), anti-loop work; 2 boxed a rounded decimal or the integer part (final answer, out of reach by rule);
  2 gave four roots where the gold takes `\cot^{-1}(y) = \tan^{-1}(1/y)` (right under the `(0, \pi)` range the model used) and 2 are
  a MATH-500 question whose figure is in the solution, not the question. Scoring stays as it is: an equal value in another form is
  right with a note, a rounded value or another root set is not (developer, 2026-11-13).
- **Not yet run:** the first experiment's variable (forcing against `--logit-value` +8 at the same positions), an arm with the
  fixed-question line as text (to tell the question line from the channel), and a frozen set. The next channel arm turns on
  `--approx-put` and `--letter-count` as round 10's arm B planned, each counted apart.

## Phases 2-4 (2026-11-23): built, replayed, smoke-tested

The developer, 2026-11-23: build phases 2-4, then test; and, on the census below, "another model may write more of its values where `=`
does not catch them; no overfitting to Qwen's habits". So every relation is read by what the relation means, not by how often this
model writes it.

**Census first** (`scripts/pc/stream_census.py` over the 144 answers of `results/token-channel` dev1, dev2, miss1, both arms; 4B NVFP4 W4A8 ·
llama.cpp · PC layer; development rows). Of 28,587 places where the thinking writes a relation after an expression software reads,
`=` is 93.6 %, `\approx` 3.4 % (taken by `--approx-put`), value words (`is`, `equals`, `gives`) 2.4 %, arrows 0.4 %, `\equiv` 0.1 %. Read
by hand, about a third of the word places and half the arrow places state a value; the rest are prose (`is incorrect`). Numeric `=`
places whose expression software cannot read: 590 of 13,084 (4.5 %), most of them refused rightly by the General Style (a sign after an
operator, `\cot^{-1}` conventions, a lone surd). `=` places the echo guard leaves to the model: 277 of 14,725.

**What was built** (commit `aff1ff7` and after; flags need `--channel`):

| Flag | Where | What is steered | Kind |
|---|---|---|---|
| `--relation-put` | after `\equiv` / `≡` | the least non-negative residue of the expression, modulo the one modulus the last 6 lines name (`\pmod{m}`, `(mod m)`, `mod m`); none named, or two different, and nothing | soft |
| `--relation-put` | after `is`, `equals`, `gives`, `makes`, `yields`, `becomes` right after an expression | the `=` reader's own value there (`Rollout.put_value`: the General Style form and every refusal); not when the expression is a preposition's object (`the coefficient of $\sqrt{108}$ is`), not an uneven quotient unless the form is `q rem r` (`16/5 is 3` is its whole part) | soft |
| `--suppress-wrong` | an `=` the echo guard leaves to the model | the `=` reader's value (a cut value `...` excepted) | soft |
| `--loop-block` (with `--execute`) | a thinking loop | the loop cut to one round, then only the fence `` ```python `` steered: no words (the old `--loop-hint` put a sentence); the code, its hypothesis and the reading of its output stay the model's | hard |

**A soft plan** (the shim patch, the service, the planner): at the steps before the value's first character the sampler bans only the
tokens that start another number (`number_start`, sent once in `hello`); a word or a symbol there ends the plan unsteered (`declined`),
a number started there is software's value. This is the design's "a wrong value's tokens lowered as it is chosen" (phase 3), at places
where a forced value would bind a word the model did not mean. Arrows are not read: they are no equality (`41815 / 5934 -> 7` a
quotient digit, `2-8 \to 4` a borrow, `1% -> \$101` a consequence). The written long-division layout `114)62838630` joins
`_LONG_DIVISION`, so the `=` reader gives `q rem r` inside it (`60 / 114 is 0` was the case).

**Simulation gate** (`scripts/pc/soft_replay.py`: tir4b's Rollout and the planner driven token by token over the same 144 answers, as the
shim would ask): 845 soft plans; every value checked again independently right (768 on answers that finished right, 77 on wrong; 0
wrong, 0 unread); 0 requests refused. What the stored model wrote at each: a word (declined) 201, the same number 220, another number 33
before any earlier difference in its answer. Each of the 33 read: the `=` echo places are the model's own rewrites of the same value
(`84 / 30` for `168/60`), its cut decimals (`21.6666` for `65/3`, `0.666` for `2/3`) and twice a value in a sentence about its own past
slip (`I must have thought $(-8)(-9) = 58$`): there the steered value is true but the sentence's meaning changes, which a hard `=` put
already does today; the `\equiv` places are the model writing the next link of its chain (`\equiv 24 \times 10 + 1`), true either way;
one word place (`112 \div 5934 is 0`) gets `0 rem 112`, true under the quotient reading. The readings that made this table (arrows, the
preposition, the whole part, the long-division layout) came from reading the earlier replays' differences, before any live run.

**P13 measured** (`scripts/pc/p13_tokens.py`; the same answers, those over 30,000 tokens: 21): a line written a third time appears after 10 % of an answer's text
(weighted by tokens), 70 % of the tokens come after it in the thinking and 20 % in the answer. Room for an earlier loop signal; a line
repeated three times is not always a loop (a re-check writes the same line), so this is a measurement, not a rule.

**LD** (a factor search) needs nothing new: `--factor-fact` already steers its fact through the channel's queue.

**Live smoke** (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, `scripts/colab/run_channel_p24.sh`; `div_big-2783`, 1 seed; three arms on
three patched servers: A = round 10's CH, B = A + `--relation-put --suppress-wrong`, C = A + `--execute --loop-block`): all right; gate
3 passes on every arm (359, 361, 360 values right); no ask missed its plan. B's two soft plans were both declined and B wrote **the same
25,454 tokens as A**: seeded sampling on llama.cpp repeats across servers, so A and B pair token for token until a plan acts. C ran
the model's code once (`Fraction(-171, 2221234)`); the loop there was a choice of form (fraction or decimal), which code cannot settle.
The smoke found one bug, fixed before the full run: the driver reads the steered backticks as a block opening (phase `peek`) and ends
the request, and the plan's `python` was dropped (`ac55254`: the service resumes a fence plan in `peek`).

**Live run** (the same three arms; 5 development rows (`div_big-2783`, `div_big-4138`, `mixed_longer-9937`, `mul_div_longer-9977`,
`simplify_surd-9937`) x 2 seeds, 4 answers in flight per server, KV pool 131,072 (arm A's resumed at 393,216 after its four long answers
filled it); 9.0 compute units). Gate 3: every steered value right in every arm (A 1,345, B 2,112, C 1,960 checked; 1-3 inline values per
arm unread by the checker, as before). Per mechanism in B: `\equiv` 4 steered; value words 13, all declined (the model wrote a word);
`--suppress-wrong` 106 (100 written as steered, 1 declined, 5 in text a loop close later cut). In C the fence was steered 17 times and the
model ran 14 blocks. Right: A 8 / 10, B 9 / 10, C 7 / 10, **no result**: with 4 answers in flight the texts of a pair part within the first
47-1,599 characters, before any act of the tested flag (B's first act at character 2,065 or later, C's at 1,123 or later), so all 3 B-A
and the 1 C-A pairs where one arm alone is right are path noise. Seeded sampling repeats on llama.cpp only when a server decodes one
answer at a time (the smoke: identical); a batch of several answers changes the numbers. **A paired test of a flag on llama.cpp
therefore runs one answer per server**, or forks at the act. Gate 3 counts 4 of C's inline values as `TEXT DIFFERS`: values steered
into text that `--loop-block`'s cut later removed, a gap in the checker (it knows a loop close's cut, not this one), not a wrong value.

**สรุปภาษาไทย (Phase 2-4, 2026-11-23)**

- **นับจาก records:** ใน 144 คำตอบ จุดคำนวณที่ software อ่านได้ 28,587 จุด อยู่หลัง `=` 93.6%, `\approx` 3.4%, คำบอกค่า 2.4%,
  ลูกศร 0.4%, `\equiv` 0.1% ในจุดที่เป็นคำและลูกศร มีการบอกค่าจริงราวหนึ่งในสามและครึ่งหนึ่งตามลำดับ
- **สิ่งที่สร้าง:**
  - `--relation-put`: หลัง `\equiv` ใช้เศษ mod หลังคำบอกค่าใช้ค่าจากตัวอ่าน `=` พร้อมกฎปฏิเสธเดิมทุกข้อ
  - `--suppress-wrong`: ที่ `=` ซึ่ง echo guard ปล่อยให้ model เขียนเอง
  - ทั้งสองตัวเป็น soft plan คือ ถ้า model เขียนตัวเลขต้องเป็นค่าที่ถูก ถ้าเขียนคำก็เขียนได้อิสระ
  - `--loop-block`: ตัด loop แล้ว steer เฉพาะ fence ของ code block ไม่มีคำแนะนำ รันโค้ดของ model จึงทดสอบบน VM เท่านั้น
- **ไม่อ่านลูกศร:** ลูกศรไม่ได้หมายถึงเท่ากับ อาจเป็นหลักของผลหาร การยืม หรือผลที่ตามมา
- **กรณีที่ "is" ไม่ได้หมายถึงค่าของนิพจน์:**
  - นิพจน์ที่เป็นกรรมของบุพบท เช่น `the coefficient of √108 is`
  - การหารที่ไม่ลงตัว เพราะอาจหมายถึงส่วนจำนวนเต็ม (`16/5 is 3`)
- **Simulation:** soft plan 845 ครั้ง ค่าถูกทุกค่า อ่านทุกจุดที่จะเปลี่ยนข้อความของ model ครบ
- **P13:** ในคำตอบยาว token ราว 70% อยู่หลังจุดที่บรรทัดหนึ่งถูกเขียนซ้ำเป็นครั้งที่ 3
- **Smoke บน Colab L4:**
  - ถูกทุก arm และค่าถูกทุกค่า
  - A กับ B เขียน token เหมือนกันทุกตัว แสดงว่า llama.cpp ที่ใช้ seed เดียวกันให้ผลซ้ำได้ จับคู่เทียบได้ตรง ๆ
  - พบ bug ของ fence ใน `--loop-block` และแก้แล้วก่อนรันเต็ม
- **รันเต็ม** (5 แถว × 2 seed, server ละ 4 คำตอบพร้อมกัน, ใช้ 9.0 CU):
  - ค่าที่ steer ถูกทุกค่าในทุก arm
  - B: `\equiv` steer 4 ครั้ง; คำบอกค่า 13 ครั้ง model เขียนคำทุกครั้ง; `--suppress-wrong` 106 ครั้ง
  - C: steer fence 17 ครั้ง model รันโค้ด 14 ครั้ง
  - ตอบถูก A 8, B 9, C 7 จาก 10 **ยังสรุปไม่ได้**: เมื่อ server รันหลายคำตอบพร้อมกัน ข้อความของแต่ละคู่แยกกันตั้งแต่ไม่กี่ร้อยตัวอักษรแรก
    ก่อนที่กลไกจะทำงาน คู่ที่ต่างกันทุกคู่จึงเป็น path noise
  - ข้อสรุป: การเทียบแบบจับคู่บน llama.cpp ต้องให้ server ละหนึ่งคำตอบ หรือ fork ที่จุดที่กลไกทำงาน

### Before a frozen run (2026-11-24): what the simulation says a frozen run of these flags can show

The developer left the frozen set's make-up to the simulation. Read first, before any compute units:

- **Soft plans (`--relation-put --suppress-wrong`):** across the 144 development answers, 33 answers have a first point where the
  plan's value differs from what the model wrote next. Each was read:
  - 28: the model writes its own intermediate step toward the same value (`168 / 60 =` then `84 / 30 = 2.8`; `26 \times 13 =` then
    `2 \times 13 \times 13 = 338`). The plan skips the step and does not change the value.
  - 1: the same value with other spacing (`10473105 / 19` against `10473105/19`). The replay's "another number" class counts it; this
    is a classification slip in the replay and does not change the text that matters.
  - 2: a reported belief (`Maybe I thought $2 \times 5 =` then `6`; `I must have thought $(-8)(-9) =` then `58`). The sentence states
    what was believed, not an equality, so a value put there changes its meaning. This was a reading gap shared with the `=` reader.
    **Fixed:** `_meant_otherwise` now refuses when a verb of belief or report governs the clause (`thought`, `assumed`,
    `I wrote / calculated / had`, ...; `_REPORTED`, `tools/test_reported_clause.py`). In the stored records (token-channel and
    arithmetic-mode) the `=` reader would have put a value at 160 such places:
    - 155: the model wrote the same value next;
    - 5: each was a recounted wrong belief, where a put would falsify the account.

    No correction is lost. The soft-plan replay goes from 845 plans to 829, every value right; both belief points are gone and the other
    differing points are unchanged.
  - 1: a real slip (`9664368 / 30870 =` then `313.09...` against 313.0667, on an answer that finished wrong).
  - 1: a cut decimal of the right value (`171.035` against 171.035018).

  So at most 1 answer in 144 is one the plans can turn. A one-sided sign test needs at least 5 turned answers and none lost. A frozen run
  of these flags cannot reach p < 0.05 at any size the compute units allow, so it is not run.
- **What the forced answers are:** in the missed rows (`results/token-channel/miss1`), 13 of 32 answers in A finished wrong, and 10 of
  them went through the loop close and then the answer close. In 10 of the 13 the right value is in the thinking. The deciding loop in
  the largest family (`div_big`, a quotient with no integer value) is a **doubt about how the question reads**: "maybe the user meant a
  number divisible by 13". The model has the exact fraction, then picks the integer part or a cut decimal in the final answer.
  - No value put fixes this; it is reasoning, not computing.
  - `--loop-block` acts on the thinking loop, and the Stage 3 forks place this loop in the final answer, where MIP does not steer.
  - A mechanism for this kind is the open item. Its case, in the structure's words: the model has computed the question's own value
    exactly and loops on whether the question meant another one. It is to be designed from that statement, simulated, and forked
    before any frozen set is drawn for it.
- **Scorer note:** some of these wrong answers box a long cut decimal of a gold that has no finite decimal (`-551216.0526315789…` for
  `-10473105/19`). Round 9 counted such an answer right with a form note. The rule's score and the API reader's score must agree on this
  before a frozen measurement.

Thai:

- **Soft plan:** จาก 144 คำตอบ มี 33 คำตอบที่ค่าของ plan ต่างจากสิ่งที่ model เขียนต่อ อ่านครบแล้ว:
  - 28 ครั้ง: model เขียนขั้นกลางไปสู่ค่าเดียวกัน
  - 1 ครั้ง: ค่าเดียวกันแต่เว้นวรรคต่างกัน
  - 2 ครั้ง: ประโยคเล่าความเชื่อ ("Maybe I thought 2×5 = 6") ซึ่งการใส่ค่าจะเปลี่ยนความหมาย **แก้แล้ว:**
    - ตัวอ่าน `=` ไม่ใส่ค่าเมื่ออนุประโยคมีกริยาบอกความเชื่อหรือการเล่า (`_REPORTED`)
    - ใน records มี 160 จุดที่ rule นี้ทำงาน: 155 จุด model เขียนค่าเดียวกันต่ออยู่แล้ว อีก 5 จุดเป็นการเล่าความเชื่อที่ผิด ไม่เสียการแก้ค่าจริงเลย
    - replay เหลือ soft plan 829 ครั้ง ค่าถูกทุกค่า
  - 1 ครั้ง: model คิดผิดจริง
  - 1 ครั้ง: ทศนิยมที่ตัดจากค่าที่ถูก

  สรุปคือพลิกคำตอบได้อย่างมาก 1 ข้อใน 144 แต่ sign test ต้องพลิกได้อย่างน้อย 5 ข้อโดยไม่เสียข้อใด จึงไม่รันชุด frozen ให้ flag นี้
- **คำตอบที่ถูกบังคับตอบ:**
  - ใน miss1 arm A มี 13 จาก 32 คำตอบที่ผิด โดย 10 ข้อผ่าน loop close และ answer close
  - 10 ใน 13 ข้อมีค่าที่ถูกอยู่ในส่วนคิดแล้ว
  - loop ที่ตัดสินผลคือ **ความสงสัยว่าคำถามหมายถึงอะไร** (การหารไม่ลงตัว แล้ว model คิดว่าผู้ถามพิมพ์ผิด) ซึ่งเป็นการให้เหตุผล ไม่ใช่การคำนวณ
  - กลไกสำหรับ loop ชนิดนี้คืองานที่ยังเปิดอยู่ ต้องออกแบบจากข้อความของกรณี ทำ simulation และ fork ก่อนสุ่มชุด frozen
- **ตัวให้คะแนน:** คำตอบที่เป็นทศนิยมยาวของ gold ที่ไม่มีทศนิยมจบ รอบ 9 นับว่าถูกพร้อมหมายเหตุรูปแบบ ต้องให้กฎกับ API reader ตรงกันก่อนวัดบนชุด frozen

## Coverage of every open item

| Item | Where it is taken | Note |
|---|---|---|
| P13 long loops with the right closing value | phase 3 | measured 2026-11-23 (Phases 2-4 above): 70 % of a long answer's tokens come after a line's third writing; no rule yet |
| L7 / P12 close too early | phase 3 | the extraction rule above: no correcting the extracted value |
| LA confirm line | phase 3 | a line of text is a hint: out under "no hints"; the close stays |
| LD factor search | phase 3 | the gcd only as a local fact at the model's own divisions; `--factor-fact` steers it through the channel's queue already |
| D1 question reader off | phase 2 | the fixed-question exception |
| D2, D3, D4, D14, D16 | phase 2 | 2026-11-23: D3 `\equiv` built (`--relation-put`); D2's echo places get a soft plan (`--suppress-wrong`); D4 measured 4.5 % of numeric `=`, mostly refused rightly; D14, D16 not reached by the channel (an operand name, a `--check-hand` rule) |
| I3 the model writes ` (exact)` after its own wrong value | phase 3 (wrong-value suppression) | the soft plan bans another number's start where MIP knows the value (`--suppress-wrong`, `--relation-put`) |
| I7, I8 engine closes | phase 3 | engine (Strata) items; on llama.cpp through the anti-loop |
| I11, S12, I15 a value given and not used | phase 1 hypothesis | not promised: a forced value leaves the same context as a put |
| I17 closers' early closes | phase 3 | |
| C2 ops with no work budget | phase 2 | a step bound in Python first (open question 3 of the CUDAMathBackend design) |
| C4 no value audit on the engine path | phase 1 gate 3 | every forced value audited |
| S1, S2 the model rarely opens a block | phase 4 | `--loop-block` (2026-11-23): the fence steered at a loop found, no words; runs model code, test only (the developer decides) |
| S4, S7, S8, S10 | phase 4 | reasoning-side; the channel does not reach them by itself |
| S16 box isolation gaps | outside the channel | a Sandbox item, kept on its own track |
| LF, T1-T9, D17 | not taken | the model's reasoning (LF); the latent path is paused (T, D17) |

## Round 10

**Nothing inserted under the channel (the developer, 2026-11-13):** "convert at once, so the results are not contaminated by the old
mechanism; measure separately how each mechanism is used". `--letter-count` and `--question-quote` are steered, not inserted (table
below); `_long_found`'s puts are their own kind (`long value`); gate 3 reports every count per mechanism (`what`: inline value, long
value, approx value, question value, letter count, question quote): plans, done / dropped / missed / cut, value right, written as
steered, on right and wrong answers. The quote and the letter line are MIP's wording around the question's own text
(`The question writes: $<expr>$.`, `The string <s> has <n> letters: <letter> <count>, ...`), the same wording the text arm puts.
The fixed-question line is one flag for both arms, `--question-line` (put as text, steered under the channel; kind `question line`,
apart from `--question-value`'s `question value`), so a text arm and a channel arm both carry it (miss1's channel arm had it and the
text arm did not: its 4-0 on question-line answers is that confound). Parity on round 9's 240 General traces
(`scripts/pc/channel_parity.py`, `results/token-channel/channel-parity.txt`, CPU): the channel's letter-count plan equals the text put
on 10 of 10 answers; its quote at a wrong copy (cut and plan) equals the text quote on 4 of 4; its quote at a loop close (the quote
steered, then the close) gives the same text as the text arm's on 41 of 41 of round 9's own close positions. A close or an end the model
writes on the quote's line is its own (no second `</think>`).

**Not limited to `=` (the developer, 2026-11-13: MIP reads the stream in real time, so values and other reasoning can be caught without
`=`).** Built 2026-11-23 for `\equiv` and the value words, as soft plans (Phases 2-4 above); arrows stay unread. Found before that: (1) the shim takes a plan only for an ask it sent (a trigger token or a request's first sample;
triggers go out once per server in `hello`), so a plan at a place with no trigger needs more triggers (each ask decodes the answer under
one lock) or a shim change (a plan the service pushes, taken at the next sample), which reopens gates 1 and 2; (2) a survey of round 9's
`<expression> is / -> / \to / gives <number>` (`scripts/pc/no_equals_survey.py`) shows those words carry other meanings in the model's
work (a borrow `6-8 -> 16`, a quotient digit `209 \div 723 -> 0`, a place `Digit at 10^3 is 8`, an integer part `16/5 is 3`), so each
form needs its own detector from its own statement, never a put at every link word; its remainder counts are not read by hand yet;
(3) loop kinds read from the stream need no plan (the service already sees every token): the cheapest under today's protocol.

**Confirmed (the developer, 2026-11-13):** round 9 and the fixes measured since are the base every arm builds on ("it has proven
many things work"); a channel arm is that base with its values through the channel, never a thinner flag set. miss1 broke this (dev2's
flags: no `--approx-put`, `--letter-count`, `--question-quote`, `--answer-rewind`), so its result is the channel on a thin base only.

The developer: "run it together with the new intervention system". Round 10 runs on the patched binary with three arms: A (round 9's
General exactly, the developer 2026-11-13: "ให้เทียบกับรอบ9ได้"), B (A + the round 9 fixes, put as text) and CH (B through the channel);
the Sandbox arm is a separate decision. Config, arms and the short run's result: [round 10](2026-11-13-round10.md). In short: on 19
rows picked for reach, CH 36 / 38 against A 27 / 38 by the API reader (pairs 9 / 0, p = 0.002) and B 35; the gain is on the questions
that are one fixed computation; every one of 5,789 steered values right.

## The engine's signals (2026-11-25)

The developer, 2026-11-25: "Do the seven detection points as proposed. The MoE router will be used too, on one condition: only for
MoE LLMs." The points of an inference engine MIP reads: (1) the tokenizer and chat template and (5) the finish reason, which MIP had;
(2) the logits before the sampler, (3) the sampler chain, (4) the slot and KV state, (6) the drafter, (7) the MoE router, only on a
mixture-of-experts model. Nothing reads a hidden state, a residual stream or an attention map. Every signal is **record only**: it is
stored, counted and handed to stream detectors; nothing acts on it yet. Master plan rows S14-S17, S5, S13; code
`tools/igc/channel_signals.py`, `tools/igc/signal_detect.py`; the shim's side `third_party/llama.cpp/README.md`.

**Switching on.** The server's environment: `MIP_CHANNEL_SIGNALS` (a comma list of `tokprob`, `cand`, `draft`; empty by default) and
`MIP_CHANNEL_TOKPROB_K` (default 4). With none named the wire is byte for byte the one before (`scripts/pc/signal_bench.py parity`:
7 of 7 scenarios identical, the shim built before and after). tir4b needs no flag: the service records what arrives and writes
`signals.jsonl` beside `ids.jsonl` when any came.

**Messages** (one JSON object a line; every key optional in both directions):

| Direction | Message | Fields | Point |
|---|---|---|---|
| shim -> service | `open` + | `sig: [..]` the signals this shim sends; `tpk` (tokprob's k); `seed` (the chain's seed, with `cand`); `moe: {layers, n_expert, k}` (with `router`, only from a model whose metadata names experts); `caps` gains `watch` with `tokprob`; `synthetic: true` from the fake server | all |
| shim -> service | `tok` + | `p` (the token's probability under the softmax of the raw logits at the head of the chain), `h` (that softmax's entropy, nats), `top: [[id, p], ..]` (k most probable), `w: [[id, p], ..]` (the watched ids) | 2 |
| service -> shim | `watch` | `ids`: token ids whose `p` goes with every `tok` (from `ChannelService.watch` and the stream detectors' `watch`); sent only to a shim whose `caps` name `watch`, else counted `watch refused` | 2 |
| shim -> service | `cand` | `slot, seq, n, drawn: [id, p], allowed: [[id, p or null], ..]`: at a plan's step or an awaited `dist`, before that step's `tok`: the candidates the whole chain left (n with p > 0), p after truncation and temperature, each allowed token of the plan kept or not | 3 |
| shim -> service | `draft` | `slot, at, ids, acc`: a speculative step's draft from the request's token `at`, `acc` of them accepted | 6 |
| shim -> service | `tok` + | `r` (base64 of layers x k uint8 expert ids, layer-major, in the router's order), `rs` (base64 of layers x k float16 weights) | 7 |

**What each point can see, and what is built.**
- *2, logits* (S14, built): the shim at the head of the chain sees every raw logit. Cost measured in the shim harness on this PC's
  CPU over 248,320 ids: +111 B a token (k 4), +0.50 ms a token with peaked logits and +1.6 ms in the worst case. The service stores 40 B
  a token (k 4) before zlib.
- *3, the sampler chain* (S15, built): llama.cpp's samplers work in place on one array, so the shim reads at `accept` what the chain
  left at that step, without moving in the chain or a second shim. The seed comes from `llama_sampler_get_seed(chain)`.
- *4, the slot* (S5, S13, read): the pinned commit keeps context checkpoints (~50 MiB of recurrent state on the 4B) but only at
  prompt time; a step back inside one request needs the server hook of S5. Not built.
- *6, the drafter* (S16, protocol built, server call designed): the shim cannot see a draft; one call after the server's verify
  would send it. MIP with speculative decoding is unsound on the hybrid 4B today (a partial acceptance replays streamed tokens), so
  the call is not built.
- *7, the router* (S17, designed; service and a fake router built): `ffn_moe_topk-<il>` and `ffn_moe_weights-<il>` of
  `build_moe_ffn`, marked as graph outputs and copied after decode; offered only when the model's `expert_count` > 0. Needs libllama
  changes; the gate is the same tokens with and without the read.

**Detectors.** `stream_detect.Detector.needs` names the signals a detector reads; the stream skips it when the engine did not give
them and the report says `off: signal not available: <name>`. A detector reads the current token's signals as `stream.sig`.

**Before a live run.** Every change to the patch needs Gate 1 on the L4 again (MIP off = stock tokens; with `mip_id` and the signals
on, the same tokens as with them off). A signals smoke uses `scripts/colab/smoke_l4.py` `signals_env()` (tokprob and cand); the tir4b
flags stay `tir4b_flags()`.

## Rules changed for this design (written into `AGENTS.md` and `CLAUDE.md`, 2026-11-12, the developer's go-ahead)

- `AGENTS.md`, "Now is research: no protocol spec and no module refactor until the methods stop changing". Added: "... until the
  methods stop changing; the engine-to-MIP token channel (2026-11-12) is a research instrument, built behind the same rules, with MIP's
  logic still tir4b's".
- `AGENTS.md` (2026-11-12), "Integrating and optimising MIP into the inference engine in use is the next stage". Added: "The
  token channel is not that step: it moves MIP's interventions to the token for what they can do; optimising MIP inside the engine for
  speed stays the next stage."
- `AGENTS.md` (2026-11-11), "Never report software's answer as the model's". Added beside it: "A fixed computation is software's, not
  the model's to reason out": computed by software, steered into the thinking, the thinking not closed, the final answer the model's,
  such answers reported apart. And the rule "Steer in the thinking, never in the final answer; no hints".

## Out of scope *(my calls)*

- Speculative decoding (`--spec-type draft-mtp`): not in the locked config; the shim is built for plain sampling. A config that adds
  drafting needs its own design (draft checking in `common_sampler_sample_and_accept_n`).
- frozen10: phase 1's experiments run on development rows only (round 9's and round 10's rows); frozen10 stays for round 10's
  measurement. `--logit-value` has never run on llama.cpp (tir4b refuses it with `--server`); a +8 arm is built through the channel.

## Left to the builder

The message format on the link; the plan's timeout; where the trigger ids come from (sent by the driver at request start, as tir4b computes them); the
MIP service's process model (one per server, slots as keys); the patch's tests in llama.cpp's own test style.

## Open for the developer

1. ~~Round 10 as read above.~~ Confirmed 2026-11-13 (above).
2. The phase 0 probe (a GPU run).
