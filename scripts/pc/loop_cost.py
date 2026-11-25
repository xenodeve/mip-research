"""loop_cost.py: host cost of each loop detector per token, fed the stored token stream of results/token-channel (CPU only).

Each detector alone in a stream_detect.Stream, every token pushed as new; the time over the tokens fed is its cost per token (ms).
The driver's shape and cover caps are timed as the census replays them (every 256 tokens).

python scripts/pc/loop_cost.py --tok TOKENIZER.json [--answers 6]
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))


def main():
    from tools.igc import loop_onset as lo
    from tools.igc.stream_detect import EarlyCycle, LineBack, RepeatCycle, Stream
    from tools.igc.tir4b import Cover
    from tools.igc.vocab_json import VocabTokenizer
    from loop_census import DIGITS, Shape, question_of
    ap = argparse.ArgumentParser()
    ap.add_argument('--tok', required=True)
    ap.add_argument('--answers', type=int, default=6)
    ap.add_argument('--only', nargs='*', default=None, help='detector names to time (default: all)')
    a = ap.parse_args()
    tok = VocabTokenizer(a.tok)
    xs = []
    for d in ('dev1', 'dev2', 'miss1'):
        p = ROOT / 'results' / 'token-channel' / d / 'b' / 'ids.jsonl'
        xs += [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
    xs = sorted(xs, key=lambda x: -len(x['out_ids']))[:a.answers]
    n = sum(len(x['out_ids']) for x in xs)
    makers = {
        'early_cycle': lambda q: EarlyCycle(), 'repeat_cycle (guard)': lambda q: RepeatCycle(progress=True), 'line_back': lambda q: LineBack(),
        'no_new_fact': lambda q: lo.NoNewFact(2, q), 'recheck_true': lambda q: lo.RecheckTrue(2, q),
        'algorithm_end': lambda q: lo.AlgorithmEnd(q), 'token_run': lambda q: lo.TokenRun(8), 'copy_run': lambda q: lo.CopyPredict(),
    }
    if a.only:
        makers = {k: v for k, v in makers.items() if k in a.only}
    print(f'{len(xs)} longest answers of token-channel arm b, {n:,} tokens (4B NVFP4 W4A8 · llama.cpp+MIP · PC layer text); this PC')
    for name, make in makers.items():
        t0 = time.perf_counter()
        for x in xs:
            st = Stream((198, 271), 248069, [make(question_of(tok, x['prompt_ids']))], decode=tok.decode)
            for t in x['out_ids']:
                st.push(t)
        dt = time.perf_counter() - t0
        print(f'  {name:22s} {1000 * dt / n:.4f} ms/token ({dt:.1f} s)')
    t0 = time.perf_counter()
    for x in xs:
        sh, cv, ids = Shape(), Cover(DIGITS, 32768), x['out_ids']
        for i, t in enumerate(ids):
            sh.feed(t)
            if i % 256 == 255:
                sh.rounds()
                cv.feed(ids[:i + 1], 0)
    dt = time.perf_counter() - t0
    print(f'  {"shape+cover (/256)":22s} {1000 * dt / n:.4f} ms/token ({dt:.1f} s)')


if __name__ == '__main__':
    main()
