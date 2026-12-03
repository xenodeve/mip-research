"""accelerator_cost.py: a Colab session's expected compute units per card, before the session (AGENTS.md "The accelerator is chosen by
calculation, before every session", 2026-11-25).

  python scripts/colab/accelerator_cost.py --tokens 100000 --slots 8 [--setup-s 656] [--card L4 ...]

units = the card's rate per hour x (setup seconds + generated tokens / the card's total tok/s at that many slots) / 3600

Only measured numbers go in CARDS, each with where it was measured; a card without a measurement prints "no measurement" (it gets a
short speed probe as the first stage of the session it would serve, never a session of its own). A rate is the `colab usage` rate
while that VM was active; tok/s is the total over the answers in flight, on that card, engine and build. Between two measured slot
counts the tok/s is interpolated linearly (an estimate, marked so); past the largest measured count it is not extrapolated.
What must also hold for a card to count, and is not computed here: the model and every slot's KV cache fit its memory at full
context, the build is one the result's label allows (the W4A8 build is sm_89), and the VM's CPU serves MIP's host work.
"""
import argparse
import sys

# 4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, 2026-11-25 (results/token-channel/smoke-l4-2026-11-25.txt): rate 2.33 CU/h; setup 656 s
# (the llama.cpp+MIP build alone 595 s, then the GGUF's download and conversion); 41 tok/s with 1 answer in flight (11,718 tokens in
# 284 s), 72 tok/s in all with 8 in flight (99,989 tokens in 1,382 s)
CARDS = {
    # setup_s 1351 (2026-11-26, results/token-channel/session2-l4-2026-11-25.txt): the session with BOTH builds (stock 646 s, MIP 641 s, model 54 s), 12 vCPU;
    # the 656 s above was one build. 1 in flight: 40.1 tok/s (11,718 tokens in 292.2 s), 37.3 with the signals on; 8 in flight not re-measured (the stage was cut)
    'L4': dict(rate=2.33, setup_s=1351, tok_s={1: 40.1, 8: 72.0}, source='4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4, 2026-11-25 and 2026-11-26'),
    'T4': None,
    'A100': None,
    'H100': None,
    'G4': None,
}


def tok_s_at(table, slots):
    """(tok/s, how): measured at that count, interpolated between two measured counts, or None past the measured range."""
    if slots in table:
        return table[slots], 'measured'
    ks = sorted(table)
    lo = max((k for k in ks if k < slots), default=None)
    hi = min((k for k in ks if k > slots), default=None)
    if lo is None or hi is None:
        return None, 'outside the measured slot counts ' + ', '.join(map(str, ks))
    v = table[lo] + (table[hi] - table[lo]) * (slots - lo) / (hi - lo)
    return v, f'interpolated between {lo} and {hi} slots'


def session_cu(rate, setup_s, tokens, tok_s):
    """Expected compute units of one session: rate (CU/h) x (setup + generation) seconds / 3600."""
    return rate * (setup_s + tokens / tok_s) / 3600


def estimate(card, tokens, slots, setup_s=None):
    """A dict for one card: cu, minutes, how the tok/s was got; or the reason there is no estimate."""
    m = CARDS.get(card)
    if m is None:
        return dict(card=card, estimate=None, why='no measurement')
    v, how = tok_s_at(m['tok_s'], slots)
    if v is None:
        return dict(card=card, estimate=None, why=how)
    s = m['setup_s'] if setup_s is None else setup_s
    seconds = s + tokens / v
    return dict(card=card, estimate=round(session_cu(m['rate'], s, tokens, v), 2), minutes=round(seconds / 60, 1), tok_s=round(v, 1),
                how=how, rate=m['rate'], setup_s=s, source=m['source'])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--tokens', type=int, required=True, help='generated tokens the session is expected to make')
    ap.add_argument('--slots', type=int, required=True, help='answers in flight the job can fill')
    ap.add_argument('--setup-s', type=float, default=None, help='setup seconds (default: the card\'s measured setup)')
    ap.add_argument('--card', nargs='*', default=None)
    args = ap.parse_args(argv)
    for card in args.card or list(CARDS):
        e = estimate(card, args.tokens, args.slots, args.setup_s)
        if e['estimate'] is None:
            print(f'{card}: {e["why"]}')
        else:
            print(f'{card}: {e["estimate"]} CU, {e["minutes"]} min ({e["rate"]} CU/h, setup {e["setup_s"]:g} s, {e["tok_s"]} tok/s at '
                  f'{args.slots} slots, {e["how"]}; {e["source"]})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
