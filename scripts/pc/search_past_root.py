"""search_past_root.py: of the trial-division lines (search_tokens.py), the tokens on lines whose divisor is past the square root of the
dividend. Trial division of N by d > sqrt(N) can find no factor that a smaller divisor did not already find (a factor above the root
pairs with one below it), so such a line is past the end of the search by mathematics, whatever the question.
  python scripts/pc/search_past_root.py LABEL=DIR[,DIR...] ...
"""
import json
import sys
from collections import defaultdict
from math import isqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.pc.search_tokens import DIV  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')


def main():
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained('C:/Users/xenod/mip-work/q4b-hf')
    for spec in sys.argv[1:]:
        label, dirs = spec.split('=', 1)
        srch = past = 0
        per = []
        for d in dirs.split(','):
            for x in (Path(d) / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
                if not x.strip():
                    continue
                x = json.loads(x)
                out, pos, segs = x['out_ids'], 0, []
                for i, t in enumerate(out + [198]):
                    if t in (198, 271):
                        if i > pos:
                            segs.append((i - pos, tok.decode(out[pos:i])))
                        pos = i + 1
                by = defaultdict(set)
                for _, s in segs:
                    for a, b in DIV.findall(s):
                        by[a.lstrip('-')].add(b)
                big = {a for a, ds in by.items() if len(ds) >= 5}
                n = p = 0
                for length, s in segs:
                    hits = [(int(a.lstrip('-')), int(b)) for a, b in DIV.findall(s) if a.lstrip('-') in big]
                    if hits:
                        n += length
                        if all(b > isqrt(a) for a, b in hits):
                            p += length
                srch += n
                past += p
                if p:
                    per.append((p, n, f"{x['id']}#{x.get('sample', 0)}"))
        print(f'## {label}: search-line tokens {srch:,}, past the square root {past:,} ({100 * past / max(1, srch):.0f} %)')
        for p, n, k in sorted(per, reverse=True)[:6]:
            print(f'   {k}: {p:,} of {n:,}')


if __name__ == '__main__':
    main()
