"""ban_cache_hits.py (PB-46 (o), (p)): from a ban trace (py4d_fork.BanTrace's ban-trace.jsonl) written with the key hashes (fields rb, von,
kh, kms; runner at or after the commit that added them), the share of code_check.BanCache lookups that the cache would serve, per answer
and per rebuild, and the walked ban time it would save. Offline, CPU only; the trace may come from a tree without the cache (the frozen
5317b1b): each walked value's line carries the hash of the key the cache would use, so a hash seen before in the same answer is a hit.

Per answer (the lines of one key, in ask order `i`):
  - lookups: the hashes (one per value walked: on a tree with the cache, one per BanCache.get);
  - hits_earlier_rebuild: lookups whose hash was seen in an earlier rebuild (rb) of the same answer: what carrying the cache across the
    rebuilds serves (the case of PB-46 (l): the slot texts of each round recurring);
  - hits_same_rebuild: seen before only inside the same rebuild (CodeBanRead's own `_memo` keeps a slot's whole answer, so these come only
    after its bound cleared it, or a slot whose memo key differs while a value's key does not);
  - hits_any = the two: the hits BanCache would get (as the cache does, a hash counts as seen from its first lookup on);
  - per_rebuild: lookups and hits of each rebuild;
  - walked_ban_ms (the ban_ms of the lines that walked) and saved_ms / saved_ms_earlier_rebuild: the sum of `kms` (each value's walk,
    from its key to the next) over the hits. A hit is not free (a dict lookup), so this is an upper bound of the saving, by microseconds.
  - the cache's bound (BAN_MEMO_CHARS, cleared whole when passed) is not simulated: its chars per miss are the slot text plus the ids;
    the trace has the slot length (sl) and the step's banned ids (the union of the values': each value's ids at most that), so
    chars_bound = [sum of sl, sum of sl + ids] over the misses. If its upper end stays under the cap, the cap never cleared and the
    hits are exact; else they are an upper bound and `cap_may_clear` is true.
The hashes are salted per process and the salt is never written (py4d_fork.key_hash): a hash is comparable only with hashes of the same
process, so the lines are grouped by (answer key, `ru`, the per-process run id every line carries), never by the answer key alone: a
trace file holds more than one process's lines only when a run was appended to a folder of an earlier one. Two processes of one answer
are two entries, named `<key>@<ru>`; a trace with no `ru` (before the salt) is one process per answer key, as before.
An answer whose lines have no `kh` field (a trace from an older runner: tr2-r04) is `unmeasured`, never 0 %. Prints counts and times
only. argv: TRACE... [--out JSON]"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

BAN_MEMO_CHARS = 4000000   # code_check.BAN_MEMO_CHARS (main, PB-40b / PB-46 (o)): BanCache's bound, copied


def read(path):
    out = []
    for ln in Path(path).read_text(encoding='utf-8').splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue   # a torn last line
    return out


def share(n, d):
    return round(n / d, 4) if d else None


def one_answer(v):
    v = sorted(v, key=lambda x: x.get('i', 0))
    if not any('kh' in x for x in v):
        return dict(unmeasured='no key hashes in this trace (a runner before PB-46 (p))', asks=len(v))
    first = {}   # hash -> the rebuild it was first seen in
    per = defaultdict(lambda: dict(lookups=0, hits_earlier_rebuild=0, hits_any=0))
    look = h_early = h_same = 0
    walked_ms = saved = saved_early = 0.0
    lo = hi = 0
    no_hash_walks = 0
    for x in v:
        kh = x.get('kh') or []
        if x.get('walked') is True:
            walked_ms += x.get('ban_ms') or 0.0
            if not kh:
                no_hash_walks += 1
        kms = x.get('kms') or [0.0] * len(kh)
        rb = x.get('rb')
        for h, ms in zip(kh, kms):
            look += 1
            p = per[rb]
            p['lookups'] += 1
            if h in first:
                p['hits_any'] += 1
                saved += ms
                if first[h] != rb:
                    h_early += 1
                    p['hits_earlier_rebuild'] += 1
                    saved_early += ms
                else:
                    h_same += 1
            else:
                first[h] = rb
                lo += x.get('sl') or 0
                hi += (x.get('sl') or 0) + (x.get('ids') or 0)
    return dict(asks=len(v), rebuilds=len(per), lookups=look, hits_earlier_rebuild=h_early, hits_same_rebuild=h_same,
                hits_any=h_early + h_same, share_earlier_rebuild=share(h_early, look), share_any=share(h_early + h_same, look),
                per_rebuild=[dict(rb=k, **p, share_any=share(p['hits_any'], p['lookups'])) for k, p in sorted(per.items(), key=lambda kv: (kv[0] is None, kv[0] or 0))],
                walked_ban_ms=round(walked_ms, 1), saved_ms=round(saved, 1), saved_ms_earlier_rebuild=round(saved_early, 1),
                chars_bound=[lo, hi], cap_may_clear=hi > BAN_MEMO_CHARS, walked_lines_without_hashes=no_hash_walks)


def read_answers(lines):
    """{answer key: one_answer(...)} over trace lines (dicts)."""
    by = defaultdict(list)
    for x in lines:
        by[(x['k'], x.get('ru'))].append(x)
    runs = defaultdict(int)
    for k, _ in by:
        runs[k] += 1
    # one process for the answer: its key; more than one: key@ru each (a hash of one process is never matched with another's)
    return {(k if runs[k] == 1 else f'{k}@{ru}'): one_answer(v) for (k, ru), v in sorted(by.items(), key=lambda kv: (kv[0][0], str(kv[0][1])))}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('traces', nargs='+')
    p.add_argument('--out')
    a = p.parse_args(argv)
    res = {}
    for t in a.traces:
        ans = read_answers(read(t))
        res[t] = ans
        for k, r in ans.items():
            if 'unmeasured' in r:
                print(t, k, 'UNMEASURED', r['unmeasured'], flush=True)
                continue
            print(t, k, f"lookups {r['lookups']} rebuilds {r['rebuilds']} hits_earlier_rebuild {r['hits_earlier_rebuild']} "
                        f"({r['share_earlier_rebuild']}) hits_any {r['hits_any']} ({r['share_any']}) walked_ban_ms {r['walked_ban_ms']} "
                        f"saved_ms {r['saved_ms']} cap_may_clear {r['cap_may_clear']}", flush=True)
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
