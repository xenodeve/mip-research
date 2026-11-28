"""preflight.check_signals: an answer --system-route (a) wrote at once has no engine signals, and is counted from records.json."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
import preflight  # noqa: E402


def _run(tmp, n_signals, records):
    d = Path(tmp)
    (d / 'report.json').write_text(json.dumps({'channel': {'signal tokprob': 3}}), encoding='utf-8')
    (d / 'signals.jsonl').write_text(''.join(json.dumps({'synthetic': True, 'tokprob': {'n': 2}}) + '\n'
                                             for _ in range(n_signals)), encoding='utf-8')
    (d / 'records.json').write_text(json.dumps(records), encoding='utf-8')
    return d


ROUTE = {'events': [{'kind': 'exact answer', 'at': 0, 'model_tokens': 0, 'via': 'route'}]}
PLAIN = {'events': [{'kind': 'steered value'}]}


class CheckSignals(unittest.TestCase):
    def test_route_a_answer_is_not_expected_in_signals(self):
        with tempfile.TemporaryDirectory() as t:
            d = _run(t, 4, [ROUTE, PLAIN, PLAIN, PLAIN, PLAIN])
            self.assertEqual(preflight.check_signals(d, ['tokprob'], 5), [])

    def test_a_missing_answer_still_fails(self):
        with tempfile.TemporaryDirectory() as t:
            d = _run(t, 3, [ROUTE, PLAIN, PLAIN, PLAIN, PLAIN])
            self.assertTrue(any('signals.jsonl holds 3' in f for f in preflight.check_signals(d, ['tokprob'], 5)))

    def test_without_route_every_answer_needs_signals(self):
        with tempfile.TemporaryDirectory() as t:
            d = _run(t, 4, [PLAIN] * 5)
            self.assertTrue(any('not 5' in f for f in preflight.check_signals(d, ['tokprob'], 5)))

    def test_a_route_event_after_generation_does_not_count(self):
        late = {'events': [{'kind': 'exact answer', 'at': 900, 'model_tokens': 900, 'via': 'route'}]}
        with tempfile.TemporaryDirectory() as t:
            d = _run(t, 4, [late, PLAIN, PLAIN, PLAIN, PLAIN])
            self.assertTrue(any('not 5' in f for f in preflight.check_signals(d, ['tokprob'], 5)))


if __name__ == '__main__':
    unittest.main()
