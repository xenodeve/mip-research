"""se3_open_reach.py: the reach of SE3's two open CPU parts over the stored Search records (modules master plan SE3, "Next, when a
place in hand frees"). CPU only, no engine, no mechanism: counts only.

(A) the answer class's `retrieved` rule (tools/igc/answer_class._in_atom, kqa): what stays open after M21 (docs/failures.md) is the
    rule's own `limits` (results/modules-1201/se3-fork-se2.json `answer_class_relabel`): the alias branch reads the gold, so it fires
    on right answers only; a wrong reply that elaborates on the atom's value is not labelled; the equal-run branch also labels a
    reference twin that never saw the atom. Counted per set, at HEAD, with the row's question: applied answers, the class, the
    branch that labels it (alias only / equal run), the wrong model_own answers a gold-free containment reading would label, and the
    reference twins each reading labels against the arm's atom. A label is a diagnostic: no answer and no score changes.

(B) the late-closed answer turn: after the thinking is closed, the answer turn runs long before an answer-turn read ends it. Over
    every answer of a folder whose arm has --answer-close on (arm.json), the turn's length (from the turn's `</think>` to the answer
    close's cue, or the end), the read that fired first on the stored tokens (scripts/pc/turn_anchor_replay.Replayer, flag off, the
    live CHUNK cadence), and, for every turn longer than LINE_BACK_EVERY (4,096, line_back's cadence: shorter turns are read by
    every read at least once only past it), the trajectory of each existing read at CHUNK cadence on the stored ids: the exact
    cycle, the counting check with and without --guard-progress, line_back and the line ends it can see, shape rounds, the Cover
    share, the share of whitespace-only tokens; and the onset, the first token of the turn where a full Cover window
    (cover_cap = 32,768 collapsed tokens, the arm's own constant) reaches COVER_SHARE: the earliest point the existing Cover read can
    see the run, so its fire cannot come before onset + window.

Prints and writes ids, counts, positions and flags only: no reply text, gold, alias, atom or passage is printed or written.
records.json and ids.jsonl are read through this script only; verdicts.json, triage.json, reader logs, launcher.out, inflight.jsonl
and .env are never opened. The rule score is the record's `right`; reader numbers are quoted from the result JSONs, not read here.

    python scripts/pc/se3_open_reach.py --work C:/Users/xenod/mip-work --out results/modules-1205/se3-open-reach.json
"""
import argparse
import glob
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts' / 'pc'))

# the Search record folders (SE2's first passes and arms, SE3's fork test, live oracle run, check, final half and fresh set)
PATTERNS = ('bed4/fp-search*/*/records.json', 'bed4/fp-se3*/*/records.json', 'search/se3-fork-se2-*/*/records.json')
# set of a folder, for the per-set counts
def set_of(rel):
    if rel.startswith('search/se3-fork-se2-'):
        return 'se3-fork (SE2 tune side)'
    for k, v in (('fp-se3live', 'se3-live (oracle, tune side)'), ('fp-se3chk', 'se3-check'), ('fp-se3fin-', 'se3-final-half'),
                 ('fp-se3final-c', 'se3-final-half first pass'), ('fp-se3fresh-own', 'se3-fresh'), ('fp-se3fresh-c', 'se3-fresh first pass'),
                 ('fp-search-s2al', 'se2-antiloop'), ('fp-search-s2', 'se2-stack'), ('fp-search', 'se2-control F')):
        if k in rel:
            return v
    return 'other'


def arm_flags(folder):
    p = folder / 'arm.json'
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding='utf-8'))
    if isinstance(d.get('arm_flags'), list) and d['arm_flags']:
        return d['arm_flags'][0]
    return d.get('args') if isinstance(d.get('args'), dict) else d


def load_records(p):
    recs = json.loads(Path(p).read_text(encoding='utf-8'))
    if isinstance(recs, dict):
        recs = recs.get('records') or list(recs.values())
    return recs


def rkey(r):
    """An answer's unit: (id, sample) for a run, (id, original answer, fork, sample) for a fork."""
    return (r['id'], r.get('orig_key'), r.get('fork_k'), r.get('fork_sample', r.get('sample')))


# ---------------------------------------------------------------------------------------------------------------------------- (A)

def rows_by_id(work):
    """Every Search row's question by id (rows-*.jsonl and the fork banks); an id met twice must carry one question."""
    out = {}
    for p in sorted(glob.glob(str(Path(work) / 'search' / 'rows-*.jsonl')) + glob.glob(str(Path(work) / 'search' / 'se3-bank-se2-*.jsonl'))):
        with open(p, encoding='utf-8') as fh:
            for line in fh:
                if line.strip():
                    d = json.loads(line)
                    q = d.get('question')
                    if q is None:
                        continue
                    if d['id'] in out and out[d['id']] != q:
                        out[d['id']] = None   # two questions under one id: not read
                    elif d['id'] not in out:
                        out[d['id']] = q
    return out


def branches(record, atom, question):
    """answer_class._in_atom's two kqa branches apart, and the gold-free containment reading it rejected (M21): an atom value run
    standing in a committed statement as one value. Returns (alias, equal_run, containment)."""
    import re
    from tools.igc.answer_class import _has_run, _value_runs
    from tools.igc.suite_score import _alias_reading, committed_statements, normalize_answer
    hay = normalize_answer(atom).split()
    qwords = set(normalize_answer(re.sub(r"(\w)['’]s\b", r'\1', question or '')).split())
    atom_runs = {tuple(r) for r in _value_runs(atom, qwords)}
    held = [a for a in (record.get('answer') or ()) if isinstance(a, str) and _has_run(hay, normalize_answer(a).split())]
    alias = eq = cont = False
    for st in committed_statements(record.get('text') or ''):
        if held and _alias_reading(st, held) == 'right':
            alias = True
        if any(tuple(r) in atom_runs and _alias_reading(st, [' '.join(r)]) == 'right' for r in _value_runs(st, qwords)):
            eq = True
        if any(_alias_reading(st, [' '.join(r)]) == 'right' for r in atom_runs):
            cont = True
    return alias, eq, cont


def part_a(work):
    from tools.igc.answer_class import GUIDED_BY_SOFTWARE, _steered_atoms, classify_answer, guided_sub
    qs = rows_by_id(work)
    # arm folder -> reference folder(s) with the same unit
    pairs = [('search/se3-fork-se2-own/fact', ['search/se3-fork-se2-own/none']),
             ('search/se3-fork-se2-other/fact', ['search/se3-fork-se2-other/none']),
             ('bed4/fp-se3live-own/antiloop', [f'bed4/fp-search-s2al-f0{i}/antiloop' for i in range(8)]),
             ('bed4/fp-se3live-other/antiloop', [f'bed4/fp-search-s2al-f0{i}/antiloop' for i in range(8)]),
             ('bed4/fp-se3chk-own-oracle/antiloop', ['bed4/fp-se3chk-own-ref/antiloop']),
             ('bed4/fp-se3fin-own-oracle/antiloop', ['bed4/fp-se3fin-own-ref/antiloop']),
             ('bed4/fp-se3fresh-own-oracle/antiloop', ['bed4/fp-se3fresh-own-ref/antiloop'])]
    out = {}
    for arm_rel, ref_rels in pairs:
        arm = load_records(Path(work) / arm_rel / 'records.json')
        ref = {}
        for rr in ref_rels:
            for r in load_records(Path(work) / rr / 'records.json'):
                k = rkey(r) if arm_rel.startswith('search/') else (r['id'], r.get('sample'))
                ref.setdefault(k, r)
        c = Counter()
        q = defaultdict(set)
        ids = defaultdict(list)
        for r in arm:
            atoms = list(_steered_atoms(r.get('events')))
            if not atoms:
                continue
            question = qs.get(r['id'])
            if question is None:
                c['applied, no single question for the id (not read)'] += 1
                continue
            rw = 'right' if r.get('right') else 'wrong'
            c['applied'] += 1
            q['applied'].add(r['id'])
            c[f'applied {rw}'] += 1
            cls = classify_answer(r, question)
            sub = guided_sub(r, question) if cls == GUIDED_BY_SOFTWARE else None
            br = [branches(r, a, question) for a in atoms]
            alias, eq, cont = (any(b[i] for b in br) for i in range(3))
            tag = 'guided retrieved' if sub == 'retrieved' else cls
            c[f'class {tag} {rw}'] += 1
            q[f'class {tag} {rw}'].add(r['id'])
            if sub == 'retrieved' and alias and not eq:
                c[f'guided by the alias branch only {rw}'] += 1
                q[f'guided by the alias branch only {rw}'].add(r['id'])
                ids[f'guided by the alias branch only {rw}'].append(f"{r['id']}#{r.get('fork_sample', r.get('sample'))}")
            if sub == 'retrieved' and eq:
                c[f'guided by the equal-run branch {rw}'] += 1
            if tag == 'model_own' and cont:
                c[f'model_own, containment would label {rw}'] += 1
                q[f'model_own, containment would label {rw}'].add(r['id'])
                ids[f'model_own, containment would label {rw}'].append(f"{r['id']}#{r.get('fork_sample', r.get('sample'))}")
            # the reference twin, read against the arm's atom (it never saw it)
            k = rkey(r) if arm_rel.startswith('search/') else (r['id'], r.get('sample'))
            t = ref.get(k)
            if t is None:
                c['twin missing'] += 1
                continue
            trw = 'right' if t.get('right') else 'wrong'
            tb = [branches(t, a, question) for a in atoms]
            talias, teq, tcont = (any(b[i] for b in tb) for i in range(3))
            c['twins read'] += 1
            if talias or teq:
                c[f'twin labelled by the HEAD rule {trw}'] += 1
                q[f'twin labelled by the HEAD rule {trw}'].add(r['id'])
            if teq:
                c[f'twin labelled by the equal-run branch {trw}'] += 1
            if tcont:
                c[f'twin labelled by containment {trw}'] += 1
        out[arm_rel] = dict(set=set_of(arm_rel), reference=ref_rels if len(ref_rels) == 1 else 'SE2 antiloop f00-f07 (another tree)',
                            answers=dict(sorted(c.items())), questions={k: len(v) for k, v in sorted(q.items())},
                            ids={k: sorted(v) for k, v in ids.items()})
    return out


# ---------------------------------------------------------------------------------------------------------------------------- (B)

def part_b(work, tok_path):
    from turn_anchor_replay import Replayer, _cycle
    from tools.igc import tir4b
    from tools.igc.external_score import counting, line_back
    rp = Replayer(tok_path)
    space = {}

    def is_space(t):
        if t not in space:
            s = rp.tok.decode([t])
            space[t] = bool(s) and s.strip() == '' and t != rp.close
        return space[t]

    folders = []
    for pat in PATTERNS:
        for p in sorted(glob.glob(str(Path(work) / pat))):
            f = Path(p).parent
            fl = arm_flags(f)
            if fl.get('answer_close') and (f / 'ids.jsonl').exists():
                folders.append(f)
    seen = set()
    per = []
    dist = Counter()
    guard, guard_q, guard_ids = Counter(), defaultdict(set), []
    for f in folders:
        rel = f.relative_to(work).as_posix()
        fl = arm_flags(f)
        flags = dict(guard_progress=bool(fl.get('guard_progress')), shape_cap=int(fl.get('shape_cap') or 0),
                     cover_cap=int(fl.get('cover_cap') or 0))
        recs = {}
        for r in load_records(f / 'records.json'):
            recs.setdefault((r['id'], r.get('sample')), r)
        with open(f / 'ids.jsonl', encoding='utf-8') as fh:
            rows = [json.loads(x) for x in fh if x.strip()]
        for x in rows:
            out, prompt, spans = x.get('out_ids') or [], x.get('prompt_ids') or [], x.get('spans') or []
            h = hashlib.sha1(json.dumps([prompt[-64:], out]).encode()).hexdigest()[:16]
            dup = h in seen
            seen.add(h)
            r = recs.get((x['id'], x.get('sample'))) or {}
            segs, resets, stop = rp.segments(prompt, out, spans)
            if not segs:
                dist[(set_of(rel), 'no answer turn (stuck in the thinking or no close)')] += 0 if dup else 1
                continue
            s0 = segs[0][0]
            turn = stop - s0
            if not dup:
                b = next(lab for lim, lab in ((4096, '<= 4,096'), (8192, '4,097-8,192'), (16384, '8,193-16,384'), (32768, '16,385-32,768'),
                                               (65536, '32,769-65,536'), (10 ** 9, '> 65,536')) if turn <= lim)
                dist[(set_of(rel), b)] += 1
            if not dup:
                # every answer turn: the counting check's first fire at CHUNK cadence with --guard-progress and without it (the
                # guard's exemption, #307, read in the answer turn), split by right / wrong: the cost side of reading it unguarded
                g_on = g_off = None
                for p in list(range(s0 + tir4b.CHUNK, stop, tir4b.CHUNK)) + [stop]:
                    w = out[s0:p]
                    if g_off is None and counting(w, progress=False):
                        g_off = p - s0
                    if g_on is None and counting(w, progress=True):
                        g_on = p - s0
                    if g_off is not None and g_on is not None:
                        break
                rw = 'right' if r.get('right') else 'wrong'
                if g_off is not None:
                    guard[(set_of(rel), rw, 'unguarded counting fires in the turn')] += 1
                    guard_q[(set_of(rel), rw)].add(x['id'])
                    if g_on is None or g_on > g_off:
                        guard[(set_of(rel), rw, 'and the guard declines it there')] += 1
                        guard_ids.append(dict(set=set_of(rel), folder=rel, id=x['id'], sample=x.get('sample'), fork=r.get('orig_key'),
                                              right=r.get('right'), turn_tokens=turn, unguarded_first=g_off, guarded_first=g_on,
                                              steer=any(e.get('kind') == 'retrieved' for e in (r.get('events') or ()))))
            if dup or turn <= tir4b.LINE_BACK_EVERY:
                continue
            ev = [(e.get('kind'), e.get('at'), e.get('cut_tokens')) for e in (r.get('events') or ())
                  if e.get('kind') in ('loop close', 'answer rewind', 'answer close')]
            fire = rp.first_fire(prompt, out, spans, dict(flags, arm=f.name, ban=False), False, segs, resets, stop)
            # the trajectory of every existing read at CHUNK cadence, on the stored ids of the turn
            cov = tir4b.Cover(rp.ids.digits, flags['cover_cap'] or 32768)
            first = {}
            declines = 0
            line_ends = 0
            shape_max = 0
            share_max = 0.0
            p = s0
            checks = list(range(s0 + tir4b.CHUNK, stop, tir4b.CHUNK)) + [stop]
            for p in checks:
                w = out[s0:p]
                off = p - s0
                share = cov.feed(out[:p], s0)
                share_max = max(share_max, share)
                if share >= tir4b.COVER_SHARE:
                    first.setdefault('cover', off)
                if _cycle(w):
                    first.setdefault('exact cycle', off)
                cg, cn = counting(w, progress=True), counting(w, progress=False)
                if cg:
                    first.setdefault('counting (guard on)', off)
                if cn:
                    first.setdefault('counting (guard off)', off)
                if cn and not cg:
                    declines += 1
                if line_back(w):
                    first.setdefault('line_back (any cadence)', off)
                sr = tir4b.shape_rounds(w, rp.ids.digits)
                shape_max = max(shape_max, sr)
                if flags['shape_cap'] and sr >= flags['shape_cap']:
                    first.setdefault('shape', off)
            tw = out[s0:stop]
            line_ends = sum(1 for t in tw if t in (198, 271))
            ws = sum(1 for t in tw if is_space(t))
            # the onset: the first turn token whose full Cover window (collapsed tokens) reaches COVER_SHARE
            c, idx, prev = [], [], False
            for i, t in enumerate(tw):
                d = t in rp.ids.digits
                if not (d and prev):
                    c.append(-1 if d else t)
                    idx.append(i)
                prev = d
            hits, last = [], {}
            G, B = tir4b.COVER_GRAM, tir4b.COVER_BACK
            for i in range(len(c)):
                if i >= G - 1:
                    g = tuple(c[i - G + 1:i + 1])
                    j = last.get(g)
                    hits.append(1 if j is not None and j >= i - B else 0)
                    last[g] = i
            W = flags['cover_cap'] or 32768
            onset = None
            if len(hits) >= W:
                s = sum(hits[:W])
                for a in range(0, len(hits) - W + 1):
                    if a:
                        s += hits[a + W - 1] - hits[a - 1]
                    if s / W >= tir4b.COVER_SHARE:
                        onset = idx[a + G - 1] - 0   # the turn token where that window's first gram ends
                        break
            per.append(dict(folder=rel, set=set_of(rel), id=x['id'], sample=x.get('sample'), fork=r.get('orig_key'),
                            right=r.get('right'), finish=r.get('finish'), steer=any(e.get('kind') == 'retrieved' for e in (r.get('events') or ())),
                            turn_start=s0, turn_tokens=turn, closes_in_turn=sum(len(m) for _a, _b, m in segs),
                            events=ev, first_fire_replayed=fire, first_by_read=first, guard_declines_in_turn=declines,
                            line_end_tokens=line_ends, whitespace_token_share=round(ws / max(1, turn), 3),
                            shape_rounds_max=shape_max, cover_share_max=round(share_max, 4),
                            cover_onset=onset, past_onset_plus_window=(None if onset is None or fire is None
                                                                       else fire['turn_offset'] - (onset + W))))
    return dict(folders=[f.relative_to(work).as_posix() for f in folders],
                distribution={f'{a} | {b}': n for (a, b), n in sorted(dist.items())},
                guard_progress_in_turn=dict(answers={' | '.join(k): n for k, n in sorted(guard.items())},
                                            questions={' | '.join(k): len(v) for k, v in sorted(guard_q.items())}, declined=guard_ids),
                long_turns=per)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default='C:/Users/xenod/mip-work')
    ap.add_argument('--tok', default=os.environ.get('MIP_TOK', 'C:/Users/xenod/mip-work/q4b-hf'))
    ap.add_argument('--part', choices=('a', 'b', 'both'), default='both')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    res = {}
    if a.part in ('a', 'both'):
        res['A'] = part_a(a.work)
    if a.part in ('b', 'both'):
        res['B'] = part_b(a.work, a.tok)
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    print('written', a.out)


if __name__ == '__main__':
    main()
