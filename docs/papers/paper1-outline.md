# Paper 1 outline: intervening in a reasoning model's token stream, what worked and what did not

[ภาษาไทย](paper1-outline.th.md)

Status: outline, 2026-12-06. Nothing here is a result that is not already in the catalog; every MIP number below carries its record
status (found with its path, catalog only, or record not found), its build label, its distinct questions where the source gives them,
and its evidence strength. The literature is [references.md](../knowledge/references.md) (sections R19 and R20 hold the closest work). The open work, its gates
and its order are in the [paper 1 plan](../plans/2026-12-06-paper1-plan.md).

## Scope, in the developer's words

- "paper แรกเราจะเอาแค่การแทรกแซง token พร้อมข้อที่ได้ผลและข้อที่ไม่ได้ผลที่เราสะสมไว้ ส่วน MIP Math กับ MIP Antiloop เอาไว้แสดงเฉยๆว่าการแทรกแซงนี้ทำอะไรได้บ้าง"
  (translated: paper 1 covers only the token intervention, with what worked and what did not that we accumulated; MIP-Math and
  MIP-Antiloop only show what the intervention can do).
- "มันคือ paper แรกก่อนจะนำ Module อื่นๆออกไปเป็น paper ถัดๆไปเช่น MIP Search + DKS" (translated: it is the first paper, before other
  modules go out as later papers, e.g. MIP-Search + DKS).
- Cross-model and bf16 scaling is the next phase, on the LANTA supercomputer (access pending): future work, not a blocker.
- On the outside-voice evidence: "งานที่จะ breakthrough ได้นั้นต้องมีหลักฐานมาหักล้างอยู่แล้ว" (translated: breakthrough work must bring
  evidence that refutes). The recorded failures, with their reasons, are presented as evidence against prior approaches, not as
  weaknesses.

## 1. Claims

The contribution is a **study, a set of design rules and a catalog**, not an interface.

1. **The study.** What token-level acts (force, ban, bias, a cut and a continuation) do when aimed at a reasoning model's thinking,
   with every value steered, step back and write licensed only by an exact check (a loop close is licensed by a loop read), measured with paired, sampled runs, an arm half and a final half split before reading, and a
   fresh set. Demonstrated on MIP-Math and MIP-Antiloop.
2. **The design rules**, each stated with the evidence that led to it:
   - **Voice.** Every token software puts reads as the model's own thinking (first person or plain mathematics); no note, hint,
     instruction or tag. Evidence: notes and sentences on a correct value drew re-checks (row C1 below). What is not yet shown: a
     comparison of the two voices with the same content (row C2 holds two wordings, not one content; owed item O3).
   - **Exact checks only.** Software acts or writes only where its check is exact (true or false, never "unknown"); a wrong value
     software puts stops the mechanism.
   - **Answer classes by who wrote the value:** the model's own; guided by software (software steered or put the value the answer
     states); written by software. Reported as data, never pooled.
   - **The step back goes before the wrong value**, not after it, so no wrong value stands in the context.
   - **The value at its slot rather than feedback after the error.** Acts after the model's own chain is finished were reverted on
     record (PB-01; its counts are in section 3, "PB-01 evidence for C3"); the value steered as the model writes it is the design MIP-Math kept.
3. **The catalog:** 41 kinds of intervention and 36 problems with their causes, the failures kept
   ([interventions](../knowledge/interventions.md), [problems](../knowledge/problems.md)); in paper 1 the entries of MIP-Math,
   MIP-Antiloop and the cross-module lessons, with the other modules' numbers held back (section 4), except the three PB-01 revert counts (section 3, "PB-01 evidence for C3").

**Not claimed as new:** the hook interface (AICI / llguidance, ATLAS-RTC 2603.27905); rollback with a first-person correction line
(2611.13107, interwhen 2602.11202, Answer Engineering 2606.21121); exact checks during decoding as such (2611.13107, SAGE); writing
into the thinking and its effects as such (2503.24370, 2603.20620, 2602.07470).

**Every novelty sentence in the paper says "not found in our search"** (five searches, 2026-12-06; references.md, "What we did not
find anywhere else"). The candidate sentences: an exactly computed value steered into a reasoning model's thinking at its slot, in its
own notation, with no training for it; the step back licensed by an exact check tied to the question, joined to the value at its
slot; a ban after `</think>` of a value proved false; a catalog of decoding-time interventions on the thinking with the negative
results kept; answers classed by who wrote the value.

## 2. Section plan

1. **Introduction.** The LLM as one system in an architecture; a research bottleneck turned into an engineering problem (AGENTS.md,
   "The aim"). Software computes, the model reasons; the intervention happens in the token stream while the model decodes. The
   contribution as in section 1.
2. **Background and related work** (from references.md):
   - runtime control layers and programmable decoding (R19, R3; AICI, ATLAS-RTC, Answer Engineering, LMQL, SGLang, SMC steering);
     placed in the taxonomy of 2406.16838 (token-level acts using external information, with partial-sequence rollback, inside one
     generation; not meta-generation) and 2308.03188 (generation-time against post-hoc correction);
   - exact checks during decoding (2611.13107, interwhen, SAGE, monitor-guided decoding, the GSM8K calculator);
   - text inserted into the reasoning (R20): causal effect, robustness, adoption against reversion, detection, voice;
   - closing the thinking and loops (R13, R14; s1, ThinkBrake, AlphaOne, 2609.03633, MGT-B, loop rescue);
   - bans and constrained decoding (R15; PICARD, XGrammar, CRANE);
   - the hidden-state route not taken (R18).
   **The threats to novelty answered** (each a paragraph): (T1) the hook set is a known interface: agreed; the claim is the study
   and the catalog, and each intervention reduces to the hooks; (T2) exact checks with a first-person correction exist: the
   difference (at the slot against after the error, step back before the wrong value, no extra model call, answer classes) must be
   measured, owed item O2; (T3) writing into the thinking is studied: MIP's inserted content is correct by exact check, and MIP's
   problem names are mapped onto the existing ones (leakage = spurious termination, 2609.03633; self-doubt = re-checks; revert =
   Answer Engineering's repeated return); (T4) the voice effect is known or contradicted: no paper found compares the two voices on
   the same correct content inside the thinking; single model stated as scope; (T5) inserted values are adopted, not reverted: the
   literature is split (2503.19326 against 2603.16331, 2506.15894); PB-01's conditions stated.
3. **Method.** The token channel (tokens in; force, raise, ban, bias out; a continuation from a cut point) and its engine points;
   the readers and checks; the rule of voice and the list of fixed strings with their test; answer classes; the testing line (first
   pass of control, hash split, paired arms on one card, the stop and pass rules, arm half, final half, fresh set); build labels.
4. **The catalog of interventions and problems.** Each entry: the act, where, kind, ruling, best measured result with its build label,
   why it worked or failed, what transfers. Problems with their cases stated without a set's wording.
5. **Demonstrations.** MIP-Math (the value at `=`, the question line, the closing line, the step back) and MIP-Antiloop (the loop
   close by kind, the answer close, the answer rewind): what the intervention can do, with the core table's contrasts.
6. **Discussion.** The core table read as evidence against prior approaches (section 3), each contrast with its strength label;
   what the stack study shows and does not show; transfers across modules (the lessons only).
7. **Limitations and future work.** One model and one build (Qwen3.5-4B NVFP4 W4A8 on llama.cpp; an A100 bf16 arm for part of the
   history); cross-model and bf16 scaling on LANTA (access pending) as the next phase; the owed items not done by submission.

## 3. The core table: published approach against our evidence

Evidence strength: **F** frozen or final measurement (a frozen set, the final half or a fresh set nobody had read); **D** development
rows (rows already read, a fork test at stored points, or a probe on selected rows); **R** replay only (stored text, no new
generation). Record status: **found** (path given), **catalog only** (the catalog page states it and cites an issue; no file in
`results/`), **record not found**. "Numbers held" means the evidence is in a module held for a later paper (section 4); only the lesson
appears.

| # | Published approach | Our evidence | MIP numbers, with build label, distinct q, strength and record status |
|---|---|---|---|
| C1 | Notes, hints and instructions in the thinking report gains: Thinking Intervention (2503.24370), START's hints (2503.04625), ThinkPilot (2510.12063); doubt triggered by an intervention aids recovery (2602.07470) | A note or sentence vouching for a **correct** value draws the check it meant to prevent; the plain value is re-checked at the model's usual rate (PB-02, IV-M14). This compares a note or sentence against the plain value, not one voice against another | Re-check word within 300 characters, against the value plus a new line: ` (exact)` +24 and +22 points (41 -> 65 %, 35 -> 57 %); `This value is exact and final.` +27 and +35 points. **4B bf16 · vLLM · A100**, 42 points from 7 failing items, 3 samples per point (126 per arm), answers not scored, noise band about ±15 points as that comment states. **D.** **Catalog only:** [inject.md](../inject.md#--inline-plain-and-the-exact-note) citing the Strata-xeno#298 comment "Guideline arms at the same points" (read 2026-12-06, numbers agree); no file in `results/`. inject.md's footnote: the note's effect is model-specific (opposite on Gyro-M) |
| C2 | No paper found compares first-person and outside-voice text of the same correct content inside the thinking; nearest: 2611.08811 (own-style payload succeeds, user voice never; input side), 2606.12747 (style mismatch drives flagging) | **The two voices are not separated by our records.** Settle lines stating the same verified value in two wordings, an outside note and a first-person thought that also commits to stop re-checking (so not one content), ended about as many doubt loops, and neither ends a loop alone; a system-line hint against its first-person token-stream twin was not beyond noise, in the hint's favour | Settle probe, 49 round-9 doubt loops (34 q), one seed, rule score: outside-voice settle 7 (6 q), first-person voice 6 (5 q), voice without re-check words 8 (6 q), plain 2 (2 q). **4B NVFP4 W4A8 · llama.cpp · PC layer.** **D.** **Found:** `results/settle-probe-r9/outcomes.json` (recounted 2026-12-06; its reader field holds labels such as "same" and "different", to be read before a reader score is quoted). Session 3 m1: `convsys` (system-line hint) 8 of 10 right, `convention` (first-person steered line) 5 of 14, on control's base with no closer; paired 5 to 1 on 10 pairs (6 q), not beyond noise. **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4.** **D.** Counts **found** in `results/bed4/m1-final.txt`; the pairing **catalog only** ([per-arm bed plan](../plans/2026-11-27-per-arm-bed-plan.md)). Owed: O3 |
| C3 | Feedback after the error: 2611.13107 keeps the wrong step and appends a first-person "Wait, the line above is not correct ..."; interwhen injects "Wait, ..." after a rollback; SAGE rejects and resamples; Answer Engineering rewrites spans by rule and reports the model "repeatedly returns to premature ... commitment despite successive rewrites" | After the model's own chain is finished, a correction or a value is reverted: the model redoes its work (PB-01, IV-M13, IV-A5). MIP-Math kept the value steered at its slot instead. **No head-to-head on the same rows yet** (owed O2). The sandbox's reverts are the strongest evidence on record; their counts are in "PB-01 evidence for C3" below, as a lesson of the intervention (developer's ruling, 2026-12-06) | `--check-hand` (a correction after each hand value): 116 against base 121 on DeepMind 160; 22 values corrected on 17 rows, the model redid the work after each. **4B bf16 · vLLM · L4, thinking off** (inject.md; failures I11 gives only "4B · L4"). **D.** **Catalog only** (inject.md citing mip-research#12); record not found in `results/`. `--loop-value` (the exact value before a close): value right 12 of 20 times, adopted on 0 of 2 division rows. **4B bf16 · vLLM · A100.** **D.** **Catalog only** ([antiloop.md](../antiloop.md), failures P14); record not found. MIP's own feedback-style line, `bx-wp-check` (`--wrong-path` check variant): +2 / -5, stopped on the bed 4 arm half. **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer.** **D.** **Catalog only** ([benchmarks.md](../benchmarks.md), bed 4); `results/bed4/live/w4-pc.json` holds a smaller stage with other counts (+1 / -1 of 24 pairs), so the +2 / -5 record is **not found**. The value at the slot: right value's first token already the model's rank 1 at 277 of 300 puts (92.3 %), 100 q. **4B NVFP4 W4A8 · llama.cpp · RTX 5060 Ti**, round 9 General traces. **R.** **Found:** `results/token-channel/rank_probe.txt` |
| C4 | Closing the thinking on a signal: s1 budget forcing (2501.19393), ThinkBrake (2510.00546), AlphaOne (2505.24863), DEER; an injected `</think>` does not reliably end reasoning (2609.03633); interrupted models leak reasoning into the answer (2510.11713) | Wording does not end a doubt loop; the close does (PB-03, IV-A6). ThinkBrake's margin never fired in doubt loops. A close right after a steered value let the work move into the reply, the failure 2609.03633 names (IV-M15). A close too early boxes an unfinished step (PB-04, L7) | Settle probe as in C2: close 31 (24 q) of 49, settle then close 32 (25 q), plain 2; ThinkBrake arm 0 right. **D.** **Found:** `results/settle-probe-r9/outcomes.json`; "`</think>` never within 1.0 nat in 47 loops" **catalog only** ([settle plan](../plans/2026-11-10-settle-adoption-plan.md)). Loop close on loop rows (24 q x 2): 37 of 48 against 25 for the inline values alone with no closer (not control), +13 / -1, cut answers 23 -> 3. **4B bf16 · vLLM · A100.** **D** (rows selected as loops). **Catalog only** (antiloop.md citing mip-research#19); record not found; ERRATA MR-58 writes the same comparison as 37 vs 24, to be resolved (O5). `--question-close`: 3 right -> wrong of 20 pairs, the work moved into the reply. **4B NVFP4 W4A8 · llama.cpp · PC layer**, 10 rows x 2 seeds, rule score. **D.** **Found:** `results/answer-phase/README.md`. Close too early: 25 answers with the pattern, 3 hurt (round 9). **Catalog only** (failures L7); record not found |
| C5 | Loop rollback and re-decode: MGT-B (2607.20129), one 1.5B 4-bit model, MATH-500 54.73 % -> 56.40 %, 53 fixed and 28 broken (McNemar p = 0.0073), no gain on Omni-MATH; loop rescue at 2 bits (2606.02011) | Close by loop kind, licensed by a loop read; nothing re-decoded but the answer rewind. On sets nobody had read, the stack broke almost nothing; its gain is on answers control left stuck, and the cross-tab does not separate the closers from the steered values (PB-01, CM-00) | `stack` on fresh-1127 (60 q never seen x 2 seeds): 118 / 120 by the rule, 120 / 120 by the reader, against control 108 / 109; +11 / -0 by the reader (p 0.0005), +11 / -1 by the rule (p 0.003). **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** (RTX 4070 SUPER). **F.** **Found:** `results/bed4/live/final-fresh1127-whole-4070.json`. Round 9 frozen set (frozen9, 120 q x 2 seeds), General Style with the closers against control: 215 vs 161 of 240 by the rule (218 before ERRATA MR-51 scored three rounded decimals wrong), 216 vs 161 by the reader, p 9e-13. **4B NVFP4 W4A8 · llama.cpp · PC layer.** **F.** Beside it, PB-15: the DeepMind rows of this round carried the harness's own `as a single number` line, which answers cited while choosing a form (General 7 wrong, control 14). **Catalog only** ([benchmarks.md](../benchmarks.md) citing mip-research#19); record not found in `results/`. Stack study cross-tab, bed 4 (586 pairs, 293 q, rule score): `stack` right where control was not on 80 answers, 79 (65 q) where control ended stuck, 1 (1 q) of the 8 (5 q) finished wrong; `stack` never stuck; 3 right answers (3 q) turned finished wrong; of the 80 wins a closer or step back in 40 (34 q), a needed steer in 64 (56 q), neither in 7 (6 q). **Pooled across arm-half and final stages** (W6-MATH and W4b FPab are arm-half stages), descriptive, not an ablation. **Found:** `results/modules-1205/stack-study-bed4-crosstab.json`. The puts alone lost (197 vs 209 of 240; **4B bf16 · vLLM · A100**, failures I10): **catalog only** (benchmarks.md citing mip-research#19). Owed: O1 |
| C6 | Bans for structure: PICARD (2109.05093), XGrammar (2411.15100), CRANE (2502.09061, the reasoning left free); bans cost accuracy on small models (2605.26128, 2609.23742) | MIP's bans after `</think>` (rulings 14, 15) are this mechanism; the open question is cost on a 4B model. The Syntax ban had no room: every call was written after `</think>`, calls parse and fit. A ban with no exit turns finished-wrong into stuck (PB-24): a lesson, numbers held (sandbox) | SY6 BFCL control first pass: 291 q, 582 answers, every finish a stop; SY7 (12 sets): no room on every set by the rule written before reading (reach under 5 q). **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer.** **D** (first passes, reach counts). **Found:** `results/modules-1202/sy6-bfcl-fp.json`, `results/modules-1205/sy7-fp.json`. The ban with no exit: numbers held |
| C7 | Readers of the model's text: 2611.13107 extracts identities by regex; interwhen forks the model to extract states; SAGE parses claims at math spans | A reader that binds a name to a value misreads natural language (a size, a what-if, a prose word) as the variable's value; its precision is read by hand on a seeded sample fixed before reading, before any count is quoted as reach (PB-36). The lesson transfers to every reader of the thinking | Numbers held (sandbox). Lesson only |
| C8 | Exact checks against model-judged ones: guard models and verifiers that decide "wrong" with a model (CARE, DSVD, Streaming-VR, interwhen's extraction); guarded repair accepts a replacement only under deterministic guards (2605.24613) | Software acts only on an exact check; a wrong value software puts is the one finding that stops a mechanism (PB-23). The check is exact by design, but its reader can misread: the record says so | H3 (1,526 fresh traces of four other models): 0 false of 41,176 puts. **R.** **Catalog only** ([inject.md](../inject.md), "Inline put"). ERRATA MR-40: such counts are "right by the evaluator that put them" until the audit is redone with a second evaluator. MR-39: of `miss1`'s 5,699 steered values 2 are wrong, and 2 of `dev1`'s (a division followed by `x 10^k` read as one scientific number; all four on answers that finished right). Re-read with the fix: of 25,749 recorded puts, 10 change to refused, none to another value. **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer.** **D.** **Found:** [ERRATA](../ERRATA.md) MR-39, MR-40; the stored `results/token-channel/*/gate3.txt` keep their PASS as written |
| C9 | The hidden-state route: OccamLLM (2406.06576), STARS (2601.22484), ROM (2603.22016), LPSR (2604.18567) read or write activations | MIP cut every read or write of hidden state (PB-22): the probes and writes it built did not pass their gates, and a module any engine plugs in cannot assume a head per model | Input heads 0 of 12 exact operand tuples on template-held-out cases (T1); a residual write rewrote right values at up to 59 of 60 control points (T8). **Catalog only** ([failures.md](../failures.md) T1, T8; [learned.md](../learned.md) for T1); results/ records not checked; strength not established |

**The stack study's honest reading (C5).** The gain on record on bed 4 is on answers control left stuck (79 of 80 wins). The events
in those answers do not separate the closers from the steered values: 40 of the 80 hold a closer or step back, 64 a needed steer, 7
neither, and many hold both. That the closers made the gain is what the earlier ablation on another build supports (the puts alone
lost, I10), not what this cross-tab shows. Whether the value at its slot fixes a finished-wrong answer has no evidence either way (8
answers, 5 q). The ablation that would separate them is owed (O1).

### PB-01 evidence for C3 (developer's ruling, 2026-12-06)

The ruling, a dialog answer (as relayed to the agent that wrote this section, in English; the original wording is not in this
record): "The Sandbox revert counts go into paper 1 as PB-01 evidence: a lesson of the intervention, not a Sandbox result. Sandbox
accuracy results stay for the Sandbox paper." So the three counts below are in paper 1 to show what an act after the model's own
chain does. Whether a Sandbox arm passed, its pairs and p values (PY4 (a) to (c), PY4d, PY4e) stay out of paper 1. Every count is a
**D** (a fork test at stored points, or a live run on rows picked on control's misses); none is **F**. Build for all three: **4B NVFP4
W4A8 · llama.cpp+MIP · PC layer**.

| Count | Unit, distinct q | No-act reference in the same measure | Setting | Strength | Record |
|---|---|---|---|---|---|
| PY4d, a return (the false reply cut, the false side put in the thinking) followed by the step back with the box value steered: the next reply held the same false value on **34 of 39** | returns; 15 q (the file reads the steer done on 39 of 39) | **25 of 32** returns (13 q) where no step back was acted on | RTX 4070 SUPER, np 7, 2 seeds a fork, T 0.6; bank of 19 forks (17 q) from PY4a's live chunks; 2026-12-04 | D | **Found:** `results/modules-1201/py4d-fork.json` |
| PY4b V1, the thinking closed on the box value, the reply written next: the reply wrote the pre-steer value in **26 of 26** closed answers, the last thinking line stating the box value in all 26 | answers; 13 q | not recorded in the file (the arm with no act has no close to compare) | RTX 4070 SUPER, frozen run `ef162ce`, 6 in flight, 2 seeds, T 0.6; bank of 24 step-back forks (20 q); 2026-12-03 | D | **Found:** `results/modules-1201/py4b-variants-fork.json` |
| PY4b P1-live, repeated step backs on one answer (up to 14, every steered value the box value): **0 of 9** touched answers right | answers; the number of distinct q among the 9 is not in the record (80 answers = 20 q x 2 seeds x 2 arms) | none of the same measure | RTX 5060 Ti, frozen run `5c8ba36`, 12 in flight, T 0.6; tree labelled PRE-S21 and PRE-S22 (the same wrong value could be stepped back on again with no bound), **descriptive only**; rows picked on PY3 control's misses; 2026-12-03 | D | **Found:** `results/modules-1201/py4b-p1-live.json` (the answer records it reads are in the work folder, not in `results/`) |

**How the three are read.** An act after the model's own chain is finished did not move the value: with the step back and the box
value steered, 34 of 39 returns restated the false value, and the returns with no step back restated it on 25 of 32 (87 % against
78 %, the split made by what the reader found in the thinking, not at random). So paper 1 says "the act did not change what the model
wrote" and does not say "the act made the model go back". V1 and P1-live have no same-measure reference in their files. What the
three do **not** show: that steering at the first wrong value fixes the same chain in the sandbox (not measured, PB-01 "Cause"); the
value at its slot has no live measurement of its own as a fix (PB-01; C5 holds the stack's gain, not the value alone), which is
what owed items O1 and O2 are for. Other revert counts of this kind are in PB-01 (PY4 (a) 23 of 29 step
backs, `py4a-live-02-04.json`; PY4 (b) fork read, 31 of 42 against 32 of 46, `py4b-fork-read.json`); this section does not add them:
the request that relayed the ruling named the three above, and the numbers of these two were not re-read for it. Whether they
belong is for the developer to say.

### The value at its slot against feedback after the error: the developer's hypothesis (2026-12-06), written before any O2 answer

This is the argument C3 is built on, and what O2 ([plan](../plans/2026-12-06-paper1-plan.md)) measures. It is stated here as a
hypothesis, not a result.

1. **Context** (developer: "ใส่ค่าแบบแม่นยำก่อนเขียนนั้นดีกว่าแบบ feedback แน่นอนเพราะธรรมชาติของ Context การที่มีข้อมูลผิดมาทั้งการคิดแล้วโดน feedback ตัว model ขนาดเล็กน่าจะติด loop หรือ overthinking ในสิ่งที่โดน feedback ไป ผมคาดว่างี้นะ แถมกิน context windows เพิ่มซึ่งลดความแม่นยำของ KVCache อีกตาม context ที่ยาวขึ้น").
   Translated: putting the exact value in before it is written is better than feedback, by the nature of context. With wrong
   information through the thinking and then feedback, a small model will likely loop or overthink on what the feedback named.
   Feedback also takes more of the context window, which lowers the KV cache's accuracy as the context grows.
2. **The division of labour** (developer: "ก็มีเขียนอยู่หนิว่า model เป็นคน reasoning ส่วน software รับหน้าที่คำนวน การที่ใส่ค่าที่ถูกตั้งแต่การคิดแรกจะมีโอกาสประคอง llm ให้คิดถูกได้มากกว่าและถ้ามันคิดผิดมันอาจจะรู้ตัวเพราะค่าที่ใส่ไปจะไม่ผิด ที่ผิดคือวิธีคิดดังนั้น model อาจสามารถแก้ไขการคิดแล้วตอบถูกได้ไง นั่นคือเป้าหมายของเราใน math").
   Translated: the model reasons and software computes. Right values from the first thinking have a better chance of holding the
   LLM on a right line. If the method is wrong, the model may notice, because the values put in are not wrong; only the method
   is, so the model may fix its thinking and answer right. That is MIP-Math's goal. This answers the objection that a right
   value does not fix a wrong method: when every value is right, a wrong conclusion can only come from the method, and the
   contradiction is clean enough for the model to see. Feedback leaves wrong values and the wrong method mixed in the context.

**Predictions** (the same five as plan row O2; each counted per arm against the value-at-slot arm, on the same rows):
1. more loops (loop close or stuck) and more re-check words after the act;
2. more tokens from the act to `</think>`, and in all;
3. fewer right answers;
4. the effect larger the longer the context at the act;
5. on answers whose first false line is a method step, the value-at-slot arm more often revises the method and ends right.

A result against a prediction is reported as it falls. The record so far cannot tell (5) either way: control finished wrong and
`stack` right on 1 of 8 answers (5 q) on bed 4 (`results/modules-1205/stack-study-bed4-crosstab.json`). O2's first CPU step looks
for a set with more answers that finish wrong through the method.

Support already in the literature for (1) and (2), cited, not ours:
- Hallucination snowballing (2305.13534) and Answer Engineering (2606.21121): models return to an earlier commitment.
- 2611.13107 reports +6-7 % tokens for its feedback, and it keeps the wrong step in the context.

### Questions a reviewer will ask, and our first answers (2026-12-06)

Each answer names its source. Where a number is quoted, it is checked against its record before it goes into the paper (O5).

| # | Question | First answer | Source / status |
|---|---|---|---|
| Q1 | Why not let the model call a calculator or run code itself (Toolformer, PAL, ToRA)? | The model does not know when it is wrong. It calls a tool where it is unsure, not where it slips, and a call costs a turn and its context. MIP acts at the slot the model writes, with no call. | The knowing-doing gap (2605.14038: 26.5-54.0 % mismatch on arithmetic); our Tools records are held for the Tools paper, so the lesson appears without numbers |
| Q2 | Why not fine-tune or train with RL (ToRA, ReTool, ToRL)? | No training, so any model and any engine can take it. What depends on the model is read from its own files (tokenizer, chat template, thinking marks). A LoRA stays a profile option. | Design rule (`AGENTS.md`, "Deep, and still for every model") |
| Q3 | Isn't putting the right value in the thinking leaking the answer? | Software puts only what its exact check computes, never on "unknown" and never on a notation with two readings. Every answer carries its class (the model's own / guided by software / written by software), so a reader sees which part did what. | Answer classes (`AGENTS.md`); IV entries |
| Q4 | How do you know the software's value is right? | An exact check only, and every steered value is checked again independently. One replay audit found 0 wrong of 41,176. The errata record the cases where an audit found wrong values (MR-39/40), so the claim is not "never wrong". | H3 replay, R (catalog only, O5); `docs/ERRATA.md` MR-39/40 |
| Q5 | Is this prompt engineering or hinting in disguise? | No. The rule of voice forbids hints, and the measured hints cost re-checks: ` (exact)` +22-24 points, a fixed sentence +27-35. | C1, D (records to move into `results/`, O5) |
| Q6 | Does it turn right answers wrong? | Every arm counts right -> wrong, and it is a stop condition. fresh-1127: +11 / -0 by the reader (p 0.0005). Across the bed 4 stages, `stack` turned 3 answers right -> wrong (3 q). | C5, F; `results/modules-1205/stack-study-bed4-crosstab.json` |
| Q7 | Was it tuned to the test set? | Every question is hash-split before anything is read, and read rules are committed before any answer exists. The best config is chosen on the arm half and confirmed on the final half and on a fresh set nobody had read. A rule is built from the case's statement, never the set's wording. | Testing line (`AGENTS.md`, "The direction of testing"; "Fix the case the structure allows") |
| Q8 | One 4-bit 4B model: does it generalise? | The 4-bit model loops and slips more, so it is the hardest test and a normal user's setup. Cross-model and bf16 runs are the next phase (LANTA). | Future work (O6) |
| Q9 | What does it cost in time? | MIP's host work is 0.20-0.25 ms per generated token, against 60-69 ms per token of decoding. A put's pause (218-277 ms) is the engine's stop and resume over HTTP, which an in-engine build removes. | `AGENTS.md`, "Integrating and optimising"; record to check (O5) |
| Q10 | The model can ignore or revert a steered value. Then what? | Recorded as PB-01, with independent support. The steer at the slot is built so that a wrong value never stands in the context. Feedback after the error leaves it there (the O2 hypothesis above). | PB-01 (D); O2 |
| Q11 | Can the model tell the inserted tokens are not its own? | The literature is split: style mismatch is noticed (2606.12747), but edits to the chain of thought are rarely detected (2606.22085). MIP writes in the model's own manner and plain values, and leaves no tag. | R20 in references; O3 measures voice directly |
| Q12 | Why a step back rather than a correction line after the wrong step? | The wrong value is removed from the context before the right one is steered, so the model does not reason over both. 2611.13107 keeps the wrong step. | Design (IV entries); O2 |

## 4. Held back for later papers

- **MIP-Search and DKS** (the next paper, "MIP Search + DKS"): SE1-SE3 results, the step back before a guessed name, the retrieved
  fact steered in. Lesson that may appear without numbers: ruling 17, an atom steered faithfully from a stale store is the data's
  fault, not the mechanism's, counted with a note (PB-25).
- **MIP-Sandbox (the Python mini-sandbox):** PY4 (a)-(c), PY4b variants, PY4d, PY4e/PY4f, PY5. Sandbox accuracy results (pairs, p
  values, which arm passed) are held for the Sandbox paper. The three PB-01 revert counts are not held: they are in paper 1 as the
  lesson's evidence (section 3, "PB-01 evidence for C3", ruling of 2026-12-06). Other lessons that may appear without
  numbers: a raise moves only a
  token the sampler keeps (PB-05, also met in Math, whose numbers may appear); a ban needs an exit (PB-24); a ban's membership must
  equal the scorer's reading (PB-06); a reader binding a name to a value misreads prose (PB-36).
- **MIP-Tools / MCP Adapter:** TL3-TL12, the tool livelock (IV-A7). Lesson: a loop that crosses turns is a kind of its own (PB-04,
  PB-27).
- **Decided (developer, 2026-12-06, a dialog answer):** the sandbox's revert counts are PB-01 evidence for contrast C3 in paper 1,
  "a lesson of the intervention, not a Sandbox result"; "Sandbox accuracy results stay for the Sandbox paper" (as relayed in English;
  the original wording is not in this record). The scope call this bullet asked for is closed.

## 5. Owed before submission

Each item has its gate, status and next action in the [paper 1 plan](../plans/2026-12-06-paper1-plan.md), with its "Next up".

| # | Item | Needs the GPU? |
|---|---|---|
| O1 | **The ablation of the closers against the steered values on bed 4**, on the room where control ends stuck and where it finishes wrong: `stack` against `stack` without the puts (closers only) and against the puts without the closers, paired on one card, arm half then final half. A CPU replay cannot show it: a replay stops at the act and cannot show what the model writes after one part is removed (PB-11); the CPU can only fix the rows and count where each part would act | **Yes** (PC layer); row selection on CPU |
| O2 | **The arm in 2611.13107's style against the value at its slot, on the same rows**: feedback after the error built from MIP's existing `--wrong-path` line (the wrong step kept, the first-person line with both sides' values, no right value), against the value steered at its slot, against control. First the simulation gate on stored traces (CPU), then paired live | Simulation on CPU; the comparison **yes** |
| O3 | **The voice twin**: the same correct content, word for word apart from the voice, put as a first-person line and as an outside sentence at the same points, measured by the re-checks drawn and by right answers turned wrong, on the 4B (fork tests at stored points). Without it the paper says "a note on a correct value draws re-checks" (C1), not "the outside voice draws re-checks" | **Yes** |
| O4 | **What follows a close** (2609.03633, 2510.11713): on stored `stack` records, count reasoning written after an injected `</think>`, a second `</think>`, and the answer's tokens, per close kind | No (CPU, stored records) |
| O5 | **A check of every number in the table**: move the catalog-only records into `results/` from their issues or from the work folder (the #298 guideline arms, round 9's frozen set, I10, the A100 loop rows, `--check-hand`, `--loop-value`, L7, H3, T1/T8); resolve the loop rows' 25 (antiloop.md) against 24 (ERRATA MR-58); resolve `bx-wp-check` +2 / -5 and `bx-vcc` +3 / -10 against `results/bed4/live/w4-pc.json` (+1 / -1 and +1 / -0 of 24 pairs); read the settle record's reader field before quoting a reader score | No (CPU) |
| O6 | Cross-model and bf16 scaling (LANTA, access pending) | Future work, not a blocker |
