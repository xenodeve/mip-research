"""scripts/colab/session_driver.py, vm_stages.py and accelerator_cost.py: the staged Colab session, tested on the PC with a simulated
VM (no Colab). The case that made them: on 2026-11-25 two status execs failed in a row and the VM sat 10 minutes idle after its job
had ended."""
import json
import subprocess
import sys
import tarfile
import tempfile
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

    def state(self):
        st, done = {}, None
        if self.launched is None:
            return st, done
        now = self.clock.t - self.launched
        for name, end, rc in self.stages:
            if done is not None:
                st[name] = 'skipped: a stage before failed'
            elif now >= end:
                st[name] = 'passed' if rc == 0 else f'failed {rc}'
                if rc != 0:
                    done = f'failed {name}'
            else:
                st[name] = 'running'
                return st, None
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
        return self.upload_ok

    def exec_file(self, path, env=None, timeout=120):
        self.execs += 1
        text = Path(path).read_text(encoding='utf-8')
        if 'LAUNCHED' in text:
            self.launched = self.clock.t
            return 'LAUNCHED\n'
        if self.execs in self.exec_fails or 'all' in self.exec_fails:
            return None
        st, done = self.state()
        return f'STATUS {json.dumps(dict(time=int(self.clock.t), stages=st))}\nDONE {json.dumps(done)}\n'

    def download(self, remote, local):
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
             stages=[dict(name=n, cmd='true') for n, _, _ in vm.stages])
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
        self.assertLessEqual(minutes, 3.0 / 2.33 * 60 - session_driver.MARGIN_MIN + 2)   # the units' bound comes first (77 min)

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


if __name__ == '__main__':
    unittest.main()
