# fresh-1211 fork stage, pair py4fal, on LANTA (2026-12-16)

Read rules: `results/modules-1205/py4f-fresh-read-rules.json`, addenda A5-A8 (A8: tree `8e0d7d1`, runner `2a75db7`, 8 h wall,
right->wrong stops only with a ban step). Label: 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut),
MathBackend Fraction. `gpu-limited`, billing 0 (AllocTRES carries no billing term; SHr 108.00 before and after).

| job | bank | elapsed | pass-check | judge (`dead.json`) |
|---|---|---|---|---|
| 6814104 | bank-right (20 forks, 40 answers an arm) | 0:09:44 | PASS | not dead, nothing in flight at a KV line |
| 6814113 | bank-room-c00 (23 forks, 46) | 0:30:45 | PASS | not dead |
| 6814117 | bank-room-c01 (23, 46) | 1:43:49 | FAIL: 12 KV error lines | not dead; 8 `kv retry` lines, the only key in flight and the pool filler `py4fal:py4fgen-337#3` (slot at 177,745 tokens): sticky, finish `length` |
| 6814118 | bank-room-c02 (23, 46) | 1:45:49 | FAIL: 12 KV error lines | not dead; 8 `kv retry` lines, the only key in flight and the pool filler `py4fal:py4fgen-320#1` (slot at 208,821 tokens): sticky, finish `length` |

**Status of c01 and c02, from the committed rules only:** each shard's pool was filled by one runaway answer of the ban arm, alone in
flight at every KV line; no other key was hit, so no rerun is owed (`attempts.ban.attempts[0].hit` is empty, `sticky` names the runaway).
Under A7's sticky-runaway rule (A8 amends it only for answers cut by the wall, which these were not) the runaway stays a wrong `length`
answer, in the pairs. Both shards hold 46 records an arm. pass-check's KV condition is the smoke's health check (`scripts/lanta/pass-check.sh:70`);
the judge is the measurement's rule; its FAIL is recorded here beside the judge's verdict.

**Exposure:** a log tail of job 6814117 printed the arm's `REPORT` line for c01 (right count of the ban arm over its 46 answers, rule)
before the status above was settled; the status was then settled from the rule text and the judge's fields only. Log tails no longer
print `REPORT` lines.
