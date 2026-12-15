# LANTA official user guide: practical reference

Source: ThaiSC's public LANTA user guide, the Confluence space `LANTA` (https://thaisc.atlassian.net/wiki/spaces/LANTA;
entry point http://thaisc.io/en/docs). This file is a **condensed paraphrase** of its 72 pages (read in full through the
Confluence REST API on 2026-12-15), not a copy and not an official ThaiSC document. Thai pages (Apptainer series, VS Code login)
are translated. Commands and options are quoted as the pages write them. Where a topic is absent the file says "not stated in
the guide". Notes marked (inference) are the reader's, not the guide's.
Every checkable statement was then checked on the live system, read-only, on **2026-12-15**; those checks are the
`> Live check 2026-12-15:` lines, and where the live system disagrees with the guide, the live value wins. Re-check anything
you rely on: the machine changes.
Placeholders: `<user>` = your LANTA username, `<project>` = your Slurm account (e.g. `lt200199`, `pc7xxxxx`),
`<project-dir>` = your project directory name (`<project>-<shortname>`).
Page base URL: `https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/<id>`; every section ends with its source pages.

Sections: 1 Login + frontend policy | 2 Software | 3 Apptainer | 4 Jobs | 5 Multi-GPU PyTorch | 6 Storage | 7 File transfer |
8 Internet access | 9 Project administration | 10 Other facts, limits, gotchas | 11 Checks against working numbers.

---------------------------------------------------------------------------------------------------------------------------------

## Live check summary (2026-12-15)

Read-only commands on the frontend (login02, `x3002c0s9b0n0`), no job submitted. Each checked statement below carries a
`> Live check 2026-12-15:` line. The live system wins where it disagrees with the guide.

OUTDATED (guide value -> live value):
- Slurm version: guide 24.05 (upgrade of 3 May 2025) -> live **25.05.4** (`sinfo --version`, `scontrol show config`).
- GPU partitions: guide "only 2 partitions with GPU i.e. gpu and gpu-devel" -> live **gpu, gpu-limited, gpu-devel**; partitions in all:
  compute*, compute-limited, compute-devel, compute-long, gpu, gpu-limited, gpu-devel, memory, memory-limited, memory-long.
- `compute-devel`: guide 2 nodes (`lanta-c-[159-160]`), "at most two nodes" -> live **5 nodes `lanta-c-[156-160]`, MaxNodes=UNLIMITED**
  (no node cap in the partition or a QoS). `gpu-devel` still 2 nodes (`lanta-g-[175-176]`), so 2 is its physical cap.
- `gpu` partition: guide `-N` "from 1 to 176" -> live `gpu` holds **174** nodes (`lanta-g-[001-174]`); the other 2 are `gpu-devel`.
- GPU driver: guide 565.57.01 (CUDA <= 12.7, "June 2025") -> live frontend image packages **`cuda-drivers-580.65.06`,
  `nvidia-compute-G06-580.65.06`** (native CUDA 13.0); the GPU node's runtime driver is not checkable from the frontend.
- CUDA modules: guide 10.2/11.0/11.7/11.8/12.0/12.6 -> live adds **cuda/12.9 and cuda/13.0; default is cuda/13.0**.
- cray-python: guide "only cray-python/3.9.13.1 (D)" -> live **3.9.13.1, 3.10.10, 3.11.7, 3.12.12; default 3.12.12** (Python 3.12.12).
- Default modules at login: guide "PrgEnv-cray, CCE, perftools-base, xpmem, craype-x86-milan" -> live (9) **craype-x86-milan,
  libfabric/2.3.1, craype-network-ofi, perftools-base/26.03.0, cce/21.0.0, craype/2.7.36, cray-mpich/9.1.0, cray-libsci/26.03.0,
  PrgEnv-cray/8.7.0**; no xpmem. Default CPE is now **cpe/26.03** (guide's newest 25.03).
- EasyBuild: guide only 4.7.0 -> live **4.7.0, 4.9.4, 5.2.0; default 5.2.0** (the guide's 4.7.0 is still there; load it by version).
- `sbalance` layout: guide columns `Remaining(%) Allocation Remaining Used` -> live **`Remaining(%) Allocation(SHr) Used(SHr) Remaining(SHr)`**;
  `sbalance -g` ratio is **3.0 SHr per estimated node-hour** live (108 SHr -> 36.00), not the 3.5 of the guide's sample.
- `sbill -S`: guide "jobs that start after -S" -> live help **"-S: jobs that END after this time point"; "-E: jobs that START before"**;
  default -S = today 00:00, -E = now; more time formats accepted (`YYYY-MM-DD[THH:MM[:SS]]`, `now-1day`, ...).
- `sinteract`: guide "a flag to pass the account non-interactively is NOT stated" -> live **`sinteract -A <account>`** exists (v0.10.0).
- `myqueue`: guide calls it a wrapper -> live it is a **login-shell alias `squeue -u $USER`** (`/etc/profile.d/zzz-global-aliases.sh`),
  absent in a non-login shell (`type myqueue`: not found from a script).
- Account names: guide shows only `ltxxxxxx` -> live accounts also use other prefixes (e.g. **`pc7xxxxx`**, `ck9006xx`, ...); a project
  dir is `/project/<project-dir>`, scratch `/scratch/<project-dir>`.
- Host codes: guide "frontend starts `x300...`, compute node `x100...`" -> GPU nodes are `x100...` too (lanta-g-013 = `x1000c2s6b0n0`)
  and memory nodes are `x3003...` (lanta-m-001 = `x3003c0s1b0n0`), so `x300` does not mean frontend.

New facts the guide lacks:
- Lustre detail (sizes confirmed): `/lustrefs` 11.2P in total = pool `disk` 10.2P (home, project) + pool `flash` 963T (scratch,
  `/scratch` -> `/lustrefs/flash/scratch`); the guide's 10 PB and 900 TB are the pool sizes.
- The Miniconda module is gone from `module avail` (consistent with the guide's migration FAQ; `/project/common/Miniconda` examples remain).
- Free partitions: `compute-limited` (`TRESBillingWeights=CPU=0.0`), `gpu-limited` (`CPU=0.0,GRES/gpu=0.0`), `memory-limited`
  (`CPU=0.0,mem=0.0`): 1 day max (memory-limited 2 days), MaxNodes 4 (memory-limited 2). QoS `limitedqueue` (MaxJobsPA=5) is attached
  to compute-limited and memory-limited only; **`gpu-limited` shows `QoS=N/A`** in `scontrol show partition`. `gpu-limited` = 143
  nodes `lanta-g-[032-174]`. The motd (2025-10-02) said free "until October 25, 2025 or until usage limit are reached" and "24 h, 4
  nodes" for all three; on 2026-12-15 the weights are still 0, and memory-limited is 2 days / 2 nodes, not 24 h / 4.
- Long partitions: `compute-long` (`lanta-c-[141-142]`), `memory-long` (`lanta-m-[009-010]`), MaxTime 10 days, DefaultTime 5 days;
  QoS `longqueue` = MaxTRES cpu=128,node=1 per job, MaxJobsPA=1.
- Billing weights (PriorityFlags=MAX_TRES): compute/compute-devel/compute-long `CPU=1.0`; gpu/gpu-devel `CPU=6.0,GRES/gpu=96.0,mem=0.75G`;
  memory/memory-long `CPU=4,mem=.128G`. SHr = billing-minutes / 7680, confirmed by a project QoS of 108 SHr holding `GrpTRESMins=billing=829440` = 108 SHr x 7680.
  On gpu, memory is billed too (0.75 per GB); with MAX_TRES the largest of CPU, GPU, mem counts.
- DefaultTime when `-t` is absent: **6 h** on compute/gpu/memory and the -limited partitions, **30 min** on -devel, 5 days on -long.
  DefMemPerCPU: compute 1900 MB (also MaxMemPerCPU 1900), gpu 7600 MB, memory 32000 MB. SelectTypeParameters CR_CORE_MEMORY.
- Per-account limits (project QoS, one per account): MaxTRESPA `cpu=5120,gres/gpu=160`, MaxJobsPA 256 (these are the
  MaxCpuPerAccount / MaxJobPerAccount the guide names without numbers). MaxJobCount (cluster) 11000.
- Scheduling: `sched/backfill`, `priority/multifactor`; weights Partition 1,000,000, Age 100,000, FairShare 100,000, QOS 50,000,
  JobSize 10,000. AccountingStorageEnforce `associations,limits,safe`.
- Maintenance reservations on 2026-12-15: 4 node-level ones, Flags `MAINT,SPEC_NODES`, 10 days each: thaisc_496 lanta-c-[017-020]
  (12-19 -> 12-29), thaisc_497 lanta-g-009 (active, 12-15 -> 12-25), thaisc_498 lanta-g-[015-016] (12-17 -> 12-27), thaisc_499
  lanta-g-[007-008] (12-18 -> 12-28). No cluster-wide reservation.
- Tools: `sinteract` 0.10.0 (`/lustrefs/disk/utils/scripts/sinteract/sinteract`, runs `srun --pty -p <part> -A <acct> <args> bash`,
  default partition `compute-devel`, env `SLURM_INTERACTIVE_PARTITION`/`SLURM_INTERACTIVE_SHELL`); `sbill` 1.5.2 (21-May-2025),
  "accounting start 2024-02-01", "Net results from 'sbalance' always takes precedence over that of 'sbill'"; `sbalance` 0.2.3 (Python;
  options -X/--exact, -d, -S, -o, --estimate {compute,gpu,memory}, -c/-g/-m, --csv/--json/--table); `myquota` (lustre-utils);
  `sacct` exists in `/usr/bin`. Also in `/usr/local/bin`: `normalizer`, `start_nvme.script`, `stop_nvme.script` (NVMe-over-TCP mount
  to `/nvme_mount`).
- `use-local-tmp/1.0`: loads only inside a job (errors otherwise); sets `TMPDIR=/nvme_mount/tmp/$SLURM_JOB_USER/$SLURM_JOBID` if that
  dir exists, else `/tmp/$SLURM_JOB_USER/$SLURM_JOBID`, else errors. The NVMe is NVMe-over-TCP (`/etc/nvmeof_nqns` on the frontend maps
  346 node xnames, i.e. every compute, GPU and memory node, to an NVMe-oF target). Size not checkable from the frontend. Slurm `TmpFS=/tmp`, `TmpDisk=0` on nodes.
- Shared conda envs: `Miniforge3/25.3.0-3` ships `lightning-2.5.3, netcdf-py39, pytorch-2.8.0, tensorflow-2.20.0`; `Mamba/23.11.0-0`
  ships `lightning-2.2.5, netcdf-py39, pytorch-2.2.2, tensorflow-2.12.1`. Miniforge3: conda 25.3.0, mamba 2.1.1, system `.condarc`
  channels `conda-forge` only.
- Other modules not in the guide: `aws-ofi-nccl/1.6.0+cuda11.7` and `+cuda12.6`, `nccl/2.18.1-1+cuda11.0`, `cpe-cuda/22.12,23.03,23.09`,
  `PrgEnv-nvhpc/8.3.3,8.4.0`, `craype-x86-milan-x`, `cpe/22.12..26.03`. No `uv` module or binary on the frontend.
- `/project/common/` also holds `LLM/` (`check_script`, `env`, `HF`, `SFT-example`), `Apptainer/template-script.sh`, `Mamba`, `Miniforge3`.
- motd support links: `http://thaisc.io/en/docs` (user guide), Facebook `@thaisupercomputer` for announcements.

Not checkable from the frontend: GPU memory (40/80 GB), the GPU node's running driver, NVMe size, internet on compute nodes, the
transfer node itself (its name is NXDOMAIN in the cluster's internal DNS; it resolves publicly), frontend
policy texts, portal/support processes, purge enforcement on scratch, prices.

---------------------------------------------------------------------------------------------------------------------------------

## 0. System at a glance (LANTA overview page)

- LANTA HPC is a heterogeneous cluster. HPE Cray EX (software guideline page). Slurm is the scheduler.
> Live check 2026-12-15: confirmed (Slurm 25.05.4; Cray PE modules under `/opt/cray/pe`).
- Two kinds of login node:
  - frontend `lanta.nstda.or.th`: editing files, preparing scripts, compiling, submitting jobs, checking jobs, "All LANTA utility tools are available", "Limited speed of internet", "Downloading or transferring file via the internet >5 minutes is not allowed".
  - transfer node `transfer.lanta.nstda.or.th`: "Mainly for transferring files or downloading files from the internet", "High speed internet", "Limited LANTA utility tools (e.g. sbill and sinteract are NOT available)". Recommended there: "Preparing conda/mamba environment, especially large environment" and "Pulling container image from the internet".
  - "These login nodes are shared among all LANTA users. Running heavy task on the login nodes, both frontend and transfer nodes, is prohibited because it slows down the node and interrupt the LANTA service."
> Live check 2026-12-15: frontend confirmed (the check ran on `login02`). Transfer node not checkable from the frontend: its name is NXDOMAIN in the cluster's internal DNS; from outside it resolves publicly, to an address different from the frontend's. A later scp to it (2026-12-15) worked with its own OTP; its host keys equal `lanta.nstda.or.th`'s. `sbill`/`sinteract` absence there not checked (no login to it).
- Parallel file system: Lustre, 10 PB, same file location visible from every compute unit.
> Live check 2026-12-15: confirmed with detail: one Lustre mount `/lustrefs`, 11.2P total = pool `disk` 10.2P (`/home`, `/project` under `/lustrefs/disk`) + pool `flash` 963T (`/scratch` -> `/lustrefs/flash/scratch`).
- Interconnect: 200 Gbps, low latency.
- "All computationally intensive tasks MUST submit to SLURM for obtaining allocated computing resources. Directly running job to computing unit(s) is NOT allowed."
- Compute units (3 types). "Importantly, there is NO internet access to these nodes."

| | Compute node | GPU node | Memory node |
|---|---|---|---|
| CPU model | AMD EPYC 7713 | AMD EPYC 7713 | AMD EPYC 7713 |
| Number of nodes | 160 | 176 | 10 |
| Sockets | 2 | 1 | 2 |
| Cores per socket | 64 | 64 | 64 |
| Cores per node | 128 | 64 | 128 |
| HW threads per core / node | 1 / 128 | 1 / 64 | 1 / 128 |
| RAM | 256 GB | 512 GB | 4,096 GB |
| GPU | - | 4x Nvidia A100 | - |

> Live check 2026-12-15: confirmed. Nodes 160 compute (155 `compute` + 5 `compute-devel`), 176 GPU (174 `gpu` + 2 `gpu-devel`), 10 memory. scontrol: compute 2 sockets x 64 = 128 CPUs, RealMemory 256000 MB; GPU 1 socket x 64, RealMemory 514400 MB, `Gres=gpu:a100:4`; memory 2 x 64 = 128, RealMemory 4114500 MB; ThreadsPerCore=1 everywhere. CPU model not shown by Slurm (not checked). Node OS kernel string `6.4.0-150700.53.52-default` ((inference) a SLES 15 SP7 kernel).

GPU memory size (40 vs 80 GB) is not stated in the guide. (The software guideline only says the SYCL/CUDA target is `sm_80`, NVIDIA A100.)
> Live check 2026-12-15: not checkable from the frontend (Gres says only `gpu:a100:4`, no memory size; no GPU on the login node).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/733085704 (overview), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/542900225 (sm_80)

---------------------------------------------------------------------------------------------------------------------------------

## 1. Login and Frontend usage policy

> Live check 2026-12-15 (sections 1.1, 1.3, 1.4, 1.5): portal, OTP, VS Code and policy texts are not checkable from the frontend. The motd points to `http://thaisc.io/en/docs` as the user guide and `thaisc-support@nstda.or.th` (matches 1.5 and 9.5).

### 1.1 Accounts (needed before login)
- Two different accounts: a ThaiSC user account (portal https://thaisc.io, CANNOT access LANTA) and a LANTA user account.
- LANTA account is granted once you have joined a project; email arrives "1-3 business days after you join the project" (Quick Start) / "about 3 working days" (Get Access page).
- Username is the same on the portal and LANTA, but "your password will use for this portal only".
- Portal password rule (getting-started page): at least 12 characters, one capital letter, one special letter (`@ ! # $ % &`).

### 1.2 Hosts
- Login / compute-side work: `lanta.nstda.or.th` (frontend).
- Large transfer: `transfer.lanta.nstda.or.th`.
- No other host names are given in the guide.
> Live check 2026-12-15: confirmed for `lanta.nstda.or.th` (resolves publicly to two addresses; the frontend's own FQDN is `x3002c0s9b0n0.loginNET.lanta.nstda.or.th`, short name `login02`). `transfer.lanta.nstda.or.th` resolves publicly but not inside the cluster DNS.

### 1.3 2FA / OTP method
- Two-factor authentication is mandatory ("As for security LANTA use two factor authentication (2FA) as the additional login layer").
- Install the Google Authenticator application (Android / iPhone & iPad). Add the 2FA code by scanning the QR code, "which you received QR code link from ThaiSC via e-mail". Quick Start adds: "either by using provided QR code or manually enter secret key" (only required the first time).
- Login prompts: password, then "Verification code" = the 6-digit code from Google Authenticator.
- First login forces a password change. Windows/MobaXterm note: "you have to re-enter the old password again before setting a new password". macOS/Linux prompts: `Current password:` (the password from registration), `New password:`, `Retype new password:`.

```bash
ssh username@lanta.nstda.or.th          # then: password, then "Verification code" (6-digit 2FA)
```

Windows with MobaXterm: Session -> SSH, `Remote host: lanta.nstda.or.th`, `Specify username: your-lanta-username`. PuTTY is also named as an SSH client.

- Key-based login that skips the password/OTP: not stated in the guide. The Jupyter pages show `ssh -L ... -i id_rsa` and say "If you don't have a private key (id_rsa file), you can use only the `ssh -L ...` command to access the LANTA HPC with your password and verification code."
- Persistent SSH sessions / ControlMaster / session lifetime: not stated in the guide.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394559489 (Login), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/258703361 (Getting started), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/447021064 (Quick Start)

### 1.4 Login with VS Code (SSH FS extension; Thai page, translated)
The page uses the "SSH FS" extension (not Remote-SSH).
1. Extensions -> search "SSH FS" -> install.
2. "Open a Remote Window" (bottom-left) -> "Open settings and edit configurations" -> Add -> name the configuration -> Save -> Back -> select it.
3. Fill in:
   - `Host = lanta.nstda.or.th`
   - `Root = /home/username` or `/project/ltxxxxxx-xxxxxx/`
   - `Username` = LANTA username
   - `Password` = LANTA password
   -> Save.
4. SSH terminal: SSH FS -> "Open remote SSH terminal" -> enter Password and "Activation code" (the 2FA code).
5. Workspace: SSH FS -> "Add as Workspace folder" -> Password and Activation code; then files such as `file.py` on LANTA can be edited in VS Code.
Heavy-weight VS Code server processes on the frontend: not discussed on this page; see policy 1.5 (only "Editing files using text processors such as vim, nano" is listed as permitted).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/570195972

### 1.5 LANTA Frontend Usage Policy (version 1.0.1)
"Frontend is the machine that you access by using the address of lanta.nstda.or.th. It is the primary interface for users to interact with the LANTA HPC system."

Acceptable use. "Users are expected to utilize the frontend node solely for following activities":
1. Preparing and submitting jobs to Slurm for computation tasks.
2. Editing files using text processors such as vim, nano.
3. Using version control systems such as git to manage code for program development.
4. Compiling programs.
5. Building and downloading packages via package managers such as pip, EasyBuild, mamba.
6. Building and downloading images through the Singularity/Apptainer command.
7. Transferring small-sized files using commands like scp, rsync, or a sftp server. "The time allocated for each file transfer MUST NOT exceed 5 minutes. For transferring file(s) that take longer than 5 minutes, please use transfer node (transfer.lanta.nstda.or.th)."
8. Managing files within the LANTA system using standard Linux commands such as cp, mv, etc.
9. Programs for pre-processing and post-processing, with the list of permitted programs on the "permitted programs" page.

Prohibited ("strictly prohibited on the frontend nodes"):
1. "Running programs other than those explicitly specified in this usage policy."
2. "Scheduling cronjobs, including those comprising commands or programs permitted for use as specified in this usage policy."
3. "Transferring large-sized files that require more than 5 minutes for transfer."
4. "Transferring large-sized files via Git LFS (Git Large File System)."

Other policy statements:
- "If you believe that you script(s)/program(s)/application(s) is suitable to run on the frontend, please contact us at thaisc-support@nstda.or.th".
- "ThaiSC reserves the right to terminate commands that do not comply with the policy."
- Numeric CPU / memory / process-time limits on the frontend: not stated in the guide. The only numbers are the 5-minute file-transfer limit and (software guideline) EasyBuild `--parallel=N where N<8 is essential since the default 128 would put a burden on the frontend node, prompting admins to kill your process`.
- Running scripts with `bash job.sh` / `./job.sh` runs them on the login node (software guideline): "Always use `sbatch <job-script>`."

Permitted programs page (everything beyond the list in 1.5 item 9), as written:
- Nextflow (only as a workflow orchestrator, NOT the actual analysis.)
- Atomic Simulation Environment (only for visualization using `ase gui`)
- Jmol
- `prefetch` command from NCBI SRA Toolkit, only on transfer.lanta.nstda.or.th (updated 16th Apr 2026)
- "ThaiSC reserves the right to remove applications from the list at its discretion and without prior notice ... will regularly monitor resource usage ... may be removed or subject to other necessary actions ... reserves the right to terminate running applications, if necessary".

Change log: Version 1.0.1 (29th March 2024): added terminology of frontend; additional examples of package managers (1.e); Apptainer added (1.f); suggestion of the transfer node for files taking longer than 5 minutes (1.g).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/412287012 (policy), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/412123156 (permitted programs), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/418054161 (change log), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/733085704 (overview)

---------------------------------------------------------------------------------------------------------------------------------

## 2. Software

### 2.1 Module system (Lmod)
"Some common libraries and software are already installed into LANTA module system ... We use Environment module system (Lmod)."

| Action | Command |
|---|---|
| List all available modules | `module avail` or `ml av` |
| Load software/module | `module load` or `ml load` |
| List all loaded modules | `module list` or `ml` |
| Switch module | `module swap [old] [new]` |
| Unload module | `module unload [module]` |
| Restore to default module | `module restore` |
| Unload all module(s) | `module purge` |

Other module commands that appear in the pages' examples: `module reset` (restore default set; used in the compiler examples and cuda-compat page), `module spider <name>`, `module keyword key1 key2`, `module overview` / `ml ov`, `module help <name>`, `module --default avail` / `ml -d av`, `module --ignore-cache avail`, `module use <path>`.
- Saving/restoring named collections (`module save` / `module restore <name>`): not stated in the guide (only plain `module restore` = default set).
- Default modules at login: latest PrgEnv-cray, CCE, perftools-base, xpmem, craype-x86-milan. "To remove them all, execute `module purge`. To use other compiler suite, execute `module swap PrgEnv-cray PrgEnv-xxx`. To restore back the above default, execute `module reset` or `module restore`."
> Live check 2026-12-15: OUTDATED — live default set (9): craype-x86-milan, libfabric/2.3.1, craype-network-ofi, perftools-base/26.03.0, cce/21.0.0, craype/2.7.36, cray-mpich/9.1.0, cray-libsci/26.03.0, PrgEnv-cray/8.7.0; no xpmem. `module purge` then `module reset` restores the 9 (confirmed).
- "All ThaiSC modules are located at the same module path, so there is no module hierarchy. Executing `module avail` on LANTA will display all available ThaiSC modules. For a more concise list, ... `module overview`, then `module help <name>` or `module spider <name>`." ThaiSC modules live under `/lustrefs/disk/modules/easybuild/modules/all`.
> Live check 2026-12-15: confirmed (ThaiSC modules in `/lustrefs/disk/modules/easybuild/modules/all`; Cray modules in `/opt/cray/pe/lmod/modulefiles/...`, which do form a compiler hierarchy, e.g. cray-mpich under `comnet/crayclang/21.0/ofi/1.0`).
- Job scripts: load every module used when building (build-only deps such as CMake, Autotools, binutils can be omitted), same version/toolchain as compile time. Start the script with `module purge` (or `module reset` / `module restore` for the default set). Do NOT put search paths in `~/.bashrc` ("could lead to internal conflicts when managing multiple software chains").
- Script headers: the first-job template uses `#!/bin/bash -l`; the Python/PyTorch templates use plain `#!/bin/bash`. The guide does not discuss the difference.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/267091990, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582209

### 2.2 "AI modules" (training page)
The "Using AI modules on LANTA" training course (2 h, Thai) covers three AI modules: Mamba, cray-python, and Apptainer. A fourth route documented under Programming language is uv. Per software-guideline page: choose ONE approach per application (manual installation, Conda environment, container); "They should not be mixed, since library conflicts may occur".

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/701956097, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582209

### 2.3 cray-python (venv)
```bash
ml av cray-python                       # only cray-python/3.9.13.1 listed (D, default)
ml cray-python/3.9.13.1
python -m venv ./myenv                  # create
source ./myenv/bin/activate             # activate  (or source /path/to/virtual/environment/bin/activate)
deactivate
rm -rf ./myenv                          # delete
```
> Live check 2026-12-15: OUTDATED — `cray-python` versions are now 3.9.13.1, 3.10.10, 3.11.7, 3.12.12, default **3.12.12** (`module load cray-python; python3 --version` -> Python 3.12.12). 3.9.13.1 still loads by version.
- "Before you use the `module unload cray-python` or `module purge` command, you must deactivate your environment with the `deactivate` command."
- Batch script lines (GPU or compute): `module load cray-python/3.9.13.1` then `source /home/username/myenv/bin/activate` then `python3 file.py`.
- "Before you use the `sbatch script.sh` command, you must ensure that your environment is disabled." (i.e. deactivate in the submitting shell first).
- Jupyter variant installs `pip install jupyter notebook` and `pip3 install torch torchvision --index-url https://download.pytorch.org/whl/cu126`.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/300875777, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/317292545, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/317358081

### 2.4 Mamba / Miniforge3
Versions shown: `Mamba/23.11.0-0 (D)`, `Miniforge3/25.3.0-3 (D)` (newer pages and the Errno 101 FAQ use Miniforge3). Miniconda is migrated away from (FAQ "Migrating from Miniconda to Mamba").
> Live check 2026-12-15: confirmed — `Mamba/23.11.0-0` (conda 23.11.0) and `Miniforge3/25.3.0-3` (conda 25.3.0, mamba 2.1.1) are the only versions and defaults; no Miniconda module remains.

Load / unload:
```bash
ml av Mamba                  # Mamba/23.11.0-0 (D)
ml Mamba/23.11.0-0           # default version loads if none given
ml Miniforge3/25.3.0-3
conda deactivate             # FIRST
module unload Mamba          # or: module purge   ("you must deactivate your environment" first)
```
Environment management:
```bash
conda env list
conda activate tensorflow-2.12.1          # pre-built shared envs live under the module: .../Mamba/23.11.0-0/envs/{netcdf-py39,pytorch-2.2.2,tensorflow-2.12.1}
conda deactivate

conda create -n myenv                     # in user's home (~/.conda/envs by default; envs directories list shows /home/<user>/.conda/envs)
conda create -n myenv python=3.9
conda create -n myenv python=3.9 numpy=1.23.5

conda create --prefix /your project directory/envs python=3.9      # in the project home
conda activate /your project directory/envs

conda env create -f requirements.yml                                # name: envs / dependencies: - python=3.9 - numpy=1.23.5 - pandas
conda env create -f requirements.yml --prefix /your project directory/envs

conda remove --name myenv --all           # home env
rm -rf /your project directory/envs       # project env
```
- Where to install: pages show two places only, user home (default `~/.conda/envs`, package cache `/home/<user>/.conda/pkgs`) and project home via `--prefix`. A size recommendation is not stated. (inference: the home quota is 100 GB, see section 6, so large envs fit better under /project.)
> Live check 2026-12-15: confirmed — shared envs in `Mamba/23.11.0-0/envs`: lightning-2.2.5, netcdf-py39, pytorch-2.2.2, tensorflow-2.12.1. New: `Miniforge3/25.3.0-3/envs` holds lightning-2.5.3, netcdf-py39, **pytorch-2.8.0**, tensorflow-2.20.0. `conda info` (Miniforge3): envs directory `/home/<user>/.conda/envs`, user config `/home/<user>/.condarc` (confirmed).
- The module's base environment is read-only (`base environment : /lustrefs/disk/modules/easybuild/software/Mamba/23.11.0-0 (read only)`).
> Live check 2026-12-15: confirmed for Miniforge3 (`base environment : .../Miniforge3/25.3.0-3 (read only)`).
- Large environments are recommended to be prepared on the transfer node (overview page); building packages via mamba on the frontend is permitted by the policy.

Activation in batch scripts (as the pages write them; GPU or compute):
```bash
#!/bin/bash
#SBATCH -p gpu
#SBATCH -N 1 -c 16
#SBATCH --gpus-per-node=4
#SBATCH --ntasks-per-node=4
#SBATCH -t 120:00:00
#SBATCH -A ltxxxxxx
#SBATCH -J JOBNAME

module load Mamba/23.11.0-0         # Load the conda module
conda activate tensorflow-2.12.1    # Activate your environment

python3 file.py
```
No `conda init` / `source activate` / `eval "$(conda shell.bash hook)"` is shown; `module load` then `conda activate` is the documented form. Submit with `sbatch script.sh` after "you must ensure that your environment is disabled".

Channels, licensing and the `[Errno 101] Network is unreachable` issue:
- "In the Mamba module, you can use only the free channels, such as: conda-forge, bioconda. The channels provided by Anaconda, Inc. (default and anaconda channels) have a service fee."
- FAQ "Miniforge3 cannot connect to the internet with the error of [Errno 101] Network is unreachable": the error appears "when you install some packages on your environment using Miniforge3. You need to check the channels that are used in the installation. You can use only the free channels, such as: conda-forge, bioconda."
- Fix 1: `ml Miniforge3/25.3.0-3`, `conda info` (shows `user config file : /home/username/.condarc`), `cat /home/username/.condarc`. It should read
  ```
  channels:
    - conda-forge
    - bioconda
  channel_priority: strict
  ```
  "If the default and anaconda channels are present in your user config file, kindly remove them" (delete the `- defaults` line).
- Fix 2: if you install from `file.yml`, `head file.yml` and remove `defaults` / `anaconda` from its `channels:` (keep `conda-forge`, `bioconda`).
- Bad channel URLs that need an Anaconda licence: `https://repo.anaconda.com/pkgs/main/...` and `.../pkgs/r/...`. Good ones: `https://conda.anaconda.org/conda-forge/linux-64`, `.../noarch` (and `bioconda`).
- Install with explicit channel: `conda install -c conda-forge matplotlib`.
- Which node type the error happens on is NOT said; the page attributes it to the channel list, not to node internet access.
> Live check 2026-12-15: consistent — the Miniforge3 module's own `.condarc` (populated config file) sets channels `conda-forge` only; a user's `~/.condarc` is read on top of it. Error itself not checkable without an install.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/264929281, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/264929309, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/417955878, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/499482625, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/246546443

### 2.5 uv
Install uv (standalone installer, no admin rights) on the frontend:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh        # or: wget -qO- https://astral.sh/uv/install.sh | sh
uv --version
uv venv                                   # creates .venv in cwd (example output "Using CPython 3.6.15")
uv venv --python 3.12.0
source .venv/bin/activate
deactivate
rm -rf .venv
```
uv together with Miniforge3 or cray-python:
```bash
ml Miniforge3/25.3.0-3
conda create -n envname python=3.10 uv
conda activate envname                    # or, in an existing env: conda install uv
uv pip install <package_name>
uv pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126

python -m venv ./myenv                    # cray-python route
source ./myenv/bin/activate
pip install uv
uv pip install <package_name>
```
Batch script: replace the module/conda lines with `source /path-to-.venv/bin/activate`, then `python3 file.py`; same `#SBATCH` header as the Mamba template; "ensure that your virtual environment is disabled" before `sbatch`. Jupyter via uv: `uv venv --python 3.10.0`, `uv pip install jupyter`, tunnelling script identical to the Mamba one.
Where uv's cache / Python builds are stored (`UV_CACHE_DIR`, `UV_PYTHON_INSTALL_DIR`, home-quota effects): not stated in the guide.
> Live check 2026-12-15: consistent — there is no `uv` module and no `uv` on the default PATH; it is user-installed as the guide says. The install itself not run (no downloads).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/1723564033, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/1728446480, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/1728446492, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/1728348164

### 2.6 cuda-compat/13.0 (PyTorch with CUDA 13.0)
Why: the node GPU driver is old. "June 2025: NVIDIA driver version on LANTA is currently 565.57.01 which supports CUDA version up to 12.7" (software guideline). Without the module a cu130 PyTorch build fails:
```
UserWarning: CUDA initialization: The NVIDIA driver on your system is too old (found version 12070). ...
False
```
> Live check 2026-12-15: OUTDATED — the frontend's node-image packages are `cuda-drivers-580.65.06-1` and `nvidia-compute-G06-580.65.06-1` (native CUDA 13.0), not 565.57.01. The driver actually running on a GPU node is not checkable from the frontend. (inference: with 580.65.06 a cu130 build would need no cuda-compat; cuda-compat/13.3 would still be needed for CUDA > 13.0.)
Steps from the page:
```bash
ml av cuda-compat                         # cuda-compat/13.0   cuda-compat/13.3 (D)   (default is 13.3 if no version given)
ml cuda-compat/13.0                       # load
module unload cuda-compat/13.0            # unload
module reset                              # restore the default set of modules

ml Miniforge3/25.3.0-3
conda create -n myenv python=3.10
conda activate myenv
pip3 install torch torchvision            # PyTorch + CUDA 13.0 (no index URL given on this page)

# verify on a GPU node (no cuda-compat -> False; with it -> True)
srun -p gpu -N 1 --gpus=1 python -c "import torch; print(torch.cuda.is_available())"
ml cuda-compat/13.0
srun -p gpu -N 1 --gpus=1 python -c "import torch; print(torch.cuda.is_available())"
```
> Live check 2026-12-15: confirmed — `cuda-compat/13.0` and `cuda-compat/13.3` (default 13.3). `module show cuda-compat/13.3`: prepends `LD_LIBRARY_PATH` with `/lustrefs/disk/modules/easybuild/software/cuda-compat/13.3`, sets `EBROOTCUDACOMPAT`, `EBVERSIONCUDACOMPAT=13.3`. The `srun` checks were not run (no jobs).
- The other pages install PyTorch with `--index-url https://download.pytorch.org/whl/cu126` (CUDA 12.6 wheels), which need no cuda-compat.
- CUDA modules (software guideline): "NVIDIA CUDA versions 10.2, 11.0, 11.7, 11.8, 12.0, and 12.6 are readily available" via `module load cuda/<version>`; "CUDA 12 is only supported by cray-mpich/8.1.27 or newer"; cross-compilation may need `nvcc -ccbin cc`.
> Live check 2026-12-15: OUTDATED — `cuda/10.2, 11.0, 11.7, 11.8, 12.0, 12.6, 12.9, 13.0`, default **cuda/13.0**. The default cray-mpich is now 9.1.0 (cray-mpich rule not otherwise checked).
- Whether to `ml cuda-compat/13.0` inside the sbatch script: not shown; the page's example loads it in an interactive shell before `srun`. (inference: the same `ml` line belongs before the python line in a script.)

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/1730281478, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582209

### 2.7 Software installation guideline essentials
- LANTA is an HPE Cray EX cluster; HPE Cray Programming Environment (CPE) preferred "for compatibility with the HPE Slingshot network".
- Compiler suites: `PrgEnv-gnu`, `PrgEnv-intel` (oneAPI + MKL), `PrgEnv-cray` (loaded by default), `PrgEnv-nvidia` (NVIDIA HPC SDK, "No CUDA"), `PrgEnv-aocc` ("Without AOCL"). Check which compiler with `cc --version`, `CC --version`, `ftn --version`.
> Live check 2026-12-15: confirmed — PrgEnv-aocc/cray/gnu/intel/nvidia each at 8.3.3, 8.4.0, 8.6.0, 8.7.0; PrgEnv-cray/8.7.0 loaded by default. Not in the guide: `PrgEnv-nvhpc/8.3.3, 8.4.0`.
- Wrappers `cc`, `CC`, `ftn` are available after loading a `PrgEnv-*` (or CPE toolchain); recommended for MPI builds with cray-mpich. `-craype-verbose` shows the final command; `<wrapper> --cray-print-opts=all` shows what will be added.
- Hardware target modules (load with PrgEnv and cuda): `craype-x86-milan` (AMD EPYC Milan), `craype-accel-nvidia80` (NVIDIA A100; load after a cuda module 11.0 or newer). Do NOT hand-pass `-march=core-avx2`, `-mavx2`, `-xHost` (Intel pages).
> Live check 2026-12-15: confirmed — `craype-x86-milan` (loaded by default) and `craype-accel-nvidia80` exist; also `craype-x86-milan-x` (not in the guide).
- CPE toolchains (June 2025): `cpeGNU/23.03` (GCC 11.2.0 + cray-mpich/8.1.25), `cpeCray/23.03`, `cpeIntel/23.03` (deprecated and hidden), `cpeIntel/23.09`, `cpeGNU/25.03` (GCC 14.2 + cray-mpich/8.1.32), `cpeCray/25.03` (CCE 19.0.0), `cpeIntel/25.03` (Intel 2025.1). Pin CPE with `cpe/<version>` or `cpe-cuda/<version>` for backward compatibility; to pin at runtime: `export LD_LIBRARY_PATH=${CRAY_LD_LIBRARY_PATH}:${LD_LIBRARY_PATH}`.
> Live check 2026-12-15: toolchains confirmed (cpeCray 23.03/25.03, cpeGNU 23.03/25.03, cpeIntel 23.09/25.03 visible; cpeIntel/23.03 hidden). OUTDATED for the system default: `cpe/22.12, 23.03, 23.09, 25.03, 26.03` exist and the login default is CPE **26.03** (cce/21.0.0, cray-mpich/9.1.0, cray-libsci/26.03.0); `cpe-cuda` only 22.12, 23.03, 23.09. Component versions inside each cpeXXX not checked.
- Build with `export CC=cc CXX=CC FC=ftn F77=ftn F90=ftn`; `./configure --help` / `cmake -LA <src>`; install with `--prefix=` or `-DCMAKE_INSTALL_PREFIX=` into e.g. `/project/ltXXXXXX-YYYY/<software-name>` ("By default on LANTA, your team will be able to read and execute the software you install there, but they will not be able to modify it").
- Run only via Slurm: "Every main application software must run on compute/gpu/memory nodes ... Always use `sbatch <job-script>`. If you run `bash <job-script>` or simply `./<job-script>`, then the script will not get sent to Slurm, it will run on the login node instead!"
- Multi-node: "If more than one nodes are requested, the job script will only get executed on the first requested node. Only srun can launch software processes / run commands across nodes."
- "On LANTA, the srun command MUST be used to launch MPI processes instead of mpirun, mpiexec, and aprun." (`srun -n/--ntasks`, `-c/--cpus-per-task`, `--ntasks-per-node`).
- Template header from the guideline (GPU):
  ```bash
  #!/bin/bash
  #SBATCH -p gpu                 # Partition
  #SBATCH -N 1                   # Number of nodes
  #SBATCH --gpus-per-node=4      # Number of GPU cards per nodes
  #SBATCH --ntasks-per-node=4    # Number of MPI processes per node
  #SBATCH --cpus-per-gpu=16      # Number of CPU cores per GPU cards
  #SBATCH -t 5-00:00:00          # Job runtime limit
  #SBATCH -J <JobName>           # Job name
  #SBATCH -A ltXXXXXX            # Billing account *** {USER EDIT} ***
  ```
  followed by `module load ...`, `export PATH=<software-bin-path>:${PATH}`, `export LD_LIBRARY_PATH=...:${LD_LIBRARY_PATH}`, optional `export PYTHONPATH=...`, then `srun ...`.
- GPU option semantics: "`--gpus-per-node` or `--gpus` will only request GPUs. The GPU will not be specifically bound to a task or process. All tasks on the same node will see the same set of GPU IDs". `--gpus-per-task` / `--ntasks-per-gpu` bind GPUs to tasks (IDs always start from 0 in each task) but "could introduce an intra-node MPI performance drawback" with Cray MPICH. Demo: `salloc -p gpu-devel -N2 --gpus-per-node=4 -t 00:05:00 -J "GPU-ID"`, `srun nvidia-smi -L`, `srun --ntasks-per-node=4 nvidia-smi -L`, `exit`, `myqueue`.
- Slurm upgrade: "on 3 May 2025, Slurm on LANTA is upgraded from 22.05 to 24.05. Now, the `--cpus-per-task` option specified at #SBATCH is also passed and inherited by srun automatically by default."
> Live check 2026-12-15: OUTDATED — Slurm is now **25.05.4** (`sinfo --version`). The `--cpus-per-task` inheritance: not tested (no job).
- Test scripts first on `compute-devel` / `gpu-devel`: "up to 2 hours and at most two nodes. The nodes are almost always available for testing."
> Live check 2026-12-15: 2 hours confirmed (MaxTime 02:00:00, DefaultTime 00:30:00). "At most two nodes" OUTDATED for compute-devel (5 nodes, MaxNodes=UNLIMITED, no QoS); gpu-devel has 2 nodes, so 2 is its physical cap. Availability at the time of the check: compute-devel 5/5 allocated, gpu-devel 1 of 2 idle.
- Runtime env examples: `export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK}`, `MPICH_GPU_SUPPORT_ENABLED=1` (only if needed), `ulimit -s unlimited` (segfault / stack overflow), temp dirs: `module load use-local-tmp` ("TMPDIR (NVME) [Experimental] == Removed automatically when the job is completed"; sets `${TMPDIR}` inside a job) or the "old approach" `export XXX_TMPDIR=/scratch/ltXXXXXX-YYYY/${SLURM_JOBID}`.
> Live check 2026-12-15: confirmed with detail — `use-local-tmp/1.0` errors outside a job ("can only be loaded within a Slurm job"); inside one it sets `TMPDIR=/nvme_mount/tmp/$SLURM_JOB_USER/$SLURM_JOBID` if that exists, else `/tmp/$SLURM_JOB_USER/$SLURM_JOBID`, else errors. `/nvme_mount` is an NVMe-over-TCP drive (`/usr/local/bin/start_nvme.script`, `/etc/nvmeof_nqns`). The frontend's `/etc/nvmeof_nqns` maps 346 node xnames (160 `x1000`, 176 `x1001`, 10 `x3003`, i.e. compute + GPU + memory counts) to NVMe-oF targets, e.g. lanta-g-013 `x1000c2s6b0n0` -> `x1000c2s6b0n0_drive` (an internal address). Size: not checkable from the frontend. Scratch dir names use the account prefix of the project (`/scratch/<project-dir>`).
- Debug "not found" errors on the frontend in a fresh `bash` subshell: `module purge; module load ...; ldd $(which <executable>)`. `command not found` -> PATH wrong; `error while loading shared libraries: libXXX.so` -> LD_LIBRARY_PATH / missing module; `ModuleNotFoundError` -> PYTHONPATH.
- Licensing: "before installing any software, users must examine the conditions of the licensing agreement. Unauthorized software installations are strictly prohibited on ThaiSC's HPC resource." (proposal page).
- Example scripts on the system: `/project/common/Introduction-to-LANTA/firstJob/`, `/project/common/General/check_cpu_binding/`, `/project/common/General/check_gpu_binding/`, `/project/common/EasyBuild` (nano and feh `.eb` demos).
> Live check 2026-12-15: confirmed — all present; `General/` also has `submitCPU.sh`, `submitGPU.sh`; `EasyBuild/` holds `CERN, emacs, feh, nano`. `/project/common/` also has `LLM/` (check_script, env, HF, SFT-example), `Apptainer/template-script.sh`, `Mamba`, `Miniforge3`, `Miniconda` and per-application dirs.
- Subpages: MiniWeather example (CPU on `compute`, GPU on `gpu` with `cuda/12.6` + `craype-accel-nvidia80`, `srun openmp45`), WRF/WRF-Chem/WPS/WRFDA (named in the index only), Intel C/C++ and Fortran compiler flag references (cpeIntel/23.09; SYCL: only target is NVIDIA A100, `SYCL/2023.1.0-cpeIntel-23.09-CUDA-12.0`, `--cuda-gpu-arch=sm_80`).
> Live check 2026-12-15: confirmed — `SYCL/2023.1.0-cpeIntel-23.09-CUDA-12.0`, `WRF/4.7.1-DMSM-cpeCray-25.03`, `WRFchem/4.5.1`, `4.7.1`, `WPS/4.5`, `4.6` modules exist.

### 2.8 Local modules and EasyBuild (updated May 2024)
Step 0 once: define a `localmod` function in `~/.bashrc`:
```bash
LOCALMOD_DIR=$HOME/localmod           # editable; e.g. /project/ltxxxxxx-yyyyyy/localmod to share
mkdir -p ${LOCALMOD_DIR}
cat << Eof >> $HOME/.bashrc
function localmod(){
  export EASYBUILD_PREFIX=${LOCALMOD_DIR}
  module use \${EASYBUILD_PREFIX}/modules/all
  export EASYBUILD_OPTARCH=x86-milan
  echo "*** Import modules at \${EASYBUILD_PREFIX} on LANTA ***"
}
Eof
```
(If pasting directly into `.bashrc`, remove the `\` before `$`; re-login or `source $HOME/.bashrc`.) Project members use your modules with `module use /project/ltxxxxxx-yyyyyy/localmod/modules/all`.
Install:
```bash
module purge
localmod
module load EasyBuild/4.7.0          # "Only EasyBuild/4.7.0 recognizes the CPE toolchains (cpeXXX) at the moment."
eb --show-config
# get .eb, rename to <software>-<version>-<cpeToolchain>-<ver>.eb ; edit toolchain = {'name': 'cpeCray', 'version': '23.03'} and dependencies
eb -D --robot-paths=$(pwd) <the-eb-file>.eb                                   # dry run
eb -r --robot-paths=$(pwd) --parallel=1 --trace --tmpdir=$(pwd) <the-eb-file>.eb
module --ignore-cache avail
```
> Live check 2026-12-15: OUTDATED in part — EasyBuild 4.7.0, 4.9.4 and 5.2.0 exist, default **5.2.0**, so `module load EasyBuild` without a version no longer gives 4.7.0. Whether only 4.7.0 still recognises the cpeXXX toolchains: not checked.
"`--parallel=N` where N<8 is essential since the default 128 would put a burden on the frontend node, prompting admins to kill your process." In job scripts: `source $HOME/.bashrc`, `localmod`, `module purge`, `module load <your-local-module>`, `srun -c${SLURM_CPUS_PER_TASK} <software-command>`. Dependency forms: `('<name>','<ver>','', SYSTEM)`, `('cray-<name>/<version>', EXTERNAL_MODULE)`.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582317, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582209, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582361, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/542900225, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/542998529

---------------------------------------------------------------------------------------------------------------------------------

## 3. Apptainer (Singularity). Thai pages, translated

Overview (index page): Apptainer (formerly Singularity) lets you build containers on your own machine and run them on the HPC cluster; a container is a single file. The series has five articles: download (pull), install via WSL2, build, run a Python script, run training.

### 3.1 Load
```bash
ml av Apptainer                 # Apptainer/1.1.6   (only/default version)
ml Apptainer/1.1.6              # (or: module load Apptainer/1.1.6 in a job)
```
> Live check 2026-12-15: confirmed — only `Apptainer/1.1.6` (default); `apptainer --version` -> `apptainer version 1.1.6-1.el8`. Pull/build not run (forbidden here). `/project/common/Apptainer/template-script.sh` exists.
Note: pull/build are run on the frontend in the pages and are on the policy's permitted list ("Building and downloading images through the Singularity/Apptainer command"). The overview recommends the transfer node for pulling container images.

### 3.2 Pull / download
```bash
apptainer pull [pull options] [output file] <URI>
export APPTAINER_CACHEDIR=/scratch/yourproject/username/.apptainer     # recommended BEFORE pulling:
export APPTAINER_TMPDIR=/scratch/yourproject/username/.apptainer       # "to prevent /home/username from filling up"

apptainer pull alpine.sif library://alpine:latest
apptainer pull tensorflow.sif docker://tensorflow/tensorflow:latest-gpu
apptainer pull pytorch.sif docker://nvcr.io/nvidia/pytorch:24.05-py3        # NVIDIA NGC
apptainer pull apptainer-images.sif shub://vsoch/apptainer-images
apptainer pull --arch arm --arch-variant 6 alpine.sif docker://alpine:latest
apptainer build tensorflow.sif docker://tensorflow/tensorflow:latest         # build also downloads from Docker Hub
wget https://data.broadinstitute.org/Trinity/TRINITY_SINGULARITY/trinityrnaseq.v2.15.1.simg
```
URIs: `library://user/collection/container[:tag]`, `docker://user/image:tag`, `shub://user/image:tag`. Options: `--arch string` (default amd64), `--arch-variant string`, `--dir string`, `-F, --force` (overwrite), `--library string`. Popular sources: Docker Hub (https://hub.docker.com/), NVIDIA NGC (https://catalog.ngc.nvidia.com/containers).

### 3.3 Build (on your own machine, or on LANTA)
Sandbox route (TensorFlow-GPU 2.17.0 + OpenCV example):
```bash
apptainer pull original_tensorflow-gpu.sif docker://tensorflow/tensorflow:2.17.0-gpu
apptainer build --sandbox tensorflow_sandbox original_tensorflow-gpu.sif
apptainer shell --writable tensorflow_sandbox
#   inside: apt-get -y update ; apt-get -y install libgl-dev ; pip install --upgrade pip ; pip install opencv-python ; exit
apptainer build modified_tensorflow-gpu.sif tensorflow_sandbox
```
Definition-file route:
```
Bootstrap: docker
From: tensorflow/tensorflow:2.17.0-gpu
%post
    apt-get -y update
    apt-get -y install libgl-dev
    pip install --upgrade pip
    pip install opencv-python
```
```bash
apptainer build tensorflow-gpu_OpenCV.sif AddOpenCV.def
```
Whether `--fakeroot` or root is needed for `apptainer shell --writable` / `%post` on LANTA: not stated in the guide (the pages build on the user's own machine under WSL2/Ubuntu, using `sudo` for apt).

### 3.4 Run with GPUs (`--nv`) and bind paths (`-B`)
Compute node:
```bash
#!/bin/bash
#SBATCH -p compute
#SBATCH -N 1 -c 128
#SBATCH --ntasks-per-node=1
#SBATCH -t 120:00:00
#SBATCH -A ltxxxxxx
#SBATCH -J JOBNAME
module load Apptainer/1.1.6
apptainer exec -B $PWD:$PWD file.sif python3 file.py
```
GPU node:
```bash
#!/bin/bash
#SBATCH -p gpu
#SBATCH -N 1 -c 16
#SBATCH --gpus-per-node=4
#SBATCH --ntasks-per-node=4
#SBATCH -t 120:00:00
#SBATCH -A ltxxxxxx
#SBATCH -J JOBNAME
module load Apptainer/1.1.6
apptainer exec --nv -B $PWD:$PWD file.sif python3 file.py
```
- `--nv` enables the GPU. `-B $PWD:$PWD` binds the directory the job was submitted from ("Path of the container file and Python script is the path used to submit the job to Slurm").
- `--ntasks-per-node` normally equals the number of GPUs; `--gpus-per-node=N`: 1 GPU `--gpus-per-node=1 --ntasks-per-node=1`; 2 GPUs `=2/=2`; 4 GPUs `=4/=4`. Compute-node sizes: full node `-c 128`, half `-c 64`, quarter `-c 32`.
- Jupyter in a container: `apptainer exec --nv -B $PWD:$PWD file.sif jupyter notebook --no-browser --port $port --notebook-dir=$(pwd) --ip=$node` (same SSH-tunnel script as Mamba). The log shows `INFO: underlay of /usr/bin/nvidia-smi required more than 50 (601) bind mounts` (informational).

### 3.5 Run training (TensorFlow MNIST example)
Compute nodes have no internet, so data is downloaded first on the login node inside the container, then the job runs:
```bash
apptainer pull tensorflow_2.17.0-gpu.sif docker://tensorflow/tensorflow:2.17.0-gpu
apptainer exec -B $PWD:$PWD tensorflow_2.17.0-gpu.sif python Setup.py     # downloads Fashion-MNIST, saves mnist_data.npy
sbatch Submit.sh          # Submit.sh: gpu partition script above, ending: apptainer exec --nv -B $PWD:$PWD tensorflow_2.17.0-gpu.sif python3 MNIST.py
```
`MNIST.py` loads the pre-downloaded `mnist_data.npy` (uses `tf.distribute.MirroredStrategy()`).

### 3.6 WSL2 note (install Apptainer on Windows 10/11, for building images locally)
```text
# Command Prompt "Run as administrator"
wsl --install                      # set Ubuntu username/password; then: exit
wsl --list --verbose               # WSL VERSION must be 2
wsl                                # enter Ubuntu
sudo add-apt-repository -y ppa:apptainer/ppa
sudo apt update
sudo apt install -y apptainer
apptainer --version                # success if a version prints
```
`sudo` asks for the password set when creating Ubuntu.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/502956036 (index), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/451117059 (pull), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/451510274 (build), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/455049218 (run Python, Thai), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/246775809 (run Python, English), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/502398986 (training), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/506855444 (WSL2), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/299237377 (Jupyter)

---------------------------------------------------------------------------------------------------------------------------------

## 4. Jobs (Slurm)

### 4.1 Partitions, limits, SHr rates
`sinfo` example from the guide:
```
PARTITION     AVAIL  TIMELIMIT  NODES  STATE NODELIST
compute*         up 5-00:00:00     32  alloc lanta-c-[001-032]
...
compute-devel    up    2:00:00      2   idle lanta-c-[159-160]
gpu              up 5-00:00:00     96  alloc lanta-g-[001-096]
gpu-devel        up    2:00:00      2   idle lanta-g-[175-176]
memory           up 5-00:00:00     10   idle lanta-m-[001-010]
```
> Live check 2026-12-15: OUTDATED — live `sinfo -s`: compute* 5-00:00:00 lanta-c-[001-155]; compute-limited 1-00:00:00 lanta-c-[001-155]; compute-devel 2:00:00 lanta-c-[156-160]; compute-long 10-00:00:00 lanta-c-[141-142]; gpu 5-00:00:00 lanta-g-[001-174]; gpu-limited 1-00:00:00 lanta-g-[032-174]; gpu-devel 2:00:00 lanta-g-[175-176]; memory 5-00:00:00 lanta-m-[001-010]; memory-limited 2-00:00:00 lanta-m-[007-008]; memory-long 10-00:00:00 lanta-m-[009-010]. Partitions overlap (the -limited and -long ones share nodes with the main ones).
- Partitions named in the guide: `compute` (default, marked `*`), `compute-devel`, `memory`, `gpu`, `gpu-devel`. Max time limit 5 days (`5-00:00:00`; sample scripts' `-t 120:00:00` = 5 days) on compute/gpu/memory, 2 hours on the `-devel` partitions ("up to 2 hours and at most two nodes").
> Live check 2026-12-15: the five exist with those MaxTimes (confirmed); `compute` is still the default. OUTDATED as a complete list: five more partitions exist (above). DefaultTime when `-t` is omitted: 06:00:00 on compute/gpu/memory and the -limited ones, 00:30:00 on -devel, 5-00:00:00 on -long. "At most two nodes" on -devel: see 2.7 (compute-devel 5 nodes, no cap).
- A partition named `gpu-limited` is NOT mentioned anywhere in the guide. The DDP page says "The LANTA-HPC cluster has only 2 partitions with GPU i.e. gpu and gpu-devel".
> Live check 2026-12-15: OUTDATED — `gpu-limited` exists: 143 nodes lanta-g-[032-174], MaxTime 1 day, MaxNodes 4, `TRESBillingWeights=CPU=0.0,GRES/gpu=0.0` (free), `QoS=N/A` (unlike compute-limited/memory-limited, which carry QoS `limitedqueue`, 5 running jobs per account). motd 2025-10-02 announced the three -limited partitions as free "until October 25, 2025 or until usage limit are reached"; still free on 2026-12-15.
- DDP page node counts: `-N` for gpu "from 1 to 176" (the number of GPU nodes), `-N 2` max for gpu-devel; `-c` for all GPU nodes is 16 (64 cores / 4 GPUs); `--ntasks-per-node` 1 to 4.
> Live check 2026-12-15: OUTDATED for `gpu` (174 nodes, MaxNodes UNLIMITED; the per-account cap gres/gpu=160 limits one account to 40 full nodes in use). gpu-devel 2 nodes and 64 cores / 4 A100 per node confirmed.
- SHr conversion ("SHr per node hour for each partition. If not requested for full node, SHr will be charged only for requested resources in the ratio"):

| partition | SHr per node-hour |
|---|---|
| compute-devel | 1 |
| compute | 1 |
| memory | 4 |
| gpu-devel | 3 |
| gpu | 3 |

> Live check 2026-12-15: confirmed from `TRESBillingWeights` with `PriorityFlags=MAX_TRES` and SHr = billing-minutes/7680: compute and compute-devel `CPU=1.0` (128 x 60 / 7680 = 1); gpu and gpu-devel `CPU=6.0,GRES/gpu=96.0,mem=0.75G` (full node 64x6 = 4x96 = 384 -> 3); memory `CPU=4,mem=.128G` (128x4 = 512 -> 4; all 4114500 MB of RAM would be ~514 -> ~4.02). Not in the table: compute-long 1, memory-long 4, compute-/gpu-/memory-limited 0.
- "SHr is service unit hour which is equivalent to 1 hour of a compute node (128 CPU cores)."
> Live check 2026-12-15: confirmed — a project QoS of 108 SHr holds `GrpTRESMins=billing=829440` = 108 SHr x 7680, and `sbalance` shows Allocation 108.00 SHr.
- Submission check (QOSGrpBillingMinutes FAQ): Slurm needs enough SHr for the whole request at submit time. "if you specify 1 GPU node 4 GPU cards (`-p gpu -N 1 --gpus=4`) for a duration of 1 day (`-t 24:00:00`), there must be more than 72 SHr (3 x 24) in the account to avoid getting into the QOSGrpBillingMinutes state. Therefore, it is essential to adjust the resource usage walltime limit appropriately for each job."
> Live check 2026-12-15: consistent — `AccountingStorageEnforce = associations,limits,safe` ("safe" is what refuses a job the remaining GrpTRESMins cannot cover). Not tested with a job.
- Account/project limits (MaxCpuPerAccount, MaxJobPerAccount): the numeric values are not stated; max array index is "1001 on Lanta" (job array page).
> Live check 2026-12-15: new values — each project QoS (named like the account) has MaxTRESPA `cpu=5120,gres/gpu=160` and MaxJobsPA 256; QoS `limitedqueue` MaxJobsPA 5; QoS `longqueue` MaxTRES `cpu=128,node=1` per job, MaxJobsPA 1. `MaxArraySize = 1001` confirmed (so the highest index is 1000). MaxJobCount 11000.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/260636673 (sinfo), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/311984129 (SHr table), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/266469425, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/239075329

### 4.2 First job (the guide's exact steps)
```bash
cd
cp -r /project/common/Introduction-to-LANTA/firstJob/ .
cd firstJob/
vi submit.sh          # change lt123456 (line 7) to your project ID
sbatch submit.sh
myqueue
cat slurm-[xxxxxx].out        # jobID
```
```bash
#!/bin/bash -l
#SBATCH -p compute                 #specify partition
#SBATCH -N 1                       #specify number of nodes
#SBATCH --cpus-per-task=1          #specify number of cpus
#SBATCH -t 1:00:00                 #job time limit <hr:min:sec>
#SBATCH -J fisrtjob                #job name
#SBATCH -A lt123456                #specify your account ID

echo "Welcome to LANTA"
echo "use 'myqueue' command to check job status"
sleep 60
```
> Live check 2026-12-15: confirmed — `/project/common/Introduction-to-LANTA/firstJob/submit.sh` is exactly this (account line `lt123456`, typo `fisrtjob` included). `myqueue` exists only as a login-shell alias `squeue -u $USER`.

Quick Start's six steps: prepare inputs/scripts; check resources with `sinfo`; prepare `submit.sh`; `sbatch submit.sh`; check status with `myqueue`; check outputs. "For a production run, working on project directory is highly suggested." Useful scripts live in `/project/common/`.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/267583491, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/447021064

### 4.3 sbatch templates for GPU jobs, as given, with every `#SBATCH` option they use
Required in every template: `-p` (partition), `-N`, `-t`, `-A <project>` (account/billing). Slurm output default is `slurm-<jobid>.out` in the submission directory (first-job page). The guide does not state which options are mandatory vs optional beyond the templates; `-A` is "specify your account ID" / "Billing account *** {USER EDIT} ***".
> Live check 2026-12-15: `-A` format: OUTDATED in that accounts are not only `ltxxxxxx` (e.g. `pc7xxxxx`; association and default QoS carry the account's name). If `-p` is omitted the job goes to `compute` (Default=YES); if `-t` is omitted it gets the partition's DefaultTime (6 h on gpu). Unset memory gets DefMemPerCPU (gpu 7600 MB per CPU, so `-c 16` = 118.75 GB, which bills 0.75/GB). Which options are mandatory: not checkable without submitting.

Full GPU node (4 A100), Python via Mamba/uv/cray-python/Apptainer (identical header):
```bash
#!/bin/bash
#SBATCH -p gpu                      # Specify partition [Compute/Memory/GPU]
#SBATCH -N 1 -c 16                  # Specify number of nodes and processors per task
#SBATCH --gpus-per-node=4           # Specify number of GPUs per node
#SBATCH --ntasks-per-node=4         # Specify number of tasks per node
#SBATCH -t 120:00:00                # Specify maximum time limit (hour: minute: second)
#SBATCH -A ltxxxxxx                 # Specify project name
#SBATCH -J JOBNAME                  # Specify job name
module load Mamba/23.11.0-0         # (or: module load cray-python/3.9.13.1 + source venv ; or source /path-to-.venv/bin/activate ; or module load Apptainer/1.1.6)
conda activate tensorflow-2.12.1
python3 file.py
```
Sizing rules printed under it: 1 GPU `--gpus-per-node=1 --ntasks-per-node=1`; 2 GPUs `=2 / =2`; 4 GPUs `=4 / =4`. Compute node: full `-c 128`, half `-c 64`, quarter `-c 32`.

Other GPU variants in the guide:
```bash
# DataParallel page (4 tasks, 1 GPU each)
#SBATCH -p gpu
#SBATCH -N 1 -c 16
#SBATCH --gpus-per-task=1
#SBATCH --ntasks-per-node=4

# DDP page (2 nodes, 8 GPUs)
#SBATCH -p gpu
#SBATCH -N 2 -c 16
#SBATCH --ntasks-per-node=4
#SBATCH --gpus=8

# Software-guideline template
#SBATCH -p gpu
#SBATCH -N 1
#SBATCH --gpus-per-node=4
#SBATCH --ntasks-per-node=4
#SBATCH --cpus-per-gpu=16
#SBATCH -t 5-00:00:00

# MiniWeather GPU
#SBATCH -p gpu
#SBATCH -N 1
#SBATCH --gpus-per-node=1
#SBATCH --ntasks-per-gpu=1
#SBATCH --cpus-per-gpu=16
#SBATCH -t 02:00:00
```
Memory-node and 1-GPU-only templates are not given as separate templates (the 1/2/4 GPU rule above is the only guidance). Options seen across the pages: `-p`, `-N`, `-c`/`--cpus-per-task`, `--cpus-per-gpu`, `--ntasks-per-node`, `--ntasks-per-gpu`, `--gpus-per-node`, `--gpus`, `--gpus-per-task`, `-t`, `-A`, `-J`, `--array`, `--output`, `--error`, `-D/--chdir`.

Jupyter on a compute/GPU node (2 h, SSH tunnel): script prints `ssh -L $port:$node:$port $USER@lanta.nstda.or.th -i id_rsa` and `http://localhost:${port}/?token=...`; start with `jupyter notebook --no-browser --port $port --notebook-dir=$(pwd) --ip=$node` after `unset XDG_RUNTIME_DIR; if [ "$SLURM_JOBTMP" != "" ]; then export XDG_RUNTIME_DIR=$SLURM_JOBTMP; fi`, `port=$(shuf -i 6000-9999 -n 1)`, `node=$(hostname -s)`. Run `sbatch script.sh`, read `slurm-xxxxx.out`, run the printed `ssh -L` command locally, open the printed URL, and when done close the browser and `scancel JOBID` (the job keeps burning SHr otherwise).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/264929309, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/317292545, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/1728446480, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/246775809, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/238419982, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/239075329, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582209, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582361, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/246546443

### 4.4 Interactive sessions
Command: `sinteract` (a LANTA wrapper). "sinteract is only available on lanta.nstda.or.th; It is NOT available on transfer.lanta.nstda.or.th".
- It first asks which account to charge (interactive numbered menu `[1] lt200190 ... [q] Quit`; "Please type a selection:"), then runs an `srun`:
  ```
  No account specified. Please select account to charge from:
    [1] lt200190  [2] lt200191  [3] lt200192   [q] Quit
  Please type a selection: 2
  Running interactive job using lt200191 account
  srun: job 917751 queued and waiting for resources
  srun: job 917751 has been allocated resources
  ```
> Live check 2026-12-15: confirmed — `sinteract` is `/usr/local/bin/sinteract` -> `/lustrefs/disk/utils/scripts/sinteract/sinteract` (v0.10.0, 2024-07-08); without `-A` it lists the user's associations from `sacctmgr` and reads a choice. Not run.
- A flag to pass the account non-interactively is NOT stated in the guide.
> Live check 2026-12-15: OUTDATED — `sinteract -A <account>` (also listed in `sinteract --help`) skips the menu.
- Default: "sinteract will allocate a 1 CPU core on compute-devel partition for 30 minutes."
> Live check 2026-12-15: confirmed — the script defaults to partition `compute-devel` (env `SLURM_INTERACTIVE_PARTITION`) and runs `srun --pty -p <part> -A <acct> <args> bash`; the 30 min is compute-devel's DefaultTime. With `-p gpu` and no `-t` the time would be gpu's DefaultTime, **6 h** (billed as such if left open).
- Options: `-p, --partition`, `-G, --gpus` ("Must be specified if GPU(s) are required"), `-c, --cpus-per-task`, `-t` (HH:MM:SS), `-X` (X11 forwarding; needs an SSH session that allows X11 and an X server on your machine).
> Live check 2026-12-15: confirmed — the script handles `-A`, `-p`, `-v`, `-X` (adds `--x11`), `-h`, `-V` itself and passes every other argument (`-G`, `-c`, `-t`, ...) to `srun` unchanged.
- Examples from the page:
  ```bash
  sinteract -c 4 -X                              # compute node, 4 cores, 30 min default, X11
  sinteract -p compute -c 32 -t 3:00:00
  sinteract -p gpu -c 16 -G 1 -t 01:00:00        # one GPU for an hour
  sinteract -p gpu -c 64 -G 4 -t 04:00:00        # four GPUs for 4 hours
  ```
- End the session: `exit`. Check where you are: `hostname -A` (`login[xx]` = frontend; `lanta-c-[xxx]` compute; `lanta-m-[xxx]` memory; `lanta-g-[xxx]` GPU). Host codes: frontend starts `x300...`, compute node `x100...`.
> Live check 2026-12-15: confirmed — frontend `hostname -A` -> `login02 login02 x3002c0s9b0n0.loginNET.lanta.nstda.or.th`; scontrol NodeHostName: lanta-c-001 = `x1000c0s0b0n0`, lanta-g-013 = `x1000c2s6b0n0` (GPU nodes are `x100...` too), lanta-m-001 = `x3003c0s1b0n0` (memory nodes are `x3003...`, so "x300" is not only the frontend).
- The guide does NOT document `salloc` / `srun --pty` as the interactive method. `salloc` and `srun` do appear: `salloc -p gpu-devel -N2 --gpus-per-node=4 -t 00:05:00 -J "GPU-ID"` (software guideline, then `exit` to release and `myqueue` to confirm) and `srun -p gpu -N 1 --gpus=1 python -c "..."` (cuda-compat page, run directly from the frontend).
- Interactive sessions bill like any job (partition rate in 4.1); that statement is an inference from "SHr per node hour", not worded on the page.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/507150345, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/383582209, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/1730281478

### 4.5 Job arrays
```bash
#SBATCH --array=0-9                 # or: sbatch --array=0-9 submit.sh   -> 10 independent jobs
#SBATCH --array=0-9%2               # at most 2 running at once
#SBATCH --output=test.%A_%a.out     # %A master job id, %a task id
#SBATCH --error=test.%A_%a.err
./myapp.sh $SLURM_ARRAY_TASK_ID >> output.txt
scancel 368875_3                    # one task
scancel 368875_[1-3]                # a range
scancel 368875                      # the whole array
```
"The minimum index value is zero and the maximum value is a Slurm configuration parameter (i.e. 1001 on Lanta)." All tasks use the same resources as the `#SBATCH` lines. `myqueue` lists `<JOBID>_1 ... <JOBID>_5`. The page's batch-of-files example: `--array=1-10`, `SIZE=50`, `IDXBEG=$(( SLURM_ARRAY_TASK_ID * SIZE ))`, `sed -n ${IDX}p files.txt`. (The page's example header has a typo `#SBATCH -j test`; `-J` is the job-name option.)
> Live check 2026-12-15: confirmed — `MaxArraySize = 1001` (Slurm meaning: indices 0..1000).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/313032705

### 4.6 Checking job status (LANTA wrappers)
```bash
myqueue            # wrapper over squeue: JOBID PARTITION NAME USER ST TIME NODES NODELIST(REASON); ST = R running, PD pending
sinfo              # partitions, TIMELIMIT, node STATE idle/alloc/mix (and down/maint)
sbill              # SHr per job (section 4.8); frontend only
sbalance           # remaining SHr (section 4.9)
myquota            # storage (section 6)
sinteract          # interactive (4.4)
```
> Live check 2026-12-15: confirmed with one correction — `sbill`, `sbalance`, `myquota`, `sinteract` are in `/usr/local/bin` (sbill, sinteract -> `/lustrefs/disk/utils/scripts/...`; myquota -> `/lustrefs/disk/utils/lustre-utils/myquota`; sbalance is a Python script). `myqueue` is NOT a program: it is `alias myqueue='squeue -u $USER'` in `/etc/profile.d/zzz-global-aliases.sh`, so it works only in a login shell (use `squeue -u $USER` in scripts). `sacct` is also available (`/usr/bin/sacct`).
`squeue` is also named on the DDP page ("check the queue density with the squeue command").

Pending reasons the guide explains (column NODELIST(REASON)):
- `Resources`: first in the queue; runs automatically when resources free up.
- `Priority`: queued behind jobs with the "Resources" status.
- `QOSGrpBillingMinutes`: "the job has not entered the queuing system because there are not enough service units hour (SHr) available for the job to run (check with sbalance)". Remaining SHr must cover the FULL request (see the 72 SHr example above). Fix by shortening `-t` or topping up SHr (https://thaisc.io/access-to-hpc/pricing; request manual https://thaisc.atlassian.net/wiki/x/_AKEFw).
- `PartitionTimeLimit`: `-t` exceeds the partition's maximum; "you must cancel the job (scancel), modify the script (-t), and submit the job again". Maximums via `sinfo`.
- `MaxCpuPerAccount`: CPU/core count exceeds policy; clears when running cores drop.
- `MaxJobPerAccount`: job count exceeds policy; clears when running jobs drop.
- `ReqNodeNotAvail, Reserved for maintenance`: nodes are down or in maintenance; `sinfo` shows `down` or `maint`; "no further action is required. Your job(s) will be automatically run when node(s) are back in service."
  > Live check 2026-12-15: reasons not checkable without a job. Reservations now: 4 node-level `MAINT,SPEC_NODES` reservations of 10 days (thaisc_496 lanta-c-[017-020] 12-19..12-29; thaisc_497 lanta-g-009 active 12-15..12-25; thaisc_498 lanta-g-[015-016] 12-17..12-27; thaisc_499 lanta-g-[007-008] 12-18..12-28); no cluster-wide one, so the FAQ case below applies only to a job that asks for those nodes.
  - FAQ case: LANTA is NOT in maintenance (sinfo shows `up`) but the job still pends with that reason. "Cancel the job(s) [scancel <jobID>]. Reduce walltime limit (-t) in your submission script and resubmit." The submit time plus walltime must not pass the start of maintenance; example: maintenance 12 April 2024 08:00, submitted 8 April 2024 17:00, walltime must be "less than 3-15:00:00". Reason: "To ensure a smooth maintenance process, Slurm clears all running jobs. As a result, it restricts job submissions that would extend beyond the maintenance period."

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/266469425, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/674004993, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/260636673

### 4.7 Cancel
```bash
scancel [jobID]
```
Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/267092005

### 4.8 Spent SHr per job: `sbill`
"sbill command is only available in LANTA login/frontend node (lanta.nstda.or.th). It is NOT available in transfer node." Default: jobs that ran on the current day; output updated in real time.
```
  JobID    JobName   Account Partition NCPUS NGPUS  Elapsed     State   SHr
 970527 GROMACS_4G  lt200199       gpu    64     4 00:00:10    FAILED 0.008
 970530 GROMACS_1G  lt200199       gpu    16     1 00:00:31   RUNNING 0.006
Total SHr spent / Total CPU-core-hour granted / Total GPU-card-hour granted / Total displayed/filtered jobs
```
```bash
sbill -j [jobID]                          # one or more, comma-separated e.g. 970524,970524
sbill -S [MM/DD/YY] -E [MM/DD/YY]         # jobs that start after -S and before -E (long periods are slow); use --trim for exact week/month totals; sbill --helptruncate
sbill -A [account]                        # per project account, e.g. lt200199
sbill -o default,SHrPerHour -j [jobID]    # SHr per hour of a given job
sbill -l ;  sbill --help
```
> Live check 2026-12-15: `sbill` 1.5.2 (21-May-2025), "Accounting start on 2024-02-01", "IMPORTANT: Net results from 'sbalance' always takes precedence over that of 'sbill'". Confirmed: `-j`, `-A`, `-l`, `--help`, `-o`/`--format` (field `SHrPerHour` exists in `--helpformat`), `-T/--trim/--truncate`, `--helptrim/--helptruncate`, default window today 00:00 to now. OUTDATED: `-S` = "jobs that **end** after this time point", `-E` = "jobs that **start** before this time point" (guide: start after / before); time formats `YYYY-MM-DD[THH:MM[:SS]]`, `MM/DD[/YY]-HH:MM[:SS]`, `MMDD[YY]`, `MM/DD[/YY]`, `MM.DD[.YY]`, `now[{+|-}count unit]`. New options: `--name`, `-a/--allusers`, `-u`, `-p`, `-w`, `--reservation`, `--state`, `-N`, `-C`, `-G`, `--ram`, `--range`, `--runtime`, `--waittime`, `-H/--histogram`, `--timeseries`, `-X/--summary`, `--sum-by-account`, `--sum-by-user`, `--to_csv`, `--csv_sep`, `-V`, `--units`, `--scientific`; `SBILL_FORMAT` env sets the default fields. Frontend-only: not checkable (no transfer-node login). Plain `sbill` with no job today prints `*** No (associated) jobs to be displayed ***`.
Note the example rates match the SHr table: a 4-GPU job on `gpu` at 64 cores for 10 s = 0.008 SHr (3 SHr/node-hour x 10/3600).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/557776898

### 4.9 Remaining resources: `sbalance`
```
Account    Descr   Remaining(%)  Allocation(SHr)   Remaining(SHr)        Used(SHr)
lt123456  myproj        98.94%         26041.67         25764.53           277.14
```
```bash
sbalance        # per project: allocation, remaining, used
sbalance -d     # per user within each project (Used(%), Used(SHr), Total)
sbalance -c     # estimated remaining node-hours for compute   (-c/-m/-g = compute/memory/gpu)
sbalance -m
sbalance -g     # columns: Allocation(SHr) Used(SHr) Remaining(SHr) "GPU (Estimated)" Remain(Node-Hr)   e.g. 198028.81 SHr -> 56579.66 node-hours
```
Other `sbalance` options: not stated in the guide (use the command's own help). Example `-g` ratio 198028.81 / 56579.66 = 3.5 SHr per estimated node-hour (page does not explain the ratio; (inference) the estimate may use a blended rate).
> Live check 2026-12-15: `sbalance` 0.2.3 (slurm 25.05.4). OUTDATED column order — live: `Account Descr Remaining(%) Allocation(SHr) Used(SHr) Remaining(SHr)` (e.g. `<project> <descr> 100.00% 108.00 0.00 108.00` for a new 108-SHr project). `-g` adds `GPU (Estimated) Remain(Node-Hr)` = 36.00 for 108 SHr, i.e. **3.0** SHr per node-hour (the sample's 3.5 does not hold now). Options from `--help`: `-X/--exact` (use sacct), `-d/--detail` (per user, implies -X), `-S/--start`, `--output FILE`, `-o/--format`, `--estimate {compute,gpu,memory}`, `-c`, `-g`, `-m`, `--output-format {table,csv,json}` / `--csv` / `--table` / `--json`, `-v`, `-V`. `sbalance -c` -> `Compute (Estimated) Remain(Node-Hr)` 108.00 (1.0 SHr per node-hour, confirmed); `sbalance -m` -> `Memory (Estimated) Remaining(Hr)` 27.00 (4.0, confirmed); `sbalance -d` -> columns `Account User Used(%) Used(SHr)` (no rows yet, so the guide's `Total` column was not seen).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/311984129, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/447021064

### 4.10 Checking LANTA status
`sinfo` (columns PARTITION, AVAIL `up`/`down`, TIMELIMIT, NODES, STATE `idle`/`alloc`/`mix`, NODELIST). `squeue` for queue density. A web status page / announcements channel: not stated in the guide.
> Live check 2026-12-15: confirmed (all partitions `up`). New: the login motd carries announcements (partition changes of 2025-06-12 and 2025-10-02) and names Facebook `@thaisupercomputer` as the announcement channel; `scontrol show reservation` shows maintenance windows.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/260636673

---------------------------------------------------------------------------------------------------------------------------------

## 5. Multi-GPU PyTorch (DP, DDP). Launch lines and env vars

The guide uses Slurm `srun` as the launcher. `torchrun` is not mentioned anywhere in the guide. mpirun/mpiexec/aprun must not be used for MPI ("srun MUST be used").

### 5.1 DataParallel (DP), single node, single process
- Python: `device = torch.device("cuda:0" ...)`, `if torch.cuda.device_count() > 1: model = nn.DataParallel(model)`, `model.to(device)`. On a GPU node it prints `Let's use 4 GPUs!` and splits each batch (30 -> 8,8,8,6).
- Header used (note `--gpus-per-task`):
  ```bash
  #SBATCH -p gpu
  #SBATCH -N 1 -c 16
  #SBATCH --gpus-per-task=1
  #SBATCH --ntasks-per-node=4
  #SBATCH -t 120:00:00
  #SBATCH -A ltxxxxxx
  #SBATCH -J JOBNAME
  module load Mamba/23.11.0-0
  conda activate pytorch-2.2.2        # env shipped with the Mamba module (torch 2.2.2+cu118)
  python3 basic-multi-gpu-pytorch.py
  ```
  > Live check 2026-12-15: confirmed — `pytorch-2.2.2` is still in `Mamba/23.11.0-0/envs`; the torch build inside was not checked (no python run). Newer: `Miniforge3/25.3.0-3/envs/pytorch-2.8.0`.
- A compute-node run falls back to CPU (`cuda available? : False`, device count 0).

### 5.2 DistributedDataParallel (DDP), 1 or more nodes
"We should use DistributedDataParallel. In general, it is more powerful than DataParallel."
```bash
#!/bin/bash
#SBATCH -p gpu
#SBATCH -N 2 -c 16
#SBATCH --ntasks-per-node=4
#SBATCH --gpus=8
#SBATCH -t 120:00:00
#SBATCH -A ltxxxxxx
#SBATCH -J JOBNAME

module load Mamba/23.11.0-0
conda activate pytorch-2.2.2

export MASTER_PORT=$(expr 10000 + $(echo -n $SLURM_JOBID | tail -c 4))
echo "MASTER_PORT="$MASTER_PORT
export WORLD_SIZE=8   # should be obtained from $(($SLURM_NNODES * $SLURM_NTASKS_PER_NODE))
echo "WORLD_SIZE="$WORLD_SIZE
master_addr=$(scontrol show hostnames "$SLURM_JOB_NODELIST" | head -n 1)
export MASTER_ADDR=$master_addr
echo "MASTER_ADDR="$MASTER_ADDR

srun python DDP.py
```
Python side:
```python
rank          = int(os.environ["SLURM_PROCID"])
world_size    = int(os.environ["WORLD_SIZE"])
gpus_per_node = int(os.environ["SLURM_GPUS_ON_NODE"])
assert gpus_per_node == torch.cuda.device_count()
dist.init_process_group("nccl", rank=rank, world_size=world_size)
local_rank = rank - gpus_per_node * (rank // gpus_per_node)
torch.cuda.set_device(local_rank)
model = Net().to(local_rank)
ddp_model = DDP(model, device_ids=[local_rank])
sampler = torch.utils.data.distributed.DistributedSampler(dataset, num_replicas=world_size, rank=rank)
loader = DataLoader(dataset, batch_size=..., sampler=sampler, num_workers=int(os.environ["SLURM_CPUS_PER_TASK"]), pin_memory=True)
```
- Env vars used: `MASTER_PORT` (10000 + last 4 digits of `SLURM_JOBID`), `MASTER_ADDR` (first hostname from `scontrol show hostnames "$SLURM_JOB_NODELIST"`), `WORLD_SIZE` (nodes x tasks-per-node; hard-coded 8 in the script), `SLURM_PROCID` (rank 0..N-1), `SLURM_GPUS_ON_NODE`, `SLURM_CPUS_PER_TASK`, `SLURM_JOBID`, `SLURM_JOB_NODELIST`, `SLURM_NNODES`, `SLURM_NTASKS_PER_NODE`.
- Layout rule: one task per GPU; `-c 16` (all GPU nodes: 64 cores / 4 GPUs); `--gpus` = total = nodes x ntasks-per-node; use all GPUs and all CPUs per task "for optimal performance". Larger GPU counts "will increase your queue time"; check `squeue` / `sinfo`.
- "Be sure to pre-download the data on the frontend node before you run it" (compute nodes have no internet): run the dataset download (`datasets.MNIST('data', train=True, download=True, ...)`) in an interactive Python on the frontend, then the job uses `download=False`.
- Example output: 2 nodes x 4 GPUs = 8 ranks on hosts like `x1000c2s6b0n0` / `x1000c2s7b0n1`, `MASTER_ADDR=lanta-g-013`.
> Live check 2026-12-15 (section 5): launch lines and env vars not checkable without a job. The layout facts (64 cores, 4 A100 per GPU node, so `-c 16`) are confirmed by scontrol; `--gpus` above 160 per account would hit the project QoS cap `gres/gpu=160`.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/238419982 (DP), https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/239075329 (DDP)

---------------------------------------------------------------------------------------------------------------------------------

## 6. Storage

| system | size | path | detail / policy (quoted) |
|---|---|---|---|
| user home | 100 GB | `$HOME` | "Personal storage space for each user" ("landing location when logging in") |
| project home | 5 TB (default) | `/project/[projID-shortname]` e.g. `/project/lt200199-espre` | "The main area for running the program, data collection, and results ... shared among users in the same project." |
| scratch | 900 TB (shared by everyone) | `/scratch/[projID-shortname]` | "Fast read & write via read-intensive SSDs ... only for store temporary files generated during the calculation/simulation. This is a shared space for all LANTA users with access limitation at the project level. The data stored in this system will be deleted in 30 days for last access." |

> Live check 2026-12-15: sizes confirmed — home 100G and project 5T (`myquota`), scratch: pool `flash` 963T total (~900 TB) holding `/scratch` (-> `/lustrefs/flash/scratch`, default stripe pool `flash`). Path pattern confirmed: `/project/<project-dir>`, `/scratch/<project-dir>` (both `drwxrws---` root:<project>, SetGID set), home `/home/<user>` -> `/lustrefs/disk/home/<user>`. Scratch is not listed by `myquota`.
- Purge policy: scratch only, "deleted in 30 days for last access" (nothing stated about project/home purging or backups; backups: not stated in the guide).
> Live check 2026-12-15: not checkable from the frontend (no purge notice in `/etc/motd`; no purge job visible).
- Quota command:
  ```bash
  myquota
  ```
  ```
                              Block Quota Limits          Inode Quota Limits
                                 Used       Size         IUsed        Inodes
  /home/hpcuser                 31.57G       100G        172925        600000
  /project/lt200199-espre       61.81G         5T        192973      50000000
  ```
  > Live check 2026-12-15: confirmed — same layout; a new project's: `/home/<user>` 96k of 100G, 23 of 600000 inodes; `/project/<project-dir>` 44k of 5T, 11 of 50000000 inodes.
  "Block Quota Limits: Block size quota. Inode Quota Limits: Number of Inode (number of files) quota. ... The file cannot be created/added if your usage reaches the limitation." One page's sample shows other values (home 300000 inodes; projects 500G / 800G / 900G with 2M / 6M / 10M inodes), so inode and project sizes differ per project: read your own `myquota`. Every project of which you are a member is listed.
- Project size per proposal: "Each project has access to 5 TB of storage on the project home server. To increase the storage quota, please explain your reasoning" (proposal page).
- Project-home expansion request: PI e-service (section 9.5).

### 6.1 Troubleshooting incorrect quota (FAQ)
Symptom: quota is charged to user home instead of the project dir, leading to "disk quota exceeded". Cause: files/directories whose GROUP (4th column of `ls -l`) is your username instead of the project ID (`lt2000xxx`).
```bash
cd /project/lt2000xxx-abcd
ll
chgrp -R lt2000xxx [yourfolder]      # recursive fix of group ownership
chmod g+s [yourfolder]               # SetGID: new files inherit the project group (prevention)
```
`chgrp` is still needed for files created before `g+s`. Related rsync note in section 7 (rsync -a keeps original permissions/group and breaks this).
> Live check 2026-12-15: consistent — the project and scratch top dirs are group `<project>` with SetGID (`drwxrws---`), so the group name is the bare account (`<project>`), whatever its prefix. Quota-by-group behaviour not tested.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/259817486, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/259948627, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/266862605, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394166275, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/447021064, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394526721

---------------------------------------------------------------------------------------------------------------------------------

## 7. File transfer

Rules: small files via the frontend only if the transfer takes under 5 minutes; otherwise `transfer.lanta.nstda.or.th`. "ThaiSC reserves the right to terminate large data transfers on the frontend node if they have the potential to impact other users' performance." Git LFS for large files on the frontend is prohibited.
```bash
# Windows: MobaXterm SFTP session -> Remote host: transfer.lanta.nstda.or.th, Username: [LANTA user]; password, then 2FA code; drag and drop.
# macOS/Linux (add -r for directories). Prompts: LANTA password, then "Verification code" (2FA)
scp localfile.dat hpcuser@transfer.lanta.nstda.or.th:/home/hpcuser
scp -r local-directory hpcuser@transfer.lanta.nstda.or.th:/home/hpcuser
scp [source] [lantausername]@transfer.lanta.nstda.or.th:[PATH]

# from TARA HPC to LANTA
scp test.sh lantauser@transfer.lanta.nstda.or.th:~

# download from the internet: log in to the transfer node, then wget
ssh hpcuser@transfer.lanta.nstda.or.th        # password + 6-digit verification code
wget [url]

# rsync: do NOT use -a
rsync -rvz [source] [username]@transfer.lanta.nstda.or.th:[PATH]
```
- rsync reason: "LANTA using sticky bit to preserve group owner in the project directory. Using `rsync -a` will preserve original permission which not suitable for LANTA setting resulting in either permission denied or disk quota exceeded error."
- FileZilla, WinSCP, rclone, Globus, `sftp` command usage: not described (the policy only names "a sftp server" generically; MobaXterm's SFTP is the only GUI described).
- Each scp/ssh/sftp login takes password + 2FA code (no key bypass is documented), so many small scp calls need an OTP each.
> Live check 2026-12-15 (section 7): not checkable from the frontend (no transfer-node login at the time; the transfer name does not resolve inside the cluster, only publicly). Later the same day one `scp` to the transfer node worked: its own password + OTP, host keys equal to the frontend's, ~13 MB/s for a 3.5 GB file.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/259883051, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/412287012

---------------------------------------------------------------------------------------------------------------------------------

## 8. Internet access: login nodes vs compute nodes (exactly what the pages say)

| Node | What the guide says |
|---|---|
| Compute / GPU / memory nodes | "Importantly, there is NO internet access to these nodes." (overview page, section "Computing units") |
| Frontend `lanta.nstda.or.th` | "Limited speed of internet"; "Downloading or transferring file via the internet >5 minutes is not allowed"; building/downloading packages (pip, EasyBuild, mamba) and Apptainer images and small scp/rsync/sftp are permitted |
| Transfer `transfer.lanta.nstda.or.th` | "High speed internet"; "Mainly for transferring files or downloading files from the internet"; recommended for preparing large conda/mamba environments and pulling container images; `sbill` and `sinteract` unavailable there; `wget [url]` is the documented download command |

Consequences the pages themselves show:
- Download datasets/models/containers BEFORE submitting: DDP page "Be sure to pre-download the data on the frontend node before you run it"; the Apptainer training page downloads the dataset with `apptainer exec ... python Setup.py` before `sbatch`, and `MNIST.py` reads `mnist_data.npy`.
- All `pip` / `conda` / `uv` installs in the guide are shown on the login node (prompt `username@lanta`), never inside a job script.
- A proxy / outbound allow-list / mirror for compute nodes: not stated in the guide.
- The `[Errno 101] Network is unreachable` FAQ (Miniforge3) is explained purely as using non-free channels (`defaults`, `anaconda`); it does not mention the compute nodes' lack of internet.
- Whether the interactive `sinteract` nodes have internet: not stated (they are compute-type nodes, so the overview sentence applies: inference).
> Live check 2026-12-15 (section 8): not checkable from the frontend (needs a job). Frontend internet speed not measured (no downloads).

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/733085704, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/412287012, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/239075329, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/502398986, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/499482625

---------------------------------------------------------------------------------------------------------------------------------

## 9. Project administration

### 9.1 Getting access (three steps)
1. Obtain a ThaiSC user account at https://thaisc.io (Login/Register -> Sign Up -> verify email -> create password -> identity check with date of birth and the laser code on the back of the Thai national ID card; "These data won't be stored in ThaiSC's systems").
2. PI only: submit a proposal.
3. Join the project (PI joins automatically; team members get an invitation email).
"Please note that, ThaiSC user account is NOT LANTA HPC account." LANTA account email comes 1-3 business days after joining.

### 9.2 Proposal submission (PI only)
Portal https://thaisc.io: Login -> `+NEW PROPOSAL` (if absent: human icon top-right -> Dashboard) -> fill the form -> NEXT -> service details (existing TARA project ID if any, e.g. `projxxxx`, `prexxxx`, `trialxxxx`; software you plan to use; storage needed, 5 TB per project default) -> quotation/invoice/receipt details (external, non-NSTDA users) -> read and agree to PI Agreement, Usage Policy, Computing Resource Usage Agreement -> recheck -> submit; status shown on the dashboard; email on approval. TARA migrants with an ongoing project: "specify the budget by entering 0 THB and provide the reason".

### 9.3 Joining a project (team member)
Email invitation -> "Join the project" -> log in with the ThaiSC account (or sign up) -> agree to TM Agreement, Usage Policy, Computing Resource Usage Agreement -> "JOIN THIS PROJECT" -> LANTA account ready in 1-3 business days (email).

### 9.4 PI e-service (https://thaisc.io, User Dashboard -> your project proposal -> "Additional Services, click here!")
All four are PI-only self-service actions:
- Add a team member: "Add a Team Member" -> first and last name, email, affiliation -> SUBMIT -> member receives an invitation email; after acceptance ThaiSC creates the LANTA account.
- Request SHr: "Service Node-Hour Request" -> enter budget and reason -> NEXT -> check/edit billing details (quotation, invoice, receipt) -> SUBMIT -> CLOSE -> track under "Notification of Service Request pending approval" (Submitted -> Approved) -> "After the payment process has been finished, total Service Node-Hour (SHr) will be displayed as allocated SHr. ThaiSC will allocate SHr to your project and notify you by email." Pricing: https://thaisc.io/access-to-hpc/pricing (also referenced at https://thaisc.atlassian.net/wiki/x/_AKEFw). Prices themselves are not in the guide pages.
- Extend project duration: "Request to Extend Project Duration HPC" -> pick the new HPC Resource Usage End date with the calendar icon, give a reason -> NEXT -> SUBMIT -> CLOSE -> same Submitted -> Approved tracking; email; new end date displays automatically.
- Project home storage expansion: "Project Home Expansion Request" -> "Add another storage size" (choose a size or type a number), reason -> NEXT -> SUBMIT -> CLOSE -> tracked; "ThaiSC will increase your Project Home Storage and notify you by email."
Approval time frames: see 9.5 table.

### 9.5 Support service
Open a ticket by emailing thaisc-support@nstda.or.th. Suggested template:
```
Full Name:
Project ID:
Username:
Problem:
Details (Software, commands):
Job submission script:
Attachments: (Screenshot,log files)
```
- Check the FAQ first. Give username, project name, reproducible details (job script, logs, screenshots, software name/version, `module list`, python/conda/mamba environment).
- "We use ticketing system ... If the case is closed, please kindly open a new support case by send a new email ... Please DO NOT reply to the mail from the previous closed case."
- Max turnaround: reset password 2 working days; software permission (sent only by PI) 3; increase service unit (SHr) and storage quota 5; software issues 5; software installation 5 ("For complex problem ... >5 working days ... we do not provide any progress updates").
- In scope: how to work with HPC, how to run applications, fix errors from HPC system configuration, set Slurm options. Beyond scope: setting up inputs/data, finding how to run an application, application limits/theory, solving software dependencies and driver/toolchain incompatibilities ("case-by-case"). "We only support software listed on the module system."
> Live check 2026-12-15 (section 9): portal and support processes not checkable from the frontend; the support address `thaisc-support@nstda.or.th` is confirmed by the motd.
- Other mail contacts: thaisc-training@nstda.or.th (feedback on articles/training). Training: "Introduction to LANTA HPC" (2 h, Thai) and "Using AI modules on LANTA" (2 h, Thai); schedule page https://thaisc.atlassian.net/wiki/x/AoBmK. Phone numbers / chat / office hours: not stated in the guide.

Source: https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/389513227, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394264589, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394526721, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/447643649, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/393871413, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394527286, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394527480, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/477134853, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394264980, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/394264577, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/230850561, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/700481607, https://thaisc.atlassian.net/wiki/spaces/LANTA/pages/701956097

---------------------------------------------------------------------------------------------------------------------------------

## 10. Other things an agent must know before using LANTA

1. Never run compute on the login nodes; only the activities in 1.5 are allowed; "ThaiSC reserves the right to terminate" non-compliant commands; no cron jobs; no Git LFS; transfers over 5 minutes go to the transfer node.
2. Use `sbatch`, never `bash script.sh`/`./script.sh` (that runs on the login node). In multi-node jobs only `srun` fans out across nodes. Use `srun`, not `mpirun`/`mpiexec`/`aprun`.
3. Compute nodes have no internet: stage models, datasets, wheels, containers first on the frontend/transfer node.
4. Time limits: 5 days (`5-00:00:00`) on `compute`/`gpu`/`memory`; 2 hours and at most two nodes on `-devel`. Walltime is also what Slurm checks against SHr (QOSGrpBillingMinutes) and against upcoming maintenance (ReqNodeNotAvail). Request the smallest `-t` that is safe.
> Live check 2026-12-15: 5 days and 2 hours confirmed; "two nodes" OUTDATED for compute-devel (5 nodes, no cap). New: -limited 1 day (memory-limited 2 days), -long 10 days; with no `-t` a job gets 6 h (30 min on -devel).
5. The `-A <project>` account is billed; `sinteract` asks you which account.
> Live check 2026-12-15: OUTDATED in part — `sinteract -A <account>` skips the question.
6. `sbill` and `sinteract` do not exist on the transfer node. `sbill` is "updated in real-time".
7. Scratch purges files not accessed for 30 days; keep results under `/project/...`. Group ownership mistakes charge `$HOME` (100 GB) instead of the project (use `chgrp -R` / `chmod g+s`; `rsync -rvz`, not `-a`).
8. conda channels: only `conda-forge` and `bioconda` ("default and anaconda channels have a service fee"); remove `defaults` from `~/.condarc` and environment YAMLs. Deactivate environments before `module unload`/`module purge`/`sbatch`.
9. GPU software stack: node driver 565.57.01 (CUDA up to 12.7) as of June 2025; CUDA modules 10.2/11.0/11.7/11.8/12.0/12.6; use cu126 PyTorch wheels, or `ml cuda-compat/13.0` for CUDA 13 wheels. A100 target is `sm_80`, CPU target `craype-x86-milan` (AMD EPYC 7713, Zen 3 / x86-milan).
> Live check 2026-12-15: OUTDATED — node-image driver packages 580.65.06 (CUDA 13.0) read on the frontend (GPU-node runtime not checkable); CUDA modules add 12.9 and 13.0 (default 13.0); cuda-compat 13.0 and 13.3 (default 13.3). `craype-x86-milan`, `craype-accel-nvidia80` confirmed.
10. Slurm was upgraded 22.05 -> 24.05 on 3 May 2025; `--cpus-per-task` set in `#SBATCH` is now inherited by `srun`.
> Live check 2026-12-15: OUTDATED — Slurm 25.05.4.
11. Billing is by node-hour share ("If not requested for full node, SHr will be charged only for requested resources in the ratio"): rates 1 (compute, compute-devel), 3 (gpu, gpu-devel), 4 (memory) SHr per node-hour. Four A100s for 24 h = 72 SHr.
> Live check 2026-12-15: confirmed from TRESBillingWeights + MAX_TRES (see 4.1); the ratio is the largest of CPU, GPU and memory shares (gpu: CPU 6, GPU 96, mem 0.75/GB per minute). The -limited partitions bill 0.
12. Local node disk: `module load use-local-tmp` sets `${TMPDIR}` to node-local NVMe ("[Experimental]", removed when the job completes); Jupyter scripts reference `$SLURM_JOBTMP`. Capacity is not stated.
> Live check 2026-12-15: confirmed with detail — TMPDIR = `/nvme_mount/tmp/$SLURM_JOB_USER/$SLURM_JOBID` (NVMe-over-TCP), fallback `/tmp/$SLURM_JOB_USER/$SLURM_JOBID`; loads only inside a job. Capacity not checkable from the frontend.
13. Compatibility: `CUDA 12 is only supported by cray-mpich/8.1.27 or newer`; Intel flags: do not hand-set `-march`/`-xHost`; use `craype-x86-milan` + `cc`/`CC`/`ftn`.
14. No unlicensed software (proposal page: "Unauthorized software installations are strictly prohibited"); permissions for pre-installed licensed software are requested by the PI through support ("software permission", 3 working days).
15. Documentation caveats: the guide itself says "This document is under construction" (user guide overview page). Page dates in the guide: policy v1.0.1 (29 Mar 2024), CPE table "[06/2025]", Slurm upgrade 3 May 2025, permitted-program update 16 Apr 2026, `uv 0.12.6` / `Miniforge3/25.3.0-3` screenshots. Several example outputs are older (Mamba 23.11.0, cray-python 3.9.13.1, Apptainer 1.1.6, torch 2.2.2+cu118); re-run `ml av` for current versions.
> Live check 2026-12-15: Mamba 23.11.0-0, Apptainer 1.1.6 and Miniforge3 25.3.0-3 are still the only versions; cray-python default is now 3.12.12; Miniforge3 ships a pytorch-2.8.0 env.
16. Items NOT covered by any page: network egress from compute nodes, job-priority/fair-share details, queue-wait estimates, partition `gpu-limited`, numeric frontend CPU/memory limits, SSH key setup / persistent sessions, `salloc`/`srun --pty` as official interactive methods, GPU memory capacity, price in baht (only a link to https://thaisc.io/access-to-hpc/pricing), checkpoint/requeue policy, `sacct` usage (the guide's tool for post-hoc cost is `sbill`), any SHr refund/failed-job policy (`sbill` shows FAILED jobs with SHr charged, e.g. 970527 FAILED 0.008).
> Live check 2026-12-15: now read from the system — partition `gpu-limited` (free, 4.1); priority = multifactor with weights Partition 1,000,000, Age 100,000, FairShare 100,000, QOS 50,000, JobSize 10,000, scheduler backfill; `sacct` exists; per-account limits cpu 5120, gpu 160, 256 jobs. Still not checkable: compute-node egress, GPU memory, frontend CPU/memory caps, refunds.

---------------------------------------------------------------------------------------------------------------------------------

## 11. Cross-check against working numbers ("SHr = billing-minutes/7680, gpu-limited is free, A100 40GB, TmpDisk 0")

- "SHr = billing-minutes / 7680": CONSISTENT in substance, not stated as a formula. The guide defines SHr as one hour of a 128-core compute node (128 cores x 60 min = 7680 billing-minutes) and the per-partition rates (compute 1, memory 4, gpu 3 SHr per node-hour, partial nodes pro rata). The guide never prints the number 7680, never mentions TRES billing weights or `MAX_TRES`. 4 A100 for an hour = 3 SHr, i.e. 0.75 SHr per A100-hour, matches `sbill` sample (1 GPU, 31 s -> 0.006).
> Live check 2026-12-15: confirmed — `PriorityFlags=MAX_TRES`, gpu `TRESBillingWeights=CPU=6.0,GRES/gpu=96.0,mem=0.75G` (1 GPU = 96/min = 0.75 SHr/h), and a 108-SHr project QoS holds `GrpTRESMins=billing=829440` = 108 SHr x 7680.
- "gpu-limited is free": NOT in the guide at all. The guide lists only `gpu` and `gpu-devel` as GPU partitions ("only 2 partitions with GPU"), its `sinfo` sample has no `gpu-limited`, and no partition is described as free. This claim must come from another source; the guide neither confirms nor refutes it (its "only 2 partitions" sentence is in tension with an extra GPU partition, possibly because that sentence predates it).
> Live check 2026-12-15: confirmed free — `gpu-limited` `TRESBillingWeights=CPU=0.0,GRES/gpu=0.0`, 143 nodes, 1 day, 4 nodes max, `QoS=N/A`; motd of 2025-10-02 announced it (free "until October 25, 2025 or until usage limit are reached"), still free today. The guide's "only 2 partitions" is OUTDATED.
- "A100 40GB": the guide says only "4x Nvidia A100" per GPU node (512 GB host RAM, 64 cores). GPU memory size is not stated.
> Live check 2026-12-15: not checkable from the frontend (Gres `gpu:a100:4` only).
- "TmpDisk 0": the guide mentions node-local NVMe temp space (`module load use-local-tmp`, "TMPDIR (NVME) [Experimental] == Removed automatically when the job is completed"; `$SLURM_JOBTMP`). It does not give a size. Treat "TmpDisk 0" in Slurm's node metadata and a working `use-local-tmp` as potentially both true; the guide cannot settle it (verify with the module before relying on it).
> Live check 2026-12-15: both true — `TmpDisk=0` on every node checked (g-001, c-001, m-001; `TmpFS=/tmp`), and `use-local-tmp` uses `/nvme_mount` (NVMe-over-TCP, not counted by Slurm) or `/tmp`. Size not checkable from the frontend.
- "Interactive sessions use `sinteract`": confirmed (frontend only; default 1 core on `compute-devel` for 30 min; prompts for an account unless it can be passed another way, which is not documented).
> Live check 2026-12-15: OUTDATED in part — `sinteract -A <account>` passes the account. Rest confirmed.
- "Compute nodes have no internet": confirmed verbatim ("NO internet access to these nodes").
- Frontend limits: only the 5-minute transfer rule, no cron, no non-listed programs, EasyBuild `--parallel` < 8; no CPU-minute or memory cap is written down.
