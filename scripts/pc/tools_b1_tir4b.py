"""tools_b1_tir4b.py: B1's arm-half rows as tir4b reads them, for TL3 (modules master plan). CPU only; reads only rows-arm.jsonl.

  python -I scripts/pc/tools_b1_tir4b.py [--b1 C:/Users/xenod/mip-work/modules-cpu/tools-b1-s2] [--ids results/tools-b1/tl3-ids.json]

FIXED BEFORE ANY ROW WAS READ (2026-12-02):
  sizes      the TL3 pass takes L 40, M 30, C 25, N 25 of the arm half (the plan's stage-2 sizes, tools_b1_rows.STAGE2); the probe 10 rows:
             L 3, M 3, C 2, N 2 (10 split as near the stage-2 shares 40:30:25:25 as whole rows allow, the two larger families rounded up).
  order      within a family, rows in the order of sha256("b1-tl3:" + id); the probe is the first rows of the pass's own order, so the probe's
             rows are a subset of the pass.
  suites     a row whose answer_kind is `text` is a `kqa` row (its answer the one alias); every other row (integer, fraction) is a
             mathematics row with suite `arith` (select_rows.right's boxed-number rule; tir4b reads `suite` on every row; 2026-12-02 fix).
  tools      every row of the `tools` files carries the bed's two tools (tools.json) and `register` = the register file's path relative to
             the rows file (tir4b's run_rows reads it); the `notools` file holds the pass's C and N rows with neither (the plan's control
             without tools, 50 rows), so F5 (a call where none was needed) and the no-tool score are read on the same rows.
Writes three rows files beside the B1 files (rows-tl3-tools.jsonl, rows-tl3-probe.jsonl, rows-tl3-notools.jsonl) and, into the repository,
ids and counts only (--ids).
"""
import argparse
import hashlib
import json
from pathlib import Path

PASS = {'L': 40, 'M': 30, 'C': 25, 'N': 25}
PROBE = {'L': 3, 'M': 3, 'C': 2, 'N': 2}
SALT = 'b1-tl3:'


def key(rid):
    return hashlib.sha256((SALT + rid).encode()).hexdigest()


def as_row(r, tools, register):
    out = {k: r[k] for k in ('id', 'question', 'family', 'needs_tool', 'min_calls', 'one_fixed_computation') if k in r}
    out['set'] = 'tools-b1'
    if r['answer_kind'] == 'text':
        out['suite'] = 'kqa'
        out['answer'] = [r['answer']]
    else:
        out['suite'] = 'arith'   # tir4b reads row['suite'] on the math path; `arith` = boxed numbers, no tail (the question has its own)
        out['answer'] = r['answer']
    if tools is not None:
        out['tools'] = tools
        out['register'] = register
    return out


def build(arm_rows, tools, register_name):
    fam = {}
    for r in arm_rows:
        fam.setdefault(r['family'], []).append(r)
    chosen, probe = [], []
    for f, n in PASS.items():
        order = sorted(fam.get(f, []), key=lambda r: key(r['id']))
        if len(order) < n:
            raise SystemExit(f'family {f}: {len(order)} arm-half rows, the pass needs {n}')
        chosen += order[:n]
        probe += order[:PROBE[f]]
    with_tools = [as_row(r, tools, register_name) for r in chosen]
    no_tools = [as_row(r, None, None) for r in chosen if r['family'] in ('C', 'N')]
    return with_tools, [as_row(r, tools, register_name) for r in probe], no_tools


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--b1', default='C:/Users/xenod/mip-work/modules-cpu/tools-b1-s2')
    ap.add_argument('--ids', default='results/tools-b1/tl3-ids.json')
    a = ap.parse_args()
    d = Path(a.b1)
    arm = [json.loads(x) for x in (d / 'rows-arm.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    tools = json.loads((d / 'tools.json').read_text(encoding='utf-8'))
    with_tools, probe, no_tools = build(arm, tools, 'register.json')
    files = {'rows-tl3-tools.jsonl': with_tools, 'rows-tl3-probe.jsonl': probe, 'rows-tl3-notools.jsonl': no_tools}
    for name, rows in files.items():
        (d / name).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    count = lambda rows: {f: sum(r['family'] == f for r in rows) for f in PASS}
    rec = dict(what='TL3 rows from B1 --scale 2, arm half only', script='scripts/pc/tools_b1_tir4b.py', salt=SALT, pass_sizes=PASS,
               probe_sizes=PROBE, kqa_rows=sum(r.get('suite') == 'kqa' for r in with_tools),
               files={n: dict(rows=len(r), by_family=count(r), sha256=hashlib.sha256((d / n).read_bytes()).hexdigest()) for n, r in files.items()},
               pass_ids=[r['id'] for r in with_tools], probe_ids=[r['id'] for r in probe])
    Path(a.ids).write_text(json.dumps(rec, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({n: v['by_family'] for n, v in rec['files'].items()}), 'kqa', rec['kqa_rows'])


if __name__ == '__main__':
    main()
