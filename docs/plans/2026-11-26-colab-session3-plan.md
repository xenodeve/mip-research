# The third Colab session: plan (2026-11-26; the concurrent plan 2026-11-27; not opened)

> **Banner (2026-11-27): the beds of this session broke a rule.** The MATH pilot (20 random MATH-500 rows, levels 1-4) and bed 2 (40
> random DeepMind rows) were drawn at random, against `AGENTS.md` "Test with the smallest run that answers the question" (do not pick a
> suite the model nearly aces; repeat only the misses a feature can reach, with a fresh baseline; then the trade-off on right answers).
> Live, m1's control was right on 21 of 22 pilot answers, so no arm on the MATH pilot can show a gain, only extra tokens; bed 2 never
> ran (m2-m4 were refused a VM). The test set made from the misses on record: [bed 3, the miss bed](2026-11-27-miss-bed-plan.md)
> (master plan T27).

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
**Changed 2026-11-27, the developer's decision: the arms run concurrently on one llama-server** (to fill the server's slots and
cut the wall time: compute units are paid by wall time). The pilot's arms (p1-p6), `so` and bed 2's five arms are one stage `pc`,
every arm at once against one server, each its own tir4b, out folder, live count and budget; the server's shim keeps one connection to
one MIP service and each tir4b holds its own, so a channel mux between them (`tools/igc/channel_mux.py`) routes each request to its
arm's service by the tag its mip_id carries (`--channel-tag`); the patch is unchanged (no Gate 1, one build, as before). A speed
probe `sp` before it measures the total tok/s at 8, 16 and 32 slots and a rule fixed before the measurement picks the slot count
(section 5, "The slot rule"). `so` moves from option into the core; bed 2's arms are in `plan.json` (no longer only proposed); the
smoke `sx` now runs the concurrent path itself on its 2 rows. The A100 is not used this session (section 7, item 6: the label is the
sm_89 W4A8 build, the A100 is sm_80, another environment, and nothing is measured on it). Sections 5, 7 and 8 are rewritten to it;
the plans of before are kept beside the new ones (`plan-6e2b941.json`, `plan-core-6e2b941.json`, `mkplan-6e2b941.py`).

## 0a. The developer's decisions of 2026-11-27 (supersede anything below that disagrees)

- **Every benchmark on Colab; every CPU-only step on this machine** (the laptop): the unit suite, the integration gate, the bundle,
  the dry runs and the API reader run here; no Colab runtime for work that needs no GPU.
- **Every arm that was left out goes into this session** ("in this session test everything needed to find and test the best config,
  the last time"). Two read-only audits (2026-11-27) listed what no arm turned on: a stack-only arm; the gated flags `--stream-act`,
  `--glued-equals`, `--closing-line` (with `--loop-close`), `--two-evaluators`, `--relation-put`, `--suppress-wrong`, `--factor-fact`,
  `--loop-trim`, `--verified-close`; `--wrong-path silent` and `fact`; `--close-repeat` (with `open` only); `bx-stack` and `bx-best` on
  bed 2 (the trust gate licenses 0 MATH questions, so `best`'s points act there only); `fb` with its `base` arm. The smoke must run
  every kind of arm the main stage runs, on both beds; the launcher checks each arm's flags against the stamp.
- **Arms in which software writes the answer are measured like any other arm** ("no significance that needs separate
  consideration"): `best-route`, `bx-route` and `--verified-close` run this session without waiting for review round 5 (T21
  amended for this session). Every software write still passes the trust gate and the second evaluator (`tir4b.final_write_ok`,
  always on), and every answer keeps its class as a diagnostic.
- **A final best-config stage at the end of the session:** winners per point chosen by a rule written before any result (rule
  score and exact scorer only, on the VM; a tie adopts nothing), then the combination against control on rows nobody has seen,
  drawn on this machine before the session (a new seed, every id seen so far excluded).
- **The MathBackend on the VM is the Python reference** (a departure from CLAUDE.md rule 2, recorded): the CUDAMathBackend's loader
  is Windows only (`tools/igc/mathbackend/cuda_backend.py`, `mipmath.dll`), nothing under `scripts/colab/` sets
  `MIP_EXPR_DEVICE=cuda`, so every Colab session so far computed with Python too; the values are the same byte for byte (Python is the
  reference the CUDA path matches). A Linux build is backlog.
- **`-cram 0 --prio 2` is adopted** into the locked config (the developer's call that AGENTS.md left open); every Colab launcher
  already passes it, so the measured speeds stay comparable.
- **Seeds and card: measured, not guessed** ("smoke against the L4 directly, no guessing"): before the main session, the same real
  workload (tir4b arms through the mux, the same rows, seeds, GGUF, flags and `-c` rule; only the CUDA arch and `np` differ) runs on
  the L4 and on the A100, at one in-flight count both hold and at each card's highest that fits; generated tokens from the server's
  counter, CU per million tokens from each card's `colab usage` rate. The seed count and the card of the main session follow from it.

### 0a.1 What was built for these decisions (2026-11-27, branch `cuda-mathbackend`; the stage table of section 5 is superseded by it where they differ)

- **Every arm, one map.** The arm -> flags map has one source, `scripts/colab/smoke_l4.py` `arm_table()` (the launcher reads it with
  `smoke_l4.py --arm-table`; the integration gate turns the same tables into its stamped sets). `BEST_STACK` = `smoke_l4.STACK` less
  `--channel --stream-detect` (the record-only set holds them). Every arm = the record-only set
  (`--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score`) + its own flags:
  - MATH (the pilot's 20 rows): `control` (none), `convention` (`--write-convention think`), `convsys` (`--write-convention system`,
    a hint: measured only), `tool` (`--sandbox-available tool`), `fence` (`--execute --sandbox-available fence`), `open`
    (`--execute --sandbox-open force`), `open-cr` (`open` + `--close-repeat 2`: 2 is the smallest N that means a repeat, no N on
    record, withdrawn-items review #13), `stack` (`BEST_STACK`), nine `st-<name>` (`BEST_STACK` + one of `--stream-act`,
    `--glued-equals`, `--closing-line`, `--two-evaluators strict`, `--relation-put`, `--suppress-wrong`, `--factor-fact`, `--loop-trim`,
    `--verified-close`), `best` (`BEST_STACK --write-convention think --verified-candidate-close --wrong-path check --execute
    --sandbox-available fence`), `best-route` (`best` + `--system-route`);
  - bed 2 (40 DeepMind rows): `bx-control`, `bx-vcc`, `bx-wp-check`, `bx-wp-sentence` (a hint: measured only), `bx-conv`,
    `bx-wp-silent`, `bx-wp-fact`, `bx-route` (`--system-route`), `bx-vclose` (`--verified-close` alone: it acts where the answer
    close cuts a loop, which needs `--answer-close`, so it is expected to act rarely here), `bx-stack`, `bx-best` (`BEST_STACK` + the
    three points, no fence), `bx-best-route`, `bx-stack-all` (`BEST_STACK` + the nine single flags together);
  - the final stage: `final` / `bx-final` (the flags of `select_best.py`'s JSON, `FINAL_FLAGS`) and `final-control` /
    `bx-final-control` (none), on the fresh rows.
  `forced` stays known to the launcher and is run by no stage (a hint, cut with T26).
- **The per-arm stamp check** (`scripts/colab/arm_stamp.py`, run by `run_sandbox_available.sh` for every arm before any starts; exit 5
  on a refusal; `NO_STAMP_CHECK=1` starts anyway with a warning): an arm's flags as tir4b receives them, less the harness's own, must
  hash to a stamped set for this commit (clean tree, no step skipped); a model-code arm (`tool`, `fence`, `open`, `open-cr`, `best`,
  `best-route`) passes by its PC part with its model-code part named; `final` / `bx-final` pass when every flag unit of them is in a
  stamped set or a model-code part. The gate's pilot sets now include `pilot-stack`, the nine `pilot-st-*` and bed 2's new arms
  (a set whose flags equal a pilot set's is not run twice).
- **The final stage `pb`.** `pb-select`: `scripts/colab/select_best.py` reads `pc`'s records and applies the rule in its docstring,
  fixed before any result: per comparison, on the (question, seed) pairs both arms answered, the variant is adopted only when it leads
  by at least 2 discordant pairs AND a one-sided sign test gives p < 0.05, under the rule score AND the exact scorer ("cannot decide" is
  not right); the smallest win is 5-0. Points: stack vs control (both beds; if control wins, the base is control's empty set and no
  single flag is adopted), each single flag vs stack, `--verified-close` (both beds), the convention, the Sandbox (tool, fence, open,
  open-cr vs control), the wrong path (silent, check, fact vs `bx-control`), `--verified-candidate-close`, `--system-route` (both beds,
  on top of `best`); two-bed points pool their pairs and a bed where the reference wins vetoes; hints never adopted; among winning
  variants the largest lead, then the smaller p, then the least software. tir4b checks the combination (its argparse and refusals,
  `tir4b.flag_checks`); a refused one drops its smallest lead first. `pb-run`: `final`, `final-control` on 20 fresh MATH rows and
  `bx-final`, `bx-final-control` on 40 fresh DeepMind rows, two seeds.
- **Fresh rows** (`scripts/pc/fresh_rows.py`, seed 1127, drawn on this PC; ids in `results/fresh-1127/ids.json`, text in
  `mip-work/fresh-1127`): 409 ids seen in stored work (mip-work, this tree, every agent worktree's `results/`, the outside reviews'
  scratch; text files and tar members); unseen MATH-500 questions: level 1 18, level 2 41, level 3 48, level 4 59 (166); drawn 5 per
  level (20). DeepMind in bed 2's mix: 9,931-9,997 unseen per module; drawn 40.
- **The session file** (`mip-work/l4-session3/mkplan.py`; the old one kept as `mkplan-a016219.py`, `--legacy`): `--card L4|A100`
  (GPU, CUDA_ARCH 89 / 80, CU rate), `--inflight N` (default 36: the L4's measured most), `--samples 2`, budgets `--sx-min 30
  --pc-min 480 --pb-min 120 --fb-min 12`. Stages s0, sx (every `pc` arm and `final` / `bx-final` with the largest combination
  `select_best.py --largest` can write, one row per bed, one answer in flight each, in waves of at most `--inflight` arms: one wave of
  34 on the L4; then `select_best.py` on the smoke's records), sp (candidates: the arms + 1 and `--inflight` + 1), pc (32 arms, two
  seeds), pb-select, pb-run, fb (`B_ARMS='base treat write'`: B now paired). Each arm's budget is its stage's less 3 minutes.
- **The size, stated:** at the plan's middle tokens `pc` holds about 13.3M tokens (32 arms; 40 or 80 answers each), about 2,460
  minutes at 90 tok/s: a 480-minute `pc` cuts every arm at a fraction of its rows (each arm runs one answer at a time, so all advance
  together). The card, `--inflight` and the budgets are the developer's call after the card smoke; `select_best.py` reads whatever
  pairs both arms finished.

## 0b. The card smoke and the session's form (2026-11-27)

**Measured** (4B NVFP4 W4A8 · llama.cpp+MIP; the same 12 arms through the mux on the pilot's 20 MATH rows, 2 samples, 12 min a level,
`scripts/colab/card_smoke.sh`; generated tokens from the server's counter plus the slots in flight): Colab L4, 36 in flight: **163.7
tok/s** (GPU 42 % busy, load 5.3 of 12 CPUs), 3.95 CU per million tokens at 2.33 CU/h; 72 in flight did not start (KV 20.7 GB; about
17 KB a token). Colab A100-SXM4-40GB (sm_80, the same W4A8 kernels), 8.16 CU/h measured: 36 in flight 238.9 tok/s (GPU 33 %), 72 in
flight 248.6 tok/s (GPU 25 %), 9.12 CU per million tokens; 144 did not start (KV 40.3 GB). **The rule fixed before (lower CU per
token) chose the L4.** Neither card was busy: one VM is limited by MIP's host side and the channel's pause per answer (about 4.5 tok/s
an answer at 36), not by the GPU, so the pause now costs a run's time (AGENTS.md: look again when it does; backlog). Three L4 tries
before were lost to faults of the master agent's tools (stage0 replaced LD_LIBRARY_PATH; the sampler read /slots' list as an object)
and to the PC's memory reaper killing the driver; drivers now run as a detached process.
**The session's form** (developer: "open several sessions at once"): four L4 sessions at once, m1 the 19 MATH arms and fb, m2-m4
the 13 bed 2 arms (C:/Users/top00/mip-work/l4-session3/mkplan_multi.py), two seeds each, every arm smoked first in its own session;
then select_best.py on this machine on the pulled records, and m5 runs the final stage on the fresh rows. Colab's FAQ publishes no
concurrency limit; Google AI Pro gives 200 CU a month; a notebook runs at most 12 hours in general (24 on Pro+), so each plan's cap
stays under 10 hours. The gate passed on `45e4fec` (unit suite 1,772 OK, 97 skipped; 46 flag sets; every arm's flags checked against
the stamp in a dry run).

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
- **Limits** (2026-11-26, with p5 `best`; **superseded 2026-11-27** by the concurrent plan, section 5 "Session limits"): `plan.json` (every stage) 315 minutes, 12.3 CU (stage budgets sum to 318 minutes: the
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

**2026-11-27, the concurrent plan.** `sx` and every arm now run inside one stage (`pc`; `sx` on 2 rows) through the channel mux,
which only routes: it computes, steers and writes nothing (an ask after a token that is a trigger in another arm only gets an empty
plan, which steers nothing); the rows above hold per arm. Added: `sp` (no reader: the engine alone, no `MIP_CHANNEL`; no answer);
bed 2's arms: `bx-control` as p1; `bx-vcc`, `bx-wp-check`, `bx-wp-sentence` (labelled comparison arm, the last time) and `bx-conv` read
the question with `candidate_check` and the trust gate (`--verified-candidate-close`, `--wrong-path`: only on a form the gate trusts,
'fixed arithmetic' or 'linear equation', and with its licence), `bx-conv` adds the convention sentence; in none of them can software
write a final answer (a close leaves the model to write its own value). So p5 and these four arms are the ones that run
`candidate_check` and the trust gate live.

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

**Superseded where it differs by section 0a.1 (2026-11-27):** the stages are now s0, sx (waves), sp, pc (32 arms, two seeds), pb-select, pb-run, fb; each arm's `ARM_BUDGET_MIN` is its stage's budget less 3 minutes (`mkplan.py` parameters), not the 27 / 232 / 167 below.

| # | Stage | What | Budget | Go on when | Stop the session when |
|---|---|---|---|---|---|
| s0 | setup | bundle unpacked; the stamp checked for `BUNDLE_COMMIT`; the patch's prefix checked; `SKIP_STOCK=1 MIP_PATCH=... setup_l4.sh` (the MIP build, the GGUF, the tokenizer); `bin-mip/llama-server --version` | 25 min | exit 0 | any failure |
| sx | smoke of the concurrent path | `CHANNEL=1 CONCURRENT=1 ARMS="control convention tool fence best" ROWS=smoke.jsonl LIVE_EACH=2 ARM_BUDGET_MIN=27`: the 5 arms at once on 2 rows, 2 in flight each, one server (`-np 11`) through the mux (`best-route` for `best` on its condition; `mkplan.py --smoke-sequential` restores the smoke of before, 38 min) | 30 min | every arm ended (or was cut at its budget), no traceback, nothing refused, every arm's requests routed (`concurrent.json`) | an arm fails by itself or is not routed: `pc` would fail the same way |
| sp | speed probe | `speed_probe.py --arms-file arms.json --rows pilot.jsonl bed2.jsonl --window-s 60 --warm-s 10`: the stage's own server binary and flags at `-np` 8, 16, 32, each with the KV pool the slot rule gives that count, no `MIP_CHANNEL`; per count about 1 minute to start and 70 s of streams (60 s counted after 10); the rule writes `slots.json` after each count, the fallback before the first | 8 min | always (exit 0; a count whose server does not start is recorded as not fitting) | - |
| pc | every arm at once | `CHANNEL=1 CONCURRENT=1 ARMS="control convention tool fence best convsys open bx-control bx-vcc bx-wp-check bx-wp-sentence bx-conv" ARMS_FILE=arms.json SLOTS=sp_out/slots.json ARM_BUDGET_MIN=232`: one server (`-np` = the live counts' sum + 1, `-c` the rule's pool), each arm its own tir4b, out folder, service port and tag; the pilot's arms on its 20 MATH rows, `bx-*` on bed 2's 40 rows; 1 seed (seed 1), sampling as before. `plan-core.json`: the core arms `control convention tool fence best open` (p1-p5 and `so`), stage 170 min, arms 167 | 235 min | always (an arm cut at its budget is not a failure) | an arm fails by itself, or an arm's requests never reached its service |
| fb | fork behaviour (`plan.json` only) | `run_fork_bank_1126.sh MODE=behaviour FORKS=/content/forks-gated-r4.jsonl`: B treat and write on 6 prefixes x 1; C none (0 prefixes) | 10 min | always | - |

Stages of before that are now arms of `pc`: p1 `control`, p2 `convention`, p3 `tool`, p4 `fence`, p5 `best`, p6 `convsys`, `so`
(`open`) and bed 2's `bx-control`, `bx-vcc`, `bx-wp-check`, `bx-wp-sentence`, `bx-conv`; `rt` and `rc` stay dropped (section 0).

**The concurrent stage** (`scripts/colab/run_sandbox_available.sh` `CONCURRENT=1`, `scripts/colab/run_concurrent.py`,
`tools/igc/channel_mux.py`). The launcher builds every arm's tir4b line with the flags it had as a stage of its own, plus its own
service port (8096 upward; 8095 is the mux's) and `--channel-tag <arm>`; `run_concurrent.py` refuses a spec in which two arms share an
out folder, a port or a tag, starts the mux on 8095, starts the server once (`MIP_CHANNEL=127.0.0.1:8095`, the signals
`tokprob,cand`, top 4), then every arm at once. Each arm is cut at its own budget (`ARM_BUDGET_MIN`, 3 minutes before the stage's, so
its SIGTERM, tir4b's write of `report.partial.json`, `signals.partial.jsonl` and `inflight.jsonl`, the 60 s grace and the pack fit
inside the stage); a cut of the stage itself (the session's limit) reaches every arm the same way. `concurrent.json` holds every
arm's exit, cut, seconds and whether `report.json` exists, and the mux's counts; the stage fails when an arm fails by itself or when
an arm's requests never reached its service (an arm that ran unrecorded is a failure, not a result).
- **What the mux changes for an arm: no token.** Checked on the PC (`tools/test_concurrent_arms.py`, the fake server and the stand-in
  tokenizer; I ran it): three tir4b arms at once through the mux (record-only, `--write-convention think`, `--verified-candidate-close`),
  every record complete, the convention steered through the mux, and the record-only arm's `ids.jsonl` identical to the same arm run
  alone on a server of its own. The one difference: the shim has one trigger set, the union of the arms'; at a token that is a trigger
  in another arm only (the tracker's triggers are `best`'s only) the shim asks and the mux answers at once with an empty plan (counted
  `local asks`): one loopback round trip, nothing steered, and the arm's own service never sees that ask. Every message passes one more
  loopback hop in Python (two per ask): the shim's `no plan for slot` (its 50 ms wait) is read in the server's log, as before.
- **Pairing:** the arms of a group share rows, seed and sampling and run at the same time, each processing its rows in order, so a cut
  at the same wall time leaves them on nearly the same rows; texts still part wherever the batch differs, as they did between stages
  (not paired beyond the same rows and seed).
- **CPU** (12 vCPU): MIP's host work grows with the total tokens per second, not with the number of arms: 0.20-0.25 ms per generated
  token (measured on the PC), so at 110 tok/s in all about 2.5 % of one core, and 8 in flight with one tir4b was served on 2026-11-26;
  the arms are separate processes (no shared interpreter lock), 12 of them on 12 vCPU, each mostly waiting on the server; the mux is
  one more process' worth of JSON routing. The host work is bounded by the total the probe measures: at twice the 72 tok/s measured
  at 8 it is twice the host work served on 2026-11-26.

**The slot rule** (`scripts/colab/slot_plan.py`, fixed before any measurement; the developer's brief of 2026-11-27):
1. the server's slot count is the smallest probed `np` whose total tok/s is within 10 % of the best measured total, among the counts
   that hold every arm with at least one answer in flight (`np - 1 >= the number of arms`: one slot spare, as every launcher since
   2026-11-11) and whose server started with its KV pool. Why the smallest within 10 %: fewer answers in flight cost less KV and each
   answer runs faster; past that a gain under 10 % does not pay for them;
2. none of those within 10 %: the one of them with the highest total; none measured (the probe failed or was cut before such a
   result): `np` 16, unmeasured, said so in `slots.json` (the smallest probed count that holds the full plan's 12 arms);
3. the answers in flight per arm: the same in every arm of a group (a group's arms share their rows), at least 1, at most its
   answers, the sum at most `np - 1`, chosen to make the longest arm's expected time (its answers x its middle tokens, over its live
   count) the shortest, then to fill the most slots; the server runs with `-np` = the sum + 1;
4. the KV pool (`-c`, shared by every slot under `-kvu`): the sum over the answers in flight of each arm's p90 answer tokens plus the
   prompt, rounded up to 65,536, never below 524,288 (the pilot's `-c` of 2026-11-26).
Its numbers (`arms.json`, written by `mkplan.py`): the pilot's arms 20 answers, 5,000 tokens an answer and 10,000 as the p90 stand-in,
**assumed** (no MATH answer of levels 1-4 is on record for this build); bed 2's arms 40 answers, 9,133 an answer and 17,787 as the
p90, from frozen10's stored records (arm CH, 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, 96 answers, `tokens`): `dm_mul_div_longer`
(mean 11,607, p90 19,662) for bed 2's 8 `mul_div` rows, `dm_mixed_longer` (6,994, 13,743) for its 12 `mixed` and `add_sub` rows, and
for its 20 `linear_1d` rows, **unmeasured**, the stated proxy frozen10 pooled (9,427, 19,463; the longer families' numbers, likely
high); prompt 512 tokens (a bound: frozen10's prompts 37-96 tokens, the pilot's longest question 455 characters). What it gives:

| Plan | `np` 8 | `np` 16 | `np` 32 |
|---|---|---|---|
| full (12 arms) | cannot hold 12 arms (measured only) | 1 each; `-np 13`, `-c 524288` (need 165,079); longest arm at 80 tok/s: 913 min (a bed 2 arm) | pilot 1, bed 2 4; `-np 28`, `-c 524288` (need 439,564); longest at 90 tok/s: 500 min (a pilot arm) |
| core (6 arms) | 1 each; `-np 7`; longest at 72 tok/s: 139 min | 2 each; `-np 13`; at 80 tok/s: 125 min | 5 each; `-np 31`, need 315,360; at 90 tok/s: 111 min |

The tok/s in this table are assumptions for the counts not measured (only 72 at 8 is); the probe replaces them. **The wall time of
`pc` is the longest arm's**, its tokens at the per-slot speed (the total over the answers in flight): with the live counts above it is
close to the stage's tokens over the total tok/s, since the rule equalises the arms.

The runner (`vm_stages.py`) starts a stage only when the one before exited 0 or was cut by its own budget; a failure stops every stage
after it. **Order:** the setup can stop everything; the smoke (the concurrent path on 2 rows) can stop `pc`; the probe never stops
anything; `pc` runs every arm at once, so a cut treats every arm alike (each its own budget, all the same); `fb` last. The arms that
run model code (`tool`, `fence`, `best`, `open`) run beside the others in `pc`: the order that put `so` last (the developer's ruling of
2026-11-26) protected the arms before it from a failure of model code; here a failing arm ends alone (its own process), and the stage
reads it at the end. Striking `fb` or an arm is removing it from the plan (`plan-core.json` holds the core arms and no `fb`).

**Every pilot arm's flags** (beside the harness's: `--rows`, `--samples 1 --seed 1`, `--live` (the slot rule's count since 2026-11-27; 8 before), `--ids`, `--exact-score`,
`--channel-port` (each arm its own since 2026-11-27; 8095 is now the mux's) and `--channel-tag <arm>`): the record-only channel, `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate`, and nothing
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

**Bed 2's arms `bx-*`** (master plan T24; **arms of the concurrent stage `pc` in `plan.json` since 2026-11-27**, not in `plan-core.json`; their cost in section 7, item 5; the estimate in this paragraph is of 2026-11-26). Why: on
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

**Session limits** (2026-11-27, the concurrent plan; L4 2.33 CU/h): `plan.json` budgets s0 25, sx 30, sp 8, pc 235, fb 10 = 308
minutes; `max_minutes` 315, `max_cu` 12.3 (as before); the driver's deadline min(315, 12.3 / 2.33 x 60) - 5 = 310 minutes after the VM
opens; `pc`'s 235 minutes is what that limit leaves after the other budgets (at the middle numbers the full stage needs about 470
minutes: its arms are cut there, section 7, item 5). `plan-core.json`: s0 25, sx 30, sp 8, pc 170 = 233 minutes; `max_minutes` 245
(the budgets + 12), `max_cu` 9.6 (245 / 60 x 2.33 = 9.51); `pc`'s 170 minutes give each of the 6 arms the tokens the sequential plan's
35-minute stage gave it at 72 tok/s (6 x 35 x 60 x 72 = 907,200 tokens, at 90 tok/s). `poll_s` 120; `new_wait_total_s` 3600; the VM
is stopped by the deadline plus 5 minutes whatever the pulls do (R17).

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

## 7. The nine-item report (2026-11-27, the concurrent plan)

1. **How many:** `sx` 5 arms x 2 rows x 1 seed = 10 answers; `pc` in `plan.json`: 7 pilot arms x 20 rows x 1 seed = 140 answers and 5
   bed 2 arms x 40 rows x 1 seed = 200 answers, 340 in all (`plan-core.json`: 6 arms x 20 = 120); `fb` 6 continuations (B treat) and 6
   writes with no tokens; `sp` generates probe streams (about 70 s per slot count), no answer. Generated answers: 350 (`plan.json`),
   130 (`plan-core.json`). With the full plan's budget, about half of `pc`'s answers end at the middle numbers (item 5).
2. **Sets:** the pilot's arms: MATH-500 test, the census's ids (development rows since 2026-11-26), `pilot.jsonl` (20) and
   `smoke.jsonl` (its first 2), ids in `results/sandbox-available/rows.json`, text outside the repository. Bed 2: 40 DeepMind rows
   drawn with seed 1126, the 368 ids seen so far excluded (`scripts/pc/bed2_rows.py`, ids `results/bed2/ids-1126.json`, text
   `C:\Users\top00\mip-work\bed2-1126\rows.jsonl`, uploaded as `/content/bed2.jsonl`, checked by `session3_uploads.py --bed2-rows`).
   `fb`: the fork bank regated in round 4 (`forks-gated-r4.jsonl`: B 6 prefixes on 6 questions, dm_mul_div_longer 5 and
   dm_mixed_longer 1, all from right answers; C 0).
3. **Difficulty:** the pilot MATH levels 1-4 (L1 5, L2 5, L3 6, L4 4); the smoke its first 2 rows; bed 2: DeepMind `linear_1d` 20
   (interpolate), and arithmetic `mul_div_multiple` 4, `mul_div_longer` 4, `mixed` 3, `mixed_longer` 3, `add_sub_multiple` 3,
   `add_sub_longer` 3, as drawn.
4. **Kind:** the pilot: Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1,
   Geometry 1; by census class formula 5, solve 5, enumerate 5, needs-modelling 5; **none is one fixed computation (0 of 20)**. Bed 2:
   20 linear equations in one unknown (read 20 of 20 as 'linear equation' on the PC) and 20 fixed computations (20 of 20 answered by
   route (a) on the PC; no arm here routes, the model answers): **20 of 40 are one fixed computation**, so bed 2's arithmetic half
   measures software's touch on fixed computations and its linear half the checks on a solved equation, never MIP guiding reasoning
   on MATH-like questions. `fb`: fixed computations, the model's behaviour after an act.
5. **Expected time and compute units** (accelerator_cost.py's arithmetic, units = 2.33 CU/h x minutes / 60). Measured: the rate
   2.33 CU/h; setup with one build 656 s (2026-11-25); 72 tok/s in all at 8 in flight. **Not measured:** the total at 16 and 32 slots
   (the probe decides; three assumptions: 72, no gain; 90; 110), at 10 in flight for the smoke (72-80). Tokens: the pilot's answers
   3,000 / 5,000 / 10,000 **assumed** (no MATH answer of levels 1-4 on record for this build); bed 2's per arm from frozen10's records
   per family, low the medians, middle the means, high the p90s: 370,538 / 365,324 / 711,472 tokens (`linear_1d` **unmeasured**, the
   pooled frozen10 numbers as its proxy; frozen10 is arm CH, the stack: an arm without it may write longer); `fb` as before.

   `pc` alone, uncut minutes at 72 / 90 / 110 tok/s in all (tokens / total; the rule equalises the arms, so the longest arm is close
   to this):

   | Plan | Tokens (low / middle / high) | Low | Middle | High |
   |---|---|---|---|---|
   | core (6 arms x 20) | 360,000 / 600,000 / 1,200,000 | 83 / 67 / 55 | 139 / 111 / 91 | 278 / 222 / 182 (cut at 170: 61 / 76 / 93 % done) |
   | full (7 x 20 + 5 x 40) | 2,272,690 / 2,526,620 / 4,957,360 | 526 / 421 / 344 | 585 / 468 / 383 | 1,148 / 918 / 751 |

   Every case of the full stage passes its 235 minutes: the share of each arm's rows done there is 45 / 56 / 68 % (low), 40 / 50 /
   61 % (middle), 20 / 26 / 31 % (high).

   The session, concurrent against sequential (s0 10.9 min measured; sx at 10 in flight, 72-80 tok/s: 7.2-7.9 / 11.4-12.6 / 21.8-24.1 min with its start; sp 6.5
   min; `pc` + 1 min for its start, capped at its budget; `fb` 1.7 / 2.3 / 3.7):

   | | Low | Middle | High |
   |---|---|---|---|
   | **concurrent core** (`plan-core.json`), at 72 / 90 / 110 tok/s | 110 / 92 / 80 min; 4.26 / 3.59 / 3.12 CU | 170 / 141 / 121 min; 6.60 / 5.47 / 4.69 CU | 212 / 209 / 209 min; 8.22 / 8.13 / 8.13 CU (pc cut at 170) |
   | **concurrent full** (`plan.json`), any of the three totals | about 262 min; 10.2 CU | about 266 min; 10.3 CU | about 279 min; 10.8 CU (all with pc cut at 235) |
   | concurrent full, uncut, middle tokens at 90 tok/s | | 500 min; 19.4 CU | |
   | sequential core + `so` (the plan of 2026-11-26: s0, sx, p1-p5, so; 72 tok/s at 8) | 116.6 min; 4.53 CU | 179.1 min; 6.96 CU | 258.9 min; 10.05 CU |
   | sequential every stage of 2026-11-26 (no bed 2) | 133.2 min; 5.17 CU | 205.5 min; 7.98 CU | 297.6 min; 11.56 CU |
   | sequential every stage + bed 2's 5 arms as stages (8 in flight, 72 tok/s, uncut) | 567 min; 22.0 CU | 633 min; 24.6 CU | 1,126 min; 43.7 CU |

   What the concurrency buys: on the core, 38 minutes and 1.5 CU at the middle if the total reaches 90 tok/s, 9 minutes if it stays at
   72 (no server start per arm, no tail of an arm with fewer answers in flight); on the full plan the same rate, but bed 2's five arms
   add about 1.8 million tokens at the middle, which no layout makes cheap (about 5.6 hours at 90 tok/s). **For the developer:** (a)
   `plan-core.json` (every pilot arm and `so` finish at the middle numbers; bed 2 in the next session, or on the PC layer from about
   2026-11-27, where it costs no units); (b) `plan.json` as built (every arm cut at 232 minutes near the same rows: at the middle about
   10 of 20 MATH rows and 20 of 40 bed 2 rows per arm); (c) `plan.json` with `pc`'s budget raised so the middle case finishes (about
   470 minutes for `pc`, a session of about 500 minutes and 19.4 CU; the balance was 154.61 CU on 2026-11-26, read again before the VM
   opens). The probe's numbers decide the real total; add up to 5 minutes for a cut at the deadline. What could make it longer: one long
   answer (each arm's budget bounds it), a kernel run that takes its time (tool, fence, best, open), `colab new` waiting for a card (no
   cost).
6. **Cards, by calculation** (`accelerator_cost.py --card L4 T4 A100 H100 G4`): the L4 as above (2.33 CU/h, 656 s setup, 72 tok/s at 8
   measured); T4, A100, H100 and G4 print "no measurement". **Why not the A100 now:** (1) the label: every result here is **4B NVFP4
   W4A8 · llama.cpp+MIP · Colab L4**, the sm_89 build (NVFP4 weights with q8_1 activations); the A100 is sm_80, so its build is another
   environment, labelled apart and never pooled (`AGENTS.md`, "The accelerator is chosen by calculation"); (2) nothing is measured for
   this engine and build on it (its tok/s at any slot count, its setup, its rate for this account), and the calculation uses measured
   numbers only: a card with none gets a speed probe as the first stage of a session it would serve, never a session of its own, and
   this session's measurement is the L4's; (3) the A100 is kept for T6 (bf16 on vLLM, the result's own build), not this pilot. A
   large job that fills many slots can cost fewer units per answer on a bigger card; this session's probe gives the L4's own curve,
   the first number the next calculation can use. Memory: the L4 has 23,034 MiB; the probe starts the server at each count with the
   pool `pc` would use (`-c 524288` in every case of the rule, `-np` up to 32), so a pool that does not fit is recorded by `sp`, before
   `pc`. CPU: 12 vCPU; MIP's host work grows with the total tok/s, not the arms (section 5, "The concurrent stage").
7. **Engine and build:** llama.cpp `1deefcca395743049c3820ab8f9b15043f3e9446` (`setup_l4.sh`'s `LLAMA_REV`) with
   `third_party/llama.cpp/mip-channel.patch` (sha256 prefix `5d9fe2cc2d7f9abf`, unchanged: the mux sits outside the server), sm_89,
   W4A8; `qwen35-4b-nvfp4-axion.gguf`. Label of every stage: **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (`sp`: the same build with
   no `MIP_CHANNEL`, which Gate 1 showed to be the stock server; `fb` likewise).
8. **What is tested and why:** the pilot (G9, X8): whether the Sandbox merely available (tool, fence) or the writing convention in the
   model's own voice changes the system's answers on questions that need reasoning; the opening rate; the convention's coverage and
   right to wrong against control; the first records of the 4B's thinking on such questions (section 6). `best` (p5): the best variant
   of each point together against control. `convsys` (p6): the convention as a system line, the labelled comparison arm, the last time
   (no hints). `open` (`so`, now core): the developer's ruling, model-written code with the fence alone at the moments the Sandbox gate
   chooses. Bed 2 (T24): on MATH the gated mechanisms act on 0 questions; bed 2's rows are where `--verified-candidate-close` and
   `--wrong-path` can act ('linear equation', 'fixed arithmetic'): `bx-vcc`, `bx-wp-check` against `bx-control`, `bx-wp-sentence` the
   labelled comparison arm beside `bx-wp-check` (the last time), `bx-conv` the convention with both. `sp`: the slot count this card
   serves best, measured, for this stage and the next calculation. **The concurrency itself:** the service under 12 arms at once
   (asks, plans, `no plan for slot`, `service errors`, `stream sync late`, the mux's `local asks`). `fb`: the trade-off on right
   answers of B's close at a verified line (6 right answers). Development rows, pilots: no gain is claimed from any stage. What a
   result means: a convention arm that loses right answers beyond noise is not adopted; a mode that opens a block on at most 2 of 20
   does not go on (G9's stop rule, fixed before any output); a C variant that turns a right answer wrong is not adopted; a wrong value
   written by software stops the mechanism (no arm here lets software write a final answer; `best-route` only on its condition).
9. **Every flag of every arm** (read from `tools/igc/tir4b.py`'s argparse and code, `scripts/colab/run_sandbox_available.sh`,
   `scripts/colab/run_concurrent.py`, `scripts/colab/speed_probe.py`, `scripts/colab/run_fork_bank_1126.sh`, `tools/igc/fork_probe.py`
   and `scripts/colab/smoke_l4.py`):
   - **Harness, every tir4b arm:** `--model /content/mip-work/q4b-hf` (tokenizer and chat template); `--server
     http://127.0.0.1:8093` (the one llama-server); `--rows FILE` (`/content/pilot.jsonl`, `/content/smoke.jsonl` in `sx`,
     `/content/bed2.jsonl` for `bx-*`); `--out DIR` (`<OUT>/pilot/<arm>`, one per arm); `--samples 1` (one answer per row); `--seed 1`
     (each row's seed, shared by every arm); `--live N` (answers in flight: 2 in `sx`, the slot rule's count in `pc`); `--ids` (token
     ids recorded, with the spans software put); `--exact-score` (the exact scorer's verdict beside the rule's; scoring only);
     `--channel-port P` (the arm's own MIP service, 8096 upward); `--channel-tag ARM` (each request's mip_id begins `ARM/`, by which the
     mux routes it; new 2026-11-27, a harness flag). Sampling T 0.6, top-p 0.95, top-k 20 (the model card's); full context, no
     `--max-tokens`.
   - **Launcher, `sx` and `pc`:** `CHANNEL=1` (the MIP build and the record-only channel); `CONCURRENT=1` (every arm at once on one
     server through the mux); `ARMS` (the arms); `ROWS`, `ROWS_BED2` (the pilot's and bed 2's rows); `LIVE_EACH=2` (`sx`: 2 in flight per
     arm); `ARMS_FILE`, `SLOTS` (`pc`: the rule's numbers and the probe's choice; absent: the fallback); `ARM_BUDGET_MIN` (each arm's
     budget: the stage's budget less 3 minutes, `mkplan.py` parameters since 2026-11-27; before: 27 in `sx`, 232 in `pc`, 167 in the
     core); `OUT` (the stage's folder).
   - **Server, one start per stage:** `-ngl 999 -c CTX -np NP -kvu -fa on --no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2`
     (`-kvu`: one KV pool for every slot; `-np` the arms' answers in flight + 1: 11 in `sx`, the rule's in `pc`; `-c` 524,288 in every
     case of the rule); `MIP_CHANNEL=127.0.0.1:8095` (the mux), `MIP_CHANNEL_SIGNALS=tokprob,cand` and `MIP_CHANNEL_TOKPROB_K=4`
     (record only: each token's top-4 probabilities, the watched fence ids' probabilities, the chain's candidates).
   - **The mux** (`channel_mux.py`, inside `run_concurrent.py`): listens on 8095 for the server, connects to every arm's service, sends
     the shim the union of the arms' triggers, routes each request by its tag, answers at once with an empty plan an ask its own arm
     would not have made, cuts the watched ids per arm; steers and computes nothing.
   - **`sp`** (`speed_probe.py`): `--arms-file` (the rule's numbers), `--rows` (the prompts' questions), `--out /content/sp_out`,
     `--window-s 60 --warm-s 10` (tokens counted for 60 s after 10 s), the server as above at `-np` 8, 16, 32 with no `MIP_CHANNEL`;
     probe streams at T 0.6, top-p 0.95, top-k 20, `n_predict` 4,096 (a probe stream's bound, not an answer).
   - **The record-only channel, every arm:** `--channel` (the shim streams every token to the arm's MIP service; with no put flag it
     steers nothing); `--stream-detect` (the loop detectors read every token; counted, never act here); `--unified-detect`
     (UnifiedDetector read-only at every `=`); `--loop-onset` (the loop study's detectors, count-only); `--sandbox-gate` (the Sandbox
     gate reads every line and records where a verifier, executor or enumerator would open and where a block would pay; count only; it
     watches the fence-opening ids so their probability is recorded at every token).
   - **p1 `control`, `bx-control`:** nothing else. **p2 `convention`:** `--write-convention think` (one first-person sentence of the
     writing convention, section 5, steered at the start of the thinking through the channel). **p3 `tool`:** `--sandbox-available
     tool` (python offered in Qwen3.5's own tool format with one sentence, "Runs Python 3 code in a sandbox and returns what it
     prints."; nothing says when to use it; the call runs on the VM's throwaway kernel, its reply a tool turn; a run that printed
     nothing gets `[the run printed nothing]`, a call with no code `no code parameter`). **p4 `fence`:** `--execute` (a ```` ```python ````
     block the model closes runs on the VM's throwaway kernel, its output comes back as an output block) and `--sandbox-available
     fence` (one system line: "A Python 3 sandbox is available. A block written as ```python ... ``` is run when the block is closed,
     and what it prints is shown after it."). **p6 `convsys`:** `--write-convention system` (the convention as a system line; a labelled
     comparison arm, the last time, no hints). **`so` (`open`):** `--execute` and `--sandbox-open force` (where the Sandbox gate reads
     that a block would pay, the fence alone is steered, no sentence; the model writes the program; a zero-argument function the model
     defined and did not call is called for it, `--execute`'s own act).
   - **p5 `best`:** the 2026-11-25 stack (`smoke_l4.STACK` less `--channel --stream-detect`, which the record-only set holds):
     `--inline-calc` (a value at each `=` the text closes), `--mathbackend` (the backend's exact operations for it), `--inline-plain`
     (the value alone), `--inline-style general` (true under every reading of the `=`), `--no-digit-join` (no digit glued after a
     put), `--guard-progress` (a tail whose rounds are nearly all new goes on), `--loop-close` (`</think>` at a thinking loop),
     `--answer-close` (a loop in the answer gets the final-answer cue), `--early-cycle` (an exact cycle of 6 rounds over 500+ tokens
     is a loop), `--shape-cap 1024` and `--cover-cap 32768` (the loop detectors' bounds), `--think-only` (puts in the thinking only),
     `--question-quote` (the question's own words where the model miscopied them), `--approx-put` (after `X \approx`, X to 10
     significant digits), `--answer-rewind 2` (a loop in the answer resampled, up to twice), `--letter-count` (a string's letter
     counts at the start), `--question-line` (`expr = value` at the start of the thinking for a fixed computation), `--long-value` (a
     value too long to be a step, cut to 10 digits), `--closed-equation` (a false closed equation stepped back to its number),
     `--algorithm-track` (the tracker's fact and next step), `--repetend` (the repeating notations allowed), `--steer-needed` (a
     value's first step left to the model when it is already its top token); + `--write-convention think` + `--execute
     --sandbox-available fence` (as p2 and p4) + `--verified-candidate-close` (a candidate the model states, checked true and the
     whole answer by `candidate_check` and licensed by the trust gate's `close`, closes the thinking; the model answers with its own
     value) + `--wrong-path check` (a candidate or a closed-equation line proved false by an exact check, licensed by the gate's
     `wrong_path`, is stepped back on: the model's own check opener and the failing side with its values steered, the model
     concludes). `best-route` adds `--system-route` ((a) a fixed computation read exactly by question_read and the candidate checker
     alike, confirmed by the second evaluator, answered at once with an empty thinking; (b) a candidate verified whole written as the
     final answer; (c) a final answer proved false sent back to the thinking with its fact line, at most twice), only if outside
     review round 5 finds no blocker.
   - **`bx-vcc`:** `--verified-candidate-close` (as in p5). **`bx-wp-check`:** `--wrong-path check` (as in p5). **`bx-wp-sentence`:**
     `--wrong-path sentence` (the fact line and the fixed sentence; a labelled comparison arm beside `bx-wp-check`, the last time, no
     hints). **`bx-conv`:** `--write-convention think --verified-candidate-close --wrong-path check`.
   - Refused together, by tir4b: `--write-convention` with `--system`, and `--write-convention system` with `--sandbox-available`
     (`think` with it is allowed since 2026-11-26, for p5); `--sandbox-available` with a forced block, a hint, a steered fence or a
     close after a run; `--sandbox-open` without `--execute` or without `--channel --stream-detect`. Model-written code runs on the VM
     only (`STRATA_SANDBOX_THROWAWAY=1`).
   - **fb** (`fork_probe.py`, per arm: `--model`, `--server`, `--forks /content/forks-gated-r4.jsonl`, `--out`, `--arm`, `--kind`,
     `--samples 1`, `--seed 1`, `--live 8` for B; C runs no arm, its kind has no prefix in this bank): the prefix is the stored answer
     cut at its place; the continuation runs under the stored arm's own flags with the loop and answer closes and no channel. B
     `treat`: the thinking closed after the verified line (`--verified-candidate-close`'s act), the model answers; B `write`: the
     verified value written as the final answer (`--system-route` (b)), no tokens.

## 8. One session or two, by the numbers

**One session.** The concurrent core (`plan-core.json`) fits one L4 session: 80-212 minutes and 3.1-8.2 CU over the three token
assumptions and the three totals (item 5); the full plan (`plan.json`) runs to its limit, about 262-279 minutes and 10.2-10.8 CU, with
`pc`'s arms cut there in every case; finishing it at the middle numbers would take about 500 minutes and 19.4 CU. Two sessions would
pay the setup twice (656 s, 0.42 CU) for no stage that waits on another; bed 2's arms can wait for the PC layer (no units) or the next
session. Balance: 154.61 CU on record (2026-11-26), read again before the VM opens.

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

**Current (2026-11-27), superseding the record below:** the bundle is for **`37fedee4c1c99f5281be77b24b8f2af449eeaccc`** (the concurrent
merge `a894894` plus the CPU-runtime option of `session_driver.py` and `scripts/colab/run_gate_vm.sh`, unused: the developer ruled
that CPU-only work runs on this machine and Colab is kept for benchmarks). Run by the master agent on this machine: the unit suite,
1,742 tests, OK (68 skipped; `unit-37fedee.log`); the integration gate `--fresh` with the llama.cpp checkout and the shim harness:
every step passed but `wrong-path-fact`, which failed on a `URLError 10060` to the fake server under low memory (0.6 GB free; the
same failure as `two-evaluators` earlier) (`gate-12.log`); resumed without `--fresh`, that set passed and the gate **passed**, 32 flag
sets, nothing skipped (`gate-13.log`). The bundle: 1,578,290 bytes, 357 members + 2, `check_bundle: ok`; `session3_uploads.py` with
`--bed2-rows` exits 0; `dryrun.py` on `plan.json` and `plan-core.json`: DRY RUN OK, 0 failures. The developer's choice (2026-11-27:
"run every benchmark on Colab, except what this machine can do"): `plan.json` with `pc` budgeted 480 min (`mkplan.py --full-pc 480`:
option (c) of section 7 item 5, the middle case uncut), the session's limits 565 min and 22.0 CU. Compute units 154.61, no VM opened.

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
(no Colab call was made). The concurrent path adds: the mux with the real shim (its C++ reader takes a second hello and an empty plan as the patch's code
says; on the PC the Python fake shim was checked, not the C++); twelve tir4b processes, the server at `-np` up to 32 and `-c` 524,288
on the L4 at once (the probe starts that server first, `sx` runs five arms through the mux); the shim's 50 ms wait with one more
loopback hop under that load.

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

# Colab session ที่สาม: แผน (2026-11-26; แผนแบบพร้อมกัน 2026-11-27; ยังไม่เปิด)

> **ประกาศ (2026-11-27): ชุดทดสอบของ session นี้ผิดกฎ** pilot ของ MATH (MATH-500 ระดับ 1-4 สุ่ม 20 แถว) และ bed 2 (DeepMind สุ่ม 40 แถว)
> สุ่มมาแบบสุ่ม ผิด `AGENTS.md` "Test with the smallest run that answers the question" (อย่าเลือกชุดที่ model ทำได้เกือบหมด รันซ้ำเฉพาะข้อพลาด
> ที่กลไกเข้าถึงได้พร้อม baseline ใหม่ แล้วจึงดูการแลกเปลี่ยนบนคำตอบที่ถูก) ผลจริง control ของ m1 ถูก 21 จาก 22 คำตอบ ไม่มี arm ใดบน pilot
> ของ MATH แสดงการได้ได้ มีแต่ token ที่เพิ่ม; bed 2 ไม่เคยรัน (m2-m4 ขอ VM ไม่ได้) ชุดทดสอบที่สร้างจากข้อที่พลาดที่มีบันทึก:
> [ชุดทดสอบที่ 3 ชุดจากข้อที่พลาด](2026-11-27-miss-bed-plan.md) (แผนแม่บท T27)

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
**เปลี่ยน 2026-11-27 คำตัดสินของผู้พัฒนา: arm ทั้งหมดรันพร้อมกันบน llama-server ตัวเดียว** (เพื่อให้ slot ของ server เต็มและลดเวลาจริง:
compute unit คิดตามเวลาจริง) arm ของ pilot (p1-p6) `so` และห้า arm ของ bed 2 เป็นขั้นเดียว `pc` ทุก arm พร้อมกันบน server ตัวเดียว แต่ละ arm มี
tir4b โฟลเดอร์ผล จำนวนคำตอบพร้อมกัน และงบของตัวเอง; shim ของ server ต่อกับ MIP service ได้เพียงหนึ่งตัวด้วยการเชื่อมต่อเดียว และ tir4b แต่ละตัวมี
service ของตัวเอง จึงมี channel mux คั่นกลาง (`tools/igc/channel_mux.py`) ส่งแต่ละ request ไปยัง service ของ arm ตามป้ายที่ mip_id ของมันมี
(`--channel-tag`); patch ไม่เปลี่ยน (ไม่มี Gate 1 build ครั้งเดียว เหมือนเดิม) ขั้นวัดความเร็ว `sp` ก่อนหน้าวัด tok/s รวมที่ 8, 16 และ 32 slot และกฎที่
กำหนดก่อนการวัดเลือกจำนวน slot (หมวด 5 "กฎของ slot") `so` ย้ายจากทางเลือกเข้าแกน; arm ของ bed 2 อยู่ใน `plan.json` (ไม่ใช่แค่เสนออีกต่อไป);
smoke `sx` ตอนนี้รันเส้นทางแบบพร้อมกันเองบน 2 แถวของมัน ไม่ใช้ A100 ใน session นี้ (หมวด 7 ข้อ 6: ป้ายคือ build W4A8 สำหรับ sm_89 ส่วน A100 เป็น
sm_80 คือคนละสภาพแวดล้อม และยังไม่มีอะไรวัดบนมัน) หมวด 5, 7 และ 8 เขียนใหม่ตามนี้; แผนเดิมเก็บไว้ข้างแผนใหม่ (`plan-6e2b941.json`,
`plan-core-6e2b941.json`, `mkplan-6e2b941.py`)

## 0a. คำตัดสินของผู้พัฒนา 2026-11-27 (แทนสิ่งใดด้านล่างที่ขัดกัน)

- **benchmark ทั้งหมดบน Colab; งานที่ใช้แค่ CPU บนเครื่องนี้** (laptop): unit suite, integration gate, bundle, dry run และ API reader รันที่นี่
  ไม่เปิด Colab สำหรับงานที่ไม่ต้องใช้ GPU
- **ทุก arm ที่ตกหล่นเข้า session นี้** ("ใน session นี้ให้ทำการทดสอบในทุกๆอย่างที่จำเป็นเพื่อหาและทดสอบ best config ในครั้งสุดท้าย") การตรวจแบบอ่าน
  อย่างเดียวสองรอบ (2026-11-27) พบ: arm stack เดี่ยว; flag ที่ผ่าน gate `--stream-act`, `--glued-equals`, `--closing-line` (กับ `--loop-close`),
  `--two-evaluators`, `--relation-put`, `--suppress-wrong`, `--factor-fact`, `--loop-trim`, `--verified-close`; `--wrong-path silent` และ `fact`;
  `--close-repeat` (กับ `open` เท่านั้น); `bx-stack` และ `bx-best` บน bed 2 (trust gate อนุญาต 0 ข้อของ MATH จุดของ `best` จึงกระทำได้ที่นั่นเท่านั้น);
  `fb` พร้อม arm `base` smoke ต้องรันทุกชนิดของ arm ที่ขั้นหลักรันบนทั้งสองชุด และ launcher ตรวจ flag ของแต่ละ arm เทียบกับ stamp
- **arm ที่ software เขียนคำตอบวัดเหมือน arm อื่น** ("ไม่มีนัยยะสำคัญใดๆที่ต้องพิจารณาแยก"): `best-route`, `bx-route` และ `--verified-close`
  รันใน session นี้โดยไม่รอการตรวจรอบ 5 (T21 แก้สำหรับ session นี้) ทุกการเขียนของ software ยังผ่าน trust gate และ second evaluator
  (`tir4b.final_write_ok` เปิดเสมอ) และทุกคำตอบยังมีคลาสเป็นข้อมูลวินิจฉัย
- **ขั้นรวม best config ท้าย session:** ผู้ชนะของแต่ละจุดเลือกด้วยกฎที่เขียนก่อนเห็นผล (คะแนนของกฎและ exact scorer เท่านั้น บน VM; เสมอกัน
  ไม่รับ) แล้วชุดรวมเทียบ control บนโจทย์ที่ยังไม่มีใครเห็น ที่จับบนเครื่องนี้ก่อน session (seed ใหม่ ไม่รวมทุก id ที่เคยเห็น)
- **MathBackend บน VM เป็น Python reference** (การเบี่ยงจากกฎข้อ 2 ของ CLAUDE.md บันทึกไว้): loader ของ CUDAMathBackend เป็น Windows เท่านั้น
  (`tools/igc/mathbackend/cuda_backend.py`, `mipmath.dll`) ไม่มีอะไรใน `scripts/colab/` ตั้ง `MIP_EXPR_DEVICE=cuda` ทุก Colab session ที่ผ่านมาจึง
  คำนวณด้วย Python เช่นกัน; ค่าเหมือนกันทุก byte (Python คือ reference ที่ CUDA ต้องตรง) Linux build อยู่ใน backlog
- **รับ `-cram 0 --prio 2` เข้า config ที่ล็อก** (การตัดสินของผู้พัฒนาที่ AGENTS.md เปิดไว้) launcher ของ Colab ทุกตัวใช้อยู่แล้ว ความเร็วที่วัดจึงเทียบกันได้
- **จำนวน seed และการ์ด: วัด ไม่คาดเดา** ("ลอง smoke เทียบกับ L4 ตรงๆเลย ไม่ต้องคาดเดา"): ก่อน session หลัก งานจริงชุดเดียวกัน (tir4b arm ผ่าน mux
  แถว seed GGUF flag และกฎ `-c` เดียวกัน ต่างแค่ CUDA arch และ `np`) รันบน L4 และ A100 ที่จำนวนคำตอบพร้อมกันที่ทั้งสองรับได้ และที่ค่าสูงสุดที่แต่ละการ์ด
  รับได้; token ที่สร้างจากตัวนับของ server, CU ต่อล้าน token จากอัตรา `colab usage` ของแต่ละการ์ด จำนวน seed และการ์ดของ session หลักตามผลนี้

### 0a.1 สิ่งที่สร้างตามคำตัดสินนี้ (2026-11-27, branch `cuda-mathbackend`; ตารางขั้นในหมวด 5 ถูกแทนด้วยส่วนนี้ที่ใดที่ต่างกัน)

- **ทุก arm แผนที่เดียว** แผนที่ arm -> flag มีแหล่งเดียว `scripts/colab/smoke_l4.py` `arm_table()` (launcher อ่านด้วย
  `smoke_l4.py --arm-table`; integration gate ใช้ตารางเดียวกันสร้างชุดที่มี stamp) `BEST_STACK` = `smoke_l4.STACK` ไม่รวม
  `--channel --stream-detect` (อยู่ในชุดบันทึกอย่างเดียวแล้ว) ทุก arm = ชุดบันทึกอย่างเดียว
  (`--channel --stream-detect --unified-detect --loop-onset --sandbox-gate --exact-score`) + flag ของตัวเอง:
  - MATH (20 แถวของ pilot): `control`, `convention` (`--write-convention think`), `convsys` (`--write-convention system` เป็น hint:
    วัดเท่านั้น), `tool`, `fence`, `open`, `open-cr` (`open` + `--close-repeat 2`: 2 คือ N ที่เล็กที่สุดที่หมายถึงการซ้ำ ไม่มี N
    ในบันทึก การทบทวนรายการที่ถอน #13), `stack` (`BEST_STACK`), `st-<name>` เก้าตัว (`BEST_STACK` + หนึ่งใน `--stream-act`,
    `--glued-equals`, `--closing-line`, `--two-evaluators strict`, `--relation-put`, `--suppress-wrong`, `--factor-fact`, `--loop-trim`,
    `--verified-close`), `best`, `best-route` (`best` + `--system-route`);
  - bed 2 (DeepMind 40 แถว): `bx-control`, `bx-vcc`, `bx-wp-check`, `bx-wp-sentence` (hint: วัดเท่านั้น), `bx-conv`, `bx-wp-silent`,
    `bx-wp-fact`, `bx-route`, `bx-vclose` (`--verified-close` เดี่ยว: ทำงานเมื่อ answer close ตัด loop ซึ่งต้องมี `--answer-close`
    จึงคาดว่าจะแทบไม่ทำงานที่นี่), `bx-stack`, `bx-best` (`BEST_STACK` + สามจุด ไม่มี fence), `bx-best-route`, `bx-stack-all`
    (`BEST_STACK` + flag เดี่ยวทั้งเก้าพร้อมกัน);
  - ขั้นสุดท้าย: `final` / `bx-final` (flag จาก JSON ของ `select_best.py`, `FINAL_FLAGS`) และ `final-control` / `bx-final-control`
    บนแถวใหม่
  `forced` ยังรู้จักใน launcher แต่ไม่มีขั้นใดรัน (hint ตัดพร้อม T26)
- **การตรวจ stamp ราย arm** (`scripts/colab/arm_stamp.py` ที่ `run_sandbox_available.sh` รันกับทุก arm ก่อนเริ่มใดๆ; exit 5 เมื่อปฏิเสธ;
  `NO_STAMP_CHECK=1` เริ่มได้พร้อมคำเตือน): flag ของ arm ตามที่ tir4b รับ ไม่รวม flag ของ harness ต้อง hash ตรงกับชุดที่มี stamp ของ commit
  นี้ (tree สะอาด ไม่ข้ามขั้นใด); arm ที่รันโค้ดของ model ผ่านด้วยส่วนบน PC พร้อมระบุส่วนที่รันโค้ด; `final` / `bx-final` ผ่านเมื่อทุกหน่วย flag
  อยู่ในชุดที่มี stamp หรือในส่วนที่รันโค้ด ชุด pilot ของ gate เพิ่ม `pilot-stack`, `pilot-st-*` เก้าชุด และ arm ใหม่ของ bed 2
- **ขั้นสุดท้าย `pb`** `pb-select`: `scripts/colab/select_best.py` อ่าน records ของ `pc` และใช้กฎใน docstring ที่กำหนดก่อนมีผลใดๆ: ต่อการเทียบ
  บนคู่ (โจทย์, seed) ที่ทั้งสอง arm ตอบ variant ถูกรับเมื่อนำอย่างน้อย 2 คู่ที่ต่างกัน และ sign test ด้านเดียวให้ p < 0.05 ทั้งตาม rule score
  และตัวให้คะแนน exact ("ตัดสินไม่ได้" ไม่นับว่าถูก) ชนะน้อยที่สุดคือ 5-0 จุดที่เลือก: stack เทียบ control (สอง bed; ถ้า control ชนะ ฐานเป็นชุดว่าง
  และไม่รับ flag เดี่ยว), flag เดี่ยวแต่ละตัวเทียบ stack, `--verified-close` (สอง bed), convention, Sandbox, wrong path, `--verified-candidate-close`,
  `--system-route` (สอง bed บน `best`); จุดสอง bed รวมคู่และ bed ที่ฝ่ายอ้างอิงชนะมีสิทธิ์ยับยั้ง; hint ไม่ถูกรับเลย; tir4b ตรวจชุดรวม
  (`tir4b.flag_checks`) `pb-run`: `final`, `final-control` บน MATH ใหม่ 20 แถว และ `bx-final`, `bx-final-control` บน DeepMind ใหม่ 40 แถว สอง seed
- **แถวใหม่** (`scripts/pc/fresh_rows.py` seed 1127 สุ่มบนเครื่องนี้; id ใน `results/fresh-1127/ids.json` ข้อความใน `mip-work/fresh-1127`):
  id ที่เคยเห็น 409; MATH-500 ที่ยังไม่เคยเห็น: ระดับ 1 18, ระดับ 2 41, ระดับ 3 48, ระดับ 4 59 (166); สุ่มระดับละ 5 (20) DeepMind ตามสัดส่วน
  ของ bed 2: ยังไม่เคยเห็น 9,931-9,997 ต่อ module; สุ่ม 40
- **ไฟล์ session** (`mip-work/l4-session3/mkplan.py`; ตัวเก่าเก็บเป็น `mkplan-a016219.py`, `--legacy`): `--card L4|A100`, `--inflight N`
  (ค่าเริ่มต้น 36: ค่าสูงสุดที่วัดได้ของ L4), `--samples 2`, งบ `--sx-min 30 --pc-min 480 --pb-min 120 --fb-min 12` ขั้น s0, sx (ทุก arm
  ของ `pc` และ `final` / `bx-final` ด้วยชุดรวมใหญ่ที่สุด bed ละหนึ่งแถว arm ละหนึ่งคำตอบพร้อมกัน เป็นคลื่นไม่เกิน `--inflight` arm: บน L4
  คลื่นเดียว 34 arm; แล้ว `select_best.py` บน records ของ smoke), sp, pc (32 arm สอง seed), pb-select, pb-run, fb (`B_ARMS='base treat write'`)
  งบของแต่ละ arm คืองบของขั้นลบ 3 นาที
- **ขนาด:** ที่ token ระดับกลางของแผน `pc` มีราว 13.3M token (ราว 2,460 นาทีที่ 90 tok/s): `pc` 480 นาทีจะตัดทุก arm ที่ส่วนหนึ่งของแถว
  การ์ด `--inflight` และงบเป็นการตัดสินของผู้พัฒนาหลัง card smoke; `select_best.py` อ่านคู่ที่ทั้งสอง arm ทำเสร็จ

## 0b. การทดสอบเทียบการ์ดและรูปแบบของ session (2026-11-27)

**วัดแล้ว** (4B NVFP4 W4A8 · llama.cpp+MIP; 12 arm เดียวกันผ่าน mux บน MATH 20 ข้อของ pilot 2 sample ระดับละ 12 นาที `scripts/colab/card_smoke.sh`;
token จากตัวนับของ server บวก slot ที่กำลังทำงาน): Colab L4 36 คำตอบพร้อมกัน **163.7 tok/s** (GPU ใช้ 42% โหลด 5.3 จาก 12 CPU) 3.95 CU ต่อล้าน token ที่
2.33 CU/ชม.; 72 ไม่ start (KV 20.7 GB ราว 17 KB ต่อ token) Colab A100-SXM4-40GB (sm_80 kernel W4A8 ชุดเดียวกัน) 8.16 CU/ชม. วัดจริง: 36 ได้ 238.9 tok/s
(GPU 33%) 72 ได้ 248.6 tok/s (GPU 25%) 9.12 CU ต่อล้าน token; 144 ไม่ start (KV 40.3 GB) **กฎที่ตั้งไว้ก่อน (CU ต่อ token ต่ำกว่า) เลือก L4** การ์ดทั้งสอง
ไม่เต็ม: VM หนึ่งถูกจำกัดด้วยงานฝั่ง host ของ MIP และการหยุดของ channel ต่อคำตอบ (ราว 4.5 tok/s ต่อคำตอบที่ 36) ไม่ใช่ GPU การหยุดจึงกินเวลาของการรันแล้ว
(AGENTS.md: กลับมาดูเมื่อเป็นเช่นนั้น; backlog) L4 สามรอบก่อนหน้าเสียไปกับความผิดของเครื่องมือของ master agent (stage0 เขียนทับ LD_LIBRARY_PATH; sampler
อ่าน list ของ /slots เป็น object) และ memory reaper ของ PC ที่หยุด driver; driver รันเป็น process แยกแล้ว
**รูปแบบของ session** (ผู้พัฒนา: "เปิดหลาย session เลย"): L4 สี่ session พร้อมกัน m1 MATH 19 arm และ fb, m2-m4 arm ของ bed 2 13 ตัว
(C:/Users/top00/mip-work/l4-session3/mkplan_multi.py) สอง seed ทุก arm smoke ก่อนใน session ของตัวเอง; แล้ว select_best.py บนเครื่องนี้จาก record ที่ดึงมา
และ m5 รันขั้นสุดท้ายบนโจทย์ใหม่ FAQ ของ Colab ไม่เผยจำนวน session พร้อมกัน; Google AI Pro ให้ 200 CU ต่อเดือน; notebook รันได้ไม่เกิน 12 ชม. โดยทั่วไป
(24 บน Pro+) เพดานของแต่ละ plan จึงไม่เกิน 10 ชม. gate ผ่านบน `45e4fec` (unit suite 1,772 OK ข้าม 97; 46 flag set; flag ของทุก arm ตรวจกับ stamp ใน dry run)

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
- **ขีดจำกัด** (2026-11-26 พร้อม p5 `best`; **ถูกแทนที่ 2026-11-27** ด้วยแผนแบบพร้อมกัน หมวด 5 "ขีดจำกัดของ session"): `plan.json` (ทุกขั้น) 315 นาที 12.3 CU (งบขั้นรวม 318 นาที: deadline 310 นาทียังตัดขั้นสุดท้ายที่กำลัง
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

**2026-11-27 แผนแบบพร้อมกัน** `sx` และทุก arm ตอนนี้รันในขั้นเดียว (`pc`; `sx` บน 2 แถว) ผ่าน channel mux ซึ่งทำแค่ส่งต่อ: ไม่คำนวณ ไม่ steer
ไม่เขียนอะไร (ask หลัง token ที่เป็น trigger เฉพาะใน arm อื่นได้ plan ว่าง ซึ่งไม่ steer อะไร); แถวในตารางข้างบนใช้ได้ราย arm ที่เพิ่ม: `sp`
(ไม่มีตัวอ่าน: engine ล้วน ไม่มี `MIP_CHANNEL`; ไม่มีคำตอบ); arm ของ bed 2: `bx-control` เหมือน p1; `bx-vcc`, `bx-wp-check`, `bx-wp-sentence`
(arm เปรียบเทียบที่มีป้าย ครั้งสุดท้าย) และ `bx-conv` อ่านคำถามด้วย `candidate_check` และประตูความไว้ใจ (`--verified-candidate-close`,
`--wrong-path`: เฉพาะรูปที่ประตูไว้ใจ 'fixed arithmetic' หรือ 'linear equation' และด้วยใบอนุญาตของมัน) `bx-conv` เพิ่มประโยคธรรมเนียม; ไม่มี
arm ใดที่ software เขียนคำตอบสุดท้ายได้ (การปิดให้ model เขียนค่าของมันเอง) ดังนั้น p5 และสี่ arm นี้คือ arm ที่รัน `candidate_check` และประตู
ความไว้ใจแบบสด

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

**ถูกแทนด้วยหมวด 0a.1 ที่ใดที่ต่างกัน (2026-11-27):** ขั้นตอนนี้คือ s0, sx (เป็นคลื่น), sp, pc (32 arm สอง seed), pb-select, pb-run, fb; `ARM_BUDGET_MIN` ของแต่ละ arm คืองบของขั้นลบ 3 นาที (พารามิเตอร์ของ `mkplan.py`) ไม่ใช่ 27 / 232 / 167 ด้านล่าง

| # | ขั้น | อะไร | งบ | ไปต่อเมื่อ | หยุด session เมื่อ |
|---|---|---|---|---|---|
| s0 | setup | แตก bundle; ตรวจ stamp กับ `BUNDLE_COMMIT`; ตรวจ prefix ของ patch; `SKIP_STOCK=1 MIP_PATCH=... setup_l4.sh` (build ของ MIP, GGUF, tokenizer); `bin-mip/llama-server --version` | 25 นาที | ออก 0 | ล้มเหลวใด ๆ |
| sx | smoke ของเส้นทางแบบพร้อมกัน | `CHANNEL=1 CONCURRENT=1 ARMS="control convention tool fence best" ROWS=smoke.jsonl LIVE_EACH=2 ARM_BUDGET_MIN=27`: 5 arm พร้อมกันบน 2 แถว arm ละ 2 คำตอบพร้อมกัน server ตัวเดียว (`-np 11`) ผ่าน mux (`best-route` แทน `best` ตามเงื่อนไขของมัน; `mkplan.py --smoke-sequential` คืน smoke แบบเดิม 38 นาที) | 30 นาที | ทุก arm จบ (หรือถูกตัดตามงบของมัน) ไม่มี traceback ไม่มีอะไรถูกปฏิเสธ request ของทุก arm ถูกส่งถึง (`concurrent.json`) | arm ล้มเองหรือไม่ถูกส่งต่อ: `pc` จะล้มแบบเดียวกัน |
| sp | วัดความเร็ว | `speed_probe.py --arms-file arms.json --rows pilot.jsonl bed2.jsonl --window-s 60 --warm-s 10`: binary และ flag ของ server ของขั้นเองที่ `-np` 8, 16, 32 แต่ละค่าด้วย KV pool ที่กฎให้สำหรับค่านั้น ไม่มี `MIP_CHANNEL`; ต่อค่าราว 1 นาทีเริ่ม server และ stream 70 วินาที (นับ 60 วินาทีหลัง 10); กฎเขียน `slots.json` หลังแต่ละค่า ก่อนค่าแรกเป็น fallback | 8 นาที | เสมอ (ออก 0; ค่าที่ server เริ่มไม่ได้ถูกบันทึกว่าไม่พอ) | - |
| pc | ทุก arm พร้อมกัน | `CHANNEL=1 CONCURRENT=1 ARMS="control convention tool fence best convsys open bx-control bx-vcc bx-wp-check bx-wp-sentence bx-conv" ARMS_FILE=arms.json SLOTS=sp_out/slots.json ARM_BUDGET_MIN=232`: server ตัวเดียว (`-np` = ผลรวมคำตอบพร้อมกัน + 1, `-c` pool ของกฎ) แต่ละ arm มี tir4b โฟลเดอร์ผล port ของ service และป้ายของตัวเอง; arm ของ pilot บน 20 แถว MATH, `bx-*` บน 40 แถวของ bed 2; 1 seed (seed 1) sampling เหมือนเดิม `plan-core.json`: arm แกน `control convention tool fence best open` (p1-p5 และ `so`) ขั้น 170 นาที arm 167 | 235 นาที | เสมอ (arm ที่ถูกตัดตามงบไม่ใช่ความล้มเหลว) | arm ล้มเอง หรือ request ของ arm ไม่ถึง service ของมันเลย |
| fb | พฤติกรรมหลัง fork (เฉพาะ `plan.json`) | `run_fork_bank_1126.sh MODE=behaviour FORKS=/content/forks-gated-r4.jsonl`: B treat และ write บน 6 prefix x 1; C ไม่มี (0 prefix) | 10 นาที | เสมอ | - |

ขั้นเดิมที่ตอนนี้เป็น arm ของ `pc`: p1 `control`, p2 `convention`, p3 `tool`, p4 `fence`, p5 `best`, p6 `convsys`, `so` (`open`) และ `bx-control`,
`bx-vcc`, `bx-wp-check`, `bx-wp-sentence`, `bx-conv` ของ bed 2; `rt` และ `rc` ยังตัดออก (หมวด 0)

**ขั้นแบบพร้อมกัน** (`scripts/colab/run_sandbox_available.sh` `CONCURRENT=1`, `scripts/colab/run_concurrent.py`,
`tools/igc/channel_mux.py`) launcher สร้างบรรทัด tir4b ของทุก arm ด้วย flag ที่มันมีตอนเป็นขั้นของตัวเอง บวก port ของ service ของตัวเอง (8096
ขึ้นไป; 8095 เป็นของ mux) และ `--channel-tag <arm>`; `run_concurrent.py` ปฏิเสธ spec ที่สอง arm ใช้โฟลเดอร์ผล port หรือป้ายร่วมกัน เริ่ม mux ที่
8095 เริ่ม server ครั้งเดียว (`MIP_CHANNEL=127.0.0.1:8095` สัญญาณ `tokprob,cand` top 4) แล้วเริ่มทุก arm พร้อมกัน แต่ละ arm ถูกตัดตามงบของตัวเอง
(`ARM_BUDGET_MIN` 3 นาทีก่อนงบของขั้น SIGTERM ของมัน การเขียน `report.partial.json`, `signals.partial.jsonl` และ `inflight.jsonl` ของ tir4b ช่วงผ่อน
60 วินาทีและการ pack จึงอยู่ในขั้น); การตัดของขั้นเอง (ขีดจำกัดของ session) ถึงทุก arm แบบเดียวกัน `concurrent.json` เก็บการออก การตัด วินาที และ
ว่ามี `report.json` หรือไม่ของทุก arm และตัวนับของ mux; ขั้นล้มเมื่อ arm ล้มเอง หรือเมื่อ request ของ arm ไม่ถึง service ของมันเลย (arm ที่รันโดยไม่มี
การบันทึกคือความล้มเหลว ไม่ใช่ผล)
- **สิ่งที่ mux เปลี่ยนสำหรับ arm: ไม่มี token ใดเปลี่ยน** ตรวจบน PC (`tools/test_concurrent_arms.py` fake server และ tokenizer ตัวแทน; ผมรันเอง):
  สาม arm ของ tir4b พร้อมกันผ่าน mux (บันทึกอย่างเดียว, `--write-convention think`, `--verified-candidate-close`) records ครบทุกอัน ธรรมเนียมถูก
  steer ผ่าน mux และ `ids.jsonl` ของ arm บันทึกอย่างเดียวเหมือนกับ arm เดียวกันที่รันคนเดียวบน server ของตัวเองทุกไบต์ ความต่างเดียว: shim มีชุด
  trigger ชุดเดียวคือ union ของทุก arm; ที่ token ที่เป็น trigger เฉพาะใน arm อื่น (trigger ของ tracker มีแต่ใน `best`) shim ถามและ mux ตอบทันทีด้วย
  plan ว่าง (นับเป็น `local asks`): ไปกลับ loopback หนึ่งรอบ ไม่ steer อะไร และ service ของ arm เองไม่เห็น ask นั้น ทุกข้อความผ่าน loopback เพิ่ม
  หนึ่งช่วงใน Python (สองช่วงต่อ ask): `no plan for slot` ของ shim (การรอ 50 ms) อ่านใน log ของ server เหมือนเดิม
- **การจับคู่:** arm ในกลุ่มเดียวกันใช้แถว seed และ sampling ร่วมกันและรันพร้อมกัน แต่ละตัวทำแถวตามลำดับ การตัดที่เวลาเดียวกันจึงทิ้งพวกมันไว้ที่แถว
  ใกล้กัน; ข้อความยังแยกกันตรงที่ batch ต่างกัน เหมือนระหว่างขั้นแบบเดิม (ไม่จับคู่เกินกว่าแถวและ seed เดียวกัน)
- **CPU** (12 vCPU): งานฝั่ง host ของ MIP โตตาม token ต่อวินาทีรวม ไม่ใช่ตามจำนวน arm: 0.20-0.25 ms ต่อ token ที่สร้าง (วัดบน PC) ที่ 110 tok/s
  รวมจึงราว 2.5 % ของหนึ่ง core และ 8 คำตอบพร้อมกันกับ tir4b ตัวเดียวรับได้เมื่อ 2026-11-26; arm เป็น process แยก (ไม่มี interpreter lock ร่วม)
  12 ตัวบน 12 vCPU ส่วนใหญ่รอ server; mux เป็นงานส่งต่อ JSON อีกหนึ่ง process งานฝั่ง host ถูกจำกัดด้วยยอดรวมที่ probe วัด: ที่สองเท่าของ 72
  tok/s ที่วัดได้ที่ 8 คือสองเท่าของงานที่รับได้เมื่อ 2026-11-26

**กฎของ slot** (`scripts/colab/slot_plan.py` กำหนดก่อนการวัดใด ๆ; brief ของผู้พัฒนา 2026-11-27):
1. จำนวน slot ของ server คือ `np` ที่น้อยที่สุดที่วัดแล้วซึ่ง tok/s รวมอยู่ภายใน 10 % ของยอดรวมที่ดีที่สุดที่วัดได้ ในบรรดาค่าที่รับทุก arm ได้อย่างน้อย
   หนึ่งคำตอบพร้อมกัน (`np - 1 >= จำนวน arm`: slot สำรองหนึ่ง เหมือนทุก launcher ตั้งแต่ 2026-11-11) และ server เริ่มได้ด้วย KV pool ของมัน ทำไม
   น้อยที่สุดภายใน 10 %: คำตอบพร้อมกันน้อยกว่าใช้ KV น้อยกว่าและแต่ละคำตอบเร็วกว่า; เกินนั้น ผลได้ไม่ถึง 10 % ไม่คุ้ม
2. ไม่มีค่าใดภายใน 10 %: ค่าที่ยอดรวมสูงสุดในบรรดานั้น; ไม่มีค่าใดวัดได้ (probe ล้มหรือถูกตัดก่อนได้ผลเช่นนั้น): `np` 16 ไม่ได้วัด บอกไว้ใน
   `slots.json` (ค่าที่น้อยที่สุดที่ probe ที่รับ 12 arm ของแผนเต็มได้)
3. คำตอบพร้อมกันต่อ arm: เท่ากันในทุก arm ของกลุ่ม (arm ในกลุ่มใช้แถวร่วมกัน) อย่างน้อย 1 ไม่เกินจำนวนคำตอบของมัน ผลรวมไม่เกิน `np - 1` เลือกให้
   เวลาที่คาดของ arm ที่ยาวที่สุด (คำตอบ x token กลาง หารด้วยจำนวนพร้อมกัน) สั้นที่สุด แล้วให้เติม slot มากที่สุด; server รันด้วย `-np` = ผลรวม + 1
4. KV pool (`-c` ใช้ร่วมทุก slot ภายใต้ `-kvu`): ผลรวมของคำตอบพร้อมกันแต่ละคำตอบที่ token p90 ของ arm บวก prompt ปัดขึ้นเป็นพหุคูณของ 65,536
   ไม่ต่ำกว่า 524,288 (`-c` ของ pilot 2026-11-26)
ตัวเลขของมัน (`arms.json` ที่ `mkplan.py` เขียน): arm ของ pilot 20 คำตอบ 5,000 token ต่อคำตอบและ 10,000 แทน p90 **สมมุติ** (ไม่มีคำตอบ MATH
ระดับ 1-4 ในบันทึกของ build นี้); arm ของ bed 2 40 คำตอบ 9,133 ต่อคำตอบและ 17,787 เป็น p90 จาก records ที่เก็บของ frozen10 (arm CH, 4B NVFP4
W4A8 · llama.cpp+MIP · Colab L4, 96 คำตอบ, `tokens`): `dm_mul_div_longer` (เฉลี่ย 11,607, p90 19,662) สำหรับ 8 แถว `mul_div` ของ bed 2,
`dm_mixed_longer` (6,994, 13,743) สำหรับ 12 แถว `mixed` และ `add_sub` และสำหรับ 20 แถว `linear_1d` **ไม่ได้วัด** ใช้ตัวแทนที่บอกไว้คือ frozen10
รวม (9,427, 19,463; ตัวเลขของตระกูลที่ยาวกว่า น่าจะสูง); prompt 512 token (ขอบบน: prompt ของ frozen10 37-96 token คำถามยาวที่สุดของ pilot 455
ตัวอักษร) สิ่งที่ได้:

| แผน | `np` 8 | `np` 16 | `np` 32 |
|---|---|---|---|
| เต็ม (12 arm) | รับ 12 arm ไม่ได้ (วัดเท่านั้น) | ละ 1; `-np 13`, `-c 524288` (ต้องการ 165,079); arm ยาวที่สุดที่ 80 tok/s: 913 นาที (arm ของ bed 2) | pilot 1, bed 2 4; `-np 28`, `-c 524288` (ต้องการ 439,564); ยาวที่สุดที่ 90 tok/s: 500 นาที (arm ของ pilot) |
| แกน (6 arm) | ละ 1; `-np 7`; ยาวที่สุดที่ 72 tok/s: 139 นาที | ละ 2; `-np 13`; ที่ 80 tok/s: 125 นาที | ละ 5; `-np 31` ต้องการ 315,360; ที่ 90 tok/s: 111 นาที |

tok/s ในตารางนี้เป็นสมมุติฐานสำหรับค่าที่ยังไม่ได้วัด (วัดแล้วเพียง 72 ที่ 8); probe แทนที่มัน **เวลาจริงของ `pc` คือของ arm ที่ยาวที่สุด** คือ token ของ
มันที่ความเร็วต่อ slot (ยอดรวมหารด้วยคำตอบพร้อมกัน): ด้วยจำนวนพร้อมกันข้างบน มันใกล้กับ token ของขั้นหารด้วย tok/s รวม เพราะกฎทำให้ arm เท่ากัน

ตัวรัน (`vm_stages.py`) เริ่มขั้นถัดไปเฉพาะเมื่อขั้นก่อนออก 0 หรือถูกตัดตามงบของตัวเอง ความล้มเหลวหยุดทุกขั้นหลังมัน **ลำดับ:** setup หยุดได้ทุกอย่าง;
smoke (เส้นทางแบบพร้อมกันบน 2 แถว) หยุด `pc` ได้; probe ไม่หยุดอะไร; `pc` รันทุก arm พร้อมกัน การตัดจึงปฏิบัติต่อทุก arm เหมือนกัน (งบของแต่ละ
arm เท่ากัน); `fb` ท้ายสุด arm ที่รันโค้ดของ model (`tool`, `fence`, `best`, `open`) รันข้าง arm อื่นใน `pc`: ลำดับที่ให้ `so` อยู่ท้าย (คำตัดสินของ
ผู้พัฒนา 2026-11-26) ป้องกัน arm ก่อนหน้าจากความล้มเหลวของโค้ดของ model; ที่นี่ arm ที่ล้มจบลำพัง (process ของตัวเอง) และขั้นอ่านมันตอนจบ
การขีดทิ้ง `fb` หรือ arm คือเอามันออกจากแผน (`plan-core.json` มี arm แกนและไม่มี `fb`)

**flag ของทุก arm ของ pilot** (นอกจากของ harness: `--rows`, `--samples 1 --seed 1`, `--live` (จำนวนตามกฎของ slot ตั้งแต่ 2026-11-27; เดิม 8), `--ids`, `--exact-score`, `--channel-port`
(ของแต่ละ arm เองตั้งแต่ 2026-11-27; 8095 ตอนนี้เป็นของ mux) และ `--channel-tag <arm>`): channel แบบบันทึกอย่างเดียว `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate` และไม่มีอะไรที่ใส่หรือ steer ยกเว้น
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

**arm ของ bed 2 `bx-*`** (แผนแม่บท T24; **เป็น arm ของขั้นแบบพร้อมกัน `pc` ใน `plan.json` ตั้งแต่ 2026-11-27** ไม่อยู่ใน `plan-core.json`; ต้นทุนอยู่ในหมวด 7 ข้อ 5; ค่าประมาณในย่อหน้านี้เป็นของ 2026-11-26) เหตุผล: บน MATH กลไกใต้ประตู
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

**ขีดจำกัดของ session** (2026-11-27 แผนแบบพร้อมกัน; L4 2.33 CU/ชม.): งบของ `plan.json` s0 25, sx 30, sp 8, pc 235, fb 10 = 308 นาที;
`max_minutes` 315, `max_cu` 12.3 (เหมือนเดิม); deadline ของ driver คือ min(315, 12.3 / 2.33 x 60) - 5 = 310 นาทีหลังเปิด VM; 235 นาทีของ `pc` คือ
สิ่งที่ขีดจำกัดนั้นเหลือหลังงบอื่น (ที่ตัวเลขกลาง ขั้นเต็มต้องการราว 470 นาที: arm ของมันจึงถูกตัดที่นั่น หมวด 7 ข้อ 5) `plan-core.json`: s0 25, sx 30,
sp 8, pc 170 = 233 นาที; `max_minutes` 245 (งบ + 12), `max_cu` 9.6 (245 / 60 x 2.33 = 9.51); 170 นาทีของ `pc` ให้แต่ละ arm ของ 6 arm ได้ token เท่าที่
ขั้น 35 นาทีของแผนแบบเรียงให้ที่ 72 tok/s (6 x 35 x 60 x 72 = 907,200 token ที่ 90 tok/s) `poll_s` 120; `new_wait_total_s` 3600; VM ถูกหยุดภายใน
deadline บวก 5 นาทีไม่ว่าการดึงจะเป็นอย่างไร (R17)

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

## 7. รายงาน 9 ข้อ (2026-11-27 แผนแบบพร้อมกัน)

1. **จำนวน:** `sx` 5 arm x 2 แถว x 1 seed = 10 คำตอบ; `pc` ใน `plan.json`: 7 arm ของ pilot x 20 แถว x 1 seed = 140 คำตอบ และ 5 arm ของ bed 2
   x 40 แถว x 1 seed = 200 คำตอบ รวม 340 (`plan-core.json`: 6 arm x 20 = 120); `fb` 6 การต่อ (B treat) และ 6 การเขียนที่ไม่มี token; `sp` สร้าง
   stream ของ probe (ราว 70 วินาทีต่อจำนวน slot) ไม่มีคำตอบ คำตอบที่สร้าง: 350 (`plan.json`), 130 (`plan-core.json`) ด้วยงบของแผนเต็ม คำตอบของ
   `pc` ราวครึ่งหนึ่งจบที่ตัวเลขกลาง (ข้อ 5)
2. **ชุด:** arm ของ pilot: MATH-500 test, id ของ census (แถวพัฒนาตั้งแต่ 2026-11-26), `pilot.jsonl` (20) และ `smoke.jsonl` (2 แถวแรกของมัน) id ใน
   `results/sandbox-available/rows.json` ข้อความอยู่นอก repository Bed 2: 40 แถว DeepMind ที่จับด้วย seed 1126 ไม่รวม 368 id ที่เคยเห็น
   (`scripts/pc/bed2_rows.py`, id `results/bed2/ids-1126.json`, ข้อความ `C:\Users\top00\mip-work\bed2-1126\rows.jsonl` อัปโหลดเป็น
   `/content/bed2.jsonl` ตรวจด้วย `session3_uploads.py --bed2-rows`) `fb`: fork bank ที่ผ่านประตูใหม่รอบ 4 (`forks-gated-r4.jsonl`: B 6 prefix บน
   6 คำถาม dm_mul_div_longer 5 และ dm_mixed_longer 1 จากคำตอบถูกทั้งหมด; C 0)
3. **ความยาก:** pilot MATH ระดับ 1-4 (L1 5, L2 5, L3 6, L4 4); smoke 2 แถวแรกของมัน; bed 2: DeepMind `linear_1d` 20 (interpolate) และเลขคณิต
   `mul_div_multiple` 4, `mul_div_longer` 4, `mixed` 3, `mixed_longer` 3, `add_sub_multiple` 3, `add_sub_longer` 3 ตามที่จับได้
4. **ชนิด:** pilot: Algebra 7, Intermediate Algebra 4, Prealgebra 4, Precalculus 2, Number Theory 1, Counting & Probability 1, Geometry 1;
   ตามชั้นของ census formula 5, solve 5, enumerate 5, needs-modelling 5; **ไม่มีข้อใดเป็นการคำนวณคงที่ (0 จาก 20)** Bed 2: สมการเชิงเส้นตัวแปร
   เดียว 20 (อ่านเป็น 'linear equation' 20 จาก 20 บน PC) และการคำนวณคงที่ 20 (route (a) ตอบได้ 20 จาก 20 บน PC; ไม่มี arm ใดที่นี่ใช้ route
   model เป็นผู้ตอบ): **20 จาก 40 เป็นการคำนวณคงที่** ครึ่งเลขคณิตของ bed 2 จึงวัดการแตะของ software บนการคำนวณคงที่ และครึ่งเชิงเส้นวัดการตรวจ
   บนสมการที่แก้แล้ว ไม่เคยวัด MIP นำการให้เหตุผลบนคำถามแบบ MATH `fb`: การคำนวณคงที่ พฤติกรรมของ model หลังการกระทำ
5. **เวลาและ compute unit ที่คาด** (เลขคณิตของ accelerator_cost.py, unit = 2.33 CU/ชม. x นาที / 60) วัดแล้ว: อัตรา 2.33 CU/ชม.; setup build เดียว
   656 วินาที (2026-11-25); 72 tok/s รวมที่ 8 คำตอบพร้อมกัน **ไม่ได้วัด:** ยอดรวมที่ 16 และ 32 slot (probe ตัดสิน; สมมุติฐานสามค่า: 72 ไม่มีผลได้; 90;
   110) ที่ 10 คำตอบพร้อมกันสำหรับ smoke (72-80) token: คำตอบของ pilot 3,000 / 5,000 / 10,000 **สมมุติ** (ไม่มีคำตอบ MATH ระดับ 1-4 ในบันทึกของ
   build นี้); ของ bed 2 ต่อ arm จาก records ของ frozen10 รายตระกูล ต่ำคือมัธยฐาน กลางคือค่าเฉลี่ย สูงคือ p90: 370,538 / 365,324 / 711,472 token
   (`linear_1d` **ไม่ได้วัด** ใช้ตัวเลขรวมของ frozen10 แทน; frozen10 คือ arm CH มี stack: arm ที่ไม่มีอาจเขียนยาวกว่า); `fb` เหมือนเดิม

   `pc` อย่างเดียว นาทีที่ไม่ถูกตัดที่ 72 / 90 / 110 tok/s รวม (token / ยอดรวม; กฎทำให้ arm เท่ากัน arm ที่ยาวที่สุดจึงใกล้ค่านี้):

   | แผน | Token (ต่ำ / กลาง / สูง) | ต่ำ | กลาง | สูง |
   |---|---|---|---|---|
   | แกน (6 arm x 20) | 360,000 / 600,000 / 1,200,000 | 83 / 67 / 55 | 139 / 111 / 91 | 278 / 222 / 182 (ตัดที่ 170: เสร็จ 61 / 76 / 93 %) |
   | เต็ม (7 x 20 + 5 x 40) | 2,272,690 / 2,526,620 / 4,957,360 | 526 / 421 / 344 | 585 / 468 / 383 | 1,148 / 918 / 751 |

   ทุกกรณีของขั้นเต็มเกิน 235 นาทีของมัน: ส่วนของแถวแต่ละ arm ที่เสร็จที่นั่นคือ 45 / 56 / 68 % (ต่ำ), 40 / 50 / 61 % (กลาง), 20 / 26 / 31 % (สูง)

   session แบบพร้อมกันเทียบแบบเรียง (s0 10.9 นาทีวัดแล้ว; sx ที่ 10 คำตอบพร้อมกัน 72-80 tok/s: 7.2-7.9 / 11.4-12.6 / 21.8-24.1 นาทีรวมการเริ่ม;
   sp 6.5 นาที; `pc` + 1 นาทีสำหรับการเริ่ม ไม่เกินงบ; `fb` 1.7 / 2.3 / 3.7):

   | | ต่ำ | กลาง | สูง |
   |---|---|---|---|
   | **แกนแบบพร้อมกัน** (`plan-core.json`) ที่ 72 / 90 / 110 tok/s | 110 / 92 / 80 นาที; 4.26 / 3.59 / 3.12 CU | 170 / 141 / 121 นาที; 6.60 / 5.47 / 4.69 CU | 212 / 209 / 209 นาที; 8.22 / 8.13 / 8.13 CU (pc ตัดที่ 170) |
   | **เต็มแบบพร้อมกัน** (`plan.json`) ยอดรวมใดก็ตามในสามค่า | ราว 262 นาที; 10.2 CU | ราว 266 นาที; 10.3 CU | ราว 279 นาที; 10.8 CU (ทุกกรณี pc ตัดที่ 235) |
   | เต็มแบบพร้อมกัน ไม่ตัด token กลางที่ 90 tok/s | | 500 นาที; 19.4 CU | |
   | แกนแบบเรียง + `so` (แผน 2026-11-26: s0, sx, p1-p5, so; 72 tok/s ที่ 8) | 116.6 นาที; 4.53 CU | 179.1 นาที; 6.96 CU | 258.9 นาที; 10.05 CU |
   | ทุกขั้นแบบเรียงของ 2026-11-26 (ไม่มี bed 2) | 133.2 นาที; 5.17 CU | 205.5 นาที; 7.98 CU | 297.6 นาที; 11.56 CU |
   | ทุกขั้นแบบเรียง + 5 arm ของ bed 2 เป็นขั้น (8 พร้อมกัน 72 tok/s ไม่ตัด) | 567 นาที; 22.0 CU | 633 นาที; 24.6 CU | 1,126 นาที; 43.7 CU |

   สิ่งที่การรันพร้อมกันซื้อได้: บนแกน 38 นาทีและ 1.5 CU ที่ตัวเลขกลางถ้ายอดรวมถึง 90 tok/s, 9 นาทีถ้ายังอยู่ที่ 72 (ไม่ต้องเริ่ม server ต่อ arm ไม่มีหาง
   ของ arm ที่คำตอบพร้อมกันน้อยลง); บนแผนเต็มอัตราเดียวกัน แต่ห้า arm ของ bed 2 เพิ่มราว 1.8 ล้าน token ที่ตัวเลขกลาง ซึ่งไม่มีการจัดวางใดทำให้ถูกได้ (ราว
   5.6 ชั่วโมงที่ 90 tok/s) **สำหรับผู้พัฒนา:** (a) `plan-core.json` (ทุก arm ของ pilot และ `so` จบที่ตัวเลขกลาง; bed 2 ใน session ถัดไป หรือบน PC layer
   ตั้งแต่ราว 2026-11-27 ซึ่งไม่เสีย unit); (b) `plan.json` ตามที่สร้าง (ทุก arm ถูกตัดที่ 232 นาทีที่แถวใกล้กัน: ที่ตัวเลขกลางราว 10 จาก 20 แถว MATH
   และ 20 จาก 40 แถว bed 2 ต่อ arm); (c) `plan.json` ที่เพิ่มงบของ `pc` ให้กรณีกลางจบ (ราว 470 นาทีสำหรับ `pc` session ราว 500 นาที 19.4 CU; ยอด
   คงเหลือ 154.61 CU เมื่อ 2026-11-26 อ่านอีกครั้งก่อนเปิด VM) ตัวเลขของ probe ตัดสินยอดรวมจริง; บวกได้ถึง 5 นาทีสำหรับการตัดที่ deadline สิ่งที่อาจทำให้นาน
   ขึ้น: คำตอบยาวหนึ่งคำตอบ (งบของแต่ละ arm จำกัดไว้) การรัน kernel ที่ใช้เวลา (tool, fence, best, open) `colab new` รอการ์ด (ไม่เสียค่า)
6. **การ์ด ตามการคำนวณ** (`accelerator_cost.py --card L4 T4 A100 H100 G4`): L4 ตามข้างบน (2.33 CU/ชม. setup 656 วินาที 72 tok/s ที่ 8 วัดแล้ว);
   T4, A100, H100 และ G4 พิมพ์ "no measurement" **ทำไมยังไม่ใช้ A100 ตอนนี้:** (1) ป้าย: ทุกผลที่นี่คือ **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4**
   build สำหรับ sm_89 (น้ำหนัก NVFP4 กับ activation q8_1); A100 เป็น sm_80 build ของมันจึงเป็นอีกสภาพแวดล้อม มีป้ายแยกและไม่รวมกัน (`AGENTS.md` "The
   accelerator is chosen by calculation"); (2) ไม่มีอะไรวัดสำหรับ engine และ build นี้บนมัน (tok/s ที่จำนวน slot ใด setup อัตราสำหรับบัญชีนี้) และการคำนวณใช้
   ตัวเลขที่วัดแล้วเท่านั้น: การ์ดที่ไม่มีได้ speed probe เป็นขั้นแรกของ session ที่มันจะให้บริการ ไม่ใช่ session ของตัวเอง และการวัดของ session นี้เป็นของ L4;
   (3) A100 เก็บไว้สำหรับ T6 (bf16 บน vLLM build ของผลเอง) ไม่ใช่ pilot นี้ งานใหญ่ที่เติม slot ได้มากอาจถูกกว่าต่อคำตอบบนการ์ดใหญ่; probe ของ session นี้
   ให้เส้นโค้งของ L4 เอง ตัวเลขแรกที่การคำนวณครั้งถัดไปใช้ได้ หน่วยความจำ: L4 มี 23,034 MiB; probe เริ่ม server ที่แต่ละค่าด้วย pool ที่ `pc` จะใช้ (`-c 524288`
   ในทุกกรณีของกฎ `-np` สูงสุด 32) pool ที่ไม่พอจึงถูกบันทึกโดย `sp` ก่อน `pc` CPU: 12 vCPU; งานฝั่ง host ของ MIP โตตาม tok/s รวม ไม่ใช่ตามจำนวน arm
   (หมวด 5 "ขั้นแบบพร้อมกัน")
7. **engine และ build:** llama.cpp `1deefcca395743049c3820ab8f9b15043f3e9446` (`LLAMA_REV` ของ `setup_l4.sh`) กับ
   `third_party/llama.cpp/mip-channel.patch` (sha256 prefix `5d9fe2cc2d7f9abf` ไม่เปลี่ยน: mux อยู่นอก server), sm_89, W4A8;
   `qwen35-4b-nvfp4-axion.gguf` ป้ายของทุกขั้น: **4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4** (`sp`: build เดียวกันไม่มี `MIP_CHANNEL` ซึ่ง Gate 1
   แสดงว่าเป็น server แบบ stock; `fb` ก็เช่นกัน)
8. **ทดสอบอะไรและทำไม:** pilot (G9, X8): Sandbox ที่แค่พร้อมใช้ (tool, fence) หรือธรรมเนียมการเขียนในน้ำเสียงของ model เอง เปลี่ยนคำตอบของระบบบนคำถาม
   ที่ต้องให้เหตุผลหรือไม่; อัตราการเปิด; ความครอบคลุมของธรรมเนียมและถูกเป็นผิดเทียบ control; บันทึกแรกของช่วงคิดของ 4B บนคำถามแบบนั้น (หมวด 6) `best`
   (p5): แบบที่ดีที่สุดของแต่ละจุดรวมกันเทียบ control `convsys` (p6): ธรรมเนียมเป็นบรรทัด system arm เปรียบเทียบที่มีป้าย ครั้งสุดท้าย (ไม่ใช้ hint)
   `open` (`so` ตอนนี้อยู่ในแกน): คำตัดสินของผู้พัฒนา โค้ดที่ model เขียนมีแต่ fence ในจังหวะที่ประตู Sandbox เลือก Bed 2 (T24): บน MATH กลไกที่มีประตู
   กระทำบน 0 คำถาม; แถวของ bed 2 คือที่ที่ `--verified-candidate-close` และ `--wrong-path` กระทำได้ ('linear equation', 'fixed arithmetic'): `bx-vcc`,
   `bx-wp-check` เทียบ `bx-control`, `bx-wp-sentence` arm เปรียบเทียบที่มีป้ายข้าง `bx-wp-check` (ครั้งสุดท้าย), `bx-conv` ธรรมเนียมกับทั้งสอง `sp`:
   จำนวน slot ที่การ์ดนี้ให้บริการได้ดีที่สุด วัดจริง สำหรับขั้นนี้และการคำนวณครั้งถัดไป **การรันพร้อมกันเอง:** service ภายใต้ 12 arm พร้อมกัน (ask, plan,
   `no plan for slot`, `service errors`, `stream sync late`, `local asks` ของ mux) `fb`: trade-off บนคำตอบถูกของการปิดของ B ที่บรรทัดที่ตรวจแล้ว (6
   คำตอบถูก) แถวพัฒนา pilot: ไม่อ้างผลได้จากขั้นใด ผลหมายถึงอะไร: arm ธรรมเนียมที่เสียคำตอบถูกเกิน noise ไม่ถูกรับ; โหมดที่เปิด block ไม่เกิน 2 จาก 20 ไม่ไป
   ต่อ (กฎหยุดของ G9 กำหนดก่อนเห็นผล); แบบของ C ที่ทำคำตอบถูกให้ผิดไม่ถูกรับ; ค่าผิดที่ software เขียนหยุดกลไกนั้น (ไม่มี arm ใดที่นี่ให้ software เขียนคำตอบ
   สุดท้าย; `best-route` เฉพาะตามเงื่อนไขของมัน)
9. **ทุก flag ของทุก arm** (อ่านจาก argparse และโค้ดของ `tools/igc/tir4b.py`, `scripts/colab/run_sandbox_available.sh`, `scripts/colab/run_concurrent.py`,
   `scripts/colab/speed_probe.py`, `scripts/colab/run_fork_bank_1126.sh`, `tools/igc/fork_probe.py` และ `scripts/colab/smoke_l4.py`):
   - **Harness ทุก arm ของ tir4b:** `--model /content/mip-work/q4b-hf` (tokenizer และ chat template); `--server http://127.0.0.1:8093` (llama-server
     ตัวเดียว); `--rows FILE` (`/content/pilot.jsonl`, `/content/smoke.jsonl` ใน `sx`, `/content/bed2.jsonl` สำหรับ `bx-*`); `--out DIR`
     (`<OUT>/pilot/<arm>` arm ละหนึ่ง); `--samples 1` (หนึ่งคำตอบต่อแถว); `--seed 1` (seed ของแต่ละแถว ใช้ร่วมทุก arm); `--live N` (คำตอบพร้อมกัน: 2 ใน
     `sx` จำนวนตามกฎของ slot ใน `pc`); `--ids` (บันทึก token id พร้อมช่วงที่ software ใส่); `--exact-score` (คำตัดสินของ exact scorer ข้างของกฎ; ให้คะแนน
     เท่านั้น); `--channel-port P` (MIP service ของ arm เอง 8096 ขึ้นไป); `--channel-tag ARM` (mip_id ของแต่ละ request ขึ้นต้นด้วย `ARM/` ซึ่ง mux ใช้ส่งต่อ;
     ใหม่ 2026-11-27 เป็น flag ของ harness) sampling T 0.6, top-p 0.95, top-k 20 (ของ model card); context เต็ม ไม่มี `--max-tokens`
   - **Launcher, `sx` และ `pc`:** `CHANNEL=1` (build ของ MIP และ channel แบบบันทึกอย่างเดียว); `CONCURRENT=1` (ทุก arm พร้อมกันบน server ตัวเดียวผ่าน
     mux); `ARMS` (arm); `ROWS`, `ROWS_BED2` (แถวของ pilot และของ bed 2); `LIVE_EACH=2` (`sx`: arm ละ 2 พร้อมกัน); `ARMS_FILE`, `SLOTS` (`pc`: ตัวเลข
     ของกฎและการเลือกของ probe; ถ้าไม่มี: fallback); `ARM_BUDGET_MIN` (งบของแต่ละ arm: งบของขั้นลบ 3 นาที พารามิเตอร์ของ `mkplan.py` ตั้งแต่ 2026-11-27; ก่อนหน้า: 27 ใน `sx`, 232 ใน `pc`, 167 ในแกน); `OUT` (โฟลเดอร์ของขั้น)
   - **Server เริ่มครั้งเดียวต่อขั้น:** `-ngl 999 -c CTX -np NP -kvu -fa on --no-cache-idle-slots -ctk q8_0 -ctv q8_0 -cram 0 --prio 2` (`-kvu`: KV pool
     เดียวทุก slot; `-np` คำตอบพร้อมกันของทุก arm + 1: 11 ใน `sx` ตามกฎใน `pc`; `-c` 524,288 ในทุกกรณีของกฎ); `MIP_CHANNEL=127.0.0.1:8095` (mux),
     `MIP_CHANNEL_SIGNALS=tokprob,cand` และ `MIP_CHANNEL_TOKPROB_K=4` (บันทึกอย่างเดียว: ความน่าจะเป็น top-4 ของแต่ละ token ความน่าจะเป็นของ id
     ของ fence ที่เฝ้าดู candidate ของ chain)
   - **mux** (`channel_mux.py` ภายใน `run_concurrent.py`): ฟัง server ที่ 8095 ต่อกับ service ของทุก arm ส่ง union ของ trigger ของทุก arm ให้ shim ส่งแต่ละ
     request ตามป้าย ตอบทันทีด้วย plan ว่างต่อ ask ที่ arm ของมันเองจะไม่ถาม ตัด id ที่เฝ้าดูราย arm; ไม่ steer ไม่คำนวณอะไร
   - **`sp`** (`speed_probe.py`): `--arms-file` (ตัวเลขของกฎ), `--rows` (คำถามของ prompt), `--out /content/sp_out`, `--window-s 60 --warm-s 10` (นับ
     token 60 วินาทีหลัง 10 วินาที), server ตามข้างบนที่ `-np` 8, 16, 32 ไม่มี `MIP_CHANNEL`; stream ของ probe ที่ T 0.6, top-p 0.95, top-k 20,
     `n_predict` 4,096 (ขอบของ stream ของ probe ไม่ใช่คำตอบ)
   - **channel แบบบันทึกอย่างเดียว ทุก arm:** `--channel` (shim stream ทุก token ไปยัง MIP service ของ arm; ไม่มี flag ที่ใส่ จึงไม่ steer อะไร);
     `--stream-detect` (ตัวตรวจ loop อ่านทุก token; นับ ไม่กระทำที่นี่); `--unified-detect` (UnifiedDetector อ่านอย่างเดียวที่ทุก `=`); `--loop-onset`
     (ตัวตรวจของการศึกษา loop นับอย่างเดียว); `--sandbox-gate` (ประตู Sandbox อ่านทุกบรรทัดและบันทึกที่ที่ verifier, executor หรือ enumerator จะเปิดและ
     ที่ที่ block จะคุ้ม; นับอย่างเดียว; เฝ้าดู id ที่เปิด fence ความน่าจะเป็นของมันจึงถูกบันทึกทุก token)
   - **p1 `control`, `bx-control`:** ไม่มีอะไรอื่น **p2 `convention`:** `--write-convention think` (ประโยคบุรุษที่หนึ่งหนึ่งประโยคของธรรมเนียมการเขียน หมวด 5
     steer ที่ต้นช่วงคิดผ่าน channel) **p3 `tool`:** `--sandbox-available tool` (python เสนอในรูปแบบ tool ของ Qwen3.5 เองพร้อมประโยคเดียว "Runs Python
     3 code in a sandbox and returns what it prints."; ไม่มีอะไรบอกว่าใช้เมื่อไร; การเรียกรันบน kernel ทิ้งได้ของ VM คำตอบเป็น tool turn; การรันที่ไม่พิมพ์
     อะไรได้ `[the run printed nothing]` การเรียกที่ไม่มีโค้ดได้ `no code parameter`) **p4 `fence`:** `--execute` (block ```` ```python ```` ที่ model ปิด
     รันบน kernel ทิ้งได้ของ VM ผลกลับเป็น output block) และ `--sandbox-available fence` (บรรทัด system หนึ่งบรรทัด: "A Python 3 sandbox is available.
     A block written as ```python ... ``` is run when the block is closed, and what it prints is shown after it.") **p6 `convsys`:**
     `--write-convention system` (ธรรมเนียมเป็นบรรทัด system; arm เปรียบเทียบที่มีป้าย ครั้งสุดท้าย ไม่ใช้ hint) **`so` (`open`):** `--execute` และ
     `--sandbox-open force` (ที่ประตู Sandbox อ่านว่า block จะคุ้ม steer เฉพาะ fence ไม่มีประโยค; model เขียนโปรแกรม; ฟังก์ชันไม่มีอาร์กิวเมนต์ที่ model
     นิยามแต่ไม่เรียก ถูกเรียกให้ เป็นการกระทำของ `--execute` เอง)
   - **p5 `best`:** stack 2026-11-25 (`smoke_l4.STACK` โดยไม่มี `--channel --stream-detect` ซึ่งอยู่ในชุดบันทึกอย่างเดียว): `--inline-calc` (ค่าที่แต่ละ `=`
     ที่ข้อความปิด), `--mathbackend` (การดำเนินการแบบแม่นตรงของ backend), `--inline-plain` (ค่าอย่างเดียว), `--inline-style general` (จริงภายใต้ทุก
     การอ่านของ `=`), `--no-digit-join` (ไม่มีหลักติดหลังการใส่), `--guard-progress` (หางที่รอบเกือบทั้งหมดใหม่ไปต่อ), `--loop-close` (`</think>` ที่ loop
     ของช่วงคิด), `--answer-close` (loop ในคำตอบได้ cue ของคำตอบสุดท้าย), `--early-cycle` (วงซ้ำตรง 6 รอบเกิน 500 token เป็น loop), `--shape-cap 1024`
     และ `--cover-cap 32768` (ขอบของตัวตรวจ loop), `--think-only` (ใส่ในช่วงคิดเท่านั้น), `--question-quote` (คำของคำถามเองตรงที่ model คัดลอกผิด),
     `--approx-put` (หลัง `X \approx` X ถึง 10 หลักนัยสำคัญ), `--answer-rewind 2` (loop ในคำตอบสุ่มใหม่ ไม่เกินสองครั้ง), `--letter-count` (จำนวนตัวอักษร
     ของสตริงที่ตอนต้น), `--question-line` (`expr = value` ที่ต้นช่วงคิดสำหรับการคำนวณคงที่), `--long-value` (ค่าที่ยาวเกินเป็นขั้น ตัดเหลือ 10 หลัก),
     `--closed-equation` (สมการปิดที่ผิดถอยกลับไปที่ตัวเลขของมัน), `--algorithm-track` (ข้อเท็จจริงและขั้นถัดไปของ tracker), `--repetend` (สัญกรณ์ทศนิยม
     ซ้ำที่อนุญาต), `--steer-needed` (ขั้นแรกของค่าปล่อยให้ model เมื่อมันเป็น token อันดับหนึ่งอยู่แล้ว); + `--write-convention think` + `--execute
     --sandbox-available fence` (เหมือน p2 และ p4) + `--verified-candidate-close` (candidate ที่ model บอก ตรวจแล้วจริงและเป็นคำตอบทั้งหมดโดย
     `candidate_check` และได้ใบอนุญาต `close` ของประตูความไว้ใจ ปิดช่วงคิด; model ตอบด้วยค่าของมันเอง) + `--wrong-path check` (candidate หรือบรรทัด
     สมการปิดที่การตรวจแบบแม่นตรงพิสูจน์ว่าผิด ได้ใบอนุญาต `wrong_path` ถูกถอยกลับ: steer ตัวเปิดการตรวจของ model เองและฝั่งที่ไม่ผ่านพร้อมค่า model
     สรุปเอง) `best-route` เพิ่ม `--system-route` ((a) การคำนวณคงที่ที่ question_read และตัวตรวจ candidate อ่านตรงกัน ตัวประเมินที่สองยืนยัน ตอบทันทีด้วย
     ช่วงคิดว่าง; (b) candidate ที่ตรวจแล้วทั้งหมดถูกเขียนเป็นคำตอบสุดท้าย; (c) คำตอบสุดท้ายที่พิสูจน์ว่าผิดถูกส่งกลับไปช่วงคิดพร้อมบรรทัดข้อเท็จจริง ไม่เกิน
     สองครั้ง) เฉพาะเมื่อการตรวจจากภายนอกรอบ 5 ไม่พบ blocker
   - **`bx-vcc`:** `--verified-candidate-close` (เหมือนใน p5) **`bx-wp-check`:** `--wrong-path check` (เหมือนใน p5) **`bx-wp-sentence`:**
     `--wrong-path sentence` (บรรทัดข้อเท็จจริงและประโยคคงที่; arm เปรียบเทียบที่มีป้ายข้าง `bx-wp-check` ครั้งสุดท้าย ไม่ใช้ hint) **`bx-conv`:**
     `--write-convention think --verified-candidate-close --wrong-path check`
   - tir4b ปฏิเสธการใช้ร่วมกัน: `--write-convention` กับ `--system` และ `--write-convention system` กับ `--sandbox-available` (`think` กับมันอนุญาตตั้งแต่
     2026-11-26 สำหรับ p5); `--sandbox-available` กับ block ที่บังคับ hint fence ที่ steer หรือการปิดหลังการรัน; `--sandbox-open` โดยไม่มี `--execute`
     หรือไม่มี `--channel --stream-detect` โค้ดที่ model เขียนรันบน VM เท่านั้น (`STRATA_SANDBOX_THROWAWAY=1`)
   - **fb** (`fork_probe.py` ต่อ arm: `--model`, `--server`, `--forks /content/forks-gated-r4.jsonl`, `--out`, `--arm`, `--kind`, `--samples 1`,
     `--seed 1`, `--live 8` สำหรับ B; C ไม่มี arm ชนิดของมันไม่มี prefix ใน bank นี้): prefix คือคำตอบที่เก็บไว้ตัดที่ตำแหน่งของมัน; การต่อรันภายใต้ flag
     ของ arm ที่เก็บเองพร้อมการปิด loop และคำตอบ ไม่มี channel B `treat`: ช่วงคิดปิดหลังบรรทัดที่ตรวจแล้ว (การกระทำของ `--verified-candidate-close`)
     model ตอบ; B `write`: ค่าที่ตรวจแล้วเขียนเป็นคำตอบสุดท้าย (`--system-route` (b)) ไม่มี token

## 8. session เดียวหรือสอง ตามตัวเลข

**session เดียว** แกนแบบพร้อมกัน (`plan-core.json`) ใส่ได้ใน L4 session เดียว: 80-212 นาที 3.1-8.2 CU ตลอดสมมุติฐาน token สามระดับและยอดรวม
สามค่า (ข้อ 5); แผนเต็ม (`plan.json`) รันจนถึงขีดจำกัด ราว 262-279 นาที 10.2-10.8 CU โดย arm ของ `pc` ถูกตัดที่นั่นทุกกรณี; ให้จบที่ตัวเลขกลางต้องใช้ราว
500 นาที 19.4 CU สอง session จะจ่าย setup สองครั้ง (656 วินาที 0.42 CU) โดยไม่มีขั้นใดรออีกขั้น; arm ของ bed 2 รอ PC layer (ไม่เสีย unit) หรือ session
ถัดไปได้ ยอดคงเหลือ: 154.61 CU ตามบันทึก (2026-11-26) อ่านอีกครั้งก่อนเปิด VM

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

**ปัจจุบัน (2026-11-27) แทนบันทึกด้านล่าง:** bundle เป็นของ **`37fedee4c1c99f5281be77b24b8f2af449eeaccc`** (การรวมแบบพร้อมกัน `a894894` บวกทางเลือก
CPU runtime ของ `session_driver.py` และ `scripts/colab/run_gate_vm.sh` ซึ่งไม่ได้ใช้: ผู้พัฒนาตัดสินว่างานที่ใช้แค่ CPU รันบนเครื่องนี้ และเก็บ Colab ไว้
สำหรับ benchmark) master agent รันเองบนเครื่องนี้: unit suite 1,742 test OK (ข้าม 68; `unit-37fedee.log`); integration gate `--fresh` พร้อม checkout
ของ llama.cpp และ shim harness: ผ่านทุกขั้นยกเว้น `wrong-path-fact` ซึ่งล้มด้วย `URLError 10060` ไปยัง fake server ตอนหน่วยความจำเหลือน้อย (ว่าง 0.6 GB
แบบเดียวกับ `two-evaluators` ก่อนหน้า) (`gate-12.log`); resume โดยไม่มี `--fresh` ชุดนั้นผ่านและ gate **ผ่าน** 32 flag set ไม่มีขั้นที่ข้าม (`gate-13.log`)
bundle: 1,578,290 byte, 357 member + 2, `check_bundle: ok`; `session3_uploads.py` กับ `--bed2-rows` จบ 0; `dryrun.py` บน `plan.json` และ `plan-core.json`:
DRY RUN OK 0 failure ทางที่ผู้พัฒนาเลือก (2026-11-27: "run benchmark บน colab ทั้งหมด ยกเว้นสิ่งที่ทำบนเครื่องนี้ได้"): `plan.json` ที่ `pc` มีงบ 480 นาที
(`mkplan.py --full-pc 480`: ทางเลือก (c) ของหมวด 7 ข้อ 5 กรณีกลางไม่ถูกตัด) ขีดจำกัดของ session 565 นาที 22.0 CU ยอด compute unit 154.61 ยังไม่เปิด VM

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
จริง (ตัวแทนบน PC encode แบบ greedy); การเรียกของ Colab เอง (ไม่มีการเรียก Colab) เส้นทางแบบพร้อมกันเพิ่ม: mux กับ shim จริง (ตัวอ่าน C++ ของมันรับ hello ครั้งที่สองและ plan ว่างตามที่โค้ดของ patch บอก; บน PC ตรวจกับ shim ปลอมที่เป็น
Python ไม่ใช่ C++); tir4b 12 process, server ที่ `-np` สูงสุด 32 และ `-c` 524,288 บน L4 พร้อมกัน (probe เริ่ม server นั้นก่อน `sx` รันห้า arm ผ่าน mux);
การรอ 50 ms ของ shim กับ loopback ที่เพิ่มหนึ่งช่วงภายใต้ภาระนั้น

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
