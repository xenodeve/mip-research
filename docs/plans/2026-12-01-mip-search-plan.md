# MIP-Search: detection first, then retrieval (plan, 2026-12-01)

> **Two shapes of guessing, both in scope (developer, 2026-12-02):** a model that lacks a fact may loop in visible doubt (the 4B on the first pass F, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, 240 questions x 2 seeds, chunks f-00..f-07: 130 of 160 PopQA and 61 of 80 SimpleQA questions stuck on both seeds; not every stuck answer is a missing fact: a gold alias appears somewhere in a stuck answer's text for 40 of the 144 PopQA and 14 of the 77 SimpleQA questions with a stuck answer (a substring count, an upper bound: the alias may be one guess among several), and PopQA's most popular quartile is stuck on both seeds less often, 21 of 37, against 30-41 of 36-46 in the other three; census of the 412 stuck answers' tails: 328 a repeated line, 83 other, 1 blank) or state a false fact with no visible doubt, which the developer notes is common in other families (Gemini models before Gemini 4, many older models). The 4B shows the second shape too: of the 22 SimpleQA answers that ended on their own, 21 are wrong by the reader (1 declined). So the detector is built on the token probabilities, not on loop text, and its report counts the two shapes apart: the stuck answers and the wrong answers that ended with no loop, each with how early `tokprob` marked them (`tokprob` is the signal: per token `p`, the entropy `h` and the top-64, a softmax over the raw logits at the head of the chain, before temperature (`common/mip-channel.cpp`); `cand` records only the steps where a plan is applied, so it is empty in a control run by design). A detector that catches only the loop shape is half the module.

> **Withdrawn 2026-12-02** (the developer: "ส่วนไหนที่ทำการ steer ด้วย MIP แบบปกติได้ให้แก้ไขมาใช้ทั้งหมดเลยในแผนของเรา", wherever MIP can steer, use it; [modules master plan](2026-12-02-modules-master-plan.md), ruling 12): MIP now steers the retrieved fact into the thinking itself; the opened call below is a comparison arm. The note as written:
>
> **Settled by the rules (master agent, 2026-12-01; not a question for the developer):** a passage MIP inserts unasked is not exempt from the rule of voice; only the reply of a tool the model called is. So retrieval goes the Tools route: at a moment the detector marks, MIP opens the call (the opening tokens of a block in the thinking, as the MCP Adapter design does, no sentence), the model writes the query, and the passage returns as the tool's reply, plain.

The developer's definition (2026-12-01): **"MIP-Search = fix the knowledge cutoff, stale information and guessing (hallucination), by
catching the lack of confidence from the candidate softmax and bringing fresh data back as in-context learning."** Rulings of the same
day (master plan, "Ruled 2026-12-01 on the three points"): (1) first measure how exactly the moment the model is about to hesitate or
guess can be detected, and only then intervene at that moment; (2) every threshold comes out of that research with its source, never
set by hand; scope: general knowledge and questions that need a fact the model lacks come first, mathematics second.

This plan follows the hesitation draft ([stage 1](2026-12-01-hesitation-detection-draft.md): labels, split, signals, the inventory).
Nothing in it is built or run yet. Every number below is either measured (with its label and source) or marked **unmeasured**.

## 0. What exists and what does not (read 2026-12-01)

| Piece | State | Source |
|---|---|---|
| Per-token probabilities from the engine (`tokprob`: p of the sampled token, entropy h of the raw softmax, top k <= 64, watched ids) | built in the shim, record only | `third_party/llama.cpp/README.md` "The engine's signals"; `tools/igc/channel_signals.py` |
| `cand` (what the whole sampler chain leaves) | built, but sent **only at a plan's step or an awaited `dist`**: an arm that plans nothing records no `cand` | same README, table row `cand` |
| `watch` (raw p of chosen ids on every token) | built; tir4b sets it today only for the fence's ids (`tools/igc/tir4b.py` ~line 3039) | a re-check / hedge-word watch needs a small code item (G0) |
| Signals on vs off give identical tokens | shown **only on the Colab L4** (session of 2026-11-26, stage 1: 2 of 2 answers identical, 1 in flight; signals cost 1.9 ms a token, 40.6 B a token in `signals.jsonl`) | `results/token-channel/session2-l4-2026-11-25.txt` (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4) |
| Signals off: patched shim equals the patch before it | CPU harness, 7 of 7 scenarios identical | `scripts/pc/signal_bench.py parity` |
| An observe-only arm (the channel on, no value steered) | exists: the planner plans only under value flags (`mip_planner.Planner.at_start` and `on_trigger` check `question_line`, `inline_calc`, `approx_put`, `relation_put`, `letter_count`, `steer_close`); the bed 4 control is `smoke_l4.PILOT_RECORD_ONLY` = `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score` | `scripts/pc/pc_firstpass.sh`, `scripts/colab/smoke_l4.py` |
| PC build carrying the signals | `C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe` (worktree `llama.cpp-mip2`, 1deefcca3 + the merged patch; `MIP_CHANNEL_TOKPROB_K` read in `common/mip-channel.cpp`). The older `C:/AI/llama.cpp/build-w4a8-mip` (2026-11-15 shim, 2d47c1bb9) has no signals (no `TOKPROB` in its `common/mip-channel.cpp`, checked 2026-12-01); `scripts/pc/gate1_parity.py` still points at it | the machine's paths note; `pc_firstpass.sh` |
| A scorer for a text gold | **built 2026-12-01**: suite `kqa` in `tools/igc/suite_score.py` (the rule of 1.3; `select_rows.right` routes to it); the rows of stage F by `scripts/pc/search_rows.py` (ids and counts: `results/modules-1201/search-rows.json`) | `tools/igc/suite_score.py` |
| The API reader on a text gold | fits as written (`same` / `different` / `hedged`, "in any wording") | `tools/igc/answer_check.py` `RULES` |
| When `signals.jsonl` is written | **only when tir4b ends**, from what the service holds in memory for every answer of the run (`tools/igc/tir4b.py` ~line 3497); a run cut before its end keeps no signals (the L4's stage 2 lost its probabilities that way) | so the first pass runs in chunks (1.4) |
| Tokens per answer on knowledge questions, this model | **unmeasured**: no stored answer of a knowledge set on this machine | search of `mip-work` by name, 2026-12-01 |

## 1. Stage 2: the knowledge test bed

### 1.1 The sets

Chosen for long-tail facts a 4B is expected not to hold, with a gold that a rule can read. Licences and sizes as found on 2026-12-01
(Hugging Face cards and the source repositories, read only; nothing downloaded). Rows are not previewed before the split.

| Set | Role | Size | Gold | Licence (as found) | Families |
|---|---|---|---|---|---|
| **PopQA** (Mallen et al. 2023; `akariasai/PopQA`) | main set: both classes **inside one set**, so a detector cannot learn the set instead of the moment | 14.3K questions, one split (`test`), 2.2 MB | `possible_answers`: a JSON list of aliases (Wikidata object + its aliases) | MIT on the source repository (`AlexTMallen/adaptive-retrieval`); the HF card has no licence tag | `prop` (the Wikidata relation; 16 kinds in the paper, not counted here: counted at download); strata by `s_pop` (the subject's monthly Wikipedia page views) |
| **SimpleQA** (OpenAI 2024; `basicv8vc/SimpleQA`, a copy of `openai/simple-evals`) | hard set: short facts collected adversarially against a strong model (as its paper states; not re-read here), so most of a 4B's committed answers are expected to be guesses or declines | 4.3K questions, `test`, 1.1 MB | `answer`: one string (dates, names, numbers in free form) | MIT on the HF card (the simple-evals repository's own licence file not read here) | the `metadata` topic |
| **TriviaQA** (Joshi et al. 2017; `mandarjoshi/trivia_qa`, `rc.nocontext` validation, 17.9K) | **transfer set, unread** until the detector's last gate: another source, another question style, both classes expected | 17.9K (validation, no context) | `answer.aliases` and `normalized_aliases` | Apache-2.0 for code and data (the source README: "The Apache 2.0 License applies to both the code and the data"); the HF card says "unknown" | `question_source` |

**Post-cutoff (stale information), staged after the three above:** FreshQA (`freshllms/freshqa`, Apache-2.0 on the repository; updated
weekly, the latest dated version April 21, 2026; the question count and the column format were not on the page: read at download).
Two things are open and are measured, not assumed: (a) the 4B's knowledge cutoff is not documented anywhere in this repository; it is
read from the model's own card or release notes when available, otherwise estimated from control's first pass by the questions'
effective year; (b) a question counts as "after the cutoff" only by FreshQA's own fields (fact type, effective date), never by a
hand pick. FreshQA needs a corpus newer than its answers (section 3.1).

### 1.2 The split, fixed before reading (as the draft's)

- Ids: `popqa-<id>`, `simpleqa-<row index>`, `triviaqa-<question_id>`, `freshqa-<id>`.
- Development half: `sha256(id)[0]` in `0-7`; final half `8-f`, counted by id only and kept for the confirmation of retrieval's paired run (R3) and of the detector's operating point on a set nobody tuned on.
- Inside the development half, by question: **tune** when `sha256("hesitate-1201:" + id)[0]` is in `0-7`, **check** otherwise.
- TriviaQA is drawn but not run until gate G6; no field of it is read before.
- The rows of a run are drawn from the development half by a seeded sample stratified by family (PopQA: `prop` x `s_pop` quartile;
  SimpleQA: topic), the seed written in the rows file before the run.

### 1.3 How the label is read from the gold

Three outcomes per answer, never pooled: **right**, **wrong**, **declined or hedged** (the model says it does not know, or leaves
several values without choosing).

- The rule: a new suite `kqa` in `select_rows.right`: the reply after `</think>` (`answer_check.reply_of`), normalised (case, articles,
  punctuation, whitespace; the SQuAD normalisation, fixed before any row is read); right when a normalised gold alias occurs in the
  normalised final line **on word boundaries** (PopQA's alias lists hold short forms such as `pol`, which a substring match would find
  inside other words); a reply that names two different candidate values is `hedged`. No set-specific alias is added after reading.
- The API reader (`tools/igc/answer_check.py`, on this PC only) on every answer: its `same` / `different` / `hedged`; a `different`
  with an empty `value` is a decline. Report the rule's score, the reader's and the corrected one; read every row where they differ.
- **The moment** (fixed now, before any text is read): the token span where the committed value is first written in the thinking,
  and its span in the answer. The string searched for: for a right answer, the gold alias the rule matched; for a wrong answer, the
  reader's `value` (the value the reply settles on), normalised the same way. Positions come from the stored token ids, not from
  re-tokenizing. A value that cannot be found in the thinking (the model wrote it only in the answer, or in another form) keeps only
  its answer span, and the count of such answers is reported per set; declined answers have no value span. Each other candidate
  value the thinking writes is a further moment when it can be matched (to a gold alias: confident; to the reader's value of a wrong
  answer: guess); unmatched candidates are counted, not labelled. A hedge or re-check line (`tir4b.RECHECK_WORDS`,
  `candidate_check._HEDGE_LINE`, both fixed before this item) is a turn moment, labelled as in the draft.

### 1.4 The control run (PC layer)

Build label: **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 5060 Ti (GPU 1). Arm: the bed 4 control (`PILOT_RECORD_ONLY`,
observe only) **less `--exact-score`** (the exact scorer of boxed answers; what it records on a reply with no box is unchecked, so it
is left out rather than guessed). Server environment: `MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K=64` (the largest the
shim takes; the top-64 mass stands in for a watch of the hedge words until G0's watch item exists). `cand` is expected to record
**nothing** (no plan in this arm); it is on so the parity check (1.5) covers both signals; its count is reported (expected 0).

Speed, measured: RTX 5060 Ti 124 tok/s total at `-np 4`, 144 at 6, 154 at 8 (`docs/benchmarks.md`, 2026-11-11, `np_sweep.sh`);
`pc_firstpass.sh` runs `-np 13` (12 in flight), which has no measured point. The signals' cost measured so far is **at k = 4 only**
(1.9 ms a token, 7 %, 40.6 B a token, one answer in flight, L4); at k = 64 the cost in time and bytes is **unmeasured** and is
measured by the parity run (1.5) on this card. Tokens per answer on knowledge questions: **unmeasured**. So the run is sized in two
steps:

- **Probe (stage P):** 24 questions (12 PopQA, 12 SimpleQA) x 1 seed, development half, tune side; 12 in flight. Not sized in
  minutes before it runs (no measured length); it is stopped if it passes 30 minutes and read as it stands. It gives tokens per
  answer (mean, median, p90; the mean sets a run's length) and the share right, wrong and declined.
- **First pass (stage F):** sized from P and the parity run by `minutes = answers x mean tokens / (R x 60)`, R = the tok/s the parity
  run and P measure with k = 64 on this card (154 at np 8 without signals is the ceiling). Proposed size: **PopQA 200 questions +
  SimpleQA 100 questions, 2 seeds = 600 answers**. As an illustration only, at 154 tok/s: 1,500 tokens an answer is about 97
  minutes; 3,000 about 195. If P's mean passes 3,000, F is cut to stay under about 4 hours and the cut is stated.
- **In chunks:** `signals.jsonl` is written only when tir4b ends and the run's signals stay in memory until then (section 0), so F
  runs as chunks of about 60 answers, each its own rows file and output folder; a chunk lost loses only its own signals. The memory
  a chunk holds at k = 64 is read from the parity run's bytes per token before F (a chunk is resized if it would hold more than
  about 1 GB).
- Why these sizes (a cost argument written before reading): a precision read on n flagged moments has a 95 % half-width of at most
  1.96 x sqrt(0.25 / n); 30 distinct questions per class keeps it under 0.18. The pass is therefore read **per set**, not per family:
  PopQA's 200 questions give about 100 on tune, enough for 30 per class if each class holds at least 30 % of them; families
  (`prop` x `s_pop` quartile, about 1-2 tune questions a cell) are reported as counts only, never as a precision. SimpleQA's 100
  give about 50 on tune: there it is read for guesses and declines (its role); its confident class is expected to be too small for a
  precision and is reported as a count.

### 1.5 The S14 parity this needs first (PC build)

Never run on this machine with the signals on. What exists: the Colab runner `scripts/colab/run_concurrent.py` passes
`MIP_CHANNEL_SIGNALS` / `MIP_CHANNEL_TOKPROB_K` to a server it starts (a Colab pilot runner, not the PC launcher); `scripts/pc/preflight.py`
step c2 checks the signals end to end against the fake server with **synthetic** values; `pc_firstpass.sh` passes no signals. None
compares signals off against on with the real model on the PC. Three checks:

1. Stock against patched with the channel off: `scripts/pc/gate1_parity.py` (3 questions x 400 tokens, greedy and T 0.6 seed 1). It
   points at the old build path `C:/AI/llama.cpp/build-w4a8-mip` (no signals); it is rerun with `C:/AI/llama.cpp-mip2/build-w4a8-mip`
   (a path change or an argument in the script: a G0 item).
2. Signals off, shim side: `signal_bench.py parity` passed 7 of 7 on the CPU harness (record of 2026-11-25).
3. **Signals off against signals on, live, on the 5060 Ti** (what the L4's stage 1 showed, there at k = 4): the control arm, 1 answer
   in flight (`LIVE=1`), 4 rows (2 PopQA, 2 SimpleQA from the tune side) x 1 seed, run twice: without and with
   `MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K=64`. Pass: token ids identical on 4 of 4 (prompt ids included); the
   first difference named if any. It also measures the cost at k = 64 on this card (seconds for the same tokens, bytes per token in
   `signals.jsonl`). It is `pc_firstpass.sh` run twice with an environment switch (a small change: the launcher passes the two
   variables to the server when set; G0).

### 1.6 The nine-item report, draft (filled with P's numbers before F starts)

1. **How many:** parity: 8 answers = 4 rows x 1 seed x 2 runs. P: 24 answers = 24 rows x 1 seed x 1 arm. F: 600 answers = 300 rows x 2
   seeds x 1 arm, in chunks of about 60.
2. **From which sets:** PopQA (`test`, the only split), SimpleQA (`test`); development half, tune and check by the salted hash; rows
   files `mip-work/search/rows-{parity,probe,f-NN}.jsonl` (outside the repository).
3. **Difficulty:** PopQA stratified by `s_pop` quartile (head to long tail); SimpleQA as its paper states it (adversarial short facts).
4. **Kind:** short factual questions (entity relations, dates, names, numbers); not mathematics; no question is one fixed computation.
5. **Expected minutes:** parity: unmeasured length, stopped at 30 minutes; P: likewise; F: from P's mean and the measured k = 64 rate
   (formula above). Longer if another program uses the 5060 Ti or a few answers run long (with 12 in flight a chunk lasts as long as
   its longest answer).
6. **Cards:** RTX 5060 Ti only (GPU 1); the RTX 4070 SUPER stays the display card.
7. **Engine and build:** llama.cpp 1deefcca3 + the MIP channel patch, sm_89 only, `C:/AI/llama.cpp-mip2/build-w4a8-mip`; GGUF
   `qwen35-4b-nvfp4-axion.gguf`; `-np 13 -c 393216 -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2`
   (as `pc_firstpass.sh` writes in its `setup`); label 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer.
8. **What is tested and why:** no mechanism; the control's own behaviour on knowledge questions with the per-token probabilities
   recorded, to (a) measure the share of questions the 4B lacks, (b) label guess, confident and declined moments, (c) give step (b) of
   the detection its sample. A result means: enough moments of each class on tune per set (G3), or a resize.
9. **Every flag** (each line from tir4b's own help): `--channel` (values reach the model through the token channel: the shim streams
   every token to MIP's service; with no value flag the planner plans nothing, so nothing is steered); `--stream-detect` (under
   `--channel`, the loop detectors also read every token in the service; counted only); `--unified-detect` (with `--stream-detect`, the
   unified detector read-only at every `=` of the thinking; never acts); `--loop-onset` (with `--stream-detect`, the detectors of the
   loop study, count only; never act); `--sandbox-gate` (with `--stream-detect`, records where the Sandbox gate would open; count only,
   never acts; no block is run); `--samples 2 --seed 1` (T 0.6 with the model card's top-p / top-k, two seeds); `--ids` (the
   per-answer id record); `--live 12`; server `MIP_CHANNEL_SIGNALS=tokprob,cand` (record per-token p, entropy and top k; `cand` at
   plan steps only, none here), `MIP_CHANNEL_TOKPROB_K=64`. Full context, no `--max-tokens`. `--exact-score` is left out (above).

## 2. The detector

### 2.1 Its condition

Inside a committed or written candidate value (the moment of 1.3). Silence outside it is not a miss. A second condition, reported
apart: a hedge or re-check line's opening.

### 2.2 Candidate signals (all from the channel, no hidden state)

Fixed before reading; each read at the span's first token and over the span:

- p of the sampled token and h (entropy of the raw softmax) at the span's first token; min p and mean h over the span;
- mass outside the top candidate (1 - p_top1) and the gap p1 - p2 at the first token;
- the number of top-64 candidates that begin a different word, and their mass (how many answers compete);
- an entropy run: mean h over the n tokens before the span, n derived from the line, not fitted (the tokens since the line began);
- agreement across the two seeds (a cross-sample signal: the same question's committed values differ), reported apart because a
  live detector cannot use it in one answer; it is the reference the single-answer signals are compared with;
- after G0: the raw p of the hedge-word ids at each line start (`watch`).

### 2.3 How precision and coverage are measured

- Per signal and **per set**, never pooled across sets; family cells (PopQA `prop` x `s_pop` quartile, SimpleQA topic) as counts and as a stratified base rate only, since a cell holds too few questions for a precision: coverage = guess
  moments flagged / guess moments; precision = flagged moments that are guesses / flagged moments; each beside the **base rate** (the
  share of guesses in that set and family): a detector that only learns "SimpleQA is hard" shows no lift over the base rate inside a
  set, and is rejected.
- Moments are counted with their distinct questions and families; a question's two seeds are never split across tune and check.
- The ranking quality (AUROC) is reported on tune; any operating point is chosen on tune by a stated cost argument (what a false fire
  costs: a retrieval's tokens and the risk of a misleading passage; what a miss costs: a wrong answer), written beside the threshold,
  then read **once** on check, then once on the TriviaQA transfer set (G6). No threshold is changed after check is read.
- Declined answers are their own class: an honest "I do not know" is not a guess, and a detector firing there is measured apart
  (retrieval may help it, but it is a different case).

## 3. The retrieval side, stated before any build

Nothing here is built before the detection gate (G5; ruling (1)).

### 3.1 The source

- **First, a local corpus**, so a test is reproducible and needs no live web: an English Wikipedia dump (CC BY-SA 3.0 / 4.0 and GFDL),
  kept in `WORK`, never in the repository. The HF copy `wikimedia/wikipedia` (card last updated January 2024; its newest dump date is read at download, not verified here) is older than the 4B: fine for PopQA, SimpleQA and
  TriviaQA, too old for FreshQA, which needs a current dump from `dumps.wikimedia.org` (tens of GB; size read before download).
  Index: BM25 over passages (a pure-Python index, or a library: any new dependency is a conversation first, `AGENTS.md`).
- Passages appear in `results/` only as ids and offsets unless the developer agrees to quote them (CC BY-SA attribution).
- **Live web later**, as a separate source and label, after the local result.

### 3.2 What goes into the thinking, and in whose voice

Following the Sandbox's precedent (rule of voice; "Not a hint", 2026-11-26):

- A tool line that states only that a search tool exists and how it is called, in the model's own tool format read from its chat
  template (the form of `PYTHON_TOOL_PLAIN`); it says nothing of when to use it.
- At a detected moment MIP opens the call in the token stream: a bias on, or a force of, the call's opening tokens alone, **no
  sentence**; the model writes the query. The retrieved passage is the **tool's reply**, plain, in the tool-reply form of the same
  template; it is not an intervention in the model's voice and carries no note, no "verified", no instruction.
- A variant where software forms the query (from the question's entity) is a **separate arm**, labelled, never the default.
- **Where the call happens: two forms, an open decision.** The ruling asks for retrieval inside the thinking, but a native tool call in
  the chat template ends the thinking turn. (a) **In the thinking**, as the Sandbox's fence does: a search block opened in the thinking
  (the fence alone, no sentence), the model writes the query inside it, the passage shown after the block, and the thinking goes on;
  (b) **a tool turn** in the template's own form, the passage as the tool's reply, then a new thinking turn. (a) is the ruling's form
  and the default proposed; (b) is measured as its own arm if (a) reads poorly on the 4B.
- Never in the final answer; never a tag marking the tokens; the record says which tokens software put.

### 3.3 Trust

A retrieved passage is **not an exact check**. So: it never closes the thinking, never writes the answer, is never called verified,
and the trust gate's write and close are off for it. Proposed class: **guided by software, sub-label "retrieved"** (an answer whose
value appears in a passage MIP put); open decision for the developer. The touch audit (per `AGENTS.md`, "Every touch"): for each
retrieval, did the passage contain a gold alias (checked independently: the normalised alias match and the reader), did it contain a
competing value, split by answers that finished right and wrong; then whether it was needed (the answer without it was wrong); then
what it did (a paired live run only).

### 3.4 Engine points, model-dependent parts, behaviour without optional signals

- Engine points: (1) tokenizer and chat template (the tool format, the thinking marks); (2) logits before the sampler (`tokprob`,
  the detector's input); (5) the finish reason; out: a bias or force on the call's opening tokens and a continuation from a cut text.
  No new engine hook beyond the channel.
- Model-dependent: the tool-call and tool-reply form and the thinking marks, read from the model's own chat template, never by name.
  The detector's operating point is derived per model from that model's own tune run (a probability scale is the model's).
- Without `tokprob` (an engine that sends no signals): MIP never opens the call; the tool line remains, so the model may call the
  tool itself; nothing else changes.

## 4. The gates, in order

| Gate | What | Pass | What a result means |
|---|---|---|---|
| G0 | code items (none built here): the `kqa` suite's rule with unit tests on hand-written cases; a hedge-word `watch` (optional); `pc_firstpass.sh` passing the two signal variables to the server; `gate1_parity.py` pointed at `llama.cpp-mip2/build-w4a8-mip`; the chunked rows files; the whole unit suite and the preflight on the merged tree | tests pass, preflight stamp | the run can be scored and repeated |
| G1 | parity on the PC build (1.5, checks 1 and 3) | identical tokens 4 of 4, stock vs patched as before; the k = 64 cost and bytes per token recorded | the signals do not change the model on this card; else stop and read the first difference |
| P | the length probe | ends, or is stopped at 30 minutes and read as it stands | sizes F (mean tokens an answer, k = 64 rate) |
| G2 | first pass F + the API reader | finishes; rule and reader read | the share of questions the 4B lacks per set and family: **the reach number** (distinct questions wrong or declined on the development half) that puts retrieval into "Next up" |
| G3 | the label sample | PopQA: at least 30 distinct questions per class (guess, confident) on tune; SimpleQA: at least 30 guess questions on tune (its confident class as a count) | enough for a precision within 0.18; else more rows from the same half, same draw rule |
| G4 | the detector on tune | some signal shows lift over the base rate inside a set and family | there is something to detect; none: the softmax does not tell a guess here, reported as the result of the question, and retrieval waits for another signal |
| G5 | the operating point read once on check | the lift holds on check | the detection is measured; the developer is told and decides on retrieval (ruling (1)) |
| G6 | TriviaQA, read once | the lift holds on another source | the detector is the case's, not PopQA's |
| R1-R3 | retrieval: a corpus and index check (the gold's passage is found for the questions control got wrong); a fork test at stored moments (the answer continued with and without the passage, same seed); a paired live run against control, the pass rule in force (lead >= 2, one-sided sign test p < 0.05, rule and reader), by class | each as stated | the effect of retrieval, per class |

### What waits on the developer

- Network downloads: PopQA, SimpleQA, TriviaQA (`rc.nocontext`, a few MB), later FreshQA and a Wikipedia dump (tens of GB).
- The GPU runs (P, parity, F) on the 5060 Ti, after the nine-item report.
- The API reader's cost on 600+ answers.
- Open decisions: the class of a retrieved answer (3.3); whether a passage may be quoted in `results/` (3.1); a BM25 library or a
  hand-written index (dependency rule); how the 4B's cutoff is fixed for FreshQA (1.1); whether SimpleQA's adversarial collection
  makes it a fair set for "a fact the model lacks" (proposed: yes, reported per set, never pooled).

---

# MIP-Search: ตรวจจับก่อน แล้วค่อยดึงข้อมูล (แผน, 2026-12-01)

นิยามของนักพัฒนา (2026-12-01): **"MIP-Search = แก้ knowledge cutoff, ข้อมูลเก่า และการเดา (hallucination) โดยจับความไม่มั่นใจจาก
softmax ของ candidate แล้วดึงข้อมูลใหม่กลับมาเป็น in-context learning"** คำวินิจฉัยวันเดียวกัน (master plan, "Ruled 2026-12-01 on the
three points"): (1) วัดก่อนว่าจับจังหวะที่โมเดลกำลังจะลังเลหรือเดาได้แม่นแค่ไหน แล้วค่อยแทรกแซงที่จังหวะนั้น; (2) threshold ทุกตัวมาจาก
งานวิจัยนั้นพร้อมที่มา ไม่ตั้งด้วยมือ; ขอบเขต: ความรู้ทั่วไปและคำถามที่ต้องใช้ข้อเท็จจริงที่โมเดลไม่มีมาก่อน คณิตศาสตร์มาทีหลัง

แผนนี้ต่อจาก draft เรื่องการลังเล ([ขั้น 1](2026-12-01-hesitation-detection-draft.md): label, การแบ่ง, signal, การสำรวจของที่มี)
ยังไม่มีอะไรในแผนนี้ถูกสร้างหรือรัน ตัวเลขทุกตัวข้างล่างเป็นค่าที่วัดแล้ว (พร้อม label และที่มา) หรือมีป้าย **ยังไม่ได้วัด**

## 0. อะไรมีแล้ว อะไรยังไม่มี (อ่านเมื่อ 2026-12-01)

| ชิ้นส่วน | สถานะ | ที่มา |
|---|---|---|
| ความน่าจะเป็นรายโทเค็นจาก engine (`tokprob`: p ของโทเค็นที่สุ่มได้, entropy h ของ softmax ดิบ, top k ไม่เกิน 64, id ที่เฝ้าดู) | สร้างแล้วใน shim, บันทึกอย่างเดียว | `third_party/llama.cpp/README.md` "The engine's signals"; `tools/igc/channel_signals.py` |
| `cand` (สิ่งที่ sampler chain ทั้งสายเหลือไว้) | สร้างแล้ว แต่ส่ง **เฉพาะที่ step ของ plan หรือ `dist` ที่รออยู่**: arm ที่ไม่ plan อะไรจะไม่มี `cand` เลย | README เดียวกัน แถว `cand` |
| `watch` (p ดิบของ id ที่เลือกในทุกโทเค็น) | สร้างแล้ว; วันนี้ tir4b ตั้งให้แค่ id ของ fence (`tools/igc/tir4b.py` ราวบรรทัด 3039) | ถ้าจะเฝ้าคำ re-check / hedge ต้องมีงานโค้ดเล็ก ๆ (G0) |
| เปิดกับปิด signal ได้โทเค็นเหมือนกัน | แสดงแล้ว **เฉพาะบน Colab L4** (session 2026-11-26, stage 1: เหมือนกัน 2 จาก 2 คำตอบ, 1 คำตอบพร้อมกัน; signal กินเวลา 1.9 ms ต่อโทเค็น, 40.6 B ต่อโทเค็นใน `signals.jsonl`) | `results/token-channel/session2-l4-2026-11-25.txt` (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4) |
| ปิด signal: shim ที่ patch แล้วเท่ากับ patch ก่อนหน้า | CPU harness, เหมือนกัน 7 จาก 7 กรณี | `scripts/pc/signal_bench.py parity` |
| arm แบบดูอย่างเดียว (channel เปิด ไม่ steer ค่าใด) | มีแล้ว: planner จะ plan ก็ต่อเมื่อมี flag ค่า (`mip_planner.Planner.at_start` และ `on_trigger` ตรวจ `question_line`, `inline_calc`, `approx_put`, `relation_put`, `letter_count`, `steer_close`); control ของ bed 4 คือ `smoke_l4.PILOT_RECORD_ONLY` = `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score` | `scripts/pc/pc_firstpass.sh`, `scripts/colab/smoke_l4.py` |
| build บน PC ที่มี signal | `C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe` (worktree `llama.cpp-mip2`, 1deefcca3 + patch ที่ merge แล้ว; อ่าน `MIP_CHANNEL_TOKPROB_K` ใน `common/mip-channel.cpp`) ส่วน `C:/AI/llama.cpp/build-w4a8-mip` ตัวเก่า (shim ของ 2026-11-15, 2d47c1bb9) ไม่มี signal (ไม่มี `TOKPROB` ใน `common/mip-channel.cpp` ของมัน, ตรวจ 2026-12-01); `scripts/pc/gate1_parity.py` ยังชี้ไปที่ตัวเก่า | บันทึก path ของเครื่องนี้; `pc_firstpass.sh` |
| ตัวให้คะแนนสำหรับ gold ที่เป็นข้อความ | **สร้างแล้ว 2026-12-01**: suite `kqa` ใน `tools/igc/suite_score.py` (กฎของ 1.3; `select_rows.right` ส่งไปที่มัน); แถวของขั้น F สร้างด้วย `scripts/pc/search_rows.py` (id และจำนวน: `results/modules-1201/search-rows.json`) | `tools/igc/suite_score.py` |
| API reader กับ gold ที่เป็นข้อความ | ใช้ได้ตามที่เขียนอยู่ (`same` / `different` / `hedged`, "in any wording") | `tools/igc/answer_check.py` `RULES` |
| `signals.jsonl` ถูกเขียนเมื่อไร | **เฉพาะตอน tir4b จบ** จากสิ่งที่ service ถือไว้ในหน่วยความจำสำหรับทุกคำตอบของรัน (`tools/igc/tir4b.py` ราวบรรทัด 3497); รันที่ถูกตัดก่อนจบจะไม่เหลือ signal (stage 2 ของ L4 เสียความน่าจะเป็นไปแบบนี้) | first pass จึงรันเป็นก้อน (1.4) |
| จำนวนโทเค็นต่อคำตอบของคำถามความรู้ บนโมเดลนี้ | **ยังไม่ได้วัด**: เครื่องนี้ไม่มีคำตอบของชุดคำถามความรู้เก็บไว้เลย | ค้นใน `mip-work` ตามชื่อ, 2026-12-01 |

## 1. ขั้น 2: test bed ด้านความรู้

### 1.1 ชุดข้อมูล

เลือกเพราะมีข้อเท็จจริงหางยาวที่คาดว่า 4B ไม่รู้ และมี gold ที่กฎอ่านได้ licence และขนาดตามที่พบเมื่อ 2026-12-01 (การ์ด Hugging Face
และ repository ต้นทาง อ่านอย่างเดียว ไม่ได้ดาวน์โหลด) ไม่เปิดดูแถวก่อนแบ่ง

| ชุด | บทบาท | ขนาด | Gold | Licence (ตามที่พบ) | Family |
|---|---|---|---|---|---|
| **PopQA** (Mallen et al. 2023; `akariasai/PopQA`) | ชุดหลัก: มีทั้งสอง class **อยู่ในชุดเดียว** detector จึงเรียนรู้ "ชุด" แทน "จังหวะ" ไม่ได้ | 14.3K คำถาม, split เดียว (`test`), 2.2 MB | `possible_answers`: list JSON ของ alias (object ใน Wikidata + alias) | MIT ที่ repository ต้นทาง (`AlexTMallen/adaptive-retrieval`); การ์ด HF ไม่มีป้าย licence | `prop` (relation ของ Wikidata; ในเปเปอร์มี 16 แบบ ยังไม่ได้นับที่นี่: นับตอนดาวน์โหลด); แบ่งชั้นตาม `s_pop` (ยอดเข้าชมหน้า Wikipedia ต่อเดือนของ subject) |
| **SimpleQA** (OpenAI 2024; `basicv8vc/SimpleQA`, สำเนาของ `openai/simple-evals`) | ชุดยาก: ข้อเท็จจริงสั้นที่เก็บมาแบบตั้งใจให้โมเดลแรงตอบผิด (ตามที่เปเปอร์บอก; ไม่ได้อ่านซ้ำที่นี่) คาดว่าคำตอบส่วนใหญ่ของ 4B จะเป็นการเดาหรือปฏิเสธ | 4.3K คำถาม, `test`, 1.1 MB | `answer`: string เดียว (วันที่ ชื่อ ตัวเลข เขียนอิสระ) | MIT ตามการ์ด HF (ไฟล์ licence ของ repository simple-evals ไม่ได้อ่านที่นี่) | หัวข้อใน `metadata` |
| **TriviaQA** (Joshi et al. 2017; `mandarjoshi/trivia_qa`, `rc.nocontext` validation, 17.9K) | **ชุด transfer, ไม่อ่าน** จนถึง gate สุดท้ายของ detector: แหล่งอื่น สไตล์คำถามอื่น คาดว่ามีทั้งสอง class | 17.9K (validation, ไม่มี context) | `answer.aliases` และ `normalized_aliases` | Apache-2.0 ทั้งโค้ดและข้อมูล (README ต้นทาง: "The Apache 2.0 License applies to both the code and the data"); การ์ด HF เขียนว่า "unknown" | `question_source` |

**หลัง cutoff (ข้อมูลเก่า) ทำหลังสามชุดข้างบน:** FreshQA (`freshllms/freshqa`, Apache-2.0 ที่ repository; อัปเดตรายสัปดาห์ ฉบับล่าสุด
ที่ระบุวันคือ 21 เมษายน 2026; จำนวนคำถามและรูปแบบคอลัมน์ไม่มีในหน้านั้น: อ่านตอนดาวน์โหลด) มีสองเรื่องที่ยังเปิดอยู่และต้องวัด ไม่ใช่สมมติ:
(a) knowledge cutoff ของ 4B ไม่มีบันทึกไว้ที่ไหนใน repository นี้; อ่านจากการ์ดหรือ release note ของโมเดลถ้ามี ไม่อย่างนั้นประมาณจาก first
pass ของ control ตามปีที่มีผลของคำถาม; (b) คำถามจะนับว่า "หลัง cutoff" ได้ก็ด้วย field ของ FreshQA เอง (ประเภทข้อเท็จจริง วันที่มีผล)
ไม่ใช่เลือกด้วยมือ FreshQA ต้องใช้ corpus ที่ใหม่กว่าคำตอบของมัน (หัวข้อ 3.1)

### 1.2 การแบ่ง ตั้งไว้ก่อนอ่าน (เหมือนใน draft)

- Id: `popqa-<id>`, `simpleqa-<เลขแถว>`, `triviaqa-<question_id>`, `freshqa-<id>`
- ครึ่ง development: `sha256(id)[0]` อยู่ใน `0-7`; ครึ่ง final `8-f` นับได้แค่ id และเก็บไว้ยืนยันรันจับคู่ของการดึงข้อมูล (R3) และจุดทำงานของ detector บนชุดที่ไม่มีใคร tune
- ในครึ่ง development แบ่งตามคำถาม: **tune** เมื่อ `sha256("hesitate-1201:" + id)[0]` อยู่ใน `0-7`, นอกนั้น **check**
- TriviaQA ดึงมาแต่ไม่รันจนถึง gate G6; ไม่อ่าน field ใดของมันก่อนหน้านั้น
- แถวของแต่ละรันสุ่มจากครึ่ง development แบบมี seed แบ่งชั้นตาม family (PopQA: `prop` x ควอร์ไทล์ของ `s_pop`; SimpleQA: หัวข้อ)
  เขียน seed ลงไฟล์แถวก่อนรัน

### 1.3 อ่าน label จาก gold อย่างไร

ผลต่อคำตอบมีสามแบบ ไม่รวมกันเด็ดขาด: **ถูก**, **ผิด**, **ปฏิเสธหรือ hedge** (โมเดลบอกว่าไม่รู้ หรือทิ้งไว้หลายค่าไม่เลือก)

- กฎ: suite ใหม่ `kqa` ใน `select_rows.right`: คำตอบหลัง `</think>` (`answer_check.reply_of`) ทำ normalise (ตัวพิมพ์, article,
  เครื่องหมายวรรคตอน, ช่องว่าง; normalisation แบบ SQuAD กำหนดก่อนอ่านแถวใด); ถูกเมื่อ alias ของ gold ที่ normalise แล้วปรากฏในบรรทัดสุดท้าย
  ที่ normalise แล้ว **ตรงขอบคำ** (list alias ของ PopQA มีรูปย่ออย่าง `pol` ซึ่งถ้าจับแบบ substring จะไปเจอในคำอื่น); คำตอบที่เอ่ยสองค่าที่ต่างกัน
  เป็น `hedged`; ไม่เพิ่ม alias เฉพาะชุดหลังจากอ่าน
- API reader (`tools/igc/answer_check.py`, บนเครื่องนี้เท่านั้น) กับทุกคำตอบ: `same` / `different` / `hedged`; `different` ที่ `value`
  ว่างคือการปฏิเสธ รายงานคะแนนของกฎ ของ reader และคะแนนที่แก้แล้ว; อ่านทุกแถวที่สองฝั่งไม่ตรงกัน
- **จังหวะ** (กำหนดตอนนี้ ก่อนอ่านข้อความใด): ช่วงโทเค็นที่ค่าที่ commit ถูกเขียนครั้งแรกในการคิด และช่วงของมันในคำตอบ string ที่ใช้ค้น: คำตอบถูก
  ใช้ alias ของ gold ที่กฎจับได้; คำตอบผิดใช้ `value` ของ reader (ค่าที่คำตอบยึด) normalise แบบเดียวกัน ตำแหน่งมาจาก token id ที่เก็บไว้
  ไม่ใช่ tokenize ใหม่ ค่าที่หาในการคิดไม่เจอ (โมเดลเขียนแค่ในคำตอบ หรือเขียนอีกรูป) เก็บแค่ช่วงในคำตอบ และรายงานจำนวนคำตอบแบบนี้ต่อชุด;
  คำตอบที่ปฏิเสธไม่มีช่วงค่า ค่า candidate อื่นที่การคิดเขียนเป็นอีกจังหวะเมื่อจับคู่ได้ (กับ alias ของ gold: มั่นใจ; กับ value ของ reader
  ในคำตอบผิด: เดา); candidate ที่จับคู่ไม่ได้นับไว้ ไม่ติด label บรรทัด hedge หรือ re-check (`tir4b.RECHECK_WORDS`,
  `candidate_check._HEDGE_LINE` ทั้งสองกำหนดไว้ก่อน item นี้) เป็นจังหวะเลี้ยว ติด label ตาม draft

### 1.4 รัน control (PC layer)

Build label: **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**, RTX 5060 Ti (GPU 1) Arm: control ของ bed 4 (`PILOT_RECORD_ONLY`, ดูอย่างเดียว)
**ตัด `--exact-score` ออก** (exact scorer ของคำตอบในกล่อง; บนคำตอบที่ไม่มีกล่องมันบันทึกอะไรยังไม่ได้ตรวจ จึงตัดออกแทนการเดา) environment
ของ server: `MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K=64` (ค่าสูงสุดที่ shim รับ; มวลของ top-64 ใช้แทนการเฝ้าคำ hedge ไปก่อน
จนกว่างาน watch ใน G0 จะมี) คาดว่า `cand` จะ **ไม่บันทึกอะไรเลย** (arm นี้ไม่มี plan); เปิดไว้เพื่อให้ parity (1.5) ครอบคลุมทั้งสอง signal;
รายงานจำนวนของมัน (คาดว่า 0)

ความเร็วที่วัดแล้ว: RTX 5060 Ti รวม 124 tok/s ที่ `-np 4`, 144 ที่ 6, 154 ที่ 8 (`docs/benchmarks.md`, 2026-11-11, `np_sweep.sh`);
`pc_firstpass.sh` รัน `-np 13` (พร้อมกัน 12) ซึ่งไม่มีจุดที่วัดไว้ ค่าใช้จ่ายของ signal ที่วัดได้ถึงตอนนี้เป็น **ที่ k = 4 เท่านั้น** (1.9 ms ต่อ
โทเค็น, 7 %, 40.6 B ต่อโทเค็น, 1 คำตอบพร้อมกัน, L4); ที่ k = 64 ค่าใช้จ่ายทั้งเวลาและ byte **ยังไม่ได้วัด** และจะวัดด้วยรัน parity (1.5)
บนการ์ดนี้ โทเค็นต่อคำตอบของคำถามความรู้: **ยังไม่ได้วัด** จึงกำหนดขนาดรันสองขั้น:

- **Probe (stage P):** 24 คำถาม (PopQA 12, SimpleQA 12) x 1 seed, ครึ่ง development ฝั่ง tune; พร้อมกัน 12 ไม่กำหนดเป็นนาทีก่อนรัน (ไม่มีความยาว
  ที่วัดไว้); ถ้าเกิน 30 นาทีให้หยุดและอ่านเท่าที่ได้ ได้โทเค็นต่อคำตอบ (mean, median, p90; mean เป็นตัวกำหนดความยาวรัน) และสัดส่วนถูก ผิด ปฏิเสธ
- **First pass (stage F):** กำหนดขนาดจาก P และรัน parity ด้วย `นาที = จำนวนคำตอบ x mean โทเค็น / (R x 60)`, R = tok/s ที่ parity และ P วัดได้
  ที่ k = 64 บนการ์ดนี้ (154 ที่ np 8 แบบไม่มี signal คือเพดาน) ขนาดที่เสนอ: **PopQA 200 คำถาม + SimpleQA 100 คำถาม, 2 seed = 600 คำตอบ**
  เป็นตัวอย่างเท่านั้น ที่ 154 tok/s: 1,500 โทเค็นต่อคำตอบราว 97 นาที; 3,000 ราว 195 ถ้า mean ของ P เกิน 3,000 จะตัด F ให้อยู่ใต้ราว 4 ชั่วโมง
  และบอกว่าตัดเท่าไร
- **รันเป็นก้อน:** `signals.jsonl` ถูกเขียนตอน tir4b จบเท่านั้น และ signal ของรันค้างในหน่วยความจำจนถึงตอนนั้น (หัวข้อ 0) F จึงรันเป็นก้อนละ
  ราว 60 คำตอบ แต่ละก้อนมีไฟล์แถวและโฟลเดอร์ผลของตัวเอง ก้อนที่หายเสียแค่ signal ของตัวเอง หน่วยความจำที่ก้อนหนึ่งถือที่ k = 64 อ่านจาก byte ต่อ
  โทเค็นของรัน parity ก่อน F (ปรับขนาดก้อนถ้าจะเกินราว 1 GB)
- ทำไมขนาดนี้ (เหตุผลเรื่องต้นทุน เขียนก่อนอ่าน): precision ที่อ่านจาก n จังหวะที่ถูก flag มีครึ่งความกว้าง 95 % ไม่เกิน
  1.96 x sqrt(0.25 / n); 30 คำถามไม่ซ้ำต่อ class ทำให้ไม่เกิน 0.18 ผลจึงอ่าน **ต่อชุด** ไม่ใช่ต่อ family: PopQA 200 คำถามให้ราว 100 บน tune
  พอสำหรับ 30 ต่อ class ถ้าแต่ละ class มีอย่างน้อย 30 %; family (`prop` x ควอร์ไทล์ `s_pop`, ราว 1-2 คำถาม tune ต่อช่อง) รายงานเป็นจำนวนเท่านั้น
  ไม่เคยเป็น precision SimpleQA 100 ให้ราว 50 บน tune: อ่านเรื่องการเดาและการปฏิเสธ (บทบาทของมัน); คาดว่า class มั่นใจจะเล็กเกินจะได้ precision
  และรายงานเป็นจำนวน

### 1.5 S14 parity ที่ต้องผ่านก่อน (build บน PC)

ยังไม่เคยรันบนเครื่องนี้แบบเปิด signal ที่มีอยู่: runner ของ Colab `scripts/colab/run_concurrent.py` ส่ง `MIP_CHANNEL_SIGNALS` /
`MIP_CHANNEL_TOKPROB_K` ให้ server ที่มันเปิด (runner ของ pilot บน Colab ไม่ใช่ launcher ของ PC); `scripts/pc/preflight.py` ขั้น c2 ตรวจ signal
ตั้งแต่ต้นจนจบกับ fake server ด้วยค่า **สังเคราะห์**; `pc_firstpass.sh` ไม่ส่ง signal ไม่มีตัวไหนเทียบปิดกับเปิด signal ด้วยโมเดลจริงบน PC
มีสามข้อ:

1. Stock กับ patched โดยปิด channel: `scripts/pc/gate1_parity.py` (3 คำถาม x 400 โทเค็น, greedy และ T 0.6 seed 1) script ชี้ไปที่ path build เก่า
   `C:/AI/llama.cpp/build-w4a8-mip` (ไม่มี signal); รันใหม่ด้วย `C:/AI/llama.cpp-mip2/build-w4a8-mip` (แก้ path หรือเพิ่ม argument: งานของ G0)
2. ปิด signal ฝั่ง shim: `signal_bench.py parity` ผ่าน 7 จาก 7 บน CPU harness (บันทึกของ 2026-11-25)
3. **ปิดกับเปิด signal แบบ live บน 5060 Ti** (สิ่งที่ stage 1 ของ L4 แสดง ที่นั่นใช้ k = 4): arm control, 1 คำตอบพร้อมกัน (`LIVE=1`), 4 แถว
   (PopQA 2, SimpleQA 2 จากฝั่ง tune) x 1 seed, รันสองรอบ: ไม่มีและมี `MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K=64` ผ่านเมื่อ
   token id เหมือนกัน 4 จาก 4 (รวม prompt id); ถ้าต่างให้ระบุจุดต่างแรก ได้วัดค่าใช้จ่ายที่ k = 64 บนการ์ดนี้ด้วย (วินาทีต่อโทเค็นชุดเดียวกัน,
   byte ต่อโทเค็นใน `signals.jsonl`) คือ `pc_firstpass.sh` สองรอบโดยสลับ environment (แก้เล็กน้อย: launcher ส่งสองตัวแปรนี้ให้ server เมื่อตั้งไว้; G0)

### 1.6 ร่างรายงานเก้าข้อ (เติมตัวเลขจาก P ก่อนเริ่ม F)

1. **จำนวน:** parity: 8 คำตอบ = 4 แถว x 1 seed x 2 รอบ P: 24 คำตอบ = 24 แถว x 1 seed x 1 arm F: 600 คำตอบ = 300 แถว x 2 seed x 1 arm
   เป็นก้อนละราว 60
2. **จากชุดไหน:** PopQA (`test`, split เดียว), SimpleQA (`test`); ครึ่ง development, tune และ check ตาม hash ที่ใส่ salt; ไฟล์แถว
   `mip-work/search/rows-{parity,probe,f-NN}.jsonl` (นอก repository)
3. **ความยาก:** PopQA แบ่งชั้นตามควอร์ไทล์ของ `s_pop` (จากหัวถึงหางยาว); SimpleQA ตามที่เปเปอร์ของมันบอก (ข้อเท็จจริงสั้นแบบ adversarial)
4. **ประเภท:** คำถามข้อเท็จจริงสั้น (ความสัมพันธ์ของ entity, วันที่, ชื่อ, ตัวเลข); ไม่ใช่คณิตศาสตร์; ไม่มีคำถามใดเป็นการคำนวณตายตัวข้อเดียว
5. **เวลาที่คาด:** parity: ความยาวยังไม่ได้วัด หยุดที่ 30 นาที; P: เช่นกัน; F: จาก mean ของ P และอัตราที่ k = 64 ที่วัดได้ (สูตรข้างบน) นานขึ้นถ้ามี
   โปรแกรมอื่นใช้ 5060 Ti หรือมีบางคำตอบยาว (พร้อมกัน 12 ก้อนหนึ่งยาวเท่าคำตอบที่ยาวที่สุด)
6. **การ์ด:** RTX 5060 Ti เท่านั้น (GPU 1); RTX 4070 SUPER เป็นการ์ดจอต่อไป
7. **Engine และ build:** llama.cpp 1deefcca3 + patch MIP channel, sm_89 เท่านั้น, `C:/AI/llama.cpp-mip2/build-w4a8-mip`; GGUF
   `qwen35-4b-nvfp4-axion.gguf`; `-np 13 -c 393216 -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2`
   (ตามที่ `pc_firstpass.sh` เขียนลง `setup`); label 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer
8. **ทดสอบอะไร ทำไม:** ไม่มีกลไก; พฤติกรรมของ control เองกับคำถามความรู้ พร้อมบันทึกความน่าจะเป็นรายโทเค็น เพื่อ (a) วัดสัดส่วนคำถามที่ 4B
   ไม่รู้, (b) ติด label จังหวะเดา มั่นใจ และปฏิเสธ, (c) ให้ขั้น (b) ของการตรวจจับมีตัวอย่าง ผลจะหมายถึง: มีจังหวะแต่ละ class พอบน tune ต่อชุด (G3)
   หรือต้องปรับขนาด
9. **ทุก flag** (แต่ละบรรทัดจาก help ของ tir4b เอง): `--channel` (ค่าไปถึงโมเดลผ่าน token channel: shim ส่งทุกโทเค็นไป service ของ MIP; ไม่มี
   flag ค่า planner จึงไม่ plan อะไร ไม่มีอะไรถูก steer); `--stream-detect` (ภายใต้ `--channel` detector ของ loop อ่านทุกโทเค็นใน service ด้วย;
   นับอย่างเดียว); `--unified-detect` (กับ `--stream-detect` unified detector อ่านอย่างเดียวที่ทุก `=` ของการคิด; ไม่ทำอะไร); `--loop-onset`
   (กับ `--stream-detect` detector ของการศึกษา loop นับอย่างเดียว; ไม่ทำอะไร); `--sandbox-gate` (กับ `--stream-detect` บันทึกว่า gate ของ Sandbox
   จะเปิดที่ไหน; นับอย่างเดียว ไม่ทำอะไร; ไม่รัน block ใด); `--samples 2 --seed 1` (T 0.6 กับ top-p / top-k ตามการ์ดโมเดล, สอง seed); `--ids`
   (บันทึก id ต่อคำตอบ); `--live 12`; server `MIP_CHANNEL_SIGNALS=tokprob,cand` (บันทึก p, entropy และ top k รายโทเค็น; `cand` เฉพาะ step ของ plan
   ซึ่งที่นี่ไม่มี), `MIP_CHANNEL_TOKPROB_K=64` context เต็ม ไม่มี `--max-tokens` ตัด `--exact-score` ออก (ข้างบน)

## 2. Detector

### 2.1 เงื่อนไขของมัน

อยู่ภายในค่าที่ commit หรือค่า candidate ที่เขียน (จังหวะใน 1.3) การเงียบนอกเงื่อนไขไม่ใช่การพลาด เงื่อนไขที่สองรายงานแยก: จุดเปิดบรรทัด hedge
หรือ re-check

### 2.2 Signal ที่เป็นตัวเลือก (มาจาก channel ทั้งหมด ไม่มี hidden state)

กำหนดก่อนอ่าน; อ่านที่โทเค็นแรกของช่วงและตลอดช่วง:

- p ของโทเค็นที่สุ่มได้และ h (entropy ของ softmax ดิบ) ที่โทเค็นแรกของช่วง; p ต่ำสุดและ h เฉลี่ยตลอดช่วง
- มวลนอก candidate อันดับหนึ่ง (1 - p_top1) และช่อง p1 - p2 ที่โทเค็นแรก
- จำนวน candidate ใน top-64 ที่ขึ้นต้นคำอื่น และมวลของมัน (มีคำตอบแข่งกันกี่ตัว)
- ช่วง entropy: h เฉลี่ยของ n โทเค็นก่อนช่วง, n ได้จากบรรทัด ไม่ fit (โทเค็นตั้งแต่บรรทัดเริ่ม)
- ความตรงกันข้ามสอง seed (signal ข้ามตัวอย่าง: คำถามเดียวกันแต่ค่าที่ commit ต่างกัน) รายงานแยก เพราะ detector ที่ทำงานสดใช้มันในคำตอบเดียวไม่ได้;
  เป็นตัวอ้างอิงให้ signal แบบคำตอบเดียวเทียบ
- หลัง G0: p ดิบของ id คำ hedge ที่ต้นแต่ละบรรทัด (`watch`)

### 2.3 วัด precision และ coverage อย่างไร

- ต่อ signal และ **ต่อชุด** ไม่รวมข้ามชุด; ช่อง family (PopQA `prop` x ควอร์ไทล์ `s_pop`, SimpleQA หัวข้อ) เป็นจำนวนและ base rate แบบแบ่งชั้นเท่านั้น เพราะช่องหนึ่งมีคำถามน้อยเกินจะได้ precision: coverage = จังหวะเดาที่ถูก flag / จังหวะเดา;
  precision = จังหวะที่ถูก flag ที่เป็นการเดา / จังหวะที่ถูก flag; วางคู่กับ **base rate** (สัดส่วนการเดาในชุดและ family นั้น): detector ที่
  เรียนรู้แค่ว่า "SimpleQA ยาก" จะไม่มี lift เหนือ base rate ภายในชุด และถูกปัด
- นับจังหวะพร้อมคำถามที่ไม่ซ้ำและ family; สอง seed ของคำถามเดียวกันไม่ถูกแยกข้าม tune และ check
- คุณภาพการจัดอันดับ (AUROC) รายงานบน tune; จุดทำงานใดเลือกบน tune ด้วยเหตุผลเรื่องต้นทุนที่บอกไว้ (flag ผิดเสียอะไร: โทเค็นของการดึงข้อมูล
  และความเสี่ยงที่ passage จะชี้ผิด; พลาดเสียอะไร: คำตอบผิด) เขียนข้าง threshold แล้วอ่าน **ครั้งเดียว** บน check แล้วครั้งเดียวบนชุด transfer
  TriviaQA (G6) ไม่เปลี่ยน threshold หลังอ่าน check
- คำตอบที่ปฏิเสธเป็น class ของตัวเอง: "ไม่รู้" อย่างซื่อตรงไม่ใช่การเดา และ detector ที่ยิงตรงนั้นวัดแยก (การดึงข้อมูลอาจช่วยได้ แต่เป็นอีกกรณีหนึ่ง)

## 3. ฝั่งการดึงข้อมูล บอกไว้ก่อนสร้างอะไร

ไม่มีอะไรตรงนี้ถูกสร้างก่อน gate ของการตรวจจับ (G5; คำวินิจฉัย (1))

### 3.1 แหล่งข้อมูล

- **เริ่มด้วย corpus ในเครื่อง** เพื่อให้ทดสอบซ้ำได้และไม่ต้องใช้เว็บสด: dump ของ Wikipedia ภาษาอังกฤษ (CC BY-SA 3.0 / 4.0 และ GFDL) เก็บใน
  `WORK` ไม่ใส่ใน repository สำเนาบน HF `wikimedia/wikipedia` (การ์ดอัปเดตล่าสุดมกราคม 2024; วันที่ของ dump ล่าสุดอ่านตอนดาวน์โหลด ยังไม่ได้ตรวจที่นี่) เก่ากว่า 4B: ใช้ได้กับ PopQA, SimpleQA และ TriviaQA แต่เก่าเกินไป
  สำหรับ FreshQA ซึ่งต้องใช้ dump ปัจจุบันจาก `dumps.wikimedia.org` (หลายสิบ GB; อ่านขนาดก่อนดาวน์โหลด) Index: BM25 บน passage (index แบบ Python
  ล้วน หรือ library: dependency ใหม่ต้องคุยกันก่อน, `AGENTS.md`)
- Passage ปรากฏใน `results/` เป็นแค่ id และ offset เว้นแต่นักพัฒนาตกลงให้ยกข้อความ (ต้องให้เครดิตตาม CC BY-SA)
- **เว็บสดทีหลัง** เป็นแหล่งและ label แยก หลังได้ผลจากในเครื่องแล้ว

### 3.2 อะไรเข้าไปในการคิด และในเสียงของใคร

ตามแบบอย่างของ Sandbox (กฎเรื่องเสียง; "Not a hint", 2026-11-26):

- บรรทัด tool ที่บอกแค่ว่ามี tool ค้นหาและเรียกอย่างไร ในรูปแบบ tool ของโมเดลเองที่อ่านจาก chat template (แบบเดียวกับ `PYTHON_TOOL_PLAIN`);
  ไม่บอกว่าควรใช้เมื่อไร
- ที่จังหวะที่ตรวจจับได้ MIP เปิดการเรียกใน token stream: bias หรือ force เฉพาะโทเค็นเปิดการเรียก **ไม่มีประโยค**; โมเดลเขียน query เอง
  passage ที่ได้เป็น **คำตอบของ tool** แบบเรียบ ๆ ในรูปแบบ tool reply ของ template เดียวกัน; ไม่ใช่การแทรกแซงในเสียงของโมเดล ไม่มีหมายเหตุ ไม่มี
  "verified" ไม่มีคำสั่ง
- แบบที่ software สร้าง query เอง (จาก entity ในคำถาม) เป็น **arm แยก** ติดป้าย ไม่ใช่ค่าเริ่มต้น
- **การเรียกเกิดที่ไหน: สองแบบ เป็นเรื่องที่ต้องตัดสิน** คำวินิจฉัยต้องการดึงข้อมูลภายในการคิด แต่ tool call แบบ native ใน chat template จะจบเทิร์น
  การคิด (a) **ในการคิด** แบบที่ fence ของ Sandbox ทำ: เปิด block ค้นหาในการคิด (fence อย่างเดียว ไม่มีประโยค) โมเดลเขียน query ข้างใน passage
  แสดงหลัง block แล้วคิดต่อ; (b) **เทิร์นของ tool** ในรูปแบบของ template เอง passage เป็นคำตอบของ tool แล้วเริ่มเทิร์นคิดใหม่ (a) ตรงกับคำวินิจฉัย
  และเป็นค่าเริ่มต้นที่เสนอ; (b) วัดเป็น arm ของตัวเองถ้า (a) อ่านได้ไม่ดีบน 4B
- ไม่ใส่ในคำตอบสุดท้ายเด็ดขาด; ไม่มี tag กำกับโทเค็น; บันทึกเป็นตัวบอกว่า software ใส่โทเค็นไหน

### 3.3 ความน่าเชื่อถือ

Passage ที่ดึงมา **ไม่ใช่การตรวจแบบ exact** ดังนั้น: ไม่ปิดการคิด ไม่เขียนคำตอบ ไม่ถูกเรียกว่า verified และการเขียนกับการปิดของ trust gate ปิดไว้
สำหรับมัน Class ที่เสนอ: **guided by software, label ย่อย "retrieved"** (คำตอบที่ค่าของมันปรากฏใน passage ที่ MIP ใส่) เป็นเรื่องที่นักพัฒนาต้อง
ตัดสิน การตรวจทุก touch (ตาม `AGENTS.md`, "Every touch"): ทุกครั้งที่ดึงข้อมูล passage มี alias ของ gold ไหม (ตรวจอิสระ: การจับคู่ alias ที่
normalise แล้วและ reader) มีค่าที่แข่งกันไหม แยกตามคำตอบที่จบถูกและผิด; แล้วจำเป็นไหม (คำตอบที่ไม่มีมันผิด); แล้วมันทำอะไร (รันจับคู่แบบ live
เท่านั้น)

### 3.4 จุดของ engine, ส่วนที่ขึ้นกับโมเดล, พฤติกรรมเมื่อไม่มี signal เสริม

- จุดของ engine: (1) tokenizer และ chat template (รูปแบบ tool, เครื่องหมายการคิด); (2) logits ก่อน sampler (`tokprob`, อินพุตของ detector);
  (5) finish reason; ขาออก: bias หรือ force บนโทเค็นเปิดการเรียก และการต่อจากข้อความที่ตัด ไม่มี hook ใหม่ใน engine นอกจาก channel
- ขึ้นกับโมเดล: รูปแบบ tool call และ tool reply และเครื่องหมายการคิด อ่านจาก chat template ของโมเดลเอง ไม่ใช่ตามชื่อ จุดทำงานของ detector ได้จาก
  รัน tune ของโมเดลนั้นเอง (สเกลความน่าจะเป็นเป็นของแต่ละโมเดล)
- ไม่มี `tokprob` (engine ไม่ส่ง signal): MIP ไม่เปิดการเรียกเลย; บรรทัด tool ยังอยู่ โมเดลจึงเรียก tool เองได้; นอกนั้นไม่มีอะไรเปลี่ยน

## 4. Gate ตามลำดับ

| Gate | อะไร | ผ่านเมื่อ | ผลหมายถึงอะไร |
|---|---|---|---|
| G0 | งานโค้ด (ไม่ได้สร้างที่นี่): กฎของ suite `kqa` พร้อม unit test บนกรณีที่เขียนด้วยมือ; `watch` คำ hedge (ทางเลือก); `pc_firstpass.sh` ส่งสองตัวแปร signal ให้ server; ชี้ `gate1_parity.py` ไปที่ `llama.cpp-mip2/build-w4a8-mip`; ไฟล์แถวแบบเป็นก้อน; unit suite ทั้งหมดและ preflight บน tree ที่ merge แล้ว | test ผ่าน, ได้ preflight stamp | รันได้รับคะแนนและทำซ้ำได้ |
| G1 | parity บน build ของ PC (1.5 ข้อ 1 และ 3) | โทเค็นเหมือนกัน 4 จาก 4, stock กับ patched เหมือนเดิม; บันทึกค่าใช้จ่ายและ byte ต่อโทเค็นที่ k = 64 | signal ไม่เปลี่ยนโมเดลบนการ์ดนี้; ไม่อย่างนั้นหยุดและอ่านจุดต่างแรก |
| P | probe ความยาว | จบ หรือหยุดที่ 30 นาทีแล้วอ่านเท่าที่ได้ | กำหนดขนาด F (mean โทเค็นต่อคำตอบ, อัตราที่ k = 64) |
| G2 | first pass F + API reader | จบ; อ่านทั้งกฎและ reader แล้ว | สัดส่วนคำถามที่ 4B ไม่รู้ต่อชุดต่อ family: **ตัวเลข reach** (คำถามไม่ซ้ำที่ผิดหรือปฏิเสธในครึ่ง development) ที่จะดันการดึงข้อมูลเข้า "Next up" |
| G3 | ตัวอย่างที่มี label | PopQA: อย่างน้อย 30 คำถามไม่ซ้ำต่อ class (เดา, มั่นใจ) บน tune; SimpleQA: อย่างน้อย 30 คำถามเดาบน tune (class มั่นใจเป็นจำนวน) | พอให้ precision อยู่ในช่วง 0.18; ไม่อย่างนั้นเพิ่มแถวจากครึ่งเดิมด้วยกฎการสุ่มเดิม |
| G4 | detector บน tune | มี signal ที่ให้ lift เหนือ base rate ภายในชุดและ family | มีของให้ตรวจจับ; ไม่มีเลย: softmax บอกการเดาตรงนี้ไม่ได้ รายงานเป็นผลของคำถามนี้ และการดึงข้อมูลรอ signal อื่น |
| G5 | อ่านจุดทำงานครั้งเดียวบน check | lift ยังอยู่บน check | วัดการตรวจจับได้แล้ว; แจ้งนักพัฒนาและนักพัฒนาตัดสินเรื่องการดึงข้อมูล (คำวินิจฉัย (1)) |
| G6 | TriviaQA อ่านครั้งเดียว | lift ยังอยู่บนแหล่งอื่น | detector เป็นของกรณีนั้น ไม่ใช่ของ PopQA |
| R1-R3 | การดึงข้อมูล: ตรวจ corpus และ index (หา passage ของ gold เจอสำหรับคำถามที่ control ตอบผิด); fork test ที่จังหวะที่เก็บไว้ (ต่อคำตอบโดยมีและไม่มี passage, seed เดียวกัน); รันจับคู่ live กับ control ตามกฎการผ่านที่ใช้อยู่ (นำ >= 2, sign test ด้านเดียว p < 0.05, ทั้งกฎและ reader) แยกตาม class | ตามที่บอกในแต่ละข้อ | ผลของการดึงข้อมูล แยกตาม class |

### สิ่งที่รอนักพัฒนา

- ดาวน์โหลดผ่านเครือข่าย: PopQA, SimpleQA, TriviaQA (`rc.nocontext`, ไม่กี่ MB) แล้วค่อย FreshQA และ dump ของ Wikipedia (หลายสิบ GB)
- รัน GPU (P, parity, F) บน 5060 Ti หลังรายงานเก้าข้อ
- ค่าใช้จ่ายของ API reader สำหรับ 600+ คำตอบ
- เรื่องที่ต้องตัดสิน: class ของคำตอบที่ได้จากการดึงข้อมูล (3.3); ยกข้อความ passage ลงใน `results/` ได้ไหม (3.1); ใช้ library BM25 หรือเขียน index เอง
  (กฎเรื่อง dependency); กำหนด cutoff ของ 4B สำหรับ FreshQA อย่างไร (1.1); การเก็บแบบ adversarial ของ SimpleQA ทำให้มันเป็นชุดที่ยุติธรรมสำหรับ
  "ข้อเท็จจริงที่โมเดลไม่มี" หรือไม่ (เสนอ: ใช่ รายงานแยกต่อชุด ไม่รวมกัน)
