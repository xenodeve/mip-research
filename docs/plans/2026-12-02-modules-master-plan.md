# MIP modules: the master plan (Search, Tools / MCP Adapter, Syntax, the Python mini-sandbox)

Set 2026-12-02 by the developer (translated from the Thai, as the master agent's brief gives it): "write a new master plan that does not involve the modules we already finished (MIP-Math,
MIP-Antiloop), and for the Sandbox only the mini-python part, the same way as the math master plan". This page is the one list of
the open work on **MIP-Search, MIP-Tools / MCP Adapter, MIP-Syntax and the Python mini-sandbox** (the first phase of MIP-Sandbox).
The four drafts stay where they are and are linked from here; this page says what is open in each, in what order, and what the next
action is. Mathematics and the anti-loop stay in the [math master plan](2026-11-25-math-master-plan.md) (parked 2026-12-01, best
config `stack`). The whole-project, multi-language Sandbox is a later phase and is not planned here
([mini-sandbox draft](2026-12-01-python-minisandbox-plan.md), section 7).

**ภาษาไทย:** หน้านี้คือรายการเดียวของงานที่ยังเปิดอยู่ของ MIP-Search, MIP-Tools / MCP Adapter, MIP-Syntax และ Python mini-sandbox
พร้อมลำดับและสิ่งที่ต้องทำต่อ ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([แผนแม่บท ภาษาไทย](#แผนแม่บท-module-ของ-mip-ภาษาไทย)).

## How an agent uses this page

1. **Read it at the start of every session on this repository,** with the math master plan. Start from "Next up".
2. **Update it in the same turn** as the work: a status, a measured number with its build label and its record, a new item.
3. **No item leaves silently.** An item ends as *done* (with the result and where it is recorded) or *cancelled* (with the measured
   or stated reason). A plan that is partly built is listed with what is not built.
4. **A new idea gets an item here before it gets code,** with its case stated without any set's wording, its gate, and its reach
   (the distinct questions on record whose wrong answers it could have changed).
5. The rules are `AGENTS.md`; the current state of every mechanism is the catalog (`docs/INDEX.md`); this page is the order of work.

Status words: **done**, **partly** (what is missing is named), **open** (not started), **running**, **blocked** (by what),
**decide** (the developer's decision), **deferred** (with the reason), **cancelled** (with the reason).

**Item ids.** Q = shared procedure and harness, SE = Search, DK = the Dynamic Knowledge System (under Search), TL = Tools / MCP
Adapter, SY = Syntax, PY = the Python mini-sandbox.
Two letters, so no id collides with the math plan's (its S14, T12, T13, G9, G11-G13, X9 are cited here as "math S14" and so on).

**Where each number comes from.** Every number below carries one of these marks:

| Mark | Record |
|---|---|
| [R] | `results/modules-1201/pc-runs-1201.json` (PC runs of 2026-12-01 / 02, ids and counts only) |
| [SR] | `results/modules-1201/search-rows.json` (the Search rows' draw and split) |
| [CR] | `results/modules-1201/cruxeval-rows.json` |
| [B1] | `results/tools-b1/ids.json` |
| [M1] | `results/bed4/m1-final.txt` (Colab session 3, stage m1) |
| [MP] | the math master plan, "Ruled 2026-12-01, for the parallel modules" (the Syntax census and the B1 note) |
| [SD] | the [Search draft](2026-12-01-mip-search-plan.md)'s head note: the master agent's CPU checks on first pass F, 2026-12-02 |
| [brief] | the master agent's brief of 2026-12-02; **no record in the repository yet** (to be recorded by Q2) |
| [SE1] | `results/modules-1201/se1-detect.json` (SE1's read of F's `tokprob`) |
| [DK] | `results/modules-1201/dk-pathb-reach.json`, written by `scripts/pc/dk_pathb_reach.py` (Path B's reach on record; CPU, 2026-12-02) |
| [RFC] | the developer's [DKS RFC v2.2](2026-12-02-dks-rfc.md), copied verbatim |
| [UB] | the developer's [DKS / DKV update brief](2026-12-02-dks-dkv-update-brief.md) of 2026-12-02, copied verbatim (three names, the Procedural plane, in-think injection) |
| [HF] | the Hugging Face listing of `wikimedia/wikipedia`, config `20231101.en`, read 2026-12-02: 41 parquet files, 11,630,929,031 bytes |

Every result here is **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** unless its line says otherwise; the Search runs on the RTX 5060 Ti,
the CRUXEval pilot on the RTX 4070 SUPER [R]. Nothing is pooled across builds, engines or cards.

## Where the work stands (2026-12-02)

| What | State | Record |
|---|---|---|
| Signals parity on the PC build (math S14): A signals off vs off, B off vs `tokprob,cand` k 64; 4 rows x 1 seed, 1 in flight | token ids identical 4 of 4 in A and in B. Cost of the signals, one run each: 277.9 s against 244.5 and 250.2 s for the same 20,480 tokens, about +12 %; 237.6 B a token in `signals.jsonl` | [R] `parity` |
| Search probe P: 24 questions (12 PopQA, 12 SimpleQA) x 1 seed, control, signals on | 17 of 24 answers stuck by the repeat check with no reply; PopQA 3 right, 1 hedged; SimpleQA 0 right, 3 wrong | [R] `probe_P` |
| Search first pass F: control (record only), signals `tokprob,cand` k 64, 240 questions x 2 seeds = 480 answers (160 PopQA, 80 SimpleQA; chunks f-00..f-07) | **412 of 480 answers stuck by the repeat check with no reply** (PopQA 274 of 320, SimpleQA 138 of 160). PopQA: reader 36 answers right in 24 questions (12 on both seeds, 12 on one), 7 wrong, 2 hedged, 1 declined; rule 22 right. SimpleQA: 0 right, 21 wrong and 1 declined of the 22 that ended. 2,095,164 tokens, 160.8 tok/s; mean tokens an answer 4,099 (PopQA), 4,897 (SimpleQA) | [R] `first_pass_F` |
| First pass F, the part not run | 60 questions (40 PopQA, 20 SimpleQA; chunks f-08, f-09) cut by the 210-minute guard. Counted from [SR] (200 + 100 drawn) less [R]'s ids (160 + 80); [R]'s own `cut` line says "60 PopQA + 30 SimpleQA", which did not fit the drawn sizes; corrected by Q2 (kept as `cut_at_run`) | [SR], [R] |
| First pass F, CPU checks by the master agent | a gold alias appears somewhere in a stuck answer's text for 40 of 144 PopQA and 14 of 77 SimpleQA questions with a stuck answer (a substring count, an upper bound); PopQA's most popular `s_pop` quartile is stuck on both seeds 21 of 37, against 30-41 of 36-46 in the other three; tails of the 412 stuck answers: 328 a repeated line, 83 other, 1 blank | [SD] |
| The `kqa` rule against the reader on F's PopQA | 14 answers (13 questions) rule wrong, reader right: 13 state a gold alias in the reply's opening sentence and elaborate after it, so the final line the rule reads holds none; 1 gives the name without the alias's middle part (not fixed). 0 rule right, reader wrong. After Q1 (rescored, no rerun): rule 33 answers (22 questions), 3 rule wrong, reader right (1 middle part, 2 replies opening with several values), 0 rule right, reader wrong; the corrected score is the reader's | [R] `rule_reader_read` |
| CRUXEval-O pilot (mini-sandbox, control): 20 questions x 2 seeds | rule 34, reader 34 of 40, agreeing on 40 of 40 after the `code_output` fix (rescored, no rerun; 33 at the run); 16 questions right on both seeds, 2 on one, 2 on none; 5 answers stuck in 4 questions, 1 wrong; 214,634 tokens, mean 5,366 an answer | [R] `cruxeval_pilot` |
| Syntax census (CPU) over 6,996 stored development answers, 894 questions (mathematics) | 277 blocks in 76 answers (39 questions), 264 inside the thinking; **0 tool calls**; 2 Python parse failures (1 answer). Apart from it, not on this disk: m1's `tool` arm, 2 tool calls (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4) | [MP]; [M1] |
| Tools B1 set (generated, seed 20261201) | 240 rows (L 80, M 60, C 50, N 50); arm half 117 (L 27, M 27, C 37, N 26): the lookup family is 13 rows short of its first-pass target of 40, so the pool is drawn at `--scale 2` (480 rows, the first 240 identical; chosen before any row was read). **No first pass run** | [B1]; [MP] |
| Sandbox arms live, once | 11 MATH-500 L1-4 questions: `tool` and `fence` (the Sandbox only made available; the model opened the blocks itself, 41 in `fence`) lost 4 and 5 pairs to control, all stuck answers; `open` (`--sandbox-open force`, the fence forced where the gate reads a block would pay) opened 0 of 9, since the gate never read it; `open-cr` 0 / 0. The bias mode has no live record. Arm flags from `scripts/colab/smoke_l4.py`. 4B NVFP4 W4A8 · llama.cpp+MIP · **Colab L4** | [M1] |
| Gates around the runs above | P, F and the pilot ran **without** the PC preflight on the merged tree, without `gate1_parity.py` on the `llama.cpp-mip2` build, and without the shared `engine.lock` (no script implements the lock). A skipped step is not passed (`AGENTS.md`). The unit suite shows 4 failures, environmental and present before, at `cff7d51` | [brief] |

## The four modules

The developer's words (2026-12-01), from the math plan's modules table; status as of 2026-12-02.

| Module | The problem it fixes (the developer) | Status |
|---|---|---|
| **MIP-Search** | "the knowledge cutoff, stale information and guessing (hallucination), by catching the lack of confidence from the candidate softmax and bringing fresh data back as in-context learning" | first pass F read (above); the detector not built; nothing inserted, nothing retrieved. Section SE; [draft](2026-12-01-mip-search-plan.md), [stage 1](2026-12-01-hesitation-detection-draft.md) |
| **MIP-Tools / MCP Adapter** | "the knowing-doing gap (above all small models that will not call a tool), tool ignored (not trusting a tool's result), and cutting the tool-schema bloat in the prompt, with no fine-tune; the MCP Adapter is the same as Tools, widened to the MCP ecosystem that already exists" | B1 set and the `tool_call` scorer built; no dispatcher, no first pass; the MCP Adapter's first version is on Strata-xeno branch `xeno/mip-adapter`, never run with an engine. Section TL; [draft](2026-12-01-mip-tools-mcp-plan.md) |
| **MIP-Syntax** | "the LLM writing code or JSON / tool arguments with a grammar error, by switching the constraint on and off dynamically only inside a code / tool block, never locking the whole answer" | census done: reach 0 on the stored answers; blocked on the tool calls MIP-Tools opens. Section SY; [draft](2026-12-01-mip-syntax-plan.md) |
| **MIP-Sandbox, first phase: the Python mini-sandbox** | inside one answer, short Python runs where the model reasons about a program (one the question gives, or a block it writes in its thinking); in the box; no project, no files, no other language, no state across turns | CRUXEval-O pilot read: little room on that set; no mechanism run on the PC layer. Section PY; [draft](2026-12-01-python-minisandbox-plan.md). **The whole-project, multi-language form is a later phase, not in this plan** |

**Hallucination, caught while the model decodes, is a goal the modules share** (developer, 2026-12-01): Search covers the fact the
model does not know, Tools the call it does not make and the result it does not trust, the mini-sandbox the output of a program it
would predict, Syntax the call or block that would not parse. Counted apart in every Search and Tools result: a wrong answer given
with no hesitation, a retrieved passage that is itself wrong, and a fact with no exact check.

## Rulings in force for these modules (the developer; recorded, not reopened)

1. **The modules run in parallel; the Sandbox is the Python mini-sandbox only in this phase** (2026-12-01, "changed the same day":
   it supersedes the order line "mathematics, then coding through the Sandbox, then the other modules" written earlier that day).
2. **Search's research problems are exactly four** (2026-12-02 [brief]): (1) detect accurately the moment the model starts to hesitate or
   guess, in both shapes: a visible doubt loop, and a confident false fact with no loop (common in other model families); (2) insert
   smoothly (the developer's words; since 2026-12-02 by MIP's steering, ruling 12); (3) whether the retrieved data is right; (4) extracting only the needed part into the token stream. Everything else in
   Search is procedure.
3. **"The model does not trust the tool's result" is decided, not researched** ([brief]; the fix itself ruled 2026-12-01): it is fixed by intervening in the
   token stream (the result's value raised or inserted, as MIP-Math steers); only how much it helps is measured.
4. **Tools / MCP** (2026-12-01): the call not made and the result not trusted are fixed through the token stream; software fills
   the fixed parts of a call and the model writes only the slots (the MCP Adapter design). Tool calls in the thinking first; the
   native call after `</think>` is considered only if that falls short.
5. **Syntax** (2026-12-01): a dynamic grammar constraint only inside a code or tool block, never the whole answer, through an
   existing grammar engine (permissive licence, recorded in `third_party/`). Its reach comes from the tool calls Tools opens.
6. **Existing libraries over our own code** (2026-12-01): `jsonschema`, a BM25 library, a grammar engine. Small sets and GitHub may
   be fetched over the network (PopQA, SimpleQA, CRUXEval, BFCL single-turn); a Wikipedia dump is a separate ask (below).
7. **Code on this PC only inside `--box`** (2026-12-01): approved for a set's own programs and for model-written code.
8. **A retrieved fact is evidence, never an exact check** (2026-12-01): it never licenses a close or a write by software and is
   never called verified.
9. **Baselines from papers are comparison arms only; no rule of MIP changes after a paper** (2026-12-01).
10. **The Colab confirmation waits until the NVFP4 work is finished** (2026-12-01): then one session for every ready module, the
    card by calculation (the L4 measured 3.95 CU against the A100's 9.12 per million tokens,
    [session 3 plan](2026-11-26-colab-session3-plan.md) 0b). Other models only after MIP's whole scope.
11. **Withdrawn 2026-12-02 by ruling 12** (kept as written): **Settled by the rules** (master agent, 2026-12-01): a passage MIP inserts unasked is not exempt from the rule of voice; only
    the reply of a tool the model called is. So retrieval goes the Tools route: MIP opens the call (its opening tokens alone, no
    sentence), the model writes the query, the passage returns as the tool's reply, plain.
12. **Where MIP can steer, it steers** (developer, 2026-12-02: "ส่วนไหนที่ทำการ steer ด้วย MIP แบบปกติได้ให้แก้ไขมาใช้ทั้งหมดเลยในแผนของเรา" (translated: "wherever MIP can steer in its usual way, change our plan to use it, all of it"); and before it, on the playbooks: "use MIP as usual to intervene in the token stream"). Every insertion the plan makes goes through MIP's own steering in the token stream, in the model's voice. For Search and DK: at SE1's mark MIP steps back before the guessed name, software forms the query, retrieves and extracts, and MIP steers the extracted fact into the thinking (DK2, SE3, SE5). The opened call (the model writes the query, the passage as the tool's plain reply) is kept as a labelled comparison arm; Path B is the fallback for an engine without MIP (B3). What it does not lift: ruling 8 (no close, no write, nothing after `</think>`); a steered fact is its own recorded kind, class guided by software, sub-label "retrieved"; every steered atom is checked against the gold independently, split by answers that ended right and wrong, and a wrong atom steered is the finding that stops the mechanism; the rule of voice in full (the atom is no longer a tool's turn): no source tag, no "according to", provenance only in the record, no second model rewrites, so an atom whose text holds the second person, an imperative or markup is not steered and is counted declined; any frame string goes into `tools/igc/intervention_texts.py` with its test. Without `tokprob` nothing is steered (no SE1 mark) and there is no tool line to fall back on. **Audited the same day, the other modules already act in the token stream:** Tools TL4 (the call's opening biased or forced), TL5 (the result's value raised or inserted), TL6 (the fixed parts forced); Syntax SY2 and SY5 (skeleton plans, one-step bans); the mini-sandbox PY4 (b), PY5, PY6 (the steered value, the step back, the fence opened alone). A tool's own reply stays the tool's turn. A value software could compute without the call is a backlog line at most, its reach from TL3.

What holds for every item below, from `AGENTS.md`: the hash split fixed before reading (arm half, final half; tune and check inside
the arm half); each arm paired with its reference on one card, rows and seeds; the pass rule (a lead of at least 2, one-sided sign
test p < 0.05, rule and API reader both) and the stop rule (more right answers turned wrong than fixed); the best config chosen on
the arm half and confirmed on the final half and a fresh set; the nine-item report before every live run; every result with its
build label, its three answer classes, its counts by distinct questions and families, and its tokens against the reference with the
cause (the act, or path noise before the first act); the rule of voice and no hints; every constant with its source; the unit
suite, parity and preflight on the merged tree before any live run.

## Next up, in order

An agent with no other instruction takes the first item that is not blocked. **In hand: at most five**; each names its reach or
the gate it clears. Items 1 and 2 are CPU and run side by side (item 2 once the developer sets `max_ssd_gb` and the dump is
downloaded); items 3 to 5 need the developer's yes and a nine-item report, one engine at a time.

1. **The gate before any further live run (Q1-Q4; CPU).** The `kqa` rule fixed from a general statement, test first (Q1); the
   record corrected (Q2); the whole unit suite, the PC preflight with each new switch alone and all together, and `gate1_parity.py`
   on the `llama.cpp-mip2` build (Q3; this one step is a GPU run and needs the developer's yes); a script that takes the shared `engine.lock` (Q4). **Reach:** it is the gate of items 3, 4
   and 5; Q1 alone can move the rule's score on 13 of the 14 answers (13 questions) where rule and reader differ on F [R].
2. **Search problem (3): retrieval as pure software, on DK's store (SE4 = DK1; CPU, no model).** The frozen atom table from the
   plain-text English Wikipedia dump, sentence-level BM25 beside a title and alias lookup; gold alias in the top k atoms on the 300
   Search rows. **Reach:** the ceiling of every retrieval arm (DK2, B3, B4, SE6) on the 216 of 240 questions with no right answer in
   control [R] and the 60 not run [SR]. **Blocked** by the developer's `max_ssd_gb` (asked) and the download (11.6 GB [HF]). It takes
   the place of SE1, **done 2026-12-02** ([SE1]; the result is in SE1's row).
3. **The `stack` first pass on the 300 Search rows, signals on (SE2; GPU).** The 240 questions of F and the 60 not run, x 2 seeds.
   **Reach:** it says how many of the 216 questions remain once the anti-loop acts (the room Search really has), and it fills the
   thin right-answer side of SE1 (36 right answers in 24 questions, 20 answers on the tune side [R]; the draft's gate asks 30
   questions per class on tune). Expected about 270 minutes at F's rate and lengths (600 answers x about 4,400 tokens at 160.8
   tok/s [R]); that is past the 210-minute guard that cut F, so the guard is set for this run or the pass goes in two sittings; the nine-item report states it again with `stack`'s flags.
4. **The Tools first pass on B1, control (TL1-TL3; CPU build, then GPU).** The dispatcher and the call parser first, then the
   probe and the pass. **Reach:** none on record for this build (a lead on another build: 0 calls in 9 answers, 4B bf16 · vLLM ·
   A100, `docs/sandbox.md`); the pass gives F1-F5 by distinct questions and so the reach of TL4-TL7, and the first tool calls on
   record for Syntax (census: 0 [MP]).
5. **The mini-sandbox on a set chosen for its point (PY1-PY3; CPU first).** The set's programs run in the box as the oracle
   (PY1), the bed with more room built (PY2), then its first pass (PY3). **Reach on record:** 4 of 20 pilot questions hold a miss
   (2 with no right answer on either seed; 5 stuck answers in 4 questions; 6 of 40 answers not right) [R]: too few for a paired arm, so the bed comes first.

**Next, when a place in hand frees, in this order:** SE3 (the fork test of the insertion; needs SE1's point and the developer's
answer on the step back, now ruled); SE5 (extraction, with oracle passages); TL4-TL5
(open the call, the result trusted; order by TL3's counts); TL6 and SY2 together (software fills the fixed parts; the skeleton
route); PY4 (the question's program as software's fixed computation); the baselines (B-items).

**Moved here from the math plan on 2026-12-02** (its "In hand from 2026-12-01" five, nothing dropped): item 1 (one harness) is
**partly**: done `suite_score.py` and its five scorers, open Q3 and TL1; item 2 (CPU stages) is **done**: the Syntax census [MP]
and the B1 set [B1]; item 3 (S14 parity) is **done** [R]; item 4 (the first passes) is **partly**: Search F done on 240 of 300
questions and the CRUXEval pilot done [R], Tools not run (item 4 above); item 5 (mechanisms after the first passes) is this page.

## Q. Shared procedure and harness

| # | Item | Status | Next action and gate | Reach |
|---|---|---|---|---|
| Q1 | The `kqa` rule reads only the reply's final line. The case, stated without a set: a reply states its answer in one sentence and elaborates after it, so the last line holds no answer | **done 2026-12-02** (subagent, Opus) | Restated (`tools/igc/suite_score.py` `committed_statements`, `_alias_reading`): a reply commits where it labels its answer (`the answer is`, `Answer:`, `final answer`, a box; the last such statement), else in its opening sentence and its final line (a final line that is a list item is not a commitment); an alias that stands only as one of several values named there (`X or Y`, `either`, `A and B`, a series `A, B, and C`, a conjunction to a value word) is not right. Tests first on invented replies (`tools/test_suite_score.py`, 19 kqa tests: 9 new, 1 widened). Rescored with no rerun (`scripts/pc/rescore_kqa.py`): F PopQA rule 22 -> 33 answers (13 -> 22 questions) against the reader's 36 (24); rule and reader agree on 317 of 320 (14 disagreements at the run); **0 rule right, reader not**; 3 rule wrong, reader right, each read: the middle-part alias (stays the reader's), and two replies that open with several values (a comma series; two values joined by `and`), which the reader itself called hedged on two other answers of the same shapes. F SimpleQA 0 -> 0, agree 160 of 160; probe P 3 -> 3 (agree 24 of 24); parity runs 0, agree 12 of 12. Not caught (stated in the code): the first item of a series with no comma before its conjunction. The corrected score stays the reader's | 11 of the 14 answers (10 of 13 questions) of F [R] |
| Q2 | The record: [R]'s `cut` line (60 + 30 against 40 + 20 by [SR]); the unit suite's 4 failures at `cff7d51` and the gates not run, which are in no record | **done 2026-12-02** (subagent, Opus) | [R] corrected: `cut` now 40 PopQA + 20 SimpleQA (rows-f-08 and f-09 hold 20 + 10 each), the old line kept as `cut_at_run`; every kqa set carries `rule_right` (Q1), `rule_right_at_run`, the questions behind each and a `rule_reader` block (ids of every disagreement); a `gates` block: the unit suite on record (2026-12-01 22:23, tree `f196c71`, 1891 tests, the 4 environmental failures by name), the signals parity, and what was not run (Q3's preflight and gate1_parity on `llama.cpp-mip2`, Q4's lock) | the record every later count cites |
| Q3 | The merged tree checked whole: unit suite, the PC preflight with each new switch alone on the base and all together (`MIP_CHANNEL_SIGNALS`, `MIP_CHANNEL_TOKPROB_K`, `NOEXACT`, the new suites), `gate1_parity.py` pointed at `C:/AI/llama.cpp-mip2` (stock against patched, channel off; **a GPU run on the RTX 5060 Ti**, its own nine-item report and the developer's yes) | open (not run before P, F or the pilot [brief]); **2026-12-02:** step `t1 tools` in the preflight and the integration gate (16c7fc7); the four environmental failures: card_smoke fixed (the bash on PATH), the other three skip with their reason; suite and gate running on the frozen commit 2afd840 (a detached worktree) | run them, write the stamp, name the 4 environmental failures by test and make them skip with a reason (math T18's rule). Gate: nothing skipped; a skipped step is not passed | gate of every live run |
| Q4 | The shared `engine.lock`: `AGENTS.md` asks for it before any engine starts; no script implemented it [brief] | **done 2026-12-02** (master agent); per card 2026-12-02 (`--gpu N`, a211b82): two servers, one per card, were the practice (the CRUXEval pilot and probe P started together, 2026-12-01) | `scripts/pc/engine_lock.py` (acquire / release / status): refuses while an engine is alive (`tasklist`), while free RAM is below the GGUF's size (llama.cpp maps the whole file while loading: the bound's argument), or while the lock is held; a holder whose recorded pid is gone is taken over and said so, one with no pid never. 9 tests against a held lock, a stale one, an engine alive, low RAM (`tools/test_engine_lock.py`); wired into `pc_search.sh`, `pc_firstpass.sh` and `gate1_parity.py` (released on exit). The F driver in the work dir (outside the repo) is not wired: the next live run uses a repo launcher | gate of every live run |
| Q5 | The signals' cost: about +12 % in seconds at k 64, from one run each [R]; `signals.jsonl` is written only when tir4b ends, so runs go in chunks | open | an ABBA repeat when a run's time depends on it; progressive writing of signals if a chunk is lost. Not a gate | none (cost only) |
| Q6 | The API reader on every written-answer test, on this PC only (OpenCode Go, the developer's choice); the rule's, the reader's and the corrected score, every disagreement read | standing | each run's report | every score |
| Q7 | The catalog: a page per module in `docs/INDEX.md` once a module has a measured arm; first passes are recorded in `results/modules-1201/` and here | open | with the first measured arm | readers of the catalog |

## SE. MIP-Search

The four research problems (ruling 2) are SE1 and SE3 to SE5; each is staged with an oracle between the stages, so a later stage
never inherits an earlier stage's errors. SE2 and SE6 to SE8 are procedure.

| # | Item | Status | Next action and gate | Reach |
|---|---|---|---|---|
| SE1 | **Problem (1): detect the moment.** CPU, on F's stored `tokprob` (per token p, the entropy h and the top 64 of a softmax over the raw logits, before temperature: `common/mip-channel.cpp` in `C:/AI/llama.cpp-mip2`; `cand` records only steps where a plan is applied, so it is empty in control by design) | (a)-(f) **read 2026-12-02** (subagent, Opus; CPU; `results/modules-1201/se1-detect.json`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer). Rule and analysis committed before any `tokprob` read (2978818); check read once. Reach: a first name in 114 of 145 tune and 107 of 129 check PopQA stuck answers, 66 of 71 and 60 of 67 SimpleQA; tokprob id equals the stored token at all 392 located tokens. **PopQA, answer level** (not right against stopped right, at the first name's first token), tune AUROC p 0.89, margin 0.84, h 0.89, out-of-top-64 0.90; Youden thresholds read once on check: stuck marked 92/107 (p<=0.456), 96 (margin<=0.540), 86 (h>=2.20), 75 (out64>=0.0575) of 107 answers (45-55 of 61 questions); false marks on stopped right 2, 7, 1, 0 of 7 (6 questions; 7 of the 16 check right answers have a located name, 14 of 20 on tune); precision 0.98, 0.93, 0.99, 1.00 against a base rate 0.93 (lift 1.05, 1.00, 1.06, 1.07; tune 1.10-1.12). Lead before the first repeated line, marked stuck answers, check: median about 640-670 tokens (q1 about 360, q3 about 1,100-1,200), 2 negative. Step-back cost (ruling 2026-12-02), marked answers whose first name is gold, check: 5 of 95, 10 of 104, 2 of 88, 0 of 76. **Shape 2** (stopped wrong, no loop), at the 1.3 moment (the committed value's first occurrence, found 59 of 64): PopQA check 4 wrong against 16 right, AUROC p 0.77, margin 0.64, h 0.81, out64 0.94; at the frozen thresholds 2-3 of 4 wrong marked, right marked 4, 11, 1, 0 of 16. SimpleQA has no right answer (0 of 160), so no negative class and no threshold inside the set; with PopQA's thresholds applied post hoc, its stopped-wrong values are mostly confident: 1-5 of 11 (tune) and 1-4 of 7 (check) marked (p median 0.77 and 0.53): the confident stop-wrong shape is largely not seen by these features. **(d) names inside stuck answers** (17 tune / 16 check PopQA and 4 / 3 SimpleQA questions with a gold name, 40 of the 54; the wrong class is every other emphasised span, 663 names on tune): a difference between right and wrong names is not shown (AUROC 0.46-0.58 tune, 0.45-0.55 check); beside it, the first name gold or not over all tune answers with a name: AUROC 0.85-0.90 (16 gold first names, 11 questions). Reading: the softmax at the first name tells an answer that will not settle from one that will (the loop shape), not which name is wrong; the negatives are thin (14 tune, 7 check answers; 11 and 6 questions against the draft's 30 a class), and lift is capped near 1.13 at a 0.885 base rate. Seed disagreement by first name: 130 of 160 PopQA, 71 of 80 SimpleQA questions (the rule's names are noisy). G4 / G5: the direction is consistent on check (p, h, out64; not margin); undecided until SE2 fills the right-answer side. TriviaQA (G6) unread | (a) **the locating rule, written and committed before any `tokprob` field is read:** for an answer with a committed value, the draft's 1.3; for a stuck answer (412 of 480 have no reply), the first name the thinking proposes as the answer, found from the text alone, and the count of answers where none is found; (b) read p, the top-1 minus top-2 margin and h at that name's first token, with the draft's other signals (2.2); (c) four labels, never pooled: stuck, stopped right, stopped wrong, the two seeds disagreeing; (d) on the 54 questions with a gold alias in a stuck answer, p of the right name against p of the wrong names (a don't-know loop against a re-check loop); (e) thresholds on the tune side by a stated cost argument, read once on check; (f) report, **the two shapes apart**: lead in tokens before the first repeated line, false fires on right answers, coverage and precision beside the base rate inside each set. Gate (draft G4-G5): lift over the base rate inside a set on tune, holding on check; no lift is itself the result. TriviaQA, unread, is the transfer set (G6) | 216 of 240 questions, upper bound [R]; shape 2: 28 answers that ended wrong with no loop (21 SimpleQA, 7 PopQA) [R] |
| SE2 | The `stack` first pass on the 300 Search rows (240 + the 60 not run), signals `tokprob,cand` k 64, 2 seeds, in chunks | open; needs the developer's yes | the nine-item report first (with `stack`'s every flag), after Q1-Q4. Its moments are reported apart from control's, never pooled; a moment after MIP's first act in an answer is marked so. Report tokens against F with the cause | what is left of the 216 after the anti-loop; the right-answer side of SE1 (36 answers, 24 questions now [R]) |
| SE3 | **Problem (2): insert smoothly** (ruling 12: by MIP's steering). A fork test at the detector's point: step back before the guessed name, then the arms: (a) **steered fact**: an oracle fact line (a sentence known to hold the gold) steered into the thinking in the model's voice, the General Style's arm; (b) **opened call**, a labelled comparison arm: the call's opening tokens alone (bias against force), software filling the fixed parts, the model writing the query (needs a `search` tool in TL1's dispatcher); (c) none | unblocked on the rules: SE1's point **done**, the step back **ruled 2026-12-02**; the fork test is a GPU run (its own yes). Arm (a) adds no tool line, so its prompt is control's: **verified 2026-12-02** (the prompt tir4b renders with `--search-steer` equals control's, token for token, end to end against the fake server). **The mechanism is built (2026-12-02, subagent, Opus; CPU, no model):** `--search-steer {dk1,oracle,none}` (`tools/igc/search_steer.py`, a stream detector under `--channel --stream-detect`): SE1's first name located live at each line end (se1_locate's frozen rule), the feature read at the name's first token (`--search-feature`, default `out64`, the highest tune-side Youden J of SE1, 0.722; the plan chose none of the four; out64 needs tokprob k 64), the step back to the start of the name's line, retrieval from the question alone (DK1's store, BM25 on the question over the subject-naming atoms; an oracle file by row id; none), SE5's one fact line, the atom declined when it breaks the rule of voice or holds markup (`tools/igc/voice_rule.py`, moved from the test), steered as a queued plan of kind `retrieved` (raise or force per step, the shim's `did`), an event `retrieved` with atom id, `source_url`, `char_span`, applied and raised / inserted; once an answer; nothing without tokprob; answer class guided by software, sub-label `retrieved` (`answer_class.guided_sub`). The live detector's read equals SE1's offline read on all 254 tune answers of F. **The fork bank** (`scripts/pc/se3_fork_bank.py`, tune side only, out64): 122 forks in 84 questions (PopQA 92, SimpleQA 30; stuck 89 + 28, stopped wrong 2 + 2, stopped right 1), of which the name was gold in 2 (SE1 marks 90 PopQA tune stuck answers at out64, the bank 89: one answer reads 0.057463, SE1's exact tune threshold, a data point, which FROZEN stores rounded to 0.0575; the frozen value is kept); ids and counts in `results/modules-1201/se3-fork-bank.json`, the bank outside the repository. **Built 2026-12-02 (subagent, Opus; CPU, no model):** the fork runner's kind `search` (`tools/igc/fork_probe.py`): from a bank entry the arms `none` (the prefix continued), `step` (the step back alone, the live reseed), `fact` (the extract steered as a plan of kind `retrieved`), `call-bias` and `call-force` (arm (b)); every arm through the token channel (`tir4b.open_channel`, lifted out of `run`, so a fork records the shim's `did` and `applied`), the act applied once at the cut through the live driver (`Rollout.take_stream_action`), no detector on a fork; which forks run is decided once for every arm (a fork the fact arm would not steer is counted and left out of all); forks keyed by F's sample, so a row's two forks stay apart; tune side only. **`none` and `step` both start from the prefix already cut: they differ only by the reseed, so their difference is the draw, not an effect** (written in each run's `arm.json`); the reference for the act is `none`, and the unforked answer for tokens. Arm (b): a `search` tool (one string `query`) in TL1's dispatcher, answered by the same retriever, its reply plain, the atom's provenance on the call's record; the call's opening token alone (the 4B's `<tool_call>`, one id) raised (`mode raise`: only among the model's candidates, the bias arm) or forced, the model writing the tool's name and the query; its prompt carries the tool line (a system turn before control's prompt), recorded in `arm.json`. **Departs from this row's wording:** software does not fill the call's fixed parts (only the opening token is steered, as the task of 2026-12-02 asked); with the oracle retriever the reply does not depend on the query (the oracle answers by row id), so (b) reads whether the call opens and what the query names, not retrieval by the query. **The oracle fact file** (`scripts/pc/se3_oracle_facts.py`, apart from the mechanism, imports none of it): per question a sentence of DK1's store holding a gold alias (BM25 on the question with the alias's tokens as zero-score filters, then the alias as a whole-token run; subject-naming sentences first), resumable on the store being built (every entry read again when more files are done, frozen once read on the finished store; each fork run writes the file's sha256 into every arm's `arm.json`, so the five arms are checked to read one file); written outside the repository, ids and counts in `results/modules-1201/se3-oracle-facts.json`: **78 of 84 questions found on 14 of 41 dump files** (the rest wait for the build; 72 of the 78 name their own article's subject). Dry run on CPU over the real bank (counts only): F's stored prompts equal the prompts the fork runner renders, 122 of 122; **111 forks in 76 questions eligible** (PopQA 89, SimpleQA 22), left out: nothing retrieved 8, the rule of voice 3 (second person 2, instruction 1). **Open before the GPU run:** a sentence holding a gold alias is not checked to be about the question's subject (a short alias, a year or a common word, can stand in an unrelated sentence); a read sample of the file, by the master agent, decides whether the oracle is used as it stands. `tools/dk1/store.Store` now reads finished files only (a `.parquet.tmp` of the build in progress broke every read). Not built: the fake shim does not apply `mode raise` (it forces), so call-bias's raise is checked only on the real shim; recorded: during the `--search-steer` build an exploratory `head` printed the gold aliases of two F rows (one on the check side) into the subagent's context, after the design was settled; no code uses them | from the same stored prefix and seed. Measures: (a) the answer takes the steered fact (its first named value), does not loop after it, the share of step backs whose name was in fact gold (ruling of 2026-12-02); (b) the call opens and the query names the question's subject, read both ways as m1 warns [M1] (a gated opening opened 0 of 9; blocks the model opened ended stuck); tokens against the unforked answer with the cause. Gate: right answers beyond noise against none, no more stuck than none, every steered fact checked against the gold | SE1's flagged moments |
| SE4 | **Problem (3): is the retrieved data right.** Retrieval measured as pure software, no model: is a gold alias in the top k passages for the questions control missed | blocked by `max_ssd_gb` (the developer, below) and the download; made concrete as **DK1** (section DK) | a BM25 library (ruling 6) over a fixed source; the checks software can run: the passage names the question's subject, passages agree, the source is fixed and dated. On failure the tool replies "not found"; nothing is guessed. Gate: gold in top k reported per set and family; **one wrong answer caused by a wrong passage stops the mechanism**. Passages appear in `results/` as ids and offsets only | the 216 questions [R], then SE2's remainder |
| SE5 | **Problem (4): extract only the needed part.** A fork test with oracle passages (a passage known to hold the gold), three **steered** forms (ruling 12): the whole passage; the sentences that name the subject and the relation; one fact line. No other model summarises; an extract whose text breaks the rule of voice (second person, an imperative, markup) is not steered, counted declined | blocked by SE3 and SE4 (the steering is built and CPU-tested, off, not measured: `--search-steer dk1` with SE5's one fact line, see SE3; **the three forms built 2026-12-02** (subagent, Opus; CPU): `--search-form {fact_line,passage,subject_relation}` on every retriever (tir4b and fork_probe): `passage` the article's paragraph around the atom (the line of the dump's text holding its `char_span`, `--search-dump`), `subject_relation` the article's sentences that name its subject ranked by BM25 on the question inside the article (top 5, DK1's k), in the article's order (no list of relation words: the question's words weigh them), each steered as one line through the same voice filter; not measured) | paired on PopQA and SimpleQA both: a source shaped as triples fits PopQA too well. Gate: right answers per form by class (guided by software, sub-label "retrieved"), the pass and stop rules, every steered extract checked against the gold, tokens against the reference at each stage with the cause | SE3's steered facts |
| SE6 | The paired live run: the detector, the insertion, retrieval and extraction as one arm against its reference (control, or `stack` if SE2 leaves room only there) | blocked by SE1, SE3-SE5 | the pass and stop rules; the three cases counted apart (a wrong answer with no hesitation, a wrong passage, a fact with no exact check); the touch audit per retrieval (the passage held the gold; it held a competing value); then the final half and a fresh set | per SE2 |
| SE7 | The hedge-word `watch` (the raw p of the re-check and hedge ids at each line start); the top 64 stands in for it today | open, small | a switch in tir4b, in Q3's preflight; only if SE1 shows the top 64 misses those ids | SE1's turn moments |
| SE8 | Stale information: FreshQA, and the 4B's knowledge cutoff (documented nowhere in this repository) | deferred: needs a source newer than its answers | after SE6 | not measured |
| SE9 | Mathematics as the second source of labelled moments (an exact check labels the value) | deferred (ruled 2026-12-01: knowledge first) | a control with signals on development rows of mathematics; add `eq_strict`'s true side first ([stage 1](2026-12-01-hesitation-detection-draft.md)) | control: 47 false lines in 10 questions (stage 1 draft) |
| SE10 | **Idea (backlog): the confident guess.** SE1's features catch the hesitating guess but mostly miss the confident wrong answer (SimpleQA check side 1-5 of 11 [SE1]); a guess the model is sure of on one seed may still differ across seeds. Stated without a set: a name the model would not repeat when the same prefix is decoded again is not a fact it holds | idea, not in hand (2026-12-02); **CPU count run 2026-12-02** (`scripts/pc/se10_agree.py`, rule fixed in its docstring before reading; `results/modules-1201/se10-agree.json`): on F's tune side only 10 questions have both seeds ended with a reply (PopQA 8: both right 5 agree, 1 disagree; one right 1 disagree; both not right 1 disagree. SimpleQA 2: both not right, 1 agree, 1 disagree), too few to read a direction; **recount on SE2's answers** (the anti-loop ends more answers) | first a CPU count on F's stored answers, tune side only: for questions where both seeds ended on their own, does the first named entity agree, against right and wrong; only if agreement separates right from wrong beyond noise does a live form (k short forks at the name, a cost stated per call) get designed. The advisor decides whether it moves up | SimpleQA: 21 wrong answers ended on their own in F [R] (questions to be counted with it) |

Engine points: the tokenizer and chat template (the tool format, the thinking marks), the logits before the sampler (`tokprob`),
the finish reason; out: a bias or force on the call's opening tokens and a continuation from a cut text. Model-dependent: the tool
format and the detector's operating point, each read from the model's own data and its own tune run. Without `tokprob`: MIP never
opens the call; the tool line remains, so the model may call it itself.

## DK. Dynamic Knowledge System (under MIP-Search)

The developer's RFC "Dynamic Knowledge System (DKS) v2.2" (in Thai), added to the scope on 2026-12-02 [brief] and kept verbatim as
[the DKS RFC](2026-12-02-dks-rfc.md) [RFC]. **DK is not a new module: it sits under MIP-Search.** Its Phase 0 Path A is SE3 + SE4 +
SE5 with a store behind them; what DK adds is the store, and with it SE4 made concrete. Where the RFC and this section differ, this
section governs (the corrections are listed below the table).

| # | Item | Status | Next action and gate | Reach |
|---|---|---|---|---|
| DK1 | **SE4 made concrete: the store and the retrieval ceiling.** A frozen, read-only atom table built from the plain-text English Wikipedia dump (Hugging Face `wikimedia/wikipedia`, config `20231101.en`: 41 parquet files, 11.6 GB [HF]); no Wikidata and no triples, as the RFC itself says (a source shaped as triples fits PopQA's questions too well, SE5). An atom is one sentence copied from an article that names the article's subject (deterministic, extractive, no other model, SE5), with the article's id and title, the dump's date and the sentence's character span. Retrieval: sentence-level BM25 from an existing library (ruling 6) beside an exact key lookup on the title and its aliases | **code built 2026-12-02** (subagent, Opus; 24 tests rerun by me, OK; fixtures only, no shard fetched): `tools/dk1/` (atoms with `source_url` and `char_span` by blingfire, a resumable streaming build from parquet, Tantivy BM25 with the library's k1 1.2 / b 0.75, title keys), `scripts/pc/dk1_build.py`, `dk1_measure.py`; four arms fixed before any gold was compared (`bm25_question`, `bm25_question_names_subject`, `key_order`, `key_bm25`); libraries in `third_party/dk1-libraries/`. Disk, scaled from a 152 MB synthetic corpus (rough): steady state about 20-22.5 GB after the dump is deleted; peak 32-34 GB with the whole dump (+ up to 9 GB merge headroom); one shard at a time keeps the peak near the steady state; build about 5.4 h. **The run is blocked** by `max_ssd_gb` (Waiting 1, the ask revised); **before it runs:** the arms `key_order` and `key_bm25` use PopQA's `subj` from the row, which the live stream does not have, so they are labelled oracle-subject, and an arm whose key comes from the question's text only is added (ruling 12: the query is software's); otherwise the ceiling overstates the live arm. Recorded: a scratch script (reading F chunks 00-07, P and the parity runs, rows already read, no final half) printed gold aliases and replies into the subagent's context during the build; the extractor, k values, analyzer and query were written before that; **2026-12-02:** arm `question_key_bm25` built (key from the question's text only: quoted, possessor, of-complement, aux-complement, capitalised run; every word list a closed class of English grammar; subagent Opus, 81253fc), the old arms renamed `oracle_subject_*`; dump downloaded, 41 files, 11 GB; build running (BelowNormal) | CPU, no model. Fixed and committed **before any gold is compared**: the extractor's rules, the k values, the BM25 library and its settings, the query built from the question's own words. Measure: a gold alias in the top k atoms, on the 300 Search rows [SR]: the retrieval ceiling of every DKS arm. Reported per set, per split side (arm half and final; tune and check), and on the 216 questions with no right answer in control; the atoms in `results/` as ids and offsets only. The ceiling is a number, not a pass; SE4's stop holds downstream (one wrong answer caused by a wrong atom stops the mechanism) | the ceiling of DK2, B3, B4 and SE6: 216 of 240 questions [R] and the 60 not run [SR] |
| DK2 | **Path A, the RFC's default path, steered (ruling 12): SE3 + SE5 at SE1's located point.** With the step back of 2026-12-02 (back to before the guessed name): software forms the query from the stream and the question, DK1 retrieves, SE5's form extracts, and **MIP steers the atom into the thinking in the model's voice**; the opened call with the atom as the tool's plain reply is a labelled comparison arm | blocked by DK1 and SE3 (the act is built and CPU-tested, off, not measured: `--search-steer dk1`, see SE3; DK1 retrieval is cached by question; the decline rate of the voice filter on DK1's atoms is to be measured before DK2, as it applies every kind of the rule, `must`, `should` and a sentence-initial `Set` included) | trigger: the oracle fork first (the RFC's Phase 0: a moment of F where control hesitated or went wrong, under the hash split F uses), SE1's mark after it. Paired with its reference on one card, rows and seeds; the pass and stop rules; the steered atom its own recorded kind, class guided by software, sub-label "retrieved"; every steered atom checked against the gold independently, split by answers that ended right and wrong, **a wrong atom steered stops it**; ruling 8 (no close, no write); every step back counted with the share whose name was gold; **a sample of right answers at SE1's marks** (needs SE2), since the oracle trigger never touches a right answer and SE1's would (stopped right marked 0-7 of 7 on check [SE1]); tokens and context tokens a turn against the reference, with the cause | Search's questions with no right answer in control: **216 of 240** (PopQA 136, SimpleQA 80), an upper bound [R], capped by DK1's ceiling |
| DK3 | **The Procedural plane (the update brief's "reasoning playbooks")**: short analysis principles (50-150 tokens, 1-2 a turn) chosen by an intent router and steered at the start of the thinking; written only by a human or a verified post-mortem, never from the web; kept or dropped by outcome (pass rate, thinking tokens, loops) [UB] | **ruled 2026-12-02** (Waiting, item 4): allowed as MIP's steering in the token stream, in the model's own voice; not in hand (no bed, no reach number) | nothing built. Its gates: a bed of its own with a split fixed before reading (mathematics L1-4 only, never MATH L5; F's split belongs to the Search rows and does not carry over), the pass and stop rules, right -> wrong reported apart, re-check rate and loops beside it, thinking tokens reported with their cause and never a pass criterion; a playbook written from a set's failures is measured on rows it was not written from; its constants (50-150 tokens, 1-2 a turn) are proposed, each needing a source; mathematics is parked (2026-12-01) | none on record |

**Path B** (pre-decode, an ephemeral slot after the last user turn; since the update brief of 2026-12-02 the fallback for an engine without MIP) and **the strong small-chunk baseline** are comparison arms:
section B, B3 and B4. A pass of either is reported to the developer before anything is adopted.

**Corrections to the RFC, in force here:**

- **The RFC's `trust_gate` on atoms is a provenance check** (the source, its date, the character span), not MIP's trust gate. A
  retrieved fact is evidence, never an exact check: it never licenses a close or a write by software and is never called verified
  (ruling 8).
- **The gates are this repository's** pass and stop rules (a lead of at least 2, one-sided sign test p < 0.05, rule and reader
  both; stop when more right answers turn wrong than are fixed), not the RFC's "right→wrong = 0".
- **The RFC's constants are proposed values**, not measured ones: `max_inject_tokens` 256, K <= 3 shards, the TTLs (1-24 hours,
  7-30 days), the 7-day grace, the Bloom filter's ~1 % FPR, Phase 1's <= 1 % and >= 90 %, Phase 2's >= 60 %, 0.5 KB an atom,
  20 M atoms in 10 GB, 256-dim INT8 vectors, 24 bytes of metadata an atom. Each is fixed before any data is read, and each needs its
  source beside it (the mathematics, the notation or a cost argument) before it enters code.
- **"Path A does not touch right answers" holds only with the oracle trigger.** With SE1's mark it can; hence DK2's sample of right
  answers at SE1's marks.
- **The rule of voice:** the RFC returns the atom "in the model's voice": since ruling 12 (2026-12-02) that is the main arm, MIP's
  steering, under the rule of voice in full (no source tag, nothing rewritten by a second model); the opened call's reply, a
  comparison arm, is the tool's turn and stays plain.
- **Embeddings** (shard centroids, the routing vectors, the cosine domain gate, the Stage-2 semantic fallback) need an embedding
  model the RFC does not name: an open design item (the advisor's call, below). Phase 0 needs none.
- **The custom `.dks` file format:** existing libraries instead (ruling 6): the dump's parquet as read, a BM25 library's index.
- **V2's automatic refresh needs a live web source:** the developer's decision when Phase 2 comes (live web is under "Not now").
- **Path B's KV argument** ("only `reply_N` is re-prefilled") is not shown for this model: the RFC's own reference describes
  Qwen3.5-4B with most layers in linear (Gated DeltaNet) attention, a full softmax-attention layer every fourth. B3 measures the
  time to first token and the re-prefill instead of assuming them.


**The update brief of 2026-12-02** ([UB], [copied verbatim](2026-12-02-dks-dkv-update-brief.md); a proposal the rules correct, not a
ruling):

- **Three names, one stack:** MIP Hub (the decoding-time co-processor: MathBackend, SE1's hesitation, the anti-loop, the trust gate,
  steering in the model's voice), DKS (the store on SSD under `max_ssd_gb`), DKV (Dynamic KVCache: Dual-Axis Tiered Paging
  Architecture, an engine track in its own repository, under "Not now"). DKS stays under MIP-Search, not a module.
- **Two planes in DKS, never mixed.** The Declarative plane is DK1-DK2 as planned; the brief's own table agrees: the fact arrives
  mid-thinking (Path A); since ruling 12 MIP steers it (the tool reply a comparison arm). Each atom is extracted deterministically with its
  `source_url` and `char_span` (asked of DK1's builder the same day). The Procedural plane is DK3, not in hand (above).
- **In-think injection as the main route:** that is Path A (DK2), a tool reply inside the thinking, plus TL5's copied field; since
  ruling 12 (2026-12-02) the atom itself is steered into the thinking by MIP, the tool reply a comparison arm. **Path B is now the fallback for an engine without MIP**, still comparison arm B3 with its
  time-to-first-token measurement. The brief's cost claims (a micro-forward of 15-40 tokens "in milliseconds", "zero extra re-prefill
  across turns") are premises to measure, and they leave out the call's own tokens (the opening, the query, the wrapper).
- **Corrections kept:** `trust_gate` on atoms is a provenance check; auto-ingest from the web stays under "Not now"; the brief's
  "right->wrong" gate is the repository's pass and stop rules; its constants are proposed values.

**Not now** (the RFC's own condition: only if Phase 0 passes): the LSM tree, the domain shards, the TTL classes, the utility
eviction and Phases 1-3 (listed under "Not now").

**References** (read 2026-12-02 for this section; a line each, from the page fetched; for the two papers, the arXiv abstract page only, not opened in full):

- arXiv 2607.07388, *TF-Engram: A Train-Free Engram with SSD-Backed Memory for Large Language Models* (Ma, Huang, Jiang, Shao):
  phrase-level semantic memory built offline from external corpora, stored across GPU, DRAM and SSD with predictive prefetching;
  reported on Qwen3-0.6B. The RFC cites it for the phrase-level store and the RAM-SSD hierarchy only.
- arXiv 2610.08630, *Towards In-Parameter Memory Augmentation for Large Language Models* (Huang et al.): a survey of memory put
  into the model's parameters at inference (adapters and the like) as an alternative to in-context learning. Landscape only: memory in
  the parameters needs a trained part per model, which MIP's base does not assume ("every model, easy to plug in"; a LoRA is a
  profile option).
- `codespaceDrifter/qwen3.5_interp`, `qwen_architecture.md`, "Qwen3.5-4B architecture — what's different from a vanilla
  transformer": 32 decoder layers, hidden size 2560, most layers Gated DeltaNet linear attention, full attention every fourth.
- APXML, "Qwen3.5-4B Size, VRAM & Hardware Requirements": 4B parameters, 262K context, an estimate of about 5.36 GB at INT4 for 8K
  context and one user. A third-party page, not this build's measurement.

Engine points: DK1 none (CPU, offline). DK2: SE3's (the tokenizer and chat template for the tool format and the thinking marks, the
logits before the sampler for SE1's mark, a bias or force on the call's opening tokens, a continuation from a cut text). B3: the chat
template (where the last user turn ends) and a continuation; no new hook. Model-dependent: the tool format and the thinking marks,
read from the template; the store itself depends on no model. Without `tokprob`: no SE1 mark, so Path A runs as the oracle fork
only, or the model calls the tool itself; the store is unchanged.

## TL. MIP-Tools / MCP Adapter

The cases (draft, section 2): F1 the call not made where it was needed, F2 the result ignored or contradicted, F3 a malformed
call, F4 schema bloat in the prompt, F5 a call made where none was needed (the trade-off of every opening mechanism).

| # | Item | Status | Next action and gate | Reach |
|---|---|---|---|---|
| TL1 | The dispatcher that answers a row's tools (`lookup`, `calc`) in the thinking and in the reply, and the parser of the model's call against a tool's schema (`jsonschema`, ruling 6); tir4b refuses rows with tools under `--native-tool` today | **done 2026-12-02** (subagent, Opus; tests rerun by me, 35 OK including the two on the real tokenizer): `tools/igc/tool_dispatch.py`: the call's grammar read from the chat template (no model name), a strict parser + `jsonschema`, `calc` exact in fractions, `lookup` from the row's register; tir4b routes by tool name at `</tool_call>` (python to the kernel only under `--native-tool`), answered in the thinking and in the reply, replies plain; record `tool_calls` (calls, by_tool, by_place, malformed = F3, tool_errors, unclosed, log); rows with no tools keep their path. Open: the class of an answer that copies a tool's result (the advisor), the B1 rows lack `suite`/`tools`/`register`, the preflight has no tools step | CPU; unit tests with a fake server; into Q3's preflight. The oracle of `calc` is Python's `fractions`, not the code under test | gate of TL2 and TL3 |
| TL2 | The B1 pool at `--scale 2` (480 rows), the split applied, F4 counted by the tokenizer on every rendered system turn | **done 2026-12-02** (master agent) | 480 rows (`results/tools-b1/ids-scale2.json`, the first 240 ids identical, arm and final halves kept): arm half L 74, M 54, C 55, N 57 against the stage-2 target 40 / 30 / 25 / 25 (every family covered; C's arm half 33 of 55 one fixed computation). F4 (`results/tools-b1/f4-tokens.json`, the 4B's tokenizer and template): 389 tokens per row with both tools (the template's fixed tool text 201, `lookup`'s schema 117, `calc`'s 71) | sizes TL3 |
| TL3 | Control's first pass: a probe of 10 rows x 1 seed (stopped at 30 minutes), then the arm half 120 rows (L 40, M 30, C 25, N 25) x 2 seeds with tools, and C and N with no tools (50 rows x 2); signals on | open; needs the developer's yes; rows ready 2026-12-02 (`scripts/pc/tools_b1_tir4b.py`, `results/tools-b1/tl3-ids.json`): pass 120 (L 40, M 30, C 25, N 25; 14 `kqa`), probe 10 inside it, no-tools 50 (C and N) | the nine-item report after the probe sizes it. Reported: F1, F2, F3, F5 by distinct questions and family, F4 per row, the three scores, tokens against the no-tool control with the cause | none on record on this build |
| TL4 | **Open the call** (F1): where the stream shows the model needs what a listed tool returns and no call opens, a bias on, or a force of, the call's opening token alone (`<tool_call>`, one token on the 4B, read from the template); no sentence | blocked by TL3 | the bias's size is not derived yet and is stated with its argument before the build; a fork test first, bias against force (m1 [M1]: the gated force opened 0 of 9; the bias has no live record); F5 counted for every opened call; the pass and stop rules. Class: guided by software | F1 from TL3 |
| TL5 | **The result trusted** (F2; ruling 3): where the model restates a quantity an exact result gave, its value raised (the model has it) or inserted and forced (it does not), the kind recorded; where the result is not exactly checkable, only a copied field is steered, never a claim | blocked by TL3 | every steered value checked again against the record; a wrong value stops it; only the size of the help is measured. The re-check hold-down stays out (it presses on re-check words; a labelled comparison arm at most) | F2 from TL3 |
| TL6 | **Software fills the call's fixed parts; the model writes only the slots** (the MCP Adapter design): the wrapper, the name when one choice is left, the schema's keys in order, the closes; a value the schema fixes is forced | blocked by TL4 | its own arm: tokens decoded per call and right calls against the model writing the whole call; with SY2 | F3 from TL3 |
| TL7 | Schemas kept out of the prompt: the name and a short description only, the keys reaching the call through TL6 | blocked by TL6 | F4's tokens against the full-schema arm, no right answer turned wrong beyond noise | F4 from TL2 |
| TL8 | B2, BFCL single-turn: the converter from the 4B's call to the scorer's form; its sizes and scoring read from the files, not from memory | open (CPU) | after TL3 is read; the arm half by the draft's salt | a public comparison for F1, F3, F5 |
| TL9 | The MCP path: B1's tools served as a local read-only MCP server (stdio); the adapter's checks (`check_arguments`, the read-only gate, the budgets) ported here as the reference; the adapter's own surface (`mcp.<server>.<tool>(...)` in a block) as its own arm, in `--box` | open | after TL6; real MCP servers and any tool that writes are outside this plan | the same rows through MCP |
| TL10 | The native call after `</think>` | deferred (ruling 4: only if calls in the thinking fall short) | read TL3's share of calls in the thinking against the reply first | TL3 |

Engine points: the tokenizer and chat template, the logits before the sampler (bias), the sampler chain (force, ban). Model-dependent:
the call's opening tokens, its grammar and the result marks, parsed from the template, never by model name. Without optional signals:
TL4's text conditions, TL5 and TL6 run on the token stream alone; the hesitation condition is off.

## SY. MIP-Syntax

The cases (draft, section 2): S1 JSON that does not parse, S2 JSON that breaks its schema, S3 a tool call that breaks its own
format, S4 Python that does not parse, S5 a block left unclosed (a block left open by MIP's own close is counted against the close).

| # | Item | Status | Next action and gate | Reach |
|---|---|---|---|---|
| SY1 | Stage 0, the census of blocks and tool calls in stored answers | **done** 2026-12-01 [MP]: 277 blocks in 76 answers (39 questions), 0 tool calls, 2 Python parse failures (1 answer) | read again on TL3's answers and on PY3's, by distinct question and family, in the thinking and after it | 1 answer; the reach comes with Tools |
| SY2 | Route (a), the skeleton: the finite parts of a call as plans the channel already has, the slots free; needs only the block's opening tokens added to the triggers. It is TL6 seen from the grammar's side | blocked by TL4 | built once, measured as TL6's arm | F3 / S3 from TL3 |
| SY3 | The grammar engine chosen from what exists (XGrammar, llguidance, SynCode; each permissive by GitHub's metadata), recorded in `third_party/`; `jsonschema` for S2 | reading **done 2026-12-02** (subagent, Sonnet; published numbers, nothing measured here): [SY3 reading](2026-12-02-sy3-grammar-engines.md). Recommendation to the advisor: llguidance (MIT, win_amd64 abi3 wheel, no Python deps, `consume_token`/`compute_bitmask`/`rollback`) for S1-S3, XGrammar (Apache-2.0) the fallback; none ships a Python grammar except SynCode (no Windows wheel, pins transformers 4.53), so S4 v0 counts with Python's own `ast`/`tokenize`; the choice is the advisor's | compare on: a viable-prefix check per token inside the channel's 50 ms wait, the 248,320-row logit width, a mask kept in the service or in the shim. No code before SY1 has a count above the noise | none yet |
| SY4 | v0, count only: the reader marks the first token where a block leaves its language and acts on nothing | blocked by SY3 | simulation gate: 0 valid prefixes read as broken on generated valid texts (oracles `json.loads` and Python's `compile`, not the code under test), `vllm_refused` 0 | S1-S5 counts |
| SY5 | v1, soft (the General Style's candidate): among the model's own candidates, those that break the grammar are banned for one step; if none of its candidates fits, nothing is forced and the block plan ends, counted declined. v2, hard, is a comparison arm | blocked by SY4 and by a count of failures | route (b) changes the protocol and the patch, so `gate1_parity` again; a fork test at the first broken token, then the paired run: errors fall by distinct question, no right answer turned wrong, every banned step checked again by an independent parser | from SY1's recount |
| SY6 | The beds: BFCL for tool calls (with TL8), LiveCodeBench rows for Python (parse only on this PC), JSONSchemaBench once its licence is read | deferred until SY1's recount shows a rate | a length probe, then control's first pass, per the draft's section 4 | none yet |

A block plan never holds back a loop close: at any token a loop finding wins, the block plan is dropped and counted. Until the
developer rules otherwise (ruling 4), only a block inside the thinking is acted on.

## PY. The Python mini-sandbox

The cases (draft, section 2): P1 the stated output of a given program is wrong, P2 a false value written while tracing by hand,
P3 a written program that does not run, P4 one that runs and returns a wrong value on the question's own examples, P5 a repair
made without the cause found, P6 the same program re-traced again and again.

| # | Item | Status | Next action and gate | Reach |
|---|---|---|---|---|
| PY1 | The set's own programs run in `--box` as the oracle (ruling 7): CPython's output for each row, checked against the set's gold, and the executed steps per row as the difficulty | **done 2026-12-02** (subagent, Opus; tests rerun by me, 17 OK): `scripts/pc/py1_oracle.py` runs each row in the AppContainer box; CRUXEval-O arm half 403 of 403 agree with the gold, 0 refused, 0 differ (pilot 20 of 20); steps median 5, p90 24, max 625; static refusal (`ast` + `symtable`) `results/modules-1201/py1-oracle.json` | the pilot's 20 first, then the arm half; refusal on every program that reads the clock, randomness, the environment, files, the network or unstated stdin, tested on generated cases. Gate: 0 values that differ from the gold, or each read | the replay gate of PY4 |
| PY2 | **A bed chosen for the point.** CRUXEval-O leaves little room (pilot: 2 of 20 questions with no right answer on either seed, 4 with a stuck answer [R]) | **partly 2026-12-02** (subagent, Opus; tests 9 OK): a bed of 160 questions x 2 seeds (`results/modules-1201/py2-bed.json`, rows outside the repo): 40 CRUXEval arm-half rows with the most steps outside the pilot + 120 generated programs (seed 20261202, 5 families x nesting 1-3 x 3 sizes, hash split fixed before generating, gold by CPython in the box); sized by T12's rule and the pilot's rate (154, rounded to 160; the reach an assumption); the 40/120 cut set after PY1's step counts were seen (ids and counts only). Open: control's pilot on the 114 generated arm-half rows left out (math T17) before PY3, and LiveCodeBench (licence not read, data not here) | by PY1's step counts, the arm-half rows with the most executed steps; LiveCodeBench execution rows (its licence variant read first); generated programs from a grammar (loops, lists, dicts, strings, integer arithmetic), the difficulty stated by steps and nesting, the oracle CPython in the box. The split by problem, fixed before reading; rows already read are development rows | sized by math T12's power rule from the pilot's rate |
| PY3 | Control's first pass on PY2's bed, with the API reader | blocked by PY2; needs the developer's yes | the nine-item report; P1 and P6 counted by distinct questions; where the first false trace line sits (P2) read by hand on a sample until PY5 exists | the reach of PY4-PY8 |
| PY4 | **The question's program is software's fixed computation**, three arms: (a) the model's stated output checked, a verified candidate closing the thinking; (b) the value steered where the model writes the output; (c) answered at once (class: written by software). Every question of such a bed is one fixed computation, so it measures software answering and is reported as that | blocked by PY1 and PY3 | 0 wrong values on the replay; a fork test at the act; the paired run, pass and stop rules, per class | P1 from PY3; pilot: 6 of 40 answers, 4 questions [R] |
| PY5 | A trace claim checked: a line that states a variable's value at a point of the program is read as (variable, point), the program run under a tracer to that point; on an exact mismatch a step back and the program's value steered; an ambiguous point is refused | open (after PY3) | the reader's precision on a stratified read sample, tried on wordings it was not written from; 0 fires on right answers, or each read | P2 from PY3 |
| PY6 | The model's own block run, the Sandbox only made available (math G9: `--sandbox-available tool`, `fence`); and the fence opened alone (math G11: `--sandbox-open bias`, `force`) | open; one live record, on another machine [M1] | on code questions: how often the 4B opens a block unforced; G9's stop rule (a mode that opens a block on at most 2 of 20 answers does not go on); m1's losses read first (a block the model opens can end in a loop of programs) | P1, P3, P4 from PY3 |
| PY7 | The model's draft run on the question's own examples; on a failing example a step back and the path named false with the failing input and both values; on all passing, nothing closes | open (after PY3); HumanEval+ and HumanEvalFix scored by tests in `--box` | the three arms silent, the fact, the fact with a sentence (the sentence a comparison arm); 0 acts on a draft that passes the hidden tests | P4, P5 |
| PY8 | A block that does not parse, by `ast.parse` (runs nothing) | open; overlaps SY5 | measured apart from SY5 before either is kept | S4 / P3: 2 failures in 1 stored answer [MP] |
| PY9 | P6, the re-trace loop: no new mechanism first; the anti-loop's kinds are read on these answers by the record-only set | open | a code-specific kind only if the census shows it (5 stuck answers in 4 pilot questions [R]) | 4 questions [R] |

Hint-carrying strings of the older sandbox (`Need a short Python program here.`, the why, gate, falsify and verify lines) stay out;
the close after a print is out for coding. Allowed: the fence alone, a line that only states the tool exists and how it is called,
the runner's plain reply.

## B. Baselines from outside work (comparison arms only, ruling 9)

| # | Item | Status | Next action and gate | Reach |
|---|---|---|---|---|
| B1 | A Python tool-integrated-reasoning loop on the untrained model (SimpleTIR's untrained protocol; its prompt is a hint, so a labelled outside-sentence arm) beside PY6 | open; spec in the [baselines draft](2026-12-01-baselines-draft.md), section 3 | after PY3; model code in `--box` | the outside comparison for PY |
| B2 | Retrieval inside reasoning (Search-o1 kind) beside SE6; tool-trust calibration (ATTC kind) beside TL5; a whole-output grammar and llama.cpp's lazy grammar beside SY5 | open; none of these papers opened in full yet | each rule written from its paper, opened and read, its constants with their source, the preflight, before any run | the outside comparison for SE, TL, SY |
| B3 | **DKS Path B** [RFC]: DK1's atoms put before decoding, in an ephemeral slot after the last user turn, within `max_inject_tokens` (proposed 256, its source to be stated), removed after the turn; the RFC's Stage 1 key lookup with its fail-closed gate. Text MIP puts unasked into the prompt is not a tool's reply (ruling 11), so a **labelled comparison arm** | blocked by DK1 | paired against control on one card, rows and seeds; the pass and stop rules; right to wrong and wrong to right counted apart; the time to first token and the re-prefill measured (the RFC's own reference describes most layers of the 4B as linear attention, so the RFC's KV argument is not assumed), context tokens a turn. **A pass is reported to the developer before any adoption** | the wrong answers that ended on their own which SE1's frozen thresholds do not mark [DK]: PopQA, of 6 questions (7 answers): **3-4** by feature, **3** marked by none of the four (3 answers); SimpleQA, of 19 questions (21 answers): **11-17** by feature, **11** by none (12 answers); never pooled. Method (not pre-registered, a reading with hindsight; a live trigger would sit at the first name): the marks read at the committed value's first occurrence in the thinking (located with hindsight); the 5 answers with no located moment (2 PopQA, 3 SimpleQA) count as unmarked; SimpleQA under PopQA's thresholds post hoc (it has no right answer to tune on); a question counts when any of its stopped-wrong answers is unmarked; control only, so SE2 changes it |
| B4 | **The strong small-chunk baseline** [RFC]: the same extractive sentences as DK1, put in as a standard small chunk, so a gain is not the shortness of the text | blocked by DK1 | beside B3 and DK2, same pairing and rules; a pass reported to the developer before any adoption | as B3 and DK2 |

DEER and NoWait (early exit, re-check keywords) compare with the anti-loop and stay in the math plan's backlog.

## Not now, with the reason

- **The whole-project, multi-language Sandbox** (the developer's final goal for MIP-Sandbox): a later phase, after this one is
  measured ([mini-sandbox draft](2026-12-01-python-minisandbox-plan.md), section 7).
- **Colab:** the confirmation waits for the NVFP4 work (ruling 10); every stage here that needs no VM-only condition runs on the PC
  layer first.
- **Other models** (the second shape of guessing is said to be common in other families): after MIP's whole scope; until then the
  detector is built from the token probabilities and tried on text that is not the 4B's where a reader is involved.
- **Live web as a source, tools that write, real MCP servers, tau-bench and ToolBench:** after the local, read-only results.
- **A mechanism built in the engine:** research stage; every result here comes from `tir4b`, the reference outside the engine.
- **DKS beyond Phase 0** [RFC]: the quota-bounded LSM tree (the in-RAM delta table with MVCC, the volatile tier, the consolidated
  shards), the domain shards with their split and merge (Bloom filter, trie, routing vectors), the TTL classes V0 / V1 / V2 and the
  refresh through Search, the utility eviction (the tokprob delta, the counterfactual drop probe, the grace period, the retention
  score), and Phases 1-3. The RFC's own reason: they go on only if Phase 0 passes.

- **Dynamic KVCache (DKV): Dual-Axis Tiered Paging Architecture (developer's RFC v2.2), 2026-12-02, now its own repo (`D:\Github\mip-research\Dynamic KVCache`, GitHub `xenodeve/dynamic-kvcache`, private; ruled by the developer the same day): not a MIP module, a separate engine-side research track** (the advisor's call, the RFC's own scope line agrees). It changes the attention kernel and KV memory, not the token channel; it scores pages with `Q` and may prefetch from a previous layer's hidden state, which is engine-internal and never read by MIP (rule 4c); it is lossy by its own statement, so any MIP result on it is a new build label, never pooled, with SE1's thresholds remeasured, and it stays out of the PC layer's locked config. No reach on the work in hand: the RFC puts answers under 8K tokens entirely in sink + recent (F's median 4,096 tokens); its main win is on 14B-32B models, after MIP's scope. Premises to check before repeating: the PC layer runs `-kvu` (one KV pool for every slot, `docs/benchmarks.md`), so "np 13 = 73 GB" may not describe our runs; "21.5 KB/token measured" has no record here yet. What MIP needs from it when built: KV rollback to an earlier position (step back, fork continuation; the RFC has none), a parity gate against full KV or a labelled new environment, the repo's pass and stop rules (not `right->wrong = 0`), and sources for its constants (P = 64, 75/25, <= 8 pages, >= 85 %, delta-PPL 0.05). 

## Waiting on the developer

1. **Answered 2026-12-02: the dump may be downloaded** (the developer, translated from the Thai: "download the Wikipedia data now, I have cleared the space"; C: had 95 GB free); downloading to `C:/Users/xenod/mip-work/wiki/dump` (outside the repo), the whole dump kept, then DK1's build. Earlier: **`max_ssd_gb`** (DK1 = SE4; asked; **revised 2026-12-02** from DK1's scaled estimate: 20 GB does not fit, about 25 GB on D: with the dump fetched, built and deleted one shard at a time, or about 43 GB with the whole dump present): the disk the store may take. The source is the RFC's frozen plain-text Wikipedia dump
   [RFC], on Hugging Face the dump of 2023-11-01 (config `20231101.en`; this line earlier gave its card's date, January 2024): 41
   parquet files, 11.6 GB [HF], before the atom table and the index. Free on 2026-12-02: D: about 32 GB, C: about 36 GB. Fine for
   PopQA, SimpleQA and TriviaQA; FreshQA needs a current dump (SE8). It blocks DK1, so SE5, DK2, B3, B4 and SE6.
2. **Ruled 2026-12-02: step back.** Where the lookup opens in Search (SE3): the developer, translated from the Thai: "stepping back is
   probably better, because going on from the guess risks a loop and the decoding of that part is already dirty". So MIP steps back
   to before the guessed name and opens the lookup there. This is a new ruling beside the step-back rule (which needs an exact check):
   here the detector's mark of a guess licenses the step back, never a close or a write; every step back is counted, and the share
   whose name was in fact right (gold) is reported, as the cost of the act.
3. **A yes before each GPU run** (items 3 to 5 of "Next up"), on its nine-item report (confirmed 2026-12-02).
4. **Ruled 2026-12-02: the Procedural plane (DK3).** The developer, on whether a playbook is a hint: "ใช้ MIP ปกติในการแทรกแซง token stream เหมือนปกติไง" (translated: "use MIP as usual to intervene in the token stream, as usual"). So a playbook enters as MIP's own intervention in the token stream: steered at the start of the thinking in the model's own voice (first person, plain, the rule of voice), never as a system line, a note or a sentence from outside; text in an outside voice stays a hint. DK3 becomes a mechanism under the usual gates: its own arm against control, right -> wrong reported apart, every steered playbook counted; not in hand until it has a bed and a reach number (mathematics is parked).

**Open, the advisor's call** (research decisions; not questions for the developer): the class of an answer whose value came from
a retrieved passage (proposed: guided by software, sub-label "retrieved"); the locating rule of SE1 (a); the grammar engine (SY3)
and whether route (b)'s patch change is worth its second parity gate; the re-check hold-down as a comparison arm or left out; the
adapter's checks ported here or its three commits cherry-picked from Strata-xeno; the order of TL4-TL7 after TL3; the
embedding model for any embedding part of DK (shard centroids, routing vectors, the cosine gate), which the RFC does not name
(Phase 0 needs none).

---

<a id="แผนแม่บท-module-ของ-mip-ภาษาไทย"></a>

# แผนแม่บท module ของ MIP (ภาษาไทย): Search, Tools / MCP Adapter, Syntax และ Python mini-sandbox

ผู้พัฒนาสั่งเมื่อ 2026-12-02 (ใจความตาม brief ของ master agent ไม่ใช่คำพูดตรงตัว): เขียนแผนแม่บทใหม่ที่ไม่เกี่ยวกับ module ที่ทำเสร็จแล้ว
(MIP-Math, MIP-Antiloop) ส่วน Sandbox เอาแค่ mini-python แบบเดียวกับแผนแม่บทคณิตศาสตร์ หน้านี้คือรายการเดียวของงานที่ยังเปิดอยู่ของ **MIP-Search, MIP-Tools / MCP
Adapter, MIP-Syntax และ Python mini-sandbox** (phase แรกของ MIP-Sandbox) ร่างแผนทั้งสี่ฉบับอยู่ที่เดิมและลิงก์จากหน้านี้
หน้านี้บอกว่าแต่ละฉบับมีอะไรเปิดอยู่ ทำตามลำดับไหน และต้องทำอะไรต่อ คณิตศาสตร์กับ anti-loop ยังอยู่ใน
[แผนแม่บทคณิตศาสตร์](2026-11-25-math-master-plan.md) (พักไว้ตั้งแต่ 2026-12-01, best config คือ `stack`) ส่วน Sandbox
ระดับทั้งโปรเจกต์หลายภาษาเป็น phase ถัดไป ไม่ได้วางแผนในหน้านี้ ([ร่าง mini-sandbox](2026-12-01-python-minisandbox-plan.md) หัวข้อ 7)

## Agent ใช้หน้านี้อย่างไร

1. **อ่านทุกครั้งที่เริ่ม session บน repo นี้** คู่กับแผนแม่บทคณิตศาสตร์ เริ่มจาก "งานถัดไป"
2. **อัปเดตใน turn เดียวกับงาน**: สถานะ ตัวเลขที่วัดได้พร้อม build label และ record ของมัน หรือรายการใหม่
3. **ไม่มีรายการไหนหายไปเงียบๆ** รายการจบด้วย *done* (มีผลและที่บันทึก) หรือ *cancelled* (มีเหตุผลที่วัดได้หรือระบุไว้)
   แผนที่สร้างไปบางส่วนต้องบอกว่าส่วนไหนยังไม่ได้สร้าง
4. **ความคิดใหม่ต้องมีรายการในหน้านี้ก่อนมีโค้ด** เขียนกรณีโดยไม่ใช้ถ้อยคำของชุดข้อมูลใด มี gate และมี reach
   (จำนวนข้อที่ไม่ซ้ำกันใน record ซึ่งคำตอบผิดของมันอาจเปลี่ยนได้ด้วยกลไกนั้น)
5. กติกาอยู่ใน `AGENTS.md` สถานะปัจจุบันของทุกกลไกอยู่ใน catalog (`docs/INDEX.md`) หน้านี้คือลำดับของงาน

คำบอกสถานะ: **done**, **partly** (บอกส่วนที่ขาด), **open** (ยังไม่เริ่ม), **running**, **blocked** (ติดอะไร),
**decide** (รอผู้พัฒนาตัดสิน), **deferred** (พร้อมเหตุผล), **cancelled** (พร้อมเหตุผล)

**รหัสรายการ** Q = ขั้นตอนและ harness ที่ใช้ร่วมกัน, SE = Search, DK = Dynamic Knowledge System (อยู่ใต้ Search), TL = Tools / MCP
Adapter, SY = Syntax, PY = Python mini-sandbox
ใช้สองตัวอักษรเพื่อไม่ให้ชนกับรหัสของแผนคณิตศาสตร์ (S14, T12, T13, G9, G11-G13, X9 ของแผนนั้น ในหน้านี้เขียนว่า "math S14" เป็นต้น)

**ตัวเลขแต่ละตัวมาจากไหน** ตัวเลขทุกตัวข้างล่างมีเครื่องหมายอย่างใดอย่างหนึ่งต่อไปนี้

| เครื่องหมาย | Record |
|---|---|
| [R] | `results/modules-1201/pc-runs-1201.json` (การรันบน PC วันที่ 2026-12-01 / 02 มีแต่ id และจำนวน) |
| [SR] | `results/modules-1201/search-rows.json` (การสุ่มและการแบ่งของแถว Search) |
| [CR] | `results/modules-1201/cruxeval-rows.json` |
| [B1] | `results/tools-b1/ids.json` |
| [M1] | `results/bed4/m1-final.txt` (Colab session 3 ขั้น m1) |
| [MP] | แผนแม่บทคณิตศาสตร์ ย่อหน้า "Ruled 2026-12-01, for the parallel modules" (census ของ Syntax และหมายเหตุของ B1) |
| [SD] | หมายเหตุหัวหน้าของ[ร่าง Search](2026-12-01-mip-search-plan.md): การตรวจด้วย CPU ของ master agent บน first pass F, 2026-12-02 |
| [brief] | brief ของ master agent วันที่ 2026-12-02 **ยังไม่มี record ใน repo** (Q2 จะบันทึก) |
| [SE1] | `results/modules-1201/se1-detect.json` (SE1 อ่าน `tokprob` ของ F) |
| [DK] | `results/modules-1201/dk-pathb-reach.json` เขียนโดย `scripts/pc/dk_pathb_reach.py` (reach ของ Path B ใน record; CPU, 2026-12-02) |
| [RFC] | [RFC DKS v2.2](2026-12-02-dks-rfc.md) ของผู้พัฒนา คัดลอกตรงตัว |
| [UB] | [brief อัปเดต DKS / DKV](2026-12-02-dks-dkv-update-brief.md) ของผู้พัฒนา 2026-12-02 คัดลอกตรงตัว (สามชื่อ, Procedural plane, การใส่ในการคิด) |
| [HF] | รายการไฟล์บน Hugging Face ของ `wikimedia/wikipedia` config `20231101.en` อ่านเมื่อ 2026-12-02: parquet 41 ไฟล์ 11,630,929,031 byte |

ผลทุกตัวในหน้านี้คือ **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** เว้นแต่บรรทัดนั้นบอกเป็นอย่างอื่น การรันของ Search อยู่บน RTX 5060 Ti
ส่วน pilot ของ CRUXEval อยู่บน RTX 4070 SUPER [R] ไม่รวมตัวเลขข้าม build, engine หรือการ์ด

## งานอยู่ตรงไหน (2026-12-02)

| อะไร | สถานะ | Record |
|---|---|---|
| Signals parity บน build ของ PC (math S14): A ปิด signal เทียบปิด, B ปิดเทียบ `tokprob,cand` k 64; 4 แถว x 1 seed, ทีละ 1 คำตอบ | token id เหมือนกัน 4 จาก 4 ทั้ง A และ B ต้นทุนของ signal จากการรันอย่างละครั้ง: 277.9 วินาที เทียบ 244.5 และ 250.2 วินาที สำหรับ 20,480 token เท่ากัน ประมาณ +12 %; 237.6 B ต่อ token ใน `signals.jsonl` | [R] `parity` |
| Search probe P: 24 ข้อ (PopQA 12, SimpleQA 12) x 1 seed, control, เปิด signal | 17 จาก 24 คำตอบ stuck โดย repeat check ไม่มีคำตอบ; PopQA ถูก 3, hedged 1; SimpleQA ถูก 0, ผิด 3 | [R] `probe_P` |
| Search first pass F: control (บันทึกอย่างเดียว), signal `tokprob,cand` k 64, 240 ข้อ x 2 seed = 480 คำตอบ (PopQA 160, SimpleQA 80; chunk f-00..f-07) | **412 จาก 480 คำตอบ stuck โดย repeat check ไม่มีคำตอบ** (PopQA 274 จาก 320, SimpleQA 138 จาก 160) PopQA: reader ให้ถูก 36 คำตอบใน 24 ข้อ (ถูกทั้งสอง seed 12 ข้อ, ถูก seed เดียว 12 ข้อ), ผิด 7, hedged 2, declined 1; rule ให้ถูก 22 SimpleQA: ถูก 0, ผิด 21 และ declined 1 จาก 22 คำตอบที่จบเอง รวม 2,095,164 token, 160.8 tok/s; token เฉลี่ยต่อคำตอบ 4,099 (PopQA), 4,897 (SimpleQA) | [R] `first_pass_F` |
| First pass F ส่วนที่ไม่ได้รัน | 60 ข้อ (PopQA 40, SimpleQA 20; chunk f-08, f-09) ถูกตัดโดยตัวกัน 210 นาที นับจาก [SR] (สุ่มไว้ 200 + 100) ลบ id ใน [R] (160 + 80); บรรทัด `cut` ของ [R] เองเขียนว่า "60 PopQA + 30 SimpleQA" ซึ่งไม่ตรงกับขนาดที่สุ่มไว้ Q2 แก้แล้ว (เก็บไว้ใน `cut_at_run`) | [SR], [R] |
| First pass F, การตรวจด้วย CPU ของ master agent | alias ของ gold ปรากฏที่ใดที่หนึ่งในข้อความของคำตอบที่ stuck ใน 40 จาก 144 ข้อของ PopQA และ 14 จาก 77 ข้อของ SimpleQA ที่มีคำตอบ stuck (นับแบบ substring เป็นขอบบน); quartile ของ `s_pop` ที่นิยมที่สุดใน PopQA stuck ทั้งสอง seed 21 จาก 37 เทียบ 30-41 จาก 36-46 ในอีกสาม quartile; ท้ายของ 412 คำตอบที่ stuck: บรรทัดซ้ำ 328, แบบอื่น 83, ว่าง 1 | [SD] |
| Rule `kqa` เทียบ reader บน PopQA ของ F | 14 คำตอบ (13 ข้อ) rule ว่าผิด reader ว่าถูก: 13 คำตอบบอก alias ของ gold ในประโยคเปิดของคำตอบแล้วขยายความต่อ บรรทัดสุดท้ายที่ rule อ่านจึงไม่มี; 1 คำตอบให้ชื่อโดยไม่มีส่วนกลางของ alias (ยังไม่แก้) rule ว่าถูก reader ว่าผิด 0 หลัง Q1 (ให้คะแนนใหม่ ไม่รันใหม่): rule 33 คำตอบ (22 ข้อ) rule ว่าผิด reader ว่าถูก 3 (alias ขาดส่วนกลาง 1, คำตอบที่เปิดด้วยหลายค่า 2) rule ว่าถูก reader ว่าผิด 0; คะแนน corrected คือของ reader | [R] `rule_reader_read` |
| Pilot ของ CRUXEval-O (mini-sandbox, control): 20 ข้อ x 2 seed | rule 34, reader 34 จาก 40 ตรงกัน 40 จาก 40 หลังแก้ `code_output` (ให้คะแนนใหม่ ไม่ได้รันใหม่; ตอนรันได้ 33); ถูกทั้งสอง seed 16 ข้อ, ถูก seed เดียว 2, ไม่ถูกเลย 2; stuck 5 คำตอบใน 4 ข้อ, ผิด 1; รวม 214,634 token เฉลี่ย 5,366 ต่อคำตอบ | [R] `cruxeval_pilot` |
| Census ของ Syntax (CPU) บนคำตอบ development ที่เก็บไว้ 6,996 คำตอบ 894 ข้อ (คณิตศาสตร์) | 277 block ใน 76 คำตอบ (39 ข้อ), อยู่ในการคิด 264; **tool call 0**; Python parse ไม่ผ่าน 2 (1 คำตอบ) แยกจากนั้นและไม่อยู่บนดิสก์นี้: arm `tool` ของ m1 มี tool call 2 ครั้ง (4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4) | [MP]; [M1] |
| ชุด B1 ของ Tools (สร้างเอง, seed 20261201) | 240 แถว (L 80, M 60, C 50, N 50); arm half 117 (L 27, M 27, C 37, N 26): family lookup ขาด 13 แถวจากเป้า 40 ของ first pass จึงสุ่ม pool ที่ `--scale 2` (480 แถว, 240 แถวแรกเหมือนเดิม; เลือกก่อนอ่านแถวใด) **ยังไม่ได้รัน first pass** | [B1]; [MP] |
| Arm ของ Sandbox ที่รันจริงครั้งเดียว | MATH-500 L1-4 11 ข้อ: `tool` และ `fence` (Sandbox เพียงมีให้ใช้; model เปิด block เอง 41 ครั้งใน `fence`) แพ้ control 4 และ 5 คู่ ทั้งหมดเป็นคำตอบ stuck; `open` (`--sandbox-open force` คือ force fence ตรงที่ gate อ่านว่า block จะคุ้ม) เปิดได้ 0 จาก 9 เพราะ gate ไม่เคยอ่านได้; `open-cr` 0 / 0 โหมด bias ยังไม่มี record จากการรันจริง flag ของ arm จาก `scripts/colab/smoke_l4.py` เป็น 4B NVFP4 W4A8 · llama.cpp+MIP · **Colab L4** | [M1] |
| Gate รอบการรันข้างบน | P, F และ pilot รัน**โดยไม่มี** preflight ของ PC บน tree ที่ merge แล้ว ไม่มี `gate1_parity.py` บน build `llama.cpp-mip2` และไม่มี `engine.lock` ที่ใช้ร่วมกัน (ไม่มี script ไหนทำ lock) ขั้นที่ข้ามไม่นับว่าผ่าน (`AGENTS.md`) unit suite มี 4 failure เป็นเรื่องสภาพแวดล้อมและมีอยู่ก่อนแล้วที่ `cff7d51` | [brief] |

## Module ทั้งสี่

คำของผู้พัฒนา (2026-12-01) คัดจากตาราง module ภาษาไทยของแผนคณิตศาสตร์ สถานะ ณ 2026-12-02

| Module | ปัญหาที่แก้ (ผู้พัฒนา) | สถานะ |
|---|---|---|
| **MIP-Search** | "แก้ปัญหา Knowledge Cutoff, ข้อมูลไม่อัปเดต และการเดามั่ว (hallucination) โดยจับความไม่มั่นใจจาก candidate softmax แล้วดึงข้อมูลสดกลับมาเป็น In-Context Learning" | อ่าน first pass F แล้ว (ข้างบน); ยังไม่ได้สร้าง detector; ยังไม่ได้ใส่อะไร ยังไม่ได้ดึงข้อมูล หัวข้อ SE; [ร่าง](2026-12-01-mip-search-plan.md), [ขั้น 1](2026-12-01-hesitation-detection-draft.md) |
| **MIP-Tools / MCP Adapter** | "แก้ปัญหา Knowing-Doing Gap (โดยเฉพาะโมเดลเล็กที่ไม่ยอมเรียก Tool), ปัญหา Tool Ignored (ไม่เชื่อผลจาก Tool) และลด tool-schema bloat ใน prompt โดยไม่ต้อง fine-tune, MCP Adapter ก็เหมือน Tools แค่ขยายให้รองรับ Ecosystem MCP ที่มีอยู่แล้ว" | สร้างชุด B1 และ scorer `tool_call` แล้ว; ยังไม่มี dispatcher ยังไม่มี first pass; MCP Adapter รุ่นแรกอยู่บน branch `xeno/mip-adapter` ของ Strata-xeno ไม่เคยรันกับ engine หัวข้อ TL; [ร่าง](2026-12-01-mip-tools-mcp-plan.md) |
| **MIP-Syntax** | "แก้ปัญหา LLM เขียนโค้ดหรือ JSON/Tool arguments ผิดไวยากรณ์ โดยเปิด-ปิด constraint แบบ dynamic เฉพาะช่วง code/tool block ไม่ล็อกทั้งคำตอบ" | census เสร็จ: reach 0 บนคำตอบที่เก็บไว้; ติดอยู่ที่ tool call ที่ MIP-Tools จะเปิด หัวข้อ SY; [ร่าง](2026-12-01-mip-syntax-plan.md) |
| **MIP-Sandbox phase แรก: Python mini-sandbox** | ภายในคำตอบเดียว รัน Python สั้นๆ ตรงที่ model ให้เหตุผลเรื่องโปรแกรม (โปรแกรมที่โจทย์ให้ หรือ block ที่ model เขียนในการคิด); ใน box; ไม่มีโปรเจกต์ ไม่มีไฟล์ ไม่มีภาษาอื่น ไม่มี state ข้าม turn | อ่าน pilot ของ CRUXEval-O แล้ว: ชุดนั้นเหลือที่ให้ปรับน้อย; ยังไม่มีกลไกใดรันบน PC layer หัวข้อ PY; [ร่าง](2026-12-01-python-minisandbox-plan.md) **รูปแบบทั้งโปรเจกต์หลายภาษาเป็น phase ถัดไป ไม่อยู่ในแผนนี้** |

**Hallucination ที่จับได้ระหว่าง model decode เป็นเป้าที่ module ใช้ร่วมกัน** (ผู้พัฒนา, 2026-12-01): Search ดูแลข้อเท็จจริงที่ model
ไม่รู้ Tools ดูแลการเรียกที่ model ไม่ทำและผลที่ model ไม่เชื่อ mini-sandbox ดูแล output ของโปรแกรมที่ model จะทายเอง Syntax
ดูแล call หรือ block ที่ parse ไม่ผ่าน ในผลของ Search และ Tools ทุกครั้งนับแยกกันสามกรณี: คำตอบผิดที่ไม่มีการลังเล
passage ที่ดึงมาแล้วผิดเอง และข้อเท็จจริงที่ไม่มี exact check

## คำตัดสินที่ใช้กับ module เหล่านี้ (ผู้พัฒนา; บันทึกไว้ ไม่เปิดใหม่)

1. **ทำ module ขนานกัน; Sandbox ใน phase นี้คือ Python mini-sandbox เท่านั้น** (2026-12-01 "เปลี่ยนในวันเดียวกัน":
   แทนบรรทัดลำดับ "คณิตศาสตร์ แล้ว coding ผ่าน Sandbox แล้ว module อื่น" ที่เขียนไว้ก่อนหน้าในวันนั้น)
2. **ปัญหาวิจัยของ Search มีสี่ข้อพอดี** (2026-12-02 [brief]): (1) ตรวจจับให้แม่นว่า model เริ่มลังเลหรือเดาเมื่อไร ทั้งสองรูป:
   loop ของความสงสัยที่มองเห็น และข้อเท็จจริงผิดที่พูดอย่างมั่นใจโดยไม่มี loop (พบบ่อยใน model ตระกูลอื่น); (2) ใส่ให้เนียน (คำของผู้พัฒนา;
   ตั้งแต่ 2026-12-02 ทำด้วยการ steer ของ MIP คำตัดสินข้อ 12); (3) ข้อมูลที่ดึงมาถูกไหม;
   (4) ดึงเฉพาะส่วนที่ต้องใช้เข้า token stream ที่เหลือใน Search ทั้งหมดเป็นขั้นตอน
3. **"Model ไม่เชื่อผลของ tool" ตัดสินแล้ว ไม่ใช่คำถามวิจัย** ([brief]; ตัววิธีแก้ตัดสินเมื่อ 2026-12-01): แก้โดยแทรกใน token stream (ค่าของผลถูก raise หรือ
   insert แบบที่ MIP-Math steer) วัดเฉพาะว่าช่วยได้เท่าไร
4. **Tools / MCP** (2026-12-01): การเรียกที่ไม่เกิดและผลที่ไม่ถูกเชื่อ แก้ผ่าน token stream; software เติมส่วนที่ตายตัวของ call
   และ model เขียนเฉพาะช่อง (แบบของ MCP Adapter) tool call ในการคิดก่อน; native call หลัง `</think>` พิจารณาเฉพาะเมื่อแบบแรกไม่พอ
5. **Syntax** (2026-12-01): grammar constraint แบบ dynamic เฉพาะใน block ของโค้ดหรือ tool ไม่ใช่ทั้งคำตอบ ผ่าน grammar engine
   ที่มีอยู่แล้ว (licence แบบ permissive บันทึกใน `third_party/`) reach ของมันมาจาก tool call ที่ Tools เปิด
6. **ใช้ library ที่มีอยู่แทนการเขียนเอง** (2026-12-01): `jsonschema`, library ของ BM25, grammar engine ชุดข้อมูลเล็กและ GitHub
   ดึงผ่านเครือข่ายได้ (PopQA, SimpleQA, CRUXEval, BFCL single-turn); Wikipedia dump เป็นคำขอแยก (ข้างล่าง)
7. **โค้ดบนเครื่องนี้รันได้เฉพาะใน `--box`** (2026-12-01): อนุมัติทั้งโปรแกรมของชุดข้อมูลและโค้ดที่ model เขียน
8. **ข้อเท็จจริงที่ดึงมาเป็นหลักฐาน ไม่ใช่ exact check** (2026-12-01): ไม่ให้สิทธิ์ software ปิดการคิดหรือเขียนคำตอบ
   และไม่เรียกว่า verified
9. **Baseline จาก paper เป็น comparison arm เท่านั้น; ไม่เปลี่ยนกติกาของ MIP ตาม paper** (2026-12-01)
10. **การยืนยันบน Colab รอจนงาน NVFP4 เสร็จ** (2026-12-01): แล้วใช้ session เดียวสำหรับทุก module ที่พร้อม เลือกการ์ดด้วยการคำนวณ
    (L4 วัดได้ 3.95 CU เทียบ A100 9.12 ต่อล้าน token, [แผน session 3](2026-11-26-colab-session3-plan.md) 0b)
    model อื่นหลัง MIP ครบทั้งขอบเขตเท่านั้น
11. **ถอนแล้ว 2026-12-02 ด้วยคำตัดสินข้อ 12** (คงข้อความเดิมไว้): **ตัดสินได้จากกติกา** (master agent, 2026-12-01): passage ที่ MIP ใส่เองโดยไม่มีใครขอ ไม่ได้รับยกเว้นจากกติกาเรื่องเสียง
    มีแต่คำตอบของ tool ที่ model เรียกเองเท่านั้นที่ได้รับยกเว้น การดึงข้อมูลจึงไปทางเดียวกับ Tools: MIP เปิด call
    (token เปิดอย่างเดียว ไม่มีประโยค) model เขียน query แล้ว passage กลับมาเป็นคำตอบของ tool แบบธรรมดา
12. **ที่ไหน MIP steer ได้ ใช้การ steer** (ผู้พัฒนา 2026-12-02: "ส่วนไหนที่ทำการ steer ด้วย MIP แบบปกติได้ให้แก้ไขมาใช้ทั้งหมดเลยในแผนของเรา" และก่อนหน้านั้นเรื่อง playbook: "ใช้ MIP ปกติในการแทรกแซง token stream เหมือนปกติไง") การใส่ทุกอย่างในแผนทำผ่านการ steer ของ MIP ใน token stream ด้วยเสียงของ model สำหรับ Search และ DK: ที่จุดของ SE1 MIP ถอยกลับไปก่อนชื่อที่เดา software สร้าง query ค้น และสกัด แล้ว MIP steer ข้อเท็จจริงที่สกัดได้เข้าในการคิด (DK2, SE3, SE5) การเปิด call (model เขียน query, passage เป็น reply ธรรมดาของ tool) เก็บไว้เป็น comparison arm ที่ติดป้าย; Path B เป็นทางสำรองของ engine ที่ไม่มี MIP (B3) สิ่งที่ไม่เปลี่ยน: คำตัดสินข้อ 8 (ไม่ปิด ไม่เขียน ไม่มีอะไรหลัง `</think>`); ข้อเท็จจริงที่ steer เป็นชนิดของตัวเองใน record class guided by software ป้ายย่อย "retrieved"; atom ทุกตัวที่ steer ตรวจกับ gold แยกอิสระ แยกตามคำตอบที่จบถูกและผิด และ atom ผิดที่ steer เข้าไปคือสิ่งที่หยุดกลไก; กฎเรื่องเสียงเต็มรูป (atom ไม่ใช่ turn ของ tool แล้ว): ไม่มี tag ที่มา ไม่มี "ตาม..." ที่มาอยู่ใน record เท่านั้น ไม่มี model ตัวที่สองเขียนใหม่ ดังนั้น atom ที่มีบุรุษที่สอง คำสั่ง หรือ markup จะไม่ถูก steer และนับเป็น declined; ข้อความ frame ใดๆ เข้า `tools/igc/intervention_texts.py` พร้อม test ถ้าไม่มี `tokprob` ไม่มีอะไรถูก steer (ไม่มีจุดของ SE1) และไม่มีบรรทัด tool ให้ถอยไปใช้ **ตรวจ module อื่นวันเดียวกันแล้ว ทำผ่าน token stream อยู่แล้ว:** Tools TL4 (bias หรือ force token เปิด call), TL5 (ยกหรือใส่ค่าผลลัพธ์), TL6 (force ส่วนตายตัว); Syntax SY2 และ SY5 (plan แบบ skeleton, ban หนึ่ง step); mini-sandbox PY4 (b), PY5, PY6 (ค่าที่ steer, step back, เปิด fence อย่างเดียว) reply ของ tool เองยังเป็น turn ของ tool ค่าที่ software คำนวณได้โดยไม่ต้องเรียก tool เป็นอย่างมากแค่บรรทัดใน backlog reach จาก TL3

สิ่งที่ใช้กับทุกรายการข้างล่าง จาก `AGENTS.md`: แบ่งด้วย hash ก่อนอ่าน (arm half, final half; tune และ check ภายใน arm half);
แต่ละ arm จับคู่กับตัวอ้างอิงบนการ์ด แถว และ seed เดียวกัน; pass rule (นำอย่างน้อย 2, sign test ด้านเดียว p < 0.05 ทั้ง rule
และ API reader) และ stop rule (ทำให้คำตอบถูกกลายเป็นผิดมากกว่าที่แก้ได้); best config เลือกจาก arm half แล้วยืนยันบน final half
และชุดใหม่; รายงานเก้าข้อก่อนการรันจริงทุกครั้ง; ผลทุกตัวมี build label มีคำตอบสามประเภท มีจำนวนตามข้อที่ไม่ซ้ำและ family
และมี token เทียบตัวอ้างอิงพร้อมสาเหตุ (จาก act หรือ path noise ก่อน act แรก); กติกาเรื่องเสียงและไม่มี hint;
ค่าคงที่ทุกตัวมีที่มา; unit suite, parity และ preflight บน tree ที่ merge แล้วก่อนการรันจริง

## งานถัดไป ตามลำดับ

Agent ที่ไม่มีคำสั่งอื่นให้หยิบรายการแรกที่ไม่ติดอะไร **อยู่ในมือไม่เกินห้ารายการ** แต่ละรายการบอก reach หรือ gate ที่มันเปิด
รายการ 1 และ 2 ใช้ CPU และทำคู่กันได้ (รายการ 2 เมื่อผู้พัฒนากำหนด `max_ssd_gb` และดาวน์โหลด dump แล้ว); รายการ 3 ถึง 5 ต้องได้คำตอบรับจากผู้พัฒนาและมีรายงานเก้าข้อ ทีละ engine

1. **Gate ก่อนการรันจริงครั้งต่อไป (Q1-Q4; CPU)** แก้ rule `kqa` จากคำบรรยายกรณีแบบทั่วไป เขียน test ก่อน (Q1); แก้ record (Q2);
   unit suite ทั้งหมด, preflight ของ PC โดยเปิด switch ใหม่ทีละตัวและทั้งหมดพร้อมกัน และ `gate1_parity.py` บน build
   `llama.cpp-mip2` (Q3); script ที่ถือ `engine.lock` ร่วมกัน (Q4) **Reach:** เป็น gate ของรายการ 3, 4 และ 5; Q1 อย่างเดียว
   ขยับคะแนนของ rule ได้ใน 13 จาก 14 คำตอบ (13 ข้อ) ที่ rule กับ reader ไม่ตรงกันบน F [R]
2. **ปัญหาข้อ (3) ของ Search: การดึงข้อมูลแบบ software ล้วน บนคลังของ DK (SE4 = DK1; CPU ไม่ใช้ model)** ตาราง atom ที่แช่แข็งจาก
   Wikipedia dump ภาษาอังกฤษแบบข้อความล้วน BM25 ระดับประโยคคู่กับการค้นด้วยชื่อบทความและ alias; alias ของ gold อยู่ใน atom top k
   บนแถว Search 300 ข้อหรือไม่ **Reach:** เป็นเพดานของทุก arm ที่ใช้การดึงข้อมูล (DK2, B3, B4, SE6) บน 216 จาก 240 ข้อที่ไม่มีคำตอบถูก
   ใน control [R] และ 60 ข้อที่ยังไม่ได้รัน [SR] **Blocked** โดย `max_ssd_gb` ของผู้พัฒนา (ถามแล้ว) และการดาวน์โหลด (11.6 GB [HF])
   รายการนี้เข้าแทนที่ของ SE1 ซึ่ง **done 2026-12-02** ([SE1]; ผลอยู่ในแถวของ SE1)
3. **First pass ของ `stack` บนแถว Search 300 ข้อ เปิด signal (SE2; GPU)** 240 ข้อของ F และ 60 ข้อที่ยังไม่ได้รัน x 2 seed
   **Reach:** บอกว่าใน 216 ข้อเหลือกี่ข้อเมื่อ anti-loop ทำงานแล้ว (ที่ว่างจริงของ Search) และเติมฝั่งคำตอบถูกของ SE1 ที่บางอยู่
   (คำตอบถูก 36 ใน 24 ข้อ, ฝั่ง tune 20 คำตอบ [R]; gate ของร่างต้องการ 30 ข้อต่อ class บน tune) คาดประมาณ 270 นาที
   ที่อัตราและความยาวของ F (600 คำตอบ x ประมาณ 4,400 token ที่ 160.8 tok/s [R]); ซึ่งเกินตัวกัน 210 นาทีที่ตัด F จึงต้องตั้งตัวกันสำหรับการรันนี้หรือแบ่งเป็นสองรอบ; รายงานเก้าข้อจะบอกอีกครั้งพร้อม flag ของ `stack`
4. **First pass ของ Tools บน B1, control (TL1-TL3; สร้างด้วย CPU แล้วจึงใช้ GPU)** dispatcher และ parser ของ call ก่อน แล้วจึง
   probe และ pass **Reach:** ยังไม่มีใน record ของ build นี้ (เบาะแสจาก build อื่น: เรียก 0 ครั้งใน 9 คำตอบ, 4B bf16 · vLLM ·
   A100, `docs/sandbox.md`); pass นี้ให้ F1-F5 ตามข้อที่ไม่ซ้ำ จึงให้ reach ของ TL4-TL7 และให้ tool call ชุดแรกใน record
   สำหรับ Syntax (census: 0 [MP])
5. **Mini-sandbox บนชุดที่เลือกให้ตรงจุด (PY1-PY3; CPU ก่อน)** รันโปรแกรมของชุดใน box เป็น oracle (PY1) สร้าง bed ที่มีที่ว่าง
   มากกว่า (PY2) แล้วจึง first pass (PY3) **Reach ใน record:** 4 จาก 20 ข้อของ pilot มีคำตอบพลาด (ไม่มีคำตอบถูกทั้งสอง seed 2 ข้อ;
   stuck 5 คำตอบใน 4 ข้อ; 6 จาก 40 คำตอบไม่ถูก) [R]: น้อยเกินสำหรับ arm แบบจับคู่ จึงต้องมี bed ก่อน

**ถัดจากนั้น เมื่อมีที่ว่างในมือ ตามลำดับนี้:** SE3 (fork test ของการใส่; ต้องมีจุดจาก SE1 และคำตอบของผู้พัฒนาเรื่อง step back ซึ่งตัดสินแล้ว);
SE5 (การสกัด ด้วย passage แบบ oracle); TL4-TL5 (เปิด call, เชื่อผล;
เรียงตามจำนวนจาก TL3); TL6 กับ SY2 พร้อมกัน (software เติมส่วนตายตัว; ทาง skeleton); PY4 (โปรแกรมของโจทย์เป็น fixed computation
ของ software); baseline (รายการ B)

**ย้ายมาจากแผนคณิตศาสตร์เมื่อ 2026-12-02** (ห้ารายการ "In hand from 2026-12-01" ของแผนนั้น ไม่มีอะไรตกหล่น): รายการ 1 (harness
เดียว) เป็น **partly**: เสร็จ `suite_score.py` และ scorer ห้าตัว เปิดอยู่ Q3 และ TL1; รายการ 2 (ขั้น CPU) **done**: census ของ
Syntax [MP] และชุด B1 [B1]; รายการ 3 (S14 parity) **done** [R]; รายการ 4 (first pass) เป็น **partly**: Search F เสร็จ 240
จาก 300 ข้อ และ pilot ของ CRUXEval เสร็จ [R], Tools ยังไม่ได้รัน (รายการ 4 ข้างบน); รายการ 5 (กลไกหลัง first pass) คือหน้านี้

## Q. ขั้นตอนและ harness ที่ใช้ร่วมกัน

| # | รายการ | สถานะ | สิ่งที่ต้องทำต่อและ gate | Reach |
|---|---|---|---|---|
| Q1 | Rule `kqa` อ่านเฉพาะบรรทัดสุดท้ายของคำตอบ กรณีที่เขียนโดยไม่อิงชุดข้อมูล: คำตอบบอกผลในประโยคหนึ่งแล้วขยายความต่อ บรรทัดสุดท้ายจึงไม่มีคำตอบ | **เสร็จ 2026-12-02** (subagent, Opus) | เขียน rule ใหม่ (`tools/igc/suite_score.py` `committed_statements`, `_alias_reading`): คำตอบ commit ตรงที่มันติดป้ายคำตอบ (`the answer is`, `Answer:`, `final answer`, กล่อง; ใช้ประโยคสุดท้ายที่มีป้าย) ถ้าไม่มีป้าย อ่านประโยคเปิดและบรรทัดสุดท้าย (บรรทัดสุดท้ายที่เป็นข้อในรายการไม่นับเป็นการ commit); alias ที่อยู่เพียงในฐานะค่าหนึ่งในหลายค่าที่ระบุ (`X or Y`, `either`, `A and B`, ชุด `A, B, and C`) ไม่นับว่าถูก เขียน test ก่อนบน reply ที่แต่งขึ้น (`tools/test_suite_score.py` test ของ kqa 19 ตัว: ใหม่ 9 ขยาย 1) ให้คะแนนใหม่โดยไม่รันใหม่ (`scripts/pc/rescore_kqa.py`): F PopQA rule 22 -> 33 คำตอบ (13 -> 22 ข้อ) เทียบ reader 36 (24); rule กับ reader ตรงกัน 317 จาก 320 (ตอนรันไม่ตรงกัน 14); **rule ว่าถูก reader ว่าไม่ 0**; rule ว่าผิด reader ว่าถูก 3 อ่านทุกตัวแล้ว: alias ขาดส่วนกลาง (ยังเป็นของ reader) และสองคำตอบที่เปิดด้วยหลายค่า (ชุดคั่นจุลภาค; สองค่าเชื่อมด้วย `and`) ซึ่ง reader เองเรียกรูปเดียวกันว่า hedged ในอีกสองคำตอบ F SimpleQA 0 -> 0 ตรงกัน 160 จาก 160; probe P 3 -> 3 (ตรงกัน 24 จาก 24); parity 0 ตรงกัน 12 จาก 12 ที่ยังจับไม่ได้ (เขียนไว้ในโค้ด): ข้อแรกของชุดที่ไม่มีจุลภาคก่อนคำเชื่อม คะแนน corrected ยังเป็นของ reader | 11 จาก 14 คำตอบ (10 จาก 13 ข้อ) ของ F [R] |
| Q2 | Record: บรรทัด `cut` ของ [R] (60 + 30 เทียบ 40 + 20 ตาม [SR]); 4 failure ของ unit suite ที่ `cff7d51` และ gate ที่ไม่ได้รัน ซึ่งไม่อยู่ใน record ใด | **เสร็จ 2026-12-02** (subagent, Opus) | แก้ [R] แล้ว: `cut` เป็น PopQA 40 + SimpleQA 20 (rows-f-08 และ f-09 มี 20 + 10 ไฟล์ละ) บรรทัดเดิมเก็บไว้ใน `cut_at_run`; ทุกชุด kqa มี `rule_right` (Q1), `rule_right_at_run`, จำนวนข้อของแต่ละค่า และ block `rule_reader` (id ของทุกคำตอบที่ไม่ตรงกัน); block `gates`: unit suite ที่มีบันทึก (2026-12-01 22:23, tree `f196c71`, 1891 test, 4 failure ด้านสภาพแวดล้อมระบุชื่อ), signals parity และสิ่งที่ไม่ได้รัน (preflight ของ Q3 และ gate1_parity บน `llama.cpp-mip2`, lock ของ Q4) | record ที่ทุกการนับต่อไปอ้าง |
| Q3 | ตรวจ tree ที่ merge แล้วทั้งก้อน: unit suite, preflight ของ PC โดยเปิด switch ใหม่ทีละตัวบน base และทั้งหมดพร้อมกัน (`MIP_CHANNEL_SIGNALS`, `MIP_CHANNEL_TOKPROB_K`, `NOEXACT`, suite ใหม่), `gate1_parity.py` ชี้ไปที่ `C:/AI/llama.cpp-mip2` (stock เทียบ patched, ปิด channel) ; **เป็นการรัน GPU บน RTX 5060 Ti** ต้องมีรายงาน 9 ข้อของตัวเองและรอผู้พัฒนาอนุมัติ | open (ไม่ได้รันก่อน P, F หรือ pilot [brief]); **2026-12-02:** ขั้น `t1 tools` เข้า preflight และ integration gate (16c7fc7); environmental failures สี่ตัว: card_smoke แก้ (ใช้ bash ใน PATH) อีกสามตัวข้ามพร้อมเหตุผล; suite และ gate กำลังรันบน commit แช่แข็ง 2afd840 (worktree แยก) | รัน เขียน stamp ระบุชื่อ test ของ 4 failure ที่เป็นเรื่องสภาพแวดล้อม และให้มัน skip พร้อมเหตุผล (กติกาของ math T18) Gate: ไม่มีขั้นไหนข้าม; ขั้นที่ข้ามไม่นับว่าผ่าน | gate ของการรันจริงทุกครั้ง |
| Q4 | `engine.lock` ที่ใช้ร่วมกัน: `AGENTS.md` กำหนดให้ถือก่อนเริ่ม engine ใด; ยังไม่มี script ไหนทำ [brief] | **เสร็จ 2026-12-02** (master agent); ต่อการ์ด 2026-12-02 (`--gpu N`, a211b82): สอง server หนึ่งต่อการ์ดเป็นแนวปฏิบัติเดิม (pilot CRUXEval และ probe P เริ่มพร้อมกัน 2026-12-01) | `scripts/pc/engine_lock.py` (acquire / release / status): ปฏิเสธเมื่อมี engine ทำงานอยู่ (`tasklist`), เมื่อ RAM ว่างน้อยกว่าขนาด GGUF (llama.cpp map ทั้งไฟล์ตอนโหลด: เหตุผลของขอบนี้) หรือเมื่อมีคนถือ lock อยู่; ผู้ถือที่บันทึก pid ไว้แต่ pid ตายแล้วถูกยึดต่อพร้อมบอก ผู้ถือที่ไม่มี pid ไม่ถูกยึด test 9 ตัว: lock ที่ถืออยู่, lock ค้าง, engine ทำงานอยู่, RAM ต่ำ (`tools/test_engine_lock.py`); ต่อเข้า `pc_search.sh`, `pc_firstpass.sh` และ `gate1_parity.py` แล้ว (ปล่อยตอนจบ) driver ของ F ใน work dir (นอก repo) ยังไม่ได้ต่อ: รอบจริงถัดไปใช้ launcher ใน repo | gate ของทุกรอบจริง |
| Q5 | ต้นทุนของ signal: ประมาณ +12 % ของเวลาที่ k 64 จากการรันอย่างละครั้ง [R]; `signals.jsonl` เขียนเมื่อ tir4b จบเท่านั้น จึงรันเป็น chunk | open | ทำ ABBA ซ้ำเมื่อเวลาของการรันขึ้นกับมัน; เขียน signal แบบทยอยถ้ามี chunk หาย ไม่ใช่ gate | ไม่มี (ต้นทุนเท่านั้น) |
| Q6 | API reader กับทุกการทดสอบที่มีคำตอบเป็นข้อความ บนเครื่องนี้เท่านั้น (OpenCode Go ตามที่ผู้พัฒนาเลือก); คะแนนของ rule ของ reader และ corrected อ่านทุกข้อที่ไม่ตรงกัน | ทำประจำ | รายงานของแต่ละการรัน | ทุกคะแนน |
| Q7 | Catalog: หน้าต่อ module ใน `docs/INDEX.md` เมื่อ module มี arm ที่วัดแล้ว; first pass บันทึกใน `results/modules-1201/` และในหน้านี้ | open | พร้อมกับ arm แรกที่วัด | ผู้อ่าน catalog |

## SE. MIP-Search

ปัญหาวิจัยสี่ข้อ (คำตัดสินข้อ 2) คือ SE1 และ SE3 ถึง SE5; แต่ละข้อแยกเป็นขั้นโดยมี oracle คั่นระหว่างขั้น ขั้นหลังจึงไม่รับ
ความผิดพลาดของขั้นก่อน SE2 และ SE6 ถึง SE8 เป็นขั้นตอน

| # | รายการ | สถานะ | สิ่งที่ต้องทำต่อและ gate | Reach |
|---|---|---|---|---|
| SE1 | **ปัญหา (1): ตรวจจับจังหวะ** ใช้ CPU บน `tokprob` ที่เก็บไว้ของ F (ต่อ token มี p, entropy h และ top 64 ของ softmax บน logit ดิบ ก่อน temperature: `common/mip-channel.cpp` ใน `C:/AI/llama.cpp-mip2`; `cand` บันทึกเฉพาะ step ที่มี plan ถูกใช้ ใน control จึงว่างโดยการออกแบบ) | (a)-(f) **อ่านแล้ว 2026-12-02** (subagent, Opus; CPU; `results/modules-1201/se1-detect.json`, 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer) กติกาและการวิเคราะห์ commit ก่อนอ่าน `tokprob` (2978818); อ่านฝั่ง check ครั้งเดียว ขอบเขต: พบชื่อแรกใน 114 จาก 145 (tune) และ 107 จาก 129 (check) คำตอบ PopQA ที่ติด, SimpleQA 66 จาก 71 และ 60 จาก 67; id ของ tokprob ตรงกับ token ที่เก็บไว้ทั้ง 392 จุด **PopQA ระดับคำตอบ** (ไม่ถูก เทียบ หยุดแล้วถูก ที่ token แรกของชื่อแรก) AUROC ฝั่ง tune: p 0.89, margin 0.84, h 0.89, มวลนอก top-64 0.90; threshold แบบ Youden อ่านบน check ครั้งเดียว: คำตอบที่ติดถูกทำเครื่องหมาย 92, 96, 86, 75 จาก 107 คำตอบ (45-55 จาก 61 ข้อ); ทำเครื่องหมายผิดบนคำตอบที่ถูก 2, 7, 1, 0 จาก 7 (6 ข้อ; คำตอบถูก 7 จาก 16 ฝั่ง check มีชื่อที่หาตำแหน่งได้, tune 14 จาก 20); precision 0.98, 0.93, 0.99, 1.00 เทียบ base rate 0.93 (lift 1.05, 1.00, 1.06, 1.07; tune 1.10-1.12) ระยะนำก่อนบรรทัดซ้ำบรรทัดแรก (check): มัธยฐานราว 640-670 token, ติดลบ 2 ต้นทุนของ step back (คำตัดสิน 2026-12-02) คำตอบที่ถูกทำเครื่องหมายแต่ชื่อแรกเป็น gold (check): 5 จาก 95, 10 จาก 104, 2 จาก 88, 0 จาก 76 **รูปที่ 2** (หยุดแล้วผิด ไม่วน) ที่จังหวะของ 1.3 (ค่าที่ commit ปรากฏครั้งแรก พบ 59 จาก 64): PopQA check ผิด 4 เทียบ ถูก 16 AUROC p 0.77, margin 0.64, h 0.81, out64 0.94; ที่ threshold ที่แช่ไว้ ทำเครื่องหมายคำตอบผิด 2-3 จาก 4 คำตอบถูก 4, 11, 1, 0 จาก 16 SimpleQA ไม่มีคำตอบถูกเลย (0 จาก 160) จึงไม่มี class ลบและไม่มี threshold ภายในชุด; เมื่อใช้ threshold ของ PopQA ย้อนหลัง ค่าที่หยุดแล้วผิดส่วนใหญ่มั่นใจ: ทำเครื่องหมาย 1-5 จาก 11 (tune) และ 1-4 จาก 7 (check) รูปหยุดผิดอย่างมั่นใจจึงแทบไม่ถูกเห็นด้วย feature เหล่านี้ **(d) ชื่อในคำตอบที่ติด** (PopQA 17/16 ข้อ และ SimpleQA 4/3 ข้อที่มีชื่อ gold รวม 40 จาก 54; class ผิดคือ span ตัวหนาอื่นทุกตัว 663 ชื่อบน tune): ยังไม่เห็นความต่างระหว่างชื่อถูกกับชื่อผิด (AUROC 0.46-0.58 tune, 0.45-0.55 check); ควบคู่กัน ชื่อแรกเป็น gold หรือไม่ บนทุกคำตอบ tune ที่มีชื่อ: AUROC 0.85-0.90 (ชื่อแรก gold 16 ตัว 11 ข้อ) อ่านได้ว่า: softmax ที่ชื่อแรกบอกได้ว่าคำตอบจะไม่จบ (รูปวน) แต่ไม่บอกว่าชื่อไหนผิด; class ลบยังบาง (14 tune, 7 check คำตอบ; 11 และ 6 ข้อ เทียบ 30 ต่อ class ใน draft) และ lift ถูกจำกัดราว 1.13 ที่ base rate 0.885 G4 / G5: ทิศทางคงอยู่บน check (p, h, out64; ไม่ใช่ margin); ยังตัดสินไม่ได้จนกว่า SE2 จะเติมฝั่งคำตอบถูก TriviaQA (G6) ยังไม่อ่าน | (a) **กติกาหาตำแหน่ง เขียนและ commit ก่อนอ่าน field ใดของ `tokprob`:** คำตอบที่มีค่าที่ตัดสินใจแล้ว ใช้ข้อ 1.3 ของร่าง; คำตอบที่ stuck (412 จาก 480 ไม่มี reply) ใช้ชื่อแรกที่การคิดเสนอเป็นคำตอบ หาจากข้อความอย่างเดียว และนับจำนวนคำตอบที่หาไม่พบ; (b) อ่าน p, margin ของ top-1 ลบ top-2 และ h ที่ token แรกของชื่อนั้น พร้อม signal อื่นของร่าง (2.2); (c) สี่ label ไม่รวมกัน: stuck, จบแล้วถูก, จบแล้วผิด, สอง seed ไม่ตรงกัน; (d) ใน 54 ข้อที่มี alias ของ gold ในคำตอบ stuck เทียบ p ของชื่อที่ถูกกับ p ของชื่อที่ผิด (loop แบบไม่รู้ เทียบ loop แบบ re-check); (e) threshold ตั้งบนฝั่ง tune ด้วยเหตุผลเชิงต้นทุนที่เขียนไว้ อ่านบน check ครั้งเดียว; (f) รายงาน **แยกสองรูป**: นำหน้ากี่ token ก่อนบรรทัดซ้ำแรก, ยิงผิดบนคำตอบถูก, coverage และ precision คู่กับ base rate ภายในแต่ละชุด Gate (G4-G5 ของร่าง): มี lift เหนือ base rate ภายในชุดบน tune และยังอยู่บน check; ไม่มี lift ก็เป็นผลในตัวมันเอง TriviaQA ที่ยังไม่ได้อ่านเป็นชุด transfer (G6) | 216 จาก 240 ข้อ ขอบบน [R]; รูปที่ 2: 28 คำตอบที่จบแบบผิดโดยไม่มี loop (SimpleQA 21, PopQA 7) [R] |
| SE2 | First pass ของ `stack` บนแถว Search 300 ข้อ (240 + 60 ที่ยังไม่ได้รัน), signal `tokprob,cand` k 64, 2 seed, เป็น chunk | open; ต้องได้คำตอบรับจากผู้พัฒนา | รายงานเก้าข้อก่อน (พร้อมทุก flag ของ `stack`) หลัง Q1-Q4 จังหวะของมันรายงานแยกจากของ control ไม่รวมกัน; จังหวะที่อยู่หลัง act แรกของ MIP ในคำตอบนั้นต้องทำเครื่องหมายไว้ รายงาน token เทียบ F พร้อมสาเหตุ | สิ่งที่เหลือจาก 216 ข้อหลัง anti-loop; ฝั่งคำตอบถูกของ SE1 (ตอนนี้ 36 คำตอบ 24 ข้อ [R]) |
| SE3 | **ปัญหา (2): ใส่ให้เนียน** (คำตัดสินข้อ 12: ด้วยการ steer ของ MIP) fork test ที่จุดของ detector: ถอยกลับไปก่อนชื่อที่เดา แล้วแยก arm: (a) **steer ข้อเท็จจริง**: บรรทัดข้อเท็จจริง oracle (ประโยคที่รู้ว่ามี gold) steer เข้าในการคิดด้วยเสียงของ model เป็น arm ของ General Style; (b) **เปิด call** เป็น comparison arm ที่ติดป้าย: token เปิดของ call อย่างเดียว (bias เทียบ force) software เติมส่วนตายตัว model เขียน query (ต้องเพิ่ม tool `search` ใน dispatcher ของ TL1); (c) ไม่ทำอะไร | ไม่ติดกฎแล้ว: จุดของ SE1 **เสร็จ** step back **ตัดสินแล้ว 2026-12-02**; fork test เป็นการรัน GPU (ต้องอนุมัติของตัวเอง) arm (a) ไม่เพิ่มบรรทัด tool จึงใช้ prompt เดียวกับ control: **ตรวจแล้ว 2026-12-02** (prompt ที่ tir4b สร้างเมื่อเปิด `--search-steer` ตรงกับของ control ทุก token รันจริงกับ fake server) **สร้างกลไกแล้ว (2026-12-02, subagent, Opus; CPU ไม่ใช้ model):** `--search-steer {dk1,oracle,none}` (`tools/igc/search_steer.py` ตัวตรวจบน stream ใต้ `--channel --stream-detect`): หาชื่อแรกของ SE1 สดๆ ทุกครั้งที่จบบรรทัด (กฎตายตัวของ se1_locate) อ่าน feature ที่ token แรกของชื่อ (`--search-feature` ค่าเริ่มต้น `out64` ที่ Youden J ฝั่ง tune สูงสุดของ SE1 คือ 0.722; แผนไม่ได้เลือกตัวไหนในสี่ตัว; out64 ต้องใช้ tokprob k 64) ถอยกลับไปต้นบรรทัดของชื่อ ค้นจากคำถามอย่างเดียว (store ของ DK1 ใช้ BM25 บนคำถามกับ atom ที่ตั้งชื่อ subject; ไฟล์ oracle ตาม row id; ไม่มี) ใช้รูปบรรทัดข้อเท็จจริงเดียวของ SE5 ปฏิเสธ atom ที่ผิดกฎเสียงหรือมี markup (`tools/igc/voice_rule.py` ย้ายมาจาก test) steer เป็น plan ชนิด `retrieved` (raise หรือ force ต่อ step ตาม `did` ของ shim) บันทึก event `retrieved` พร้อม atom id, `source_url`, `char_span` ว่า apply หรือไม่ และ raise หรือ insert; ครั้งเดียวต่อคำตอบ; ไม่มี tokprob ไม่ทำอะไร; class guided by software ป้ายย่อย `retrieved` (`answer_class.guided_sub`) การอ่านของตัวตรวจสดตรงกับการอ่าน offline ของ SE1 ทั้ง 254 คำตอบฝั่ง tune ของ F **fork bank** (`scripts/pc/se3_fork_bank.py` ฝั่ง tune เท่านั้น out64): 122 fork ใน 84 คำถาม (PopQA 92, SimpleQA 30; stuck 89 + 28, stopped wrong 2 + 2, stopped right 1) ในนั้นชื่อถูกจริง 2 (SE1 ทำเครื่องหมาย stuck ฝั่ง tune ของ PopQA ที่ out64 90 คำตอบ bank 89: คำตอบหนึ่งอ่านได้ 0.057463 ซึ่งคือ threshold ฝั่ง tune ตัวจริงของ SE1 เป็นจุดข้อมูล ส่วน FROZEN เก็บค่าปัดเป็น 0.0575; คงค่าตายตัวไว้); id และจำนวนอยู่ใน `results/modules-1201/se3-fork-bank.json` ตัว bank อยู่นอก repo **สร้างแล้ว 2026-12-02 (subagent, Opus; CPU ไม่ใช้ model):** kind `search` ของตัวรัน fork (`tools/igc/fork_probe.py`): จาก entry ของ bank มี arm `none` (ต่อจาก prefix), `step` (step back อย่างเดียว reseed แบบตอนรันจริง), `fact` (ส่วนที่สกัด steer เป็น plan ชนิด `retrieved`), `call-bias` และ `call-force` (arm (b)); ทุก arm ผ่าน token channel (`tir4b.open_channel` ที่ยกออกมาจาก `run` fork จึงบันทึก `did` ของ shim และ `applied`) การกระทำใส่ครั้งเดียวที่จุดตัดผ่าน driver ตัวจริง (`Rollout.take_stream_action`) ไม่มี detector บน fork; fork ที่จะรันตัดสินครั้งเดียวสำหรับทุก arm (fork ที่ arm fact จะไม่ steer ถูกนับและตัดออกจากทุก arm); fork ใช้ key ตาม sample ของ F สอง fork ของแถวเดียวจึงไม่ชนกัน; ฝั่ง tune เท่านั้น **`none` กับ `step` เริ่มจาก prefix ที่ตัดแล้วทั้งคู่: ต่างกันแค่ reseed ความต่างของสองตัวนี้จึงเป็นการสุ่ม ไม่ใช่ผลของกลไก** (เขียนไว้ใน `arm.json` ของทุกการรัน); reference ของการกระทำคือ `none` และคำตอบที่ไม่ได้ fork สำหรับ token arm (b): tool `search` (string `query` ตัวเดียว) ใน dispatcher ของ TL1 ตอบด้วย retriever ตัวเดียวกัน reply เป็นข้อความเปล่า ที่มาของ atom อยู่ใน record ของ call; token เปิด call ตัวเดียว (`<tool_call>` ของ 4B, id เดียว) raise (`mode raise`: เฉพาะเมื่ออยู่ใน candidate ของ model คือ arm bias) หรือ force แล้ว model เขียนชื่อ tool และ query เอง; prompt มีบรรทัด tool (system turn ก่อน prompt ของ control) บันทึกใน `arm.json` **ต่างจากถ้อยคำของแถวนี้:** software ไม่เติมส่วนตายตัวของ call (steer แค่ token เปิด ตามงานที่สั่ง 2026-12-02); กับ retriever oracle คำตอบไม่ขึ้นกับ query (oracle ตอบตาม row id) (b) จึงอ่านได้ว่า call เปิดไหมและ query ตั้งชื่ออะไร ไม่ใช่การค้นด้วย query **ไฟล์ข้อเท็จจริง oracle** (`scripts/pc/se3_oracle_facts.py` แยกจากกลไก ไม่ import ส่วนใดของมัน): ต่อคำถามหนึ่งประโยคใน store ของ DK1 ที่มี gold alias (BM25 บนคำถาม โดย token ของ alias เป็น filter คะแนนศูนย์ แล้วตรวจ alias เป็นลำดับ token ทั้งคำ; ประโยคที่ตั้งชื่อ subject มาก่อน) ทำต่อได้ระหว่างที่ store ยังสร้างอยู่ (ทุก entry อ่านใหม่เมื่อไฟล์เสร็จเพิ่ม ตรึงเมื่ออ่านบน store ที่เสร็จแล้ว; การรัน fork แต่ละครั้งเขียน sha256 ของไฟล์ลง `arm.json` ของทุก arm จึงตรวจได้ว่าห้า arm อ่านไฟล์เดียวกัน); เขียนนอก repo, id และจำนวนใน `results/modules-1201/se3-oracle-facts.json`: **เจอ 78 จาก 84 คำถาม บนไฟล์ dump 14 จาก 41 ไฟล์** (ที่เหลือรอ build; 72 จาก 78 ตั้งชื่อ subject ของบทความตัวเอง) dry run บน CPU กับ bank จริง (นับอย่างเดียว): prompt ที่เก็บไว้ของ F ตรงกับ prompt ที่ตัวรัน fork สร้าง 122 จาก 122; **fork ที่เข้าเกณฑ์ 111 ใน 76 คำถาม** (PopQA 89, SimpleQA 22) ตัดออก: ค้นไม่เจอ 8, กฎเสียง 3 (บุรุษที่สอง 2, คำสั่ง 1) **ต้องทำก่อนรัน GPU:** ประโยคที่มี gold alias ยังไม่ได้ตรวจว่าเป็นเรื่องของ subject ในคำถาม (alias สั้น ปี หรือคำทั่วไป อาจอยู่ในประโยคที่ไม่เกี่ยว) master agent อ่านตัวอย่างจากไฟล์ก่อนตัดสินว่าใช้ oracle ตามนี้ได้ไหม `tools/dk1/store.Store` อ่านเฉพาะไฟล์ที่เสร็จแล้ว (`.parquet.tmp` ของ build ที่กำลังทำทำให้อ่านพังทุกครั้ง) ยังไม่สร้าง: fake shim ไม่ทำ `mode raise` (มัน force) raise ของ call-bias จึงตรวจได้บน shim จริงเท่านั้น; บันทึก: ระหว่างสร้าง `--search-steer` คำสั่ง `head` สำรวจพิมพ์ gold alias ของแถว F สองแถว (หนึ่งแถวฝั่ง check) เข้า context ของ subagent หลังออกแบบเสร็จแล้ว; code ไม่ใช้ | จาก prefix และ seed เดียวกัน วัด: (a) คำตอบรับข้อเท็จจริง ที่ steer (ค่าแรกที่ตั้งชื่อ) ไม่วนหลังจากนั้น สัดส่วน step back ที่ชื่อเดิมถูกจริง (คำตัดสิน 2026-12-02); (b) call เปิดและ query ตั้งชื่อ subject ของคำถาม อ่านทั้งสองทางตามที่ m1 เตือน [M1]; token เทียบคำตอบที่ไม่ได้ fork พร้อมสาเหตุ gate: คำตอบถูกเกิน noise เทียบไม่ทำอะไร stuck ไม่มากกว่าไม่ทำอะไร ทุกข้อเท็จจริงที่ steer ตรวจกับ gold | จุดที่ SE1 ทำเครื่องหมาย |
| SE4 | **ปัญหา (3): ข้อมูลที่ดึงมาถูกไหม** วัดการดึงข้อมูลแบบ software ล้วน ไม่มี model: มี alias ของ gold ใน passage top k สำหรับข้อที่ control พลาดหรือไม่ | blocked โดย `max_ssd_gb` (ผู้พัฒนา, ข้างล่าง) และการดาวน์โหลด; ทำให้เป็นรูปธรรมเป็น **DK1** (หัวข้อ DK) | library ของ BM25 (คำตัดสินข้อ 6) บนแหล่งที่ตายตัว; การตรวจที่ software ทำได้: passage เอ่ยถึงประธานของคำถาม, passage หลายอันตรงกัน, แหล่งตายตัวและมีวันที่ เมื่อไม่ผ่าน tool ตอบว่า "not found"; ไม่เดาอะไร Gate: gold ใน top k รายงานต่อชุดและ family; **คำตอบผิดหนึ่งข้อที่เกิดจาก passage ผิดหยุดกลไก** passage ปรากฏใน `results/` เป็น id และ offset เท่านั้น | 216 ข้อ [R] แล้วจึงส่วนที่เหลือจาก SE2 |
| SE5 | **ปัญหา (4): สกัดเฉพาะส่วนที่ต้องใช้** fork test ด้วย passage oracle (passage ที่รู้ว่ามี gold) สามรูปแบบ**ที่ steer** (คำตัดสินข้อ 12): passage ทั้งหมด; ประโยคที่ตั้งชื่อ subject และความสัมพันธ์; บรรทัดข้อเท็จจริงบรรทัดเดียว ไม่มี model อื่นสรุป; ส่วนที่สกัดซึ่งข้อความผิดกฎเรื่องเสียง (บุรุษที่สอง คำสั่ง markup) ไม่ถูก steer นับเป็น declined | blocked โดย SE3 และ SE4 (การ steer สร้างและทดสอบบน CPU แล้ว ปิดอยู่ ยังไม่วัด: `--search-steer dk1` ใช้รูปบรรทัดข้อเท็จจริงเดียวของ SE5 ดู SE3; **สร้างครบสามรูปแล้ว 2026-12-02** (subagent, Opus; CPU): `--search-form {fact_line,passage,subject_relation}` ใช้กับทุก retriever (tir4b และ fork_probe): `passage` คือย่อหน้าของบทความรอบ atom (บรรทัดของข้อความใน dump ที่มี `char_span` ของมัน, `--search-dump`), `subject_relation` คือประโยคในบทความที่ตั้งชื่อ subject เรียงด้วย BM25 บนคำถามภายในบทความ (5 อันดับ คือ k ของ DK1) แล้วเรียงตามลำดับในบทความ (ไม่มีรายการคำความสัมพันธ์: คำในคำถามเป็นตัวถ่วง) ทุกรูป steer เป็นบรรทัดเดียวผ่าน filter เสียงตัวเดียวกัน; ยังไม่วัด) | จับคู่ทั้ง PopQA และ SimpleQA: แหล่งที่เป็น triple เข้ากับ PopQA ดีเกินไป gate: คำตอบถูกต่อรูปแบบตาม class (guided by software ป้ายย่อย "retrieved"), กฎ pass และ stop, ทุกส่วนที่ steer ตรวจกับ gold, token เทียบ reference ทุกขั้นพร้อมสาเหตุ | ข้อเท็จจริงที่ SE3 steer |
| SE6 | การรันจริงแบบจับคู่: detector, การใส่, การดึงข้อมูล และการสกัด เป็น arm เดียวเทียบตัวอ้างอิง (control หรือ `stack` ถ้า SE2 เหลือที่ว่างเฉพาะตรงนั้น) | blocked โดย SE1, SE3-SE5 | pass rule และ stop rule; นับสามกรณีแยกกัน (คำตอบผิดที่ไม่ลังเล, passage ผิด, ข้อเท็จจริงที่ไม่มี exact check); audit ของ touch ต่อการดึงแต่ละครั้ง (passage มี gold; มีค่าที่แข่งกัน); แล้วจึง final half และชุดใหม่ | ตาม SE2 |
| SE7 | `watch` ของคำ hedge (p ดิบของ id คำ re-check และ hedge ที่ต้นบรรทัด); ตอนนี้ top 64 ใช้แทน | open, เล็ก | switch ใน tir4b อยู่ใน preflight ของ Q3; ทำเฉพาะเมื่อ SE1 แสดงว่า top 64 ไม่ครอบ id เหล่านั้น | จังหวะแบบ turn ของ SE1 |
| SE8 | ข้อมูลเก่า: FreshQA และ knowledge cutoff ของ 4B (ไม่มีบันทึกที่ใดใน repo นี้) | deferred: ต้องมีแหล่งที่ใหม่กว่าคำตอบของมัน | หลัง SE6 | ยังไม่ได้วัด |
| SE9 | คณิตศาสตร์เป็นแหล่งที่สองของจังหวะที่มี label (exact check ให้ label ของค่า) | deferred (ตัดสิน 2026-12-01: ความรู้ก่อน) | control เปิด signal บนแถว development ของคณิตศาสตร์; เพิ่มฝั่ง true ของ `eq_strict` ก่อน ([ขั้น 1](2026-12-01-hesitation-detection-draft.md)) | control: บรรทัดผิด 47 ใน 10 ข้อ (ร่างขั้น 1) |
| SE10 | **ไอเดีย (backlog): การเดาแบบมั่นใจ** feature ของ SE1 จับการเดาแบบลังเลได้ แต่พลาดคำตอบผิดที่มั่นใจเกือบหมด (SimpleQA ฝั่ง check 1-5 จาก 11 [SE1]); การเดาที่ model มั่นใจบน seed หนึ่งอาจต่างกันข้าม seed กล่าวโดยไม่อิงชุดข้อมูล: ชื่อที่ model ไม่พูดซ้ำเมื่อ decode prefix เดิมอีกครั้ง ไม่ใช่ข้อเท็จจริงที่มันรู้ | ไอเดีย ยังไม่อยู่ในมือ (2026-12-02); **นับบน CPU แล้ว 2026-12-02** (`scripts/pc/se10_agree.py` กฎตายตัวใน docstring ก่อนอ่าน; `results/modules-1201/se10-agree.json`): ฝั่ง tune ของ F มีแค่ 10 ข้อที่ทั้งสอง seed จบพร้อมคำตอบ (PopQA 8: ถูกทั้งคู่ ตรงกัน 5 ไม่ตรง 1; ถูกหนึ่ง ไม่ตรง 1; ไม่ถูกทั้งคู่ ไม่ตรง 1. SimpleQA 2: ไม่ถูกทั้งคู่ ตรง 1 ไม่ตรง 1) น้อยเกินจะอ่านทิศทาง; **นับใหม่บนคำตอบของ SE2** (anti-loop ทำให้คำตอบจบมากขึ้น) | ก่อนอื่นนับบน CPU จากคำตอบ F ที่เก็บไว้ ฝั่ง tune เท่านั้น: ข้อที่ทั้งสอง seed จบเอง ชื่อแรกที่ตอบตรงกันไหม แยกตามถูกและผิด; ถ้าความตรงกันแยกถูกออกจากผิดได้เกิน noise จึงออกแบบรูปแบบ live (fork สั้น k ทางที่ชื่อ บอกค่าใช้จ่ายต่อครั้ง) advisor ตัดสินว่าจะเลื่อนขึ้นหรือไม่ | SimpleQA: คำตอบผิดที่จบเองใน F 21 คำตอบ [R] (นับจำนวนข้อไปพร้อมกัน) |

จุดของ engine: tokenizer และ chat template (รูปแบบ tool, เครื่องหมายการคิด), logit ก่อน sampler (`tokprob`), finish reason;
ขาออก: bias หรือ force บน token เปิดของ call และการต่อจากข้อความที่ตัด ส่วนที่ขึ้นกับ model: รูปแบบ tool และจุดทำงานของ
detector แต่ละอย่างอ่านจากข้อมูลของ model เองและการรัน tune ของมันเอง เมื่อไม่มี `tokprob`: MIP ไม่เปิด call เลย;
บรรทัดบอก tool ยังอยู่ model จึงเรียกเองได้

<a id="dk-th"></a>
## DK. Dynamic Knowledge System (อยู่ใต้ MIP-Search)

RFC "Dynamic Knowledge System (DKS) v2.2" ของผู้พัฒนา เพิ่มเข้าขอบเขตเมื่อ 2026-12-02 [brief] และเก็บไว้ตรงตัวที่
[RFC ของ DKS](2026-12-02-dks-rfc.md) [RFC] **DK ไม่ใช่ module ใหม่ แต่อยู่ใต้ MIP-Search** Path A ของ Phase 0 คือ SE3 + SE4 + SE5
ที่มีคลังข้อมูลอยู่ข้างหลัง สิ่งที่ DK เพิ่มคือคลังนั้น และทำให้ SE4 เป็นรูปธรรม ถ้า RFC กับหัวข้อนี้ต่างกัน ให้ยึดหัวข้อนี้
(ข้อแก้อยู่ใต้ตาราง)

| # | รายการ | สถานะ | สิ่งที่ต้องทำต่อและ gate | Reach |
|---|---|---|---|---|
| DK1 | **SE4 ในรูปที่จับต้องได้: คลังและเพดานของการดึงข้อมูล** ตาราง atom แบบอ่านอย่างเดียวที่แช่แข็ง สร้างจาก Wikipedia dump ภาษาอังกฤษแบบข้อความล้วน (Hugging Face `wikimedia/wikipedia` config `20231101.en`: parquet 41 ไฟล์ 11.6 GB [HF]); ไม่ใช้ Wikidata และไม่ใช้ triple ตามที่ RFC เขียนเอง (แหล่งที่เป็นรูป triple เข้ากับคำถามของ PopQA ดีเกินไป, SE5) atom หนึ่งตัวคือประโยคหนึ่งที่คัดลอกจากบทความและเอ่ยถึงประธานของบทความ (deterministic, extractive, ไม่มี model อื่น, SE5) พร้อม id และชื่อบทความ วันที่ของ dump และช่วงตัวอักษรของประโยค การดึง: BM25 ระดับประโยคจาก library ที่มีอยู่แล้ว (คำตัดสินข้อ 6) คู่กับการค้นแบบตรงตัวด้วยชื่อบทความและ alias | **สร้าง code แล้ว 2026-12-02** (subagent, Opus; ผมรัน test 24 ตัวซ้ำ OK; ใช้ fixture เท่านั้น ไม่ได้ดึง shard): `tools/dk1/` (atom พร้อม `source_url` และ `char_span` ด้วย blingfire, build แบบ streaming จาก parquet ที่ resume ได้, BM25 ของ Tantivy ใช้ k1 1.2 / b 0.75 ของ library, key จาก title), `scripts/pc/dk1_build.py`, `dk1_measure.py`; สี่ arm ตั้งก่อนเทียบ gold (`bm25_question`, `bm25_question_names_subject`, `key_order`, `key_bm25`); library บันทึกใน `third_party/dk1-libraries/` พื้นที่ดิสก์ (ประมาณจาก corpus สังเคราะห์ 152 MB ค่าคร่าวๆ): สภาวะคงที่ราว 20-22.5 GB หลังลบ dump; peak 32-34 GB ถ้ามี dump ทั้งหมด (+ merge สูงสุด 9 GB); ทำทีละ shard ทำให้ peak ใกล้สภาวะคงที่; build ราว 5.4 ชม. **การรันติดอยู่ที่** `max_ssd_gb` (รอผู้พัฒนาข้อ 1 คำขอปรับใหม่); **ก่อนรัน:** arm `key_order` และ `key_bm25` ใช้ `subj` ของแถว PopQA ซึ่ง stream จริงไม่มี จึงติดป้ายเป็น oracle-subject และต้องเพิ่ม arm ที่ key มาจากข้อความคำถามเท่านั้น (คำตัดสินข้อ 12: query เป็นของ software) ไม่เช่นนั้นเพดานจะสูงเกิน arm จริง; บันทึก: script ร่างใน scratchpad (อ่าน F chunk 00-07, P และ parity ซึ่งเป็นแถวที่อ่านแล้ว ไม่มีครึ่ง final) พิมพ์ gold alias และ reply เข้า context ของ subagent ระหว่างสร้าง; ตัวสกัด, ค่า k, analyzer และ query เขียนไว้ก่อนนั้น; **2026-12-02:** arm `question_key_bm25` สร้างแล้ว (key จากข้อความคำถามเท่านั้น: quoted, possessor, of-complement, aux-complement, capitalised run; คำทุกกลุ่มเป็น closed class ของไวยากรณ์อังกฤษ; subagent Opus, 81253fc) arm เดิมเปลี่ยนชื่อเป็น `oracle_subject_*`; dump ดาวน์โหลดครบ 41 ไฟล์ 11 GB; build กำลังรัน (BelowNormal) | CPU ไม่ใช้ model สิ่งที่แช่และ commit **ก่อนเทียบกับ gold ใดๆ**: กติกาของตัวสกัด ค่า k, library ของ BM25 และค่าตั้งของมัน, query ที่สร้างจากถ้อยคำของคำถามเอง วัด: alias ของ gold อยู่ใน atom top k หรือไม่ บนแถว Search 300 ข้อ [SR] ซึ่งเป็นเพดานของการดึงสำหรับทุก arm ของ DKS รายงานแยกต่อชุด ต่อฝั่งของการแบ่ง (arm half และ final; tune และ check) และบน 216 ข้อที่ไม่มีคำตอบถูกใน control; atom ใน `results/` เป็น id และ offset เท่านั้น เพดานเป็นตัวเลข ไม่ใช่การผ่าน; stop ของ SE4 ยังใช้ต่อปลายทาง (คำตอบผิดหนึ่งข้อที่เกิดจาก atom ผิดหยุดกลไก) | เพดานของ DK2, B3, B4 และ SE6: 216 จาก 240 ข้อ [R] และ 60 ข้อที่ยังไม่ได้รัน [SR] |
| DK2 | **Path A ทางหลักของ RFC แบบ steer (คำตัดสินข้อ 12): SE3 + SE5 ที่จุดที่ SE1 หาได้** พร้อม step back ของ 2026-12-02 (ถอยไปก่อนชื่อที่เดา): software สร้าง query จาก stream และคำถาม DK1 ค้น รูปแบบของ SE5 สกัด แล้ว **MIP steer atom เข้าในการคิดด้วยเสียงของ model**; การเปิด call ที่ atom กลับมาเป็น reply ธรรมดาของ tool เป็น comparison arm ที่ติดป้าย | blocked โดย DK1 และ SE3 (การกระทำสร้างและทดสอบบน CPU แล้ว ปิดอยู่ ยังไม่วัด: `--search-steer dk1` ดู SE3; การค้นของ DK1 cache ตามคำถาม; อัตราที่ตัวกรองเสียงปฏิเสธ atom ของ DK1 ต้องวัดก่อน DK2 เพราะใช้กฎเสียงทุกชนิด รวม `must`, `should` และ `Set` ต้นประโยค) | ตัวสั่ง: oracle fork ก่อน (Phase 0 ของ RFC: จุดใน F ที่ control ลังเลหรือผิด ใต้ hash split ที่ F ใช้) แล้วจึงจุดของ SE1 จับคู่กับ reference บนการ์ด แถว และ seed เดียวกัน; กฎ pass และ stop; atom ที่ steer เป็นชนิดของตัวเองใน record class guided by software ป้ายย่อย "retrieved"; atom ทุกตัวที่ steer ตรวจกับ gold แยกอิสระ แยกตามคำตอบที่จบถูกและผิด **atom ผิดที่ steer เข้าไปหยุดกลไก**; คำตัดสินข้อ 8 (ไม่ปิด ไม่เขียน); นับทุก step back พร้อมสัดส่วนที่ชื่อเดิมเป็น gold; **ตัวอย่างคำตอบถูกที่จุดของ SE1** (ต้องมี SE2) เพราะตัวสั่ง oracle ไม่แตะคำตอบถูกแต่ของ SE1 แตะได้ (หยุดถูกถูกทำเครื่องหมาย 0-7 จาก 7 ฝั่ง check [SE1]); token และ context token ต่อ turn เทียบ reference พร้อมสาเหตุ | ข้อของ Search ที่ control ไม่มีคำตอบถูก: **216 จาก 240** (PopQA 136, SimpleQA 80) ขอบบน [R] ถูกจำกัดด้วยเพดานของ DK1 |
| DK3 | **Procedural plane ("reasoning playbook" ของ brief อัปเดต)**: หลักการวิเคราะห์สั้นๆ (50-150 token, 1-2 ต่อเทิร์น) เลือกด้วย intent router แล้ว steer ที่ต้นการคิด เขียนได้เฉพาะคนหรือ post-mortem ที่ตรวจแล้ว ห้ามมาจากเว็บ เก็บหรือทิ้งตามผลลัพธ์ (pass rate, token การคิด, loop) [UB] | **ตัดสินแล้ว 2026-12-02** (รอผู้พัฒนา ข้อ 4): ใช้ได้ในฐานะการ steer ของ MIP ใน token stream ด้วยเสียงของ model; ยังไม่อยู่ในมือ (ไม่มีชุดทดสอบ ไม่มี reach) | ยังไม่สร้างอะไร gate ของมัน: ใช้ชุดของตัวเองที่แบ่ง split ก่อนอ่าน (คณิตศาสตร์ L1-4 เท่านั้น ไม่เปิด MATH L5; split ของ F เป็นของแถว Search ใช้ข้ามไม่ได้), กฎ pass และ stop, รายงาน right -> wrong แยก, อัตรา re-check และ loop ประกอบ, token การคิดรายงานพร้อมสาเหตุ ไม่ใช่เกณฑ์ผ่าน; playbook ที่เขียนจากข้อผิดของชุดใด ต้องวัดบนแถวที่ไม่ได้ใช้เขียน; ค่าคงที่ (50-150 token, 1-2 ต่อเทิร์น) เป็นค่าเสนอ ต้องมีที่มาทีละตัว; คณิตศาสตร์พักอยู่ (2026-12-01) | ยังไม่มีบันทึก |

**Path B** (ก่อน decode, slot ชั่วคราวหลัง user turn ล่าสุด; ตั้งแต่ brief อัปเดต 2026-12-02 เป็นทางสำรองสำหรับ engine ที่ไม่มี MIP) และ **baseline แบบ small chunk ที่แข็งแรง** เป็น comparison arm:
อยู่ในหัวข้อ B คือ B3 และ B4 ถ้าตัวใดผ่าน ต้องรายงานผู้พัฒนาก่อนนำไปใช้

**ข้อแก้ต่อ RFC ที่ใช้ในหน้านี้:**

- **`trust_gate` ของ atom ใน RFC คือการตรวจที่มา** (แหล่ง วันที่ ช่วงตัวอักษร) ไม่ใช่ trust gate ของ MIP ข้อเท็จจริงที่ดึงมาเป็น
  หลักฐาน ไม่ใช่ exact check: ไม่อนุญาตให้ software ปิดการคิดหรือเขียนคำตอบ และไม่เรียกว่า verified (คำตัดสินข้อ 8)
- **Gate เป็นของ repo นี้** คือ pass rule และ stop rule (นำอย่างน้อย 2, one-sided sign test p < 0.05 ทั้ง rule และ reader;
  หยุดเมื่อคำตอบถูกกลายเป็นผิดมากกว่าที่แก้ได้) ไม่ใช่ "right→wrong = 0" ของ RFC
- **ค่าคงที่ใน RFC เป็นค่าที่เสนอ** ไม่ใช่ค่าที่วัด: `max_inject_tokens` 256, K <= 3 shard, TTL (1-24 ชั่วโมง, 7-30 วัน), grace
  7 วัน, FPR ของ Bloom filter ราว 1 %, ≤ 1 % และ ≥ 90 % ของ Phase 1, ≥ 60 % ของ Phase 2, 0.5 KB ต่อ atom, 20 ล้าน atom ใน 10 GB,
  vector 256 มิติ INT8, metadata 24 byte ต่อ atom ทุกค่าต้องแช่ไว้ก่อนอ่านข้อมูล และมีที่มาอยู่ข้างค่า (คณิตศาสตร์ สัญกรณ์
  หรือเหตุผลเชิงต้นทุน) ก่อนเข้าโค้ด
- **"Path A ไม่แตะคำตอบที่ถูก" จริงเฉพาะเมื่อตัวสั่งเป็น oracle** เมื่อใช้เครื่องหมายของ SE1 ก็แตะได้ DK2 จึงมีตัวอย่างคำตอบถูก
  ที่ SE1 ทำเครื่องหมาย
- **กติกาเรื่องเสียง:** RFC ส่ง atom กลับ "ในเสียงของโมเดล": ตั้งแต่คำตัดสินข้อ 12 (2026-12-02) นี่คือ arm หลัก การ steer ของ MIP
  ภายใต้กฎเรื่องเสียงเต็มรูป (ไม่มี tag ที่มา ไม่มี model ตัวที่สองเขียนใหม่); reply ของการเปิด call ซึ่งเป็น comparison arm เป็น turn ของ tool และคงเป็นข้อความธรรมดา
- **Embedding** (centroid ของ shard, routing vector, gate ด้วย cosine, semantic fallback ของ Stage 2) ต้องใช้ embedding model
  ที่ RFC ไม่ได้ระบุ: เป็นรายการออกแบบที่เปิดอยู่ (advisor ตัดสิน ข้างล่าง) Phase 0 ไม่ต้องใช้
- **รูปแบบไฟล์ `.dks` ที่เขียนเอง:** ใช้ library ที่มีอยู่แทน (คำตัดสินข้อ 6): parquet ของ dump ตามที่อ่านได้ และ index ของ library BM25
- **การ refresh อัตโนมัติของ V2 ต้องมีแหล่งเว็บสด:** เป็นการตัดสินของผู้พัฒนาเมื่อถึง Phase 2 (เว็บสดอยู่ใน "ยังไม่ทำตอนนี้")
- **เหตุผลเรื่อง KV ของ Path B** ("re-prefill เฉพาะ `reply_N`") ยังไม่ได้แสดงสำหรับ model นี้: แหล่งอ้างอิงของ RFC เองบอกว่า
  Qwen3.5-4B ใช้ linear attention (Gated DeltaNet) ในเกือบทุก layer และมี softmax attention เต็มทุก layer ที่สี่ B3 จึงวัด
  เวลาถึง token แรกและการ re-prefill แทนการสมมติ


**brief อัปเดตของ 2026-12-02** ([UB], [สำเนาตรงตัว](2026-12-02-dks-dkv-update-brief.md); เป็นข้อเสนอที่กฎแก้ไข ไม่ใช่คำตัดสิน):

- **สามชื่อ หนึ่ง stack:** MIP Hub (co-processor ตอน decode: MathBackend, การลังเลของ SE1, anti-loop, trust gate, การ steer ในเสียงของ
  model), DKS (คลังบน SSD ภายใต้ `max_ssd_gb`), DKV (Dynamic KVCache: Dual-Axis Tiered Paging Architecture งานฝั่ง engine ใน repo
  ของตัวเอง อยู่ใต้ "ยังไม่ทำตอนนี้") DKS ยังอยู่ใต้ MIP-Search ไม่ใช่ module
- **DKS มีสอง plane ไม่ปนกัน** Declarative plane คือ DK1-DK2 ตามแผน ตารางของ brief เองก็ตรงกัน: ข้อเท็จจริงเข้ามากลางการคิด
  (Path A) ตั้งแต่คำตัดสินข้อ 12 MIP steer เข้าไป (reply ของ tool เป็น comparison arm) atom แต่ละตัวสกัดแบบ deterministic พร้อม `source_url` และ `char_span`
  (สั่งตัวสร้างของ DK1 วันเดียวกัน) Procedural plane คือ DK3 ยังไม่อยู่ในมือ (ด้านบน)
- **การใส่ในการคิดเป็นทางหลัก:** คือ Path A (DK2) บวก field ที่คัดลอกของ TL5; ตั้งแต่คำตัดสินข้อ 12 (2026-12-02) MIP steer atom เข้าในการคิดเอง
  reply ของ tool เป็น comparison arm
  **Path B เปลี่ยนเป็นทางสำรองสำหรับ engine ที่ไม่มี MIP** ยังเป็น comparison arm B3 พร้อมการวัด time-to-first-token ข้ออ้างเรื่องต้นทุน
  ของ brief (micro-forward 15-40 token "ระดับ ms", "ไม่มี re-prefill เพิ่มข้ามเทิร์น") เป็นสมมติฐานที่ต้องวัด และยังไม่นับ token ของการเรียก
  เอง (ส่วนเปิด query และ wrapper)
- **การแก้ไขที่ยังใช้:** `trust_gate` บน atom คือการตรวจที่มา; การดึงจากเว็บอัตโนมัติยังอยู่ใต้ "ยังไม่ทำตอนนี้"; gate "right->wrong" ของ brief
  คือกฎ pass และ stop ของ repo; ค่าคงที่ของ brief เป็นค่าเสนอ

**ยังไม่ทำตอนนี้** (เงื่อนไขของ RFC เอง: ทำต่อเฉพาะเมื่อผ่าน Phase 0): LSM tree, domain shard, ชั้น TTL, utility eviction และ
Phase 1-3 (อยู่ใน "ยังไม่ทำตอนนี้")

**แหล่งอ้างอิง** (อ่านเมื่อ 2026-12-02 สำหรับหัวข้อนี้; หนึ่งบรรทัดต่อรายการ จากหน้าที่ดึงมาจริง; paper ทั้งสองอ่านเฉพาะหน้า abstract บน arXiv ยังไม่ได้เปิดอ่านเต็มฉบับ):

- arXiv 2607.07388, *TF-Engram: A Train-Free Engram with SSD-Backed Memory for Large Language Models* (Ma, Huang, Jiang, Shao):
  หน่วยความจำเชิงความหมายระดับ phrase ที่สร้างล่วงหน้าจากคลังภายนอก เก็บข้าม GPU, DRAM และ SSD พร้อม prefetch แบบทำนาย; รายงานผล
  บน Qwen3-0.6B RFC อ้างเฉพาะแนวคิดคลังระดับ phrase และลำดับชั้น RAM-SSD
- arXiv 2610.08630, *Towards In-Parameter Memory Augmentation for Large Language Models* (Huang et al.): survey ของหน่วยความจำ
  ที่ใส่ไว้ใน parameter ของ model ตอน inference (adapter และอื่นๆ) แทน in-context learning ใช้เป็นภาพรวมเท่านั้น: หน่วยความจำ
  ใน parameter ต้องมีส่วนที่ train ต่อ model ซึ่งฐานของ MIP ไม่สมมติ ("ทุก model และต่อเข้าง่าย"; LoRA เป็นตัวเลือกของ profile)
- `codespaceDrifter/qwen3.5_interp`, `qwen_architecture.md`, "Qwen3.5-4B architecture — what's different from a vanilla
  transformer": decoder 32 layer, hidden size 2560, เกือบทุก layer เป็น linear attention แบบ Gated DeltaNet, full attention ทุก layer ที่สี่
- APXML, "Qwen3.5-4B Size, VRAM & Hardware Requirements": 4B parameter, context 262K, ประมาณราว 5.36 GB ที่ INT4 สำหรับ context 8K
  และผู้ใช้หนึ่งคน เป็นหน้าของบุคคลที่สาม ไม่ใช่การวัดของ build นี้

จุดของ engine: DK1 ไม่มี (CPU, offline) DK2: แบบเดียวกับ SE3 (tokenizer และ chat template สำหรับรูปแบบ tool และเครื่องหมาย
การคิด, logit ก่อน sampler สำหรับเครื่องหมายของ SE1, bias หรือ force บน token เปิดของ call, การต่อจากข้อความที่ตัด) B3: chat template
(ตำแหน่งที่ user turn สุดท้ายจบ) และการต่อข้อความ; ไม่มี hook ใหม่ ส่วนที่ขึ้นกับ model: รูปแบบ tool และเครื่องหมายการคิด อ่านจาก
template; ตัวคลังไม่ขึ้นกับ model ใด เมื่อไม่มี `tokprob`: ไม่มีเครื่องหมายของ SE1 Path A จึงรันได้แค่แบบ oracle fork หรือ
model เรียก tool เอง; คลังไม่เปลี่ยน

## TL. MIP-Tools / MCP Adapter

กรณี (ร่าง หัวข้อ 2): F1 ไม่เรียกทั้งที่ต้องเรียก, F2 ผลถูกเมินหรือถูกแย้ง, F3 call ผิดรูป, F4 schema bloat ใน prompt,
F5 เรียกทั้งที่ไม่ต้องเรียก (trade-off ของทุกกลไกที่เปิด call)

| # | รายการ | สถานะ | สิ่งที่ต้องทำต่อและ gate | Reach |
|---|---|---|---|---|
| TL1 | Dispatcher ที่ตอบ tool ของแถว (`lookup`, `calc`) ทั้งในการคิดและใน reply และ parser ของ call ของ model เทียบ schema ของ tool (`jsonschema`, คำตัดสินข้อ 6); ตอนนี้ tir4b ปฏิเสธแถวที่มี tool ภายใต้ `--native-tool` | **เสร็จ 2026-12-02** (subagent, Opus; ผมรัน test ซ้ำ 35 OK รวมสองตัวที่ใช้ tokenizer จริง): `tools/igc/tool_dispatch.py` grammar ของ call อ่านจาก chat template (ไม่อิงชื่อ model), parser แบบเข้ม + `jsonschema`, `calc` เป็นเศษส่วนแม่นตรง, `lookup` จาก register ของแถว; tir4b ส่งต่อตามชื่อ tool ที่ `</tool_call>` (python ไปที่ kernel เฉพาะ `--native-tool`) ตอบทั้งในการคิดและใน reply, reply เป็นข้อความธรรมดา; record `tool_calls` (calls, by_tool, by_place, malformed = F3, tool_errors, unclosed, log) แถวที่ไม่มี tool ใช้ทางเดิม ยังเปิด: class ของคำตอบที่คัดลอกผลของ tool (advisor), แถว B1 ยังไม่มี `suite`/`tools`/`register`, preflight ยังไม่มีขั้นของ tools | CPU; unit test กับ fake server; เข้า preflight ของ Q3 oracle ของ `calc` คือ `fractions` ของ Python ไม่ใช่โค้ดที่ถูกทดสอบ | gate ของ TL2 และ TL3 |
| TL2 | The B1 pool at `--scale 2` (480 rows), the split applied, F4 counted by the tokenizer on every rendered system turn | **done 2026-12-02** (master agent) | 480 rows (`results/tools-b1/ids-scale2.json`, the first 240 ids identical, arm and final halves kept): arm half L 74, M 54, C 55, N 57 against the stage-2 target 40 / 30 / 25 / 25 (every family covered; C's arm half 33 of 55 one fixed computation). F4 (`results/tools-b1/f4-tokens.json`, the 4B's tokenizer and template): 389 tokens per row with both tools (the template's fixed tool text 201, `lookup`'s schema 117, `calc`'s 71) | sizes TL3 |
| TL3 | First pass ของ control: probe 10 แถว x 1 seed (หยุดที่ 30 นาที) แล้ว arm half 120 แถว (L 40, M 30, C 25, N 25) x 2 seed แบบมี tool และ C กับ N แบบไม่มี tool (50 แถว x 2); เปิด signal | open; ต้องได้คำตอบรับจากผู้พัฒนา; แถวพร้อม 2026-12-02 (`scripts/pc/tools_b1_tir4b.py`, `results/tools-b1/tl3-ids.json`): pass 120 (L 40, M 30, C 25, N 25; `kqa` 14), probe 10 อยู่ใน pass, ไม่มี tool 50 (C และ N) | รายงานเก้าข้อหลัง probe กำหนดขนาด รายงาน: F1, F2, F3, F5 ตามข้อที่ไม่ซ้ำและ family, F4 ต่อแถว, คะแนนสามตัว, token เทียบ control ที่ไม่มี tool พร้อมสาเหตุ | ยังไม่มีใน record ของ build นี้ |
| TL4 | **เปิด call** (F1): เมื่อ stream แสดงว่า model ต้องการสิ่งที่ tool ในรายการให้ได้และไม่มี call เปิด ให้ bias หรือ force token เปิดของ call อย่างเดียว (`<tool_call>` เป็นหนึ่ง token บน 4B อ่านจาก template); ไม่มีประโยค | blocked โดย TL3 | ขนาดของ bias ยังไม่ได้ derive และต้องเขียนพร้อมเหตุผลก่อนสร้าง; fork test ก่อน bias เทียบ force (m1 [M1]: force ที่รอ gate เปิดได้ 0 จาก 9; bias ยังไม่มี record จากการรันจริง); นับ F5 ทุก call ที่เปิด; pass rule และ stop rule Class: guided by software | F1 จาก TL3 |
| TL5 | **เชื่อผล** (F2; คำตัดสินข้อ 3): ตรงที่ model กล่าวซ้ำปริมาณที่ผลแบบ exact ให้มา ค่าของมันถูก raise (model มีอยู่) หรือ insert แล้ว force (model ไม่มี) บันทึกชนิด; เมื่อผลตรวจแบบ exact ไม่ได้ steer เฉพาะ field ที่คัดลอกมา ไม่อ้างว่าถูก | blocked โดย TL3 | ค่าที่ steer ทุกตัวตรวจซ้ำกับ record; ค่าผิดหนึ่งตัวหยุดกลไก; วัดเฉพาะขนาดของการช่วย re-check hold-down ยังอยู่นอก (มันกดคำ re-check; อย่างมากเป็น comparison arm ที่ติดป้าย) | F2 จาก TL3 |
| TL6 | **Software เติมส่วนตายตัวของ call; model เขียนเฉพาะช่อง** (แบบของ MCP Adapter): wrapper, ชื่อเมื่อเหลือทางเลือกเดียว, key ของ schema ตามลำดับ, ตัวปิด; ค่าที่ schema กำหนดตายตัวถูก force | blocked โดย TL4 | เป็น arm ของตัวเอง: token ที่ decode ต่อ call และ call ที่ถูก เทียบกับ model เขียนทั้ง call; ทำพร้อม SY2 | F3 จาก TL3 |
| TL7 | เอา schema ออกจาก prompt: เหลือชื่อและคำอธิบายสั้น key ไปถึง call ผ่าน TL6 | blocked โดย TL6 | token ของ F4 เทียบ arm ที่มี schema เต็ม ไม่มีคำตอบถูกกลายเป็นผิดเกิน noise | F4 จาก TL2 |
| TL8 | B2, BFCL single-turn: converter จาก call ของ 4B ไปเป็นรูปของ scorer; ขนาดและวิธีให้คะแนนอ่านจากไฟล์ ไม่ใช่จากความจำ | open (CPU) | หลังอ่าน TL3; arm half ตาม salt ของร่าง | การเปรียบเทียบสาธารณะสำหรับ F1, F3, F5 |
| TL9 | ทาง MCP: tool ของ B1 ให้บริการเป็น MCP server ในเครื่องแบบอ่านอย่างเดียว (stdio); การตรวจของ adapter (`check_arguments`, gate อ่านอย่างเดียว, งบประมาณ) ย้ายมาที่นี่เป็นตัวอ้างอิง; ผิวของ adapter เอง (`mcp.<server>.<tool>(...)` ใน block) เป็น arm ของตัวเอง ใน `--box` | open | หลัง TL6; MCP server จริงและ tool ที่เขียนข้อมูลอยู่นอกแผนนี้ | แถวเดียวกันผ่าน MCP |
| TL10 | Native call หลัง `</think>` | deferred (คำตัดสินข้อ 4: เฉพาะเมื่อ call ในการคิดไม่พอ) | อ่านสัดส่วน call ในการคิดเทียบใน reply จาก TL3 ก่อน | TL3 |

จุดของ engine: tokenizer และ chat template, logit ก่อน sampler (bias), sampler chain (force, ban) ส่วนที่ขึ้นกับ model:
token เปิดของ call, grammar ของมัน และเครื่องหมายของผล parse จาก template ไม่เขียนตามชื่อ model เมื่อไม่มี signal เสริม:
เงื่อนไขแบบข้อความของ TL4, TL5 และ TL6 ทำงานบน token stream อย่างเดียว; เงื่อนไขจากการลังเลปิดอยู่

## SY. MIP-Syntax

กรณี (ร่าง หัวข้อ 2): S1 JSON ที่ parse ไม่ผ่าน, S2 JSON ที่ผิด schema, S3 tool call ที่ผิดรูปแบบของตัวเอง, S4 Python ที่ parse
ไม่ผ่าน, S5 block ที่ไม่ถูกปิด (block ที่ค้างเพราะ MIP ปิดการคิดเอง นับเป็นของการปิดนั้น)

| # | รายการ | สถานะ | สิ่งที่ต้องทำต่อและ gate | Reach |
|---|---|---|---|---|
| SY1 | ขั้น 0, census ของ block และ tool call ในคำตอบที่เก็บไว้ | **done** 2026-12-01 [MP]: 277 block ใน 76 คำตอบ (39 ข้อ), tool call 0, Python parse ไม่ผ่าน 2 (1 คำตอบ) | อ่านอีกครั้งบนคำตอบของ TL3 และของ PY3 ตามข้อที่ไม่ซ้ำและ family ทั้งในการคิดและหลังการคิด | 1 คำตอบ; reach มากับ Tools |
| SY2 | ทาง (a), skeleton: ส่วนที่จำกัดของ call เป็น plan ที่ channel มีอยู่แล้ว ช่องปล่อยอิสระ; ต้องการเพียงเพิ่ม token เปิดของ block เข้า trigger เป็น TL6 เมื่อมองจากฝั่ง grammar | blocked โดย TL4 | สร้างครั้งเดียว วัดเป็น arm ของ TL6 | F3 / S3 จาก TL3 |
| SY3 | เลือก grammar engine จากที่มีอยู่ (XGrammar, llguidance, SynCode; แต่ละตัว permissive ตาม metadata ของ GitHub) บันทึกใน `third_party/`; `jsonschema` สำหรับ S2 | อ่านเอกสาร **เสร็จ 2026-12-02** (subagent, Sonnet; ตัวเลขที่ตีพิมพ์ ไม่ได้วัดที่นี่): [SY3](2026-12-02-sy3-grammar-engines.md) คำแนะนำถึง advisor: llguidance (MIT มี wheel win_amd64 abi3 ไม่มี dependency Python) สำหรับ S1-S3 สำรองด้วย XGrammar (Apache-2.0); ไม่มีตัวไหนมี grammar ของ Python ยกเว้น SynCode (ไม่มี wheel Windows ผูก transformers 4.53) ดังนั้น S4 v0 นับด้วย `ast`/`tokenize` ของ Python เอง; advisor เป็นผู้เลือก | เทียบที่: การตรวจ viable prefix ต่อ token ภายในเวลารอ 50 ms ของ channel, ความกว้าง logit 248,320 แถว, mask เก็บใน service หรือใน shim ไม่มีโค้ดก่อน SY1 มีจำนวนที่เกิน noise | ยังไม่มี |
| SY4 | v0, นับอย่างเดียว: reader ทำเครื่องหมาย token แรกที่ block ออกจากภาษาของมัน และไม่ทำอะไร | blocked โดย SY3 | gate ของ simulation: อ่าน prefix ที่ถูกต้องว่าเสีย 0 บนข้อความถูกต้องที่สร้างขึ้น (oracle คือ `json.loads` และ `compile` ของ Python ไม่ใช่โค้ดที่ถูกทดสอบ), `vllm_refused` 0 | จำนวน S1-S5 |
| SY5 | v1, soft (ตัวเลือกของ General Style): ในบรรดา candidate ของ model เอง ตัวที่ทำให้ผิด grammar ถูก ban หนึ่ง step; ถ้าไม่มี candidate ไหนเข้า grammar ไม่ force อะไร plan ของ block จบ นับเป็น declined v2, hard เป็น comparison arm | blocked โดย SY4 และโดยจำนวนความล้มเหลว | ทาง (b) เปลี่ยน protocol และ patch จึงต้อง `gate1_parity` อีกครั้ง; fork test ที่ token แรกที่เสีย แล้วรันจับคู่: ข้อผิดพลาดลดลงตามข้อที่ไม่ซ้ำ ไม่มีคำตอบถูกกลายเป็นผิด ทุก step ที่ ban ตรวจซ้ำด้วย parser อิสระ | จากการนับใหม่ของ SY1 |
| SY6 | Bed: BFCL สำหรับ tool call (กับ TL8), แถว LiveCodeBench สำหรับ Python (parse อย่างเดียวบนเครื่องนี้), JSONSchemaBench เมื่ออ่าน licence แล้ว | deferred จนกว่าการนับใหม่ของ SY1 จะแสดงอัตรา | probe ความยาว แล้ว first pass ของ control ตามหัวข้อ 4 ของร่าง | ยังไม่มี |

Plan ของ block ไม่หน่วงการปิด loop: ที่ token ใดก็ตาม ผลของ loop ชนะ plan ของ block ถูกทิ้งและนับไว้ จนกว่าผู้พัฒนาจะตัดสิน
เป็นอย่างอื่น (คำตัดสินข้อ 4) จะทำเฉพาะกับ block ที่อยู่ในการคิด

## PY. Python mini-sandbox

กรณี (ร่าง หัวข้อ 2): P1 output ที่บอกของโปรแกรมที่ให้มาผิด, P2 ค่าผิดที่เขียนระหว่าง trace ด้วยมือ, P3 โปรแกรมที่เขียนแล้วรันไม่ได้,
P4 โปรแกรมที่รันได้แต่ให้ค่าผิดบนตัวอย่างของโจทย์เอง, P5 การแก้โดยไม่พบสาเหตุ, P6 trace โปรแกรมเดิมซ้ำแล้วซ้ำอีก

| # | รายการ | สถานะ | สิ่งที่ต้องทำต่อและ gate | Reach |
|---|---|---|---|---|
| PY1 | รันโปรแกรมของชุดเองใน `--box` เป็น oracle (คำตัดสินข้อ 7): output ของ CPython ต่อแถว ตรวจกับ gold ของชุด และจำนวน step ที่รันต่อแถวเป็นความยาก | **เสร็จ 2026-12-02** (subagent, Opus; ผมรัน test เอง 17 OK): `scripts/pc/py1_oracle.py` รันใน AppContainer box ทีละแถว; ครึ่ง arm ของ CRUXEval-O 403 จาก 403 ตรง gold, ปฏิเสธ 0, ต่าง 0 (pilot 20 จาก 20); step: median 5, p90 24, max 625; ตรวจปฏิเสธแบบ static (`ast` + `symtable`) `results/modules-1201/py1-oracle.json` | 20 ข้อของ pilot ก่อน แล้ว arm half; ปฏิเสธทุกโปรแกรมที่อ่านนาฬิกา ความสุ่ม environment ไฟล์ เครือข่าย หรือ stdin ที่ไม่ได้ระบุ ทดสอบบนกรณีที่สร้างขึ้น Gate: ค่าที่ต่างจาก gold 0 หรืออ่านทุกตัว | gate ของ replay ของ PY4 |
| PY2 | **Bed ที่เลือกให้ตรงจุด** CRUXEval-O เหลือที่ว่างน้อย (pilot: 2 จาก 20 ข้อไม่มีคำตอบถูกทั้งสอง seed, 4 ข้อมีคำตอบ stuck [R]) | **partly 2026-12-02** (subagent, Opus; tests 9 OK): bed 160 ข้อ x 2 seed (`results/modules-1201/py2-bed.json`, แถวอยู่นอก repo): CRUXEval ครึ่ง arm 40 แถวที่ step มากสุดนอก pilot + โปรแกรมที่ generate 120 แถว (seed 20261202, 5 กลุ่ม x nesting 1-3 x 3 ขนาด, split ด้วย hash ตั้งก่อน generate, gold จาก CPython ใน box); ขนาดจากกฎ T12 และอัตรา pilot (154 ปัดเป็น 160; reach เป็นสมมติฐาน) การแบ่ง 40/120 ตั้งหลังเห็นจำนวน step ของ PY1 (เห็นแค่ id และจำนวน) ยังเปิด: pilot ของ control บนแถว generate ที่เหลือ 114 แถว (math T17) ก่อน PY3 และ LiveCodeBench (licence ยังไม่ได้อ่าน ข้อมูลไม่อยู่ในเครื่อง) | จากจำนวน step ของ PY1 เลือกแถวใน arm half ที่รัน step มากที่สุด; แถว LiveCodeBench execution (อ่านชนิด licence ก่อน); โปรแกรมที่สร้างจาก grammar (loop, list, dict, string, เลขจำนวนเต็ม) ความยากบอกด้วย step และความลึก oracle คือ CPython ใน box แบ่งตามโจทย์ ตั้งก่อนอ่าน; แถวที่อ่านแล้วเป็นแถว development | ขนาดตามกติกา power ของ math T12 จากอัตราของ pilot |
| PY3 | First pass ของ control บน bed ของ PY2 พร้อม API reader | blocked โดย PY2; ต้องได้คำตอบรับจากผู้พัฒนา | รายงานเก้าข้อ; นับ P1 และ P6 ตามข้อที่ไม่ซ้ำ; ตำแหน่งบรรทัด trace ผิดแรก (P2) อ่านด้วยมือบนตัวอย่างจนกว่าจะมี PY5 | reach ของ PY4-PY8 |
| PY4 | **โปรแกรมของโจทย์เป็น fixed computation ของ software** สาม arm: (a) ตรวจ output ที่ model บอก candidate ที่ verified ปิดการคิด; (b) steer ค่าตรงที่ model เขียน output; (c) ตอบทันที (class: written by software) ทุกข้อของ bed แบบนี้เป็น fixed computation เดียว จึงวัด software ตอบ และรายงานเป็นอย่างนั้น | blocked โดย PY1 และ PY3 | ค่าผิด 0 บน replay; fork test ที่ act; รันจับคู่ pass rule และ stop rule ต่อ class | P1 จาก PY3; pilot: 6 จาก 40 คำตอบ 4 ข้อ [R] |
| PY5 | ตรวจคำกล่าวของ trace: บรรทัดที่บอกค่าของตัวแปร ณ จุดหนึ่งของโปรแกรม อ่านเป็น (ตัวแปร, จุด) รันโปรแกรมด้วย tracer ถึงจุดนั้น; เมื่อไม่ตรงแบบ exact ให้ step back แล้ว steer ค่าของโปรแกรม; จุดที่กำกวมให้ปฏิเสธ | open (หลัง PY3) | precision ของ reader บนตัวอย่างอ่านแบบแบ่งชั้น ลองบนถ้อยคำที่ไม่ได้ใช้เขียน; ยิงบนคำตอบถูก 0 หรืออ่านทุกตัว | P2 จาก PY3 |
| PY6 | รัน block ของ model เอง โดย Sandbox เพียงมีให้ใช้ (math G9: `--sandbox-available tool`, `fence`); และ fence ที่เปิดอย่างเดียว (math G11: `--sandbox-open bias`, `force`) | open; มี record รันจริงหนึ่งครั้ง บนเครื่องอื่น [M1] | บนคำถามโค้ด: 4B เปิด block เองโดยไม่ถูกบังคับบ่อยแค่ไหน; stop rule ของ G9 (mode ที่เปิด block ไม่เกิน 2 จาก 20 คำตอบไม่ไปต่อ); อ่านความแพ้ของ m1 ก่อน (block ที่ model เปิดอาจจบเป็น loop ของโปรแกรม) | P1, P3, P4 จาก PY3 |
| PY7 | รันร่างของ model บนตัวอย่างของโจทย์เอง; เมื่อตัวอย่างไม่ผ่าน step back แล้วบอกว่าทางนั้นผิด พร้อม input ที่ไม่ผ่านและค่าทั้งสอง; เมื่อผ่านหมด ไม่ปิดอะไร | open (หลัง PY3); HumanEval+ และ HumanEvalFix ให้คะแนนด้วย test ใน `--box` | สาม arm: เงียบ, ข้อเท็จจริง, ข้อเท็จจริงพร้อมประโยค (ประโยคเป็น comparison arm); act บนร่างที่ผ่าน hidden test 0 | P4, P5 |
| PY8 | Block ที่ parse ไม่ผ่าน ด้วย `ast.parse` (ไม่รันอะไร) | open; ซ้อนกับ SY5 | วัดแยกจาก SY5 ก่อนเก็บตัวใดตัวหนึ่ง | S4 / P3: ไม่ผ่าน 2 ใน 1 คำตอบที่เก็บไว้ [MP] |
| PY9 | P6, loop ของการ trace ซ้ำ: ยังไม่มีกลไกใหม่; อ่านชนิดของ anti-loop บนคำตอบเหล่านี้ด้วยชุดบันทึกอย่างเดียว | open | เพิ่มชนิดเฉพาะโค้ดเมื่อ census แสดงเท่านั้น (stuck 5 คำตอบใน 4 ข้อของ pilot [R]) | 4 ข้อ [R] |

ข้อความที่มี hint ของ sandbox รุ่นเก่า (`Need a short Python program here.`, บรรทัด why, gate, falsify และ verify) อยู่นอก;
การปิดหลัง print ไม่ใช้กับ coding ที่อนุญาต: fence อย่างเดียว, บรรทัดที่บอกเพียงว่ามี tool และเรียกอย่างไร,
คำตอบธรรมดาของตัวรัน

## B. Baseline จากงานภายนอก (comparison arm เท่านั้น, คำตัดสินข้อ 9)

| # | รายการ | สถานะ | สิ่งที่ต้องทำต่อและ gate | Reach |
|---|---|---|---|---|
| B1 | Loop แบบ Python tool-integrated reasoning บน model ที่ไม่ได้ train (protocol แบบ untrained ของ SimpleTIR; prompt ของมันเป็น hint จึงเป็น arm ประโยคจากภายนอกที่ติดป้าย) คู่กับ PY6 | open; spec อยู่ใน[ร่าง baseline](2026-12-01-baselines-draft.md) หัวข้อ 3 | หลัง PY3; โค้ดของ model ใน `--box` | การเปรียบเทียบภายนอกสำหรับ PY |
| B2 | การดึงข้อมูลภายในการให้เหตุผล (แบบ Search-o1) คู่กับ SE6; การปรับความเชื่อใน tool (แบบ ATTC) คู่กับ TL5; grammar ทั้ง output และ lazy grammar ของ llama.cpp คู่กับ SY5 | open; ยังไม่ได้เปิดอ่าน paper เหล่านี้เต็มฉบับ | กติกาแต่ละตัวเขียนจาก paper ที่เปิดอ่านจริง ค่าคงที่พร้อมที่มา และ preflight ก่อนการรันใด | การเปรียบเทียบภายนอกสำหรับ SE, TL, SY |
| B3 | **Path B ของ DKS** [RFC]: ใส่ atom จาก DK1 ก่อน decode ใน slot ชั่วคราวหลัง user turn ล่าสุด ไม่เกิน `max_inject_tokens` (เสนอ 256 ต้องระบุที่มา) แล้วลบหลังจบ turn; การค้นด้วย key ใน Stage 1 ของ RFC พร้อม gate แบบ fail-closed ข้อความที่ MIP ใส่เข้า prompt เองโดยไม่มีใครเรียกไม่ใช่คำตอบของ tool (คำตัดสินข้อ 11) จึงเป็น **comparison arm ที่ติดป้าย** | blocked โดย DK1 | จับคู่กับ control บนการ์ด แถว และ seed เดียวกัน; pass rule และ stop rule; นับถูกเป็นผิดและผิดเป็นถูกแยกกัน; วัดเวลาถึง token แรกและการ re-prefill (แหล่งอ้างอิงของ RFC เองบอกว่าเกือบทุก layer ของ 4B เป็น linear attention จึงไม่สมมติเหตุผลเรื่อง KV ของ RFC) และ context token ต่อ turn **ถ้าผ่าน ต้องรายงานผู้พัฒนาก่อนนำไปใช้** | คำตอบผิดที่จบเองซึ่ง threshold ที่แช่ไว้ของ SE1 ไม่ทำเครื่องหมาย [DK]: PopQA จาก 6 ข้อ (7 คำตอบ): **3-4** ตาม feature, **3** ข้อที่ไม่มี feature ใดในสี่ตัวทำเครื่องหมาย (3 คำตอบ); SimpleQA จาก 19 ข้อ (21 คำตอบ): **11-17** ตาม feature, **11** ที่ไม่มีตัวใดทำเครื่องหมาย (12 คำตอบ); ไม่รวมกัน วิธี (ไม่ได้ลงทะเบียนล่วงหน้า เป็นการอ่านย้อนหลังเมื่อรู้ผลแล้ว; ตัวสั่งจริงจะอยู่ที่ชื่อแรก): อ่านเครื่องหมายที่ตำแหน่งแรกที่ค่าที่ commit ปรากฏในการคิด (หาตำแหน่งได้เพราะรู้ผลแล้ว); 5 คำตอบที่หาตำแหน่งไม่ได้ (PopQA 2, SimpleQA 3) นับเป็นไม่ถูกทำเครื่องหมาย; SimpleQA ใช้ threshold ของ PopQA ย้อนหลัง (ไม่มีคำตอบถูกให้ tune); ข้อหนึ่งนับเมื่อมีคำตอบผิดที่จบเองของข้อนั้นอย่างน้อยหนึ่งคำตอบไม่ถูกทำเครื่องหมาย; เป็นของ control เท่านั้น SE2 จะเปลี่ยนตัวเลขนี้ |
| B4 | **Baseline แบบ small chunk ที่แข็งแรง** [RFC]: ประโยค extractive ชุดเดียวกับ DK1 ใส่เป็น small chunk แบบมาตรฐาน เพื่อไม่ให้ผลที่ได้มาจากความสั้นของข้อความ | blocked โดย DK1 | คู่กับ B3 และ DK2 การจับคู่และกติกาเดียวกัน; ถ้าผ่านต้องรายงานผู้พัฒนาก่อนนำไปใช้ | เหมือน B3 และ DK2 |

DEER และ NoWait (ออกเร็ว, คำ re-check) เทียบกับ anti-loop และยังอยู่ใน backlog ของแผนคณิตศาสตร์

## ยังไม่ทำตอนนี้ พร้อมเหตุผล

- **Sandbox ทั้งโปรเจกต์หลายภาษา** (เป้าสุดท้ายของผู้พัฒนาสำหรับ MIP-Sandbox): phase ถัดไป หลังวัด phase นี้แล้ว
  ([ร่าง mini-sandbox](2026-12-01-python-minisandbox-plan.md) หัวข้อ 7)
- **Colab:** การยืนยันรองาน NVFP4 (คำตัดสินข้อ 10); ทุกขั้นในหน้านี้ที่ไม่ต้องใช้เงื่อนไขเฉพาะ VM รันบน PC layer ก่อน
- **Model อื่น** (รูปที่สองของการเดาว่ากันว่าพบบ่อยในตระกูลอื่น): หลัง MIP ครบทั้งขอบเขต; ระหว่างนี้ detector สร้างจาก
  ความน่าจะเป็นของ token และ reader ที่เกี่ยวข้องลองบนข้อความที่ไม่ใช่ของ 4B
- **เว็บสดเป็นแหล่งข้อมูล, tool ที่เขียนข้อมูล, MCP server จริง, tau-bench และ ToolBench:** หลังผลแบบ local อ่านอย่างเดียว
- **กลไกที่สร้างใน engine:** ยังเป็นขั้นวิจัย; ผลทุกตัวในหน้านี้มาจาก `tir4b` ซึ่งเป็นตัวอ้างอิงนอก engine
- **DKS หลัง Phase 0** [RFC]: LSM tree ที่มีเพดานพื้นที่ (ตาราง delta ใน RAM พร้อม MVCC, ชั้นข้อมูลอายุสั้น, shard ที่รวมแล้ว),
  domain shard ที่แยกและรวมเอง (Bloom filter, trie, routing vector), ชั้น TTL V0 / V1 / V2 และการ refresh ผ่าน Search,
  utility eviction (tokprob delta, counterfactual drop probe, grace period, retention score) และ Phase 1-3 เหตุผลของ RFC เอง:
  ทำต่อเฉพาะเมื่อผ่าน Phase 0

- **Dynamic KVCache (DKV): Dual-Axis Tiered Paging Architecture (RFC v2.2 ของผู้พัฒนา) 2026-12-02 แยกเป็น repo ของตัวเองแล้ว (`D:\Github\mip-research\Dynamic KVCache`, GitHub `xenodeve/dynamic-kvcache` แบบ private; ผู้พัฒนาตัดสินวันเดียวกัน): ไม่ใช่ module ของ MIP เป็นงานวิจัยฝั่ง engine แยกต่างหาก** (advisor ตัดสิน และขอบเขตใน RFC เองก็เขียนไว้แบบนี้) มันเปลี่ยน attention kernel และหน่วยความจำ KV ไม่ได้ผ่าน token channel; ให้คะแนนหน้าด้วย `Q` และอาจ prefetch จาก hidden state ของชั้นก่อนหน้า ซึ่งเป็นเรื่องภายใน engine และ MIP ไม่อ่าน (กฎ 4c); เป็นแบบ lossy ตามที่ RFC บอกเอง ผล MIP บนมันจึงเป็น build label ใหม่ ไม่รวมกับผลอื่น ต้องวัด threshold ของ SE1 ใหม่ และไม่อยู่ใน config ที่ล็อกของ PC layer ยังไม่มีงานในมือที่มันช่วยได้: RFC บอกว่าคำตอบสั้นกว่า 8K token อยู่ใน sink + recent ทั้งหมด (ค่ากลางของ F 4,096 token) ประโยชน์หลักอยู่ที่ model 14B-32B ซึ่งมาหลังครบ scope ของ MIP ต้องตรวจก่อนอ้าง: PC layer ใช้ `-kvu` (KV pool เดียวสำหรับทุก slot, `docs/benchmarks.md`) "np 13 = 73 GB" อาจไม่ตรงกับการรันของเรา และ "21.5 KB/token ที่วัดได้" ยังไม่มี record ที่นี่ สิ่งที่ MIP ต้องการจากมันเมื่อสร้าง: ย้อน KV กลับไปตำแหน่งก่อนหน้าได้ (step back, fork; RFC ยังไม่มี), gate parity เทียบ KV เต็มหรือติด label เป็นสภาพแวดล้อมใหม่, กฎผ่านและหยุดของ repo (ไม่ใช่ `right->wrong = 0`) และที่มาของค่าคงที่ (P = 64, 75/25, <= 8 หน้า, >= 85 %, delta-PPL 0.05)

## รอผู้พัฒนา

1. **ตอบแล้ว 2026-12-02: ดาวน์โหลด dump ได้** (ผู้พัฒนา: "ทำการ download wikipedia data ได้เลย ผมเคลียร์พื้นที่ให้แล้ว"; C: ว่าง 95 GB) ดาวน์โหลดไปที่ `C:/Users/xenod/mip-work/wiki/dump` (นอก repo) เก็บ dump ทั้งหมดไว้ แล้ว build ของ DK1 ต่อ เดิม: **`max_ssd_gb`** (DK1 = SE4; ถามแล้ว): พื้นที่ดิสก์ที่คลังใช้ได้ แหล่งข้อมูลคือ Wikipedia dump แบบข้อความล้วนที่แช่แข็งตาม RFC **(ปรับ 2026-12-02** จากค่าประมาณของ DK1: 20 GB ไม่พอ ราว 25 GB บน D: ถ้าดึง build และลบ dump ทีละ shard หรือราว 43 GB ถ้าเก็บ dump ทั้งหมดไว้)
   [RFC] บน Hugging Face คือ dump วันที่ 2023-11-01 (config `20231101.en`; บรรทัดนี้เดิมบอกวันที่บน card ว่ามกราคม 2024): parquet
   41 ไฟล์ 11.6 GB [HF] ยังไม่รวมตาราง atom และ index พื้นที่ว่างเมื่อ 2026-12-02: D: ราว 32 GB, C: ราว 36 GB ใช้ได้กับ PopQA,
   SimpleQA และ TriviaQA; FreshQA ต้องใช้ dump ปัจจุบัน (SE8) ข้อนี้ติด DK1 จึงติด SE5, DK2, B3, B4 และ SE6 ด้วย
2. **ตัดสินแล้ว 2026-12-02: step back** เปิดการค้นตรงไหนใน Search (SE3): ผู้พัฒนา "ถอยไปน่าจะดีกว่าเพราะถ้าต่อจากการเดาจะมีโอกาส loop
   และ decode ส่วนนั้นมัน dirty ไปแล้ว" MIP จึงถอยไปก่อนชื่อที่เดาแล้วเปิดการค้นตรงนั้น เป็นคำตัดสินใหม่ข้างกติกา step back เดิม (ที่ต้องมี exact check):
   ในกรณีนี้สัญญาณการเดาของ detector อนุญาตให้ถอยได้ แต่ไม่อนุญาตให้ปิดการคิดหรือเขียนคำตอบ นับทุกครั้งที่ถอย และรายงานสัดส่วนที่ชื่อที่ถอยออกนั้น
   ถูกอยู่แล้ว (ตรงเฉลย) เป็นต้นทุนของการกระทำ
3. **คำตอบรับก่อนการรัน GPU แต่ละครั้ง** (รายการ 3 ถึง 5 ของ "งานถัดไป") บนรายงานเก้าข้อของมัน
4. **ตัดสินแล้ว 2026-12-02: Procedural plane (DK3)** ผู้พัฒนาตอบเรื่อง playbook เป็น hint หรือไม่: "ใช้ MIP ปกติในการแทรกแซง token stream เหมือนปกติไง" ดังนั้น playbook เข้ามาเป็นการแทรกแซง token stream ของ MIP เอง: steer ที่ต้นการคิดในเสียงของ model (บุรุษที่หนึ่ง ข้อความธรรมดา ตามกฎเรื่องเสียง) ไม่ใช่ system line โน้ต หรือประโยคจากภายนอก; ข้อความในเสียงคนนอกยังเป็น hint DK3 เป็นกลไกภายใต้ gate ปกติ: arm ของตัวเองเทียบ control รายงาน right -> wrong แยก นับทุก playbook ที่ steer; ยังไม่อยู่ในมือจนกว่าจะมีชุดทดสอบและตัวเลข reach (คณิตศาสตร์พักอยู่)

**เปิดอยู่ เป็นการตัดสินของ advisor** (การตัดสินเชิงวิจัย; ไม่ใช่คำถามถึงผู้พัฒนา): class ของคำตอบที่ค่ามาจาก passage ที่ดึงมา
(เสนอ: guided by software ป้ายย่อย "retrieved"); กติกาหาตำแหน่งของ SE1 (a); grammar engine (SY3) และการเปลี่ยน patch
ของทาง (b) คุ้มกับ parity gate รอบที่สองหรือไม่; re-check hold-down เป็น comparison arm หรือไม่ใช้; การตรวจของ adapter
ย้ายมาที่นี่ หรือ cherry-pick สาม commit จาก Strata-xeno; ลำดับของ TL4-TL7 หลัง TL3; embedding model สำหรับส่วนที่ใช้
embedding ของ DK (centroid ของ shard, routing vector, gate ด้วย cosine) ซึ่ง RFC ไม่ได้ระบุ (Phase 0 ไม่ต้องใช้)
