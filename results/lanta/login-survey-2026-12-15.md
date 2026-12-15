# LANTA login-node survey, 2026-12-15 (read-only; no job submitted, 0 SU spent)

Run by the master agent over ssh (user's login, OTP by the developer) on login node x3002c0s9b0n0.

- OS: SLES 15-SP7, kernel 6.4.0. System gcc 7.5.0 (too old for llama.cpp; use module gcc-native-mixed/13.2 or 14), git 2.51, CMake 3.31.8 module.
- GPU partitions: `gpu` (5 d, 174 nodes), `gpu-limited` (1 d), `gpu-devel` (2 h, 2 nodes). Each node: 4x A100 (`gpu:a100:4`), 64 CPUs, 514,400 MB RAM, **TmpDisk=0** (no node-local disk reported: models load from Lustre).
  A100 memory size (40 or 80 GB) not read yet (no driver on the login node); read it in the first gpu-devel job.
- Billing (`scontrol show partition gpu`): TRESBillingWeights CPU=6.0, GRES/gpu=96.0, mem=0.75G; a full node bills 384.
  How billing maps to SHr is not read yet; check with ThaiSC's doc or the balance after the first short job.
- Account pc701123 (mipdkv): **108.00 SHr allocated, 0 used** (shared with DKV). No QoS limits listed.
- Storage: /home/tdokkati 100 GB; /project/pc701123-mipdkv 5 TB / 50 M inodes; /scratch/pc701123-mipdkv exists (Lustre, 12 PB).
- CUDA modules: cuda/11.7, 11.8, 12.0, 12.6, 12.9, 13.0; cuda-compat 13.0/13.3; NVHPC 23.03; Apptainer 1.1.6; Mamba 23.11; cray-python 3.9-3.12.
- Network from the login node: huggingface.co and github.com reachable (HTTP 200), so downloads can go to /project from the login node.

## Compute budget and billing, read 2026-12-15 (login node, 0 SU)

- **How SHr is counted** (read from `/usr/local/lib/python3.12/site-packages/sbalance/slurm.py`): SHr = billing-minutes / 7680
  (`SERVICE_HOUR_FACTOR = 7680.0`); a job's billing-minutes = AllocTRES billing x elapsed minutes. Slurm `PriorityFlags = MAX_TRES`,
  so a job's billing is the **largest** of CPU x 6, GPUs x 96, memory GB x 0.75 (not their sum; a full node bills 384 = 4 x 96).
- So on `gpu`/`gpu-devel`: **1 A100-hour = 96 x 60 / 7680 = 0.75 SHr**, as long as the job asks at most 16 CPUs and 128 GB of RAM
  per GPU (beyond that CPU or memory sets the bill); a full GPU node-hour = 3 SHr. `sbalance --estimate gpu` agrees: 108 SHr =
  36.00 node-hours. **108 SHr = 144 A100-hours = 36 GPU-node-hours**, shared by MIP and DKV.
  The project QoS `pc701123` holds `GrpTRESMins billing=829440` (= 108 x 7680), `NoDecay`.
- **`gpu-limited` is free of charge**: `TRESBillingWeights=CPU=0.0,GRES/gpu=0.0` (no memory weight); max 1 day, 4 nodes, QoS
  `limitedqueue` 5 jobs per account (motd: added 2025-10-02 as free). But its queue is long: 515 jobs pending, 168 running at
  12:58, the oldest pending since 2026-12-04 (priority). `gpu`: 21 pending; `gpu-devel`: 82 jobs.
- **A100 memory: 40 GB** per card. TOP500 lists LANTA as HPE Cray EX235n, NVIDIA A100 40GB; NSTDA gives 704 A100 = 176 GPU
  nodes x 4, which matches `sinfo` (174 + 2 devel nodes). To confirm with `nvidia-smi` in the first job.
- The earlier `cu-budget-mip.json` counted the 108 as A100-hours; the right figure is 144 A100-hours (its central plan, 2,389
  A100-hours, is ~16.6x that).
- **Price (secondary source, not read from LANTA):** academic rate 15 THB per SHr (developer relayed from Gemini, 2026-12-15;
  agrees with the ThaiSC 2025 rate PDF's academic row 15 / 60 / 45 / 11.25 THB per compute node-hour / memory node-hour /
  GPU node-hour / GPU card-hour). So 1 A100-hour = 11.25 THB, a GPU node-hour = 45 THB; extra purchase minimum 5,000 THB
  (~333 SHr = ~444 A100-hours), paid projects last one year. The 3 SHr per GPU node-hour agrees with the billing read above.
  At that rate the earlier central plan (2,389 A100-hours = ~1,792 SHr) would cost ~26,900 THB.

## More reads, 2026-12-15 ~13:00 (0 SU; `sbatch --test-only` creates no job, `squeue -u` showed 0 after)

- Billing weights: `compute`/`compute-devel` CPU=1.0 (1 SHr per compute node-hour); `memory` CPU=4, mem=0.128G; `gpu-devel`
  same as `gpu`. `DefMemPerCPU=7600` MB on `gpu`.
- System Python 3.6.15; cray-python 3.9-3.12; `/dev/shm` 126 GB on the login node.
- Estimated start of a 1-GPU 10-minute job: `gpu` 14:29 (~1.5 h), `gpu-limited` 15:03 (~2 h), `gpu-devel` 16:33 (~3.5 h).
- Everything known is collected in the `lanta` skill (`C:\Users\xenod\.agents\skills\lanta\SKILL.md`).
- **Price, official** (`https://thaisc.io/th/pricing`, read 2026-12-15; the table image read by eye): SHr per compute node-hour 1,
  memory node-hour 4, GPU node-hour 3, **GPU card-hour 0.75** (agrees with the sbalance-source billing above); government /
  education 15 THB/SHr, Thai companies 45 THB/SHr, international: no rate on the page; minimum budget 5,000 THB per project,
  validity 1 year from the account; Project Home 5 TB, User Home 100 GB. Supersedes the "secondary" price line above.

## From the official LANTA user guide (ThaiSC Confluence space `LANTA`, 72 pages read 2026-12-15 via its REST API)

- **Compute, GPU and memory nodes have no internet access** ("Importantly, there is NO internet access to these nodes",
  LANTA overview page). The frontend `lanta.nstda.or.th` has limited-speed internet and forbids any download or transfer over 5
  minutes; large downloads go through the transfer node `transfer.lanta.nstda.or.th`.
- GPU driver 565.57.01 (CUDA up to 12.7, as of June 2025): build with `cuda/12.6` (or load `cuda-compat/13.0` for CUDA 13).
- Node-local temp: module `use-local-tmp/1.0` (experimental, deleted at job end), although Slurm reports `TmpDisk=0`.
- Tools: `sinteract` (interactive), `sbill` (SHr spent per job), `sbalance`, `myquota`. Scratch is purged 30 days after last
  access. Slurm reserves the SHr of a whole request at submit (`QOSGrpBillingMinutes` if the balance is short).
- The guide lists `gpu` and `gpu-devel` only; `gpu-limited` (free in Slurm's billing weights) is newer than the guide.
- Condensed guide with sources: `C:\Users\xenod\.agents\skills\lanta\reference-official-guide.md`; the usage steps are in the
  `lanta` skill, section 6b.
- **CUDA, read 2026-12-15 on the frontend:** driver packages `cuda-drivers-580.65.06`, `nvidia-compute-G06-580.65.06`,
  `/usr/lib64/libcuda.so.580.65.06` (2025-07-27) = CUDA 13.0 native; `cuda-compat/13.0` libcuda 580.95.05, `cuda-compat/13.3`
  libcuda 610.43.02 (forward compatibility to CUDA 13.3); toolkits 10.2-13.0 under `/opt/nvidia/hpc_sdk` (22.7, 23.3, 24.11,
  25.9). This supersedes the guide's 565.57.01 / CUDA 12.7 (June 2025) for the image; a GPU node's `nvidia-smi` confirms it.
- **Live check of the official guide (2026-12-15, read-only, Opus subagent; spot-checked by the master agent: Slurm version,
  gpu-limited QoS, default time):** 22 guide statements OUTDATED, e.g. Slurm 24.05 -> 25.05.4; GPU partitions now gpu,
  gpu-limited, gpu-devel; compute-devel 5 nodes, no 2-node cap; driver 565.57.01 -> 580.65.06; cuda default 13.0; cray-python
  to 3.12.12; EasyBuild to 5.2.0; `sinteract -A` exists; `myqueue` is an alias. **Correction to this file:** `gpu-limited`
  has `QoS=N/A`, so the 5-jobs-per-account cap (`limitedqueue`) applies to compute-limited/memory-limited only, not to it.
  New: default time without `-t` is 6 h; per-account limits 5120 CPUs / 160 GPUs / 256 jobs; `use-local-tmp` puts TMPDIR on
  NVMe-over-TCP (`/nvme_mount/tmp/$USER/$JOBID`); Miniforge3 has shared pytorch-2.8.0 / tensorflow-2.20.0 envs; no uv.
  Annotated guide: `C:\Users\xenod\.agents\skills\lanta\reference-official-guide.md` ("Live check summary").

## First job: node probe 6807771 (gpu-limited, 1 A100, 16 CPUs, 13 s, 2026-12-15 14:55; free: SHr 108.00 before and after)

- Submitted 14:54, started ~14:55 (backfill), although `--test-only` had estimated 17:31.
- `NVIDIA A100-SXM4-40GB`, 40,960 MiB, driver 580.65.06, CUDA 13.0 (node x1001c2s4b0n0); nvcc 12.6.77 from `cuda/12.6`.
  `nvidia-smi` lists the node's 4 cards though the job holds 1.
- `/dev/shm` 252 GB; no internet (`curl` rc 7); Lustre direct I/O one stream 1 GiB: write 373 MB/s, read 731 MB/s;
  `use-local-tmp` NVMe `/nvme_mount` 787 GB.
- `sbill -j 6807771`: <0.01 GPU-card-hour; billing term absent from AllocTRES. Free confirmed by a real job.
- From now on free-partition jobs go through `/project/pc701123-mipdkv/bin/free-sbatch`, which reads the partition's billing
  weights live and refuses unless all are 0 (developer: check every time, it can change); tested: `gpu` refused.

## Engine and model on LANTA (2026-12-15, all free jobs, SHr 108.00 unchanged)

- Source: llama.cpp `9731ad3` (fetched depth 1 on the frontend, 10 s) + MIP's 4 commits as a git bundle (sha256 1c3b6411df510242)
  → `mip-channel-2` @ 8fa1099 in `/project/pc701123-mipdkv/mip/src/llama.cpp-mip`.
- Jobs (compute-limited, via `free-sbatch` from 6808018 on; `sbill` granted CPU-core-hours only, balance unchanged):
  6808018 FAILED 18 s (`gcc-native-mixed/13.2` not loadable after `module purge`; use `gcc-native/13.2`);
  6808053 COMPLETED 2 m 16 s (cuda 12.6, NATIVE off: superseded); 6808282 rebuild with the PC's build flags (cuda 13.0 — LANTA's
  newest nvcc; the PC build used nvcc 13.3 — NATIVE on, UI off, tests/examples off).
- Model: `qwen35-4b-nvfp4-axion.gguf` (3.5 GB, PC sha256 fddcfc7a825b0190) sent with one scp to the transfer node (own OTP;
  its host keys equal lanta.nstda.or.th's), ~13 MB/s, into the shared `/project/pc701123-mipdkv/models/`.
- Next: greedy parity, the same 3 prompts x 400 tokens on the A100 (gpu-limited) and on the PC (GPU 1, heavy queue), compared
  token by token (`greedy_parity.py --compare`); nothing read until both halves exist.
