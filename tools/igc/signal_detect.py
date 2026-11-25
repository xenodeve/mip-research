"""signal_detect.py: stream detectors that read the engine's signals (channel_signals.py), record only (2026-11-25).

A detector names the signals it needs (`needs`); on an engine that does not give them it is skipped and the run's report says
`off: signal not available` (stream_detect.Stream, detect_report.run_report). None of these acts: `acts = False`, and they are not
registered by any flag yet; they are the call points D11 (the model's probability on digits) and the MoE router (D7) are written at.

DigitProb(digit_ids)    needs tokprob: at every digit token of the thinking, the token's raw probability, counted in bands
RouterSeen()            needs router: per token, the router's picks are there; counts tokens and layers (the MoE router's call point)
"""
from collections import Counter

from tools.igc.stream_detect import Detector

BANDS = (0.5, 0.9, 0.99)   # p below each: counted, so a run's report shows how sure the model was of the digits it wrote


class DigitProb(Detector):
    name, acts, latch, phases = 'digit_prob', False, False, ('think',)
    needs = ('tokprob',)
    condition = 'a digit token the model sampled in the thinking (D11: its probability under the raw softmax, record only)'

    def __init__(self, digit_ids):
        self.digits = set(digit_ids)
        self.reader_counts = Counter()

    def feed(self, stream, i, new):
        if not new or stream.tokens[i] not in self.digits:
            return None
        tp = (stream.sig or {}).get('tokprob')
        if tp is None or tp.get('p') is None:
            self.reader_counts['digit without p'] += 1
            return None
        p = float(tp['p'])
        self.reader_counts['digits'] += 1
        for b in BANDS:
            if p < b:
                self.reader_counts[f'p < {b}'] += 1
        return None


class RouterSeen(Detector):
    name, acts, latch = 'router_seen', False, False
    needs = ('router',)
    condition = 'a token of a mixture-of-experts model with the router\'s picks (the MoE router\'s call point, record only)'

    def __init__(self):
        self.reader_counts = Counter()

    def feed(self, stream, i, new):
        if not new:
            return None
        r = (stream.sig or {}).get('router')
        if r is None:
            self.reader_counts['token without picks'] += 1
            return None
        self.reader_counts['tokens'] += 1
        self.reader_counts['layers'] += len(r['ids'])
        return None
