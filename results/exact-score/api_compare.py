"""The exact scorer against the API reader's verdicts on record (master plan T14 gate). Sources: every `verdicts.json` beside a
`records.json` under results/token-channel (4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer). The reader is not called (no key on this
machine); its stored verdicts are read. Prints every answer where the two disagree; MATH rows by id only.

    python results/exact-score/api_compare.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.igc import exact_score  # noqa: E402


def main():
    total = Counter()
    for v in sorted((ROOT / 'results' / 'token-channel').glob('*/*/verdicts.json')):
        recs = json.loads((v.parent / 'records.json').read_text(encoding='utf-8'))
        verdicts = json.loads(v.read_text(encoding='utf-8'))
        for r in recs:
            key = f"{r['id']}#{r['sample']}"
            api = verdicts.get(key)
            if api is None:
                continue
            e = exact_score.score(r['text'], r['answer'], finish=r.get('finish'))
            reader = api['verdict']   # 'same' | 'different' | other
            mine = e['verdict']
            agree = (reader == 'same' and mine == exact_score.RIGHT) or (reader == 'different' and mine == exact_score.WRONG)
            kind = 'agree' if agree else ('exact cannot decide' if mine == exact_score.UNDECIDED else 'disagree')
            total[kind] += 1
            if not agree:
                private = r.get('suite') == 'stdmath'
                print(f"{v.parent.relative_to(ROOT)} {key}: reader {reader} ({'' if private else api.get('value')}), exact {mine} ({e['sub']})"
                      + ('' if private else f"  boxes {[b['text'] for b in e['boxes']]}  gold {r['answer']}"))
    print(dict(total))


if __name__ == '__main__':
    main()
