# Where a looping answer's tokens go (phase 1 of the loop plan, 2026-11-15)

Stored records only, no model run. Builds: **4B NVFP4 W4A8 · llama.cpp · PC layer** (round 9, `r9.txt`) and **4B NVFP4 W4A8 ·
llama.cpp+MIP · PC layer** (round 10 short run, qw-full, st-full: `r10-pc.txt`, `search-tokens.txt`). Every environment is printed
apart; the round 10 rows were picked for reach (development rows), so their numbers describe those rows only.

- `scripts/pc/loop_latency.py`: the definitions (loop point, unit, onset O1/O2, kind) are in its docstring, fixed before any number
  was computed. Kinds: round 9 General's loop closes carry the hand labels (`results/decide-layer-r9/labels.json`); every other loop
  gets `tools/igc/loop_class.classify` (55 of 69 agree with the hand labels).
- `scripts/pc/search_tokens.py`: tokens on trial-division lines (one dividend divided by 5 or more different divisors in one answer).

## What it shows

1. **A loop's repeating run is short; the answer before it is long.** From the run's start (O2) to the close or the `stuck` stop:
   median 1,023 tokens (round 9 General, 85 loops), 1,720 (control, 72 loops); 866-1,301 on the round 10 arms. Of the tokens of
   answers with a loop, the runs hold 131,335 of 1,375,171 (General, 9.6 %) and 150,855 of 1,563,648 (control, 9.6 %); 9-21 % on the
   round 10 arms. 84-90 % comes before the first onset. Closing every loop at its onset would save at most that ~10 %.
2. **The text before the onset is only a little more repetitive than a right answer's thinking:** the share of tokens repeating an
   earlier 12-gram (digits masked) is 0.31-0.34 median before the onset (round 9) against 0.24 in right answers with no loop
   (4,096+ tokens; longer text repeats more, so part of the gap is length). It is long work, not a hidden loop.
3. **Read by hand:** `dm_div_big-2783#0` (General) spends ~32k of 42k tokens dividing 1110617 by every prime (`1110617 / 6827 =
   162.6800... No.`), a search software does at once; `stdmath-1cc4b122#0` (control) spends 61k tokens on a hard problem's reasoning
   (MATH level 5). Searches: 158,110 of 3.64M tokens in round 9 General (4.3 %, 30 answers, 5 `div_big` answers hold 131k), 28,908
   in control (0.8 %); 11-14 % on the rows the question line reaches (qw/st B, CS, round 10 CH, where `mixed_longer-926#0` CH holds
   37k after `</think>`, P17). General searches more than control on the same rows (puts make each trial line cheap and
   `--guard-progress` lets new divisors go).
4. **Self-escape (round 9 control, no closer):** of the answers whose most repeated line (12+ tokens) came back k times, how many
   finished by themselves, all right but one or two: k 8: 24 of 90; k 10: 11 of 77; k 12: 8 of 73; k 15: 4 of 67. Today's line-back
   check acts at 16 and the exact cycle at 20 rounds; a close at 12 would reach 65 stuck answers and 8 that end right alone.
5. **Doubt words before the onset** (`put_reject.py`'s REJECT, per 1,000 tokens, the 2,048 before O2): median 7.3-7.8 against 2.9-3.4
   in right answers' windows (round 9). At 10.7 per 1,000 it is above 23 of 72 control onsets and 8 of 760 loop-free right windows
   (1 %): a signal to arm a detector early, not to act.

หมายเหตุ: the General arms' token counts include the tokens MIP put. O1 (first occurrence of the unit) is earlier than O2 by a median
of 100-6,000 tokens per kind; O2 is the one used above.

---

# token ของคำตอบที่วน loop หายไปไหน (ระยะ 1, 2026-11-15)

อ่านจาก records ที่เก็บไว้ ไม่ได้รัน model

1. **ช่วงที่วนซ้ำจริงสั้น ส่วนที่ยาวคือก่อนเริ่มวน** จากจุดเริ่มวนถึงจุดปิดใช้ median 1,023 tokens (General รอบ 9) และ 1,720
   (control) ช่วงวนรวมกันเป็นแค่ 9.6 % ของ token ในคำตอบที่มี loop อีก 84-90 % อยู่ก่อนเริ่มวน ต่อให้ปิด loop ได้ทันทีที่เริ่ม
   ก็ประหยัดได้ไม่เกินราว 10 %
2. **ข้อความก่อนเริ่มวนไม่ได้ซ้ำมากกว่าคำตอบที่ถูกเท่าไร** (0.31-0.34 เทียบ 0.24) เป็นงานยาวจริง ไม่ใช่ loop ที่ซ่อนอยู่
3. **อ่านเองแล้ว** `div_big-2783#0` ใช้ ~32k tokens หาร 1110617 ด้วยจำนวนเฉพาะทีละตัว ซึ่ง software ทำได้ทันที ส่วนโจทย์ MATH ยาก
   เป็นการคิดจริง การค้นหาตัวประกอบกิน 4.3 % ของ token ทั้งหมดของ General รอบ 9 (ส่วนใหญ่อยู่ใน `div_big` 5 คำตอบ) และ 11-14 %
   บนแถวที่ question line อ่านได้
4. **model หลุดจาก loop เองได้ไหม** (control รอบ 9): บรรทัดเดิมกลับมา 12 ครั้ง หลุดเองและตอบถูก 8 จาก 73 คำตอบ ที่ 15 ครั้ง 4 จาก 67
5. **คำแสดงความลังเลก่อนเริ่มวน** หนาแน่นกว่าคำตอบปกติราว 2 เท่า ใช้เป็นสัญญาณเตรียมจับได้ แต่ไม่ใช่สัญญาณให้ลงมือ
