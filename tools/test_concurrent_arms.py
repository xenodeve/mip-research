"""Colab session 3's concurrent stage (the developer's decision of 2026-11-27: the arms run at once on one llama-server):
- tools/igc/channel_mux.py: each request reaches its own run's service; the union hello; an ask after a token that is a trigger only
  in another run is answered with an empty plan here and its dist and cand are dropped; the watch list cut per run; an untagged
  request is served unsteered;
- scripts/colab/slot_plan.py: the slot rule (the smallest np within 10 % of the best that holds every arm; the fallback; the live
  counts; the KV pool);
- scripts/colab/run_concurrent.py: every arm at once, each cut at its own budget, every finished arm's records complete, nothing
  shared between arms' out folders, a spec that shares one refused;
- with a tokenizer (MIP_TOK), end to end: the fake llama-server (scripts/pc/fake_llama_server.py, the shim's side in Python) and three
  real tir4b arms at once through the mux; every arm's records complete; the record-only arm's ids.jsonl equal to the same arm run
  alone on its own server (the mux changes no token).
No model, no Colab, no model-written code."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from tools.igc.channel_mux import ChannelMux

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'colab'))
import slot_plan  # noqa: E402
import run_concurrent  # noqa: E402


class FakeService:
    """A run's service as the shim sees it: a hello with its triggers, every line it gets kept, an `ask` answered with a plan whose
    after_ban names the service (so the test sees who answered)."""
    def __init__(self, triggers, mark, watch=None, think_close=5, number_start=(7,)):
        self.got, self.mark, self.watch = [], mark, watch
        self.hello = dict(t='hello', triggers=list(triggers), think_close=think_close, number_start=list(number_start))
        self.srv = socket.socket()
        self.srv.bind(('127.0.0.1', 0))
        self.srv.listen(4)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.serve, args=(c,), daemon=True).start()

    def serve(self, c):
        f = c.makefile('rw', encoding='utf-8', newline='\n')
        f.write(json.dumps(self.hello) + '\n')
        if self.watch:
            f.write(json.dumps(dict(t='watch', ids=self.watch)) + '\n')
        f.flush()
        for line in f:
            m = json.loads(line)
            self.got.append(m)
            if m['t'] == 'ask':
                f.write(json.dumps(dict(t='plan', slot=m['slot'], seq=m['seq'], dag=None, after_ban=[self.mark], soft=[])) + '\n')
                f.flush()

    def close(self):
        self.srv.close()


class Shim:
    """The server's shim side: one connection, a reader keeping every message."""
    def __init__(self, port):
        self.s = socket.create_connection(('127.0.0.1', port))
        self.f = self.s.makefile('rw', encoding='utf-8', newline='\n')
        self.msgs, self.cv = [], threading.Condition()
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.f:
            with self.cv:
                self.msgs.append(json.loads(line))
                self.cv.notify_all()

    def send(self, **m):
        self.f.write(json.dumps(m) + '\n')
        self.f.flush()

    def wait(self, pred, timeout=5):
        with self.cv:
            ok = self.cv.wait_for(lambda: any(pred(m) for m in self.msgs), timeout)
            return [m for m in self.msgs if pred(m)] if ok else []


def until(pred, timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.02)
    return pred()


class Mux(unittest.TestCase):
    def setUp(self):
        self.a = FakeService([10, 11], 'A', watch=[50, 51])
        self.b = FakeService([10, 11, 12], 'B', watch=[50, 52])   # 12: a trigger of B only (as the tracker's are best's only)
        self.mux = ChannelMux({'armA': self.a.port, 'armB': self.b.port})
        self.port = self.mux.start()

    def tearDown(self):
        self.mux.stop()
        self.a.close()
        self.b.close()

    def test_routing_union_and_local_asks(self):
        shim = Shim(self.port)
        hellos = shim.wait(lambda m: m['t'] == 'hello' and m['triggers'] == [10, 11, 12])
        self.assertTrue(hellos, shim.msgs)
        self.assertEqual((hellos[-1]['think_close'], hellos[-1]['number_start']), (5, [7]))
        self.assertTrue(shim.wait(lambda m: m['t'] == 'watch' and m['ids'] == [50, 51, 52]))
        shim.send(t='open', mip_id='armA/dm_x-1#0#0', slot=1, n_prompt=3, probs=8)
        shim.send(t='open', mip_id='armB/dm_x-1#0#0', slot=2, n_prompt=3, probs=8)
        shim.send(t='ask', slot=1, seq=0)
        shim.send(t='ask', slot=2, seq=0)
        self.assertTrue(shim.wait(lambda m: m['t'] == 'plan' and m['slot'] == 1 and m['after_ban'] == ['A']))
        self.assertTrue(shim.wait(lambda m: m['t'] == 'plan' and m['slot'] == 2 and m['after_ban'] == ['B']))
        # token 12 is a trigger in the union but not in A: A's ask is answered here, its dist and cand dropped
        shim.send(t='tok', slot=1, id=12, w=[[50, 0.1], [52, 0.2]])
        shim.send(t='ask', slot=1, seq=1)
        local = shim.wait(lambda m: m['t'] == 'plan' and m['slot'] == 1 and m['seq'] == 1)
        self.assertEqual(local[0]['dag'], None)
        self.assertEqual(local[0]['after_ban'], [])
        self.assertNotIn('bias', local[0])
        shim.send(t='dist', slot=1, seq=1, top=[[1, 0.5]])
        shim.send(t='cand', slot=1, seq=1, n=4, drawn=[12, 0.9], allowed=[])
        # the same token in B is B's trigger: its ask reaches B
        shim.send(t='tok', slot=2, id=12)
        shim.send(t='ask', slot=2, seq=1)
        self.assertTrue(shim.wait(lambda m: m['t'] == 'plan' and m['slot'] == 2 and m['seq'] == 1 and m['after_ban'] == ['B']))
        # token 10 is A's trigger: forwarded
        shim.send(t='tok', slot=1, id=10)
        shim.send(t='ask', slot=1, seq=2)
        self.assertTrue(shim.wait(lambda m: m['t'] == 'plan' and m['slot'] == 1 and m['seq'] == 2 and m['after_ban'] == ['A']))
        # an untagged request: served unsteered, nothing reaches a service
        shim.send(t='open', mip_id='dm_x-1#0#0', slot=3, n_prompt=3, probs=8)
        shim.send(t='ask', slot=3, seq=0)
        un = shim.wait(lambda m: m['t'] == 'plan' and m['slot'] == 3)
        self.assertEqual(un[0]['dag'], None)
        self.assertTrue(until(lambda: len([m for m in self.a.got if m['t'] == 'ask']) == 2))
        slots_a = {m.get('slot') for m in self.a.got}
        slots_b = {m.get('slot') for m in self.b.got}
        self.assertEqual(slots_a, {1})
        self.assertEqual(slots_b, {2})
        self.assertEqual([m['seq'] for m in self.a.got if m['t'] == 'ask'], [0, 2])   # never seq 1
        self.assertFalse([m for m in self.a.got if m['t'] in ('dist', 'cand')])
        tok_a = [m for m in self.a.got if m['t'] == 'tok' and m['id'] == 12][0]
        self.assertEqual(tok_a['w'], [[50, 0.1]])   # its own watch list only
        st = self.mux.stats()
        self.assertEqual(st.get('local asks'), 1)
        self.assertEqual(st.get('unrouted opens'), 1)
        self.assertEqual((st.get('armA opens'), st.get('armB opens')), (1, 1))

    def test_a_run_whose_service_joins_late_updates_the_hello(self):
        self.mux.stop()
        late = FakeService([10, 13], 'L')
        port_late = late.port
        late.close()   # not up when the shim connects
        mux = ChannelMux({'armA': self.a.port, 'late': port_late})
        port = mux.start()
        try:
            shim = Shim(port)
            self.assertTrue(shim.wait(lambda m: m['t'] == 'hello' and m['triggers'] == [10, 11]))
            again = FakeService([10, 13], 'L')
            mux.arms['late'] = ('127.0.0.1', again.port)
            # the session made at connect holds its own copy: a new port is a new arm only for a new connection; the shim's
            # first open of the tag connects on demand (the run posted, so its service is up)
            shim2 = Shim(port)
            self.assertTrue(shim2.wait(lambda m: m['t'] == 'hello' and m['triggers'] == [10, 11, 13]))
            shim2.send(t='open', mip_id='late/r-1#0#0', slot=9, n_prompt=1, probs=0)
            shim2.send(t='ask', slot=9, seq=0)
            self.assertTrue(shim2.wait(lambda m: m['t'] == 'plan' and m['slot'] == 9 and m['after_ban'] == ['L']))
            again.close()
        finally:
            mux.stop()

    def test_a_hello_that_differs_in_the_tokenizer_is_not_used(self):
        self.mux.stop()
        odd = FakeService([10], 'O', think_close=6)
        mux = ChannelMux({'armA': self.a.port, 'odd': odd.port})
        port = mux.start()
        try:
            shim = Shim(port)
            time.sleep(0.5)
            shim.send(t='open', mip_id='odd/r-1#0#0', slot=4, n_prompt=1, probs=0)
            shim.send(t='ask', slot=4, seq=0)
            plan = shim.wait(lambda m: m['t'] == 'plan' and m['slot'] == 4)
            self.assertEqual(plan[0]['after_ban'], [])   # answered here, unsteered
            self.assertGreaterEqual(mux.stats().get('hello mismatch', 0), 1)
            self.assertTrue(all(h['think_close'] == 5 for h in shim.msgs if h['t'] == 'hello'))
        finally:
            mux.stop()
            odd.close()


class SlotRule(unittest.TestCase):
    SPEC = dict(arms=[dict(arm=f'p{k}', group='pilot', answers=20, tokens_mid=5000, tokens_p90=10000) for k in range(7)]
                + [dict(arm=f'b{k}', group='bed2', answers=40, tokens_mid=9000, tokens_p90=17800) for k in range(5)],
                prompt_tokens=600, ctx_min=524288, ctx_step=65536, fallback_np=16, within=0.10, candidates=[8, 16, 32])

    def test_the_smallest_np_within_ten_percent_that_holds_every_arm(self):
        c = slot_plan.choose(self.SPEC, {8: 72.0, 16: 100.0, 32: 108.0})
        self.assertEqual(c['np'], 16)   # 100 >= 0.9 x 108; 8 cannot hold 12 arms
        c = slot_plan.choose(self.SPEC, {8: 72.0, 16: 90.0, 32: 120.0})
        self.assertEqual(c['np'], 32)   # 90 < 108
        c = slot_plan.choose(self.SPEC, {8: 120.0, 16: 80.0, 32: None})   # 32 did not start; 16 is the only one holding every arm
        self.assertEqual(c['np'], 16)

    def test_fallback(self):
        self.assertEqual(slot_plan.choose(self.SPEC, {})['np'], 16)
        self.assertIn('fallback', slot_plan.choose(self.SPEC, {8: 70.0})['how'])
        self.assertIn('fallback', slot_plan.choose(self.SPEC, {8: 70.0, 16: None})['how'])

    def test_lives_same_per_group_and_fit(self):
        for np_ in (13, 16, 32):
            p = slot_plan.plan_for(self.SPEC, np_)
            lives = p['live']
            self.assertLessEqual(sum(lives.values()), np_ - 1)
            self.assertEqual(p['np'], sum(lives.values()) + 1)
            self.assertEqual(len({lives[f'p{k}'] for k in range(7)}), 1)
            self.assertEqual(len({lives[f'b{k}'] for k in range(5)}), 1)
            self.assertTrue(all(v >= 1 for v in lives.values()))
            self.assertGreaterEqual(p['ctx'], 524288)
            self.assertEqual(p['ctx'] % 65536, 0)
            self.assertGreaterEqual(p['ctx'], p['ctx_need'])
        self.assertIsNone(slot_plan.plan_for(self.SPEC, 8))
        self.assertEqual(slot_plan.plan_for(self.SPEC, 32)['live'], {**{f'p{k}': 1 for k in range(7)}, **{f'b{k}': 4 for k in range(5)}})

    def test_lives_cmd_reads_the_probe_or_falls_back(self):
        with tempfile.TemporaryDirectory() as d:
            arms = Path(d) / 'arms.json'
            arms.write_text(json.dumps(self.SPEC), encoding='utf-8')
            out = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'colab' / 'slot_plan.py'), 'lives', '--arms-file', str(arms),
                                  '--slots-file', str(Path(d) / 'none.json')], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn('fallback_np', out.stdout)
            self.assertIn('np 13', out.stdout.replace('\r', ''))   # fallback np 16 holds 12 arms at one each: 12 + 1 slots
            (Path(d) / 'slots.json').write_text(json.dumps(dict(choice=dict(np=32, how='probe'))), encoding='utf-8')
            out = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'colab' / 'slot_plan.py'), 'lives', '--arms-file', str(arms),
                                  '--slots-file', str(Path(d) / 'slots.json'), '--arms', 'p0 p1 b0'], capture_output=True, text=True)
            lines = out.stdout.replace('\r', '').splitlines()
            self.assertIn('source speed probe: probe', lines)
            sub = dict(self.SPEC, arms=[a for a in self.SPEC['arms'] if a['arm'] in ('p0', 'p1', 'b0')])
            want = slot_plan.plan_for(sub, 32)
            self.assertEqual({ln for ln in lines if ln.startswith('live')}, {f'live {a} {n}' for a, n in want['live'].items()})
            self.assertEqual(want['live'], dict(p0=6, p1=6, b0=19))   # max(100k / 6, 360k / 19) is the least with 2 x 6 + 19 <= 31
            self.assertIn(f'np {want["np"]}', lines)


STUB_ARM = r'''
import json, sys, time, signal
from pathlib import Path
a = sys.argv
out = Path(a[a.index('--out') + 1]); secs = float(a[a.index('--stub-seconds') + 1])
out.mkdir(parents=True, exist_ok=True)
(out / 'records.json').write_text(json.dumps([dict(id='r', tag=a[a.index('--channel-tag') + 1])]), encoding='utf-8')
time.sleep(secs)
(out / 'report.json').write_text(json.dumps(dict(tag=a[a.index('--channel-tag') + 1])), encoding='utf-8')
'''

STUB_SERVER = r'''
import sys, os
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'{"status":"ok"}')
port = int(sys.argv[sys.argv.index('--port') + 1])
print('MIP_CHANNEL', os.environ.get('MIP_CHANNEL'), flush=True)
HTTPServer(('127.0.0.1', port), H).serve_forever()
'''


from tools.igc.free_port import free_port as free_port   # below the ephemeral range, checked by a bind (LANTA job 6811778)


class Runner(unittest.TestCase):
    def spec(self, d, arms, budgets, secs):
        d = Path(d)
        (d / 'arm.py').write_text(STUB_ARM, encoding='utf-8')
        (d / 'srv.py').write_text(STUB_SERVER, encoding='utf-8')
        port, listen = free_port(), free_port()
        out = []
        for k, arm in enumerate(arms):
            p = listen + 1 + k
            o = d / 'pilot' / arm
            cmd = [sys.executable, str(d / 'arm.py'), 'run', '--out', str(o), '--live', '1', '--channel', '--channel-port', str(p),
                   '--channel-tag', arm, '--stub-seconds', str(secs[k])]
            out.append(dict(arm=arm, port=p, out=str(o), budget_min=budgets[k], log=str(d / f'{arm}.log'), cmd=cmd))
        return dict(out=str(d), listen=listen, health=f'http://127.0.0.1:{port}/health', server=[sys.executable, str(d / 'srv.py'),
                    '--port', str(port)], server_env=dict(MIP_CHANNEL=f'127.0.0.1:{listen}'), server_log=str(d / 'srv.log'),
                    grace_s=2, poll_s=0.2, require_routed=False, arms=out)   # stub arms post nothing: no request to route

    def run_spec(self, spec):
        p = Path(spec['out']) / 'spec.json'
        p.write_text(json.dumps(spec), encoding='utf-8')
        return run_concurrent.main(['--spec', str(p)])

    def test_arms_at_once_each_cut_at_its_own_budget(self):
        with tempfile.TemporaryDirectory() as d:
            spec = self.spec(d, ['control', 'convention', 'bx-vcc'], [None, None, 0.02], [1.0, 1.5, 60])   # bx-vcc: 1.2 s budget
            began = time.time()
            rc = self.run_spec(spec)
            took = time.time() - began
            self.assertEqual(rc, 0)
            self.assertLess(took, 30)   # the 60 s arm was cut, not waited for
            summary = json.loads((Path(d) / 'concurrent.json').read_text(encoding='utf-8'))
            arms = summary['arms']
            for arm in ('control', 'convention'):
                self.assertTrue(arms[arm]['report'])
                self.assertIsNone(arms[arm]['cut'])
                rep = json.loads((Path(d) / 'pilot' / arm / 'report.json').read_text(encoding='utf-8'))
                self.assertEqual(rep['tag'], arm)   # each arm wrote only into its own folder
            self.assertEqual(arms['bx-vcc']['cut'], 'budget')
            self.assertFalse(arms['bx-vcc']['report'])
            self.assertTrue((Path(d) / 'pilot' / 'bx-vcc.cut').read_text(encoding='utf-8').startswith('budget'))
            self.assertTrue((Path(d) / 'pilot' / 'bx-vcc' / 'records.json').exists())   # what it wrote before the cut is kept
            outs = {arms[a]['out'] for a in arms}
            self.assertEqual(len(outs), 3)
            self.assertIn('MIP_CHANNEL 127.0.0.1:', (Path(d) / 'srv.log').read_text(encoding='utf-8'))

    def test_an_arm_that_fails_by_itself_fails_the_stage(self):
        with tempfile.TemporaryDirectory() as d:
            spec = self.spec(d, ['control', 'tool'], [None, None], [0.5, 0.5])
            spec['arms'][1]['cmd'] = [sys.executable, '-c', 'import sys; sys.exit(4)', '--out', spec['arms'][1]['out'],
                                      '--channel-port', str(spec['arms'][1]['port']), '--channel-tag', 'tool']
            self.assertEqual(self.run_spec(spec), 1)

    def test_an_arm_whose_requests_never_reach_its_service_fails(self):
        """require_routed (the default): an arm that finished with no request through the mux ran unrecorded: a failure."""
        with tempfile.TemporaryDirectory() as d:
            spec = self.spec(d, ['control'], [None], [0.2])
            spec['require_routed'] = True
            self.assertEqual(self.run_spec(spec), 1)

    def test_a_spec_that_shares_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            spec = self.spec(d, ['control', 'convention'], [None, None], [0.1, 0.1])
            spec['arms'][1]['out'] = spec['arms'][0]['out']
            spec['arms'][1]['cmd'][spec['arms'][1]['cmd'].index('--out') + 1] = spec['arms'][0]['out']
            self.assertEqual(self.run_spec(spec), 3)
            spec = self.spec(d, ['control', 'convention'], [None, None], [0.1, 0.1])
            spec['arms'][1]['port'] = spec['arms'][0]['port']
            self.assertEqual(self.run_spec(spec), 3)
            spec = self.spec(d, ['control', 'convention'], [None, None], [0.1, 0.1])
            i = spec['arms'][1]['cmd'].index('--channel-tag')
            spec['arms'][1]['cmd'][i + 1] = 'control'
            self.assertEqual(self.run_spec(spec), 3)


TOK = os.environ.get('MIP_TOK', '')


@unittest.skipUnless(TOK and (Path(TOK) / 'tokenizer.json').exists(), 'MIP_TOK names no tokenizer folder')
class EndToEnd(unittest.TestCase):
    """Three real tir4b arms at once through the mux against the fake llama-server (the shim's protocol in Python), and the
    record-only arm alone on its own fake server: its ids.jsonl must be the same (the mux changes no token)."""
    ANSWERS = ('dm_mul_div_longer-9991#1', 'dm_div_big-5070#1')
    ARMS = (('control', []), ('convention', ['--write-convention', 'think']), ('bx-vcc', ['--verified-candidate-close']))
    RECORD_ONLY = ['--stream-detect', '--unified-detect', '--loop-onset', '--sandbox-gate']

    def env(self):
        try:
            import transformers  # noqa: F401
            stand_in = []
        except ImportError:
            stand_in = [str(ROOT / 'scripts' / 'pc' / 'stand_in_hf')]
        return dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONPATH=os.pathsep.join(stand_in + [str(ROOT)]))

    def fake_server(self, port, channel, slots, log):
        sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
        import preflight as PF
        return [sys.executable, str(ROOT / 'scripts' / 'pc' / 'fake_llama_server.py'), '--tok', TOK, '--ids', str(PF.STORED / 'ids.jsonl'),
                '--only', *self.ANSWERS, '--port', str(port), '--channel', channel, '--wait-ms', '1000', '--slots', str(slots)]

    def tir4b(self, d, arm, own, port, cport, tag, rows):
        cmd = [sys.executable, '-X', 'faulthandler', str(ROOT / 'tools' / 'igc' / 'tir4b.py'), 'run', '--model', TOK, '--server',
               f'http://127.0.0.1:{port}', '--rows', str(rows), '--samples', '1', '--seed', '1', '--ids', '--live', '2',
               '--out', str(Path(d) / arm), '--channel', '--channel-port', str(cport)]
        return cmd + (['--channel-tag', tag] if tag else []) + self.RECORD_ONLY + own

    def test_three_arms_at_once_and_the_record_only_arm_alone(self):
        sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))
        import preflight as PF
        try:
            import transformers  # noqa: F401
            have_tf = True
        except ImportError:
            have_tf = False
        with tempfile.TemporaryDirectory() as d:
            rows = PF.stored_rows(self.ANSWERS, TOK, have_tf)
            (Path(d) / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
            port, listen = free_port(), free_port()
            arms = []
            for k, (arm, own) in enumerate(self.ARMS):
                p = free_port()
                arms.append(dict(arm=arm, port=p, out=str(Path(d) / 'conc' / arm), budget_min=20, log=str(Path(d) / f'{arm}.log'),
                                 cmd=self.tir4b(Path(d) / 'conc', arm, own, port, p, arm, Path(d) / 'rows.jsonl')))
            spec = dict(out=str(Path(d) / 'conc'), listen=listen, health=f'http://127.0.0.1:{port}/health', cwd=str(ROOT),
                        server=self.fake_server(port, f'127.0.0.1:{listen}', 2 * len(arms) + 1, None), server_env={},
                        server_log=str(Path(d) / 'fake.log'), grace_s=30, arms=arms)
            Path(d, 'conc').mkdir()
            (Path(d) / 'spec.json').write_text(json.dumps(spec), encoding='utf-8')
            env = self.env()
            r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'colab' / 'run_concurrent.py'), '--spec', str(Path(d) / 'spec.json')],
                               cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=1800)
            logs = ''.join(Path(a['log']).read_text(encoding='utf-8', errors='replace')[-1500:] for a in arms
                           if Path(a['log']).exists())
            self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-3000:] + logs)
            summary = json.loads((Path(d) / 'conc' / 'concurrent.json').read_text(encoding='utf-8'))
            for arm, _ in self.ARMS:
                recs = json.loads((Path(d) / 'conc' / arm / 'records.json').read_text(encoding='utf-8'))
                self.assertEqual(len(recs), len(self.ANSWERS), arm)
                self.assertTrue(all(x['finish'] for x in recs), arm)
                self.assertTrue((Path(d) / 'conc' / arm / 'report.json').exists(), arm)
                self.assertGreater(summary['mux'].get(f'{arm} opens', 0), 0, summary['mux'])
            self.assertEqual(summary['mux'].get('unrouted opens', 0), 0)
            conv = json.loads((Path(d) / 'conc' / 'convention' / 'records.json').read_text(encoding='utf-8'))
            self.assertTrue(any(e.get('what', '').startswith('write convention') or e.get('kind') == 'write convention'
                                for x in conv for e in x['events']), 'the convention arm steered its sentence through the mux')
            # the record-only arm alone on a server of its own, no mux, no tag
            port2, cport2 = free_port(), free_port()
            log = open(Path(d) / 'fake-alone.log', 'w', encoding='utf-8')
            srv = subprocess.Popen(self.fake_server(port2, f'127.0.0.1:{cport2}', 3, None), cwd=str(ROOT), env=env, stdout=log,
                                   stderr=subprocess.STDOUT)
            try:
                self.assertTrue(run_concurrent.healthy(f'http://127.0.0.1:{port2}/health', srv, 120))
                rr = subprocess.run(self.tir4b(Path(d) / 'alone', 'control', [], port2, cport2, '', Path(d) / 'rows.jsonl'), cwd=str(ROOT), env=env,
                                    capture_output=True, text=True, timeout=1800)
                self.assertEqual(rr.returncode, 0, rr.stderr[-3000:])
            finally:
                srv.terminate()
                srv.wait(30)
                log.close()
            a = (Path(d) / 'conc' / 'control' / 'ids.jsonl').read_text(encoding='utf-8')
            b = (Path(d) / 'alone' / 'control' / 'ids.jsonl').read_text(encoding='utf-8')
            self.assertEqual(sorted(a.splitlines()), sorted(b.splitlines()))


if __name__ == '__main__':
    unittest.main()
