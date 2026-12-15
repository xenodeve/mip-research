#!/bin/sh
# Stop a tir4b run in a KV-pool livelock (TL3 tools arm, 2026-12-02: six answers of repeated tool-call rounds filled the shared
# 393,216-token pool; from then on none could grow or finish and the server re-read evicted slots). The signal is the server's own:
# tir4b logs "the KV pool is full" when the server refuses a step for want of room. Stop only when no answer has finished for STALL s
# counted from the first pool-full line after the last finished answer; a long answer that still has room never logs that line, so it
# is never stopped (full context, CLAUDE.md rule 5). STALL 2700 s: the 45 min fixed before any arm was read.
# Args: run dir (fp-<tag>), arm (control | antiloop | stack; default control): the log is <dir>/<arm>.log, the records <dir>/<arm>/.
# The tir4b is found by its command line in the MSYS `ps -ef` (`tir4b.py run` and the run dir's name), which shows the arguments of
# a process started from sh, as pc_firstpass.sh starts it; a tir4b started outside sh shows no arguments there and is not found.
# PROC (default `tir4b.py run`): the words of the run's command line the process is found by (a fork runner, scripts/pc/py4d_fork.py,
# sets `py4d_fork.py run`; its log has the same ` done` and pool-full lines, and its launcher writes the same `tir4b exit` line).
# Env, for the test only (tools/test_stall_kill.py); the defaults are the live watcher's: POLL 60 (s between reads of the log, a
# cost argument: a 45 min bound read once a minute); STALL_KILL_DRY=1 prints the Windows pid it would stop instead of taskkill (on Linux, with no
# /proc/<pid>/winpid: the pid, and kill -9 in place of taskkill).
D=$1; ARM=${2:-control}; PROC=${PROC:-tir4b.py run}; STALL=${STALL:-2700}; POLL=${POLL:-60}; L=$D/$ARM.log; I=$D/$ARM/inflight.jsonl
while [ ! -f $L ]; do sleep $POLL; done
last=""; nfull=0; tfull=""
while true; do
  grep -q "tir4b exit" $L && { echo "ended: $(tail -n 1 $L)"; exit 0; }
  cur=$(grep " done" $L | tail -n 1); n=$(grep -c "KV pool is full" $L)
  if [ "$cur" != "$last" ]; then last=$cur; nfull=$n; tfull=""; fi
  [ -z "$tfull" ] && [ "$n" -gt "$nfull" ] && tfull=$(date +%s)
  if [ -n "$tfull" ] && [ $(( $(date +%s) - tfull )) -gt $STALL ]; then
    cp $I $D/inflight-at-stop.jsonl 2>/dev/null
    p=$(ps -ef | grep "$PROC" | grep "$(basename $D)" | grep -v grep | awk '{print $2}' | head -n 1)
    if [ -n "$p" ]; then
      if [ -e /proc/$p/winpid ]; then   # Git Bash on the PC: the Windows process
        if [ -n "$STALL_KILL_DRY" ]; then echo "would stop winpid $(cat /proc/$p/winpid)"; else taskkill //PID $(cat /proc/$p/winpid) //F; fi
      else                              # Linux (LANTA): no winpid, the pid itself
        if [ -n "$STALL_KILL_DRY" ]; then echo "would stop pid $p"; else kill -9 $p; fi
      fi
    fi
    echo "LIVELOCK stop $D ($ARM): KV pool full since $(date -d @$tfull +%T), no answer finished for $STALL s; last: $last"; exit 0
  fi
  sleep $POLL
done
