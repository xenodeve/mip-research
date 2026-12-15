# LANTA gates before pushing main, 2026-12-15

All jobs on free partitions (billing 0, 0.00 SHr). Label: `· LANTA` (Linux, compute-limited).

| job | what | result |
|---|---|---|
| 6809504 | unit suite at 74b0594 | 2741 tests, 21 FAIL (19 PC-only launcher, 2 EndToEnd), 100 skipped |
| 6809628 | unit suite at 493fb02 | 2744 tests, the same 21 FAIL |
| 6809869 | e2e probe at ef0c3f7 | both EndToEnd fail; cause found: PB-47 (phase left at 'answer' after a cut removed `</think>`) |
| 6809904 | e2e probe at 9e61059 (fix) | nagle (about 40 ms lag) and nodelay: 2 ran, 0 failures each |
| 6809918 | unit suite at 6ac7ac7 | 2748 tests, 19 FAIL, all `tools.test_pc_launchers` (PC-only: `/proc/winpid`, `engine_lock.py`), 100 skipped |
| 6809919 | ban replay of the LANTA smoke2b arms, frozen tree vs 6ac7ac7 | DIFFERENT 0 on every arm (the fix changes no ban); RECORD_DIFFERS 21 (py4fal room) and 82 (py4fta room), 0 elsewhere: replay vs record at the same position, present in both trees, open (not the fix) |

PC suite at d51e218 (heavy ticket, ran beside DKV b77b after the queue lock was removed): OK, skipped 71. A record, not the gate.

Not named yet: the skip lists (LANTA 100, PC 69-71). Open: what RECORD_DIFFERS counts in the room banks (record bans 236 / replayed 80 for py4fal, 196 / 193 for py4fta).

Update: RECORD_DIFFERS was the gate's own position matching (bans on text a later answer rewind / close cut away were compared with the text written after the cut). Fixed in 585aa72 (`scripts/pc/ban_record.kept_bans`, `tools/test_ban_record.py`). Job 6809983 at 585aa72: every arm rc 0, DIFFERENT 0, RECORD_DIFFERS 0; py4fal room 242 bans = 183 stale + 59 kept, 59 replayed; py4fta room 204 = 93 stale + 111 kept, 111 replayed.
