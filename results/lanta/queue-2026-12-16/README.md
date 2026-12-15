# LANTA queue priority, read 2026-12-16 06:10 (LANTA clock)

Read with `squeue`, `sprio`, `sshare` and `scontrol show config`. One account (the project's), free partitions only.

- Our account: RawUsage 0, EffectvUsage 0.000000, FairShare 1.000000 (100,000 priority points; weight FairShare 100,000, Age 100,000 but a few thousand in practice).
  This was after about two days of jobs on gpu-limited and compute-limited only.
  Inferred cause: usage is charged by billing TRES (`PriorityFlags=MAX_TRES`), and free partitions bill 0. Not stated by ThaiSC.
  Re-check: if RawUsage rises while only free partitions are used, the inference is wrong.
- gpu-limited pending: 488 (Priority 261, Dependency 221, MaxGRESPerAccount 3). FairShare factor of pending jobs: median 9,241, min 901, max 100,000; 3 of 297 at full.
- compute-limited pending: 469 (Priority 234, MaxJobsPerAccount 205, Dependency 29). QoS `limitedqueue`: 5 running jobs per account (shared with DKV).
- `PriorityDecayHalfLife` 7 days, `PriorityCalcPeriod` 5 min.
- Paid partitions (SHr) do add usage, lowering the shared account's FairShare for MIP and DKV both.

Submit-to-start of this account's jobs, 2026-12-15 14:55 to 2026-12-16 05:49 (25 jobs, `sacct -X`; includes DKV's):
most 4-30 s; longest 34 min (6809226, gpu-limited, 18:34), 7.0 min (6808282) and 5.6 min (6808018), compute-limited.
The latest, 6810671 (compute-limited, suite at af97c91): 15 s.
