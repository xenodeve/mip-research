# The third Colab session: plan (2026-11-26, not opened)

Master plan, "Next up" item 2 (its open part) and item 4 (G9, the Sandbox availability pilot), as decided by the master agent on
2026-11-26 after the mutual-support plan (`docs/plans/2026-11-26-mutual-support-plan.md`, sections 2, 9.2, 9.3): the session's centre
is the MATH pilot with a writing-convention arm; a router stage if the routing mode is merged; one fork stage as a behaviour test
only. Rules: `AGENTS.md` "One Colab session carries every test that is ready", "The accelerator is chosen by calculation", "How a
test is run" (the nine-item report), "Evidence before mechanisms", and the developer's rulings of 2026-11-26 (`AGENTS.md` at
`adf6037`, "What software can do at once, software does" to "The model may be led to write its mathematics in a form MIP reads",
and at `96afcf0`: "The rule of voice", "An intervention is written as the model's own thinking", "Rulings of 2026-11-26 on the
open questions"). Nothing here has run: the session is the developer's to open. Final on 2026-11-26 night (branch
`cuda-mathbackend`): what is built and checked on the PC (section 4, section 9), the stages with their budgets and the options apart
(section 5), the nine-item report (section 7); the session's files are in `C:\Users\top00\mip-work\l4-session3\`. Thai mirror below.
**Changed 2026-11-26 (the developer's question, the master agent's answer, approved):** the pilot keeps its per-point arms and adds
**p5 `best`**, the best variant of each point together against control (section 5, "The combined arm p5"); the old option p5 (the
convention as a system line) is now **p6**; `fb` runs on the regated bank `forks-gated-r4.jsonl` (B 6, C 0). The stage table, the
readers each stage exercises (section 0), the budgets and the nine-item report (section 7) are updated to it.
**Changed 2026-11-26, later (the master plan's "Next up" 2-3):** bed 2's light stages `bx-*` are added to the stage table as
**proposed, awaiting the nine-item report** (section 5, "Bed 2's proposed stages"; not in `plan.json` or `plan-core.json`); section 5
states what p5 measures (MIP's own judgment) and that after p2-p4 are read the combination is revised to the measured best variants
and measured again in the next session on a newly drawn frozen set.
**Changed 2026-11-26, the no-hints ruling** (the developer: "Every intervention is done in MIP's token stream; we use no hints at
all, because they were shown to make things worse and give poor results"; revised the same day: "keep them this round, as a repeat
test in the current config, before cutting them for good"; master plan, "The anchor"): no hint is ever adopted into the General
Style or a profile; this session keeps the hint variants **only as labelled comparison arms, the last time**: p6 `convsys`
(`--write-convention system`), the fork bank's wrong-path `sentence` arm (C has 0 prefixes since the round-4 regate, so it does not
run) and bed 2's proposed `bx-wp-sentence`. The block forced open with a sentence is in no stage: not re-tested, cut with T26. After
the session is read the hint flags are removed from the code (master plan T26), whatever the result, unless a hint arm beats its
token-stream twin beyond noise, which is then reported to the developer first.

## 0. After the second review (2026-11-26, night): this section supersedes the router stages and the gates below

A second outside review (G1-G14) found blockers on `1323e69` in the readers that decide software may write or certify an answer, and
showed that four of the first review's fixes (R2, R7, R9, R12) held for the example, not the class. The fixes, the question grammar
that now closes the acceptance by construction, and the mutation guard are in [`docs/detect.md`](../detect.md), "The question
grammar". What changes in this session:

- **`rt` and `rc` are dropped.** `rt` writes 96 answers at once and generates nothing: what it shows is software's own write, which
  the PC computes with the real path (tir4b's `route_at_start`, both evaluators, the question's own text) and the exact scorer:
  **48 of 48 frozen10 rows written, 48 right** (`results/token-channel/router-frozen10-pc.txt`, I ran it on this tree). The rest of
  what the live stage would check (the box, the end of turn, the record, a server start) is the integration gate's `system-route` flag
  set on the fake server, which runs on the PC. `rc` (the model alone on 15 of those rows) is **not** in the frozen10 records (they
  hold arm CH only, the channel stack: 90 of 96 right by the rule, 905,169 tokens; checked: `f10_full` has `a`, `a2`, `a3`, all CH),
  so its numbers do not exist; but it is the model alone on fixed computations, which the PC layer runs at no compute-unit cost from
  about 2026-11-27, where the router's comparison belongs. Together they were 60 minutes of budget and up to 2.3 CU.
- **`--system-route` (a) and (b) are not in a measured arm until a review round finds no blocker** (unless the developer rules
  otherwise): two rounds in a row found blockers exactly where software writes. A third, outside review of the grammar comes first
  (master plan, "an outside review before every session in which software can write an answer"; the brief's delta for it:
  `C:\Users\top00\AppData\Local\Temp\mip-review-brief-round3-delta.md`).
- **The fork bank was rebuilt on the fixed readers** (`scripts/pc/fork_bank_1126.py`, `results/token-channel/fork-bank-1126.json`):
  B 21 -> 18 prefixes (16 questions; 6 from wrong answers, 12 from right ones), C 2 unchanged. Three of the old B prefixes no longer
  hold a candidate the checker certifies the whole answer at that line (one, `30436 + 1042/1159`, is no longer a value written as one;
  the others' first certified line moved). `fb`'s behaviour subset is now about 98,000 tokens (B treat 23,291 at one sample, C 4 x
  18,718). The session's `forks.jsonl` is the rebuilt one (the old one kept as `forks-1323e69.jsonl`). **Round 4 (MR-49): the bank regated under the trust gate: B 6 prefixes (all right answers), C 0; the session's prefix file is now `forks-gated-r4.jsonl` (`check_forks` refuses the old `forks.jsonl`).**
  **So `fb` now measures only the trade-off on right answers** (all 6 B prefixes are right answers; with C at 0 the wrong-path
  behaviour is not in it): does a close at a verified line keep a right answer right. Its arms on this bank: B `treat` (6
  continuations, 1 sample) and B `write` (no tokens); C runs no arm (the launcher skips a kind with no prefix). Cost: about 5,000
  tokens, 2.3 minutes and 0.09 CU at the middle assumption (0.14 CU high). **Recommendation: keep it** as the last-but-one option:
  it is the one read of B's close on right answers at a fixed cut, for less than a tenth of a CU; p5 measures the close live on MATH
  against control but unpaired. Strike it if the session must be the shortest (`plan-core.json` holds no option).
- **Limits** (2026-11-26, with p5 `best`): `plan.json` (every stage) 315 minutes, 12.3 CU (stage budgets sum to 318 minutes: the
  deadline, 310 minutes, still cuts the last stage running when every budget runs out); `plan-core.json` (s0, sx, p1-p5) 255
  minutes, 9.9 CU (budgets 238 minutes).

**Which reader each stage exercises live, and whether it can write an answer** (so no stage depends on a reader two reviews broke):

| Stage | Readers exercised live | Can software write a final answer? |
|---|---|---|
| s0 setup | none (the build, the stamp check: `preflight_stamp.check`, which now refuses any skipped step) | no |
| sx, p1 control | the record-only channel: stream detectors, unified detect, loop onset (read only), the Sandbox gate (records points; it reads `question_read.read_exact` and `enumeration_read` only to record) | no |
| p2 convention, p6 convention as a system line (comparison arm, last time (no hints)) | as p1, plus one sentence (p2 steered in the first person, p6 a system line; no value) | no |
| p3 tool, p4 fence | as p1, plus the tool or fence path (model code on the VM; its output is the program's) | no: the model writes the answer; a value from the model's own program is "guided by software" |
| p5 `best` (the stack + each point's best variant) | as p1, plus the 2026-11-25 stack's readers and puts (the `=` reader and the MathBackend, `question_read` for the question line, the question quote, the closed equation, the algorithm tracker, the loop closes), the fence path (model code on the VM), the convention sentence, and the candidate reader with `candidate_check` and the trust gate (`--verified-candidate-close`, `--wrong-path check`: they act only on a form the gate trusts, 'fixed arithmetic' or 'linear equation', and only with the gate's licence) | **no** in `best`: a close leaves the model to write its own value; **`best-route` only** (run only if outside review round 5 finds no blocker): `--system-route` may write (a) and (b) through the gate and the second evaluator |
| fb fork behaviour (option) | none of the question readers live: B `treat` injects the close at a prefix cut on the PC; C has no prefix since the round-4 regate | **yes, `write` only**: the bank's stored value on its 6 B prefixes (`forks-gated-r4.jsonl`, each allowed by the trust gate: `fork_probe.row_allowed`); each value was checked when the bank was built (sympy against the gold, and the exact value of `question_read.read_exact`: two evaluators). These are fixed DeepMind computations already on record, checked by machine, not by hand |
| so model code, fence alone (option, last) | as p1, plus `SandboxOpen` (an open now counts only when applied, G11's class) | no |

Only p5 runs `--verified-candidate-close` and `--wrong-path check` live, so only p5 reads a question with `candidate_check` and the
trust gate during the session; `--system-route` (and with it the second evaluator's question grammar) only in `best-route`, on its
condition. The gates on the commit the bundle is built from
are recorded at the end of this section once they have run.

## 1. What changed on the PC since the second session (built and tested here, 2026-11-26)

The second L4 session's stage 2 was cut by the session's limit with 7 of 8 answers finished; its `report.json` and `signals.jsonl`
were lost, the 8th answer (`dm_div_big-565#0`, about 70,300 tokens) left no text, and the stage was pulled by hand
(`results/token-channel/session2-l4-2026-11-25.txt`). Now (commit on `worktree-agent-a6e6a66132244ed3c`, see the report):

- **tir4b writes as it goes** (`tools/igc/run_writer.py`). Every write is atomic (a temporary file, then a rename). `records.json`
  and `ids.jsonl` are written as answers end, as before. Every `SNAPSHOT_S` = 60 s (two per driver poll of 120 s) and on SIGTERM:
  `report.partial.json` (the final report's own body, built by the same function, plus `partial`, `in_flight`, `waiting` and, on a
  cut, `cut`), `signals.partial.jsonl` (every answer's signals so far, each line with `finished`), `inflight.jsonl` (each unfinished
  answer's tokens and text so far; under the channel the shim's streamed tokens are used when they are ahead of the driver, since
  one request can run tens of thousands of tokens). The partial files are removed when `report.json` is written: a finished run's
  folder holds the same files as before. They have names of their own because the existence of `report.json` means "the run ended"
  to `tools/igc/answer_check.py`, `scripts/a100/watch9.sh` and `scripts/colab/run_sandbox_available.sh`.
- **The VM side cuts and packs** (`scripts/colab/vm_stages.py`). A stage may carry `budget_min`: when it ends, the stage is cut
  (`cut: budget`), packed, and the next stage starts. The session's limit (`session_s`, sent by the driver, or a file `CUT` the
  driver writes at its deadline) cuts the stage running (`cut: session`), packs it, and starts nothing after it (`DONE` reads
  `cut <stage>`). A cut is SIGTERM to the stage's process group (tir4b writes what it has), then SIGKILL after `CUT_GRACE_S` = 60 s.
  A running stage's partial pack (`<name>.partial.tar.gz`) is rewritten every `PARTIAL_PACK_S` = 300 s (the driver's 5-minute
  margin), so a pack at most one margin old exists even if the driver's cut is lost.
- **The driver pulls a cut stage before the stop** (`scripts/colab/session_driver.py`). At its deadline it writes `CUT`, waits up to
  `CUT_WAIT_S` = 150 s (read every 30 s) for the stage to end and be packed, pulls it as it is (its pack or its partial pack, and
  `<name>.cut`), and only then stops the VM. Its final report names every stage cut (budget or session) or still running, with the
  files pulled for it; a cut stage's tokens come from `report.partial.json`, marked partial.

Checked on the PC (the fake llama-server, the stand-in tokenizer; I ran it): the old tree (`cab765c`) and this one on the
integration gate's `base` and `all` flag sets and the signals set give the same files; `ids.jsonl` and `signals.jsonl`
byte-identical; `records.json` and `report.json` identical apart from the gate's timing keys (`seconds`, `tool_seconds`, `slot`).
With 1 s snapshots the partial files appear mid-run and are gone at the end, the final files still the same. A cut after 20 s left
`records.json` (2 finished), `report.partial.json` (53 detector rows, the channel counts, the classes) and `inflight.jsonl` (the 3
answers in flight, 9,486 to 15,224 tokens of text each).
The integration gate passed on this branch's commit `b4a5e26` (I ran it: 1,429 s, every step a1, a2, b0, b1, c8, the determinism
step and 20 flag sets; five flags run but not exercised on the stored answers: `--closed-equation`, `--factor-fact`, `--sandbox-gate`,
`--wrong-path` in its three values).

## 2. The runaway answer: options for the developer (nothing built that ends an answer)

The case: `dm_div_big-565#0` ran to about 70,300 tokens in 53 minutes (alone in flight at the end, 29 tok/s with 70k of context);
the same answer ended at 10,685 tokens the afternoon before, and the other sample of the row at 4,365. Its text was not recorded,
so what it was doing is not known (`inflight.jsonl` will show it next time). `AGENTS.md`: full context every round, never
`--max-tokens` (a cap turns "would have answered at 90k" and "loops forever" into the same finish).

| Option | What it does | Cost | Fits "never --max-tokens"? |
|---|---|---|---|
| (a) The stage budget (built now) | The stage is cut at its `budget_min`; every answer of the stage still in flight is cut with it; the text of each is kept (`inflight.jsonl`), the finished ones counted (`report.partial.json`) | Answers in flight at the cut have no end; in a paired stage both arms are cut at the same wall time, so the pairs lost are not the same rows in each arm; nothing in tir4b changes | Yes: no answer is capped, the stage is; the cut is recorded as a cut, not as `length` |
| (b) Report only | tir4b prints and records (in `report.partial.json`) any answer past a multiple of the longest tokens on record for its row (a bound fixed before the run, e.g. 4x, its source the records) | None; saves no time | Yes |
| (c) A per-answer bound with a finish of its own | An answer past that multiple of its row's record ends as `runaway` (not `length`), its text kept, scored wrong, reported apart | It is a cap by another name: "would have answered at 90k" becomes `runaway`; the bound depends on the rows' history (a new row has none); a gain or loss on such rows is then not the model's | No: needs the developer's ruling |
| (d) Treat it as a loop kind | If the text shows a token run (e.g. a repetend written out digit by digit, as `9520` ended inside its repeating digits), the loop detectors' `token_run` (count-only today, `tools/igc/loop_onset.py`) and the repetend's period (known from the division, I2) give a loop of its own kind with its own closer (`AGENTS.md`: each loop kind gets its own handling) | Building, a replay and a fork test; reach unknown until `inflight.jsonl` shows what the 70k tokens were | Yes: it acts on a detected loop, as the loop close does |
| (e) Continue the cut answer later | The cut answer's text (`inflight.jsonl`) becomes a fork prefix and is continued in a later stage (fork_probe) | Another run's continuation (path noise from the cut on), labelled so | Yes |

The plan below takes (a) only, with (b) as a reading of `inflight.jsonl` after the session; (c) is ruled out by the developer (2026-11-26: no cap on an answer's tokens; the stage budget and the loop kinds handle a runaway answer); (d) waits
for the text.

## 3. What the session is for (the master agent's decision of 2026-11-26)

The mutual-support plan (`docs/plans/2026-11-26-mutual-support-plan.md`, sections 2, 9.2, 9.3) found that every wrong answer on
record that a model-side mechanism reaches is on a question that is one fixed computation, which the router (tier 0: software
answers at once, before any thinking) now takes first. On such rows the reach of the closing line, the verified-candidate close and
the wrong-path line falls to 0; the evidence that matters must come from MATH questions. So:

- **The centre of the session is the MATH pilot** (G9 and P2): 20 MATH-500 questions of levels 1-4, four arms (control, `--sandbox-
  available tool`, `--sandbox-available fence`, `--write-convention think`), each arm at 8 in flight with the channel and the
  engine's signals on, so the pilot also does the mechanical job the stage 2 rerun was for (the service under 8 in flight, the
  progressive records on the VM, `no plan for slot` against a counted denominator of asks).
- **The stage 2 rerun on `div_big` rows is dropped as a stage of its own.** Reason: its 4 questions are fixed computations the
  router now answers before any thinking, so what it would show about the closing line or the two evaluators no longer reaches a
  wrong answer; its mechanical purpose is carried by the pilot at 8 in flight. The repeat of 1a (`s1c`) is dropped too: the second
  session already showed 1a repeat itself across two VMs.
- **A router stage** (the routing mode is merged, `80f2458`, and gated): frozen10's fixed-computation rows answered by software at
  once (all 48, computed on the PC; section 4), against the model alone on 15 of them.
- **One small fork stage, a behaviour test only** (not a measurement of gain; its cost shown apart so the developer can strike it):
  does the model accept a verified-candidate close, and does the wrong-path line in its three variants draw re-checks or loops.
- **The pilot's thinking is the first source** for the reach of reading the model's setup, software solving that setup, anchors and
  the Sandbox gate's precision on MATH (section 6 lists what the PC reads afterwards and what the records must keep).

**How every stage is reported** (the 2026-11-26 rulings): the result is the system's (model + MIP), never called the model's; each
answer's class (the model's own; guided by software; written by software, split into "the model's verified value" and "software's
own computation") is given beside it as a diagnostic of which part did what, not as a limit; and the cost, tokens and seconds, is
given beside the right answers (per arm: right answers, total tokens, median tokens per answer, wall seconds, seconds per answer).
A wrong answer written by software stops the mechanism that wrote it.

## 4. Readiness: what is true on the PC before the VM opens (final, 2026-11-26 night, branch `cuda-mathbackend`)

1. **The integration gate on the commit the bundle is built from** (`scripts/pc/integration_gate.py --fresh`, the llama.cpp checkout
   and the shim harness given, so a2 "patch applies" and b1 "harness" run): every step, the stack, each new flag alone, `all-route`
   (every flag with `--system-route`), `all` (every flag without it, every required passage kept), the determinism step and the
   pilot's three record-only sets. Its log is `C:\Users\top00\mip-work\l4-session3\gate.log`, its stamp `out/preflight-stamp.json`
   travels in the bundle, and smoke_l4 refuses a stage whose flags are not one of the stamp's sets (section 9 records the run).
2. **Patch unchanged, so no Gate 1 and one build.** `git log 311e988..HEAD -- third_party/llama.cpp/mip-channel.patch` is empty on the
   final tip; the patch is the one Gate 1 passed 6 of 6 on 2026-11-26 (sha256 prefix `5d9fe2cc2d7f9abf`, LF only). Stage `s0`
   builds the MIP build only (`SKIP_STOCK=1`) and stops the session if the prefix differs (`stage0.py`).
3. **Built and merged since the first draft** (each with its tests, run on the PC):
   - **`--system-route`** (merged at `80f2458`): (a) a question that is one fixed computation, read exactly by
     `question_read.read_exact` and read the same way by `candidate_check` (no notation with two readings, no word that may change what
     is asked), is answered by software at once, with no thinking: the thinking is closed empty and the box holds the value, written
     only when the second evaluator (`second_eval.confirm`) agrees (class: written by software, "software's own computation"); (b) a
     candidate the model states in the thinking that the exact check verifies whole is written as the final answer (written by
     software, "the model's verified value"), again only through the second evaluator; (c) a final answer proved false by an exact
     check goes back to the thinking with its fact line, at most `ROUTE_RETURNS` = 2 times. Refused without `--channel
     --stream-detect`. Any refusal or a declined reading leaves the question to the model, counted (`system route (a)` declined).
   - **The gate's exemption, reviewed** (`a682810`): the `--system-route` set no longer requires the passages "answer close" and
     "stream action", which route (a) removes on the stored fixed-computation answers; every other requirement holds. Found wider
     than that (`all` held the route too, so the all-together set had lost both requirements) and fixed (`7d59518`): the route runs
     alone and in `all-route`; `all` holds no route and keeps every requirement.
   - **The rule of voice applied** (`02bd8bc`; section 10): `KNOWN_FAILING` is empty.
   - **The last stage's arm** `open` in `run_sandbox_available.sh` (`--execute --sandbox-open force`), and the fork launcher's
     `MODE=behaviour` (per-kind arms, samples and slots; `NP` now one slot for every answer in flight: the full mode had put 12
     answers on 9 slots) (`21142e3`).
   - **The independent review of 2026-11-26, its findings R1 to R20 fixed** (`cdecf29`, `bb2a671`; `tools/test_review_1126.py`, 20
     tests, all pass; `tools/test_review_1126_classes.py`, generated cases per blocker class with an oracle that is not the code under
     test). The blockers: a question's other line is no longer dropped (only the answer-format lines are stripped; any other line
     refuses the read); a mixed number `1\frac{1}{2}` and `-\frac{1}{2}^2` are refused (two readings); a comma counts only in valid
     three-digit groups; the second evaluator reads the question's own text by its own path before any write (what the two readers
     share now: the question's text and the value's text, nothing else); a condition is evaluated as written at the candidate before
     any true verdict. Section 9 lists each finding.
   - **The second evaluator widened** (merged at `4907f20`): surds exactly, `mod` with a minus before its first operand, congruences
     with their modulus, `E \approx d`.
4. **The router's part software alone decides, computed on the PC** (no model; I ran tir4b's own `route_at_start`, `route_read` and
   `final_write_ok`, with the second evaluator reading the question by its own path, and the exact scorer, on frozen10's 48 rows, on
   the final tree): route (a) answers **48 of 48 rows at once** (dm_div_big 15, dm_mixed_longer 15, dm_mul_div_longer 15,
   dm_simplify_surd 3; the surd rows since the second evaluator reads surds, `4907f20`), and **all 48 written values are right by the
   exact scorer against the gold**. Route (a) reads only the question, so this holds for every seed: on the VM the stage writes all
   96 answers with no generation. Before the review's fixes and the merge: 45 of 48 (the surd rows declined), all right. On the 200
   MATH-500 questions of the census and the held-out set route (a) writes 2 (1 each), both right, before and after. The live stage
   checks the write end to end (the real tokenizer, the box, the record, the server's start); it costs a minute.
5. **The session's files** (`C:\Users\top00\mip-work\l4-session3\`, outside the repository): `bundle.tar.gz` (the committed tree at
   `BUNDLE_COMMIT`, `git archive`, LF as stored, the patch LF only; plus `BUNDLE_COMMIT` and `out/preflight-stamp.json`; no `.env`, no
   key, no row file), `BUNDLE_COMMIT`, `stage0.py`, `mkplan.py` -> `plan.json` (every stage) and `plan-core.json` (no option; both
   with p5 `best`; `mkplan.py --best-route` writes them with `best-route`, only on review round 5's finding), `pilot.jsonl` (20) and
   `smoke.jsonl` (its first 2), `router.jsonl` (frozen10's 48, from `rows-a`, `rows-a2`, `rows-a3`), `rc.jsonl` (15, the rule below;
   both unused since `rt` and `rc` were dropped), `forks-gated-r4.jsonl` (the bank regated in round 4: B 6 prefixes, C 0; the old
   `forks.jsonl`, 20 rows, is refused by `check_forks`), `dryrun.py` and its output, `gate.log`, the unit suite's log. `python
   scripts/pc/session3_uploads.py --rows <folder> --bundle <folder>/bundle.tar.gz --fork-bank <folder>/forks-gated-r4.jsonl` exits 0
   (with `PYTHONPATH` the checkout; checked 2026-11-26 without `--bundle`: rows and bank ok).
6. **Every stage dry-run on the PC** (`dryrun.py plan.json --commit <BUNDLE_COMMIT>`): `bash -n` of every command; every pilot arm's,
   the router control's and the last stage's tir4b line (from the launcher's `DRY_RUN=1`) parsed by tir4b's argparse and passed through
   the refusals run() makes first (`write_convention`, `sandbox_available`, `stream_flags`); every fork_probe line of `fb` parsed and the
   bank read; the router stage's flags (the stack plus `--system-route`) parsed and checked against the stamp for the bundle's commit;
   `stage0.py` compiled. What cannot be checked before the VM: section 9.
7. **The balance:** 154.61 CU on record (2026-11-26). `colab usage` is read by the master agent and told to the developer before the
   VM opens (not run here: no Colab call of any kind was made for this plan).

## 5. The session, stage by stage

| # | Stage | What | Budget | Go on when | Stop the session when |
|---|---|---|---|---|---|
| s0 | setup | bundle unpacked; the stamp checked for `BUNDLE_COMMIT`; the patch's prefix checked; `SKIP_STOCK=1 MIP_PATCH=... setup_l4.sh` (the MIP build, the GGUF, the tokenizer); `bin-mip/llama-server --version` | 25 min | exit 0 | any failure |
| sx | pilot smoke | `CHANNEL=1 ARMS="control convention tool fence best" ROWS=smoke.jsonl INFLIGHT=2`: the 5 arms one after another on 2 rows, each on its own server start (`best-route` in place of `best` on its condition) | 38 min | 5 `report.json`, no traceback, nothing refused | any failure: the pilot would fail the same way |
| p1 | pilot, control | `CHANNEL=1 ARMS=control`: 20 rows x 1 seed, 8 in flight | 35 min | always (a budget cut is not a failure) | tir4b exits non-zero by itself |
| p2 | pilot, convention | `ARMS=convention`: the same, `--write-convention think` | 35 min | as p1 | as p1 |
| p3 | pilot, tool | `ARMS=tool`: the same, `--sandbox-available tool` (model code on the VM) | 35 min | as p1 | as p1 |
| p4 | pilot, fence | `ARMS=fence`: the same, `--execute --sandbox-available fence` (model code on the VM) | 35 min | as p1 | as p1 |
| p5 | pilot, `best` (combined) | `ARMS=best`: the same rows, seed and sampling as p1, the 2026-11-25 stack + `--write-convention think` + `--execute --sandbox-available fence` + `--verified-candidate-close` + `--wrong-path check` (model code on the VM); variant `best-route` (+ `--system-route`) only if outside review round 5 finds no blocker (`mkplan.py --best-route`) | 35 min | as p1 | as p1 |
| ~~rt~~ | ~~router~~ | **dropped (section 0)**: computed on the PC instead, 48 of 48 written, 48 right | - | - | - |
| ~~rc~~ | ~~router's control~~ | **dropped (section 0)**: the model alone on fixed computations belongs to the PC layer | - | - | - |
| p6 | option: convention as a system line, comparison arm, last time (no hints) | `ARMS=convsys`: 20 rows x 1 seed, `--write-convention system` (labelled comparison arm; cut after, T26) | 35 min | always | - |
| fb | option: fork behaviour (the trade-off on right answers) | `run_fork_bank_1126.sh MODE=behaviour FORKS=/content/forks-gated-r4.jsonl`: B treat and write on 6 prefixes x 1; C none (0 prefixes) | 10 min | always | - |
| so | option: model-written code, the fence alone (last) | `CHANNEL=1 ARMS=open`: 20 rows x 1 seed, `--execute --sandbox-open force` | 35 min | - | - |
| bx-control | proposed (bed 2, T24), awaiting the nine-item report | bed 2's 40 rows (`results/bed2/ids-1126.json`) x 1 seed, control (the same record-only channel as p1) | est. ~2.6 CU median, ~5.4 p90 | - | - |
| bx-vcc | proposed, as above | the same rows, `--verified-candidate-close` | est. as above | - | - |
| bx-wp-check | proposed, as above | the same rows, `--wrong-path check` | est. as above | - | - |
| bx-wp-sentence | proposed, as above; comparison arm, last time (no hints) | the same rows, `--wrong-path sentence` (labelled comparison arm beside bx-wp-check; cut after, T26) | est. as above | - | - |
| bx-conv | proposed, as above | the same rows, `--write-convention think` + `--verified-candidate-close` + `--wrong-path check` | est. as above | - | - |

The runner (`vm_stages.py`) starts a stage only when the one before exited 0 or was cut by its own budget; a failure stops every stage
after it. **Order:** the setup can stop everything; the smoke can stop the pilot; the pilot's four arms have the same budget, so a cut
treats every arm alike, and the arms with no model code (control, convention) come before those with it (tool, fence); p5 `best`
comes after the four per-point arms (it holds every point; a failure of the combination must not cost them); the
options last, `so` the very last (the developer's ruling: "one stage of model-written code on the next VM, last in the session, the
fence alone"; p3 and p4 keep their place, ruled 2026-11-26). Striking an option is removing it from the plan (`plan-core.json` holds
none); nothing before it changes.

**Every pilot arm's flags** (beside the harness's: `--rows`, `--samples 1 --seed 1`, `--live 8`, `--ids`, `--exact-score`,
`--channel-port 8095`): the record-only channel, `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate`, and nothing
that puts or steers, except the convention arm's one sentence; the server with `MIP_CHANNEL`, `MIP_CHANNEL_SIGNALS=tokprob,cand`,
`MIP_CHANNEL_TOKPROB_K=4`. So control stays "the model alone" in what it reads and writes (checked on the fake server: section 9),
and the arms differ only in G9's or X8's own change. The put/steer stack does not ride on the pilot arms: then control would no
longer be the model alone, and the pilot's question would mix with the stack's.

**The convention, in the model's own voice** (`AGENTS.md`, "The model may be led to write its mathematics in a form MIP reads", "An
intervention is written as the model's own thinking" and "The rule of voice"), fixed before any output (`tir4b.WRITE_CONVENTION_THINK`):

> I will write each relation on its own line in LaTeX, introduce each unknown with "Let $x$ = ...", and state each result as $x = v$.

steered as the first line of the thinking; the model goes on from it. No tag marks it in the text; the record does (a `steered value`
whose `what` is `write convention` under the channel). It carries no value, so the answer's class is not touched. The comparison arm
p6 puts the same convention as a system line (`tir4b.WRITE_CONVENTION_SYSTEM`). Both name no method and no kind of question. The
gate: against control on the same rows and seed, no right answer turned wrong beyond noise, the readers' coverage on the thinking
reported beside it; 20 x 1 can show a loss of several rows, not a small one.

**The combined arm p5** (the developer's question of 2026-11-26, "test each point alone or all together?"; the master agent's
answer, approved): each point is tested on its own to pick its best variant (p2 the convention, p3 and p4 the Sandbox's two modes;
B's and C's variants from their own tests), then the best variant of each point is combined and the combination is measured against
control, because points can interact (a convention line may change what the candidate reader reads; a block's output may become a
candidate; a close may cut a block short). p5 `best`: the 2026-11-25 stack (`smoke_l4.STACK`, the put/steer stack of every
channel arm since round 10) + `--write-convention think` + `--execute --sandbox-available fence` (the fence, not the tool: the
tool's own turn closes the thinking, which the close and the wrong-path step act inside) + `--verified-candidate-close` +
`--wrong-path check` (the General Style's candidate of C). Same rows, seed and sampling as p1. `best-route` adds `--system-route`
and runs only if outside review round 5 finds no blocker (two rounds in a row found blockers where software writes; T21, T22): the
plan is built with `mkplan.py` for `best`, and with `mkplan.py --best-route` only on that finding. `tir4b.write_convention` now
allows `think` with `--sandbox-available` (the system turn stays the availability's; `system` with it is still refused). The gate
runs the arm less its fence on the PC (`pilot-best`, `pilot-best-route` in `smoke_l4.PILOT_ARMS`); the fence runs model code, VM
only, as `pilot-fence`. Read against p1: right answers per class (the model's own; guided by software; written by software, only
in `best-route`), right to wrong and wrong to right, every touch's value checked again, and beside them the per-point arms, which
say which point a difference comes from. 20 x 1 shows a loss of several rows, not a small one: no gain is claimed from it.

**What p5 measures** (2026-11-26): MIP already decides among its components at each step (the `Arbiter` in
`tools/igc/stream_detect.py`: one act per step, the order ruled 2026-11-26, a cut never inside a value) and every act on the answer
passes one chokepoint (the trust gate, `Rollout.gate`). So p5 measures MIP's own judgment (the arbiter's order, written, never
measured) on real model text, not uncoordinated mechanisms. **After the session** (the developer's test plan): p2-p4 are read
against p1 to choose each point's best variant; the combination is then revised to the measured best variants and measured again
against control in the next session, on a newly drawn frozen set (master plan, Next up 5).

**Bed 2's proposed stages `bx-*`** (master plan T24; **proposed, awaiting the nine-item report**, in neither plan file). Why: on
MATH the gated mechanisms (`--verified-candidate-close`, `--wrong-path`, `--system-route`) can act on 0 questions, since only 'fixed
arithmetic' and 'linear equation' are trusted. Bed 2: 20 DeepMind `linear_1d` + 20 fixed-arithmetic rows (seed 1126, 368 seen ids
excluded; `scripts/pc/bed2_rows.py`, `results/bed2/`); on the PC after the plain-text grammar (T23) the linear rows read 20 of 20 as
'linear equation', the arithmetic rows 20 of 20 answered by route (a), all equal to the gold. The light variant: 1 seed, arms
`b-control`, `b-vcc`, `b-wp-check`, and `b-conv` (`--write-convention think` with the close and the wrong path: the convention
widens what the readers read in the thinking; the reach above counts the question side only). Cost, **an estimate**: from the
stored frozen10 tokens an arm of 40 rows x 2 seeds is about 5.2 CU median, 10.7 at p90 (`linear_1d` and the interpolate families
unmeasured, the longer families' numbers used, so likely high); at 1 seed about half, ~2.6 / ~5.4 CU an arm, ~10.4 / ~21.4 CU for
the four, which is more than this session's limits (12.3 CU for every stage as planned): the nine-item report has to say which
arms, in this session or the next. Also proposed: `b-wp-sentence` (`--wrong-path sentence`), a labelled comparison arm beside `b-wp-check`, the last time (no hints; cut after, T26), about the same cost again (with it the five come to ~13 / ~27 CU). Later: `b-wp-fact` and `b-route` (only after review round 5).

**A later arm, designed, not built: the canonical-notation bias on the first relation lines** (the developer's third way). What it
needs: a reader that knows, at a token of the thinking, that the model is starting a relation and which notations at that point are
equivalent (from the tokenizer's pieces, never a list per model); the channel's soft bias (`dag_bias`, S4) toward the spelling the
readers read, at that one step, never a ban; a bound on how many relation lines it touches, fixed before any data from a cost
argument; the readers' coverage per notation (M5). No text is put, so the rule of voice holds by construction. It waits on this
pilot's coverage numbers.

**The router** (`rt`, `rc`). What is compared: right answers by the exact scorer (scored on the PC after the session with
`tools/igc/exact_score.py` on the records' text: `rt` runs the gate's `system-route` flag set exactly, so `--exact-score` is not added
to it, or the stamp would not cover it; `rc` carries `--exact-score`), tokens and seconds of each, what software saved, and every value
software wrote checked again independently (the exact scorer against the gold, and the expression evaluated anew; the 45 values of
route (a) are already checked on the PC, section 4). Rows: `router.jsonl` is frozen10's 48 DeepMind rows (development rows since
frozen10 was read on 2026-11-25; families dm_div_big 15, dm_mixed_longer 15, dm_mul_div_longer 15, dm_simplify_surd 3); `rc.jsonl`
is the first 4 rows by id of each family (15 rows: 4, 4, 4 and the 3 surd rows; `session3_uploads.rc_rows`), a rule fixed before
any output of the stage. **This replaces the first draft's "the first 16 by id"**, which would have been 15 dm_div_big rows and 1
dm_mixed_longer: one family, and the one with the longest answers; the developer may restore it. Beside them, frozen10's stored arm
A answers (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4: 96 answers, 905,169 tokens, 90 right by the rule; another run and another arm, so
totals only). A question software refuses goes to the model and is counted; a wrong value written by software stops the router.

**The fork behaviour stage** (`fb`, labelled "behaviour test, not a gain"; the bank as built, `results/token-channel/fork-bank-1126.json`:
B 21 prefixes over 17 questions in 3 families (dm_div_big, dm_mixed_longer, dm_mul_div_longer; 9 from wrong answers, 12 from right
ones), arms base / treat / write; C 2 prefixes over 2 questions in 2 families (dm_mixed_longer, dm_div_big; 1 wrong, 1 right), arms
base / check / fact / sentence). The full bank (B 4 samples, C 6) is about 1.23M tokens by the manifest's estimates (B base 649,404,
treat 135,756, write 0; C 112,308 for each of the 4 arms): 287 minutes and 11.1 CU at the middle assumption, a session of its own.
**The smallest subset that still shows behaviour** (proposed): B `treat` and `write` on all 21 prefixes, 1 sample each (21
continuations of the close over 17 questions: does the model answer with its own verified value, re-open the work, or loop; `write`
generates nothing and shows the written value), and C all four arms on both prefixes, 1 sample each (8 continuations: does the false
value come back within 20 lines, does the act draw re-checks or a loop, beside `base` from the same cut). B's `base` is left out: it is
the gain's comparison and half the bank's tokens. About 109,000 tokens (B treat 33,939, C 4 x 18,718), 26 minutes and 1.02 CU at
the middle assumption. Two samples instead of one double it (218,000 tokens, 51 minutes). These prefixes are fixed computations the
router takes first, so the stage says only how the model behaves after the act. **Since the round-4 regate** (MR-49;
`forks-gated-r4.jsonl`): B 6 prefixes on 6 questions in 2 families (dm_mul_div_longer 5, dm_mixed_longer 1; all from right answers;
frozen10 4, token-channel 1, the first L4 look 1), C 0. The stage now runs B `treat` (6 continuations) and B `write` (no tokens)
and no C arm: about 5,000 tokens by the manifest's estimate (B treat 20,064 for 24 continuations), 2.3 minutes and 0.09 CU at the
middle assumption. It measures only the trade-off on right answers (section 0: kept, recommended).

**The last stage `so`** (the developer's ruling of 2026-11-26): the pilot's 20 rows, the record-only channel plus `--execute
--sandbox-open force`: where the Sandbox gate reads that a block would pay (an execute point whose predicted hand tokens exceed the
smallest block's cost), the fence alone (`sandbox_gate.FENCE`, a ```` ```python ```` line) is steered, no sentence; the model writes
the program, it runs on the VM's throwaway kernel (`STRATA_SANDBOX_THROWAWAY=1`), the output comes back as an output block; at most
`MAX_OPENS` per answer, once per computation. An answer whose value came from the run is guided by software. Compared with p1
(control, same rows and seed; another stage, so totals and per row, not paired beyond that): right answers, opens, blocks run, what
they printed.

**Session limits** (`plan.json`, 2026-11-26 with p5): `max_minutes` 315, `max_cu` 12.3 (315 / 60 x 2.33 = 12.23); the driver's
deadline is min(315, 12.3 / 2.33 x 60) - 5 = 310 minutes after the VM opens; `poll_s` 120; `new_wait_total_s` 3600; the VM is
stopped by the deadline plus 5 minutes whatever the pulls do (R17). Every stage's budget: s0 25, sx 38, p1-p5 35 each, p6 35, fb
10, so 35: the core 238 minutes, with every option 318, so when every budget runs out the deadline cuts the last stage running (the
runner packs it), as designed. `plan-core.json` (no option): `max_minutes` 255 (the budgets + 15 minutes, as before), `max_cu`
9.9.

## 6. What the PC reads from the pilot afterwards, and what the records must keep

Read on the PC after the session (no model; the mutual-support plan 9.3, item 3), from the four arms' records:

1. **X2, reading the model's setup:** the lines where the thinking puts the question into symbols (equations, a finite set), how many
   per answer and per question, read by the stream readers and `SymbolicReader` on the full text.
2. **X10, setups software can solve:** of those, how many software solves (the solution set, the enumeration), and whether the
   solution matches the gold; a ceiling, not a gain.
3. **X3, anchors:** the values the thinking settles on and keeps, and where it doubts one.
4. **X5, completeness:** "find all" questions where the model's set is missing a member software finds.
5. **Hand algorithms (upgrade 4):** tokens spent on an algorithm the model works by hand after its start.
6. **G8's precision on MATH:** every `block would pay` / verifier / executor point the gate recorded, read by hand (its precision
   there is unmeasured); and, with the watch ids, the fence's probability at those line starts (for `--sandbox-open`).
7. **The P2 gate:** the readers' coverage on the thinking, convention against control, beside the rows turned right to wrong.
8. **G9:** the opening rate per mode (k of 20), the programs that print the gold, control's accuracy; its stop rule, fixed before
   any output: a mode that opens a block on at most 2 of 20 does not go on; the main stage only if the rates give an expected 9
   discordant pairs for.
9. **The service under load:** asks, plans, `no plan for slot`, `service errors`, `stream sync late` at 8 in flight.

What the records must keep for those readings, and where (all written by tir4b as it goes, so a budget cut keeps them):
- the **full thinking text** of every answer: `records.json` `text` (the decoded output from the opened `<think>`, thinking and
  answer) for finished answers, `inflight.jsonl` `text` for one cut;
- the **token ids**: `ids.jsonl` (`--ids`) with the spans software put (none in a record-only arm);
- the **per-token probabilities**: `signals.jsonl` (`tokprob` top 4 at every token, `cand`), `signals.partial.jsonl` on a cut; at
  line starts the fence's own probability only once the watch ids exist (section 4, item 3);
- the **detectors' rows and the channel counts**: `report.json` (`detectors`, `channel`), or `report.partial.json` on a cut;
- the **blocks** (fence arm): `records.json` `events` (`output` with the code and what it printed).
About 41 bytes a token of `signals.jsonl` (measured on 2026-11-26): 80 answers x 5,000 tokens is about 16 MB; the pack carries it.

## 7. The nine-item report (final, 2026-11-26 night)

1. **How many** (2026-11-26, with p5; `rt` and `rc` dropped, section 0): `sx` 2 rows x 1 seed x 5 arms = 10 answers; `p1`-`p5` 20
   rows x 1 seed x 5 arms = 100. Options: `p6` 20; `fb` 6 continuations (B treat 6; B write 6 with no tokens; C none); `so` 20.
   Generated: 110 answers without the options, 150 answers and 6 continuations with all of them.
2. **Sets:** the pilot and `so`: MATH-500 test, the census's ids (development rows since 2026-11-26), `pilot.jsonl` (20) and
   `smoke.jsonl` (its first 2), ids in `results/sandbox-available/rows.json`, text outside the repository. `rt`: frozen10's 48 DeepMind
   rows (`rows-a`, `rows-a2`, `rows-a3` of `keep-2026-11-25/f10res/f10_full`; development rows since frozen10 was read on
   2026-11-25); `rc`: 15 of them, the first 4 by id of each family (`session3_uploads.rc_rows`); both dropped. `fb`: the fork bank
   regated in round 4 (`results/token-channel/fork-bank-1126.json`, the file `forks-gated-r4.jsonl`: B 6 prefixes on 6 questions,
   dm_mul_div_longer 5 and dm_mixed_longer 1, all from right answers; frozen10 4, token-channel 1, the first L4 look 1; C 0).
3. **Difficulty:** the pilot MATH levels 1-4 (L1 5, L2 5, L3 6, L4 4); the smoke its first 2 rows; `rt` / `rc`: DeepMind modules as
   drawn (dm_div_big 15, dm_mixed_longer 15, dm_mul_div_longer 15, dm_simplify_surd 3; `rc` 4, 4, 4, 3).
4. **Kind:** the pilot: Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1,
   Geometry 1; by census class formula 5, solve 5, enumerate 5, needs-modelling 5; **none is one fixed computation (0 of 20)**.
   `rt`, `rc`, `fb`: every question is one fixed computation (48 of 48 read exactly), so they measure software answering, or the
   model's behaviour after an act, never MIP guiding a model's reasoning.
5. **Expected time,** from `scripts/colab/accelerator_cost.py` with the measured L4 numbers only (2.33 CU/h; setup with one build
   656 s, measured 2026-11-25; 40.1 tok/s at 1 in flight, 72 tok/s total at 8; at 2 in flight 44.7 tok/s interpolated, an estimate).
   Tokens: the pilot, its smoke and `so` 3,000 / 5,000 / 10,000 an answer **assumed** (no MATH answer of levels 1-4 is on record for
   this build); `rc` low 9,429 an answer **measured** (frozen10 arm A, 905,169 / 96; an arm with MIP, so near control, not equal),
   middle 12,499 **measured** (2026-11-25, 8 answers on 4 of the hardest of these rows), high 20,000 **assumed** (both dropped);
   p5 as every pilot arm, 3,000 / 5,000 / 10,000 an answer **assumed** (the stack and the fence on MATH have no record either); `fb`
   middle the bank's own estimate (B treat 20,064 for 24 continuations: 5,016 for the 6 at one sample), low half, high double
   (**assumed**), at 6 in flight 62.9 tok/s (between 44.7 at 2 and 72 at 8, interpolated: an estimate). Each stage adds
   about 1 minute for its server's start. Minutes are the tokens over the total tok/s, capped at the budget (a long tail with fewer
   answers in flight runs slower than the total: the budget bounds it).

   | Stage | Low | Middle | High |
   |---|---|---|---|
   | s0 setup | 10.9 min, 0.42 CU (measured) | same | same |
   | sx smoke (5 arms in turn, 2 in flight; the 4-arm numbers x 5/4) | 16.3 min, 0.63 CU | 23.6 min, 0.92 CU | 38 min (budget; 42.4 uncut), 1.48 CU |
   | p1-p5 (each: 20 answers, 8 in flight) | 5 x 14.9 = 74.5 min, 2.89 CU | 5 x 24.1 = 120.5 min, 4.68 CU | 5 x 35 = 175 min (budgets; 236 uncut), 6.80 CU |
   | ~~rt, rc~~ | dropped (section 0) | | |
   | **the core (s0, sx, p1-p5; `plan-core.json`)** | **101.7 min, 3.95 CU** | **155.0 min, 6.02 CU** | **223.9 min, 8.69 CU** |
   | option p6 (convention as a system line; comparison arm, last time (no hints)) | 14.9 min, 0.58 CU | 24.1 min, 0.94 CU | 35 min (budget), 1.36 CU |
   | option fb (B treat and write on the 6 regated prefixes; C none) | 1.7 min, 0.07 CU | 2.3 min, 0.09 CU | 3.7 min (budget 10), 0.14 CU |
   | option so (model-written code, the fence alone) | 14.9 min, 0.58 CU | 24.1 min, 0.94 CU | 35 min (budget), 1.36 CU |
   | **every stage (`plan.json`)** | **133.2 min, 5.17 CU** | **205.5 min, 7.98 CU** | **297.6 min, 11.56 CU** (budgets 318 min; the deadline cuts at 310 min, 12.0 CU) |
   | the full fork bank instead of the subset (not in the plan; B base and treat, 4 samples, on the 6 prefixes) | 17.2 min, 0.67 CU | 33.4 min, 1.30 CU | 65.8 min, 2.56 CU |

   Add up to 5 minutes for a cut at the deadline (the stop is due by the deadline plus 5 minutes). What could make it longer: one long
   answer (each budget bounds it), a kernel run that takes its time (tool, fence and so arms), `colab new` waiting for a card (no cost).
6. **Cards:** Colab L4 (sm_89, the build's label). `accelerator_cost.py --card L4 T4 A100 H100 G4`: L4 as above; the others print "no
   measurement" and are other architectures for the sm_89 W4A8 build (another environment, never pooled), so they do not count for
   this label. Memory: the 4B and 8 slots' KV cache fit the L4 (23,034 MiB; 8 in flight ran with `-c 262144` on 2026-11-26; the
   pilot's `-c 524288` with `-np 9` has not run on the L4: the smoke `sx` starts the same server first, so a failure to allocate
   stops the session before the pilot). CPU: 12 vCPU served 8 in flight with MIP's host work on 2026-11-26.
7. **Engine and build:** llama.cpp `1deefcca395743049c3820ab8f9b15043f3e9446` (`setup_l4.sh`'s `LLAMA_REV`) with
   `third_party/llama.cpp/mip-channel.patch` (sha256 prefix `5d9fe2cc2d7f9abf`), sm_89, W4A8; `qwen35-4b-nvfp4-axion.gguf`. Label of
   every stage: **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (the channel on, record only in the pilot apart from the convention
   sentence and `so`'s fence; `rc` and `fb` on the same build with no `MIP_CHANNEL`, which Gate 1 showed to be the stock server).
8. **What is tested and why:** the pilot (G9 and X8): whether the Sandbox merely available (tool, fence) or the writing convention in
   the model's own voice changes the system's answers on questions that need reasoning; the opening rate; the convention's coverage
   and right to wrong against control; the first records of the 4B's thinking on such questions for the readings of section 6; the
   service at 8 in flight. `p5` (`best`): the best variant of each point together against control, because points can interact;
   read against p1 per class with right to wrong, the per-point arms beside it; a combination that turns right answers wrong beyond
   noise is not adopted as a whole, and the per-point arms say which point to look at first. `p6`: the convention as a system line,
   the comparison the rule asks for. `fb`: the trade-off on right answers of B's close at a verified line (6 right answers; C has no
   prefix since the round-4 regate; a behaviour test, not a gain). `so`: the developer's ruling,
   one stage of model-written code with the fence alone, at the moments the Sandbox gate chooses. Development rows, pilots: no gain
   is claimed from any stage. What a result means: a convention arm that loses right answers beyond noise is not adopted; a mode
   that opens a block on at most 2 of 20 does not go on to the main stage (G9's stop rule, fixed before any output); a wrong value
   written by software stops the router; a C variant that turns a right answer wrong is not adopted.
9. **Every flag of every arm** (read from `tools/igc/tir4b.py`'s argparse and code, `scripts/colab/run_sandbox_available.sh`,
   `scripts/colab/run_fork_bank_1126.sh`, `tools/igc/fork_probe.py` and `scripts/colab/smoke_l4.py` at the bundle's commit):
   - **Harness, every tir4b arm:** `--model /content/mip-work/q4b-hf` (tokenizer and chat template); `--server
     http://127.0.0.1:8093` (llama-server on the VM); `--rows FILE`; `--out DIR`; `--samples 1` (one answer per row; `rt` 2);
     `--seed 1` (each row and sample's seed, shared by every arm); `--live 8` (answers in flight; 2 in the smoke, 6 in `rt`); `--ids`
     (token ids recorded, with the spans software put); `--exact-score` (the exact scorer's three-valued verdict beside the rule's
     `right`; scoring only; not on `rt`, which runs the gate's flag set exactly: scored on the PC after); `--channel-port 8095` (the
     MIP service's port). Sampling T 0.6, top-p 0.95, top-k 20 (the model card's); full context, no `--max-tokens`.
   - **Server, one start per arm:** `-ngl 999 -c 524288 -np 9 -kvu -fa on --no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2`
     (`-kvu`: one KV pool for every slot; a slot for each answer in flight and a spare; `rt`: `-c 262144 -np 7`; `sx`: `-np 3`);
     with the channel `MIP_CHANNEL=127.0.0.1:8095`, `MIP_CHANNEL_SIGNALS=tokprob,cand` and `MIP_CHANNEL_TOKPROB_K=4` (record only:
     each token's top-4 probabilities, the watched fence ids' probabilities, the chain's candidates).
   - **The record-only channel, every pilot arm and `so`:** `--channel` (the shim streams every token to the MIP service in tir4b;
     with no put flag it steers nothing); `--stream-detect` (the loop detectors read every token in the service; counted, never act
     here); `--unified-detect` (UnifiedDetector read-only at every `=`); `--loop-onset` (the loop study's detectors, count-only);
     `--sandbox-gate` (the Sandbox gate reads every line and records where a verifier, executor or enumerator would open and where a
     block would pay; count only; it watches the fence-opening ids so their probability is recorded at every token).
   - **p1 control:** nothing else. **p2 convention:** `--write-convention think` (one first-person sentence of the writing convention,
     section 5, steered at the start of the thinking through the channel; nothing else changes). **p3 tool:** `--sandbox-available
     tool` (python offered in Qwen3.5's own tool format with one sentence, "Runs Python 3 code in a sandbox and returns what it
     prints."; nothing says when to use it; the call runs on the VM's throwaway kernel and its reply comes back as a tool turn; a run
     that printed nothing gets `[the run printed nothing]`, a call with no code `no code parameter`). **p5 best:** the 2026-11-25
     stack (as listed under `rt` below, less `--system-route`; `--channel --stream-detect` are the record-only set's) +
     `--write-convention think` + `--execute --sandbox-available fence` (as p2 and p4) + `--verified-candidate-close` (a candidate the
     model states, checked true and the whole answer by `candidate_check` and licensed by the trust gate's `close`, closes the
     thinking; the model answers with its own value) + `--wrong-path check` (a candidate or a closed-equation line proved false by
     an exact check, licensed by the gate's `wrong_path`, is stepped back on: the model's own check opener and the failing side with
     its values steered, the model concludes); `best-route` adds `--system-route` (as under `rt`), on its condition only. **p4 fence:** `--execute` (a
     ```` ```python ```` block the model closes runs on the VM's throwaway kernel, its output comes back as an output block) and
     `--sandbox-available fence` (one system line: "A Python 3 sandbox is available. A block written as ```python ... ``` is run when
     the block is closed, and what it prints is shown after it."; no function is called for the model). **p6 convsys:**
     `--write-convention system` (the convention as a system line; a labelled comparison arm, last time (no hints); stage p6 since 2026-11-26). **so:** `--execute` and `--sandbox-open force`
     (where the Sandbox gate reads that a block would pay, the fence alone is steered, no sentence; the model writes the program; a
     run that printed nothing gets `[the run printed nothing]`; a zero-argument function the model defined and did not call is called
     for it, `--execute`'s own act). Refused together, by tir4b: `--write-convention` with `--system`, and `--write-convention
     system` with `--sandbox-available` (`think` with it is allowed since 2026-11-26, for p5);
     `--sandbox-available` with a forced block, a hint, a steered fence or a close after a run; `--sandbox-open` without `--execute`
     or without `--channel --stream-detect`. Model-written code runs on the VM only (`STRATA_SANDBOX_THROWAWAY=1`).
   - **rt:** the smoke stack `smoke_l4.STACK` plus `--system-route`, the integration gate's `system-route` flag set (so smoke_l4's
     stamp check passes): `--inline-calc` (a value at each `=` the text closes), `--mathbackend` (the backend's exact operations for
     it), `--inline-plain` (the value alone), `--inline-style general` (true under every reading of the `=`), `--no-digit-join` (no
     digit glued after a put), `--guard-progress` (a tail whose rounds are nearly all new goes on), `--loop-close` (`</think>` at a
     thinking loop), `--answer-close` (a loop in the answer gets the final-answer cue), `--early-cycle` (an exact cycle of 6 rounds
     over 500+ tokens is a loop), `--shape-cap 1024` and `--cover-cap 32768` (the loop detectors' bounds), `--think-only` (puts in the
     thinking only), `--question-quote` (the question's own words where the model miscopied them), `--approx-put` (after `X
     \approx`, X to 10 significant digits), `--answer-rewind 2` (a loop in the answer resampled, up to twice), `--letter-count` (a
     string's letter counts at the start), `--question-line` (`expr = value` at the start of the thinking for a fixed computation),
     `--long-value` (a value too long to be a step, cut to 10 digits), `--channel`, `--stream-detect`, `--closed-equation` (a false
     closed equation stepped back to its number), `--algorithm-track` (the tracker's fact and next step), `--repetend` (the repeating
     notations allowed), `--steer-needed` (a value's first step left to the model when it is already its top token); and
     `--system-route` ((a) a fixed computation read exactly by question_read and the candidate checker alike, and confirmed by the
     second evaluator reading the question's own text, is answered at once with an empty thinking; (b) a candidate verified whole is
     written as the final answer; (c) a final answer proved false goes back to the thinking with its fact line, at most twice). All
     96 answers of the stage are (a)'s.
   - **rc:** the harness flags only, `--ids --exact-score`, no channel: the model alone.
   - **fb** (`fork_probe.py`, per arm: `--model`, `--server`, `--forks /content/forks-gated-r4.jsonl`, `--out`, `--arm`, `--kind`,
     `--samples 1`, `--seed 1`, `--live 8` for B; C runs no arm, its kind has no prefix in this bank): the prefix is the stored answer cut at its place; the continuation runs
     under the stored arm's own flags with the loop and answer closes and no channel. B `treat`: the thinking closed after the
     verified line (`--verified-candidate-close`'s act), the model answers; B `write`: the verified value written as the final answer
     (`--system-route` (b)), no tokens. C `base`: the prefix continued, nothing done; `check`: back to the line's start, the model's own
     check opener (or none) and the failing side with the candidate put in and its value steered, the model concludes; `fact`: the
     fact line (the failing condition with both sides' values); `sentence`: the fact and the fixed sentence (a labelled comparison arm, the last time: no hints; C has 0 prefixes since the round-4 regate, so it does not run in this session).

## 8. One session or two, by the numbers

**One session.** Everything ready fits one L4 session: the core (with p5) 102-224 minutes and 3.9-8.7 CU at the three assumptions,
every option in 133-298 minutes and 5.2-11.6 CU (the deadline, 310 minutes and 12.0 CU, cuts only when every budget runs out). Two sessions would pay the
setup twice (656 s, 0.42 CU) for no stage that waits on another. Balance: 154.61 CU on record (2026-11-26), read again before the VM
opens.

Left for later sessions, and why: the measurements of B (the three arms nothing / closes only / closes and writes) and C on MATH
prefixes, which need the pilot's thinking first; the full fork bank (1.23M tokens, a session of its own); the Sandbox main stage (only
if the pilot's stop rule says go); `--sandbox-open bias` (needs the fence's probability at line starts, which this pilot records); the
canonical-notation bias arm (designed in section 5; needs this pilot's coverage); the forced profile arm (a hint, outside the General
Style); the A/A run of T12; the API reader runs after the session on the PC only.

## 9. Checked on the PC for this plan

Run by this agent (no model; no Colab call of any kind; the stand-in tokenizer from `C:\Users\top00\mip-work\keep-2026-11-25\q4b-tok`,
`transformers` not installed):
- **The whole unit suite** on the bundle's commit: the 13 known failures only (missing `transformers` / `safetensors`), listed in
  section 9a with the gate.
- **The integration gate** on the bundle's commit (`--fresh`, the llama.cpp checkout and the shim harness given): section 9a.
- **The router's part on the PC** (section 4, item 4): 48 of 48 frozen10 rows answered at once, all right by the exact scorer; 2 of
  the 200 MATH questions (census and held-out), both right.
- **Every stage dry-run** (`C:\Users\top00\mip-work\l4-session3\dryrun.py`, section 4, item 6) and the uploads check
  (`session3_uploads.py` with `--bundle`, `--router-rows`, `--rc-rows`, `--fork-bank`): exit 0.
- **The review's findings** (the independent review of 2026-11-26, `tools/test_review_1126.py`): R1 a later line that changes the
  ask (fixed: `question_read.FORMAT_LINE`, any other line refuses); R2 a LaTeX mixed number read as a product (fixed:
  `question_read.two_readings`, also in `line_fact` / `line_check`); R3 a decimal comma in a verbal question (fixed: commas only in
  valid groups); R4 `the difference between` (fixed: not read); R5 the second evaluator confirmed the first reader's string (fixed:
  `second_eval.read_question`, its own path; the two share the question's and the value's text only; `second_eval` still imports
  only `math`, `re`, `decimal`, `fractions`); R6 a root outside the domain certified (fixed: the condition as written evaluated at the
  candidate; a denominator that vanishes is false, any other failure unknown); R7 a rounded decimal called false on the conditions
  route (fixed: never false); R8 `1,000` split (fixed: unknown); R9 two readings inside a condition (fixed: refused); R10, R11
  hypotheses and reported values taken as candidates (fixed: an open hypothesis on the line before, a reported, recalled or refused
  value, another symbol's value: refused); R12 a declined close lost (fixed: a reader's state changes only when its act is applied;
  the arbiter's docstring rule 4b now says what the code does); R13 `--hand-off`'s exact box classed the model's own (fixed: written
  by software); R14 texts built at the point of use not registered (fixed: check_line, line_check, the route's final line, the cue's
  write, the hand-off box, (c)'s fact line), R14b the patterns strengthened; R15 a cut inside `save()` (fixed: the count after the
  writes); R16 the VM's own cut late by the upload time (fixed: `session_s` less the longest upload, and `SESSION_S` at the launch);
  R17 the stop after the deadline unbounded (fixed: every call bounded by the stop time, the VM stopped by the deadline plus 5
  minutes); R18 a vanished temp file failed the partial pack (fixed); R19 a literal end-of-turn token (fixed: read from the chat
  template in hand; a line in another script states no candidate; not fixed: `CLOSE` / `LOOP_CLOSE` are still the literal
  `</think>`, read from the template only at the thinking's opening); R20 `pi` in a fact line (fixed: `\pi`); and `-\frac{1}{2}^2`
  answered while `-1^2` was refused (fixed: refused). Generated cases per blocker class: `tools/test_review_1126_classes.py` (R1, R2,
  R3, R5 plain, LaTeX and surds, R6); against the tree before the fixes they fail (412 failing subtests), on the final tree they pass.
- **What the fixes changed in the reach on record** (`results/token-channel/candidate-reach.txt`, rerun on the final tree; a replay,
  never a gain): route (a) on the stored answers unchanged except the frozen10 surd rows now answered (96 answers, 48 questions,
  4 families, every value equal to the gold by sympy); B's reach on wrong answers on record 5 -> 4 (token-channel, 3 questions) and
  1 -> 0 (the first L4 look), stage 3's forks 8 -> 7; candidates stated in the thinking fewer (token-channel 136 -> 115, frozen10 247
  -> 223), every verdict still equal to the gold by sympy; the held-out set: gold true 9 -> 8 (one condition whose written form
  exactexpr does not evaluate at the candidate: unknown now, the safe side), false 0, perturbed candidates certified 0.
- **Open, listed, not fixed:** a `≡` put reaches the second evaluator's guard without its modulus (tir4b's put path would have to
  pass the line's modulus; not small: the relation put and the planner both build it); the first evaluator's two readers differ on a
  negative modulus (`7 mod -3`: -2 in mathexpr, 1 in exactexpr); the Strata engine's runner text `kNothingPrinted` keeps the old
  message (tir4b's reference changed); `CLOSE` / `LOOP_CLOSE` literal (R19 above).

### 9a. The gates on the bundle's commit

Recorded after they ran, in a docs-only commit after the bundle's commit. The bundle, its stamp and every check below are for
**`d7ada7aac4fc814e63e245376770287e18a02461`** (branch `cuda-mathbackend`; `C:\Users\top00\mip-work\l4-session3\BUNDLE_COMMIT`); this record's
commit changes no file the session runs. The earlier record, for `1323e69`, is superseded (review round 2 changed the readers).
- **Unit suite** (`python -m unittest discover -s tools -p "test_*.py" -t .`): 1,773 tests; the 13 known failures only (missing
  `transformers` / `safetensors`); nothing else fails (`unit-round2.log`; run by the round-2 subagent, not by the master agent).
- **Integration gate** (`--fresh`, the llama.cpp checkout at `1deefcca3` and the shim harness given; run by the master agent):
  **passed**, 1,295 s, nothing skipped, 26 flag sets, determinism pass (`gate-4.log`). Two earlier attempts on this commit made no stamp:
  `gate-2.log` (stopped by the harness for low memory after 23 steps passed, none failed) and `gate-3.log` (failed at a2 only: the
  llama.cpp checkout had again lost its empty `.git/refs` folders, objects intact; restored; every other step passed). Run only (no act on
  the stored answers): `--factor-fact`, `--sandbox-gate`, `--verified-candidate-close`, `--wrong-path` (four values) and
  `--write-convention system`; `--system-route` exercised (3 acts). Not run on the PC (model code, VM only): the tool, fence and open arms.
- **The bundle** (`python scripts/pc/make_bundle.py d7ada7aac4fc814e63e245376770287e18a02461 C:\Users\top00\mip-work\l4-session3\bundle.tar.gz`;
  it refuses a short hash, the stamp comparison needs the full 40 characters): 8,806,655 bytes, 912 members + 2, 14 `results/` records
  with the answers left out and named, `check_bundle: ok`. `session3_uploads.py --rows ... --bundle ... --fork-bank ...forks.jsonl` exits 0.
- **Every stage dry-run** (`dryrun.py plan.json --commit d7ada7aac4fc814e63e245376770287e18a02461`, and `plan-core.json`): DRY RUN OK, 0 failures,
  both.
- **Compute units** (`colab usage`): 154.61, 0 active assignments; no VM was opened.

What cannot be checked before the VM: the model's own text after any act; the setup on the VM (the build, the GGUF, the tokenizer);
the server with `-c 524288 -np 9` on the L4 (the smoke `sx` starts it first); the tool, fence and open arms (model code runs only on
the throwaway VM); the shim's C++ with real logits; the real tokenizer's BPE (the PC's stand-in encodes greedily); Colab's own calls
(no Colab call was made).

## 10. The rule of voice in this session

Every token MIP puts in this session's stages, by stage (registry `tools/igc/intervention_texts.py`, 52 entries; `KNOWN_FAILING`
empty): the pilot's control, tool and fence arms put nothing in the thinking; the convention arm puts its one first-person sentence;
p6 puts a system line (a comparison arm, labelled so); p5 `best` puts what the 2026-11-25 stack puts (computed values, the loop
closes; every fixed string of them in the registry), the convention sentence, the close of `--verified-candidate-close` (the close
alone) and the check opening of `--wrong-path check` (the model's own opener, or none, and the failing side with its values); `so`
puts the fence alone. The tool's and the runner's replies are the tool's
turn and stay plain: `[the run printed nothing]` (one statement in every arm since 2026-11-26; the old runner text "call your
function and print the result" is gone) and `no code parameter`. The route's final line (`The final answer is $\boxed{v}$.`) and the
fork stage's acts (the close, the fact line, the check line) pass; the wrong-path `sentence` variant is a comparison arm only. Changed
for the rule on 2026-11-26: `LOOP_VALUE` is `So ${expr} = {value}$.`; `CORRECTION` is outside every arm (kept unchanged for old
`--check-hand` replays). No gate flag set puts any of the changed strings, so the integration gate's stored-run comparisons are not
changed by them; a `--recorded` replay of an old `--loop-value` arm meets a put its trace does not hold.

---

# Colab session ที่สาม: แผน (2026-11-26 ยังไม่เปิด)

แผนแม่บท "งานถัดไป" ข้อ 2 (ส่วนที่ยังเปิด) และข้อ 4 (G9 pilot ความพร้อมใช้ของ Sandbox) ตามที่ master agent ตัดสินเมื่อ 2026-11-26 หลังแผนการช่วยกันสองฝ่าย
(`docs/plans/2026-11-26-mutual-support-plan.md` หมวด 2, 9.2, 9.3): ศูนย์กลางของ session คือ MATH pilot พร้อม arm ธรรมเนียมการเขียน ขั้น router ถ้า routing
mode merge แล้ว และ fork หนึ่งขั้นเป็นการทดสอบพฤติกรรมเท่านั้น กฎ: `AGENTS.md` "One Colab session carries every test that is ready", "The accelerator is
chosen by calculation", "How a test is run" (รายงาน 9 ข้อ), "Evidence before mechanisms" และคำตัดสินของผู้พัฒนา 2026-11-26 (`AGENTS.md` ที่ `adf6037`
ตั้งแต่ "What software can do at once, software does" ถึง "The model may be led to write its mathematics in a form MIP reads") ไม่มีอะไรในนี้ได้รันแล้ว
การเปิด session เป็นของผู้พัฒนา ฉบับสุดท้ายคืน 2026-11-26 (branch `cuda-mathbackend`): สิ่งที่สร้างและตรวจบน PC (หมวด 4 หมวด 9) ขั้นพร้อมงบและ
ทางเลือกแยก (หมวด 5) รายงาน 9 ข้อ (หมวด 7); ไฟล์ของ session อยู่ใน `C:\Users\top00\mip-work\l4-session3\`
**เปลี่ยน 2026-11-26 (คำถามของผู้พัฒนา คำตอบของ master agent อนุมัติแล้ว):** pilot เก็บ arm รายจุดไว้และเพิ่ม **p5 `best`** คือแบบที่ดีที่สุดของ
แต่ละจุดรวมกัน เทียบ control (หมวด 5 "arm รวม p5"); ทางเลือก p5 เดิม (ธรรมเนียมเป็นบรรทัด system) ตอนนี้คือ **p6**; `fb` รันบน bank ที่ผ่าน
ประตูใหม่ `forks-gated-r4.jsonl` (B 6, C 0) ตารางขั้น ตัวอ่านที่แต่ละขั้นใช้ (หมวด 0) งบ และรายงาน 9 ข้อ (หมวด 7) แก้ตามนี้แล้ว
**เปลี่ยน 2026-11-26 ภายหลัง (งานถัดไปข้อ 2-3 ของแผนแม่บท):** ขั้นแบบเบา `bx-*` ของ bed 2 เพิ่มในตารางขั้นเป็น **เสนอ รอรายงานเก้าข้อ**
(หมวด 5 "ขั้นที่เสนอของ bed 2"; ไม่อยู่ใน `plan.json` หรือ `plan-core.json`); หมวด 5 บอกว่า p5 วัดอะไร (วิจารณญาณของ MIP เอง) และว่าหลังอ่าน
p2-p4 การรวมถูกปรับเป็นแบบที่ดีที่สุดที่วัดได้ และวัดอีกครั้งใน session ถัดไปบนชุด frozen ที่จับใหม่
**เปลี่ยน 2026-11-26 คำตัดสินไม่ใช้ hint** (ผู้พัฒนา: "การแทรกแซงทุกอย่างทำใน token stream ของ MIP เราไม่ใช้ hint เลย เพราะพิสูจน์แล้วว่า
ทำให้แย่ลงและให้ผลไม่ดี"; ปรับในวันเดียวกัน: "เก็บไว้รอบนี้ เป็นการทดสอบซ้ำใน config ปัจจุบัน ก่อนตัดทิ้งถาวร"; แผนแม่บท "หลักยึด"): ไม่มี hint
ใดถูกรับเข้า General Style หรือ profile; session นี้เก็บแบบที่เป็น hint ไว้ **เฉพาะเป็น arm เปรียบเทียบที่มีป้าย ครั้งสุดท้าย**: p6 `convsys`
(`--write-convention system`), arm `sentence` ของ wrong path ใน fork bank (C มี 0 prefix ตั้งแต่ประตูใหม่ของรอบ 4 จึงไม่ได้รัน) และ
`bx-wp-sentence` ที่เสนอของ bed 2 block ที่บังคับเปิดด้วยประโยคไม่อยู่ในขั้นใด: ไม่ทดสอบซ้ำ ตัดพร้อม T26 หลังอ่าน session flag ของ hint
ถูกลบออกจากโค้ด (แผนแม่บท T26) ไม่ว่าผลเป็นอย่างไร เว้นแต่ arm ที่เป็น hint ชนะคู่ที่เป็น token stream เกิน noise ซึ่งจะรายงานผู้พัฒนาก่อน

## 0. หลังการตรวจรอบที่สอง (คืน 2026-11-26): หมวดนี้แทนที่ขั้น router และ gate ด้านล่าง

การตรวจจากภายนอกรอบที่สอง (G1-G14) พบ blocker บน `1323e69` ในตัวอ่านที่ตัดสินว่า software เขียนหรือรับรองคำตอบได้ และแสดงว่าการแก้ของรอบแรก
สี่ข้อ (R2, R7, R9, R12) แก้ตัวอย่าง ไม่ได้แก้ทั้งชั้น การแก้ grammar ของคำถามที่ปิดการยอมรับโดยโครงสร้าง และ mutation guard อยู่ใน
[`docs/detect.md`](../detect.md) "The question grammar" สิ่งที่เปลี่ยนใน session นี้:

- **ตัด `rt` และ `rc`** `rt` เขียน 96 คำตอบทันทีและไม่ generate อะไร: สิ่งที่มันแสดงคือการเขียนของ software เอง ซึ่ง PC คำนวณด้วยเส้นทางจริง
  (`route_at_start` ของ tir4b ตัวประเมินทั้งสอง ข้อความของคำถามเอง) และ exact scorer: **เขียน 48 จาก 48 แถวของ frozen10 ถูก 48**
  (`results/token-channel/router-frozen10-pc.txt` ผมรันเองบน tree นี้) ส่วนที่เหลือที่ขั้นสดจะตรวจ (กล่อง end of turn record การเริ่ม server)
  คือ flag set `system-route` ของ integration gate บน fake server ซึ่งรันบน PC `rc` (model ล้วนบน 15 แถวนั้น) **ไม่มี** ใน records ของ frozen10
  (มีแต่ arm CH คือ channel stack: ถูก 90 จาก 96 ตามกฎ 905,169 token; ตรวจแล้ว: `f10_full` มี `a` `a2` `a3` เป็น CH ทั้งหมด) ตัวเลขจึงไม่มีอยู่;
  แต่มันคือ model ล้วนบนการคำนวณคงที่ ซึ่ง PC layer รันได้โดยไม่เสีย compute unit ตั้งแต่ราว 2026-11-27 การเทียบของ router อยู่ที่นั่น
  รวมสองขั้นเป็นงบ 60 นาทีและสูงสุด 2.3 CU
- **`--system-route` (a) และ (b) ไม่อยู่ใน arm ที่วัดจนกว่ารอบการตรวจจะไม่พบ blocker** (เว้นแต่ผู้พัฒนาตัดสินเป็นอื่น): สองรอบติดกันพบ blocker
  ตรงที่ software เขียนพอดี การตรวจจากภายนอกรอบที่สามของ grammar มาก่อน (master plan "การตรวจจากภายนอกก่อนทุก session ที่ software
  เขียนคำตอบได้"; ส่วนต่างของ brief: `C:\Users\top00\AppData\Local\Temp\mip-review-brief-round3-delta.md`)
- **fork bank สร้างใหม่บนตัวอ่านที่แก้แล้ว** (`scripts/pc/fork_bank_1126.py`, `results/token-channel/fork-bank-1126.json`): B 21 -> 18 prefix
  (16 คำถาม; 6 จากคำตอบผิด 12 จากคำตอบถูก) C 2 เท่าเดิม สาม prefix เดิมของ B ไม่มี candidate ที่ checker รับรองว่าเป็นคำตอบทั้งหมดที่บรรทัดนั้นแล้ว
  (หนึ่งคือ `30436 + 1042/1159` ไม่ได้เขียนเป็นค่าแล้ว; อีกสองบรรทัดที่รับรองบรรทัดแรกย้ายไป) ชุดย่อยพฤติกรรมของ `fb` ตอนนี้ราว 98,000 token
  (B treat 23,291 ที่ 1 sample, C 4 x 18,718) `forks.jsonl` ของ session คือฉบับสร้างใหม่ (ฉบับเก่าเก็บเป็น `forks-1323e69.jsonl`) **รอบ 4 (MR-49): bank ผ่านประตูความไว้ใจใหม่: B 6 prefix (คำตอบถูกทั้งหมด) C 0; ไฟล์ prefix ของ session ตอนนี้คือ `forks-gated-r4.jsonl` (`check_forks` ปฏิเสธ `forks.jsonl` เดิม)**
  **ดังนั้น `fb` ตอนนี้วัดเพียง trade-off บนคำตอบที่ถูก** (B ทั้ง 6 prefix เป็นคำตอบถูก; C เป็น 0 พฤติกรรมของ wrong-path จึงไม่อยู่ในนั้น): การปิด
  ที่บรรทัดที่ตรวจแล้วรักษาคำตอบถูกให้ถูกหรือไม่ arm บน bank นี้: B `treat` (6 การต่อ 1 ตัวอย่าง) และ B `write` (ไม่มี token); C ไม่มี arm (launcher
  ข้ามชนิดที่ไม่มี prefix) ต้นทุน: ราว 5,000 token 2.3 นาที 0.09 CU ที่สมมุติฐานกลาง (สูง 0.14 CU) **คำแนะนำ: เก็บไว้** เป็นทางเลือกรองสุดท้าย:
  เป็นการอ่านเดียวของการปิดของ B บนคำตอบถูกที่จุดตัดคงที่ ในราคาไม่ถึงหนึ่งในสิบ CU; p5 วัดการปิดแบบสดบน MATH เทียบ control แต่ไม่จับคู่
  ขีดทิ้งได้ถ้า session ต้องสั้นที่สุด (`plan-core.json` ไม่มีทางเลือก)
- **ขีดจำกัด** (2026-11-26 พร้อม p5 `best`): `plan.json` (ทุกขั้น) 315 นาที 12.3 CU (งบขั้นรวม 318 นาที: deadline 310 นาทียังตัดขั้นสุดท้ายที่กำลัง
  รันเมื่องบทุกขั้นหมด); `plan-core.json` (s0, sx, p1-p5) 255 นาที 9.9 CU (งบ 238 นาที)

**แต่ละขั้นใช้ตัวอ่านใดแบบสด และเขียนคำตอบได้หรือไม่** (ไม่มีขั้นใดพึ่งตัวอ่านที่การตรวจสองรอบทำพัง):

| ขั้น | ตัวอ่านที่ใช้แบบสด | software เขียนคำตอบสุดท้ายได้หรือไม่ |
|---|---|---|
| s0 setup | ไม่มี (build ตรวจ stamp: `preflight_stamp.check` ซึ่งตอนนี้ปฏิเสธขั้นที่ข้ามทุกขั้น) | ไม่ |
| sx, p1 control | channel แบบบันทึกอย่างเดียว: stream detectors, unified detect, loop onset (อ่านอย่างเดียว), Sandbox gate (บันทึกจุด; อ่าน `question_read.read_exact` และ `enumeration_read` เพื่อบันทึกเท่านั้น) | ไม่ |
| p2 convention, p6 convention เป็น system line (arm เปรียบเทียบ ครั้งสุดท้าย (ไม่ใช้ hint)) | เหมือน p1 บวกประโยคหนึ่งประโยค (p2 steer เป็นบุรุษที่หนึ่ง p6 เป็นบรรทัด system; ไม่มีค่า) | ไม่ |
| p3 tool, p4 fence | เหมือน p1 บวกเส้นทาง tool หรือ fence (โค้ดของ model บน VM; ผลลัพธ์เป็นของโปรแกรม) | ไม่: model เขียนคำตอบ; ค่าจากโปรแกรมของ model เองคือ "guided by software" |
| p5 `best` (stack + แบบที่ดีที่สุดของแต่ละจุด) | เหมือน p1 บวกตัวอ่านและการใส่ของ stack 2026-11-25 (ตัวอ่าน `=` และ MathBackend, `question_read` สำหรับ question line, question quote, closed equation, algorithm tracker, การปิด loop) เส้นทาง fence (โค้ดของ model บน VM) ประโยคธรรมเนียม และตัวอ่านผู้สมัครพร้อม `candidate_check` และประตูความไว้ใจ (`--verified-candidate-close`, `--wrong-path check`: กระทำเฉพาะรูปที่ประตูไว้ใจ 'fixed arithmetic' หรือ 'linear equation' และเมื่อได้ใบอนุญาตของประตูเท่านั้น) | **ไม่** ใน `best`: การปิดปล่อยให้ model เขียนค่าของตัวเอง; **เฉพาะ `best-route`** (รันเฉพาะเมื่อการตรวจจากภายนอกรอบ 5 ไม่พบ blocker): `--system-route` เขียน (a) และ (b) ได้ผ่านประตูและตัวประเมินที่สอง |
| fb พฤติกรรม fork (ทางเลือก) | ไม่มีตัวอ่านคำถามแบบสด: B `treat` ใส่การปิดที่ prefix ที่ตัดบน PC; C ไม่มี prefix ตั้งแต่ผ่านประตูใหม่รอบ 4 | **ได้ เฉพาะ `write`**: ค่าที่เก็บใน bank บน 6 prefix ของ B (`forks-gated-r4.jsonl` แต่ละแถวประตูอนุญาต: `fork_probe.row_allowed`); ทุกค่าตรวจตอนสร้าง bank (sympy เทียบ gold และค่าแน่นอนของ `question_read.read_exact`: ตัวประเมินสองตัว) เป็นการคำนวณคงที่ของ DeepMind ที่มีใน record แล้ว ตรวจด้วยเครื่อง ไม่ใช่ด้วยมือ |
| so โค้ดของ model, fence อย่างเดียว (ทางเลือก สุดท้าย) | เหมือน p1 บวก `SandboxOpen` (การเปิดนับเมื่อถูกใช้จริงเท่านั้น ชั้นของ G11) | ไม่ |

มีเพียง p5 ที่รัน `--verified-candidate-close` และ `--wrong-path check` แบบสด จึงมีเพียง p5 ที่อ่านคำถามด้วย `candidate_check` และประตูความ
ไว้ใจระหว่าง session; `--system-route` (และ grammar คำถามของตัวประเมินที่สอง) เฉพาะใน `best-route` ตามเงื่อนไขของมัน ผลของ gate บน commit ที่ใช้สร้าง bundle บันทึกท้ายหมวดนี้เมื่อรันแล้ว

## 1. สิ่งที่เปลี่ยนบน PC ตั้งแต่ session ที่สอง (สร้างและทดสอบที่นี่ 2026-11-26)

ขั้น 2 ของ session L4 ที่สองถูกตัดด้วยขีดจำกัดของ session เมื่อจบ 7 จาก 8 คำตอบ `report.json` และ `signals.jsonl` หายไป คำตอบที่ 8
(`dm_div_big-565#0` ราว 70,300 token) ไม่เหลือข้อความเลย และขั้นนั้นต้องดึงด้วยมือ (`results/token-channel/session2-l4-2026-11-25.txt`)
ตอนนี้ (commit บน `worktree-agent-a6e6a66132244ed3c` ดูรายงาน):

- **tir4b เขียนผลไประหว่างทาง** (`tools/igc/run_writer.py`) ทุกการเขียนเป็นแบบ atomic (ไฟล์ชั่วคราวแล้ว rename) `records.json` และ
  `ids.jsonl` เขียนเมื่อคำตอบจบเหมือนเดิม ทุก `SNAPSHOT_S` = 60 วินาที (สองครั้งต่อการ poll ของ driver ที่ 120 วินาที) และเมื่อได้ SIGTERM:
  `report.partial.json` (เนื้อ report สุดท้ายเอง สร้างด้วยฟังก์ชันเดียวกัน บวก `partial`, `in_flight`, `waiting` และเมื่อถูกตัด `cut`),
  `signals.partial.jsonl` (สัญญาณของทุกคำตอบจนถึงตอนนั้น แต่ละบรรทัดมี `finished`), `inflight.jsonl` (token และข้อความจนถึงตอนนั้นของแต่ละ
  คำตอบที่ยังไม่จบ ใต้ channel ใช้ token ที่ shim สตรีมมาเมื่อมันนำหน้า driver เพราะ request เดียวยาวได้หลายหมื่น token) ไฟล์ partial ถูกลบเมื่อ
  เขียน `report.json` แล้ว โฟลเดอร์ของ run ที่จบจึงมีไฟล์ชุดเดิม มีชื่อของตัวเองเพราะการมีอยู่ของ `report.json` แปลว่า "run จบแล้ว" สำหรับ
  `tools/igc/answer_check.py`, `scripts/a100/watch9.sh` และ `scripts/colab/run_sandbox_available.sh`
- **ฝั่ง VM ตัดและแพ็ก** (`scripts/colab/vm_stages.py`) ขั้นหนึ่งมี `budget_min` ได้ เมื่อหมด ขั้นนั้นถูกตัด (`cut: budget`) แพ็ก และขั้นถัดไป
  เริ่ม ขีดจำกัดของ session (`session_s` ที่ driver ส่งมา หรือไฟล์ `CUT` ที่ driver เขียนเมื่อถึง deadline) ตัดขั้นที่กำลังรัน (`cut: session`)
  แพ็ก และไม่เริ่มขั้นใดหลังจากนั้น (`DONE` เป็น `cut <stage>`) การตัดคือ SIGTERM ไปที่ process group ของขั้น (tir4b เขียนสิ่งที่มี) แล้ว
  SIGKILL หลัง `CUT_GRACE_S` = 60 วินาที แพ็กบางส่วนของขั้นที่กำลังรัน (`<name>.partial.tar.gz`) เขียนใหม่ทุก `PARTIAL_PACK_S` = 300 วินาที
  (margin 5 นาทีของ driver) จึงมีแพ็กที่เก่าไม่เกินหนึ่ง margin เสมอแม้คำสั่งตัดของ driver จะหาย
- **driver ดึงขั้นที่ถูกตัดก่อนหยุด VM** (`scripts/colab/session_driver.py`) เมื่อถึง deadline มันเขียน `CUT` รอได้ถึง `CUT_WAIT_S` = 150
  วินาที (อ่านทุก 30 วินาที) ให้ขั้นจบและแพ็ก ดึงตามสภาพ (แพ็กหรือแพ็กบางส่วน และ `<name>.cut`) แล้วจึงหยุด VM รายงานสุดท้ายระบุทุกขั้นที่ถูก
  ตัด (budget หรือ session) หรือยังรันอยู่ พร้อมไฟล์ที่ดึงมา token ของขั้นที่ถูกตัดมาจาก `report.partial.json` และระบุว่าเป็น partial

ตรวจบน PC (llama-server ปลอม tokenizer แทน; ผมรันเอง): tree เก่า (`cab765c`) กับ tree นี้บนชุด flag `base` และ `all` ของ integration gate
และชุดสัญญาณ ได้ไฟล์ชุดเดียวกัน `ids.jsonl` และ `signals.jsonl` เท่ากันทุก byte `records.json` และ `report.json` เท่ากันยกเว้นคีย์เวลาของ
gate (`seconds`, `tool_seconds`, `slot`) เมื่อ snapshot ทุก 1 วินาที ไฟล์ partial ปรากฏระหว่าง run และหายไปตอนจบ ไฟล์สุดท้ายยังเหมือนเดิม
การตัดหลัง 20 วินาทีเหลือ `records.json` (จบ 2) `report.partial.json` (แถว detector 53 แถว จำนวนของ channel ชั้นคำตอบ) และ
`inflight.jsonl` (3 คำตอบที่กำลังรัน ข้อความ 9,486 ถึง 15,224 token ต่อคำตอบ)
integration gate ผ่านบน commit `b4a5e26` ของ branch นี้ (ผมรันเอง: 1,429 วินาที ทุกขั้น a1, a2, b0, b1, c8, ขั้น determinism และ 20 ชุด flag;
ห้า flag รันแต่ไม่ถูกกระตุ้นบนคำตอบที่เก็บไว้: `--closed-equation`, `--factor-fact`, `--sandbox-gate`, `--wrong-path` ทั้งสามค่า)

## 2. คำตอบที่วิ่งไม่หยุด: ทางเลือกให้ผู้พัฒนา (ไม่ได้สร้างอะไรที่จบคำตอบ)

กรณี: `dm_div_big-565#0` วิ่งถึงราว 70,300 token ใน 53 นาที (ตอนท้ายรันอยู่คนเดียว 29 tok/s ที่ context 70k) คำตอบเดียวกันจบที่ 10,685
token เมื่อบ่ายวันก่อน และ sample อีกตัวของแถวเดียวกันจบที่ 4,365 ข้อความของมันไม่ถูกบันทึก จึงไม่รู้ว่ามันทำอะไรอยู่ (`inflight.jsonl` จะ
แสดงในครั้งหน้า) `AGENTS.md`: context เต็มทุกรอบ ห้าม `--max-tokens` (เพดานทำให้ "จะตอบได้ที่ 90k" กับ "loop ตลอดไป" กลายเป็นการจบแบบเดียวกัน)

| ทางเลือก | ทำอะไร | ต้นทุน | เข้ากับ "ห้าม --max-tokens" ไหม |
|---|---|---|---|
| (ก) budget ของขั้น (สร้างแล้ว) | ขั้นถูกตัดที่ `budget_min` ทุกคำตอบของขั้นที่ยังรันถูกตัดด้วย ข้อความแต่ละคำตอบเก็บไว้ (`inflight.jsonl`) คำตอบที่จบนับไว้ (`report.partial.json`) | คำตอบที่รันอยู่ตอนตัดไม่มีตอนจบ ในขั้นแบบคู่ ทั้งสอง arm ถูกตัดที่เวลาเดียวกัน คู่ที่เสียจึงไม่ใช่แถวเดียวกันในแต่ละ arm ไม่มีอะไรใน tir4b เปลี่ยน | ได้: ไม่มีคำตอบใดถูกจำกัด ขั้นต่างหากที่ถูกจำกัด การตัดบันทึกเป็นการตัด ไม่ใช่ `length` |
| (ข) รายงานอย่างเดียว | tir4b พิมพ์และบันทึก (ใน `report.partial.json`) คำตอบที่เกินจำนวนเท่าของ token ยาวสุดในบันทึกของแถวนั้น (ค่าที่กำหนดก่อน run เช่น 4 เท่า ที่มาคือบันทึก) | ไม่มี ไม่ประหยัดเวลา | ได้ |
| (ค) ขอบต่อคำตอบที่มีการจบของตัวเอง | คำตอบที่เกินจำนวนเท่านั้นจบเป็น `runaway` (ไม่ใช่ `length`) ข้อความเก็บไว้ ให้คะแนนผิด รายงานแยก | เป็นเพดานในอีกชื่อ: "จะตอบได้ที่ 90k" กลายเป็น `runaway` ขอบขึ้นกับประวัติของแถว (แถวใหม่ไม่มี) ผลบวกหรือลบบนแถวเหล่านั้นจึงไม่ใช่ของ model | ไม่: ต้องให้ผู้พัฒนาตัดสิน |
| (ง) ถือเป็น loop ชนิดหนึ่ง | ถ้าข้อความเป็น token run (เช่นทศนิยมซ้ำที่เขียนออกมาทีละหลัก แบบที่ `9520` จบกลางหลักที่ซ้ำ) ตัวตรวจ `token_run` (นับอย่างเดียววันนี้ `tools/igc/loop_onset.py`) กับคาบของทศนิยมซ้ำ (รู้จากการหาร I2) ให้ loop ชนิดของตัวเองพร้อมตัวปิดของตัวเอง (`AGENTS.md`: loop แต่ละชนิดมีการจัดการของตัวเอง) | การสร้าง replay และ fork test ขอบเขตยังไม่รู้จนกว่า `inflight.jsonl` จะแสดงว่า 70k token นั้นคืออะไร | ได้: ทำเมื่อตรวจพบ loop เหมือนการปิด loop |
| (จ) ต่อคำตอบที่ถูกตัดทีหลัง | ข้อความของคำตอบที่ถูกตัด (`inflight.jsonl`) เป็น prefix ของ fork และต่อในขั้นหลัง (fork_probe) | เป็นการต่อของอีก run (path noise จากจุดตัด) ระบุไว้ | ได้ |

แผนด้านล่างใช้ (ก) อย่างเดียว และ (ข) เป็นการอ่าน `inflight.jsonl` หลัง session (ค) ผู้พัฒนาตัดสินไม่ใช้ (2026-11-26: ไม่จำกัด token ของคำตอบ budget ของขั้นและชนิดของ loop จัดการคำตอบที่วิ่งยาว) (ง) รอข้อความ

## 3. session นี้มีไว้ทำอะไร (การตัดสินของ master agent 2026-11-26)

แผนการช่วยกันสองฝ่าย (`docs/plans/2026-11-26-mutual-support-plan.md` หมวด 2, 9.2, 9.3) พบว่าคำตอบผิดทุกข้อในบันทึกที่กลไกฝั่ง model เข้าถึงได้
อยู่บนโจทย์ที่เป็นการคำนวณตายตัวเดียว ซึ่งตอนนี้ router (ชั้น 0: software ตอบทันทีก่อนการคิด) รับไปก่อน บนแถวเหล่านั้นขอบเขตของบรรทัดปิด การปิดเมื่อค่า
ผู้สมัครผ่านการตรวจ และบรรทัดทางผิด ลดเป็น 0 หลักฐานที่สำคัญต้องมาจากโจทย์ MATH ดังนั้น:

- **ศูนย์กลางของ session คือ MATH pilot** (G9 และ P2): MATH-500 ระดับ 1-4 จำนวน 20 ข้อ สี่ arm (control, `--sandbox-available tool`,
  `--sandbox-available fence`, `--write-convention think`) แต่ละ arm 8 คำตอบพร้อมกัน เปิด channel และสัญญาณของ engine pilot จึงทำงานเชิงกลไกที่การรัน
  ขั้น 2 ใหม่ตั้งใจทำไปด้วย (service ภายใต้ 8 คำตอบพร้อมกัน การเขียน records ระหว่างทางบน VM และ `no plan for slot` เทียบกับจำนวน ask ที่นับได้)
- **ตัดการรันขั้น 2 ใหม่บนแถว `div_big` ออกจากการเป็นขั้นของตัวเอง** เหตุผล: 4 โจทย์ของมันเป็นการคำนวณตายตัวที่ router ตอบก่อนการคิดแล้ว สิ่งที่มัน
  จะแสดงเรื่องบรรทัดปิดหรือตัวคำนวณสองตัวจึงไม่ไปถึงคำตอบผิดใดอีก และงานเชิงกลไกของมัน pilot ที่ 8 คำตอบพร้อมกันรับไปแล้ว การทำซ้ำ 1a (`s1c`) ก็ตัด
  ด้วย: session ที่สองแสดงแล้วว่า 1a ซ้ำตัวเองข้าม VM สองเครื่อง
- **ขั้น router** (routing mode merge แล้ว `80f2458` และผ่าน gate): แถวการคำนวณตายตัวของ frozen10 ที่ software ตอบทันที (ทั้ง 48 คำนวณบน PC;
  หมวด 4) เทียบ model ล้วนบน 15 แถวในนั้น
- **fork หนึ่งขั้นเล็ก เป็นการทดสอบพฤติกรรมเท่านั้น** (ไม่ใช่การวัดผลได้ ต้นทุนแยกให้ผู้พัฒนาขีดทิ้งได้): model ยอมรับการปิดเมื่อค่าผู้สมัครผ่านการตรวจ
  หรือไม่ และบรรทัดทางผิดทั้งสามแบบทำให้เกิดการตรวจซ้ำหรือ loop หรือไม่
- **ช่วงคิดของ pilot คือแหล่งแรก** ของขอบเขตการอ่าน setup ของ model, software แก้ setup นั้น, anchor และความแม่นของประตู Sandbox บน MATH (หมวด 6
  ระบุว่า PC อ่านอะไรหลังจากนั้น และ records ต้องเก็บอะไร)

**การรายงานทุกขั้น** (คำตัดสิน 2026-11-26): ผลคือของระบบ (model + MIP) ไม่เรียกว่าของ model; ชั้นของแต่ละคำตอบ (ของ model เอง; software นำ;
software เขียน แยกเป็น "ค่าของ model ที่ตรวจแล้ว" กับ "การคำนวณของ software เอง") ให้ไว้ข้าง ๆ เป็นการวินิจฉัยว่าส่วนไหนทำอะไร ไม่ใช่ข้อจำกัด; และ
ต้นทุน token และวินาที ให้ไว้ข้างคำตอบถูก (ต่อ arm: คำตอบถูก token รวม มัธยฐาน token ต่อคำตอบ วินาทีจริง วินาทีต่อคำตอบ) คำตอบผิดที่ software
เขียนหยุดกลไกที่เขียนมัน

## 4. ความพร้อม: สิ่งที่เป็นจริงบน PC ก่อนเปิด VM (ฉบับสุดท้าย คืน 2026-11-26 branch `cuda-mathbackend`)

1. **integration gate บน commit ที่ใช้สร้าง bundle** (`scripts/pc/integration_gate.py --fresh` ให้ checkout ของ llama.cpp และ shim harness
   ครบ a2 "patch applies" และ b1 "harness" จึงรัน): ทุกขั้น stack, flag ใหม่ทีละตัว, `all-route` (ทุก flag พร้อม `--system-route`),
   `all` (ทุก flag โดยไม่มีมัน ข้อกำหนดทุกข้อคงอยู่), ขั้นความซ้ำได้ และชุด record-only สามชุดของ pilot log อยู่ที่
   `C:\Users\top00\mip-work\l4-session3\gate.log` stamp `out/preflight-stamp.json` เดินทางไปใน bundle และ smoke_l4 ปฏิเสธขั้นที่ flag
   ไม่ตรงกับชุดใดใน stamp (หมวด 9 บันทึกการรัน)
2. **patch ไม่เปลี่ยน จึงไม่มี Gate 1 และ build เดียว** `git log 311e988..HEAD -- third_party/llama.cpp/mip-channel.patch` ว่างบน tip
   สุดท้าย patch คืออันที่ Gate 1 ผ่าน 6 จาก 6 เมื่อ 2026-11-26 (sha256 ขึ้นต้น `5d9fe2cc2d7f9abf` LF ล้วน) ขั้น `s0` build เฉพาะ
   build ของ MIP (`SKIP_STOCK=1`) และหยุด session ถ้า prefix ไม่ตรง (`stage0.py`)
3. **สร้างและ merge ตั้งแต่ร่างแรก** (แต่ละอันพร้อมการทดสอบ รันบน PC):
   - **`--system-route`** (merge ที่ `80f2458`): (a) โจทย์ที่เป็นการคำนวณตายตัวเดียว ซึ่ง `question_read.read_exact` อ่านได้แน่นอน และ
     `candidate_check` อ่านแบบเดียวกัน (ไม่มีสัญกรณ์สองความหมาย ไม่มีคำที่อาจเปลี่ยนสิ่งที่ถาม) software ตอบทันทีโดยไม่คิด: ช่วงคิดปิดว่าง
     และกล่องคำตอบถือค่า เขียนเฉพาะเมื่อตัวคำนวณที่สอง (`second_eval.confirm`) เห็นตรงกัน (ชั้น: software เขียน "การคำนวณของ
     software เอง"); (b) ค่าผู้สมัครที่ model ระบุในช่วงคิดและการตรวจแบบแน่นอนรับรองว่าครบทั้งคำตอบ ถูกเขียนเป็นคำตอบสุดท้าย (software
     เขียน "ค่าของ model ที่ตรวจแล้ว") ผ่านตัวคำนวณที่สองเช่นกัน; (c) คำตอบสุดท้ายที่การตรวจแบบแน่นอนพิสูจน์ว่าผิดถูกส่งกลับเข้าช่วงคิด
     พร้อมบรรทัดข้อเท็จจริง ไม่เกิน `ROUTE_RETURNS` = 2 ครั้ง ถูกปฏิเสธถ้าไม่มี `--channel --stream-detect` การปฏิเสธหรือการอ่านที่ถูก
     ปฏิเสธทุกครั้งปล่อยโจทย์ให้ model และถูกนับ
   - **ข้อยกเว้นของ gate ตรวจทานแล้ว** (`a682810`): ชุด `--system-route` ไม่ต้องมีช่วง "answer close" และ "stream action" อีก ซึ่ง
     route (a) ตัดออกบนคำตอบที่เก็บไว้ที่เป็นการคำนวณตายตัว ข้อกำหนดอื่นคงอยู่ทั้งหมด พบว่ากว้างกว่านั้น (`all` มี route ด้วย ชุดรวม
     จึงเสียข้อกำหนดทั้งสอง) และแก้แล้ว (`7d59518`): route รันเดี่ยวและใน `all-route`; `all` ไม่มี route และคงข้อกำหนดทุกข้อ
   - **กฎของน้ำเสียงถูกใช้** (`02bd8bc`; หมวด 10): `KNOWN_FAILING` ว่าง
   - **arm ของขั้นสุดท้าย** `open` ใน `run_sandbox_available.sh` (`--execute --sandbox-open force`) และ `MODE=behaviour` ของตัวเรียก
     fork (arm, ตัวอย่าง และ slot แยกตามชนิด; `NP` ตอนนี้มี slot ให้ทุกคำตอบที่บินอยู่: โหมด full เคยวาง 12 คำตอบบน 9 slot) (`21142e3`)
   - **การตรวจทานอิสระ 2026-11-26 ข้อค้นพบ R1 ถึง R20 แก้แล้ว** (`cdecf29`, `bb2a671`; `tools/test_review_1126.py` 20 การทดสอบ ผ่าน
     ทั้งหมด; `tools/test_review_1126_classes.py` กรณีที่สร้างขึ้นต่อชั้นของ blocker พร้อม oracle ที่ไม่ใช่โค้ดที่ทดสอบ) blocker: บรรทัดอื่น
     ของโจทย์ไม่ถูกทิ้งอีก (ตัดเฉพาะบรรทัดรูปแบบคำตอบ บรรทัดอื่นใดทำให้ปฏิเสธการอ่าน); จำนวนคละ `1\frac{1}{2}` และ `-\frac{1}{2}^2`
     ถูกปฏิเสธ (สองความหมาย); จุลภาคนับเฉพาะในกลุ่มสามหลักที่ถูกต้อง; ตัวคำนวณที่สองอ่านข้อความของโจทย์เองด้วยเส้นทางของตัวเองก่อนการ
     เขียนทุกครั้ง (สิ่งที่ตัวอ่านสองตัวใช้ร่วมกันตอนนี้: ข้อความโจทย์และข้อความของค่า ไม่มีอย่างอื่น); เงื่อนไขถูกประเมินตามที่เขียนที่ค่า
     ผู้สมัครก่อนคำตัดสินว่าจริงทุกครั้ง หมวด 9 ระบุทุกข้อ
   - **ตัวคำนวณที่สองกว้างขึ้น** (merge ที่ `4907f20`): surd แบบแน่นอน `mod` ที่มีเครื่องหมายลบหน้าตัวแรก congruence พร้อม modulus และ
     `E \approx d`
4. **ส่วนของ router ที่ software ตัดสินเองล้วน คำนวณบน PC** (ไม่มี model; ฉันรัน `route_at_start`, `route_read` และ `final_write_ok`
   ของ tir4b เอง โดยตัวคำนวณที่สองอ่านโจทย์ด้วยเส้นทางของตัวเอง และตัวให้คะแนนแบบแน่นอน บน 48 แถวของ frozen10 บน tree สุดท้าย):
   route (a) ตอบ **48 จาก 48 แถวทันที** (dm_div_big 15, dm_mixed_longer 15, dm_mul_div_longer 15, dm_simplify_surd 3; แถว surd
   ตั้งแต่ตัวคำนวณที่สองอ่าน surd ได้ `4907f20`) และ **ค่าที่เขียนทั้ง 48 ถูกตามตัวให้คะแนนแบบแน่นอนเทียบเฉลย** route (a) อ่านเฉพาะโจทย์
   ผลนี้จึงจริงทุก seed: บน VM ขั้นนี้เขียนทั้ง 96 คำตอบโดยไม่ generate ก่อนการแก้ของการตรวจทานและ merge: 45 จาก 48 (แถว surd ถูก
   ปฏิเสธ) ถูกทั้งหมด บน 200 โจทย์ MATH-500 ของ census และชุด held-out route (a) เขียน 2 (ชุดละ 1) ถูกทั้งสอง ทั้งก่อนและหลัง ขั้นบน VM
   ตรวจการเขียนตั้งแต่ต้นจนจบ (tokenizer จริง กล่อง record การเริ่ม server) ใช้ราวหนึ่งนาที
5. **ไฟล์ของ session** (`C:\Users\top00\mip-work\l4-session3\` นอก repository): `bundle.tar.gz` (tree ที่ commit แล้วที่ `BUNDLE_COMMIT`
   ด้วย `git archive` LF ตามที่เก็บ patch LF ล้วน; บวก `BUNDLE_COMMIT` และ `out/preflight-stamp.json`; ไม่มี `.env` ไม่มีกุญแจ ไม่มีไฟล์
   แถว), `BUNDLE_COMMIT`, `stage0.py`, `mkplan.py` -> `plan.json` (ทุกขั้น) และ `plan-core.json` (ไม่มีทางเลือก; ทั้งสองมี p5 `best`;
   `mkplan.py --best-route` เขียนด้วย `best-route` เฉพาะเมื่อการตรวจรอบ 5 ให้ผลนั้น), `pilot.jsonl` (20) และ `smoke.jsonl` (2 แถวแรก),
   `router.jsonl` (48 ของ frozen10 จาก `rows-a`, `rows-a2`, `rows-a3`), `rc.jsonl` (15 ตามกฎด้านล่าง; ทั้งสองไม่ใช้แล้วตั้งแต่ตัด `rt` และ `rc`),
   `forks-gated-r4.jsonl` (bank ที่ผ่านประตูใหม่รอบ 4: prefix B 6, C 0; `forks.jsonl` เดิม 20 แถว `check_forks` ปฏิเสธ), `dryrun.py` และผลของมัน,
   `gate.log`, log ของชุด unit test `python scripts/pc/session3_uploads.py --rows <folder> --bundle <folder>/bundle.tar.gz --fork-bank
   <folder>/forks-gated-r4.jsonl` ออก 0 (โดย `PYTHONPATH` เป็น checkout; ตรวจ 2026-11-26 โดยไม่มี `--bundle`: แถวและ bank ผ่าน)
6. **ทุกขั้น dry-run บน PC** (`dryrun.py plan.json --commit <BUNDLE_COMMIT>`): `bash -n` ของทุกคำสั่ง; บรรทัด tir4b ของทุก arm ของ pilot
   ของ control ของ router และของขั้นสุดท้าย (จาก `DRY_RUN=1` ของตัวเรียก) ผ่าน argparse ของ tir4b และการปฏิเสธที่ run() ทำก่อน
   (`write_convention`, `sandbox_available`, `stream_flags`); ทุกบรรทัด fork_probe ของ `fb` ผ่าน argparse และอ่าน bank ได้; flag ของขั้น
   router (stack บวก `--system-route`) ผ่าน argparse และตรวจกับ stamp ของ commit ของ bundle; `stage0.py` compile ได้ สิ่งที่ตรวจไม่ได้
   ก่อน VM: หมวด 9
7. **ยอดคงเหลือ:** 154.61 CU ตามบันทึก (2026-11-26) master agent อ่าน `colab usage` และบอกผู้พัฒนาก่อนเปิด VM (ไม่ได้รันที่นี่: ไม่มีการ
   เรียก Colab ใดเลยสำหรับแผนนี้)

## 5. session ทีละขั้น

| # | ขั้น | อะไร | งบ | ไปต่อเมื่อ | หยุด session เมื่อ |
|---|---|---|---|---|---|
| s0 | setup | แตก bundle; ตรวจ stamp กับ `BUNDLE_COMMIT`; ตรวจ prefix ของ patch; `SKIP_STOCK=1 MIP_PATCH=... setup_l4.sh` (build ของ MIP, GGUF, tokenizer); `bin-mip/llama-server --version` | 25 นาที | ออก 0 | ล้มเหลวใด ๆ |
| sx | smoke ของ pilot | `CHANNEL=1 ARMS="control convention tool fence best" ROWS=smoke.jsonl INFLIGHT=2`: 5 arm ทีละ arm บน 2 แถว แต่ละ arm เริ่ม server เอง (`best-route` แทน `best` ตามเงื่อนไขของมัน) | 38 นาที | `report.json` 5 ไฟล์ ไม่มี traceback ไม่มีอะไรถูกปฏิเสธ | ล้มเหลวใด ๆ: pilot จะล้มแบบเดียวกัน |
| p1 | pilot, control | `CHANNEL=1 ARMS=control`: 20 แถว x 1 seed, 8 คำตอบพร้อมกัน | 35 นาที | เสมอ (การตัดตามงบไม่ใช่ความล้มเหลว) | tir4b ออกไม่เป็นศูนย์เอง |
| p2 | pilot, convention | `ARMS=convention`: เหมือนกัน `--write-convention think` | 35 นาที | เหมือน p1 | เหมือน p1 |
| p3 | pilot, tool | `ARMS=tool`: เหมือนกัน `--sandbox-available tool` (โค้ดของ model บน VM) | 35 นาที | เหมือน p1 | เหมือน p1 |
| p4 | pilot, fence | `ARMS=fence`: เหมือนกัน `--execute --sandbox-available fence` (โค้ดของ model บน VM) | 35 นาที | เหมือน p1 | เหมือน p1 |
| p5 | pilot, `best` (รวม) | `ARMS=best`: แถว seed และ sampling เดียวกับ p1, stack 2026-11-25 + `--write-convention think` + `--execute --sandbox-available fence` + `--verified-candidate-close` + `--wrong-path check` (โค้ดของ model บน VM); แบบ `best-route` (+ `--system-route`) เฉพาะเมื่อการตรวจจากภายนอกรอบ 5 ไม่พบ blocker (`mkplan.py --best-route`) | 35 นาที | เหมือน p1 | เหมือน p1 |
| ~~rt~~ | ~~router~~ | **ตัดออก (หมวด 0)**: คำนวณบน PC แทน เขียน 48 จาก 48 ถูก 48 | - | - | - |
| ~~rc~~ | ~~control ของ router~~ | **ตัดออก (หมวด 0)**: model ล้วนบนการคำนวณคงที่อยู่ที่ PC layer | - | - | - |
| p6 | ทางเลือก: ธรรมเนียมเป็นบรรทัด system, arm เปรียบเทียบ ครั้งสุดท้าย (ไม่ใช้ hint) | `ARMS=convsys`: 20 แถว x 1 seed, `--write-convention system` (arm เปรียบเทียบที่มีป้าย; ตัดหลังจากนั้น T26) | 35 นาที | เสมอ | - |
| fb | ทางเลือก: พฤติกรรมหลัง fork (trade-off บนคำตอบถูก) | `run_fork_bank_1126.sh MODE=behaviour FORKS=/content/forks-gated-r4.jsonl`: B treat และ write บน 6 prefix x 1; C ไม่มี (0 prefix) | 10 นาที | เสมอ | - |
| so | ทางเลือก: โค้ดที่ model เขียน มีแต่ fence (สุดท้าย) | `CHANNEL=1 ARMS=open`: 20 แถว x 1 seed, `--execute --sandbox-open force` | 35 นาที | - | - |
| bx-control | เสนอ (bed 2, T24) รอรายงานเก้าข้อ | 40 แถวของ bed 2 (`results/bed2/ids-1126.json`) x 1 seed, control (channel แบบบันทึกอย่างเดียวเหมือน p1) | ประมาณ ~2.6 CU มัธยฐาน ~5.4 p90 | - | - |
| bx-vcc | เสนอ เหมือนข้างบน | แถวเดียวกัน `--verified-candidate-close` | ประมาณเหมือนข้างบน | - | - |
| bx-wp-check | เสนอ เหมือนข้างบน | แถวเดียวกัน `--wrong-path check` | ประมาณเหมือนข้างบน | - | - |
| bx-wp-sentence | เสนอ เหมือนข้างบน; arm เปรียบเทียบ ครั้งสุดท้าย (ไม่ใช้ hint) | แถวเดียวกัน `--wrong-path sentence` (arm เปรียบเทียบที่มีป้ายเคียง bx-wp-check; ตัดหลังจากนั้น T26) | ประมาณเหมือนข้างบน | - | - |
| bx-conv | เสนอ เหมือนข้างบน | แถวเดียวกัน `--write-convention think` + `--verified-candidate-close` + `--wrong-path check` | ประมาณเหมือนข้างบน | - | - |

ตัวรัน (`vm_stages.py`) เริ่มขั้นถัดไปเฉพาะเมื่อขั้นก่อนออก 0 หรือถูกตัดตามงบของตัวเอง ความล้มเหลวหยุดทุกขั้นหลังมัน **ลำดับ:** setup หยุดได้ทุกอย่าง;
smoke หยุด pilot ได้; สี่ arm ของ pilot มีงบเท่ากัน การตัดจึงปฏิบัติต่อทุก arm เหมือนกัน และ arm ที่ไม่มีโค้ดของ model (control, convention) มาก่อน
arm ที่มี (tool, fence); p5 `best` มาหลังสี่ arm รายจุด (มันมีทุกจุด ความล้มเหลวของการรวมต้องไม่ทำให้เสีย arm เหล่านั้น); ทางเลือกอยู่
ท้าย `so` ท้ายสุด (คำตัดสินของผู้พัฒนา: "โค้ดที่ model เขียนหนึ่งขั้นบน VM ถัดไป ท้ายสุดของ session มีแต่ fence"; p3 และ p4 คงที่ ตัดสิน 2026-11-26)
การขีดทิ้งทางเลือกคือเอามันออกจากแผน (`plan-core.json` ไม่มีเลย) ไม่มีอะไรก่อนหน้าเปลี่ยน

**flag ของทุก arm ของ pilot** (นอกจากของ harness: `--rows`, `--samples 1 --seed 1`, `--live 8`, `--ids`, `--exact-score`, `--channel-port
8095`): channel แบบบันทึกอย่างเดียว `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate` และไม่มีอะไรที่ใส่หรือ steer ยกเว้น
ประโยคเดียวของ arm convention; server พร้อม `MIP_CHANNEL`, `MIP_CHANNEL_SIGNALS=tokprob,cand`, `MIP_CHANNEL_TOKPROB_K=4` control จึงยังเป็น
"model ล้วน" ในสิ่งที่มันอ่านและเขียน (ตรวจบน fake server: หมวด 9) และ arm ต่างกันเฉพาะการเปลี่ยนของ G9 หรือ X8 stack ที่ใส่/steer ไม่ขี่ไปบน
arm ของ pilot: ไม่เช่นนั้น control จะไม่ใช่ model ล้วน และคำถามของ pilot จะปนกับของ stack

**ธรรมเนียมการเขียน ในน้ำเสียงของ model เอง** (`AGENTS.md` "The model may be led to write its mathematics in a form MIP reads", "An
intervention is written as the model's own thinking" และ "The rule of voice") กำหนดก่อนมีผลใด ๆ (`tir4b.WRITE_CONVENTION_THINK`):

> I will write each relation on its own line in LaTeX, introduce each unknown with "Let $x$ = ...", and state each result as $x = v$.

ถูก steer เป็นบรรทัดแรกของช่วงคิด model เขียนต่อจากมัน ไม่มีป้ายในข้อความ record เป็นตัวบอก (`steered value` ที่ `what` คือ `write convention`)
มันไม่มีค่า ชั้นของคำตอบจึงไม่ถูกแตะ arm เปรียบเทียบ p6 ใส่ธรรมเนียมเดียวกันเป็นบรรทัด system (`tir4b.WRITE_CONVENTION_SYSTEM`) ทั้งสองไม่
เอ่ยถึงวิธีหรือชนิดโจทย์ ประตู: เทียบ control บนแถวและ seed เดียวกัน ไม่มีคำตอบถูกกลายเป็นผิดเกิน noise และรายงาน coverage ของตัวอ่านบนช่วงคิด
ไว้ข้าง ๆ; 20 x 1 แสดงการเสียได้หลายแถว ไม่ใช่การเสียเล็กน้อย

**arm รวม p5** (คำถามของผู้พัฒนา 2026-11-26 "ทดสอบทีละจุดหรือรวมทั้งหมด"; คำตอบของ master agent อนุมัติแล้ว): ทดสอบแต่ละจุดแยกเพื่อเลือกแบบที่ดี
ที่สุด (p2 ธรรมเนียม, p3 และ p4 สองโหมดของ Sandbox; แบบของ B และ C จากการทดสอบของมันเอง) แล้วรวมแบบที่ดีที่สุดของแต่ละจุดและวัดการรวม
เทียบ control เพราะจุดต่าง ๆ มีปฏิกิริยาต่อกันได้ (บรรทัดธรรมเนียมอาจเปลี่ยนสิ่งที่ตัวอ่านผู้สมัครอ่าน; ผลของ block อาจกลายเป็นผู้สมัคร; การปิดอาจตัด
block ให้สั้น) p5 `best`: stack 2026-11-25 (`smoke_l4.STACK` stack ใส่/steer ของทุก arm channel ตั้งแต่รอบ 10) + `--write-convention think` +
`--execute --sandbox-available fence` (fence ไม่ใช่ tool: turn ของ tool ปิดช่วงคิด ซึ่งการปิดและการถอยของ wrong-path ทำงานอยู่ภายใน) +
`--verified-candidate-close` + `--wrong-path check` (แบบ General Style ของ C) แถว seed และ sampling เดียวกับ p1 `best-route` เพิ่ม
`--system-route` และรันเฉพาะเมื่อการตรวจจากภายนอกรอบ 5 ไม่พบ blocker (สองรอบติดกันพบ blocker ตรงที่ software เขียน; T21, T22): แผนสร้างด้วย
`mkplan.py` สำหรับ `best` และ `mkplan.py --best-route` เฉพาะเมื่อมีผลนั้น `tir4b.write_convention` ตอนนี้ยอม `think` คู่กับ `--sandbox-available`
(system turn ยังเป็นของ availability; `system` คู่กับมันยังถูกปฏิเสธ) gate รัน arm นี้โดยไม่มี fence บน PC (`pilot-best`, `pilot-best-route` ใน
`smoke_l4.PILOT_ARMS`); fence รันโค้ดของ model บน VM เท่านั้น เหมือน `pilot-fence` อ่านเทียบ p1: คำตอบถูกต่อชั้น (ของ model เอง; software นำ;
software เขียน เฉพาะใน `best-route`) ถูกกลายเป็นผิดและผิดกลายเป็นถูก ค่าของทุกการแตะตรวจซ้ำ และข้าง ๆ คือ arm รายจุด ซึ่งบอกว่าความต่างมา
จากจุดใด 20 x 1 แสดงการเสียได้หลายแถว ไม่ใช่การเสียเล็กน้อย: ไม่อ้างผลได้จากมัน

**p5 วัดอะไร** (2026-11-26): MIP ตัดสินเลือกระหว่างส่วนประกอบของตัวเองในทุกขั้นอยู่แล้ว (`Arbiter` ใน `tools/igc/stream_detect.py`: หนึ่ง
การกระทำต่อขั้น ลำดับที่ตัดสิน 2026-11-26 ไม่ตัดกลางค่า) และทุกการกระทำบนคำตอบผ่านจุดผ่านเดียว (ประตูความไว้ใจ `Rollout.gate`) p5 จึงวัด
วิจารณญาณของ MIP เอง (ลำดับของ arbiter ที่เขียนไว้ ยังไม่เคยวัด) บนข้อความจริงของ model ไม่ใช่กลไกที่ไม่ประสานกัน **หลัง session**
(แผนการทดสอบของผู้พัฒนา): อ่าน p2-p4 เทียบ p1 เพื่อเลือกแบบที่ดีที่สุดของแต่ละจุด แล้วปรับการรวมเป็นแบบที่ดีที่สุดที่วัดได้ และวัดอีกครั้ง
เทียบ control ใน session ถัดไปบนชุด frozen ที่จับใหม่ (แผนแม่บท งานถัดไปข้อ 5)

**ขั้นที่เสนอของ bed 2 `bx-*`** (แผนแม่บท T24; **เสนอ รอรายงานเก้าข้อ** ไม่อยู่ในไฟล์แผนใด) เหตุผล: บน MATH กลไกใต้ประตู
(`--verified-candidate-close`, `--wrong-path`, `--system-route`) ลงมือได้บน 0 โจทย์ เพราะไว้ใจเพียง 'fixed arithmetic' และ 'linear equation'
bed 2: DeepMind `linear_1d` 20 + เลขคณิตตายตัว 20 แถว (seed 1126 ตัด id ที่เคยเห็น 368 ตัว; `scripts/pc/bed2_rows.py`, `results/bed2/`); บน PC
หลัง grammar แบบข้อความล้วน (T23) แถวเชิงเส้นอ่านเป็น 'linear equation' 20 จาก 20 แถวเลขคณิตตอบโดย route (a) 20 จาก 20 ทุกค่าเท่าเฉลย
แบบเบา: 1 seed, arm `b-control`, `b-vcc`, `b-wp-check` และ `b-conv` (`--write-convention think` คู่กับการปิดและ wrong path: ธรรมเนียมขยาย
สิ่งที่ตัวอ่านอ่านในช่วงคิด; reach ข้างบนนับเฉพาะฝั่งโจทย์) ต้นทุน **เป็นการประมาณ**: จาก token ที่เก็บของ frozen10 arm ของ 40 แถว x 2 seed
ราว 5.2 CU มัธยฐาน 10.7 ที่ p90 (ตระกูล `linear_1d` และ interpolate ยังไม่ได้วัด ใช้ตัวเลขของตระกูลที่ยาวกว่า จึงน่าจะสูงเกิน); ที่ 1 seed
ราวครึ่งหนึ่ง ~2.6 / ~5.4 CU ต่อ arm, ~10.4 / ~21.4 CU สำหรับทั้งสี่ ซึ่งเกินขีดจำกัดของ session นี้ (12.3 CU สำหรับทุกขั้นตามแผน): รายงาน
เก้าข้อต้องบอกว่า arm ใด ใน session นี้หรือ session ถัดไป เสนอด้วย: `b-wp-sentence` (`--wrong-path sentence`) arm เปรียบเทียบที่มีป้ายเคียง `b-wp-check` ครั้งสุดท้าย (ไม่ใช้ hint; ตัดหลังจากนั้น T26) ต้นทุนราวเท่ากันอีกหนึ่ง arm (รวมห้า arm ~13 / ~27 CU) ภายหลัง: `b-wp-fact` และ `b-route` (หลังการตรวจรอบ 5 เท่านั้น)

**arm ภายหลัง ออกแบบแล้ว ยังไม่สร้าง: bias ไปทางสัญกรณ์มาตรฐานบนบรรทัดความสัมพันธ์แรก ๆ** (ทางที่สามของผู้พัฒนา) สิ่งที่ต้องมี: ตัวอ่านที่รู้ว่า ณ
token หนึ่งของช่วงคิด model กำลังเริ่มความสัมพันธ์และสัญกรณ์ใดเทียบเท่ากัน ณ จุดนั้น (จากชิ้นของ tokenizer ไม่ใช่รายการต่อ model); soft bias ของ
channel (`dag_bias`, S4) ไปทางการสะกดที่ตัวอ่านอ่าน ณ ก้าวนั้นก้าวเดียว ไม่ใช่การห้าม; ขอบเขตจำนวนบรรทัดที่แตะ กำหนดก่อนมีข้อมูลจากเหตุผลด้าน
ต้นทุน; coverage ของตัวอ่านต่อสัญกรณ์ (M5) ไม่มีข้อความใส่ กฎของน้ำเสียงจึงเป็นจริงโดยโครงสร้าง มันรอตัวเลข coverage ของ pilot นี้

**router** (`rt`, `rc`) สิ่งที่เปรียบเทียบ: คำตอบถูกตามตัวให้คะแนนแบบแน่นอน (ให้คะแนนบน PC หลัง session ด้วย `tools/igc/exact_score.py` บนข้อความ
ของ records: `rt` รันชุด flag `system-route` ของ gate ตรงตามนั้น จึงไม่เพิ่ม `--exact-score` ไม่เช่นนั้น stamp จะไม่ครอบคลุม; `rc` มี
`--exact-score`) token และวินาทีของแต่ละฝั่ง สิ่งที่ software ประหยัด และทุกค่าที่ software เขียนถูกตรวจซ้ำอิสระ (ตัวให้คะแนนแบบแน่นอนเทียบเฉลย
และนิพจน์ถูกประเมินใหม่; 48 ค่าของ route (a) ตรวจบน PC แล้ว หมวด 4) แถว: `router.jsonl` คือ 48 แถว DeepMind ของ frozen10 (แถวพัฒนา
ตั้งแต่อ่าน frozen10 เมื่อ 2026-11-25; ตระกูล dm_div_big 15, dm_mixed_longer 15, dm_mul_div_longer 15, dm_simplify_surd 3); `rc.jsonl`
คือ 4 แถวแรกตาม id ของแต่ละตระกูล (15 แถว: 4, 4, 4 และแถว surd 3; `session3_uploads.rc_rows`) กฎที่กำหนดก่อนมีผลใดของขั้น **แทน "16
แถวแรกตาม id" ของร่างแรก** ซึ่งจะเป็น dm_div_big 15 แถวและ dm_mixed_longer 1: ตระกูลเดียว และตระกูลที่คำตอบยาวที่สุด ผู้พัฒนาเลือกคืนได้
ข้าง ๆ คือคำตอบที่เก็บไว้ของ arm A ของ frozen10 (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4: 96 คำตอบ 905,169 token ถูก 90 ตามกฎ; การรัน
อื่นและ arm อื่น จึงเป็นยอดรวมเท่านั้น) โจทย์ที่ software ปฏิเสธไปหา model และถูกนับ ค่าผิดที่ software เขียนหยุด router

**ขั้นพฤติกรรมหลัง fork** (`fb` ป้าย "การทดสอบพฤติกรรม ไม่ใช่ผลได้"; bank ตามที่สร้าง `results/token-channel/fork-bank-1126.json`: B 21 prefix
บน 17 โจทย์ใน 3 ตระกูล (dm_div_big, dm_mixed_longer, dm_mul_div_longer; จากคำตอบผิด 9 ถูก 12) arm base / treat / write; C 2 prefix บน 2 โจทย์
ใน 2 ตระกูล (dm_mixed_longer, dm_div_big; ผิด 1 ถูก 1) arm base / check / fact / sentence) bank เต็ม (B 4 ตัวอย่าง C 6) ราว 1.23M token
ตามประมาณของ manifest (B base 649,404, treat 135,756, write 0; C 112,308 ต่อ arm สำหรับ 4 arm): 287 นาที 11.1 CU ที่สมมุติฐานกลาง เป็น
session ของตัวเอง **ชุดย่อยที่เล็กที่สุดที่ยังแสดงพฤติกรรม** (เสนอ): B `treat` และ `write` บนทั้ง 21 prefix อย่างละ 1 ตัวอย่าง (21 การต่อหลังการ
ปิดบน 17 โจทย์: model ตอบด้วยค่าที่ตรวจแล้วของตัวเอง เปิดงานใหม่ หรือวน; `write` ไม่ generate และแสดงค่าที่เขียน) และ C ทั้งสี่ arm บนทั้งสอง
prefix อย่างละ 1 (8 การต่อ: ค่าผิดกลับมาภายใน 20 บรรทัดหรือไม่ การกระทำดึงการตรวจซ้ำหรือ loop หรือไม่ เทียบ `base` จากการตัดเดียวกัน)
`base` ของ B ถูกตัดออก: มันคือการเปรียบเทียบของผลได้และครึ่งหนึ่งของ token ของ bank ราว 109,000 token (B treat 33,939, C 4 x 18,718) 26 นาที
1.02 CU ที่สมมุติฐานกลาง สองตัวอย่างแทนหนึ่งเป็นสองเท่า (218,000 token 51 นาที) prefix เหล่านี้เป็นการคำนวณตายตัวที่ router รับไปก่อน ขั้นนี้จึง
บอกได้เพียงว่า model ทำอย่างไรหลังการกระทำ **ตั้งแต่ผ่านประตูใหม่รอบ 4** (MR-49; `forks-gated-r4.jsonl`): B 6 prefix บน 6 โจทย์ใน 2 ตระกูล
(dm_mul_div_longer 5, dm_mixed_longer 1; จากคำตอบถูกทั้งหมด; frozen10 4, token-channel 1, การดู L4 ครั้งแรก 1) C 0 ขั้นนี้ตอนนี้รัน B `treat`
(6 การต่อ) และ B `write` (ไม่มี token) และไม่มี arm ของ C: ราว 5,000 token ตามประมาณของ manifest (B treat 20,064 สำหรับ 24 การต่อ) 2.3 นาที
0.09 CU ที่สมมุติฐานกลาง วัดเพียง trade-off บนคำตอบถูก (หมวด 0: เก็บไว้ แนะนำ)

**ขั้นสุดท้าย `so`** (คำตัดสินของผู้พัฒนา 2026-11-26): 20 แถวของ pilot channel แบบบันทึกอย่างเดียวบวก `--execute --sandbox-open force`: ที่ประตู
Sandbox อ่านว่า block จะคุ้ม (จุด execute ที่ token มือที่ทำนายเกินต้นทุนของ block ที่เล็กที่สุด) steer เฉพาะ fence (`sandbox_gate.FENCE` บรรทัด
```` ```python ````) ไม่มีประโยค; model เขียนโปรแกรม รันบน kernel ทิ้งได้ของ VM (`STRATA_SANDBOX_THROWAWAY=1`) ผลกลับเป็น output block; ไม่เกิน
`MAX_OPENS` ต่อคำตอบ หนึ่งครั้งต่อการคำนวณ คำตอบที่ค่ามาจากการรันเป็นชั้น software นำ เทียบกับ p1 (control แถวและ seed เดียวกัน; คนละขั้น จึงเป็น
ยอดรวมและรายแถว ไม่จับคู่เกินกว่านั้น): คำตอบถูก การเปิด block ที่รัน และสิ่งที่พิมพ์

**ขีดจำกัดของ session** (`plan.json` 2026-11-26 พร้อม p5): `max_minutes` 315, `max_cu` 12.3 (315 / 60 x 2.33 = 12.23); deadline ของ driver คือ
min(315, 12.3 / 2.33 x 60) - 5 = 310 นาทีหลังเปิด VM; `poll_s` 120; `new_wait_total_s` 3600; VM ถูกหยุดภายใน deadline บวก 5 นาทีไม่ว่าการดึงจะเป็น
อย่างไร (R17) งบของแต่ละขั้น: s0 25, sx 38, p1-p5 ขั้นละ 35, p6 35, fb 10, so 35: แกน 238 นาที รวมทุกทางเลือก 318 เมื่องบทุกขั้นหมด deadline จึงตัด
ขั้นสุดท้ายที่กำลังรัน (ตัวรัน pack มัน) ตามที่ออกแบบ `plan-core.json` (ไม่มีทางเลือก): `max_minutes` 255 (งบ + 15 นาที เหมือนเดิม), `max_cu` 9.9

## 6. สิ่งที่ PC อ่านจาก pilot หลังจากนั้น และสิ่งที่ records ต้องเก็บ

อ่านบน PC หลัง session (ไม่มี model; แผนการช่วยกัน 9.3 ข้อ 3) จาก records ของสี่ arm:

1. **X2 การอ่าน setup ของ model:** บรรทัดที่ช่วงคิดแปลงโจทย์เป็นสัญลักษณ์ (สมการ เซตจำกัด) ต่อคำตอบและต่อโจทย์ อ่านด้วยตัวอ่าน stream และ `SymbolicReader`
   บนข้อความเต็ม
2. **X10 setup ที่ software แก้ได้:** ในนั้น software แก้ได้กี่อัน (เซตคำตอบ การนับ) และคำตอบตรงกับเฉลยหรือไม่; เป็นเพดาน ไม่ใช่ผลได้
3. **X3 anchor:** ค่าที่ช่วงคิดลงตัวและเก็บไว้ และตรงที่มันสงสัยค่าหนึ่ง
4. **X5 ความครบ:** โจทย์ "หาทั้งหมด" ที่เซตของ model ขาดสมาชิกที่ software หาได้
5. **อัลกอริทึมมือ (การยกระดับข้อ 4):** token ที่ใช้กับอัลกอริทึมที่ model ทำด้วยมือหลังเริ่มมัน
6. **ความแม่นของ G8 บน MATH:** ทุกจุด `block would pay` / verifier / executor ที่ประตูบันทึก อ่านด้วยมือ (ความแม่นตรงนั้นยังไม่ได้วัด); และเมื่อมี id ของ
   watch ความน่าจะเป็นของ fence ที่ต้นบรรทัดเหล่านั้น (สำหรับ `--sandbox-open`)
7. **gate ของ P2:** ความครอบคลุมของตัวอ่านบนช่วงคิด ธรรมเนียมเทียบ control ข้างแถวที่ถูกกลายเป็นผิด
8. **G9:** อัตราการเปิดต่อโหมด (k จาก 20) โปรแกรมที่พิมพ์เฉลย ความแม่นของ control; กฎหยุดที่กำหนดก่อนเห็นผล: โหมดที่เปิดบล็อกไม่เกิน 2 จาก 20 ไม่ไปต่อ;
   ขั้นหลักเฉพาะเมื่ออัตราให้คู่ไม่ตรงกันที่คาดว่าเป็นฝ่ายบวก 9 คู่
9. **service ภายใต้ภาระ:** ask, plan, `no plan for slot`, `service errors`, `stream sync late` ที่ 8 พร้อมกัน

สิ่งที่ records ต้องเก็บสำหรับการอ่านเหล่านั้น และอยู่ที่ไหน (tir4b เขียนทั้งหมดระหว่างทาง การตัดด้วย budget จึงเก็บไว้ได้):
- **ข้อความช่วงคิดเต็ม** ของทุกคำตอบ: `text` ใน `records.json` (ผลลัพธ์ที่ถอดรหัสตั้งแต่ `<think>` ที่เปิด ทั้งช่วงคิดและคำตอบ) สำหรับคำตอบที่จบ และ `text`
  ใน `inflight.jsonl` สำหรับคำตอบที่ถูกตัด
- **token id:** `ids.jsonl` (`--ids`) พร้อม span ที่ software ใส่ (ไม่มีใน arm บันทึกอย่างเดียว)
- **ความน่าจะเป็นราย token:** `signals.jsonl` (`tokprob` top 4 ทุก token, `cand`), `signals.partial.jsonl` เมื่อถูกตัด; ที่ต้นบรรทัด ความน่าจะเป็นของ fence
  เองเฉพาะเมื่อมี id ของ watch (หมวด 4 ข้อ 3)
- **แถวของตัวตรวจและจำนวนของ channel:** `report.json` (`detectors`, `channel`) หรือ `report.partial.json` เมื่อถูกตัด
- **บล็อก** (arm fence): `events` ใน `records.json` (`output` พร้อมโค้ดและสิ่งที่พิมพ์)
ราว 41 byte ต่อ token ของ `signals.jsonl` (วัด 2026-11-26): 80 คำตอบ x 5,000 token ราว 16 MB แพ็กพาไปได้

## 7. รายงาน 9 ข้อ (ฉบับสุดท้าย คืน 2026-11-26)

1. **จำนวน** (2026-11-26 พร้อม p5; `rt` และ `rc` ตัดออก หมวด 0): `sx` 2 แถว x 1 seed x 5 arm = 10 คำตอบ; `p1`-`p5` 20 แถว x 1 seed x
   5 arm = 100 ทางเลือก: `p6` 20; `fb` 6 การต่อ (B treat 6; B write 6 ไม่มี token; C ไม่มี); `so` 20 ที่ generate: 110 คำตอบถ้าไม่มีทางเลือก
   150 คำตอบและ 6 การต่อถ้ามีทั้งหมด
2. **ชุด:** pilot และ `so`: MATH-500 test id ของ census (แถวพัฒนาตั้งแต่ 2026-11-26), `pilot.jsonl` (20) และ `smoke.jsonl` (2 แถวแรก) id ใน
   `results/sandbox-available/rows.json` ข้อความอยู่นอก repository `rt`: 48 แถว DeepMind ของ frozen10 (`rows-a`, `rows-a2`, `rows-a3` ของ
   `keep-2026-11-25/f10res/f10_full`; แถวพัฒนาตั้งแต่อ่าน frozen10 เมื่อ 2026-11-25); `rc`: 15 แถวในนั้น 4 แถวแรกตาม id ของแต่ละตระกูล
   (`session3_uploads.rc_rows`) ทั้งสองตัดออก `fb`: fork bank ที่ผ่านประตูใหม่รอบ 4 (`results/token-channel/fork-bank-1126.json` ไฟล์
   `forks-gated-r4.jsonl`: B 6 prefix บน 6 โจทย์ dm_mul_div_longer 5 และ dm_mixed_longer 1 จากคำตอบถูกทั้งหมด; frozen10 4, token-channel 1,
   การดู L4 ครั้งแรก 1; C 0)
3. **ความยาก:** pilot MATH ระดับ 1-4 (L1 5, L2 5, L3 6, L4 4); smoke 2 แถวแรก; `rt` / `rc`: โมดูล DeepMind ตามที่สุ่ม (dm_div_big 15,
   dm_mixed_longer 15, dm_mul_div_longer 15, dm_simplify_surd 3; `rc` 4, 4, 4, 3)
4. **ชนิด:** pilot: Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1, Geometry 1;
   ตามชั้นของ census formula 5, solve 5, enumerate 5, needs-modelling 5; **ไม่มีข้อใดเป็นการคำนวณตายตัวเดียว (0 จาก 20)** `rt`, `rc`, `fb`:
   ทุกโจทย์เป็นการคำนวณตายตัวเดียว (อ่านได้แน่นอน 48 จาก 48) จึงวัด software ตอบ หรือพฤติกรรมของ model หลังการกระทำ ไม่เคยวัด MIP นำการ
   ให้เหตุผลของ model
5. **เวลาที่คาด** จาก `scripts/colab/accelerator_cost.py` ด้วยตัวเลข L4 ที่วัดแล้วเท่านั้น (2.33 CU/h; setup ด้วย build เดียว 656 วินาที วัด
   2026-11-25; 40.1 tok/s ที่ 1 คำตอบ 72 tok/s รวมที่ 8; ที่ 2 คำตอบ 44.7 tok/s ประมาณด้วยการเทียบเส้นตรง) token: pilot, smoke และ `so`
   3,000 / 5,000 / 10,000 ต่อคำตอบ **สมมุติ** (ไม่มีคำตอบ MATH ระดับ 1-4 ของ build นี้ในบันทึก); `rc` ต่ำ 9,429 ต่อคำตอบ **วัดแล้ว** (arm A
   ของ frozen10 905,169 / 96; arm ที่มี MIP จึงใกล้ control ไม่เท่า) กลาง 12,499 **วัดแล้ว** (2026-11-25, 8 คำตอบบน 4 แถวที่ยากที่สุดในนี้)
   สูง 20,000 **สมมุติ** (ทั้งสองตัดออก); p5 เหมือนทุก arm ของ pilot 3,000 / 5,000 / 10,000 ต่อคำตอบ **สมมุติ** (stack และ fence บน MATH
   ก็ไม่มีในบันทึก); `fb` กลางคือประมาณของ bank เอง (B treat 20,064 สำหรับ 24 การต่อ: 5,016 สำหรับ 6 ที่ 1 ตัวอย่าง) ต่ำครึ่งหนึ่ง สูงสองเท่า
   (**สมมุติ**) ที่ 6 คำตอบพร้อมกัน 62.9 tok/s (ระหว่าง 44.7 ที่ 2 และ 72 ที่ 8 เทียบเส้นตรง: ค่าประมาณ) แต่ละขั้นบวกราว 1 นาทีสำหรับการเริ่ม
   server นาทีคือ token หารด้วย tok/s รวม จำกัดที่งบ (หางยาวที่คำตอบบินน้อยลงช้ากว่ายอดรวม: งบเป็นตัวจำกัด)

   | ขั้น | ต่ำ | กลาง | สูง |
   |---|---|---|---|
   | s0 setup | 10.9 นาที 0.42 CU (วัดแล้ว) | เท่ากัน | เท่ากัน |
   | sx smoke (5 arm ทีละ arm, 2 พร้อมกัน; ตัวเลข 4 arm x 5/4) | 16.3 นาที 0.63 CU | 23.6 นาที 0.92 CU | 38 นาที (งบ; ไม่ตัด 42.4) 1.48 CU |
   | p1-p5 (แต่ละ: 20 คำตอบ 8 พร้อมกัน) | 5 x 14.9 = 74.5 นาที 2.89 CU | 5 x 24.1 = 120.5 นาที 4.68 CU | 5 x 35 = 175 นาที (งบ; ไม่ตัด 236) 6.80 CU |
   | ~~rt, rc~~ | ตัดออก (หมวด 0) | | |
   | **แกน (s0, sx, p1-p5; `plan-core.json`)** | **101.7 นาที 3.95 CU** | **155.0 นาที 6.02 CU** | **223.9 นาที 8.69 CU** |
   | ทางเลือก p6 (ธรรมเนียมเป็นบรรทัด system; arm เปรียบเทียบ ครั้งสุดท้าย (ไม่ใช้ hint)) | 14.9 นาที 0.58 CU | 24.1 นาที 0.94 CU | 35 นาที (งบ) 1.36 CU |
   | ทางเลือก fb (B treat และ write บน 6 prefix ที่ผ่านประตูใหม่; C ไม่มี) | 1.7 นาที 0.07 CU | 2.3 นาที 0.09 CU | 3.7 นาที (งบ 10) 0.14 CU |
   | ทางเลือก so (โค้ดที่ model เขียน มีแต่ fence) | 14.9 นาที 0.58 CU | 24.1 นาที 0.94 CU | 35 นาที (งบ) 1.36 CU |
   | **ทุกขั้น (`plan.json`)** | **133.2 นาที 5.17 CU** | **205.5 นาที 7.98 CU** | **297.6 นาที 11.56 CU** (งบ 318 นาที; deadline ตัดที่ 310 นาที 12.0 CU) |
   | fork bank เต็มแทนชุดย่อย (ไม่อยู่ในแผน; B base และ treat 4 ตัวอย่างบน 6 prefix) | 17.2 นาที 0.67 CU | 33.4 นาที 1.30 CU | 65.8 นาที 2.56 CU |

   บวกได้ถึง 5 นาทีสำหรับการตัดที่ deadline (การหยุดต้องเกิดภายใน deadline บวก 5 นาที) สิ่งที่อาจทำให้นานขึ้น: คำตอบยาวหนึ่งคำตอบ (งบแต่ละขั้น
   จำกัด) การรัน kernel ที่ใช้เวลา (arm tool, fence, so) `colab new` รอการ์ด (ไม่มีค่าใช้จ่าย)
6. **การ์ด:** Colab L4 (sm_89 ป้ายของ build) `accelerator_cost.py --card L4 T4 A100 H100 G4`: L4 ตามข้างบน การ์ดอื่นพิมพ์ "no measurement"
   และเป็นสถาปัตยกรรมอื่นสำหรับ build W4A8 sm_89 (สภาพแวดล้อมอื่น ไม่รวมกัน) จึงไม่นับสำหรับป้ายนี้ หน่วยความจำ: 4B และ KV cache ของ 8 slot
   พอดี L4 (23,034 MiB; 8 คำตอบรันด้วย `-c 262144` เมื่อ 2026-11-26; `-c 524288` กับ `-np 9` ของ pilot ยังไม่เคยรันบน L4: smoke `sx` เริ่ม
   server แบบเดียวกันก่อน ถ้าจองไม่ได้ session หยุดก่อน pilot) CPU: 12 vCPU รับ 8 คำตอบพร้อมงาน host ของ MIP ได้เมื่อ 2026-11-26
7. **engine และ build:** llama.cpp `1deefcca395743049c3820ab8f9b15043f3e9446` (`LLAMA_REV` ของ `setup_l4.sh`) พร้อม
   `third_party/llama.cpp/mip-channel.patch` (sha256 ขึ้นต้น `5d9fe2cc2d7f9abf`) sm_89 W4A8; `qwen35-4b-nvfp4-axion.gguf` ป้ายของทุกขั้น:
   **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (channel เปิด บันทึกอย่างเดียวใน pilot ยกเว้นประโยคของ convention และ fence ของ `so`;
   `rc` และ `fb` บน build เดียวกันโดยไม่มี `MIP_CHANNEL` ซึ่ง Gate 1 แสดงว่าเป็น server stock)
8. **สิ่งที่ทดสอบและทำไม:** pilot (G9 และ X8): Sandbox ที่แค่มีให้ใช้ (tool, fence) หรือธรรมเนียมการเขียนในน้ำเสียงของ model เองเปลี่ยนคำตอบ
   ของระบบบนโจทย์ที่ต้องให้เหตุผลหรือไม่; อัตราการเปิด; coverage ของธรรมเนียมและถูกกลายเป็นผิดเทียบ control; records แรกของช่วงคิดของ 4B
   บนโจทย์แบบนั้นสำหรับการอ่านในหมวด 6; service ที่ 8 คำตอบ `p5` (`best`): แบบที่ดีที่สุดของแต่ละจุดรวมกันเทียบ control เพราะจุดต่าง ๆ มี
   ปฏิกิริยาต่อกันได้; อ่านเทียบ p1 ต่อชั้นพร้อมถูกกลายเป็นผิด arm รายจุดอยู่ข้าง ๆ; การรวมที่ทำให้คำตอบถูกกลายเป็นผิดเกิน noise ไม่ถูกรับทั้งชุด และ
   arm รายจุดบอกว่าควรดูจุดใดก่อน `p6`: ธรรมเนียมเป็นบรรทัด system การเปรียบเทียบที่กฎขอ `fb`: trade-off บนคำตอบถูกของการปิดของ B ที่บรรทัด
   ที่ตรวจแล้ว (คำตอบถูก 6; C ไม่มี prefix ตั้งแต่ผ่านประตูใหม่รอบ 4; การทดสอบพฤติกรรม ไม่ใช่ผลได้) `so`: คำตัดสินของผู้พัฒนา โค้ดที่ model เขียนหนึ่งขั้น มีแต่
   fence ณ จังหวะที่ประตู Sandbox เลือก แถวพัฒนา pilot: ไม่มีขั้นใดอ้างผลได้ ผลหมายถึงอะไร: arm convention ที่เสียคำตอบถูกเกิน noise ไม่ถูกรับ;
   โหมดที่เปิด block ไม่เกิน 2 จาก 20 ไม่ไปขั้นหลัก (กฎหยุดของ G9 กำหนดก่อนมีผลใด); ค่าผิดที่ software เขียนหยุด router; แบบ C ที่ทำให้คำตอบ
   ถูกกลายเป็นผิดไม่ถูกรับ
9. **ทุก flag ของทุก arm** (อ่านจาก argparse และโค้ดของ `tools/igc/tir4b.py`, `scripts/colab/run_sandbox_available.sh`,
   `scripts/colab/run_fork_bank_1126.sh`, `tools/igc/fork_probe.py` และ `scripts/colab/smoke_l4.py` ที่ commit ของ bundle):
   - **harness ทุก arm ของ tir4b:** `--model /content/mip-work/q4b-hf` (tokenizer และ chat template); `--server http://127.0.0.1:8093`
     (llama-server บน VM); `--rows FILE`; `--out DIR`; `--samples 1` (หนึ่งคำตอบต่อแถว; `rt` 2); `--seed 1` (seed ของแต่ละแถวและตัวอย่าง ใช้
     ร่วมทุก arm); `--live 8` (คำตอบที่บินพร้อมกัน; 2 ใน smoke, 6 ใน `rt`); `--ids` (บันทึก token id พร้อมช่วงที่ software ใส่); `--exact-score`
     (คำตัดสินสามค่าของตัวให้คะแนนแบบแน่นอนข้าง `right` ของกฎ; ให้คะแนนเท่านั้น; ไม่อยู่ใน `rt` ซึ่งรันชุด flag ของ gate ตรงตามนั้น: ให้คะแนน
     บน PC หลังจากนั้น); `--channel-port 8095` (port ของ MIP service) sampling T 0.6, top-p 0.95, top-k 20 (ของ model card); context เต็ม ไม่มี
     `--max-tokens`
   - **server เริ่มหนึ่งครั้งต่อ arm:** `-ngl 999 -c 524288 -np 9 -kvu -fa on --no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2`
     (`-kvu`: KV pool เดียวสำหรับทุก slot; slot ให้ทุกคำตอบที่บินและหนึ่งสำรอง; `rt`: `-c 262144 -np 7`; `sx`: `-np 3`); เมื่อมี channel
     `MIP_CHANNEL=127.0.0.1:8095`, `MIP_CHANNEL_SIGNALS=tokprob,cand` และ `MIP_CHANNEL_TOKPROB_K=4` (บันทึกอย่างเดียว: ความน่าจะเป็น top-4
     ของแต่ละ token ความน่าจะเป็นของ id ที่เปิด fence ที่เฝ้า ผู้สมัครของ chain)
   - **channel แบบบันทึกอย่างเดียว ทุก arm ของ pilot และ `so`:** `--channel` (shim ส่งทุก token ไป MIP service ใน tir4b; ไม่มี flag ที่ใส่ ก็ไม่
     steer อะไร); `--stream-detect` (ตัวตรวจ loop อ่านทุก token ใน service; นับ ไม่กระทำที่นี่); `--unified-detect` (UnifiedDetector อ่านอย่าง
     เดียวที่ทุก `=`); `--loop-onset` (ตัวตรวจของการศึกษา loop นับอย่างเดียว); `--sandbox-gate` (ประตู Sandbox อ่านทุกบรรทัดและบันทึกว่าตัว
     verifier, executor หรือ enumerator จะเปิดที่ไหน และ block จะคุ้มที่ไหน; นับอย่างเดียว; เฝ้า id ที่เปิด fence ความน่าจะเป็นของมันจึงถูก
     บันทึกทุก token)
   - **p1 control:** ไม่มีอื่น **p2 convention:** `--write-convention think` (ประโยคบุรุษที่หนึ่งหนึ่งประโยคของธรรมเนียมการเขียน หมวด 5 steer ที่
     ต้นช่วงคิดผ่าน channel; ไม่มีอะไรอื่นเปลี่ยน) **p3 tool:** `--sandbox-available tool` (python ให้ใช้ในรูปแบบ tool ของ Qwen3.5 เองพร้อม
     ประโยคเดียว "Runs Python 3 code in a sandbox and returns what it prints."; ไม่มีอะไรบอกว่าเมื่อไรจะใช้; การเรียกรันบน kernel ทิ้งได้ของ VM
     และคำตอบกลับเป็น tool turn; การรันที่ไม่พิมพ์อะไรได้ `[the run printed nothing]` การเรียกที่ไม่มีโค้ดได้ `no code parameter`) **p5 best:**
     stack 2026-11-25 (ตามรายการใต้ `rt` ข้างล่าง ไม่รวม `--system-route`; `--channel --stream-detect` เป็นของชุดบันทึกอย่างเดียว) +
     `--write-convention think` + `--execute --sandbox-available fence` (เหมือน p2 และ p4) + `--verified-candidate-close` (ผู้สมัครที่ model
     เขียน ซึ่ง `candidate_check` ตรวจว่าจริงและเป็นคำตอบทั้งหมด และประตูความไว้ใจให้ใบอนุญาต `close` ปิดช่วงคิด; model ตอบด้วยค่าของตัวเอง) +
     `--wrong-path check` (ผู้สมัครหรือบรรทัดสมการปิดที่การตรวจแน่นอนพิสูจน์ว่าผิด และประตูให้ใบอนุญาต `wrong_path` ถูกถอยกลับ: คำเปิดการตรวจ
     ของ model เองและด้านที่ล้มเหลวพร้อม steer ค่า model สรุปเอง); `best-route` เพิ่ม `--system-route` (ตามใต้ `rt`) เฉพาะตามเงื่อนไข **p4 fence:**
     `--execute` (block ```` ```python ```` ที่ model ปิดรันบน kernel ทิ้งได้ของ VM ผลกลับเป็น output block) และ `--sandbox-available fence`
     (บรรทัด system หนึ่งบรรทัด: "A Python 3 sandbox is available. A block written as ```python ... ``` is run when the block is closed, and what it
     prints is shown after it."; ไม่มีฟังก์ชันใดถูกเรียกแทน model) **p6 convsys:** `--write-convention system` (ธรรมเนียมเป็นบรรทัด system;
     arm เปรียบเทียบ ครั้งสุดท้าย (ไม่ใช้ hint) มีป้าย; ขั้น p6 ตั้งแต่ 2026-11-26) **so:** `--execute` และ `--sandbox-open force` (ที่ประตู Sandbox อ่านว่า block จะคุ้ม steer เฉพาะ fence ไม่มีประโยค;
     model เขียนโปรแกรม; การรันที่ไม่พิมพ์อะไรได้ `[the run printed nothing]`; ฟังก์ชันไม่มีอาร์กิวเมนต์ที่ model นิยามแต่ไม่เรียก ถูกเรียกให้
     ซึ่งเป็นการกระทำของ `--execute` เอง) tir4b ปฏิเสธเมื่ออยู่ด้วยกัน: `--write-convention` กับ `--system` และ `--write-convention system`
     กับ `--sandbox-available` (`think` คู่กับมันยอมตั้งแต่ 2026-11-26 สำหรับ p5);
     `--sandbox-available` กับ block ที่บังคับ hint fence ที่ steer หรือการปิดหลังการรัน; `--sandbox-open` ที่ไม่มี `--execute` หรือไม่มี
     `--channel --stream-detect` โค้ดที่ model เขียนรันบน VM เท่านั้น (`STRATA_SANDBOX_THROWAWAY=1`)
   - **rt:** smoke stack `smoke_l4.STACK` บวก `--system-route` คือชุด flag `system-route` ของ integration gate (การตรวจ stamp ของ smoke_l4
     จึงผ่าน): `--inline-calc` (ค่าที่ทุก `=` ที่ข้อความปิด), `--mathbackend` (การดำเนินการแบบแน่นอนของ backend), `--inline-plain` (ค่าเปล่า),
     `--inline-style general` (จริงทุกความหมายของ `=`), `--no-digit-join` (ไม่มีหลักต่อท้ายค่าที่ใส่), `--guard-progress` (หางที่รอบเกือบทั้งหมด
     ใหม่ไปต่อได้), `--loop-close` (`</think>` ที่ loop ในช่วงคิด), `--answer-close` (loop ในคำตอบได้คำนำคำตอบสุดท้าย), `--early-cycle`
     (วงซ้ำตรงตัว 6 รอบยาว 500+ token คือ loop), `--shape-cap 1024` และ `--cover-cap 32768` (ขอบของตัวตรวจ loop), `--think-only` (ใส่ในช่วงคิด
     เท่านั้น), `--question-quote` (คำของโจทย์เองที่ model คัดลอกผิด), `--approx-put` (หลัง `X \approx` X 10 หลักนัยสำคัญ), `--answer-rewind 2`
     (loop ในคำตอบสุ่มใหม่ไม่เกินสองครั้ง), `--letter-count` (จำนวนตัวอักษรของสตริงที่ต้น), `--question-line` (`expr = value` ที่ต้นช่วงคิด
     สำหรับการคำนวณตายตัว), `--long-value` (ค่ายาวเกินเป็นก้าว ตัดที่ 10 หลัก), `--channel`, `--stream-detect`, `--closed-equation` (สมการปิดที่
     ผิดถอยกลับไปที่ตัวเลขของมัน), `--algorithm-track` (ข้อเท็จจริงและก้าวถัดไปของ tracker), `--repetend` (สัญกรณ์ทศนิยมซ้ำที่อนุญาต),
     `--steer-needed` (ก้าวแรกของค่าปล่อยให้ model เมื่อเป็น token อันดับหนึ่งอยู่แล้ว); และ `--system-route` ((a) การคำนวณตายตัวที่
     question_read และตัวตรวจผู้สมัครอ่านได้แน่นอนเหมือนกัน และตัวคำนวณที่สองที่อ่านข้อความโจทย์เองยืนยัน ถูกตอบทันทีด้วยช่วงคิดว่าง; (b)
     ผู้สมัครที่ตรวจแล้วครบถูกเขียนเป็นคำตอบสุดท้าย; (c) คำตอบสุดท้ายที่พิสูจน์ว่าผิดกลับเข้าช่วงคิดพร้อมบรรทัดข้อเท็จจริง ไม่เกินสองครั้ง)
     96 คำตอบของขั้นนี้เป็นของ (a) ทั้งหมด
   - **rc:** flag ของ harness เท่านั้น `--ids --exact-score` ไม่มี channel: model ล้วน
   - **fb** (`fork_probe.py` ต่อ arm: `--model`, `--server`, `--forks /content/forks-gated-r4.jsonl`, `--out`, `--arm`, `--kind`, `--samples 1`,
     `--seed 1`, `--live 8` สำหรับ B; C ไม่มี arm เพราะชนิดนี้ไม่มี prefix ใน bank นี้): prefix คือคำตอบที่เก็บไว้ตัดที่ตำแหน่งของมัน; การต่อรันภายใต้ flag ของ arm ที่เก็บไว้เอง
     พร้อมการปิด loop และการปิดคำตอบ ไม่มี channel B `treat`: ช่วงคิดปิดหลังบรรทัดที่ตรวจแล้ว (การกระทำของ `--verified-candidate-close`)
     model ตอบ; B `write`: ค่าที่ตรวจแล้วถูกเขียนเป็นคำตอบสุดท้าย (`--system-route` (b)) ไม่มี token C `base`: prefix ต่อไป ไม่ทำอะไร;
     `check`: ถอยไปต้นบรรทัด คำเปิดการตรวจของ model เอง (หรือไม่มี) และด้านที่ล้มเหลวพร้อมแทนค่าผู้สมัครและ steer ค่า model สรุปเอง; `fact`:
     บรรทัดข้อเท็จจริง (เงื่อนไขที่ล้มเหลวพร้อมค่าทั้งสองด้าน); `sentence`: ข้อเท็จจริงและประโยคตายตัว (arm เปรียบเทียบที่มีป้าย ครั้งสุดท้าย: ไม่ใช้ hint; C มี 0 prefix ตั้งแต่ประตูใหม่ของรอบ 4 จึงไม่ได้รันใน session นี้)

## 8. session เดียวหรือสอง ตามตัวเลข

**session เดียว** ทุกอย่างที่พร้อมใส่ได้ใน L4 session เดียว: แกน (พร้อม p5) 102-224 นาที 3.9-8.7 CU ที่สมมุติฐานสามระดับ รวมทุกทางเลือก
133-298 นาที 5.2-11.6 CU (deadline 310 นาที 12.0 CU ตัดเฉพาะเมื่องบทุกขั้นหมด) สอง session จะจ่าย setup สองครั้ง (656 วินาที 0.42 CU) โดยไม่มีขั้นใดรออีกขั้น ยอด
คงเหลือ: 154.61 CU ตามบันทึก (2026-11-26) อ่านอีกครั้งก่อนเปิด VM

ทิ้งไว้ session ถัดไปและเหตุผล: การวัด B (สาม arm: ไม่ทำ / ปิดอย่างเดียว / ปิดและเขียน) และ C บน prefix ของ MATH ซึ่งต้องมีช่วงคิดของ pilot ก่อน;
fork bank เต็ม (1.23M token session ของตัวเอง); ขั้นหลักของ Sandbox (เฉพาะถ้ากฎหยุดของ pilot บอกไป); `--sandbox-open bias` (ต้องมีความน่าจะเป็น
ของ fence ที่ต้นบรรทัด ซึ่ง pilot นี้บันทึก); arm bias สัญกรณ์มาตรฐาน (ออกแบบในหมวด 5; ต้องมี coverage ของ pilot นี้); arm บังคับของ profile
(hint นอก General Style); การรัน A/A ของ T12; ตัวอ่าน API รันหลัง session บน PC เท่านั้น

## 9. ตรวจบน PC สำหรับแผนนี้

รันโดย agent นี้ (ไม่มี model; ไม่มีการเรียก Colab ใดเลย; tokenizer แทนจาก `C:\Users\top00\mip-work\keep-2026-11-25\q4b-tok`, ไม่ได้ติดตั้ง
`transformers`):
- **ชุด unit test ทั้งหมด** บน commit ของ bundle: เฉพาะ 13 ความล้มเหลวที่รู้อยู่ (ขาด `transformers` / `safetensors`) ระบุในหมวด 9a พร้อม gate
- **integration gate** บน commit ของ bundle (`--fresh` ให้ checkout ของ llama.cpp และ shim harness): หมวด 9a
- **ส่วนของ router บน PC** (หมวด 4 ข้อ 4): 48 จาก 48 แถวของ frozen10 ตอบทันที ถูกทั้งหมดตามตัวให้คะแนนแบบแน่นอน; 2 จาก 200 โจทย์ MATH (census
  และ held-out) ถูกทั้งสอง
- **ทุกขั้น dry-run** (`C:\Users\top00\mip-work\l4-session3\dryrun.py` หมวด 4 ข้อ 6) และการตรวจไฟล์อัปโหลด (`session3_uploads.py` พร้อม
  `--bundle`, `--router-rows`, `--rc-rows`, `--fork-bank`): ออก 0
- **ข้อค้นพบของการตรวจทาน** (การตรวจทานอิสระ 2026-11-26 `tools/test_review_1126.py`): R1 บรรทัดถัดไปที่เปลี่ยนสิ่งที่ถาม (แก้: `question_read.FORMAT_LINE`
  บรรทัดอื่นใดปฏิเสธ); R2 จำนวนคละ LaTeX อ่านเป็นผลคูณ (แก้: `question_read.two_readings` ใน `line_fact` / `line_check` ด้วย); R3 จุลภาค
  ทศนิยมในโจทย์ถ้อยคำ (แก้: จุลภาคเฉพาะในกลุ่มที่ถูกต้อง); R4 `the difference between` (แก้: ไม่อ่าน); R5 ตัวคำนวณที่สองยืนยันสตริงของตัวอ่าน
  แรก (แก้: `second_eval.read_question` เส้นทางของตัวเอง; ทั้งสองใช้ร่วมเฉพาะข้อความโจทย์และข้อความของค่า; `second_eval` ยัง import เพียง `math`,
  `re`, `decimal`, `fractions`); R6 รากนอกโดเมนถูกรับรอง (แก้: เงื่อนไขตามที่เขียนถูกประเมินที่ค่าผู้สมัคร; ตัวส่วนเป็นศูนย์คือเท็จ ความล้มเหลว
  อื่นใดคือไม่รู้); R7 ทศนิยมปัดถูกเรียกว่าเท็จบนเส้นทางเงื่อนไข (แก้: ไม่เคยเท็จ); R8 `1,000` ถูกแยก (แก้: ไม่รู้); R9 สองความหมายในเงื่อนไข
  (แก้: ปฏิเสธ); R10, R11 สมมุติฐานและค่าที่ถูกอ้างถึงถูกรับเป็นผู้สมัคร (แก้: สมมุติฐานที่ยังเปิดในบรรทัดก่อน ค่าที่ถูกเล่า ระลึก หรือปฏิเสธ ค่าของ
  สัญลักษณ์อื่น: ปฏิเสธ); R12 การปิดที่ถูกปฏิเสธหายไป (แก้: สถานะของตัวอ่านเปลี่ยนเมื่อการกระทำถูกใช้จริงเท่านั้น; กฎ 4b ใน docstring ของ arbiter
  ตรงกับโค้ดแล้ว); R13 กล่องแบบแน่นอนของ `--hand-off` ถูกจัดเป็นของ model เอง (แก้: software เขียน); R14 ข้อความที่สร้าง ณ จุดใช้ไม่ได้ลงทะเบียน
  (แก้: check_line, line_check บรรทัดสุดท้ายของ route การเขียนที่คำนำ กล่องของ hand-off บรรทัดข้อเท็จจริงของ (c)) R14b รูปแบบเข้มขึ้น; R15
  การตัดระหว่าง `save()` (แก้: นับหลังเขียน); R16 การตัดของ VM เองช้าไปเท่าเวลาอัปโหลด (แก้: `session_s` ลบการอัปโหลดที่นานที่สุด และ
  `SESSION_S` ตอนสั่งเริ่ม); R17 การหยุดหลัง deadline ไม่มีขอบเขต (แก้: ทุกการเรียกถูกจำกัดด้วยเวลาหยุด VM หยุดภายใน deadline บวก 5 นาที);
  R18 ไฟล์ชั่วคราวที่หายไปทำให้ partial pack ล้ม (แก้); R19 token จบ turn แบบตายตัว (แก้: อ่านจาก chat template ที่มีอยู่; บรรทัดในอักษรอื่น
  ไม่ระบุผู้สมัคร; ยังไม่แก้: `CLOSE` / `LOOP_CLOSE` ยังเป็น `</think>` ตายตัว อ่านจาก template เฉพาะการเปิดช่วงคิด); R20 `pi` ในบรรทัด
  ข้อเท็จจริง (แก้: `\pi`); และ `-\frac{1}{2}^2` ถูกตอบขณะที่ `-1^2` ถูกปฏิเสธ (แก้: ปฏิเสธ) กรณีที่สร้างต่อชั้นของ blocker:
  `tools/test_review_1126_classes.py` (R1, R2, R3, R5 แบบเปล่า LaTeX และ surd, R6); บน tree ก่อนการแก้ล้มเหลว (412 subtest) บน tree สุดท้ายผ่าน
- **สิ่งที่การแก้เปลี่ยนในขอบเขตตามบันทึก** (`results/token-channel/candidate-reach.txt` รันใหม่บน tree สุดท้าย; replay ไม่เคยเป็นผลได้): route
  (a) บนคำตอบที่เก็บไว้ไม่เปลี่ยน ยกเว้นแถว surd ของ frozen10 ที่ตอนนี้ตอบได้ (96 คำตอบ 48 โจทย์ 4 ตระกูล ทุกค่าเท่าเฉลยตาม sympy); ขอบเขตของ
  B บนคำตอบผิดในบันทึก 5 -> 4 (token-channel 3 โจทย์) และ 1 -> 0 (การดู L4 ครั้งแรก) fork ของขั้น 3 8 -> 7; ผู้สมัครที่ระบุในช่วงคิดน้อยลง
  (token-channel 136 -> 115, frozen10 247 -> 223) ทุกคำตัดสินยังเท่าเฉลยตาม sympy; ชุด held-out: เฉลยจริง 9 -> 8 (เงื่อนไขหนึ่งที่ exactexpr
  ประเมินรูปที่เขียนที่ค่าผู้สมัครไม่ได้: ตอนนี้ไม่รู้ ฝั่งที่ปลอดภัย) เท็จ 0 ผู้สมัครที่ถูกรบกวนที่ได้รับรอง 0
- **เปิดอยู่ ระบุไว้ ยังไม่แก้:** การใส่ `≡` ไปถึง guard ของตัวคำนวณที่สองโดยไม่มี modulus (เส้นทางการใส่ของ tir4b ต้องส่ง modulus ของบรรทัด;
  ไม่เล็ก: relation put และ planner ต่างสร้างมัน); ตัวอ่านสองตัวของตัวคำนวณแรกต่างกันบน modulus ลบ (`7 mod -3`: -2 ใน mathexpr, 1 ใน exactexpr);
  ข้อความของ runner ใน engine Strata `kNothingPrinted` ยังเป็นข้อความเก่า (reference ของ tir4b เปลี่ยนแล้ว); `CLOSE` / `LOOP_CLOSE` ตายตัว
  (R19 ข้างบน)

### 9a. gate บน commit ของ bundle

บันทึกหลังรัน ใน commit ที่มีแต่เอกสารหลัง commit ของ bundle bundle stamp และการตรวจทุกข้อด้านล่างเป็นของ
**`d7ada7aac4fc814e63e245376770287e18a02461`** (branch `cuda-mathbackend`; `C:\Users\top00\mip-work\l4-session3\BUNDLE_COMMIT`); commit ของ
บันทึกนี้ไม่เปลี่ยนไฟล์ใดที่ session รัน บันทึกเก่าของ `1323e69` ถูกแทนที่แล้ว (การตรวจรอบที่สองเปลี่ยนตัวอ่าน)
- **ชุด unit test** 1,773 การทดสอบ; เฉพาะ 13 ความล้มเหลวที่รู้อยู่ (ขาด `transformers` / `safetensors`) ไม่มีอื่นล้ม (`unit-round2.log`;
  รันโดย subagent ของรอบที่สอง ไม่ใช่ master agent)
- **integration gate** (`--fresh` ให้ checkout ของ llama.cpp ที่ `1deefcca3` และ shim harness; รันโดย master agent): **ผ่าน** 1,295 วินาที
  ไม่มีขั้นที่ข้าม ชุด flag 26 ชุด determinism ผ่าน (`gate-4.log`) สองความพยายามก่อนหน้าบน commit นี้ไม่ได้ stamp: `gate-2.log` (harness หยุดเพราะ
  หน่วยความจำต่ำ หลังผ่าน 23 ขั้น ไม่มีขั้นล้ม) และ `gate-3.log` (ล้มที่ a2 เท่านั้น: checkout ของ llama.cpp เสียโฟลเดอร์ `.git/refs` ที่ว่างอีกครั้ง
  object ครบ; คืนแล้ว; ขั้นอื่นผ่านหมด) รันอย่างเดียว (คำตอบที่เก็บไว้ไม่ให้จังหวะลงมือ): `--factor-fact`, `--sandbox-gate`,
  `--verified-candidate-close`, `--wrong-path` (สี่ค่า) และ `--write-convention system`; `--system-route` ทำงานจริง (3 ครั้ง) ไม่รันบน PC (โค้ดของ
  model, VM เท่านั้น): arm tool, fence และ open
- **bundle** (`python scripts/pc/make_bundle.py d7ada7aac4fc814e63e245376770287e18a02461 C:\Users\top00\mip-work\l4-session3\bundle.tar.gz`; ปฏิเสธ
  hash สั้น การเทียบ stamp ต้องใช้ 40 ตัวอักษรเต็ม): 8,806,655 ไบต์ 912 ไฟล์ + 2 บันทึก `results/` 14 ชุดโดยไม่มีคำตอบ (ระบุชื่อไว้)
  `check_bundle: ok` `session3_uploads.py --rows ... --bundle ... --fork-bank ...forks.jsonl` ออก 0
- **ทุกขั้น dry-run** (`dryrun.py plan.json --commit d7ada7aac4fc814e63e245376770287e18a02461` และ `plan-core.json`): DRY RUN OK ล้ม 0 ทั้งสองแผน
- **compute unit** (`colab usage`): 154.61 ไม่มี assignment ที่ทำงานอยู่ ไม่ได้เปิด VM

สิ่งที่ตรวจไม่ได้ก่อน VM: ข้อความของ model เองหลังการกระทำใด ๆ; setup บน VM (build, GGUF, tokenizer); server ด้วย `-c 524288 -np 9` บน L4
(smoke `sx` เริ่มมันก่อน); arm tool, fence และ open (โค้ดของ model รันบน VM ทิ้งได้เท่านั้น); C++ ของ shim กับ logits จริง; BPE ของ tokenizer
จริง (ตัวแทนบน PC encode แบบ greedy); การเรียกของ Colab เอง (ไม่มีการเรียก Colab)

## 10. กฎของน้ำเสียงใน session นี้

ทุก token ที่ MIP ใส่ในขั้นของ session นี้ ตามขั้น (ทะเบียน `tools/igc/intervention_texts.py` 52 รายการ; `KNOWN_FAILING` ว่าง): arm control, tool
และ fence ของ pilot ไม่ใส่อะไรในช่วงคิด; arm convention ใส่ประโยคบุรุษที่หนึ่งหนึ่งประโยค; p6 ใส่บรรทัด system (arm เปรียบเทียบ มีป้าย); p5 `best` ใส่สิ่งที่ stack 2026-11-25 ใส่ (ค่าที่คำนวณ การปิด loop; ข้อความคงที่
ทุกข้อของมันอยู่ในทะเบียน) ประโยคธรรมเนียม การปิดของ `--verified-candidate-close` (การปิดอย่างเดียว) และการเปิดการตรวจของ `--wrong-path check`
(คำเปิดของ model เองหรือไม่มี และด้านที่ล้มเหลวพร้อมค่า); `so` ใส่
เฉพาะ fence คำตอบของเครื่องมือและของ runner เป็น turn ของเครื่องมือและคงเรียบ: `[the run printed nothing]` (ข้อความเดียวในทุก arm ตั้งแต่
2026-11-26; ข้อความเก่าของ runner "call your function and print the result" ถูกลบ) และ `no code parameter` บรรทัดสุดท้ายของ route (`The final
answer is $\boxed{v}$.`) และการกระทำของขั้น fork (การปิด บรรทัดข้อเท็จจริง บรรทัดตรวจ) ผ่าน; แบบ `sentence` ของทางผิดเป็น arm เปรียบเทียบเท่านั้น
ที่เปลี่ยนตามกฎเมื่อ 2026-11-26: `LOOP_VALUE` เป็น `So ${expr} = {value}$.`; `CORRECTION` อยู่นอกทุก arm (เก็บไว้ไม่เปลี่ยนสำหรับ replay
`--check-hand` เก่า) ไม่มีชุด flag ของ gate ใดใส่ข้อความที่เปลี่ยน การเทียบ run ที่เก็บไว้ของ integration gate จึงไม่เปลี่ยนเพราะมัน; replay แบบ
`--recorded` ของ arm `--loop-value` เก่าจะพบการใส่ที่ trace ไม่มี
