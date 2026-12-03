"""search_tokens.py: how many tokens the model spends on a search software could do at once: trial division, a line `N / d = ...` (or
`\div`, `÷`, `mod`, `rem`) where one dividend N is divided by at least 5 different divisors in the same answer (the D class of
tools/igc/loop_class.py, `_search`, read over the whole answer instead of a loop's tail). Stored records only.
  python scripts/pc/search_tokens.py LABEL=DIR[,DIR...] ...
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
DIV = re.compile(r'(-?\d{3,})\s*(?:/|\\div|÷|\bmod\b|\\bmod|\\pmod\{?|\brem\b)\s*\(?(\d+)')


def lines(out):
    res, start = [], 0
    for i, t in enumerate(out + [198]):
        if t in (198, 271):
            if i > start:
                res.append(out[start:i])
            start = i + 1
    return res


def main():
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    for spec in sys.argv[1:]:
        label, dirs = spec.split('=', 1)
        tot = all_tok = 0
        per = []
        for d in dirs.split(','):
            d = Path(d)
            for x in (d / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
                if not x.strip():
                    continue
                x = json.loads(x)
                ls = [(l, tok.decode(l)) for l in lines(x['out_ids'])]
                by = defaultdict(set)
                for _, s in ls:
                    for a, b in DIV.findall(s):
                        by[a.lstrip('-')].add(b)
                big = {a for a, ds in by.items() if len(ds) >= 5}
                n = sum(len(l) for l, s in ls if any(a.lstrip('-') in big for a, _ in DIV.findall(s)))
                tot += n
                all_tok += len(x['out_ids'])
                if n:
                    per.append((n, f"{x['id']}#{x.get('sample', 0)}", len(x['out_ids'])))
        print(f'## {label}: search-line tokens {tot:,} of {all_tok:,} ({100 * tot / max(1, all_tok):.1f} %), in {len(per)} answers')
        for n, k, m in sorted(per, reverse=True)[:8]:
            print(f'   {k}: {n:,} of {m:,}')


if __name__ == '__main__':
    main()
