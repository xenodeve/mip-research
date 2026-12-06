"""py4f_exposure.py: modules master plan PY4f, the exposure count owed before the fresh-draw read rules. CPU only; no model, no engine.

Of the stored answers of PY4e's fork folders (the 18 arm folders of the PY4f replay record), how many carry an answer close (the
cue after an answer loop) and end on a value proved false that PY4f's ban (--code-ban-read) would NOT have banned. Reads the replay
record (results/modules-1205/py4f-replay-unknown.json: per folder the false-ended replies with a new-ban hit, `hit_keys.false`, and
those without, `escape_ids`) and each folder's records.json (the `answer close` / `answer rewind` events). Prints ids and counts
only: never a value, a gold or a reply's text.

  python scripts/pc/py4f_exposure.py results/modules-1205/py4f-replay-unknown.json
"""
import json
import sys
from pathlib import Path


def key(x):
    return f"{x['id']}#{int(x.get('sample', 0))}"


def main(argv=None):
    a = (argv or sys.argv[1:])
    R = json.loads(Path(a[0]).read_text(encoding='utf-8'))
    out = {}
    for name, _bank, dirs in R['inputs']['sets']:
        for d in dirs.split(','):
            sub = f"{name}/{Path(d).parent.name}/{Path(d).name}"
            v = R['sets'][sub]
            false_hit = set(v['hit_keys'].get('false', []))
            false_nohit = {k for ks in v['escape_ids'].values() for k in ks}
            recs = json.loads((Path(d) / 'records.json').read_text(encoding='utf-8'))
            has = lambda x, kind: any(e.get('kind') == kind for e in x.get('events') or ())   # noqa: E731
            close = {key(x) for x in recs if has(x, 'answer close')}
            out[sub] = dict(answers=len(recs), answer_close=len(close), answer_rewind=sum(has(x, 'answer rewind') for x in recs),
                            false_ended_new_hit=sorted(false_hit), false_ended_no_new_hit=sorted(false_nohit),
                            close_and_false_new_hit=sorted(close & false_hit),
                            close_and_false_no_new_hit=sorted(close & false_nohit))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
