#!/bin/sh
# SE5's fork round on the PC layer (modules master plan SE5; criterion pinned in results/modules-1205/se5-criterion.json): from
# scripts/pc/se3_fork_run.sh, the arm list cut to `fact` and run once per form, the stall watcher on every arm, a `tir4b exit <rc>` line
# written to each arm's log when it ends. On SE3's tune-side own-article bank, one card (the RTX 5060 Ti, PCI index 1), one server
# start per form, every form one after the other:
#   fact_line          fork_probe --kind search --arm fact --search-steer oracle --search-form fact_line (the reference, rerun here)
#   passage            the same, --search-form passage, on its own eligible forks
#   subject_relation   the same, --search-form subject_relation, on its own eligible forks
# Each form runs on its own bank file, written by scripts/pc/se5_fork_read.py `bank` (the bank's own lines, less the form's
# left_out_keys in se5-eligible.json and the forks whose extract holds no gold alias in se5-extract-gold.json: 55 / 52 / 38 forks).
# The client code (tools/) is the frozen tree's (REPO, e.g. the c6d38fe worktree); this launcher, se5_fork_read.py, stall_kill.sh and
# engine_lock.py are run from this script's own checkout (the frozen tree has no SE5 files). Then the API reader on each form (not in a
# smoke). The whole run goes through the PC's heavy queue (bash C:/Strata-exp/heavy.sh). A GPU run: its own yes first.
#   sh scripts/pc/se5_fork_run.sh [--dry] [--smoke N] TAG REPO
#     --dry       print the commands only: nothing is written, locked, started or queued
#     --smoke N   the first N eligible forks of each form, into OUTBASE/se5-fork-TAG-smoke (a SMOKE marker the reader refuses), no
#                 API reader; read with `python scripts/pc/se5_fork_read.py smoke DIR --oracle FACTS`
#   env: FORMS (default "fact_line passage subject_relation": a form that stopped is restarted alone), OUTBASE (default
#        D:/mip-se5), GPU (1), PORT (8093), MIP_PORT (8095), READER_ENV, SRV
# Layout: OUT/<form>/{bank.jsonl,setup,commit,llama.log,fact.log,watcher.log,fact/} (fact/ is fork_probe's --out); the watcher is
# PROC='tools.igc.fork_probe' sh scripts/pc/stall_kill.sh OUT/<form> fact, which finds the process by the form folder's name
# (fact_line, passage, subject_relation): it assumes no other fork_probe with that word in its command line runs at the same time,
# which the heavy queue and the engine lock (one GPU job) give.
DRY=; SMOKE=
while [ $# -gt 0 ]; do
  case $1 in
    --dry) DRY=1; shift ;;
    --smoke) SMOKE=${2:?--smoke N}; shift 2 ;;
    *) break ;;
  esac
done
TAG=${1:?tag}; REPO=${2:?frozen client tree (REPO)}
HERE=$(cd "$(dirname "$0")/../.." && pwd)
W=C:/Users/xenod/mip-work
BANK0=$W/search/se3-bank-se2-own.jsonl
FACTS=$W/search/se3-oracle-facts.jsonl
SRV=${SRV:-C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe}
GGUF=$W/gguf/qwen35-4b-nvfp4-axion.gguf
GPU=${GPU:-1}; PORT=${PORT:-8093}; MIP_PORT=${MIP_PORT:-8095}
LIVE=4; NP=5; CTX=524288; SAMPLES=2   # se5-criterion.json `kv`: -c 524288 -np 5, --live 4; `common`: --samples 2 --seed 1
FORMS=${FORMS:-fact_line passage subject_relation}
ROOT=${OUTBASE:-D:/mip-se5}/se5-fork-$TAG${SMOKE:+-smoke}

X() { if [ -n "$DRY" ]; then echo "+ $*"; else eval "$@"; fi; }

if [ -z "$DRY" ] && [ -z "$SE5_IN_HEAVY" ]; then
  exec bash C:/Strata-exp/heavy.sh "se5-$TAG${SMOKE:+-smoke}" env SE5_IN_HEAVY=1 sh "$HERE/scripts/pc/se5_fork_run.sh" ${SMOKE:+--smoke $SMOKE} "$TAG" "$REPO"
fi
[ -n "$DRY" ] && echo "+ bash C:/Strata-exp/heavy.sh se5-$TAG${SMOKE:+-smoke} env SE5_IN_HEAVY=1 sh $HERE/scripts/pc/se5_fork_run.sh ${SMOKE:+--smoke $SMOKE} $TAG $REPO"

X "cd $REPO" || exit 1
export PYTHONPATH=$REPO PYTHONIOENCODING=utf-8
if [ -z "$DRY" ]; then
  git -C "$REPO" diff --quiet HEAD -- tools serve || { echo "uncommitted client code in $REPO"; exit 1; }
  git -C "$HERE" diff --quiet HEAD -- scripts/pc/se5_fork_run.sh scripts/pc/se5_fork_read.py scripts/pc/stall_kill.sh \
    || { echo "uncommitted launcher or reader in $HERE"; exit 1; }
fi
X "mkdir -p $ROOT"
[ -n "$SMOKE" ] && X ": > $ROOT/SMOKE"
X "echo \"client \$(git -C $REPO rev-parse HEAD) launcher \$(git -C $HERE rev-parse HEAD)\" > $ROOT/commit"
export PATH="/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin/x64:/c/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3/bin:$PATH"
X "python $HERE/scripts/pc/engine_lock.py acquire --gpu $GPU --owner se5-$TAG --pid \$(cat /proc/\$\$/winpid) --need-bytes-of $GGUF" || exit 3
[ -z "$DRY" ] && trap 'python $HERE/scripts/pc/engine_lock.py release --gpu "$GPU" --owner "se5-$TAG"' EXIT

for FORM in $FORMS; do
  O=$ROOT/$FORM
  X "mkdir -p $O"
  # a restart: an earlier attempt's records, verdicts (answer_check reuses verdicts.json) and log, whose `tir4b exit` line would end
  # the watcher at once, are moved aside, never deleted and never read with the new attempt
  X "[ -e $O/fact ] || [ -e $O/fact.log ] && { A=$O/attempt-\$(date +%Y%m%d-%H%M%S); mkdir -p \$A; mv $O/fact $O/fact.log $O/watcher.log $O/llama.log \$A/ 2>/dev/null; true; }"
  [ -n "$SMOKE" ] && X ": > $O/SMOKE"
  X "python $HERE/scripts/pc/se5_fork_read.py bank --form $FORM --bank $BANK0 --out $O/bank.jsonl ${SMOKE:+--first $SMOKE} > $O/bank.json" \
    || { echo "$FORM: bank not written"; exit 4; }
  X "echo \"server $SRV \$(sha256sum $SRV | cut -c1-16) gguf $GGUF gpu $GPU (PCI index; 1 the RTX 5060 Ti) np $NP args -c $CTX -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2; MIP_CHANNEL 127.0.0.1:$MIP_PORT; form $FORM; live $LIVE; client \$(git -C $REPO rev-parse HEAD); llama.cpp \$(git -C C:/AI/llama.cpp rev-parse --short HEAD)\" > $O/setup"
  X "CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$GPU MIP_CHANNEL=127.0.0.1:$MIP_PORT $SRV -m $GGUF -ngl 999 -c $CTX -np $NP -kvu -fa on -ctk q8_0 -ctv q8_0 --no-cache-idle-slots -cram 0 --prio 2 --host 127.0.0.1 --port $PORT --no-webui > $O/llama.log 2>&1 &"
  SP=$!
  if [ -z "$DRY" ]; then
    for i in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok && break; sleep 2; done
    curl -s -m 2 http://127.0.0.1:$PORT/health | grep -q ok || { echo "$FORM: server did not start"; kill $SP; exit 2; }
  else
    echo "+ (wait for http://127.0.0.1:$PORT/health)"
  fi
  X "PROC='tools.igc.fork_probe' sh $HERE/scripts/pc/stall_kill.sh $O fact > $O/watcher.log 2>&1 &"
  WP=$!
  X "python -m tools.igc.fork_probe --model $W/q4b-hf --server http://127.0.0.1:$PORT --forks $O/bank.jsonl --out $O/fact --kind search --arm fact --samples $SAMPLES --seed 1 --live $LIVE --search-steer oracle --search-oracle $FACTS --search-form $FORM --search-store $W/wiki/dk1-store --search-dump $W/wiki/dump/20231101.en --channel-port $MIP_PORT > $O/fact.log 2>&1"
  RC=$?
  if [ -n "$DRY" ]; then echo "+ echo \"tir4b exit <rc>\" >> $O/fact.log"; else echo "tir4b exit $RC" >> $O/fact.log; fi
  if [ -z "$DRY" ]; then wait $WP; kill $SP; wait $SP 2>/dev/null; else echo "+ wait \$WP; kill \$SP"; fi
  if [ "$RC" != 0 ]; then
    echo "$FORM: fork_probe exit $RC (restart it alone: FORMS=$FORM)"
    [ "$FORM" = fact_line ] && { echo "the reference stopped: the round stops, no API reader"; REF_FAILED=1; break; }
  fi
done

[ -n "$REF_FAILED" ] && exit 5
if [ -z "$SMOKE" ]; then
  ROWS=$ROOT/rows.jsonl
  X "python -c \"import json,sys; seen=set(); [print(json.dumps(dict(id=x['id'], suite=x['suite'], question=x['question'], answer=x['answer']))) for x in map(json.loads, open(sys.argv[1], encoding='utf-8')) if not (x['id'] in seen or seen.add(x['id']))]\" $BANK0 > $ROWS"
  for FORM in $FORMS; do
    X "python -m tools.igc.answer_check $ROOT/$FORM/fact --rows $ROWS --env ${READER_ENV:-D:/Github/mip-research/.env} > $ROOT/reader-$FORM.log 2>&1"
  done
  echo "read: python $HERE/scripts/pc/se5_fork_read.py read $ROOT --bank $BANK0"
else
  echo "smoke read: python $HERE/scripts/pc/se5_fork_read.py smoke $ROOT --oracle $FACTS"
fi
echo SE5 FORK DONE
