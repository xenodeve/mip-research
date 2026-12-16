#!/bin/bash
# PB-46 (o), the LANTA check of the BanCache fix: ban-trace-repro.sbatch's rounds (the smoke room bank, py4fal-ref then py4fal, --live 4,
# the ban trace on, the mean watcher) run on a tree of main that holds code_check.BanCache, NOT the frozen tree 5317b1b (which keeps the old
# walk). Set name smoke2b-tc1 (tc: trace + carry), rounds smoke2b-tc1-rNN, as 6810794's smoke2b-tr2.
# Before submitting (the master; nothing here builds a tree):
#   1. the runner checkout at $REPO pulled to the commit that holds this file (the mean watcher, ban_trace_read.py);
#   2. the tree: bash $REPO/scripts/lanta/setup.sh tree <SHA>   (SHA = that commit or later on main; makes $W/run-<SHA:0:7>);
#   3. LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv REPRO_TREE_SHA=<SHA> free-sbatch mip 'PB-46 (o) BanCache repro smoke2b-tc1' \
#        $REPO/scripts/lanta/ban-carry-repro.sbatch      (free gpu-limited, billing 0)
# What is read (scripts/pc/ban_trace_read.py on each round's py4fal/ban-trace.jsonl, counts and times only):
#   - if an answer makes rounds (nf growing as its reply writes </think> again): the walked steps' ban_ms against nf. 6810794 on the frozen
#     tree: 12.1 ms per value (13.1); with the cache serving the values already seen it should stay near one value's walk (about 12.5 ms)
#     whatever nf is. That is the mechanism's check, and it needs only one answer that rebuilds, not a slow one.
#   - the gap: in 6810794 py2gen-58#2's gap was 1,637 s of its 1,926, 1,391 s of it under #3's walked steps; of #3's walked service 1,532 s,
#     about 1,450 s was the walk of values already walked in an earlier round (all but one value's walk a step). If the slot texts recur
#     (inferred from their lengths, not seen), the fix removes up to about 1,325 s of #2's gap and about 1,450 s of #3's own service at the
#     same token count: a pair's token time near the normal 20-45 ms instead of about 200. If they do not recur, the walked ban_ms still
#     grows with nf and the fix removes nothing; that reading stops the claim.
#   - a slow answer may not come at all (3 answers in all LANTA rounds so far, all of py2gen-58): then the rounds of any answer are the read,
#     and no slow pair is no evidence either way.
# The tree differs from 5317b1b by more than the cache (main's ReplyText and answer_start fix, PB-46 (i), measured at a few ms a step on
# the PC); the trace's ban_ms is the cache's part alone (CodeBanRead.ban), so the read uses it, not the token time alone.
#SBATCH -A pc701123
#SBATCH -p gpu-limited
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16
#SBATCH -t 01:00:00
#SBATCH -J mip-ban-carry
#SBATCH --signal=B:TERM@300
#SBATCH -o /project/pc701123-mipdkv/mip/runs/slurm/%x-%j.out
set -u
. /project/pc701123-mipdkv/mip/src/mip-research/scripts/lanta/lanta-env.sh   # absolute: sbatch runs a spooled copy of this file
SHA=${REPRO_TREE_SHA:?REPRO_TREE_SHA: the commit of main whose tree holds code_check.BanCache}
SHA=$(git -C "$REPO" rev-parse --verify -q "$SHA^{commit}") || { echo "ban-carry-repro: no commit $REPRO_TREE_SHA in $REPO"; exit 2; }
T=$W/run-${SHA:0:7}
[ -d "$T" ] || { echo "ban-carry-repro: no tree $T (run setup.sh tree $SHA first)"; exit 2; }
grep -q '^class BanCache' "$T/tools/igc/code_check.py" || { echo "ban-carry-repro: $T has no BanCache"; exit 2; }
grep -q "stat='mean'" "$REPO/scripts/lanta/ban_trace_watch.py" || { echo "ban-carry-repro: the runner's watcher is the old median rule (pull)"; exit 2; }
export LANTA_FROZEN=$SHA REPRO_SET=${REPRO_SET:-smoke2b-tc1}
exec bash "$REPO/scripts/lanta/ban-trace-repro.sbatch"
