# MIP-Syntax: a grammar switched on only inside a code or tool block (plan, 2026-12-01)

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#mip-syntax-ไวยากรณ์ที่เปิดเฉพาะในบล็อกโค้ดหรือบล็อกเครื่องมือ-แผน-2026-12-01)).

**Status.** A plan, no code, no run. It is the master plan's module row **MIP-Syntax** (`docs/plans/2026-11-25-math-master-plan.md`,
"MIP's modules"): the developer's words, "fix the LLM writing code or JSON / tool arguments with a grammar error, by switching the
constraint on and off dynamically only inside a code / tool block, never locking the whole answer." **There is no reach number on
record:** no stored run counts grammar errors, so under "Evidence before mechanisms" this is an idea until stage 0 below gives the
number. Nothing here changes a rule of MIP.

**Verified by whom.** I read `AGENTS.md`, the master plan's "MIP's modules" table and its three "Ruled 2026-12-01" paragraphs,
`tools/igc/mip_channel.py`, `tools/igc/token_trie.py`, `tools/igc/sandbox_gate.py` (`fence_open_ids`), the parts of `tools/igc/tir4b.py`
named below, `third_party/llama.cpp/README.md`, `docs/benchmarks.md`. I read llama.cpp's own source at the pinned commit `1deefcca3`
(`git show` in `C:/AI/llama.cpp`: `common/common.h`, `common/sampling.cpp`, `src/llama-grammar.cpp`, `tools/server/server-common.cpp`).
I read the Qwen3.5-4B checkpoint's `chat_template.jinja`, `tokenizer.json` and `config.json` (`mip-work/q4b-hf`) with a three-line
script, no model. I read XGrammar's `structural_tag.md` from its repository through `gh api`. **The papers were read through a summarising
fetch, not opened in full as the baselines draft did:** XGrammar (arXiv HTML v3, §3-§4), SynCode (arXiv HTML v4, both halves, §4-§6 and
App. A), CRANE (arXiv HTML v4, the first 100k of 118k characters; the tail unread). Outlines, JSONSchemaBench and "Let Me Speak
Freely?" are **abstract only** (the Outlines PDF did not extract). Licences are GitHub's metadata (`gh api repos/...`); BFCL's data
files were listed with `gh api`, not opened. Every number below has its source beside it; the one name from memory (RFC 8259) is marked
so. Nothing was run on an engine.

---

## 1. What this builds on, what does not exist, and how a grammar maps onto the channel

### What exists

| Piece | What it does today | Where |
|---|---|---|
| The token channel | The shim streams every accepted token (`tok`) and asks (`ask`) after a **trigger token** (seq >= 1) and at a request's first sample (seq 0); the service answers with a `plan`: a DAG of allowed tokens per node, `mode` force or raise, `soft` nodes, `after_ban` (one step), `bias` per step (finite), `dag_bias` (> 0: a boost that bans nothing); `back` is in the protocol and refused (no shim declares it; the hybrid 4B's recurrent state cannot drop a suffix). `probs: k` sends the top k at the plan's step (`dist`), so `Planner.on_dist` can judge the plan against the model's own candidates. The shim reports each steered step's kind (`raise`, `force`, `declined`) | `mip_channel.py` header; `third_party/llama.cpp/README.md`, "Protocol" |
| `ValueDag` | A DAG over a text's character offsets; an edge for every token in the **whole vocabulary** whose piece starts the rest at that offset (walked with a character trie of all pieces), so the value can be spelled in any tokenization; nodes that cannot reach the end are pruned, so no step is left with no token allowed. `union` and `build_many` join several spellings into one DAG; `nodes_before` gives the soft nodes | `token_trie.py` |
| The soft node | At a soft node the shim bans only the number-start tokens the node does not allow; any other token ends the plan unsteered, counted `declined`. With `dag_bias` the whole plan is soft: a token off the DAG ends it. This is the "no dead end" the model keeps | `mip_channel.py` `_advance` (line 641), README S4 |
| Fence detection | `Ids.fence`: every id whose piece holds three backticks, read from the tokenizer once per run; `fence_open_ids`: those whose piece, past spaces and line ends, starts with them; tir4b's phases `peek` (does a bare fence open python), `block`, and `--sandbox-open` (the fence forced alone, no sentence) | `tir4b.py` 250, 1555-1585; `sandbox_gate.py` 213 |
| The model's tool format | `--native-tool` puts the tool in the system turn by the checkpoint's template; `</tool_call>` is read as a token and the call's code is taken from the text since the last `<tool_call>` | `tir4b.py` 56-70, 276, 1508-1518 |
| The chat template read, not named | `think_close_id`, `end_of_turn_id` render the template in hand to find `</think>` and the end of a turn | `tir4b.py` 165-225 |
| The arbiter | `stream_detect.Arbiter`: findings at one step make one action by `ORDER`; **a value being steered or a queued plan defers the action to the plan's end** | master plan S9 |

Read from the 4B checkpoint: `<tool_call>` is id 248058 and `</tool_call>` 248059, each **one token, not marked special**;
`<think>` 248068, `</think>` 248069. `tokenizer.json` holds 248,070 entries; `config.json`'s `text_config.vocab_size` is 248,320, the
logit row the shim sees (the README's "248,320 ids"); the 250 rows past it are not in the tokenizer. **The 4B's tool arguments are not
JSON:** its template asks for `<tool_call>\n<function=NAME>\n<parameter=KEY>\nvalue\n</parameter>\n...</function>\n</tool_call>`, a
value written raw when it is a string and through `tojson` only when it is a mapping or a list (`chat_template.jinja` lines 53, 112-127).
The same template says "You may provide optional reasoning for your function call in natural language BEFORE the function call, but NOT
after".

### What does not exist

- No grammar of any kind in MIP: no JSON reader that knows a viable prefix, no schema reader, no incremental Python parser.
- No per-token mode in the protocol. A plan starts only at an ask, an ask only after a trigger token, and a plan is a **finite** DAG
  that ends at its end node. A grammar is unbounded: it needs a mask at every token of the block, for as long as the block runs.
- Nothing after `</think>`: the shim clears its bias at `</think>` and the developer ruled on 2026-11-29 that nothing is steered after
  it. **The 4B's tool calls come after its thinking** (the template above; `docs/sandbox.md`'s tool route: "Calls inside the thinking:
  0 of 27 (GPQA), 0 of 16 (SuperGPQA), 0 on MATH long; every call came after `</think>`", Flash-Next on Strata), and a JSON final answer
  is after it too. **Today only a block the model writes inside its thinking is in reach:** the Sandbox's fenced Python, and a tool
  call when the model writes one before `</think>` (tir4b records it as `tool in thinking`). See section 6.
- No harness for these beds. `tir4b.prompt_text` adds `MATH_TAIL` (`\boxed{}`) to a `stdmath` row and passes any other row's
  `question` as it is; `--native-tool` offers one fixed tool (`PYTHON_TOOL`, or `PYTHON_TOOL_PLAIN` under `--sandbox-available`), not
  the tools a row brings; the scorer is the answer's value against `answer`. Missing, and a prerequisite of stage 1: a row loader for
  each bed, the tools of each row put in the system turn by the template, and a parser score (S1-S5) beside the answer score.
  Built 2026-12-01: the row loader and the scorers `parse_json`, `parse_python`, `tool_call`, `code_output` in `tools/igc/suite_score.py`
  (a row's `tools` rendered beside what the arm offers; rows with tools under `--native-tool` are refused, no dispatcher yet).
- No record counts a grammar error. The one case on record I found is a comment in `tools/igc/external_bench.py` (line 74): "on 3674
  the model wrote `{"name":"run_python","arguments":{"code":...}}`", the JSON form where the template asks for its XML-like form; the
  model of that run is not stated there.

### How a grammar mask maps onto the channel: two routes, ordered by how much of the engine changes

**Route (a), the skeleton as DAGs, no patch change.** The finite parts of a block are known text: the tool wrapper read from the
template, the function name once chosen, the parameter names of its schema, the quotes, brackets, `</parameter>`, the closing
`</tool_call>`. Each is a `ValueDag` plan (any tokenization, pruned); a slot the model fills (an argument's value) is left free
between two plans, or, when the schema makes it a small finite set (an `enum`, a `boolean`), it is a `ValueDag.union` of its
spellings. This is the step after the Tools ruling of 2026-12-01 (software writes every part of a call it can fill exactly, as forced
tokens recorded as software's; the model decodes only the slots that need its judgement). What it needs from the protocol: the
block's opening tokens added to `triggers`, so an ask follows them. It cannot constrain the inside of an unbounded slot (a code
string, a JSON object value).

**Route (b), a block mode, a protocol and patch change.** For a slot with a grammar (Python, a JSON value under a sub-schema): from the
block's opening to its close, the plan holds a grammar state, and at every token the allowed set is the tokens whose piece keeps the
text a viable prefix of the language. Costs and limits, each with its source:
- **The size of a mask.** 248,320 logit rows. Inside a JSON string or a Python comment nearly every token is allowed; at a structural
  point a few are. So the message carries the smaller of the two sets (allow or ban), per token.
- **Time.** The shim waits for a plan up to `MIP_CHANNEL_MS` (default 50 ms) and goes on unsteered when it is late; the measured
  decode on the RTX 5060 Ti is 124-154 tok/s total, 22.6-37.4 per slot (`docs/benchmarks.md`), i.e. about 27-44 ms a token per slot.
  A mask computed in the service and sent over the socket at every token must fit inside that. XGrammar reports under 40 µs a token
  for JSON Schema and CFG JSON, under 200 µs for XML and a Python DSL (Llama-3.1, about 128k vocabulary; §4.1), which says the
  computation can fit; the socket and the JSON encoding of a set of up to ~124k ids per token are not measured and may not. The
  shim's own `tokprob` pass over 248,320 ids costs +0.50 to +1.6 ms a token (README, measured). A mask kept in the shim (the grammar
  state there, the service sending only the grammar once) is the alternative, a larger engine change.
- **vLLM.** `tir4b.BIAS_MAX = 1024`: vLLM 0.33's sampler kills the engine on a `logit_bias` over 1,024 tokens (#307). A vocabulary-wide
  ban is far over it, so route (b) cannot go through `logit_bias` on vLLM; a rule for it goes into `tir4b.vllm_refusal` first (a block
  plan whose set exceeds the cap is refused in the replay, counted `vllm_refused`). On vLLM the route is the engine's own structured
  output, which is per request, not per block (a comparison arm, section 3).
- **llama.cpp's own grammar sits beside the shim.** At `1deefcca3` the grammar is applied by rejection: the chain samples, the
  sampled token is checked against the grammar, and only if it fails are the logits reset and the grammar applied before the chain
  (`common_sampler_sample`, `common/sampling.cpp` 648-688). MIP's shim is at the head of the chain, so the two can coexist; the shim's
  `cand` signal sends nothing on a grammar resample (README). A block plan of MIP and an engine grammar must not both be on one
  request (two masks, two records of which tokens were software's).
- **The arbiter** (`stream_detect.Arbiter`, read): a hard plan (a value whose first character is written, rule 4) or a queued plan
  (rule 5) defers a loop's action to the plan's end; a soft plan not yet begun (rule 6) lets the action go on and is dropped. A block
  plan has no fixed end, so as a hard plan it would hold back a loop close for as long as the block runs. It is therefore a plan state
  of its own that is treated as rule 6: the loop's action goes on, the block plan is dropped and counted (section 5).

---

## 2. The failure cases, stated without any set's wording

Each is a property of the text the model wrote, read by a parser, never by a reader of meaning. Each is split by **where** the block
is (inside the thinking, after `</think>`), and every count is by distinct question and family, with the denominator: answers that
opened at least one block of that kind, and blocks opened.

| Case | Stated | How a control first pass counts it |
|---|---|---|
| S1. JSON that does not parse | A block meant as JSON (a fence tagged `json`, a JSON answer the question asks for, a tool argument the schema types as an object or a list) is not one JSON value | the block's text taken from the model's own format; `json.loads` fails |
| S2. JSON that breaks its schema | It parses, but a required key is missing, a value has the wrong type, a key is present that the schema forbids, a value is outside an `enum` or a bound | a validator of the schema given; **`jsonschema` is a new dependency (a conversation first)**; until then a hand checker of the subset the set uses, written from JSON Schema's specification, tested against the official test suite |
| S3. A tool call that breaks its own format | The wrapper of the model's format is not well formed (a tag not closed, the JSON form written where the template asks for its own), the function is not among the tools given, a parameter is not in its schema, a required parameter is missing | the format read from the chat template by rendering a sample call (never a per-model handler); a parser of that rendered form; the tools' schemas |
| S4. Python that does not parse | A block meant as Python fails `ast.parse` (a `SyntaxError` or an `IndentationError`), apart from errors at run time | `ast.parse` on the block's text; no execution, so safe on this PC |
| S5. A block left unclosed | A fence or a `<tool_call>` is opened and its close never comes before `</think>` (for a block in the thinking) or the end of the turn | from the text; a block cut by `length` is reported apart from one the model left open and moved on from (the finish kind); **a block left open because MIP closed the thinking inside it (a loop close's `</think>` inside an open fence) is counted against the close, not the model** |

SynCode's measurement is a reminder of what a parser count can hide: every error SynCode left on Python and Go was a program the model
did not finish inside the token limit (§6.3); here there is no cap (`AGENTS.md`, full context), so S5 is read with the finish kind.

---

## 3. Prior work to read before building

| Work | What it does (as read) | Numbers read | Licence of the code | Where MIP differs |
|---|---|---|---|---|
| **XGrammar** (Dong et al., arXiv 2411.15100, v3 2025-05-12, MLSys 2025) | A byte-level pushdown automaton; the vocabulary split into context-independent tokens (masks precomputed per automaton node, an adaptive cache) and context-dependent ones checked at run time; a persistent stack (rollback in constant time); grammar work overlapped with the GPU (§3) | under 1 % context-dependent (1,134 of 128k, Llama-3.1, JSON), cut 90 % to 120 by context expansion; cache 160 MB -> 0.46 MB; under 40 µs a token for JSON Schema and CFG JSON, under 200 µs for XML and a Python DSL (§3.1-§4.1); ablation 65.776 ms -> 0.018 ms a token (Table 3) | Apache-2.0 | A whole-output grammar; inside a block only through its structural tags (next row) |
| **XGrammar structural tags** (repo `docs/structural_tag/structural_tag.md`) | `triggered_tags`: "the model should be free to emit normal text, but switch into a structured region after seeing a trigger"; `tag` = begin + content + end; content may be a `json_schema`, a `grammar`, `any_text`; token-level variants | none | Apache-2.0 | **Switching on and off inside a block is already here**, hard, per request, in the engine |
| **SynCode** (Ugare et al., arXiv 2403.01632, v4 2024-11-06) | An LR(1) parser on the partial program; the remainder the lexer has not closed; "accept sequences" of terminals; a "DFA mask store" from (DFA state, terminal sequence) to a vocabulary mask, built offline; sound (Theorem 1), complete for long enough accept sequences (Theorem 2); indentation tracked apart for Python (§4) | JSON-Mode-Eval (100): syntax errors 98 -> 0 (Llama-2-7B-chat), 59 -> 0 (Gemma2-2B-it), Table 1; HumanEval Python 271 -> 15, 36 -> 3, 291 -> 2; MBXP Python 78 -> 4, 28 -> 2, 148 -> 5 (Table 3); standard runs had errors in about 6 % of Python samples; a mask store takes about 380-603 s and 1.06-1.87 GB (Table 5) | MIT | Whole output; its JSON errors were mostly "natural language before and after the JSON" (§6.1), which a block-only constraint leaves alone by design |
| **llama.cpp GBNF and the lazy grammar** (`grammars/README.md`; source at `1deefcca3`) | GBNF rules; `json_schema` converted to a grammar; `grammar_lazy` with `grammar_triggers` (token, word, pattern, full pattern): the grammar waits for a trigger, then replays the trigger's tokens into it (`llama_grammar_accept_impl`). **Once triggered it never waits again** (`awaiting_trigger` is set only at init); **a lazy grammar is not applied while the reasoning budget sampler is active** (`grammar_should_apply`); an end-of-generation token with a non-empty stack aborts (`GGML_ABORT`); the tool-call path of the server sets the triggers (`server-common.cpp` 1334-1340) | the README warns of slow sampling for chains of `x?` | MIT | **On only, never off again, not inside the thinking, hard.** It is the zero-build comparison arm for tool calls after the thinking |
| **Outlines** (Willard, Louf, arXiv 2307.09702, v4 2023-08-19) | Generation as transitions of a finite-state machine from a regular expression; an index from the machine's states to vocabulary tokens; extended to CFGs (abstract only; the PDF did not extract) | none read | Apache-2.0 | Whole output |
| **llguidance** (`%llguidance` in llama.cpp, `common/sampling.cpp` 219) | A Lark grammar engine llama.cpp can be built with (`LLAMA_LLGUIDANCE=ON`) | not read | MIT | Whole output, per request |
| **CRANE** (Banerjee et al., arXiv 2502.09061, v4 2025-09-05, ICML 2025) | Generation starts free; when the start delimiter appears the constrained decoder is on with `S1·G·S2`; at the end delimiter it is off again (Algorithm 1). Shows that a restrictive output grammar lowers what a constant-depth model can compute (Prop. 3.1, finite languages only) and that the reasoning-augmented grammar keeps it (Prop. 3.3) | GSM-Symbolic, Qwen2.5-1.5B: free 26 % accuracy / 90 % parse, constrained 22 / 97, CRANE 31 / 100; Qwen2.5-Math-7B 29 / 82, 29 / 99, 38 / 94 (Table 1); FOLIO with SynCode as the backend | not checked | **The same on/off idea, with delimiters the prompt asks the model to write**, hard inside |
| **"Let Me Speak Freely?"** (Tam et al., arXiv 2408.02442, v3 2024-10-14) | Format restrictions (JSON, XML) against free answers: reasoning drops, more for stricter formats (abstract only) | none read | - | The reason the whole answer is never locked |

**What is left that MIP claims, said plainly.** Switching a grammar on inside a block and off after it is published and built
(XGrammar's structural tags, CRANE, llama.cpp's lazy grammar on the way in). What MIP-Syntax adds, each to be shown, not assumed:
(1) **inside the thinking**, where the Sandbox's blocks are and where llama.cpp's lazy grammar is off; (2) **soft, with no dead end:**
a token outside the grammar is never forced in place of the model's own candidates (section 5), where all the works above mask hard;
(3) **one decision with the anti-loop and the other modules** through the arbiter, so a block plan never holds back a loop close;
(4) **any engine through the channel's operations**, with the block's format read from the model's own template; (5) **every token
software removed or forced is in the record**, and the answer's class says so. **Code reuse:** none planned; if any is, every
candidate above with a licence read is permissive (Apache-2.0, MIT) and would be recorded in `third_party/`; linking any of them is a new
dependency and needs a conversation first (`AGENTS.md`, "Code from other projects"). CRANE's code licence was not checked.

**Comparison arms that need no build:** llama.cpp's request `json_schema` / `grammar` (whole output: on a thinking model it locks the
thinking too, so it is outside the developer's definition and a comparison only), and its lazy grammar through the chat path with tools
(the tool call after the thinking). Whether `/completion`, which tir4b posts to, takes `grammar_lazy` and `grammar_triggers` as raw
fields was not checked.

---

## 4. Test beds and the first measurement

**Beds** (each scored by a parser; no reader is needed for S1-S5, the API reader still reads any written answer a bed's score rests on,
`AGENTS.md`). None of these sets is opened yet and none is in the repo except LiveCodeBench; the repo names no tool-call set.

| Bed | Candidate | What was read about it | Note |
|---|---|---|---|
| JSON under a schema | JSONSchemaBench (epfl-dlab; Hugging Face `epfl-dlab/JSONSchemaBench`) | its README: subsets GlaiveAI-2K 1,707 (function call; 13 unsatisfiable, ceiling 1,694), Github-Trivial 444, Github-Easy 1,943, Snowplow 403, Github-Medium 1,976, Kubernetes 1,064, Github-Hard 1,240, Github-Ultra 164, WashingtonPost; **no licence in GitHub's metadata** | waits on the licence (section 6) |
| JSON, small | JSON-Mode-Eval (100), SynCode's set | its count, from the SynCode paper | not opened |
| Tool calls | BFCL (Berkeley Function Calling Leaderboard, in `ShishirPatil/gorilla`, Apache-2.0) | the licence only | not opened; the tools rendered by the 4B's own template |
| Python | LiveCodeBench rows (`tools/igc/lcb_score.py`, already used) | in the repo | parse-only scoring on this PC; correctness needs the tests run, on a VM or in `--box` |
| Python in the thinking | the Sandbox arms' stored answers (`results/sandbox-available/`, the session-3 arms p3 `--sandbox-available tool` and p4 `--execute --sandbox-available fence`) | in the repo / `mip-work` | stage 0 |

HumanEval is left out: on record 38 of 38 both arms (`docs/benchmarks.md`), a suite the model nearly aces (`AGENTS.md`). Every question
is split by a hash fixed before anything is read (sha256 of the bed's own question id, the arm half and the final half), as the
2026-11-26 line of testing asks.

**Stage 0, CPU only, the reach number.** A census of every stored 4B answer that opened a block or a tool call: S1-S5 by distinct
question and family, in the thinking and after it. Located so far: `results/bed4/m1-final.txt` (session 3's m1, 303 answers, 11
MATH-500 L1-4 questions, **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**) counts `model opened a block` 41 in arm `fence`, 45 in `best`,
46 in `best-route`, 18 in `open-cr`, and `tool call` 2 in arm `tool`; its records are the pull `l4-session3/pull-m1/pc.tar.gz`, not
found on disk in this read. On the PC: `mip-work/a100/pc/r10smoke4070-c/records.json`, 1 answer with 2 blocks. These are mathematics
questions, where a block is the model's choice, not JSON or code questions; they show whether the 4B's own blocks break, not the rate
on the beds. This is the number that orders the work; with zero cases the live control pass is the census.

**Stage 1, a length probe.** No 4B NVFP4 answer length is measured on JSON, tool or code questions. So the first live stage is 10
questions of each bed x 1 seed, control only, on the RTX 5060 Ti at `-np 4`; it measures tokens per answer, and the minutes of stage 2
are computed from it and the speed table. For scale only, not an estimate: hard mathematics rows ran about 20k tokens an answer
(round 9, 443k tokens on 11 rows x 2 seeds, `AGENTS.md`'s example).

**Stage 2, control's first pass.** For each bed, 100 questions of the arm half x 2 seeds, T 0.6, full context: 600 answers. The
reason for 100: the smallest sign test that passes needs at least 5 discordant questions all one way (one-sided p = 0.031), and a
pair of seeds finds a question with an error with probability 1 - (1 - p)^2; at p = 6 %, the share of Python samples with a syntax
error in SynCode's standard runs (other models, §6.3, used here for sizing only, not as the 4B's rate), that is 11.6 %, so 100
questions give about 12 questions with room. Minutes = answers x tokens per answer (stage 1) / total tok/s at the slots in flight
(RTX 5060 Ti: 124 at np 4, 144 at np 6, 154 at np 8; `docs/benchmarks.md`). **Hypothetical, not measured:** at 5,000 tokens an answer,
600 answers are 3.0M tokens, about 325 min at np 8; the real figure waits for stage 1. Rows with no S1-S5 case are where an arm has no
room; the arms run on the questions where control fails (the 2026-11-26 line).

**The nine-item report, draft for the control pass** (stage 1 its first stage; items 1 and 5 filled in again before stage 2):
1. **How many:** stage 1, 30 answers = 10 questions x 3 beds x 1 seed x 1 arm (control); stage 2, 600 answers = 100 questions x 3 beds
   x 2 seeds x 1 arm, only if stage 1 passes (the harness ran, the blocks were recorded, no answer lost).
2. **Sets:** JSONSchemaBench (subset chosen by hash across subsets; after its licence is cleared), BFCL (a hash-chosen slice of
   `BFCL_v4_simple_python.json`, one call to one function, listed in `berkeley-function-call-leaderboard/bfcl_eval/data` through
   `gh api`, not opened), LiveCodeBench (rows of `lcb_score`'s data).
3. **Difficulty:** as each set states it (JSONSchemaBench's subset name, LCB's difficulty).
4. **Kind:** JSON under a schema; a tool call in the model's own format; a Python program.
5. **Expected minutes:** not computable from a measurement yet; bounded by the 4B's full context; this stage exists to measure it. What
   could make it longer: one answer that runs to the full 262,144 tokens.
6. **Card:** RTX 5060 Ti, both arms' card (one arm here); nothing else heavy on it.
7. **Engine and build:** llama.cpp `1deefcca3` sm_89 `build-w4a8-mip`, 4B NVFP4 W4A8 (AxionML GGUF); label **4B NVFP4 W4A8 · llama.cpp+MIP
   · PC layer**; `-c 262144 -kvu -fa on --no-cache-idle-slots -np 4`, KV q8_0.
8. **What and why:** no mechanism; the purpose is the length of an answer on these beds and a first look at S1-S5, so stage 2 can be
   sized and the reach number can be stated.
9. **Flags** (tir4b's `run`, read from its argparse): `--rows <bed file>` (the rows), `--samples 1` (stage 2: 2), `--seed 1`, `--out`;
   `--channel` (the shim streams every token to the MIP service in the run; with no mechanism flag on, no plan is made, so it records
   and steers nothing); `--native-tool` on the tool bed (a tool in Qwen3.5's own format, answered by the run), which today offers only
   the fixed python tool, so the per-row tools are the prerequisite above; no `--execute` (no code runs); no `--max-tokens` (full
   context). The row loader and the parser score are new and listed with their own line once built.

---

## 5. The mechanism, stated before it is built

**Where a block opens and closes.** Read from the model's own data, never named per model: the fence ids (`Ids.fence`,
`fence_open_ids`) and the language tag that follows the fence (```` ```python ````, ```` ```json ````); the tool wrapper found by
rendering a sample call through the checkpoint's chat template (for the 4B: `<tool_call>`, `<function=`, `<parameter=`, and their
closes). The block opens at the first token past the opening and closes at the matching close; the constraint is off everywhere else.
A block in the thinking and one after `</think>` are told apart by the template's thinking marks (`think_close_id`); until the developer
rules on section 6 (a), only a block in the thinking is acted on. **A block with two readings gets v0 only:** a bare fence with no
language tag, or a tagged fence whose text may be something else (a program's output, pseudo-code, a table), is a notation with two
readings, and `AGENTS.md` allows no act there; the reader counts it and acts on nothing.

**The grammar's source.** For a tool call: the tools' schemas given in the request, read into the model's own rendered format (route a:
the skeleton; route b: a value typed as an object or a list as JSON under its sub-schema, a string value as any text that does not hold
the parameter's close). For a JSON block: the schema the question gives, else JSON's own grammar (RFC 8259, named from memory, to be opened before the reader is written). For Python: Python's
grammar of the interpreter the Sandbox runs, with indentation tracked (as SynCode does apart from the CFG). Each viable-prefix reader is
built from its specification and tested against an oracle that is not the code under test: `json.loads` and Python's `compile` on
complete texts, and every prefix of every valid text must read as viable (no false ban).

**Hard mask against soft bias: three variants, each its own arm.**
- **v0, count only:** the reader marks the first token where the block leaves the language; it acts on nothing (`acts=False`), as the
  Sandbox gate does. The replay and the census run this.
- **v1, soft (the General Style's candidate):** at each token of a block, the model's own candidates are found in the shim as a plan
  in `mode` raise finds them today (the plan's `cand` field, `[top_k, top_p]` = the request's 20 and 0.95); if some are in the grammar,
  those that would break it are banned for that one step (the kind `raise`: the model chooses among its own candidates that keep the
  grammar). **If none of its candidates is in the grammar, nothing is forced: the step is left to the model and counted `declined`,
  and the block's plan ends there** (the text has left the language, so no later prefix is viable; v0 goes on counting). This is the
  soft node of `ValueDag` carried over: the model can always leave, so there is no dead end and no token the model did not consider is
  put in.
- **v2, hard:** the mask at every step, as XGrammar and SynCode do; a step where no candidate is allowed forces the most probable
  allowed token (the kind `force`). A comparison arm, because it can force a token the model gave no weight to.
- **Route a (the skeleton forced):** the wrapper, the names and the structure tokens forced as software's, the slots free; measured
  as the Tools step of 2026-12-01 is, tokens decoded per call and right calls against the model writing the whole call.

The constants: `top_k` 20 and `top_p` 0.95 are the model card's sampler (tir4b's `SAMPLING`); no other number is set here. **The rule
of voice:** v0-v2 put no text into the stream, they only take tokens out; route a forces only the model's own format's tokens and the
schema's names.

**When the constraint and the model disagree, and the other modules.** The arbiter decides as for every module, with the block plan
as rule 6 (section 1): at any token a loop finding wins, the block plan is dropped and counted, and the block is left as the model
wrote it (MIP does not complete the model's code). A loop inside a block (a line of code written again and again) is a token run, a
kind of the decide layer's own (`docs/plans/2026-11-10-decide-layer-design.md`), handled by that kind's rule, not by the grammar. If the
loop's action is a close of the thinking inside an open block, the S5 it leaves is counted against the close (section 2). A value plan of MIP-Math inside a block (a number in a JSON value) is allowed
only where the grammar allows that number. After `</think>` nothing acts until section 6 (a) is ruled.

**Engine points** (the seven of `AGENTS.md`): (1) the tokenizer and the chat template (the fence, the tool wrapper, the thinking
marks); (2) the logits before the sampler, through `probs` / `cand`, for v1's judgement; (3) the sampler chain, where the mask or ban
goes; (4) the slot's state, the block's grammar state per answer; (5) the finish reason, to tell an unclosed block from a cut one. Not
used: the drafter, the router. **What depends on the model:** the fence and tool tokens, the tool format, the thinking marks, all read
from its tokenizer and template. **Without the optional signals:** v1's judgement is the shim's own raise mode, which needs no signal;
without `probs` and the `cand` signal the record lacks the candidates' probabilities at each banned step (the touch's check in the gate
then rests on the parser alone); v2 and route a need none.

**Protocol change for route (b):** a block plan that does not end at a DAG's end but at the block's close, with a per-token allow or ban
set (the smaller), or a grammar sent once and run in the shim. Either changes the patch, so Gate 1 is run again on it before any live
run, and the preflight with the flag alone and with the stack (`AGENTS.md`, "The merged tree is checked as a whole").

**Gate, in order.**
1. Simulation: v0's reader on every stored block and on generated valid and invalid texts: no valid prefix read as broken (0 false
   bans), every S1-S5 in the census caught where the parser says the text broke; `vllm_refused` 0.
2. A fork test at the first broken token of control's failures (the arm half): does v1 keep the block in the grammar, and does the model
   go on to a right result.
3. A paired live run, v1 against control on the same card, rows and seeds: grammar errors fall by distinct question (a lead of at least
   2, one-sided sign test p < 0.05); **no right answer turned wrong** (for JSON and tool calls, the parse-and-schema score and any
   written answer through the API reader; for Python, correctness needs the tests run: on a VM, or in `--box` with the developer's
   approval); tokens against control, with the cause (the act, or path noise before the first act). v2 and route a as their own arms.
4. Every touch: each banned step checked again by an independent parser (the text with the banned token appended does break the
   grammar; the text with the chosen token does not), split by answers that finished right and wrong.
5. The best variant chosen on the arm half, confirmed on the final half and a fresh set.

---

## 6. What waits on the developer

a. **After `</think>`.** The 4B writes its tool calls, and a JSON answer, after its thinking, where nothing is steered (ruled
   2026-11-29); the shim clears its bias there. Is a grammar inside a tool call or a JSON answer after the thinking allowed, as the
   Tools ruling of 2026-12-01 already lets software force a call's skeleton? Until then only blocks in the thinking are in scope.
b. **A grammar engine: reuse or build.** XGrammar (Apache-2.0), llguidance (MIT, already an option of llama.cpp's build), SynCode (MIT)
   against MIP's own readers; and `jsonschema` as a validator. Each is a new dependency.
c. **Route (b)'s protocol and patch change** (Gate 1 again), against route (a) alone, which needs only the triggers.
d. **The beds:** JSONSchemaBench's licence (none in GitHub's metadata), and which tool-call set (the repo names none; BFCL is a
   candidate).
e. **Running model code** for Python's "no right answer turned wrong": the VM, or `--box` on this PC.
f. **The order:** the ruled order is coding through MIP-Sandbox next; MIP-Syntax's Python blocks in the thinking are the Sandbox's
   blocks, so it can ride on that work's runs; whether it goes with it or after it.

---
---

# MIP-Syntax: ไวยากรณ์ที่เปิดเฉพาะในบล็อกโค้ดหรือบล็อกเครื่องมือ (แผน, 2026-12-01)

**สถานะ** เป็นแผน ยังไม่มีโค้ด ยังไม่ได้รัน เป็นแถวโมดูล **MIP-Syntax** ของแผนหลัก (`docs/plans/2026-11-25-math-master-plan.md`
หัวข้อ "MIP's modules") ตามคำของผู้พัฒนา "แก้ปัญหา LLM เขียนโค้ดหรือ JSON/Tool arguments ผิดไวยากรณ์ โดยเปิด-ปิด constraint แบบ
dynamic เฉพาะช่วง code/tool block ไม่ล็อกทั้งคำตอบ" **ยังไม่มีตัวเลขว่าเข้าถึงคำตอบผิดได้กี่ข้อ** ไม่มีรันไหนที่เก็บไว้แล้วนับความผิดไวยากรณ์
ตามกฎ "Evidence before mechanisms" สิ่งนี้จึงยังเป็นไอเดีย จนกว่าขั้น 0 ด้านล่างจะให้ตัวเลข เอกสารนี้ไม่เปลี่ยนกฎใดของ MIP

**ใครตรวจอะไร** ผมอ่าน `AGENTS.md` ตาราง "MIP's modules" ของแผนหลักกับย่อหน้า "Ruled 2026-12-01" ทั้งสาม, `tools/igc/mip_channel.py`,
`tools/igc/token_trie.py`, `tools/igc/sandbox_gate.py` (`fence_open_ids`), ส่วนของ `tools/igc/tir4b.py` ที่อ้างด้านล่าง,
`third_party/llama.cpp/README.md`, `docs/benchmarks.md` อ่านซอร์สของ llama.cpp เองที่ commit ที่ล็อกไว้ `1deefcca3` (`git show` ใน
`C:/AI/llama.cpp`: `common/common.h`, `common/sampling.cpp`, `src/llama-grammar.cpp`, `tools/server/server-common.cpp`) อ่าน
`chat_template.jinja`, `tokenizer.json`, `config.json` ของ checkpoint Qwen3.5-4B (`mip-work/q4b-hf`) ด้วยสคริปต์สามบรรทัด ไม่ได้โหลดโมเดล
อ่าน `structural_tag.md` ของ XGrammar จาก repo ผ่าน `gh api` **เปเปอร์อ่านผ่านตัวดึงหน้าเว็บที่สรุปให้ ไม่ได้เปิดอ่านเต็มแบบที่ baselines draft
ทำ:** XGrammar (arXiv HTML v3, §3-§4), SynCode (arXiv HTML v4 ครบสองครึ่ง, §4-§6 และภาคผนวก A), CRANE (arXiv HTML v4 อ่าน 100k ตัวอักษรแรก
จาก 118k ส่วนท้ายยังไม่ได้อ่าน) ส่วน Outlines, JSONSchemaBench และ "Let Me Speak Freely?" **อ่านแค่บทคัดย่อ** (PDF ของ Outlines ดึงข้อความไม่ออก)
ไลเซนส์มาจาก metadata ของ GitHub (`gh api repos/...`); ไฟล์ข้อมูลของ BFCL แค่ list ด้วย `gh api` ยังไม่ได้เปิด ทุกตัวเลขข้างล่างมีที่มากำกับ
ชื่อเดียวที่มาจากความจำ (RFC 8259) ทำเครื่องหมายไว้ ไม่ได้รันอะไรบน engine เลย

---

## 1. สิ่งที่ต่อยอดได้ สิ่งที่ยังไม่มี และ grammar ลงบน channel อย่างไร

### สิ่งที่มีแล้ว

| ชิ้น | ทำอะไรได้วันนี้ | อยู่ที่ |
|---|---|---|
| token channel | shim ส่งทุก token ที่รับ (`tok`) และถาม (`ask`) หลัง **trigger token** (seq >= 1) กับตอน sample แรกของ request (seq 0) service ตอบด้วย `plan`: DAG ของ token ที่อนุญาตต่อ node, `mode` force หรือ raise, node แบบ `soft`, `after_ban` (หนึ่ง step), `bias` ต่อ step (ค่าจำกัด), `dag_bias` (> 0: ดันขึ้นโดยไม่ ban อะไร); `back` มีในโปรโตคอลแต่ถูกปฏิเสธ (ไม่มี shim ไหนประกาศ และ state แบบ recurrent ของ 4B แบบ hybrid ตัดท้ายทิ้งไม่ได้) `probs: k` ส่ง top k ณ step ของ plan (`dist`) ให้ `Planner.on_dist` ตัดสิน plan เทียบกับตัวเลือกของโมเดลเอง shim รายงานชนิดของแต่ละ step ที่ steer (`raise`, `force`, `declined`) | หัวไฟล์ `mip_channel.py`; `third_party/llama.cpp/README.md` หัวข้อ "Protocol" |
| `ValueDag` | DAG บน offset ตัวอักษรของข้อความ มี edge สำหรับทุก token ใน **vocabulary ทั้งหมด** ที่ piece ของมันเป็นต้นของส่วนที่เหลือ ณ offset นั้น (เดินด้วย character trie ของทุก piece) ค่าจึงสะกดได้ทุกแบบการตัด token; node ที่ไปไม่ถึงปลายถูกตัดทิ้ง จึงไม่มี step ไหนที่ไม่เหลือ token ให้เลือก `union` กับ `build_many` รวมหลายตัวสะกดเป็น DAG เดียว `nodes_before` ให้ soft node | `token_trie.py` |
| soft node | ที่ soft node shim ban แค่ token ขึ้นต้นตัวเลขที่ node ไม่อนุญาต token อื่นใดก็จบ plan โดยไม่ steer นับเป็น `declined` ถ้ามี `dag_bias` ทั้ง plan เป็นแบบ soft: token นอก DAG จบมัน นี่คือ "ไม่มีทางตัน" ที่โมเดลยังเก็บไว้ | `mip_channel.py` `_advance` (บรรทัด 641), README S4 |
| การจับ fence | `Ids.fence`: ทุก id ที่ piece มี backtick สามตัว อ่านจาก tokenizer ครั้งเดียวต่อรัน; `fence_open_ids`: ตัวที่ piece หลังช่องว่างและขึ้นบรรทัดขึ้นต้นด้วยมัน; phase ของ tir4b `peek` (fence เปล่าเปิด python ไหม), `block` และ `--sandbox-open` (บังคับ fence อย่างเดียว ไม่มีประโยค) | `tir4b.py` 250, 1555-1585; `sandbox_gate.py` 213 |
| รูปแบบ tool ของโมเดล | `--native-tool` ใส่ tool ใน system turn ตาม template ของ checkpoint; `</tool_call>` อ่านเป็น token และโค้ดของการเรียกเอาจากข้อความตั้งแต่ `<tool_call>` ตัวสุดท้าย | `tir4b.py` 56-70, 276, 1508-1518 |
| อ่าน chat template ไม่ตั้งชื่อเอง | `think_close_id`, `end_of_turn_id` render template ที่มีอยู่เพื่อหา `</think>` กับจุดจบ turn | `tir4b.py` 165-225 |
| arbiter | `stream_detect.Arbiter`: สิ่งที่ตรวจเจอใน step เดียวกลายเป็น action เดียวตาม `ORDER`; **ค่าที่กำลัง steer หรือ plan ที่รอคิวจะเลื่อน action ไปถึงปลาย plan** | แผนหลัก S9 |

อ่านจาก checkpoint 4B: `<tool_call>` คือ id 248058 และ `</tool_call>` คือ 248059 แต่ละตัว **เป็น token เดียว ไม่ได้ติดป้าย special**;
`<think>` 248068, `</think>` 248069 `tokenizer.json` มี 248,070 รายการ; `text_config.vocab_size` ใน `config.json` คือ 248,320 ซึ่งเป็นแถว logit
ที่ shim เห็น (ตรงกับ "248,320 ids" ใน README) 250 แถวที่เกินมาไม่อยู่ใน tokenizer **argument ของ tool ใน 4B ไม่ใช่ JSON:** template ขอรูป
`<tool_call>\n<function=NAME>\n<parameter=KEY>\nvalue\n</parameter>\n...</function>\n</tool_call>` ค่าเขียนดิบเมื่อเป็นสตริง และผ่าน
`tojson` เฉพาะเมื่อเป็น mapping หรือ list (`chat_template.jinja` บรรทัด 53, 112-127) template เดียวกันบอกว่า "You may provide optional
reasoning for your function call in natural language BEFORE the function call, but NOT after"

### สิ่งที่ยังไม่มี

- ไม่มี grammar แบบใดใน MIP: ไม่มีตัวอ่าน JSON ที่รู้ว่า prefix ไหนยังไปต่อได้ ไม่มีตัวอ่าน schema ไม่มี parser ของ Python แบบทีละส่วน
- โปรโตคอลไม่มีโหมดต่อ token plan เริ่มได้แค่ตอน ask, ask เกิดแค่หลัง trigger token และ plan เป็น DAG **จำกัด** ที่จบที่ node ปลาย grammar
  ไม่มีขอบเขต ต้องมี mask ทุก token ของบล็อก ตราบที่บล็อกยังเขียนอยู่
- ไม่มีอะไรหลัง `</think>`: shim ล้าง bias ที่ `</think>` และผู้พัฒนาตัดสินเมื่อ 2026-11-29 ว่าไม่ steer อะไรหลังจากนั้น **4B เรียก tool หลังจบ
  thinking** (template ข้างบน; tool route ใน `docs/sandbox.md`: "Calls inside the thinking: 0 of 27 (GPQA), 0 of 16 (SuperGPQA), 0 on MATH
  long; every call came after `</think>`" ซึ่งเป็น Flash-Next บน Strata) และคำตอบสุดท้ายที่เป็น JSON ก็อยู่หลังเช่นกัน **วันนี้จึงเอื้อมถึงได้แค่
  บล็อกที่โมเดลเขียนในช่วง thinking:** Python ใน fence ของ Sandbox และ tool call ในกรณีที่โมเดลเขียนก่อน `</think>` (tir4b บันทึกเป็น
  `tool in thinking`) ดูหัวข้อ 6
- ยังไม่มี harness สำหรับชุดเหล่านี้ `tir4b.prompt_text` ต่อ `MATH_TAIL` (`\boxed{}`) ให้แถว `stdmath` และส่ง `question` ของแถวอื่นไปตามเดิม;
  `--native-tool` เสนอ tool ตายตัวตัวเดียว (`PYTHON_TOOL` หรือ `PYTHON_TOOL_PLAIN` เมื่อมี `--sandbox-available`) ไม่ใช่ tool ที่แต่ละแถวนำมา;
  ตัวให้คะแนนเทียบค่าของคำตอบกับ `answer` ที่ขาดอยู่และเป็นเงื่อนไขก่อนขั้น 1: ตัวโหลดแถวของแต่ละชุด, tool ของแต่ละแถวใส่ใน system turn ผ่าน
  template, และคะแนนจาก parser (S1-S5) ข้างคะแนนคำตอบ
  สร้างแล้ว 2026-12-01: ตัวโหลดแถวและตัวให้คะแนน `parse_json`, `parse_python`, `tool_call`, `code_output` ใน `tools/igc/suite_score.py`
  (`tools` ของแถว render ข้าง tool ที่แขนเสนอ; แถวที่มี tool ภายใต้ `--native-tool` ถูกปฏิเสธ เพราะยังไม่มี dispatcher)
- ไม่มีบันทึกไหนนับความผิดไวยากรณ์ กรณีเดียวที่เจอคือคอมเมนต์ใน `tools/igc/external_bench.py` (บรรทัด 74): "on 3674 the model wrote
  `{"name":"run_python","arguments":{"code":...}}`" คือเขียนรูป JSON ในที่ที่ template ขอรูปคล้าย XML ของตัวเอง ที่นั่นไม่ได้ระบุว่าเป็นโมเดลอะไร

### grammar mask ลงบน channel อย่างไร: สองทาง เรียงตามว่าต้องแก้ engine มากแค่ไหน

**ทาง (a) โครงเป็น DAG ไม่ต้องแก้ patch** ส่วนที่จำกัดของบล็อกคือข้อความที่รู้อยู่แล้ว: ตัวห่อ tool ที่อ่านจาก template, ชื่อฟังก์ชันเมื่อเลือกแล้ว,
ชื่อ parameter ใน schema, เครื่องหมายคำพูด, วงเล็บ, `</parameter>`, `</tool_call>` ปิดท้าย แต่ละอันเป็น plan แบบ `ValueDag` (ตัด token ได้ทุกแบบ
และตัด node ตันทิ้ง) ช่องที่โมเดลเติม (ค่าของ argument) ปล่อยว่างระหว่างสอง plan หรือถ้า schema ทำให้เป็นเซตเล็กจำกัด (`enum`, `boolean`)
ก็เป็น `ValueDag.union` ของตัวสะกด นี่คือขั้นต่อจากคำตัดสินเรื่อง Tools วันที่ 2026-12-01 (software เขียนทุกส่วนของการเรียกที่เติมได้แน่นอน เป็น
forced token ที่บันทึกว่าเป็นของ software; โมเดล decode แค่ช่องที่ต้องใช้วิจารณญาณ) สิ่งที่ต้องการจากโปรโตคอล: เพิ่ม token เปิดบล็อกเข้า
`triggers` ให้มี ask ตามหลัง ทางนี้คุมข้างในช่องที่ไม่มีขอบเขตไม่ได้ (สตริงโค้ด, ค่า object ของ JSON)

**ทาง (b) โหมดบล็อก ต้องแก้โปรโตคอลและ patch** สำหรับช่องที่มี grammar (Python, ค่า JSON ตาม sub-schema): ตั้งแต่เปิดบล็อกถึงปิด plan
ถือ state ของ grammar และทุก token เซตที่อนุญาตคือ token ที่ piece ของมันทำให้ข้อความยังเป็น prefix ที่ไปต่อได้ของภาษานั้น ต้นทุนและข้อจำกัด
พร้อมที่มา:
- **ขนาดของ mask** 248,320 แถว logit ในสตริง JSON หรือคอมเมนต์ Python แทบทุก token ได้รับอนุญาต ที่จุดโครงสร้างมีไม่กี่ตัว ข้อความจึงส่ง
  เซตที่เล็กกว่า (allow หรือ ban) ทุก token
- **เวลา** shim รอ plan ได้ถึง `MIP_CHANNEL_MS` (ค่าเริ่ม 50 ms) และไปต่อแบบไม่ steer ถ้าช้า ความเร็ว decode ที่วัดบน RTX 5060 Ti คือ
  124-154 tok/s รวม, 22.6-37.4 ต่อ slot (`docs/benchmarks.md`) คือราว 27-44 ms ต่อ token ต่อ slot mask ที่คำนวณใน service แล้วส่งผ่าน socket
  ทุก token ต้องเข้าอยู่ในนั้น XGrammar รายงานต่ำกว่า 40 µs ต่อ token สำหรับ JSON Schema และ CFG JSON, ต่ำกว่า 200 µs สำหรับ XML และ Python
  DSL (Llama-3.1, vocabulary ราว 128k; §4.1) แปลว่าการคำนวณเข้าได้ แต่ socket กับการเข้ารหัส JSON ของเซตที่อาจถึงราว 124k id ต่อ token ยังไม่ได้วัด
  และอาจไม่เข้า การคำนวณ `tokprob` ของ shim เองบน 248,320 id กิน +0.50 ถึง +1.6 ms ต่อ token (README, วัดแล้ว) ทางเลือกคือเก็บ mask ไว้ใน
  shim (state ของ grammar อยู่ที่นั่น service ส่ง grammar ครั้งเดียว) ซึ่งแก้ engine มากกว่า
- **vLLM** `tir4b.BIAS_MAX = 1024`: sampler ของ vLLM 0.33 ทำ engine ตายเมื่อ `logit_bias` เกิน 1,024 token (#307) ban ทั้ง vocabulary เกินไปไกล
  ทาง (b) จึงผ่าน `logit_bias` บน vLLM ไม่ได้ ต้องเพิ่มกฎใน `tir4b.vllm_refusal` ก่อน (plan บล็อกที่เซตเกินเพดานถูกปฏิเสธใน replay นับเป็น
  `vllm_refused`) บน vLLM ทางที่มีคือ structured output ของ engine เอง ซึ่งเป็นต่อ request ไม่ใช่ต่อบล็อก (arm เปรียบเทียบ หัวข้อ 3)
- **grammar ของ llama.cpp เองอยู่ข้าง shim** ที่ `1deefcca3` grammar ใช้แบบปฏิเสธ: chain sample ก่อน แล้วตรวจ token ที่ได้กับ grammar ถ้าไม่ผ่าน
  จึงรีเซ็ต logit แล้วใช้ grammar ก่อน chain (`common_sampler_sample`, `common/sampling.cpp` 648-688) shim ของ MIP อยู่หัว chain สองอย่างจึงอยู่
  ร่วมกันได้; สัญญาณ `cand` ของ shim ไม่ส่งอะไรตอน grammar resample (README) plan บล็อกของ MIP กับ grammar ของ engine ต้องไม่เปิดพร้อมกันใน
  request เดียว (สอง mask, สองบันทึกว่า token ไหนเป็นของ software)
- **arbiter** (`stream_detect.Arbiter`, อ่านแล้ว): plan แบบแข็ง (ค่าที่เขียนตัวอักษรแรกไปแล้ว, กฎ 4) หรือ plan ที่รอคิว (กฎ 5) เลื่อน action
  ของ loop ไปถึงปลาย plan; plan แบบ soft ที่ยังไม่เริ่ม (กฎ 6) ปล่อยให้ action ทำต่อแล้วทิ้ง plan plan บล็อกไม่มีปลายตายตัว ถ้าเป็น plan แบบแข็ง
  มันจะกั้นการปิด loop ไว้ตลอดที่บล็อกยังเขียนอยู่ จึงเป็นสถานะ plan ของตัวเองที่ถูกปฏิบัติแบบกฎ 6: action ของ loop ทำต่อ plan บล็อกถูกทิ้งและถูกนับ
  (หัวข้อ 5)

---

## 2. กรณีที่ผิด เขียนโดยไม่ใช้ถ้อยคำของชุดข้อมูลใด

แต่ละกรณีเป็นคุณสมบัติของข้อความที่โมเดลเขียน อ่านด้วย parser ไม่ใช่ตัวอ่านความหมาย แต่ละกรณีแยกตาม **ที่อยู่** ของบล็อก (ใน thinking, หลัง
`</think>`) และทุกการนับนับเป็นจำนวนคำถามที่ไม่ซ้ำและ family พร้อมตัวหาร: คำตอบที่เปิดบล็อกชนิดนั้นอย่างน้อยหนึ่งบล็อก และจำนวนบล็อกที่เปิด

| กรณี | นิยาม | control รอบแรกนับอย่างไร |
|---|---|---|
| S1. JSON ที่ parse ไม่ได้ | บล็อกที่ตั้งใจเป็น JSON (fence ที่ติด `json`, คำตอบ JSON ที่คำถามขอ, argument ที่ schema กำหนดเป็น object หรือ list) ไม่ใช่ค่า JSON ค่าเดียว | ดึงข้อความบล็อกจากรูปแบบของโมเดลเอง; `json.loads` ล้ม |
| S2. JSON ที่ผิด schema | parse ได้ แต่ขาด key ที่ required, ค่าผิดชนิด, มี key ที่ schema ห้าม, ค่านอก `enum` หรือนอกขอบ | validator ของ schema ที่ให้มา; **`jsonschema` เป็น dependency ใหม่ (ต้องคุยก่อน)** ระหว่างนี้ใช้ตัวตรวจที่เขียนเองเฉพาะส่วนที่ชุดใช้ เขียนจากสเปก JSON Schema และทดสอบกับ test suite ทางการ |
| S3. การเรียก tool ที่ผิดรูปแบบของตัวเอง | ตัวห่อในรูปแบบของโมเดลไม่ครบ (tag ไม่ปิด, เขียนรูป JSON ในที่ที่ template ขอรูปของตัวเอง), ฟังก์ชันไม่อยู่ใน tool ที่ให้, parameter ไม่อยู่ใน schema, ขาด parameter ที่ required | รูปแบบอ่านจาก chat template โดย render การเรียกตัวอย่าง (ไม่มี handler ต่อโมเดล); parser ของรูปที่ render ได้; schema ของ tool |
| S4. Python ที่ parse ไม่ได้ | บล็อกที่ตั้งใจเป็น Python ล้มที่ `ast.parse` (`SyntaxError` หรือ `IndentationError`) แยกจาก error ตอนรัน | `ast.parse` บนข้อความบล็อก ไม่ได้รันโค้ด จึงปลอดภัยบนเครื่องนี้ |
| S5. บล็อกที่ไม่ได้ปิด | เปิด fence หรือ `<tool_call>` แล้วไม่มีตัวปิดก่อน `</think>` (บล็อกใน thinking) หรือก่อนจบ turn | จากข้อความ; บล็อกที่ถูกตัดด้วย `length` รายงานแยกจากบล็อกที่โมเดลปล่อยเปิดแล้วเขียนต่อไป (ชนิดการจบ); **บล็อกที่ค้างเปิดเพราะ MIP ปิด thinking ในบล็อก (`</think>` ของการปิด loop ตกในบล็อกที่เปิดอยู่) นับเป็นของการปิด ไม่ใช่ของโมเดล** |

ผลวัดของ SynCode เตือนว่าการนับด้วย parser ซ่อนอะไรได้: error ทุกตัวที่ SynCode เหลือบน Python และ Go คือโปรแกรมที่โมเดลเขียนไม่จบภายในเพดาน token
(§6.3) ที่นี่ไม่มีเพดาน (`AGENTS.md`, full context) S5 จึงอ่านคู่กับชนิดการจบ

---

## 3. งานก่อนหน้าที่ต้องอ่านก่อนสร้าง

| งาน | ทำอะไร (ตามที่อ่าน) | ตัวเลขที่อ่าน | ไลเซนส์ของโค้ด | MIP ต่างตรงไหน |
|---|---|---|---|---|
| **XGrammar** (Dong et al., arXiv 2411.15100, v3 2025-05-12, MLSys 2025) | pushdown automaton ระดับไบต์; แบ่ง vocabulary เป็น token ที่ไม่ขึ้นกับบริบท (mask คำนวณล่วงหน้าต่อ node ของ automaton, cache แบบปรับตัว) กับที่ขึ้นกับบริบท ตรวจตอนรัน; stack แบบ persistent (ถอยกลับเวลาคงที่); งาน grammar ซ้อนกับ GPU (§3) | ขึ้นกับบริบทต่ำกว่า 1 % (1,134 จาก 128k, Llama-3.1, JSON) ลด 90 % เหลือ 120 ด้วย context expansion; cache 160 MB -> 0.46 MB; ต่ำกว่า 40 µs ต่อ token สำหรับ JSON Schema และ CFG JSON, ต่ำกว่า 200 µs สำหรับ XML และ Python DSL (§3.1-§4.1); ablation 65.776 ms -> 0.018 ms ต่อ token (Table 3) | Apache-2.0 | grammar ทั้งคำตอบ; ในบล็อกได้ผ่าน structural tag เท่านั้น (แถวถัดไป) |
| **XGrammar structural tags** (repo `docs/structural_tag/structural_tag.md`) | `triggered_tags`: "the model should be free to emit normal text, but switch into a structured region after seeing a trigger"; `tag` = begin + content + end; content เป็น `json_schema`, `grammar`, `any_text` ได้; มีแบบระดับ token | ไม่มี | Apache-2.0 | **การเปิด-ปิดเฉพาะในบล็อกมีอยู่แล้วที่นี่** แบบแข็ง ต่อ request ใน engine |
| **SynCode** (Ugare et al., arXiv 2403.01632, v4 2024-11-06) | LR(1) parser บนโปรแกรมที่เขียนไม่จบ; ส่วนที่ lexer ยังไม่ปิด; "accept sequences" ของ terminal; "DFA mask store" จาก (DFA state, ลำดับ terminal) ไปเป็น mask ของ vocabulary สร้างล่วงหน้า; sound (Theorem 1), complete เมื่อ accept sequence ยาวพอ (Theorem 2); ตาม indentation แยกต่างหากสำหรับ Python (§4) | JSON-Mode-Eval (100): syntax error 98 -> 0 (Llama-2-7B-chat), 59 -> 0 (Gemma2-2B-it), Table 1; HumanEval Python 271 -> 15, 36 -> 3, 291 -> 2; MBXP Python 78 -> 4, 28 -> 2, 148 -> 5 (Table 3); รันปกติมี error ราว 6 % ของตัวอย่าง Python; mask store ใช้ราว 380-603 s และ 1.06-1.87 GB (Table 5) | MIT | ทั้งคำตอบ; error JSON ส่วนใหญ่ของมันคือ "natural language before and after the JSON" (§6.1) ซึ่ง constraint เฉพาะบล็อกตั้งใจปล่อยไว้ |
| **llama.cpp GBNF และ lazy grammar** (`grammars/README.md`; ซอร์สที่ `1deefcca3`) | กฎ GBNF; แปลง `json_schema` เป็น grammar; `grammar_lazy` กับ `grammar_triggers` (token, word, pattern, full pattern): grammar รอ trigger แล้วป้อน token ของ trigger เข้าไปซ้ำ (`llama_grammar_accept_impl`) **เมื่อ trigger แล้วจะไม่กลับไปรออีก** (`awaiting_trigger` ตั้งแค่ตอน init); **lazy grammar ไม่ถูกใช้ระหว่างที่ reasoning budget sampler ทำงาน** (`grammar_should_apply`); token จบการสร้างขณะ stack ไม่ว่างทำให้ abort (`GGML_ABORT`); เส้นทาง tool call ของ server เป็นตัวตั้ง trigger (`server-common.cpp` 1334-1340) | README เตือนว่า sample ช้าเมื่อใช้ `x?` ต่อกันยาว | MIT | **เปิดอย่างเดียว ไม่ปิดอีก, ไม่ทำงานใน thinking, แบบแข็ง** เป็น arm เปรียบเทียบที่ไม่ต้องสร้างอะไรสำหรับ tool call หลัง thinking |
| **Outlines** (Willard, Louf, arXiv 2307.09702, v4 2023-08-19) | มองการสร้างข้อความเป็นการเปลี่ยน state ของ finite-state machine จาก regular expression; index จาก state ไปเป็น token ของ vocabulary; ขยายไป CFG (อ่านแค่บทคัดย่อ; PDF ดึงข้อความไม่ออก) | ไม่ได้อ่าน | Apache-2.0 | ทั้งคำตอบ |
| **llguidance** (`%llguidance` ใน llama.cpp, `common/sampling.cpp` 219) | engine grammar แบบ Lark ที่ build รวมกับ llama.cpp ได้ (`LLAMA_LLGUIDANCE=ON`) | ไม่ได้อ่าน | MIT | ทั้งคำตอบ ต่อ request |
| **CRANE** (Banerjee et al., arXiv 2502.09061, v4 2025-09-05, ICML 2025) | เริ่มแบบอิสระ; เมื่อตัวคั่นเปิดปรากฏ ตัวถอดรหัสแบบมีข้อจำกัดเปิดด้วย `S1·G·S2`; ที่ตัวคั่นปิดก็ปิดอีกครั้ง (Algorithm 1) แสดงว่า grammar ผลลัพธ์ที่เข้มงวดลดสิ่งที่โมเดลความลึกคงที่คำนวณได้ (Prop. 3.1, เฉพาะภาษาจำกัด) และ grammar ที่เติมส่วนให้คิดรักษาไว้ได้ (Prop. 3.3) | GSM-Symbolic, Qwen2.5-1.5B: อิสระ 26 % ถูก / 90 % parse ได้, มีข้อจำกัด 22 / 97, CRANE 31 / 100; Qwen2.5-Math-7B 29 / 82, 29 / 99, 38 / 94 (Table 1); FOLIO ใช้ SynCode เป็น backend | ไม่ได้ตรวจ | **ไอเดียเปิด-ปิดแบบเดียวกัน โดยใช้ตัวคั่นที่ prompt ขอให้โมเดลเขียน** ข้างในแบบแข็ง |
| **"Let Me Speak Freely?"** (Tam et al., arXiv 2408.02442, v3 2024-10-14) | บังคับรูปแบบ (JSON, XML) เทียบกับคำตอบอิสระ: การให้เหตุผลตกลง ยิ่งรูปแบบเข้มยิ่งตกมาก (อ่านแค่บทคัดย่อ) | ไม่ได้อ่าน | - | เหตุผลที่ไม่ล็อกทั้งคำตอบ |

**สิ่งที่เหลือให้ MIP อ้างได้ พูดตรงๆ** การเปิด grammar ในบล็อกแล้วปิดหลังบล็อกมีตีพิมพ์และมีคนสร้างแล้ว (structural tag ของ XGrammar, CRANE, lazy
grammar ของ llama.cpp ในขาเปิด) สิ่งที่ MIP-Syntax เพิ่ม ซึ่งต้องพิสูจน์ ไม่ใช่สมมติ: (1) **ในช่วง thinking** ที่บล็อกของ Sandbox อยู่ และที่ lazy grammar
ของ llama.cpp ปิดอยู่; (2) **แบบ soft ไม่มีทางตัน:** ไม่บังคับ token นอก grammar แทนตัวเลือกของโมเดลเอง (หัวข้อ 5) ขณะที่ทุกงานข้างบน mask แบบแข็ง;
(3) **ตัดสินใจร่วมกับ anti-loop และโมดูลอื่น** ผ่าน arbiter ให้ plan บล็อกไม่กั้นการปิด loop; (4) **ใช้กับ engine ใดก็ได้ผ่าน operation ของ channel**
โดยอ่านรูปแบบบล็อกจาก template ของโมเดลเอง; (5) **ทุก token ที่ software เอาออกหรือบังคับอยู่ในบันทึก** และ class ของคำตอบบอกไว้ **การนำโค้ดมาใช้:**
ยังไม่มีแผน ถ้าจะใช้ ทุกตัวเลือกข้างบนที่อ่านไลเซนส์แล้วเป็นแบบ permissive (Apache-2.0, MIT) และต้องบันทึกใน `third_party/`; การ link ตัวใดก็เป็น
dependency ใหม่ ต้องคุยก่อน (`AGENTS.md` "Code from other projects") ไลเซนส์โค้ดของ CRANE ยังไม่ได้ตรวจ

**arm เปรียบเทียบที่ไม่ต้องสร้าง:** `json_schema` / `grammar` ใน request ของ llama.cpp (ทั้งคำตอบ: บนโมเดลที่คิดก่อนตอบมันล็อก thinking ด้วย จึงอยู่นอก
นิยามของผู้พัฒนา ใช้เปรียบเทียบเท่านั้น) และ lazy grammar ผ่านเส้นทาง chat ที่มี tools (tool call หลัง thinking) ยังไม่ได้ตรวจว่า `/completion`
ที่ tir4b ส่งไปรับ `grammar_lazy` กับ `grammar_triggers` เป็น field ดิบหรือไม่

---

## 4. ชุดทดสอบและการวัดครั้งแรก

**ชุดทดสอบ** (ให้คะแนนด้วย parser ทุกชุด S1-S5 ไม่ต้องใช้ตัวอ่าน แต่คำตอบที่เขียนออกมาซึ่งคะแนนของชุดพึ่งพายังต้องผ่าน API reader ตาม `AGENTS.md`)
ยังไม่ได้เปิดชุดไหนเลย และไม่มีชุดไหนอยู่ใน repo ยกเว้น LiveCodeBench; repo ไม่ได้ระบุชุด tool call ใดไว้

| ชุด | ตัวเลือก | อ่านอะไรเกี่ยวกับมันแล้ว | หมายเหตุ |
|---|---|---|---|
| JSON ตาม schema | JSONSchemaBench (epfl-dlab; Hugging Face `epfl-dlab/JSONSchemaBench`) | README ของมัน: GlaiveAI-2K 1,707 (function call; 13 อันไม่มีคำตอบที่เป็นไปได้ เพดาน 1,694), Github-Trivial 444, Github-Easy 1,943, Snowplow 403, Github-Medium 1,976, Kubernetes 1,064, Github-Hard 1,240, Github-Ultra 164, WashingtonPost; **metadata ของ GitHub ไม่มีไลเซนส์** | รอเรื่องไลเซนส์ (หัวข้อ 6) |
| JSON ขนาดเล็ก | JSON-Mode-Eval (100) ชุดของ SynCode | จำนวนจากเปเปอร์ SynCode | ยังไม่ได้เปิด |
| tool call | BFCL (Berkeley Function Calling Leaderboard ใน `ShishirPatil/gorilla`, Apache-2.0) | แค่ไลเซนส์ | ยังไม่ได้เปิด; tool render ด้วย template ของ 4B เอง |
| Python | แถว LiveCodeBench (`tools/igc/lcb_score.py` ใช้อยู่แล้ว) | อยู่ใน repo | ให้คะแนนแค่ parse บนเครื่องนี้; ความถูกต้องต้องรันเทสต์ บน VM หรือใน `--box` |
| Python ใน thinking | คำตอบที่เก็บไว้ของ arm Sandbox (`results/sandbox-available/`, arm ของ session 3 คือ p3 `--sandbox-available tool` และ p4 `--execute --sandbox-available fence`) | ใน repo / `mip-work` | ขั้น 0 |

ไม่เอา HumanEval: บันทึกไว้ 38 จาก 38 ทั้งสอง arm (`docs/benchmarks.md`) เป็นชุดที่โมเดลเกือบได้เต็ม (`AGENTS.md`) ทุกคำถามแบ่งด้วย hash ที่ตายตัว
ก่อนอ่านอะไร (sha256 ของ id คำถามของชุดเอง, ครึ่ง arm กับครึ่ง final) ตามแนวการทดสอบของ 2026-11-26

**ขั้น 0 ใช้ CPU อย่างเดียว ได้ตัวเลขการเข้าถึง** สำรวจทุกคำตอบ 4B ที่เก็บไว้ซึ่งเปิดบล็อกหรือเรียก tool: S1-S5 ตามจำนวนคำถามไม่ซ้ำและ family
ทั้งใน thinking และหลังจากนั้น ที่หาเจอแล้ว: `results/bed4/m1-final.txt` (m1 ของ session 3, 303 คำตอบ, คำถาม MATH-500 L1-4 จำนวน 11 ข้อ,
**4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**) นับ `model opened a block` ได้ 41 ใน arm `fence`, 45 ใน `best`, 46 ใน `best-route`, 18 ใน
`open-cr` และ `tool call` 2 ใน arm `tool`; บันทึกของมันคือไฟล์ดึง `l4-session3/pull-m1/pc.tar.gz` ซึ่งรอบนี้ยังหาบนดิสก์ไม่เจอ บนเครื่อง PC:
`mip-work/a100/pc/r10smoke4070-c/records.json` 1 คำตอบ 2 บล็อก ทั้งหมดเป็นคำถามคณิตศาสตร์ที่บล็อกเป็นทางเลือกของโมเดล ไม่ใช่คำถาม JSON หรือโค้ด
จึงบอกได้ว่าบล็อกของ 4B เองเสียไหม แต่ไม่ใช่อัตราบนชุดทดสอบ ตัวเลขนี้คือตัวที่จัดลำดับงาน ถ้ามีศูนย์กรณี การรัน control สดคือการสำรวจนั้นเอง

**ขั้น 1 วัดความยาว** ยังไม่เคยวัดความยาวคำตอบของ 4B NVFP4 บนคำถาม JSON, tool หรือโค้ด ขั้นสดแรกจึงเป็น 10 คำถามต่อชุด x 1 seed, control อย่างเดียว,
บน RTX 5060 Ti ที่ `-np 4` วัด token ต่อคำตอบ แล้วคำนวณนาทีของขั้น 2 จากค่านั้นกับตารางความเร็ว เพื่อให้เห็นสเกลเท่านั้น ไม่ใช่ค่าประมาณ:
แถวคณิตศาสตร์ยากใช้ราว 20k token ต่อคำตอบ (round 9, 443k token บน 11 แถว x 2 seed, ตัวอย่างใน `AGENTS.md`)

**ขั้น 2 control รอบแรก** แต่ละชุด 100 คำถามจากครึ่ง arm x 2 seed, T 0.6, context เต็ม: 600 คำตอบ เหตุผลของ 100: sign test ที่เล็กที่สุดที่ผ่าน
ต้องมีคำถามที่ผลต่างกันอย่างน้อย 5 ข้อไปทางเดียวกันหมด (p ข้างเดียว = 0.031) และสอง seed เจอคำถามที่มี error ด้วยความน่าจะเป็น 1 - (1 - p)^2 ที่
p = 6 % ซึ่งเป็นสัดส่วนตัวอย่าง Python ที่มี syntax error ในรันปกติของ SynCode (โมเดลอื่น, §6.3, ใช้แค่กำหนดขนาด ไม่ใช่อัตราของ 4B) ได้ 11.6 %
100 คำถามจึงให้ราว 12 ข้อที่มีที่ให้แก้ นาที = จำนวนคำตอบ x token ต่อคำตอบ (จากขั้น 1) / tok/s รวมที่จำนวน slot ที่วิ่งอยู่ (RTX 5060 Ti: 124 ที่
np 4, 144 ที่ np 6, 154 ที่ np 8; `docs/benchmarks.md`) **สมมติ ไม่ใช่ค่าวัด:** ที่ 5,000 token ต่อคำตอบ 600 คำตอบคือ 3.0M token ราว 325 นาทีที่
np 8; ตัวเลขจริงรอขั้น 1 แถวที่ไม่มีกรณี S1-S5 คือที่ที่ arm ไม่มีที่ให้แก้; arm รันบนคำถามที่ control ล้ม (แนวของ 2026-11-26)

**รายงานเก้าข้อ ฉบับร่างสำหรับ control รอบแรก** (ขั้น 1 เป็นขั้นแรกของมัน; ข้อ 1 และ 5 เติมใหม่ก่อนขั้น 2):
1. **จำนวน:** ขั้น 1 30 คำตอบ = 10 คำถาม x 3 ชุด x 1 seed x 1 arm (control); ขั้น 2 600 คำตอบ = 100 คำถาม x 3 ชุด x 2 seed x 1 arm
   เฉพาะเมื่อขั้น 1 ผ่าน (harness รันได้ บล็อกถูกบันทึก ไม่มีคำตอบหาย)
2. **ชุด:** JSONSchemaBench (subset เลือกด้วย hash ข้าม subset; หลังเคลียร์ไลเซนส์), BFCL (ส่วนที่เลือกด้วย hash จาก `BFCL_v4_simple_python.json`
   คือเรียกฟังก์ชันเดียวครั้งเดียว อยู่ในรายชื่อของ `berkeley-function-call-leaderboard/bfcl_eval/data` ที่ list ผ่าน `gh api` ยังไม่ได้เปิด),
   LiveCodeBench (แถวจากข้อมูลของ `lcb_score`)
3. **ความยาก:** ตามที่แต่ละชุดระบุ (ชื่อ subset ของ JSONSchemaBench, ระดับของ LCB)
4. **ชนิด:** JSON ตาม schema; tool call ในรูปแบบของโมเดลเอง; โปรแกรม Python
5. **นาทีที่คาด:** ยังคำนวณจากค่าวัดไม่ได้; มีขอบเขตที่ context เต็มของ 4B; ขั้นนี้มีไว้เพื่อวัดมัน อะไรทำให้นานขึ้น: คำตอบหนึ่งที่วิ่งจนเต็ม 262,144 token
6. **การ์ด:** RTX 5060 Ti การ์ดเดียวกันของทั้งสอง arm (ที่นี่ arm เดียว); ไม่มีงานหนักอื่นบนการ์ดนั้น
7. **engine และ build:** llama.cpp `1deefcca3` sm_89 `build-w4a8-mip`, 4B NVFP4 W4A8 (GGUF ของ AxionML); ป้าย **4B NVFP4 W4A8 · llama.cpp+MIP
   · PC layer**; `-c 262144 -kvu -fa on --no-cache-idle-slots -np 4`, KV q8_0
8. **ทดสอบอะไร ทำไม:** ไม่มีกลไก; จุดประสงค์คือความยาวคำตอบบนชุดเหล่านี้และการดู S1-S5 ครั้งแรก เพื่อกำหนดขนาดขั้น 2 และบอกตัวเลขการเข้าถึงได้
9. **flag** (`run` ของ tir4b อ่านจาก argparse): `--rows <ไฟล์ของชุด>` (แถว), `--samples 1` (ขั้น 2: 2), `--seed 1`, `--out`; `--channel` (shim
   ส่งทุก token ไปที่ MIP service ในรันนั้น เมื่อไม่เปิด flag กลไกใดก็ไม่มี plan จึงไม่ steer อะไร); `--native-tool` บนชุด tool (tool ในรูปแบบของ
   Qwen3.5 เอง รันตอบให้) ซึ่งวันนี้เสนอได้แค่ python tool ตายตัว tool ต่อแถวจึงเป็นเงื่อนไขก่อนข้างบน; ไม่มี `--execute` (ไม่รันโค้ด); ไม่มี
   `--max-tokens` (context เต็ม) ตัวโหลดแถวและคะแนนจาก parser เป็นของใหม่ จะใส่บรรทัดของมันเมื่อสร้างแล้ว

---

## 5. กลไก เขียนให้ชัดก่อนสร้าง

**บล็อกเปิดและปิดตรงไหน** อ่านจากข้อมูลของโมเดลเอง ไม่ตั้งชื่อต่อโมเดล: id ของ fence (`Ids.fence`, `fence_open_ids`) และป้ายภาษาที่ตามหลัง fence
(```` ```python ````, ```` ```json ````); ตัวห่อ tool ที่หาได้โดย render การเรียกตัวอย่างผ่าน chat template ของ checkpoint (สำหรับ 4B: `<tool_call>`,
`<function=`, `<parameter=` และตัวปิดของมัน) บล็อกเปิดที่ token แรกหลังตัวเปิดและปิดที่ตัวปิดที่คู่กัน นอกนั้น constraint ปิดหมด บล็อกใน thinking กับ
บล็อกหลัง `</think>` แยกกันด้วยเครื่องหมาย thinking ของ template (`think_close_id`) จนกว่าผู้พัฒนาจะตัดสินหัวข้อ 6 (a) จะทำงานเฉพาะบล็อกใน thinking
**บล็อกที่อ่านได้สองแบบได้แค่ v0:** fence เปล่าที่ไม่มีป้ายภาษา หรือ fence ที่มีป้ายแต่ข้างในอาจเป็นอย่างอื่น (ผลลัพธ์ของโปรแกรม, pseudo-code, ตาราง)
คือสัญกรณ์ที่อ่านได้สองแบบ ซึ่ง `AGENTS.md` ไม่ให้กระทำอะไร ตัวอ่านนับไว้และไม่ทำอะไร

**grammar มาจากไหน** tool call: schema ของ tool ใน request อ่านเข้ารูปแบบที่ render ของโมเดลเอง (ทาง a: โครง; ทาง b: ค่าที่กำหนดเป็น object หรือ list
เป็น JSON ตาม sub-schema, ค่าสตริงเป็นข้อความใดก็ได้ที่ไม่มีตัวปิดของ parameter) บล็อก JSON: schema ที่คำถามให้ ถ้าไม่มีก็ grammar ของ JSON เอง
(RFC 8259 ชื่อจากความจำ จะเปิดอ่านก่อนเขียนตัวอ่าน) Python: grammar ของ interpreter ที่ Sandbox ใช้รัน พร้อมตาม indentation (แบบที่ SynCode ทำแยกจาก CFG) ตัวอ่าน prefix ที่ไปต่อได้แต่ละตัว
สร้างจากสเปกของมัน และทดสอบกับ oracle ที่ไม่ใช่โค้ดที่กำลังทดสอบ: `json.loads` และ `compile` ของ Python บนข้อความที่จบแล้ว และทุก prefix ของทุก
ข้อความที่ถูกต้องต้องอ่านว่าไปต่อได้ (ไม่มี ban ผิด)

**mask แบบแข็งกับ bias แบบ soft: สามแบบ แต่ละแบบเป็น arm ของตัวเอง**
- **v0 นับอย่างเดียว:** ตัวอ่านทำเครื่องหมาย token แรกที่บล็อกหลุดออกจากภาษา ไม่ทำอะไร (`acts=False`) เหมือน Sandbox gate; replay และการสำรวจใช้ตัวนี้
- **v1 แบบ soft (ตัวเลือกของ General Style):** ทุก token ในบล็อก หาตัวเลือกของโมเดลเองใน shim แบบที่ plan ใน `mode` raise หาอยู่วันนี้ (field `cand`
  ของ plan, `[top_k, top_p]` = 20 และ 0.95 ของ request) ถ้ามีบางตัวอยู่ใน grammar ตัวที่จะทำให้ผิดถูก ban หนึ่ง step นั้น (ชนิด `raise`: โมเดลเลือกเอง
  จากตัวเลือกของมันที่ยังอยู่ใน grammar) **ถ้าไม่มีตัวเลือกไหนอยู่ใน grammar จะไม่บังคับอะไร: ปล่อย step นั้นให้โมเดล นับเป็น `declined` และ plan
  ของบล็อกจบตรงนั้น** (ข้อความหลุดจากภาษาไปแล้ว ไม่มี prefix ต่อจากนี้ที่ไปต่อได้; v0 นับต่อไป) นี่คือ soft node ของ `ValueDag` ที่ยกมาใช้: โมเดลออกได้
  เสมอ จึงไม่มีทางตัน และไม่มี token ที่โมเดลไม่ได้พิจารณาถูกใส่เข้าไป
- **v2 แบบแข็ง:** mask ทุก step แบบที่ XGrammar และ SynCode ทำ; step ที่ไม่มีตัวเลือกไหนได้รับอนุญาตจะบังคับ token ที่น่าจะเป็นที่สุดในเซตที่อนุญาต
  (ชนิด `force`) เป็น arm เปรียบเทียบ เพราะอาจบังคับ token ที่โมเดลไม่ได้ให้น้ำหนักเลย
- **ทาง a (บังคับโครง):** ตัวห่อ ชื่อ และ token โครงสร้างบังคับเป็นของ software ช่องปล่อยว่าง; วัดแบบเดียวกับขั้น Tools ของ 2026-12-01: token ที่ decode
  ต่อการเรียกและการเรียกที่ถูก เทียบกับโมเดลเขียนทั้งการเรียกเอง

ค่าคงที่: `top_k` 20 และ `top_p` 0.95 คือ sampler ของ model card (`SAMPLING` ของ tir4b) ไม่มีตัวเลขอื่นตั้งไว้ที่นี่ **กฎของน้ำเสียง:** v0-v2 ไม่ใส่ข้อความ
ลงใน stream เลย แค่เอา token ออก; ทาง a บังคับแค่ token ของรูปแบบของโมเดลเองกับชื่อใน schema

**เมื่อ constraint กับโมเดลขัดกัน และโมดูลอื่น** arbiter ตัดสินเหมือนทุกโมดูล โดยให้ plan บล็อกเป็นกฎ 6 (หัวข้อ 1): ที่ token ใดก็ตาม สิ่งที่ตัวจับ
loop เจอชนะ, plan บล็อกถูกทิ้งและถูกนับ และบล็อกคงไว้ตามที่โมเดลเขียน (MIP ไม่เขียนโค้ดของโมเดลให้จบ) loop ในบล็อก (บรรทัดโค้ดที่เขียนซ้ำแล้วซ้ำอีก)
คือ token run ซึ่งเป็นชนิดหนึ่งของ decide layer เอง (`docs/plans/2026-11-10-decide-layer-design.md`) จัดการด้วยกฎของชนิดนั้น ไม่ใช่ด้วย grammar
ถ้า action ของ loop คือการปิด thinking ในบล็อกที่เปิดอยู่ S5 ที่เกิดขึ้นนับเป็นของการปิด (หัวข้อ 2) plan ค่าของ MIP-Math ในบล็อก (ตัวเลขในค่า
JSON) อนุญาตเฉพาะที่ grammar อนุญาตตัวเลขนั้น หลัง `</think>` ไม่ทำอะไรจนกว่าหัวข้อ 6 (a) จะถูกตัดสิน

**จุดของ engine** (เจ็ดจุดใน `AGENTS.md`): (1) tokenizer กับ chat template (fence, ตัวห่อ tool, เครื่องหมาย thinking); (2) logit ก่อน sampler ผ่าน `probs` /
`cand` สำหรับการตัดสินของ v1; (3) sampler chain ที่ mask หรือ ban ลงไป; (4) state ของ slot คือ state ของ grammar ของบล็อกต่อคำตอบ; (5) เหตุผลที่จบ เพื่อแยก
บล็อกที่ไม่ปิดออกจากบล็อกที่ถูกตัด ไม่ใช้: drafter, router **ส่วนที่ขึ้นกับโมเดล:** token ของ fence และ tool, รูปแบบ tool, เครื่องหมาย thinking ทั้งหมดอ่านจาก
tokenizer และ template ของมัน **เมื่อไม่มีสัญญาณเสริม:** การตัดสินของ v1 คือ raise mode ของ shim เอง ไม่ต้องใช้สัญญาณใด; ถ้าไม่มี `probs` และ
สัญญาณ `cand` บันทึกจะไม่มีความน่าจะเป็นของตัวเลือก ณ step ที่ ban (การตรวจการแตะในด่านจึงพึ่ง parser อย่างเดียว); v2 กับทาง a ไม่ต้องใช้

**การแก้โปรโตคอลสำหรับทาง (b):** plan บล็อกที่ไม่ได้จบที่ปลาย DAG แต่จบที่ตัวปิดบล็อก พร้อมเซต allow หรือ ban ต่อ token (เซตที่เล็กกว่า) หรือส่ง grammar
ครั้งเดียวแล้วรันใน shim ทั้งสองแบบแก้ patch จึงต้องรัน Gate 1 ใหม่ก่อนรันสดใดๆ และ preflight ทั้งเปิด flag เดี่ยวและเปิดพร้อม stack (`AGENTS.md`
"The merged tree is checked as a whole")

**ด่าน ตามลำดับ**
1. simulation: ตัวอ่านของ v0 บนทุกบล็อกที่เก็บไว้และบนข้อความถูกและผิดที่สร้างขึ้น: ไม่มี prefix ที่ถูกถูกอ่านว่าผิด (ban ผิด 0) ทุกกรณี S1-S5 ในการสำรวจ
   จับได้ตรงจุดที่ parser บอกว่าข้อความเสีย; `vllm_refused` 0
2. fork test ที่ token เสียตัวแรกของคำตอบที่ control ล้ม (ครึ่ง arm): v1 รักษาบล็อกให้อยู่ใน grammar ได้ไหม และโมเดลไปต่อจนได้ผลถูกไหม
3. รันสดแบบจับคู่ v1 เทียบ control บนการ์ด แถว และ seed เดียวกัน: ความผิดไวยากรณ์ลดลงตามจำนวนคำถามไม่ซ้ำ (นำอย่างน้อย 2, sign test ข้างเดียว
   p < 0.05); **ไม่มีคำตอบถูกที่กลายเป็นผิด** (JSON และ tool call: คะแนน parse กับ schema และคำตอบที่เขียนผ่าน API reader; Python: ความถูกต้องต้องรันเทสต์
   บน VM หรือใน `--box` เมื่อผู้พัฒนาอนุมัติ); token เทียบ control พร้อมสาเหตุ (การกระทำ หรือ path noise ก่อนการกระทำแรก) v2 และทาง a เป็น arm ของตัวเอง
4. ทุกการแตะ: ทุก step ที่ ban ตรวจซ้ำด้วย parser อิสระ (ข้อความที่ต่อ token ที่ถูก ban ทำให้ grammar เสียจริง; ข้อความที่ต่อ token ที่เลือกไม่เสีย) แยกตามคำตอบ
   ที่จบถูกและจบผิด
5. เลือกแบบที่ดีที่สุดจากครึ่ง arm ยืนยันบนครึ่ง final และชุดใหม่

---

## 6. สิ่งที่รอผู้พัฒนา

a. **หลัง `</think>`** 4B เขียน tool call และคำตอบ JSON หลัง thinking ซึ่งเป็นที่ที่ไม่ steer อะไร (ตัดสิน 2026-11-29) และ shim ล้าง bias ตรงนั้น
   grammar ใน tool call หรือในคำตอบ JSON หลัง thinking อนุญาตไหม ในเมื่อคำตัดสินเรื่อง Tools วันที่ 2026-12-01 ให้ software บังคับโครงของการเรียกได้แล้ว
   ระหว่างนี้อยู่ในขอบเขตเฉพาะบล็อกใน thinking
b. **engine ของ grammar: ใช้ของเขาหรือสร้างเอง** XGrammar (Apache-2.0), llguidance (MIT, เป็นตัวเลือกตอน build llama.cpp อยู่แล้ว), SynCode (MIT)
   เทียบกับตัวอ่านของ MIP เอง; และ `jsonschema` เป็น validator ทุกตัวเป็น dependency ใหม่
c. **การแก้โปรโตคอลและ patch ของทาง (b)** (Gate 1 ใหม่) เทียบกับทาง (a) อย่างเดียว ซึ่งต้องการแค่ trigger
d. **ชุดทดสอบ:** ไลเซนส์ของ JSONSchemaBench (metadata ของ GitHub ไม่มี) และจะใช้ชุด tool call ไหน (repo ไม่ได้ระบุไว้; BFCL เป็นตัวเลือก)
e. **การรันโค้ดของโมเดล** สำหรับ "ไม่มีคำตอบถูกที่กลายเป็นผิด" ของ Python: บน VM หรือ `--box` บนเครื่องนี้
f. **ลำดับงาน:** ลำดับที่ตัดสินไว้คือ coding ผ่าน MIP-Sandbox ถัดไป; บล็อก Python ใน thinking ของ MIP-Syntax ก็คือบล็อกของ Sandbox จึงเกาะไปกับรันของงานนั้นได้
   จะทำไปพร้อมกันหรือทำต่อจากนั้น
