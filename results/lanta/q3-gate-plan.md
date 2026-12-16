# Q3 on LANTA: the code module sets in a walled box (plan, 2026-12-16)

The integration gate (`scripts/lanta/integration-gate.sbatch` around the tree's own `scripts/pc/integration_gate.py`) runs its
code module sets (`code-*`, `block-parse` and `modules-all-code` are 17 of the 33 module sets in `q3-stamp-5317b1b.json`; which of
them start a box was not counted) through PY1's
runner (`scripts/pc/py1_oracle.Runner`), which starts `serve/sandbox/isolation.Isolation` and runs `python -I -B py1_runner.py` in
the box. The no-wall backend is not allowed on LANTA, so this plan builds a walled one. CPU only. The plan was written before any
run (the code tested on the PC with hermetic tests, the LANTA steps for the master agent to run); what the LANTA runs showed is in
"Status" below.

## Status (2026-12-16, read from `rehearsal-2026-12-16/README.md`; the Q3 gate has no model output, LANTA CPU side)

- **The box smoke failed with EAGAIN** (job 6811990, tree c506a76): bwrap's `Creating new namespace failed: Resource temporarily
  unavailable`, the process cap on bwrap itself (open decision 3 below).
- **It was fixed** by setting the `RLIMIT_NPROC` 32 cap inside the box instead of on bwrap (`NPROC_LAUNCHER`; in tree `bb7e4c9`), and
  **the smoke then passed** (job 6812054).
- **The full Q3 gate passed on LANTA for `bb7e4c9`:** job 6812084, 81 flag sets, walled box (bubblewrap 0.13.1, box python 3.11.9),
  stamp `results/modules-1201/q3-stamp-bb7e4c9.json`. Open decision 1 (a new frozen tree) is met by `bb7e4c9`; on open
  decision 2 (the sha256), the gate ran with bubblewrap 0.13.1 and no independent second check is recorded.
- **The unit suite at `bb7e4c9` failed once** (job 6812083), only in the `build-bwrap.sh` hex-range locale test (a frontend build
  script, not the box). `8e0d7d1` fixes it; the suite there is rc 0 (job 6812169), and `git diff --stat bb7e4c9 8e0d7d1` is that one file.
- **Still owed:** a live probe that the 32-process cap holds inside the box (a fork loop that stops near 32 while the gate's other
  tasks do not count). The gate passing shows the box starts and runs the code sets; it does not show the cap.
- **Scope:** the fork rounds (the fork stage's py4fal and py4fta arms) read box values from the bank and never start the box, so
  this gate is for the code module sets and any live code check, not for the fork stage's runs.

## What LANTA has (probe job 6811796, `rehearsal-2026-12-16/ban-carry-replay-6811796-probe.txt`; compute node x1001c0s0b0n0)

- `unshare -U true` returns rc 0, and `user.max_user_namespaces` is 1,026,290, so a bwrap that is not setuid can build the wall.
- No `bwrap` is installed.
- `/usr/bin/python3` is 3.6.15.
- The conda env `$MIP/env` is CPython 3.11.9 (`scripts/lanta/setup.sh` step `env`: `python=3.11.9`).
- From the login survey (`login-survey-2026-12-15.md`):
  - SLES 15-SP7 with kernel 6.4.0 and system gcc 7.5.0; the `gcc-native/13.2` module loads after `module purge`.
  - Miniforge3 is a module.
  - The frontend reaches github.com, and it forbids a download or transfer over 5 minutes. The bwrap tarball is under 1 MB; the
    two conda creates are the size of `setup.sh env`.
  - Whether libcap headers or meson exist on the frontend was not read, so the script takes both from conda-forge.

## Which Python the PC's box runs, and whether the version matters

**The PC's box runs CPython 3.11.9.** `_AppContainerBox._resolve` maps `python` to the runtime's own `python.exe`.
`build_runtime` copies that runtime from `sys.base_prefix` of the Python that starts the box (`python.exe`, `python311.dll`, `Lib`,
`DLLs`; `compileall` runs over `building / "Lib"` with `sys.executable`). It is keyed by `sys.version` (`_runtime_key`) and writes
`sys.version` into its `manifest.json`. So the box's Python is the host's Python, and the PC's is 3.11.9 (`python -V` on the PC,
2026-12-16: `Python 3.11.9`, base prefix `...\Programs\Python\Python311`). The stamps do not record it: `q3-stamp-5317b1b.json` has
no python field (its fields: commit, flags_hash, flags, time, skipped, dirty, seconds, gate, notes, modules, flag_sets), so this rests
on the code. PY1's runner records it per row (`res = dict(python=sys.version.split()[0])` in `RUNNER`), and `py1_oracle.summarize`
lists the versions seen.

Its date matches the 5317b1b stamp's: `scripts/lanta/requirements-lanta.txt` reads "pip list on the developer's PC,
2026-12-15, Python 3.11.9", the day `q3-stamp-5317b1b.json` was made (`time` 2026-12-15T07:13:19+0700).

**On Linux the box runs the system's python.** Before this change, `_PosixBox`'s PATH is `/usr/local/bin:/usr/bin:/bin` and `bwrap_argv`
binds `/usr` read-only, so `python` in the box is LANTA's 3.6.15 (or nothing, where only `python3` exists).

**Does another minor version change what the code sets check?**

- **The gate's own fixtures: probably not.** The code sets' program is `s[n:] + s[:n]` (`gate_modules.py` CODE_THINK; CRUXEval-O's
  prompt, test_code_check's program). `RUNNER` uses nothing past 3.6: no f-string `=`, no walrus, no positional-only parameters,
  and no dict order it relies on. So under 3.6 the fixture would very likely give the same box value and the same pass. This was
  read from the code and not run.
- **The checks themselves: yes, so 3.6 is disqualifying.**
  - (a) **Syntax.** The host checks a program's syntax with the gate's 3.11 (`refusals`: `ast`, `symtable`) and the box then
    compiles it. A program with 3.8+ syntax (walrus, `f"{x=}"`, positional-only parameters, `match`) passes the host check and
    raises `SyntaxError` in a 3.6 box. The row turns from a value into `raised`, and code_check gives no box value where the PC
    gives one.
  - (b) **Library.** Builtins and methods added after 3.6 (`str.removeprefix` 3.9, `math.prod`/`math.isqrt` 3.8, `dict |` 3.9,
    `int.bit_count` 3.10) raise `AttributeError` or `TypeError`, with the same effect.
  - (c) **Steps.** `py1_oracle`'s `steps` counts `line` trace events, and line events changed between 3.6 and 3.11 (new line tables
    in 3.10, the new compiler in 3.11). So the difficulty measure is not comparable even when the value agrees.
  - (d) **Dict order.** 3.6 keeps insertion order only as a CPython implementation detail; the language guarantee starts in 3.7.
    The values agree on CPython; the guarantee does not.
  - The gate certifies a tree as the live runs use it, and a live code check on LANTA would run model-written CRUXEval programs.
    So the box's interpreter must be the PC's version: **3.11.9 exactly**. The probe checks the patch level too: the conda-forge
    3.11.9 is another build of the same release, which is the closest LANTA can get.

## Design

1. **bwrap by its absolute path** (`serve/sandbox/isolation.py`, `bwrap_argv`). `_PosixBox` spawns with `env=self._environment()`, and
   Popen searches *that* PATH (`/usr/local/bin:/usr/bin:/bin`) for a bare name. Before this change, a user-built bwrap that was first
   on the job's PATH passed `BubblewrapBackend.available()` (`shutil.which` on the job's PATH), but its spawn failed with
   file-not-found. Prepending to PATH alone does not work. Now `bwrap_argv` puts `shutil.which("bwrap")`'s absolute path as argv[0],
   and it raises `IsolationError` when there is none.
2. **The box's interpreter: `MIP_BOX_PYTHON`** (Linux, both POSIX backends).
   - `box_python()` reads it when the box starts. A value that is not an absolute path to an executable file raises: the box never
     falls back to the system python.
   - `resolve_argv` maps `python` and `python3` to it, as the AppContainer box maps them to its own copy.
   - `box_python_binds` gives the folder above its `bin/`, plus that of the file it links to when the link goes elsewhere (a venv's
     base). `bwrap_argv` ro-binds these; prefixes under `/usr` are already bound.
   - The box's PATH starts with its `bin/`, so a program that spawns `python` gets the same interpreter.
   - Unset, nothing changes.
3. **The interpreter itself: `$MIP/opt/boxpy`** (`setup.sh boxpy`). This is a conda-forge `python=3.11.9` prefix with the packages of
   `RUNTIME_PACKAGES` at the PC's versions (pip list on the PC, 2026-12-16: sympy 1.14.0, mpmath 1.3.0, numpy 2.4.6, networkx 3.6.1,
   pytest 9.1.1, pluggy 1.6.0, iniconfig 2.3.0, packaging 26.2, colorama 0.4.6, Pygments 2.20.0). Why a prefix of its own:
   - the box sees the whole bound prefix;
   - `$MIP/env` carries transformers, requests, torch and the reader's libraries, which the PC's box does not have;
   - a dedicated prefix keeps what the box can import as close to the PC's runtime as Linux allows.

   Other sources were weighed:
   - **`$MIP/env`:** the same 3.11.9, but a wider box.
   - **A LANTA module:** a 3.11.9 is not known to exist, and it would bind a shared tree outside `$MIP`.
   - **python-build-standalone:** would work. It is one more download to pin, and gives no gain over conda-forge, which
     `setup.sh` already uses.
4. **The wall stays meaningful.** The box's prefixes are `--ro-bind`. Only the box's own `work/` and `tmp/` are read-write: no folder
   under `/project` is writable from the box. `--unshare-all` takes the network away, as do the user, pid, ipc, uts and cgroup
   namespaces. `--cap-drop ALL`, `--die-with-parent`, `--new-session` and the rlimits stay, except that the process cap
   (`RLIMIT_NPROC` 32) is now set inside the box by `NPROC_LAUNCHER`, not on bwrap (open decision 3, job 6811990).
5. **The bwrap build: `scripts/lanta/build-bwrap.sh SHA256`** (frontend, idempotent).
   - bubblewrap 0.13.1, pinned by URL: `https://github.com/containers/bubblewrap/releases/download/v0.13.1/bubblewrap-0.13.1.tar.xz`.
   - **The sha256 is an argument, never in the file.** The script refuses without one and refuses a download that does not match.
   - meson, ninja, pkg-config and libcap come from conda-forge in `$MIP/opt/bwrap-build-env`: SLES-era system, no meson, libcap
     headers unknown. Their versions are recorded in `BUILD-INFO`, not pinned.
   - Compiled with the gcc-native module, without selinux, man pages, tests or completions.
   - `libcap.so.2` is copied into `$PREFIX/lib` with RUNPATH `$ORIGIN/../lib`, because the box spawns bwrap with no
     `LD_LIBRARY_PATH`. `env -i ldd` checks it.
   - The wall is tried once on the frontend, and that result is only reported: the compute nodes are what counts.
6. **The gate job.**
   - `integration-gate.sbatch` puts `$MIP/opt/bwrap/bin` first on PATH (when built) and exports `MIP_BOX_PYTHON` (default
     `$MIP/opt/boxpy/bin/python`; it fails at once when that is missing).
   - It probes with `--want-python 3.11.9`: a box whose python prints another version is `unavailable`, and the job stops before
     the gate.
   - The stamp's `lanta` field gains `box_bwrap` (path and `--version`) and `box_python` (`MIP_BOX_PYTHON`). `box_backend` still
     holds the version that ran.

## The sha256 (to confirm before the build)

`0e85c8702248b8dd64144f594147553650cdd0e4c951690345faace79c217c4d`, for `bubblewrap-0.13.1.tar.xz`. How it was obtained
(2026-12-16, on the PC):

- `gh api repos/containers/bubblewrap/releases` lists this asset with `digest: sha256:0e85c870...`. GitHub computes that digest
  on upload.
- The tarball was downloaded and `sha256sum` gave the same value.
- For 0.12.0, the maintainers publish a `.sha256sum` file, and it agreed with the file downloaded here (`9760d007...`). The 0.13.x
  releases publish no such file, so the 0.13.1 value rests on GitHub's digest and one download.

If an independent check is wanted, pin 0.12.0 instead (`VER=0.12.0`, its sha from the maintainers' file).

## LANTA commands, in order (the master agent runs them)

The frontend, at a runner commit that holds this change:

1. `bash $REPO/scripts/lanta/setup.sh runner <commit>`
2. `bash $REPO/scripts/lanta/build-bwrap.sh 0e85c8702248b8dd64144f594147553650cdd0e4c951690345faace79c217c4d` (download)
3. `bash $REPO/scripts/lanta/setup.sh boxpy` (download)
4. `bash $REPO/scripts/lanta/setup.sh tree <SHA>`, then `setup.sh llama-pin`. `<SHA>` is a tree that holds this change (see open
   decision 1).
5. The smoke: `GATE_TREE_SHA=<SHA> GATE_ONLY=code-check-ban-read-antiloop LANTA_LEDGER=/project/pc701123-mipdkv/ledger.tsv
   free-sbatch mip 'Q3 gate smoke <7>' $REPO/scripts/lanta/integration-gate.sbatch`. Its `setup-<job>.txt` must show
   `box backend: bubblewrap, python 3.11.9`; its gate log, the set passed.
6. The full job, the same command without `GATE_ONLY`. The stamp's `lanta.box_backend` must be `bubblewrap, python 3.11.9`, and
   `lanta.box_bwrap` must name `bubblewrap 0.13.1`.

## Open decisions

1. **Frozen trees cannot be walled on LANTA.** The probe and the gate import the tree's own `isolation.py`. A tree before this commit
   (`run-5317b1b`, `run-02fd0be` and every other existing frozen tree) has neither the absolute bwrap path nor `MIP_BOX_PYTHON`:
   - with the built bwrap on PATH, its box fails to spawn (file-not-found);
   - without it, there is no bwrap.

   So a walled LANTA stamp needs a new frozen tree that contains this change. Patching a tree is not an option: the stamp names the
   tree's commit. For an older tree the choices are:
   - the PC's stamp stands;
   - or the none backend (`GATE_BOX_THROWAWAY=1`), which the developer has ruled out here.
2. **The sha256 above, or pin 0.12.0** (see above).
3. **RLIMIT_NPROC: seen live and fixed (2026-12-16).** The Q3 gate box smoke, job 6811990 (tree c506a76, compute-limited), passed its
   probe (bubblewrap 0.13.1, python 3.11.9, the user's tasks on the node 4), then failed in set `code-check-ban-read-antiloop`:
   `IsolationError: bwrap did not start: b'bwrap: Creating new namespace failed: Resource temporarily unavailable\n'`.
   - **Cause, now read in the source** (Linux v6.4 upstream, `kernel/fork.c`, `kernel/cred.c`, `kernel/ucount.c`,
     `kernel/user_namespace.c`; SLES's 6.4.0 build may carry backports, not checked). `_PosixBox._limits` set `RLIMIT_NPROC` 32 on
     bwrap itself. In `copy_process`, `copy_creds` runs first: with `CLONE_NEWUSER` it calls `create_user_ns`, which sets the new
     namespace's parent-level NPROC max to the creator's rlimit (`set_userns_rlimit_max(ns, UCOUNT_RLIMIT_NPROC,
     enforced_nproc_rlimit())`), and `set_cred_ucounts` keys the child's count on (new namespace, uid). Then
     `is_rlimit_overlimit(task_ucounts(p), UCOUNT_RLIMIT_NPROC, rlimit(RLIMIT_NPROC))` walks up the chain: the child's own level
     against the forking task's rlimit, then the user's count in the initial namespace against that parent-level max, 32. Every
     task of the user, threads included, counts there (`inc_rlimit_ucounts` charges every level). The earlier note here ("the first
     clone happens before the namespace exists") had the mechanism wrong; the conclusion (the user's tasks are counted) held.
     "Past 32" is inferred: the probe saw 4, and the gate's own processes and threads come after it.
   - **Fix** (`serve/sandbox/isolation.py`, tests `tools/test_box_python.py` `ProcessCap`). bwrap is spawned with no process cap
     (`RLIMIT_AS`, `CPU`, `CORE` and `FSIZE` stay on it). The bwrap command line ends in `-- <box python> -I -S -c NPROC_LAUNCHER 32
     <target...>`: the launcher, the box's first process, sets `RLIMIT_NPROC` to 32 (soft = hard, never above the hard limit) and
     execs the target by a PATH search, as bwrap's execvp did (exit 127 when it cannot). The box python is `MIP_BOX_PYTHON`, else the
     system's `python3`; the launcher's syntax is Python 3.6's. Inside the namespace the check's first level is the box namespace's
     own count against 32, and the box namespace's parent-level max is the job's own limit, so only the box's tasks count: bwrap's
     pid 1 among them, so a program has about 30. A nested user namespace inside the box is still charged to the box's level. The
     none backend keeps the cap on the spawned program as before; Windows is unchanged.
   - **Checked live (2026-12-16):** the smoke on the tree that holds this change passed (job 6812054) and the full gate passed
     (job 6812084, `bb7e4c9`). **Still to check live:** a fork loop inside the box that stops near 32 while the gate's other
     tasks do not count.
   - **The signature, for next time:** a box run that ends at once with bwrap's `Resource temporarily unavailable` on
     `Creating new namespace` is an NPROC cap on bwrap, not a broken build.
   - **The smoke's `setup-<job>.txt` records** the kernel and the user's task count on the node, threads included.
4. **The boxpy build is conda-forge's 3.11.9, not python.org's.** It is the same release, built another way. The probe checks the
   version string only.
