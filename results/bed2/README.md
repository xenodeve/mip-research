# Test bed 2 (2026-11-26): questions in the gate's trusted forms

Why: `--verified-candidate-close`, `--wrong-path` and `--system-route` act only through `tools/igc/trust_gate.act_allowed`, whose
trusted forms are 'fixed arithmetic' and 'linear equation'. MATH-500 has no question in either form, so on MATH these mechanisms
cannot act. This bed holds 40 questions of the two kinds, drawn from DeepMind modules no rule was written from. Every question is one
fixed computation or one linear equation: the bed measures software answering or checking (classes "guided by software" and
"written by software"), not MIP guiding a model's reasoning (AGENTS.md, "The test bed must be able to show the claim").

## Source

- DeepMind Mathematics Dataset v1.0 (Saxton et al. 2019, arXiv:1904.01557), Apache-2.0, the official tarball
  `https://storage.googleapis.com/mathematics-dataset/mathematics_dataset-v1.0.tar.gz` (2,333,082,954 bytes, Last-Modified
  2019-08-07, ETag / md5 `c5f9590beaf2d2445b55240ce0dab9a5`; the md5 of the stream read on 2026-11-26 matches). The Hugging Face copy
  `deepmind/math_dataset` (revision `3ed8be29`) holds only a loading script that downloads the same tarball, with no parquet
  conversion; the third-party copies drop the file order the ids need, so the tarball was used.
- Read as a stream; only the seven module files below were written (outside the repository), sha256:

| file | sha256 |
|---|---|
| interpolate/algebra__linear_1d | `38f82c72029378aa0f8980aefbacdbaf3fe207d79aabdbbb76b5c17b4717ca7d` |
| interpolate/arithmetic__mixed | `22d39bbdc4053be4abf85c0b75074cd808cee1951e91c7d0f604ce76f0b0da7b` |
| interpolate/arithmetic__add_sub_multiple | `ffd41f663037ff70494a48dd0befa16d199da1a9faa384c1476083a5c773b49a` |
| interpolate/arithmetic__mul_div_multiple | `24ac4ffd485599df05070ff6c8a6961d56ae1b931e9b6088c02c3e184fc3df8a` |
| extrapolate/arithmetic__mixed_longer | `943cf24ba23369aaa14fe751f0ed6cbcd8c87ed10314b9219e09c2abcf518bb9` |
| extrapolate/arithmetic__add_sub_multiple_longer | `87a9f9ced968c8633a97a35494f161c3be197ca2f87033f04a4aa5d3e1287220` |
| extrapolate/arithmetic__mul_div_multiple_longer | `7613e18db6457a608057d3190d578053ac9a285084ec0d6969a0a4b1b775bf6c` |

## Draw (`scripts/pc/bed2_rows.py`, fixed before any row was read)

Seed 1126 (per module `random.Random('1126-<group>')`); 20 `linear_1d` + 20 fixed arithmetic: interpolate `mixed` 3,
`add_sub_multiple` 3, `mul_div_multiple` 4, extrapolate `mixed_longer` 3, `add_sub_multiple_longer` 3, `mul_div_multiple_longer` 4.
Ids `dm_<group>-<index>`, index = the pair index in the module file. Excluded: every id in stored work (`--seen` over `mip-work`, this
repo's `results/` and the main checkout's `results/`, text files and the text members of `.tar` archives: 368 ids) and the seed-0 rows
of `mul_div_multiple_longer`. Every row gets the neutral line `Put the final answer in \boxed{} at the end.` The ids are in
[`ids-1126.json`](ids-1126.json); the rows with answers stay outside the repository.

## Reach on the PC (`scripts/pc/bed2_reach.py`, no model; tree `a7590ac`)

| module | rows | form (trust_gate) | route (a) answers at once (= gold) | gold: close / write allowed | gold + 1: wrong_path / return allowed | integer part of a non-integer gold refused |
|---|---|---|---|---|---|---|
| linear_1d | 20 | not read 20 | 0 | 0 / 0 | 0 / 0 | - |
| mixed | 3 | fixed arithmetic 3 | 3 (3) | 3 / 3 | 3 / 3 | 2 of 2 |
| add_sub_multiple | 3 | fixed arithmetic 3 | 3 (3) | 3 / 3 | 3 / 3 | - |
| mul_div_multiple | 4 | fixed arithmetic 4 | 4 (4) | 4 / 4 | 4 / 4 | 1 of 1 |
| mixed_longer | 3 | fixed arithmetic 3 | 3 (3) | 3 / 3 | 3 / 3 | - |
| add_sub_longer | 3 | fixed arithmetic 3 | 3 (3) | 3 / 3 | 3 / 3 | - |
| mul_div_longer | 4 | fixed arithmetic 4 | 4 (4) | 4 / 4 | 4 / 4 | - |
| **total** | **40** | fixed 20, not read 20 | **20 (20)** | **20 / 20** | **20 / 20** | **3 of 3** |

On that tree the 'linear equation' form read 0 of the 20 `linear_1d` rows: all 20 have one wording, `Solve <equation> for
<letter>.`, with the formula in plain text, and the form read a formula only inside `$...$`. With the formulas put in `$...$`
(`bed2_reach.py --dollar`, a presentation variant, information only) all 20 read as 'linear equation' and passed every act.

**After the plain-text grammar** (docs/detect.md, "Plain-text formulas"; 2026-11-26, I ran `bed2_reach.py` without `--dollar`):
`linear_1d` 20 rows, form 'linear equation' 20; the gold passes `close` and `write` 20 / 20; gold + 1 passes `wrong_path` and
`return` 20 / 20. The 20 fixed-arithmetic rows are unchanged (as in the table). So on the dataset's own text
`--verified-candidate-close` and `--wrong-path` can meet all 40 rows without `--system-route` and the 20 linear rows with it;
`--system-route` (b) / (c) can meet the 20 linear rows. The widening is not yet through an outside review round.

What each mechanism can meet, on the dataset's wording: `--verified-candidate-close` and `--wrong-path` 20 rows (the fixed arithmetic
rows) without `--system-route`; with it, route (a) answers those 20 at once, so they meet 0. `--system-route` (b) / (c) meet 0 (they
need the linear form). On the `$` variant: close and wrong path 40 without the route, 20 (the linear rows) with it.

<sub>Note: the cost estimate for session 3 on this bed is in the report to the master agent (subagent, 2026-11-26), not here: no
token measurement exists for `linear_1d`, the interpolate modules or `add_sub_multiple_longer` on the 4B.</sub>
