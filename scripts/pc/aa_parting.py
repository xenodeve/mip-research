"""aa_parting.py: does the same arm, run twice with the same seed on the same rows, decode the same tokens? An A/A read from runs
already on disk (no engine is started), so the parting points of an arm against its reference can be set beside the engine's own.

  python scripts/pc/aa_parting.py RUN_ARM_DIR [RUN_ARM_DIR ...] [--all] [--out FILE.json]

--all: every pair of folders, same flags or not (a 2x2 of two arms run twice), each marked same_flags.

Each RUN_ARM_DIR is an arm folder with arm.json, ids.jsonl and records.json (e.g. bed4/fp-tlfresh-control/control). Two folders form a
same-arm pair when their arm.json agree on every flag and on the seed and sampling (the output path, the rows file, the server and the
channel port aside); a pair is read on the (row id, sample) keys both hold whose prompt ids are equal, so the request seed
(tir4b.seed_of(seed, row id, sample) + len(out), drive_http) is the same in both. Per pair: how many answers are token-identical, and the
first token index where the two out_ids part (median, quartiles, min, max), with how many of those partings come before any event of
either answer (an event is anything the record lists, the model's own tool calls and the tool's replies included, so it is earlier
than the first act). Counts and offsets only: no text, no
gold, no reply; the reader's files are never opened.
"""
import argparse
import itertools
import json
import statistics
from pathlib import Path

SKIP = {'out', 'rows', 'server', 'channel_port', 'llm', 'model', 'load_seconds', 'resume', 'limit', 'offset', 'samples'}


def load(d):
    d = Path(d)
    arm = json.loads((d / 'arm.json').read_text(encoding='utf-8'))
    ids = {}
    for line in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
        if line.strip():
            x = json.loads(line)
            ids[(x['id'], x['sample'])] = (tuple(x['prompt_ids']), x['out_ids'])
    first_event = {}
    recs = d / 'records.json'
    if recs.exists():
        for r in json.loads(recs.read_text(encoding='utf-8')):
            at = [e['at'] for e in r.get('events') or () if isinstance(e.get('at'), int)]
            first_event[(r['id'], r['sample'])] = min(at) if at else None
    sig = json.dumps({k: v for k, v in arm.items() if k not in SKIP}, sort_keys=True)
    run = d.parent   # the run folder: its tree (commit) and its server line (setup), so a pair says what else it shares
    commit = (run / 'commit').read_text(encoding='utf-8').strip() if (run / 'commit').exists() else None
    server = None
    if (run / 'setup').exists():
        for w in (run / 'setup').read_text(encoding='utf-8').split():
            if len(w) >= 16 and all(c in '0123456789abcdef' for c in w):
                server = w[:16]   # the first hex word of the setup line: the server binary's sha256 prefix
                break
    return dict(dir=str(d), sig=sig, ids=ids, first_event=first_event, commit=commit, server=server)


def part(x, y):
    n = min(len(x), len(y))
    return next((i for i in range(n) if x[i] != y[i]), n)


def quart(v):
    if len(v) < 2:
        return v
    q = statistics.quantiles(v, n=4)
    return [q[0], statistics.median(v), q[2]]


def compare(a, b):
    keys = sorted(k for k in a['ids'].keys() & b['ids'].keys() if a['ids'][k][0] == b['ids'][k][0])
    if not keys:
        return None
    parts, same, before_event, within_first_chunk = [], 0, 0, 0
    for k in keys:
        x, y = a['ids'][k][1], b['ids'][k][1]
        if x == y:
            same += 1
            continue
        p = part(x, y)
        parts.append(p)
        evs = [e for e in (a['first_event'].get(k), b['first_event'].get(k)) if e is not None]
        if not evs or p < min(evs):
            before_event += 1
        if p < 1024:   # tir4b.CHUNK: inside the first thinking request when no tool call or event came before
            within_first_chunk += 1
    return dict(a=a['dir'], b=b['dir'], same_flags=a['sig'] == b['sig'], same_commit=a['commit'] == b['commit'],
                same_server=a['server'] == b['server'], keys=len(keys), identical=same, parted=len(parts),
                parted_before_any_event_incl_tool_calls=before_event, parted_before_token_1024=within_first_chunk,
                part_quartiles=quart(parts), part_min=min(parts) if parts else None, part_max=max(parts) if parts else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dirs', nargs='+')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--out')
    a = ap.parse_args()
    runs = [load(d) for d in a.dirs]
    out = []
    for x, y in itertools.combinations(runs, 2):
        if x['sig'] != y['sig'] and not a.all:
            continue
        c = compare(x, y)
        if c:
            out.append(c)
    text = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).write_text(text, encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
