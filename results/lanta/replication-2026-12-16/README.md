# Replicating PC-layer results on LANTA (2026-12-16)

The developer's rule (2026-12-16, `AGENTS.md`, "The cycle with LANTA"): each PC-layer result the catalog presents as current is rerun on
LANTA free with the same rows, seeds and flags, so only the environment changes. Arm and reference both run on LANTA, the criterion
below is fixed before the run, and the result is labelled a replication (its rows were already read). It is read beside the PC result as
a reference. LANTA records carry `4B NVFP4 · llama.cpp+MIP · LANTA A100`.

**State (2026-12-16): A4 ran and is read (same direction, rule and reader; [Result: A4](#result-a4-tools-tl-gap-misses-2026-12-16)); A29 is next.**
The runner, the specs, the check, the paired read and the PC finish are tested on the PC (`tools/test_lanta_replicate.py`).

## The list, in order

Group A runs in this order. Each row gets a spec under `scripts/lanta/replicate/specs/` before it runs.

| # | Result | PC record | PC result (the pairs the criterion reads) | Spec | Status |
|---|---|---|---|---|---|
| A4 | Tools TL-gap misses: 9 q x 8 seeds, control vs antiloop | [`tlgap-misses.json`](../../tools-b1/tlgap-misses.json) | samples 2-7: rule 12 vs 0, reader 10 vs 0 (5 q); right 57/57 vs 45/47 of 72 | `a4-tlmiss.env` | ran 2026-12-16, job 6810877: same direction (rule 8 vs 2, reader 7 vs 2 in the window) |
| A29 | Tools fresh whole bed: 240 q x 2 | [`tlfresh-wholebed.json`](../../tools-b1/tlfresh-wholebed.json) | all 480 pairs: rule 12 vs 2, corrected 12 vs 2 (10 q) | `a29-tlfresh.env` | built; next (one 8 h job, resumable) |
| A9 | Tools fresh trade-off on right answers: 40 right-twice q x 8 seeds | `tlfresh-wholebed.json`, `stage3` | 0 right -> wrong over 320 arm answers (rule and reader); samples 2-7 3 vs 0 | to write | after A29 |
| A10 | Search SE3 (a), own-article tier, check side | `results/modules-1201/se3-*.json` (the exact record is named in its spec) | as its record | to write | after A9 |
| Bed 4 | Bed 4 final half, `stack` vs control (FP-c + FP-d, 60 q x 2) | `docs/INDEX.md` headline row, `results/` record named in its spec | reader 117 vs 97 of 120, `stack` alone right 20, control alone 0 | to write | last of group A |

Not replicated, with the reason:
- **A1:** no trend to confirm.
- **Control-only rows** (SY6, SY7, the F first passes): there is no arm, so there is no lead to replicate.
- **Box rows A18 and A33:** they wait for a port of the stored-box path.
- **Ban rows:** they wait for PB-46 (i), the slow answer after `</think>` on LANTA.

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
read): every pair parts early, median token 47 over the 72 pairs (2 to 725), so no gain and no loss has an act at or before its parting
point. On this bed the parting test does not discriminate: every pair parts before any act could fire, so it cannot tell an act's
effect from path noise; the evidence is the paired count and the finishes (control stuck 22, the arm 0). The 2 control-only answers (B1-M-022#7, B1-M-033#4) part at tokens 31 and 2. Control stopped
right in 428 and 356 tokens; the arm went on to 9,075 and 6,454 tokens, and its acts came much later on the parted path (first at token 8,790:
2 loop closes, 2 answer rewinds, an answer close; first at 4,476: 20 loop closes, a tool livelock, an answer close). Both ended `stop` and wrong,
class guided by software (the tool's value). So they are touched losses, 2 against the PC's 0; none of these acts puts a value (a loop close
puts `</think>`, an answer close the answer cue, a rewind draws the answer again), so there is no value to check. Of the 8 window gains,
control left 7 stuck; 3 carry an act in the arm's answer (a tool livelock and an answer close), 5 none anywhere (the PC: 6 gains carried
the act). Open: whether an arm flag changes an answer without writing an event (an answer with no act should decode as control's would);
no cause is given for those 5 until that is checked.

Tokens on the same 54 pairs: the arm 142,355 against control 110,251 (+29 %; median 716 against 692.5, paired median difference -12). The
total is set by a few pairs: the 19 pairs where the arm acted carry +39,203, the 35 where it did not -7,099 (no act); one both-wrong pair
(B1-M-033#2, control stuck) carries +22,426 alone, and the two touched losses +14,745. On the PC the same window was 104,158 against 107,063.
Answer classes in the window: the arm 40 guided by software (30 right) and 14 the model's own (12 right); control 25 guided (25 right) and
29 own (11 right); written by software 0 in both.

All 72 pairs, beside the window: rule 10 vs 2 (p 0.019), reader 8 vs 2 (p 0.055); right 56 vs 48 (PC 57 vs 45); control stop 50, stuck 22;
the arm stop 72; tokens 178,844 against 147,809 (+21 %, paired median difference -5.5; PC -11 %); the arm's classes 53 guided, 19 own.
