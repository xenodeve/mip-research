"""The act points, from the source (round 4 of the outside review, 2026-11-26: J1 and J2 were acts that never asked the trust gate,
and the test that should have caught them read the source for one name, `write_final(`).

Every place software puts tokens into an answer, ends it, or hands the channel a plan is found here by walking the syntax tree of
every module of tools/igc (not by a string search for a name), and each one must be on the registry tools/igc/act_points.py with
its class and its reason. A new site fails until it is classified there; a site that puts an act kind (trust_gate.ACT_KINDS) must
be of the class `act` and ask the gate (Rollout.gate or final_write_ok) earlier in its own function; at run time the chokepoint
(Rollout.inject, Rollout.queue_steer) refuses a put of an act kind that the gate did not license. The oracle of the runtime tests is
the registry of the gate, not the code under test.

    python -m unittest tools.test_act_points -v
"""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace

from tools.igc import act_points, trust_gate

ROOT = Path(__file__).resolve().parents[1]
CALLS = ('inject', 'done', 'write_final', '_end_turn', 'queue_steer')
GATES = ('gate', 'final_write_ok')


def _kind(call, name):
    """The kind of a put (its second argument), the finish of a done (its first), the kind of a queued plan (the second item of its
    tuple), as text; `<expr>` when it is not written as a literal there."""
    if name in ('inject', 'write_final'):
        a = call.args[1] if len(call.args) > 1 else None
    elif name == 'queue_steer':
        t = call.args[0] if call.args else None
        while isinstance(t, ast.Call) and getattr(t.func, 'id', '') == 'tuple' and t.args:   # tuple(act.steer)
            t = t.args[0]
        a = t.elts[1] if isinstance(t, ast.Tuple) and len(t.elts) > 1 else t
    elif name in ('done',):
        a = call.args[0] if call.args else None
    else:
        return ''
    if isinstance(a, ast.Constant) and isinstance(a.value, str):
        return a.value
    return '<expr>'


def find_sites(root=ROOT):
    """[(module, function, call, kind, line)] of every site in tools/igc that puts, ends or queues: a call of inject / done (with an
    argument: a future's done() is not one) / write_final / _end_turn / queue_steer, an append to `.out` or `.steer_queue`, and an
    augmented assignment to `.out`."""
    out = []
    for p in sorted((Path(root) / 'tools' / 'igc').glob('*.py')):
        if p.stem.startswith('test_'):
            continue   # a test's own stand-in of a Rollout is not a site of the system
        tree =ast.parse(p.read_text(encoding='utf-8'), filename=str(p))
        stack = []

        def walk(node):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                stack.append(node.name)
                for ch in ast.iter_child_nodes(node):
                    walk(ch)
                stack.pop()
                return
            fn = '.'.join(stack) or '<module>'
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                name = node.func.attr
                if name in CALLS and not (name == 'done' and not node.args):
                    out.append((p.stem, fn, name, _kind(node, name), node.lineno))
                elif name == 'append' and isinstance(node.func.value, ast.Attribute) and node.func.value.attr in ('out', 'steer_queue'):
                    out.append((p.stem, fn, node.func.value.attr + '.append', '', node.lineno))
            elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Attribute) and node.target.attr == 'out':
                out.append((p.stem, fn, 'out +=', '', node.lineno))
            for ch in ast.iter_child_nodes(node):
                walk(ch)
        walk(tree)
    return out


def _gate_lines(root, module, function):
    """The lines where `function` of `module` calls the gate (Rollout.gate, final_write_ok)."""
    tree = ast.parse((Path(root) / 'tools' / 'igc' / (module + '.py')).read_text(encoding='utf-8'))
    parts = function.split('.')
    nodes = [tree]
    for part in parts:
        nodes = [n for p in nodes for n in ast.iter_child_nodes(p)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == part]
    return [n.lineno for fn in nodes for n in ast.walk(fn)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in GATES]


class EverySiteIsClassified(unittest.TestCase):
    def test_every_site_in_the_source_is_on_the_registry_and_back(self):
        found = {s[:4] for s in find_sites()}
        listed = set(act_points.SITES)
        self.assertEqual(sorted(found - listed), [], 'sites in the source not classified in tools/igc/act_points.py')
        self.assertEqual(sorted(listed - found), [], 'sites on the registry that the source no longer has')

    def test_every_class_and_reason_is_given(self):
        for key, (cls, why) in act_points.SITES.items():
            with self.subTest(site=key):
                self.assertIn(cls, act_points.CLASSES)
                self.assertTrue(why.strip())

    def test_an_act_kind_is_put_only_by_an_act_site_that_asks_the_gate_first(self):
        sites = find_sites()
        for module, fn, call, kind, line in sites:
            cls = act_points.SITES.get((module, fn, call, kind), ('?', ''))[0]
            with self.subTest(site=(module, fn, call, kind)):
                if kind in trust_gate.ACT_KINDS:
                    self.assertEqual(cls, 'act')
                if cls == 'act':   # Rollout.gate or final_write_ok (which calls Rollout.gate) earlier in the same function
                    self.assertTrue(any(g < line for g in _gate_lines(ROOT, module, fn)), f'no call of the gate before line {line}')
                if kind == '<expr>':
                    self.assertIn(cls, ('chokepoint', 'act'), 'a kind not written as a literal outside the chokepoint')

    def test_the_act_kinds_are_the_gate_s(self):
        """Every act kind names acts of the gate; every act site's kind is an act kind (or the chokepoint's own)."""
        for kind, acts in trust_gate.ACT_KINDS.items():
            for a in acts:
                self.assertIn(a, trust_gate.ACTS, kind)
        for (module, fn, call, kind), (cls, _) in act_points.SITES.items():
            if cls == 'act' and kind not in ('<expr>', ''):
                self.assertIn(kind, trust_gate.ACT_KINDS, (module, fn, call, kind))

    def test_the_doc_table_is_the_registry(self):
        doc = (ROOT / 'docs' / 'detect.md').read_text(encoding='utf-8').replace('\r\n', '\n')
        self.assertIn(act_points.table(), doc, 'docs/detect.md "Trusted forms": regenerate the table with act_points.table()')


def _rollout(question):
    from tools.igc import tir4b
    from tools.test_igc_tir4b import IDS, TOK
    return tir4b.Rollout(dict(id='a', question=question), 0, [1], tir4b.Arm(), IDS, TOK, seed=1, thinking=True)


class TheChokepointRefusesAnUnlicensedAct(unittest.TestCase):
    TRUSTED = 'What is 1 + 2?'
    UNTRUSTED = r'What is $\sqrt{8}$ in simplest radical form?'

    def test_every_act_kind_without_the_licence_raises(self):
        for kind in trust_gate.ACT_KINDS:
            with self.subTest(kind=kind):
                r = _rollout(self.TRUSTED)
                with self.assertRaises(trust_gate.GateBypass):
                    r.inject('x', kind)

    def test_a_licence_is_for_its_act_once_and_dies_with_any_event(self):
        r = _rollout(self.TRUSTED)
        self.assertTrue(r.gate('close', 'test', '3'))
        with self.assertRaises(trust_gate.GateBypass):
            r.inject('x', 'verified close')   # a `close` licence is not a `write`
        self.assertTrue(r.gate('close', 'test', '3'))
        r.inject('</think>\n\n', 'verified candidate close')
        with self.assertRaises(trust_gate.GateBypass):
            r.inject('</think>\n\n', 'verified candidate close')   # used once
        self.assertTrue(r.gate('write', 'test', '3'))
        r.events.append(dict(kind='something else'))
        with self.assertRaises(trust_gate.GateBypass):
            r.inject('\\boxed{3}', 'verified close')   # an event in between: void

    def test_the_gate_refuses_an_untrusted_form_and_gives_no_licence(self):
        r = _rollout(self.UNTRUSTED)
        self.assertFalse(r.gate('close', 'test', r'2\sqrt{2}'))
        self.assertEqual(r.events[-1]['kind'], 'trust gate refused')
        with self.assertRaises(trust_gate.GateBypass):
            r.inject('</think>\n\n', 'verified candidate close')

    def test_no_box_opened_by_a_put_that_is_not_an_act(self):
        r = _rollout(self.TRUSTED)
        for kind in ('loop close', 'inline value', 'hand-off', 'question line'):
            with self.subTest(kind=kind), self.assertRaises(trust_gate.GateBypass):
                r.inject('\\boxed{3}', kind)
        r.inject('\\boxed{3}', 'output')   # the model's program printed it

    def test_a_wrong_path_plan_needs_the_licence(self):
        r = _rollout('Solve for $x$: $2x + 3 = 7$.')
        for kind in ('wrong path (fact)', 'wrong path (check)', 'wrong path (silent)', 'wrong path (sentence)'):
            with self.subTest(kind=kind), self.assertRaises(trust_gate.GateBypass):
                r.queue_steer(('x\n', kind, 'candidate', 'x'))
        self.assertTrue(r.gate('wrong_path', 'test', '5'))
        r.queue_steer(('x\n', 'wrong path (fact)', 'candidate', 'x'))
        self.assertEqual(r.steer_queue[-1][1], 'wrong path (fact)')
        r.queue_steer(('7\n', 'closing line', '2x', '7'))   # a computed value steered: not an act of the gate

    def test_a_stream_action_is_asked_again_where_it_is_applied(self):
        """A finding handed in by a reader that did not ask the gate (a service, a reader built elsewhere) does not act."""
        from tools.igc.stream_detect import Action
        from tools.test_igc_tir4b import TOK
        for q, value, want in ((self.UNTRUSTED, r'2\sqrt{2}', 'think'), (self.TRUSTED, '3', 'answer')):
            with self.subTest(q=q):
                r = _rollout(q)
                line = TOK.encode('So the answer is 3.\n')
                r.stream_hook = lambda _r, line=line, value=value: Action('close', len(line) - 1, 0, None, 'candidate_check',
                                                                          tuple(line[-4:]), dict(value=value))
                r.take(line)
                self.assertEqual(r.phase, want)
        r = _rollout(self.UNTRUSTED)
        line = TOK.encode('So $x = 5$.\n')
        r.stream_hook = lambda _r: Action('step back', len(line) - 1, 3, ('x\n', 'wrong path (fact)', 'c', 'x'), 'candidate_check',
                                          tuple(line[-4:]), dict(value='5'))
        r.take(line)
        self.assertEqual(r.steer_queue, [])
        self.assertTrue(any(e['kind'] == 'stream action refused' for e in r.events))


class CountsForTheRecord(unittest.TestCase):
    def test_counts(self):
        sites = find_sites()
        counts = act_points.counts()
        self.assertEqual(sum(counts.values()), len({s[:4] for s in sites}))
        self.assertEqual(set(counts), set(act_points.CLASSES) & set(counts))


if __name__ == '__main__':
    unittest.main()
