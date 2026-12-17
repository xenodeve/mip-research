"""scripts/pc/se5_fork_read.py on synthetic records only (no stored record, gold or reply is read)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('se5_fork_read_t', ROOT / 'scripts/pc/se5_fork_read.py')
S5 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S5)

# a synthetic bank of 4 rows: q1 (forks #0, #1), q2#0, simpleqa-q3#0
BANK = [dict(id='popqa-1', sample=0, answer=['Alpha']), dict(id='popqa-1', sample=1, answer=['Alpha']),
        dict(id='popqa-2', sample=0, answer=['Beta']), dict(id='simpleqa-3', sample=0, answer=['Gamma'])]
ELIG = dict(bank_sha256=None, oracle_sha256='o' * 64,
            forms=dict(fact_line=dict(left_out_keys=[]), passage=dict(left_out_keys=['popqa-2#0']),
                       subject_relation=dict(left_out_keys=[])))
EXTRACT = dict(forms=dict(fact_line=dict(not_exact=[]), passage=dict(not_exact=[]),
                          subject_relation=dict(not_exact=[dict(fork='simpleqa-3#0', kind='wrong')])))
EXPECT = dict(fact_line=4, passage=3, subject_relation=3)
GOLD = {'popqa-1': 'Alpha', 'popqa-2': 'Beta', 'simpleqa-3': 'Gamma'}


def rec(orig_key, k, right, value=None, finish='stop', applied=True, text='</think>Alpha.', form='fact_line'):
    qid, s = orig_key.rsplit('#', 1)
    ev = []
    if value is not None:
        ev = [dict(kind='retrieved', applied=applied, form=form),
              dict(kind='steered value', what='retrieved', value=value, done=applied)]
    return dict(id=qid, sample=int(s) * 2 + k, orig_key=orig_key, fork_k=k, seed=hash((orig_key, k)) % 1000, right=right,
                finish=finish, events=ev, tokens=10, text=text, answer=[GOLD[qid]])


def arm_json(form):
    return dict(search_form=form, arm='fact', samples=2, seed=1, oracle_sha256='o' * 64)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'run'
        self.bank = Path(self.tmp.name) / 'bank.jsonl'
        self.bank.write_text(''.join(json.dumps(r) + '\n' for r in BANK), encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, form, recs, same=None):
        d = self.root / form / 'fact'
        d.mkdir(parents=True, exist_ok=True)
        (d / 'records.json').write_text(json.dumps(recs), encoding='utf-8')
        (d / 'arm.json').write_text(json.dumps(arm_json(form)), encoding='utf-8')
        same = same if same is not None else {f"{r['id']}#{r['sample']}": r['right'] for r in recs}
        (d / 'verdicts.json').write_text(json.dumps({k: dict(verdict='same' if v else 'different') for k, v in same.items()}),
                                         encoding='utf-8')

    def full_ref(self, right=True):
        return [rec(f"{r['id']}#{r['sample']}", k, right, value=GOLD[r['id']] + ' is it.') for r in BANK for k in (0, 1)]

    def read(self, forms=('passage', 'subject_relation')):
        el = dict(ELIG, bank_sha256=__import__('hashlib').sha256(self.bank.read_bytes()).hexdigest())
        return S5.read(self.root, self.bank, el, EXTRACT, forms=forms, expect=EXPECT)['forms']


class PairList(Base):
    def test_forks_less_left_out_and_no_gold(self):
        keys = [S5.fork_key(r) for r in BANK]
        self.assertEqual(S5.eligible_forks(keys, ELIG, EXTRACT, 'passage'), ['popqa-1#0', 'popqa-1#1', 'simpleqa-3#0'])
        self.assertEqual(S5.eligible_forks(keys, ELIG, EXTRACT, 'subject_relation'), ['popqa-1#0', 'popqa-1#1', 'popqa-2#0'])
        self.assertEqual(len(S5.pair_list(S5.eligible_forks(keys, ELIG, EXTRACT, 'fact_line'))), 8)

    def test_real_files_give_the_pinned_counts(self):
        el = json.loads(S5.DEF_ELIGIBLE.read_text(encoding='utf-8'))
        eg = json.loads(S5.DEF_EXTRACT.read_text(encoding='utf-8'))
        sr_out = set(el['forms']['subject_relation']['left_out_keys']) | set(S5.no_gold_forks(eg, 'subject_relation'))
        self.assertEqual(len(S5.no_gold_forks(eg, 'subject_relation')), 11)
        self.assertEqual(55 - len(sr_out), S5.EXPECT_FORKS['subject_relation'])
        self.assertEqual(55 - len(el['forms']['passage']['left_out_keys']), S5.EXPECT_FORKS['passage'])
        self.assertEqual(S5.no_gold_forks(eg, 'passage'), [])

    def test_bank_writer_drops_the_gold_less_and_takes_first(self):
        out = Path(self.tmp.name) / 'b.jsonl'
        r = S5.write_bank('subject_relation', self.bank, out, ELIG, EXTRACT)
        self.assertEqual(r['written'], 3)
        self.assertNotIn('simpleqa-3', out.read_text(encoding='utf-8'))
        r = S5.write_bank('passage', self.bank, out, ELIG, EXTRACT, first=1)
        self.assertEqual(r['written'], 1)
        self.assertEqual([S5.fork_key(json.loads(x)) for x in out.read_text(encoding='utf-8').splitlines()], ['popqa-1#0'])


class Read(Base):
    def test_reference_missing_makes_the_read_invalid_and_the_pair_unscored(self):
        ref = [r for r in self.full_ref() if not (r['orig_key'] == 'popqa-1#0' and r['fork_k'] == 0)]
        self.put('fact_line', ref)
        self.put('passage', [rec(k, j, True, value='Alpha x', form='passage') for k, j in
                             (('popqa-1#0', 0), ('popqa-1#0', 1), ('popqa-1#1', 0), ('popqa-1#1', 1))])
        out = self.read(('passage',))['passage']
        self.assertFalse(out['valid'])
        self.assertEqual(out['reference_missing'], ['popqa-1#0/0'])
        self.assertEqual(out['pairs'], 6)
        self.assertEqual(out['pairs_scored'], 5)

    def test_missing_form_record_counts_wrong(self):
        self.put('fact_line', self.full_ref(right=False))
        self.put('passage', [rec('popqa-1#0', 0, True, value='Alpha', form='passage')])
        out = self.read(('passage',))['passage']
        self.assertTrue(out['valid'])
        self.assertEqual(len(out['form_missing_counted_wrong']), 5)
        self.assertEqual(out['scores']['rule']['form_only'], 1)
        self.assertEqual(out['scores']['rule']['neither'], 5)

    def test_length_counts_wrong_even_when_right(self):
        self.put('fact_line', self.full_ref(right=False))
        self.put('passage', [rec(k, j, True, value='Alpha', finish='length', form='passage') for k, j in
                             S5.pair_list(['popqa-1#0', 'popqa-1#1', 'simpleqa-3#0'])])
        out = self.read(('passage',))['passage']
        self.assertEqual(out['scores']['rule']['form_right'], 0)
        self.assertEqual(out['scores']['reader']['form_right'], 0)
        self.assertEqual(out['runaways']['form'], 6)

    def test_smoke_folder_is_refused(self):
        self.put('fact_line', self.full_ref())
        self.put('passage', [])
        (self.root / S5.SMOKE).write_text('', encoding='utf-8')
        out = self.read(('passage',))['passage']
        self.assertFalse(out['valid'])
        self.assertIn('smoke folder', out['refused'])
        self.assertFalse(out['pass_rule_and_reader'])

    def test_wrong_form_in_arm_json_is_refused(self):
        self.put('fact_line', self.full_ref())
        self.put('passage', [])
        (self.root / 'passage' / 'fact' / 'arm.json').write_text(json.dumps(arm_json('fact_line')), encoding='utf-8')
        self.assertFalse(self.read(('passage',))['passage']['valid'])

    def test_wrong_atom_is_listed(self):
        self.put('fact_line', self.full_ref())
        self.put('passage', [rec('popqa-1#0', 0, True, value='Alphabet soup', form='passage'),
                             rec('popqa-1#0', 1, True, value='the Alpha line', form='passage')])
        out = self.read(('passage',))['passage']
        self.assertEqual(out['stop_wrong_atom']['STOP_wrong_atom'], ['popqa-1#0/0'])
        self.assertEqual(out['reference_atoms']['STOP_wrong_atom'], [])

    def test_applied_steer_with_no_steered_value_marks_the_atom_check_incomplete(self):
        self.put('fact_line', self.full_ref())
        r = rec('popqa-1#0', 0, True, value='Alpha', form='passage')
        r['events'] = [e for e in r['events'] if e['kind'] == 'retrieved']
        self.put('passage', [r])
        a = self.read(('passage',))['passage']['stop_wrong_atom']
        self.assertEqual(a['steer_applied_without_steered_value'], ['popqa-1#0/0'])
        self.assertFalse(a['atom_check_complete'])

    def test_bank_sha_mismatch_is_invalid(self):
        self.put('fact_line', self.full_ref())
        self.put('passage', [])
        out = S5.read(self.root, self.bank, dict(ELIG, bank_sha256='x'), EXTRACT, forms=('passage',), expect=EXPECT)['forms']['passage']
        self.assertFalse(out['valid'])

    def test_right_to_wrong_wide_and_narrow(self):
        self.put('fact_line', self.full_ref(right=True))
        self.put('passage', [
            # wrong, steer applied, the reply commits to a word only the form's extract holds: wide and narrow
            rec('popqa-1#0', 0, False, value='Alpha met Delta', text='</think>Delta.', form='passage'),
            # wrong, steer applied, the reply's word is in neither extract: wide only
            rec('popqa-1#0', 1, False, value='Alpha met Delta', text='</think>Omega.', form='passage'),
            # wrong, steer not applied: in neither list
            rec('popqa-1#1', 0, False, value='Alpha met Delta', applied=False, text='</think>Delta.', form='passage'),
        ])
        out = self.read(('passage',))['passage']
        self.assertEqual(out['STOP_right_to_wrong_wide'], ['popqa-1#0/0', 'popqa-1#0/1'])
        self.assertEqual(out['lead_right_to_wrong_value_in_form_extract_only'], ['popqa-1#0/0'])
        self.assertEqual({x['by'] for x in out['right_to_wrong_steer_applied']}, {'rule', 'reader'})

    def test_lead_drops_the_question_words(self):
        f = rec('popqa-1#0', 0, False, value='Alpha met Delta', text='</think>Delta.', form='passage')
        r = rec('popqa-1#0', 0, True, value='Alpha is it.')
        self.assertTrue(S5.narrow(f, r, 'Who is it?'))
        self.assertFalse(S5.narrow(f, r, 'Whom did Delta meet?'))

    def test_pass_rule_boundary(self):
        # subject_relation: 3 forks x 2 = 6 pairs. 5 form-only (+1 both) passes (p = 1/32); 4 form-only does not (p = 1/16).
        pairs = S5.pair_list(['popqa-1#0', 'popqa-1#1', 'popqa-2#0'])
        for n_only, passes in ((5, True), (4, False)):
            ref = [rec(k, j, (k, j) == pairs[-1], value=GOLD[k.rsplit('#', 1)[0]]) for k, j in pairs] + \
                  [rec('simpleqa-3#0', j, False, value='Gamma') for j in (0, 1)]
            self.put('fact_line', ref)
            form = [rec(k, j, i < n_only or (k, j) == pairs[-1], value=GOLD[k.rsplit('#', 1)[0]], form='subject_relation')
                    for i, (k, j) in enumerate(pairs)]
            self.put('subject_relation', form)
            out = self.read(('subject_relation',))['subject_relation']
            self.assertTrue(out['valid'])
            for sc in ('rule', 'reader'):
                self.assertEqual(out['scores'][sc]['form_only'], n_only)
                self.assertEqual(out['scores'][sc]['passes'], passes)
            self.assertEqual(out['pass_rule_and_reader'], passes)

    def test_reader_missing_verdicts(self):
        ref = self.full_ref()
        self.put('fact_line', ref, same={})
        self.put('passage', [rec('popqa-1#0', 0, True, value='Alpha', form='passage')], same={})
        out = self.read(('passage',))['passage']
        self.assertFalse(out['reader_complete'])
        self.assertEqual(len(out['reference_no_verdict']), 6)
        self.assertEqual(out['scores']['reader']['form_right'], 0)
        self.assertFalse(out['pass_rule_and_reader'])

    def test_output_holds_no_text(self):
        self.put('fact_line', self.full_ref())
        self.put('passage', [rec('popqa-1#0', 0, False, value='Alpha met Delta', text='</think>Delta.', form='passage')])
        blob = json.dumps(self.read(('passage',)))
        for word in ('Alpha', 'Delta', 'Beta', 'Gamma', 'same', 'different'):
            self.assertNotIn(word, blob)



class SmokeExtract(Base):
    """smoke(): the steered value against the form's own extract (an extractor stands in for the retriever)."""

    def setUp(self):
        super().setUp()
        self.oracle = {q: dict(id=q, fact=f'{g} is it.') for q, g in GOLD.items()}

    def put_smoke(self, form, value):
        d = self.root / form
        d.mkdir(parents=True, exist_ok=True)
        (d / 'bank.jsonl').write_text(json.dumps(dict(id='popqa-1', sample=0, question='q?')) + '\n', encoding='utf-8')
        self.put(form, [rec('popqa-1#0', 0, True, value=value, form=form)])

    def run_smoke(self, extract):
        return S5.smoke(self.root, self.oracle, lambda form, row: extract[form])

    def test_steered_equals_form_extract_differs_from_oracle(self):
        for f in S5.FORMS:
            self.put_smoke(f, 'Alpha is it. More text.' if f == 'passage' else 'Alpha is it.')
        out = self.run_smoke(dict(fact_line='Alpha is it.', passage='Alpha is it. More text.', subject_relation='Alpha is it.'))
        row = out['passage']['rows'][0]
        self.assertTrue(row['steered_eq_form_extract'])
        self.assertFalse(row['form_extract_eq_oracle_line'])
        self.assertFalse(row['steered_eq_oracle_line'])
        self.assertTrue(out['fact_line']['rows'][0]['form_extract_eq_oracle_line'])

    def test_form_steering_the_fact_line_is_caught(self):
        for f in S5.FORMS:
            self.put_smoke(f, 'Alpha is it.')
        out = self.run_smoke(dict(fact_line='Alpha is it.', passage='Alpha is it. More text.', subject_relation='Alpha is it.'))
        row = out['passage']['rows'][0]
        self.assertFalse(row['steered_eq_form_extract'])
        self.assertTrue(row['steered_eq_oracle_line'])

    def test_no_extract_for_the_row(self):
        for f in S5.FORMS:
            self.put_smoke(f, 'Alpha is it.')
        out = self.run_smoke(dict(fact_line=None, passage=None, subject_relation=None))
        row = out['passage']['rows'][0]
        self.assertFalse(row['form_extract_found'])
        self.assertFalse(row['steered_eq_form_extract'])

    def test_without_extractor_no_new_keys(self):
        self.put_smoke('fact_line', 'Alpha is it.')
        out = S5.smoke(self.root, self.oracle)
        self.assertNotIn('steered_eq_form_extract', out['fact_line']['rows'][0])

if __name__ == '__main__':
    unittest.main()
