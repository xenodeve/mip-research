"""ban_carry_bench.py (PB-46 (i), LANTA job 6810794): the cost of a ban step while a reply rebuilds its ban round after round with one
more value proved false and the same answer line written again, with and without the BanCache carried across the rebuilds. CPU only, no
engine. The model's own pieces (`--tok`), the test record of tools/test_code_check (box 'bca', no set's gold); values made here
('cab' + a number, all proved false against the box); each round a new CodeBanRead with the first r values, then the answer line's slot
texts one character at a time (its slot kind and text from code_check.slot_of, as the ban reads them), `ban()` timed at each. Without
the carry each round starts with nothing walked (the frozen tree's behaviour); with it the Rollout's BanCache is handed to each round's
ban. Prints counts and times only. argv: --tok DIR [--rounds N] [--line TEXT-LEN] [--out JSON]"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--tok', required=True)
    p.add_argument('--rounds', type=int, default=50)
    p.add_argument('--line', type=int, default=12, help='characters of the answer value written each round')
    p.add_argument('--out')
    a = p.parse_args(argv)
    from transformers import AutoTokenizer
    from tools.igc import code_check as CC
    from tools.igc.token_trie import vocab_pieces
    from tools.test_code_check import record
    tok = AutoTokenizer.from_pretrained(a.tok)
    pieces = vocab_pieces(tok)
    rec = record()
    values = [f"cab{i}" for i in range(1, a.rounds + 1)]
    head = "[ANSWER]\nassert f('abc', 1) == "
    body = "'cab" + ''.join(str(i % 10) for i in range(1, a.line + 1)) + "'"
    texts = [head + body[:j] for j in range(len(body) + 1)]
    res = {}
    for carry in (False, True):
        cache = CC.BanCache() if carry else None
        rows, equal = [], 0
        for r in range(1, a.rounds + 1):
            cb = CC.CodeBanRead(rec, [('bench', v) for v in values[:r]], pieces)
            if cache is not None:
                cb.ban_cache = cache
            ms, walked = [], 0
            for t in texts:
                t0 = time.perf_counter()
                got = cb.ban(t)
                ms.append((time.perf_counter() - t0) * 1e3)
                walked += bool(cb.__dict__.get('_walked'))
                if carry and r in (1, a.rounds // 2, a.rounds):
                    equal += got[0] == cb._ban_reference(t)[0]
            rows.append(dict(values=r, steps=len(ms), walked=walked, mean_ms=round(sum(ms) / len(ms), 2), max_ms=round(max(ms), 1)))
        res['carry' if carry else 'no_carry'] = dict(rounds=rows, reference_checks_equal=equal if carry else None)
        print('carry' if carry else 'no carry', [(x['values'], x['mean_ms']) for x in rows[::max(1, len(rows) // 10)]], flush=True)
    res['reference_checks'] = 3 * len(texts)
    print(json.dumps(dict(reference_checks=res['reference_checks'], equal=res['carry']['reference_checks_equal'])), flush=True)
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 0 if res['carry']['reference_checks_equal'] == res['reference_checks'] else 1


if __name__ == '__main__':
    sys.exit(main())
