"""shard_bank.py: cut a fork bank in line order into K shards, byte for byte (fresh-1211's room bank on LANTA, 2026-12-16).

  python scripts/lanta/shard_bank.py BANK K [--out DIR]

Writes <stem>-c00.jsonl .. <stem>-c{K-1}.jsonl (DIR, default the bank's folder): contiguous slices of the bank's lines in their order,
sizes as equal as can be (the first ones one line longer), each line's bytes unchanged, so the shards in name order are the bank
byte for byte (checked here, and again by finish-on-pc.sh before the read over the shards). Each shard is its own bank to
py4f_fork.sh: its own fork folder fork-<stem>-cNN[-ta][-rN], its chain, its job, with both arms and the reference in that job
(fork-fresh1211.sbatch FRESH_BANKS). The `-cNN` suffix never ends in `-r<digit>` or `-ta`, the attempt and pair suffixes.
K, the shard rule: results/lanta/rehearsal-2026-12-16/hours-fresh1211-refit.json `banks.<b>.shard_rule` (scripts/lanta/
fork_hours_refit.py): room 3, right 1 (not cut). Prints counts and sha256 prefixes only, never a line.
"""
import argparse
import hashlib
import json
from pathlib import Path


def shard(bank, k, out=None):
    bank = Path(bank)
    lines = bank.read_bytes().splitlines(keepends=True)
    if not 1 <= k <= len(lines):
        raise SystemExit(f'K must be 1..{len(lines)} (the bank has {len(lines)} lines)')
    if lines and not lines[-1].endswith(b'\n'):
        raise SystemExit('the bank does not end in a newline: a shard would join two lines')
    out = Path(out) if out else bank.parent
    q, r = divmod(len(lines), k)
    got, i = [], 0
    for n in range(k):
        m = q + (n < r)
        p = out / f'{bank.stem}-c{n:02d}.jsonl'
        if p.exists():
            raise SystemExit(f'{p} exists: never overwritten')
        got.append((p, b''.join(lines[i:i + m]), m))
        i += m
    whole = hashlib.sha256(bank.read_bytes()).hexdigest()
    if hashlib.sha256(b''.join(b for _, b, _ in got)).hexdigest() != whole:
        raise SystemExit('the shards are not the bank byte for byte')
    for p, b, _ in got:
        p.write_bytes(b)
    return dict(bank=bank.name, lines=len(lines), sha16=whole[:16],
                shards=[dict(name=p.name, lines=m, answers=2 * m, sha16=hashlib.sha256(b).hexdigest()[:16]) for p, b, m in got])


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('bank')
    p.add_argument('k', type=int)
    p.add_argument('--out')
    a = p.parse_args(argv)
    print(json.dumps(shard(a.bank, a.k, a.out), indent=1))


if __name__ == '__main__':
    main()
