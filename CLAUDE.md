# CLAUDE.md

The rules for every coding agent on this repository live in `AGENTS.md`, so Claude Code and Codex follow one file. A rule added to one
file goes into the other in the same commit.

The rules agents miss most, all in full in `AGENTS.md`:

1. **Simulation → PC layer → A100.** A mechanism leaves the simulation only when the replay (`tools/igc/sim_replay.py`) shows zero
   misreads, no act on a right answer (or every one read and understood), every test passing and `vllm_refused` 0. Then the **PC
   layer**: Qwen3.5-4B NVFP4 as W4A8 on the RTX 5060 Ti + RTX 4070 Super, one locked config (sm_89 build,
   `--no-cache-idle-slots`, a slot for every answer in flight; `-cram 0 --prio 2` proposed, see `AGENTS.md`), both arms on the same card. It tests the concept, confirms before the A100, and records a normal user's environment. **More right answers than control
   beyond noise (sign test p < 0.05, rule and API reader both): go to the A100; otherwise review the method first.** NVFP4 loops
   more than bf16, so it is the hardest test of the anti-loop software and a normal user's real result; report it per environment,
   A frozen set measures once; once its round is read it becomes development rows and may be studied, and the next
   measurement (PC layer and A100) draws a new frozen set. On the A100: a
   5-minute smoke run, then the rest; check the compute-unit balance before opening a VM and stop it when the round ends.
2. **Software computes, the model reasons; never lower the model's ability.** A change that loses right answers fails, whatever it
   saves. **The CUDAMathBackend is MIP's main computer**, the Python MathBackend the reference and fallback, developed beside it
   (2026-11-12; runs set `MIP_EXPR_DEVICE=cuda`).
3. **The General Style first, no tuning to the test.** A put is true under every reading of the `=`; rules come from mathematics or
   notation, never from a set's frequencies; development sets find bugs, the frozen set measures. The plain value for every model.
   **Never report software's answer as the model's** (2026-11-11): nothing writes the final answer for the model; `--exact-answer`
   is withdrawn (ERRATA MR-35 to MR-37).
   **A fixed computation is software's** (2026-11-12): a question that is one fixed computation in symbols is computed by software and
   steered into the thinking; the model still writes the final answer. Its thinking may be closed right after the value
   (2026-11-15, `--question-close`; failed its pass rule the same day, 3 right -> wrong, off; an exception to "never cut reasoning short"), reported as software-computed. **Steer software's values wherever the model decodes them, the
   final answer included, no hints** (2026-11-15, widening the 2026-11-12 "thinking only"; measured first): MIP steers the token
   probabilities of values it computes, never the reasoning, and never the value in `oxed{}`; an answer whose boxed value software
   put in its final answer is counted apart. In a reasoning question the model uses software as a calculator anywhere; a question
   written directly in symbols software may compute in its place (developer, 2026-11-15). Raising one of the tokens the sampler
   could pick (its top-k / top-p) is the model's own stream, in the box too; inserted text never goes in a box. Two kinds of
   steering: raise a candidate the model has, or insert one it lacks and force it; each touch records its kind. A trial division
   gone past sqrt(N) is closed with its result stated, exact (developer, 2026-11-15, `--search-bound`, measured first).
   **Fix the case the structure allows, never the test set** (2026-11-11): a test set is only a magnifying glass for cases that can
   occur; state the case without the set's wording, build the detector from that statement, test it on wordings and sets it was not
   written from, count distinct questions, and measure on rows it was not built from ([failures](docs/failures.md)).
4. **Qwen3.5-4B first,** until the system is settled, then other models.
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
12. **The docs are the source of truth, updated as information arrives.** The catalog (`docs/INDEX.md` and its pages) is the
   current state, `docs/plans/` the open work, `docs/ERRATA.md` the withdrawn and corrected claims; issues and `docs/archive/` are
   history. A result, correction, decision or bug goes into the docs in the same turn as its issue comment. Never quote a number
   from an issue without checking the catalog and the errata; a contradiction found gets the doc fixed, an errata row and a banner
   on the issue.

@AGENTS.md
