# CLAUDE.md

The rules for every coding agent on this repository live in `AGENTS.md`, so Claude Code and Codex follow one file. A rule added to one
file goes into the other in the same commit.

The aim (`AGENTS.md`, "The aim"; developer, 2026-12-01, translated from the Thai): "MIP = Model Integrated Protocol, as the name says: anyone can intervene
in the token stream to fix a problem software can solve, through MIP's protocol; that is the goal: the finished MIP Hub." Its six
modules (MIP-Math, MIP-Antiloop, MIP-Syntax, MIP-Tools / MCP Adapter, MIP-Search, MIP-Sandbox) are in the master plan's modules table. MIP turns a research bottleneck (waiting for a new ML discovery) into an engineering problem that keeps being built on, the LLM treated as one system in an architecture (developer, 2026-12-01; `AGENTS.md`, "The aim"). Hallucination, caught while the model decodes, is a goal several modules share (Search, Tools / MCP, Math, Sandbox, Syntax; developer, 2026-12-01; `AGENTS.md`, "The aim"); a retrieved fact is evidence, never an exact check. Search steps back before a guessed name (developer, 2026-12-02), never closing or writing on that mark. A DKS playbook enters through MIP's token stream in the model's own voice, never in an outside voice (developer, 2026-12-02; `AGENTS.md`, "The aim"). Where MIP can steer, it steers (developer, 2026-12-02): Search's retrieved fact is steered into the thinking after the step back, checked against the gold, never closing or writing; the tool route is a comparison arm. A wrong atom stops the mechanism, with one amendment (developer, 2026-12-06; `AGENTS.md`, "The aim"; modules plan ruling 17): an atom steered faithfully from a stale store (it equals a value the store holds for the same subject id and the property the question asks, checked mechanically) is the data's fault, counts as the mechanism right and is noted "store stale against the set's key"; the answer is still scored against the set's key, and an atom whose meaning drifts still stops it.

The rules agents miss most, all in full in `AGENTS.md`:

0. **Read the master plan first** (developer, 2026-11-25): [`docs/plans/2026-11-25-math-master-plan.md`](docs/plans/2026-11-25-math-master-plan.md)
   is the one list of the open work on the mathematics side, with its order ("Next up") and a link to every sub-plan. Read it at the
   start of a session, take the first item that is not blocked, and update it in the same turn as the work. No item leaves it silently:
   done with its result, or cancelled with its reason. **Two master plans since 2026-12-02** (developer): the open work of MIP-Search,
   MIP-Tools / MCP Adapter, MIP-Syntax and the Python mini-sandbox (the first phase of MIP-Sandbox) is in
   [`docs/plans/2026-12-02-modules-master-plan.md`](docs/plans/2026-12-02-modules-master-plan.md), with its own "Next up"; MIP-Math and
   MIP-Antiloop stay in the math master plan (parked 2026-12-01). The same rules hold for both; the first item that is not blocked is
   taken from the plan of the module in hand (the modules plan while mathematics is parked).
0b. **A Fable session spawns subagents as Opus or Sonnet only, never as Fable** (developer, 2026-11-25): pass `model: opus` or
   `model: sonnet` on every subagent, never leave it to inherit, never a fork (a fork runs on the parent's model).
0c. **A Fable session is the master agent** (developer, 2026-11-25: usage runs out fast when Fable works itself): edits, wide
   reading, simulations, merges go to a Sonnet or Opus subagent; Fable keeps the plan, the briefs, the decisions, a spot check of
   each report and the report to the developer, and works itself only when it is a few tool calls.

0d. **Evidence before mechanisms** (developer, 2026-11-25; full rules in `AGENTS.md`): a mechanism is ordered by the wrong answers
   on record it can reach (distinct questions, from the first false line), stated before it is built; a replay's "0 wrong values"
   is never a gain; the test bed must be able to show the claim (a set of fixed computations measures software answering); every
   count names its distinct questions and families; stored rows many agents replay need a split fixed before reading; the merged
   tree is checked whole (unit suite, parity, preflight with each new flag alone and all together; a skipped step is not passed)
   before any live run; say what you ran yourself and what a subagent reports; "Next up" holds at most five items, new ideas go
   to the backlog; every constant has its source beside it; nothing is built in the engine for a signal the model in hand cannot
   exercise; memory does not limit the number of subagents (the PC pages), but a long job is resumable and a stopped one is
   restarted.
0d2. **Read the knowledge folder first** (developer, 2026-12-06: "ให้ทำการเขียนเป็น knowledge folder ขึ้นมาใน docs เลยโดยเก็บการแทรกแซงและปัญหาที่เจอไว้พร้อมเหตุผลทั้งหมด
   จะได้ไม่พลาดแบบนี้อีก", translated "write a knowledge folder in docs that keeps the interventions and the problems met, with all
   the reasons, so this mistake is not made again"): before designing or measuring a mechanism, read [`docs/knowledge/`](docs/knowledge/README.md),
   run its cross-module checklist and state which entries apply; a new intervention, a measured result or a problem met goes into
   `docs/knowledge/` in the same turn as its record. Full rule in `AGENTS.md`.
0d3. **Reuse first** (developer, 2026-12-06: "บอกแล้วว่ามีวิธีแก้ที่เราทดสอบมาก่อนแล้วแค่ใช้ knowledge ที่เราสะสมไว้ตรงนั้นมาใช้หรอต่อยอดก็จบแล้ว | บันทึกไว้ใน md ของ claude + agent ด้วย", translated "I said there is a fix we already tested; just use the knowledge we
   accumulated there, or build on it, and it is done; record it in Claude's and the agents' md"): when a module meets a problem, first
   apply or extend the fix another module already tested (`docs/knowledge/`, the catalog); a new mechanism or reader only when the
   existing one is shown not to reach the case, shown in the plan item. Lead example: belief in a steered value, solved in MIP-Math by
   steering each value at its slot (the MathBackend's puts at `=`), which PY4 should have reused before new readers. Full rule in `AGENTS.md`.
0e. **The system's result is the aim, and the testing follows the line the 2026-11-26 rulings opened** (developer, 2026-11-29:
   "do not tell me again that it is not the LLM alone"; full rule in `AGENTS.md`). A gain of the system (model + MIP) over control
   is the result the work is for: report it as the result, with its label and answer classes as data, never as a caveat or a
   limitation. The testing, per point MIP means to fix: control's first pass finds where the plain model falls short; every question
   is hash-split before reading (arm half, final half); each arm runs where its reference (control, or the stack for an arm on the
   stack) leaves room at that point, paired on one card; an arm or set with no room is measured apart on a set chosen for its
   point, never dropped; the stop rule and the pass rule (lead >= 2, p < 0.05, rule and reader) decide; the best config is chosen
   from the arm half and confirmed on the final half and a fresh set. How much each mechanism helps is what is measured; whether the
   merge helps is not reopened.
1. **Simulation → PC layer → Colab.** A mechanism leaves the simulation only when the replay (`tools/igc/sim_replay.py`) shows zero
   misreads, no act on a right answer (or every one read and understood), every test passing and `vllm_refused` 0. Then the **PC
   layer**: Qwen3.5-4B NVFP4 as W4A8 on the RTX 5060 Ti + RTX 4070 Super, one locked config (sm_89 build,
   `--no-cache-idle-slots`, a slot for every answer in flight; `-cram 0 --prio 2` proposed, see `AGENTS.md`), both arms on the same card. It tests the concept, confirms before Colab, and records a normal user's environment. **More right answers than control
   beyond noise (sign test p < 0.05, rule and API reader both): go on to the Colab confirmation; otherwise review the method first.**
   **The confirmation on Colab waits until the NVFP4 work is finished** (developer, 2026-12-01, translated from the Thai: "hold the confirmation on the A100 for now; we finish NVFP4 completely first, then test for real in one session to save CU (the other MIP modules included); but honestly the A100 is not needed, it is not worth it, as we have proved; the L4 is probably the most worth it in this case? that I don't know"): then one Colab session carries every ready MIP module, on the card chosen by calculation (the L4 measured cheaper: 3.95 against 9.12 CU per million tokens, [session 3 plan](docs/plans/2026-11-26-colab-session3-plan.md) 0b). NVFP4 loops
   more than bf16, so it is the hardest test of the anti-loop software and a normal user's real result; report it per environment,
   A frozen set measures once; once its round is read it becomes development rows and may be studied, and the next
   measurement (PC layer and A100) draws a new frozen set. On the A100: a
   5-minute smoke run, then the rest; check the compute-unit balance before opening a VM and stop it when the round ends.
1a. **The cycle with LANTA** (developer, 2026-12-15: "นำ Lanta เข้ามาในวงจรและใช้ Colab เมื่อรีบ ไม่อยากใช้ SHr และ PC ไม่ว่างเท่านั้น | การใช้ Lanta จะต้องรอคิวดังนั้นส่วนที่ต้องการ การพัฒนาและทดสอบเป็น loop เร็วๆให้ใช้ PC หรือ Colab เช่น L4 แทน ถ้าเริ่มมั่นคงหรือดีพอแล้วก็ส่งไป Benchmark บน Lanta"): simulation → **fast loop on the PC layer** → **benchmark on
   LANTA** once stable or good enough (free `gpu-limited` by default; paid SHr only for a final result, the developer's OK per
   job). **Colab only when in a hurry, SHr not wanted and the PC not free** (no queue, the L4 cheap; a job that needs an A100 goes
   to LANTA first). LANTA queues, so it is never the fast loop. "Stable or good enough" = the PC layer's pass rule (lead >= 2,
   p < 0.05, rule and reader); before a LANTA result is read, the same build's greedy tokens on the A100 are compared with the PC
   layer (not identical: another environment, reported apart). This amends rules 1, 1b, 1b2 and 1c where they send a confirmation or benchmark to Colab. **Tests may also run on
   LANTA's free partitions instead of the PC** (developer, 2026-12-15: "คุณสามารถใช้ Lanta ที่ไม่ใช้ SHr ในการทดสอบแทน PC ได้ บันทึกไว้ด้วย"): no OK needed, advisor + nine-item + ledger;
   a paired comparison stays in one environment (arms on LANTA compared only with arms on LANTA; parity was NOT_IDENTICAL,
   so `· LANTA A100`, never pooled). **LANTA free is the default for the remaining tests** (developer, 2026-12-15: "ให้การทดสอบที่เหลือใช้งานบน lanta ให้หมดเลยได้ไหม"; yes): the PC only for the API reader, a step that needs the PC's own build, or a round already running there; read the real queue wait before each submit; split jobs over 1 day; a fork on PC stage-1 text is `· LANTA A100 (PC text to cut)`. **No one at the screen for the 2FA: the PC first** (developer, 2026-12-16): LANTA use grows as planned, but when the session has dropped and the developer cannot type the Authenticator code, work that can run on the PC goes there under the PC rules; a paired round in progress on LANTA waits, never crosses environments; ask for the code when the developer is back. **PC results are replicated on LANTA to confirm the trend** (developer, 2026-12-16): same rows, seeds and flags, the round's client tree if it speaks to LANTA's server, else both arms at one current tree, stated; arm and reference on LANTA, criterion fixed first, labelled a replication; read beside the PC result; do not repeat "not pooled" to the developer. Full rule in `AGENTS.md`, "The cycle with LANTA".
1b. **One Colab session carries every test that is ready** (developer, 2026-11-25, a main rule for every use of Colab): a session
   pays for its setup before any answer, so list every live test that is ready (smoke, Gate 1, fork tests, probes, a run) and run
   them in one session, in stages, the cheapest first, each only if the one before passed; a session for one test alone only when
   nothing else is ready; the nine-item report names every stage. Full rule in `AGENTS.md`, "Simulate until ...".
1b2. **What this machine can run is run here first, to save Colab units** (developer, 2026-11-29): a stage that needs no VM-only
   condition runs on the PC layer first (both cards), same report and gates, PC-layer label; Colab carries only the rest.
1c. **The accelerator is chosen by calculation** (developer, 2026-11-25): before every session compute, per card that can run the
   job (T4, L4, A100, ...), units = rate x (setup + tokens / total tok/s at the slots the job can fill), and take the cheapest that
   fits memory, build label and CPU; a large job that fills many slots may be cheaper per answer on the A100, a small one is not.
   Measured numbers only; an unmeasured card gets a speed probe as a session's first stage. The nine-item report shows it.
1c2. **LANTA work follows the `lanta` skill** (developer, 2026-12-15; source of truth the public repo `xenodeve/Lanta-skill`, installed as a junction at `~/.agents/skills/lanta`): load it before any LANTA command; a job on a free
   partition (billing 0) needs no OK (developer, 2026-12-15), only the advisor, the nine-item report, the ledger and a
   `billing=0` check; a job that costs SHr needs the developer's OK for that job; never open the local password file (named in `~/.lanta/LOCAL.md`); never get around the OTP; every job in the LANTA
   ledger and `results/lanta/`; MIP writes only under `/project/pc701123-mipdkv/mip/`; model-written code runs on LANTA normally once the work has come through the cycle's stages to LANTA (developer, 2026-12-15: "ถ้าผ่านขั้นตอนจนมาถึง Lanta แล้วก็สามารถรันได้เป็นปกตินะ"). Full rule in `AGENTS.md`, "LANTA".
2. **Software computes, the model reasons; never lower the model's ability.** A change that loses right answers fails, whatever it
   saves. **The CUDAMathBackend is MIP's main computer**, the Python MathBackend the reference and fallback, developed beside it
   (2026-11-12; runs set `MIP_EXPR_DEVICE=cuda`).
3. **The General Style first, no tuning to the test.** A put is true under every reading of the `=`; rules come from mathematics or
   notation, never from a set's frequencies; development sets find bugs, the frozen set measures. The plain value for every model.
   **What software can do at once, software does** (developer, 2026-11-26; amends the next two sentences): who writes the answer
   is no longer a restriction: software may answer a fixed computation at once, may write as the final answer a value the model
   reached and software verified exactly against the question, and may send a false answer back to the thinking with the reason;
   the reported result is the system's (model + MIP), never called the model's, the class of every answer stays as a diagnostic,
   and software writes only on an exact reading or check. **The model may be led to write its mathematics in a form MIP reads**
   (2026-11-26): a system line of writing convention only, labelled lines software opens and the model fills, a bias toward a
   canonical notation; gate: no right answer turned wrong against a paired control, reader coverage reported beside it. **An intervention is written
   as the model's own thinking, not as a voice from outside** (2026-11-26): on a path proved false MIP steers the opening of a
   check in the model's own manner and the computed values, the model concludes; the writing convention is steered in the first
   person at the start of the thinking or by shaping the first relation lines; a fixed sentence in software's voice and a system
   line are comparison arms only (session 3 the last time; rule 3c); no tag marks software's tokens in the text. The rulings on the open questions of that day are
   listed in `AGENTS.md`.
   **Never report software's answer as the model's** (2026-11-11): nothing writes the final answer for the model; `--exact-answer`
   is withdrawn (ERRATA MR-35 to MR-37).
   **A fixed computation is software's** (2026-11-12): a question that is one fixed computation in symbols is computed by software and
   steered into the thinking; the model still writes the final answer. **Steer only in the thinking, never in the final answer, no
   hints:** MIP steers the token probabilities of values it computes, never the reasoning (token channel design, 2026-11-12). A code
   block forced open with a sentence is a hint, outside the General Style arm (developer, 2026-11-25; no profile option, rule 3c).
   **A false step in the thinking is stepped back and steered** (2026-11-25): where software's check of a line is exact and the line
   is false, MIP goes back to before the wrong value and steers the right one, in the thinking only, every act counted and checked
   again. **A repeating decimal's notation is a value software computes** (2026-11-25), steered like any other, not a hint.
   **Three acts ruled allowed** (2026-11-26): detection may open the Sandbox (a bias on the fence or the fence alone, no sentence;
   the model writes the program); a candidate software's exact check verifies may close the thinking (the model's own value); a
   candidate or line proved false by an exact check may be stepped back and named false in the thinking with its reason, a fact
   software computed and checks again (the failing condition or the first false line, with its values), never a method, never the
   right value; this amends "no inserted notes" for that one case; where the right value is known it is steered as before. **Software together
   with reasoning of a human kind** (2026-11-26): an intervention in the thinking that rests on an exact computation or check is
   inside MIP's aim; never in the final answer, never on "unknown", no method named; the first measurement of a new intervention
   reports it as its own arm (a variant that turns a right answer wrong is not adopted). **The two parts cover each other's
   weakness** (2026-11-26): the plan is organised by the exchanges between the model and software, both directions
   ([mutual-support plan](docs/plans/2026-11-26-mutual-support-plan.md)); a check against the model's own setup may name a
   contradiction and be kept as memory but never closes the thinking; **deep, and still for every model and easy to plug in**: no
   training required (LoRA is a profile option), no engine hook beyond the channel, model-specific parts read from the model's
   data, and every new mechanism states its engine points, its model-dependent parts and its behaviour without optional signals.
   **Three classes of answer, never pooled** (2026-11-25): the model's own; guided by software (the model wrote the answer, its value
   was steered or put in the thinking); written by software (software chose the final value). A gain is stated per class. An answer
   whose value came from a run of the model's own program is guided by software (developer, 2026-11-25).
   **The latest rulings stand** (developer, 2026-11-29): the 2026-11-15 rulings, merged on 2026-11-28 from a line the 2026-11-25/26
   rulings were written without, give way where they differ: nothing is steered after `</think>` (`--steer-box` removed; one amendment, 2026-12-03: MIP-Syntax may **ban**, never
   force or insert, the tokens that make a tool call or structured block unparseable after `</think>`, developer: "ได้ เฉพาะห้ามโครงสร้างที่ parse ไม่ได้", translated "yes, only banning
   structure that cannot be parsed"; modules plan ruling 14, full rule in `AGENTS.md`; and a second, 2026-12-04: MIP may **ban**,
   never force or insert, the tokens of a value software's exact check proved false where the reply writes the answer, developer:
   "ได้ ห้ามเฉพาะค่าที่พิสูจน์แล้วว่าผิด", translated "yes, ban only the value proven false"; a right answer turned wrong by it stops
   it; modules plan ruling 15, full rule in `AGENTS.md`). Kept, as
   they do not differ: each steered step records its kind (raise a candidate the model has, or insert one it lacks and force it);
   `--steer-close` (a raise-only `</think>` offer, off); `--question-close` (failed 2026-11-15, off) and `--search-bound` (a
   sentence in software's voice: a comparison arm only, off).
   **Fix the case the structure allows, never the test set** (2026-11-11): a test set is only a magnifying glass for cases that can
   occur; state the case without the set's wording, build the detector from that statement, test it on wordings and sets it was not
   written from, count distinct questions, and measure on rows it was not built from ([failures](docs/failures.md)).
3b. **The rule of voice** (developer, 2026-11-26): no intervention reads as someone outside telling the model; every token MIP puts
   into the stream reads as the model wrote it itself: first person or plain mathematics, in the manner of the answer in hand; never
   the second person, an instruction, advice, a statement about the model or software, or a tag marking the tokens. Every fixed
   string a mechanism can put is listed in one place with a test against this rule; a text that breaks it is outside the General
   Style until rewritten (an outside sentence only as a labelled comparison arm). Full rule in `AGENTS.md`.
3c. **Every intervention is in MIP's token stream; no hints at all** (developer, 2026-11-26: hints were shown to make things worse:
   ` (exact)` +22-24 points of re-checks, a fixed sentence +27-35, settle lines 6-8 of 49 loops against 31 for the close). No hint
   (advice, an instruction, a method's name, a guiding system line, a fixed sentence in software's voice, a block forced open with
   a sentence) is adopted into the General Style or a profile; session 3 re-tests them once as labelled comparison arms, then the
   flags are cut (master plan T26). A line that only states a tool exists and how it is called (not when or for what) is not a
   hint. **A derivation software computed is steered, not hinted** (2026-11-26): where software solved
   the question (read, or a restatement proved equivalent, X12), MIP may steer the computed derivation into the thinking as plain
   equations in the model's voice, then a close the trust gate licenses; on the model's own setup the derivation may be steered
   but nothing closes or writes. Full rule in `AGENTS.md`.
4. **Qwen3.5-4B first,** until MIP is finished across its scope (mathematics, then coding through the Sandbox, then other software), then other models (developer, 2026-12-01, translated from the Thai: "we finish MIP across its scope first, then measure on other models").
4b. **Narrow coverage is still coverage** (2026-11-24): a mechanism that reaches one kind of case is still built, because the
   case occurs in mathematics. Small reach is never the reason to drop it. Build it from the case's statement and report its
   reach per family.
4c. **Nothing reads or writes the model's hidden state** (developer, 2026-11-25: "cut the whole group"): the residual probes, the readiness
   classifier and head, activation observation, the output mapper, the controller assembly, the residual read/write probes, SEAL (`--seal`) and
   `hidpos_probe.py` are cut: not built further, not planned, in no arm (they need a head per model and an engine that exposes activations;
   a residual write cannot be checked exactly; none passed its gate). Stays: the token stream, token probabilities, the drafter's draft, the
   MoE router on MoE models only, the LoRA fine-tune for block use.
   **The engine's seven points** (developer, 2026-11-25): MIP reads the tokenizer and chat template, the logits before the sampler,
   the sampler chain, the slot and KV state, the finish reason, the drafter and the MoE router; the router is used as a signal only on
   a mixture-of-experts model (from the model's metadata, never by name). Master plan S14-S17.
5. **Full context, sampled.** Never `--max-tokens`; T 0.6 with two or more seeds; vLLM runs are not paired across runs (#21), and the engine's
   repeat (49/49) was measured greedy only.
6. **Test with the smallest run that answers the question:** first pass, then only the misses the feature can reach, then the
   trade-off on a sample of right answers.
6b. **Report every test before starting it** (2026-11-11): how many questions and answers, from which sets, difficulty, kind,
   expected minutes (and how estimated), which graphics cards, which inference engine and build, the methods under test and the
   main purpose, and every flag of every arm with one line on what each does. Then start. Full rule and an
   example in `AGENTS.md` "How a test is run".
7. **Every written-answer test also goes through the API reader** (`tools/igc/answer_check.py`), on this PC only; report the rule's,
   the reader's and the corrected score.
8. **Caught / should have caught,** with the denominator; check every case before stating a cause. **Every touch a mechanism made:
   was the value it put in right or wrong** (checked again independently), split by answers that finished right and wrong; whether
   the touch was needed comes after that, separately, and what it did to the final answer last (a live paired run): which
   answers a mechanism touched says nothing of whether the software worked.
8b. **Every result names its build and engine** (`docs/INDEX.md` "Model builds": weights · engine · machine, e.g. 4B bf16 · vLLM ·
   A100, 4B NVFP4 W4A8 · llama.cpp · PC layer, Flash-Next IQ2_XS · Strata-xeno); never pool builds or engines into one number.
9. **Present the latest state only;** negative or unconfirmed data goes in a footnote, never as a result.
10. **Time spent is the cost:** parallel tracks, no idle machine, background only, one engine at a time on the developer's PC.
11. **The tracker holds the knowledge:** bilingual issue posts at major progress, `gh --repo` always explicit.
11b. **A merge into `main` waits for the OpenCode review** (developer, 2026-11-28): check `opencode-review` green on the pull
   request's head commit, every finding checked against the code and fixed or answered with its reason; a failed run is not a
   pass. Not enforced while Actions are locked by billing: a merge then needs the developer's word and says
   `opencode-review: not-run (Actions locked)`. Full rule in `AGENTS.md`, details in [`docs/review-gate.md`](docs/review-gate.md). **Since 2026-12-03 work is pushed straight to `main`**
   (developer, 2026-12-03: "push เข้า main ตรง ๆ", translated "push straight into main"), no pull request, while Actions stay locked by billing (PR #34 records
   the locked run); the commit says `opencode-review: not-run (Actions locked)`.
12. **The docs are the source of truth, updated as information arrives.** The catalog (`docs/INDEX.md` and its pages) is the
   current state, `docs/plans/` the open work, `docs/ERRATA.md` the withdrawn and corrected claims; issues and `docs/archive/` are
   history. A result, correction, decision or bug goes into the docs in the same turn as its issue comment. Never quote a number
   from an issue without checking the catalog and the errata; a contradiction found gets the doc fixed, an errata row and a banner
   on the issue.

@AGENTS.md
