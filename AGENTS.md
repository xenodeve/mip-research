# AGENTS.md: rules for agents working on mip-research

MIP (Model Integrated Protocol): software computes, the model reasons. This repo holds the research side: the reference rules
(`tools/igc/`), the harness (`tools/igc/tir4b.py`), the replay gate, the audits (`scripts/`), the catalog (`docs/INDEX.md`) and the
records behind published numbers (`results/`). The first trial inside an engine lives in [Strata-xeno](https://github.com/xenodeve/Strata-xeno)
(`include/strata/core/igc_*.hpp`, `src/program/generate.cpp`).

These rules were set by the developer while the work lived in Strata-xeno (2026-11-01 to 2026-11-08) and moved here with it. A
bare `#N` written before 2026-11-08 means Strata-xeno #N; read it through the map in #22.

## The master plan comes first (developer, 2026-11-25)

"Agents forget what comes next, as with the pipeline that is not finished to its plan." The one list of the open work on the
mathematics side is [`docs/plans/2026-11-25-math-master-plan.md`](docs/plans/2026-11-25-math-master-plan.md): every open item of every
sub-plan, its status, its next action and gate, and the order ("Next up"). **Two master plans since 2026-12-02** (developer: a
master plan of its own for the modules that are not finished): the open work of MIP-Search, MIP-Tools / MCP Adapter, MIP-Syntax and
the Python mini-sandbox (the first phase of MIP-Sandbox) is in
[`docs/plans/2026-12-02-modules-master-plan.md`](docs/plans/2026-12-02-modules-master-plan.md), with its own "Next up"; MIP-Math and
MIP-Antiloop stay in the math master plan (parked 2026-12-01). The four rules below hold for both; "the first item that is not
blocked" is taken from the plan of the module in hand (the modules plan while mathematics is parked).

- **Read it at the start of every session,** before choosing what to do; with no other instruction, take the first item that is not
  blocked.
- **Update it in the same turn as the work:** a status, a measured number with its build label, a new item.
- **No item leaves it silently:** done with its result and where it is recorded, or cancelled with the measured or stated reason. A
  plan that is partly built is listed with what is not built.
- **A new idea gets an item there before it gets code,** stated in mathematics, with its gate.

## Read the knowledge folder first (developer, 2026-12-06)

"ให้ทำการเขียนเป็น knowledge folder ขึ้นมาใน docs เลยโดยเก็บการแทรกแซงและปัญหาที่เจอไว้พร้อมเหตุผลทั้งหมด จะได้ไม่พลาดแบบนี้อีก"
(translated: "write a knowledge folder in docs that keeps the interventions and the problems met, with all the reasons, so this
mistake is not made again"). Written after the Python mini-sandbox steered the box value at the end of the model's own wrong walk
through a program and the model reverted, a problem MIP-Math had already met and solved by steering each value at its slot as the
model writes it ([`docs/knowledge/problems.md`](docs/knowledge/problems.md) PB-01).

- **Before designing or measuring a mechanism in any module, read [`docs/knowledge/`](docs/knowledge/README.md)** and run its
  [cross-module checklist](docs/knowledge/cross-module.md). The plan row, the brief and the nine-item report name the entries that
  apply (`IV-...`, `PB-...`, `CM-...`) and say what the mechanism does differently where an entry records a failure.
- **A new intervention, a measured result or a problem met goes into `docs/knowledge/` in the same turn as its record** (its plan
  row, its catalog page and `results/`). Every number there is copied from its source with its build label; the source wins on a
  disagreement, and the page is fixed.
- **Reuse first** (developer, 2026-12-06: "บอกแล้วว่ามีวิธีแก้ที่เราทดสอบมาก่อนแล้วแค่ใช้ knowledge ที่เราสะสมไว้ตรงนั้นมาใช้หรอต่อยอดก็จบแล้ว | บันทึกไว้ใน md ของ claude + agent ด้วย", translated: "I said there is a fix we already tested; just use the knowledge we
  accumulated there, or build on it, and it is done; record it in Claude's and the agents' md"). When a module meets a problem, the
  first step is to apply the solution another module already tested (from `docs/knowledge/` and the catalog), or to extend it; a new
  mechanism or a new reader is built only when the existing one is shown not to reach the case, and the plan item says how that was
  shown. The lead example: belief in a steered value was met in MIP-Math and handled by steering each value at its slot as the model
  writes it (the MathBackend's puts at `=`); the Python mini-sandbox should have reused that before building new readers
  ([`docs/knowledge/cross-module.md`](docs/knowledge/cross-module.md) CM-00, PB-01).

## Evidence before mechanisms (developer, 2026-11-25)

Written after a review of one day's work: 39 commits and about 25 new plan items, two Colab sessions lost, and a plan whose order
did not follow where the wrong answers come from. Each rule names the mistake it prevents.

- **A mechanism's place in the order comes from the wrong answers it can reach.** Before a mechanism is built, state how many
  wrong answers on record it could have changed, as distinct questions, from the first false line of each wrong answer (master
  plan T13) or its loop and close. A mechanism with no such number is an idea, not a next step. (The mistake: detection and puts
  were widened while the records said 92.3 % of steered values were already the model's first choice, 870 of 939 false lines
  changed no conclusion, and 5 of 6 wrong answers came after a loop close.)
- **A value check is not a benefit.** "0 wrong values in a replay" says the software computed right; it says nothing of whether
  the answer changes. Never report a replay as a gain; the benefit is a fork test or a paired live run, stated per class of answer.
- **The test bed must be able to show the claim.** A set whose questions are each one fixed computation measures software
  answering the question (the class "guided by software"); it cannot show MIP guiding a model's reasoning. A measurement of
  that needs questions that are not one fixed computation, and every set's report says what share of its questions are.
- **Every count names its distinct questions and families.** `25,749 events` from 25 questions in 6 families is evidence from 25
  questions. An event or answer count is always written with the number of distinct questions and families behind it.
- **Rows many agents replay are not a gate that stays clean.** When several pieces of work are each fixed until they pass on the
  same stored answers, those answers have been fitted. A gate on stored rows needs a split by question fixed before anything is
  read, generated cases with an oracle that is not the code under test, and a slice nobody reads (the run registry, T16).
- **The merged tree is checked as a whole before any live run.** Branches that each pass alone can fail together (the L4 smoke's
  exit 1 was two flags meeting). After merging and before a VM: the whole unit suite, the parity scripts, and the preflight with
  each new flag alone on the base stack and then all together. A preflight step that was skipped is not passed; a skipped
  "patch applies" step blocks the run.
- **Say what was verified and by whom.** A subagent's report is a claim until the master agent has run or read the thing; every
  report to the developer separates "I ran it" from "the subagent reports". A merge message never says "reviewed" for a spot check.
- **The plan keeps a short list of work in hand.** "Next up" holds at most five items in hand, each with its reach number; a new
  idea goes to the backlog first and moves up only with that number. At the start of a session the list is read against the
  repo and every finished or stale item is closed, so "the first item that is not blocked" is never work already done.
- **Every constant has its source beside it.** A number in a detector or reader (a repeat count, a length, a bound, a period) is
  either derived from the mathematics, the notation or a cost argument, written where the number is, or it is listed as fixed
  before any data was read. A number with neither is a threshold fitted by hand.
- **Nothing is built in the engine for a signal the model in hand cannot exercise.** For such a signal (the MoE router on a
  model that is not MoE, a drafter with no draft model) the design and the protocol are written; the engine side waits for the
  model that can test it.
- **Memory does not limit the number of subagents; a long job is made resumable** (developer, 2026-11-25: the PC has 16 GB and
  Windows pages, so do not hold subagents back for RAM). What the day showed still holds as a fact: two censuses and two parity
  runs were stopped by the harness when memory ran low. So a long replay, census or build writes its progress as it goes and can
  be started again from where it stopped, and a job that was stopped is restarted, not dropped.

## The aim

- **The finished MIP Hub** (developer, 2026-12-01, translated from the Thai): "MIP = Model Integrated Protocol, as the name says: anyone can intervene in
  the token stream to fix a problem software can solve, through MIP's protocol; that is the goal: the finished MIP Hub."
- **A research bottleneck turned into an engineering problem** (developer, 2026-12-01, quoted: "งานวิจัยส่วนมากหรือแทบทั้งหมดพึ่งพาความสมบูรณ์ของแนวคิดสูงมาก แต่ของเราเปลี่ยนการพึ่งพาที่เป็นคอขวดนั้นกลายเป็นปัญหาด้าน Engineering ที่สามารถพัฒนาต่อยอดได้เรื่อยๆแบบไม่ต้องมีแนวคิดใหม่เลยเพราะเราสามารถมอง LLM เป็นระบบหนึ่งใน Architecture ได้ทันที (เปลี่ยนปัญหาที่เคยต้องรอ "การค้นพบทาง ML ใหม่ (Research Bottleneck)" → ให้กลายเป็น "โจทย์ Engineering ที่พัฒนาต่อยอดได้เรื่อย ๆ")"). In English: most research depends heavily on how complete its idea is; MIP turns that bottleneck into an engineering problem that keeps being built on with no new idea, since the LLM is treated at once as one system in an architecture.
- **Hallucination, caught while the model decodes, is a goal several modules share** (developer, 2026-12-01): MIP-Search (the fact the model lacks, hesitation read from the token probabilities), MIP-Tools / MCP Adapter (the call not made, the result not trusted), MIP-Math (the guessed value), MIP-Sandbox (the guessed program output) and MIP-Syntax (the call that would not parse) each meet a guess at the moment it starts, in the thinking. A retrieved fact is evidence, not an exact check: it never licenses a close or a write by software; every Search and Tools result counts apart the wrong answers given with no hesitation, the wrong passages and the facts with no exact check ([master plan](docs/plans/2026-11-25-math-master-plan.md#mips-modules-as-the-developer-defined-them-2026-12-01)).
- **Search steps back before a guessed name** (developer, 2026-12-02: going on from a guess risks a loop and that decoding is already dirty): the detector's mark of a guess licenses a step back to before the name and the lookup opened there; never a close or a write; every step back counted, with the share whose name was right ([modules master plan](docs/plans/2026-12-02-modules-master-plan.md)).
- **A playbook enters through MIP's token stream** (developer, 2026-12-02, on the DKS update brief's Procedural plane: "ใช้ MIP ปกติในการแทรกแซง token stream เหมือนปกติไง", use MIP as usual to intervene in the token stream): a short reasoning playbook is steered at the start of the thinking in the model's own voice, as any MIP intervention is; in an outside voice (a system line, a note, a sentence) it stays a hint. Measured as its own arm under the usual gates ([modules master plan](docs/plans/2026-12-02-modules-master-plan.md), DK3).
- **Where MIP can steer, it steers** (developer, 2026-12-02: "ส่วนไหนที่ทำการ steer ด้วย MIP แบบปกติได้ให้แก้ไขมาใช้ทั้งหมดเลยในแผนของเรา", wherever MIP can steer in its usual way, use it, all of it): every insertion goes through MIP's own steering in the token stream, in the model's voice. Search's retrieved fact is steered into the thinking after the step back (software forms the query), a kind and class of its own (guided by software, "retrieved"), every steered atom checked against the gold, a wrong one stopping the mechanism (amended 2026-12-06, developer, a dialog answer: "ถ้าเป็นค่าเก่าใน Engram แล้วถูก Steering เข้าไปถูกแต่ทำให้คำตอบผิดอันนี้น่าจะนับว่าถูกนะ(แต่มีหมายเหตุ)เพราะเป็นความผิดของข้อมูลไม่ใช่กลไกแทรกแซง แต่ถ้าแทรกความหมายคลาดเคลื่อนอันนี้ผิด", translated: "if the value in the Engram is old and is steered in correctly but makes the answer wrong, this should probably count as right, with a note, because the fault is the data's, not the intervention mechanism's; but if what is inserted drifts in meaning, that is wrong": an atom steered faithfully from the store, equal to a value the store holds for the same subject id and the property the question asks, checked mechanically, counts as the mechanism right, no stop, noted "store stale against the set's key", and the answer is still scored against the set's key; an atom whose meaning drifts, another entity, another property or not from that statement, is wrong and stops it as before; modules plan, ruling 17), the opened call with the tool's plain reply is a comparison arm, Path B the fallback for an engine without MIP ([modules master plan](docs/plans/2026-12-02-modules-master-plan.md), ruling 12).
- **The end goal: a module any inference engine plugs in** (developer, 2026-11-09). Its modules, as the developer defined them
  (2026-12-01), are MIP-Math (the MathBackend), MIP-Antiloop, MIP-Syntax, MIP-Tools / MCP Adapter, MIP-Search and MIP-Sandbox,
  each with the problem it fixes and its status in the [master plan's modules table](docs/plans/2026-11-25-math-master-plan.md#mips-modules-as-the-developer-defined-them-2026-12-01);
  the engine that takes them should intervene by the situation, with judgment: the right component at the
  right moment, nothing when nothing helps. The name echoes MCP: there the model calls
  tools outside the engine; here the engine hands MIP the tokens and MIP puts results into the stream, so the model calls
  nothing. Each engine's developers write the calls into the module. Scope in order: mathematics, then coding (the sandbox: the
  model writes a block in its reasoning, MIP runs it in place, no tool call), then other software that acts on decoding. **Now is research:** no protocol spec and no module refactor until the methods stop
  changing, and every result says it came from `tir4b`, the reference outside the engine (README, "What MIP is"). The engine-to-MIP
  token channel (developer, 2026-11-12, [design](docs/plans/2026-11-12-mip-token-channel-design.md)) is a research instrument, built
  under the same rules, with MIP's logic still tir4b's: the engine hands MIP every token and MIP steers the values it computes.
- **Integrating and optimising MIP into the inference engine in use is the next stage, not this one** (developer, 2026-11-12). It is
  not done while MIP's own cost does not slow the tests. Measured (4B NVFP4 W4A8 · llama.cpp, on the 4070 SUPER and the 5060 Ti apart):
  MIP's host work is 0.20-0.25 ms per generated token (2.5-3.6 ms per put), against 60-69 ms a token per answer, while the pause of a
  put (218-277 ms) is the engine's stop and resume over HTTP
  ([pause measurement](docs/plans/2026-11-11-cuda-mathbackend-design.md), "The pause of an inline put"). Look again when a test's
  decode gets fast enough for MIP to show (a few hundred tok/s per answer) or the pause itself costs a run's time. The token channel
  is not that step: it moves MIP's interventions to the token for what they can do (act mid-line, lower a wrong value's tokens, steer
  without inserting text); optimising MIP inside the engine for speed stays the next stage.
- **Steer in the thinking, never in the final answer; no hints** (developer, 2026-11-12, the next step of the General Style, every arm
  from now on). (Amended 2026-11-26, "What software can do at once, software does": software may write the final answer; what stays is
  the label.) **The latest rulings stand** (developer, 2026-11-29: "ยึดตามของใหม่ ล่าสุด"): the rulings of 2026-11-15, merged into
  this branch on 2026-11-28 from a line the 2026-11-25/26 rulings were written without, give way where they differ. Withdrawn:
  values steered in the final answer and the box's value raised (`--steer-box`, removed); nothing is steered after `</think>`
  (two amendments, below: 2026-12-03, ruling 14 of the modules plan, MIP-Syntax may only **ban** tokens after `</think>`; 2026-12-04,
  ruling 15, MIP may only **ban** the tokens of a value proven false after `</think>`). Kept
  from that day, as they do not differ: every steered step records its kind (**two kinds of steering**: a value the model has among
  its candidates, raised; one it lacks, inserted and forced), and `--steer-close`, a raise-only offer of `</think>` after a fixed
  computation's value (off). `--search-bound`'s stated fact is a sentence in software's voice, so under the rule of voice
  (2026-11-26) it is a comparison arm only (off). MIP sees the whole token stream but steers only what its computers make (arithmetic, MathBackend ops, letter counts,
  the question's own words), never the model's reasoning (no pressure on re-check words or the choice of method). Steering makes the
  tokens that can still spell the right value, in any tokenization, the most probable. No inserted notes or invitations. (One exception, 2026-11-26: the line that names a path proved false, with its computed reason; below.) The anti-loop
  may take the final answer out of the reasoning when it finds a loop with an answer written: the model's own value, right or wrong;
  a wrong value is fixed upstream or left wrong, never at extraction. A code block forced open with a sentence (`Need a short Python
  program here.`) is a hint under this rule, so it stays outside the General Style arm (developer, 2026-11-25; no longer a profile
  option: "no hints at all", 2026-11-26, below).
- **A false step in the thinking is stepped back and steered** (developer, 2026-11-25). When software can check a line the model
  wrote in its thinking and the line is false, MIP may go back to before the wrong value and steer the right one: software can do
  it and check it, and MIP is the guideline on the way to the answer. Only where the check is exact (true or false, never
  "unknown"), only in the thinking, and every such act is counted and its value checked again independently.
- **A repeating decimal's notation is a value software computes** (developer, 2026-11-25): the repetend and its period come from the
  division itself, so the notation of a repeating decimal is steered like any other computed value; it is not a hint.
- **Detection may open the Sandbox** (developer, 2026-11-26). Where the Sandbox gate reads from the token stream that a block the
  model writes would pay, MIP may open it, by a bias on the fence-opening tokens or by forcing the fence alone, with no sentence:
  software chooses the moment, the model writes the program. An answer whose value came from the run is guided by software. The
  2026-11-25 ruling on a block forced open with a sentence stands (a hint, a profile option only).
- **A verified candidate may close the thinking** (developer, 2026-11-26). When software's exact check says the value the model
  reached satisfies the question's conditions, MIP may close the thinking so the model answers with its own value: class the
  model's own, the close counted as a touch.
- **MIP-Syntax may ban, after `</think>`, the tokens that make a structure unparseable** (developer, 2026-12-03, answering the question the
  modules plan asked on 2026-12-02 about the native tool call in the reply: "ได้ เฉพาะห้ามโครงสร้างที่ parse ไม่ได้", translated: "yes, only banning structure that cannot
  be parsed"). After `</think>`, in a tool call or a structured block, MIP may ban (never force, never insert) the tokens that would make it
  unparseable or break its schema; nothing is inserted, no value is steered, the final answer's text is untouched; every ban is counted and
  re-checked by an independent parser, and it is measured as its own arm against control under the usual gates. **This amends the
  2026-11-29 "nothing is steered after `</think>`" for this one case only** (modules plan, ruling 14; SY5's ban-only form).
- **After `</think>`, MIP may ban the tokens of a value proven false, nothing else** (developer, 2026-12-04, a dialog answer: "ได้
  ห้ามเฉพาะค่าที่พิสูจน์แล้วว่าผิด", translated: "yes, ban only the value proven false"). After `</think>`, where the reply writes the
  answer value, MIP may ban (never force, never insert) the tokens that would spell a value software's exact check proved false (for
  the Python mini-sandbox: a program output that is not the box value by the set's `==`); nothing is inserted, no value is steered,
  the box value is never banned. It extends ruling 14 to values proven false and amends its "no value is steered, the final answer's
  text is untouched" for this one case only; no close, no write, no steered fact after `</think>` still holds. Measured as its own
  arm against its reference under the usual gates; a right answer turned wrong by it is the finding that stops it (modules plan,
  ruling 15; PY4e, `--code-ban`).
- **A path proved false may be named false, with its reason** (developer, 2026-11-26: "not only telling the model: intervene on
  the next tokens once this path is caught wrong ... better still, insert the reason why it is wrong"). When a candidate or a line
  is proved false by an exact check, MIP may step back and insert, in the thinking only, a line that says the path is wrong, with
  the reason. The reason is always a fact software computed and can check again: the question's condition that fails, with both
  sides' values, or the first false line with its two values. The line never names a method and never states the right value.
  Only where the check is exact (never on "unknown", never where the notation has two readings); every such line is counted and
  its facts checked again independently. **This amends "No inserted notes or invitations" for this one case.** The developer ruled
  (2026-11-26) that it belongs to MIP's approach (next bullet); in the first measurement of each variant (silent, the fact alone,
  the fact with the sentence) its answers are still reported as their own arm beside the arm without it, so its effect can be told
  apart: a variant that turns a right answer wrong is not adopted; if the fact alone does as well as the fact with the sentence,
  the fact alone is the General Style's and the sentence a profile option; otherwise the sentence is adopted with it, every use
  counted. Where software knows the right value, it steers that value as before; the line that names a path false is for where
  software knows only that the value is false.
  Each of the three is still a mechanism under the usual gates (simulation, fork test, per class); master plan G11-G13.
- **Software together with reasoning of a human kind** (developer, 2026-11-26: "the goal is software plus the reasoning of a human
  kind that an LLM can do; so work where software can intervene during the thinking, so that the thinking goes the right way,
  counts as allowed"). An intervention in the thinking that rests on something software computed or checked exactly (a value, a
  verified candidate, a path proved false with its reason, the moment to open the Sandbox) is inside MIP's aim. What does not
  change: software acts only in the thinking and never writes the final answer; it never acts on "unknown" or on a notation with
  two readings; it does not name a method or advise beyond what its check shows; every act is counted, its facts checked again
  independently, and its answers reported by class.
- **The two parts cover each other's weakness** (developer, 2026-11-26: "our work is to merge software into the model at the
  deepest level, so the two support each other and cover each other's weak points: an LLM can reason but can reason wrongly;
  software cannot think for itself but can be used, and its value comes out the same every time"). The plan is organised by the
  points where the two exchange, in both directions: what the model gives software (the question put into symbols, the choice of
  what to compute, a program, a candidate) and what software gives the model (a value, a verdict of true, false with its reason,
  or unknown, a memory of what was verified that never changes, the moment to act). A mechanism says which exchange it serves
  ([mutual-support plan](docs/plans/2026-11-26-mutual-support-plan.md)).
- **What software can do at once, software does; who writes the answer is no longer a restriction** (developer, 2026-11-26: "we no
  longer care whether software writes it: a part software can do at once, which is always faster, needs no reasoning by the LLM,
  for example a question that comes as `1/2 = ?` or `12 + 32 = ?`; our goal is the merge of software and LLM, which gives the best
  result; our aim is not only to make the LLM better but to have the two support each other"). So: a question that is one fixed
  computation software reads exactly may be answered by software at once, with no thinking; a value the model reached in its
  thinking and software verified exactly against the question may be written as the final answer by software; an answer the
  model wrote that software proves false may be sent back to the thinking with the reason. This withdraws "nothing writes the
  final answer for the model", "steer never in the final answer" and the ban on `--exact-answer` as restrictions. What stays
  (confirmed by the developer, 2026-11-29, as the aim, next bullet): the result reported is the
  system's (model + MIP), never called the model's; every answer still carries its class (the model's own, guided by software,
  written by software, the last split into "the model's verified value" and "software's own computation") as a diagnostic of
  which part did what, not as a limit; software writes an answer only on an exact reading or an exact check (never on
  "unknown", never on a notation or a question with two readings, never on a check against the model's own setup alone); a
  wrong answer written by software is the one finding that stops the mechanism.
- **The system's result is the aim, not a caveat** (developer, 2026-11-29: "that is the result of the idea of merging software
  into the LLM at the deepest level without overfitting the test sets, under the new direction where the two parts support each
  other; so do not tell me again that it is not the LLM alone"). A gain of the system (model + MIP) over control is the result the
  work is for. Report it as the result, with its build label and its answer classes as data; never present "not the LLM alone",
  "mostly guided by software" or "written by software" as a limitation, a footnote or a reason to discount it. The labels and
  classes stay in every record (they say which part did what); only the framing as a weakness is out.
- **The direction of testing that the 2026-11-26 rulings opened** (developer, 2026-11-29: "the new idea unlocked the frame and
  produced the new line of testing"). Lifting "who writes the answer" as a restriction lets every mechanism be measured for what
  the merged system does at its point. The testing therefore runs, per point MIP means to fix:
  1. a first pass of control on each set finds where the plain model falls short (its stuck, its slips, its wrong values);
  2. every question is split by a hash fixed before anything is read: one half for the arms, one half kept for the final;
  3. each arm runs where control (or, for an arm that sits on the stack, the stack) leaves room at the point the arm fixes,
     paired on the same card, rows and seeds; an arm or a set with no room is measured apart on a set chosen for that point
     (more rows of the family where the reference still fails, or a fork test at the act), never dropped;
  4. an arm that turns more right answers wrong than it fixes is stopped; one that leads beyond noise (a lead of at least 2,
     one-sided sign test p < 0.05, rule and reader) is kept;
  5. the best config is chosen from the arm half only, then confirmed on the final half and a fresh set nobody has read.
  How much each mechanism helps is what this measures; whether the merged system helps is not the open question. An agent on
  this project keeps to this line: it reports which arms passed, which had no room and were measured apart, and which are not
  yet measured, and it does not reopen the framing.
- **The model may be led to write its mathematics in a form MIP reads** (developer, 2026-11-26, to widen coverage without
  training, for every model). Allowed in the General Style: a system line that states only a writing convention (a relation
  per line in LaTeX, an unknown introduced as `Let $x$ = ...`, a candidate stated as `$x = v$`), naming no method and no kind
  of question; labelled lines that software opens at a moment it chooses and the model fills (a setup line, a candidate line),
  with software's reply on a labelled line too, the label being the only forced tokens; a bias toward a canonical notation
  where the model chooses between equivalent notations. A LoRA for the same end is a profile option. The gate, since a form
  the model was not trained on may cost right answers ("never lower the model's ability"): against a paired control, no right
  answer turned wrong beyond noise, and the readers' coverage on the thinking reported beside it.
- **The rule of voice: no intervention reads as someone outside telling the model; every one reads as the model wrote it
  itself** (developer, 2026-11-26: "write it as a rule: an intervention must not be in words like a person outside telling it,
  but in words as if the LLM wrote them itself"). It holds for every token MIP puts into the stream, in every arm, old
  mechanisms and new: a steered value, a check, a closing line, a loop close, an answer close, the writing convention, the
  opening of a block. Forbidden in the text of an intervention: the second person addressed to the model, an instruction or
  advice ("try", "you should", "note that"), a statement about the model or about software ("the system", "MIP", "this value is
  verified"), a tag, bracket or label that marks the tokens as put in. Required: the first person or plain mathematics, in the
  manner and notation of the answer in hand (taken from the model's own earlier lines where it can be), continuing the line of
  thought so the text before and after reads as one writer. Which tokens software put is known from the record, never from the
  text. Every fixed string a mechanism can put is listed in one place with a test that checks it against this rule; a mechanism
  whose text breaks it is outside the General Style until rewritten (a comparison arm may keep an outside sentence, labelled so).
  The reply of a tool the model called is the tool's turn, not an intervention, and stays plain.
- **An intervention is written as the model's own thinking, not as a voice from outside** (developer, 2026-11-26: "the
  mechanism I mean is not an insertion as if someone came and told it, but an intervention on the token stream, as if the model
  itself thought it was wrong"; and for the form MIP reads: either correct the stream directly, or intervene before the model
  starts to write, as its own "I will write in the form ... through all the thinking"). So: where a path is proved false, MIP
  steers the opening of a check in the model's own manner (taken, where it can be, from how this model opened a check earlier in
  the same answer), software steers the computed values of that check, and the model draws the conclusion itself; a fixed
  sentence in software's voice ("this path is wrong; another is to be tried") is not the General Style's (it is the measured
  kind that drew re-checks; kept only as a comparison arm). The writing convention is likewise steered inside the thinking, in
  the first person at its start, or by shaping the model's first relation lines so that it goes on in the same form; a system
  line is the comparison, not the default. No tag, bracket or label marks software's tokens in the text; the record marks them.
- **Rulings of 2026-11-26 on the open questions** (the developer agreed to the master agent's recommendations): software may
  solve what the model's own setup states and steer the solution into the thinking, never writing it as the answer; a
  contradiction with the model's own setup may be stepped back on, with its reason; a correctly rounded decimal or an integer
  part against the verified value is "unknown", not false; at one step the order is: the write of a verified value, the step
  back on a path proved false, a steered value, a loop close; a one-step ban of the token that starts another round of an exact
  cycle is allowed (L18); one stage of model-written code runs on the next VM, last in the session, the fence alone; no cap on
  an answer's tokens (the stage budget and the loop kinds handle a runaway answer); hints that name a method stay out.
- **Every intervention is in MIP's token stream; no hints at all** (developer, 2026-11-26: "every intervention is done in MIP's
  token stream; we use no hints at all, because they were shown to make things worse and give poor results"). The evidence on
  record: a source note ` (exact)` drew re-checks 22-24 points more often; a fixed sentence (`This value is exact and final.`) 27-35
  points more; settle lines ended 6-8 of 49 loops against 31 for the close alone. A hint is any text that reads as advice, an
  instruction, a method's name or a note from outside (a system line that guides, a fixed sentence in software's voice, a block
  forced open with a sentence, a note on a value). No hint is adopted into the General Style or any profile. Session 3 keeps the
  hint variants once more, only as labelled comparison arms, to re-test in the current configuration what the older evidence
  showed (`--write-convention system` as p6, `--wrong-path sentence`); after it is read the hint flags are cut from the code for
  good (master plan T26), unless a hint arm beats its token-stream twin beyond noise, which is reported to the developer first.
  This supersedes every earlier "kept as a profile option" or "comparison arm" for a hint. **Not a hint** (developer, 2026-11-26):
  a line that only states that a tool exists and how it is called, saying nothing of when to use it, for which question, or what
  to compute (the Sandbox's `PYTHON_TOOL_PLAIN` in the model's own tool format, `AVAILABLE_FENCE`); it describes the environment, as
  the tool section of a chat template does. Where MIP itself chooses the moment, it does so in the token stream (the fence opened
  alone, `--sandbox-open`), which is the form this rule prefers.
- **A derivation software computed is steered, not hinted** (developer, 2026-11-26: "what we do is not a hint but steering the
  token stream so the model decodes the method software computed"). Where software has solved the question (a question it reads,
  or a restatement it proves equivalent to the question, master plan X12), MIP may steer the computed derivation into the thinking
  as plain mathematics in the model's own voice (rule of voice): each line an equation software computed and checks again
  (`$3x + 5 = 11$`, `$3x = 6$`, `$x = 2$`), no method's name, no advice, no word about software; then a close licensed by the trust
  gate. The derivation before the close keeps the answer turn from drifting (5 of 6 wrong arm-A answers of frozen10 followed a
  loop close). Where the restatement is only the model's own setup, the derivation may be steered but nothing closes or writes.
  Measured first as its own arm against control (no right answer turned wrong); an outside review before any act rests on it.
- **A check against the model's own setup is not a check against the question** (developer, 2026-11-26). Software may read the
  lines where the model puts the question into symbols and check what follows against them: such a verdict may name a
  contradiction (with its reason) and may be kept as memory, but it never closes the thinking and is never reported as
  "verified"; a close needs a check against the question itself.
- **Deep, and still for every model and easy to plug in** (developer, 2026-11-26: "even with the aim of a deep merge it must
  still work with every model and be as easy to integrate as our design is now"). The base works on a model with no training of
  its own; a fine-tune (LoRA) is a profile option, reported apart. A new mechanism adds no hook to the engine beyond the channel
  (tokens in; force, ban and bias out; a continuation from a cut text) and must work with no optional signal. What depends on the
  model (tokenizer, chat template, thinking marks, the tool format) is read from the model's own data, never written per model
  name; readers are built from mathematical notation and tried on text that is not the 4B's. Before it is built, a mechanism
  states: the engine points it uses, what in it depends on the model and where that is read from, and what it does when the
  optional signals are absent.
- **The CUDAMathBackend is MIP's main computer, the Python MathBackend the reference and fallback, developed beside it** (the developer,
  2026-11-12: so MIP's work does not take the CPU the developer uses). Runs set `MIP_EXPR_DEVICE=cuda`; a new operation is built in
  Python first, as the reference the CUDA path must match byte for byte ([compute](docs/compute.md#cudamathbackend)).
- **Software computes, the model reasons** (developer, 2026-11-06). Every calculation software can do in the model's place is
  covered, or software is extended until it can: decimals, pi, roots, mod residues, column digits, quotient and remainder. The
  model analyses the question and forms hypotheses.
- **Never lower the model's ability; add to it** (2026-11-02). A change that loses right answers fails, whatever it saves. More
  tokens are accepted where they buy right answers; a rule that saves tokens by cutting reasoning short is out. One exception (developer,
  2026-11-15): a fixed computation, below.
- **Order of models** (2026-11-08, amended 2026-12-01): Qwen3.5-4B first, until MIP is finished across its scope (mathematics, then coding through the Sandbox, then other software), then other models (developer, 2026-12-01, translated from the Thai: "we finish MIP across its scope first, then measure on other models"). A small model has the most headroom, so it shows fastest whether the software works. On a large model expect tokens and
  time, not accuracy (2026-11-01).
- **Loops are of several kinds; each kind gets its own handling** (developer, 2026-11-10). Never one closer applied to every loop
  in the hope it helps all of them. What the model repeats decides the action: a true equation re-checked, a doubt about how the
  question reads, a form choice for a value already found, a factor search, a token run, a contradiction in a hard problem
  ([decide layer](docs/plans/2026-11-10-decide-layer-design.md)). The settle lines and the closes are paired per kind, not
  substituted for each other: on round 9's loops a settle line alone ended 6 of 38 and today's close alone 26 of 38
  ([settle adoption](docs/plans/2026-11-10-settle-adoption-plan.md)). A new loop rule says which kind it handles, and is measured
  per kind.
- **Detectors work together; each covers another's blind spot** (developer, 2026-11-10). The text readers (the `=` stop, the
  question reader, the loop shapes) see only what is already written; the drafter's draft tokens and the MoE router see what is
  coming. Full effect needs them combined, not one picked as best. **Hidden-state probes are dropped** (developer, 2026-11-25: troublesome
  and not effective enough); the signals ahead of the text are the drafter's draft tokens, the MoE router and the token probabilities the
  channel hands MIP. **Not yet used:** the reading of the drafter (MTP draft) as a signal (the engine only drops drafts after a put), and the
  MoE router live (offline only: 83 % at k = 2 on Qwen3.6); the router is the next step, with the move to Qwen3.6-35B-A3B.
  **The engine's seven points** (developer, 2026-11-25: "Do the seven detection points as proposed. The MoE router will be used too,
  on one condition: only for MoE LLMs."): MIP reads (1) the tokenizer and chat template, (2) the logits before the sampler, (3) the
  sampler chain, (4) the slot and KV state, (5) the finish reason, (6) the drafter, (7) the MoE router, used as a signal only on a
  mixture-of-experts model (detected from the model's metadata, never by name); never a hidden state ([master plan](docs/plans/2026-11-25-math-master-plan.md) S14-S17).
- **Narrow coverage is still coverage** (developer, 2026-11-24): mathematics has many branches and the aim is to cover as many as
  possible. A mechanism that reaches only one kind of case (one family, a small denominator) is still built, because the case
  can occur and it is mathematics. Small reach is never the reason to drop it. It is still built from the case's statement, not
  from the set's rows, and its reach is reported per family.
- **A detector is judged inside its own condition** (developer, 2026-11-10). Silence on a case that is not its condition is not a
  miss (the question reader is for questions that state a computation). Each detector reports coverage inside its condition,
  precision from a stratified read sample, and fires outside it (0 for a detector that puts text); the set is judged by the union.
- **Every built mechanism has a status in the arm being run:** on; off with the measured reason; or queued with its slot
  ([detection coverage plan](docs/plans/2026-11-10-detection-coverage-plan.md), section 4). Define a round's arm against that
  table. The question reader was off in round 9 with no reason recorded, which is what this rule prevents.
- **Nothing reads or writes the model's hidden state** (developer, 2026-11-25: "cut the whole group"). Cut: the residual probes, the readiness classifier and head, activation observation, the output mapper, the controller assembly, the adapter artifact and `igc_prefix_probe`, the residual read and write probes, SEAL steering (`--seal`), `hidpos_probe.py`. Reasons: they need a head trained per model and an engine that exposes activations, which a module any engine plugs in cannot assume; writing the residual cannot be checked exactly; none passed its gate; the token stream and token probabilities give what the residual read gave. What stays: the token stream, the token probabilities, the drafter's draft, the MoE router on MoE models only, and the LoRA fine-tune for block use.
- **What the developer most wants to see:** the output steering what the model does afterwards, like a guideline that is always
  there. A guideline is only as good as what was detected, so detection coverage comes first.

## The General Style first, no tuning to the test

The developer, 2026-11-06 (#19): develop the General Style first, model profiles later, and make it as good as possible
**without tuning the software toward the exam**.

- **A put must be true under every reading of the `=`** (`16807 ≡ 7`, `6 rem 1`, `144.6666...`). The form is chosen by the
  semantics of the notation, never by which form a model wrote most often in a set.
- **A new rule is justified by mathematics or notation,** never by "this set's model wrote X 70 % of the time".
- **Never report software's answer as the model's** (developer, 2026-11-11). (Amended 2026-11-26, "What software can do at once, software does": software may write the final answer; what stays is the label.) A mechanism may compute, quote or check, but the
  answer is the model's: nothing writes or rewrites the final answer for it. A mechanism that does (`--exact-answer`, withdrawn:
  ERRATA MR-35 to MR-37) stays off, outside every arm, and any number with it is reported as answers software wrote. Count, for
  every arm, the answers whose final value was put by software.
- **A fixed computation is software's, not the model's to reason out** (developer, 2026-11-12): "there is no reason for the model to
  reason it out itself when software already can". A question that is one fixed computation in symbols (`2 x 240`) is computed by
  software and steered straight into the thinking (the model writes `2 x 240 = 480` under the channel); the model writes the final
  answer itself. Such answers are counted and reported apart from the rest. **The thinking may be closed right after the value**
  (developer, 2026-11-15: "the answer is already right; there is no need to think on and spend compute"; `--question-close`; measured
  2026-11-15: 3 right -> wrong of 20 pairs, so off): an exception to the 2026-11-02 rule above and to the 2026-11-12 wording "the thinking is not closed for it". Only a
  question the reader reads as one fixed computation with no requested form (`Round to 2 decimal places`, `as a mixed number` read
  nothing); its answers are reported as computed by software, and it passes only with 0 right -> wrong (rule and reader) and fewer
  tokens in all, the final answer's included. (Developer, 2026-11-29, the latest rulings stand: a fixed computation answered at once
  is `--system-route`'s (a), 2026-11-26; `--question-close` stays off.)
- **Three classes of answer, never pooled** (developer, 2026-11-25). Every arm reports its answers, and its right answers, in three
  classes: **the model's own** (software steered or put no value that the final answer states); **guided by software** (the model
  wrote the final answer itself, and its value is one software steered or put in the thinking: the fixed-question line, a closing
  line, a value at an `=`); **written by software** (software chose or wrote the value in the final answer: `--verified-close`,
  `--exact-answer`). A gain is stated per class. An answer whose thinking software touched without giving the final value is the
  model's own, with its touches counted as before. An answer whose value came from a run of the model's own program is guided by
  software: software computed the value (developer, 2026-11-25).
- **Fix the case the structure allows, never the test set** (developer, 2026-11-11). A test set is a magnifying glass that finds
  cases where the model can fail; the fix targets the case as it can arise from the structure of the task, the question or the
  model's output, wherever it occurs, in another set of the same kind or in real use. A fix that moves a set's score because it
  matches that set's wording, module or gold format is tuning, not a fix. For every failure pattern
  ([`docs/failures.md`](docs/failures.md), "How a pattern is fixed"):
  1. state the case in words with no module name, set wording or row id;
  2. build the detector from that statement, not from the rows that showed it;
  3. test it on wordings or sets it was not written from (a list fixed before the run), and report its reach per family;
  4. count evidence by distinct questions, not answers;
  5. measure the gain on rows it was not built from, with 0 right -> wrong.

  The first check (D19): `--exact-answer`'s reader saw "one computation" in 80 of 80 DeepMind questions and in 0 of 80 asked
  `{e} = ?` or `Can you calculate {e} for me?`; widened from the case's statement, it read 8 new wordings and LaTeX 80 of 80,
  10 meaning-changing wordings 0 of 80, MATH-500 6 reads all gold, GSM8K 0 of 1,319.
- **Development sets find bugs and gaps; they do not set thresholds.** Measure on a frozen fresh set (H3), read only after the
  run; never change rules by fitting H3.
- **Every new put form is judged by agreement with the value the model writes next,** on traces it was not written from (in and
  out of sample). A wrong value in the middle of a derivation misleads more than no value: in-sample rules looked clean (11
  differ) until out of sample showed 207. Expanding products and substituting a value set on the same line were measured and
  are not built.
- **The plain value for every model** (2026-11-08). A source note such as ` (exact)` drew re-checks on the 4B; revisit only if a
  General Style run on another model shows distrust (doubt rate after a put, `scripts/put_reject.py`).
- **Profiles are a layer on the General base,** after the General Style is measured alone. A profile only picks which of the true
  forms to write first, or which refusal to lift; it never writes a false equation. Tune per family from that family's traces,
  split by question into tune and check sets; keep an override only if it gains on the check set and on another member of the
  family; record its support count.

## Simulate until the system works at its best before using the NVIDIA A100 (developer, 2026-11-07)

"Before using the NVIDIA A100, run the simulation until the system works as well as it can; only then use the A100, because the
A100 can only be used for a limited time." The A100 runs on Colab compute units, so an hour lost to a bug is an hour no test gets.

- **The simulation comes first, every time.** Replay the stored traces with `tools/igc/sim_replay.py` (`--recorded` for an arm's
  own traces) with the mechanism added. It shows where the mechanism acts, on how many cut answers out of how many, and whether it
  ever acts on a right answer.
- **The gate, and then go.** The A100 is used when all of these hold: zero misreads in the replay; no act on a right answer, or
  every such act read and understood; every test passing; and `vllm_refused` 0 in the replay's summary. Once they hold, go: the
  questions left are the A100's, and polishing past the gate spends time the simulation cannot turn into an answer. A result that
  still needs a fix is fixed and simulated again here.
- **Read every intervention that is not the model's own value** before asking for the A100: each must be a slip of the model with
  software's value right, never a misread, crash or hang. Report the count (misreads / interventions) when asking (2026-11-06:
  the replay found 6 false corrections of 6 that the unit tests missed, #18).
- **The simulation must also catch what the A100's engine refuses.** A replay does not build a vLLM request, so it cannot see
  vLLM's own limits: on 2026-11-07 a logit bias of 1,106 tokens (vLLM's cap is 1,024) killed all four arms of a round within
  minutes (#19). Every request the replay asks is checked against vLLM's known limits (`tir4b.vllm_refusal`, counted as
  `vllm_refused`), and a newly met limit is added there first.
- **A short smoke run before the full run.** Start the queue on 1-2 rows for about 5 minutes and read the log: the engine is
  alive, the mechanism fired, nothing was refused. Then run the rest.
- **The A100 answers only what a simulation cannot:** what the model writes after a mechanism acts. Give it the smallest set of
  rows that answers that, and stop it the moment the question has an answer.
- **Compute units.** Check the balance and tell the developer before opening a VM; stop the VM the moment the round ends. An idle
  VM burns units no test gets.
- **One Colab session carries every test that is ready** (developer, 2026-11-25; a main rule for every use of Colab, on the L4 and on
  the A100 alike). A session pays for its setup (the VM's start, the build, the model's download) before any answer is generated, so
  tests run apart pay it again each time. Before a VM is opened, list every live test that is ready or can be made ready on the PC
  first (a smoke, Gate 1 of a changed patch, fork tests, a probe, a development run) and run them in the same session, in stages:
  the cheapest and the one that can stop the rest first, each stage starting only if the one before passed, results pulled as each
  stage ends. A session for one test alone is opened only when nothing else is ready and waiting would hold the work up; the
  nine-item report names every stage of the session, what was left out and why. Build once per session and reuse the binaries;
  keep the session's limits (minutes and compute units) for the whole session, and stop the VM when the last stage ends.
- **The accelerator is chosen by calculation, before every session** (developer, 2026-11-25). Do not default to the L4 or to the
  A100: compute, for each card Colab offers that can run the job (T4, L4, A100, others), the session's cost in compute units =
  the card's rate per hour x (setup time + generated tokens / the card's total tokens per second at the number of slots the job
  can fill), and take the cheapest that fits. A large job can fill many slots, and a bigger card serves more slots at once, so the
  A100 can cost fewer units per answer than the L4 although it costs more per hour; a small job (a smoke, a few answers in flight)
  cannot fill it and belongs on the smaller card. What must hold for a card to count: the model and the KV cache of every answer in
  flight fit its memory at full context; the build is one the result's label allows (the W4A8 build is sm_89: a card of another
  architecture is another environment, labelled so and never pooled); the VM's CPU serves MIP's host work for that many answers.
  Use measured numbers (the rate from `colab usage` while a VM is active, tokens per second from a sweep on that card and engine);
  a card with no measurement gets a short speed probe as the first stage of the session it would serve, never a session of its own.
  The nine-item report shows the calculation for each card considered (item 6) and the expected units (item 5).

## The cycle with LANTA (developer, 2026-12-15)

"นำ Lanta เข้ามาในวงจรและใช้ Colab เมื่อรีบ ไม่อยากใช้ SHr และ PC ไม่ว่างเท่านั้น | การใช้ Lanta จะต้องรอคิวดังนั้นส่วนที่ต้องการ การพัฒนาและทดสอบเป็น loop เร็วๆให้ใช้ PC หรือ Colab เช่น L4 แทน ถ้าเริ่มมั่นคงหรือดีพอแล้วก็ส่งไป Benchmark บน Lanta" (translated: "bring LANTA into the cycle, and use Colab only when in a hurry, not wanting to spend SHr, and the PC is not free | LANTA means waiting in a queue, so the parts that need development and testing in a fast loop use the PC, or Colab such as the L4, instead; once something is stable or good enough, send it to LANTA for the benchmark"). The developer's view the same day: LANTA's free partitions (A100 only, no SHr) beat the PC (much slower) and Colab
(compute units); the paid SHr partitions are kept for the final benchmark results. So the order of a piece of work is:

1. **Simulation** (replay, unit tests) on the PC, as before.
2. **Fast loop on the PC layer** (development, smoke runs, pilots, fork tests: anything that is run, read and changed within
   hours). The PC layer's rules stand unchanged (one locked config, both arms on one card, the nine-item report, the advisor).
3. **Colab only when all three hold:** the work is in a hurry, spending LANTA SHr is not wanted, and the PC is not free. Then
   the card is still chosen by calculation (the L4 first), one session carries every ready test, as before. Colab's use is that
   it has no queue and the L4 costs few units; **when the job needs an A100, LANTA is considered first** (developer, same day).
4. **Benchmark on LANTA** once a mechanism is stable or good enough: whole-suite and paired measurements, the confirmation
   rounds the rules above send to Colab, and the cross-model phase (Q10). Default partition: the free `gpu-limited`; the paid
   `gpu` partition (SHr) only for a final benchmark result, with the developer's OK for that job. LANTA queues, so it is never
   the fast loop. Its results carry `... · LANTA A100` and are never pooled with the PC layer or Colab.
   - **"Stable or good enough"** means the PC layer's pass rule: a lead of at least 2 over the reference, one-sided sign test
     p < 0.05, on the rule score and the API reader both. The LANTA benchmark then runs on a set nobody has read.
   - **Before a LANTA result is read, the environment is checked:** the same model build on LANTA's A100 (sm_80) against the
     PC layer, greedy tokens compared on the same questions (as the two PC cards were, 2026-11-08). Identical: one model in two
     places. Not identical: LANTA is another environment, reported apart, and a difference between PC and LANTA results is not
     read as the mechanism's until that is settled.

Developer, same day, on the master agent's three points: "Colab มันไม่ต้องรอคิวไงและ L4 ใช้ CU น้อย แต่ถ้าจะใช้ A100 ให้พิจารณาเลือก Lanta ก่อนเป็นอย่างแรก | 2.ก็ต้องทำแบบนั้นอยู่แล้วปะ | 3.ตามนั้น" (translated: "Colab has no queue, and the L4 uses few CU; but if an A100 is to be used, consider LANTA first | 2. that has to be done anyway | 3. agreed").

This amends every rule above that sends a confirmation or a benchmark to Colab ("Simulate until ...", "The PC layer", "One
Colab session carries every test that is ready", CLAUDE.md rules 1, 1b, 1b2, 1c): LANTA takes that role; Colab stays as the
fallback of step 3. A measurement round in progress finishes where it started (its arms stay on one card).

**Tests may run on LANTA's free partitions instead of the PC** (developer, 2026-12-15: "คุณสามารถใช้ Lanta ที่ไม่ใช้ SHr ในการทดสอบแทน PC ได้ บันทึกไว้ด้วย", translated: "you may use
LANTA's no-SHr part for testing instead of the PC; record it"). Any test the PC layer would run (smoke, pilot, fork test, first
pass, development run) may go to a free partition (`gpu-limited`, billing 0, checked live before each submit) when that is
faster or the PC is busy; no developer OK, still the advisor, the nine-item report and the ledger. What still holds: a paired
comparison keeps both arms (and its reference) in one environment, so arms that ran on LANTA are compared only with arms on
LANTA; the greedy parity of 2026-12-15 was NOT_IDENTICAL (results/lanta/parity-2026-12-15), so LANTA results carry
`· LANTA A100` and are never pooled with the PC layer; a round in progress finishes where it started; model-written code
there only once the work has come through the cycle's stages; the API reader stays on the PC (records are copied back).
**LANTA free is the default for the remaining tests** (developer, 2026-12-15: "ถ้า lanta free จองแล้วได้ไวขนาดนี้ ให้การทดสอบที่เหลือใช้งานบน lanta ให้หมดเลยได้ไหม", translated: "if LANTA free books this fast, can all the remaining tests run on LANTA?"; answered yes): every test still to run (unit suite, smoke, fork stage, first passes, pilots) goes to a free partition by default, the PC only for what LANTA cannot do (the API reader, a step that needs the PC's own build or environment, or a round already running there). The queue is read before each submit (`squeue --start`, `sbatch --test-only`), never assumed fast (on 2026-12-15 six jobs waited from 21 s to 34 min with gpu-limited full and 576 pending); `--test-only`'s start time is an upper bound, not the wait (the same evening it said 04:22 and 00:11 and the jobs started at once); a job longer than the 1-day limit is split; a fork on stage-1 text from the PC is labelled `· LANTA A100 (PC text to cut)`, both its arms and its reference on LANTA. **When the LANTA login needs a new 2FA code and the developer is not at the screen, switch to the PC first** (developer, 2026-12-16: "เขียน claude และ agent ด้วยว่าเราจะเริ่มใช้ lanta มากขึ้นตามแผน แต่ถ้าผมไม่อยู่หน้าจอใส่ 2FA ไม่ได้ให้สลับมาใช้ PC ก่อน", translated: "write in the claude and agent files that we will use LANTA more, as planned, but if I am not at the screen to enter the 2FA, switch to the PC first"). LANTA use grows as planned. When the ssh session has dropped and only the developer can type the Authenticator code, the agent does not wait for it and never gets around it. Work that can run on the PC layer goes there under the PC rules (heavy queue, DKV first, the advisor, the nine-item report). A paired comparison still never crosses environments: a round in progress on LANTA waits for the login and is not continued on the PC. The agent asks for the code when the developer is back. **PC results are replicated on LANTA to confirm the trend** (developer, 2026-12-16: "ก็ให้ทำการทดสอบบน Lanta ใหม่ไงเพื่อยืนยันว่าเป็นแนวโน้มเดียวกัน อ้างอิงกันได้ แต่ใครมันจะเอาผลมารวมกันหละ", translated: "then rerun the tests on LANTA to confirm it is the same trend, so they can reference each other; who would pool the results anyway?"). Each PC-layer result the catalog presents as current is rerun on LANTA free with the same rows, seeds and flags, and the round's own client tree if it speaks to LANTA's server, else both arms at one current tree, stated in the record (amended 2026-12-16: the PC's frozen client trees predate LANTA's server build by a commit; a smoke of one row shows which; [record](results/lanta/replication-2026-12-16/README.md)), so only the environment changes; its arm and reference both run on LANTA; the criterion is fixed before the run (the sign of the lead, then the pass rule, rule and reader). It is labelled a replication (the rows were already read), not a new frozen measurement, and is read beside the PC result as a reference. The label stays in the records; reports to the developer do not repeat that results are not pooled.

## LANTA: the lanta skill is mandatory (developer, 2026-12-15)

"เขียน skill การใช้งาน Lanta ด้วยแล้วบังคับใช้ทั้งใน MIP และ DKV" (translated: "write a skill for using LANTA and enforce it in
both MIP and DKV"). Any work on the LANTA supercomputer (ThaiSC, project pc701123, 108 SHr shared with DKV) loads the `lanta`
skill first (source of truth: the public repo https://github.com/xenodeve/Lanta-skill, `skills/lanta/`, installed on this PC as a junction at `~/.agents/skills/lanta` and `~/.claude/skills/lanta`; developer, 2026-12-15; Claude Code: skill `lanta`) and keeps its rules: a job on a
free partition (billing 0: `gpu-limited`, `compute-limited`, `memory-limited`) needs no OK (developer, 2026-12-15: "ถ้าฝั่ง Lanta
ใช้งานในส่วนไม่เสีย SHr ได้โดยไม่ต้องรอผมอนุมัติ"), but still the advisor, the nine-item report, the ledger and a `billing=0`
check while it pends; a job that costs SHr needs the developer's OK for that job (with the expected SHr); never open, print
or commit the local password file (named in `~/.lanta/LOCAL.md`); never get around the OTP (no passwordless key); every job written in
`/project/pc701123-mipdkv/ledger.tsv` and in `results/lanta/`; the API reader and its key stay on this PC; model-written code runs there normally once the work has come through the cycle's stages to LANTA (developer, 2026-12-15). MIP writes only under
`/project/pc701123-mipdkv/mip/` (plus the shared `models/` and the ledger). Every LANTA result is labelled `... · LANTA A100`
and never pooled with the PC layer or Colab. The machine's measured facts: `results/lanta/login-survey-2026-12-15.md`.

## The PC layer: between the simulation and the A100 (developer, 2026-11-08)

The order of a test is **simulation → PC layer → Colab**. The PC layer is the developer's own RTX 5060 Ti and RTX 4070 Super running
**Qwen3.5-4B NVFP4 (AxionML, ModelOpt) as W4A8** on llama-server. It is the first place the model writes after a mechanism acts, and
what it is for:

- **Test the project's hypothesis and the concept,** as a reference, not as the measured result. The A100 (bf16 on vLLM) stays the
  result.
- **A confirmation layer before Colab:** a round goes to Colab only when the PC layer shows the gain. **If the General arm gets
  more answers right than control, beyond noise, go on to the Colab confirmation. If it does not, or the difference is at noise
  level, review the method before any Colab time.** **The confirmation on Colab waits until the NVFP4 work is finished** (developer, 2026-12-01, translated from the Thai: "hold the confirmation on the A100 for now; we finish NVFP4 completely first, then test for real in one session to save CU (the other MIP modules included); but honestly the A100 is not needed, it is not worth it, as we have proved; the L4 is probably the most worth it in this case? that I don't know"): then one Colab session carries every ready MIP module, on the card chosen by calculation (the L4 measured cheaper: 3.95 against 9.12 CU per million tokens, [session 3 plan](docs/plans/2026-11-26-colab-session3-plan.md) 0b). Noise level, until an A/A of the PC layer exists: a one-sided sign test over the (row, sample) pairs
  where only one arm is right, p < 0.05, on the rule score and on the API reader's corrected score both; anything weaker is noise.
- **A record of the system in a normal user's environment:** consumer cards, Windows, a 4-bit model. Each environment is another
  sample, so a result is read per environment and side by side, never pooled into the A100's numbers.

Why NVFP4 matters here (developer, 2026-11-09):

- **It is the hardest test the software meets.** A 4-bit model slips and loops more than bf16: on round 9's frozen rows the plain
  arm was cut by the repeat check on 29 and 38 of 104 answers per half. The anti-loop closers and the inline values meet their
  heaviest cases here, first, before any A100 time. What holds on NVFP4 is expected to hold on a model that loops less; what breaks
  here breaks early and cheaply.
- **Its result has its own weight.** People run 4-bit models on gaming cards; a gain measured here is the gain such a user gets,
  not only an estimate of the A100's. Report it as that environment's result.
- **Two cautions.** (1) The size of a gain here does not carry to bf16: a model that slips more leaves software more to fix, so the
  A100 measures its own. (2) A frozen set measures once, then becomes development rows (developer, 2026-11-09: "the cases we
  would meet anyway when the test grows; we only meet them sooner"). Once its round is read, its answers may be studied and rules
  written from them; from then on it no longer counts as a measurement, and the next measurement, on the PC layer and on the A100
  both, runs on a newly drawn frozen set (`scripts/a100/frozen_rows.py`, a new seed, every id seen so far excluded). Record which
  set each round measured on and when a set turned into development rows. Round 9's `frozen9` turns into development rows after
  round 9 on the PC layer is read; MATH-500 level 5 then has 49 unused questions, enough for one more set of 40.

How it runs (scripts in `scripts/pc/`, data in `WORK`, outside the repository):

- **What this machine can run is run here first, to save Colab units** (developer, 2026-11-29: "ถ้าทำบนเครื่องได้ให้ทำก่อนเพื่อประหยัด CU"):
  a stage of a Colab session that needs no VM-only condition (model-written code outside the box, a card or build the PC lacks) runs on
  the PC layer first, both cards available, with the same nine-item report and gates; its results carry the PC layer's label and are
  never pooled with the VM's. The session then carries only what the PC cannot run.
- **One config, locked, on both cards.** llama.cpp `1deefcca3` built for **sm_89 only** (`build-w4a8.cmd`): NVFP4 then multiplies
  with q8_1 activations on both cards. A build that includes sm_120 uses FP4 activations (W4A4) on the 5060 Ti and would make the
  two cards two different models. Same GGUF, KV `q8_0`, `-c 262144 -kvu -fa on --no-cache-idle-slots`, same flags and seed. The launchers also pass
  `-cram 0 --prio 2` (no RAM prompt cache, server thread priority): proposed, faster on both cards in one run each but inside
  that run's noise, so an ABBA check decides it and adopting it into the locked config is the developer's call (`docs/benchmarks.md`).
  Checked: greedy tokens identical on the two cards (3 questions x 400 tokens, 2026-11-08). Each run writes the server's sha256 and
  arguments (`r9<half>.setup`).
- **Both arms on the same card.** The rows are split in two halves balanced by group; each card runs General and control on its
  half, so a comparison never crosses cards.
- **Every answer in flight has a slot of its own, and idle slots are never cleared** (2026-11-11). Under `-kvu`, llama-server's
  default `--cache-idle-slots` saves and clears every idle slot on each new task; tir4b asks every ~18 tokens, so answers came back
  to cleared slots and reloaded their state over PCIe: the round 10 smoke fell to 6-9 tok/s (2,068 of 2,293 slot picks by LRU),
  107 tok/s once fixed. So `--no-cache-idle-slots`, and `-np` at least the answers in flight of all arms on that server (slots cost
  no VRAM under `-kvu`). The 2026-11-08 sweep (np 4 76 tok/s, np 8 64) ran with the bug; the 2026-11-11 sweep with the fix gives
  more total for more slots and less per answer (5060 Ti: np 4 124 tok/s, 37 per slot; np 8 154, 23; `docs/benchmarks.md`), so pick
  `-np` by the run: few long answers set the length, fewer slots; many short ones, more.
  The 4070 Super is the display card: the server must leave the desktop its headroom (server about 9.2 GB measured on 2026-11-11,
  with ~2.6 GB taken by the desktop: about 0.5 GB left; nothing else heavy on that card while it runs).
- **A round on frozen rows changes no rule while it runs.** Once it is read, the set becomes development rows (above); a rule
  written from it is measured on the next frozen set, here and on the A100.

## How a test is run

- **Report the test before starting it, every time** (developer, 2026-11-11). Before any live run (a round, a probe, a targeted
  run, a smoke run), tell the developer, and start only after:
  1. **how many** questions and answers (rows x seeds x arms);
  2. **from which sets** (DeepMind modules, MATH-500, LiveBench, ... with the row file);
  3. **difficulty** (MATH level, module, or "hard / loop rows", as the set states it);
  4. **kind** (arithmetic, algebra, word problem, string, code, ...);
  5. **expected time in minutes**, with how it was estimated (the same rows' tokens and seconds in an earlier run, and the
     measured tok/s of that card and engine); say what could make it longer (another program on the PC, long answers in flight);
  6. **which graphics cards** (RTX 5060 Ti, RTX 4070 SUPER, A100) and what runs on each;
  7. **which inference engine and build** (llama.cpp sm_89 W4A8 + model file, vLLM on the A100, the Strata engine + exe);
  8. **what is tested and why:** the methods or mechanisms under test, the main purpose (the question the run answers, and what
     result would mean what), and the arms compared;
  9. **every flag of every arm, each with one line on what it does** (`--loop-close`: puts `</think>` on a thinking loop so the
     model answers; `--exact-answer`: when the question is one computation, the answer's box holds its exact value; ...), so the
     developer can see the full configuration, not only the new flag.

  Example: "22 answers = 11 rows x 2 seeds x 1 arm; DeepMind `div_big` 6 rows, `mixed_longer` 1, `mul_div_longer` 2,
  `simplify_surd` 2 (arithmetic, exact fractions and surds; the rows round 9 got wrong); about 90 min (round 9 spent 443k tokens on
  them, ~80 tok/s at np 4); RTX 5060 Ti; llama.cpp `build-w4a8` (sm_89), 4B NVFP4 W4A8."
- **Full context, every round** (2026-11-06). Never `--max-tokens`; 262,144 tokens for the 4B. A cap turns "would have answered at
  90k" and "loops forever" into the same `length` finish. Report finishes by kind (stop, loop close, stuck, length). Keep the model
  from filling the window with loop closes, not with a cap.
- **Sampled, not greedy** (2026-11-03): T 0.6 with the model card's top-p / top-k, two or more seeds per comparison, and compare an
  arm with a sampled control on the same rows and seeds. At T 0 the model never leaves its first premise.
- **Pairing.** tir4b on vLLM does not repeat an answer across runs (#21): cross-run comparisons are totals, and a control's own
  change is the noise floor. Strata's engine on the A100 gave identical text on 49 of 49 questions **greedy** (Strata-xeno#283);
  whether it repeats a **sampled** run with the same seed is not measured yet, so an A/B there is paired only once that is shown.
- **Test with the smallest run that answers the question** (2026-11-02):
  - do not pick a suite the model nearly aces;
  - run a first pass, then repeat only the misses the feature can reach (`tools/igc/select_rows.py`), with a fresh baseline on the
    same rows;
  - drop misses the feature cannot reach, and say how many and by what rule;
  - when the misses satisfy, check the trade-off on a sample of right answers: a gain on misses alone is not a claim;
  - a whole suite runs only when a whole-suite number is what is asked for.
- **Every test with a written answer also goes through the API reader** (`tools/igc/answer_check.py`). Report the rule's score, the
  reader's and the corrected one, with a per-row verdict: really right, really wrong, or scorer wrong. Read every row where they
  differ. A suite scored by its own tests (LiveCodeBench) needs no reader. **The reader runs on this PC only, never on a VM that
  runs model code, so the key stays here.**
- **A wrong scorer does not cost the run.** Records keep the raw reply: fix the scorer, score the same records again, say which
  numbers changed, and rerun only what the text cannot answer.
- **Model-written code** runs on the A100 VM by default (2026-11-08). On the developer's PC only inside the AppContainer box
  (`--box`), and only with the developer's approval for that kind of use; bare CPython on the PC never.
  **On LANTA it runs normally** once the work has come through the cycle's stages to LANTA (simulation, PC layer, the pass
  rule) (developer, 2026-12-15: "ถ้าผ่านขั้นตอนจนมาถึง Lanta แล้วก็สามารถรันได้เป็นปกตินะ", translated: "once it has passed the stages and reached LANTA, it may run normally").

## How a result is read and reported

- **Every result names its build and its engine** (developer, 2026-11-09). Qwen3.5-4B runs as bf16 on vLLM (A100), bf16 GGUF on
  llama.cpp (5060 Ti), NVFP4 W4A8 on llama.cpp (the PC layer) and Q8_0 on Strata-xeno; Flash-Next runs on Strata-xeno. Every result
  row, report and issue comment carries one label from `docs/INDEX.md` "Model builds" (weights · engine · machine), e.g. **4B NVFP4
  W4A8 · llama.cpp · PC layer**. Builds and engines are never pooled into one number; a run that mixes them (one build's text continued
  by another, traces from two engines) says so where its number is. "Qwen3.5-4B" alone is not a label.
- **Caught / should have caught,** with the denominator, never "it fired N times" (2026-11-04, 2026-11-05). Say where the
  denominator comes from, name what nothing can count, and never call a small denominator a weak mechanism. `tools/igc/coverage.py`
  counts it from a run's `ids.jsonl` (`--ids`).
- **Every touch: was what software put in right or wrong** (developer, 2026-11-09). For every place a mechanism touched an answer (an
  inline value, a correction, a loop value, a close's value), report whether the value it put in is right or wrong, checked again
  independently (the expression evaluated anew, exactly; a congruence by its remainder; a decimal to the places it gives), split by
  answers that finished right and wrong: `31 touches on right answers, 31 values right, 0 wrong`. Then, apart from that, whether
  the touch was needed (the model was wrong there) or not, and last what the touch did to the final answer, which only a live
  paired run shows (a replay stops at the touch). Three questions, never merged: did the software work (value right), was it
  needed, did it help. "It touched 40 right answers" alone reads as harm when every value may
  be right; a wrong value is the one finding that stops a mechanism. A check script that disagrees is read before it is believed
  (2026-11-09: `-0.332 \times 10` for -3.3223 was right; the script dropped the factor 10). `scripts/pc/hand_values.py` does it
  for `--check-hand` on a replay.
- **Check every case before stating a cause** (2026-11-01). Open every case in a claim and say what was read and what was not. A
  tool's flag list is a lead, not a classification.
- **The deep read, unasked** (2026-11-02): every result with its per-row split (median, the few rows that drag a total), which
  mechanism acted on each row and when; then the research and the next test. No total alone.
- **Before reading a per-question difference between two arms, check where their texts first part.** Paths that part before the
  rule could fire are path noise.
- **Idle means scrutinize the tests and the mechanism** (2026-11-02): a number is not evidence until the code that produced it has
  been read. Ask what else could have produced it, prove the path ran from a log, try to break it against a reference, and land a
  fix with the check that would have caught it.

## How the work is presented

The README and the catalog are read by people outside the work (developer, 2026-11-08):

- **The latest state only.** No development history ("first we tried X, then Y"), no first-version numbers.
- **Negative or unconfirmed data is never presented as a result or as a "limitation"; it goes in a footnote note (หมายเหตุ).**
- **Every number is read from its source** (issue, report, records) with what it was measured on: model, set, n, machine,
  sampling. Records behind a published number go in `results/`, so it can be checked.
- **Withdrawn results never appear as results** (43/48, 0/96 regressions, inlineclose 41/48, sidecar results, latent bundle
  results); at most a footnote saying they were withdrawn.

## The docs are the source of truth (developer, 2026-11-08)

The docs in this repo are what agents and the project act on, so they are kept current **as information arrives**, not at the end:

- **Where the truth lives.** The current state of every mechanism and result is the catalog (`docs/INDEX.md` and its category
  pages); the open work is `docs/plans/`; claims that were withdrawn, corrected or never confirmed are in `docs/ERRATA.md`; the
  rules are this file. Issues, comments and `docs/archive/` are the history, not the current state.
- **Update the docs in the same turn as the information.** A measured result, a corrected number, a decision, a new mechanism
  or a found bug goes into its catalog page (and the README if it is shown there) in the same commit or turn as the issue comment
  that reports it. A result that lives only in an issue or in the chat is not yet known to the next agent.
- **Never quote a number from an issue or the archive** without checking it against the catalog and `docs/ERRATA.md` first.
- **A contradiction found is fixed at once:** correct the doc, add a row to `docs/ERRATA.md`, and put the banner at the top of the
  issue body that holds the old claim (label `has-errata`). The old text stays as written; history is not rewritten.
- **The engine side follows the same rule:** a change in Strata-xeno that changes a MIP mechanism or result updates the catalog
  here too.

## Working rules

- **Time spent is the cost** (2026-11-02): no machine sits idle unnoticed; check a job a minute after it starts; gate a scorer on
  real replies first; stop a run the moment its question has an answer; measure a machine's speed on one question before giving it
  a queue; script what repeats; write code with backslashes through the file tool, not a shell heredoc.
- **Run tracks in parallel and never stop to wait for one.** Build to the end of the plan alongside the tests.
- **Run everything in the background,** with no window on the developer's display.
- **One engine at a time on the developer's PC.** Before starting any engine (strata.exe, llama-server, vLLM, a training job), take
  the shared `engine.lock`, check free RAM, and check that no other engine is alive. Torch / HF / vLLM runs there set
  `CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1` (the other card is the display card).
- **The tracker holds the knowledge.** Post to the issue at major progress (a round's results, a decided mechanism, a found bug),
  bundled into one comment, and open an issue the moment a problem is found. Issue bodies and comments are bilingual (English plus a
  full Thai mirror). `gh` always with `--repo xenodeve/mip-research` (or `--repo xenodeve/Strata-xeno` for engine issues).
- **A merge into `main` waits for the OpenCode review** (developer, 2026-11-28: "another gate it has to pass"). Every pull request
  into `main` is reviewed by OpenCode (`.github/workflows/opencode-review.yml`, check `opencode-review`) before it is merged,
  beside every other gate in this file. The job turning green only says the review was published; the gate is passed when the
  check succeeded on the pull request's current head commit, every finding was checked against the code (a bot's finding is a
  claim until checked), and each is fixed in the pull request or answered on it with the reason it does not hold. A failed run
  is not a pass. **Not enforced yet:** GitHub Actions on the account are locked by billing (2026-11-27), so the review cannot run;
  until it can, a merge into `main` needs the developer's word for that merge and its message says
  `opencode-review: not-run (Actions locked)`. Details, the ruleset that makes it required, and what it can and cannot check:
  [`docs/review-gate.md`](docs/review-gate.md). **Since 2026-12-03 work is pushed straight to `main`** (developer, 2026-12-03, asked in a
  dialog which way to land work: "push เข้า main ตรง ๆ", translated: "push straight into main"): no pull request, no branch to merge, while GitHub Actions
  stay locked by billing so the review gate cannot run (PR #34 records the locked run); a commit to `main` says
  `opencode-review: not-run (Actions locked)` where the gate would have applied, and the gate in full returns when Actions run again.
- **Code from other projects:** permissive licences (MIT, BSD, Apache-2.0, ISC, BSL-1.0, zlib, PSF) may be copied with their notice
  kept and recorded in `third_party/`; copyleft is never copied; linking a new dependency needs a conversation first.
- **The engine reimplements, this repo is the reference** (2026-11-08): rules, forms, refusals and thresholds live here as code,
  data and golden tests; Strata's C++ must pass the same tests.
- **`AGENTS.md` and `CLAUDE.md` mirror each other:** a rule added to one goes into the other in the same commit.
- **A Fable session spawns subagents as Opus or Sonnet only, never as Fable** (developer, 2026-11-25: "we do not need Fable for the
  work"). When the main session runs on a Fable model, every subagent is started with an explicit `model: opus` or `model: sonnet`;
  never left to inherit, and never a fork (a fork always runs on the parent's model). The main session keeps the merging, the review
  of every diff and the decisions.
- **A Fable session is the master agent: it delegates the work and does little of it itself** (developer, 2026-11-25: "usage runs
  out very fast when Fable does the work itself"). Editing code or docs, reading many files, running simulations and reading their
  output, merging and fixing conflicts all go to a cheaper subagent (Sonnet for reading, searching and mechanical edits; Opus for
  building, audits and anything that needs judgment). Fable keeps: the plan and the order of work, the brief each subagent gets,
  the decision when two results disagree, the check of what a subagent reports (a spot check, not a redo), and the report to the
  developer. Fable does a thing itself only when it is a few tool calls, or when briefing a subagent would cost more than doing it.
- **An Antigravity session always uses OpenCode as its primary subagent — prefer `deepseek v4.1 flash` (OpenCode Go) first, with `glm 5.3 flash` (OpenCode Go) as fallback only** (developer, 2026-12-07/08: "ใช้ subagent opencode ตามที่ตกลงกันไว้เป็น subagent หลักในการทำงานนะ | บันทึกใน agent.md ด้วยสำหรับ agent ที่ทำงานผ่าน antigravity ให้ใช้งาน opencode เป็น subagent เสมอ | เขียนด้วยว่าใช้ deepseek v4.1 flash (opencode go) หรือ glm 5.3 flash (opencode go) เท่านั้น | พยายามใช้ Deepseek v4.1 flash นะเพราะ GLM 5.3 Flash ใช้ Quota มากกว่าทั้งที่ใน AA ฉลาดน้อยกว่า"). Whenever an agent working through Antigravity delegates exploration, reviews, boilerplate, or parallel sub-tasks, it invokes the local OpenCode CLI (`C:\Users\xenod\.bun\bin\opencode.exe run`) using **ONLY** `opencode-go/deepseek-v4.1-flash` (default/primary) or `opencode-go/glm-5.3-flash` (fallback only when `deepseek-v4.1-flash` fails/errors) — never any other OpenCode model — (`--pure --variant minimal`, passing `-f <file> -- "<prompt>" < NUL` so file context is attached without interactive prompts and OpenCode Go quota is conserved), rather than spawning Antigravity's built-in subagents. The Antigravity master agent keeps orchestration, surgical edits on large files (e.g., `tir4b.py`), verification, and final decisions.

## Tests

```sh
python -m unittest discover -s tools -p "test_*.py" -t .     # some skip without a GPU, a model or STRATA_ROOT
```
