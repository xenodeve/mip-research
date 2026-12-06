# References: other people's work MIP stands beside

The developer's request, 2026-12-06 (translated from the Thai): "Create a new reference md and add the other people's papers we must
cite. Find as many more papers as possible, to be as complete as possible, so we know where MIP stands in the research field."

[ภาษาไทย](references.th.md)

## What this page is and how to read it

It is the list of published work to cite beside MIP and to measure MIP against, merged from four topic searches made on
2026-12-06 (decoding-time intervention, tools and code, retrieval and uncertainty, and loops, syntax and quantization) and a fifth
the same day, an adversarial search for the work closest to paper 1's claims (runtime control layers, text inserted into the
reasoning, forced closes, exact checks during decoding; sections R19 and R20 and rows added to R3, R8, R14, R17 and R18). Each paper has
one row, under the section where it matters most, and a paper found by more than one search has its relations merged. The searches
looked for topics, never for this project. The section "Where MIP stands" comes first; the tables follow by module.

**Relation tags** (the `Rel.` column), as the searches used them:

- **a**: prior art for the same mechanism (the same act, or the same trigger, somewhere else);
- **b**: the same phenomenon seen another way (evidence for or against a problem MIP has recorded);
- **c**: a contrast approach that reaches a similar end by training, RL, multi-agent pipelines, prompting or hidden-state reads or
  writes, where MIP edits the token stream with no weight change;
- **d**: a baseline MIP should be compared with;
- **bg**: background, a survey or a benchmark with no closer relation.

**MIP entries**: the ids of [interventions](interventions.md) (`IV-...`), [problems](problems.md) (`PB-...`) and the
[cross-module checklist](cross-module.md) (`CM-...`) that the row bears on, then the modules named. An id is given where a search named it,
or, for a row added during the merge, where the entry was read; every id was checked to exist. No MIP run value appears on this page; the numbers in it are the papers' own, each in its
paper's row.

**Read level** (the `Read` column): what was read to write the gist.

- **full**: the full text was read for the point in the gist;
- **full (2nd pass)**: a separate verification pass read the full text; the merge confirmed only the id, title and first author;
- **abs+**: the abstract was read again during the merge and the gist's numbers were checked against it (the spot-check below);
- **abs**: the searcher read the abstract page;
- **meta**: title, authors, arXiv id and year were checked against arXiv's own metadata, but the gist comes from the title and known
  content and was not checked against the abstract (all of the retrieval search's rows, and the rows of the loops-syntax-quantization
  search not marked as read). Quote a number from a `meta` row only after reading the paper.

**What was checked, and how.** Every arXiv id in the tables (422 of them; 359 from the first four searches, 53 from the fifth, 10 added for paper 1's reviewer questions) was looked up in the arXiv API on 2026-12-06: its title, its
first author and the year of its first version agree with the row. One title differs from the published one, and the row gives both
(2306.10763). Venues were taken from the paper's own page where a search opened it. A venue that came only from Semantic Scholar's
metadata is marked "(S2, unconfirmed)", and four such venues that looked wrong were dropped (CRAG, Rowen, LM-Polygraph, "Generating
with Confidence"). Several 2026 ids do not match the month their pages give for the first version (2608.14588, for example), so this
page gives ids and years, never months. Anything a search could not open, or a detail its page did not confirm, is in the last
section, ["Not yet verified, do not cite"](#not-yet-verified-do-not-cite), and not in the tables.

**Spot-check during the merge.** Abstracts read again and the gists' numbers checked (read level `abs+`): 2305.13534, 2608.14588,
2510.13940, 2509.06982, 2511.14776, 2602.09598, 2604.05404, 2406.19228, 2310.01798, 2606.00206, 2606.13233, 2502.09061, 2310.07075,
2605.14038, 2604.08281, 2504.04823, 2606.02011, 2609.05587, 2511.10899, 2508.15754, 2603.05344, 2611.32873, 2604.01202, 2603.03305,
2510.07238, 2505.13143, 2503.03149, 2509.03531, 2404.10198, 2501.12835, 2608.22761, 2510.00546, 2603.03332, 2507.02778, 2606.06635,
2604.18567, 2311.08516, 2405.21047, 2601.05693, 2512.12895, 2503.24370, 2502.11948, and the two pages without an arXiv id (the ICML
2026 workshop page of Noel et al., the ACL Anthology page of MemTR). Full text read: 2110.14168 and 2407.18248 (the calculator that
overwrites the value after `=` during decoding; added by the merge). What the spot-check changed:

- 2306.10763: the arXiv title is "Guiding Language Models of Code with Global Context using Monitors"; the published title is kept as
  an alias.
- 2604.05404: venue ACL 2026 (the arXiv comment), not a preprint. 2508.15754: EMNLP 2026. 2510.07238: EACL 2026.
- 2606.00206: the abstract says "a curated set" of overthinking markers; the count of 50 one search gave is not used.
- 2609.05587: post-training gave "limited gains" and activation steering's effect "depends on the model and intervention strength"
  (not "does not help").
- 2501.12835: 35 methods compared (8 recent adaptive-retrieval approaches and 27 uncertainty estimators), not 27.
- 2603.05344: the abstract describes a coding agent's harness and says nothing about detecting repeated tool calls; the hash-based
  repeat guard one search reported moved to the unverified section.
- 2611.32873: the gist now follows the abstract (recipes are format dependent across MXFP6, MXFP4 and NVFP4); the claim about
  Qwen3-4B moved to the unverified section.
- 2603.03305, 2510.07238, LongTailQA: percentages that came from search summaries were removed from the gists and listed as
  unverified.
- DSVD (2503.03149), ATTC (2604.08281), "From Proof to Program" (2511.10899): venues seen only in search results were removed.
- Added: Cobbe et al. 2021 (2110.14168) and Wang et al. 2024 (2407.18248), from their full text.
- Added from a second verified list (each checked against its arXiv full text by a separate verification pass; ids and titles
  confirmed again in the arXiv API here; read level `full`): 2611.13107, 2602.11202, 2501.07824, 2612.00779, 2607.20129, 2603.22016.
  The same pass corrected COMPASS (2511.14776): its attention bias moves toward the prompt context, and its risk gate is a trained
  XGBoost classifier, so it is not training-free in the strict sense.

**The fifth search (paper 1's closest work), merged 2026-12-06.** Every one of its 53 arXiv ids was looked up again in the arXiv
API here (title, first author, year of the first version, comment and journal-ref): all agree with the rows. Abstracts read again and
the gists checked (read level `abs+`): 2603.27905, 2611.08811, 2606.12747, 2602.07470, 2606.22085, 2609.03633, 2510.11713, 2603.20620,
2406.16838, 2308.03188, 2603.16331, 2506.15894, 2603.11495, 2503.16779, 2506.04611, 2508.03500, 2505.15276, 2605.14746, 2607.22837,
2506.04592. Full text read for the point in the gist: 2606.21121 (Answer Engineering: its Table 8 and the repeated-repair passage)
and 2503.19326 (the tampered reasoning is given in the prompt). SAGE, which has no arXiv id, was checked on its ACL Anthology page
(title, authors, venue, pages, abstract). The other rows of this search are at read level `abs` (the searcher read the abstract).
What the spot-check changed:

- 2606.22085: the arXiv record gives the first author as Sathvik Napa; the venue and pages the search gave are not on the record and
  moved to the unconfirmed details.
- 2603.20620 (ACL 2026), 2505.24863 (EMNLP 2025) and 2406.16838 (TMLR): venues not on the arXiv record, moved to the unconfirmed
  details.
- 2606.21121: the inserted-text example and the verbosity under dense fallback edits are quoted from the full text; the verbosity is
  tied there to a high density of fallback edits, not to the model's size.
- 2602.04246 (CoLT), which the search listed as verified late, is already in R6.

**Ten papers added for paper 1's reviewer questions (2026-12-06).** Searched by topic for the outline's Q1, Q5, Q10 and Q12 (tool under-use by small or low-bit models, hints and biasing cues, distracting or contradictory context). Each was opened on its arXiv abs page here: title, first author, year of the first version and the comments field agree with the row, and the gist quotes the abstract (read level `abs+`): 2305.15852 (R1), 2605.09252 and 2608.23651 (R7), 2302.00093, 2410.05229 and 2402.14848 (R11), 2608.06564 (R16), 2305.04388, 2505.05410 and 2310.11324 (R20). Seen and not added: 2602.04935 (withdrawn by its authors), 2608.25198 (activation steering of the call rate), 2511.22138 (accuracy by size only), 2504.06514 and 2502.08235 (not needed for a question).

## Where MIP stands

MIP edits the token stream while the model decodes and changes no weights. It steers values that software computed or checked exactly
into the thinking, at the place where the model writes them and in the model's own voice. It steps back from a line an exact check
proves false, closes loops by their kind, bans structure that cannot parse after `</think>`, and steers a retrieved fact in after a
step back before a guessed name. Against the papers found, it stands as follows.

### What we did not find anywhere else

These are statements about five searches (the fifth looked for the closest work on purpose), not proofs of novelty; a later search
may find the paper that does it.

- **An exactly computed value steered into a reasoning model's thinking at its slot, in the model's own notation and voice, on a
  model with no training for it.** The act of overwriting a value is not new: since GSM8K (Cobbe et al. 2021, 2110.14168), a
  calculator has overridden the tokens after `=` during decoding. That was done inside `<<...>>` annotations the model was fine-tuned
  to write, and Wang et al. 2024 (2407.18248) do the same through a LogitsProcessor, again on a format the model was trained on.
  Toolformer and Calc-X train the calls; IGC builds the calculator into the model. Not found: the same act on a model's natural
  notation, with no annotation format and no training, inside the thinking, joined to the rest of MIP's acts.
- **A step back licensed by an exact check, joined to a value steered at its slot.** A decoding-time step back with a correction line
  in the first person already exists (2611.13107 and interwhen, 2602.11202; next section), so MIP's distinct points here are
  narrower: (1) the check is exact and tied to the question, where 2611.13107 checks each identity alone, numerically at sampled
  substitutions; (2) MIP's main route steers the value at its slot as the model writes it, before a wrong value stands (PB-01),
  rather than feedback after the error, and its step back returns to before the wrong value, where 2611.13107 keeps the wrong step in
  the context and discards only what follows; (3) no extra model call, where interwhen forks the model and the other rollback methods
  decide "wrong" with a model (next section); (4) the set of modules working in one stream. Exact checks inside the decode loop also
  exist as constraints rather than steps back: static analysis in monitor-guided decoding (2306.10763), grammar masks, and entity
  tries (GENRE, 2010.00904; graph-constrained reasoning, 2410.13080).
- **A ban, after `</think>`, of a value an exact check proved false.** Grammar masks ban what cannot parse; no ban of a proven-false
  value was found.
- **The build.** No paper measures Qwen3.5-4B as NVFP4 weights with 8-bit activations (W4A8) on llama.cpp on consumer cards. ReSET
  (2606.13233) studies NVFP4 reasoning on another stack; the other quantization papers use other formats and bit-widths. That NVFP4
  loops more than bf16 on this stack remains MIP's own measurement.
- **One protocol through which anyone can intervene in the stream: the study, not the hooks.** The hook set itself is not new. Closest
  on the hooks are AICI (software, not a paper: controllers in WebAssembly that run during token-by-token decoding, integrated with
  llama.cpp, whose interface lists constraining decoding to a set of tokens, backtracking the KV cache to a previous state and
  fast-forwarding known tokens, which are MIP's ban, continuation from a cut point and force, item by item; its README names
  llguidance its maintained successor for constrained decoding) and ATLAS-RTC (2603.27905: biasing, masking and rollback at each
  decoding step, argued as "a distinct layer in LLM systems"). Further off are sequential Monte Carlo steering with probabilistic
  programs (2306.03081; 2504.13139), LMQL (2212.06094) and SGLang (2312.07104), which host constraints and scoring. MIP cannot claim
  the hook interface; what it can claim, as far as these searches found, is the study of what such hooks do when aimed at a reasoning
  model's thinking with exact checks only, and the catalog of interventions and problems with the failures kept
  ([interventions](interventions.md), [problems](problems.md)). Several of these could host a value forced at a slot (AICI fast-forwards known tokens; Answer Engineering appends a forced statement); none was found to report exact values computed by software and steered at their slot in a reasoning model's thinking.

### What is not new, and is cited as prior art

- **Bans for structure** are old: PICARD (2109.05093), grammar-constrained decoding (2305.13971), ToolDec for tool calls (2310.07075;
  Mistral-Instruct tool-use accuracy from 0% to 52% with no fine-tuning), Outlines (2307.09702), XGrammar (2411.15100) and SynCode
  (2403.01632). MIP-Syntax's ban is this mechanism.
- **Constraining only the output block while the reasoning stays free**: CRANE (2502.09061), Thinking Before Constraining
  (2601.07525) and draft-conditioned constrained decoding (2603.03305). This is the shape of MIP's ruling 14.
- **Retrieval triggered by token probabilities or entropy**: FLARE (2305.06983), DRAGIN (2403.10081), DRAD at the entity level
  (2407.09417), TARG (2511.09803) and ETC (2511.09980). A 35-method comparison finds that cheap uncertainty estimators often match
  complex pipelines (2501.12835). MIP-Search's trigger belongs to this family; its act differs.
- **Rollback and resample with a model-based monitor**: a guard model (CARE, 2509.06982), a parallel self-verification architecture
  (DSVD, 2503.03149), a model-based monitor of the partial response (Monitoring Decoding, 2503.03106), latent-space scoring
  (Token-Guard, 2601.21969), the residual stream (LPSR, 2604.18567), the model's own localisation of its first error (Thought-ICS,
  2602.02416), the Antislop backtracking sampler (2510.15061), sentence-level verify-and-refine with two extra LLMs (Streaming-VR,
  2501.07824) and a paragraph-level rewind with a checker LLM in the serving engine (2612.00779).
- **Rollback with a correction line in the first person.** Catch It Where It Happens (2611.13107) checks each identity with SymPy as
  the solution streams; on a failure it keeps the wrong step, discards what follows and appends "Wait, the line above is not correct:
  the left-hand side is ..., but the right-hand side is ...", with both sides' numbers and no right value (instruct models, no
  thinking block). interwhen (2602.11202) forks the model to extract states, runs verifiers and, after a rollback, injects "Wait, ..."
  feedback into the thinking. Both write their lines as the model's own "Wait"; both are the nearest prior art for MIP's line that
  names a path false with its computed reason (IV-M12). SAGE (Findings of EMNLP 2026) is the third exact check in decoding for
  mathematics with no training: each new claim is checked for satisfiability against the symbolic state of the earlier steps, and
  continuations are resampled at math-span boundaries until one is satisfiable (rejection and resampling, not a steered value).
  Answer Engineering (2606.21121) is a deterministic runtime layer outside mathematics that edits the reasoning trajectory by
  hand-authored rules (replace a span, roll back and probe, append a forced statement), with its degradations reported.
- **Acting only where the model is uncertain**: Minimal Test-Time Intervention (2510.13940) applies classifier-free guidance only at
  high-entropy tokens, training-free. It steers by a contrast between distributions, not by a computed value.
- **Writing tokens into the thinking**: Thinking Intervention (2503.24370) inserts or revises thinking tokens; s1's budget forcing
  appends "Wait" or ends the thinking (2501.19393); START's Hint-infer (2503.04625) inserts hints such as "Wait, maybe using Python
  here is a good idea." Apart from the first-person correction lines above, these texts are instructions or hints, the form MIP's
  rule of voice excludes (IV-M14). That text injected into the thinking changes the output is established (Thought Injection,
  2603.20620), and so is a catalog of how models react to it: recovery that improves with size and fails for early interventions,
  doubt that aids recovery and inflates length (2602.07470), and leakage, panic and self-doubt when a model is interrupted or given new
  context mid-thought (2510.11713). MIP's catalog should map onto these names rather than coin new ones; what differs is that MIP's
  inserted content is correct by an exact check.
- **The hook set as a runtime layer**: AICI and its successor llguidance (software), ATLAS-RTC (2603.27905) and Answer Engineering
  (2606.21121). See "One protocol" above.
- **Closing or shortening the thinking on a signal**: DEER (2504.15895, a confident trial answer), ThinkBrake (2510.00546, a
  log-probability margin), answer convergence (2506.02536), AlphaOne (2505.24863, scheduled "wait" then a forced `</think>`), and the
  Qwen3 thinking budget (2505.09388). An injected `</think>` does not reliably end the reasoning: it can continue into the answer
  until a second `</think>`, the more so the more tokens the early exit saved (2609.03633); a "save-thinking" prompt often fails to
  stop the thinking too (2505.15276). Both bear on MIP's loop close (IV-A1). Logit penalties on re-check
  words: NoWait (2506.08343), CALM (2610.25908), the thought-switching penalty (2501.18585) and the marker penalty for quantized
  models (2606.00206). Repeat bans at sampling: DRY (2608.22761).
- **Contrast routes to the same ends**: ROM (2603.22016) closes the thinking when a head trained on hidden states detects
  overthinking; COMPASS (2511.14776) biases selected attention heads toward the prompt context, gated by a trained classifier. Both
  read internal state, the route MIP cut (PB-22).
- **Detecting a loop and committing to an earlier answer**: loop rescue on 2-bit Qwen3 (2606.02011; MATH-500 on Qwen3-8B from 17.2%
  to 74.2%).
- **Splitting computation from reasoning**: PAL (2211.10435), Program of Thoughts (2211.12588), Faithful CoT (2301.13379),
  Logic-LM (2305.12295) and Chain of Code (2312.04474). They act outside the decode loop, or after it.

### The closest prior art, per module

| Module | Closest found | How MIP differs |
|---|---|---|
| All modules (the runtime layer) | Answer Engineering (2606.21121: rule-triggered local edits of the reasoning trajectory during decoding, span replacement, roll back and probe, an appended forced statement, the KV cache rebuilt from the earliest edit; degradations reported); ATLAS-RTC (2603.27905: bias, mask and rollback per step against an output contract); AICI / llguidance (software) | Exact checks instead of hand-authored rules or contracts; values steered at a slot through force, ban and bias instead of span text; acts aimed at the thinking of a reasoning model; the rule of voice; answers classed by who wrote the value |
| MIP-Math | Cobbe et al. 2021 (2110.14168) and Wang et al. 2024 (2407.18248), the calculator after `=`; Catch It Where It Happens (2611.13107) for naming a false line with both sides' values; SAGE (Findings of EMNLP 2026, satisfiability-checked resampling at math spans); Thought-ICS (2602.02416); Tyen et al. (2311.08516): models correct well once told where the error is | No trained annotation format; the value goes in at the model's own `=`, inside the thinking; a step back only on an exact check tied to the question; no resampling |
| MIP-Antiloop | Loop rescue (2606.02011); ROM (2603.22016, contrast: a hidden-state head that closes the thinking); MGT-B (2607.20129, a logit-only loop monitor with KV rollback on a 4-bit 1.5B model); LoopBench's numerical and statement loops (2601.05693); why reasoning models loop (2512.12895); DRY (2608.22761); s1, DEER, ThinkBrake | Closes by loop kind, licensed by a loop read or an exact check rather than model confidence |
| MIP-Syntax | PICARD, ToolDec, XGrammar; CRANE for constraining only the output block | Same mechanism; MIP's question is right answers turned wrong on a 4B model |
| MIP-Tools / MCP Adapter | MemTR (Findings of ACL 2026: uncertainty on tool names and arguments triggers evidence mixed into the FFN); PruneTIR (2605.09931, training-free pruning and suspension of failed calls); the knowing-doing gap measured per model (2605.14038); DeLoop's definition of a tool-call loop (2610.19376) | Reads token probabilities and the stream, not FFN or activations; steers in the model's voice |
| MIP-Search | FLARE, DRAGIN, DRAD; Search-o1 (2501.05366, a search inside the thinking); Verify-and-Edit (2305.03268); kNN-LM and NEST (1911.00172, 2405.19325); GENRE's entity trie | A step back before the guessed name, then the fact steered in the model's voice; the retrieved fact is evidence, never a licence to close |
| MIP-Sandbox | Chain of Code (2312.04474), CodeAct (2402.01030), Self-Debug (2304.05128), monitor-guided decoding (2306.10763); the error taxonomy of code-execution simulation (2512.00215, where tool-augmented reasoning corrected 58% of computation errors in a case study); ReTool (2504.11536, trained) | The program runs in place inside the thinking, with no training; its output is checked against what the model states |

### Independent evidence for problems MIP recorded

- **PB-01, a value steered after the model's own wrong chain is reverted.** Hallucination snowballing (2305.13534): models write
  further false claims to justify an early mistake that they can recognise in isolation (ChatGPT 67% and GPT-4 87% of their own
  mistakes, arXiv version). "Tool Ignored" in ATTC (2604.08281): tool-integrated models keep their own reasoning over a correct
  tool result. Chain disloyalty (2505.13143): even a direct intervention at a hallucination's origin often fails to correct the
  chain. The multi-agent form (2608.14588): checking at each boundary cut hallucination survival from 58.4% to 16.2% compared with
  checking at the end of the pipeline, and checking at the end alone gained 2.3 pp over no checking. ETC (2511.09980) argues that
  single-token triggers fire late, after the error has propagated. The counter-position is ASCoT (2508.05282): in its injection
  setup, late errors hurt more than early ones. Answer Engineering (2606.21121, full text) reports the same shape outside mathematics:
  in difficult cases "the model repeatedly returns to premature SSNHL commitment despite successive rewrites" (its Table 9), the
  runtime repairing the trajectory again and again while the generation kept returning to its early diagnosis. Whether a value put
  into the reasoning is adopted or reverted is split in the literature, which frames PB-01's conditions: tampered result tokens given
  in the prompt as "your previous thought" are adopted over the model's correct steps (2503.19326), while arithmetic errors inserted
  into the model's own thinking are often overridden at the answer, silently (2603.16331) or within one utterance (2506.15894).
  Injected unhelpful thoughts are recognised but recovered from poorly (2506.10979). None of these inserts a correct value, as MIP does.
- **A correction needs an exact external check.** Intrinsic self-correction does not help reasoning and sometimes hurts (2310.01798).
  Feedback must be external and reliable (2406.01297). Models cannot find their own errors but can correct them once given the
  location (2311.08516). Small models need strong verifiers (2404.17140). Prompted self-correction scored 19.8% on MATH-500 against
  28.8% for plain decoding in LPSR's 8B setting (2604.18567).
- **PB-02, a voice from outside.** Partial support, each piece with a caveat. Thought injection attacks (2611.08811): payloads
  written in the target model's own reasoning style reached up to 50% attack success where "the same malicious objective in
  standard prompt injection user voice never succeeds"; but the injection is on the input side (indirect injection), not decoded into
  the thinking, it measures compliance, not re-checks, and the effects of style and thinking tags were specific to the target model.
  Prefill awareness (2606.12747): a stylistic mismatch mainly drives a model to flag inserted assistant-side text as foreign, while a
  preference mismatch mainly drives it to revert; frontier models, assistant turns rather than the thinking, and detection rather
  than re-checks. Thought Branches (2510.27484): off-policy edits to the reasoning have small and unstable effects next to resampling.
  Self-attribution bias (2603.04582): an action framed as the model's own is judged more leniently, in monitoring, not reasoning. Two
  results point elsewhere and must be cited with them. 2602.07470 finds that interventions which trigger doubt help the model recover
  from bad text: there doubt is the recovery, while MIP inserts correct values, so the doubt PB-02 records is a cost. 2606.22085
  finds that reasoning models detect edits to their chains of thought only modestly, their own about as well as others', so a voice
  effect cannot act through explicit detection; it would act on uptake and re-checking. No paper found compares first-person and
  outside-voice text of the same correct content inside the thinking, measured by the re-checks drawn. The published thinking
  interventions that write instructions or hints report gains (item 8 below), and so do the first-person correction lines of
  2611.13107 and interwhen. Self-Correction Bench (2507.02778) finds models fix an error attributed to a user but miss the same error
  attributed to themselves (a 64.5% blind spot); its direction still has to be checked before it is cited either way.
- **PB-03, PB-04, loops of several kinds.** Repetition reinforces itself (2206.02369). Reasoning models fall into numerical and
  statement loops, with semantic repetition coming before textual repetition (2601.05693). Distilled students loop more than their teachers, and temperature is only a
  stopgap (2512.12895). An internal bias toward a first guess triggers overthinking (2505.16448).
- **PB-24, CM-06, a ban changes what the model writes instead.** Grammar-constrained decoding distorts the model's distribution
  (2405.21047), and masking adds a bias that later work tries to remove (2606.01926). On small models, hard constraints give valid
  output with lower accuracy (2605.26128; 2609.23742, models of 0.6B to 4B).
- **PB-22, the hidden-state path.** AxBench (2501.17148) finds prompting the strongest steering method and sparse-autoencoder
  steering not competitive. Read the other side too: for detection, probes on hidden states or attention beat token probabilities
  in several papers (below).

### What MIP's numbers must answer

These are measurements the literature makes necessary, stated so that a MIP result reports them beside its gain.

1. **Token probabilities as a detector.** For hallucinated tool calls, token log-probabilities and 5-sample consensus reached AUC
   0.51 to 0.62 across seven models from 1B to 14B, near chance, while attention and hidden-state probes did better (Noel et al., ICML
   2026 workshop). Token-probability methods over-predict hallucinated entities (HalluEntity, 2502.11948). On instruction-tuned models entropy
   compresses as backbones sharpen, which makes the top-1/top-2 margin the more robust signal (TARG, 2511.09803). A hidden-state probe reached AUC 0.90 against 0.71 for semantic entropy on
   Llama-3.3-70B (2509.03531). MIP-Search and MIP-Tools therefore report the precision of their hesitation mark and its false alarms
   per kind of call or name, against these bars.
2. **Accuracy and reasoning can part.** With a code interpreter, final-answer accuracy rose by up to 19.3 pp while the reasoning was
   judged worse (Tool-Induced Myopia, 2511.10899). MIP's three answer classes say which part did what; that is the reporting this
   asks for.
3. **External evidence can overturn a right answer.** Tools flip answers the model held with strong belief (2508.15754). Agents
   adopt corrupted tool returns, 68.0% of the time for web search (2609.05587). Models override a correct prior with wrong retrieved
   content more than 60% of the time (ClashEval, 2404.10198). Hence the gate of no right answer turned wrong, and the separate counts
   of wrong passages and of facts with no exact check.
4. **Bans cost on small models**: the constraint papers under PB-24 above (2605.26128, 2609.23742). A ban is measured for right answers turned wrong
   against its reference.
5. **Quantization, where the evidence is split.** Liu et al. (2504.04823) report that quantized reasoning models do not produce
   longer outputs. Lotfi et al. (2606.00206) report longer chains under aggressive PTQ, with the right answer reached mid-thinking
   and lost in up to 52% of failures. Alimaskina et al. (2606.02011) report loops and unclosed reasoning at 2 bits. The models,
   methods and bit-widths differ, so none settles NVFP4 W4A8; MIP reports its own build per environment.
6. **A stale or ambiguous gold.** Benchmark gold ages against current facts (2510.07238; DyKnow, 2404.08700), and long-tail
   benchmarks hold questions with non-unique names (LongTailQA, LREC 2026; AmbER, 2106.06830). This supports recording, per steered
   atom, a store that is stale against the set's key (ruling 17).
7. **Whether the model uses what is in its thinking.** CoT faithfulness varies by task and falls with size (2307.13702). A value
   steered into the thinking is measured by what the model writes next, not assumed to be used.
8. **Outside-voice interventions report gains.** Thinking Intervention reports up to +6.7% in instruction following, +15.4% in
   instruction-hierarchy reasoning and +40.0% in refusals of unsafe prompts (2503.24370), and START's hints make a model use its tools
   (2503.04625). MIP's finding that text in software's voice draws re-checks (PB-02) is its own measurement; where it matters, the
   comparison arm with an outside sentence is the test against these results.
9. **What happens after a forced close.** An injected `</think>` can leave reasoning running into the answer until a second
   `</think>` (2609.03633), and interrupted models fold their reasoning into the answer ("reasoning leakage", 2510.11713). MIP's loop
   close and answer close are measured with what follows them: reasoning written after the close, a second `</think>`, and the
   answer's tokens, not only the right answers.
10. **Adopted or reverted.** A value put into the reasoning is adopted in one setup (2503.19326, prompt side) and overridden in others
   (2603.16331, 2506.15894). A MIP result on a steered value states the slot (mid-chain or at the end), whether the model's own chain
   above contradicts it, and reports reverts at the answer per answer class, not only in the text of the thinking.

## The papers, by module

### R1. Error propagation, snowballing and the limits of self-correction (all modules; PB-01)

Once a model has written a wrong value, its later text tends to defend it, and it rarely finds its own error without outside help. This is the evidence base for PB-01 and for the rule that a step back needs an exact check.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2305.13534](https://arxiv.org/abs/2305.13534); ICML 2024 (PMLR 235) | How Language Model Hallucinations Can Snowball | Zhang et al. | 2023 | A model over-commits to an early wrong answer and then writes further false claims it can itself recognise as wrong when asked in isolation (67% ChatGPT, 87% GPT-4). Persists under sampling temperature, beam search, zero-shot CoT. | b | CM-01, PB-01 | abs+ |
| [2608.14588](https://arxiv.org/abs/2608.14588); FAGEN Workshop @ ICML 2026 | The Hallucination Snowball: Modeling Error Propagation as State Transitions in Multi-Agent LLM Pipelines | Singh, Pawar | 2026 | Errors change form (raw fact, derived, narrative, invisible) so they get harder to detect; checking at each boundary cut survival 58.4% to 16.2%, end-only checking gained 2.3 pp. | b,c | - | abs+ |
| [2505.13143](https://arxiv.org/abs/2505.13143); NeurIPS 2025 | Auditing Meta-Cognitive Hallucinations in Reasoning Large Language Models | Lu et al. | 2025 | Black-box audit of long-CoT trajectories: flawed reflection reinforces errors, and even a direct intervention at a hallucination's origin often fails to correct the chain ("chain disloyalty"). | b | CM-07, PB-01 | abs+ |
| [2603.03332](https://arxiv.org/abs/2603.03332) | Fragile Thoughts: How Large Language Models Handle Chain-of-Thought Perturbations | Aravindan, Kejriwal | 2026 | 13 LLMs, five injected error types; math errors cause 50-60% accuracy loss in small models, improving with scale; extra steps cost 0-6%. | b | Math | abs+ |
| [2508.05282](https://arxiv.org/abs/2508.05282) | Not All Errors Are Created Equal: ASCoT Addresses Late-Stage Fragility in Efficient LLM Reasoning | Zhang et al. | 2025 | In its injection setup late-stage errors hurt more than early ones; prunes steps and self-corrects late high-risk steps (21-30% fewer tokens, accuracy drop under 1.8%, LLaMA-3.1-8B). A counter-position to "early errors are worst", not support. | b | CM-09 | abs |
| [2512.17079](https://arxiv.org/abs/2512.17079) | Can Large Reasoning Models Improve Accuracy on Mathematical Tasks Using Flawed Thinking? | Amjith et al. | 2025 | Qwen3-4B, GRPO with one injected error in the prefill: 24% vs 19% on flawed prefills, clean RL 19% vs 20% baseline. | c | - | abs |
| [2405.15092](https://arxiv.org/abs/2405.15092) | Dissociation of Faithful and Unfaithful Reasoning in LLMs | Yee et al. | 2024 | How models recover from errors in their CoT; sometimes right answers despite flawed reasoning. | b | - | abs |
| [2606.06635](https://arxiv.org/abs/2606.06635) | How Language Models Fail: Token-Level Signatures of Committed and Persistent Reasoning Failures | Thoria et al. | 2026 | Token-level uncertainty separates "committed" failures (an early lock-in, with a commitment point after which more tokens hurt detection) from persistent uncertainty; predictions held in 20 of 23 configurations. The researcher flags: compare its commitment point with MIP's slot before citing as support. | b | IV-S1; Search | abs+ |
| [2307.13702](https://arxiv.org/abs/2307.13702) | Measuring Faithfulness in Chain-of-Thought Reasoning | Lanham et al. (Anthropic) | 2023 | Alters the reasoning and observes prediction changes; faithfulness varies by task and declines with size. | b | - | abs |
| [2403.06963](https://arxiv.org/abs/2403.06963); ICML 2024 | The pitfalls of next-token prediction | Bachmann, Nagarajan | 2024 | Teacher forcing can fail to give an accurate next-token predictor; proposes teacherless training. | b,c | - | abs |
| [2305.18654](https://arxiv.org/abs/2305.18654) | Faith and Fate: Limits of Transformers on Compositionality | Dziri et al. | 2023 | Multi-digit multiplication etc.: models pattern-match linearized subgraphs; accuracy decays with complexity. | b | Math | abs |
| [2505.06120](https://arxiv.org/abs/2505.06120) | LLMs Get Lost In Multi-Turn Conversation | Laban et al. | 2025 | 200,000+ simulated conversations; about 39% worse in multi-turn, mostly from reliability, models over-commit to early attempts. | b | Tools | abs |
| [2310.01798](https://arxiv.org/abs/2310.01798); ICLR 2024 | Large Language Models Cannot Self-Correct Reasoning Yet | Huang et al. | 2023 | Intrinsic self-correction (no external feedback) does not help reasoning and sometimes hurts. | b,d | IV-M12, PB-01, PB-03 | abs+ |
| [2406.01297](https://arxiv.org/abs/2406.01297); TACL 12 (2024) 1417-1440 | When Can LLMs Actually Correct Their Own Mistakes? A Critical Survey of Self-Correction of LLMs | Kamoi et al. | 2024 | Prompted self-correction rarely works outside suited tasks; reliable external feedback and large-scale fine-tuning help. | b | - | abs |
| [2311.08516](https://arxiv.org/abs/2311.08516); ACL 2024 Findings | LLMs cannot find reasoning errors, but can correct them given the error location | Tyen et al. | 2023 | Models are bad at locating their own first error but correct well once told where. | b | IV-M12, IV-M6 | abs+ |
| [2402.11436](https://arxiv.org/abs/2402.11436) | Pride and Prejudice: LLM Amplifies Self-Bias in Self-Refinement | Xu et al. | 2024 | Self-refinement amplifies self-bias across six models; accurate external feedback reduces it. | b | IV-A6, PB-01 | abs |
| [2310.08118](https://arxiv.org/abs/2310.08118) | Can Large Language Models Really Improve by Self-critiquing Their Own Plans? | Valmeekam et al. | 2023 | GPT-4 self-critique lowers plan quality; verifier gives many false positives. | b | - | abs |
| [2507.02778](https://arxiv.org/abs/2507.02778); COLM 2026 | Self-Correction Bench: Uncovering and Addressing the Self-Correction Blind Spot in Large Language Models | Tsui | 2025 | The same error injected as user-attributed or model-attributed: 14 open non-reasoning models show a 64.5% blind spot (fix external errors, miss identical internal ones). The researcher flags: check the direction before citing it as support for writing in the model's own voice. | b | - | abs+ |
| [2404.17140](https://arxiv.org/abs/2404.17140); ACL 2024 Findings | Small Language Models Need Strong Verifiers to Self-Correct Reasoning | Zhang et al. | 2024 | Models up to 13B correct far better with a strong GPT-4-based verifier than a self-verifier. | b,c | - | abs |
| [2305.11738](https://arxiv.org/abs/2305.11738); ICLR 2024 | CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing | Gou et al. | 2023 | Model critiques its output using tools (search, code interpreter) and revises. | a,b,d | - | abs |
| [2303.17651](https://arxiv.org/abs/2303.17651) | Self-Refine: Iterative Refinement with Self-Feedback | Madaan et al. | 2023 | Generate, critique, revise by one model, about 20 points average gain over seven tasks. | d | IV-M12 | abs |
| [2303.11366](https://arxiv.org/abs/2303.11366) | Reflexion: Language Agents with Verbal Reinforcement Learning | Shinn et al. | 2023 | Verbal reflections on task feedback stored in memory; 91% pass@1 on HumanEval. | c | - | abs |
| [2304.05128](https://arxiv.org/abs/2304.05128) | Teaching Large Language Models to Self-Debug | Chen et al. | 2023 | Few-shot prompting; the model reads execution results and fixes its code. | a,d | IV-P5; Sandbox | abs |
| [2409.12917](https://arxiv.org/abs/2409.12917) | Training Language Models to Self-Correct via Reinforcement Learning (SCoRe) | Kumar et al. | 2024 | Multi-turn online RL for self-correction on own data (Gemini 1.0 Pro / 1.5 Flash, MATH, HumanEval). | c | - | abs |
| [2305.15852](https://arxiv.org/abs/2305.15852) | Self-contradictory Hallucinations of Large Language Models: Evaluation, Detection and Mitigation | Mündler et al. | 2023 | Self-contradictions are common in open-domain generation ("in 17.7% of all sentences produced by ChatGPT"); detected and removed by prompting. Two statements that contradict each other in one text; open-domain text, not a reasoning chain, and no measure of what a contradiction left in the context does to later steps. | b | PB-01 | abs+ |

### R2. Decoding-time intervention: rollback, step back, writing into the thinking, entropy-triggered acts

Methods that act inside one decode: roll back and resample, write into the thinking, or act only at uncertain tokens. They are the nearest relatives of MIP's step back. Most decide "wrong" with a model (a guard model, a verifier or checker LLM, a probe, or the model's own judgment) and write in an outside voice; 2611.13107 checks with SymPy, with no model call, and writes its correction line in the model's own voice, and interwhen also writes "Wait, ..." lines. What remains different in MIP is narrower (see "Where MIP stands").

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2509.06982](https://arxiv.org/abs/2509.06982) | CARE: Decoding Time Safety Alignment via Rollback and Introspection Intervention | Hu et al. | 2025 | Guard model monitors in real time; a token buffer lets it roll back unsafe output; the model critiques its earlier output and the reflection feeds later decoding. No numbers in the abstract. | a | IV-M6, IV-S1 | abs+ |
| [2510.13940](https://arxiv.org/abs/2510.13940); ACL 2026 | Minimal Test-Time Intervention (Less is More: Improving LLM Reasoning with Minimal Test-Time Intervention) | Yang et al. | 2025 | Reasoning uncertainty is localised in few high-entropy tokens; classifier-free guidance applied only there (+9.28% avg over six benchmarks on DeepSeek-R1-7B). Training-free. | a,d | Search | abs+ |
| [2503.03149](https://arxiv.org/abs/2503.03149) | Dynamic Self-Verify Decoding (DSVD) | Guo et al. | 2025 | Parallel self-verification beside next-token prediction; on a detected error, rolls back to before it and resamples with penalties from probing heads. | a,c | - | abs+ |
| [2503.03106](https://arxiv.org/abs/2503.03106); ACL 2025 Findings | Monitoring Decoding: Mitigating Hallucination via Evaluating the Factuality of Partial Response during Generation | Chang et al. | 2025 | Checks the partial response, revises only the tokens most likely to introduce hallucination, tree search over those tokens. | a,d | Search | abs |
| [2601.21969](https://arxiv.org/abs/2601.21969); ICLR 2026 | Token-Guard: Towards Token-Level Hallucination Control via Self-Checking Decoding | Zhu et al. | 2026 | Checks its own output at each reasoning step, scores risk in latent space, prunes and regenerates flawed fragments. | a,c | - | abs |
| [2604.18567](https://arxiv.org/abs/2604.18567) | Latent Phase-Shift Rollback: Inference-Time Error Correction via Residual Stream Monitoring and KV-Cache Steering | Gupta, Kumar | 2026 | Detects abrupt residual-stream direction reversals, rolls back the KV cache and injects a steering vector; 44.0% MATH-500 (8B) vs 28.8% standard, prompted self-correction 19.8%. | a,c | - | abs+ |
| [2602.02416](https://arxiv.org/abs/2602.02416); ICML 2026 (PMLR 306) | Structure Enables Effective Self-Localization of Errors in LLMs (Thought-ICS) | Samanta et al. | 2026 | Reasoning in discrete thoughts; the model pinpoints its first error and resamples from the last correct step; 15-31% lift with an oracle verifier, matches or beats full regeneration without one. | a,d | - | abs |
| [2604.01993](https://arxiv.org/abs/2604.01993); EMNLP 2026 | SAFE: An LLM-as-Verifier Framework for Evidence-Grounded Multi-Hop Reasoning | Kwon et al. | 2026 | Checks each step of multi-hop reasoning against passages and KG triples; flagged step returned with feedback; +8.8 pp average. | a,c | Search | abs |
| [2611.06606](https://arxiv.org/abs/2611.06606) | Verifier-Guided Self-Consistency: Test-Time Reasoning with Imperfect Generators and Verifiers | Fadeeva et al. | 2026 | Step-level stochastic decoding guided by a step verifier and an outcome predictor, with rejection-resampling. | d | - | abs |
| [2604.00018](https://arxiv.org/abs/2604.00018) | Think Twice Before You Write: an Entropy-based Decoding Strategy to Enhance LLM Reasoning | He et al. | 2026 | Branches only at the most uncertain tokens, entropy stopping check after the trace; cheaper than self-consistency. | a,d | - | abs |
| [2409.14586](https://arxiv.org/abs/2409.14586) | Backtracking Improves Generation Safety | Zhang et al. | 2024 | A special reset token lets a fine-tuned model undo unsafe output; Llama-3-8B unsafe responses 6.1% to 1.5%. | c | - | abs |
| [2503.24370](https://arxiv.org/abs/2503.24370) | Effectively Controlling Reasoning Models through Thinking Intervention | Wu et al. | 2025 | Inserts or revises thinking tokens of a reasoning model; up to +6.7% instruction following, +15.4% instruction-hierarchy reasoning, +40.0% unsafe-prompt refusal (R1 models). | a,d | IV-M14, PB-02 | abs+ |
| [2512.19134](https://arxiv.org/abs/2512.19134); ACL Findings 2026 | QuCo-RAG: Quantifying Uncertainty from the Pre-training Corpus for Dynamic RAG | Min et al. | 2025 | Triggers retrieval from corpus entity frequency, not model confidence; the paper's example shows DRAGIN low-uncertain on a wrong name. | b | Search | abs |
| [2306.10763](https://arxiv.org/abs/2306.10763); NeurIPS 2023 | Guiding Language Models of Code with Global Context using Monitors (published as "Monitor-Guided Decoding of Code LMs with Static Analysis of Repository Context") | Agrawal et al. | 2023 | A static-analysis monitor steers code-LM decoding toward type-consistent completions, inside the decode loop. | a | Sandbox, Syntax | abs |
| [2507.12379](https://arxiv.org/abs/2507.12379) | Probing for Arithmetic Errors in Language Models | Sun et al. | 2025 | Probes on hidden states recover the model's answer and the correct one for 3-digit addition; detectors above 90% accuracy; used to re-prompt only the erroneous step. | a,c | IV-M1, IV-M6 | abs |
| [2611.13107](https://arxiv.org/abs/2611.13107) | Catch It Where It Happens: Real-Time Error Correction During LLM Reasoning | Elimelech et al. | 2026 | A deterministic checker (regex extraction, SymPy on CPU, no model call) tests each identity as the solution streams; the check is numerical at sampled substitutions, each identity checked alone, not against the question. On a failure it keeps the wrong step, discards what follows and appends a first-person line such as "Wait, the line above is not correct: the left-hand side is ..., but the right-hand side is .... Let me redo that step." with both sides' numbers and no right value; at most 3 rollbacks. Instruct models, no thinking block; ASyMOB accuracy +1.4 to +5.6 points (Qwen3-4B-Instruct 23.4 to 24.8, Qwen3-30B-A3B-Instruct 62.4 to 68.0). | a,d | IV-M12, IV-M6, PB-01; Math | full (2nd pass) |
| [2602.11202](https://arxiv.org/abs/2602.11202) | interwhen: A Generalizable Framework for Steering Reasoning Models with Test-time Verification | Bhat et al. | 2026 | Polls the reasoning trace, forks the same model to extract intermediate states, runs verifiers asynchronously (some synthesised from policy documents; Lean and z3), and on a violation discards the tokens after the fork point and resumes with feedback injected into the thinking as "Wait, ..." lines; up to 5 retries. Qwen3-30B-A3B-Thinking on vLLM; tau2-bench telecom task completion 32% to 87%. | a,c,d | IV-M12; Math, Tools | full (2nd pass) |
| [2501.07824](https://arxiv.org/abs/2501.07824); EMNLP 2025 | Efficient Real-time Refinement of Language Model Text Generation (Streaming-VR) | Ko et al. | 2025 | A verifier LLM judges each new sentence as it streams and a refiner LLM rewrites a false one; factual long-form QA (ASQA, QuoteSum); refinement about 1.95x faster than verifying and rewriting the whole answer, quality comparable. | c | Search | full (2nd pass) |
| [2612.00779](https://arxiv.org/abs/2612.00779) | Dynamic Processing During Generation: Quality Checking and Rewind in the LLM Inference Server | Zhang et al. | 2026 | A Quality Checker in the serving engine (SGLang): a checker LLM judges each paragraph of the thinking (loops, stutter, ungrounded ids or URLs); the server rewinds to a paragraph boundary with no snapshot and may add a hint note in an outside voice; only thinking is retracted. Severe loops 5.2% to 0.3% when the thinking is ended on budget. | b,c | IV-A1, PB-02; Antiloop | full (2nd pass) |

### R3. Logit-level and controlled decoding (stream edits with no weight change)

Edits to the next-token distribution with no change to the weights: contrastive decoding, scorers and discriminators, programmable inference. They use the same lever as MIP's raise and ban.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2210.15097](https://arxiv.org/abs/2210.15097); ACL 2023 | Contrastive Decoding: Open-ended Text Generation as Optimization | Li et al. | 2022 | Scores tokens by the gap between a large and a small model within a plausibility filter. | b,d | - | abs |
| [2309.09117](https://arxiv.org/abs/2309.09117) | Contrastive Decoding Improves Reasoning in Large Language Models | O'Brien, Lewis | 2023 | LLaMA-65B beats larger models on HellaSwag and GSM8K using contrastive decoding. | d | - | abs |
| [2309.03883](https://arxiv.org/abs/2309.03883); ICLR 2024 | DoLa: Decoding by Contrasting Layers Improves Factuality in LLMs | Chuang et al. | 2023 | Contrasts later- and earlier-layer logits; +12-17 points TruthfulQA on LLaMA. | c,d | - | abs |
| [2411.02433](https://arxiv.org/abs/2411.02433); NeurIPS 2024 | SLED: Self Logits Evolution Decoding for Improving Factuality in LLMs | Zhang et al. | 2024 | Compares final-layer with early-layer logits and refines with an approximate gradient step. | d | - | abs |
| [2310.17022](https://arxiv.org/abs/2310.17022); ICML 2024 | Controlled Decoding from Language Models | Mudgal et al. | 2023 | A separately trained prefix scorer steers a frozen LM; blockwise. | a,c | - | abs |
| [2104.05218](https://arxiv.org/abs/2104.05218); NAACL 2021 | FUDGE: Controlled Text Generation With Future Discriminators | Yang, Klein | 2021 | Reweights next-token probabilities using a predictor of the attribute on partial outputs. | a,c | - | abs |
| [2306.03081](https://arxiv.org/abs/2306.03081) | Sequential Monte Carlo Steering of Large Language Models using Probabilistic Programs | Lew et al. | 2023 | LLM generation as probabilistic inference with user-written constraints, about beam-search compute (LLaMPPL). | a,d | - | abs |
| [2510.02919](https://arxiv.org/abs/2510.02919) | Self-Reflective Generation at Test Time (SRGen) | Mu et al. | 2025 | At tokens whose entropy passes a threshold, a corrective vector is trained at test time to reshape that token's distribution. A logit-side act at the slot, with no exact value. | c | IV-M2 | abs |

### R4. MIP-Math and MIP-Sandbox: computation and programs inside generation

Software computes, the model reasons: calculators, programs and interpreters used during generation. Most are trained or work outside the decode loop. The GSM8K calculator, which overwrites the value after `=`, is the closest act to MIP-Math's put.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2211.10435](https://arxiv.org/abs/2211.10435) | PAL: Program-aided Language Models | Gao et al. | 2022 | LLM writes the program, the interpreter does the arithmetic; 13 tasks | a,c,d | Sandbox | abs |
| [2211.12588](https://arxiv.org/abs/2211.12588); TMLR 2023 | Program of Thoughts Prompting: Disentangling Computation from Reasoning for Numerical Reasoning Tasks | Chen et al. | 2022 | Reasoning expressed as a program, executed externally; ~12% over CoT | a,d | Sandbox | abs |
| [2112.00114](https://arxiv.org/abs/2112.00114) | Show Your Work: Scratchpads for Intermediate Computation with Language Models | Nye et al. | 2021 | Model writes intermediate steps (including program traces) to solve multi-step computation | b | - | abs |
| [2305.15017](https://arxiv.org/abs/2305.15017); EMNLP 2023 Main | Calc-X and Calcformers: Empowering Arithmetical Chain-of-Thought through Interaction with Symbolic Systems | Kadlcik et al. | 2023 | 300k samples teach models to offload arithmetic to a calculator; about double the correct results | c,d | Math | abs |
| [2305.11554](https://arxiv.org/abs/2305.11554); NeurIPS 2023 | ToolkenGPT: Augmenting Frozen Language Models with Massive Tools via Tool Embeddings | Hao et al. | 2023 | Frozen LM, one learned embedding per tool, calls issued as ordinary tokens | c | - | abs |
| [2404.14355](https://arxiv.org/abs/2404.14355); ICML 2024 AI4Math workshop | Pre-Calc: Learning to Use the Calculator Improves Numeracy in Language Models | Veerendranath et al. | 2024 | Pre-finetuning of encoder / encoder-decoder models to use a calculator | c | - | abs |
| [2501.00684](https://arxiv.org/abs/2501.00684) | IGC: Integrating a Gated Calculator into an LLM to Solve Arithmetic Tasks Reliably and Efficiently | Dietz et al. | 2025 | A calculator module emulated on the GPU inside the model, no external tool, 98-99% on BIG-bench Arithmetic | c | - | abs |
| [2312.04474](https://arxiv.org/abs/2312.04474); ICML 2024 | Chain of Code: Reasoning with a Language Model-Augmented Code Emulator | Li et al. | 2023 | Interpreter runs what it can, the LM simulates the lines it cannot execute | b,d | Sandbox | abs |
| [2402.01030](https://arxiv.org/abs/2402.01030); ICML 2024 | Executable Code Actions Elicit Better LLM Agents (CodeAct) | Wang et al. | 2024 | Executable Python as the one action space; up to 20% higher success over 17 LLMs | d | Sandbox | abs |
| [2308.07921](https://arxiv.org/abs/2308.07921) | Solving Challenging Math Word Problems Using GPT-4 Code Interpreter with Code-based Self-Verification | Zhou et al. | 2023 | Prompt makes the model verify its answers with code; MATH 53.9% to 84.3% | a,d | - | abs |
| [2110.14168](https://arxiv.org/abs/2110.14168) | Training Verifiers to Solve Math Word Problems (GSM8K) | Cobbe et al. | 2021 | Introduces GSM8K and verifiers. Models are fine-tuned on solutions carrying calculator annotations `<<...>>`; at test time a calculator overrides sampling, overwriting the tokens right after "=" inside `<<...>>` with Python eval's result (Appendix C). | a,c | IV-M1, IV-M2; Math | full |
| [2407.18248](https://arxiv.org/abs/2407.18248); ACL 2024 | Self-Training with Direct Preference Optimization Improves Chain-of-Thought Reasoning | Wang et al. | 2024 | DPO-augmented self-training for small models; during decoding a LogitsProcessor triggers a calculator on GSM8K-style `<<...>>` annotations and overrides the model's tokens with its result, batched (Section 3.2). | a,c | IV-M1, IV-M2; Math | full |

### R5. MIP-Sandbox: program output prediction and code reasoning

Can a model predict what a program prints? The benchmarks and error studies here describe the case MIP-Sandbox avoids by running the program in place.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [1410.4615](https://arxiv.org/abs/1410.4615) | Learning to Execute | Zaremba et al. | 2014 | LSTMs learn to evaluate short programs; curriculum learning needed | b | Sandbox | abs |
| [2401.03065](https://arxiv.org/abs/2401.03065) | CRUXEval: A Benchmark for Code Reasoning, Understanding and Execution | Gu et al. | 2024 | 800 Python functions, input and output prediction | d | - | abs |
| [2403.07974](https://arxiv.org/abs/2403.07974) | LiveCodeBench: Holistic and Contamination Free Evaluation of LLMs for Code | Jain et al. | 2024 | Fresh problems; includes self-repair, code execution and test output prediction | d | - | abs |
| [2402.09664](https://arxiv.org/abs/2402.09664) | CodeMind: Evaluating Large Language Models for Code Reasoning | Liu et al. | 2024 | Output prediction, test use in generation, semantics from I/O; weak on complex code, operators, non-primitive types | b,d | Sandbox | abs |
| [2510.15079](https://arxiv.org/abs/2510.15079) | Assessing Coherency and Consistency of Code Execution Reasoning by LLMs (CES) | Liu et al. | 2025 | Coherence check on simulated execution; 16 LLMs | b | - | abs |
| [2403.16437](https://arxiv.org/abs/2403.16437); ICSE 2025 | Reasoning Runtime Behavior of a Program with LLM: How Far Are We? (REval) | Chen et al. | 2024 | Intermediate-step and consistency evaluation; average accuracy 44.4% | b,d | - | abs |
| [2402.19475](https://arxiv.org/abs/2402.19475) | The Counterfeit Conundrum: Can Code Language Models Grasp the Nuances of Their Incorrect Generations? | Gu et al. | 2024 | Models misjudge plausible wrong programs and mispredict their execution | b | - | abs |
| [2405.00253](https://arxiv.org/abs/2405.00253); AAAI 2025 | CodeHalu: Investigating Code Hallucinations in LLMs via Execution-based Verification | Tian et al. | 2024 | Taxonomy of code hallucinations found by execution | b | - | abs |
| [2512.00215](https://arxiv.org/abs/2512.00215) | Demystifying Errors in LLM Reasoning Traces: An Empirical Study of Code Execution Simulation | Abdollahi et al. | 2025 | 427 snippets; nine error categories in reasoning-model traces; tool-augmented reasoning corrected 58% of Computation Errors in a case study | a,b | - | abs |
| [2604.25399](https://arxiv.org/abs/2604.25399); ACL 2026 Findings | CoRE: A Fine-Grained Code Reasoning Benchmark Beyond Output Prediction | Gao et al. | 2026 | Equivalent implementations and intermediate-state checks; right output without sound intermediate steps | b,d | - | abs |
| [2604.20917](https://arxiv.org/abs/2604.20917); ACL 2026 Main | The Path Not Taken: Duality in Reasoning about Program Execution (DexBench) | Hasanov et al. | 2026 | Forecasting execution and finding inputs for a target behaviour; 445 instances, 13 LLMs | d | - | abs |
| [2305.05383](https://arxiv.org/abs/2305.05383); Findings of ACL 2023 | Code Execution with Pre-trained Language Models (CodeExecutor) | Liu et al. | 2023 | Pre-training a transformer to predict execution traces | c | - | abs |
| [2404.14662](https://arxiv.org/abs/2404.14662) | NExT: Teaching Large Language Models to Reason about Code Execution | Ni et al. | 2024 | Self-training on execution-trace-conditioned rationales; program repair +26.1% / +14.3% | c | - | abs |
| [2406.01006](https://arxiv.org/abs/2406.01006); NeurIPS 2024 | SemCoder: Training Code Language Models with Comprehensive Semantics Reasoning | Ding et al. | 2024 | 6.7B model trained to describe per-statement and overall semantics in NL | c | - | abs |
| [2507.17548](https://arxiv.org/abs/2507.17548) | CodeReasoner: Enhancing the Code Reasoning Ability with Reinforcement Learning | Tang et al. | 2025 | Instruction tuning then GRPO on execution logic; 14B beats GPT-4o on three benchmarks | c,d | - | abs |
| [2603.11226](https://arxiv.org/abs/2603.11226) | ExecVerify: White-Box RL with Verifiable Stepwise Rewards for Code Execution Reasoning | Tang et al. | 2026 | Rewards for correct intermediate states, 7B comparable to 32B | b,c | - | abs |
| [2605.11922](https://arxiv.org/abs/2605.11922) | StepCodeReasoner: Aligning Code Reasoning with Stepwise Execution Traces via RL | Wang et al. | 2026 | Print-based trace anchors, Bi-Level GRPO; 7B beats GPT-4o on CRUXEval, LiveCodeBench, REval | c,d | - | abs |

### R6. Trained tool-integrated reasoning (contrast)

Tool-integrated reasoning learned by fine-tuning or RL. It is the contrast to MIP's zero-weight route, and the trained baseline where a comparison is wanted.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2309.17452](https://arxiv.org/abs/2309.17452); ICLR 2024 | ToRA: A Tool-Integrated Reasoning Agent for Mathematical Problem Solving | Gou et al. | 2023 | Interleaved language reasoning and tool calls, trained with output space shaping; 10 math benchmarks | c,d | Sandbox | abs |
| [2310.03731](https://arxiv.org/abs/2310.03731) | MathCoder: Seamless Code Integration in LLMs for Enhanced Mathematical Reasoning | Wang et al. | 2023 | Fine-tuned on interleaved NL, code and execution results | c | - | abs |
| [2409.12122](https://arxiv.org/abs/2409.12122) | Qwen2.5-Math Technical Report | Yang et al. | 2024 | Math models with CoT and TIR modes | d | - | abs |
| [2503.04625](https://arxiv.org/abs/2503.04625) | START: Self-taught Reasoner with Tools | Li et al. | 2025 | QwQ-32B fine-tuned; "Hint-infer" inserts hint phrases mid-generation to make the model call code | b,c | - | abs |
| [2503.23383](https://arxiv.org/abs/2503.23383) | ToRL: Scaling Tool-Integrated RL | Li et al. | 2025 | RL from base, no SFT; 7B AIME24 43.3% | c | - | abs |
| [2504.11536](https://arxiv.org/abs/2504.11536) | ReTool: Reinforcement Learning for Strategic Tool Use in LLMs | Feng et al. | 2025 | Code execution inside long reasoning, outcome RL; 32B 67% on AIME | c,d | - | abs |
| [2505.07773](https://arxiv.org/abs/2505.07773) | Agent RL Scaling Law: Agent RL with Spontaneous Code Execution for Mathematical Problem Solving (ZeroTIR) | Mai et al. | 2025 | Outcome RL makes code-use frequency, length and accuracy rise together | c | - | abs |
| [2504.13958](https://arxiv.org/abs/2504.13958) | ToolRL: Reward is All Tool Learning Needs | Qian et al. | 2025 | Reward design for tool-call RL with GRPO | c | - | abs |
| [2505.01441](https://arxiv.org/abs/2505.01441) | ARTIST: Agentic Reasoning and Tool Integration for LLMs via Reinforcement Learning | Singh et al. | 2025 | RL decides when, how and which tools to use | c | - | abs |
| [2506.09820](https://arxiv.org/abs/2506.09820) | CoRT: Code-integrated Reasoning within Thinking | Li et al. | 2025 | "Hint-Engineering" inserts guidance at chosen points of reasoning for R1-distilled models; fewer tokens | b,c | - | abs |
| [2505.24480](https://arxiv.org/abs/2505.24480) | Towards Effective Code-Integrated Reasoning | Bai et al. | 2025 | Tool-augmented RL stability and efficiency | c | - | abs |
| [2508.19201](https://arxiv.org/abs/2508.19201) | Understanding Tool-Integrated Reasoning | Lin and Xu | 2025 | Formal argument that tools enlarge solvable problems; ASPO | c | - | abs |
| [2509.02479](https://arxiv.org/abs/2509.02479) | SimpleTIR: End-to-End Reinforcement Learning for Multi-Turn Tool-Integrated Reasoning | Xue et al. | 2025 | Multi-turn TIR RL is unstable as tool feedback shifts the output distribution; filters void turns | b | PB-01 | abs |
| [2509.13761](https://arxiv.org/abs/2509.13761); ICLR 2026 | THOR: Tool-Integrated Hierarchical Optimization via RL for Mathematical Reasoning | Chang et al. | 2025 | Step-level code RL plus self-correction from immediate tool feedback | b,c | - | abs |
| [2509.23285](https://arxiv.org/abs/2509.23285) | Toward Effective Tool-Integrated Reasoning via Self-Evolved Preference Learning (Tool-Light) | Chen et al. | 2025 | Tool results shift the entropy of later reasoning; SFT then DPO | b | - | abs |
| [2602.09598](https://arxiv.org/abs/2602.09598) | Learning from the Irrecoverable: Error-Localized Policy Optimization for Tool-Integrated LLM Reasoning (ELPO) | Liang et al. | 2026 | Binary-search rollout trees find the first step after which recovery is impossible; stronger credit there | b,c | - | abs+ |
| [2602.02050](https://arxiv.org/abs/2602.02050) | Rethinking the Role of Entropy in Optimizing Tool-Use Behaviors for LLM Agents (TEPO) | Li et al. | 2026 | Entropy reduction after a tool call as the reward; 72% fewer calls | b,c | - | abs |
| [2603.02203](https://arxiv.org/abs/2603.02203) | Tool Verification for Test-Time Reinforcement Learning (T3RL) | Liao et al. | 2026 | Code-interpreter evidence reweights rollouts in majority voting | b,d | - | abs |
| [2602.04246](https://arxiv.org/abs/2602.04246) | CoLT: Reasoning with Chain of Latent Tool Calls | Zhu et al. | 2026 | Latent reasoning steps as tool calls expanded by a small model | c | - | abs |

### R7. MIP-Tools: trust in tool results, the knowing-doing gap, hallucinated tool calls

When the model trusts a tool too much or too little, calls when it should not, or does not call when it should. These papers hold the cautions MIP-Tools and MIP-Search must report against.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2406.19228](https://arxiv.org/abs/2406.19228) | Tools Fail: Detecting Silent Errors in Faulty Tools | Sun et al. | 2024 | Tools fail silently; framework for detecting and recovering; calculator and embodied settings | b | - | abs+ |
| [2604.05404](https://arxiv.org/abs/2604.05404); ACL 2026 | Beyond Accuracy: Unveiling Inefficiency Patterns in Tool-Integrated Reasoning | Su et al. | 2026 | PTE (Prefill Token Equivalents): a hardware-aware TIR cost metric; KV-cache eviction during tool pauses and long tool replies dominate latency; four inefficiency patterns. | b | - | abs+ |
| [2609.05587](https://arxiv.org/abs/2609.05587) | Agents' Overreliance on Unreliable Tools | Yang et al. | 2026 | 14 models, corrupted returns from web search, an LLM sub-agent and a code executor: mean adoption above one third for every tool, 68.0% for web search; verification prompts reduce adoption, the post-training tested gives limited gains, activation steering's effect depends on model and strength. | b,c | - | abs+ |
| [2604.08281](https://arxiv.org/abs/2604.08281) | When to Trust Tools? Adaptive Tool Trust Calibration for Tool-Integrated Math Reasoning (ATTC) | Xu et al. | 2026 | TIR models ignore correct tool results in favour of their own reasoning ("Tool Ignored"); trust decided from code-block confidence; +4.1 to 7.5% | a,b | PB-01 | abs+ |
| [2511.10899](https://arxiv.org/abs/2511.10899) | From Proof to Program: Characterizing Tool-Induced Reasoning Hallucinations in Large Language Models | Bayat et al. | 2025 | "Tool-Induced Myopia": code output replaces reasoning; accuracy up to +19.3 points while reasoning quality drops (PYMATH, 1,679 problems) | b,d | - | abs+ |
| [2508.15754](https://arxiv.org/abs/2508.15754); EMNLP 2026 | When Tools Hurt LLM Reasoning: State-Dependent Belief Revision under External Evidence | Zhao et al. | 2025 | Tools help when initial belief is weak but overturn right answers when it is strong; CASE controller picks no-tool vs tool | b,d | - | abs+ |
| [2605.09931](https://arxiv.org/abs/2605.09931) | PruneTIR: Inference-Time Tool Call Pruning for Effective yet Efficient Tool-Integrated Reasoning | Zhang et al. | 2026 | Training-free: prune failed calls, resample, suspend tool use after repeated failures | a,d | Antiloop, Tools | abs |
| [2604.01202](https://arxiv.org/abs/2604.01202) | Therefore I am. I Think | Esakkiraja et al. | 2026 | Tool-calling choice decodable from activations before the first reasoning token; steering the direction changes behaviour in 7-79% | b,c | Tools | abs+ |
| [2607.10059](https://arxiv.org/abs/2607.10059) | AgentAbstain: Do LLM Agents Know When Not to Act? | Liu et al. | 2026 | 263 paired tasks, 42 sandboxes; best agent 59.5% paired accuracy | b | - | abs |
| [2505.16113](https://arxiv.org/abs/2505.16113) | Tools in the Loop: Quantifying Uncertainty of LLM Question Answering Systems That Use Tools | Lymperopoulos et al. | 2025 | Joint LLM + tool uncertainty | b | - | abs |
| [2605.14038](https://arxiv.org/abs/2605.14038); NeurIPS 2026 | Model-Adaptive Tool Necessity Reveals the Knowing-Doing Gap in LLM Tool Use | Cheng et al. | 2026 | Necessity defined per model; mismatch with behaviour 26.5-54.0% (arithmetic), 30.8-41.8% (factual QA); mismatches arise at the cognition-to-action step; probes on hidden states | b | Math, Tools | abs+ |
| [2511.13240](https://arxiv.org/abs/2511.13240) | Knowing What You Know Is Not Enough: LLM Confidences Don't Align With Their Actions | Pal et al. | 2025 | "Action-belief gap": models act against stated confidence, including in tool use | b | - | abs |
| [2606.20661](https://arxiv.org/abs/2606.20661) | From Knowing to Acting: Benchmarking Self-Awareness Capability of LLM Agents (KAPRO / KAware) | Li et al. | 2026 | Separates the judgment of whether to act from actual tool use; external, internal and hybrid tasks | b,d | - | abs |
| [2504.16078](https://arxiv.org/abs/2504.16078) | LLMs are Greedy Agents: Effects of RL Fine-tuning on Decision-Making Abilities | Schmied et al. | 2025 | Greediness, frequency bias and the knowing-doing gap in decision tasks; RL on CoT narrows it | b,c | - | abs |
| [2502.11435](https://arxiv.org/abs/2502.11435); ACL 2025 Findings | SMART: Self-Aware Agent for Tool Overuse Mitigation | Qian et al. | 2025 | Agents over-call tools; SMART cuts tool use 24% while improving performance | c | - | abs |
| [2502.12961](https://arxiv.org/abs/2502.12961); ACL 2025 | Adaptive Tool Use in Large Language Models with Meta-Cognition Trigger (MeCo) | Li et al. | 2025 | Fine-tuning-free: a metacognitive score from internal representations decides whether to call a tool | a,c | - | abs |
| [2608.00218](https://arxiv.org/abs/2608.00218) | A Few Neurons Reveal When LLMs Misuse Tools: Sparse Detection and Selective Steering (PRISMS) | Ke et al. | 2026 | MLP-neuron detectors for invalid arguments, unnecessary and missing calls, plus activation steering gated on risk; over-calling -80%, tool-required accuracy +14.2 points | c,d | Tools | abs |
| [2406.20015](https://arxiv.org/abs/2406.20015) | ToolBeHonest: A Multi-level Hallucination Diagnostic Benchmark for Tool-Augmented LLMs | Zhang et al. | 2024 | 700 samples; solvability detection is where most errors arise | b,d | - | abs |
| [2601.05214](https://arxiv.org/abs/2601.05214) | Internal Representations as Indicators of Hallucinations in Agent Tool Selection | Healy et al. | 2026 | Hidden-state detector in the generation pass for wrong tool, malformed parameters, simulated tool outputs; up to 86.4% | b,c | Sandbox | abs |
| [link](https://icml.cc/virtual/2026/67820); ICML 2026 workshop, Agents in the Wild | Does the Optimal Hallucination Detector for Agentic Tool Calls Depend on Model Scale? | Noel et al. | 2026 | Token log-probs and 5-sample consensus reach AUC 0.51-0.62 on 7 models (near chance); attention/hidden-state probes do better, best detector varies with scale | b | - | abs+ |
| [2604.22985](https://arxiv.org/abs/2604.22985); TMLR 2026 | Uncertainty Quantification for LLM Function-Calling | Ye et al. | 2026 | Confidence of a call before it runs; multi-sample entropy no better than single-sample; logit scores restricted to meaningful tokens help | a,d | Search | abs |
| [link](https://aclanthology.org/2026.findings-acl.973/); Findings of ACL 2026, pp. 19476-19493 | MemTR: Enhancing Tool-Calling Reliability via Uncertainty-Triggered FFN-Space Retracing | Duan et al. | 2026 | Weight-free decoding-time fix: when uncertainty rises on tool names / argument values, mix retrieved tool evidence into the FFN output; 2-9% fewer failures, 1-2% overhead | a,c | Tools | abs+ |
| [2605.09252](https://arxiv.org/abs/2605.09252); NeurIPS 2026 | LLM Agents Already Know When to Call Tools -- Even Without Reasoning | Sun et al. | 2026 | "tool necessity is linearly decodable from the pre-generation representation with AUROC 0.89--0.96 across six models"; models "fail to act on this knowledge during generation"; the direction it measures is over-calling ("call tools indiscriminately"). A knowing-doing gap like 2605.14038; hidden-state probe, not specific to small models. | b | Tools | abs+ |
| [2608.23651](https://arxiv.org/abs/2608.23651) | Feedback That Backfires: Why Small Language Model Agents Repeat the Call They Just Watched Fail | Gumaan | 2026 | Six instruction-tuned checkpoints of 135M-1.7B: a failed call and its error in the transcript make a repeat more likely ("rises from 0.06 to 0.54" over a fixed candidate set); the gain from the feedback is negative for every model tested; a runtime description of the failure removes 76% of the inversion. Small models do not use tool feedback as correction; models below 4B, failed calls, not a right result ignored. | b | PB-01; Tools | abs+ |

### R8. MIP-Tools / MCP Adapter: schemas, tool selection, agent harnesses and tool-call loops

The tool side of an agent: schemas, tool selection at scale, harness practice and repeated tool calls (livelock).

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2305.15334](https://arxiv.org/abs/2305.15334) | Gorilla: Large Language Model Connected with Massive APIs | Patil et al. | 2023 | Fine-tuned model plus retriever; fewer hallucinated API calls (APIBench) | b,c,d | Tools | abs |
| [2307.16789](https://arxiv.org/abs/2307.16789) | ToolLLM: Facilitating LLMs to Master 16000+ Real-world APIs | Qin et al. | 2023 | ToolBench from RapidAPI; ToolLLaMA | d | - | abs |
| [2503.23278](https://arxiv.org/abs/2503.23278) | Model Context Protocol (MCP): Landscape, Security Threats, and Future Research Directions | Hou et al. | 2025 | MCP lifecycle and threat taxonomy | b | Tools | abs |
| [2505.03275](https://arxiv.org/abs/2505.03275) | RAG-MCP: Mitigating Prompt Bloat in LLM Tool Selection via RAG | Gan et al. | 2025 | Retrieve tool descriptions before the prompt; prompt tokens -50%, selection accuracy 13.6% to 43.1% | b,d | Tools | abs |
| [2506.01056](https://arxiv.org/abs/2506.01056) | MCP-Zero: Active Tool Discovery for Autonomous LLM Agents | Fei et al. | 2025 | Model requests tools on demand instead of prompt-injected schemas; 98% token reduction on APIBank | a,b | - | abs |
| [2508.20453](https://arxiv.org/abs/2508.20453) | MCP-Bench: Benchmarking Tool-Using LLM Agents with Complex Real-World Tasks via MCP Servers | Wang et al. | 2025 | 28 live MCP servers, 250 tools; schema handling and planning evaluation | d | - | abs |
| [2510.14537](https://arxiv.org/abs/2510.14537) | JSPLIT: A Taxonomy-based Solution for Prompt Bloating in MCP | Antonioni et al. | 2025 | Hierarchical tool taxonomy trims the prompt | b | - | abs |
| [2602.18914](https://arxiv.org/abs/2602.18914) | From Docs to Descriptions: Smell-Aware Evaluation of MCP Server Descriptions | Wang et al. | 2026 | 10,831 servers; description defects are common and change LLM tool selection | b | - | abs |
| [2603.20313](https://arxiv.org/abs/2603.20313) | Semantic Tool Discovery for LLMs: A Vector-Based Approach to MCP Tool Selection | Mudunuri et al. | 2026 | Dense retrieval of tools: 99.6% fewer tool tokens, hit rate 97.1% at K=3 (140 queries, 121 tools) | b,d | - | abs |
| [2604.21816](https://arxiv.org/abs/2604.21816) | Tool Attention Is All You Need: Dynamic Tool Gating and Lazy Schema Loading ... | Sadani et al. | 2026 | Middleware: per-turn tool gating and lazy schemas; 95% fewer tool tokens in a simulated 120-tool setting (gains in success are projections) | b | - | abs |
| [2603.05344](https://arxiv.org/abs/2603.05344) | Building Effective AI Coding Agents for the Terminal (OPENDEV) | Bui | 2026 | OPENDEV, an open-source terminal coding agent in Rust: model routing, planner/executor split, lazy tool discovery, context compaction, event-driven reminders against instruction fade-out. | a,b | Tools | abs+ |
| [2610.19376](https://arxiv.org/abs/2610.19376) | DeLoop: Repeated Actions as Self-Supervision for Long-Horizon Agents | Chen et al. | 2026 | Defines an agent loop as a repeated tool call with identical arguments and observation; reports loop rate. | a,d | - | meta |
| [2607.01641](https://arxiv.org/abs/2607.01641) | When Agents Do Not Stop: Uncovering Infinite Agentic Loops in LLM Agents | Hou et al. | 2026 | Static analysis (IAL-Scan) finds unbounded agent loops in real projects. | b | - | meta |
| [2611.19275](https://arxiv.org/abs/2611.19275) | Beyond Clumsy Agentic Tool Calling: How Cueing and Spotting Make the Difference | Yang et al. | 2026 | Prompts that spot a repeated action and cue another strategy. | c,d | - | meta |
| [2603.11495](https://arxiv.org/abs/2603.11495) | Try, Check and Retry: A Divide-and-Conquer Framework for Boosting Long-context Tool-Calling Performance of LLMs (Tool-DC) | Chen et al. | 2026 | A "Try-Check-Retry" divide-and-conquer over many noisy candidate tools, using the model's self-reflection; the training-free variant reports up to +25.10% average on BFCL and ACEBench. | c | Tools | abs+ |
| [2503.16779](https://arxiv.org/abs/2503.16779) | Chain-of-Tools: Utilizing Massive Unseen Tools in the CoT Reasoning of Frozen Language Models | Wu et al. | 2025 | A frozen LLM calls tools inside its CoT from a large pool of unseen tools, selected through the model's semantic representations. | c | PB-22; Tools | abs+ |
| [2605.08477](https://arxiv.org/abs/2605.08477); CAIS 2026 | Do Agents Need to Plan Step-by-Step? Rethinking Planning Horizon in Data-Centric Tool Calling | Otani et al. | 2026 | Step-by-step agents repeat calls far more often under low-robustness retrieval. | b | - | meta |

### R9. MIP-Search: retrieval triggered during generation

Retrieval during generation, triggered by uncertainty or learned. MIP-Search shares the trigger; its act (a step back before the name, then a fact in the model's voice) is the difference.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2305.06983](https://arxiv.org/abs/2305.06983); EMNLP 2023 | Active Retrieval Augmented Generation (FLARE) | Jiang et al. | 2023 | Retrieves during long-form generation when upcoming-sentence tokens have low probability, using the predicted sentence as the query. | a,d | IV-S1; Search | abs |
| [2403.10081](https://arxiv.org/abs/2403.10081) | DRAGIN: Dynamic Retrieval Augmented Generation based on the Information Needs of LLMs | Su et al. | 2024 | Retrieval timing from the model's real-time needs (token uncertainty and influence) and query from the generated text. | a,d | Search | abs |
| [2501.05366](https://arxiv.org/abs/2501.05366) | Search-o1: Agentic Search-Enhanced Large Reasoning Models | Li et al. | 2025 | Reasoning model searches when uncertain and a Reason-in-Documents module cleans the result before it is added to the reasoning. | a,d | IV-S2; Search | abs |
| [2310.11511](https://arxiv.org/abs/2310.11511) | Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection | Asai et al. | 2023 | One model trained to decide when to retrieve and to critique with reflection tokens. | c | - | abs |
| [2511.09803](https://arxiv.org/abs/2511.09803) | Retrieval as a Decision: Training-Free Adaptive Gating for Efficient RAG (TARG) | Wang et al. | 2025 | Gate on uncertainty (entropy, top-1/top-2 margin) of a short draft; cuts retrieval calls 70-90%. | d | - | abs |
| [2302.04761](https://arxiv.org/abs/2302.04761); NeurIPS 2023 (S2, unconfirmed) | Toolformer: Language Models Can Teach Themselves to Use Tools | Schick et al. | 2023 | Self-supervised fine-tuning so the model inserts API calls (calculator, search) inline and uses the results | a,c | Math | abs |
| [2210.03629](https://arxiv.org/abs/2210.03629); ICLR 2023 | ReAct: Synergizing Reasoning and Acting in Language Models | Yao et al. | 2022 | Interleaves thought and action with observations | b,c,d | IV-S2 | abs |
| [2406.19215](https://arxiv.org/abs/2406.19215); ACL 2024 (S2, unconfirmed) | SeaKR: Self-aware Knowledge Retrieval for Adaptive Retrieval Augmented Generation | Yao et al. | 2024 | Reads self-aware uncertainty from the model's internal states (feed-forward activations) to trigger retrieval, re-ranks snippets by the uncertainty they reduce. | c,d | - | meta |
| [2212.10511](https://arxiv.org/abs/2212.10511); ACL 2023 | When Not to Trust Language Models: Investigating Effectiveness of Parametric and Non-Parametric Memories (PopQA) | Mallen et al. | 2022 | Introduces PopQA (14k questions about entities of varying Wikipedia popularity); shows parametric memory fails on long-tail entities, retrieval helps there and can hurt on popular entities; proposes retrieving only below a popularity threshold. | a | Search | meta |
| [2403.14403](https://arxiv.org/abs/2403.14403); NAACL 2024 | Adaptive-RAG: Learning to Adapt Retrieval-Augmented LLMs through Question Complexity | Jeong et al. | 2024 | Trained classifier routes a question to no retrieval, single-step or multi-step retrieval by complexity. | c,d | - | meta |
| [2310.05002](https://arxiv.org/abs/2310.05002); EMNLP Findings 2023 (S2, unconfirmed) | Self-Knowledge Guided Retrieval Augmentation for Large Language Models (SKR) | Wang et al. | 2023 | Collects questions the model can and cannot answer, then asks the model (or a kNN over these) whether to retrieve. | c | - | meta |
| [2402.10612](https://arxiv.org/abs/2402.10612) | Rowen: Adaptive Retrieval-Augmented Generation for Hallucination Mitigation in LLMs | Ding et al. | 2024 | Triggers retrieval when answers to a perturbed question disagree across languages or models (consistency-based). | d | - | meta |
| [2405.18727](https://arxiv.org/abs/2405.18727); ACL 2024 (S2, unconfirmed) | CtrlA: Adaptive Retrieval-Augmented Generation via Inherent Control | Liu et al. | 2024 | Extracts honesty and confidence directions from hidden states and uses them to steer the model and to decide retrieval. | c | - | meta |
| [2406.12534](https://arxiv.org/abs/2406.12534); EMNLP Findings 2024 | Unified Active Retrieval for Retrieval Augmented Generation (UAR) | Cheng et al. | 2024 | Four lightweight classifiers decide timing of retrieval (intent, knowledge, time-sensitivity, self-awareness). | c,d | - | meta |
| [2410.13339](https://arxiv.org/abs/2410.13339); NAACL Findings 2025 (S2, unconfirmed) | Probing-RAG: Self-Probing to Guide Language Models in Selective Document Retrieval | Baek et al. | 2024 | A small prober on the model's intermediate hidden states decides whether to retrieve. | c | - | meta |
| [2501.12835](https://arxiv.org/abs/2501.12835); ACL 2025 (S2, unconfirmed) | Adaptive Retrieval Without Self-Knowledge? Bringing Uncertainty Back Home | Moskvoretskii et al. | 2025 | Compares 35 adaptive-retrieval methods (8 recent approaches, 27 uncertainty estimators) on 6 QA datasets: uncertainty estimators often beat complex pipelines on efficiency and self-knowledge with comparable QA. | a,b | - | abs+ |
| [2511.09980](https://arxiv.org/abs/2511.09980); AAAI 2026 (S2, unconfirmed) | Modeling Uncertainty Trends for Timely Retrieval in Dynamic RAG (ETC) | Li et al. | 2025 | Argues single-token confidence triggers fire late, after errors propagate; uses first and second differences of the token-entropy sequence to retrieve earlier. | b,d | PB-01 | meta |
| [2601.03908](https://arxiv.org/abs/2601.03908) | Decide Then Retrieve: A Training-Free Framework with Uncertainty-Guided Triggering and Dual-Path Retrieval | Chen et al. | 2026 | Training-free uncertainty-guided trigger plus dual-path retrieval. | d | - | meta |
| [2601.06551](https://arxiv.org/abs/2601.06551) | L-RAG: Balancing Context and Retrieval with Entropy-Based Lazy Loading | Voloshyn | 2026 | Predictive entropy gates a second-tier retrieval step. | d | - | meta |
| [2604.26649](https://arxiv.org/abs/2604.26649) | When to Retrieve During Reasoning: Adaptive Retrieval for Large Reasoning Models | Guo et al. | 2026 | Retrieval timing inside long reasoning chains with a composite step-uncertainty score (verbalized confidence, learned proxy, sample agreement). | a,b | - | meta |
| [2503.09516](https://arxiv.org/abs/2503.09516) | Search-R1: Training LLMs to Reason and Leverage Search Engines with Reinforcement Learning | Jin et al. | 2025 | RL trains the model to interleave reasoning with search calls and to use retrieved tokens (retrieved-token loss masking). | c | - | meta |
| [2503.05592](https://arxiv.org/abs/2503.05592) | R1-Searcher: Incentivizing the Search Capability in LLMs via Reinforcement Learning | Song et al. | 2025 | Two-stage outcome-RL to teach calling an external search system mid-reasoning. | c | - | meta |
| [2503.19470](https://arxiv.org/abs/2503.19470); NeurIPS 2025 | ReSearch: Learning to Reason with Search for LLMs via Reinforcement Learning | Chen et al. | 2025 | RL with search as part of the reasoning chain, no supervised reasoning data. | c | - | meta |
| [2505.15107](https://arxiv.org/abs/2505.15107) | StepSearch: Igniting LLMs Search Ability via Step-Wise Proximal Policy Optimization | Wang et al. | 2025 | Step-wise rewards for search steps in RL-trained search agents. | c | - | meta |
| [2502.01142](https://arxiv.org/abs/2502.01142); ICLR 2025 (S2, unconfirmed) | DeepRAG: Thinking to Retrieve Step by Step for Large Language Models | Guan et al. | 2025 | Models retrieval as an MDP; trained to decide at each subquery whether to retrieve or rely on parametric knowledge. | c | - | meta |
| [2210.03350](https://arxiv.org/abs/2210.03350); EMNLP Findings 2023 (S2, unconfirmed) | Measuring and Narrowing the Compositionality Gap in Language Models (Self-Ask) | Press et al. | 2022 | Model asks itself follow-up questions in a fixed format and a search engine answers them. | c,d | - | meta |
| [2212.10509](https://arxiv.org/abs/2212.10509); ACL 2023 (S2, unconfirmed) | Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions (IRCoT) | Trivedi et al. | 2022 | Alternates one CoT sentence and a retrieval using that sentence as query. | a,d | - | meta |
| [2305.15294](https://arxiv.org/abs/2305.15294); EMNLP Findings 2023 (S2, unconfirmed) | Enhancing Retrieval-Augmented Large Language Models with Iterative Retrieval-Generation Synergy (Iter-RetGen) | Shao et al. | 2023 | Uses the previous generation as the next retrieval query, iterating. | d | - | meta |
| [2302.00083](https://arxiv.org/abs/2302.00083); TACL 2023 (S2, unconfirmed) | In-Context Retrieval-Augmented Language Models | Ram et al. | 2023 | Re-retrieves every s tokens with the last tokens as query and prepends to the prompt, no weight change. | a,d | - | meta |
| [2401.15884](https://arxiv.org/abs/2401.15884) | Corrective Retrieval Augmented Generation (CRAG) | Yan et al. | 2024 | A retrieval evaluator scores retrieved documents and triggers web search or filtering when they look wrong. | b | - | meta |
| [2305.14292](https://arxiv.org/abs/2305.14292); EMNLP Findings 2023 (S2, unconfirmed) | WikiChat: Stopping the Hallucination of Large Language Model Chatbots by Few-Shot Grounding on Wikipedia | Semnani et al. | 2023 | Retrieve, draft, fact-check claims against retrieved evidence, then refine; reports large factual gains. | b,d | PB-01 | meta |
| [2005.11401](https://arxiv.org/abs/2005.11401); NeurIPS 2020 | Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (RAG) | Lewis et al. | 2020 | Seminal parametric + non-parametric generator with a dense retriever. | bg | - | meta |
| [2208.03299](https://arxiv.org/abs/2208.03299); JMLR 2023 (S2, unconfirmed) | Atlas: Few-shot Learning with Retrieval Augmented Language Models | Izacard et al. | 2022 | Jointly trained retriever and LM; strong few-shot knowledge tasks including a small model beating larger closed-book ones. | c | Search | meta |

### R10. MIP-Search: hallucination detection and uncertainty

Reading whether the model knows: token probabilities, semantic entropy, sampling consistency, probes. It covers the strengths and the limits of the signal MIP-Search reads.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2207.05221](https://arxiv.org/abs/2207.05221) | Language Models (Mostly) Know What They Know | Kadavath et al. | 2022 | Larger LMs are well calibrated on multiple-choice; self-evaluation P(True) and a trained P(IK) head predict whether the model knows an answer. | b,c | - | meta |
| [2205.14334](https://arxiv.org/abs/2205.14334); TMLR 2022 (S2, unconfirmed) | Teaching Models to Express Their Uncertainty in Words | Lin et al. | 2022 | Fine-tunes GPT-3 to state verbalized confidence calibrated to its accuracy. | c | - | meta |
| [2302.09664](https://arxiv.org/abs/2302.09664); ICLR 2023 (S2, unconfirmed) | Semantic Uncertainty: Linguistic Invariances for Uncertainty Estimation in Natural Language Generation | Kuhn et al. | 2023 | Introduces semantic entropy: cluster sampled answers by bidirectional entailment and compute entropy over meanings, not strings. | d | - | meta |
| [link](https://doi.org/10.1038/s41586-024-07421-0); Nature 630, 625-630 (DOI 10.1038/s41586-024-07421-0) | Detecting hallucinations in large language models using semantic entropy | Farquhar et al. | 2024 | Semantic entropy as a confabulation detector across tasks without task-specific training. | d | - | meta |
| [2406.15927](https://arxiv.org/abs/2406.15927) | Semantic Entropy Probes: Robust and Cheap Hallucination Detection in LLMs | Kossen et al. | 2024 | Linear probes on hidden states approximate semantic entropy from a single generation. | c | - | meta |
| [2305.19187](https://arxiv.org/abs/2305.19187) | Generating with Confidence: Uncertainty Quantification for Black-box Large Language Models | Lin et al. | 2023 | Sample-consistency measures (degree matrices, eigenvalues) for black-box LLM uncertainty. | d | - | meta |
| [2307.01379](https://arxiv.org/abs/2307.01379); ACL 2024 | Shifting Attention to Relevance: Towards the Predictive Uncertainty Quantification of Free-Form LLMs (SAR) | Duan et al. | 2023 | Reweights token probabilities by token relevance because many tokens in a free-form answer carry no meaning. | b | - | meta |
| [2405.20003](https://arxiv.org/abs/2405.20003); NeurIPS 2024 (S2, unconfirmed) | Kernel Language Entropy: Fine-grained Uncertainty Quantification for LLMs from Semantic Similarities | Nikitin et al. | 2024 | Von Neumann entropy over a semantic kernel of sampled answers. | d | - | meta |
| [2311.07383](https://arxiv.org/abs/2311.07383) | LM-Polygraph: Uncertainty Estimation for Language Models | Fadeeva et al. | 2023 | Framework and benchmark implementing dozens of uncertainty estimators (token-probability, ensemble, density-based). | d | - | meta |
| [2303.08896](https://arxiv.org/abs/2303.08896); EMNLP 2023 | SelfCheckGPT: Zero-Resource Black-Box Hallucination Detection for Generative LLMs | Manakul et al. | 2023 | Samples several responses and checks sentence-level consistency. | d | - | meta |
| [2304.13734](https://arxiv.org/abs/2304.13734); EMNLP Findings 2023 (S2, unconfirmed) | The Internal State of an LLM Knows When It's Lying (SAPLMA) | Azaria et al. | 2023 | Classifier on hidden-layer activations predicts statement truth. | c | - | meta |
| [2402.03744](https://arxiv.org/abs/2402.03744); ICLR 2024 | INSIDE: LLMs' Internal States Retain the Power of Hallucination Detection | Chen et al. | 2024 | EigenScore on the covariance of sampled embeddings plus feature clipping against overconfidence. | c | - | meta |
| [2403.06448](https://arxiv.org/abs/2403.06448); ACL Findings 2024 (S2, unconfirmed) | Unsupervised Real-Time Hallucination Detection based on the Internal States of LLMs (MIND) | Su et al. | 2024 | Trains a small classifier on hidden states, unsupervised, to detect hallucination during generation; introduces HELM benchmark. | a,c | - | meta |
| [2407.09417](https://arxiv.org/abs/2407.09417); SIGIR-AP 2024 (S2, unconfirmed) | Mitigating Entity-Level Hallucination in Large Language Models (DRAD) | Su et al. | 2024 | Real-time hallucination detection on entities (token probability and entropy) plus self-correction from retrieved text. | a,d | IV-S1 | meta |
| [2509.03531](https://arxiv.org/abs/2509.03531) | Real-Time Detection of Hallucinated Entities in Long-Form Generation | Obeso et al. | 2025 | Linear probes flag hallucinated entities token by token (AUC 0.90 vs 0.71 for semantic entropy on a 70B model). | b,c | - | abs+ |
| [2502.11948](https://arxiv.org/abs/2502.11948); TMLR 2025 | HalluEntity: Benchmarking and Understanding Entity-Level Hallucination Detection | Yeh et al. | 2025 | 18,785 annotated entities in biographies; tests uncertainty-based detectors on 17 LLMs; token-probability and entropy methods over-predict hallucination. | b | - | abs+ |
| [2512.20949](https://arxiv.org/abs/2512.20949) | Neural Probe-Based Hallucination Detection for Large Language Models | Liang et al. | 2025 | Non-linear probes on hidden states for hallucination detection. | c | - | meta |
| [2312.14183](https://arxiv.org/abs/2312.14183); KDD 2024 (S2, unconfirmed) | On Early Detection of Hallucinations in Factual Question Answering | Snyder et al. | 2023 | Shows hallucination artifacts (token probabilities, attributions, activations) are detectable before or during generation. | a,b | - | meta |
| [2411.14257](https://arxiv.org/abs/2411.14257); ICLR 2025 | Do I Know This Entity? Knowledge Awareness and Hallucinations in Language Models | Ferrando et al. | 2024 | Sparse autoencoders find directions that encode whether the model recognizes an entity; steering them induces refusal or hallucination. | b,c | - | meta |
| [2407.07071](https://arxiv.org/abs/2407.07071); EMNLP 2024 | Lookback Lens: Detecting and Mitigating Contextual Hallucinations in LLMs Using Only Attention Maps | Chuang et al. | 2024 | Ratio of attention on context versus newly generated tokens detects contextual hallucination; classifier-guided decoding reduces it. | b,c | - | meta |
| [2410.11414](https://arxiv.org/abs/2410.11414); ICLR 2025 (S2, unconfirmed) | ReDeEP: Detecting Hallucination in Retrieval-Augmented Generation via Mechanistic Interpretability | Sun et al. | 2024 | Detects RAG hallucination by comparing external-context use (attention heads) with parametric-knowledge use (FFNs). | b,c | - | meta |
| [2309.11495](https://arxiv.org/abs/2309.11495); ACL Findings 2024 (S2, unconfirmed) | Chain-of-Verification Reduces Hallucination in Large Language Models | Dhuliawala et al. | 2023 | Draft, plan verification questions, answer them independently, revise. | b,d | - | meta |
| [2302.12813](https://arxiv.org/abs/2302.12813) | Check Your Facts and Try Again: Improving LLMs with External Knowledge and Automated Feedback (LLM-Augmenter) | Peng et al. | 2023 | Plug-and-play modules retrieve evidence and give utility-scored feedback to revise the response. | d | - | meta |
| [2210.08726](https://arxiv.org/abs/2210.08726); ACL 2023 (S2, unconfirmed) | RARR: Researching and Revising What Language Models Say, Using Language Models | Gao et al. | 2022 | Post-hoc: finds attribution for a generated text and edits it. | b,d | - | meta |
| [2305.03268](https://arxiv.org/abs/2305.03268) | Verify-and-Edit: A Knowledge-Enhanced Chain-of-Thought Framework | Zhao et al. | 2023 | Re-checks low-consistency CoT with retrieved knowledge and edits the chain. | a,b | - | meta |
| [2406.08391](https://arxiv.org/abs/2406.08391); NeurIPS 2024 | Large Language Models Must Be Taught to Know What They Don't Know | Kapoor et al. | 2024 | Shows a small fine-tuning set of graded answers gives well-calibrated uncertainty estimates; prompting alone does not. | c | - | meta |
| [2311.09677](https://arxiv.org/abs/2311.09677); NAACL 2024 | R-Tuning: Instructing Large Language Models to Say `I Don't Know' | Zhang et al. | 2023 | Fine-tunes the model to refuse on questions outside its knowledge. | c | - | meta |
| [2311.14648](https://arxiv.org/abs/2311.14648); STOC 2024 | Calibrated Language Models Must Hallucinate | Kalai, Vempala | 2023 | Proves a statistical lower bound on the hallucination rate of calibrated models for facts seen once in training. | b | - | meta |
| [2509.04664](https://arxiv.org/abs/2509.04664) | Why Language Models Hallucinate | Kalai et al. | 2025 | Hallucination as an incentive problem: benchmarks reward guessing over abstaining. | b | - | meta |
| [2401.11817](https://arxiv.org/abs/2401.11817) | Hallucination is Inevitable: An Innate Limitation of Large Language Models | Xu et al. | 2024 | Formal argument that hallucination cannot be eliminated by any computable LLM. | bg | - | meta |
| [2305.14251](https://arxiv.org/abs/2305.14251); EMNLP 2023 | FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation | Min et al. | 2023 | Splits text into atomic facts and scores the share supported by a knowledge source. | d | - | meta |
| [2502.18581](https://arxiv.org/abs/2502.18581) | Scalable Best-of-N Selection for Large Language Models via Self-Certainty | Kang et al. | 2025 | Self-certainty (distance of the token distribution from uniform) to select the best of N. | b | - | meta |
| [2406.00034](https://arxiv.org/abs/2406.00034) | Adaptive Activation Steering: A Tuning-Free LLM Truthfulness Improvement Method for Diverse Hallucinations Categories | Wang et al. | 2024 | Tuning-free activation steering for truthfulness. | c | - | meta |
| [2504.17550](https://arxiv.org/abs/2504.17550); ACL 2025 (S2, unconfirmed) | HalluLens: LLM Hallucination Benchmark | Bang et al. | 2025 | Separates extrinsic from intrinsic hallucination, with dynamically generated test sets against contamination. | d | Search | meta |
| [2109.07958](https://arxiv.org/abs/2109.07958) | TruthfulQA: Measuring How Models Mimic Human Falsehoods | Lin et al. | 2021 | 817 questions where imitative falsehoods are likely. | bg | - | meta |

### R11. MIP-Search: knowledge conflict, stale knowledge, entity ambiguity

When a retrieved fact and the model's memory disagree, when facts go stale, and when a name has several referents. These are the risks of steering a retrieved atom and of scoring it against a fixed gold.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2305.14739](https://arxiv.org/abs/2305.14739) | Trusting Your Evidence: Hallucinate Less with Context-aware Decoding (CAD) | Shi et al. | 2023 | Contrasts output probabilities with and without context to favour the context over parametric knowledge. | a,d | Search | abs |
| [2109.05052](https://arxiv.org/abs/2109.05052); EMNLP 2021 | Entity-Based Knowledge Conflicts in Question Answering | Longpre et al. | 2021 | Substitutes entities in context to create conflicts; QA models over-rely on parametric memory; proposes substitution-based training and abstaining. | b | IV-S1 | meta |
| [2403.08319](https://arxiv.org/abs/2403.08319); EMNLP 2024 (S2, unconfirmed) | Knowledge Conflicts for LLMs: A Survey | Xu et al. | 2024 | Taxonomy: context-memory, inter-context and intra-memory conflicts, causes, behaviours, remedies. | b | - | meta |
| [2402.11893](https://arxiv.org/abs/2402.11893); ACL Findings 2024 (S2, unconfirmed) | Discerning and Resolving Knowledge Conflicts through Adaptive Decoding with Contextual Information-Entropy Constraint (COIECD) | Yuan et al. | 2024 | Detects conflict from entropy of context-conditioned distribution and applies contrastive adjustment only then. | a,d | - | meta |
| [2406.17519](https://arxiv.org/abs/2406.17519); NAACL 2025 | Entropy-Based Decoding for Retrieval-Augmented Large Language Models | Qiu et al. | 2024 | Entropy-weighted ensemble over retrieved documents plus contrastive decoding against parametric-only output. | d | - | meta |
| [2503.15888](https://arxiv.org/abs/2503.15888); ICLR 2025 (S2, unconfirmed) | Parameters vs. Context: Fine-Grained Control of Knowledge Reliance in Language Models (CK-PLUG) | Bi et al. | 2025 | Controls reliance on parametric versus context knowledge by adjusting the next-token distribution using a consistency metric. | a,d | - | meta |
| [2502.15543](https://arxiv.org/abs/2502.15543); NeurIPS 2025 (S2, unconfirmed) | ParamMute: Suppressing Knowledge-Critical FFNs for Faithful RAG | Huang et al. | 2025 | Suppresses FFN layers that carry the internal knowledge so the model follows retrieved evidence. | c | - | meta |
| [2404.10198](https://arxiv.org/abs/2404.10198); NeurIPS 2024 (S2, unconfirmed) | ClashEval: Quantifying the tug-of-war between an LLM's internal prior and external evidence | Wu et al. | 2024 | 1,200+ questions with perturbed retrieved content; models adopt wrong retrieved content over 60% of the time, less when their prior is confident. | b | - | abs+ |
| [2404.16032](https://arxiv.org/abs/2404.16032) | Studying Large Language Model Behaviors Under Context-Memory Conflicts With Real Documents | Kortukov et al. | 2024 | Shows that conflict behaviour with realistic documents differs from synthetic substitutions. | b | - | meta |
| [2506.06485](https://arxiv.org/abs/2506.06485) | Task Matters: Knowledge Requirements Shape LLM Responses to Context-Memory Conflict | Sun et al. | 2025 | Reliance on context versus memory depends on task knowledge requirements. | b | - | meta |
| [2303.11315](https://arxiv.org/abs/2303.11315); EMNLP Findings 2023 (S2, unconfirmed) | Context-faithful Prompting for Large Language Models | Zhou et al. | 2023 | Opinion-based prompts and counterfactual demonstrations improve context faithfulness. | c | - | meta |
| [2410.07176](https://arxiv.org/abs/2410.07176); ACL 2025 (S2, unconfirmed) | Astute RAG: Overcoming Imperfect Retrieval Augmentation and Knowledge Conflicts for LLMs | Wang et al. | 2024 | Elicits internal knowledge, consolidates with retrieved passages, finalizes by reliability. | c,d | - | meta |
| [2310.01558](https://arxiv.org/abs/2310.01558); ICLR 2024 (S2, unconfirmed) | Making Retrieval-Augmented Language Models Robust to Irrelevant Context | Yoran et al. | 2023 | Fine-tunes to ignore irrelevant retrieved passages; shows irrelevant context hurts. | b | - | meta |
| [2302.00093](https://arxiv.org/abs/2302.00093); ICML 2023 | Large Language Models Can Be Easily Distracted by Irrelevant Context | Shi et al. | 2023 | GSM-IC: "model performance is dramatically decreased when irrelevant information is included"; self-consistency and an instruction to ignore it help. The irrelevant text is in the question (input side), not a wrong value in the model's own reasoning. | b | PB-01 | abs+ |
| [2410.05229](https://arxiv.org/abs/2410.05229); ICLR (camera ready) | GSM-Symbolic: Understanding the Limitations of Mathematical Reasoning in Large Language Models | Mirzadeh et al. | 2024 | "Adding a single clause that seems relevant to the question causes significant performance drops (up to 65%)"; accuracy also falls when only the numbers change. Input side; supports drawing fresh questions rather than reusing a public set's wording. | b | - | abs+ |
| [2402.14848](https://arxiv.org/abs/2402.14848); ACL 2024 | Same Task, More Tokens: the Impact of Input Length on the Reasoning Performance of Large Language Models | Levy et al. | 2024 | "a notable degradation in LLMs' reasoning performance at much shorter input lengths than their technical maximum". Length added as padding to the input, not generated during decoding. | b | - | abs+ |
| [2307.03172](https://arxiv.org/abs/2307.03172); TACL 2024 (S2, unconfirmed) | Lost in the Middle: How Language Models Use Long Contexts | Liu et al. | 2023 | Accuracy drops when the relevant fact sits in the middle of a long context. | b | IV-S1 | meta |
| [2307.11019](https://arxiv.org/abs/2307.11019); COLING 2025 (S2, unconfirmed) | Investigating the Factual Knowledge Boundary of LLMs with Retrieval Augmentation | Ren et al. | 2023 | Retrieval raises answer accuracy and awareness of knowledge boundary but models over-rely on it. | b | - | meta |
| [2402.13492](https://arxiv.org/abs/2402.13492); NAACL 2024 | Retrieval Helps or Hurts? A Deeper Dive into the Efficacy of Retrieval Augmentation to Language Models | Maekawa et al. | 2024 | Studies entity-relation popularity and shows retrieval helps long-tail pairs and can hurt popular ones; proposes selective retrieval. | b,d | - | meta |
| [2211.08411](https://arxiv.org/abs/2211.08411); ICML 2023 | Large Language Models Struggle to Learn Long-Tail Knowledge | Kandpal et al. | 2022 | Accuracy on a fact correlates with how many pretraining documents mention it; retrieval narrows the gap. | b | - | meta |
| [2111.07408](https://arxiv.org/abs/2111.07408); NAACL 2022 | Time Waits for No One! Analysis and Challenges of Temporal Misalignment | Luu et al. | 2021 | Quantifies performance drop when train and test periods differ. | b | - | meta |
| [2205.11388](https://arxiv.org/abs/2205.11388); ICML 2022 (S2, unconfirmed) | StreamingQA: A Benchmark for Adaptation to New Knowledge over Time in QA Models | Liska et al. | 2022 | News-based QA over time to test adaptation of parametric versus retrieval-based models. | b,d | - | meta |
| [2207.13332](https://arxiv.org/abs/2207.13332); NeurIPS 2023 (S2, unconfirmed) | RealTime QA: What's the Answer Right Now? | Kasai et al. | 2022 | Weekly questions about current events; retrieval-based systems outperform closed-book. | b,d | - | meta |
| [2310.03214](https://arxiv.org/abs/2310.03214); ACL Findings 2024 (S2, unconfirmed) | FreshLLMs: Refreshing Large Language Models with Search Engine Augmentation (FreshQA) | Vu et al. | 2023 | FreshQA benchmark with fast- and slow-changing and false-premise questions; FreshPrompt inserts search results into the prompt. | b,d | - | meta |
| [2109.06157](https://arxiv.org/abs/2109.06157); EMNLP 2021 | SituatedQA: Incorporating Extra-Linguistic Contexts into QA | Zhang, Choi | 2021 | Questions whose answer depends on time or place. | b | - | meta |
| [2204.14211](https://arxiv.org/abs/2204.14211); EMNLP 2022 | TemporalWiki: A Lifelong Benchmark for Training and Evaluating Ever-Evolving Language Models | Jang et al. | 2022 | Benchmark from successive Wikipedia/Wikidata snapshot diffs to measure forgetting and acquisition of updated facts. | b | - | meta |
| [2108.06314](https://arxiv.org/abs/2108.06314); NeurIPS Datasets 2021 (unconfirmed) | A Dataset for Answering Time-Sensitive Questions (TimeQA) | Chen et al. | 2021 | Time-evolving facts mined from Wikidata aligned to Wikipedia. | b | - | meta |
| [2404.08700](https://arxiv.org/abs/2404.08700); EMNLP 2024 (S2, unconfirmed) | DyKnow: Dynamically Verifying Time-Sensitive Factual Knowledge in LLMs | Mousavi et al. | 2024 | Evaluates 24 LLMs on time-sensitive facts against current Wikidata values with validity intervals. | b,d | - | meta |
| [2402.11034](https://arxiv.org/abs/2402.11034); ACL Findings 2024 (S2, unconfirmed) | PAT-Questions: A Self-Updating Benchmark for Present-Anchored Temporal QA | Meem et al. | 2024 | Self-updating questions anchored to the present, annotated against two Wikidata dumps. | b | - | meta |
| [2510.07238](https://arxiv.org/abs/2510.07238); EACL 2026 | When Benchmarks Age: Temporal Misalignment through LLM Factuality Evaluation | Jiang et al. | 2025 | Five popular factuality benchmarks and eight LLMs: a considerable share of benchmark samples are outdated against current facts, which makes factuality scores unreliable. | bg | - | abs+ |
| [2106.06830](https://arxiv.org/abs/2106.06830); ACL 2021 (S2, unconfirmed) | Evaluating Entity Disambiguation and the Role of Popularity in Retrieval-Based NLP (AmbER) | Chen et al. | 2021 | AmbER sets of same-name entities; retrievers show strong popularity bias. | b | - | meta |
| [2407.17125](https://arxiv.org/abs/2407.17125); EMNLP Findings 2024 (S2, unconfirmed) | To Know or Not To Know? Analyzing Self-Consistency of Large Language Models under Ambiguity | Sedova et al. | 2024 | LLMs are self-inconsistent and biased toward preferred readings for entities with several readings. | b | - | meta |
| [link](https://aclanthology.org/2026.lrec-1.405/); LREC 2026 | LongTailQA: Benchmarking LLMs and RAG Models on Disambiguated Long-Tail Entities | Xion et al. | 2026 | Finds questions in long-tail entity benchmarks that reference non-unique names; builds a disambiguated version with Wikipedia's knowledge graph (title, authors and abstract line checked only). | b,d | - | meta |
| [1911.03814](https://arxiv.org/abs/1911.03814); EMNLP 2020 (unconfirmed) | Scalable Zero-shot Entity Linking with Dense Entity Retrieval (BLINK) | Wu et al. | 2019 | Bi-encoder retrieval plus cross-encoder re-ranking over Wikipedia entities. | b | - | meta |
| [2010.00904](https://arxiv.org/abs/2010.00904); ICLR 2021 | Autoregressive Entity Retrieval (GENRE) | De Cao et al. | 2020 | Generates entity names token by token, constrained to a trie over Wikipedia titles. | a | - | meta |
| [2207.04108](https://arxiv.org/abs/2207.04108); NAACL 2022 (industry) | ReFinED: An Efficient Zero-shot-capable Approach to End-to-End Entity Linking | Ayoola et al. | 2022 | Single-pass mention detection, typing and disambiguation, with Wikidata/Wikipedia entities. | b | - | meta |
| [2004.10645](https://arxiv.org/abs/2004.10645); EMNLP 2020 | AmbigQA: Answering Ambiguous Open-domain Questions | Min et al. | 2020 | Questions with several plausible readings, answers per reading. | b | - | meta |

### R12. MIP-Search: knowledge stores, knowledge graphs and benchmarks

Stores that put knowledge into decoding at the token level (kNN-LM, tries), structured stores that give a checkable answer, and the test beds for MIP-Search.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [1911.00172](https://arxiv.org/abs/1911.00172); ICLR 2020 | Generalization through Memorization: Nearest Neighbor Language Models (kNN-LM) | Khandelwal et al. | 2019 | Interpolates the LM's next-token distribution with a distribution from nearest neighbours of the context in a datastore of (context, next token) pairs, no training. | a | - | meta |
| [2112.04426](https://arxiv.org/abs/2112.04426); ICML 2022 (S2, unconfirmed) | Improving language models by retrieving from trillions of tokens (RETRO) | Borgeaud et al. | 2021 | Chunked cross-attention to retrieved neighbours from a 2T-token database; needs training. | c | - | meta |
| [2109.04212](https://arxiv.org/abs/2109.04212); EMNLP 2021 | Efficient Nearest Neighbor Language Models | He et al. | 2021 | Datastore pruning, dimension reduction and adaptive retrieval to cut kNN-LM cost. | a,b | - | meta |
| [2102.02557](https://arxiv.org/abs/2102.02557); TACL 2021 (S2, unconfirmed) | Adaptive Semiparametric Language Models | Yogatama et al. | 2021 | Gate learns how much to rely on a memory versus the LM per token. | c | - | meta |
| [2307.06962](https://arxiv.org/abs/2307.06962); ICLR 2023 (S2, unconfirmed) | Copy Is All You Need | Lan et al. | 2023 | Generation as copying text spans from a corpus, with no training of the LM for new domains. | b | - | meta |
| [2405.19325](https://arxiv.org/abs/2405.19325); NeurIPS 2024 (S2, unconfirmed) | Nearest Neighbor Speculative Decoding for LLM Generation and Attribution (NEST) | Li et al. | 2024 | Mixes LM and kNN distributions, accepts retrieved spans by confidence, gives attribution. | a,d | - | meta |
| [2311.08252](https://arxiv.org/abs/2311.08252); NAACL 2024 | REST: Retrieval-Based Speculative Decoding | He et al. | 2023 | Draft tokens from a retrieval datastore for speculative decoding. | b | - | meta |
| [2307.07697](https://arxiv.org/abs/2307.07697); ICLR 2024 | Think-on-Graph: Deep and Responsible Reasoning of LLM on Knowledge Graph | Sun et al. | 2023 | LLM agent does beam search on a KG (Freebase/Wikidata), retrieving relations and entities during reasoning. | d | - | meta |
| [2310.01061](https://arxiv.org/abs/2310.01061); ICLR 2024 | Reasoning on Graphs: Faithful and Interpretable LLM Reasoning | Luo et al. | 2023 | Plans relation paths grounded in the KG, retrieves paths, reasons over them. | c,d | - | meta |
| [2410.13080](https://arxiv.org/abs/2410.13080); ICML 2025 | Graph-constrained Reasoning: Faithful Reasoning on Knowledge Graphs with LLMs | Luo et al. | 2024 | Constrains the decoder with a KG-trie so generated reasoning paths are valid KG paths. | a | IV-S1 | meta |
| [2306.08302](https://arxiv.org/abs/2306.08302); IEEE TKDE 2024 | Unifying Large Language Models and Knowledge Graphs: A Roadmap | Pan et al. | 2023 | Survey of KG-enhanced LLMs, LLM-augmented KGs and synergistic frameworks. | bg | - | meta |
| [2305.14202](https://arxiv.org/abs/2305.14202); EMNLP 2023 | Fine-tuned LLMs Know More, Hallucinate Less with Few-Shot Sequence-to-Sequence Semantic Parsing over Wikidata (WikiSP) | Xu et al. | 2023 | Few-shot-trained LLaMA writes SPARQL over Wikidata with entity-linker results; paired with GPT-3 it gives verifiable answers and flags unverified guesses. | d | - | meta |
| [2311.13314](https://arxiv.org/abs/2311.13314); AAAI 2024 (S2, unconfirmed) | Mitigating Large Language Model Hallucinations via Autonomous Knowledge Graph-based Retrofitting (KGR) | Guan et al. | 2023 | Extracts claims from a draft, retrieves KG triples, verifies and revises, including claims along the reasoning chain. | b,d | PB-01 | meta |
| [2310.12836](https://arxiv.org/abs/2310.12836); EMNLP 2023 | Knowledge-Augmented Language Model Verification | Baek et al. | 2023 | Small verifier model detects retrieval errors and generation errors, triggers re-retrieval/regeneration. | d | - | meta |
| [2409.07507](https://arxiv.org/abs/2409.07507); Information Processing & Management 2025 | Traceable LLM-based validation of statements in knowledge graphs | Adam et al. | 2024 | LLM workflow to validate Wikidata statements against retrieved documents with traceable sources. | b | - | meta |
| [2212.14024](https://arxiv.org/abs/2212.14024) | Demonstrate-Search-Predict: Composing retrieval and language models for knowledge-intensive NLP | Khattab et al. | 2022 | Programs passing text between a frozen LM and a retriever. | d | - | meta |
| [2312.10997](https://arxiv.org/abs/2312.10997) | Retrieval-Augmented Generation for Large Language Models: A Survey | Gao et al. | 2023 | Survey of naive, advanced, modular RAG. | bg | - | meta |
| [2310.07521](https://arxiv.org/abs/2310.07521) | Survey on Factuality in Large Language Models: Knowledge, Retrieval and Domain-Specificity | Wang et al. | 2023 | Survey of factuality evaluation and enhancement. | bg | - | meta |
| [2109.08535](https://arxiv.org/abs/2109.08535); EMNLP 2021 | Simple Entity-Centric Questions Challenge Dense Retrievers (EntityQuestions) | Sciavolino et al. | 2021 | Wikidata-triple questions where dense retrievers fail on rare entities versus BM25. | bg | - | meta |
| [2411.04368](https://arxiv.org/abs/2411.04368) | Measuring short-form factuality in large language models (SimpleQA) | Wei et al. | 2024 | 4,326 short, single-answer, adversarially collected fact questions graded correct / incorrect / not attempted. | bg | - | meta |
| [2305.11747](https://arxiv.org/abs/2305.11747); EMNLP 2023 (unconfirmed) | HaluEval: A Large-Scale Hallucination Evaluation Benchmark for LLMs | Li et al. | 2023 | 35k generated and annotated samples for hallucination recognition. | bg | - | meta |
| [2108.00573](https://arxiv.org/abs/2108.00573); TACL 2022 (unconfirmed) | MuSiQue: Multihop Questions via Single-hop Question Composition | Trivedi et al. | 2021 | Compositional multi-hop questions designed to resist shortcuts. | bg | - | meta |

### R13. MIP-Antiloop: repetition and loops

Repetition and loops, from the origin of the degeneration problem to the loops of reasoning models, with the sampling-time penalties that are MIP-Antiloop's baselines.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [1904.09751](https://arxiv.org/abs/1904.09751); ICLR 2020 | The Curious Case of Neural Text Degeneration | Holtzman et al. | 2019 | Maximum-likelihood decoding degenerates into repetition; proposes nucleus (top-p) sampling. | b,d | - | meta |
| [1908.04319](https://arxiv.org/abs/1908.04319); ICLR 2020 | Neural Text Generation with Unlikelihood Training | Welleck et al. | 2019 | Training-time loss that penalises repeated tokens/ngrams. | c | Antiloop | meta |
| [2012.14660](https://arxiv.org/abs/2012.14660); AAAI 2021 | A Theoretical Analysis of the Repetition Problem in Text Generation | Fu et al. | 2020 | Markov-chain analysis of why repetition arises and when it self-reinforces. | b | Antiloop | meta |
| [2206.02369](https://arxiv.org/abs/2206.02369); NeurIPS 2022 | Learning to Break the Loop: Analyzing and Mitigating Repetitions for Neural Text Generation | Xu et al. | 2022 | Shows repeated sentences get self-reinforcing probability; proposes DITTO training that pseudo-repeats and penalises the probability rise. | b,c | PB-03 | meta |
| [2504.14218](https://arxiv.org/abs/2504.14218); ACL 2025 Findings | Understanding the Repeat Curse in Large Language Models from a Feature Perspective | Yao et al. | 2025 | Finds "repetition features" in the SAE feature space of LLMs and deactivates them. | c | - | meta |
| [2512.12895](https://arxiv.org/abs/2512.12895); ICML 2026 spotlight | Wait, Wait, Wait... Why Do Reasoning Models Loop? | Pipis et al. | 2025 | Reasoning models loop at low temperature / greedy; distilled students loop far more than teachers; causes: risk aversion from hardness of learning and a bias to temporally correlated errors; temperature is a stopgap. | b,d | - | abs+ |
| [2601.05693](https://arxiv.org/abs/2601.05693) | Circular Reasoning: Understanding Self-Reinforcing Loops in Large Reasoning Models | Duan et al. | 2026 | LoopBench with numerical loops and statement loops; loops are a state collapse with a boundary; a surge of reflection sentences precedes the loop, so early prediction is possible. | a,b,d | Antiloop | abs+ |
| [2608.22761](https://arxiv.org/abs/2608.22761) | Don't Repeat Yourself: Stopping Verbatim Loops at Sampling Time (DRY) | Weidmann et al. | 2026 | DRY: a sampling-time logit penalty only on tokens that would extend an exact repeat of an earlier span; suffix-extension rate -47% (1.5B-120B); loop rate roughly halved on AWQ-quantized 70B and 120B models. | a,d | - | abs+ |
| [2610.24715](https://arxiv.org/abs/2610.24715) | When Do Repetition Loops Lock? Truncation Sampling, Bounded Penalties, and a Blind Spot in DRY | Chen et al. | 2026 | Analyses when loops become locked and shows a DRY blind spot via its sequence breakers. | b,d | - | meta |
| [2504.20131](https://arxiv.org/abs/2504.20131) | LZ Penalty: An information-theoretic repetition penalty for autoregressive language models | Ginart et al. | 2025 | LZ-compression-based penalty; claims standard frequency/repetition penalties leave degenerate repetition. | d | - | meta |
| [2510.15061](https://arxiv.org/abs/2510.15061) | Antislop: A Comprehensive Framework for Identifying and Eliminating Repetitive Patterns in Language Models | Paech et al. | 2025 | Backtracking sampler that bans phrase patterns after the fact. | a | - | meta |
| [2607.20129](https://arxiv.org/abs/2607.20129) | CUSUM-Shaped Inference-Time Monitoring and Targeted Re-Decoding for Quantized Small Language Model Reasoning (MGT-B) | Ettifouri et al. | 2026 | A fixed external controller reads logits and sampled tokens in 64-token windows (entropy, log-prob, repeated n-grams), raises a CUSUM-shaped alarm, rolls the KV cache back and re-decodes with n-gram blocking; no text inserted, no weight change. One model, DeepSeek-R1-Distill-Qwen-1.5B in bitsandbytes 4-bit FP4: MATH-500 54.73% to 56.40% (53 fixed, 28 broken, McNemar p = 0.0073); no gain on Omni-MATH. | b,d | IV-A3; Antiloop | full (2nd pass) |

### R14. MIP-Antiloop: overthinking, thinking budgets, early exit

Overthinking and when to stop: budget forcing, early exit, logit penalties on re-check words, and the model family's own thinking budget.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2501.19393](https://arxiv.org/abs/2501.19393) | s1: Simple test-time scaling | Muennighoff et al. | 2025 | Fine-tuned Qwen2.5-32B plus budget forcing: appends "Wait" or ends thinking to control length. | a,b,c,d | IV-A1 | abs |
| [2501.18585](https://arxiv.org/abs/2501.18585) | Thoughts Are All Over the Place: On the Underthinking of o1-Like LLMs | Wang et al. | 2025 | Models switch thoughts too often; a thought-switching penalty (TIP) on logits improves accuracy without fine-tuning. | a,d | - | abs |
| [2506.08343](https://arxiv.org/abs/2506.08343) | Wait, We Don't Need to "Wait"! Removing Thinking Tokens Improves Reasoning Efficiency (NoWait) | Wang et al. | 2025 | Suppresses "Wait", "Hmm" tokens at inference; 27-51% shorter traces across five R1-style series, utility kept. | a,d | IV-A8, IV-M14, IV-P6 | abs |
| [2510.00546](https://arxiv.org/abs/2510.00546) | ThinkBrake: Efficient Reasoning via Log-Probability Margin Guided Decoding | Song et al. | 2025 | Stops thinking at a sentence boundary when the log-prob gap between the top token and the end-of-thinking token shrinks; up to 30% fewer thinking tokens. | a,d | IV-A6; Antiloop | abs+ |
| [2610.25908](https://arxiv.org/abs/2610.25908) | CALM: Consistency-Aware Logit Masking in Decoding Space for Mitigating Overthinking | Liu et al. | 2026 | Masks "Wait"-type transitions once trial answers stabilise; 19-25% fewer tokens. | a | IV-A3 | abs |
| [2508.15260](https://arxiv.org/abs/2508.15260) | Deep Think with Confidence (DeepConf) | Fu et al. | 2025 | Uses internal confidence to drop weak reasoning traces during or after generation; AIME 2025 up to 99.9% at @512 with up to 84.7% fewer tokens. | a,b,d | Search | abs |
| [2412.21187](https://arxiv.org/abs/2412.21187) | Do NOT Think That Much for 2+3=? On the Overthinking of o1-Like LLMs | Chen et al. | 2024 | Names overthinking; o1-like models spend many tokens on trivial questions; shortens with self-training. | b,c | - | meta |
| [2504.09858](https://arxiv.org/abs/2504.09858) | Reasoning Models Can Be Effective Without Thinking (NoThinking) | Ma et al. | 2025 | Prefilling an empty thinking block often matches full thinking at the same token budget, especially with parallel sampling. | d | - | meta |
| [2504.15895](https://arxiv.org/abs/2504.15895) | Dynamic Early Exit in Reasoning Models (DEER) | Yang et al. | 2025 | Training-free: at thought-transition tokens, probes a trial answer and exits when its confidence is high. | a,d | - | meta |
| [2506.02536](https://arxiv.org/abs/2506.02536) | Answer Convergence as a Signal for Early Stopping in Reasoning | Liu et al. | 2025 | Models reach the answer early; stop when sampled answers become consistent, or boost end-of-reasoning signals. | a,d | - | meta |
| [2510.10103](https://arxiv.org/abs/2510.10103) | Stop When Enough: Adaptive Early-Stopping for Chain-of-Thought Reasoning (REFRAIN) | Sun et al. | 2025 | Training-free adaptive stopping of CoT. | d | - | meta |
| [2602.10004](https://arxiv.org/abs/2602.10004) | ESTAR: Early-Stopping Token-Aware Reasoning For Efficient Inference | Wang et al. | 2026 | Detects redundant reasoning to stop early. | c,d | - | meta |
| [2604.06787](https://arxiv.org/abs/2604.06787); ACL 2026 Main | When Is Thinking Enough? Early Exit via Sufficiency Assessment for Efficient Reasoning | Xiang et al. | 2026 | Model judges whether its own thinking is sufficient and exits. | d | - | meta |
| [2508.17627](https://arxiv.org/abs/2508.17627) | The Evolution of Thought: Tracking LLM Overthinking via Reasoning Dynamics Analysis | Wei et al. | 2025 | Finds a reasoning-compression point (RCP) as an optimal stopping point. | b | - | meta |
| [2504.05419](https://arxiv.org/abs/2504.05419) | Reasoning Models Know When They're Right: Probing Hidden States for Self-Verification | Zhang et al. | 2025 | Probes hidden states to predict the correctness of an intermediate answer, enabling early exit. | c | - | meta |
| [2505.16448](https://arxiv.org/abs/2505.16448); ICLR 2026 | The First Impression Problem: Internal Bias Triggers Overthinking in Reasoning Models | Dang et al. | 2025 | Internal bias toward a first answer drives re-checking; mitigation by masking the question. | b | - | meta |
| [2504.13367](https://arxiv.org/abs/2504.13367) | ThoughtTerminator: Benchmarking, Calibrating, and Mitigating Overthinking in Reasoning Models | Pu et al. | 2025 | Training-free: periodically interrupts the model with deadline reminders to force an answer. | a,d | - | meta |
| [2506.13752](https://arxiv.org/abs/2506.13752) | Steering LLM Thinking with Budget Guidance | Li et al. | 2025 | Lightweight predictor steers generation toward a target thinking length without fine-tuning the LLM. | c,d | - | meta |
| [2508.17196](https://arxiv.org/abs/2508.17196) | BudgetThinker: Empowering Budget-aware LLM Reasoning with Control Tokens | Wen et al. | 2025 | Inserts control tokens periodically signalling remaining budget; trained. | c | - | meta |
| [2509.07820](https://arxiv.org/abs/2509.07820) | Certainty-Guided Reasoning in Large Language Models: A Dynamic Thinking Budget Approach | Nogueira et al. | 2025 | Dynamic budget from model certainty; reports limited gain of plain budget forcing. | b,d | - | meta |
| [2503.04697](https://arxiv.org/abs/2503.04697); COLM 2025 | L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning | Aggarwal et al. | 2025 | RL to obey a length in the prompt. | c | - | meta |
| [2503.16419](https://arxiv.org/abs/2503.16419); TMLR 2025 | Stop Overthinking: A Survey on Efficient Reasoning for Large Language Models | Sui et al. | 2025 | Survey of efficient-reasoning methods (model-, output-, prompt-based). | bg | - | meta |
| [2505.09388](https://arxiv.org/abs/2505.09388) | Qwen3 Technical Report | Yang et al. | 2025 | Describes thinking mode, non-thinking mode and thinking budget (truncate and force the end-of-thinking). | d | - | meta |
| [2505.17813](https://arxiv.org/abs/2505.17813) | Don't Overthink it. Preferring Shorter Thinking Chains for Improved LLM Reasoning | Hassid et al. | 2025 | Among parallel samples the shortest chains are more often right; majority vote over the shortest. | b,d | - | meta |
| [2501.12948](https://arxiv.org/abs/2501.12948); Nature 645:633 | DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning | DeepSeek-AI | 2025 | The reasoning-RL recipe; reports endless repetition and language mixing as known failure modes. | b | - | meta |
| [2501.12599](https://arxiv.org/abs/2501.12599) | Kimi k1.5: Scaling Reinforcement Learning with LLMs | Kimi Team | 2025 | Long-CoT RL with length penalty and long2short. | c | - | meta |
| [2609.03633](https://arxiv.org/abs/2609.03633); EMNLP 2026 Main | `</think>` Doesn't Stop Reasoning: Analysis of Spurious CoT Termination | Koh et al. | 2026 | An end-of-think token injected for early exit "does not always induce a clean answering phase": reasoning-like text continues into the answer until the model writes another `</think>`, and that span grows with the reasoning tokens the early exit saved ("spurious CoT termination"); raising attention to the injected token reduces it (four LRMs, five benchmarks, two early-exit methods). | b,d | IV-A1, IV-M15, PB-04; Antiloop | abs+ |
| [2505.24863](https://arxiv.org/abs/2505.24863) | AlphaOne: Reasoning Models Thinking Slow and Fast at Test Time | Zhang et al. | 2025 | Schedules "wait" insertions as a Bernoulli process up to an alpha moment, then forces `</think>`; generalises s1's budget forcing. | a,d | IV-A1 | abs |
| [2506.04210](https://arxiv.org/abs/2506.04210); NeurIPS 2025 | Does Thinking More always Help? Mirage of Test-Time Scaling in Reasoning Models | Ghosal et al. | 2025 | Extending the thinking with "Wait" or "Let me rethink" first helps, then hurts; the gain is explained as a variance effect. | b | PB-03, IV-A6 | abs |
| [2604.10739](https://arxiv.org/abs/2604.10739) | When More Thinking Hurts: Overthinking in LLM Test-Time Compute Scaling | Zhou et al. | 2026 | Extended reasoning is associated with abandoning answers that were already correct. | b | - | abs |
| [2505.15276](https://arxiv.org/abs/2505.15276); Findings of EMNLP 2026 | When Can Large Reasoning Models Save Thinking? Mechanistic Analysis of Behavioral Divergence in Reasoning | Zhu et al. | 2025 | "Save-thinking" prompts often fail: the model still enters a "Still-thinking" mode, especially on hard queries; linked to perplexity at the termination boundary and attention to the question; an attention intervention is proposed. | b | IV-A1 | abs+ |
| [2608.03401](https://arxiv.org/abs/2608.03401) | Shorter Reasoning, Earlier Answers? An Evaluation of Reasoning Interfaces | Carlon et al. | 2026 | Paired runs of the same question at matched reasoning horizons (198 GPQA Diamond, 500 MMLU-Pro questions) to compare reasoning-control interfaces: a shorter trace may only show that the model stopped sooner. | d | IV-A1 | abs |
| [2603.22016](https://arxiv.org/abs/2603.22016) | ROM: Real-time Overthinking Mitigation via Streaming Detection and Intervention | Wang et al. | 2026 | A small streaming head (0.07-0.25% of backbone parameters) trained per backbone on late-layer hidden states detects overthinking and closes the thinking with a fixed answer cue; response length -28% to -77% (45% mean) over 25 settings, accuracy matching or above vanilla in 22. | c | PB-22; Antiloop | full (2nd pass) |

### R15. MIP-Syntax: constrained decoding and its cost

Grammar-constrained decoding and what it costs. A ban of what cannot parse is long established; the open question for MIP-Syntax is its cost on a small model.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2307.09702](https://arxiv.org/abs/2307.09702) | Efficient Guided Generation for Large Language Models (Outlines) | Willard, Louf | 2023 | Finite-state machine index over the vocabulary to enforce regex and CFG constraints cheaply. | a,d | Syntax | abs |
| [2411.15100](https://arxiv.org/abs/2411.15100); MLSys 2025 | XGrammar: Flexible and Efficient Structured Generation Engine for LLMs | Dong et al. | 2024 | Fast CFG-constrained decoding; up to 100x faster than prior solutions. | a,d | CM-00; Syntax | abs |
| [2305.13971](https://arxiv.org/abs/2305.13971); EMNLP 2023 | Grammar-Constrained Decoding for Structured NLP Tasks without Finetuning | Geng et al. | 2023 | Grammar-constrained decoding as a general framework; beats unconstrained and sometimes finetuned models. | a | - | abs |
| [2403.06988](https://arxiv.org/abs/2403.06988) | Guiding LLMs The Right Way: Fast, Non-Invasive Constrained Generation (DOMINO) | Beurer-Kellner et al. | 2024 | Subword-aligned constraints; constraints misaligned with tokenization slow decoding and hurt accuracy. | b | CM-13 | abs |
| [2405.21047](https://arxiv.org/abs/2405.21047); NeurIPS 2024 | Grammar-Aligned Decoding | Park et al. | 2024 | Grammar-constrained decoding distorts the model's distribution; ASp keeps grammatical output with the model's conditional probabilities. | b | CM-06, IV-P6, IV-Y1 | abs+ |
| [2310.07075](https://arxiv.org/abs/2310.07075) | Don't Fine-Tune, Decode: Syntax Error-Free Tool Use via Constrained Decoding (ToolDec) | Zhang et al. | 2023 | Finite-state machine guarantees tool calls follow the required syntax, without finetuning, including general-purpose models. | a | IV-T2; Tools, Syntax | abs+ |
| [2408.02442](https://arxiv.org/abs/2408.02442) | Let Me Speak Freely? A Study on the Impact of Format Restrictions on Performance of LLMs | Tam et al. | 2024 | Structured formats such as JSON/XML weaken reasoning; stricter rules cause larger drops. | b | Syntax | abs |
| [2501.10868](https://arxiv.org/abs/2501.10868) | JSONSchemaBench: A Rigorous Benchmark of Structured Outputs for Language Models | Geng et al. | 2025 | 10,000 real JSON schemas; six constrained-decoding frameworks on speed, coverage, quality. | d | Syntax | abs |
| [2603.03305](https://arxiv.org/abs/2603.03305) | The Hidden Cost of Structured Generation in LLMs: Draft-Conditioned Constrained Decoding | Reddy et al. | 2026 | Constrained decoding can push generation toward locally valid but semantically wrong output; drafts unconstrained first, then constrains conditioned on the draft (DCCD); training-free. | b,d | - | abs+ |
| [2605.26128](https://arxiv.org/abs/2605.26128) | The Constraint Tax: Measuring Validity-Correctness Tradeoffs in Structured Outputs for Small Language Models | Ray | 2026 | Under-3B models: hard constraints give valid JSON but lower accuracy. | b,d | - | abs |
| [2609.23742](https://arxiv.org/abs/2609.23742) | Constrained Decoding Eliminates Structural Failures in Small LLMs but Reveals a Scale-Dependent Semantic Gap | Chavan | 2026 | 0.6B-4B models, 14 tasks: constraints remove all schema failures, semantic gaps persist, constraints cannot fix multi-step function-calling errors. | b,d | Syntax | abs |
| [2212.06094](https://arxiv.org/abs/2212.06094); PLDI 2023 | Prompting Is Programming: A Query Language for Large Language Models (LMQL) | Beurer-Kellner et al. | 2022 | Constraints and control flow around decoding (scripted prompts, token masks) | a,b | - | abs |
| [2109.05093](https://arxiv.org/abs/2109.05093); EMNLP 2021 | PICARD: Parsing Incrementally for Constrained Auto-Regressive Decoding from Language Models | Scholak et al. | 2021 | Rejects tokens that make the partial output invalid SQL. | a | Syntax | meta |
| [2312.07104](https://arxiv.org/abs/2312.07104) | SGLang: Efficient Execution of Structured Language Model Programs | Zheng et al. | 2023 | Runtime with constrained decoding and program-level control of an LLM. | b | - | meta |
| [2403.01632](https://arxiv.org/abs/2403.01632) | SynCode: LLM Generation with Grammar Augmentation | Ugare et al. | 2024 | Grammar-augmented decoding with DFA mask store for CFGs of code languages. | d | - | meta |
| [2407.08103](https://arxiv.org/abs/2407.08103); COLM 2024 | Automata-based constraints for language model decoding | Koo et al. | 2024 | Automata formalism for constraints, handling tokenisation. | b | - | meta |
| [2502.09061](https://arxiv.org/abs/2502.09061); ICML 2025 | CRANE: Reasoning with constrained LLM generation | Banerjee et al. | 2025 | Theory that strict grammars reduce expressiveness; alternates unconstrained reasoning with constrained output via delimiters. | a | - | abs+ |
| [2601.07525](https://arxiv.org/abs/2601.07525); EMNLP | Thinking Before Constraining: A Unified Decoding Framework for Large Language Models | Nguyen et al. | 2026 | Free reasoning first, structured decoding switched on after a trigger token; studies premature triggers. | a | - | meta |
| [2604.03616](https://arxiv.org/abs/2604.03616) | The Format Tax | Lee et al. | 2026 | Most of the accuracy loss from JSON/XML requirements comes from the format instruction in the prompt, not decoder constraints; decouple reasoning from formatting. | b | - | abs |
| [2608.13959](https://arxiv.org/abs/2608.13959) | Repair, Not Improvement: Decomposing Constrained Decoding in Tool-Call Abstention | Lee | 2026 | Splits the effect of grammar over tool names in a tool router into repair vs improvement; abstention handling. | b | Tools | abs |
| [2510.07248](https://arxiv.org/abs/2510.07248); ACL 2026 Main | Don't Adapt Small Language Models for Tools; Adapt Tool Schemas to the Models | Lee et al. | 2025 | Small models hallucinate tool names absent from the schema; align schemas to model naming; constrain only tool-name enum. | b | Syntax | abs |
| [link](https://aclanthology.org/2025.emnlp-main.858/); EMNLP 2025, pp. 16944-16957 | Grammar Pruning: Enabling Low-Latency Zero-Shot Task-Oriented Language Models for Edge AI | Trifan et al. | 2025 | Narrows the grammar by API schema and extracted entities for on-device small models. | b | - | meta |
| [2604.13519](https://arxiv.org/abs/2604.13519) | ToolSpec: Accelerating Tool Calling via Schema-Aware and Retrieval-Augmented Speculative Decoding | Xia et al. | 2026 | Uses tool schemas to draft tokens for tool calls. | b | - | meta |
| [2606.01926](https://arxiv.org/abs/2606.01926); ICML 2026 | Mitigating Bias in Locally Constrained Decoding via Tractable Proposals | Dang et al. | 2026 | SMC with proposals that fix the bias of token masking for JSON schema. | b,d | - | meta |
| [link](https://proceedings.mlr.press/v267/patil25a.html); ICML 2025 (PMLR 267); no arXiv id found | The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic Evaluation of Large Language Models | Patil et al. | 2025 | Benchmark of serial/parallel/multi-turn function calls, AST-based scoring, abstention, agentic suites. | d | Tools | meta |

### R16. Quantization and reasoning (the PC layer's NVFP4 W4A8 build)

What 4-bit and FP4 quantization does to reasoning: accuracy, length, loops. It is the context of the PC layer's NVFP4 W4A8 build.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2606.00206](https://arxiv.org/abs/2606.00206) | Quantized Reasoning Models Think They Need to Think Longer, but They Do Not | Lotfi et al. | 2026 | Aggressive PTQ lowers accuracy and lengthens CoT; in up to 52% of failures the right answer appears mid-reasoning but is not output; quantized models over-sample "wait/but/alternatively" at high-entropy positions; a training-free logit penalty on a curated marker set cuts CoT 12-23% with accuracy kept or improved (5 models, 1.5B-32B, 3 quantization methods). | a,b,d | Antiloop | abs+ |
| [2402.18158](https://arxiv.org/abs/2402.18158) | Evaluating Quantized Large Language Models | Li et al. | 2024 | Broad PTQ evaluation (weights, activations, KV cache) across tasks. | b | - | meta |
| [2411.02355](https://arxiv.org/abs/2411.02355); ACL 2025 | "Give Me BF16 or Give Me Death"? Accuracy-Performance Trade-Offs in LLM Quantization | Kurtic et al. | 2024 | W8A8 near lossless, W4A16 competitive; large evaluation. | b | - | meta |
| [2409.11055](https://arxiv.org/abs/2409.11055); IJCAI 2025 | Exploring the Trade-Offs: Quantization Methods, Task Difficulty, and Model Size in LLMs From Edge to Giant | Lee et al. | 2024 | Quantized instruct models across sizes and task difficulty. | b | - | meta |
| [2405.04532](https://arxiv.org/abs/2405.04532) | QServe: W4A8KV4 Quantization and System Co-design for Efficient LLM Serving | Lin et al. | 2024 | W4A8KV4 serving system (QoQ algorithm). | b | - | meta |
| [2504.04823](https://arxiv.org/abs/2504.04823); COLM 2025 | Quantization Hurts Reasoning? An Empirical Study on Quantized Reasoning Models | Liu et al. | 2025 | First systematic study of quantized reasoning models (R1-distilled Qwen/LLaMA 1.5B-70B, QwQ-32B, Qwen3-8B): W8A8 and W4A16 can be lossless, lower bit-widths risky, harder tasks lose more; states that quantized models do not produce longer outputs. | b | - | abs+ |
| [2606.02011](https://arxiv.org/abs/2606.02011) | Extreme Low-Bit Inference in Reasoning Models: Failure Modes and Targeted Recovery | Alimaskina et al. | 2026 | 2-bit Qwen3: longer traces, repetitive loops, budget exhaustion, unclosed reasoning; "loop rescue" detects repetition and commits to an earlier answer or falls back to FP16 (MATH-500 17.2 to 74.2 on Qwen3-8B). | a,b | Antiloop | abs+ |
| [2608.06564](https://arxiv.org/abs/2608.06564) | Which Decisions Low-Bit Quantization Breaks, and How to Predict Them | Wu et al. | 2026 | 16 models at 4, 3 and 2 bits: "whether to call a tool is often more sensitive than which tool to call: on 400 BFCL tasks, three of five models lose more completed calls than correct tool selections at 3-bit round-to-nearest"; GPTQ and GGUF flip far fewer such decisions than plain rounding. Low-bit builds drop calls; 2-4 bit rounding studies, no intervention. Preprint, under review. | b | Tools | abs+ |
| [2606.13233](https://arxiv.org/abs/2606.13233) | ReSET: Accurate Latency-Critical NVFP4 Reasoning via Step-Aware Temperature Scaling | Lee et al. | 2026 | NVFP4 raises incorrect sampling at low-entropy symbolic tokens and over-concentration at uncertain steps; step-level temperature scaling (+~2 points) and a small-M NVFP4 decode kernel. | a,b,d | Math | abs+ |
| [2606.15682](https://arxiv.org/abs/2606.15682); ICML 2026 | ReQAT: Achieving Full-Precision Reasoning Accuracy with 4-bit Floating-Point Quantization-Aware Training | Lee et al. | 2026 | Large PTQ drops on distilled reasoning models with NVFP4/MXFP4; QAT closes the gap. | c | - | meta |
| [2505.18610](https://arxiv.org/abs/2505.18610); ICLR 2026 | PM-KVQ: Progressive Mixed-precision KV Cache Quantization for Long-CoT LLMs | Liu et al. | 2025 | Quantization error accumulates over long CoT; mixed-precision KV schedule. | b | - | meta |
| [2606.03458](https://arxiv.org/abs/2606.03458) | KVarN: Variance-Normalized KV-Cache Quantization Mitigates Error Accumulation in Reasoning Tasks | Muller et al. | 2026 | KV quantization error accumulation in long decoding. | b | - | meta |
| [2511.18643](https://arxiv.org/abs/2511.18643) | Kitty: Accurate and Efficient 2-bit KV Cache Quantization with Dynamic Channel-wise Precision Boost | Xia et al. | 2025 | 4-bit KV near lossless, 2-bit breaks. | b | - | meta |
| [2611.09825](https://arxiv.org/abs/2611.09825) | BitDecoding-FP4: Native FP4 KV Cache Decoding via Algorithm-System Co-Design | Du et al. | 2026 | Native NVFP4 KV loses up to 8.5 points on long-context benchmarks. | b | - | meta |
| [2509.25149](https://arxiv.org/abs/2509.25149) | Pretraining Large Language Models with NVFP4 | NVIDIA et al. | 2025 | NVFP4 format (16-element blocks with FP8 scale) and a training recipe. | b | - | meta |
| [2505.14669](https://arxiv.org/abs/2505.14669) | Quartet: Native FP4 Training Can Be Optimal for Large Language Models | Castro et al. | 2025 | FP4 training recipe on Blackwell. | b | - | meta |
| [2509.23202](https://arxiv.org/abs/2509.23202) | Bridging the Gap Between Promise and Performance for Microscaling FP4 Quantization | Egiazarian et al. | 2025 | Studies MXFP4/NVFP4 PTQ accuracy; proposes better rotation/rounding. | b,c | - | meta |
| [2512.02010](https://arxiv.org/abs/2512.02010) | Four Over Six: More Accurate NVFP4 Quantization with Adaptive Block Scaling | Cook et al. | 2025 | Adaptive block scaling improves NVFP4 PTQ accuracy. | c | - | meta |
| [2611.32873](https://arxiv.org/abs/2611.32873) | MXFP4 for LLM Inference: Complementary Post-Training Quantization Techniques and Their Interactions | Frumkin et al. | 2026 | Composability of PTQ settings (rotation, PTQ algorithm, scale selection) across six LLMs and MXFP6 / MXFP4 / NVFP4: effective recipes are format dependent. | b | - | abs+ |

### R17. Verifiers, search and solvers at inference time (system level)

Verifiers and search at inference time, and symbolic solvers next to the model. These are learned or model-judged checks, where MIP uses exact ones.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2305.00633](https://arxiv.org/abs/2305.00633); NeurIPS 2023 | Self-Evaluation Guided Beam Search for Reasoning | Xie et al. | 2023 | Step-level self-evaluation guides stochastic beam search. | c,d | - | abs |
| [2305.10601](https://arxiv.org/abs/2305.10601); NeurIPS 2023 | Tree of Thoughts: Deliberate Problem Solving with Large Language Models | Yao et al. | 2023 | Explores multiple reasoning paths, self-evaluates, backtracks. | b,d | - | abs |
| [2301.13379](https://arxiv.org/abs/2301.13379) | Faithful Chain-of-Thought Reasoning | Lyu et al. | 2023 | Translate to symbolic form then a deterministic solver. | b | - | meta |
| [2305.12295](https://arxiv.org/abs/2305.12295); EMNLP Findings 2023 | Logic-LM: Empowering Large Language Models with Symbolic Solvers for Faithful Logical Reasoning | Pan et al. | 2023 | LLM formalises, a symbolic solver reasons, self-refinement from solver errors. | b | - | meta |
| [2305.20050](https://arxiv.org/abs/2305.20050) | Let's Verify Step by Step | Lightman et al. | 2023 | Process supervision (PRM800K) beats outcome supervision for a verifier. | c | - | meta |
| [2312.08935](https://arxiv.org/abs/2312.08935) | Math-Shepherd: Verify and Reinforce LLMs Step-by-step without Human Annotations | Wang et al. | 2023 | Automatic process labels, PRM used for verification and RL. | c,d | - | meta |
| [2408.03314](https://arxiv.org/abs/2408.03314) | Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters | Snell et al. | 2024 | PRM-guided search and sequential revision as test-time compute; compute-optimal allocation. | d | - | meta |
| [2305.14992](https://arxiv.org/abs/2305.14992); EMNLP 2023 | Reasoning with Language Model is Planning with World Model (RAP) | Hao et al. | 2023 | MCTS with the LM as world model and reward. | c | - | meta |
| [2501.19324](https://arxiv.org/abs/2501.19324) | Reward-Guided Speculative Decoding for Efficient LLM Reasoning | Liao et al. | 2025 | A PRM decides per step whether to accept the draft model's step or call the large model. | b,d | - | meta |
| [2504.16828](https://arxiv.org/abs/2504.16828) | Process Reward Models That Think (ThinkPRM) | Khalifa et al. | 2025 | Generative verifier that writes a CoT per step; used for best-of-N and reward-guided search. | c,d | - | meta |
| [2410.08146](https://arxiv.org/abs/2410.08146) | Rewarding Progress: Scaling Automated Process Verifiers for LLM Reasoning | Setlur et al. | 2024 | Progress-based process rewards for search/RL. | c | - | meta |
| [2410.09671](https://arxiv.org/abs/2410.09671) | OpenR: An Open Source Framework for Advanced Reasoning with Large Language Models | Wang et al. | 2024 | Framework integrating PRM into decoding for guided search. | b | - | meta |
| [2510.08049](https://arxiv.org/abs/2510.08049) | A Survey of Process Reward Models: From Outcome Signals to Process Supervisions for Large Language Models | Zheng et al. | 2025 | Survey of PRMs and their test-time use. | bg | - | meta |
| [2009.06367](https://arxiv.org/abs/2009.06367) | GeDi: Generative Discriminator Guided Sequence Generation | Krause et al. | 2020 | Small class-conditional LM reweights the main model's next-token distribution. | a | - | meta |
| [2010.12884](https://arxiv.org/abs/2010.12884); NAACL 2021 | NeuroLogic Decoding: (Un)supervised Neural Text Generation with Predicate Logic Constraints | Lu et al. | 2020 | Lexical constraints as logic predicates in beam search. | a | - | meta |
| [link](https://aclanthology.org/2026.findings-emnlp.2313/); Findings of EMNLP 2026, pp. 49649-49665; no arXiv id found | SAGE: Satisfiability Guided Decoding for Mathematical Reasoning | Hossain et al. | 2026 | Training-free decoding that conditions each new mathematical claim on the symbolic state of the earlier steps: candidate continuations are parsed into formal claims at math-span boundaries and kept by satisfiability (resampling); MATH-500 up to +6.3% and +3.1% on average over four models (LLaMA, DeepSeek, Qwen). | a,d | IV-M6, IV-M12, PB-01; Math | abs+ |
| [2605.24613](https://arxiv.org/abs/2605.24613) | Guarded Repair for Harm-Aware Post-hoc Replacement of LLM Mathematical Reasoning | Xia | 2026 | Post-hoc repair risks breaking a correct trace; a replacement is accepted only where deterministic verification guards support it. The same principle as MIP's exact-check-only rule and its right-to-wrong gate, applied after the fact. | b,c | PB-23 | abs |
| [2609.21492](https://arxiv.org/abs/2609.21492) | LogicTrack: Auditing Reasoning Trajectories of Large Language Models with Formal Logic Solvers | Hu et al. | 2026 | Each step auto-formalised and checked with theorem provers; a solver-based reward guides a backtracking tree search at inference time. | c,d | - | abs |
| [2510.25975](https://arxiv.org/abs/2510.25975); EACL 2026 Findings | SymCode: A Neurosymbolic Approach to Mathematical Reasoning via Verifiable Code Generation | Bagheri Nezhad et al. | 2025 | Whole-program SymPy generation as the reasoning, checked by execution; not inside the decode loop. | c | Math | abs |
| [2511.04662](https://arxiv.org/abs/2511.04662) | VeriCoT: Neuro-symbolic Chain-of-Thought Validation via Logical Consistency Checks | Feng et al. | 2025 | Validates a finished CoT in first-order logic, after the fact. | c | - | abs |
| [2506.04592](https://arxiv.org/abs/2506.04592); ACL 2025 | Safe: Enhancing Mathematical Reasoning in Large Language Models via Retrospective Step-aware Formal Verification | Liu et al. | 2025 | Each reasoning step's claim stated in Lean 4 with a formal proof to find hallucinations, retrospectively. | c | - | abs+ |
| [2508.03500](https://arxiv.org/abs/2508.03500) | Error Detection and Correction for Interpretable Mathematics in Large Language Models (EDCIM) | Yang et al. | 2025 | LLMs generate a system of equations for a problem, then a symbolic error-detection step finds and corrects errors. | c | - | abs+ |
| [2402.01817](https://arxiv.org/abs/2402.01817); ICML 2024 (PMLR 235) | LLMs Can't Plan, But Can Help Planning in LLM-Modulo Frameworks | Kambhampati et al. | 2024 | Position paper: the LLM proposes and sound external verifiers check, in a tight two-way loop. The best-known framing of an LLM as one component beside exact verifiers; MIP moves that loop inside one decode. | b | - | abs |
| [2504.13139](https://arxiv.org/abs/2504.13139); ICLR 2025 oral | Syntactic and Semantic Control of Large Language Models via Sequential Monte Carlo | Loula et al. | 2025 | SMC architecture for syntactic/semantic constraints at inference; small models can beat larger ones. | a,d | - | meta |

### R18. Activation and hidden-state steering (contrast only)

Steering through activations or attention. MIP cut every read or write of hidden state (AGENTS.md, rule 4c; PB-22), so these rows are the route not taken.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2306.03341](https://arxiv.org/abs/2306.03341); NeurIPS 2023 spotlight | Inference-Time Intervention: Eliciting Truthful Answers from a Language Model | Li et al. | 2023 | Shifts activations along truthful directions in a few attention heads; Alpaca TruthfulQA 32.5% to 65.1%. | c | - | abs |
| [2308.10248](https://arxiv.org/abs/2308.10248) | Steering Language Models With Activation Engineering (ActAdd) | Turner et al. | 2023 | Steering vector from one pair of contrasting prompts added to activations. | c | - | abs |
| [2310.01405](https://arxiv.org/abs/2310.01405) | Representation Engineering: A Top-Down Approach to AI Transparency | Zou et al. | 2023 | Population-level representation reading and control of honesty, harmlessness. | c | - | abs |
| [2312.06681](https://arxiv.org/abs/2312.06681) | Steering Llama 2 via Contrastive Activation Addition | Panickssery et al. | 2023 | Adds vectors derived from contrasting examples at inference. | c | - | abs |
| [2501.17148](https://arxiv.org/abs/2501.17148) | AxBench: Steering LLMs? Even Simple Baselines Outperform Sparse Autoencoders | Wu et al. | 2025 | Benchmark: prompting is the strongest steering method, then finetuning; SAE steering is not competitive. | c | IV-M14 | abs |
| [2504.07986](https://arxiv.org/abs/2504.07986) | SEAL: Steerable Reasoning Calibration of Large Language Models for Free | Chen et al. | 2025 | Steering vector from latent space trims redundant reasoning steps. | c | - | abs |
| [2511.14776](https://arxiv.org/abs/2511.14776) | COMPASS: Context-Modulated PID Attention Steering System for Hallucination Mitigation | Sahay et al. | 2025 | A PID controller adds a pre-softmax bias on selected attention heads so attention shifts toward the prompt context; a risk gate (an XGBoost classifier trained on attention features) decides when; the LLM is not retrained. Contextual hallucination -2.8 to -5.8 points absolute (HotpotQA, XSum, HaluEval, RAGTruth; LLaMA-2 7B/13B). | c | - | abs+ |
| [2602.01897](https://arxiv.org/abs/2602.01897) | Internal Flow Signatures for Self-Checking and Refinement in LLMs | Jeong et al. | 2026 | Tracks activations across depth to detect unfaithful answers; lightweight validator pinpoints the layer, targeted correction. | c | - | abs |
| [2406.06576](https://arxiv.org/abs/2406.06576) | OccamLLM: Fast and Exact Language Model Arithmetic in a Single Step | Dugan et al. | 2024 | Hidden states drive a symbolic arithmetic model, giving exact arithmetic in one step with the LLM frozen. Exact arithmetic with no weight change, through the hidden state. | c | IV-M1, PB-22 | abs |
| [2606.03645](https://arxiv.org/abs/2606.03645); ICML 2026 | The Shape of Addition: Geometric Structures of Arithmetic in Large Language Models | Wen et al. | 2026 | The residual geometry of addition, and a consistency check that detects and corrects arithmetic failures during inference from the hidden state. | c | PB-22 | abs |
| [2601.22484](https://arxiv.org/abs/2601.22484) | Mitigating Cognitive Inertia in Large Reasoning Models via Latent Spike Steering (STARS) | Lee et al. | 2026 | Training-free: hidden-state spikes trigger injected "state-aware language cues" that break loops or validate shifts. Text insertion to break loops, triggered from the hidden state. | c | IV-A1, PB-22 | abs |
| [2611.17958](https://arxiv.org/abs/2611.17958) | Reasoning Models Confabulate to Defend Injected Beliefs About Their Own Requests | Ou | 2026 | Beliefs injected by an activation edit; reasoning models confabulate to defend them. | c,b | PB-01 | abs |
| [2604.05655](https://arxiv.org/abs/2604.05655); ACL 2026 Main | LLM Reasoning as Trajectories: Step-Specific Representation Geometry and Correctness Signals | Sun et al. | 2026 | Step-specific geometry of reasoning in the hidden state gives correctness signals; hidden-state steering. | c | PB-22 | abs |

### R19. Runtime control layers and programmable decoding (all modules; paper 1)

Systems that put a control layer between the model and its decoding, and the taxonomies that name what such a layer does. The hook
set MIP uses (tokens in; force, ban or bias out; a continuation from a cut point) is already a known interface here, so MIP's claim is
the study and the catalog, not the hooks (see "Where MIP stands").

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2603.27905](https://arxiv.org/abs/2603.27905) | ATLAS-RTC: Closing the Loop on LLM Agent Output with Token-Level Runtime Control | Cruz | 2026 | Watches each decoding step for drift from an output contract and applies biasing, masking and rollback, closed loop; first-attempt success +20 to +37.8 pp on structured generation and tool calls; argues runtime control is "a distinct layer in LLM systems". It acts on output contracts, not on reasoning content. | a,d | IV-M2, IV-Y1, PB-05 | abs+ |
| [2606.21121](https://arxiv.org/abs/2606.21121) | Answer Engineering: Local Trajectory Editing for Protocol-Constrained Decision Making in Large Language Models | Lavrenko et al. | 2026 | A deterministic runtime and authoring layer applies rule-triggered local edits to the visible reasoning trajectory during ordinary generation (replace a span, roll back and probe, append a forced statement; the KV cache rebuilt from the earliest edit), no retraining. Clinical protocol benchmark, Meditron3-8B, deterministic decoding: balanced accuracy 42.0% to 80.7%; trajectory editing on SSNHL 610 improved against 26 degraded (Table 8). In difficult cases "the model repeatedly returns to premature SSNHL commitment despite successive rewrites" (Table 9); where fallback edits were dense, replies showed excessive verbosity and repetition. Its inserted text is impersonal ("Tuning fork findings should be interpreted carefully."). | a,b,d | PB-01, PB-02, IV-M12, CM-01, CM-07 | full |
| [2406.16838](https://arxiv.org/abs/2406.16838) | From Decoding to Meta-Generation: Inference-time Algorithms for Large Language Models | Welleck et al. | 2024 | Survey under one formalism: token-level generation, meta-generation (partial or full sequences, backtracking, external information) and efficient generation. MIP's acts are token-level acts that use external information, with partial-sequence rollback, inside one generation; not meta-generation over many samples. | bg | - | abs+ |
| [2308.03188](https://arxiv.org/abs/2308.03188) | Automatically Correcting Large Language Models: Surveying the landscape of diverse self-correction strategies | Pan et al. | 2023 | Taxonomy of correction by when it happens: training time, generation time, post hoc. MIP's contrast "value at the slot" against "feedback after the error" is generation-time against post-hoc correction in these terms. | bg | PB-01, CM-01 | abs+ |
| [2408.12599](https://arxiv.org/abs/2408.12599) | Controllable Text Generation for Large Language Models: A Survey | Liang et al. | 2024 | Survey of controllable generation by method, including "decoding-time intervention" (there, attribute control); the term needs defining where MIP uses it. | bg | - | abs |
| [2503.24235](https://arxiv.org/abs/2503.24235) | A Survey on Test-Time Scaling in Large Language Models: What, How, Where, and How Well? | Zhang et al. | 2025 | A four-axis taxonomy of test-time scaling. MIP is not test-time scaling in this sense (no extra samples, no extra model call). | bg | - | abs |
| [2504.13828](https://arxiv.org/abs/2504.13828); TMLR | A Survey of Test Time Scaling for Reasoning | Xia et al. | 2025 | Test-time scaling surveyed as parallel sampling, tree search, multi-turn correction and long CoT. | bg | - | abs |
| [2506.04611](https://arxiv.org/abs/2506.04611) | Revisiting Test-Time Scaling: A Survey and a Diversity-Aware Method for Efficient Reasoning | Chung et al. | 2025 | Survey of test-time scaling (sampling, search, trajectory optimisation) and a prefix-tuning method for output diversity. | bg | - | abs+ |
| [2604.08224](https://arxiv.org/abs/2604.08224) | Externalization in LLM Agents: A Unified Review of Memory, Skills, Protocols and Harness Engineering | Zhou et al. | 2026 | Agents built "less by changing model weights than by reorganizing the runtime around them"; agent level, not decode level. | bg | - | abs |
| [2601.23223](https://arxiv.org/abs/2601.23223) | Are you going to finish that? A Practical Study of the Partial Token Problem | Xu et al. | 2026 | Prompts that end mid-token distort next-token predictions; evaluates inference-time mitigations and exact solutions. Bears on forcing a value's tokens at a slot and on continuing from a cut point. | b | IV-M2, PB-13, CM-13 | abs |
| [2412.03719](https://arxiv.org/abs/2412.03719); ICML 2025 | From Language Models over Tokens to Language Models over Characters | Vieira et al. | 2024 | Converts a token-level model into a character-level one; the prompt boundary problem. | b | IV-M2, PB-13 | abs |
| [2607.22837](https://arxiv.org/abs/2607.22837) | Frustratingly Simple Black-Box Adaptation of Language Models via Logit Bias | Cohen et al. | 2026 | One learned, context-independent logit-bias vector added at every decoding step, with no weight change or gradients. | c | PB-05 | abs+ |
| [2605.14746](https://arxiv.org/abs/2605.14746) | Selective Safety Steering via Value-Filtered Decoding | Einbinder et al. | 2026 | Argues that decoding-time steering methods "often intervene unnecessarily"; filters tokens by a value-based safety criterion with an explicit bound on the probability of false interventions. In line with MIP's gate of no right answer turned wrong. | b,c | PB-30 | abs+ |

Software and informal sources, read but not papers and not counted: **AICI** (Microsoft Research,
[README](https://github.com/microsoft/aici), read 2026-12-06): controllers that "incorporate custom logic during the token-by-token
decoding", integrated with llama.cpp, HuggingFace Transformers and rLLM, aiming at "abstracting away implementation details of the
underlying LLM inference and serving engine"; its low-level interface lists "constraining decoding to a set of tokens",
"backtracking KV-cache to a previous state", "fast-forwarding several tokens at a time (if they are known)" and "forking generation
into multiple branches" (no logit bias is listed); the README calls itself a prototype and names **llguidance** "an actively
maintained evolution and specialization of AICI, recommended if all you want is constrained decoding". **Thought Editing** (a blog
post on LessWrong, 2026-02-03, no paper): edits a CoT mid-generation by substitution, random insertion or on-policy resampling across
five safety settings; cite only as informal.

### R20. Text inserted into the reasoning: voice, detection, reversion (PB-01, PB-02; paper 1)

What models do with text that was put into their reasoning: whether they take it up, detect it, revert from it or doubt it, and
whether its voice matters. This is the evidence base for PB-01, PB-02 and the rule of voice. Note where the text goes: several of these
insert it on the input side or in an assistant turn, not into decoded thinking tokens.

| ID / venue | Title | Authors | Year | Gist | Rel. | MIP entries | Read |
|---|---|---|---|---|---|---|---|
| [2611.08811](https://arxiv.org/abs/2611.08811) | I Think, Therefore I Attack: Evaluating Thought Injection Attacks on Reasoning Agents | Illendula et al. | 2026 | Untrusted text resembling the model's own deliberation fed back to it, on large production open-weight models; the effects of thinking tags and payload style are properties of the target model. Indirect injections styled as the target's own reasoning reached up to 50% attack success; "the same malicious objective in standard prompt injection user voice never succeeds". Input-side injection, measured by compliance. | b | PB-02, CM-04 | abs+ |
| [2606.12747](https://arxiv.org/abs/2606.12747) | Prefill Awareness in Large Language Models | Wang et al. | 2026 | Frontier models sometimes detect tampered assistant-side context, and "often revert towards baseline behavior without explicitly reporting that the prefill was foreign"; stylistic mismatch mainly drives flagging a prefill as foreign, preference mismatch mainly drives reverting. | b | PB-01, PB-02 | abs+ |
| [2602.07470](https://arxiv.org/abs/2602.07470); ICLR 2026 | Are Reasoning LLMs Robust to Interventions on Their Chain-of-Thought? | von Recum et al. | 2026 | Seven interventions (benign, neutral, adversarial) on the model's own CoT at fixed points: models mostly recover, better with size, worse for early interventions; "robustness is not style-invariant": paraphrasing suppresses doubt and lowers accuracy, other interventions trigger doubt, which supports recovery; neutral and adversarial noise can inflate CoT length by more than 200%. There doubt is the recovery from bad text; MIP inserts correct values, where doubt is a cost (PB-02). | b | PB-02, IV-M14 | abs+ |
| [2603.20620](https://arxiv.org/abs/2603.20620) | Reasoning Traces Shape Outputs but Models Won't Say So | Hao et al. | 2026 | "Thought Injection": synthetic reasoning snippets injected into `<think>`; across 45,000 samples from three LRMs, injected hints reliably change outputs, and models do not disclose the influence (over 90% non-disclosure for extreme hints). | b | IV-M14 | abs+ |
| [2503.19326](https://arxiv.org/abs/2503.19326) | Process or Result? Manipulated Ending Tokens Can Mislead Reasoning LLMs to Ignore the Correct Reasoning Steps | Cui et al. | 2025 | "Compromising Thought": given reasoning tokens with a tampered calculation result, models adopt the wrong result and ignore their own correct steps; local ending-token edits matter more than structural ones. The tampered reasoning is given in the prompt ("Below is your previous thought."), not decoded; models: DeepSeek-R1, o3-mini, o1, Kimi k1.5, Doubao. | b | PB-01 | full |
| [2603.16331](https://arxiv.org/abs/2603.16331) | Decoding the Critique Mechanism in Large Reasoning Models | Phan et al. | 2026 | Arithmetic mistakes inserted into intermediate steps propagate through the CoT with no verbalised correction, yet the model often still reaches the right final answer ("hidden critique ability"); a steering vector strengthens it. | b | PB-01 | abs+ |
| [2506.15894](https://arxiv.org/abs/2506.15894) | Language Models can perform Single-Utterance Self-Correction of Perturbed Reasoning | Silver et al. | 2025 | Synthetic perturbations placed in a model's own CoT are often corrected within the same utterance, across open-weight models and datasets. | b | PB-01 | abs+ |
| [2510.11713](https://arxiv.org/abs/2510.11713); ICML 2026 | Are Large Reasoning Models Interruptible? | Wu et al. | 2025 | Interrupting LRMs or updating their context mid-reasoning: accuracy drops by up to 60% when the update comes late; failure modes "reasoning leakage" (reasoning folded into the answer), "panic" and "self-doubt". | b | IV-A1, IV-M15, PB-02 | abs+ |
| [2506.10979](https://arxiv.org/abs/2506.10979); Findings of EMNLP 2025 | How Well Can Reasoning Models Identify and Recover from Unhelpful Thoughts? | Yang et al. | 2025 | Four kinds of unhelpful thoughts injected into the thinking: models identify most but recover poorly; larger models recover less well from short irrelevant thoughts. | b | PB-01 | abs |
| [2510.27484](https://arxiv.org/abs/2510.27484) | Thought Branches: Interpreting LLM Reasoning Requires Resampling | Macar et al. | 2025 | Off-policy edits to the CoT "yield small and unstable effects compared to resampling"; critical planning statements resist removal and removed content tends to reappear. | b | PB-02, CM-04 | abs |
| [2606.22085](https://arxiv.org/abs/2606.22085) | Can Reasoning Models Detect Changes to their Chains of Thought? | Napa et al. | 2026 | Reasoning models detect edits to their CoT only modestly, struggle to say how it was changed, and detect changes to their own CoTs about as well as to other models'. A voice effect therefore cannot act through explicit detection. | b | PB-02 | abs+ |
| [2603.04582](https://arxiv.org/abs/2603.04582) | Self-Attribution Bias: When AI Monitors Go Easy on Themselves | Khullar et al. | 2026 | Models judge an action as more correct or less risky when it is framed as their own than when attributed elsewhere; monitoring, not reasoning traces. | b | PB-02 | abs |
| [2510.10013](https://arxiv.org/abs/2510.10013) | Path Drift in Large Reasoning Models: How First-Person Commitments Override Safety | Huang et al. | 2025 | Long-CoT trajectories drift from aligned paths; one of three triggers is first-person commitments. First-person text in the thinking has outsized pull, here as a harm. | b | PB-02, CM-04 | abs |
| [2510.12063](https://arxiv.org/abs/2510.12063) | ThinkPilot: Steering Reasoning Models via Automated Think-prefixes Optimization | Li et al. | 2025 | Training-free: think-prefixes (in instruction form) are evolved to steer reasoning, with accuracy, length and safety gains. A prefix in the thinking that helps. | a,d | IV-M16, IV-M14 | abs |
| [2601.00514](https://arxiv.org/abs/2601.00514) | The Illusion of Insight in Reasoning Models | d'Aliberti et al. | 2026 | Intrinsic mid-trace shifts are rare and seldom help; extrinsic shifts triggered artificially under high entropy reliably improve accuracy. | a | IV-S1 | abs |
| [2510.00938](https://arxiv.org/abs/2510.00938) | Large Reasoning Models Learn Better Alignment from Flawed Thinking (RECAP) | Peng et al. | 2025 | Models are easily biased when a flawed premise is injected into their thought process; RL on counter-aligned prefills fixes it (training-based). | b,c | PB-01 | abs |
| [2505.16170](https://arxiv.org/abs/2505.16170); CoLM 2026 | When Do LLMs Admit Their Mistakes? Understanding The Role Of Model Belief In Retraction | Yang et al. | 2025 | Models rarely retract wrong answers; they retract when they "believe" the answer is wrong, belief read by a probe. A mechanism behind PB-01. | b | PB-01 | abs |
| [2606.25013](https://arxiv.org/abs/2606.25013) | Do Thinking Tokens Help with Safety? | Ri et al. | 2026 | Refusal or compliance is predictable before any thinking and rarely changes after about the first 20% of it; inference-time safety interventions mostly push toward over-refusal. Bears on when an act must come. | b | CM-01 | abs |
| [2601.23163](https://arxiv.org/abs/2601.23163); NeurIPS'26 E&D | Probing the Trajectories of Reasoning Traces in Large Language Models | Ballon et al. | 2026 | Truncates reasoning traces and re-injects them (Qwen3 4B, 8B, 14B and others) to measure how the answer distribution changes; a continuation-from-a-cut-point protocol used as a measurement tool. | d | PB-17 | abs |
| [2305.04388](https://arxiv.org/abs/2305.04388); NeurIPS 2023 | Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting | Turpin et al. | 2023 | Biasing features added to the prompt toward a wrong answer: models rationalise it in their CoT, and accuracy drops "by as much as 36% on a suite of 13 tasks from BIG-Bench Hard". A cue in the input steers the reasoning without being named; prompt side, non-reasoning models. | b | IV-M14, PB-02 | abs+ |
| [2505.05410](https://arxiv.org/abs/2505.05410) | Reasoning Models Don't Always Say What They Think | Chen et al. | 2025 | Six kinds of hint in the prompt: reasoning models use them but "the reveal rate is often below 20%". Hints act on reasoning models silently; prompt side, measures disclosure, not accuracy or re-checks. | b | IV-M14 | abs+ |
| [2310.11324](https://arxiv.org/abs/2310.11324); ICLR 2024 | Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design or: How I learned to start worrying about prompt formatting | Sclar et al. | 2023 | Formatting changes alone move few-shot accuracy by "up to 76 accuracy points when evaluated using LLaMA-2-13B", and the sensitivity stays with size, shots and instruction tuning. Prompt formatting, not content in the thinking. | b | IV-M14 | abs+ |

## Not yet verified, do not cite

Nothing below is in the tables, and nothing below may be cited or quoted until its page has been read. Each item says what is
missing.

### Works not verified (13)

| Work | Where it was seen | What is missing |
|---|---|---|
| "Agents Trust Tools Too Much: Measuring Reliance on Unreliable Tools" | A NeurIPS 2026 page (neurips.cc/virtual/2026/169121), in search results | Not opened. It may be the same work as 2609.05587, which is in the tables. |
| "When Agents Trust the Wrong Tool Output: Acceptance Across Corruption Types and a URL-Host Ablation" | NeurIPS 2026 pages (neurips.cc/virtual/2026/169051 and /166680), in search results | Not opened |
| "Exploring Tool-Use Awareness with LLM Agents" | A NeurIPS 2026 page (neurips.cc/virtual/2026/175740), in search results | Not opened |
| arXiv 2602.08082 | Cited by another paper for tool-use hallucination detection from attention features ("98.2% recall for a single feature") | The id resolves to "Spectral Guardrails for Agents in the Wild: Detecting Tool Use Hallucinations via Attention Topology" (Noël et al., 2026); the abstract and the figure are not read |
| A 2026 Findings of ACL paper on retrieval and SimpleQA | aclanthology 2026.findings-acl.849, in a search result | Title and authors not fetched |
| GROVE | CEUR-WS Vol-4348, paper 45, in a search snippet | Not opened |
| Factum Graph Enhancer | CEUR-WS Vol-3828, paper 18, in a search snippet | Not opened |
| arXiv 2602.10748, a fact-checking benchmark for knowledge graphs | A search snippet | The id resolves to "Benchmarking Large Language Models for Knowledge Graph Validation" (Shami et al., 2026); the abstract is not read |
| HALT-CoT, an entropy-threshold early stop | Cited in REFRAIN's related work (2510.10103) | No id found |
| "Wait, Do We Need to Wait? Revisiting Budget Forcing for Sequential Test-Time Scaling" | An ICLR 2026 poster, in a search result | No arXiv id confirmed |
| "Chain-of-Thought Injection as an Inference-Time Safety Intervention" (Smith et al.) | The iclr.cc virtual page, a poster at an ICLR 2026 workshop on logical reasoning; the fifth search | The OpenReview forum was blocked and no arXiv id was found. As paraphrased from that page, injections the model finds less surprising tend to work better, and earlier positions work better: the nearest surprisal-of-injection result to PB-02, so worth verifying first |
| "Detecting and Correcting Reasoning Failures: A Controlled Negative Result for a Residual-Stream Monitor" | A NeurIPS 2026 virtual page (neurips.cc/virtual/2026/168538); the fifth search | No arXiv or OpenReview page found. As seen there: two 7B models, arithmetic, a rollback-and-recheck at the monitor's point no better than at a random point; a precedent for a random-position control |
| Ji et al., a test-time compute survey in Computational Linguistics 2026 | aclanthology 2026.cl-3.10, in a search result | Not opened |

Practitioner material seen in search results is not a paper and is not cited: a reported tool-selection drop from 95% to 71% with
42,000 tokens of MCP tools, loop-detection defaults in an agent framework, and loop-guard modules in open-source agents.

### Details of listed papers that are not confirmed

The papers are in the tables; these particular claims are not, and may not be quoted.

- 2305.13534: the ICML poster's figures (GPT-3.5 67%, GPT-4 87%, LLaMA2-70B-chat 94%) come from a search summary. The arXiv abstract
  gives ChatGPT 67% and GPT-4 87%; quote those with the model names and "arXiv version".
- 2505.13143: "resists erroneous guidance in only 10.66% of cases" came from a search summary, not the abstract.
- 2603.03305: "up to +24 points" came from a search summary; the abstract says only that the method substantially improves.
- 2606.00206: a count of 50 overthinking markers; the abstract says "a curated set".
- 2603.05344: a guard that hashes each (tool, arguments) pair in a sliding window to detect stuck repeats. The abstract does not
  mention it, and only the full text can confirm it.
- 2611.32873: a finding about Qwen3-4B on non-reasoning benchmarks, from a search snippet.
- LongTailQA (LREC 2026): 8-30% of questions in long-tail benchmarks with non-unique names, and a gain of up to 24.7%, from search
  snippets.
- 2510.07238: a drift of 24-64% in gold labels across five benchmarks, from a search snippet.
- Venues seen only in search results: DSVD (2503.03149) at EMNLP 2025; ATTC (2604.08281) and "From Proof to Program" (2511.10899) at
  ACL 2026 (Findings).
- Venues from Semantic Scholar's metadata that looked wrong and were dropped: CRAG (2401.15884) "Findings of IJCNLP-AACL 2026",
  Rowen (2402.10612) "SIGIR-AP 2024", LM-Polygraph (2311.07383) "EMNLP 2023 demo", "Generating with Confidence" (2305.19187) "TMLR".
  Every other venue marked "(S2, unconfirmed)" in the tables is a lead, not a confirmed venue.
- The results of three 2026 retrieval-in-reasoning papers (2604.26649, 2601.03908, 2601.06551): their metadata is verified, but the
  results were not read.
- Rows at read level `meta`: their gists were not checked against the abstract. Quote a number from them only after reading.
- From the fifth search, not on the arXiv records: 2606.22085 at EMNLP 2026 (Main), pp. 35784-35801, with the first author given as
  "Napa Ugandhar"; 2603.20620 at ACL 2026 (Long), pp. 42852-42878; 2505.24863 at EMNLP 2025, pp. 11329-11354; 2406.16838 in TMLR.
- 2604.05655: "26 of 90 flagged errors fixed, 14 correct broken" came from a search snippet and is not in its abstract.
- The SIGPLAN blog post "AI models need a virtual machine" (2025-08-29, on AICI and llguidance) returned an empty page.
