# Head-to-head baselines from outside work: three specs, written from the papers (draft, 2026-12-01)

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#baseline-เทียบตรงจากงานภายนอก-สามตัว-เขียนจากตัวงานเอง-ร่าง-2026-12-01)).

**Status.** A draft, no code, no run. It is the "gate before any run" of the master plan's backlog item "head-to-head baselines from
outside work" (rule written from the paper, opened and read; constants with their source), for three baselines. Nothing here changes
a MIP rule: each is a labelled comparison arm beside `stack` and control, on the same rows, seeds and card, read by the pass and stop
rules (`AGENTS.md`, "The direction of testing that the 2026-11-26 rulings opened"). Every paper was opened in full as arXiv HTML
(DEER v3, NoWait v2, SimpleTIR v2), not through a summary; a number below is the paper's own table, quoted with its section.

**Verified by whom.** I read the three papers' text and tables and `tools/igc/mip_channel.py`, `tir4b.py` (flags, `stop_words`,
`vllm_refusal`), `third_party/llama.cpp/README.md`. I ran a small script (no model, no GPU) that counts tokens of
`C:\Users\xenod\mip-work\q4b-hf\tokenizer.json`. Nothing was run on an engine. Where the paper states nothing, the line says
**not stated**; I did not fill it.

## What the channel can do (read from `tools/igc/mip_channel.py`, `third_party/llama.cpp/README.md`)

| Operation | What exists | Used by these baselines |
|---|---|---|
| tokens in | `tok` per accepted token; `ask` after a trigger token (seq >= 1) and at the first sample (seq 0) | DEER's trigger (alternative to a stop string) |
| probabilities | `probs: k` gives `dist` (top k, softmax over the raw logits); `tokprob` signal gives per token `p`, `h` (entropy), `top`, `w` (watched ids); the shim's table marks `tokprob` as built | DEER's confidence |
| force / raise | a plan's DAG: `mode` force or raise; `dag_bias` > 0 turns the DAG into a boost | none |
| ban | `after_ban` (one step after a value); `bias` per step (finite; a `-inf` stays `-inf`; cleared at `</think>`) | none (a standing ban is the request's `logit_bias`, below) |
| back | in the protocol, **refused**: no shim declares it, and on the hybrid Qwen3.5-4B the recurrent memory cannot drop a suffix (README, S5) | none; the driver's path is end the request, cut, resume |
| request level | `tir4b` posts `/completion` with `stop` strings (`stop_words`), `cache_prompt`, `return_tokens`, and `logit_bias=[[id, v], ...]` (`r.bias()`) | NoWait's ban, DEER's stop at "Wait" and its side request |

So none of the three is a channel plan. DEER and NoWait are driver and request-level behaviour (a stop string, a side request, a
standing `logit_bias`); the channel's part is the probabilities and the record. The TIR baseline is the Sandbox path (`--execute`).

---

## 1. DEER: Dynamic Early Exit in Reasoning (arXiv 2504.15895)

Yang, Si, Duan, Zhu, Zhu, Li, Chen, Lin, Wang. "Dynamic Early Exit in Reasoning Models", submitted 22 Apr 2025; v3 28 Sep 2025 (the
version read; the plan links v2). Training-free.

### The rule as the paper states it

- **Trigger (§3.1, §3.2, §4.3).** An "action transition point" (ATP) in the thinking. Main variant DEER(W): the word "Wait" ("we employ
  'Wait' as the early-exit monitoring signal", §4.3). Ablations: "Alternatively" (DEER(A)), and an entropy monitor (DEER(Ent)): steps
  are delimited by `\n\n`, the entropy of the first token after a step is computed, and a position with entropy above 0.672 is an
  exit point (§3.2, §4.1). §3.2 recommends the linguistic marker for English models.
- **Action, Algorithm 1 (App. D).** Generate until the generated unit `y` is in the ATP set. Then form `x + I` (the thinking so far
  plus the answer inducer `I`; the transition token itself is replaced by `I`, §1) and let the model generate a trial answer `A`.
  Compute the confidence `C` of `A` (below). If `C > lambda`: append `</think>` and the model writes its conclusion ("DEER stops further
  reasoning actions and proceeds to deliver the conclusion", §3.2). Otherwise the trial is revoked and thinking goes on.
- **Confidence (§3.2, Eq. 4).** For each token of the trial answer the maximum predicted probability, `max_a p(a_t)` with
  `p = softmax(M(P, T, I, a_<t))`; the answer's confidence is the **geometric mean** `C = (prod_i max p)^(1/n)`. (The prose calls it a
  "mean score across all tokens"; the equation and App. K say geometric; the arithmetic variant DEER-AM lost accuracy at the same
  0.95, Table 7. I spec the equation.)
- **DEER-PRo (§3.2, Eq. 5).** N inducing prompts at an exit point; `C_cali = C_avg - alpha * C_MAD` (mean absolute deviation).

### Two places where the paper disagrees with itself or is silent

1. **The revoked branch.** Algorithm 1 as printed attaches the `else` (`x <- x + y`) to the `if y in P`, so for `y in P` with
   `C <= lambda` nothing is appended; the text says "the model reverts to the previous transition point to generate the next
   thoughts" and the Introduction says the trial is "revoked" and the model "continues reasoning along the original path". If "Wait"
   were dropped, a greedy model would write it again. **I spec the text:** on `C <= lambda` the transition token is kept and thinking
   goes on from there. Both readings are recorded; a run follows the first.
2. **Not stated:** the trial answer's length or stop rule (how many tokens are read, whether it stops at the closing brace of
   `\boxed{}`), its token cap, what is done when the trial has no `\boxed`, whether lower-case and leading-space variants of "Wait"
   count as `y in P`. Each is fixed below before any data, with its reason.

### Constants (paper's value, section)

| Constant | Value | Where |
|---|---|---|
| lambda (exit threshold) | 0.95; robust over 0.8-0.97 on Qwen3 (Tab. 4); all 11 models use 0.95 | §4.1, §4.3 |
| entropy threshold (DEER(Ent) only) | 0.672 ("80/20 principle", Wang et al. 2025b) | §4.1 |
| N, alpha (DEER-PRo only) | 4, 1 | §4.1 |
| answer inducer I | `\n\n Final Answer\n\boxed` (the spaces as printed) | App. C |
| DEER-PRo extra inducers | `\n\n Final Answer\n\n Based on the analysis above, the answer is \boxed`; `\n\n Final Answer\n\n The correct final answer is \boxed`; `\n\n Based on the previous thinking, I believe I already know the answer.\n Final Answer\n \boxed` | App. C |
| prompt | "Please reason step by step, and put your final answer within \boxed{}." | App. C |
| decoding of the main results | greedy, one sample; max length 16,384 | App. C |
| rounds | AMC23, AIME24, AIME25: 4 sampling rounds averaged (§4.1); App. K error bars: 4 runs (GSM8K, MATH, GPQA), 8 (AMC, AIME) | §4.1, App. K |
| sampled run | Qwen3-8B/14B/32B with T 0.6, top_p 0.95, max_len 32,768: shown only as Fig. 8, no numbers in the text | App. K |
| engine | vLLM for the reported results; HuggingFace also implemented | §4.1 |

### Maps onto the channel and the driver

- **Stop at the transition.** `stop=["Wait"]` on the `/completion` request (the driver's `stop_words` path): llama-server returns the
  text before the stop string, so `y` is known and held out of the text, exactly Algorithm 1's `y`. Alternative: the channel's `tok`
  stream names the token id; the stop string is simpler and needs no `ask`.
- **The trial answer is a separate request on its own slot**, not a plan: prompt = `prompt + out + I`, temperature 0, `cache_prompt`,
  `n_predict` = the cap fixed below, and per-token top probabilities. `back` cannot be used (refused; recurrent memory). The raw softmax of
  Eq. 4 is the channel's `p` (softmax over the raw logits, before the sampler); the request-level equivalent is llama-server's
  `n_probs` with pre-sampling probabilities (the field's exact semantics to be checked when it is built).
- **Exit** = the driver appends `</think>` and posts again (the loop-close path); the model writes the conclusion. `--steer-close`
  (raise-only offer, off) is the weaker cousin, not the same act.
- **Cost, to be measured and not assumed.** Each trial is an extra prefill of `I` plus the answer; Qwen3.5-4B is hybrid (Gated DeltaNet),
  and the README says a recurrent memory cannot drop a suffix, so whether the main request then reuses the cache or re-reads the
  prefix is unknown. A speed probe comes first (master plan rule 1c); `-np` must count the side requests.

### Fixed before any data (each with its source)

Trial answer: read tokens until the closing brace that matches the `\boxed{` (from the notation, no number), cap `n_predict` = 32 (a cost
argument: an answer in a box on these sets is a few tokens; a trial that reaches the cap counts as `C = 0`, no exit); a trial with no
`\boxed` is `C = 0`. "Wait": the four ids of the 4B vocabulary whose text is `Wait` or `wait` with or without a leading space (3655, 11158,
13428, 13784 in `q4b-hf/tokenizer.json`), as a stop string `Wait` and `wait`. All other constants are the paper's. These four items are
**mine, not the paper's**, and are written down here so they are not tuned afterwards.

### What depends on the model, and how to read it

The transition word(s) (read from the model's own control thinking: which first words open a `\n\n` chunk; for Qwen3.5-4B the vocabulary
holds the four ids above), `</think>` (tir4b `think_close_id` reads it from the chat template), the answer box (`\boxed`, from the
prompt's own convention). Without the optional `tokprob` signal the confidence comes from the side request's own probabilities, so
nothing else is needed.

### Where it conflicts with AGENTS.md

1. **It closes the thinking on the model's own confidence, not on an exact check.** The ruling "a verified candidate may close the
   thinking" needs software's exact check against the question; a trial answer's probability is not that. So DEER is **outside the
   General Style**, a labelled comparison arm only. Its class: the model's own conclusion after the close; every exit is a counted touch.
2. **It acts at a re-check word.** The General Style "steers only what its computers make, never the model's reasoning (no pressure on
   re-check words)"; ending thinking at "Wait" is pressure on the re-check. Another reason for the comparison arm.
3. **The same act as a measured failure.** `--question-close` (close after a computed value) turned 3 right answers wrong in 20 pairs and is
   off; DEER's close is licensed by a weaker signal. "Never lower the model's ability" decides: an arm that turns more right answers wrong
   than it fixes is stopped (stop rule). NVFP4 W4A8 loops more than bf16, and the paper's models are bf16 or similar; a gain does not carry.
4. **Decoding.** The paper's main numbers are greedy with a 16,384 cap; the repo is sampled (T 0.6, two or more seeds) with full context and
   no `--max-tokens`. The paper's only sampled run is a figure. The arm uses the repo's decoding for the main stream; the trial answer is
   greedy.
5. **Text in a side request.** The inducer `I` is software's words, but it lives only in the side request and never enters the answer's
   text; the record must show every side request, its `C` and its decision. Not a hint in the rule-of-voice sense, but it is reported.
6. **Engine and label.** A new driver step (new code, later). Label of any result: build, engine, machine, as in `docs/INDEX.md`.

### The paper's numbers (Table 1 and App. K; greedy; vLLM; max 16,384)

n: GSM8K 1,319 questions, MATH-500 500, AMC23 40, AIME24 30, GPQA-Diamond 198 (App. E). AMC/AIME averaged over 4 rounds. Acc in %, Tok
average generated tokens, CR = DEER tokens / vanilla tokens.

| Model (paper's label) | Method | GSM8K | MATH-500 | AMC23 | AIME24 | GPQA-D |
|---|---|---|---|---|---|---|
| DeepSeek-R1-Distill-Qwen-7B | Vanilla | 89.6, 1,484 | 87.4, 3,858 | 78.8, 6,792 | 41.7, 13,765 | 23.7, 10,247 |
| | DEER | 90.6, 917 (61.8%) | 89.8, 2,143 (55.5%) | 85.0, 4,451 (65.5%) | 49.2, 9,839 (71.5%) | 31.3, 5,469 (53.4%) |
| Qwen3-14B | Vanilla | 95.1, 2,047 | 93.8, 4,508 | 95.0, 7,139 | 70.0, 10,859 | 60.1, 7,339 |
| | DEER | 95.3, 840 (41.0%) | 94.0, 3,074 (68.2%) | 95.0, 4,763 (66.7%) | 76.7, 7,619 (70.2%) | 57.6, 2,898 (39.5%) |
| Qwen3-4B (App. K, Table 2) | Vanilla | 94.1, 2,175 | 92.2, 4,767 | 87.5, 7,443 | 63.3, 11,916 | 46.5, 9,294 |
| | DEER | 94.5, 1,250 (57.5%) | 92.6, 3,214 (67.4%) | 87.5, 4,906 (65.9%) | 63.3, 9,327 (78.3%) | 47.5, 3,275 (35.2%) |

Abstract: 10 benchmarks, 11 models, length cut 19.1% to 80.1%, accuracy +0.3 to +5.0 points. The paper's own QwQ-32B vanilla MATH-500 cell
(93.8, 4,508) is identical to Qwen3-14B's in Table 1 as printed; I quote it as printed and did not use it. Llama-3.1-Nemotron-Nano-8B
exits early on 55% of answers against 80-85% for the Qwen/R1 models (App. K): confidence-based exit depends on the model's calibration, a
direct concern for a 4-bit 4B.

---

## 2. NoWait (arXiv 2506.08343)

Wang, Feng, Chen, Chu, Krishna, Zhou. "Wait, We Don't Need to 'Wait'! Removing Thinking Tokens Improves Reasoning Efficiency", submitted
10 Jun 2025; v2 18 Jun 2025 (the version read; the plan links v1). Training-free, inference-time.

### The rule as the paper states it (§3.1)

1. **Keyword list K.** Run QwQ-32B 32 times on AIME 2025, split the thinking by `\n\n`, and take "the 15 most frequent monolingual words"
   that open a chunk. **The text says 15; the table printed beside it lists 17:** wait, alternatively, hmm, but, however, alternative,
   another, check, double-check, oh, maybe, verify, other, again, now, ah, any. I record both and spec the printed table, with the
   count discrepancy kept in the record.
2. **Token-level list K_alpha.** For the target model, every vocabulary token whose text **contains any keyword as a substring** (variants
   such as " wait", "Wait", " Wait", ".wait", "WAIT"), then "we further manually filter keywords that are not reasonable (i.e., 'Ohio'
   for 'oh')". Which are filtered, and by whom, is **not stated**. Case folding is implied by the variant list, not stated.
3. **Suppression.** "a logit processor ... for any keyword v in K_alpha its corresponding logit is set to a large negative value." The
   value is **not stated**. Applied "during the inference"; whether it applies after `</think>` is **not stated**.

### Constants

| Constant | Value | Where |
|---|---|---|
| keywords | 15 per text, 17 in the table | §3.1 |
| source of K | 32 runs of QwQ-32B on AIME 2025, `\n\n` delimiters | §3.1 |
| match rule | substring of the token's text | §3.1 |
| manual filter | exists; contents not stated | §3.1 |
| ban magnitude | "a large negative value", no number | §3.1 |
| token budget | 32,768 per instance; a run that reaches it counts as wrong, length 32,768 | §3.2 |
| runs | 5 independent runs per benchmark | §3.2 |
| chat template | not used for open-ended problems, except Qwen3 (used) | §3.2 |
| temperature, top-p, top-k | **not stated** | |

### What it does on this model's vocabulary (my count, `q4b-hf/tokenizer.json`, 248,044 tokens, 247,100 decodable)

Applying the substring rule literally to the 17 words gives **1,586 tokens** (1,305 if case-sensitive on the lower-case words). The words
differ a great deal: "ah" alone matches 675 tokens (` Bahasa`, ` ahead`, `Bah`), "but" 262 (` button`), "oh" 167, "any" 165 (` company`,
` many`), "check" 91, "now" 90 (` know`, ` known`, ` knowing`), "other" 48 (` mother`, ` brother`). ` know`, ` many`, ` known`, ` ahead`,
` company` are in the set; ` therefore`, ` so`, ` then`, ` because`, ` number` are not. Banning ` know` and ` many` is not what the
paper means by "re-check words", and the manual filter is where it would be undone: it is the one free parameter that decides the arm.
The set (1,586) is also above `tir4b.BIAS_MAX` = 1,024, the vLLM limit; on llama-server there is no such cap known, so the arm is a
llama.cpp arm (`vllm_refusal` stays as it is). For comparison, the whole-word variants alone (token text equal to a keyword, any case,
with or without a leading space) are 88 tokens.

### Maps onto the channel and the driver

- A standing ban is **the request's `logit_bias`** (`tir4b` already sends `logit_bias=[[id, v], ...]` through `r.bias()`); llama-server
  also takes `false` for minus infinity. It is not a channel plan: the channel's `bias` is per step from a plan's first sample and
  cleared at `</think>`, built for a value's tokens, not a 1,500-token standing ban. No `ask`, no force, no raise.
- Phase: the driver knows the phase of each request (thinking or answer), so the ban can be on in the thinking and off after
  `</think>`. The paper does not say; AGENTS.md steers nothing after `</think>`. **Spec: thinking only**, recorded as the one deviation.

### Fixed before any data

The list: derive K for the 4B the paper's way (the model's own control thinking, `\n\n` chunks, the most frequent chunk-opening words),
on rows fixed before reading and not on a set the arm is measured on; and a second variant with the paper's printed 17 words. The
filter: **whole-word tokens only** (token text, stripped of a leading space or punctuation, equal to a keyword, any case: 88 tokens
for the 17 words), stated as the reading that removes the `Ohio` kind of case for every word at once; the literal substring set (1,586)
as a labelled variant, because it is what the paper's rule says. Magnitude: `false` (minus infinity) for the ban, because "a large negative
value" has no number to copy. These are mine, not the paper's.

### What depends on the model

K_alpha is read from the model's tokenizer (the vocabulary), K from its own thinking, never written by model name; the printed 17 words
are QwQ-32B's. The channel is not involved, so the arm works on any engine that takes a logit bias.

### Where it conflicts with AGENTS.md

1. **It presses on the re-check words.** The General Style "never presses on re-check words", and a hint-style pressure was shown to
   change re-check behaviour (` (exact)` +22-24 points of re-checks). NoWait is the opposite pressure. **A comparison arm only**, in no
   General Style arm and no profile.
2. **It acts on the model's reasoning and on no computed value** (not a fixed computation, not an exact check): outside "software together
   with reasoning of a human kind", which needs an exact computation or check.
3. **"Never lower the model's ability".** §4.3 of the paper itself: the distilled Qwen3-4B/8B/14B degrade much more than the RL-trained
   Qwen3-32B, "surpassing a 5-percentage-point drop on AIME 2024 and dramatically exceeding 12 percentage points on more challenging AIME
   2025". Qwen3.5-4B is in that size class; a result of this kind on our rows is the expected finding, stated before the run.
4. **Decoding and cap.** 32,768 tokens and unstated sampling against full context and T 0.6; the repo's decoding is used.
5. Not a hint (no text inserted), not an outside sentence; no voice rule issue.

### The paper's numbers (§3.3, Table 1 and App. E Table 6; 5 runs; max 32,768; AMC23 40 questions, AIME 30 each)

| Model | Set | Original acc, len | NoWait acc, len |
|---|---|---|---|
| QwQ-32B | AMC23 / AIME24 / AIME25 | 91.25, 7,542 / 73.33, 14,142 / 66.67, 15,240 | 95.50, 5,267 (-30%) / 71.33, 11,907 (-16%) / 68.00, 10,548 (-31%) |
| Qwen3-32B | AMC23 / AIME24 / AIME25 | 97.50, 6,424 / 81.33, 12,720 / 66.67, 14,987 | 96.67, 5,560 (-13%) / 83.33, 10,732 (-16%) / 64.44, 12,930 (-14%) |
| Qwen3-4B (Table 6) | AMC23 / AIME24 / AIME25 / GPQA-D | 93.75, 8,125 / 70.00, 13,488 / 70.00, 18,086 / 53.54, 5,965 | 95.50, 4,523 / 65.33, 10,358 / 56.67, 12,213 / 76.26, 3,178 |

The Qwen3-4B GPQA-D NoWait cell (76.26 against 53.54, +22.7 points) is printed as such and is out of line with the other rows; I quote it as
printed and read nothing from it. Abstract: ten benchmarks, five R1-style model families, length -27% to -51%.

---

## 3. A Python tool-integrated-reasoning baseline

### The pick, and why

**SimpleTIR (arXiv 2509.02479) is not training-free**: its method is a trajectory filter inside RL training (GRPO, "void turn"
filtering). What a training-free arm can take from it is its **inference protocol and prompt, applied to an untrained model**, and the
paper itself reports that untrained row: `Qwen2.5-7B-TIR`, TIR check, Zero-RL slash ("untrained"), Table 1. Chosen over a PoT/PAL
prompt because (a) the protocol is exactly written (prompt, stop rule, result prefix, answer channel), (b) the paper gives its untrained
numbers, an anchor no other option gives me; PoT (arXiv 2211.12588) and PAL are single-shot with no execution feedback, and I did not
open them. **Not stated** by the paper: how the `-TIR` untrained rows were produced (prompt, turn cap, template), and the turn cap at
evaluation (5 then 10 is the *training* schedule; not borrowed).

### The rule as the paper states it (§3.3 "practices", App. C.1 Table 6(b))

- **Prompt (Table 6(b)), verbatim in substance:** "Solve the following problem step by step. You now have the ability to selectively write
  executable Python code to enhance your reasoning process. The Python code will be executed by an external sandbox, and the output
  (after 'Code execution result: ') is returned to aid your reasoning and help you arrive at the final answer. The Python code should be
  complete scripts, including necessary imports." Code format: each snippet wrapped between triple backticks, `print()` for
  intermediate results. Answer format: `final_answer()` in the code, or the last part `\boxed{...}`. Then "User Question:".
- **Loop (§3.3):** no chat template (a base model); tool output is prepended with "Code Execution Result:"; every generated code block is
  preceded by a `final_answer` function so a simple task can end in one turn; "we strictly stop LLM generation after a complete code block
  is formed and always append the true, external tool feedback before the next turn begins". A **void turn** is one with neither a complete
  code block nor a final answer (a diagnostic here; the paper uses it to mask training).
- Execution by Sandbox Fusion (training); timeout **not stated**.

| Constant | Value | Where |
|---|---|---|
| max response length | 16,384 initially, 24K later (training) | §4.1, App. C.2 |
| max turns | 5 initially, 10 later (training); at evaluation **not stated** | §4.1 |
| temperature | 1 (training and evaluation) | §4.1 |
| evaluation | average@32 | §4.1 |
| code timeout | not stated | |

### Maps onto the repo

The path exists: `--execute` runs a block when the fence closes, `--sandbox-available fence` puts "A Python 3 sandbox is available. A block
written as ```python ... ``` is run when the block is closed, and what it prints is shown after it." in the system turn (not a hint: it says only
that the tool exists and how it is called), `--native-tool` offers Qwen3.5's own tool format. The baseline adds what those arms do not:
the paper's instruction sentence and `Code execution result:` convention. So the new arm = `--execute` + the paper's prompt as the system
text, the block stop and the result append that `tir4b` already does, and a `final_answer` shortcut if kept. **The nearest arm that is
not a hint is `--sandbox-available fence --execute`; the paper's arm is a labelled comparison beyond it.** No channel operation is used
except the record.

### What depends on the model

The chat template and the tool format (read from the model's template: the Qwen3.5 tool format is `--native-tool`'s); the paper ran a base
model with no template, so a template-using thinking model is a **different setting from the paper's**, said in the label. The fence
convention itself (triple backtick) is model-independent.

### Where it conflicts with AGENTS.md

1. **Model-written code runs on the VM or in `--box` only**, never bare CPython on the PC; `--box` is "the developer's call" per kind of use,
   so an approval is needed before any run on the PC. The reader (`answer_check.py`) stays on the PC only.
2. **The prompt is a hint.** "You now have the ability to selectively write executable Python code to enhance your reasoning" is advice
   on when to use the tool, and a guiding system line is a hint under rule 3c: **a comparison arm only**, and session 3 re-tests hints once
   before the flags are cut. Its text must be listed with the other fixed strings and tested against the rule of voice, as a
   labelled outside sentence.
3. **The answer is "guided by software" when it came from a run of the model's own program** (class rule); `final_answer()` written in code
   is the model's program's value, the same class.
4. **Decoding:** T 1, 5 to 10 turns, 16K to 24K against full context and T 0.6; the repo's decoding is used and the turn cap fixed before
   data (see below).

### Fixed before any data

Max turns and the code timeout (not stated by the paper): decided with the Sandbox's own constants in `tir4b` (to be read there before
the run, each with its source beside it); `final_answer` shortcut on or off is a flag of the arm, listed in the nine-item report.

### The paper's numbers (Table 1; average@32, temperature 1; sets as the table's columns)

| Model | TIR | Trained | AIME24 | AIME25 | MATH500 | Olympiad | AMC23 | HMMT25 |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5-7B (base, no TIR) | no | untrained | 3.2 | 1.1 | 51.9 | 15.4 | 21.7 | 0.0 |
| **Qwen2.5-7B-TIR (base, untrained)** | yes | untrained | 1.7 | 0.6 | 18.0 | 6.2 | 10.8 | 1.9 |
| SimpleTIR-7B | yes | Zero RL | 50.5 | 30.9 | 88.4 | 54.8 | 79.1 | 29.7 |
| Qwen2.5-32B (base, no TIR) | no | untrained | 4.2 | 1.6 | 43.1 | 17.8 | 28.0 | 0.2 |
| **Qwen2.5-32B-TIR (base, untrained)** | yes | untrained | 7.1 | 5.0 | 37.0 | 16.9 | 20.0 | 5.2 |
| SimpleTIR-32B | yes | Zero RL | 59.9 | 49.2 | 92.9 | 63.7 | 91.6 | 34.6 |

**The untrained TIR row scores below the same model without TIR** on MATH500 (18.0 against 51.9 at 7B; 37.0 against 43.1 at 32B). The
paper's abstract also says "from a text-only baseline of 22.1" for AIME24, a number I could not find in Table 1. Set sizes (n) are not
stated in the text I read; the standard sets are MATH-500 500, AIME 30, AMC23 40.

---

## The related-work rows added to the master plan, checked

All IDs resolve to a real arXiv page; title, year and claim:

| arXiv | Title (as on the page), date | The plan's summary | Verdict |
|---|---|---|---|
| 2504.15895 | Dynamic Early Exit in Reasoning Models, 22 Apr 2025 (v3 28 Sep 2025) | an early exit on confidence | holds. The plan links v2; v3 is current. The backlog bullet says "token probabilities only": **wrong**, DEER needs a trial-answer pass at each transition |
| 2506.08343 | Wait, We Don't Need to "Wait"! Removing Thinking Tokens Improves Reasoning Efficiency, 10 Jun 2025 (v2 18 Jun 2025) | "a global ban on 'Wait'" | **understated**: it bans a keyword list (15 in the text, 17 in the table), 1,586 tokens on the 4B vocabulary under the literal rule. The plan links v1; v2 is current |
| 2509.02479 | SimpleTIR: End-to-End Reinforcement Learning for Multi-Turn Tool-Integrated Reasoning, 2 Sep 2025 | "RL-trained tool use and its 'tool ignored' failure" | RL-trained, yes, so **not training-free** (the backlog bullet's Python TIR needs the untrained row, above). Its failure is the *void turn* from low-probability tokens; "Tool Ignored" is ATTC's term, not SimpleTIR's |
| 2604.08281 | When to Trust Tools? Adaptive Tool Trust Calibration For Tool-Integrated Math Reasoning (ATTC), 9 Apr 2026 | "tool ignored" | holds for ATTC: open-source TIR models stick with their own reasoning when it conflicts with a correct tool output ("Tool Ignored"); trust decided by the confidence of the code block; reported gains 4.1% to 7.5% |
| 2607.18100 | Can We Break LLMs Out of Self-Loops? Fine-Grained Reasoning Control with Activation Steering (SOPHIA), 20 Jul 2026 (v2 23 Nov 2026) | activation steering with a second model | holds: the pipeline runs two models, an embedding model (Qwen3-4B-Base) for step features and a steering target (Qwen3-4B-Thinking-2507) whose residual stream is intervened on; training-free. The plan links v1 |
| 2604.18567 | Latent Phase-Shift Rollback: Inference-Time Error Correction via Residual Stream Monitoring and KV-Cache Steering (LPSR), 20 Apr 2026 | residual steering with a KV rollback | holds (MATH-500, 8B: 44.0% against 28.8%). Both readings it needs are cut by the 2026-11-25 ruling on hidden state |
| 2510.19767 | SmartSwitch: Advancing LLM Reasoning by Overcoming Underthinking via Promoting Deeper Thought Exploration, 22 Oct 2025 | a second scoring model | holds (an off-the-shelf process reward model scores the thought before each switch); it also rewinds and **prompts the model to explore the path further**: a hint under rule 3c |
| 2607.23933 | SpecBox: Speculative Sandbox Scheduling for Efficient LLM Agent Serving, 27 Jul 2026 | a sandbox warmed from the stream | holds (keyword matching and streaming embeddings detect an upcoming tool call; P99 latency up to 2.9x lower) |
| 2501.05366 | Search-o1: Agentic Search-Enhanced Large Reasoning Models, 9 Jan 2025 | retrieval inside reasoning | holds |
| 2411.15100 | XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models, 22 Nov 2024 | grammar-constrained decoding | holds |
| 2403.01632 | SynCode: LLM Generation with Grammar Augmentation, 3 Mar 2024 | grammar-constrained decoding | holds |

I read the abstract pages for the last seven and the SOPHIA full text (two-model sentence); I did not read those papers beyond that, so the
plan's "not opened yet" stays true for them, and no number from them is used here.

## For the developer's decision (nothing here is built)

1. DEER: the revoked-branch reading (keep "Wait") and the four "mine" constants (trial stop at the matching brace, cap 32 tokens, `C = 0`
   on no box, the four "Wait" ids) before any run.
2. NoWait: whole-word filter as the default (88 tokens) and the literal substring set (1,586) as a labelled variant; thinking only.
3. TIR: the paper's untrained protocol as a labelled outside-sentence arm beside `--sandbox-available fence --execute`; `--box` approval.
4. The order of cost: a speed probe of DEER's side request on the hybrid model comes first; the other two need no new engine work.

---

<a id="baseline-เทียบตรงจากงานภายนอก-สามตัว-เขียนจากตัวงานเอง-ร่าง-2026-12-01"></a>

# ภาษาไทย: baseline เทียบตรงจากงานภายนอก สามตัว เขียนจากตัวงานเอง (ร่าง 2026-12-01)

**สถานะ.** ร่าง ยังไม่มี code ยังไม่รัน นี่คือ "gate ก่อนรันทุกครั้ง" ของ backlog "baseline เทียบตรงจากงานภายนอก" ในแผนหลัก (เขียนกติกาจากตัวงานที่เปิดอ่านจริง
ค่าคงที่พร้อมที่มา) ของ baseline สามตัว ไม่มีอะไรในนี้เปลี่ยนกติกาของ MIP: ทุกตัวเป็น arm เปรียบเทียบที่ติดป้าย รันข้าง `stack` และ control บนแถว seed และการ์ดเดียวกัน
อ่านด้วยกติกา pass และ stop (`AGENTS.md`, "ทิศทางการทดสอบที่ผลวินิจฉัย 2026-11-26 เปิดไว้") เปิดอ่านทั้งสามงานฉบับเต็มเป็น arXiv HTML
(DEER v3, NoWait v2, SimpleTIR v2) ไม่ผ่านบทสรุป ตัวเลขข้างล่างคือตารางของตัวงานเอง อ้างพร้อมหมวด

**ใครตรวจอะไร.** ผมอ่านข้อความและตารางของสามงาน กับ `tools/igc/mip_channel.py`, `tir4b.py` (flag, `stop_words`, `vllm_refusal`),
`third_party/llama.cpp/README.md` และรัน script เล็ก ๆ (ไม่ใช้ model ไม่ใช้ GPU) นับ token ใน `C:\Users\xenod\mip-work\q4b-hf\tokenizer.json` ไม่ได้รันอะไรบน engine
ที่ตัวงานไม่ได้บอก ผมเขียนว่า **ไม่ได้ระบุ** ไม่เติมเอง

## channel ทำอะไรได้บ้าง (อ่านจาก `mip_channel.py` และ README ของ shim)

| การกระทำ | ที่มีอยู่ | baseline ที่ใช้ |
|---|---|---|
| token เข้า | `tok` ทุก token ที่รับ; `ask` หลัง token trigger (seq >= 1) และที่ sample แรก (seq 0) | trigger ของ DEER (ทางเลือกแทน stop string) |
| ความน่าจะเป็น | `probs: k` ให้ `dist` (top k, softmax บน logit ดิบ); สัญญาณ `tokprob` ให้ `p`, `h`, `top`, `w` ต่อ token; ตารางของ shim ระบุว่า build แล้ว | ความมั่นใจของ DEER |
| force / raise | DAG ของ plan: `mode` force หรือ raise; `dag_bias` > 0 ทำให้ DAG เป็นแค่ boost | ไม่ใช้ |
| ban | `after_ban` (หนึ่ง step หลังค่า); `bias` ต่อ step (ค่าจำกัด; `-inf` คง `-inf`; ล้างที่ `</think>`) | ไม่ใช้ (ban ถาวรคือ `logit_bias` ของ request ดูข้างล่าง) |
| back | อยู่ใน protocol แต่ **ถูกปฏิเสธ**: ไม่มี shim ประกาศ และบน Qwen3.5-4B ที่เป็น hybrid หน่วยความจำ recurrent ถอย suffix ไม่ได้ (README, S5) | ไม่ใช้; ทางของ driver คือจบ request, ตัด, ต่อ |
| ระดับ request | `tir4b` ส่ง `/completion` พร้อม `stop` (`stop_words`), `cache_prompt`, `return_tokens` และ `logit_bias=[[id, v], ...]` (`r.bias()`) | ban ของ NoWait, การหยุดที่ "Wait" และ request ข้างของ DEER |

สรุป: ทั้งสามตัวไม่ใช่ plan ของ channel DEER กับ NoWait เป็นพฤติกรรมระดับ driver และ request (stop string, request ข้าง, `logit_bias` ถาวร)
ส่วนของ channel คือความน่าจะเป็นและการบันทึก ส่วน TIR ใช้ทาง Sandbox (`--execute`)

---

## 1. DEER: Dynamic Early Exit in Reasoning (arXiv 2504.15895)

Yang, Si, Duan, Zhu, Zhu, Li, Chen, Lin, Wang. "Dynamic Early Exit in Reasoning Models" ส่ง 22 เม.ย. 2025; v3 28 ก.ย. 2025 (ฉบับที่อ่าน; แผนลิงก์ v2)
ไม่ต้องฝึก

### กติกาตามที่ตัวงานเขียน

- **Trigger (§3.1, §3.2, §4.3).** "จุดเปลี่ยนการกระทำ" (ATP) ในช่วงคิด แบบหลัก DEER(W): คำว่า "Wait" ("we employ 'Wait' as the early-exit monitoring
  signal", §4.3) แบบ ablation: "Alternatively" (DEER(A)) และ monitor แบบ entropy (DEER(Ent)): แบ่ง step ด้วย `\n\n` คำนวณ entropy ของ token แรกหลังแต่ละ step
  ตำแหน่งที่ entropy เกิน 0.672 คือจุดออก (§3.2, §4.1) §3.2 แนะนำให้ใช้คำสำหรับ model ภาษาอังกฤษ
- **การกระทำ, Algorithm 1 (App. D).** สร้างจนหน่วยที่สร้าง `y` อยู่ในเซ็ต ATP แล้วสร้าง `x + I` (ที่คิดมาแล้วบวกตัวชักนำคำตอบ `I`; token เปลี่ยนถูกแทนด้วย `I`, §1)
  ให้ model สร้างคำตอบทดลอง `A` คำนวณความมั่นใจ `C` ของ `A` (ข้างล่าง) ถ้า `C > lambda`: ต่อ `</think>` แล้ว model เขียนบทสรุปเอง
  ("DEER stops further reasoning actions and proceeds to deliver the conclusion", §3.2) ถ้าไม่ใช่ ยกเลิกการทดลองแล้วคิดต่อ
- **ความมั่นใจ (§3.2, Eq. 4).** ของแต่ละ token ในคำตอบทดลองคือความน่าจะเป็นสูงสุด `max_a p(a_t)` ที่ `p = softmax(M(P, T, I, a_<t))` ความมั่นใจของคำตอบคือ
  **ค่าเฉลี่ยเรขาคณิต** `C = (prod_i max p)^(1/n)` (ข้อความร้อยแก้วเรียกว่า "mean score across all tokens"; สมการและ App. K ว่าเรขาคณิต; แบบเฉลี่ยเลขคณิต DEER-AM
  เสียความแม่นที่ 0.95 เท่ากัน Table 7 ผม spec ตามสมการ)
- **DEER-PRo (§3.2, Eq. 5).** ใช้ตัวชักนำ N ตัวที่จุดออก; `C_cali = C_avg - alpha * C_MAD` (ส่วนเบี่ยงเบนสัมบูรณ์เฉลี่ย)

### สองจุดที่ตัวงานขัดกันเองหรือเงียบ

1. **กิ่งที่ถูกยกเลิก.** Algorithm 1 ที่พิมพ์ไว้ผูก `else` (`x <- x + y`) กับ `if y in P` ดังนั้นเมื่อ `y in P` และ `C <= lambda` ไม่มีอะไรถูกต่อ ส่วนข้อความว่า
  "the model reverts to the previous transition point to generate the next thoughts" และบทนำว่าการทดลองถูก "revoked" แล้ว model "continues reasoning along the original
  path" ถ้า "Wait" ถูกทิ้ง model แบบ greedy จะเขียนมันซ้ำ **ผม spec ตามข้อความ:** เมื่อ `C <= lambda` เก็บ token เปลี่ยนไว้แล้วคิดต่อจากตรงนั้น
  บันทึกทั้งสองการอ่าน การรันตามแบบแรก
2. **ไม่ได้ระบุ:** ความยาวหรือกติกาหยุดของคำตอบทดลอง (อ่านกี่ token หยุดที่วงเล็บปิดของ `\boxed{}` หรือไม่) เพดาน token ของมัน ทำอย่างไรเมื่อไม่มี `\boxed` และตัวแปร
  ตัวเล็กหรือมีช่องว่างนำหน้าของ "Wait" นับเป็น `y in P` หรือไม่ แต่ละข้อถูกกำหนดข้างล่างก่อนมีข้อมูล พร้อมเหตุผล

### ค่าคงที่ (ค่าของตัวงาน, หมวด)

| ค่า | ค่า | ที่มา |
|---|---|---|
| lambda (เกณฑ์ออก) | 0.95; ทนในช่วง 0.8-0.97 บน Qwen3 (Tab. 4); ทั้ง 11 model ใช้ 0.95 | §4.1, §4.3 |
| เกณฑ์ entropy (เฉพาะ DEER(Ent)) | 0.672 ("หลัก 80/20", Wang et al. 2025b) | §4.1 |
| N, alpha (เฉพาะ DEER-PRo) | 4, 1 | §4.1 |
| ตัวชักนำคำตอบ I | `\n\n Final Answer\n\boxed` (ช่องว่างตามที่พิมพ์) | App. C |
| ตัวชักนำเพิ่มของ DEER-PRo | สามข้อความ ตามต้นฉบับ (ดูฉบับอังกฤษ) | App. C |
| prompt | "Please reason step by step, and put your final answer within \boxed{}." | App. C |
| การถอดรหัสของผลหลัก | greedy หนึ่ง sample; ความยาวสูงสุด 16,384 | App. C |
| รอบ | AMC23, AIME24, AIME25: 4 รอบเฉลี่ย (§4.1); error bar ใน App. K: 4 รัน (GSM8K, MATH, GPQA), 8 รัน (AMC, AIME) | §4.1, App. K |
| รันแบบ sample | Qwen3-8B/14B/32B ที่ T 0.6, top_p 0.95, max_len 32,768: มีแค่รูป Fig. 8 ไม่มีตัวเลขในข้อความ | App. K |
| engine | vLLM สำหรับผลที่รายงาน; HuggingFace ก็ทำไว้ | §4.1 |

### map ลง channel และ driver

- **หยุดที่จุดเปลี่ยน.** `stop=["Wait"]` ใน request `/completion` (ทาง `stop_words` ของ driver): llama-server คืนข้อความก่อน stop string
  ดังนั้นรู้ `y` และเก็บไว้นอกข้อความ ตรงกับ `y` ของ Algorithm 1 ทางเลือก: สาย `tok` ของ channel บอก id ของ token; stop string ง่ายกว่าและไม่ต้อง `ask`
- **คำตอบทดลองคือ request ข้างบน slot ของมันเอง** ไม่ใช่ plan: prompt = `prompt + out + I`, temperature 0, `cache_prompt`, `n_predict` = เพดานที่กำหนดข้างล่าง
  และความน่าจะเป็น top ต่อ token ใช้ `back` ไม่ได้ (ถูกปฏิเสธ; หน่วยความจำ recurrent) softmax ดิบของ Eq. 4 คือ `p` ของ channel
  (softmax บน logit ดิบ ก่อน sampler); ฝั่ง request คือ `n_probs` ของ llama-server แบบความน่าจะเป็นก่อน sampling (ความหมายที่แน่นอนของ field ตรวจตอนสร้าง)
- **ออก** = driver ต่อ `</think>` แล้วส่ง request ใหม่ (ทางเดียวกับ loop close); model เขียนบทสรุป `--steer-close` (เสนอแบบ raise อย่างเดียว ปิดอยู่) เป็นญาติที่อ่อนกว่า ไม่ใช่การกระทำเดียวกัน
- **ต้นทุน ต้องวัดไม่ใช่สมมติ.** ทุกการทดลองคือ prefill เพิ่มของ `I` กับคำตอบ; Qwen3.5-4B เป็น hybrid (Gated DeltaNet) และ README บอกว่าหน่วยความจำ recurrent ถอย suffix
  ไม่ได้ ดังนั้นไม่รู้ว่า request หลักจะใช้ cache ซ้ำหรืออ่าน prefix ใหม่ ต้องทำ speed probe ก่อน (กติกา 1c ของแผนหลัก); `-np` ต้องนับ request ข้างด้วย

### กำหนดก่อนมีข้อมูล (พร้อมที่มา)

คำตอบทดลอง: อ่าน token จนถึงวงเล็บปิดที่คู่กับ `\boxed{` (จากสัญกรณ์ ไม่มีตัวเลข) เพดาน `n_predict` = 32 (ข้อโต้แย้งเรื่องต้นทุน: คำตอบในกล่องของชุดเหล่านี้ยาวไม่กี่ token;
การทดลองที่ชนเพดานนับเป็น `C = 0` ไม่ออก) การทดลองที่ไม่มี `\boxed` เป็น `C = 0` "Wait": สี่ id ใน vocabulary ของ 4B ที่ข้อความเป็น `Wait` หรือ `wait` มีหรือไม่มีช่องว่างนำหน้า
(3655, 11158, 13428, 13784 ใน `q4b-hf/tokenizer.json`) ใช้เป็น stop string `Wait` และ `wait` ค่าอื่นทั้งหมดเป็นของตัวงาน สี่ข้อนี้ **เป็นของผม ไม่ใช่ของตัวงาน**
เขียนไว้ตรงนี้เพื่อไม่ให้ปรับทีหลัง

### อะไรขึ้นกับ model และอ่านจากไหน

คำเปลี่ยน (อ่านจากการคิดของ control ของ model เอง: คำแรกที่เปิด chunk `\n\n`; สำหรับ Qwen3.5-4B vocabulary มีสี่ id ข้างบน), `</think>` (`think_close_id` ของ tir4b อ่านจาก chat template),
กล่องคำตอบ (`\boxed` จากธรรมเนียมใน prompt) ถ้าไม่มีสัญญาณ `tokprob` ความมั่นใจมาจากความน่าจะเป็นของ request ข้างเอง จึงไม่ต้องมีอะไรเพิ่ม

### ที่ขัดกับ AGENTS.md

1. **ปิดการคิดตามความมั่นใจของ model เอง ไม่ใช่การตรวจที่แม่นยำ.** ผลวินิจฉัย "ผู้สมัครที่ตรวจแล้วอาจปิดการคิด" ต้องการการตรวจที่แม่นยำของซอฟต์แวร์เทียบกับคำถาม
   ความน่าจะเป็นของคำตอบทดลองไม่ใช่สิ่งนั้น DEER จึง **อยู่นอก General Style** เป็น arm เปรียบเทียบที่ติดป้ายเท่านั้น class: บทสรุปของ model เองหลังปิด; ทุกการออกนับเป็น touch
2. **ลงมือที่คำตรวจซ้ำ.** General Style "steer เฉพาะสิ่งที่ computer ของมันสร้าง ไม่แตะการให้เหตุผลของ model (ไม่กดที่คำตรวจซ้ำ)"; การจบการคิดที่ "Wait" คือการกดที่การตรวจซ้ำ อีกเหตุผลของ arm เปรียบเทียบ
3. **การกระทำเดียวกับที่วัดแล้วล้มเหลว.** `--question-close` (ปิดหลังค่าที่คำนวณ) ทำให้ 3 ข้อที่ถูกกลายเป็นผิดใน 20 คู่ และปิดอยู่; การปิดของ DEER อนุญาตด้วยสัญญาณที่อ่อนกว่า
   "ห้ามลดความสามารถของ model" ตัดสิน: arm ที่ทำให้ข้อถูกกลายเป็นผิดมากกว่าที่แก้ได้ถูกหยุด (กติกา stop) NVFP4 W4A8 วนมากกว่า bf16 และ model ในตัวงานเป็น bf16 หรือใกล้เคียง; ผลที่ได้ไม่ส่งต่อ
4. **การถอดรหัส.** ผลหลักของตัวงานเป็น greedy เพดาน 16,384; repo ใช้ sample (T 0.6 สอง seed ขึ้นไป) context เต็ม ไม่มี `--max-tokens` รัน sample ของตัวงานมีแค่รูป
   arm ใช้การถอดรหัสของ repo กับสายหลัก; คำตอบทดลองเป็น greedy
5. **ข้อความใน request ข้าง.** `I` เป็นถ้อยคำของซอฟต์แวร์ แต่อยู่เฉพาะใน request ข้างและไม่เข้าข้อความคำตอบ บันทึกต้องแสดงทุก request ข้าง `C` และการตัดสิน
   ไม่ใช่ hint ตามกติกาเสียง แต่ต้องรายงาน
6. **engine และป้าย.** ขั้นตอน driver ใหม่ (code ใหม่ ภายหลัง) ผลทุกอย่างติดป้าย build, engine, เครื่อง ตาม `docs/INDEX.md`

### ตัวเลขของตัวงาน (Table 1 และ App. K; greedy; vLLM; สูงสุด 16,384)

n: GSM8K 1,319 ข้อ, MATH-500 500, AMC23 40, AIME24 30, GPQA-Diamond 198 (App. E) AMC/AIME เฉลี่ย 4 รอบ ตาราง (Acc %, Tok เฉลี่ย, CR) อยู่ในฉบับอังกฤษด้านบน
ตัวอย่าง: Qwen3-4B (App. K, Table 2) MATH-500 ปกติ 92.2 ที่ 4,767 token → DEER 92.6 ที่ 3,214 (67.4%); AIME24 63.3 ที่ 11,916 → 63.3 ที่ 9,327 (78.3%); GPQA-D 46.5 → 47.5 ที่ 35.2% ของ token
Qwen3-14B AIME24 70.0 → 76.7 ที่ 70.2% บทคัดย่อ: 10 benchmark, 11 model, ความยาวลด 19.1% ถึง 80.1%, ความแม่น +0.3 ถึง +5.0 จุด
เซลล์ MATH-500 ปกติของ QwQ-32B ในตัวงาน (93.8, 4,508) เหมือนของ Qwen3-14B ทุกตัวอักษรตามที่พิมพ์ ผมอ้างตามพิมพ์และไม่ใช้ Llama-3.1-Nemotron-Nano-8B ออกก่อนเพียง 55% ของคำตอบ
เทียบกับ 80-85% ของ Qwen/R1 (App. K): การออกตามความมั่นใจขึ้นกับการ calibrate ของ model ซึ่งเป็นข้อกังวลตรง ๆ สำหรับ 4B แบบ 4 บิต

---

## 2. NoWait (arXiv 2506.08343)

Wang, Feng, Chen, Chu, Krishna, Zhou. "Wait, We Don't Need to 'Wait'! Removing Thinking Tokens Improves Reasoning Efficiency" ส่ง 10 มิ.ย. 2025; v2 18 มิ.ย. 2025
(ฉบับที่อ่าน; แผนลิงก์ v1) ไม่ต้องฝึก ทำตอน inference

### กติกาตามที่ตัวงานเขียน (§3.1)

1. **รายการคำ K.** รัน QwQ-32B 32 รอบบน AIME 2025 แบ่งการคิดด้วย `\n\n` แล้วเอา "คำเดี่ยวภาษาเดียวที่พบบ่อยที่สุด 15 คำ" ที่เปิด chunk
   **ข้อความว่า 15; ตารางที่พิมพ์ข้างกันมี 17:** wait, alternatively, hmm, but, however, alternative, another, check, double-check, oh, maybe, verify, other, again, now, ah, any
   ผมบันทึกทั้งสอง และ spec ตามตารางที่พิมพ์ พร้อมเก็บความไม่ตรงของจำนวนไว้ในบันทึก
2. **รายการระดับ token K_alpha.** สำหรับ model เป้าหมาย ทุก token ใน vocabulary ที่ข้อความ **มีคำใดคำหนึ่งเป็น substring** (ตัวแปรเช่น " wait", "Wait", " Wait", ".wait", "WAIT")
   แล้ว "กรองคำที่ไม่สมเหตุผลด้วยมือ (เช่น 'Ohio' สำหรับ 'oh')" ไม่ได้ระบุว่ากรองอะไรและโดยใคร การไม่แยกตัวพิมพ์ใหญ่เล็กบอกเป็นนัยจากรายการตัวแปร ไม่ได้ระบุตรง ๆ
3. **การกด.** "logit processor ... logit ของ keyword v ใด ๆ ใน K_alpha ถูกตั้งเป็นค่าลบขนาดใหญ่" ไม่ได้ระบุค่า ใช้ "ระหว่าง inference"; ใช้หลัง `</think>` หรือไม่ ไม่ได้ระบุ

### ค่าคงที่

| ค่า | ค่า | ที่มา |
|---|---|---|
| คำ | 15 ในข้อความ, 17 ในตาราง | §3.1 |
| ที่มาของ K | QwQ-32B 32 รอบบน AIME 2025, ตัวแบ่ง `\n\n` | §3.1 |
| กติกาจับคู่ | substring ของข้อความ token | §3.1 |
| กรองด้วยมือ | มี; เนื้อหาไม่ได้ระบุ | §3.1 |
| ขนาดการ ban | "ค่าลบขนาดใหญ่" ไม่มีตัวเลข | §3.1 |
| งบ token | 32,768 ต่อข้อ; ถึงงบนับเป็นผิด ความยาว 32,768 | §3.2 |
| จำนวนรัน | 5 รันอิสระต่อ benchmark | §3.2 |
| chat template | ไม่ใช้กับโจทย์ปลายเปิด ยกเว้น Qwen3 (ใช้) | §3.2 |
| temperature, top-p, top-k | **ไม่ได้ระบุ** | |

### บน vocabulary ของ model นี้ (ผมนับเอง `q4b-hf/tokenizer.json` 248,044 token, ถอดได้ 247,100)

ใช้กติกา substring ตรง ๆ กับ 17 คำได้ **1,586 token** (1,305 ถ้าแยกตัวพิมพ์ใหญ่เล็กกับคำตัวเล็ก) แต่ละคำต่างกันมาก: "ah" คำเดียวจับ 675 token (` Bahasa`, ` ahead`, `Bah`),
"but" 262 (` button`), "oh" 167, "any" 165 (` company`, ` many`), "check" 91, "now" 90 (` know`, ` known`, ` knowing`), "other" 48 (` mother`, ` brother`) ` know`, ` many`, ` known`, ` ahead`,
` company` อยู่ในเซ็ต; ` therefore`, ` so`, ` then`, ` because`, ` number` ไม่อยู่ การ ban ` know` กับ ` many` ไม่ใช่สิ่งที่ตัวงานหมายถึงด้วย "คำตรวจซ้ำ" และการกรองด้วยมือคือจุดที่ต้องแก้
เป็นพารามิเตอร์อิสระตัวเดียวที่ตัดสิน arm เซ็ต (1,586) ยังเกิน `tir4b.BIAS_MAX` = 1,024 ซึ่งเป็นขีดของ vLLM; บน llama-server ไม่ทราบขีดดังกล่าว arm นี้จึงเป็น arm ของ llama.cpp
(`vllm_refusal` คงเดิม) เทียบกัน: เฉพาะตัวแปรทั้งคำ (ข้อความ token เท่ากับคำ ทุกตัวพิมพ์ มีหรือไม่มีช่องว่างนำหน้า) มี 88 token

### map ลง channel และ driver

- ban ถาวรคือ **`logit_bias` ของ request** (`tir4b` ส่ง `logit_bias=[[id, v], ...]` ผ่าน `r.bias()` อยู่แล้ว); llama-server รับ `false` เป็นลบอนันต์ด้วย ไม่ใช่ plan ของ channel:
  `bias` ของ channel เป็นต่อ step จาก sample แรกของ plan และล้างที่ `</think>` สร้างมาสำหรับ token ของค่า ไม่ใช่ ban ถาวร 1,500 token ไม่มี `ask`, force, raise
- ช่วง: driver รู้ช่วงของแต่ละ request (คิดหรือตอบ) จึงเปิด ban ในช่วงคิดและปิดหลัง `</think>` ได้ ตัวงานไม่ได้บอก; AGENTS.md ไม่ steer อะไรหลัง `</think>`
  **spec: ช่วงคิดเท่านั้น** บันทึกเป็นข้อต่างข้อเดียว

### กำหนดก่อนมีข้อมูล

รายการ: หา K ของ 4B แบบเดียวกับตัวงาน (การคิดของ control ของ model เอง chunk `\n\n` คำเปิด chunk ที่พบบ่อยที่สุด) บนแถวที่กำหนดก่อนอ่าน ไม่ใช่ชุดที่ arm ถูกวัด และอีกแบบด้วย 17 คำตามตารางที่พิมพ์
ตัวกรอง: **เฉพาะ token ทั้งคำ** (ข้อความ token ตัดช่องว่างนำหน้าหรือเครื่องหมายแล้วเท่ากับคำ ทุกตัวพิมพ์: 88 token สำหรับ 17 คำ) ระบุเป็นการอ่านที่ตัดกรณีแบบ `Ohio` ออกทุกคำพร้อมกัน; เซ็ต substring ตามตัวอักษร (1,586)
เป็นแบบเสริมที่ติดป้าย เพราะเป็นสิ่งที่กติกาของตัวงานบอก ขนาด: `false` (ลบอนันต์) เพราะ "ค่าลบขนาดใหญ่" ไม่มีตัวเลขให้คัดลอก ข้อเหล่านี้เป็นของผม ไม่ใช่ของตัวงาน

### อะไรขึ้นกับ model

K_alpha อ่านจาก tokenizer ของ model (vocabulary) K อ่านจากการคิดของ model เอง ไม่เขียนตามชื่อ model; 17 คำที่พิมพ์เป็นของ QwQ-32B channel ไม่เกี่ยว จึงใช้ได้กับ engine ที่รับ logit bias

### ที่ขัดกับ AGENTS.md

1. **กดที่คำตรวจซ้ำ.** General Style "ไม่กดที่คำตรวจซ้ำ" และการกดแบบ hint เคยเปลี่ยนพฤติกรรมตรวจซ้ำ (` (exact)` ตรวจซ้ำเพิ่ม 22-24 จุด) NoWait เป็นแรงกดตรงข้าม
   **arm เปรียบเทียบเท่านั้น** ไม่อยู่ใน arm General Style หรือ profile ใด
2. **ลงมือกับการให้เหตุผลของ model โดยไม่มีค่าที่คำนวณ** (ไม่ใช่การคำนวณตายตัว ไม่ใช่การตรวจที่แม่นยำ): อยู่นอก "ซอฟต์แวร์ร่วมกับการให้เหตุผลแบบมนุษย์" ที่ต้องมีการคำนวณหรือตรวจที่แม่นยำ
3. **"ห้ามลดความสามารถของ model".** §4.3 ของตัวงานเอง: Qwen3-4B/8B/14B ที่เป็น distilled เสื่อมมากกว่า Qwen3-32B ที่ฝึกด้วย RL มาก
   "เกิน 5 จุดบน AIME 2024 และเกิน 12 จุดบน AIME 2025 ที่ยากกว่า" Qwen3.5-4B อยู่ในขนาดเดียวกัน ผลแนวนี้บนแถวของเราเป็นสิ่งที่คาดไว้ ระบุก่อนรัน
4. **การถอดรหัสและเพดาน.** 32,768 token และ sampling ที่ไม่ได้ระบุ เทียบกับ context เต็มและ T 0.6; ใช้การถอดรหัสของ repo
5. ไม่ใช่ hint (ไม่แทรกข้อความ) ไม่ใช่ประโยคจากข้างนอก ไม่มีปัญหากติกาเสียง

### ตัวเลขของตัวงาน (§3.3, Table 1 และ App. E Table 6; 5 รัน; สูงสุด 32,768; AMC23 40 ข้อ AIME ชุดละ 30 ข้อ)

QwQ-32B: AMC23 91.25 ที่ 7,542 → 95.50 ที่ 5,267 (-30%); AIME24 73.33 ที่ 14,142 → 71.33 ที่ 11,907 (-16%); AIME25 66.67 ที่ 15,240 → 68.00 ที่ 10,548 (-31%)
Qwen3-32B: AMC23 97.50 → 96.67 (-13% ความยาว); AIME24 81.33 → 83.33; AIME25 66.67 → 64.44
Qwen3-4B (Table 6): AMC23 93.75 ที่ 8,125 → 95.50 ที่ 4,523; AIME24 70.00 ที่ 13,488 → 65.33 ที่ 10,358; AIME25 70.00 ที่ 18,086 → 56.67 ที่ 12,213; GPQA-D 53.54 ที่ 5,965 → 76.26 ที่ 3,178
เซลล์ GPQA-D ของ Qwen3-4B หลัง NoWait (76.26 เทียบ 53.54 เพิ่ม 22.7 จุด) ผมอ้างตามที่พิมพ์ ผิดแปลกจากแถวอื่น และไม่อ่านอะไรจากมัน บทคัดย่อ: สิบ benchmark, ห้าตระกูล R1 ความยาวลด 27% ถึง 51%

---

## 3. baseline แบบ Python tool-integrated reasoning

### ตัวที่เลือกและเหตุผล

**SimpleTIR (arXiv 2509.02479) ไม่ใช่แบบไม่ต้องฝึก:** วิธีของมันคือตัวกรอง trajectory ใน RL (GRPO, กรอง "void turn") สิ่งที่ arm ไม่ต้องฝึกหยิบได้คือ **protocol และ prompt ตอน inference ใช้กับ model ที่ยังไม่ฝึก**
และตัวงานรายงานแถวที่ไม่ฝึกนั้นเอง: `Qwen2.5-7B-TIR`, TIR ติ๊ก, Zero-RL ขีดเฉียง ("untrained") Table 1 เลือกแทน prompt แบบ PoT/PAL เพราะ (ก) protocol เขียนชัด (prompt, กติกาหยุด,
prefix ผลลัพธ์, ช่องคำตอบ) (ข) ตัวงานให้ตัวเลขแบบไม่ฝึกไว้เป็นหลักยึดที่ตัวเลือกอื่นไม่มี; PoT (arXiv 2211.12588) และ PAL เป็น single-shot ไม่มีผลการรันย้อนกลับ และผมไม่ได้เปิดอ่าน
**ไม่ได้ระบุ**: แถว `-TIR` ที่ไม่ฝึกสร้างอย่างไร (prompt, เพดานรอบ, template) และเพดานรอบตอนประเมิน (5 แล้ว 10 เป็นตารางตอน *ฝึก* ไม่ยืมมา)

### กติกาตามที่ตัวงานเขียน (§3.3 "practices", App. C.1 Table 6(b))

- **Prompt (Table 6(b)) เนื้อความ:** "Solve the following problem step by step. You now have the ability to selectively write executable Python code ..." (ข้อความเต็มในฉบับอังกฤษ)
  รูปแบบโค้ด: แต่ละชิ้นอยู่ในแบ็กทิกสามตัว ใช้ `print()` พิมพ์ค่ากลาง รูปแบบคำตอบ: `final_answer()` ในโค้ด หรือท้ายคำตอบ `\boxed{...}` แล้ว "User Question:"
- **วงวน (§3.3):** ไม่ใช้ chat template (base model); ผลจากเครื่องมือนำหน้าด้วย "Code Execution Result:"; ทุกบล็อกโค้ดที่สร้างมี `final_answer` นำหน้าเพื่อให้โจทย์ง่ายจบในรอบเดียว;
  "หยุดการสร้างอย่างเคร่งครัดหลังบล็อกโค้ดสมบูรณ์ และต่อผลจริงจากเครื่องมือก่อนรอบถัดไปเสมอ" **void turn** คือรอบที่ไม่มีทั้งบล็อกโค้ดสมบูรณ์และคำตอบสุดท้าย
  (ในที่นี้ใช้เป็นการวินิจฉัย ตัวงานใช้ปิดบังตอนฝึก)
- รันด้วย Sandbox Fusion (ตอนฝึก); timeout **ไม่ได้ระบุ**

| ค่า | ค่า | ที่มา |
|---|---|---|
| ความยาวคำตอบสูงสุด | 16,384 ตอนแรก, 24K ภายหลัง (ฝึก) | §4.1, App. C.2 |
| จำนวนรอบสูงสุด | 5 ตอนแรก, 10 ภายหลัง (ฝึก); ตอนประเมิน **ไม่ได้ระบุ** | §4.1 |
| temperature | 1 (ฝึกและประเมิน) | §4.1 |
| การประเมิน | average@32 | §4.1 |
| timeout ของโค้ด | ไม่ได้ระบุ | |

### map ลง repo

ทางนี้มีอยู่แล้ว: `--execute` รันบล็อกเมื่อ fence ปิด, `--sandbox-available fence` ใส่ "A Python 3 sandbox is available. A block written as ```python ... ``` is run when the block is
closed, and what it prints is shown after it." ในรอบ system (ไม่ใช่ hint: บอกแค่ว่ามีเครื่องมือและเรียกอย่างไร), `--native-tool` เสนอรูปแบบ tool ของ Qwen3.5 เอง baseline เพิ่มสิ่งที่ arm เหล่านั้นไม่มี:
ประโยคสั่งของตัวงานและธรรมเนียม `Code execution result:` ดังนั้น arm ใหม่ = `--execute` + prompt ของตัวงานเป็นข้อความ system, การหยุดที่บล็อกและการต่อผลที่ `tir4b` ทำอยู่แล้ว
และทางลัด `final_answer` ถ้าคงไว้ **arm ที่ใกล้ที่สุดที่ไม่ใช่ hint คือ `--sandbox-available fence --execute`; arm ของตัวงานเป็นการเปรียบเทียบที่ติดป้ายเหนือกว่านั้น** ไม่ใช้การกระทำของ channel ยกเว้นการบันทึก

### อะไรขึ้นกับ model

chat template และรูปแบบ tool (อ่านจาก template ของ model: รูปแบบ tool ของ Qwen3.5 คือของ `--native-tool`); ตัวงานรัน base model ไม่มี template ดังนั้น model ที่คิดและใช้ template
เป็น **การตั้งค่าต่างจากตัวงาน** ต้องบอกในป้าย ธรรมเนียม fence (แบ็กทิกสามตัว) ไม่ขึ้นกับ model

### ที่ขัดกับ AGENTS.md

1. **code ที่ model เขียนรันบน VM หรือใน `--box` เท่านั้น** ไม่ใช่ CPython เปล่าบน PC; `--box` เป็น "การตัดสินของผู้พัฒนา" ต่อการใช้แต่ละแบบ ต้องขออนุมัติก่อนรันบน PC
   ตัวอ่าน (`answer_check.py`) อยู่บน PC เท่านั้น
2. **prompt เป็น hint.** "You now have the ability to selectively write executable Python code to enhance your reasoning" เป็นคำแนะนำว่าเมื่อไรควรใช้เครื่องมือ และ system line ที่นำทางเป็น hint
   ตามกติกา 3c: **arm เปรียบเทียบเท่านั้น** และ session 3 ทดสอบ hint ซ้ำหนึ่งครั้งก่อนตัด flag ข้อความต้องอยู่ในรายการสตริงตายตัวและทดสอบกับกติกาเสียงในฐานะประโยคจากข้างนอกที่ติดป้าย
3. **คำตอบเป็น "guided by software" เมื่อมาจากการรันโปรแกรมของ model เอง** (กติกา class); `final_answer()` ที่เขียนในโค้ดเป็นค่าของโปรแกรมของ model class เดียวกัน
4. **การถอดรหัส:** T 1, 5 ถึง 10 รอบ, 16K ถึง 24K เทียบกับ context เต็มและ T 0.6; ใช้การถอดรหัสของ repo และกำหนดเพดานรอบก่อนมีข้อมูล (ข้างล่าง)

### กำหนดก่อนมีข้อมูล

จำนวนรอบสูงสุดและ timeout ของโค้ด (ตัวงานไม่ได้ระบุ): ตัดสินด้วยค่าคงที่ของ Sandbox เองใน `tir4b` (ต้องอ่านที่นั่นก่อนรัน พร้อมที่มาข้างค่า); ทางลัด `final_answer` เปิดหรือปิดเป็น flag ของ arm
ระบุในรายงานเก้าข้อ

### ตัวเลขของตัวงาน (Table 1; average@32, temperature 1)

Qwen2.5-7B ฐาน ไม่ใช้ TIR: AIME24 3.2, AIME25 1.1, MATH500 51.9, Olympiad 15.4, AMC23 21.7, HMMT25 0.0
**Qwen2.5-7B-TIR ฐาน ไม่ฝึก:** 1.7, 0.6, 18.0, 6.2, 10.8, 1.9 | SimpleTIR-7B (Zero RL): 50.5, 30.9, 88.4, 54.8, 79.1, 29.7
Qwen2.5-32B ฐาน ไม่ใช้ TIR: 4.2, 1.6, 43.1, 17.8, 28.0, 0.2 | **Qwen2.5-32B-TIR ฐาน ไม่ฝึก:** 7.1, 5.0, 37.0, 16.9, 20.0, 5.2 | SimpleTIR-32B: 59.9, 49.2, 92.9, 63.7, 91.6, 34.6
**แถว TIR ที่ไม่ฝึกได้คะแนนต่ำกว่า model เดียวกันที่ไม่ใช้ TIR** บน MATH500 (18.0 เทียบ 51.9 ที่ 7B; 37.0 เทียบ 43.1 ที่ 32B) บทคัดย่อยังพูดถึง "text-only baseline 22.1" บน AIME24
ซึ่งผมหาในตาราง Table 1 ไม่พบ ขนาดชุด (n) ไม่ได้ระบุในข้อความที่อ่าน; ชุดมาตรฐานคือ MATH-500 500, AIME 30, AMC23 40

---

## แถวงานที่เกี่ยวข้องที่เพิ่มในแผนหลัก ตรวจแล้ว

ทุก ID ชี้ไปหน้า arXiv จริง ชื่อ ปี และข้ออ้าง:

| arXiv | ชื่อ (ตามหน้า) วันที่ | สรุปของแผน | ผลตรวจ |
|---|---|---|---|
| 2504.15895 | Dynamic Early Exit in Reasoning Models, 22 เม.ย. 2025 (v3 28 ก.ย. 2025) | ออกก่อนเมื่อมั่นใจ | ถูก แผนลิงก์ v2; ปัจจุบันคือ v3 ส่วนข้อความของ backlog ว่า "token probabilities only" **ผิด** DEER ต้องมี pass คำตอบทดลองที่ทุกจุดเปลี่ยน |
| 2506.08343 | Wait, We Don't Need to "Wait"! Removing Thinking Tokens Improves Reasoning Efficiency, 10 มิ.ย. 2025 (v2 18 มิ.ย. 2025) | "ห้าม 'Wait' ทั้งคำตอบ" | **เล็กเกินจริง**: ban รายการคำ (15 ในข้อความ 17 ในตาราง) 1,586 token ใน vocabulary ของ 4B ตามกติกาตัวอักษร แผนลิงก์ v1; v2 เป็นปัจจุบัน |
| 2509.02479 | SimpleTIR: End-to-End Reinforcement Learning for Multi-Turn Tool-Integrated Reasoning, 2 ก.ย. 2025 | "ใช้ tool ที่ฝึกด้วย RL และปัญหา 'tool ignored'" | ฝึกด้วย RL จริง จึง **ไม่ใช่แบบไม่ต้องฝึก** (Python TIR ของ backlog ต้องใช้แถวที่ไม่ฝึกข้างบน) ปัญหาของมันคือ *void turn* จาก token ความน่าจะเป็นต่ำ; "Tool Ignored" เป็นคำของ ATTC ไม่ใช่ของ SimpleTIR |
| 2604.08281 | When to Trust Tools? Adaptive Tool Trust Calibration For Tool-Integrated Math Reasoning (ATTC), 9 เม.ย. 2026 | "tool ignored" | ถูกสำหรับ ATTC: model TIR โอเพนซอร์สยึดการให้เหตุผลของตนเมื่อขัดกับผลที่ถูกของ tool; ตัดสินความเชื่อใจจากความมั่นใจของบล็อกโค้ด; รายงานดีขึ้น 4.1% ถึง 7.5% |
| 2607.18100 | Can We Break LLMs Out of Self-Loops? Fine-Grained Reasoning Control with Activation Steering (SOPHIA), 20 ก.ค. 2026 (v2 23 พ.ย. 2026) | steer activation ด้วย model ตัวที่สอง | ถูก: pipeline รันสอง model คือ embedding model (Qwen3-4B-Base) สำหรับ feature ของ step และ target ที่ถูก steer (Qwen3-4B-Thinking-2507) ที่ residual stream ถูกแทรก; ไม่ต้องฝึก แผนลิงก์ v1 |
| 2604.18567 | Latent Phase-Shift Rollback: Inference-Time Error Correction via Residual Stream Monitoring and KV-Cache Steering (LPSR), 20 เม.ย. 2026 | steer residual พร้อมย้อน KV | ถูก (MATH-500, 8B: 44.0% เทียบ 28.8%) ทั้งสองส่วนที่ต้องใช้ถูกตัดโดยผลวินิจฉัย 2026-11-25 เรื่อง hidden state |
| 2510.19767 | SmartSwitch: Advancing LLM Reasoning by Overcoming Underthinking via Promoting Deeper Thought Exploration, 22 ต.ค. 2025 | model ให้คะแนนตัวที่สอง | ถูก (process reward model สำเร็จรูปให้คะแนนความคิดก่อนแต่ละจุดสลับ); มันยังย้อนและ **ชวน model สำรวจเส้นทางนั้นต่อ**: เป็น hint ตามกติกา 3c |
| 2607.23933 | SpecBox: Speculative Sandbox Scheduling for Efficient LLM Agent Serving, 27 ก.ค. 2026 | sandbox ที่เตรียมจาก stream | ถูก (จับคำและ embedding แบบสตรีมหาการเรียก tool ที่กำลังจะมา; latency P99 ต่ำลงได้ถึง 2.9 เท่า) |
| 2501.05366 | Search-o1: Agentic Search-Enhanced Large Reasoning Models, 9 ม.ค. 2025 | การค้นข้อมูลระหว่างคิด | ถูก |
| 2411.15100 | XGrammar: Flexible and Efficient Structured Generation Engine for Large Language Models, 22 พ.ย. 2024 | decode ตาม grammar | ถูก |
| 2403.01632 | SynCode: LLM Generation with Grammar Augmentation, 3 มี.ค. 2024 | decode ตาม grammar | ถูก |

เปิดอ่านหน้า abstract ของเจ็ดตัวท้ายและข้อความเต็มของ SOPHIA (ประโยคสอง model) ไม่ได้อ่านงานเหล่านั้นเกินกว่านั้น ดังนั้น "ยังไม่ได้เปิดอ่าน" ของแผนยังจริงสำหรับงานเหล่านั้น และไม่ใช้ตัวเลขจากงานเหล่านั้นที่นี่

## ให้ผู้พัฒนาตัดสิน (ยังไม่ได้สร้างอะไร)

1. DEER: การอ่านกิ่งที่ยกเลิก (เก็บ "Wait") และค่าคงที่สี่ข้อ "ของผม" (หยุดคำตอบทดลองที่วงเล็บคู่, เพดาน 32 token, `C = 0` เมื่อไม่มี box, สี่ id ของ "Wait") ก่อนรันใด ๆ
2. NoWait: ตัวกรองทั้งคำเป็นค่าเริ่มต้น (88 token) และเซ็ต substring ตามตัวอักษร (1,586) เป็นแบบเสริมที่ติดป้าย; ช่วงคิดเท่านั้น
3. TIR: protocol ที่ไม่ฝึกของตัวงานเป็น arm ประโยคจากข้างนอกที่ติดป้าย ข้าง `--sandbox-available fence --execute`; ต้องอนุมัติ `--box`
4. ลำดับตามต้นทุน: speed probe ของ request ข้างของ DEER บน model hybrid มาก่อน อีกสองตัวไม่ต้องทำงาน engine ใหม่
