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
