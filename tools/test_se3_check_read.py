"""scripts/pc/se3_check_read.py (MIP-Search SE3's check-side read). Synthetic records with invented aliases only: no stored record, no
gold, no engine."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.pc import se3_check_read as S

ALIAS, OTHER = 'Zarnovia', 'Quillmere'
FACT = f'The capital of Plinth is {ALIAS}.'
RIGHT_REPLY, WRONG_REPLY = f'Answer: {ALIAS}', f'Answer: {OTHER}'


def ev_steer(value=FACT, done=True, applied=None):
    e = dict(kind='steered value', what='retrieved', value=value, expr='', done=done)
    if applied is not None:
        e['applied'] = applied
    return e


def marked_events(value=FACT, done=True, applied=True, n=1):
    out = []
    for _ in range(n):
        out += [dict(kind='stream action', by='search_steer', action='step back'), dict(kind='retrieved', applied=applied),
                ev_steer(value, done, None if applied else False)]
    return out


def rec(i, sample, right, reply, events=(), injected=0, think=f'I think {FACT}'):
    return dict(id=i, sample=sample, right=right, text=f'{think}\n</think>\n{reply}', events=list(events), injected=injected,
                answer=[ALIAS])


def ver(*pairs):
    return {k: dict(verdict=v) for k, v in pairs}


ROWS = {f'q{i}': dict(id=f'q{i}', answer=[ALIAS]) for i in range(6)}
ORACLE = {f'q{i}': dict(id=f'q{i}', fact=FACT) for i in range(6)}


class Read(unittest.TestCase):
    def test_atoms_uptake_and_pairs(self):
        arm = [rec('q0', 0, True, RIGHT_REPLY, marked_events(), injected=12),          # marked gain, committed
               rec('q1', 0, False, WRONG_REPLY, marked_events(), injected=12),         # marked, not taken up
               rec('q2', 0, True, RIGHT_REPLY, [], injected=0),                        # unmarked gain
               rec('q3', 0, False, WRONG_REPLY, [dict(kind='loop close')], injected=3)]
        ref = [rec('q0', 0, False, WRONG_REPLY), rec('q1', 0, True, RIGHT_REPLY), rec('q2', 0, False, WRONG_REPLY),
               rec('q3', 0, False, WRONG_REPLY)]
        av = ver(('q0#0', 'same'), ('q1#0', 'same'), ('q2#0', 'hedged'), ('q3#0', 'different'))
        rv = ver(('q0#0', 'different'), ('q1#0', 'same'), ('q2#0', 'different'))   # q3 has no verdict
        r = S.read(ref, arm, rv, av, ROWS, ORACLE)
        a = r['atoms']['counts']
        self.assertEqual((a['steered_value_events'], a['value_eq_oracle'], a['gold_whole'], a['applied'], a['in_thinking']), (2, 2, 2, 2, 2))
        self.assertEqual(r['atoms']['answers_with_no_applied_steer'], dict(injected_zero=1, injected_nonzero=1))
        self.assertEqual(r['uptake']['marked_right'], 1)
        self.assertEqual(r['uptake']['committed_gold_right'], 1)
        self.assertEqual(r['uptake']['marked_wrong'], 1)
        self.assertEqual(r['uptake']['committed_gold_wrong'], 0)
        self.assertEqual(r['uptake']['reader_same_wrong'], 1)
        self.assertEqual((r['marked_answers'], r['marked_q']), (2, 2))
        self.assertEqual(r['touched'], dict(n=2, rule_gain=1, rule_loss=1, reader_gain=1, reader_loss=0))
        self.assertEqual(r['unmarked_pairs'], dict(n=2, rule_gain=1, rule_loss=0, reader_gain=0, reader_loss=0))
        rule = r['pairs_by']['rule']
        self.assertEqual((rule['arm_only'], rule['ref_only'], rule['arm_only_ids']), (2, 1, ['q0#0', 'q2#0']))
        self.assertEqual(r['ref']['no_verdict'], ['q3#0'])
        # disagreement kinds: q1 rule wrong / reader same, q2 rule right / reader hedged (arm)
        self.assertEqual(r['arm']['rule_reader_disagree_kinds'], {'rule wrong / reader same': 1, 'rule right / reader hedged': 1})
        self.assertEqual(r['pairs_by']['rule_and_reader']['arm_only'], 1)

    def test_a_wrong_or_unapplied_or_multiple_atom_is_counted(self):
        arm = [rec('q0', 0, False, WRONG_REPLY, marked_events(value=f'The capital of Plinth is {OTHER}.'), injected=5),
               rec('q1', 0, False, WRONG_REPLY, marked_events(applied=False, done=False), injected=0),
               rec('q2', 0, True, RIGHT_REPLY, marked_events(n=2), injected=0),
               rec('q3', 0, True, RIGHT_REPLY, marked_events(value=f'{ALIAS}x is far.'), injected=4)]
        ref = [rec(f'q{i}', 0, False, WRONG_REPLY) for i in range(4)]
        r = S.read(ref, arm, {}, {}, ROWS, ORACLE)
        at = r['atoms']
        self.assertEqual(at['STOP_atom_without_gold_alias'], ['q0#0', 'q3#0'])   # inside a token is not a whole-token run
        self.assertEqual(at['unapplied'], ['q1#0'])
        self.assertEqual(at['multi_steer_ids'], ['q2#0'])
        self.assertEqual(at['injected_zero_on_applied'], ['q2#0'])
        self.assertEqual(at['counts']['value_eq_oracle'], 3)
        self.assertEqual(at['counts']['applied'], 4)
        self.assertEqual(r['arm']['no_verdict'], ['q0#0', 'q1#0', 'q2#0', 'q3#0'])

    def test_sign_test_matches_the_record(self):
        keys = [f'q{i}#0' for i in range(18)]
        a = {k: i < 17 for i, k in enumerate(keys)}
        f = {k: i == 17 for i, k in enumerate(keys)}
        b = S._block(keys, a, f)
        self.assertEqual((b['arm_only'], b['ref_only'], b['p'], b['passes']), (17, 1, 7.25e-05, True))

    def test_the_output_carries_no_value_text(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            for name, recs, v in (('ref', [rec('q0', 0, False, WRONG_REPLY)], ver(('q0#0', 'different'))),
                                  ('arm', [rec('q0', 0, True, RIGHT_REPLY, marked_events())], ver(('q0#0', 'same')))):
                (tmp / name).mkdir()
                (tmp / name / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
                (tmp / name / 'verdicts.json').write_text(json.dumps(v), encoding='utf-8')
            (tmp / 'rows.jsonl').write_text(json.dumps(ROWS['q0']) + '\n', encoding='utf-8')
            (tmp / 'facts.jsonl').write_text(json.dumps(ORACLE['q0']) + '\n', encoding='utf-8')
            r = S.read_dirs(tmp / 'ref', tmp / 'arm', tmp / 'rows.jsonl', tmp / 'facts.jsonl')
            blob = json.dumps(r) + S.summary(r)
            for word in (ALIAS, OTHER, 'Plinth'):
                self.assertNotIn(word, blob)
            self.assertEqual(r['uptake']['committed_gold_right'], 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
