"""scripts/colab/session_driver.py, vm_stages.py and accelerator_cost.py: the staged Colab session, tested on the PC with a simulated
VM (no Colab). The case that made them: on 2026-11-25 two status execs failed in a row and the VM sat 10 minutes idle after its job
had ended."""
import json
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'colab'))
import accelerator_cost  # noqa: E402
import session_driver  # noqa: E402
import vm_stages  # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += s


class FakeVM:
    """The VM as the driver sees it: stages that end at given times, an exec that fails when told to, files the downloads read."""

    def __init__(self, clock, stages, exec_fails=(), download_fails=False, new_fails=0, rate=2.33, upload_ok=True, new_cost_s=0, launch_answers=True):
        self.clock, self.stages = clock, stages           # stages: [(name, end time after the launch, rc)]
        self.exec_fails, self.download_fails = set(exec_fails), download_fails
        self.new_fails, self.rate = new_fails, rate
        self.upload_ok, self.new_cost_s = upload_ok, new_cost_s
        self.launch_answers = launch_answers
        self.stop_log = []
        self.launched = self.stopped = None
        self.execs = self.news = 0
        self.uploads, self.downloads = [], []
        self.uploaded = {}                                # remote -> the local file's text (the plan sent to the VM)
        self.cut_at, self.cut_lag = None, 40              # the driver's CUT exec, and how long the VM takes to end and pack the stage

    def state(self):
        """Stage entries (name, end after the launch, rc[, budget s]): a stage ends at its end, or at its start + budget (cut: budget),
        or when the driver's cut lands (cut: session, the rest skipped); the next starts when one ends."""
        st, done = {}, None
        if self.launched is None:
            return st, done
        now = self.clock.t - self.launched
        cut = None if self.cut_at is None else self.cut_at - self.launched + self.cut_lag
        start = 0
        for entry in self.stages:
            name, end, rc = entry[:3]
            budget = entry[3] if len(entry) > 3 else None
            if done is not None:
                st[name] = "skipped: the session's limit" if done.startswith('cut') else 'skipped: a stage before failed'
                continue
            t_end, why = end, None
            if budget is not None and start + budget < end:
                t_end, why = start + budget, 'budget'
            if cut is not None and cut < t_end:
                t_end, why = cut, 'session'
            if now < t_end:
                st[name] = 'running'
                return st, None
            if why == 'session':
                st[name], done = 'cut: session', f'cut {name}'
            elif why == 'budget':
                st[name] = 'cut: budget'
            else:
                st[name] = 'passed' if rc == 0 else f'failed {rc}'
                if rc != 0:
                    done = f'failed {name}'
            start = t_end
        return st, done or 'ok'

    # the ColabCLI interface
    def usage(self):
        return dict(balance=160.0, rate=self.rate if self.launched is not None or self.news else 0.0, active=0 if self.stopped else 1)

    def new(self, gpu):
        self.news += 1
        self.clock.t += self.new_cost_s
        return self.news > self.new_fails

    def upload(self, local, remote):
        self.uploads.append(remote)
        try:
            self.uploaded[remote] = Path(local).read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            pass
        return self.upload_ok

    def exec_file(self, path, env=None, timeout=120):
        self.execs += 1
        text = Path(path).read_text(encoding='utf-8')
        if 'LAUNCHED' in text:
            self.launched = self.clock.t
            return 'LAUNCHED\n'
        if 'CUT_SENT' in text:
            self.cut_at = self.clock.t
            return 'CUT_SENT\n'
        if self.execs in self.exec_fails or 'all' in self.exec_fails:
            return None
        st, done = self.state()
        return f'STATUS {json.dumps(dict(time=int(self.clock.t), stages=st))}\nDONE {json.dumps(done)}\n'

    def download(self, remote, local, timeout=900):   # ColabCLI.download's interface (its timeout cut near the stop, R17)
        self.downloads.append((self.clock.t, remote))
        if self.download_fails:
            return False
        st, done = self.state()
        name = Path(remote).name
        if name == 'STATUS.json':
            Path(local).write_text(json.dumps(dict(stages=st)), encoding='utf-8')
        elif name == 'DONE':
            if done is None:
                return False
            Path(local).write_text(done, encoding='utf-8')
        else:
            Path(local).write_text('x', encoding='utf-8')
        return True

    def stop(self):
        self.stop_log.append((self.clock.t, len(self.downloads)))
        if self.launched is not None or self.news > self.new_fails:
            self.stopped = self.clock.t
        return True


def driver(vm, clock, **plan):
    p = dict(local=tempfile.mkdtemp(), gpu='L4', max_minutes=90, max_cu=3.0, poll_s=120,
             stages=[dict(name=e[0], cmd='true', **(dict(budget_min=e[3] / 60) if len(e) > 3 else {})) for e in vm.stages])
    p.update(plan)
    return session_driver.SessionDriver(p, vm, sleep=clock.sleep, clock=clock.time, log=lambda m: None)


class Driver(unittest.TestCase):
    def test_failed_execs_do_not_hide_the_end(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 600, 0), ('look', 1500, 0)], exec_fails=range(2, 40))   # every status exec fails
        rc = driver(vm, clock).run()
        self.assertEqual(rc, 0)
        self.assertLess(vm.stopped - vm.launched - 1500, 121)   # seen through the downloads within one poll of the end, not 10 min
        self.assertTrue(any(r.endswith('look.tar.gz') for _, r in vm.downloads))

    def test_both_paths_failing_stops_at_the_deadline(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 10 ** 6, 0)], exec_fails=['all'], download_fails=True)
        driver(vm, clock).run()
        minutes = (vm.stopped - vm.launched) / 60
        self.assertLessEqual(minutes, 3.0 / 2.33 * 60)   # the units' bound comes first (77 min); the margin holds the cut's wait

    def test_a_failed_stage_stops_the_rest_and_the_vm(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 1), ('look', 2000, 0)])
        rc = driver(vm, clock).run()
        self.assertEqual(rc, 1)
        self.assertLess(vm.stopped - vm.launched, 300 + 121)

    def test_results_pulled_as_each_stage_ends(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0), ('look', 3000, 0)])
        driver(vm, clock).run()
        first = min(t for t, r in vm.downloads if r.endswith('smoke.tar.gz'))
        self.assertLess(first - vm.launched, 300 + 121)   # long before the session ends

    def test_no_vm_costs_nothing_and_is_retried(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0)], new_fails=2)
        self.assertEqual(driver(vm, clock).run(), 0)
        self.assertEqual(vm.news, 3)
        vm2 = FakeVM(Clock(), [('smoke', 300, 0)], new_fails=99)
        self.assertEqual(driver(vm2, vm2.clock).run(), 2)
        self.assertIsNone(vm2.launched)

    def test_a_secret_is_never_uploaded(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0)])
        d = tempfile.mkdtemp()
        env = Path(d) / '.env'
        env.write_text('KEY=1', encoding='utf-8')
        with self.assertRaises(SystemExit):
            driver(vm, clock, uploads=[[str(env), '/content/.env']]).run()
        self.assertNotIn('/content/.env', vm.uploads)
        self.assertIsNotNone(vm.stopped)   # the VM is stopped all the same

    def test_a_missing_or_empty_upload_opens_no_vm(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0)])
        d = Path(tempfile.mkdtemp())
        empty = d / 'empty.jsonl'
        empty.write_text('', encoding='utf-8')
        ok = d / 'ok.jsonl'
        ok.write_text('{}', encoding='utf-8')
        logs = []
        drv = driver(vm, clock, uploads=[[str(ok), '/content/ok'], [str(d / 'gone.jsonl'), '/content/gone'], [str(empty), '/content/e']])
        drv.log = logs.append
        self.assertEqual(drv.run(), 3)
        self.assertEqual(vm.news, 0)
        self.assertIn('gone.jsonl', logs[0])
        self.assertIn('empty.jsonl', logs[0])
        self.assertNotIn('ok.jsonl', logs[0])

    def test_a_failed_upload_stops_the_vm_and_pulls_nothing(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0)], upload_ok=False)
        f = Path(tempfile.mkdtemp()) / 'a.txt'
        f.write_text('x', encoding='utf-8')
        self.assertEqual(driver(vm, clock, uploads=[[str(f), '/content/a.txt']]).run(), 1)
        self.assertIsNotNone(vm.stopped)
        self.assertEqual(vm.downloads, [])   # no stage started: nothing asked of the VM

    def test_a_launch_exec_that_timed_out_but_started_the_runner_is_not_a_failure(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0)], launch_answers=False)
        self.assertEqual(driver(vm, clock).run(), 0)
        self.assertTrue(any(r.endswith('smoke.tar.gz') for _, r in vm.downloads))

    def test_a_stage_that_never_started_is_not_pulled(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 1), ('look', 2000, 0)])
        driver(vm, clock).run()
        names = {Path(r).name for _, r in vm.downloads}
        self.assertIn('smoke.tar.gz', names)
        self.assertFalse(any(n.startswith('look') for n in names))

    def test_the_wait_for_a_card_is_one_wall_clock_number(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0)], new_fails=10 ** 6, new_cost_s=170)
        t0 = clock.t
        self.assertEqual(driver(vm, clock, new_wait_total_s=3600).run(), 2)
        self.assertGreaterEqual(clock.t - t0, 3600)
        self.assertLess(clock.t - t0, 3600 + 170 + 5)   # the last try may start just inside the limit, none after it
        clock2 = Clock()
        vm2 = FakeVM(clock2, [('smoke', 300, 0)], new_fails=10 ** 6, new_cost_s=170)
        t1 = clock2.t
        driver(vm2, clock2).run()                      # default 1200 s
        self.assertGreaterEqual(clock2.t - t1, 1200)
        self.assertLess(clock2.t - t1, 1200 + 170 + 5)

    def test_summary_counts_units_per_million_tokens(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 600, 0)])
        d = driver(vm, clock)
        d.run()
        pack = d.local / 'smoke.tar.gz'
        rep = d.local / 'report.json'
        rep.write_text(json.dumps(dict(tokens=100000)), encoding='utf-8')
        with tarfile.open(pack, 'w:gz') as tar:
            tar.add(rep, arcname='smoke_out/smoke/report.json')
        (d.local / 'smoke.start').write_text('0', encoding='utf-8')
        (d.local / 'smoke.rc').write_text('0\n1382\n', encoding='utf-8')
        s = d.summary()
        self.assertIn('tokens: 100000', s)
        self.assertIn('the stages that generate only (23.0 min): 8.9', s)   # 2.33 CU/h x 1,382 s / 99,989 tokens: the L4 look's 8.9


    def test_a_stage_running_at_the_deadline_is_cut_packed_and_pulled(self):
        # 2026-11-26: stage 2 was cut by the session's limit with 7 of 8 answers finished, and the driver pulled nothing of it
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 300, 0), ('long', 10 ** 6, 0)])
        d = driver(vm, clock)
        rc = d.run()
        self.assertEqual(rc, 1)
        self.assertIsNotNone(vm.cut_at)                                  # the driver asked the VM to cut the stage
        names = [Path(r).name for t, r in vm.downloads if t >= vm.cut_at]
        self.assertIn('long.tar.gz', names)
        self.assertIn('long.cut', names)
        self.assertGreater(vm.stopped, vm.cut_at + vm.cut_lag)           # the stop came after the VM packed the cut stage
        self.assertLessEqual(vm.stopped - vm.cut_at, session_driver.CUT_WAIT_S + 1)
        summary = d.summary()
        self.assertIn('long: cut (session)', summary)
        self.assertIn('long.tar.gz', summary)

    def test_a_cut_the_vm_never_acknowledges_still_pulls_the_partial_pack(self):
        clock = Clock()
        vm = FakeVM(clock, [('long', 10 ** 6, 0)])
        vm.cut_lag = 10 ** 7                                             # the VM never ends the stage
        d = driver(vm, clock)
        d.run()
        names = [Path(r).name for t, r in vm.downloads if vm.cut_at is not None and t >= vm.cut_at]
        self.assertIn('long.partial.tar.gz', names)
        self.assertLessEqual(vm.stopped - vm.cut_at, session_driver.CUT_WAIT_S + 1)
        self.assertIn('long: running at the stop', d.summary())

    def test_a_stage_budget_cuts_it_and_the_next_one_runs(self):
        clock = Clock()
        vm = FakeVM(clock, [('a', 10 ** 6, 0, 600), ('b', 900, 0)])
        d = driver(vm, clock)
        self.assertEqual(d.run(), 0)
        self.assertEqual(d.state['a'], 'cut: budget')
        self.assertEqual(d.state['b'], 'passed')
        self.assertIsNone(vm.cut_at)                                     # the VM cut it by itself; the session went on
        self.assertTrue(any(r.endswith('a.tar.gz') for _, r in vm.downloads))
        self.assertIn('a: cut (budget)', d.summary())

    def test_the_plan_sent_to_the_vm_carries_the_budgets_and_the_session(self):
        clock = Clock()
        vm = FakeVM(clock, [('a', 300, 0, 600), ('b', 600, 0)])
        driver(vm, clock).run()
        plan = json.loads(vm.uploaded['/content/plan.json'])
        self.assertEqual(plan['stages'][0]['budget_min'], 10)
        self.assertNotIn('budget_min', plan['stages'][1])
        # the VM cuts by itself at the driver's deadline, so a lost exec cannot leave a stage running: 3 CU / 2.33 CU/h less the margin
        self.assertAlmostEqual(plan['session_s'], (3.0 / 2.33 * 60 - session_driver.MARGIN_MIN) * 60, delta=5)

    def test_tokens_of_a_cut_stage_come_from_its_partial_report(self):
        clock = Clock()
        vm = FakeVM(clock, [('smoke', 600, 0)])
        d = driver(vm, clock)
        d.run()
        rep = d.local / 'report.partial.json'
        rep.write_text(json.dumps(dict(tokens=83903, partial=True, in_flight=1)), encoding='utf-8')
        with tarfile.open(d.local / 'smoke.tar.gz', 'w:gz') as tar:
            tar.add(rep, arcname='smoke_out/run/report.partial.json')
        self.assertEqual(d.tokens(), {'smoke': 83903})
        self.assertIn('partial', d.summary())


class VmStages(unittest.TestCase):
    def test_stages_in_order_and_markers(self):
        root = Path(tempfile.mkdtemp())
        out = root / 'out1'
        py = sys.executable.replace('\\', '/')
        plan = dict(stages=[dict(name='a', cmd=f'"{py}" -c "import os; os.makedirs(r\'{out}\', exist_ok=True); print(1)"', out=str(out)),
                            dict(name='b', cmd=f'"{py}" -c "import sys; sys.exit(3)"'),
                            dict(name='c', cmd=f'"{py}" -c "print(2)"')])
        (root / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        rc = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'colab' / 'vm_stages.py'), str(root / 'plan.json'), '--root',
                             str(root / 'stages')], timeout=60).returncode
        st = root / 'stages'
        self.assertEqual(rc, 1)
        self.assertEqual((st / 'DONE').read_text().strip(), 'failed b')
        self.assertEqual((st / 'a.rc').read_text().split()[0], '0')
        self.assertEqual((st / 'b.rc').read_text().split()[0], '3')
        self.assertFalse((st / 'c.start').exists())
        status = json.loads((st / 'STATUS.json').read_text())
        self.assertEqual(status['stages'], {'a': 'passed', 'b': 'failed 3', 'c': 'skipped: a stage before failed'})
        self.assertTrue((st / 'a.tar.gz').exists())

    def _runner(self, stages, **kw):
        root = Path(tempfile.mkdtemp())
        plan = dict(stages=stages, **kw.pop('plan', {}))
        return root, vm_stages.Runner(plan, root / 'stages', watch_s=0.1, grace_s=2, partial_pack_s=0.3, **kw)

    def _sleeper(self, out, seconds=30):
        py = sys.executable.replace('\\', '/')
        o = str(out).replace('\\', '/')
        return (f'"{py}" -c "import os, time; os.makedirs(\'{o}\', exist_ok=True); '
                f'open(\'{o}/x.txt\', \'w\').write(\'1\'); print(\'up\', flush=True); time.sleep({seconds})"')

    def test_a_stage_budget_cuts_it_packs_it_and_the_next_runs(self):
        out = Path(tempfile.mkdtemp()) / 'aout'
        py = sys.executable.replace('\\', '/')
        root, run = self._runner([dict(name='a', cmd=self._sleeper(out), out=str(out), budget_min=2 / 60),
                                  dict(name='b', cmd=f'"{py}" -c "print(2)"')])
        t0 = time.time()
        self.assertEqual(run.run(), 0)
        self.assertLess(time.time() - t0, 20)
        st = root / 'stages'
        self.assertEqual(json.loads((st / 'STATUS.json').read_text())['stages'], {'a': 'cut: budget', 'b': 'passed'})
        self.assertIn('budget', (st / 'a.cut').read_text())
        self.assertEqual((st / 'DONE').read_text().strip(), 'ok')
        with tarfile.open(st / 'a.tar.gz') as tar:
            names = tar.getnames()
        self.assertIn('aout/x.txt', names)
        self.assertIn('a.cut', names)
        self.assertFalse((st / 'a.partial.tar.gz').exists())            # the final pack replaces it

    def test_the_cut_file_ends_the_stage_and_the_session(self):
        out = Path(tempfile.mkdtemp()) / 'aout'
        py = sys.executable.replace('\\', '/')
        root, run = self._runner([dict(name='a', cmd=self._sleeper(out), out=str(out)), dict(name='b', cmd=f'"{py}" -c "print(2)"')])
        threading.Timer(1.5, lambda: (root / 'stages' / 'CUT').write_text('cut', encoding='utf-8')).start()
        self.assertEqual(run.run(), 1)
        st = root / 'stages'
        self.assertEqual(json.loads((st / 'STATUS.json').read_text())['stages'],
                         {'a': 'cut: session', 'b': "skipped: the session's limit"})
        self.assertEqual((st / 'DONE').read_text().strip(), 'cut a')
        self.assertTrue((st / 'a.tar.gz').exists())
        self.assertTrue((st / 'a.rc').exists())
        self.assertFalse((st / 'b.start').exists())

    def test_the_session_limit_on_the_vm_side(self):
        out = Path(tempfile.mkdtemp()) / 'aout'
        root, run = self._runner([dict(name='a', cmd=self._sleeper(out), out=str(out))], plan=dict(session_s=1.5))
        self.assertEqual(run.run(), 1)
        self.assertEqual((root / 'stages' / 'DONE').read_text().strip(), 'cut a')

    def test_a_partial_pack_exists_while_the_stage_runs(self):
        out = Path(tempfile.mkdtemp()) / 'aout'
        root, run = self._runner([dict(name='a', cmd=self._sleeper(out, seconds=4), out=str(out))])
        seen = []
        t = threading.Thread(target=run.run)
        t.start()
        for _ in range(60):
            p = root / 'stages' / 'a.partial.tar.gz'
            if p.exists() and not (root / 'stages' / 'a.rc').exists():
                try:
                    with tarfile.open(p) as tar:
                        seen = tar.getnames()
                except (tarfile.TarError, OSError, EOFError):
                    seen = []
                if 'aout/x.txt' in seen:
                    break
            time.sleep(0.1)
        t.join(30)
        self.assertIn('aout/x.txt', seen)
        self.assertFalse((root / 'stages' / 'a.partial.tar.gz').exists())
        self.assertEqual((root / 'stages' / 'DONE').read_text().strip(), 'ok')

    def test_the_constants_fit_the_driver(self):
        # a cut ends within the driver's wait for it; a partial pack is at most one deadline margin old
        self.assertLess(vm_stages.CUT_GRACE_S + vm_stages.WATCH_S, session_driver.CUT_WAIT_S)
        self.assertLessEqual(vm_stages.PARTIAL_PACK_S, session_driver.MARGIN_MIN * 60)
        self.assertLessEqual(session_driver.CUT_WAIT_S, session_driver.MARGIN_MIN * 60)

    def test_the_pack_leaves_secrets_out(self):
        self.assertTrue(vm_stages.secret('.env'))
        self.assertTrue(vm_stages.secret('api.key'))
        self.assertFalse(vm_stages.secret('report.json'))


class AcceleratorCost(unittest.TestCase):
    def test_the_l4_numbers_measured(self):
        e = accelerator_cost.estimate('L4', 99989, 8, setup_s=0)
        self.assertAlmostEqual(e['estimate'], 2.33 * 99989 / 72 / 3600, places=2)
        self.assertEqual(e['how'], 'measured')

    def test_unmeasured_cards_say_so(self):
        for card in ('T4', 'A100', 'H100'):
            self.assertEqual(accelerator_cost.estimate(card, 10 ** 5, 8)['why'], 'no measurement')

    def test_interpolated_and_not_extrapolated(self):
        self.assertIn('interpolated', accelerator_cost.estimate('L4', 10 ** 5, 4)['how'])
        self.assertIsNone(accelerator_cost.estimate('L4', 10 ** 5, 16)['estimate'])


class CpuRuntime(unittest.TestCase):
    """2026-11-27: the integration gate runs on a CPU runtime when the PC cannot; `gpu` "CPU" (or empty) opens one without --gpu."""

    def args_for(self, gpu):
        cli = session_driver.ColabCLI('colab', 's', log=lambda *a: None)
        seen = []
        cli._run = lambda args, timeout: seen.append(args) or 'ok'
        cli.new(gpu)
        return seen[0]

    def test_cpu_and_empty_open_without_gpu(self):
        for gpu in ('CPU', 'cpu', '', None):
            self.assertEqual(self.args_for(gpu), ['new', '-s', 's'])

    def test_a_card_is_passed(self):
        self.assertEqual(self.args_for('L4'), ['new', '-s', 's', '--gpu', 'L4'])


if __name__ == '__main__':
    unittest.main()
