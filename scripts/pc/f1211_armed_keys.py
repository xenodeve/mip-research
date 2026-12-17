"""f1211_armed_keys.py: the armed / not-armed fork keys of a py4f bank, by the frozen tree's own arming test
(py4f_bank_addendum.arming: Rollout._code_ban_build's test with CodeBanRead), checked against the bank addendum's sha16s before they
are written. The addendum records hashes and counts only; the read's armed-only counts (read rules A10 `read.primary`, "the armed
pairs' counts beside") need the keys, so they are recomputed here the way the arm half's read reproduced them. CPU only (the
tokenizer, no model weights run, no engine). Writes fork keys 'id#sample' only: no question, gold, box value or reply text.

  python scripts/pc/f1211_armed_keys.py --tree C:/Users/xenod/mip-work/run-8e0d7d1 --model C:/Users/xenod/mip-work/q4b-hf \
      --bank BANKDIR/bank-room.jsonl --addendum results/modules-1205/py4f-fresh1211-final-bank-addendum.json --name room --out KEYS.json
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tree', required=True)
    ap.add_argument('--model', required=True)
    ap.add_argument('--bank', required=True)
    ap.add_argument('--addendum', required=True)
    ap.add_argument('--name', default='room')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    from scripts.pc import py4f_bank_addendum as B
    rows = [json.loads(x) for x in Path(a.bank).read_text(encoding='utf-8').splitlines() if x.strip()]
    arm = B.arming(a.tree, a.model, rows)
    want = json.loads(Path(a.addendum).read_text(encoding='utf-8'))['armed'][a.name]
    out = {}
    for ok, label in ((True, 'armed'), (False, 'not_armed')):
        mine = [r for r in rows if arm[f"{r['id']}#{r['sample']}"][0] is ok]
        keys = sorted(f"{r['id']}#{r['sample']}" for r in mine)
        pairs = sorted(k for r in mine for k in B.fork_keys(r))
        got = (B.keys_sha16(keys) if keys else None, B.keys_sha16(pairs) if keys else None)
        exp = (want[label]['keys_sha16'], want[label]['pair_keys_sha16'])
        if got != exp:
            raise SystemExit(f'{label}: sha16 {got} is not the addendum\'s {exp}: not written')
        out[label] = dict(fork_keys=keys, pair_keys=pairs, keys_sha16=got[0], pair_keys_sha16=got[1])
    Path(a.out).write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    print('written', a.out, {k: (len(v['fork_keys']), len(v['pair_keys'])) for k, v in out.items()}, 'sha16 equal to the addendum')


if __name__ == '__main__':
    sys.exit(main())
