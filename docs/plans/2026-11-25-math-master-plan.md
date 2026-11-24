# MIP Math: the master plan

Set 2026-11-25 by the developer: "agents forget what comes next, as with the pipeline that is not finished to its plan". This page is
the one list of the open work on the mathematics side. The other plans stay where they are and are linked from here; this page says
what is open in each, in what order, and what the next action is.

**ภาษาไทย:** หน้านี้คือรายการเดียวของงานที่ยังเปิดอยู่ฝั่งคณิตศาสตร์ รวมจากแผนย่อยทุกฉบับ พร้อมลำดับและสิ่งที่ต้องทำต่อ
ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([แผนแม่บท ภาษาไทย](#แผนแม่บท-mip-math-ภาษาไทย)).

## How an agent uses this page

1. **Read it at the start of every session on this repository,** before choosing what to do. Start from "Next up".
2. **Update it in the same turn** as the work: a status, a measured number with its build label, a new item. A result that is only
   in the chat is not known to the next agent.
3. **No item leaves silently.** An item ends as *done* (with the result and where it is recorded) or *cancelled* (with the measured
   or stated reason). A plan that is partly built is listed with what is not built.
4. **A new idea gets an item here before it gets code,** with its statement in mathematics (no module name, set wording or row id),
   its gate, and its sub-plan if it needs one.
5. The rules are `AGENTS.md`; the current state of every mechanism is the catalog (`docs/INDEX.md`); this page is the order of work.

Status words: **done**, **partly** (what is missing is named), **open** (not started), **running**, **blocked** (by what),
**decide** (the developer's decision), **deferred** (with the reason), **cancelled** (with the reason).

## The anchor: mathematics, not a test set or a model

- The unit of design is a mathematical object, an operation on it and a notation for it. Reach is reported as
  object x operation x notation, per family, never as a set's module.
- A mechanism is tested on cases generated from the notation's grammar, with the MathBackend as the oracle; a test set finds bugs
  and gaps, a frozen set measures once (`AGENTS.md`, "The General Style first").
- A verdict "false" means false under every reading of the `=`; anything else is "unknown" and is left alone.
- Decisions of 2026-11-25 (in `AGENTS.md`): a false step in the thinking is stepped back and steered, where the check is exact; a
  repeating decimal's notation is a value software computes.

## Where the work stands (2026-11-25)

| What | State | Build · engine · machine |
|---|---|---|
| General Style + closers against control, frozen9, 240 pairs | 218 vs 161 by the rule, 216 vs 161 by the API reader, p = 1e-13; control alone right 5 | 4B NVFP4 W4A8 · llama.cpp · PC layer |
| Token channel against text puts | gates 1-3 pass; no gain beyond noise (21 vs 19 of 32, p = 0.39) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| Round 10 short run (development rows) | rule 29 / 34 / 36 of 38 (A / B / CH); 5,789 steered values, 0 wrong | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| frozen10, 48 rows x 2 seeds, arm CH; `--verified-close` by fork at the answer close | **running**; first try lost at 91 of 240 (the session was ended idle) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 |
| Best config against plain on bf16 | not run (compute units) | 4B bf16 · vLLM · A100 |

## Next up, in order

An agent with no other instruction takes the first item that is not blocked.

1. **T1** finish and read frozen10 (`--verified-close`), report, docs and issue #25 in both languages.
2. **D8** the closed equation with one number the arithmetic fixes (division algorithm, factor pair, factorization), then **D2** on it. D1's reading is done: a bare "false" is not enough to act on.
   **C6** beside it: the evaluator's scientific-number misread, replayed before it is changed.
3. **L5** the factor search: simulate the gcd fact and the algorithm tracker on the questions that search for a factor.
4. **S2** move the checker into the channel service at the line-end trigger; **D2** step back and steer on it (simulation, then a
   fork test at the act).
5. **S1** probabilities with every ask (patch the shim), then **S3** steer only when needed.
6. **I2** the repeating decimal; **I1** the class of equal forms and the form the question asks for.
7. **L4** the doubt about how the question reads (statement, simulation, fork), before the next frozen set is drawn.
8. **C1** measure the reach of the 369 operations no text reaches, on the wrong answers of MATH-500.
9. **G1** the verifier MIP writes itself (roots put back, identity at random points, small cases).
10. **T3** the next frozen set, once at least one of 4 to 7 passes its fork test.

## S. The token stream (the channel)

Sub-plans: [design](2026-11-12-mip-token-channel-design.md), [build plan](2026-11-12-mip-token-channel-plan.md),
[acceptance](2026-11-12-mip-token-channel-prd.md). Code: `tools/igc/mip_channel.py`, `tools/igc/mip_planner.py`,
`third_party/llama.cpp/mip-channel.patch`.

What is true of the channel as built: the shim sees every logit but hands MIP only token ids, and asks MIP only at a trigger token
(`=`, `\approx`, a line end, `\equiv`); a plan can force or ban tokens (a logit set to minus infinity), nothing softer; the loop
detectors still read text by chunk in the driver; a cut ends the request (no rollback of a slot).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| S0 | Phases 0-1: shim, link, service, driver, values through it | done | gates 1-3 passed (design, "Phase 1 results") |
| S1 | Probabilities with every ask: the top tokens and their probabilities at the trigger | open (2026-11-25) | patch the shim (it holds `cur_p`); gate 1 again (MIP off = stock); record them on the event |
| S2 | Detectors inside the service, per token or per line, not per chunk in the driver: the relation checker at a line end first, then the cycle detectors on token ids | open (2026-11-25) | replay parity with the driver's detectors on stored traces, 0 differences |
| S3 | Steer only when needed: no plan where the right value's first token is already the model's first choice | open, needs S1 | rank probe gave 92.3 % of 300 puts at rank 1 (design, phase 0); count touches needed / not needed |
| S4 | A soft bias beside force and ban; the plan's first experiment, force against `--logit-value` +8 at the same positions | open (design, "Not yet run") | one variable, the same rows and seeds |
| S5 | A server hook to roll a slot back, so a step back needs no new request | open (design, "A cut cannot be done by a sampler") | measure the pause saved; today 218-277 ms a stop |
| S6 | The algorithm tracker: a plan with state that holds the whole trace of a known algorithm (long division, Euclid, trial division) and steers its numbers | open (2026-11-25) | see L5; built from the algorithm's definition |
| S7 | Phase 2 left: D14 (a name as an operand), D16 (`--check-hand` false flags) | open | D16 is replaced by D1 below |
| S8 | Phase 3 left: P13 has no rule, L7 / P12 (a close too early), I8, I17 | open | see L6, L7 |
| S9 | Phase 4 left: the module interface for sub-models, the rule when two modules want the same step (a value being steered when the anti-loop closes) | open | the conflict rule first: it is needed by S2 |
| S10 | Ports: vLLM (a logits processor), Strata-xeno | deferred | after the methods stop changing (`AGENTS.md`, "The aim") |
| S11 | The plan page's checkboxes and the design's header still say nothing is built | open | fix with the next docs commit |

## D. Detection

Sub-plans: [detection coverage](2026-11-10-detection-coverage-plan.md), catalog [detect](../detect.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| D1 | The strict relation checker: every `A = B` the model writes, read only where the notation closes it, verdict true / false / unknown | partly (measured 2026-11-25) | On 144 development answers (4B NVFP4 W4A8 · llama.cpp+MIP): 16,311 of 42,867 lines with `=` read; "false" 3,268 at first, 939 after the readings a cut or rounded decimal, a running total, an integer quotient, a rounded operand, a line working mod m and a row of a column sum. Of the 939: 870 are `N = p x q + r` (all with the true remainder nonzero and the model's nonzero: the conclusion stands; 763 have the quotient right). The other 69 (52 distinct, each read in context): about 31 are asked or rejected by the model itself (`? No`, `Maybe`, `If it was`), 5 work mod m with the modulus named on another line, 7 are decimals trailing off with wrong digits, 1 is a digit sum written with `=`, 1 is the evaluator's own misread (C6), and the rest are slips stated as fact, 2 of them on an answer that finished wrong (`604023 = 21 x 86289`, `230104 = 16 x 28763`). What it shows: whether a line is asserted or only tried is the model's reasoning, not notation, so a bare "false" is not enough to act on. Next: the verdict needs "asserted" (no `?`, no hypothesis word on the line), and the act is limited to D8. The old `--check-hand` reader flagged 37 of these lines |
| D2 | Step back and steer on a false line (the developer, 2026-11-25) | open, needs D8 | only on the forms D8 defines; simulation: how many acts, any on a line the model only tried; then a fork test at the act |
| D3 | The table of the model's own bindings (`x = 3`), used to check a later line, never to put a value | open | substitution to put was measured out of sample (207 differ) and is not built; the check must stay exact |
| D4 | The coverage queue: the split of the 621 unput points, the union matrix, one detector per PC run (question reader first) | open (coverage plan, section 6) | CPU items first |
| D5 | Every detector reports its counts inside its own condition in every run (the status table) | open (coverage plan, section 4) | a field in the run report |
| D6 | `UnifiedDetector` wired into the runner | open | measured nowhere yet |
| D7 | The drafter's draft, the MoE router, the hidden-state probes as signals | deferred | need an engine that exposes them; the router comes with Qwen3.6-35B-A3B |
| D8 | A closed equation with one number the arithmetic fixes: the division algorithm (`N = d x q + r`, `0 <= r < d`), a factor pair, a full factorization. A false line of these forms has one right completion | partly: reader built (`tools/igc/closed_equation.py`, 2026-11-25), not wired | Generated cases (`tools/igc/reader_cases.py`): 0 failures in 3 seeds x 1,000 rounds. **Policy (the developer's go-ahead, 2026-11-25):** (1) a trial division is read as asserted when its word agrees with the remainder written (`No` beside a nonzero remainder, `Yes` beside zero; on 144 stored answers `No` followed a nonzero remainder 766 of 767 times, `Yes` a zero one 7 of 7, and after `No` the model never tried the same divisor again); (2) every false line is counted, and acted on only where the slip changes what follows (`changes_conclusion`): a remainder wrong across zero, a factor pair, a factorization. On the 144 answers (4B NVFP4 W4A8 · llama.cpp+MIP): 829 false lines, 827 counted only (division, the remainder nonzero both ways), **2 acts**, both values right (`2160 = 2^5 x 3^3 x 5` -> `2^4`; `230104 = 16 x 28763` -> `8`, on an answer that finished wrong). Next: wire at the line-end hook (S2), then D2 |

## I. Putting and steering values

Catalog: [inject](../inject.md). Round 9's fixes: [round 9 fixes](2026-11-10-round9-fixes.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| I1 | The class of equal forms (fraction, mixed number, decimal, surd): steer the tokens that spell any true form; read the form the question asks for from the question | open (2026-11-25) | the loop kind "form choice" has no handling since `--exact-answer` was withdrawn |
| I2 | The repeating decimal: the repetend and its period steered in the thinking (the developer, 2026-11-25) | open | the loop it answers is a long division written digit by digit in the final answer (86 of 92 forked answers cut there) |
| I3 | An approximation as an interval: every rounding inside it is true | open | extends `--approx-put` |
| I4 | A live paired run of the answer-close cue (ends before `{`) | open ([missed work](2026-11-08-missed-work-plan.md), pick-up 3) | probe only so far: 41 -> 100 of 112 |
| I5 | The inject page has no section for `--question-quote`, `--answer-rewind`, `--letter-count`, `--approx-put`, `--verified-close` | open | docs |

## L. Loops

Sub-plans: [decide layer](2026-11-10-decide-layer-design.md), [settle adoption](2026-11-10-settle-adoption-plan.md),
catalog [antiloop](../antiloop.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| L1 | The decide layer's gate: step 2 (put-form agreement in and out of sample), 3 (a paired PC run), 4 (a frozen set) | open (decide layer, section 4) | the classifier agrees with hand labels on 55 of 69 |
| L2 | Progress as new facts: each line in canonical form, a loop is a stretch that adds no new relation | open (2026-11-25) | compare with the shape and cover caps on stored loops; needs C2 |
| L3 | Close the thinking when the value the question asks for is written by the model and verified; the model writes the answer | open (2026-11-25) | the form of `--verified-close` that stays in the thinking |
| L4 | The doubt about how the question reads, with the exact value already written | open (channel design, "Before a frozen run") | from the case's statement; 23 of 69 closes in round 9 were this kind |
| L5 | The factor search | open | 827 false trial divisions in the records change no conclusion: the search is the cost, not the slips, so they are not stepped back on (D8). The tracker is built (`tools/igc/algorithm_track.py`: Euclid, trial division, long division; it offers the gcd or the smallest factor in `factor_fact.py`'s form). Next: a fork test at the start of a trial-division run, the gcd fact steered against nothing; `--loop-value` was adopted on 0 of 2 division rows, so this is a hypothesis |
| L6 | P13: loops of 60-70k tokens with the right closing value | partly | measured: 70 % of a long answer's tokens come after a line's third writing; no rule yet (`scripts/pc/p13_tokens.py`) |
| L7 | A close too early, an unfinished step boxed (L7, P12) | open | no signal yet that a boxed value is a step |
| L8 | The cover cap's own live run; a longer V7 span for long derivations | open | replay only so far (0 of 1,078 right touched) |
| L9 | A settle or confirm line | cancelled | a line of text is a hint (channel design); alone it ended 7 of 49 loops |
| L10 | Waiting for the loop to come back before closing; ThinkBrake | cancelled | 16 of 49; never fired in 47 loops |

## M. Coverage of mathematics

The developer's aim (2026-11-25): cover every form of mathematics. Sub-plan: `2026-11-25-math-coverage-plan.md` (being written: a
taxonomy from mathematics, the coverage matrix object x operation x notation, a census on real text, the mechanism for each uncovered
class, the order of work).

What is true today: MIP computes only where the text before an `=` is a closed number expression. A free symbol, a word, pi outside an
angle, a root of a root and a function the text defined are refused; of the backend's 387 operations the model's text reaches 18
(number theory and counting by name, one determinant).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| M1 | The coverage plan: taxonomy, matrix (every "covered" cell run, not copied), census, mechanisms, order | running (2026-11-25) | then its order of work becomes items here |
| M2 | Algebra with free symbols: the identity check (true / false / unknown), the table of the model's own bindings used only to check (D3), the exact solutions of an equation the model wrote. No symbolic form is put | running (2026-11-25) | precision on human-written solutions: every "false" there is a misread; then model text; then D2 on it |
| M3 | Not covered at all today, each to get its item from M1: functions the text defines; inequalities, intervals, sets, systems; geometry (86 operations no text reaches); calculus; complex numbers, pi outside an angle, nested roots; units and bases; operands in words (D14); matrices and vectors beyond one determinant; statistics | open | M1 |

## C. The MathBackend

Sub-plans: [CUDA MathBackend](2026-11-11-cuda-mathbackend-design.md), catalog [compute](../compute.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| C1 | Reach: 387 operations, 18 reachable from the model's text. Measure first what the other 369 could have computed in the wrong answers of MATH-500 | open (2026-11-25) | on MATH the left of `=` is 69.7 % symbolic or text, 10.0 % pure numbers (archive, sandbox effectiveness report) |
| C2 | A work budget for `canon`, `count_real_roots`, `sturm_sequence`, `poly_gcd` | open (mip-research#17) | needed before a checker calls them on every line |
| C3 | Text readers on the device (CUDA design, phase 3) before more operations | deferred | `run()` was reached once in 32 answers against `mathexpr.evaluate` 32,335 times |
| C4 | The other 383 CUDA operations | deferred | CUDA arithmetic adds 0.3-0.5 ms a put and shortens nothing |
| C5 | CUDA design, "Open, for the developer" 1-3; the check on the RTX 4070 SUPER | decide | |
| C6 | **Bug:** `mathexpr` reads any number followed by `x 10^k` as one scientific number, also a whole number after a division: `8/4 * 10^2` gives 1/50 (left to right it is 200), `100000/12989 * 10^-5` gives 10000000000/12989 (`tools/igc/mathexpr.py`, `power()`, a rule written from one row) | open (found 2026-11-25) | the two readings differ only when the number is a divisor: refuse there (not exact under every reading), then replay every stored put for a changed value before it goes in; open an issue with the replay's count |

| C7 | The audit of put values re-evaluated them with the evaluator that made them, so a reader's fault passed: 4 steered values were wrong (`171 / 2221234 x 10^6` steered as 171/2221234000000, twice; `... * 10^5`; `171/2.221234 * 10^-6`), all on answers that finished right (4B NVFP4 W4A8 · llama.cpp+MIP, dev1 and miss1 arm B; read 2026-11-25) | open | the audit uses a second evaluator and standard precedence; an errata row for "5,699 steered values, none wrong" (miss1) once C6 is merged |

## G. The Sandbox

Catalog: [sandbox](../sandbox.md).

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| G1 | The verifier MIP writes itself: roots put back into the equation, an identity tested at random points, small cases enumerated. No model code runs | open (2026-11-25) | answers P8 (extra roots) and P9 (a maximum guessed) from the mathematics |
| G2 | Model-written code: `--loop-block`, `--verify-gate`, `--loop-hint` | decide | test only; arm C has a smoke run and no result |
| G3 | The rest of the Sandbox track (merge of `xeno/mip-sandbox`, Adapter, workspace) | deferred | not mathematics; listed in the catalog |

## T. Tests and measurements

Sub-plans: [round 10](2026-11-13-round10.md), [missed work](2026-11-08-missed-work-plan.md). Order of a test: simulation, a fork
test at the act, then a frozen set (`AGENTS.md`); the nine-item report before every live run.

| Id | Item | Status | Next action and gate |
|---|---|---|---|
| T1 | frozen10 with `--verified-close` by fork (48 rows where the question is one fixed computation, 2 seeds) | running | B against A, sign test, 0 right to wrong; its boxes are counted as answers whose box software chose; adoption is the developer's |
| T2 | frozen10 becomes development rows once T1 is read | open | record it in `docs/INDEX.md` |
| T3 | The next frozen set (a new seed, every id seen excluded; MATH-500 level 5 has 49 unused questions) | open | drawn only when a mechanism has passed its fork test |
| T4 | Rule and API reader agreement on long cut decimals; the API reader on every written-answer test | blocked | the reader's key (this PC only) |
| T5 | Round 10's full run (73 rows x 2 seeds x 3 arms, 11-13 h) | decide | written for the developer's approval; no result |
| T6 | Best config against plain on bf16 (120 fresh rows) | blocked | compute units; says whether the gain is more than a 4-bit model's |
| T7 | `-cram 0 --prio 2`, an ABBA run | open | adoption is the developer's |
| T8 | A generator of cases per object x operation x notation, the MathBackend as oracle | open (2026-11-25) | every new reader passes it before any set |
| T9 | Colab: a session ends about an hour after the last client exec, even mid-job | done | keep-alive outside the agent, partial records pulled every 30 minutes |

## Docs that are stale

`README.md` (state of 2026-11-09, no token channel); `docs/INDEX.md` (control alone 7 in one place and 5 in another; the Thai row for
Compute); `docs/ERRATA.md` (rows X276-19, -21, -22, -24 and MS-38 end mid-row); `docs/failures.md` and `docs/inject.md` still list
`--exact-answer` as queued; S11 and I5 above; `scripts/a100/README.md` describes round 9 only.

## Not now, with the reason

- The latent path: paused by the developer; the input gate never passed.
- Other models (Qwen3.6-35B-A3B, Flash-Next) and the fine-tune: after the 4B is settled (`AGENTS.md`, "Order of models").
- The protocol spec and the module refactor: after the methods stop changing.

## Waiting on the developer

`--verified-close` (after T1); model-written code in the Sandbox (G2); the API reader's key (T4); round 10's full run (T5); CUDA
questions (C5); `-cram 0 --prio 2` (T7).

---

# แผนแม่บท MIP Math (ภาษาไทย)

ตั้งเมื่อ 2026-11-25 ตามคำสั่งผู้พัฒนา: "Agent มักหลงลืมว่าต้องทำอะไรต่อ เช่น pipeline ที่ยังไม่เสร็จตามแผน" หน้านี้คือรายการเดียวของ
งานที่ยังเปิดอยู่ฝั่งคณิตศาสตร์ แผนย่อยฉบับอื่นยังอยู่ที่เดิมและลิงก์จากหน้านี้ หน้านี้บอกว่าแต่ละแผนเหลืออะไร ลำดับเป็นอย่างไร
และสิ่งที่ต้องทำต่อคืออะไร

## Agent ใช้หน้านี้อย่างไร

1. **อ่านตอนเริ่มทุก session** ก่อนเลือกงาน เริ่มจากหัวข้อ "งานถัดไป"
2. **แก้หน้านี้ในรอบเดียวกับงาน:** สถานะ ตัวเลขที่วัดได้พร้อมป้าย build หรือรายการใหม่ ผลที่อยู่แค่ในแชตถือว่า Agent คนถัดไปยังไม่รู้
3. **ไม่มีรายการไหนหายไปเงียบ ๆ** รายการจบได้สองแบบ คือ *เสร็จ* (พร้อมผลและที่บันทึก) หรือ *ยกเลิก* (พร้อมเหตุผลที่วัดหรือระบุไว้)
   แผนที่สร้างได้บางส่วนต้องเขียนว่าส่วนไหนยังไม่ได้สร้าง
4. **แนวคิดใหม่ต้องมีรายการในหน้านี้ก่อนมีโค้ด** พร้อมคำบรรยายทางคณิตศาสตร์ (ไม่มีชื่อ module ถ้อยคำของชุดทดสอบ หรือ id ของแถว)
   เกณฑ์ผ่าน และแผนย่อยถ้าจำเป็น
5. กฎอยู่ใน `AGENTS.md` สถานะปัจจุบันของทุกกลไกอยู่ใน catalog (`docs/INDEX.md`) หน้านี้คือลำดับของงาน

คำบอกสถานะ: **เสร็จ**, **บางส่วน** (ระบุสิ่งที่ขาด), **เปิด** (ยังไม่เริ่ม), **กำลังรัน**, **ติด** (ระบุว่าติดอะไร),
**รอตัดสิน** (ผู้พัฒนาตัดสิน), **พักไว้** (พร้อมเหตุผล), **ยกเลิก** (พร้อมเหตุผล)

## หลักยึด: คณิตศาสตร์ ไม่ใช่ชุดทดสอบหรือ model

- หน่วยของการออกแบบคือวัตถุทางคณิตศาสตร์ การดำเนินการ และสัญกรณ์ การเอื้อมรายงานเป็น วัตถุ x การดำเนินการ x สัญกรณ์ แยกตามตระกูล
  ไม่รายงานตาม module ของชุดทดสอบ
- กลไกทดสอบด้วยกรณีที่สร้างจากไวยากรณ์ของสัญกรณ์ โดยมี MathBackend เป็นตัวให้ค่าที่ถูก ชุดทดสอบใช้หาจุดบกพร่อง ชุด frozen วัดได้ครั้งเดียว
- คำตัดสิน "เท็จ" หมายถึงเท็จทุกการอ่านของ `=` อย่างอื่นเป็น "ไม่รู้" และไม่แตะ
- คำตัดสินวันที่ 2026-11-25 (อยู่ใน `AGENTS.md`): ขั้นที่เท็จในช่วงคิด ให้ถอยแล้ว steer ได้ เมื่อการตรวจแน่นอน และสัญกรณ์ทศนิยมซ้ำนับเป็น
  ค่าที่ software คำนวณ

## งานอยู่ตรงไหน (2026-11-25)

| เรื่อง | สถานะ | build · engine · เครื่อง |
|---|---|---|
| General Style + ตัวปิด loop เทียบ control, frozen9, 240 คู่ | rule 218 เทียบ 161, API reader 216 เทียบ 161, p = 1e-13; control ถูกฝ่ายเดียว 5 | 4B NVFP4 W4A8 · llama.cpp · PC layer |
| token channel เทียบการใส่เป็นข้อความ | ผ่าน gate 1-3; ไม่มีผลเกิน noise (21 เทียบ 19 จาก 32, p = 0.39) | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| รอบ 10 ชุดสั้น (แถวพัฒนา) | rule 29 / 34 / 36 จาก 38 (A / B / CH); steer 5,789 ค่า ผิด 0 | 4B NVFP4 W4A8 · llama.cpp+MIP · PC layer |
| frozen10, 48 แถว x 2 seed, arm CH; `--verified-close` แบบ fork ที่ answer close | **กำลังรัน**; ครั้งแรกเสียที่ 91 จาก 240 (session ถูกปิดเพราะไม่มีคำสั่ง) | 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4 |
| best config เทียบ plain บน bf16 | ยังไม่ได้รัน (compute unit) | 4B bf16 · vLLM · A100 |

## งานถัดไป ตามลำดับ

Agent ที่ไม่มีคำสั่งอื่น ให้ทำรายการแรกที่ไม่ติด

1. **T1** รอ frozen10 (`--verified-close`) จบ อ่านผล รายงาน แล้วอัปเดต docs กับ issue #25 สองภาษา
2. **D8** สมการปิดที่เลขคณิตกำหนดตัวเลขหนึ่งตัว (ขั้นตอนวิธีการหาร คู่ตัวประกอบ การแยกตัวประกอบ) แล้ว **D2** บนรูปนั้น การอ่านของ D1 เสร็จแล้ว: คำตัดสิน "เท็จ" อย่างเดียวไม่พอให้แทรก
   ทำ **C6** คู่กัน: ตัวคำนวณอ่านเลขวิทยาศาสตร์ผิด ต้อง replay ก่อนแก้
3. **L5** การค้นหาตัวประกอบ: simulation ของค่า gcd และตัวตามอัลกอริทึม บนคำถามที่ค้นหาตัวประกอบ
4. **S2** ย้ายตัวตรวจเข้าไปในบริการของ channel ที่ token จบบรรทัด และ **D2** ถอยแล้ว steer (simulation แล้ว fork test ที่จุดแทรก)
5. **S1** ส่งความน่าจะเป็นมากับทุกคำถาม (แก้ patch ของ shim) แล้ว **S3** steer เฉพาะเมื่อจำเป็น
6. **I2** ทศนิยมซ้ำ และ **I1** ชั้นของรูปที่เท่ากันกับรูปที่โจทย์ขอ
7. **L4** ข้อสงสัยว่าโจทย์อ่านว่าอย่างไร (คำบรรยาย simulation fork) ก่อนจับชุด frozen ชุดถัดไป
8. **C1** วัดการเอื้อมของ 369 operation ที่ข้อความยังเอื้อมไม่ถึง บนคำตอบที่ผิดของ MATH-500
9. **G1** ตัวตรวจที่ MIP เขียนเอง (แทนรากกลับ ทดสอบเอกลักษณ์ด้วยค่าสุ่ม ไล่กรณีเล็ก)
10. **T3** ชุด frozen ชุดถัดไป เมื่อข้อ 4 ถึง 7 อย่างน้อยหนึ่งข้อผ่าน fork test

## S. token stream (channel)

แผนย่อย: [design](2026-11-12-mip-token-channel-design.md), [แผนสร้าง](2026-11-12-mip-token-channel-plan.md),
[เกณฑ์รับ](2026-11-12-mip-token-channel-prd.md)

สภาพจริงของ channel ที่สร้างแล้ว: shim เห็น logit ทุกตัว แต่ส่งให้ MIP เฉพาะ token id และถาม MIP เฉพาะที่ token กระตุ้น (`=`,
`\approx`, จบบรรทัด, `\equiv`) plan ทำได้แค่บังคับหรือห้าม token ตัวตรวจจับ loop ยังอ่านข้อความเป็นช่วงในตัวขับ และการตัดข้อความต้องจบ
request (ยังถอย slot ไม่ได้)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| S0 | ระยะ 0-1: shim, link, service, driver, ค่าผ่าน channel | เสร็จ | ผ่าน gate 1-3 |
| S1 | ส่งความน่าจะเป็นมากับทุกคำถาม: token อันดับต้นและความน่าจะเป็น ณ จุดกระตุ้น | เปิด (2026-11-25) | แก้ shim (มี `cur_p` อยู่แล้ว) ผ่าน gate 1 ใหม่ (ปิด MIP = ของเดิม) บันทึกลง event |
| S2 | ย้ายตัวตรวจเข้า service ทำงานทีละ token หรือทีละบรรทัด: ตัวตรวจความสัมพันธ์ที่จบบรรทัดก่อน แล้วตัวตรวจ cycle บน token id | เปิด (2026-11-25) | replay ต้องตรงกับตัวตรวจในตัวขับบน trace ที่เก็บไว้ ต่าง 0 |
| S3 | steer เฉพาะเมื่อจำเป็น: ไม่ออก plan ถ้า token แรกของค่าที่ถูกเป็นตัวเลือกแรกของ model อยู่แล้ว | เปิด ต้องมี S1 | rank probe ได้ 92.3 % ของ 300 จุดเป็นอันดับ 1 นับการแตะที่จำเป็นและไม่จำเป็น |
| S4 | bias แบบอ่อนเคียงกับบังคับและห้าม และการทดลองแรกของแผน: บังคับเทียบ `--logit-value` +8 ที่ตำแหน่งเดียวกัน | เปิด | ตัวแปรเดียว แถวและ seed เดิม |
| S5 | hook ใน server ให้ถอย slot ได้ การถอยจะไม่ต้องเปิด request ใหม่ | เปิด | วัดเวลาหยุดที่ลดได้ ตอนนี้ 218-277 ms ต่อครั้ง |
| S6 | ตัวตามอัลกอริทึม: plan แบบมีสถานะ เก็บสายค่าทั้งหมดของอัลกอริทึมที่รู้จัก (หารยาว, Euclid, ลองหาร) แล้ว steer ตัวเลขในสาย | เปิด (2026-11-25) | ดู L5 สร้างจากนิยามของอัลกอริทึม |
| S7 | ที่เหลือของระยะ 2: D14 (ชื่อที่เป็นตัวถูกดำเนินการ), D16 (ธงผิดของ `--check-hand`) | เปิด | D16 ถูกแทนด้วย D1 ข้างล่าง |
| S8 | ที่เหลือของระยะ 3: P13 ยังไม่มีกฎ, L7 / P12 (ปิดเร็วเกิน), I8, I17 | เปิด | ดู L6, L7 |
| S9 | ที่เหลือของระยะ 4: ส่วนต่อประสาน module ย่อย และกฎเมื่อสอง module ต้องการขั้นเดียวกัน | เปิด | ทำกฎเมื่อขัดกันก่อน เพราะ S2 ต้องใช้ |
| S10 | port ไป vLLM และ Strata-xeno | พักไว้ | หลังวิธีการหยุดเปลี่ยน |
| S11 | checkbox ของหน้าแผนและหัวเอกสาร design ยังเขียนว่ายังไม่ได้สร้าง | เปิด | แก้พร้อม commit เอกสารรอบถัดไป |

## D. การตรวจจับ

แผนย่อย: [detection coverage](2026-11-10-detection-coverage-plan.md), catalog [detect](../detect.md)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| D1 | ตัวตรวจความสัมพันธ์แบบเข้ม: ทุก `A = B` ที่ model เขียน อ่านเฉพาะที่สัญกรณ์ปิดครบ ตัดสิน จริง / เท็จ / ไม่รู้ | บางส่วน (วัด 2026-11-25) | บน 144 คำตอบชุดพัฒนา (4B NVFP4 W4A8 · llama.cpp+MIP): อ่านได้ 16,311 จาก 42,867 บรรทัดที่มี `=`; ตัดสินเท็จ 3,268 ในตอนแรก เหลือ 939 หลังเพิ่มการอ่าน ทศนิยมตัดหรือปัด ผลรวมสะสม ผลหารจำนวนเต็ม ตัวถูกดำเนินการที่ปัดมาแล้ว บรรทัดที่ทำงานใน mod m และแถวของการบวกแนวตั้ง ใน 939 จุด: 870 เป็นรูป `N = p x q + r` (ทุกจุดเศษจริงไม่เป็นศูนย์และ model ก็เขียนไม่เป็นศูนย์ ข้อสรุปไม่เปลี่ยน; 763 จุดผลหารถูก) อีก 69 จุด (52 แบบ อ่านบริบทครบทุกแบบ): ราว 31 แบบ model ถามหรือปฏิเสธเอง (`? No`, `Maybe`, `If it was`), 5 แบบทำงานใน mod m ที่ระบุไว้บรรทัดอื่น, 7 แบบเป็นทศนิยมที่ลงท้าย `...` และหลักผิด, 1 แบบเป็นผลบวกเลขโดดที่เขียนด้วย `=`, 1 แบบตัวคำนวณอ่านผิดเอง (C6) ที่เหลือเป็นความผิดที่เขียนเป็นข้อเท็จจริง โดย 2 แบบอยู่ในคำตอบที่จบผิด (`604023 = 21 x 86289`, `230104 = 16 x 28763`) สิ่งที่ได้: บรรทัดนั้นถูกยืนยันหรือแค่ลองดู เป็นการให้เหตุผลของ model ไม่ใช่สัญกรณ์ คำตัดสิน "เท็จ" อย่างเดียวจึงยังไม่พอให้แทรก งานต่อ: คำตัดสินต้องมีเงื่อนไข "ถูกยืนยัน" (ไม่มี `?` และไม่มีคำตั้งสมมติฐานในบรรทัด) และการแทรกจำกัดอยู่ที่ D8 ตัวอ่านเดิมของ `--check-hand` ติดธงบรรทัดกลุ่มนี้ 37 บรรทัด |
| D2 | ถอยแล้ว steer บนบรรทัดที่เท็จ (ผู้พัฒนา 2026-11-25) | เปิด ต้องมี D8 | เฉพาะรูปที่ D8 นิยาม simulation: ถอยกี่ครั้ง มีครั้งไหนถอยบนบรรทัดที่ model แค่ลองดูหรือไม่ แล้ว fork test |
| D3 | ตารางค่าที่ model กำหนดเอง (`x = 3`) ใช้ตรวจบรรทัดถัดไป ไม่ใช้ใส่ค่า | เปิด | การแทนค่าเพื่อใส่ค่าวัดนอกตัวอย่างแล้วต่าง 207 จุด จึงไม่สร้าง |
| D4 | คิวของแผน coverage: แยกสาเหตุของ 621 จุดที่ไม่ได้ใส่ค่า ตาราง union และ PC run ทีละตัวตรวจ | เปิด | งาน CPU ก่อน |
| D5 | ตัวตรวจทุกตัวรายงานจำนวนภายในเงื่อนไขของตัวเองในทุกรอบ | เปิด | เพิ่ม field ในรายงานของรอบ |
| D6 | ต่อ `UnifiedDetector` เข้าตัวรัน | เปิด | ยังไม่เคยวัด |
| D7 | สัญญาณจาก drafter, MoE router, probe | พักไว้ | ต้องใช้ engine ที่เปิดข้อมูลนี้ router มาพร้อม Qwen3.6-35B-A3B |
| D8 | สมการปิดที่เลขคณิตกำหนดตัวเลขหนึ่งตัวไว้แน่นอน: ขั้นตอนวิธีการหาร (`N = d x q + r`, `0 <= r < d`), คู่ตัวประกอบ, การแยกตัวประกอบครบ บรรทัดที่เท็จในรูปเหล่านี้มีวิธีเติมที่ถูกแบบเดียว | บางส่วน: สร้างตัวอ่านแล้ว (`tools/igc/closed_equation.py`, 2026-11-25) ยังไม่ได้ต่อเข้าระบบ | กรณีที่สร้างขึ้น (`tools/igc/reader_cases.py`): ล้มเหลว 0 ใน 3 seed x 1,000 รอบ **นโยบาย (ผู้พัฒนาอนุมัติ 2026-11-25):** (1) บรรทัดลองหารถือว่าถูกยืนยันเมื่อคำสอดคล้องกับเศษที่เขียน (`No` คู่กับเศษไม่เป็นศูนย์, `Yes` คู่กับศูนย์; บน 144 คำตอบ `No` ตามหลังเศษไม่เป็นศูนย์ 766 จาก 767 ครั้ง `Yes` ตามหลังศูนย์ 7 จาก 7 และหลัง `No` model ไม่เคยลองตัวหารเดิมซ้ำ) (2) นับทุกบรรทัดที่เท็จ แต่แทรกเฉพาะเมื่อความผิดเปลี่ยนสิ่งที่ตามมา (`changes_conclusion`): เศษผิดข้ามศูนย์ คู่ตัวประกอบ การแยกตัวประกอบ บน 144 คำตอบ (4B NVFP4 W4A8 · llama.cpp+MIP): บรรทัดเท็จ 829 นับอย่างเดียว 827 (รูปหาร เศษไม่เป็นศูนย์ทั้งสองทาง) **แทรก 2 ครั้ง** ค่าถูกทั้งคู่ (`2160 = 2^5 x 3^3 x 5` -> `2^4`; `230104 = 16 x 28763` -> `8` ในคำตอบที่จบผิด) งานต่อ: ต่อที่ hook จบบรรทัด (S2) แล้ว D2 |

## I. การใส่และ steer ค่า

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| I1 | ชั้นของรูปที่เท่ากัน (เศษส่วน จำนวนคละ ทศนิยม กรณฑ์): steer token ที่สะกดรูปใดก็ได้ที่จริง และอ่านรูปที่โจทย์ขอจากโจทย์ | เปิด (2026-11-25) | loop ชนิดเลือกรูปยังไม่มีกลไกตั้งแต่ถอน `--exact-answer` |
| I2 | ทศนิยมซ้ำ: steer ส่วนซ้ำและคาบในช่วงคิด (ผู้พัฒนา 2026-11-25) | เปิด | ตอบ loop หารยาวทีละหลักในคำตอบสุดท้าย (86 จาก 92 คำตอบที่ fork ถูกตัดตรงนั้น) |
| I3 | ค่าประมาณเป็นช่วง: ทุกการปัดในช่วงถือว่าจริง | เปิด | ต่อยอด `--approx-put` |
| I4 | รันจริงแบบจับคู่ของ cue ปิดคำตอบ (จบก่อน `{`) | เปิด ([missed work](2026-11-08-missed-work-plan.md)) | มีแค่ probe: 41 -> 100 จาก 112 |
| I5 | หน้า inject ไม่มีหัวข้อของ `--question-quote`, `--answer-rewind`, `--letter-count`, `--approx-put`, `--verified-close` | เปิด | เอกสาร |

## L. Loop

แผนย่อย: [decide layer](2026-11-10-decide-layer-design.md), [settle adoption](2026-11-10-settle-adoption-plan.md)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| L1 | gate ของ decide layer: ขั้น 2, 3, 4 | เปิด | ตัวจำแนกตรงกับป้ายที่ติดด้วยมือ 55 จาก 69 |
| L2 | ความคืบหน้าคือข้อเท็จจริงใหม่: แปลงแต่ละบรรทัดเป็นรูปมาตรฐาน loop คือช่วงที่ไม่มีความสัมพันธ์ใหม่ | เปิด (2026-11-25) | เทียบกับ shape cap และ cover cap บน loop ที่เก็บไว้ ต้องมี C2 |
| L3 | ปิดช่วงคิดเมื่อค่าที่โจทย์ถามถูก model เขียนและตรวจแล้ว model เขียนคำตอบเอง | เปิด (2026-11-25) | รูปของ `--verified-close` ที่อยู่ในช่วงคิด |
| L4 | ข้อสงสัยว่าโจทย์อ่านว่าอย่างไร ทั้งที่มีค่าถูกแล้ว | เปิด (channel design) | จากคำบรรยายของกรณี 23 จาก 69 การปิดในรอบ 9 เป็นชนิดนี้ |
| L5 | การค้นหาตัวประกอบ | เปิด | การลองหารที่เท็จ 827 จุดไม่เปลี่ยนข้อสรุป ต้นทุนคือการค้นหา ไม่ใช่ความผิด จึงไม่ถอยบนจุดเหล่านี้ (D8) ตัวตามอัลกอริทึมสร้างแล้ว (`tools/igc/algorithm_track.py`: Euclid ลองหาร หารยาว เสนอ gcd หรือตัวประกอบเล็กสุดในรูปของ `factor_fact.py`) งานต่อ: fork test ที่จุดเริ่มลองหาร ให้ค่า gcd เทียบกับไม่ให้ `--loop-value` เคยถูกรับไปใช้ 0 จาก 2 แถวหาร ข้อนี้จึงเป็นสมมติฐาน |
| L6 | P13: loop 60-70k token ทั้งที่ค่าปิดถูก | บางส่วน | วัดแล้ว: 70 % ของ token อยู่หลังการเขียนบรรทัดครั้งที่สาม ยังไม่มีกฎ |
| L7 | ปิดเร็วเกิน ขั้นที่ยังไม่จบถูกใส่กล่อง (L7, P12) | เปิด | ยังไม่มีสัญญาณบอกว่าค่าในกล่องเป็นแค่ขั้นหนึ่ง |
| L8 | รันจริงของ cover cap และช่วง V7 ที่ยาวขึ้น | เปิด | มีแค่ replay |
| L9 | บรรทัด settle หรือ confirm | ยกเลิก | ข้อความหนึ่งบรรทัดคือ hint และใช้อย่างเดียวจบได้ 7 จาก 49 loop |
| L10 | รอ loop กลับมาก่อนปิด และ ThinkBrake | ยกเลิก | 16 จาก 49 และไม่ทำงานเลยใน 47 loop |

## M. ความครอบคลุมของคณิตศาสตร์

เป้าหมายของผู้พัฒนา (2026-11-25): ครอบคลุมคณิตศาสตร์ทุกรูปแบบ แผนย่อย: `2026-11-25-math-coverage-plan.md` (กำลังเขียน: อนุกรมวิธานจาก
คณิตศาสตร์ ตารางความครอบคลุม วัตถุ x การดำเนินการ x สัญกรณ์ การสำรวจบนข้อความจริง กลไกของแต่ละชั้นที่ยังไม่ครอบคลุม และลำดับงาน)

สภาพจริงวันนี้: MIP คำนวณเฉพาะเมื่อข้อความก่อน `=` เป็นนิพจน์ตัวเลขปิด ตัวแปรอิสระ คำ pi นอกมุม รากซ้อนราก และฟังก์ชันที่ข้อความนิยามเอง
ถูกปฏิเสธ จาก 387 operation ของ backend ข้อความของ model เอื้อมได้ 18 (ทฤษฎีจำนวนและการนับตามชื่อ กับ determinant หนึ่งตัว)

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| M1 | แผนความครอบคลุม: อนุกรมวิธาน ตาราง (ทุกช่อง "ครอบคลุม" ต้องรันจริง ไม่คัดลอก) การสำรวจ กลไก ลำดับ | กำลังทำ (2026-11-25) | ลำดับงานของมันจะกลายเป็นรายการในหน้านี้ |
| M2 | พีชคณิตที่มีตัวแปรอิสระ: ตรวจเอกลักษณ์ (จริง / เท็จ / ไม่รู้) ตารางค่าที่ model กำหนดเองใช้ตรวจเท่านั้น (D3) และคำตอบแน่นอนของสมการที่ model เขียน ไม่ใส่รูปสัญลักษณ์ | กำลังทำ (2026-11-25) | ความแม่นบนเฉลยที่คนเขียน: ทุก "เท็จ" ตรงนั้นคือการอ่านผิด แล้วข้อความของ model แล้ว D2 |
| M3 | ยังไม่ครอบคลุมเลย แต่ละข้อจะได้รายการจาก M1: ฟังก์ชันที่ข้อความนิยาม อสมการ ช่วง เซต ระบบสมการ เรขาคณิต (86 operation ที่ข้อความเอื้อมไม่ถึง) แคลคูลัส จำนวนเชิงซ้อน pi นอกมุม รากซ้อน หน่วยและฐาน ตัวถูกดำเนินการที่เป็นคำ (D14) เมทริกซ์และเวกเตอร์ สถิติ | เปิด | M1 |

## C. MathBackend

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| C1 | การเอื้อม: 387 operation เอื้อมจากข้อความได้ 18 วัดก่อนว่าอีก 369 ตัวคำนวณอะไรได้บ้างในคำตอบที่ผิดของ MATH-500 | เปิด (2026-11-25) | บน MATH ฝั่งซ้ายของ `=` เป็นสัญลักษณ์หรือข้อความ 69.7 % เลขล้วน 10.0 % |
| C2 | งบการทำงานของ `canon`, `count_real_roots`, `sturm_sequence`, `poly_gcd` | เปิด (mip-research#17) | ต้องมีก่อนตัวตรวจเรียกใช้ทุกบรรทัด |
| C3 | ตัวอ่านข้อความบน device ก่อนเพิ่ม operation | พักไว้ | `run()` ถูกเรียกครั้งเดียวใน 32 คำตอบ เทียบ `mathexpr.evaluate` 32,335 ครั้ง |
| C4 | CUDA อีก 383 operation | พักไว้ | เพิ่ม 0.3-0.5 ms ต่อ put และไม่ทำให้อะไรสั้นลง |
| C5 | คำถามถึงผู้พัฒนาข้อ 1-3 ของ CUDA design และการตรวจบน RTX 4070 SUPER | รอตัดสิน | |
| C6 | **bug:** `mathexpr` อ่านตัวเลขใดก็ตามที่ตามด้วย `x 10^k` เป็นเลขวิทยาศาสตร์หนึ่งตัว รวมถึงจำนวนเต็มหลังเครื่องหมายหาร: `8/4 * 10^2` ได้ 1/50 (อ่านซ้ายไปขวาได้ 200), `100000/12989 * 10^-5` ได้ 10000000000/12989 (`tools/igc/mathexpr.py`, `power()` กฎที่เขียนจากแถวเดียว) | เปิด (พบ 2026-11-25) | สองการอ่านต่างกันเฉพาะเมื่อตัวเลขเป็นตัวหาร ให้ปฏิเสธตรงนั้น (ไม่แน่นอนทุกการอ่าน) แล้ว replay ทุกค่าที่เคยใส่ว่ามีค่าเปลี่ยนหรือไม่ก่อนนำเข้า เปิด issue พร้อมจำนวนจาก replay |

| C7 | การตรวจค่าที่ใส่ ใช้ตัวคำนวณตัวเดียวกับที่สร้างค่า ความผิดของตัวอ่านจึงผ่านไปได้: ค่าที่ steer ผิด 4 ค่า (`171 / 2221234 x 10^6` ถูก steer เป็น 171/2221234000000 สองครั้ง; `... * 10^5`; `171/2.221234 * 10^-6`) ทั้งหมดอยู่ในคำตอบที่จบถูก (4B NVFP4 W4A8 · llama.cpp+MIP, dev1 และ miss1 arm B; อ่าน 2026-11-25) | เปิด | การตรวจต้องใช้ตัวคำนวณตัวที่สองและลำดับการดำเนินการมาตรฐาน ลง errata ของ "steer 5,699 ค่า ไม่มีค่าผิด" (miss1) เมื่อรวม C6 แล้ว |

## G. Sandbox

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| G1 | ตัวตรวจที่ MIP เขียนเอง: แทนรากกลับ ทดสอบเอกลักษณ์ด้วยค่าสุ่ม ไล่กรณีเล็ก ไม่มี code ของ model รัน | เปิด (2026-11-25) | ตอบ P8 (รากเกิน) และ P9 (เดาค่าสูงสุด) จากคณิตศาสตร์ |
| G2 | code ที่ model เขียน: `--loop-block`, `--verify-gate`, `--loop-hint` | รอตัดสิน | ทดสอบเท่านั้น arm C มีแค่ smoke run |
| G3 | ส่วนอื่นของ Sandbox (merge, Adapter, workspace) | พักไว้ | ไม่ใช่คณิตศาสตร์ อยู่ใน catalog |

## T. การทดสอบและการวัด

ลำดับของการทดสอบ: simulation, fork test ที่จุดแทรก, แล้วชุด frozen และรายงาน 9 ข้อก่อนทุก live run

| รหัส | รายการ | สถานะ | สิ่งที่ต้องทำต่อและเกณฑ์ |
|---|---|---|---|
| T1 | frozen10 กับ `--verified-close` แบบ fork (48 แถวที่โจทย์เป็นการคำนวณตายตัว 2 seed) | กำลังรัน | B เทียบ A, sign test, ถูกเป็นผิด 0 กล่องของมันนับเป็นคำตอบที่ software เลือกกล่อง การนำไปใช้ผู้พัฒนาตัดสิน |
| T2 | frozen10 กลายเป็นแถวพัฒนาเมื่ออ่าน T1 แล้ว | เปิด | บันทึกใน `docs/INDEX.md` |
| T3 | ชุด frozen ชุดถัดไป (seed ใหม่ ตัด id ที่เคยเห็นออก MATH-500 ระดับ 5 เหลือ 49 ข้อ) | เปิด | จับเมื่อมีกลไกผ่าน fork test แล้วเท่านั้น |
| T4 | rule กับ API reader ต้องตรงกันเรื่องทศนิยมยาวที่ถูกตัด และ API reader ของทุกการทดสอบ | ติด | key ของ reader (บน PC นี้เท่านั้น) |
| T5 | รอบ 10 เต็ม (73 แถว x 2 seed x 3 arm, 11-13 ชั่วโมง) | รอตัดสิน | ยังไม่มีผล |
| T6 | best config เทียบ plain บน bf16 (120 แถวใหม่) | ติด | compute unit ผลนี้บอกว่าได้มากกว่าการช่วย model 4-bit หรือไม่ |
| T7 | `-cram 0 --prio 2` แบบ ABBA | เปิด | การนำไปใช้ผู้พัฒนาตัดสิน |
| T8 | ตัวสร้างกรณีตาม วัตถุ x การดำเนินการ x สัญกรณ์ มี MathBackend เป็นตัวให้ค่าที่ถูก | เปิด (2026-11-25) | ตัวอ่านใหม่ทุกตัวต้องผ่านก่อนใช้กับชุดใด |
| T9 | Colab: session ถูกปิดราวหนึ่งชั่วโมงหลังคำสั่งสุดท้าย แม้งานยังรัน | เสร็จ | keep-alive นอก Agent และดึงผลบางส่วนทุก 30 นาที |

## เอกสารที่ล้าสมัย

`README.md` (สถานะ 2026-11-09 ไม่มี token channel); `docs/INDEX.md` (control ถูกฝ่ายเดียวเป็น 7 ที่หนึ่งและ 5 อีกที่หนึ่ง แถว Compute
ภาษาไทย); `docs/ERRATA.md` (แถว X276-19, -21, -22, -24 และ MS-38 ขาดกลางแถว); `docs/failures.md` กับ `docs/inject.md` ยังเขียนว่า
`--exact-answer` รอคิว; S11 และ I5 ข้างบน; `scripts/a100/README.md` อธิบายแค่รอบ 9

## ยังไม่ทำตอนนี้ พร้อมเหตุผล

- latent path: ผู้พัฒนาพักไว้ gate ฝั่ง input ไม่เคยผ่าน
- model อื่นและ fine-tune: หลัง 4B นิ่ง
- protocol spec และการจัด module ใหม่: หลังวิธีการหยุดเปลี่ยน

## รอผู้พัฒนา

`--verified-close` (หลัง T1); code ที่ model เขียนใน Sandbox (G2); key ของ API reader (T4); รอบ 10 เต็ม (T5); คำถามของ CUDA (C5);
`-cram 0 --prio 2` (T7)
