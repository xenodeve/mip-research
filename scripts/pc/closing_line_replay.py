"""closing_line_replay.py: master plan I6 (--closing-line) on the stored answers, CPU only, no model.

Every stored answer of results/token-channel (dev1, dev2, miss1; arms a and b; 4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer; development
rows): each `loop close` event of the record, and what --closing-line would have steered there (mip_planner.closing_line on the row's
question, decoded from the prompt ids with gguf_tok). Every value it would write is computed again here, independently: the expression
parsed by Python's own `ast` with every number an exact `fractions.Fraction` (a square root by sympy; never the repo's evaluators), and compared with the value
the line spells; the value is also compared with the row's gold answer. A replay stops at the line: what the model writes after it
only a live run shows. Arm a ran without --channel; its closes are counted as if the arm had --channel (the line needs it).

python scripts/pc/closing_line_replay.py [--gguf PATH] [--out results/token-channel/closing-line-replay.txt] [--run LABEL=DIR ...] [--rows ROWS.jsonl]
(another run, e.g. frozen10 outside the repository: its questions read from its rows file by id)
"""
import argparse
import ast
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(HERE.parent))
RUNS = [(d, a) for d in ('dev1', 'dev2', 'miss1') for a in ('a', 'b')]


def exact(expr):
    """The expression's value by Python's ast with Fraction numbers, or None when it holds anything else."""
    s = expr.replace('^', '**').replace('×', '*').replace('÷', '/').replace('−', '-')
    while True:   # |x| with no bar inside
        t = re.sub(r'\|([^|]*)\|', r'abs(\1)', s)
        if t == s:
            break
        s = t

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return Fraction(ast.get_source_segment(s, n))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if isinstance(n.op, ast.Div):
                return a / b
            if isinstance(n.op, ast.Pow) and b.denominator == 1 and abs(b) <= 64:
                return a ** int(b)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'abs' and len(n.args) == 1:
            return abs(ev(n.args[0]))
        raise ValueError(ast.dump(n)[:60])
    try:
        return ev(ast.parse(s, mode='eval'))
    except (SyntaxError, ValueError, ZeroDivisionError):
        pass
    if 'sqrt' not in s:
        return None
    try:   # square roots (a surd question with a rational value): sympy, exact, still not the repo's evaluators
        import sympy
        v = sympy.nsimplify(sympy.sympify(s, rational=True))
        v = sympy.radsimp(sympy.simplify(v))
        return Fraction(int(v.p), int(v.q)) if v.is_Rational else None
    except (sympy.SympifyError, TypeError, ValueError, ZeroDivisionError, AttributeError):
        return None


def spelled_value(v):
    try:
        return Fraction(v)
    except (ValueError, ZeroDivisionError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gguf', default='D:/models/qwen36/Qwen3.6-35B-A3B-NVFP4.gguf')
    ap.add_argument('--results', default=str(ROOT / 'results' / 'token-channel'))
    ap.add_argument('--out', default=str(ROOT / 'results' / 'token-channel' / 'closing-line-replay.txt'))
    ap.add_argument('--run', action='append', default=[], help='LABEL=DIR, in place of the stored token-channel runs')
    ap.add_argument('--build', default='4B NVFP4 W4A8 · llama.cpp(+MIP) · PC layer', help='the build label of the runs')
    ap.add_argument('--rows', help='rows .jsonl: each question by id (else decoded from the prompt ids)')
    a = ap.parse_args()
    runs = [tuple(x.split('=', 1)) for x in a.run] or [(f'{d}/{n}', Path(a.results) / d / n) for d, n in RUNS]
    rows = {}
    if a.rows:
        for line in Path(a.rows).read_text(encoding='utf-8').splitlines():
            if line.strip():
                x = json.loads(line)
                rows[x['id']] = x['question']
    import gguf_tok
    from tools.igc.mip_planner import closing_line
    tok, how = gguf_tok.load(gguf=a.gguf)
    lines = [f'# closing-line replay (I6), tools from {ROOT.name}; tokenizer: {how}',
             f'# {a.build}; development rows; rule score (records `right`)']
    tot = Counter()
    for label, run in runs:
        run = Path(run)
        armj = json.loads((run / 'arm.json').read_text(encoding='utf-8'))
        recs = {(r['id'], r['sample']): r for r in json.loads((run / 'records.json').read_text(encoding='utf-8'))}
        per = Counter()
        for line in (run / 'ids.jsonl').read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            x = json.loads(line)
            rec = recs[(x['id'], x['sample'])]
            closes = [e for e in rec.get('events') or () if e.get('kind') == 'loop close']
            per['answers'] += 1
            if not closes:
                continue
            fin = 'right' if rec.get('right') else 'wrong'
            per['closes'] += len(closes)
            per['answers with a close'] += 1
            per[f'closes, answer {fin}'] += len(closes)
            if x['id'] in rows:
                question = rows[x['id']]
            else:
                prompt = tok.decode(x['prompt_ids'])
                question = prompt.split('<|im_start|>user\n')[-1].split('<|im_end|>')[0]
            expr, value, why = closing_line(question)
            tag = f"{label} {x['id']}#{x['sample']} ({fin})"
            if why is not None:
                per[f'refused: {why}'] += 1
                lines.append(f'{tag} close: no closing line ({why})')
                continue
            per['closing lines'] += 1   # once per answer, at the first close
            per[f'closing lines, answer {fin}'] += 1
            ind, said = exact(expr), spelled_value(value)
            if ind is None or said is None:
                verdict = 'unchecked'
            else:
                verdict = 'right' if ind == said else 'WRONG'
            per[f'values {verdict}, answer {fin}'] += 1
            gold = spelled_value(str(rec.get('answer', '')).replace(' ', ''))
            g = 'gold' if gold is not None and said == gold else 'NOT gold' if gold is not None else 'gold unread'
            per[f'value {g}'] += 1
            lines.append(f'{tag} close: `{expr} = {value}` independent {ind} -> {verdict}; {g} ({rec.get("answer")})')
        lines.append(f'== {label} (channel {armj.get("channel")}): ' + ', '.join(f'{k} {v}' for k, v in sorted(per.items())))
        tot.update(per)
    lines.append('== total: ' + ', '.join(f'{k} {v}' for k, v in sorted(tot.items())))
    Path(a.out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(l for l in lines if l.startswith('==')))


if __name__ == '__main__':
    main()
