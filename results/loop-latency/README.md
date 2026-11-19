# Where a looping answer's tokens go (phase 1 of the loop plan, 2026-11-15)

Stored records only, no model run. Builds: **4B NVFP4 W4A8 · llama.cpp · PC layer** (round 9, `r9.txt`) and **4B NVFP4 W4A8 ·
llama.cpp+MIP · PC layer** (round 10 short run, qw-full, st-full: `r10-pc.txt`). Every environment is printed apart; the round 10
rows were picked for reach (development rows), so their numbers describe those rows only.

- `scripts/pc/loop_latency.py`: the definitions (loop point, unit, onset O1/O2, kind) are in its docstring, fixed before any number
  was computed; a loop's unit is searched in its own phase only (a thinking loop before `</think>`, an answer loop after it).
  Kinds: round 9 General's loop closes carry the hand labels (`results/decide-layer-r9/labels.json`); every other loop gets
  `tools/igc/loop_class.classify` (55 of 69 agree with the hand labels).
- `scripts/pc/search_tokens.py` (`search-tokens.txt`): tokens on trial-division lines (one dividend divided by 5 or more different
  divisors in one answer). `scripts/pc/search_past_root.py` (`search-past-root.txt`): of those, the lines whose divisor is past the
  dividend's square root.

## What it shows

1. **A loop's repeating run is short.** From the run's start (O2) to the `stuck` stop, round 9 control (no closer, 72 loops): median
   1,720 tokens; the runs hold 150,855 of the 1,563,648 tokens of those answers (**9.6 %**). With closers (round 9 General, 81 loops):
   median 973; 10.4 % once the text the answer close and rewind cut out is counted as run (140,558 of 1,353,973; 8.0 % in the stored
   text alone). The rest, 84-90 %, is written before the first onset. A close at the onset itself would save at most that ~10 % in
   round 9. **With round 10's B flags the runs are a third:** counting the cut text (2026-11-20, ERRATA MR-41's rule), B 27.3 % (round
   10 short run) and 34.0 % (the question-work and steering runs' B), CH 18.7 %, BW 31.9 %, CS 34.5 %, against 9-21 % in the stored
   text: most of it is the final answer's loops that `--answer-rewind` and `--answer-close` cut (`r10-pc.txt`).
2. **What fills the tokens before the onset** (round 9): control's 1.41M split DeepMind wrong 709k, MATH wrong 704k; General's 1.11M
   DeepMind right 479k, DeepMind wrong 264k (106k of it trial division), MATH right 252k, MATH wrong 114k. The share of tokens repeating
   an earlier 12-gram (digits masked) is 0.35 median before the onset against 0.24 in right answers with no loop (weighted by tokens
   0.42 General, 0.34 control; longer text repeats more, so part of the gap is length). Read by hand so far: 2 answers
   (`dm_div_big-2783#0` General: trial division; `stdmath-1cc4b122#0` control: a level 5 problem's reasoning). Which part is reasoning
   and which is near-repetition is not settled by these two.
3. **Trial division past the square root.** Trial division of N by d > √N finds nothing a smaller divisor did not (a factor above the
   root pairs with one below it), so by mathematics the search is over there. Of the trial-division tokens: round 9 General 97,117 of
   158,110 (**61 %**), control 12,751 of 28,908 (44 %); round 10 CH 80 %, qw B 62 %, qw BW 83 %, st CS 83 %. `dm_div_big-1395#1` BW wrote
   `12301 is prime ... So gcd is 1` itself, then divided 12301 by every odd number up to 2,451 (√12301 ≈ 111): 63k tokens.
   `dm_mixed_longer-926#0` CH's 35k tokens after `</think>` (P17) are the same (35,422 of 37,153 past the root).
4. **Why General searches more than control on the same rows:** control runs without `--guard-progress`, so its counting check ends a
   search after 64 masked rounds (`stuck`); General's guard lets a search go while its divisors keep changing, and 27 % of the
   tokens on General's search lines are MIP's own puts (the quotients). Every one of the five long searches of round 9 General
   (`div_big-5070#0/#1`, `1395#1`, `2783#0`, `4138#1`) ended wrong in both arms (the form, P1).
5. **Self-escape (round 9 control, no closer):** of the answers whose most repeated line (12+ tokens) came back k times, finished by
   themselves (right in all but 1-2): k 8: 24 of 90; k 10: 11 of 77; k 12: 8 of 73; k 15: 4 of 67. Today the line-back check acts at
   16 and the exact cycle at 20 rounds.
6. **Doubt words before the onset** (`put_reject.py`'s REJECT, per 1,000 tokens, the 2,048 before O2): median 7.3-7.8 against 2.9-3.4
   in right answers' windows (round 9). At 10.7 per 1,000: above 23 of 72 control onsets and 8 of 760 loop-free right windows (1 %).
   A signal to arm a detector, not to act.

หมายเหตุ: the General arms' token counts include the tokens MIP put; O2 is used throughout (O1, the unit's first occurrence, is
100-6,000 tokens earlier by kind).

---

# token ของคำตอบที่วน loop หายไปไหน (ระยะ 1, 2026-11-15)

อ่านจาก records ที่เก็บไว้ ไม่ได้รัน model

1. **ช่วงที่วนซ้ำจริงสั้น** control รอบ 9 (ไม่มีตัวปิด 72 loop) ช่วงวนมี median 1,720 tokens รวมเป็น 9.6 % ของ token ในคำตอบที่มี
   loop อีก 84-90 % อยู่ก่อนเริ่มวน ต่อให้ปิดได้ทันทีที่เริ่มวนก็ประหยัดได้ไม่เกินราว 10 % ในรอบ 9 (General 10.4 % เมื่อนับข้อความที่
   answer close กับ rewind ตัดออกด้วย) **แต่ใน arm ที่ใช้ flag ของ B รอบ 10 ช่วงวนเป็นราวหนึ่งในสาม** (B 27-34 %, CH 18.7 %, BW 31.9 %,
   CS 34.5 % เมื่อนับข้อความที่ถูกตัด) ส่วนใหญ่เป็น loop ในคำตอบสุดท้ายที่ rewind กับ answer close ตัดออก
2. **ก่อนเริ่มวน** control ใช้ไปกับ DeepMind ที่ผิด 709k และ MATH ที่ผิด 704k ส่วน General มีการหารหาตัวประกอบ 106k ใน DeepMind
   ที่ผิด ข้อความก่อนวนซ้ำกว่าคำตอบปกติเล็กน้อย อ่านเองไปแล้ว 2 คำตอบ ยังสรุปไม่ได้ว่าส่วนไหนเป็นการคิดจริง
3. **หารเกินรากที่สอง** หาร N ด้วย d ที่เกิน √N หาตัวประกอบใหม่ไม่ได้แล้วทางคณิตศาสตร์ token ของการหารหาตัวประกอบ 61-83 %
   อยู่เกินรากที่สอง เช่น BW เขียนเองว่า `12301 is prime ... gcd is 1` แล้วยังหาร 12301 ด้วยเลขคี่ทุกตัวถึง 2,451 (√12301 ≈ 111)
   ใช้ไป 63k tokens และ 35k tokens หลัง `</think>` ของ `926#0` CH (P17) ก็เป็นแบบนี้
4. **General หาตัวประกอบมากกว่า control** เพราะ control ไม่มี `--guard-progress` การค้นหาจึงถูกตัดเป็น `stuck` และ 27 % ของ
   token บนบรรทัดค้นหาของ General เป็นค่าที่ MIP ใส่ ทั้ง 5 คำตอบที่ค้นหายาวผิดทั้งสอง arm (เพราะรูปแบบ, P1)
5. **หลุดจาก loop เอง** (control รอบ 9): บรรทัดเดิมกลับมา 12 ครั้ง หลุดเอง 8 จาก 73 ที่ 15 ครั้ง 4 จาก 67
6. **คำลังเลก่อนเริ่มวน** หนาแน่นกว่าปกติราว 2 เท่า ใช้เป็นสัญญาณเตรียมจับได้ แต่ไม่ใช่สัญญาณให้ลงมือ
