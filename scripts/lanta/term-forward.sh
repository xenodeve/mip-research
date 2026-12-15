# Sourced by a LANTA batch script (smoke-fork.sbatch): lanta_forward_term CMD... runs CMD in the background and waits for it in the
# batch shell, with a trap that forwards SIGTERM / SIGINT to it and goes on waiting until CMD has ended, then returns CMD's status.
# Why (the TIMEOUT rehearsal, job 6810052, 2026-12-16): a batch shell that runs the runner in the foreground with no trap ends at once on
# SIGTERM (bash's default for a signal it does not trap, the foreground wait included); the batch step then ends and slurmstepd kills
# every process left in the job, so the runner's own trap never wrote TERM, DEAD or dead.json. Here the batch shell survives the signal
# (a trap, and `wait`, which a trapped signal interrupts at once) and lives until the runner has judged its attempt: for SIGTERM to
# every process at the time limit (SIGKILL KillWait = 30 s later, the lanta skill, read live) and for the lead signal to the batch
# shell alone (#SBATCH --signal=B:TERM@<s>), which reaches the runner only through this forward.
lanta_forward_term() {
  "$@" &
  _LFT_PID=$!
  trap 'kill -TERM $_LFT_PID 2>/dev/null' TERM
  trap 'kill -INT $_LFT_PID 2>/dev/null' INT
  wait $_LFT_PID; _LFT_RC=$?
  while kill -0 $_LFT_PID 2>/dev/null; do wait $_LFT_PID; _LFT_RC=$?; done   # a trapped signal ended the wait, not the command
  trap - TERM INT
  return $_LFT_RC
}
