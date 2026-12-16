"""ban_patha_bench.py (PB-46 (i), path (a)): microbench on a tree's code_check: CodeBanRead.ban on a slot 'on' a false value whose text grows by whitespace, timed
per call against the whitespace run's length. Synthetic values (no stored text). argv: TREE TOKDIR OUT"""
import json, sys, time, statistics
tree, tokdir, out = sys.argv[1:4]
sys.path.insert(0, tree)
from tools.igc import code_check as CC
from tools.igc.token_trie import vocab_pieces
from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(tokdir)
pieces = vocab_pieces(tok)
assert str(__import__('pathlib').Path(tree).resolve()) in str(__import__('pathlib').Path(CC.__file__).resolve()), CC.__file__   # the tree's own code_check
rec = dict(status='ok', value_repr='[1, 2, 3]')
cases = {
  'line, inside the list after a comma, run of spaces': ('x\nassert f(1) == [1, 2,', ' '),
  'line, inside the list after a comma, run of newlines': ('x\nassert f(1) == [1, 2,', '\n'),
  'line, inside the list after a comma, run of 4-space+newline': ('x\nassert f(1) == [1, 2,', '    \n'),
  'line, slot off (box written whole, then spaces)': ('x\nassert f(1) == [1, 2, 3]', ' '),
}
res = {}
for name, (head, unit) in cases.items():
    cb = CC.CodeBanRead(rec, [('t', [1, 2, 4])], pieces)
    pts = {}
    grow = ''
    target = [0, 250, 500, 1000, 2000, 4000]
    n = 0
    for T in target:
        while len(grow) < T:
            grow += unit
            cb.ban(head + grow) if len(grow) % 50 == 0 else None   # move the resume along as a growing slot does
        ts = []
        for r in range(6):
            g = grow + unit * (r + 1)
            t0 = time.perf_counter(); got = cb.ban(head + g); ts.append((time.perf_counter() - t0) * 1e3)
        slot = CC.slot_of(head + g)
        st = CC.reach(slot[1], [1, 2, 4], slot[0])[0]
        pts[T] = dict(ms_median=round(statistics.median(ts), 2), ids=len(got[0]), why=(got[2] or 'ban')[:30], state=st, slot_len=len(slot[1]))
        print(name, T, pts[T], flush=True)
    res[name] = pts
json.dump(dict(tree=tree, code_check=CC.__file__, cases=res), open(out, 'w'), indent=1)
