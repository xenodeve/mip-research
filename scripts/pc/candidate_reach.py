"""candidate_reach.py: the reach of the candidate checker (tools/igc/candidate_check.py), stated before the wiring (the developer's
rulings of 2026-11-26, A B C; AGENTS.md "Evidence before mechanisms"). PC only; no model runs. A replay shows where an act would
land, never a gain.

  python scripts/pc/candidate_reach.py [--tok DIR] [--out results/token-channel/candidate-reach.txt] [--fresh]

(i) Stored answers (development rows; sources never pooled, each with its build label): every line of the thinking read by
    candidate_check.stated (refusals counted by reason), every stated candidate checked (true / false / unknown), and the final answer
    checked. Where B (--verified-candidate-close) would act: the first stated candidate that is true and certified the whole answer,
    in the thinking. Where C (--wrong-path) would act: the first stated candidate proved false, and the closed-equation lines of D8's
    policy (asserted, false, the slip changes what follows) in the thinking. Every fact is checked again by sympy (not the
    MathBackend the checker uses), and every verdict against the gold: a right value called false is a stop.
(ii) The 100 census questions (~/mip-work/math500/census: the gold and the census's two wrong candidates per question): on how many
    distinct questions the question reader reads checkable conditions, how many candidates get a verdict, any wrong verdict, and the
    comparison with the census's V (`yes`, 26): the gap by kind.

Resumable: one progress line per answer and per census question in ~/mip-work/candidate-reach/progress.jsonl (outside the repository:
it holds no text, but the census questions are MATH-500 rows); the report holds ids, counts and classes only, no question text.
"""
import argparse
import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.igc import candidate_check as cc   # noqa: E402

KEEP = Path.home() / 'mip-work' / 'keep-2026-11-25'
CENSUS = Path.home() / 'mip-work' / 'math500' / 'census'
WORK = Path.home() / 'mip-work' / 'candidate-reach'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


WA = _load('wrong_answers_for_reach', ROOT / 'scripts' / 'pc' / 'wrong_answers.py')


def sources():
    """name -> spec as wrong_answers.sources gives it, plus the two L4 looks of 2026-11-25/26 (development rows, one arm each)."""
    out = WA.sources(KEEP)
    out.pop('arithmetic-mode', None)   # the question is not on record there
    l4a, l4b = KEEP / 'l4-smoke-2026-11-25-1725', KEEP / 'l4-session2-20261125-2303'
    out['l4-smoke-2026-11-25'] = ('4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4', [('s1', l4a / 's1x' / 'smoke_out' / 'smoke'),
                                                                              ('s2', l4a / 's2x' / 's2_out' / 'smoke')],
                                  l4a / 's2_rows.jsonl', 'the first L4 look at I6 (stage 1 and 2)')
    out['l4-session2'] = ('4B NVFP4 W4A8 · llama.cpp+MIP · Colab L4', [('1a', l4b / 'pull4' / 'x1' / 's1_out' / 'a' / 'smoke'),
                                                                      ('1b', l4b / 'pull4' / 'x1' / 's1_out' / 'b' / 'smoke'),
                                                                      ('2', l4b / 'px' / 's2_out' / 'smoke')],
                          l4b / 's2_rows.jsonl', 'the second L4 session (stages 1 and 2)')
    return out


def _rows_extra(spec):
    """The l4 looks keep their rows in two files (stage 1 and stage 2): both are read."""
    how = spec[2]
    if isinstance(how, Path) and how.name == 's2_rows.jsonl':
        rows = {}
        for f in (how.parent / 's1_rows.jsonl', how):
            if f.exists():
                for ln in f.read_text(encoding='utf-8').splitlines():
                    if ln.strip():
                        x = json.loads(ln)
                        rows[x['id']] = x['question']
        return rows
    return None


# ---- an evaluator independent of the checker: sympy -------------------------------------------------------------------------------
def to_sympy(text):
    """A value or an expression in the notations the checker reads, as sympy; None when it does not convert."""
    import sympy as sp
    t = cc._clean_tex(text)
    t = re.sub(r'\\boxed\{(.*)\}$', r'\1', t)
    for _ in range(6):
        t2 = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'((\1)/(\2))', t)
        t2 = re.sub(r'\\frac\{([^{}]*)\}(\d)', r'((\1)/(\2))', t2)
        t2 = re.sub(r'\\sqrt\{([^{}]*)\}', r'sqrt(\1)', t2)
        if t2 == t:
            break
        t = t2
    t = t.replace('\\cdot', '*').replace('\\times', '*').replace('\\pi', 'pi').replace('^', '**').replace('{', '(').replace('}', ')')
    t = t.replace('−', '-')
    t = re.sub(r'(\d)\s*([a-zA-Z(])', r'\1*\2', t)
    t = re.sub(r'\)\s*\(', ')*(', t)
    t = re.sub(r'\)\s*([a-zA-Z\d])', r')*\1', t)
    if re.search(r'\\', t):
        return None
    try:
        return sp.sympify(t, rational=True)
    except Exception:   # noqa: BLE001
        return None


def sp_equal(a, b):
    import sympy as sp
    if a is None or b is None:
        return None
    try:
        d = sp.simplify(a - b)
        if d == 0:
            return True
        n = sp.N(d, 50)
        if n.is_number and abs(n) > sp.Rational(1, 10 ** 40):
            return False
    except Exception:   # noqa: BLE001
        return None
    return None


def gold_values(gold):
    """The gold's values (a list for `3, 5, 7`), as sympy; None when it does not convert."""
    parts = cc._split_top(cc._clean_tex(gold), ',') if ',' in gold and not re.search(r'\\left\(|^\(', gold.strip()) else [gold]
    out = [to_sympy(p) for p in parts]
    return None if any(v is None for v in out) else out


def recheck_fact(question, verdict, value_text):
    """The fact of a false verdict, computed again by sympy: True (holds), False (does not: a stop), None (sympy did not read it)."""
    import sympy as sp
    f = verdict.fact or {}
    if f.get('form') == 'value':
        e = to_sympy(f['expr'].replace('**', '^'))
        return None if e is None else (not sp_equal(e, to_sympy(f['stated'])) if sp_equal(e, to_sympy(f['stated'])) is not None else None)
    if f.get('form') == 'identity':
        eq = sp_equal(to_sympy(f['expr']), to_sympy(f['stated']))
        return None if eq is None else not eq
    if f.get('form') == 'condition':
        subs = {sp.Symbol(x): to_sympy(v) for x, v in f['at'].items()}
        lv, rv = to_sympy(f['left']), to_sympy(f['right'])
        if lv is None or rv is None or any(v is None for v in subs.values()):
            return None
        lv, rv = lv.subs(subs), rv.subs(subs)
        ok_l, ok_r = sp_equal(lv, to_sympy(f['left_value'])), sp_equal(rv, to_sympy(f['right_value']))
        rel = {'=': lambda a, b: sp.simplify(a - b) != 0, '<': lambda a, b: not bool(a < b), '>': lambda a, b: not bool(a > b),
               '≤': lambda a, b: not bool(a <= b), '≥': lambda a, b: not bool(a >= b), '≠': lambda a, b: sp.simplify(a - b) == 0}
        try:
            fails = rel[f['rel']](lv, rv)
        except Exception:   # noqa: BLE001
            return None
        return bool(ok_l and ok_r and fails)
    if f.get('form') == 'domain':
        return True   # a denominator vanishing at the candidate: read in the record, not recomputed here
    return None


# ---- (i) stored answers --------------------------------------------------------------------------------------------------------------
def thinking_of(text):
    k = text.find('</think>')
    return (text, '') if k < 0 else (text[:k], text[k + len('</think>'):])


def _dec(v):
    from tools.igc.stream_readers import _decomposition
    return _decomposition(v)


def _rej(line):
    from tools.igc.candidate_check import _REJECT
    return _REJECT.search(line) is not None


def d8_lines(question, thinking, events):
    """D8's acting lines in the thinking (asserted, false, the slip changes what follows), with the ledger of established numbers."""
    from tools.igc import closed_equation as ce
    ledger = ce.Ledger(question or '')
    ledger.add(ce.integers_in(question or ''))
    steered = set()
    for e in events or ():
        if e.get('kind') in ('steered value', 'inline value', 'question value') and not e.get('dropped') and e.get('done', True):
            steered |= ce.integers_in(str(e.get('value') or ''))
    out, prev = [], ''
    for i, ln in enumerate(thinking.split('\n')):
        if '=' in ln:
            try:
                vs = ce.check_line(ln, ledger.known(), None, prev)
            except Exception:   # noqa: BLE001
                vs = []
            for v in vs:
                if v.status == 'false' and ce.changes_conclusion(v):
                    out.append(dict(line=i, form=v.form, unit=v.unit.strip()[:160], who='d8'))
                elif v.status == 'false' and v.step_back is None and _dec(v) and not _rej(ln) and \
                        not any(n is not None and n.role == 'remainder' for n in v.numbers):
                    # --wrong-path's lines since the precedence ruling (2026-11-26): false, no number fixed, no remainder
                    from tools.igc.stream_readers import line_fact
                    out.append(dict(line=i, form=v.form, unit=v.unit.strip()[:160], who='c', fact=line_fact(v.unit)))
            try:
                ledger.feed(ln, vs)
            except Exception:   # noqa: BLE001
                pass
        else:
            try:
                ledger.feed(ln)
            except Exception:   # noqa: BLE001
                pass
        ledger.add(ce.integers_in(ln) & steered)
        if ln.strip():
            prev = ln
    return out


def CR_sp_gold(value, gold):
    """The value read_exact gives, checked against the gold by sympy (an evaluator the route does not use)."""
    import sympy as sp
    gv = gold_values(gold)
    if not gv or len(gv) != 1:
        return None
    try:
        if hasattr(value, 'numerator'):
            sv = sp.Rational(value.numerator, value.denominator)
        else:   # an exactexpr Value (a surd): its LaTeX spelling, read by sympy
            from tools.igc.exactexpr import spell
            sv = to_sympy(spell(value))
    except Exception:   # noqa: BLE001
        sv = None
    return sp_equal(sv, gv[0])


def report_route(done, say):
    """--system-route's reach on the stored answers, per source (never pooled): distinct questions and families, the tokens the stored
    answers spent that the route would have saved, every value checked again by sympy."""
    say('(iv) --system-route on the stored answers (where each act would land; a replay, never a gain)')
    for src in sources():
        rs = [r for r in done.values() if r['source'] == src and 'route_a' in r]
        if not rs:
            continue
        q = lambda xs: (len(xs), len({x['qid'] for x in xs}), len({x['family'] for x in xs}))   # noqa: E731
        a = [r for r in rs if r['route_a']]
        a_bad = [r['key'] for r in a if r['route_a']['gold_equal'] is not True]
        b_all = [r for r in rs if r['b_chars'] is not None]
        b_sys = [r for r in b_all if not r['route_a']]
        saved_b = lambda xs: sum(round(r['tokens'] * max(0, r['chars'] - r['b_chars']) / max(r['chars'], 1)) for r in xs)   # noqa: E731
        c_all = [r for r in rs if (r['final'] or {}).get('status') == 'false']
        c_sys = [r for r in c_all if not r['route_a'] and r['b_chars'] is None]
        say(f'== {src}: {rs[0].get("build")}; answers {len(rs)}')
        say(f'  (a) answered at once: {q(a)} (answers, questions, families); right before {sum(r["right"] for r in a)}, wrong before '
            f'{sum(not r["right"] for r in a)}; tokens the stored answers spent {sum(r["tokens"] for r in a)}; the value against the '
            f'gold by sympy: equal {sum(1 for r in a if r["route_a"]["gold_equal"] is True)}, not equal or not read {len(a_bad)} {a_bad}')
        say(f'  (b) a verified value written: alone {q(b_all)}, of them wrong before {sum(not r["right"] for r in b_all)}; tokens after '
            f'the verified line (estimated by the character share) {saved_b(b_all)}; within the system mode (questions (a) does not '
            f'answer) {q(b_sys)}, tokens {saved_b(b_sys)}')
        say(f'  (c) a final answer proved false: alone {q(c_all)}; within the system mode (no (a), no (b)) {q(c_sys)}; its facts '
            f'rechecked by sympy: {dict(Counter(str((r["final"] or {}).get("fact_recheck")) for r in c_all))}')
    say('')


def read_answer(a):
    from tools.igc.standard_score import math_answer
    q = a['question']
    qr = cc.read_question(q) if q else cc.QRead(None, why='no question on record')
    thinking, answer = thinking_of(a['text'])
    gv = gold_values(a['gold']) if a['gold'] else None
    refusals, cands, prev = Counter(), [], []
    for i, ln in enumerate(thinking.split('\n')):
        v, why = cc.stated(ln, qr, '\n'.join(prev[-2:]))
        if ln.strip():
            prev.append(ln)
        if v is None:
            if why not in ('empty', 'no candidate form for this question', 'no binding of the unknown'):
                refusals[why] += 1
            continue
        ver = cc.check(q, v, qr)
        rec = dict(line=i, status=ver.status, unique=ver.unique, route=ver.route, reason=ver.reason[:80], value=v[:120],
                   text=ln.strip()[:240])
        sv = to_sympy(v)
        if gv is not None and sv is not None and len(gv) == 1:
            rec['gold_equal'] = sp_equal(sv, gv[0])
        if ver.status == 'false':
            rec['fact_recheck'] = recheck_fact(q, ver, v)
            rec['fact'] = cc.fact_line(ver)[:200]
        cands.append(rec)
    fin = math_answer(a['text'])
    final = None
    if fin:
        ver = cc.check(q, fin, qr)
        final = dict(status=ver.status, unique=ver.unique, route=ver.route, reason=ver.reason[:80])
        if ver.status == 'false':
            final['fact_recheck'] = recheck_fact(q, ver, fin)
    loop_close = any(e.get('kind') == 'loop close' for e in a['events'])
    # --system-route's three acts (2026-11-26), where each would land: (a) the question answered at once; (b) the first verified
    # candidate's value written (the characters of the answer after its line, to estimate the tokens saved); (c) a final answer
    # proved false sent back
    route_a = None
    if q:
        from tools.igc.question_read import read_exact
        got = read_exact(q)
        if got is not None and qr.kind == 'fixed' and qr.expr == got[0]:
            from fractions import Fraction
            from tools.igc.mathexpr import spelled
            from tools.igc.second_eval import confirm
            # the route writes only what the second evaluator reads and agrees with (2026-11-26, the withdrawn-items review)
            second = confirm(got[0], spelled(got[1]))[0] if isinstance(got[1], Fraction) else 'not read'
            if second == 'agree':
                route_a = dict(value=str(got[1]), gold_equal=CR_sp_gold(got[1], a['gold']))
    b_at = next((c for c in cands if c['status'] == 'true' and c['unique']), None)
    lines = thinking.split('\n')
    b_chars = len('\n'.join(lines[:b_at['line'] + 1])) if b_at else None
    return dict(key=a['key'], source=a['source'], qid=a['qid'], family=a['family'], right=a['right'], kind=qr.kind, why=qr.why,
                cands=cands, refusals=dict(refusals), final=final, loop_close=loop_close,
                d8=d8_lines(q, thinking, a['events']) if q else [], tokens=a.get('tokens') or 0, chars=len(a['text']),
                route_a=route_a, b_chars=b_chars)


def run_answers(tok_dir, prog, done):
    qs = WA.Questions(tok_dir)
    for name, spec in sources().items():
        extra = _rows_extra(spec)
        if extra is not None:
            spec = (spec[0], spec[1], None, spec[3])
        for a in WA.answers(name, spec, qs):
            if extra is not None and a['question'] is None:
                a['question'] = extra.get(a['rid']) or extra.get(a['qid'])
            if a['key'] in done:
                continue
            rec = read_answer(a)
            rec['build'] = spec[0]
            prog.write(json.dumps(rec) + '\n')
            prog.flush()
            done[a['key']] = rec


# ---- (ii) the census -----------------------------------------------------------------------------------------------------------------
def census_entries():
    import sympy as sp
    qs = {x['id']: x for x in json.loads((CENSUS / 'questions.json').read_text(encoding='utf-8'))}
    sample = {x['id'] for x in json.loads((CENSUS / 'sample_ids.json').read_text(encoding='utf-8'))['sample']}
    meta = {}
    for f in (CENSUS / 'cv').glob('*.json'):
        x = json.loads(f.read_text(encoding='utf-8'))
        meta[x['id']] = x
    wrongs = {}
    for path in sorted((CENSUS / 'prog').glob('batch*.py')):
        m = _load('census_' + path.stem, path)
        for qid, e in m.Q.items():
            wrongs[qid] = [w for w in e.get('wrong') or []]

    def text(w):
        if isinstance(w, (list, tuple, set)):
            return ', '.join(text(x) for x in w)
        if isinstance(w, sp.Basic):
            return sp.latex(w)
        return str(w)
    for qid in sorted(qs):
        x = qs[qid]
        yield dict(qid=qid, subject=x['subject'], level=x['level'], question=x['problem'], gold=x['answer'],
                   wrong=[text(w) for w in wrongs.get(qid, [])], in_sample=qid in sample, v_kind=meta.get(qid, {}).get('v_kind'),
                   v_modelling=meta.get(qid, {}).get('v_modelling'), c_kind=meta.get(qid, {}).get('c_kind'),
                   note=meta.get(qid, {}).get('note', ''))


def run_census(prog, done):
    for e in census_entries():
        key = 'census:' + e['qid']
        if key in done:
            continue
        qr = cc.read_question(e['question'])
        g = cc.check(e['question'], e['gold'], qr)
        ws = [cc.check(e['question'], w, qr) for w in e['wrong']]
        rec = dict(key=key, source='census', qid=e['qid'], subject=e['subject'], level=e['level'], in_sample=e['in_sample'],
                   v_kind=e['v_kind'], v_modelling=e['v_modelling'], c_kind=e['c_kind'], note=e['note'][:120], kind=qr.kind,
                   sub=subkind(e['question'], qr),
                   why=qr.why, gold=dict(status=g.status, unique=g.unique, reason=g.reason[:80]),
                   wrong=[dict(status=w.status, unique=w.unique, reason=w.reason[:80], recheck=recheck_fact(e['question'], w, t) if w.status == 'false'
                               else None) for w, t in zip(ws, e['wrong'])])
        prog.write(json.dumps(rec) + '\n')
        prog.flush()
        done[key] = rec


def subkind(question, qr):
    """The kind of reading, finer than qr.kind, for the report by kind (2026-11-26 widening)."""
    if qr.kind is None:
        return None
    if qr.kind == 'named':
        e = qr.expr or ''
        return ('named: remainder' if '\\bmod' in e else 'named: units digit' if 'units digit' in e else
                'named: digit sum' if 'sum of the digits' in e else 'named: inverse mod m' if '^{-1}' in e else
                'named: least n' if '\\min' in e else 'named: enumeration')
    if qr.kind == 'conditions':
        segs, _ = cc._math_segments(question)
        defs, _ = cc._substitute_functions([x[2] for x in segs])
        exact = any(n[0] == 'exact' for c in qr.conditions for _, n in c.sides)
        return 'conditions' + (' + functions' if defs else '') + (' + exact sides' if exact else '')
    if qr.kind == 'fixed':
        segs, _ = cc._math_segments(question)
        defs, _ = cc._substitute_functions([x[2] for x in segs]) if segs else ({}, None)
        return 'fixed (a function defined)' if defs else 'fixed'
    return qr.kind


HELDOUT = Path.home() / 'mip-work' / 'math500' / 'heldout-1126' / 'ids.json'


def run_heldout(prog, done):
    """The held-out set (scripts/pc/heldout_1126.py), read once at the end: the gold and two perturbed candidates per question
    (gold + 1 and 2 * gold + 1 for a numeric gold, made mechanically, never from the question)."""
    import hashlib
    import sympy as sp
    if not HELDOUT.exists():
        return
    ids = {x['id']: x for x in json.loads(HELDOUT.read_text(encoding='utf-8'))['sample']}
    rows = [json.loads(ln) for ln in (Path.home() / 'mip-work' / 'math500' / 'test.jsonl').read_text(encoding='utf-8').splitlines()
            if ln.strip()]
    for r in rows:
        qid = 'stdmath-' + hashlib.sha256(r['problem'].encode('utf-8')).hexdigest()[:8]
        if qid not in ids or 'heldout:' + qid in done:
            continue
        qr = cc.read_question(r['problem'])
        g = cc.check(r['problem'], r['answer'], qr)
        gv = to_sympy(r['answer'])
        wrong = []
        if isinstance(gv, sp.Basic) and gv.is_number:
            for w in (gv + 1, 2 * gv + 1):
                wrong.append(sp.latex(sp.nsimplify(w)))
        ws = [cc.check(r['problem'], w, qr) for w in wrong]
        rec = dict(key='heldout:' + qid, source='heldout', qid=qid, subject=r['subject'], level=r['level'], kind=qr.kind,
                   sub=subkind(r['problem'], qr), why=qr.why, gold=dict(status=g.status, unique=g.unique, reason=g.reason[:80]),
                   wrong=[dict(status=w.status, unique=w.unique, recheck=recheck_fact(r['problem'], w, t) if w.status == 'false' else None)
                          for w, t in zip(ws, wrong)])
        prog.write(json.dumps(rec) + '\n')
        prog.flush()
        done[rec['key']] = rec


def report_heldout(done, say):
    hs = [r for r in done.values() if r['source'] == 'heldout']
    if not hs:
        say('(iii) HELD-OUT: not run')
        return
    say(f'(iii) HELD-OUT: {len(hs)} MATH-500 questions (levels 1-4, not in the census; fixed by scripts/pc/heldout_1126.py before any was '
        'read; no rule written from them; read once here)')
    sub = Counter(r['sub'] for r in hs if r['kind'] is not None)
    say(f'  questions read: {sum(1 for r in hs if r["kind"] is not None)}; by kind: ' + '; '.join(f'{k} {n}' for k, n in sub.most_common()))
    gv = Counter(r['gold']['status'] for r in hs)
    say(f'  gold: true {gv.get("true", 0)} (whole answer {sum(1 for r in hs if r["gold"]["status"] == "true" and r["gold"]["unique"])}), '
        f'false {gv.get("false", 0)} (a stop: {[r["qid"] for r in hs if r["gold"]["status"] == "false"]}), unknown {gv.get("unknown", 0)}')
    gk = Counter((r['sub'], r['gold']['status']) for r in hs if r['kind'] is not None)
    say('  gold verdict by kind: ' + '; '.join(f'{k[0]} {k[1]} {n}' for k, n in sorted(gk.items(), key=str)))
    wv = Counter(w['status'] for r in hs for w in r['wrong'])
    say(f'  perturbed candidates ({sum(len(r["wrong"]) for r in hs)}): false {wv.get("false", 0)}, true {wv.get("true", 0)} '
        f'(certified whole {sum(1 for r in hs for w in r["wrong"] if w["status"] == "true" and w.get("unique"))}: a stop), '
        f'unknown {wv.get("unknown", 0)}; facts of the false ones rechecked by sympy: '
        f'{dict(Counter(str(w["recheck"]) for r in hs for w in r["wrong"] if w["status"] == "false"))}')
    why = Counter(_why_kind(r['why']) for r in hs if r['kind'] is None)
    say('  why a question is not read: ' + '; '.join(f'{k} {n}' for k, n in why.most_common()))
    say('')


# ---- the report ----------------------------------------------------------------------------------------------------------------------
def report(done):
    L = []
    say = L.append
    say('Candidate checker reach (tools/igc/candidate_check.py), stated before the wiring. scripts/pc/candidate_reach.py; PC only, no')
    say('model ran. Development rows: they find faults and describe; they set no rule. A replay shows where an act would land, never a')
    say('gain. Every count names its distinct questions and families; sources are never pooled.')
    say('')
    cen = [r for r in done.values() if r['source'] == 'census']
    smp = [r for r in cen if r['in_sample']]
    say(f'(ii) CENSUS: the 100 sampled MATH-500 questions (levels 1-4; {len(smp)} on record here), and the 5 stored level-5 apart')
    kinds = Counter(r.get('sub') or r['kind'] for r in smp)
    say('  question read, by kind: ' + '; '.join(f'{k or "not read"} {n}' for k, n in kinds.most_common()))
    gv = Counter(r['gold']['status'] for r in smp)
    say(f'  gold: true {gv.get("true", 0)} (certified the whole answer {sum(1 for r in smp if r["gold"]["status"] == "true" and r["gold"]["unique"])}), '
        f'false {gv.get("false", 0)}, unknown {gv.get("unknown", 0)}')
    wv = Counter(w['status'] for r in smp for w in r['wrong'])
    say(f'  census wrong candidates ({sum(len(r["wrong"]) for r in smp)} on {len(smp)} questions): false {wv.get("false", 0)}, '
        f'true {wv.get("true", 0)}, unknown {wv.get("unknown", 0)}; facts rechecked by sympy: '
        f'{Counter(str(w["recheck"]) for r in smp for w in r["wrong"] if w["status"] == "false")}')
    bad = [r['qid'] for r in smp if r['gold']['status'] == 'false'] +         [r['qid'] for r in smp for w in r['wrong'] if w['status'] == 'true' and w.get('unique')]
    say(f'  WRONG VERDICTS (gold called false, or a census wrong candidate certified the whole answer): {len(bad)} {bad}')
    part = [r['qid'] for r in smp for w in r['wrong'] if w['status'] == 'true' and not w.get('unique')]
    say(f'  a census wrong candidate that satisfies the conditions, not certified the whole answer (a partial list; B never acts on it): '
        f'{len(part)} {part}')
    vmod = [r for r in smp if r['v_kind'] == 'yes' and r['v_modelling']]
    say(f'  census V = yes after a modelling step ({len(vmod)}): read here {sum(1 for r in vmod if r["kind"] is not None)}')
    vyes = [r for r in smp if r['v_kind'] == 'yes' and not r['v_modelling']]
    read_v = [r for r in vyes if r['kind'] is not None and r['gold']['status'] == 'true']
    say(f'  against the census V = yes ({len(vyes)}): the checker reads and passes the gold on {len(read_v)}: '
        + ', '.join(f"{r['qid']} ({r.get('sub') or r['kind']})" for r in read_v))
    say(f'  V = yes read but the gold not passed: ' + ', '.join(f"{r['qid']} ({r.get('sub')}: gold {r['gold']['status']}, "
                                                               f"{r['gold']['reason']})" for r in vyes
                                                               if r['kind'] is not None and r not in read_v))
    gap = Counter()
    for r in vyes:
        if r in read_v:
            continue
        gap[_gap_kind(r)] += 1
    say('  the gap (V = yes the checker does not read), by kind: ' + '; '.join(f'{k} {n}' for k, n in gap.most_common()))
    other = [r for r in smp if r['v_kind'] != 'yes' and r['kind'] is not None]
    say(f'  read outside V = yes: {len(other)} ' + ', '.join(f"{r['qid']} ({r['kind']}, V {r['v_kind']}, gold {r['gold']['status']})"
                                                            for r in other))
    why = Counter(_why_kind(r['why']) for r in smp if r['kind'] is None)
    say('  why a question is not read: ' + '; '.join(f'{k} {n}' for k, n in why.most_common()))
    apart = [r for r in cen if not r['in_sample']]
    say(f'  the stored level-5 questions apart ({len(apart)}): ' + ', '.join(f"{r['qid']} {r['kind']} gold {r['gold']['status']}"
                                                                           for r in apart))
    say('')
    report_heldout(done, say)
    report_route(done, say)
    say('(i) STORED ANSWERS')
    for src in [s for s in sources()]:
        rs = [r for r in done.values() if r['source'] == src]
        if not rs:
            continue
        say(f'== {src}: {rs[0].get("build")}')
        qn = lambda xs: len({x['qid'] for x in xs})   # noqa: E731
        fam = lambda xs: len({x['family'] for x in xs})   # noqa: E731
        say(f'  answers {len(rs)} ({qn(rs)} questions, {fam(rs)} families); right {sum(r["right"] for r in rs)}, '
            f'wrong {sum(not r["right"] for r in rs)}')
        k = Counter(r['kind'] for r in rs)
        rq = defaultdict(set)
        for r in rs:
            rq[r['kind']].add(r['qid'])
        say('  question read (questions): ' + ', '.join(f'{kk} {len(v)}' for kk, v in sorted(rq.items(), key=lambda t: str(t[0]))))
        cands = [(r, c) for r in rs for c in r['cands']]
        st = Counter(c['status'] for _, c in cands)
        say(f'  candidates stated in the thinking: {len(cands)} on {len({r["key"] for r, _ in cands})} answers '
            f'({qn([r for r, _ in cands])} questions): true {st.get("true", 0)} (whole answer {sum(1 for _, c in cands if c["status"] == "true" and c["unique"])}), '
            f'false {st.get("false", 0)}, unknown {st.get("unknown", 0)}')
        ref = Counter()
        for r in rs:
            ref.update(r['refusals'])
        say('  lines refused by the reader: ' + '; '.join(f'{w} {n}' for w, n in ref.most_common()))
        wrongv = [(r, c) for r, c in cands if (c['status'] == 'false' and c.get('gold_equal') is True)
                  or (c['status'] == 'true' and c.get('gold_equal') is False)]
        say(f'  WRONG VERDICTS against the gold (a right value called false, or a wrong one true): {len(wrongv)} '
            + ', '.join(f"{r['key']} line {c['line']} {c['status']}" for r, c in wrongv))
        ge = Counter((c['status'], str(c.get('gold_equal'))) for _, c in cands if c['status'] != 'unknown')
        say('  verdicts against the gold by sympy (status, equal to the gold): ' + ', '.join(f'{k}: {n}' for k, n in sorted(ge.items())))
        fr = Counter(str(c.get('fact_recheck')) for _, c in cands if c['status'] == 'false')
        say(f'  facts of false candidates rechecked by sympy: {dict(fr)}')
        fin = Counter((r['right'], (r['final'] or {}).get('status')) for r in rs)
        say('  final answer verdicts (right?, verdict): ' + ', '.join(f'{k}: {n}' for k, n in sorted(fin.items(), key=str)))
        stop = [r['key'] for r in rs if r['right'] and (r['final'] or {}).get('status') == 'false']
        say(f'  right answers whose final value the checker calls false (a stop, read each): {len(stop)} {stop}')
        for right in (True, False):
            part = [r for r in rs if r['right'] == right]
            b = [r for r in part if any(c['status'] == 'true' and c['unique'] for c in r['cands'])]
            c_ = [r for r in part if any(c['status'] == 'false' and c.get('route') != 'fixed' for c in r['cands'])]
            cf = [r for r in part if any(c['status'] == 'false' and c.get('route') == 'fixed' for c in r['cands'])]
            d8 = [r for r in part if any(x.get('who', 'd8') == 'd8' for x in r['d8'])]
            cl = [r for r in part if any(x.get('who') == 'c' and x.get('fact') for x in r['d8'])]
            say(f'  {"right" if right else "wrong"} answers {len(part)} ({qn(part)} q): B would act on {len(b)} ({qn(b)} q, {fam(b)} fam); '
                f'C on a false candidate {len(c_)} ({qn(c_)} q, {fam(c_)} fam) [a false fixed-computation candidate, left to the '
                f'steered value: {len(cf)} ({qn(cf)} q)]; C on a false line with no number fixed {len(cl)} ({qn(cl)} q, {fam(cl)} fam); '
                f'D8 steers the number (not C) {len(d8)} ({qn(d8)} q, {fam(d8)} fam)')
        wr = [r for r in rs if not r['right']]
        breach = [r for r in wr if any(c['status'] == 'true' and c['unique'] for c in r['cands'])]
        say(f'  reach of B on the wrong answers: a verified right candidate in the thinking, then '
            f'a loop close {sum(r["loop_close"] for r in breach)} / no loop close {sum(not r["loop_close"] for r in breach)}: '
            + ', '.join(r['key'] for r in breach))
        creach = [r for r in wr if any(c['status'] == 'false' and c.get('route') != 'fixed' for c in r['cands'])
                  or any(x.get('who') == 'c' and x.get('fact') for x in r['d8'])]
        say(f'  reach of C on the wrong answers (since the precedence ruling: a false candidate software cannot name right, or a '
            f'false line with no number fixed): {len(creach)} ' + ', '.join(r['key'] for r in creach))
        say('')
    return '\n'.join(L) + '\n'


# The census's V = yes questions this checker does not read, by kind: read by hand from each question (2026-11-26, ids only here).
GAP_KIND = {
    **{q: 'conditions stated in words (a story, or a named object: a sequence, divisors, digits, consecutive integers, a sphere, '
          'a circle, a modular inverse)' for q in ('13543e68', '1866ff06', '3b953669', '59b33804', '7f218e0d', '8c8f9625',
                                                   '92992c0e', '9762de06', 'b18bba58', 'e670b2f6', 'ecf5fa92', 'ee1b3a25')},
    **{q: 'a function or an operation outside the reader class (f(x), log, an exponent or a root holding the unknown)'
       for q in ('44174d8b', '4e199d07', '8ee8640f', 'eb3187c3', 'fee18d5e')},
    **{q: 'vectors and matrices' for q in ('38ee35d1', 'f615384f', 'fdc8aba1')},
    **{q: 'symbols that are not letters, or subscripts (a sequence a_n)' for q in ('3771036e', 'ced521d9')},
    'fdd18857': 'the quantity asked is an expression of the unknown, not the unknown',
}


def _gap_kind(r):
    k = GAP_KIND.get(r['qid'].replace('stdmath-', ''))
    if k:
        return k
    w = (r['why'] or '').lower()
    n = (r['note'] or '').lower()
    if r['v_modelling']:
        return 'needs a modelling step first (word situation, figure, method)'
    if 'word that may change' in w:
        return 'conditions stated in words (' + w.split(':')[-1].strip() + ', ...)'
    if 'no symbols' in w:
        return 'no symbols in the question (all in words)'
    if r['kind'] is not None:
        return f'read ({r["kind"]}) but the gold not passed: {r["gold"]["reason"]}'
    return w or n or 'other'


def _why_kind(w):
    w = w or ''
    if w.startswith('a word that may change'):
        return 'a word that may change what is asked'
    return w


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tok', default=str(KEEP / 'q4b-tok'))
    ap.add_argument('--out', default=str(ROOT / 'results' / 'token-channel' / 'candidate-reach.txt'))
    ap.add_argument('--fresh', action='store_true')
    ap.add_argument('--census-only', action='store_true')
    ap.add_argument('--heldout', action='store_true', help='read the held-out set (once, at the end of the widening)')
    args = ap.parse_args(argv)
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / 'progress.jsonl'
    if args.fresh and path.exists():
        path.unlink()
    done = {}
    if path.exists():
        for ln in path.read_text(encoding='utf-8').splitlines():
            if ln.strip():
                x = json.loads(ln)
                done[x['key']] = x
    with path.open('a', encoding='utf-8') as prog:
        run_census(prog, done)
        if args.heldout:
            run_heldout(prog, done)
        if not args.census_only:
            run_answers(Path(args.tok), prog, done)
    text = report(done)
    Path(args.out).write_text(text, encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
