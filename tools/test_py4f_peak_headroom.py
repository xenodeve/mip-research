"""py4f_peak_headroom.py's live rule (read rules addendum A11 settled_2026_12_18.kv_growth_term): for the set fresh-1217 the per-answer
headroom of A7's live rule is H = max(the smoke's peak growth, 34,949), and the output carries live_rule, live_rule_n and live; for
fresh-1211, fresh-1211-final and no --set the headroom stays the smoke's growth (11,264 on the smoke2 records) and the output is what
it was. Synthetic banks and smoke records in a temporary folder only: no real record, bank or row is read. CPU only."""
import contextlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('py4f_peak_headroom', ROOT / 'scripts' / 'pc' / 'py4f_peak_headroom.py')
PH = importlib.util.module_from_spec(spec)
spec.loader.exec_module(PH)


def bank_rows(lengths):
    # one fork per length: prompt_ids + prefix_ids of that many tokens in all (the content is zeros: only lengths are read)
    return [dict(prompt_ids=[0] * 1000, prefix_ids=[0] * (n - 1000), prefix_tokens=n - 1000) for n in lengths]


class Fixture(unittest.TestCase):
    # A10b's room bank longest answers (results/modules-1205/py4f-fresh1211-final-bank-addendum.json kv.room.longest8, counts only),
    # one fork per pair of equal values; the smoke: one answer whose peak growth is 11,264 and whose retained continuation is 5,512
    ROOM = [30529, 30042, 28144, 25794, 20000, 15000]
    RIGHT = [17892, 16701, 13422, 13389]

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        bank = self.tmp / 'set'
        bank.mkdir()
        for name, ls in (('room', self.ROOM), ('right', self.RIGHT)):
            (bank / f'bank-{name}.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in bank_rows(ls)), encoding='utf-8')
        arm = self.tmp / 'smoke' / 'fork-bank-room' / 'py4fal'
        arm.mkdir(parents=True)
        rec = dict(id='dev-0', sample=0, prompt_tokens=900, fork_prefix_tokens=2000, tokens=2000 + 5512, injected=0,
                   continuation_tokens=5512, events=[dict(kind='answer rewind', at=2100, cut_tokens=11264 + 2000 - 2100)])
        (arm / 'records.json').write_text(json.dumps([rec]), encoding='utf-8')
        self.bank, self.smoke = bank, self.tmp / 'smoke' / 'fork-bank-room'

    def run_main(self, *extra):
        out = self.tmp / f"out{len(list(self.tmp.glob('out*')))}.json"
        with contextlib.redirect_stdout(io.StringIO()):   # its printout (synthetic lengths) is not what is tested
            PH.main(['--bank-dir', str(self.bank), '--smoke', str(self.smoke), '--out', str(out), *extra])
        return json.loads(out.read_text(encoding='utf-8'))


class LiveGrowthTerm(Fixture):
    def test_the_constant_and_its_sets(self):
        self.assertEqual(PH.KV_GROWTH_FRESH1211, 34949)
        self.assertEqual(PH.KV_GROWTH_SETS, ('fresh-1217',))
        self.assertEqual(PH.live_growth_term('fresh-1217', 11264), 34949)
        for setn in ('fresh-1211', 'fresh-1211-final', 'fresh94', 'smoke', None):
            self.assertEqual(PH.live_growth_term(setn, 11264), 11264)
        self.assertEqual(PH.live_growth_term('fresh-1217', 40000), 40000)   # a max: it can only lower --live

    def test_a10bs_n_at_11264_and_fresh_1217s_lower(self):
        answers = sorted((x for x in self.ROOM for _ in range(2)), reverse=True)
        self.assertEqual(PH.live_rule_n(answers, 11264, 5512), 5)   # A10b kv.room.n: 5 (live 4)
        self.assertEqual(PH.live_rule_n(answers, 34949, 5512), 3)   # the same bank under A11's H: 3

    def test_no_set_and_fresh_1211_unchanged(self):
        plain = self.run_main()
        self.assertEqual(plain['headrooms'], {'retained_py4e_10509': 10509, 'retained_smoke_max_5512': 5512,
                                              'peak_growth_smoke_max_11264': 11264})
        for k in ('live_rule', 'live_rule_n', 'live'):
            self.assertNotIn(k, plain)
        for setn in ('fresh-1211', 'fresh-1211-final'):
            self.assertEqual(self.run_main('--set', setn), plain)

    def test_fresh_1217_uses_34949(self):
        got = self.run_main('--set', 'fresh-1217')
        self.assertEqual(got['headrooms']['a11_kv_growth_term_34949'], 34949)
        self.assertEqual(got['headrooms']['peak_growth_smoke_max_11264'], 11264)   # the smoke's growth kept beside
        rule = got['live_rule']
        self.assertEqual((rule['H'], rule['retained_term'], rule['pool']), (34949, 5512, 262144))
        self.assertEqual(rule['n']['room'], 3)
        self.assertEqual(rule['n']['room'], got['fit']['room']['a11_kv_growth_term_34949']['largest_live_that_fits_with_idle_slot'])
        self.assertEqual((got['live_rule_n'], got['live']), (3, 3))
        plain = self.run_main()
        self.assertEqual(plain['fit']['room']['peak_growth_smoke_max_11264']['largest_live_that_fits_with_idle_slot'], 5)
        self.assertEqual({k: v for k, v in got['fit']['room'].items() if k != 'a11_kv_growth_term_34949'}, plain['fit']['room'])

    def test_a_bank_with_fewer_answers_than_live_max(self):
        answers = [9000, 9000, 4000, 4000]          # 2 forks x 2 samples, as the gate smoke's bank-right
        got = PH.fit(answers, 11264, 5512)
        self.assertEqual(got['live_6']['sum'], sum(answers))
        self.assertEqual(got['live_4_plus_one_idle_slot']['with_headroom'], sum(answers) + 4 * 11264 + 5512)
        self.assertEqual(got['largest_live_that_fits_with_idle_slot'], PH.LIVE_MAX)

    def test_live_is_capped_at_4(self):
        self.ROOM = [5000] * 6
        self.setUp()
        got = self.run_main('--set', 'fresh-1217')
        self.assertGreater(got['live_rule_n'], 4)
        self.assertEqual(got['live'], 4)


if __name__ == '__main__':
    unittest.main()
