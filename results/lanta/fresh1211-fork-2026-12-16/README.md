# fresh-1211 fork stage, pair py4fal, on LANTA (2026-12-16)

Read rules: `results/modules-1205/py4f-fresh-read-rules.json`, addenda A5-A8 (A8: tree `8e0d7d1`, runner `2a75db7`, 8 h wall,
right->wrong stops only with a ban step). Label: 4B NVFP4 W4A8 · llama.cpp+MIP (8fa1099, sm_80) · LANTA A100 (PC text to cut),
MathBackend Fraction. `gpu-limited`, billing 0 (AllocTRES carries no billing term; SHr 108.00 before and after).

| job | bank | elapsed | pass-check | judge (`dead.json`) |
|---|---|---|---|---|
| 6814104 | bank-right (20 forks, 40 answers an arm) | 0:09:44 | PASS | not dead, nothing in flight at a KV line |
| 6814113 | bank-room-c00 (23 forks, 46) | 0:30:45 | PASS | not dead |
| 6814117 | bank-room-c01 (23, 46) | 1:43:49 | FAIL: 12 KV error lines | not dead; 8 `kv retry` lines, the only key in flight and the pool filler `py4fal:py4fgen-337#3` (slot at 177,745 tokens): sticky, finish `length` |
| 6814118 | bank-room-c02 (23, 46) | 1:45:49 | FAIL: 12 KV error lines | not dead; 8 `kv retry` lines, the only key in flight and the pool filler `py4fal:py4fgen-320#1` (slot at 208,821 tokens): sticky, finish `length` |

**Status of c01 and c02, from the committed rules only:** each shard's pool was filled by one runaway answer of the ban arm, alone in
flight at every KV line; no other key was hit, so no rerun is owed (`attempts.ban.attempts[0].hit` is empty, `sticky` names the runaway).
Under A7's sticky-runaway rule (A8 amends it only for answers cut by the wall, which these were not) the runaway stays a wrong `length`
answer, in the pairs. Both shards hold 46 records an arm. pass-check's KV condition is the smoke's health check (`scripts/lanta/pass-check.sh:70`);
the judge is the measurement's rule; its FAIL is recorded here beside the judge's verdict.

**Exposure:** a log tail of job 6814117 printed the arm's `REPORT` line for c01 (right count of the ban arm over its 46 answers, rule)
before the status above was settled; the status was then settled from the rule text and the judge's fields only. Log tails no longer
print `REPORT` lines.

## Result of the py4fal pair (read on the PC, 2026-12-16)

Copied back whole (sha256 of the tar = the manifest's), then `scripts/lanta/finish-on-pc.sh RUN py4fal run-8e0d7d1 BANKDIR`: the
API reader on every arm folder, read-ban per bank, read over the 3 room shards; 0 replies with no verdict; every folder DONE.
Reads: `read-bank-room-py4fal-shards.json` (primary, A6) and `fork-bank-right/read-py4fal.json` (trade-off), in the copied run folder
`C:/Users/xenod/mip-work/lanta-back/f1211-py4fal/py4f-fresh-1211` (outside the repo).

**Primary (A6): py4fal against py4fal-ref, room bank (69 forks, 49 q, 138 pairs).** The headline is the length-wrong count (A7: a
`length` runaway is wrong; the plain rule count scores the two runaways `py4fgen-320#1`, `py4fgen-337#3` right, which the sentence
above already says they are not).

| score | ref right | ban right | ban only | ref only | one-sided sign p (answers) | by question (ban only q / ref only q), p |
|---|---|---|---|---|---|---|
| rule, length wrong (headline) | 1 | 26 | 26 | 1 | 2.1e-07 | 16 / 1, 1.4e-04 |
| reader, length wrong | 1 | 22 | 22 | 1 | 2.9e-06 | 14 / 1, 4.9e-04 |
| corrected (rule = reader, finish stop) | 1 | 21 | 21 | 1 | 5.5e-06 | 14 / 1, 4.9e-04 |
| rule as scored (runaways right) | 1 | 28 | 28 | 1 | 5.6e-08 | 16 / 1, 1.4e-04 |

Pass rule (lead >= 2, p < 0.05, rule and reader): **passed**. No stop fired (every key of `stop` empty; right->wrong with a ban step 0).

**Where the gain comes from** (subagent, Sonnet, checked by reproducing both partition sha16s and the read's token totals):
every ban-only answer with a `code ban` event is in an armed fork (bank addendum: 28 armed forks / 22 q, sha16 59659519b02b1bb1);
of the 26 headline ban-only answers 25 carry a ban step; the one without, `py4fgen-60#2`, sits in a not-armed fork with two answer
rewinds and an answer close (no ban), counted as path noise; it is in all five ban-only lists (rule, reader, corrected, both length-wrong), checked directly. In the ban arm 54 of the 56 armed answers carry a ban step, 0 of the 82
not armed. Classes of the ban arm's 26 headline right answers: guided by software 26, model's own 0 (the rule-as-scored 28 add the two runaways, class model's own; ref: model's own 1).

**The one ref-only answer, `py4fgen-152#0`:** no event of any kind in either arm, fork not armed, same 4,098-token prefix and seed,
the texts part 18 characters after the same `</think>` (first reply token 5): path noise of the engine (PB-48), a draw under A8.

**Every touch:** 12,679 ban steps over 54 answers / 22 q (read-ban `audit`): on the 28 rule-right answers 10,266 steps, 16,988 bans of a value proved false, 0 of a value not proved false; on the 110 rule-wrong answers 2,413 steps, 2,426 bans of a value proved false, 0 not; one
`ban_read_unknown` step (`py4fgen-323#2`). After the ban, the ban arm's reply wrote the box value in 25 answers (15 q), another false
value 22 (11 q), no readable value 5, stuck 2; the reference wrote the value the ban would have stopped in 48 answers (21 q).
`false_ended_no_ban_hit`: 2 answers, 1 q (`py4fgen-202#0/#1`) in both arms.

**Tokens, with cause:** continuation tokens ref 19,951, ban 628,388. The two runaways take 497,006 (252,938 and 244,068; 6,800 and
1,416 ban steps; both armed, both wrong). The other 136: ban 131,382 against ref 19,853; of those, the 52 answers with a ban step
115,746 against 2,546 in the reference (cause not read from the records yet: the extra tokens follow the ban steps, what the model writes in them is unread), the 84 without 15,636
against 17,307 (no act, near equal).

**Rule and reader differ** (ids only): ref none; ban arm rule right / reader wrong `py4fgen-259#1`, `-296#2`, `-337#3` (runaway),
`-420#0`, `-420#3`, `-458#1`; rule wrong / reader right `py4fgen-327#3`. Not yet read row by row.

**Trade-off, right bank (20 forks, 19 q, 40 pairs):** ref 39, ban 40 (rule = reader = corrected), ban only 1 (`py4fgen-97#1`),
ref only 0; no stop; 111 ban steps, all on values proved false; tokens ref 2,091, ban 2,131. No right answer lost.

**Status of the set:** fresh-1211's fork answers are now read: from here on fresh-1211's arm half is development rows; its final half stays unread until the confirmation of py4fal (record: [`../fresh1211-final-2026-12-17/README.md`](../fresh1211-final-2026-12-17/README.md)).

## The py4fta pair (A6 secondary, A9 attribution; read on the PC, 2026-12-16)

Jobs 6814765 (bank-right, 0:09:45), 6814783 / 6814784 / 6814785 (room c00 / c01 / c02, 0:19:57 / 0:29:02 / 0:24:00), runner
`58bdd72` (A9), tree `8e0d7d1`, same label and flags as py4fal plus `--turn-anchor`; every pass-check PASS, every judge not dead
(no KV line), no `length` answer. Only the `-ta` folders were copied back (sha256 = the manifest's) and placed beside the DONE py4fal
folders; finish-on-pc.sh: 0 replies with no verdict, read-ban and read-pair exit 0 on every bank, every `-ta` folder DONE.

**A9's marker on the live path** (counted before the read, fields only): in py4fta 25 anchor-act events (`before_last_mark` true:
9 answer closes, 16 answer rewinds) and 73 with it false; in py4fta-ref 10, all false. The split can attribute per answer.

**Secondary 1 (py4fta against py4fta-ref, room, 138 pairs, 49 q):** rule 25 vs 1 (24 only vs 0, 14 q vs 0, p 6e-08); reader 20 vs 1
(19 vs 0, 12 q, p 1.9e-06); corrected 19 vs 1; length-wrong the same (no runaway). **A stop fired on py4fta's own read:** `ban: an
answer close that ended on a value proved false` on `py4fgen-178#0` (c01). Under A6 a stop on py4fta stops py4fta only.
Right bank: 40 vs 39, none lost. Continuation tokens room: py4fta 115,481, py4fta-ref 9,708.

**Secondary 2 (read-pair, py4fta against py4fal, same forks and seeds, two jobs):** room, length-wrong: rule py4fal 26, py4fta 25
(py4fta only 6, py4fal only 7, p 0.5); reader 22 vs 20 (5 vs 7). Right bank 40 vs 40. Parting over the room's 138: identical first
reply 83, parted before the first ban 23, after a ban at a step without one 30, at a step that carried the ban 2.
**A6's anchor stop, attributed by A9:** with an anchor act in the py4fta answer (stops): `py4fgen-241#2` and `py4fgen-320#0` (rule and
reader), `py4fgen-458#0` (reader); with none (draws, `right_to_wrong_no_anchor_act`): rule `296#2`, `420#0`, `420#3`, `241#3`, `60#2`;
reader `260#3`, `327#2`, `241#3`, `60#2`. As written (A6) the stop would list all of them.

**Outcome:** the anchor stop fires with an anchor act on 3 answers, 3 q (`241`, `320`, `458`), and py4fta's own close-on-false stop
fires once: `--turn-anchor` is **not adopted** (it was out of the stack whatever the read, A6). The primary result (py4fal) stands.
Seen beside, not a result: py4fta had no runaway and spent 115,481 continuation tokens on the room bank against py4fal's 628,388
(497,006 of which were py4fal's two runaways).

**Checks on the py4fta read (added the same evening):**
- **The close-on-false stop on `py4fgen-178#0` is the anchor's:** its events are two answer rewinds and an answer close, all with
  `before_last_mark` true (the anchored window). The runner's classifier compares the reply's value with the set's box value
  (`py4d_fork.after_class` with `row['box']`): that classifier puts its reply in "a value proved false (past the ban)". The id is in
  neither arm-only list (rule, reader); the set's `==` reading of this one answer was not run separately.
- The LANTA copies of the py4fal and py4fta folders stay READER-PENDING; the DONE folders with verdicts are the PC's copies.
- **The three anchor-stop ids** (`241#2`, `320#0`, `458#0`, 3 q) each carry two anchored rewinds and an anchored close, finish `stop`;
  no event lacks the field and no finish is `stuck`, so none is on the stop side by A9's "cannot be told" clause.
- **The two references part:** py4fta-ref and py4fal-ref have the same first reply in 122 of 138 room answers (16 part); tokens
  9,708 against 19,951. Neither is read against the other arm's reference (A6).
- **Touch audit, py4fta (room):** 6,546 ban steps over 54 answers; bans of a value proved false 2,734 (on the 25 rule-right answers)
  and 4,674 (113 rule-wrong), of a value not proved false 0. Right answers by class: guided by software 22, model's own 3
  (py4fta-ref: model's own 1). Tokens: answers an answer act touched 33 (18 q) 104,838; the rest 105 (44 q) 10,643.
- **The runaway forks of py4fal:** py4fta answered `py4fgen-320#1` and `py4fgen-337#3` at `stop` (4,027 and 3,418 continuation
  tokens; 84 and 15 ban steps; no anchor act), both in py4fta's right-only list against py4fal (length-wrong rule): a different draw
  of the same fork (PB-48), not the anchor's doing. A reach note for PY4f-rw / PB-51, not a gain.
- **pass-check on LANTA passed the read-pair line** (expected to fail): the runner wrote a read-pair there too; the read-pair files
  read here are the PC's, rewritten by finish-on-pc.sh after the reader (its log: `read-pair <bank> exit 0` per bank).

**Exposure note (2026-12-17):** while drafting A10 (the final-half confirmation), a subagent byte-scanned files under `mip-work`
for final-half ids and in doing so opened arm-half files that are never to be opened (stage-1 `triage.json`, `verdicts.json`, reader
logs, `inflight.jsonl`, `records.json`); only paths and match counts were printed, no content. The arm half was already read; the
scan found final-half ids only in the id lists (`py4f-fresh1211-ids.json`, the manifest). Nothing was deleted.
