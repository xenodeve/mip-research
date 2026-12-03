# MIP-Tools / MCP Adapter: the plan before any build (draft, 2026-12-01)

Draft for the master plan's module row **MIP-Tools / MCP Adapter** and its backlog item "tools and MCP, the two failures of a small
model, fixed in the token stream" with its "step after" (ruled 2026-12-01; run in parallel with MIP-Search and MIP-Syntax, ruled
the same day). The developer's definition: "MIP-Tools / MCP Adapter = fix the knowing-doing gap (above all small models that will
not call a tool), tool ignored (not trusting a tool's result), and cut the tool-schema bloat in the prompt, with no fine-tune; the
MCP Adapter is the same as Tools, widened to the MCP ecosystem that already exists."

Nothing here is built or run. No mechanism code before the control first pass (section 4) has counted the failures (stage 0 builds
only the harness that answers and parses calls); no mechanism is ordered by anything but those counts once they exist. Until then the order in section 5 is the ruled one, not a reach order.

## 0. The split, fixed before any row is read (2026-12-01)

1. For every set, a row's id is the set's own id (BFCL's `id`, API-Bank's file and turn, this plan's generated id). The arm half
   is `sha256("tools-1201:" + set + ":" + id)[0]` in `0-7`, the final half `8-f`. The salt keeps this split independent of every
   earlier split. All answers (every arm, seed and run) of one row fall on one side.
2. A set's sizes and file list are read from its repository listing (the Hub's file list or `dataset_structure`), never from a
   preview of rows. No field of a final-half row is read before the final run.
3. A generated set (B1 below) is generated whole from a fixed seed and its generator is committed before the split is applied;
   its wordings are fixed in a list before the run (`AGENTS.md`, "Fix the case the structure allows").

## 1. What exists, and what does not

### Exists

| Part | Where | State |
|---|---|---|
| **MIP Adapter, first version** (`mcp.tools("words")` to find tools, `mcp.<server>.<tool>(arg=value)` to call one, from a Python block in the reasoning; only what the program prints enters the context) | Strata-xeno, local clone `D:/Github/Strata`: commits `af871b25` (MCP tools from a block), `ed075ee8` (JSON-RPC error class, shared result cut), `5e0552e2` (timeline counts a block's tool calls). Each is on `xeno/mip-adapter` and also on `xeno/mip-sandbox` (and branches made from it); none is on Strata's `main`. Files: `serve/mip/mcp_adapter.py`, `serve/mip/core.py`, `serve/mcp.py` (the `McpHub`), `serve/sandbox/kernel_main.py`, `serve/sandbox/exec_bridge.py`, `include/strata/core/igc_sandbox_bridge.hpp` (`uses_mcp`). Design: [MIP Adapter, first version](../archive/plans/2026-11-02-mip-adapter-design.md) | 80 tests OK (`serve/test_mip_adapter.py`; `docs/sandbox.md`). **Never run with an engine or a model; no real MCP server used; no prompt line tells the model `mcp` exists; no isolation box on that branch.** Checks, server side, in order: cancelled, offered by the request, the chat's deny rules, `annotations.readOnlyHint` true, arguments against `inputSchema` (`type`, `enum`, `required`, `properties`, `items`, `additionalProperties: false`), budget (8 calls a block, 32 a turn, 120 s a block: set by argument, not measured) |
| **Strata's MCP tool path** | `serve/mcp.py` `McpHub`: stdio and Streamable HTTP servers, each tool offered as an OpenAI function `<server>__<tool>`, the result as text cut at `max_result_chars` | the standard path the adapter is compared against (design doc, section 4); not measured either |
| **tir4b's tool format** | [`tools/igc/tir4b.py`](../../tools/igc/tir4b.py): `--native-tool` offers one tool, `python`, in Qwen3.5's own format and answers a call at `</tool_call>` both inside the thinking (`tool in thinking`) and in the reply (a `<tool_response>` turn, a new thinking opens); `--sandbox-available tool` offers it with `PYTHON_TOOL_PLAIN` (no advice on when to use it; master plan G9) | one tool only; no general tool dispatcher, no MCP client in this repository. G9: prepared on the PC, not run |
| **The channel's operations** | [`tools/igc/mip_channel.py`](../../tools/igc/mip_channel.py), [`tools/igc/mip_planner.py`](../../tools/igc/mip_planner.py) | built: **force** (a token per step, set above all others), **raise** (`mode='raise'`, a token the model has among its candidates), **bias** (an id-to-logit map per step), **ban** (a plan's ban set of token ids), **back** (step back n tokens); every steered step records its kind (raise or force) |
| **The Sandbox opened from the stream (G11)** | `tir4b --sandbox-open bias|force` ([`tools/igc/sandbox_gate.py`](../../tools/igc/sandbox_gate.py)): where the gate reads that a block would pay, the fence-opening tokens get `+ln(H/C)` for one step, or the fence alone is forced; no sentence | built, off; tested with a fake kernel only; needs `--execute` (VM or `--box`). The pattern mechanism (1) below copies |
| **The re-check hold-down** | `--suppress-recheck N` ([`docs/inject.md`](../inject.md#re-check-hold-down)): 45 re-check word ids at -30 for N steps after a value software gave | built, kept as an option; `docs/failures.md` I14: with `--loop-close` it raised cut answers 3 to 9, dropped. See section 6, item 2 |

**The 4B's own call format**, read from `C:/Users/xenod/mip-work/q4b-hf/chat_template.jinja` and `tokenizer.json` (I read them):

- The tools are listed in the system turn as one JSON object per line between `<tools>` and `</tools>`, after a fixed preamble and
  before a fixed instruction block ("If you choose to call a function ONLY reply in the following format ...").
- A call: `<tool_call>\n<function=NAME>\n<parameter=KEY>\nVALUE\n</parameter>\n ... </function>\n</tool_call>`. A string value is
  written raw; a mapping or a list is written as JSON (`tojson`); anything else as its string. So a slot is the text between
  `<parameter=KEY>\n` and `\n</parameter>`, and the tool name the text between `<function=` and `>`.
- The result returns as a user turn wrapped in `<tool_response>` ... `</tool_response>`; after it a new `<think>` opens.
- `<tool_call>` (248058), `</tool_call>` (248059), `<tool_response>` (248066), `</tool_response>` (248067), `<think>` (248068),
  `</think>` (248069) are each one token, added but not special. So the opening of a call is one token.
- **The template places a call in the reply, after `</think>`**, and says no text follows a call. tir4b answers a call written
  inside the thinking as well. This placement meets the ruling of 2026-11-29 (nothing is steered after `</think>`): section 5
  acts inside the thinking only, and section 6 item 1 asks the developer about the reply.

**Counted by me with the 4B's tokenizer (CPU, 2026-12-01; script in the session's scratchpad, not kept):** the template's fixed tool
text (preamble, `</tools>` and the instruction block) is **196 tokens** before any tool; the `python` tool of tir4b (`PYTHON_TOOL`)
adds about **94 tokens** (counted on `json.dumps`, not the template's `tojson`, so approximate). An illustration, not a result: the call `<tool_call> ... get_weather ... city=Bangkok, units=c ... </tool_call>`
is 38 tokens, of which 5 are the tool name and the two values.

**Leads on record** (each with its build; never pooled; none is on the PC layer, none is a measurement of this plan's sets):

| Lead | Build | Source |
|---|---|---|
| `--native-tool` alone: 0 calls in 9 answers; with a system turn that asks for the tool (a hint): 2 of 9 | 4B bf16 · vLLM · Colab A100 | `docs/sandbox.md` (mip-research#12) |
| the model opened a block itself 2 times in 82 rows (a fence, not a tool call) | 4B bf16 · vLLM · Colab A100 | `docs/sandbox.md`, footnote `forced-4b` |
| calls inside the thinking: 0 of 27 (GPQA), 0 of 16 (SuperGPQA); every call after `</think>` | Flash-Next · Strata-xeno · Colab A100 | `docs/sandbox.md`, footnote `tool-route` |
| opened a block itself 2 of 450 runs | Flash-Next · Strata-xeno | `docs/failures.md` S1 |
| never called a function it had defined itself, 36 of 36 blocks | Flash-Next (Gyro-M) · Strata-xeno | adapter design, section 6 |

### Does not exist

- A harness that answers calls to more than one tool (lookup, calculator, an MCP server). (Built 2026-12-01: the B1 bed,
  `scripts/pc/tools_b1_rows.py`, and the scorer for calls, suite `tool_call` in `tools/igc/suite_score.py`.)
- A parser of the model's call against a tool's `inputSchema` in this repository (the adapter's `check_arguments` is in Strata).
- Any count of the four failures below on any build.
- Any mechanism of section 5, and any rule text for them in `tools/igc/intervention_texts.py`.
- A model that has called `mcp`, or a real MCP server answering one.

## 2. The failure cases, stated without any set's wording

Each is counted by a control first pass (section 4) by **distinct questions and families**, and per answer (row x seed).

| # | The case | How control's first pass counts it |
|---|---|---|
| F1 | **The call not made where it was needed** (the knowing-doing gap): the answer depends on information only a listed tool returns, and the answer holds no well-formed call to a tool that returns it | on rows where a call is needed by construction (the answer is not knowable without the tool): answers with no `<tool_call>` at all; split by what came instead (a value written anyway: a guess; a refusal or "cannot know"; a call written in another form, which is F3), and whether the thinking names the need or the tool without calling it (read by hand on a sample, the count of the rest by the parser) |
| F2 | **The result ignored or contradicted** (tool ignored): a result returned, and the final answer, or a later line, states another value for the same quantity, or re-derives it and keeps its own | on answers where a result returned: the final answer's value against the result's value, exactly where the result is exact (the bed's record, a calculator's value); re-check words within the measured windows of `docs/inject.md` (300 and 900 characters after the result) reported apart, as a description, not as a failure |
| F3 | **A malformed call**: `<tool_call>` opened but the call does not parse in the model's format, names a tool not offered, misses a required argument, gives a value that breaks the tool's `inputSchema`, or is followed by text | the parser, against the schema (the same checks as the adapter's `check_arguments`), on every opened call; exact |
| F4 | **Schema bloat**: the tool section's prompt tokens | the tokenizer on the rendered system turn of every row: 196 fixed tokens plus each tool's; reported per row with its number of tools. CPU only. What it costs in right answers is read only by T4's arm (section 5) |
| F5 | **The call made where none was needed** (the trade-off every opening mechanism can cause) | on rows answerable without a tool: answers that called; and, for every arm, right answers of control turned wrong |

## 3. Test beds

| Bed | Licence | Size | Scoring | Runs in the 4B's own format on llama-server | Network | Shows |
|---|---|---|---|---|---|---|
| **B1, built here: lookup and calculator** | ours | generated, fixed seed; 240 rows in four families (below; a size fixed before any data, see section 4) | exact: the record and the oracle are not the code under test | yes, with a tool dispatcher in the harness (not built) | none | F1, F2, F3, F4, F5 |
| **B2, BFCL** (`gorilla-llm/Berkeley-Function-Calling-Leaderboard`) | Apache-2.0 (Hub card, read 2026-12-01) | **to verify** from the file list (the Hub viewer reads no files: "No (supported) data files found") | single-turn: match of the call against the possible answers (AST); irrelevance rows: no call is right; multi-turn: by the state of simulated backends (all **to verify**: from memory, no source read this session) | yes: the tools rendered by the 4B's template; a converter from the 4B's call to the scorer's form (not built) | download once; single-turn needs none after (**to verify** for the executable categories) | F1 (rows that expect a call), F3, F4 (rows with several tools), F5 (irrelevance); F2 only in multi-turn |
| **B3, API-Bank** (`liminghao1630/API-Bank`) | MIT (Hub card) | **to verify** (the viewer fails with a cast error) | by executing its APIs in Python (paper; **to verify** in its repository) | yes, with the converter | download once | F1, F2 (an API response in the dialogue, then the model's answer), F3 |
| **B4, tau-bench** (`sierra-research/tau-bench`, superseded by `tau2-bench`) | **to verify** (the README names no licence; a third-party index says MIT) | **to verify** | by the end state of a database (**to verify**, from memory), with a **user played by a language model** (the paper, per the search result) | the agent side yes; the user needs a second model or an API key | the user's model | F1, F2 over many turns; later, not on the first pass |
| **B5, ToolBench** (OpenBMB) | **to verify** (the Hub hit is a third-party mirror of training data, tagged Apache-2.0) | to verify | needs live RapidAPI calls or a cached server (StableToolBench; **to verify**) | yes | live APIs and keys | later, not on the PC layer first |
| xLAM function calling 60k (`Salesforce/xlam-function-calling-60k`) | CC-BY-4.0, **gated** (terms accepted by an account) | 60,000 (card) | match | yes | gated download | a pool of single-turn rows, if B2 is short |

**B1, stated from the cases, not from a set.** Four families, each generated from templates with several wordings fixed before the run:

- **L, lookup needed**: questions about entities and quantities that exist only in the bed's record (made up with a fixed seed), so
  no model can know them; a `lookup` tool returns the record. A call is needed by construction (F1); the result is exact (F2).
- **M, lookup then compute**: the looked-up value feeds a computation; shows whether the model carries the result or its own value
  (F2), and a second call (F1 again).
- **C, calculator**: exact computations; the tool evaluates through the MathBackend, the oracle is Python's `fractions` (not the
  code under test). A call is useful, not needed: C reports the call rate and accuracy against a no-tool control, not F1. Its share
  of rows that are one fixed computation is reported (they measure software answering, `AGENTS.md`). MIP-Math already computes these
  values in the thinking, so any later tools arm on C is measured against `stack`, not against the plain control.
- **N, no tool needed**: questions the model answers from the text alone; any call is F5.

The same tools served as a local MCP server (stdio, read-only) give the MCP Adapter its rows with no network: the same rows, through
the MCP path, against the 4B's native format.

**Order of the beds:** B1 first (the only one with no network, an exact oracle and all five cases); B2's single-turn categories
second (a public comparison, F1/F3/F4/F5); multi-turn, B3, B4 and B5 only after, each on the developer's word (section 6).

## 4. The first measurement: control's first pass

**What it answers:** how often the 4B, offered tools in its own format with no MIP act on tools, (F1) misses a needed call, (F2)
ignores a returned result, (F3) writes a malformed call, (F5) calls where none was needed; and (F4) what the tool section costs in
prompt tokens. It gives every mechanism of section 5 its reach number; nothing is built before it.

**Build:** 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer, RTX 5060 Ti (`docs/INDEX.md` "Model builds": the same llama.cpp built with the
MIP token channel, `build-w4a8-mip`, `third_party/llama.cpp/mip-channel.patch`; the locked config: sm_89, KV `q8_0`,
`-c 262144 -kvu -fa on --no-cache-idle-slots`, a slot for every answer in flight). MIP's math `stack` stays off in this pass, so
the counts are the plain model's with tools.

**Stages**

0. **CPU, no GPU:** generate B1, apply the split, render every arm-half row's system turn, count F4. The harness's dispatcher and the
   call parser are built and unit-tested first (a preflight like the math beds', with a fake server).
1. **Signal parity, then the probe.** S14's parity (tokens identical with `MIP_CHANNEL_SIGNALS` on and off) on the PC build comes
   first, as the master plan's hesitation item requires before any control records signals; if it is not shown, the signals are
   dropped from `ctl-tools`. Then 10 arm-half rows of B1 x 1 seed (minutes unknown before it runs; it is stopped at 30 minutes and
   its tokens read as they stand): measures tokens per answer with tools, tool turns per answer, and
   prompt tokens per turn (each tool turn is a new request). Minutes for stage 2 are computed from this, not assumed.
2. **The first pass:** B1 arm half, 120 rows (L 40, M 30, C 25, N 25; fixed here before any data, with no rate to size them from:
   L is largest because F1 is defined only there; at 40 rows x 2 seeds a miss rate of 10 % gives about 8 answers, enough to
   class them by hand, and a rate of 0 is itself the finding) x 2 seeds, T 0.6, the model card's top-p / top-k,
   = 240 answers with tools; plus a no-tool control on C and N (50 rows x 2 = 100 answers), the reference for whether a call helps.
   B2's single-turn arm half follows on the developer's word for the download.

**Minutes, as a formula until stage 1 measures it:** minutes = answers x tokens per answer / total tok/s / 60. Measured total decode
on the RTX 5060 Ti (`docs/benchmarks.md`, 2026-11-11): 144 tok/s at `-np 6`, 154 at `-np 8`. For 340 answers: at 3,000 tokens an
answer about 110 minutes; at 8,000 about 295 (both lengths are placeholders, not measurements; prompt processing of each tool turn
adds to it, unmeasured on llama-server).

**Reported:** F1, F2, F3, F5 by distinct questions and by family, per seed, with denominators; F4 per row; the rule's and the API
reader's score (`tools/igc/answer_check.py`) with the corrected one; every answer's class; tokens against the no-tool control with
their cause.

**The nine-item report, draft for approval (nothing starts before the developer's yes):**

1. **How many:** stage 1: 10 answers (10 rows x 1 seed x 1 arm); stage 2: 340 answers (120 rows x 2 seeds with tools; 50 rows x 2
   seeds without).
2. **From which sets:** B1 (generated here, arm half by `sha256("tools-1201:B1:" + id)`); B2 later.
3. **Difficulty:** none stated by a set; L and M need a call by construction; C are exact computations of the sizes the math beds
   used; N need no tool.
4. **Kind:** lookup, lookup then arithmetic, arithmetic, plain reasoning.
5. **Expected minutes:** stage 0 parity as S14 ran it; stage 1 at most 30 (stopped there); stage 2 from stage 1's tokens (the formula above; between about 110 and 295 for the two
   placeholder lengths); longer if long answers fill the KV pool or the PC is in use.
6. **Graphics cards:** RTX 5060 Ti, both arms on it.
7. **Engine and build:** llama.cpp `1deefcca3` with `mip-channel.patch` (`build-w4a8-mip`, sm_89), 4B NVFP4 W4A8; the commit of the
   channel build is read from the run's `.setup` file before the run.
8. **What is tested and why:** no mechanism; control's first pass, to count F1-F5 and give section 5's mechanisms their reach. A
   high F1 on L makes mechanism (1) first; a high F2 on L and M mechanism (2); a high F3 mechanism (3); F4 alone moves nothing
   without an arm.
9. **Flags of every arm:** `ctl-tools`: the B1 tools in the system turn in the 4B's own format (`lookup`, `calc`), calls answered by
   the harness in the thinking and in the reply, no MIP act; `ctl-notool`: the same rows of C and N with no tools; both: T 0.6, the
   card's top-p / top-k, seeds 1 and 2, full context (no `--max-tokens`), `MIP_CHANNEL_SIGNALS=tokprob,cand` recorded (no act; only if stage 1's parity holds) so
   the hesitation detection (MIP-Search's draft) can read the same answers.

## 5. The mechanisms, stated before any build

No reach number exists for any of them. The order below is the ruled one (the backlog item and its "step after"); the first pass
reorders it by the distinct questions each can reach.

**Placement.** Every act below is inside the thinking only, until the developer rules on the reply (section 6, item 1). A call
written inside the thinking is answered there, its `<tool_response>` put in the thinking as the tool's turn (tir4b's `tool in
thinking`).

**Shared, for MCP.** An MCP server's `tools/list` gives `name`, `description`, `inputSchema` and `annotations.readOnlyHint`, the same
fields a function schema has, so every mechanism applies to MCP tools unchanged. MCP adds: only tools marked read-only are called
(the adapter's gate); a result's `structuredContent` field is exact as a copy, its text is not.

### (1) Open the call

- **The act:** where the stream shows the model needs what a listed tool returns and no call opens, a bias on the call's opening
  token at a line start for one step, or that token forced alone. G11's `+ln(H/C)` (`sandbox_gate.py`) comes from a cost of hand
  work against a program, which a lookup does not have: the bias's size is **not derived yet**, and is stated with its argument
  before the build.
  No sentence; the model writes the tool's name and its arguments.
- **When (from the stream, never a set's wording):** (a) the thinking names a listed tool, or the information a tool's description
  says it returns, without a call following (the knowing-doing case read in the model's own words); (b) the model is about to write
  a value for a quantity only a listed tool returns (the value's position after the quantity's name, read as the `=` reader reads);
  (c) the hesitation signal, only once MIP-Search's detection is measured.
- **Engine points:** the tokenizer and chat template (1), the logits before the sampler (2, bias), the sampler chain (3, force).
- **Model-dependent, read from the model's data:** the opening token(s) of a call, from the template's tool section (for this model
  `<tool_call>`, one token; for a model whose call opens with JSON, those tokens); never by model name.
- **Without optional signals:** (a) and (b) read text only and run; (c) is off.
- **Voice:** the forced or raised token is the format's own tag, no words; it passes the rule of voice as the fence alone does.
- **Gate:** reach from F1; an arm against control on the arm half; F5 counted for every opened call; the pass rule (lead >= 2, p <
  0.05, rule and reader) and the stop rule (more right answers turned wrong than fixed). An answer whose value came from a result is
  guided by software.

### (2) The result trusted

- **The act:** after a `<tool_response>` whose value is exact (the bed's record, a calculator's value, an MCP `structuredContent`
  field copied), at the point the model restates that quantity, its value's tokens are raised (the model has it among its
  candidates) or inserted and forced (it does not); the kind recorded. Where the result is not exactly checkable (a search, an MCP
  text reply), only a copy of a field is steered, never a claim that it is right, and the class records it.
- **Not in the General Style:** the re-check hold-down the backlog item names presses on re-check words, which the General Style
  never does, and I14 was dropped; it is section 6, item 2, and at most a labelled comparison arm.
- **Engine points:** the token stream, the logits (2), the sampler (3).
- **Model-dependent:** the result markers (`<tool_response>`, `</tool_response>`) from the template.
- **Without optional signals:** runs: the shim finds the model's candidates from the request's sampler (`cand` = [top_k, top_p] in
  the plan, `mip_channel.py`) and records raise or force itself; the recorded `cand` signal is not needed.
- **Voice:** values only.
- **Gate:** reach from F2; every steered value checked again against the record; a wrong value stops it; the pass and stop rules.

### (3) Software fills the call's fixed parts; the model decodes only the slots

- **The act:** once a call opens (by the model or by (1)), software forces, as tokens recorded as software's: `\n<function=`; the tool
  name when the offered tools leave one choice (else the model decodes it, with every token that cannot spell an offered name
  banned); then for each required argument in the schema's order `\n<parameter=KEY>\n`, the model decoding the value up to
  `\n</parameter>` (a slot: its type is the schema's, the grammar of the value MIP-Syntax's); which optional arguments to add is a
  slot; then `</function>\n</tool_call>`. A value the schema fixes (a single `enum`, a `const`) is forced.
- **Engine points:** tokenizer and template (1), force and ban (3), the slot's grammar (with MIP-Syntax).
- **Model-dependent:** the call's grammar, parsed from the template's call macro (`<function=`, `<parameter=`, `tojson` for a
  non-string), never written per model.
- **Without optional signals:** runs on the token stream alone.
- **Voice:** forced tokens are the format's syntax and names the schema gives; no words.
- **Gate:** its own arm after (1) and (2): tokens decoded per call and right calls against the model writing the whole call (F3);
  the pass and stop rules on the answers.
- **The adapter's surface** (`mcp.<server>.<tool>(...)` in a Python block) is a second form of the same idea, measured as its own
  arm; it runs model code, so a VM or `--box`.

### (4) Schemas kept out of the prompt; the tool chosen from the stream

- **The act:** the system turn carries the template's own text and each tool's name with a short description (the adapter's 80
  characters, its stated source), not the parameter schema; the schema reaches the call through (3), which forces the keys at call
  time. A line that states a tool exists and how it is called is not a hint (`AGENTS.md`).
- **Engine points:** tokenizer and template (1); (3).
- **Model-dependent:** where the template puts tools.
- **Without optional signals:** runs.
- **Voice:** no text is added.
- **Gate:** F4's tokens against the full schema arm, and no right answer turned wrong beyond noise (dropping a parameter's
  description can lose a right slot value); needs (3) built.

## 6. What waits on the developer

1. **The reply after `</think>`.** The 4B's template places a call in the reply; the ruling of 2026-11-29 says nothing is steered after
   `</think>`. Is a call's opening token, or its syntax (mechanisms (1) and (3)), allowed there? Until ruled, every act is inside
   the thinking, where the leads show calls are rare (Flash-Next 0 of 27 on GPQA, 0 of 16 on SuperGPQA).
2. **The re-check hold-down after an exact result**, named in the backlog item, against "no pressure on re-check words" and I14
   (dropped): adopt as a labelled comparison arm, or leave out.
3. **The adapter's code.** It lives on Strata-xeno branches that carry the whole sandbox line, with work cut on 2026-11-25 (the
   readiness and residual probes) beside it; a merge of the branch would bring that in. Options: cherry-pick the three adapter
   commits (unverified that they stand alone: the adapter runs through the sandbox kernel and bridge of the same line), or port its
   checks (`check_arguments`, the read-only gate, the budgets) into this repository's harness as the reference.
4. **Network and downloads:** B2 (BFCL) and B3 (API-Bank) once each; xLAM's gated terms (an account accepts them); tau-bench's user
   needs a second model or an API key; ToolBench needs live APIs and keys.
5. **Tools with side effects:** none in this plan; every tool is read-only. A writing tool waits on the developer.
6. **Real MCP servers:** which ones, and with what network. The first pass uses only B1's tools as a local server.
7. **The nine-item report** of section 4: approval before stage 1.

## What was run, and by whom

I read the master plan's sections, `AGENTS.md`, the archived adapter design, `docs/sandbox.md`, `docs/inject.md` (hold-down),
`tools/igc/mip_channel.py` / `mip_planner.py` (op names by grep), tir4b's tool lines, and the 4B's chat template; I ran the git
queries on `D:/Github/Strata` and the token count with the 4B's tokenizer. Licences come from the Hub cards (read 2026-12-01); tau-bench's
from a web search, unconfirmed. BFCL's and tau-bench's scoring are written from memory and marked to verify. Nothing was downloaded,
no row was read, no GPU was used.

---

# ภาษาไทย: MIP-Tools / MCP Adapter แผนก่อนสร้างอะไร (ร่าง 2026-12-01)

ร่างสำหรับแถว module **MIP-Tools / MCP Adapter** ในแผนหลัก และรายการ backlog "tools และ MCP ความล้มเหลวสองแบบของ model เล็ก
แก้ใน token stream" พร้อม "ขั้นถัดไป" ของมัน (ตัดสินแล้ว 2026-12-01 ทำคู่ขนานกับ MIP-Search และ MIP-Syntax ตามคำตัดสินวันเดียวกัน)
นิยามของผู้พัฒนา: "MIP-Tools / MCP Adapter = แก้ knowing-doing gap (โดยเฉพาะ model เล็กที่ไม่ยอมเรียก tool), tool ignored
(ไม่เชื่อผลของ tool) และลด tool-schema bloat ใน prompt โดยไม่ fine-tune ส่วน MCP Adapter คือแบบเดียวกับ Tools ที่ขยายไปยัง
ระบบนิเวศ MCP ที่มีอยู่แล้ว"

ยังไม่มีอะไรสร้างหรือรัน ไม่มี code ของกลไกก่อนที่ control รอบแรก (หัวข้อ 4) จะนับความล้มเหลวเสร็จ (ขั้น 0 สร้างแค่ harness ที่ตอบและ parse การเรียก) และเมื่อมีตัวเลขแล้วลำดับของกลไกมาจาก
ตัวเลขนั้นเท่านั้น ระหว่างนี้ลำดับในหัวข้อ 5 เป็นลำดับตามคำตัดสิน ไม่ใช่ลำดับตาม reach

## 0. การแบ่งข้อ กำหนดก่อนอ่านแถวใด (2026-12-01)

1. id ของแถวคือ id ของชุดนั้นเอง (`id` ของ BFCL, ไฟล์และ turn ของ API-Bank, id ที่แผนนี้สร้าง) ครึ่ง arm คือ
   `sha256("tools-1201:" + set + ":" + id)[0]` อยู่ใน `0-7` ครึ่ง final คือ `8-f` salt ทำให้การแบ่งนี้เป็นอิสระจากการแบ่งก่อนหน้า
   ทุกคำตอบ (ทุก arm, seed, run) ของแถวหนึ่งอยู่ฝั่งเดียวกัน
2. ขนาดและรายชื่อไฟล์ของชุดอ่านจากรายการของ repository (รายชื่อไฟล์บน Hub หรือ `dataset_structure`) ไม่อ่านจาก preview ของแถว
   ไม่มี field ใดของแถวครึ่ง final ถูกอ่านก่อนรอบ final
3. ชุดที่สร้างเอง (B1) สร้างทั้งชุดจาก seed คงที่ และ commit ตัวสร้างก่อนแบ่ง ถ้อยคำทั้งหมดกำหนดเป็นรายการก่อนรัน (`AGENTS.md`
   "Fix the case the structure allows")

## 1. อะไรมีแล้ว อะไรยังไม่มี

### มีแล้ว

| ส่วน | อยู่ที่ไหน | สถานะ |
|---|---|---|
| **MIP Adapter รุ่นแรก** (`mcp.tools("คำ")` ค้น tool, `mcp.<server>.<tool>(arg=value)` เรียก tool จาก Python block ในการคิด เฉพาะที่โปรแกรม print เท่านั้นเข้า context) | Strata-xeno, clone ที่ `D:/Github/Strata`: commit `af871b25` (MCP tools จาก block), `ed075ee8` (class ของ JSON-RPC error, การตัดผลที่ใช้ร่วมกัน), `5e0552e2` (timeline นับการเรียก tool ของ block) ทุกตัวอยู่บน `xeno/mip-adapter` และบน `xeno/mip-sandbox` ด้วย (และ branch ที่แตกจากมัน) ไม่มีตัวใดอยู่บน `main` ของ Strata ไฟล์: `serve/mip/mcp_adapter.py`, `serve/mip/core.py`, `serve/mcp.py` (`McpHub`), `serve/sandbox/kernel_main.py`, `serve/sandbox/exec_bridge.py`, `include/strata/core/igc_sandbox_bridge.hpp` (`uses_mcp`) แบบ: [MIP Adapter รุ่นแรก](../archive/plans/2026-11-02-mip-adapter-design.md) | test 80 ตัวผ่าน (`serve/test_mip_adapter.py`; `docs/sandbox.md`) **ไม่เคยรันกับ engine หรือ model ไม่เคยใช้ MCP server จริง ไม่มีบรรทัดใน prompt บอก model ว่ามี `mcp` และ branch นั้นไม่มี isolation box** ด่านฝั่ง server ตามลำดับ: ถูกหยุด, request เสนอ tool นี้ไหม, กฎ deny ของแชต, `annotations.readOnlyHint` เป็น true, argument ตาม `inputSchema` (`type`, `enum`, `required`, `properties`, `items`, `additionalProperties: false`), งบ (8 ครั้งต่อ block, 32 ต่อ turn, 120 วินาทีต่อ block ตั้งจากเหตุผล ยังไม่วัด) |
| **ทาง MCP tool ของ Strata** | `serve/mcp.py` `McpHub`: server แบบ stdio และ Streamable HTTP แต่ละ tool เสนอเป็น OpenAI function `<server>__<tool>` ผลเป็นข้อความตัดที่ `max_result_chars` | ทางมาตรฐานที่ adapter ใช้เทียบ (แบบ หัวข้อ 4) ยังไม่วัดเช่นกัน |
| **รูปแบบ tool ของ tir4b** | [`tools/igc/tir4b.py`](../../tools/igc/tir4b.py): `--native-tool` เสนอ tool เดียวคือ `python` ในรูปแบบของ Qwen3.5 เอง และตอบการเรียกที่ `</tool_call>` ทั้งในการคิด (`tool in thinking`) และในคำตอบ (turn `<tool_response>` แล้วเปิดการคิดใหม่); `--sandbox-available tool` เสนอด้วย `PYTHON_TOOL_PLAIN` (ไม่บอกว่าใช้เมื่อไร; แผนหลัก G9) | tool เดียว ไม่มีตัวกระจายการเรียกทั่วไป ไม่มี MCP client ใน repository นี้ G9: เตรียมบน PC แล้ว ยังไม่รัน |
| **operation ของ channel** | [`tools/igc/mip_channel.py`](../../tools/igc/mip_channel.py), [`tools/igc/mip_planner.py`](../../tools/igc/mip_planner.py) | สร้างแล้ว: **force** (token ต่อ step ตั้งเหนือทุกตัว), **raise** (`mode='raise'` token ที่ model มีอยู่ในตัวเลือก), **bias** (map id ไป logit ต่อ step), **ban** (ชุด token id ที่ห้ามของ plan), **back** (ถอย n token) ทุก step ที่ steer บันทึกชนิด (raise หรือ force) |
| **การเปิด Sandbox จาก stream (G11)** | `tir4b --sandbox-open bias|force` ([`tools/igc/sandbox_gate.py`](../../tools/igc/sandbox_gate.py)): ที่ gate อ่านว่า block จะคุ้ม token เปิด fence ได้ `+ln(H/C)` หนึ่ง step หรือบังคับ fence อย่างเดียว ไม่มีประโยค | สร้างแล้ว ปิดอยู่ ทดสอบกับ kernel ปลอมเท่านั้น ต้องใช้ `--execute` (VM หรือ `--box`) เป็นแบบที่กลไก (1) ข้างล่างลอก |
| **re-check hold-down** | `--suppress-recheck N` ([`docs/inject.md`](../inject.md#re-check-hold-down)): token id ของคำ re-check 45 ตัวได้ -30 เป็น N step หลังค่าที่ software ให้ | สร้างแล้ว เก็บเป็นตัวเลือก; `docs/failures.md` I14: เมื่อใช้กับ `--loop-close` คำตอบที่ถูกตัดเพิ่มจาก 3 เป็น 9 ถูกทิ้ง ดูหัวข้อ 6 ข้อ 2 |

**รูปแบบการเรียกของ 4B เอง** อ่านจาก `C:/Users/xenod/mip-work/q4b-hf/chat_template.jinja` และ `tokenizer.json` (ผมอ่านเอง):

- tool อยู่ใน system turn เป็น JSON บรรทัดละหนึ่งตัวระหว่าง `<tools>` กับ `</tools>` ต่อจากข้อความนำที่คงที่ และก่อนข้อความคำสั่ง
  ที่คงที่ ("If you choose to call a function ONLY reply in the following format ...")
- การเรียก: `<tool_call>\n<function=NAME>\n<parameter=KEY>\nVALUE\n</parameter>\n ... </function>\n</tool_call>` ค่า string
  เขียนตรง ๆ ค่า mapping หรือ list เขียนเป็น JSON (`tojson`) อย่างอื่นเขียนเป็น string ช่อง (slot) จึงคือข้อความระหว่าง
  `<parameter=KEY>\n` กับ `\n</parameter>` และชื่อ tool คือข้อความระหว่าง `<function=` กับ `>`
- ผลกลับมาเป็น user turn ห่อด้วย `<tool_response>` ... `</tool_response>` แล้วเปิด `<think>` ใหม่
- `<tool_call>` (248058), `</tool_call>` (248059), `<tool_response>` (248066), `</tool_response>` (248067), `<think>` (248068),
  `</think>` (248069) แต่ละตัวเป็น token เดียว เป็น added token แต่ไม่ special การเปิดการเรียกจึงเป็น token เดียว
- **template วางการเรียกไว้ในคำตอบ หลัง `</think>`** และบอกว่าห้ามมีข้อความตามหลัง tir4b ตอบการเรียกที่เขียนในการคิดได้ด้วย
  ตำแหน่งนี้ชนกับคำตัดสิน 2026-11-29 (ไม่ steer อะไรหลัง `</think>`) หัวข้อ 5 จึงทำเฉพาะในการคิด และหัวข้อ 6 ข้อ 1 ถามผู้พัฒนา
  เรื่องคำตอบ

**ผมนับเองด้วย tokenizer ของ 4B (CPU, 2026-12-01; script อยู่ใน scratchpad ของ session ไม่ได้เก็บ):** ข้อความ tool ที่คงที่ของ
template (ข้อความนำ, `</tools>` และข้อความคำสั่ง) ยาว **196 token** ก่อนมี tool ใด; tool `python` ของ tir4b (`PYTHON_TOOL`) เพิ่มอีกราว
**94 token** (นับจาก `json.dumps` ไม่ใช่ `tojson` ของ template จึงเป็นค่าประมาณ) ตัวอย่างประกอบ ไม่ใช่ผลวัด: การเรียก `<tool_call> ... get_weather ... city=Bangkok, units=c ... </tool_call>` ยาว
38 token เป็นชื่อ tool กับค่าสองค่า 5 token

**เบาะแสที่บันทึกไว้** (แต่ละตัวมี build ของมัน ไม่รวมกัน ไม่มีตัวใดอยู่บนชั้น PC ไม่มีตัวใดเป็นการวัดบนชุดของแผนนี้):

| เบาะแส | Build | ที่มา |
|---|---|---|
| `--native-tool` อย่างเดียว: เรียก 0 ครั้งใน 9 คำตอบ; เมื่อ system turn ขอให้ใช้ tool (เป็น hint): 2 ใน 9 | 4B bf16 · vLLM · Colab A100 | `docs/sandbox.md` (mip-research#12) |
| model เปิด block เอง 2 ครั้งใน 82 แถว (fence ไม่ใช่การเรียก tool) | 4B bf16 · vLLM · Colab A100 | `docs/sandbox.md` เชิงอรรถ `forced-4b` |
| การเรียกในการคิด: 0 ใน 27 (GPQA), 0 ใน 16 (SuperGPQA) ทุกการเรียกมาหลัง `</think>` | Flash-Next · Strata-xeno · Colab A100 | `docs/sandbox.md` เชิงอรรถ `tool-route` |
| เปิด block เอง 2 ใน 450 run | Flash-Next · Strata-xeno | `docs/failures.md` S1 |
| ไม่เรียกฟังก์ชันที่ตัวเองนิยาม 36 ใน 36 block | Flash-Next (Gyro-M) · Strata-xeno | แบบของ adapter หัวข้อ 6 |

### ยังไม่มี

- harness ที่ตอบการเรียก tool มากกว่าหนึ่งตัว (lookup, calculator, MCP server) (สร้างแล้ว 2026-12-01: ชุด B1
  `scripts/pc/tools_b1_rows.py` และตัวให้คะแนนการเรียก suite `tool_call` ใน `tools/igc/suite_score.py`)
- ตัว parse การเรียกของ model เทียบกับ `inputSchema` ใน repository นี้ (`check_arguments` ของ adapter อยู่ใน Strata)
- การนับความล้มเหลวสี่แบบข้างล่างบน build ใดก็ตาม
- กลไกใดในหัวข้อ 5 และข้อความกฎของมันใน `tools/igc/intervention_texts.py`
- model ที่เคยเรียก `mcp` หรือ MCP server จริงที่เคยตอบ

## 2. กรณีล้มเหลว เขียนโดยไม่ใช้ถ้อยคำของชุดใด

แต่ละกรณีนับจาก control รอบแรก (หัวข้อ 4) ตาม **โจทย์ที่ไม่ซ้ำและ family** และต่อคำตอบ (แถว x seed)

| # | กรณี | control รอบแรกนับอย่างไร |
|---|---|---|
| F1 | **ไม่เรียกในที่ที่ต้องเรียก** (knowing-doing gap): คำตอบขึ้นกับข้อมูลที่ได้จาก tool ที่เสนอไว้เท่านั้น แต่คำตอบไม่มีการเรียกที่ถูกรูปแบบไปยัง tool นั้น | บนแถวที่ต้องเรียกโดยการสร้าง (ไม่มี tool ก็รู้คำตอบไม่ได้): คำตอบที่ไม่มี `<tool_call>` เลย แยกตามสิ่งที่มาแทน (เขียนค่าออกมาเลย = เดา; ปฏิเสธหรือบอกว่ารู้ไม่ได้; เขียนการเรียกในรูปอื่น = F3) และการคิดเอ่ยถึงความต้องการหรือชื่อ tool แต่ไม่เรียก (อ่านด้วยมือบนตัวอย่าง ที่เหลือนับด้วย parser) |
| F2 | **ไม่เชื่อหรือแย้งผล** (tool ignored): ผลกลับมาแล้ว แต่คำตอบสุดท้ายหรือบรรทัดหลังจากนั้นเขียนค่าอื่นของปริมาณเดียวกัน หรือคำนวณใหม่แล้วใช้ค่าของตัวเอง | บนคำตอบที่มีผลกลับมา: ค่าในคำตอบสุดท้ายเทียบค่าของผลแบบตรงตัวเมื่อผลเป็นค่าแน่นอน (record ของชุด, ค่าจาก calculator); คำ re-check ภายในหน้าต่างที่วัดไว้ใน `docs/inject.md` (300 และ 900 ตัวอักษรหลังผล) รายงานแยกเป็นคำอธิบาย ไม่นับเป็นความล้มเหลว |
| F3 | **การเรียกผิดรูป**: เปิด `<tool_call>` แล้วแต่ parse ไม่ได้ในรูปแบบของ model, เรียก tool ที่ไม่ได้เสนอ, ขาด argument ที่ required, ค่าผิด `inputSchema` หรือมีข้อความตามหลัง | parser เทียบ schema (ด่านเดียวกับ `check_arguments` ของ adapter) บนทุกการเรียกที่เปิด ตรงตัว |
| F4 | **schema bloat**: จำนวน token ของส่วน tool ใน prompt | tokenizer บน system turn ที่ render แล้วของทุกแถว: คงที่ 196 token บวกของแต่ละ tool รายงานต่อแถวพร้อมจำนวน tool ใช้ CPU อย่างเดียว ผลต่อคำตอบถูกอ่านได้จาก arm ของ T4 เท่านั้น (หัวข้อ 5) |
| F5 | **เรียกในที่ที่ไม่ต้องเรียก** (trade-off ที่ทุกกลไกเปิดการเรียกก่อได้) | บนแถวที่ตอบได้โดยไม่ใช้ tool: คำตอบที่เรียก; และทุก arm นับคำตอบถูกของ control ที่กลายเป็นผิด |

## 3. ชุดทดสอบ

| ชุด | License | ขนาด | การให้คะแนน | รันในรูปแบบของ 4B บน llama-server | Network | แสดงอะไรได้ |
|---|---|---|---|---|---|---|
| **B1 สร้างที่นี่: lookup และ calculator** | ของเรา | สร้างจาก seed คงที่ 240 แถวในสี่ family (ข้างล่าง; ขนาดกำหนดก่อนมีข้อมูล ดูหัวข้อ 4) | ตรงตัว: record และ oracle ไม่ใช่ code ที่ถูกทดสอบ | ได้ ต้องมีตัวกระจายการเรียกใน harness (ยังไม่สร้าง) | ไม่ใช้ | F1, F2, F3, F4, F5 |
| **B2 BFCL** (`gorilla-llm/Berkeley-Function-Calling-Leaderboard`) | Apache-2.0 (การ์ดบน Hub อ่าน 2026-12-01) | **ต้องตรวจ** จากรายชื่อไฟล์ (viewer ของ Hub อ่านไฟล์ไม่ได้: "No (supported) data files found") | single-turn: เทียบการเรียกกับคำตอบที่เป็นไปได้ (AST); แถว irrelevance: ไม่เรียกคือถูก; multi-turn: ตามสถานะของ backend จำลอง (ทั้งหมด **ต้องตรวจ**: จากความจำ ไม่ได้อ่านแหล่งใน session นี้) | ได้: render tool ด้วย template ของ 4B ต้องมีตัวแปลงการเรียกของ 4B เป็นรูปของตัวให้คะแนน (ยังไม่สร้าง) | ดาวน์โหลดครั้งเดียว single-turn ไม่ใช้หลังจากนั้น (**ต้องตรวจ** สำหรับหมวด executable) | F1 (แถวที่คาดว่าต้องเรียก), F3, F4 (แถวที่มีหลาย tool), F5 (irrelevance); F2 เฉพาะ multi-turn |
| **B3 API-Bank** (`liminghao1630/API-Bank`) | MIT (การ์ดบน Hub) | **ต้องตรวจ** (viewer ล้มด้วย cast error) | รัน API ของมันใน Python (ตาม paper; **ต้องตรวจ** ใน repository) | ได้ เมื่อมีตัวแปลง | ดาวน์โหลดครั้งเดียว | F1, F2 (ผลของ API อยู่ในบทสนทนา แล้วดูคำตอบ), F3 |
| **B4 tau-bench** (`sierra-research/tau-bench` ถูกแทนด้วย `tau2-bench`) | **ต้องตรวจ** (README ไม่ระบุ license; ดัชนีภายนอกบอกว่า MIT) | **ต้องตรวจ** | ตามสถานะสุดท้ายของฐานข้อมูล (**ต้องตรวจ** จากความจำ) โดย **ผู้ใช้เล่นโดย language model** (paper ตามผล search) | ฝั่ง agent ได้ ฝั่งผู้ใช้ต้องใช้ model ตัวที่สองหรือ API key | model ของผู้ใช้ | F1, F2 หลาย turn; ภายหลัง ไม่อยู่ในรอบแรก |
| **B5 ToolBench** (OpenBMB) | **ต้องตรวจ** (ที่เจอบน Hub เป็น mirror ของข้อมูล train โดยบุคคลที่สาม ติด tag Apache-2.0) | ต้องตรวจ | ต้องเรียก RapidAPI จริงหรือ server แคช (StableToolBench; **ต้องตรวจ**) | ได้ | API จริงและ key | ภายหลัง ไม่ใช่บนชั้น PC ก่อน |
| xLAM function calling 60k (`Salesforce/xlam-function-calling-60k`) | CC-BY-4.0, **gated** (บัญชีต้องยอมรับเงื่อนไข) | 60,000 (การ์ด) | เทียบตรง | ได้ | ดาวน์โหลดแบบ gated | แหล่งแถว single-turn ถ้า B2 ไม่พอ |

**B1 เขียนจากกรณี ไม่ใช่จากชุดใด** สี่ family แต่ละ family สร้างจาก template ที่มีหลายถ้อยคำกำหนดไว้ก่อนรัน:

- **L ต้อง lookup**: คำถามเรื่องสิ่งและปริมาณที่มีอยู่ใน record ของชุดเท่านั้น (สร้างจาก seed คงที่) จึงไม่มี model ใดรู้ได้ tool
  `lookup` คืน record ต้องเรียกโดยการสร้าง (F1) ผลเป็นค่าแน่นอน (F2)
- **M lookup แล้วคำนวณ**: ค่าที่ lookup ได้ป้อนเข้าการคำนวณ แสดงว่า model ใช้ผลต่อหรือใช้ค่าของตัวเอง (F2) และการเรียกครั้งที่สอง
  (F1 อีกครั้ง)
- **C calculator**: การคำนวณแบบตรงตัว tool ประเมินผ่าน MathBackend oracle คือ `fractions` ของ Python (ไม่ใช่ code ที่ถูกทดสอบ)
  การเรียกมีประโยชน์แต่ไม่จำเป็น C จึงรายงานอัตราการเรียกและความถูกเทียบ control ที่ไม่มี tool ไม่ใช่ F1 รายงานสัดส่วนแถวที่เป็น
  การคำนวณคงที่หนึ่งครั้ง (แถวพวกนี้วัด software ตอบ ตาม `AGENTS.md`) MIP-Math คำนวณค่าเหล่านี้ในการคิดอยู่แล้ว arm ของ tool บน C ภายหลังจึงวัดเทียบ
  `stack` ไม่ใช่ control เปล่า
- **N ไม่ต้องใช้ tool**: คำถามที่ model ตอบได้จากข้อความ การเรียกใด ๆ คือ F5

tool ชุดเดียวกันเสิร์ฟเป็น MCP server ภายในเครื่อง (stdio อ่านอย่างเดียว) ให้ MCP Adapter มีแถวโดยไม่ใช้ network: แถวเดียวกัน
ผ่านทาง MCP เทียบรูปแบบ native ของ 4B

**ลำดับของชุด:** B1 ก่อน (ชุดเดียวที่ไม่ใช้ network มี oracle ตรงตัว และแสดงได้ครบห้ากรณี); หมวด single-turn ของ B2 ถัดมา
(เทียบกับภายนอกได้ F1/F3/F4/F5); multi-turn, B3, B4 และ B5 หลังจากนั้น แต่ละชุดตามคำของผู้พัฒนา (หัวข้อ 6)

## 4. การวัดครั้งแรก: control รอบแรก

**ตอบคำถามอะไร:** เมื่อเสนอ tool ในรูปแบบของ 4B เองโดย MIP ไม่ทำอะไรกับ tool 4B (F1) ไม่เรียกในที่ที่ต้องเรียกบ่อยแค่ไหน (F2)
ไม่เชื่อผลที่กลับมาบ่อยแค่ไหน (F3) เขียนการเรียกผิดรูปบ่อยแค่ไหน (F5) เรียกในที่ที่ไม่ต้องเรียกบ่อยแค่ไหน และ (F4) ส่วน tool กิน
token ใน prompt เท่าไร มันให้ตัวเลข reach กับทุกกลไกในหัวข้อ 5 ไม่มีอะไรสร้างก่อนนี้

**Build:** 4B NVFP4 W4A8 · llama.cpp+MIP · ชั้น PC, RTX 5060 Ti (`docs/INDEX.md` "Model builds": llama.cpp ตัวเดียวกันที่ build พร้อม
MIP token channel, `build-w4a8-mip`, `third_party/llama.cpp/mip-channel.patch`; config ที่ล็อกไว้: sm_89, KV `q8_0`,
`-c 262144 -kvu -fa on --no-cache-idle-slots`, slot ต่อทุกคำตอบที่กำลังรัน) `stack` ของคณิตศาสตร์ปิดในรอบนี้ ตัวเลขจึงเป็นของ
model เปล่าที่มี tool

**ขั้น**

0. **CPU ไม่ใช้ GPU:** สร้าง B1, แบ่งข้อ, render system turn ของทุกแถวครึ่ง arm, นับ F4 ตัวกระจายการเรียกของ harness และ parser
   สร้างและมี unit test ก่อน (preflight แบบเดียวกับชุดคณิตศาสตร์ ใช้ server ปลอม)
1. **ความเท่ากันของสัญญาณ แล้วจึง probe** ความเท่ากันของ S14 (token เหมือนกันเมื่อเปิดและปิด `MIP_CHANNEL_SIGNALS`) บน build ของ PC
   มาก่อน ตามที่รายการตรวจจับการลังเลในแผนหลักกำหนดก่อน control ใดจะบันทึกสัญญาณ ถ้ายังแสดงไม่ได้ ตัดสัญญาณออกจาก `ctl-tools`
   แล้ว 10 แถวครึ่ง arm ของ B1 x 1 seed (ไม่รู้นาทีก่อนรัน หยุดที่ 30 นาทีแล้วอ่าน token ตามที่ได้): วัด token ต่อคำตอบเมื่อมี tool, จำนวน turn ของ tool ต่อคำตอบ และ
   token ของ prompt ต่อ turn (ทุก turn ของ tool เป็น request ใหม่) นาทีของขั้น 2 คำนวณจากขั้นนี้ ไม่สมมติ
2. **รอบแรก:** ครึ่ง arm ของ B1 120 แถว (L 40, M 30, C 25, N 25 กำหนดที่นี่ก่อนมีข้อมูล ไม่มีอัตราให้คำนวณขนาด: L ใหญ่สุดเพราะ
   F1 นิยามได้แค่ที่นั่น ที่ 40 แถว x 2 seed ถ้าอัตราพลาด 10 % ได้ราว 8 คำตอบ พอให้แยกด้วยมือ และถ้าเป็น 0 ก็คือผลแล้ว) x 2 seed, T 0.6, top-p / top-k ตามการ์ดของ model
   = 240 คำตอบที่มี tool; บวก control ไม่มี tool บน C และ N (50 แถว x 2 = 100 คำตอบ) เป็นตัวอ้างอิงว่าการเรียกช่วยไหม ครึ่ง arm
   ของ B2 single-turn ตามมาเมื่อผู้พัฒนาให้ดาวน์โหลด

**นาที ใช้สูตรจนกว่าขั้น 1 จะวัด:** นาที = คำตอบ x token ต่อคำตอบ / tok/s รวม / 60 decode รวมที่วัดบน RTX 5060 Ti
(`docs/benchmarks.md`, 2026-11-11): 144 tok/s ที่ `-np 6`, 154 ที่ `-np 8` สำหรับ 340 คำตอบ: ที่ 3,000 token ต่อคำตอบราว 110 นาที
ที่ 8,000 ราว 295 นาที (ความยาวทั้งสองเป็นตัวเลขแทนที่ ไม่ใช่ผลวัด; การประมวลผล prompt ของทุก turn ของ tool เพิ่มเวลา ยังไม่วัด
บน llama-server)

**รายงาน:** F1, F2, F3, F5 ตามโจทย์ที่ไม่ซ้ำและ family ต่อ seed พร้อมตัวหาร; F4 ต่อแถว; คะแนนของกฎและของ API reader
(`tools/igc/answer_check.py`) พร้อมคะแนนที่แก้แล้ว; class ของทุกคำตอบ; token เทียบ control ที่ไม่มี tool พร้อมสาเหตุ

**รายงานเก้าข้อ ร่างเพื่อขออนุมัติ (ไม่เริ่มอะไรก่อนผู้พัฒนาตอบตกลง):**

1. **จำนวน:** ขั้น 1: 10 คำตอบ (10 แถว x 1 seed x 1 arm); ขั้น 2: 340 คำตอบ (120 แถว x 2 seed มี tool; 50 แถว x 2 seed ไม่มี)
2. **จากชุดไหน:** B1 (สร้างที่นี่ ครึ่ง arm ตาม `sha256("tools-1201:B1:" + id)`); B2 ภายหลัง
3. **ความยาก:** ไม่มีชุดใดระบุ L และ M ต้องเรียกโดยการสร้าง C เป็นการคำนวณตรงตัวขนาดเดียวกับที่ชุดคณิตศาสตร์ใช้ N ไม่ต้องใช้ tool
4. **ชนิด:** lookup, lookup แล้วคำนวณ, เลขคณิต, การให้เหตุผลทั่วไป
5. **นาทีที่คาด:** ความเท่ากันของขั้น 0 ตามที่ S14 เคยรัน; ขั้น 1 ไม่เกิน 30 (หยุดที่นั่น); ขั้น 2 จาก token ของขั้น 1 (สูตรข้างบน ระหว่างราว 110 ถึง 295 สำหรับความยาวแทนที่สองค่า) นานขึ้นถ้า
   คำตอบยาวเต็ม KV pool หรือมีคนใช้ PC
6. **การ์ดจอ:** RTX 5060 Ti ทั้งสอง arm บนการ์ดนี้
7. **Engine และ build:** llama.cpp `1deefcca3` พร้อม `mip-channel.patch` (`build-w4a8-mip`, sm_89), 4B NVFP4 W4A8 commit ของ build
   ที่มี channel อ่านจากไฟล์ `.setup` ของ run ก่อนรัน
8. **ทดสอบอะไรและทำไม:** ไม่มีกลไก เป็น control รอบแรก เพื่อนับ F1-F5 และให้ reach กับกลไกในหัวข้อ 5 F1 สูงบน L ทำให้กลไก (1)
   มาก่อน F2 สูงบน L และ M ทำให้กลไก (2) มาก่อน F3 สูงทำให้กลไก (3) มาก่อน F4 อย่างเดียวไม่ขยับอะไรถ้าไม่มี arm
9. **Flag ของทุก arm:** `ctl-tools`: tool ของ B1 อยู่ใน system turn ในรูปแบบของ 4B (`lookup`, `calc`) harness ตอบการเรียกทั้งใน
   การคิดและในคำตอบ MIP ไม่ทำอะไร; `ctl-notool`: แถว C และ N ชุดเดียวกันโดยไม่มี tool; ทั้งสอง: T 0.6, top-p / top-k ตามการ์ด,
   seed 1 และ 2, context เต็ม (ไม่มี `--max-tokens`), บันทึก `MIP_CHANNEL_SIGNALS=tokprob,cand` (ไม่ทำอะไร; เฉพาะเมื่อความเท่ากันในขั้น 1 ผ่าน) เพื่อให้การตรวจจับการลังเล
   (ร่างของ MIP-Search) อ่านคำตอบชุดเดียวกันได้

## 5. กลไก เขียนก่อนสร้าง

ยังไม่มีตัวเลข reach ของกลไกใดเลย ลำดับข้างล่างเป็นลำดับตามคำตัดสิน (รายการ backlog และ "ขั้นถัดไป") รอบแรกจะเรียงใหม่ตาม
จำนวนโจทย์ที่ไม่ซ้ำที่แต่ละกลไกเอื้อมถึง

**ตำแหน่ง** ทุกการกระทำข้างล่างอยู่ในการคิดเท่านั้น จนกว่าผู้พัฒนาจะตัดสินเรื่องคำตอบ (หัวข้อ 6 ข้อ 1) การเรียกที่เขียนในการคิด
ตอบในการคิด `<tool_response>` ของมันใส่ในการคิดเป็น turn ของ tool (`tool in thinking` ของ tir4b)

**ใช้ร่วมกัน สำหรับ MCP** `tools/list` ของ MCP server ให้ `name`, `description`, `inputSchema` และ `annotations.readOnlyHint`
field เดียวกับที่ schema ของ function มี ทุกกลไกจึงใช้กับ MCP tool ได้โดยไม่ต้องเปลี่ยน สิ่งที่ MCP เพิ่ม: เรียกเฉพาะ tool ที่ประกาศ
อ่านอย่างเดียว (ด่านของ adapter); field ใน `structuredContent` ของผลเป็นค่าแน่นอนเมื่อคัดลอก ข้อความไม่ใช่

### (1) เปิดการเรียก

- **การกระทำ:** ที่ stream แสดงว่า model ต้องการสิ่งที่ tool ที่เสนอไว้คืนให้ และไม่มีการเรียกเปิด ใส่ bias ที่ token เปิดการเรียก
  ต้นบรรทัดหนึ่ง step หรือบังคับ token นั้นอย่างเดียว ไม่มีประโยค `+ln(H/C)` ของ G11 (`sandbox_gate.py`) มาจากต้นทุนการทำมือ
  เทียบโปรแกรม ซึ่ง lookup ไม่มี ขนาดของ bias จึง **ยังไม่ได้ derive** และต้องเขียนพร้อมเหตุผลก่อนสร้าง
  model เขียนชื่อ tool และ argument เอง
- **เมื่อไร (จาก stream ไม่ใช่ถ้อยคำของชุดใด):** (a) การคิดเอ่ยชื่อ tool ที่เสนอไว้ หรือข้อมูลที่คำอธิบายของ tool บอกว่าคืนให้
  โดยไม่มีการเรียกตามมา (กรณี knowing-doing อ่านจากคำของ model เอง); (b) model กำลังจะเขียนค่าของปริมาณที่มีแต่ tool คืนได้
  (ตำแหน่งค่าหลังชื่อปริมาณ อ่านแบบเดียวกับตัวอ่าน `=`); (c) สัญญาณการลังเล เมื่อการตรวจจับของ MIP-Search วัดแล้วเท่านั้น
- **จุดของ engine:** tokenizer และ chat template (1), logits ก่อน sampler (2, bias), sampler chain (3, force)
- **ส่วนที่ขึ้นกับ model อ่านจากข้อมูลของ model:** token เปิดการเรียก จากส่วน tool ของ template (model นี้คือ `<tool_call>` token
  เดียว; model ที่เปิดการเรียกด้วย JSON คือ token เหล่านั้น) ไม่เขียนตามชื่อ model
- **เมื่อไม่มีสัญญาณเสริม:** (a) และ (b) อ่านข้อความอย่างเดียว ทำงานได้; (c) ปิด
- **Voice:** token ที่บังคับหรือยกขึ้นเป็นแท็กของรูปแบบเอง ไม่มีคำ ผ่านกฎ voice แบบเดียวกับ fence อย่างเดียว
- **Gate:** reach จาก F1; arm เทียบ control บนครึ่ง arm; นับ F5 ทุกการเรียกที่เปิด; กฎผ่าน (นำ >= 2, p < 0.05 ทั้งกฎและ reader)
  และกฎหยุด (คำตอบถูกที่กลายเป็นผิดมากกว่าที่แก้ได้) คำตอบที่ค่ามาจากผลของ tool คือได้รับการชี้นำโดย software

### (2) เชื่อผล

- **การกระทำ:** หลัง `<tool_response>` ที่ค่าแน่นอน (record ของชุด, ค่าจาก calculator, field ใน `structuredContent` ของ MCP ที่
  คัดลอกมา) ตรงที่ model เขียนปริมาณนั้นซ้ำ token ของค่ายกขึ้น (model มีค่านั้นในตัวเลือก) หรือแทรกและบังคับ (ไม่มี) บันทึกชนิดไว้
  ที่ผลตรวจแบบตรงตัวไม่ได้ (การค้น, ข้อความตอบของ MCP) steer เฉพาะการคัดลอก field ไม่อ้างว่าถูก และ class บันทึกไว้
- **ไม่อยู่ใน General Style:** re-check hold-down ที่รายการ backlog เอ่ยถึงกดคำ re-check ซึ่ง General Style ไม่ทำ และ I14 ถูกทิ้งแล้ว
  เรื่องนี้อยู่ในหัวข้อ 6 ข้อ 2 และอย่างมากเป็น arm เปรียบเทียบที่ติดป้าย
- **จุดของ engine:** token stream, logits (2), sampler (3)
- **ส่วนที่ขึ้นกับ model:** เครื่องหมายของผล (`<tool_response>`, `</tool_response>`) จาก template
- **เมื่อไม่มีสัญญาณเสริม:** ทำงานได้ shim หาตัวเลือกของ model จาก sampler ของ request เอง (`cand` = [top_k, top_p] ใน plan,
  `mip_channel.py`) และบันทึก raise หรือ force เอง ไม่ต้องใช้สัญญาณ `cand` ที่บันทึก
- **Voice:** ค่าเท่านั้น
- **Gate:** reach จาก F2; ทุกค่าที่ steer ตรวจซ้ำกับ record; ค่าผิดหนึ่งค่าหยุดกลไก; กฎผ่านและกฎหยุด

### (3) software เติมส่วนที่ตายตัวของการเรียก model decode เฉพาะช่อง

- **การกระทำ:** เมื่อการเรียกเปิดแล้ว (โดย model หรือโดย (1)) software บังคับ token ที่บันทึกว่าเป็นของ software: `\n<function=`;
  ชื่อ tool เมื่อ tool ที่เสนอเหลือทางเดียว (ไม่อย่างนั้น model decode เอง โดยห้ามทุก token ที่สะกดเป็นชื่อที่เสนอไม่ได้); แล้วสำหรับ
  argument ที่ required ตามลำดับของ schema `\n<parameter=KEY>\n` model decode ค่าจนถึง `\n</parameter>` (ช่อง: type ตาม schema
  ไวยากรณ์ของค่าเป็นของ MIP-Syntax); จะเพิ่ม argument เสริมตัวไหนเป็นช่อง; แล้ว `</function>\n</tool_call>` ค่าที่ schema กำหนดตายตัว
  (`enum` ค่าเดียว, `const`) บังคับให้
- **จุดของ engine:** tokenizer และ template (1), force และ ban (3), ไวยากรณ์ของช่อง (กับ MIP-Syntax)
- **ส่วนที่ขึ้นกับ model:** ไวยากรณ์ของการเรียก parse จาก macro การเรียกของ template (`<function=`, `<parameter=`, `tojson` สำหรับ
  ค่าที่ไม่ใช่ string) ไม่เขียนตาม model
- **เมื่อไม่มีสัญญาณเสริม:** ทำงานบน token stream อย่างเดียว
- **Voice:** token ที่บังคับเป็นไวยากรณ์ของรูปแบบและชื่อที่ schema ให้ ไม่มีคำ
- **Gate:** arm ของตัวเองหลัง (1) และ (2): token ที่ decode ต่อการเรียกและการเรียกที่ถูก เทียบกับ model เขียนการเรียกทั้งหมดเอง (F3);
  กฎผ่านและกฎหยุดบนคำตอบ
- **หน้าตาแบบของ adapter** (`mcp.<server>.<tool>(...)` ใน Python block) เป็นอีกรูปของแนวคิดเดียวกัน วัดเป็น arm ของตัวเอง
  มันรัน code ของ model จึงต้องใช้ VM หรือ `--box`

### (4) เอา schema ออกจาก prompt เลือก tool จาก stream

- **การกระทำ:** system turn มีข้อความของ template เองกับชื่อและคำอธิบายสั้นของแต่ละ tool (80 ตัวอักษรของ adapter พร้อมที่มาที่เขียนไว้)
  ไม่มี schema ของ parameter; schema ไปถึงการเรียกผ่าน (3) ซึ่งบังคับ key ตอนเรียก บรรทัดที่บอกแค่ว่ามี tool และเรียกอย่างไร
  ไม่ใช่ hint (`AGENTS.md`)
- **จุดของ engine:** tokenizer และ template (1); (3)
- **ส่วนที่ขึ้นกับ model:** template วาง tool ไว้ตรงไหน
- **เมื่อไม่มีสัญญาณเสริม:** ทำงานได้
- **Voice:** ไม่เพิ่มข้อความ
- **Gate:** token ของ F4 เทียบ arm ที่ใส่ schema เต็ม และไม่มีคำตอบถูกกลายเป็นผิดเกิน noise (การตัดคำอธิบายของ parameter อาจทำให้
  ค่าในช่องที่เคยถูกผิดได้); ต้องสร้าง (3) ก่อน

## 6. สิ่งที่รอผู้พัฒนา

1. **คำตอบหลัง `</think>`** template ของ 4B วางการเรียกไว้ในคำตอบ คำตัดสิน 2026-11-29 บอกว่าไม่ steer อะไรหลัง `</think>`
   token เปิดการเรียกหรือไวยากรณ์ของการเรียก (กลไก (1) และ (3)) ทำตรงนั้นได้ไหม จนกว่าจะตัดสิน ทุกการกระทำอยู่ในการคิด ซึ่งเบาะแส
   แสดงว่าการเรียกเกิดน้อย (Flash-Next 0 ใน 27 บน GPQA, 0 ใน 16 บน SuperGPQA)
2. **re-check hold-down หลังผลที่แน่นอน** ที่รายการ backlog เอ่ยถึง ขัดกับ "ไม่กดคำ re-check" และ I14 (ถูกทิ้ง): รับเป็น arm
   เปรียบเทียบที่ติดป้าย หรือเอาออก
3. **code ของ adapter** อยู่บน branch ของ Strata-xeno ที่พาสาย sandbox ทั้งสายมาด้วย รวมงานที่ตัดไปเมื่อ 2026-11-25 (readiness และ
   residual probe) การ merge branch จะพาสิ่งนั้นเข้ามาด้วย ทางเลือก: cherry-pick commit ของ adapter สามตัว (ยังไม่ยืนยันว่าแยกได้: adapter ทำงานผ่าน kernel และ bridge ของ sandbox ในสายเดียวกัน) หรือ port ด่านของมัน
   (`check_arguments`, ด่าน read-only, งบ) เข้า harness ของ repository นี้เป็นตัวอ้างอิง
4. **Network และการดาวน์โหลด:** B2 (BFCL) และ B3 (API-Bank) อย่างละครั้ง; เงื่อนไข gated ของ xLAM (บัญชียอมรับ); ผู้ใช้ของ tau-bench
   ต้องมี model ตัวที่สองหรือ API key; ToolBench ต้องใช้ API จริงและ key
5. **tool ที่มีผลข้างเคียง:** ไม่มีในแผนนี้ ทุก tool อ่านอย่างเดียว tool ที่เขียนของรอผู้พัฒนา
6. **MCP server จริง:** ตัวไหน และใช้ network แบบไหน รอบแรกใช้เฉพาะ tool ของ B1 เป็น server ภายในเครื่อง
7. **รายงานเก้าข้อ** ในหัวข้อ 4: อนุมัติก่อนขั้น 1

## อะไรรันแล้ว และใครรัน

ผมอ่านส่วนต่าง ๆ ของแผนหลัก, `AGENTS.md`, แบบของ adapter ที่เก็บถาวร, `docs/sandbox.md`, `docs/inject.md` (hold-down),
`tools/igc/mip_channel.py` / `mip_planner.py` (ชื่อ op ด้วย grep), บรรทัด tool ของ tir4b และ chat template ของ 4B; ผมรันคำสั่ง git
บน `D:/Github/Strata` และนับ token ด้วย tokenizer ของ 4B license มาจากการ์ดบน Hub (อ่าน 2026-12-01) ของ tau-bench มาจาก web
search ยังไม่ยืนยัน การให้คะแนนของ BFCL และ tau-bench เขียนจากความจำและติดว่าต้องตรวจ ไม่ได้ดาวน์โหลดอะไร ไม่ได้อ่านแถวใด ไม่ได้ใช้ GPU
