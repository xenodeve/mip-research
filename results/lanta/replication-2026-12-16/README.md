# Replicating PC-layer results on LANTA (2026-12-16)

The developer's rule (2026-12-16, `AGENTS.md`, "The cycle with LANTA"): each PC-layer result the catalog presents as current is rerun on
LANTA free with the same rows, seeds and flags, so only the environment changes. Arm and reference both run on LANTA, the criterion
below is fixed before the run, and the result is labelled a replication (its rows were already read). It is read beside the PC result as
a reference. LANTA records carry `4B NVFP4 · llama.cpp+MIP · LANTA A100`.

**State (2026-12-16): A4 ran and is read (same direction, rule and reader; [Result: A4](#result-a4-tools-tl-gap-misses-2026-12-16)); A29, A9 and A10 ran and are read (replicated, rule and reader; [Result: A29](#result-a29-tools-fresh-whole-bed-2026-12-16), [Result: A9](#result-a9-tools-fresh-trade-off-on-right-rows-2026-12-16), [Result: A10](#result-a10-search-se3-check-side-own-article-tier-2026-12-16)); the engine-repeat A/A runs ran and are read (the batch makeup causes the parting; [Result: the A/A runs](#result-the-aa-runs-2026-12-16)). Bed 4 is the last of group A and has not run.**
The runner, the specs, the check, the paired read and the PC finish are tested on the PC (`tools/test_lanta_replicate.py`).

## The list, in order

Group A runs in this order. Each row gets a spec under `scripts/lanta/replicate/specs/` before it runs.

| # | Result | PC record | PC result (the pairs the criterion reads) | Spec | Status |
|---|---|---|---|---|---|
| A4 | Tools TL-gap misses: 9 q x 8 seeds, control vs antiloop | [`tlgap-misses.json`](../../tools-b1/tlgap-misses.json) | samples 2-7: rule 12 vs 0, reader 10 vs 0 (5 q); right 57/57 vs 45/47 of 72 | `a4-tlmiss.env` | ran 2026-12-16, job 6810877: same direction (rule 8 vs 2, reader 7 vs 2 in the window) |
| A29 | Tools fresh whole bed: 240 q x 2 | [`tlfresh-wholebed.json`](../../tools-b1/tlfresh-wholebed.json) | all 480 pairs: rule 12 vs 2, corrected 12 vs 2 (10 q) | `a29-tlfresh.env` | ran 2026-12-16, job 6811022: **replicated** (rule 14 vs 1, reader 13 vs 1) |
| A9 | Tools fresh trade-off on right answers: 40 right-twice q x 8 seeds | `tlfresh-wholebed.json`, `stage3` | 0 right -> wrong over 320 arm answers (rule and reader); samples 2-7 3 vs 0 | `a9-tlfright.env` | ran 2026-12-16, job 6811975: **replicated** (control-only 0 of 320; arm-only 5 vs 0 in the window, p 0.031; criterion fixed before the smoke, [Criterion for A9](#criterion-for-a9-the-trade-off-on-right-rows-fixed-2026-12-16-before-its-smoke)) |
| A10 | Search SE3 (a), own-article tier, check side | [`se3-check-oracle.json`](../../modules-1201/se3-check-oracle.json) | samples 0-1, 74 pairs: rule 17 vs 1 (12 q vs 1 q), reader 14 vs 2 | `a10-se3chk.env` | ran 2026-12-16, job 6811991: **replicated** (rule 11 vs 1, reader 10 vs 0; runner keys `REP_EXACT_SCORE`, `REP_EXTRA_<arm>`, `REP_DATA` added for it) |
| Bed 4 | Bed 4 final half, `stack` vs control (FP-c + FP-d, 60 q x 2) | `docs/INDEX.md` headline row, `results/` record named in its spec | reader 117 vs 97 of 120, `stack` alone right 20, control alone 0 | to write | last of group A |

Not replicated, with the reason:
- **A1:** no trend to confirm.
- **Control-only rows** (SY6, SY7, the F first passes): there is no arm, so there is no lead to replicate.
- **Box rows A18 and A33:** they wait for a port of the stored-box path.
- **Ban rows:** they wait for PB-46 (i), the slow answer after `</think>` on LANTA.

## A9 and A10: specs (2026-12-16)

Both are at the client tree 859c79c (`run-859c79c`, as A29), copied from the PC runs' `setup` files; each value's source is written in
the spec. `tools/test_lanta_replicate.py` checks the flags against the tree's own `smoke_l4.py`, the setup strings, the record's pairs,
and runs `--dry` of every spec (smoke and full) against the PC's work folder.

| | A9 `a9-tlfright.env` | A10 `a10-se3chk.env` |
|---|---|---|
| PC runs | `bed4/fp-tlfresh-r8-{control,antiloop}` (runner `tools-b1/run-tl859.sh`, ROWS `rows-tlfresh-right40.jsonl`, TAGP `tlfresh-r8`) | `bed4/fp-se3chk-own-ref` and `fp-se3chk-own-oracle` (runner `search/run-se3check.sh`), both arm `antiloop` |
| arms here | `control`, `antiloop` (A29's flags) | `antiloop_ref`, `antiloop_oracle`: `smoke_l4.ANTILOOP` with `--exact-score` (`unset NOEXACT`); the second adds `--search-steer oracle --search-oracle {W}/search/se3-oracle-facts-check.jsonl` |
| rows | `tools-b1/rows-tlfresh-right40.jsonl`, 40 lines, `53d1bca40b904ce5`; `register.json` beside it, `2e39bfcff324e5c2` | `search/rows-se3check-own.jsonl`, 37 lines, `6cdb218dd9dea752`; data `search/se3-oracle-facts-check.jsonl`, 60 lines, `5d706362bf376aa3` |
| samples, seed, live, -c | 8, 1, 12 (np 13), 393216 | 2, 1, 6 (np 7), 262144 |
| PC card | RTX 5060 Ti | RTX 4070 SUPER |
| window, PC pairs | 2-7: rule 3 vs 0, reader 3 vs 0 (p 0.125); right -> wrong 0 over all 8 samples | 0-1: rule 17 vs 1, reader 14 vs 2 |
| tokens on the PC | control 187,540, arm 191,968 (kept) | generated 410,368 and 485,817 (kept 237,068 and 285,835), wall 2,586 s and 3,388 s |
| expected here | ~800 s + ~965 s at A29's LANTA rate (234 and 199 tok/s at live 12), ~0.5 h: `replicate-pair.sbatch` (3 h) | ~1.4 h at A4's 1.25x the PC rate (that ratio is the 5060 Ti at live 12; the A10 PC run was the 4070 SUPER at live 6, not measured on LANTA), tail by the longest answer: `replicate-pair-long.sbatch` (8 h) |

**A9's criterion needed a ruling before its run; it was fixed 2026-12-16 before the smoke ([Criterion for A9](#criterion-for-a9-the-trade-off-on-right-rows-fixed-2026-12-16-before-its-smoke), result [below](#result-a9-tools-fresh-trade-off-on-right-rows-2026-12-16)). The paragraph is kept as the question that was put.** What A9 measured on the PC is a trade-off on rows control got right: 0 right -> wrong
over 320 arm answers, with 3 vs 0 in the window. The committed criterion reads the lead: 3 vs 0 can be at most **same direction**
(p 0.125 is above the pass), 0 vs 0 is **no lead**, and more reference-only than arm-only is **not replicated**. It has no word for "no
right answer turned wrong". The read's reference-only count is that measure; how it is judged (for instance: replicated when the
reference-only count is 0 and the lead keeps its sign) is the master agent's or the developer's call, written here before the run.

**A10 needs three runner keys, added 2026-12-16 (additive; the five earlier specs dry byte for byte as before):**
`REP_EXACT_SCORE=1` keeps `--exact-score` in the flag check (the PC run had it; it adds a record field and changes neither `right` nor
decoding); `REP_EXTRA_<arm>` is the PC setup's `extra:` field, put after the arm's flags, a path in it written `{W}/<relative>`;
`REP_DATA` lists each such file with its sha256 prefix, checked as the rows are. The oracle retriever reads only that file (no DK1
store, no dump, no network, no second model). Two things are read beside A10's result: SE1's mark fires on tokprob (k 64, `out64`)
against thresholds frozen on the PC build, and the signal code is the same at 8fa1099, but LANTA's logits are another environment, so
the count of arm answers with a `retrieved` steered value is reported (PC: 55 of 74; the reference 0); and the record's reader count
is `se3_check_read.py`'s (verdict `same`), while `replicate_read.py` reads the triage route, not checked equal on the PC folders (that
read opens `triage.json`). The smoke's one row (the rows' first, sample 0) was marked and steered on the PC. The job's check (`replicate_check.py`, `signal cand > 0` per arm) passes on the four PC folders (`fp-se3chk-own-ref`, `fp-se3chk-own-oracle`, `fp-tlfresh-r8-control`, `fp-tlfresh-r8-antiloop`): every one of the 74 reference answers has `cand` lines, so the reference does not fail it.

**Commands on LANTA (after the commits are merged and pushed, the runner tree `R` made as for A4):**
```
# the data (no gold printed): rows-tlfresh-right40.jsonl -> $W/tools-b1/ (register.json is there from A4);
# rows-se3check-own.jsonl and se3-oracle-facts-check.jsonl -> $W/search/  (mkdir -p $W/search && chmod 700 $W/search; chmod 600 the files)
sha256sum $W/tools-b1/rows-tlfresh-right40.jsonl $W/search/rows-se3check-own.jsonl $W/search/se3-oracle-facts-check.jsonl | cut -c1-16
#   must read 53d1bca40b904ce5, 6cdb218dd9dea752, 5d706362bf376aa3
# A9 (tree run-859c79c is there from A29), after the ruling on its criterion:
LANTA_REPO=$R REP_SPEC=a9-tlfright REP_DRY=1 SMOKE=1 LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'replication A9 dry' $R/scripts/lanta/replicate-pair-smoke.sbatch
LANTA_REPO=$R REP_SPEC=a9-tlfright SMOKE=1 LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'replication A9 smoke' $R/scripts/lanta/replicate-pair-smoke.sbatch
LANTA_REPO=$R REP_SPEC=a9-tlfright LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'replication A9' $R/scripts/lanta/replicate-pair.sbatch
# A10, after A9: the same three lines with REP_SPEC=a10-se3chk and 'replication A10 ...', the full run on replicate-pair-long.sbatch;
# after its smoke, beside check-<job>.txt's PASS, count the steered facts (the act path ran on LANTA):
python3 -c "import json,sys; print(sum(any(e.get('what') == 'retrieved' for e in r.get('events') or ()) for r in json.load(open(sys.argv[1]))))" $RUNS/rep-a10-se3chk-smoke-<job>/antiloop_oracle/records.json   # a count only
# billing: once each job runs, scontrol show job <id> | grep -o 'billing=[0-9]*' must say 0
```
Finish on the PC as for A4: `finish-pair-on-pc.sh <folder>/rep-a9-tlfright C:/Users/xenod/mip-work/run-859c79c scripts/lanta/replicate/specs/a9-tlfright.env` (A10 the same with its spec).

## Criterion (committed before any LANTA run)

For each scorer (the rule, and the API reader's corrected score), on the PC record's own read window, the verdict is one of:

- **same direction:** the lead (arm-only right pairs minus reference-only right pairs) has the PC's sign;
- **replicated:** same direction, and the pass rule holds (lead >= 2, one-sided sign test p < 0.05);
- **not replicated:** the sign is opposite, or more right -> wrong than fixed;
- **no lead:** the lead is 0 (no room, or a tie). The arm-only and reference-only counts say which. This case is not in the criterion as
  given, so it is reported under its own word and **left for a ruling**. On A4, 0 vs 0 is a likely outcome if LANTA's control misses
  none of the rows.

The pair is **not replicated** when either scorer is not replicated; otherwise **no lead** when either has no lead; otherwise
**replicated** when both scorers replicate; otherwise the same direction. `scripts/lanta/replicate_read.py` computes this. Pairs outside the window are counted as information only.

Windows: A4 reads samples 2-7, as the PC did (samples 0-1 reuse the whole bed's seeds, the draws its rows were selected on); all 8 are
information. A29 reads samples 0-1, every pair. A9's criterion, when its spec is written, stays the PC's: 0 right -> wrong (reference-only
pairs 0, rule and reader) is replicated; any reference-only pair beyond the arm-only pairs is not replicated.

**On miss-selected sets a smaller lead is expected.** A4's rows are the questions where the PC's control had a stuck answer. LANTA's
control is a different draw in a different environment, so it misses fewer of them and leaves the arm less room. A smaller lead there
with the same sign is "same direction". It is not read as the mechanism failing.

## What differs from the PC run, besides the card

1. **The server is one commit ahead.** The PC ran llama.cpp `598a4d9f2` (`llama-server.exe` sha256 `94ea6fbd...`). LANTA runs
   `mip-channel-2 @ 8fa1099`, built for sm_80. `598a4d9f2` is the direct parent of `8fa1099` (checked in `C:/AI/llama.cpp-mip2`), and the
   one commit is the Q9 post-`</think>` ban-only support, which these arms do not use. The greedy parity of 2026-12-15 was NOT_IDENTICAL
   ([parity](../parity-2026-12-15/README.md)), so LANTA is another environment.
2. **The MathBackend is Fraction, not CUDA.** `MIP_EXPR_DEVICE` is unset. The frozen trees' CUDA path opens a Windows DLL.
3. **One server for both arms.** The PC started one server per arm (one `pc_firstpass.sh` each). Here both arms run on one server, in
   turn: control first, then antiloop.
4. **No API reader on LANTA.** The folder ends `READER-PENDING`. The reader runs on the PC after copy-back (`finish-pair-on-pc.sh`), from
   the PC's tree at the same SHA.
5. **The same in both places:** the client tree (`run-ef162ce`, `run-859c79c`), every flag, `--samples`, `--seed 1`, `--live 12`, np 13,
   `-c 393216`, KV `q8_0`, `-kvu -fa on --no-cache-idle-slots -cram 0 --prio 2`, signals `tokprob,cand` at k 64, and the stall watcher
   (`stall_kill.sh` from the runner repo, which works on Linux, 2,700 s).

**The tree, and its fallback (written, not switched on).** The rule asks for the round's own client tree. `run-ef162ce` and `run-859c79c`
predate LANTA's server by one server commit, so the smoke has to show the old client speaks to the new server. If it does not (a refused
request, no signals, or an error at the channel's `hello`/`open`), the fallback is **both arms at one current tree**. It is written as an
override that is off unless set: `REP_TREE_SHA=<full current main SHA>` at submit (`RP_TREE_SHA` in `replicate-pair.sh`). The runner then
uses `$W/run-<7>` of that commit, checks the spec's flags against that tree's own `smoke_l4.py`, and writes "fallback: both arms at one
current tree ..." into `setup`; `tools/test_lanta_replicate.py` covers it. Setting it is the developer's or master agent's call after the
smoke; the runner never switches on its own.

## Commands on LANTA, in order

These run from the frontend, as the `lanta` skill says. `P=/project/pc701123-mipdkv`, `MIP=$P/mip`, `W=$MIP/work`, `RUNS=$MIP/runs`,
`CLONE=$MIP/src/mip-research` (the shared clone, which other jobs read while they run, so it is never moved here).

**First, on the PC:** these commits are on a worktree branch and unpushed. Merge them into `main` and push before anything below.

1. Fetch only (the clone's checkout does not move), then make the runner tree and the client tree as per-SHA worktrees. The 692253f
   `setup.sh` on LANTA already takes `LANTA_FROZEN`:
   ```
   git -C $CLONE fetch -q origin '+refs/heads/*:refs/remotes/origin/*'
   LANTA_FROZEN=<the pushed main SHA, full> bash $CLONE/scripts/lanta/setup.sh tree      # the runner: $W/run-<7 of main>
   LANTA_FROZEN=ef162ce320cd6449fcd0379cee957de192044c77 bash $CLONE/scripts/lanta/setup.sh tree   # A4's client tree: $W/run-ef162ce
   R=$W/run-<7 of main>
   ```
2. The rows and the register (no gold printed; existence and hashes only):
   ```
   mkdir -p $W/tools-b1 && chmod 700 $W/tools-b1
   (from the PC, the usual copy route) C:/Users/xenod/mip-work/tools-b1/rows-tlmiss.jsonl, rows-fresh-tools.jsonl, register.json -> $W/tools-b1/
   chmod 600 $W/tools-b1/*; sha256sum $W/tools-b1/{rows-tlmiss.jsonl,rows-fresh-tools.jsonl,register.json} | cut -c1-16
   ```
   The prefixes must read `640780c3422d035f`, `b57f8ace1412064c` and `2e39bfcff324e5c2`.
3. Dry inside a job (the checks, nothing started):
   ```
   LANTA_REPO=$R REP_SPEC=a4-tlmiss REP_DRY=1 SMOKE=1 LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'replication A4 dry' $R/scripts/lanta/replicate-pair-smoke.sbatch
   ```
4. The smoke (read the queue first: `squeue -p gpu-limited -h -t PD | wc -l`; once it runs, `scontrol show job <id> | grep -o 'billing=[0-9]*'` must say 0):
   ```
   LANTA_REPO=$R REP_SPEC=a4-tlmiss SMOKE=1 LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'replication A4 smoke' $R/scripts/lanta/replicate-pair-smoke.sbatch
   ```
5. A4, after the smoke passes:
   ```
   LANTA_REPO=$R REP_SPEC=a4-tlmiss LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'replication A4' $R/scripts/lanta/replicate-pair.sbatch
   ```
6. A29, after A4:
   ```
   LANTA_FROZEN=859c79c36b3151ecc305c4b25ca104e3cdfe84ff bash $CLONE/scripts/lanta/setup.sh tree
   LANTA_REPO=$R REP_SPEC=a29-tlfresh LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'replication A29' $R/scripts/lanta/replicate-pair-long.sbatch
   ```
   One job, `-t 8 h` (`replicate-pair-long.sbatch`), from tokens: A4 on LANTA ran at ~1.25x the PC's aggregate rate (control 248 against
   199 tok/s on the same rows) and one answer at 22-27 tok/s; A29 on the PC was control 310,259 tokens (longest 10,154) and antiloop 378,873
   (longest 71,664). Expected about 25 min for control and 45-55 min for antiloop, about 1.3 h with the server's start; the longest answer
   bounds the tail (a full 262,144-token answer at 22 tok/s or slower is 3.3-4.5 h), still inside 8 h. If the job is stopped anyway (the
   TERM 300 s before the wall), resubmit the same line with `REP_RESUME=1`: into the same folder `$RUNS/rep-a29-tlfresh`, a finished arm is
   kept byte for byte, the stopped arm goes on with tir4b's own `--resume` from its finished answers (same seeds), its earlier attempt
   archived under `attempts/` and the first job's `setup` kept as `setup-earlier-*`; a LIVELOCK stop or a crash is refused, to be read first.

**After the smoke,** `$RUNS/rep-a4-tlmiss-smoke-<job>/check-<job>.txt` must say PASS on every line:
- each arm `tir4b exit 0` with 1 record;
- `refused 0`;
- `signal tokprob` > 0 and `signal cand` > 0;
- `signals.jsonl` with one line, not synthetic, tokprob k 64;
- KV error lines 0.

Act events are information only: one row and one seed may draw no loop at all, so the smoke does not show the act path. The same check
was run on the four PC folders (`bed4/fp-tl{miss,fresh}-{control,antiloop}`, counts only): all PASS. So its patterns fit real records: one
`signals.jsonl` line per record, k 64, no KV error line.

**Copy back and finish on the PC:**
```
bash $R/scripts/lanta/pack-back.sh $RUNS/rep-a4-tlmiss $MIP/pack-rep-a4      # on LANTA; the parts through the helper
bash scripts/lanta/unpack-back.sh <parts folder> <new folder>                   # on the PC
bash scripts/lanta/finish-pair-on-pc.sh <new folder>/rep-a4-tlmiss C:/Users/xenod/mip-work/run-ef162ce scripts/lanta/replicate/specs/a4-tlmiss.env
```

**A known-answer check of the read** (on the PC, not yet run): `replicate_read.py --ref bed4/fp-tlmiss-control/control --arm
bed4/fp-tlmiss-antiloop/antiloop --window 2-7 --pc-rule "12 0" --pc-reader "10 0"` should give rule 12 vs 0 and reader 10 vs 0. That is the
PC record itself, read back by the new script. A second check: `python scripts/pc/py4d_fork.py missing <arm folder>` on each of the
two PC arm folders should print 0, or the finish script's verdict gate would loop. The agent ran neither, because they read the arms'
`triage.json` and `verdicts.json`.

## Exposure

On 2026-12-16, while it was locating the runners, the agent that built this printed the first ~600 bytes of
`C:/Users/xenod/mip-work/tools-b1/register.json`. That file is the Tools `lookup` tool's data, from which the Tools answers come. The
agent used none of it and read no row, gold, reply text or verdict. Everything else here was read as flag strings, counts, key names
and sha256 prefixes.

On 2026-12-16, while it located A9's runner, the agent that wrote the A9 and A10 specs printed the first ~600 bytes of
`C:/Users/xenod/mip-work/bed4/fp-tlfresh-r8-control/launcher.out`. That file carries the API reader's output: two of its `disagree` lines
showed the gold and the rule's value of two control answers (B1F-C-032#6 and B1F-C-040#6, both rows of A9's `rows-tlfresh-right40.jsonl`),
and one line a reader's reason for a stuck answer. The agent used none of it; A9's rows were read before (stage 3 of the PC record), so the
replication is labelled a replication as before. In the same session a search for stale parting figures over `results/` matched the
first line of `results/token-channel/dev2/a/records.json` and `miss1/b/records.json`, printing the start of one record each (an id, its
gold and the opening of the reply); those are development records of the token channel, not rows of any replication here.

## Result: A4 (Tools TL-gap misses), 2026-12-16

LANTA job 6810877 (smoke 6810874 PASS), gpu-limited, billing 0, 36 min. Label: 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100; client tree ef162ce; runner 5ed76e8. Record: [`a4-tlmiss-result.json`](a4-tlmiss-result.json).

| read (window samples 2-7, 54 pairs) | arm-only | ref-only | lead | p | PC (same window) | verdict |
|---|---|---|---|---|---|---|
| rule | 8 (4 q) | 2 (2 q) | 6 | 0.055 | 12 vs 0 | same direction |
| reader (corrected) | 7 (4 q) | 2 (2 q) | 5 | 0.090 | 10 vs 0 | same direction |

Right answers in the window (rule): control 31 of 54 on the PC, 36 on LANTA; the arm 43 on the PC, 42 on LANTA. So the lead shrank
because LANTA's control got 5 more of these rows right, not because the arm got fewer. Control's finishes in the window: stop 37, stuck 17
(the PC's control: stuck 21); the arm's: stop 54.

Where the pairs part ([`a4-tlmiss-parting.json`](a4-tlmiss-parting.json), `scripts/lanta/replicate_parting.py`, on the token ids; no text
read): 69 of the 72 pairs part early (3 are token-identical), median token 46 over the 69 (2 to 725; the 47 first written here counted the
identical pairs at their length, ERRATA MR-77), so no gain and no loss has an act at or before its parting
point. On this bed the parting test does not discriminate: every pair that parts does so before any act could fire, so it cannot tell an act's
effect from path noise; the evidence is the paired count and the finishes (control stuck 22, the arm 0). The 2 control-only answers (B1-M-022#7, B1-M-033#4) part at tokens 31 and 2. Control stopped
right in 428 and 356 tokens; the arm went on to 9,075 and 6,454 tokens, and its acts came much later on the parted path (first at token 8,790:
2 loop closes, 2 answer rewinds, an answer close; first at 4,476: 20 loop closes, a tool livelock, an answer close). Both ended `stop` and wrong,
class guided by software (the tool's value). So they are touched losses, 2 against the PC's 0; none of these acts puts a value (a loop close
puts `</think>`, an answer close the answer cue, a rewind draws the answer again), so there is no value to check. Of the 8 window gains,
control left 7 stuck; 3 carry an act in the arm's answer (a tool livelock and an answer close), 5 none anywhere (the PC: 6 gains carried
the act). Whether an arm flag changes an answer without writing an event: checked, none does; the 5 are draws of the engine, read in
[Open read: parting before any act](#open-read-parting-before-any-act).

Tokens on the same 54 pairs: the arm 142,355 against control 110,251 (+29 %; median 716 against 692.5, paired median difference -12). The
total is set by a few pairs: the 19 pairs where the arm acted carry +39,203, the 35 where it did not -7,099 (no act); one both-wrong pair
(B1-M-033#2, control stuck) carries +22,426 alone, and the two touched losses +14,745. On the PC the same window was 104,158 against 107,063.
Answer classes in the window: the arm 40 guided by software (30 right) and 14 the model's own (12 right); control 25 guided (25 right) and
29 own (11 right); written by software 0 in both.

All 72 pairs, beside the window: rule 10 vs 2 (p 0.019), reader 8 vs 2 (p 0.055); right 56 vs 48 (PC 57 vs 45); control stop 50, stuck 22;
the arm stop 72; tokens 178,844 against 147,809 (+21 %, paired median difference -5.5; PC -11 %); the arm's classes 53 guided, 19 own.

## Result: A29 (Tools fresh whole bed), 2026-12-16

LANTA job 6811022 (smoke 6811019 PASS), gpu-limited, billing 0, 54 min. Label: 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100; client tree 859c79c (the round's own tree, so no fallback); runner a0b0a02; 240 q x 2 seeds, 480 answers per arm. Record: [`a29-tlfresh-result.json`](a29-tlfresh-result.json).

| read (window samples 0-1, every pair: 480 pairs) | arm-only | ref-only | lead | p | PC (same pairs) | verdict |
|---|---|---|---|---|---|---|
| rule | 14 (11 q) | 1 (1 q) | 13 | 0.00049 | 12 vs 2 | **replicated** |
| reader (corrected) | 13 (11 q) | 1 (1 q) | 12 | 0.00092 | 12 vs 2 | **replicated** |

The committed criterion is met on both scorers (lead >= 2, one-sided sign test p < 0.05, the PC's sign). Right answers: the arm 473 and control 460 by rule (the PC: 474 and 464), 474 and 462 by the reader (the PC: 474 and 464). Finishes: control stop 462, stuck 18 (the PC's control: stop 466, stuck 14); the arm stop 480 (0 stuck, as on the PC). Events: the arm loop close 156, answer close 16, answer rewind 6, tool livelock 13 (early cycle counter 15), on 20 of 480 answers; control tool livelock 10 (the PC's arm: loop close 524, answer close 15, tool livelock 15, on 16 answers).

**Parting** ([`a29-tlfresh-parting.json`](a29-tlfresh-parting.json), `scripts/lanta/replicate_parting.py`, on the token ids; no text read): 412 of the 480 pairs part early (68 are token-identical), median token 53 over the 412 (0 to 642; the PC 425 of 480, median 53; the 75.5 and 65 first written here counted the identical pairs at their length, ERRATA MR-77), and none of the 20 pairs where the arm acted has an act at or before its parting point. So the parting test does not discriminate on this bed: every pair that parts does so before any act could fire, so it cannot tell an act's effect from path noise (they are the engine's draws: [Open read: parting before any act](#open-read-parting-before-any-act)); the evidence is the paired count and the finishes.

**The control-only answer.** One (B1F-M-060#1; the PC had two, B1F-M-060#1 and B1F-N-026#1, both untouched there). It parts from control at token 12. Control stopped right in 561 tokens; the arm went on to 7,574 tokens, with one loop close (recorded at offset 7,945 of the arm's token ids, which counts the tool replies' tokens too, so it can exceed the generated count) and ended `stop` and wrong, class guided by software (the tool's value). So it is a touched loss, 1 against the PC's 2 untouched: the act came after the parting point, and a loop close puts `</think>`, not a value, so there is no value to check. The same question's other seed (B1F-M-060#0) is an arm-only gain: control stuck at 8,968 tokens, the arm right in 414.

**The arm-only gains.** By rule 14 (13 where control was stuck, 1 where it stopped wrong), by the reader 13 (12 stuck, 1 stop); parting points median 52, at most 423; classes 12 guided by software, 2 the model's own (rule). Of the rule's 14, **3 carry an act in the arm's answer** (each a tool livelock and an answer close; two also a loop close) and **11 carry none anywhere**; the reader's 13: 3 and 10. Of control's 18 stuck answers the arm acted on 7 and not on 11. Whether an arm flag changes an answer without writing an event: checked, none does; the 11 are draws of the engine, read in [Open read: parting before any act](#open-read-parting-before-any-act).

**Tokens**, the arm against control on the same 480 pairs (the window is every pair, so the two scopes are the same numbers):

| | pairs | arm total | control total | ratio | arm / control median | paired median diff |
|---|---|---|---|---|---|---|
| LANTA A100 | 480 | 350,423 | 328,925 | +6.5 % | 360.5 / 360.5 | 0 |
| PC layer | 480 | 378,873 | 310,259 | +22.1 % | 356 / 354.5 | 0 |

| split of the 480 pairs | LANTA pairs | LANTA diff total (median; arm more / less) | PC pairs | PC diff total (median; arm more / less) |
|---|---|---|---|---|
| arm acted | 20 | +38,608 (1,347.5; 15 / 5) | 16 | +85,939 (1,317.5; 15 / 1) |
| arm did not act | 460 | -17,110 (0; 196 / 187) | 464 | -17,325 (0; 200 / 195) |
| control stuck | 18 | -26,903 (-1,197; 3 / 15) | 14 | +42,533 (-1,085; 2 / 12) |

The acted pairs set the totals in both places: on LANTA the three largest (B1F-N-006#0 +7,281, B1F-M-060#1 +7,013 the touched loss, B1F-L-048#0 +6,320) are 20,614 of the +38,608; on the PC one answer (B1F-L-048#1, 71,664 against 4,194) is most of the +85,939. The largest single pair on LANTA is the other way: B1F-L-055#0, -12,603 (control stuck, the arm did not act, both wrong).

**Answer classes** (all 480 answers per arm; written by software 0 in every arm): the arm 381 guided by software (380 right) and 99 the model's own (93 right); control 369 guided (369 right) and 111 own (91 right). The PC: the arm 383 guided and 97 own; control 370 guided and 110 own.

## Open read: parting before any act

The question (2026-12-16): control and the antiloop arm share rows, seeds, prompt ids, server and card, yet nearly every pair parts within
a few dozen tokens with no act before the parting point, and most arm-only gains carry no act anywhere. Read on the token ids and the
records' counts only (`scripts/pc/aa_parting.py`; no text, gold, reply or reader file read). Nothing was run on an engine.

**The cause: the engine does not repeat a request; no arm flag changes decoding before an act.**

- **The arm sends the same requests as control until its first act.** Every request is built in one place, `drive_http`
  (`tools/igc/tir4b.py:3804-3807` at 859c79c): prompt + text so far, `n_predict` and stops from `Rollout.request()` (`:1467-1526`),
  `cache_prompt=True`, `seed = (seed_of(seed, row id, sample) + reseed + len(out)) % 2**31` (`seed_of`, `:3476`, does not depend on the
  arm), the sampling of the run, `logit_bias` only from `Rollout.bias()` (`:1340-1354`) and the channel's `mip_id` (`extra`, `:4017-4023`,
  the answer's key only). The antiloop flags enter none of these HTTP fields: `--logit-value`, `--suppress-recheck`, `--no-digit-join` and
  `--tool-repeat-ban`, the only sources of a bias or a shorter request, are off in both arms (`arm.json`), and the chunk is
  `CHUNK = 1024` in both. `--loop-close`, `--answer-close`, `--answer-rewind`, `--early-cycle`, `--shape-cap` and `--cover-cap` act in
  `take()` between requests and each writes an event (or the `early_cycles` counter) when it acts; `reseed` moves only on a rewind (an
  event). In the MIP service the arm adds `EarlyCycle` and `RepeatCycle(progress=True)` (`tools/igc/stream_detect.py:311-318`), but with
  `--stream-act` off and no acting reader their findings are dropped as `not applied` (`tools/igc/mip_channel.py:859-861`). The same
  holds at A4's tree ef162ce (`drive_http`, `bias`, `request`, `take`'s head, `loop_detectors` and `extra` read the same; `looping_now`
  differs only by `line_back_due`, which is in both arms). The ids the service asks the shim to report (`_watch_for`, `mip_channel.py:739`) are the same: the arm's
  extra loop detectors watch none (`stream_detect.py:52`, the default empty `watch`).
- **The one flag that changes the flow with a count and no event is `--guard-progress`** (`tir4b.py:1822-1830`: the counting check's
  hold is declined when the rounds are nearly all new, counted as `guard progress: held`). It declined **0 times** in all four runs (LANTA
  A29 and A4, the PC's fp-tlfresh and fp-tlmiss: no record has the count). Over every arm answer with no act (LANTA A29 460, A4 47; PC
  464, 44) no detector count other than `read` is set and no loop counter is non-zero; their only events are the model's own tool calls
  and the tool's replies. So no flag changed any of these answers silently.
- **The same arm run twice parts just as early.** Same-flag pairs of PC runs (859c79c or ef162ce, the same llama-server binary
  94ea6fbdbe0a6912, RTX 5060 Ti) on the (row, sample) keys two runs share with equal prompt ids, so every request carries the same seed:
  control against control, 238 compared answers (238 distinct (row, sample) keys, 119 questions) over 6 run pairs, 25 token-identical, the
  other 213 part at a median token 57 (quartiles 22.5 and 165.5, max 659); the antiloop arm against itself, 202 compared answers (202 keys,
  101 questions) over 5 run pairs, 28 identical, 174 part at a median 45 (15.75, 171; max 502). The `fp-tlfright-antiloop-diskfull`
  attempt (C: filled during it and the server faulted) is left out. Every one of them parts before token 1,024, inside the first thinking request when no tool call came first; 2 + 2 part at the
  first token, from an identical prompt and seed. The arm against control: LANTA A29 412 of 480 part (68 identical), median 53; LANTA A4
  69 of 72 (3), median 46; PC A29 425 of 480 (55), median 53; PC A4 69 of 72 (3), median 76. A 2x2 on the 80 keys the PC's fp-tlfresh
  and fp-tlfresh-r8 runs share: control-control 10 identical, median 71.5; arm-arm 16, 36.5; the two control-arm pairings on those keys 10
  and 10, medians 52 and 61. The flags add no parting the engine does not make on its own
  ([`aa-parting-pc.json`](aa-parting-pc.json), [`aa-2x2-tlfresh-pc.json`](aa-2x2-tlfresh-pc.json),
  [`arm-vs-control-parting.json`](arm-vs-control-parting.json)). What the A/A is: the same request in a different run whose other rows
  differ (another rows file), so the slots it shares the batch with differ, as they do between the arm and control. Its rows were chosen
  by an earlier run's outcome (`right40`, `miss`), so it is read for identity and parting only, not as an outcome noise floor.
- **Where it enters: the logits, not the draw.** llama-server makes a new sampler for every request (`tools/server/server-context.cpp:1725`
  at llama.cpp-mip2 8fa1099) with the request's seed (`common/sampling.cpp:413`, `llama_sampler_init_dist(params.seed)`), so the random
  draw repeats; a different token from the same draw means different logits. The server's own documentation names the likely route
  (`tools/server/README.md:580`, on `cache_prompt`): logits are not bit-identical across batch sizes (prompt processing against token
  generation), so a reused prefix, and the number of slots decoded together, change them. This is inferred from the code and the counts,
  not measured; which of the two (prompt cache, batch composition) dominates is open. A test that would settle it, for the developer:
  control run twice on the same rows with nothing else on the server, and once at `-np 1`.

**What it means for "gains with no act".** On this engine a pair is two separate draws from the same row (they share a prefix, and 11-14 % are identical), not one path
with and without an act. Control's stuck answers are 0 right (LANTA A29 18, PC 14; LANTA A4 17, PC 21 in the window); the arm's draws loop about
as often (it acted on 20, 16, 19, 21) and end right on 15, 14, 7, 10 of them. The cross-tab on LANTA A29: of the 20 acted pairs, 13 had a
control that finished right (12 the mirror draws: the arm's path looped, it acted, both end right, so they never show as a gain; 1 the
touched loss) and 7 a control that was stuck (3 arm right); of the 460 pairs with no act, 10 are a control stuck against an arm right (the no-act gains: control's draw looped,
the arm's did not) and 1 a control wrong against an arm right. So the no-act gains are not the arm's doing pair by pair, and not a silent
flag's; the arm's effect is in the rate: the answers that would have ended stuck on its own looping draws end right instead, which shows
in the paired count as the losses that do not occur. The sign test stays valid as a test of the difference in outcome rates (under no
effect the two draws of a pair are exchangeable, so a discordant pair is equally likely either way); the lead (A29 rule 14 vs 1,
reader 13 vs 1) is evidence for the arm at that level. Per pair, causality and the parting test cannot be read on this engine
configuration. The counterfactual "the arm's looped draws would have ended stuck" holds where the bench's own repeat check would have
held; `--early-cycle`, `--shape-cap` and `--cover-cap` catch loops it may not, so for those the stuck end is not certain. Recorded as
[PB-48](../../../docs/knowledge/problems.md#pb-48-the-engine-does-not-repeat-a-request-a-pair-is-two-draws-not-one-path).

## Engine repeat: batch or prompt cache (criterion committed before any run, 2026-12-16)

The developer approved the test the open read above asked for: does the engine repeat a request when nothing but the engine's own state
can differ? Three A/A runs of A4's control (`tools-b1/rows-tlmiss.jsonl`, 9 q x 8 samples = 72 answers a copy, seed 1, client tree
ef162ce, the control flags `--channel --stream-detect --unified-detect --loop-onset --sandbox-gate`, signals tokprob,cand k 64,
`-c 393216`, the same llama.cpp 8fa1099 sm_80 server and GGUF), each two copies (`control_a`, `control_b`), compared by token ids only.
Label: 4B NVFP4 W4A8 · llama.cpp 8fa1099 sm_80 · LANTA A100. No text, gold, reply or reader file is read; there is no API reader step
(the folder ends `AA-DONE`).

| spec | `-np` / live | server | what differs between its two copies |
|---|---|---|---|
| [`a4-aa-batch`](../../../scripts/lanta/replicate/specs/a4-aa-batch.env) | 13 / 12 (A4's own) | one server, copy b after copy a | the batch makeup (which answers decode together, which slot an answer gets) and the prompt cache / slot state copy a left |
| [`a4-aa-fresh`](../../../scripts/lanta/replicate/specs/a4-aa-fresh.env) | 13 / 12 | a fresh server per copy | the batch makeup only (both copies start from an empty cache) |
| [`a4-aa-serial`](../../../scripts/lanta/replicate/specs/a4-aa-serial.env) | 1 / 1 | a fresh server per copy | nothing on purpose: one answer at a time in a fixed order (tir4b's `pool.map` with one worker), both from an empty cache, so the same cache history |

`a4-aa-fresh` is an addition to the two asked for: batch against serial changes two things at once (the batch, and the carry between
copies on one server), and this run separates them for about 25 more minutes.

**The optional run (`-np 1` with `cache_prompt` off) is not possible without changing tir4b, so it is skipped.** tir4b at ef162ce
sends `cache_prompt=True` in every request (`tools/igc/tir4b.py:3717`), and llama-server takes the request's field over its own default
(`tools/server/server-schema.cpp:31` and `:534` at 8fa1099: `--no-cache-prompt` only sets `params_base.cache_prompt`, the default a
request overrides). No environment variable or flag of the tree turns it off. Inside one batch run the cache cannot be separated from the
concurrency either: which slot an answer lands in, and so which prefix it reuses, follows the timing of the other answers.

**The read** (`scripts/lanta/aa_compare.py`, one line per pair: compared keys and questions, token-identical, parted, the median first
parting token over the pairs that part only, min and max, how many part at token 0). Comparisons: batch a vs b; batch a and b each vs A4's
control on LANTA (job 6810877, `rep-a4-tlmiss/control`; the arm-vs-control there parted 69 of 72, median 46); fresh a vs b; serial a
vs b. "Identical" means 72 of 72 compared keys token-identical; anything fewer is "not identical", and its parted count and median are
reported beside it.

**Criterion, fixed before any run:**
- **serial identical, batch not identical:** the batch makeup causes the parting (with what it brings: the slot an answer lands in and the
  prefix it reuses). Then fresh says whether the carry between copies adds to it: fresh not identical means the concurrency
  alone is enough; fresh identical (with batch not) means the state one copy leaves on the server for the next.
- **serial not identical, batch not identical:** something other than the batch makeup: the prompt cache or slot state inside one answer's
  own history, or a nondeterministic kernel. The serial pair's first answer tells these apart where it can: it ran first on a fresh
  server (ids.jsonl is in run order at live 1; `aa_compare.py` reports it as `first`), so its first request met no cache and no batch
  mate; if it parts before token 1,024 (its first request, `CHUNK`), the cause is neither the cache nor the batch (a nondeterministic
  kernel). If it is identical or parts later, telling the cache from the rest needs the run with the prompt cache off, which needs a
  tir4b change (above), so it is stated as the next step, not run here.
- **serial identical, batch identical:** the engine repeats a request on LANTA, and the earlier parting (PC runs with other rows files on
  the server; arm against control) came from other load on the server, not from this configuration itself.
- **serial not identical, batch identical:** not expected; read as a fault of the serial run (its log and `setup`) before anything else.

Checks before reading: each copy's `check-<job>.txt` PASS (exit 0, 72 records, refused 0, the signals, no KV error line); the `server`
line's sha256 in each new `setup` equal to job 6810877's `setup` (the same binary) before batch is read against A4's control; the
`samples ... np ... ; one server for every arm` or `a fresh server per arm` line says what ran. A copy stopped by the wall is moved aside
and run again whole, never resumed: a resumed copy has another cache history and other slot mates (the runner refuses `REP_RESUME=1` on an
A/A spec, and on a one-server spec it refuses to run one copy beside a finished one: the whole folder is moved aside and run again).

**Wall time**, from A4's control on LANTA (job 6810877: 147,809 tokens in 597 s of tir4b at 12 live; the longest answer 12,784 tokens in
488 s, about 26 tok/s for one answer among 12). Batch and fresh: two copies of about 10 min each plus the server's start, inside
`replicate-pair.sbatch`'s 3 h. Serial: the sum of the answers' times; 26 tok/s is a lower bound on one answer alone, so 147,809 / 26 =
5,685 s, about 1.6 h a copy and 3.3 h for the two with the starts; a copy is a draw and can be longer (control's stuck answers are the
long ones), so `replicate-pair-long.sbatch`'s 8 h (about 2.4x); under the 8 h at which it would be split.

**Commands on LANTA, in order** (`P`, `W`, `RUNS`, `CLONE` as above; the runner commit pushed first, the clone fetched, `R` its per-SHA tree):
```
git -C $CLONE fetch -q origin '+refs/heads/*:refs/remotes/origin/*'
LANTA_FROZEN=<the pushed main SHA, full> bash $CLONE/scripts/lanta/setup.sh tree; R=$W/run-<7 of main>
ls -d $W/run-ef162ce; ls $RUNS/rep-a4-tlmiss/control/ids.jsonl    # A4's control: the batch copies' third reference
sha256sum $W/tools-b1/{rows-tlmiss.jsonl,register.json} | cut -c1-16     # 640780c3422d035f, 2e39bfcff324e5c2
# 1. the serial smoke (-np 1 and a server restart between copies, both new on LANTA): 1 row, 1 seed, two copies
squeue -p gpu-limited -h -t PD | wc -l
LANTA_REPO=$R REP_SPEC=a4-aa-serial SMOKE=1 LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'A/A serial smoke' $R/scripts/lanta/replicate-pair-smoke.sbatch
#    once it runs: scontrol show job <id> | grep -o 'billing=[0-9]*'   (must be 0); after: cat $RUNS/rep-a4-aa-serial-smoke-<id>/check-<id>.txt (PASS),
#    grep -c '^server start ' $RUNS/rep-a4-aa-serial-smoke-<id>/llama.log   (2)
# 2. after the smoke has passed and ended (its folder name starts with rep-a4-aa-serial, which the stall watcher matches): the three runs, each its own job and folder; they may queue together
LANTA_REPO=$R REP_SPEC=a4-aa-batch       LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'A/A batch'       $R/scripts/lanta/replicate-pair.sbatch
LANTA_REPO=$R REP_SPEC=a4-aa-fresh       LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'A/A batch fresh' $R/scripts/lanta/replicate-pair.sbatch
LANTA_REPO=$R REP_SPEC=a4-aa-serial      LANTA_LEDGER=$P/ledger.tsv $P/bin/free-sbatch mip 'A/A serial'      $R/scripts/lanta/replicate-pair-long.sbatch
# 3. the checks, then the read on the frontend (system python3 3.6 is enough)
for s in a4-aa-batch a4-aa-fresh a4-aa-serial; do tail -n 1 $RUNS/rep-$s/check-*.txt; ls $RUNS/rep-$s/AA-DONE; done
grep '^server ' $RUNS/rep-a4-aa-batch/setup $RUNS/rep-a4-tlmiss/setup | grep -o 'sha256 [0-9a-f]*'                # the same twice
python3 $R/scripts/lanta/aa_compare.py --out $RUNS/aa-engine-repeat.json \
  --pair batch       $RUNS/rep-a4-aa-batch/control_a       $RUNS/rep-a4-aa-batch/control_b \
  --pair batch-a-vs-a4 $RUNS/rep-a4-aa-batch/control_a     $RUNS/rep-a4-tlmiss/control \
  --pair batch-b-vs-a4 $RUNS/rep-a4-aa-batch/control_b     $RUNS/rep-a4-tlmiss/control \
  --pair fresh       $RUNS/rep-a4-aa-fresh/control_a       $RUNS/rep-a4-aa-fresh/control_b \
  --pair serial      $RUNS/rep-a4-aa-serial/control_a      $RUNS/rep-a4-aa-serial/control_b
```

Added to the engine-repeat criterion before the serial smoke (2026-12-16): if the serial smoke's two copies (one row, one seed, each on a
fresh server at `-np 1`) already part before token 1,024, the parting is neither the batch nor the cache carried between copies; the 3.3 h
serial run is then skipped and that is said.

## Criterion for A9 (the trade-off on right rows), fixed 2026-12-16 before its smoke

A9 measured that the arm turns no right answer wrong (PC 3 vs 0, samples 2-7). Read by rule and by reader: "replicated" if control-only does
not exceed arm-only; "not replicated" if control-only leads by 2 or more at one-sided p < 0.05; otherwise "no difference shown". Each
control-only answer is reported with whether the arm acted in it; no per-pair cause is given (PB-48). The PC read through
`replicate_read.py` on `fp-tlfresh-r8-{control,antiloop}` returns 3 vs 0 by rule and by reader (checked before the submit); A10's through the
same reader on `fp-se3chk-own-{ref,oracle}` returns rule 17 vs 1, reader 14 vs 2, the record's numbers.

## Result: A9, Tools fresh trade-off on right rows (2026-12-16)

Job 6811975 (smoke 6811842 PASS), `gpu-limited`, billing 0, runner tree `run-352a65b`, rows `rows-tlfresh-right40` (40 q, the rows control
got right twice on the PC) x 8 seeds x 2 arms, check file all PASS, 320 records per arm; reader run on the PC (`finish-pair-on-pc.sh`), every
reply has a verdict. Label: 4B NVFP4 W4A8 · llama.cpp · LANTA A100. Record: [`a9-tlfright-result.json`](a9-tlfright-result.json).

**Verdict by the criterion fixed before the smoke: replicated** (control-only does not exceed arm-only, rule and reader).

| | arm-only | control-only | p (one-sided) | PC |
|---|---|---|---|---|
| window, samples 2-7, rule = reader | 5 (3 q) | 0 | 0.031 | 3 vs 0 |
| all 8 samples, rule = reader | 6 (3 q) | 0 | 0.016 | |

The arm turned no right answer wrong (0 control-only of 320). Right: arm 320, control 314. Finishes: control stop 315, stuck 5; arm stop 320.
Classes: control guided 248, own 72; arm guided 255, own 65. Tokens: arm 192,108 against control 204,620 (-6.1 %), median 393.5 against
387.5. The 6 arm-only answers: 3 of B1F-N-034 where control was stuck and the arm closed a tool livelock (loop close, answer close); 2 of
B1F-N-046 where control was stuck and the arm made no act; 1 of B1F-C-019 with no act. No per-pair cause is given (PB-48): an answer with no
act differs by the engine's path, not by the arm.

## Result: the A/A runs (2026-12-16)

Jobs 6811789 (batch), 6811790 (fresh), 6811791 (serial), `gpu-limited`, billing 0, A4's control, 9 q x 8 samples = 72 answers a copy, the
same server binary (sha256 prefix de6ea8f518ef7166 in all four setup lines), every check PASS; the serial run's log has 2 server starts.
Read with `scripts/lanta/aa_compare.py` on the frontend. Label: 4B NVFP4 W4A8 · llama.cpp · LANTA A100.

| pair | identical | parted | median first parting token | at token 0 |
|---|---|---|---|---|
| batch a vs b | 1 / 72 | 71 | 26 | 2 |
| batch a vs A4 control | 2 / 72 | 70 | 55 | 2 |
| batch b vs A4 control | 0 / 72 | 72 | 72.5 | 0 |
| fresh a vs b | 0 / 72 | 72 | 55.5 | 2 |
| serial a vs b | **72 / 72** | 0 | - | 0 |

**By the criterion fixed before the runs: serial identical, batch not identical, so the batch makeup causes the parting** (the slot an
answer lands in and the prefix it reuses, with the other answers in flight); **fresh not identical, so the concurrency alone is enough**, the
state one copy leaves on the server adds nothing needed. The engine repeats a request exactly when answers run one at a time from a fresh
server. This settles PB-48's cause on LANTA: a paired run with answers in flight cannot be read pair by pair; the sign test on outcomes
stays the read. A run that needs a per-pair cause (a fork test at the act) has to run its pairs serially (`-np 1`, one worker) on a fresh
server, at the measured cost of one answer at a time.

## Result: A10, Search SE3 check side, own-article tier (2026-12-16)

Job 6811991 (smoke 6811843 PASS), `gpu-limited`, billing 0, runner `run-352a65b`, tree 859c79c, rows `rows-se3check-own` (37 q x 2 seeds x 2
arms, sha16 6cdb218dd9dea752), oracle facts sha16 5d706362bf376aa3; check PASS, 74 records per arm; reader on the PC, every reply has a
verdict. Label: 4B NVFP4 W4A8 · llama.cpp · LANTA A100. Records: [`a10-se3chk-result.json`](a10-se3chk-result.json) (the paired read),
[`a10-se3chk-check-read.json`](a10-se3chk-check-read.json) (`scripts/pc/se3_check_read.py`, which reproduces every number of
`results/modules-1201/se3-check-oracle.json` on the PC folders; counts, ids and p only).

**Verdict by the committed criterion: replicated**, rule and reader.

| | arm-only | ref-only | p (one-sided) | PC |
|---|---|---|---|---|
| rule | 11 (8 q) | 1 (1 q) | 0.0032 | 17 vs 1 |
| reader (`same`) | 10 (8 q) | 0 | 0.00098 | 14 vs 2 |
| rule and reader | 8 (6 q) | 0 | 0.0039 | 13 vs 1 |

- **Steered atoms: 49 of 74 arm answers carry a `retrieved` steer (PC 55 of 74); 49 of 49 equal the oracle line and hold a gold alias as a
  whole-token run: 0 wrong atoms.** 46 of 49 were applied; 3 were not (`no plan in time`), all three rule-wrong. No answer with an applied
  steer has `injected` 0.
- **Uptake:** right arm answers 11 of 11 hold the atom's alias (all applied); wrong 0 of 38. Marked pairs: rule 11 gains, 0 losses; reader 10, 0.
- **One unmarked loss:** popqa-1630173#0 (the only ref-only pair; the reader does not call that reference answer `same`); on the PC every
  gain and loss was on a marked pair. Under PB-48 an unmarked pair differs by the engine's path, not by the arm.
- **Rule and reader disagree:** 5 arm answers (2 rule wrong / reader same, 2 rule right / reader hedged, 1 rule right / reader different),
  1 reference answer; listed by id in the record, not read.
