"""Invented articles and Search rows for DK1's tests and its end-to-end run on CPU, in the shapes of the real inputs:
`wikimedia/wikipedia` parquet rows (id, url, title, text) and the Search rows of scripts/pc/search_rows.py with PopQA's test.tsv
beside them. No real article, question or answer is in this file."""
import csv
import json
from pathlib import Path

FILES = [
    [('12', 'Ostrava Glassworks (company)',
      'Ostrava Glassworks is a glass maker founded in 1921 by Dr. Jan Novak. It employs 3.5 thousand people.\n\n'
      'History\n\nIn 1950 the plant moved to St. Louis, Missouri. The U.S. branch closed in 1999. '
      'Ostrava Glassworks reopened it in 2004.\n\nProducts\n\nIt makes bottles.'),
     ('20', 'Lumen Harbor',
      'Lumen Harbor is a coastal town in Veloria. The mayor of Lumen Harbor is Tara Quill. Its port opened in 1888.')],
    [('21', 'Tara Quill',
      'Tara Quill is a politician by occupation, born in Pellmouth in 1961.\n\nCareer\n\n'
      'She was elected mayor of Lumen Harbor in 2010.'),
     ('40', 'Mercury (planet)', 'Mercury is the smallest planet of the Solar System.'),
     ('41', 'Mercury (element)', 'Mercury is a chemical element with the symbol Hg.')],
    [('50', 'Filler One', 'Zzzfiller words here.'),
     ('51', 'Filler Two', 'Zzzfiller words here.'),
     ('52', 'Filler Three', 'Zzzfiller words here.')],
]

ROWS = [
    dict(id='popqa-1', set='popqa', side='tune', family='occupation|q1', question="What is Tara Quill's occupation?",
         answer=['politician', 'statesperson']),
    dict(id='popqa-2', set='popqa', side='tune', family='place of birth|q1', question='In what city was Tara Quill born?',
         answer=['Pellmouth']),
    dict(id='popqa-3', set='popqa', side='check', family='producer|q2', question='Who founded Ostrava Glassworks?',
         answer=['nowhere']),
    dict(id='simpleqa-0', set='simpleqa', side='check', family='Politics', question='Who is the mayor of Lumen Harbor?',
         answer=['Tara Quill']),
]
SUBJECTS = {'1': 'Tara Quill', '2': 'Tara Quill', '3': 'Ostrava Glassworks'}


def write_dump(directory):
    import pyarrow as pa
    import pyarrow.parquet as pq
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    for n, arts in enumerate(FILES):
        table = pa.table(dict(id=[a[0] for a in arts], url=[f'https://en.wikipedia.org/wiki?curid={a[0]}' for a in arts],
                              title=[a[1] for a in arts], text=[a[2] for a in arts]))
        pq.write_table(table, d / f'train-{n:05d}-of-{len(FILES):05d}.parquet', row_group_size=2)
    return d


def write_rows(rows_path, popqa_tsv):
    Path(rows_path).write_text(''.join(json.dumps(dict(r, suite='kqa')) + '\n' for r in ROWS), encoding='utf-8')
    with open(popqa_tsv, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(['id', 'subj', 'prop', 'question', 'possible_answers'])
        for k, s in SUBJECTS.items():
            w.writerow([k, s, 'x', 'q', '[]'])
