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

## The LANTA skip list (job 6809918, unit suite at 6ac7ac7: 100 skipped, by reason)

Counted by the coordinator from the job's log (reasons as unittest printed them, grouped; a reason cut in the log is kept as cut).

| tests | reason |
|---|---|
| 12 | `no isolation box here: none backend: needs STRATA_SANDBOX_THROWAWAY=1: there is no wall behind this backend` |
| 11 | `IGC_SANDBOX_EXE names no binary` |
| 9 | `set MIP_SHIM_HARNESS to the built shim harness (third_party/llama.cpp/shim-harness.cpp)` |
| 7 | `typed CUDA executor not selected` |
| 6 | `native content binder not selected` |
| 6 | `IGC native head probe not selected` |
| 5 | `set the diagnostic engine executable` |
| 5 | `native CPU binary/artifact integration not selected` |
| 4 | `live: set MIP_SHIM_TEST=1 (patched server, GGUF, RTX 5060 Ti)` |
| 3 | `Windows APIs` |
| 3 | `MIP_TOK names no tokenizer folder, or no stored PY4 (a) records` |
| 2 | `Windows error state` |
| 2 | `Windows batch environment` |
| 2 | `the pid lookup reads /proc/<pid>/winpid (MSYS / Git Bash)` |
| 2 | `the HF tokenizer is not on disk` |
| 2 | `sympy and lark are not installed` |
| 2 | `requires a built CUDA probe and GPU` |
| 2 | `no frozen tree at C:/Users/xenod/mip-work/run-62a2258` |
| 2 | `native embedding control not selected` |
| 1 | `Windows junction test` |
| 1 | `the Qwen3.5-4B tokenizer config is not on this machine` |
| 1 | `real tokenizer path not supplied` |
| 1 | `prefix-only native CLI not selected` |
| 1 | `not on this machine: ['D:/Github/mip-research/build-cuda/mipmath.dll', 'D:/Github/mip-research/.env']` |
| 1 | `not on this machine: ['C:/AI/llama.cpp-mip2/build-w4a8-mip/bin/llama-server.exe', 'D:/Github/mip-research/build-cuda/mi (cut in the log)` |
| 1 | `needs the CUDAMathBackend DLL and a GPU (MIP_CUDA_TEST=1)` |
| 1 | `native exact broadcast not selected` |
| 1 | `MIP_TOK, the stored PY4 (a) records or the frozen tree is missing` |
| 1 | `MIP_PB40_LONG=1 runs the long real-vocabulary oracle (minutes)` |
| 1 | `IGC_QWEN_TOKENIZER (a Qwen tokenizer folder) not set` |
| 1 | `first pass F not on this machine, or MIP_SE1_PARITY unset` |
| 1 | `firmware data path not supplied` |

**Changed after this job (2026-12-16, not yet run on LANTA):** `tools.test_pc_launchers.FirstPassLauncher` now skips off Windows (`os.name != 'nt'`: it takes the PC's engine lock with the Windows pid, `/proc/<pid>/winpid`; PB-46 (c)). Its 19 LANTA failures come from 16 test methods (four of them have `subTest` arms), so the next LANTA suite at that commit is expected to show those 19 failures gone and 116 skipped (100 + 16): a prediction until the job runs. `Gate1LlamaDir` in the same file is not skipped.

**`sympy and lark are not installed` (2 tests, `tools.test_igc_livebench`):** `lark` is not installed on the PC either (checked 2026-12-16 on the three interpreters `py -0p` lists: Python 3.11.9, 3.12 Store, uv 3.12.13: `ModuleNotFoundError`), so the same two tests skip on the PC too. `scripts/lanta/requirements-lanta.txt` pins the PC's versions, and there is no PC version of `lark` to pin, so it is not added: adding it on LANTA alone would make the two suites differ. Open: the master's call (install `lark` on both at one version, or leave both skipping).
