---
name: lanta
description: Use before ANY work on the LANTA supercomputer (ThaiSC / NSTDA, Thailand) — logging in, running a command on the login node, copying files, building, downloading models, submitting or cancelling a Slurm job, or planning SU (SHr) spending. Holds what is known about LANTA, read on the live system: a login method that works from Windows / Git Bash (password file + OTP typed by a human + one persistent shell) and the mistakes already met, the hardware, every partition with its limits and billing, how SHr is computed (from sbalance's source) with worked examples, the price in baht, the free partitions and how to verify they are free before every submit, queue waits, storage, modules, an A100 (sm_80) build recipe, a job template, a job ledger, default rules for approvals, and the open unknowns. Machine-specific details (username, local paths, helper scripts) are read from ~/.lanta/LOCAL.md, never from this file. Triggers: "LANTA", "ThaiSC", "NSTDA supercomputer", "sbatch", "SHr/SU", "run on the A100 nodes", "supercomputer".
---

# Using LANTA (ThaiSC / NSTDA)

A stand-alone skill for any project or developer with a LANTA account. Read all of it before the first LANTA command of a
session. It holds machine facts and generic defaults; it holds nothing about one person or one machine.

**Placeholders used throughout:** `<user>` = your LANTA username; `<project>` = your Slurm account (e.g. `lt200199`,
`pc7xxxxx`); `<project-dir>` = your project directory name (`<project>-<shortname>`, as `myquota` shows it); `<repo>` = the
sub-folder of one code repository inside a shared project directory.

**Sources.** **(read)** = read on LANTA on 2026-12-15 (login node and first jobs; read-only commands and free jobs only).
**(secondary)** = from a web source or relayed, not read on the machine. **(unknown)** = not measured; say so, never guess.
The condensed official guide, with a live check of each statement: [`reference-official-guide.md`](reference-official-guide.md).
Where the guide and the live system disagree, the live system wins, and this file already carries the correction.

## Local setup on this machine

Before connecting, read `~/.lanta/LOCAL.md` (on Windows `%USERPROFILE%\.lanta\LOCAL.md`) if it exists. It holds what is
specific to this machine and person: the LANTA username, the ssh config entry, where the password file is, the names and
commands of the local helper scripts (connect / run / status / close, the askpass script, upload scripts), the project's
paths on LANTA. **Never copy its contents into a repository, an issue, a commit or a log**; refer to it by name. If it does
not exist, ask the user for the username and set up the method of section 1 under `~/.lanta/`, then write `LOCAL.md` there.

## Where LANTA sits in the work

LANTA queues, so it is **never the fast loop**. Development, smoke runs, pilots and anything run, read and changed within hours
belong on a local machine (or a cloud GPU with no queue). A piece of work goes to LANTA once it is stable: benchmarks, full-suite
runs, confirmation rounds, anything that needs an A100. Free partitions first (section 3), paid SHr for final results. Before a
LANTA result is compared with a result from another machine, check the environment: the same build's greedy tokens on the
A100 against the other machine's, on the same prompts; not identical = another environment, reported apart, never pooled.
Your project's `AGENTS.md` (section "LANTA") may define its own cycle and gates; follow it.

## 0. Rules

**Hard rules, for every user and every project (no project rule overrides them):**

1. **Never open, print, copy, send or commit the password file.** Only the askpass script reads it (section 1). Check that it
   was filled without reading the value (e.g. `grep -c PUT_PASSWORD_HERE <file>` → 0). Nothing from it ever goes to LANTA,
   to a log, or to another service.
2. **Never get around the OTP.** No passwordless key, no agent-forwarding trick, no stored or computed OTP, no automation of
   the authenticator. The OTP is always typed by the human who owns the account. (A permission classifier blocked a
   passwordless key on 2026-12-15 as undermining oversight; do not retry it in another form.)

**Default rules (your project's `AGENTS.md`, section "LANTA", may set its own approver and rules; follow it where it does):**

3. **Free partitions need no approval; SHr needs the approver's OK for each job.** A job on a free partition (`gpu-limited`,
   `compute-limited`, `memory-limited`: billing weights 0 on 2026-12-15) may be submitted without waiting, **but only through
   a guard that re-checks the billing weights live before every submit** (they can change; section 3, "The free-sbatch
   guard"), never a bare `sbatch`. A job on `gpu`, `gpu-devel`, `compute`, `compute-devel`, `memory` or the `-long`
   partitions costs SHr and needs the project's approver (by default the person who owns the allocation) to say yes for that
   job, with the expected SHr. Read-only commands (`sinfo`, `squeue`, `sbalance`, `sacct`, `scontrol show`, `module avail`,
   `ls`, `sbatch --test-only`) need nothing.
   **The billing check on a free job:** a pending job shows no `billing` (only `ReqTRES`); the moment it starts,
   `scontrol show job <id> | grep -o 'billing=[0-9]*'` on `AllocTRES` must show `billing=0` (or no billing term), otherwise
   `scancel` at once; after it ends, `sbalance` unchanged confirms 0. (`sbill -j <id>` reports resources granted — core-,
   card-, RAM-hours — not SHr; read it for the record.)
4. **Every job writes one ledger line** (section 7) before it is submitted and completes it after, with the SHr read from
   `sacct`/`sbalance`. A job left running, or an idle `salloc`/`sinteract`, is the worst waste: always set `-t`, `scancel`
   the moment the question is answered.
5. **Secrets of the local machine stay local.** API keys, tokens and `.env` files are never copied to LANTA; anything that
   needs them (e.g. an LLM-judge scorer) runs locally on results copied back. The nodes have no internet anyway.
6. **In a shared project directory, each repo writes only under its own sub-folder** (plus any shared `models/` and the
   ledger) and never deletes another repo's or member's files.

## 1. Logging in (works from Windows / Git Bash; also fine on Linux and macOS)

LANTA asks for the password, then a 6-digit "Verification code" from Google Authenticator, on every new ssh/scp/sftp login,
including the transfer node. The method below keeps **one** login open for a whole session, so the human types one OTP.

**What to set up (under `~/.lanta/`, outside any repository; record the actual names in `~/.lanta/LOCAL.md`):**

- `~/.ssh/config`:
  ```
  Host lanta lanta.nstda.or.th
      HostName lanta.nstda.or.th
      User <user>
      ServerAliveInterval 60
  ```
  List both names: a `Host lanta` block does not apply when the full name is typed. **No ControlMaster lines** (see mistakes).
- **A password file** outside every repository (e.g. one line `LANTA_PASS='...'`), filled by the account owner, readable only
  by them. Hard rule 1 applies.
- **An `SSH_ASKPASS` script** (set `SSH_ASKPASS=<script>` and `SSH_ASKPASS_REQUIRE=force`; no `DISPLAY` needed with `force`;
  ssh options `-T -o BatchMode=no -o PreferredAuthentications=keyboard-interactive,password`). Logic:
  - prompt contains `otp`, `code`, `token`, `verification` or `2fa` (case-insensitive) → wait up to 180 s for a file
    `~/.lanta/otp`, print its content, delete it;
  - prompt contains `pass` → source the password file and print the password;
  - any other prompt → append the prompt text (never an answer) to `~/.lanta/prompts.log` and print an empty line.
- **A helper script with four commands** (as used and working on 2026-12-15):
  - `connect`: delete any stale `~/.lanta/otp`; start, **in the background**, one persistent remote shell:
    `ssh -T ... lanta 'bash -s' < <(tail -f cmds) > out.log 2>&1` (after emptying `cmds` and `out.log`), with the askpass
    variables set, then append `LANTA_SSH_EXITED rc=$?` to `out.log` when ssh ends; write its pid file. Then the human writes the OTP into `~/.lanta/otp` within 3 minutes (in Claude Code: `! echo <OTP> > ~/.lanta/otp`).
  - `run '<commands>' [timeout_s]`: append the commands plus an end marker that prints the exit code
    (`echo LANTA_END_<ns> rc=$?` on its own line) to `~/.lanta/cmds`, then poll once a second until `out.log` holds that
    marker (or `LANTA_SSH_EXITED`), print `out.log` from the line count taken before the append, and exit 1 if the marker
    never came within the timeout. Shell state (cwd, loaded modules, env) persists between runs; still start each run
    with the `cd` and modules it needs.
  - `status`: `connected` / `not connected` from the pid file (a connection opened by hand has no pid file: try
    `run 'hostname' 15` too).
  - `close`: end the remote shell and the tail at the end of a session.
- After `connect`, confirm with `run 'hostname' 20`. A command that runs past the timeout keeps the one shell busy for every
  later run: **never run long work in the foreground** (use `sbatch`, or `nohup ... &` for a download, then poll).

**Mistakes already met (do not repeat):**
- **ControlMaster/ControlPersist does not work with Git Bash's OpenSSH (10.3) on Windows / MSYS**: the master starts, but every
  session request fails with `mux_client_request_session: read from master failed: Connection reset by peer` (no descriptor
  passing). Do not set it up; the one persistent `bash -s` shell replaces it.
- **`base64 -w0 <file>` needs `; echo` after it** (`base64 -w0 <file>; echo`): `-w0` prints no trailing newline, so the
  helper's end-marker line is glued to the data's last line (seen 2026-12-15).
- **`module load` inside a pipe runs in a subshell and has no effect** (`module load X | tail` loads nothing for the next
  line): load modules on their own line.
- **`gcc-native-mixed/<v>` cannot be loaded after `module purge`** (job 6808018 failed on it): use `gcc-native/<v>`.
- An example OTP (`123456`) was once written to the OTP file before ssh had started; a stale OTP file then answers the next
  login with a wrong code. Delete a stale `~/.lanta/otp` before `connect` (the helper should).
- On Windows, `ln -s` from Git Bash makes a copy, not a link; to link a skill folder use a junction made from PowerShell
  (`New-Item -ItemType Junction`).

**Moving files**
- `scp`/`rsync` over ssh is a new login (a new OTP). Small sources: `git clone` on the frontend (under 5 minutes). A source not
  on a public host: a `git bundle` on top of the upstream commit (`git fetch --depth 1 origin <sha>` on the frontend took
  10 s), sent through `run` as base64 (no new OTP). Small results back the same way (`cat`, `base64 -w0 ...; echo`).
- **Model weights and anything over 5 minutes: through the transfer node `transfer.lanta.nstda.or.th`** (frontend policy,
  section 6b). It is another login with its own OTP (same askpass method); its host keys equal `lanta.nstda.or.th`'s. One scp
  of a 3.5 GB GGUF ran at ~13 MB/s **(read)**. Large results back: one `rsync -rvz` (never `-a`), one OTP.
- The login nodes met: `x3002c0s9b0n0` (`login02`); there are several behind `lanta.nstda.or.th`. Clock UTC+7.

## 2. The machine

| What | Value |
|---|---|
| System | HPE Cray EX235n, AMD EPYC 7713 64C 2 GHz, NVIDIA A100 40GB, Slingshot-11; Rmax 8.15 PFlop/s, Rpeak 13.77 **(secondary: TOP500)**; 704 A100 **(secondary: NSTDA)** = 176 GPU nodes x 4, which matches `sinfo` (174 `gpu` + 2 `gpu-devel`) **(read)** |
| OS | SLES 15-SP7, kernel 6.4.0 **(read)** |
| GPU node | 4x A100, 64 CPUs, 514,400 MB RAM, `TmpDisk=0` (no node-local disk in Slurm: data comes from Lustre), no node features **(read)** |
| A100 | **NVIDIA A100-SXM4-40GB, 40,960 MiB, driver 580.65.06, CUDA 13.0** (`nvidia-smi` in job 6807771 on x1001c2s4b0n0, 2026-12-15) **(read)**. `nvidia-smi` lists all 4 cards of the node even when the job holds 1: use the card Slurm gives (`CUDA_VISIBLE_DEVICES`), never pick one by index |
| Compute node | 128 CPUs, 256,000 MB RAM, no GPU **(read)** |
| Memory node | 128 CPUs, 4,114,500 MB RAM **(read)** |
| `/dev/shm` | GPU node: **252 GB** tmpfs (job 6807771) **(read)**; login node 126 GB. A RAM copy of a model there is possible (counts against the job's memory) |
| Storage speed | Lustre `/project`, one stream, direct I/O 1 GiB: write 373 MB/s, read 731 MB/s (job 6807771) **(read)** |
| Internet on a GPU node | **none** (`curl` rc 7 in job 6807771) **(read)** |
| Node-local temp | `TmpDisk=0` in Slurm; `module load use-local-tmp/1.0` (inside a job only) sets `TMPDIR=/nvme_mount/tmp/$USER/$JOBID` on NVMe-over-TCP storage, falling back to `/tmp/...`; experimental, deleted at job end **(read: module file)**; **787 GB** (`/dev/nvme0n1` on `/nvme_mount`, job 6807771) **(read)**; speed **(unknown)** |
| Lustre | `/lustrefs`, 12 PB, 29 % used **(read)** |
| GPU driver / CUDA | 580.65.06 (CUDA 13.0) on the GPU node **(read)**; `cuda-compat/13.3` → CUDA 13.3; toolkits up to 13.0 |

### Partitions (read 2026-12-15)

| Partition | Nodes | Max time | Billing weights | Notes |
|---|---|---|---|---|
| `gpu` | 174 | 5 days | CPU 6, GPU 96, mem 0.75/GB | the paid GPU partition |
| `gpu-limited` | 143 (g-032…174) | 1 day | **CPU 0, GPU 0 (free)**; job 6807771 (1 A100, 13 s): `sbill` <0.01, `sbalance` unchanged before and after; it started ~1 min after submit (backfill) although `--test-only` had estimated ~2.5 h | max 4 nodes per job; `QoS=N/A` (no 5-job cap; that `limitedqueue` cap is on `compute-limited`/`memory-limited` only); the motd said free "until 2025-10-25", still free on 2026-12-15; not in the official guide |
| `gpu-devel` | 2 (g-175, 176) | 2 hours | same as `gpu` (paid) | small, often the longest wait |
| `compute` | 155 | 5 days | CPU 1 | 1 SHr per compute node-hour; the default partition |
| `compute-limited` | 155 | 1 day | **CPU 0 (free)** | 5 concurrent jobs per account (QoS `limitedqueue`) |
| `compute-devel` | 5 (c-156…160) | 2 hours | CPU 1 | MaxNodes unlimited (the guide's "2 nodes" is outdated) |
| `compute-long` | 2 | 10 days | CPU 1 | QoS `longqueue`: 1 node per job, 1 job per account |
| `memory` / `-limited` / `-long` | 10 / 2 / 2 | 5 d / 2 d / 10 d | CPU 4, mem 0.128/GB; `-limited` **CPU 0, mem 0 (free)** | |

**Slurm 25.05.4** (the guide says 24.05: outdated). **Default time when `-t` is missing: 6 h** (30 min on `-devel`, 5 d on
`-long`) — so always pass `-t`. `DefMemPerCPU`: 7600 MB `gpu`, 1900 MB `compute`, 32000 MB `memory` (so `-c 16` on gpu gives
121.6 GB). Per-account limits: 5120 CPUs, 160 GPUs, 256 jobs. Backfill scheduler with multifactor priority (weights:
Partition 1,000,000, Age 100,000, FairShare 100,000, QOS 50,000, JobSize 10,000). Node-level maintenance reservations appear
often (4 between 2026-12-15 and 12-29): `scontrol show reservation`. `PriorityFlags=MAX_TRES`,
`AccountingStorageEnforce=associations,limits,safe` **(read)**.

## 3. Budget, billing and price

**Your allocation:** `sbalance` shows it (Allocation, Used, Remaining in SHr). The project QoS (named like the account) holds
it as `GrpTRESMins billing = <SHr> x 7680`, usually `NoDecay` (it does not refill). Example: a 108-SHr POC project showed
`GrpTRESMins billing=829440` (= 108 x 7680). One allocation may be shared by several repos or members: read the ledger.

**How an SHr is counted (read from `/usr/local/lib/python3.12/site-packages/sbalance/slurm.py`):**
- a job's billing-minutes = `AllocTRES billing` x elapsed minutes; SHr = billing-minutes / **7680** (`SERVICE_HOUR_FACTOR`;
  7680 = 128 cores x 60 min, one compute node-hour);
- with `MAX_TRES`, a job's `billing` is the **largest** of its weighted TRES, not their sum: on `gpu`/`gpu-devel`,
  billing = max(CPUs x 6, GPUs x 96, memory GB x 0.75). A full GPU node bills 384 (= 4 x 96 = 64 x 6).
- `sbalance --estimate gpu` (or `-g`) converts the balance at 3 SHr per GPU node-hour: 108 SHr = 36.00 GPU node-hours **(read)**.

**Worked examples (gpu / gpu-devel):**

| Job | billing | SHr per hour |
|---|---|---|
| 1 A100, `-c 16`, default memory (121.6 GB) | max(96, 96, 91.2) = 96 | **0.75** |
| 1 A100, `-c 17` | 102 (CPU sets it) | 0.80 |
| 1 A100, `-c 64` | 384 | 3.00 (a whole node's price) |
| 2 A100, `-c 32` | 192 | 1.50 |
| 4 A100 (full node) | 384 | **3.00** |
| 1 A100 for 10 minutes | 96 | 0.125 SHr in all |
| anything on `gpu-limited` | 0 | **0** |

So **1 SHr = 1.33 A100-hours on `gpu`**; e.g. 108 SHr = 144 A100-hours = 36 GPU node-hours. Rule: per GPU ask at most 16
CPUs and 128 GB, or CPU or memory sets the bill. Slurm reserves the SHr of the **whole request** (`-t` x billing) at submit: a
request bigger than the balance sits in `QOSGrpBillingMinutes` forever, so ask for what is needed.

**The free-sbatch guard (recreate it under your own project dir, e.g. `/project/<project-dir>/bin/free-sbatch`).** The billing
weights of the free partitions can change without notice, so every free submit goes through a small script, never a bare
`sbatch`. Its logic (a sketch; test it, e.g. it must refuse `gpu`, before relying on it):
1. Arguments: `<repo-or-member> '<purpose>' <job-script>`.
2. Find the partition (e.g. from the script's `#SBATCH -p` / `--partition` line; check how a working guard does it); refuse if
   it cannot be determined.
3. `scontrol show partition <p> -o`, extract `TRESBillingWeights=...`; **refuse (non-zero exit) unless the field exists and
   every weight in it is 0** (`CPU=0.0,GRES/gpu=0.0`, ...). Missing field, a parse failure or any non-zero weight = refuse.
4. Record the SHr balance before (`sbalance` line for the account).
5. `sbatch <job-script>`, capture the job id; refuse to write anything if sbatch failed.
6. Append the ledger line (section 7): date, repo, job id, partition, GPUs, time limit, purpose, approval
   `free (weights 0 checked <time>)`, est. SHr 0, balance before, state `submitted`.
7. Print the job id and remind: check `billing=0` once it starts (rule 3), complete the ledger line after it ends.
(A guard like this, tested 2026-12-15, refused `gpu` with rc 4; the free `compute-limited` build jobs from 6808018 on went through it.)

**Official rate table (ThaiSC, `https://thaisc.io/th/pricing` and `/en/pricing`, read 2026-12-15; the table is the image
`https://tscapi.nstda.or.th/uploads/New_LANTA_PRICING_EN_dc255c5ec9.webp`, read by eye):** SHr per use — compute node 1 per
node-hour, memory node 4 per node-hour, GPU node 3 per node-hour, **GPU card 0.75 per card-hour**. These agree exactly with
the billing computed from `sbalance`'s source above (two independent sources).

**Price (official page):** government / education in Thailand **15 THB per SHr**; companies registered in Thailand 45 THB per
SHr; international corporations are a category on the page's calculator with **no rate shown** (a figure of "70 THB" seen
elsewhere is not on the page: unconfirmed). Page examples: compute node-hour 1 SHr x 15 = 15 THB; GPU node-hour 3 SHr x 15 =
45 THB. So 1 A100-hour = 0.75 x 15 = 11.25 THB at the academic rate, and 108 SHr ≈ 1,620 THB. "Minimum budget per project:
5,000 baht" (≈ 333 SHr ≈ 444 A100-hours); "The project has a validity period of 1 Year from the day the Account is received"
(paid projects; POC projects carry their own dates). Included: Project Home 5 TB, User Home 100 GB. The page says nothing of
free partitions (that they are free is read from Slurm, section 2). Older source with the same academic row: the ThaiSC 2025
PDF `https://tscapi.nstda.or.th/uploads/EN_LANTA_HPC_28_2_68_251e8f66ad.pdf`.

**What it means for plans:** count A100-hours as SHr / 0.75, not SHr. A whole-suite plan of ~2,400 A100-hours (≈ 1,800 SHr ≈
27,000 THB) is ~17x a 108-SHr POC allocation: such a plan needs the free `gpu-limited`, a purchase, or a smaller plan.

### Queue waits (read 2026-12-15 ~13:00, `sbatch --test-only`, which submits nothing)

| Partition | Load | Estimated start of a 1-GPU 10-min job |
|---|---|---|
| `gpu` | 21 pending | ~1.5 h |
| `gpu-limited` | 515 pending, 168 running, oldest pending 11 days (reason Priority) | ~2 h estimated; a real 1-GPU 13-s job started in ~1 min by backfill |
| `gpu-devel` | 82 jobs | ~3.5 h |

Short `-t` helps backfill. Re-check before planning: `squeue -p <part> -h -t PD | wc -l` and
`sbatch --test-only -A <project> -p <part> --gpus=1 -c 16 -t 10 --wrap=true` (prints "to start at", creates no job; confirm
with `squeue -u $USER`).

## 4. Storage (read)

| Path | Quota | Use |
|---|---|---|
| `/home/<user>` | 100 GB, 600 k inodes | dotfiles, small scripts only |
| `/project/<project-dir>` | 5 TB, 50 M inodes by default (shared by every member of the project) | sources, builds, models, run records, envs |
| `/scratch/<project-dir>` | Lustre flash pool (963 TB, shared by all users; guide: 900 TB) **(read)**; per-project quota **(unknown)**; purged 30 days after last access (guide) | temporary, large, re-creatable |

`myquota` shows usage. Project and scratch dirs are group `<project>` with SetGID; a file with the wrong group is charged to
your home quota (`chgrp -R <project>`, `chmod g+s`; copy with `rsync -rvz`, never `-a`). Check the quota before a large
download (a 4-bit 27B GGUF is ~15 GB; bf16 checkpoints of large models are 50-600 GB).

**Layout, an example** (a shared project used by two repos):
```
/project/<project-dir>/
  ledger.tsv        # every job of every repo (section 7)
  bin/free-sbatch   # the only way to submit to a free partition (section 3)
  models/           # shared weights, one copy for all, <org>__<name>/
  <repo-a>/{src,build,runs,env}/
  <repo-b>/{src,build,runs,env}/
/scratch/<project-dir>/{<repo-a>,<repo-b>}/
```

## 5. Software (read)

- System: gcc 7.5 (too old for e.g. llama.cpp), Python 3.6.15, git 2.51. Do not build with them.
- **Always name the module version**: defaults move (`cuda` defaults to 13.0, `cray-python` to 3.12.12, EasyBuild to 5.2.0;
  the login default set is CPE 26.03: cce 21.0.0, cray-mpich 9.1.0, PrgEnv-cray 8.7.0). `Miniforge3/25.3.0-3` provides shared
  envs `pytorch-2.8.0` and `tensorflow-2.20.0` (conda-forge only, mamba 2.1.1); the `Miniconda` module is gone; **no `uv`**
  on the system (the guide's uv pages need a user install). EasyBuild 4.7.0, 4.9.4, 5.2.0.
- Modules: `gcc-native/13.2`; `gcc-native-mixed/12.3`, `13.2`, `14`, `14.2`; `gcc-mixed/11.2.0`, `12.2.0`;
  `cuda/10.2, 11.0, 11.7, 11.8, 12.0, 12.6, 12.9, 13.0`; `cuda-compat/13.0, 13.3`; `cpe-cuda/22.12, 23.03, 23.09`;
  `PrgEnv-nvhpc/8.3.3, 8.4.0`; `CrayNVHPC/23.03`; `CMake/3.22.1, 3.26.4, 3.31.8`; `cray-python/3.9.13.1, 3.10.10, 3.11.7,
  3.12.12`; `Mamba/23.11.0-0`; `Apptainer/1.1.6`; `nccl/2.18.1-1+cuda11.0`; `aws-ofi-nccl/1.6.0+cuda11.7, +cuda12.6`.
- Python environments: `module load Mamba/23.11.0-0` (or `Miniforge3/25.3.0-3`), environments under
  `/project/<project-dir>/<repo>/env/` (not home: 100 GB and inode limits); channels `conda-forge`/`bioconda` only
  (`defaults`/`anaconda` cause the `[Errno 101] Network is unreachable` failure and need a paid licence).
- Network (official guide, LANTA overview page): **compute, GPU and memory nodes have NO internet access** — every model,
  dataset, wheel and container is fetched before `sbatch`. The frontend `lanta.nstda.or.th` has limited-speed internet and
  **a download or transfer over 5 minutes is forbidden there**; large downloads (model weights) go through the transfer node
  `transfer.lanta.nstda.or.th` (high-speed internet; `sbill`/`sinteract` not available there; its login needs its own OTP).
  The frontend reached huggingface.co and github.com on 2026-12-15 **(read)**.
- **CUDA (read 2026-12-15):** the GPU node runs driver **580.65.06** = native CUDA **13.0** (`nvidia-smi` in job 6807771;
  the frontend's image packages agree). `cuda-compat/13.0` carries libcuda 580.95.05 and `cuda-compat/13.3` carries libcuda
  **610.43.02**: with it, programs built for CUDA up to **13.3** run on the A100 (forward compatibility, datacenter GPUs).
  Toolkits (`nvcc`) installed: 10.2, 11.0, 11.7, 11.8, 12.0, 12.6, 12.9, **13.0** (HPC SDK 22.7 … 25.9); `cuda/12.6` gives
  nvcc 12.6.77. The official guide's "565.57.01, CUDA up to 12.7 (June 2025)" is outdated.

## 6. Build and job template

Build on the login node only if short and light (`-j8` at most); otherwise as a CPU job on the free `compute-limited`
(through the guard). The A100 is `sm_80`:
```
module purge
module load gcc-native/13.2     # NOT gcc-native-mixed: after a purge it cannot load (job 6808018 failed on it)
module load cuda/13.0           # newest nvcc on LANTA; cuda/12.6 also works (driver 580 = CUDA 13.0)
module load CMake/3.31.8
export CC=gcc CXX=g++ CUDAHOSTCXX=g++
cmake -B build-sm80 -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=80 -DGGML_NATIVE=OFF -DLLAMA_CURL=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build-sm80 --target llama-server -j 64
```
(Each `module load` on its own line: a load inside a pipe has no effect.) Measured: a llama.cpp fork built this way with
`cuda/12.6` and `-DGGML_NATIVE=OFF` as a free `compute-limited` job, 64 CPUs, in **2 min 16 s** (job 6808053, 0 SHr). A
rebuild with `cuda/13.0` and `GGML_NATIVE` on (job 6808282, to match one project's local build flags) was submitted the same
day and COMPLETED in 2 min 26 s (0 SHr). Keep `GGML_NATIVE=OFF` unless the build runs on a node with the GPU nodes' CPU (EPYC
7713), never with native on from a login node whose CPU you have not checked. An sm_80 build is another environment than a build
for another card: name the machine on every number (e.g. `<weights> · <engine> · LANTA A100`) and never pool it with results
from elsewhere.

Job template (smallest first: 1 GPU, minutes):
```
#!/bin/bash
#SBATCH -A <project>
#SBATCH -p gpu-limited    # free, 1 day max (submit via the guard); or gpu (paid, 5 d), gpu-devel (paid, 2 h)
#SBATCH -N 1
#SBATCH --gpus=1
#SBATCH -c 16             # <= 16 per GPU, or CPU sets the bill on paid partitions
#SBATCH -t 00:10:00       # always
#SBATCH -J <repo>-<short-name>
#SBATCH -o /project/<project-dir>/<repo>/runs/%x-%j.out
module purge
module load gcc-native/13.2
module load cuda/13.0
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
# servers bind 127.0.0.1 only
```
After the job: `sacct -j <id> -X -o JobID,Partition,Elapsed,AllocTRES%60,State` and `sbalance`; complete the ledger line.
The first job of a new project should be this template alone (a few minutes): it reads the A100, the driver, and what one job
really costs.

## 6b. How to use LANTA, step by step

Full official guide, condensed with commands and source URLs: [`reference-official-guide.md`](reference-official-guide.md);
every checkable statement was checked on the live system on 2026-12-15 (`> Live check` lines; 22 found OUTDATED — the live
value wins, and this SKILL.md already carries the corrections). Read it for anything not below. The order of a piece of work:

1. **Check the login works:** `run 'hostname' 15` with your helper; if not connected, `connect` (section 1).
2. **Read the state:** `sbalance` (balance; `-g` GPU estimate), the ledger, `myquota`, `squeue -u $USER`. LANTA tools: `sbill`
   (`sbill -j <jobid>`, `sbill -S <start> -E <end> -A <project>`), `sinteract` (`-A <project>` skips the account menu),
   `sbalance`, `myquota` (frontend only). `myqueue` is only a login-shell alias for `squeue -u $USER` (absent in a non-login
   `bash -s` shell). `sbill -S <t>` = jobs that END after t, `-E <t>` = jobs that START before t (the guide words it
   differently); see `sbill --help`.
3. **Prepare on the frontend only what its policy permits** (guide, "LANTA Frontend Usage Policy"): job scripts, editors, `git`,
   compiling, `pip`/`mamba`/EasyBuild installs (EasyBuild `--parallel` < 8, the default 128 gets killed), `apptainer pull/build`,
   small `scp`/`rsync`/`sftp`, `cp`/`mv`, listed pre/post-processing. **Forbidden:** any other program (no inference engine, no
   model run, no test suite, no benchmark), cron jobs, a transfer or download over 5 minutes (use the transfer node), Git LFS
   for large files. ThaiSC may kill commands that break it.
4. **Fetch everything the job needs before it runs** (no internet on nodes): sources by `git clone` into
   `/project/<project-dir>/<repo>/src/`, weights to `/project/<project-dir>/models/` through the transfer node, Python envs
   (`module load Mamba/23.11.0-0`, `conda create -p /project/<project-dir>/<repo>/env/<name>`, conda-forge/bioconda only; or
   `uv` / `cray-python` venvs per the guide).
5. **Build** (section 6).
6. **Report and get the OK where one is needed** (rule 3), with partition, GPUs, CPUs, `-t`, expected SHr.
7. **Write the ledger line**, then submit (free partition: the guard; paid: `sbatch` after the OK). Never `bash job.sh`: that
   runs on the frontend. GPU options as the guide writes them:
   `-p gpu -N 1 --gpus-per-node=<n> --ntasks-per-node=<n> -c 16 -t <hh:mm:ss> -A <project> -J <name>`. Use `srun` inside the
   job for multi-task launches (never `mpirun`/`mpiexec`). Interactive work (approved like any job on a paid partition):
   `sinteract -A <project> -p gpu -G 1 -c 16 -t 01:00:00` (default 1 core on `compute-devel` for 30 min; with `-p gpu` and
   no `-t`, 6 h).
8. **Watch:** `squeue -u $USER` / `squeue -j <id>`, `scontrol show job <id>`, the `-o` log file. Pending reasons:
   `Priority`/`Resources` = wait; `QOSGrpBillingMinutes` = not enough SHr for the whole request; `ReqNodeNotAvail, Reserved
   for maintenance` = the time limit crosses a maintenance window: `scancel` and resubmit with a shorter `-t`.
9. **Stop as soon as the question is answered:** `scancel <id>`.
10. **Close out:** `sbill -j <id>` (or `sacct -j <id> -X -o JobID,Elapsed,AllocTRES%60,State`), `sbalance`, complete the
    ledger line, copy the records back (small: `run 'cat ...'`; large: one `rsync -rvz` — never `rsync -a`, it keeps the
    wrong group and charges the wrong quota; fix with `chgrp -R <project>` and `chmod g+s`), record the job in your repo.
11. **Scratch** `/scratch/...` is purged 30 days after last access (guide): nothing there that cannot be re-made.

## 7. The ledger (e.g. `/project/<project-dir>/ledger.tsv`)

Tab-separated, one header line; one line per job, written before submit and completed after:
`date  repo  job_id  partition  gpus  time_limit  purpose  approved_by(who, date | free: weights 0 checked)  est_SHr  actual_SHr  state`
Each repo also records its jobs in its own tree (results folder or ledger). Before asking for a new job, read the ledger and
`sbalance`, and state in the request what each repo or member has used and what is left. Where several repos share one
allocation, the split is the allocation owner's call; until one is set, name any job that would take more than 10 % of the
remaining balance as such in the request.

## 8. Support and documents

ThaiSC: `thaisc-support@nstda.or.th` (ticket template in the reference, section 9.5), user guide `http://thaisc.io/en/docs`,
Quick Start Guide `https://thaisc.atlassian.net/wiki/x/CAClGg`, announcements on Facebook @thaisupercomputer. The login motd
carries policy news (read it with `cat /etc/motd` after a long break). PI-only actions (add a member, buy SHr, extend the
project, more storage) are on the thaisc.io portal (reference, section 9.4).

## 9. Open unknowns (measure, then move the fact up and date it)

- `use-local-tmp` NVMe speed.
- `/scratch` per-project quota; whether the 30-day purge (guide) is still enforced.
- Whether `gpu-limited` stays free (the guard checks every time), and how long its queue really takes for longer jobs.
- The foreign-company rate (not on the pricing page).
- The transfer node: does not resolve inside the cluster (NXDOMAIN from the frontend), only publicly; scp to it works, an
  interactive login there (e.g. for `wget`) not tried yet.
