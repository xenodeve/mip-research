# After the close: the final answer's cost and ending (2026-11-20)

4B NVFP4 W4A8 · llama.cpp · PC layer, stored records only (no model run). Script: `scripts/pc/answer_phase.py`; output:
`answer-phase.txt`. Rule score by today's scorer (the API reader has refused every call since 2026-11-14); a record scored
differently on its own day is listed in the output. Answer tokens include the text `--answer-rewind` and `--answer-close` cut out
(`cut_tokens`), which the records' `tokens` leave out (ERRATA MR-41).

**What it answers.** Every early close so far (`--question-close` BC, the candidate steering CS, `--search-bound` sb) moved the work
into the final answer. Here, for every answer: how the thinking closed (the model's own `</think>`, or software's loop close /
question close), what the final answer then cost, and how it ended (own stop, rewound, or forced: software put the final-answer cue).

## Results

- **After the model's own close the final answer is short and almost always right**: median 648-843 tokens per arm; round 9 General
  161 of 166 right, control 157 of 159; 0-2 forced endings per arm.
- **After software's loop close the answer costs more, and a forced ending marks the wrong ones.** Round 9 General: 66 answers
  closed by the loop close on 45 questions, 46 right (median 858 answer tokens, 37 own endings, 9 forced) and 20 wrong (median
  4,649, 4 own, 16 forced). The same split in every arm read (round 10 A / B / CH, the question-work and steering runs).
- **BC put the whole answer after the close:** 180,939 of its generated tokens are in the final answer; its 5 wrong answers
  (3 questions) all ended forced, median 14,351 answer tokens.
- **The forced and wrong answers** (54 answers on 15 questions over all arms; one question repeats across arms that reran the same
  misses):

  | what the scorer read | answers | questions |
  |---|---|---|
  | a wrong value | 24 | 12 |
  | a cut decimal of the right value (`-551216.0526...` for `-10473105/19`) | 21 | 4 (`div_big` 1395, 2783, 5070, 9991) |
  | no answer (two boxes: the decimal *or* the fraction) | 6 | 3 |
  | the right value with the sign lost | 2 | 2 |
  | the right value as a mixed number (`-551216 \frac{1}{19}`) | 1 | 1 |

  Every row of the cut-decimal and two-box classes carries **our** prompt line `Give the final answer as a single number`, the
  known cause of P1 ([failures](../../docs/failures.md), "The DeepMind rows' prompt line"); frozen10 onward drops it. The model
  loops between the decimal and the fraction until the answer close forces a box. `--approx-put` put nothing in these answers:
  every arm read ran `--think-only`.
- **The search-bound smoke's search was a reduction check.** In `div_big-1395` the trial division after `</think>` divides the
  numerator 73388 (67 lines) and its cofactor 2621 (61 lines in B): the model is asking whether `-73388/36903` reduces, which
  `12301 is prime` does not answer.
- **Paired arms** (same rows and seeds; the model's generated tokens, cut text included, software's puts apart): question-work BW
  against B 0 right -> wrong, 2 wrong -> right, 143,816 against 197,175 tokens; BC 3 right -> wrong (off); CS against B 2 right ->
  wrong, 1 wrong -> right, 298,155 against 202,713 (off).

## What follows

1. The search-bound test rows all carry the single-number line, so a test there measures search-bound inside the form doubt the
   line causes. The next run uses the same rows with the neutral line (`Put the final answer in \boxed{} at the end.`, as frozen10).
2. For the developer: whether the fact stated at a search's end should answer the model's question (the gcd of the fraction's
   terms, or the fraction reduced) rather than N's factorization; whether `X or Y` stays a no-answer; whether a mixed number of the
   right value counts right under the equal-form ruling (one answer, r10 CH `9991#1`).

---

# หลังปิด thinking: คำตอบสุดท้ายใช้ token เท่าไรและจบแบบไหน (2026-11-20)

4B NVFP4 W4A8 · llama.cpp · PC layer วัดจาก records ที่เก็บไว้ ไม่ได้รัน model ใหม่ script `scripts/pc/answer_phase.py` ผลอยู่ใน
`answer-phase.txt` คะแนนเป็นของกฎตรวจ (ตัวตรวจปัจจุบัน) เพราะ API reader ยังตอบ 403 อยู่ จำนวน token ของคำตอบนับรวมข้อความที่
`--answer-rewind` กับ `--answer-close` ตัดออกไปด้วย ซึ่ง `tokens` ใน records ไม่ได้นับ (ERRATA MR-41)

**ผล**
- ถ้า model ปิด thinking เอง คำตอบสั้น (median 648-843 token) และเกือบทั้งหมดถูก: รอบ 9 General ถูก 161 จาก 166, control 157 จาก 159
- ถ้า software ปิดให้ คำตอบยาวขึ้น และคำตอบที่ถูกบังคับให้ตอบคือกลุ่มที่ผิด: รอบ 9 General ปิดโดย loop close 66 คำตอบ ถูก 46
  (median 858 token, จบเอง 37, ถูกบังคับ 9) ผิด 20 (median 4,649, จบเอง 4, ถูกบังคับ 16) และเป็นแบบเดียวกันในทุก arm ที่อ่าน
- BC ย้ายงานทั้งหมดไปไว้ในคำตอบ คำตอบผิด 5 คำตอบ (3 โจทย์) ถูกบังคับให้ตอบทั้งหมด median 14,351 token
- คำตอบที่ถูกบังคับให้ตอบแล้วผิด 54 คำตอบจาก 15 โจทย์: ค่าผิด 24 (12 โจทย์), ทศนิยมที่ตัดของค่าที่ถูก 21 (4 โจทย์ `div_big`),
  ไม่มีคำตอบเพราะตอบสองกล่อง "ทศนิยม หรือ เศษส่วน" 6 (3 โจทย์), เครื่องหมายหาย 2, จำนวนคละที่ค่าเท่ากับคำตอบ 1
- ทุกข้อในกลุ่มทศนิยมและกลุ่มสองกล่องใช้คำสั่ง `single number` **ของเราเอง** ซึ่งเป็นสาเหตุที่รู้อยู่แล้วของ P1 และ frozen10 เลิกใช้แล้ว
  model วนเลือกระหว่างทศนิยมกับเศษส่วนจนถูกบังคับให้ตอบ `--approx-put` ไม่ได้ทำงานในคำตอบเลย เพราะทุก arm ใช้ `--think-only`
- การค้นหาใน smoke ของ search-bound จริงๆ คือการเช็กว่าเศษส่วนตัดทอนได้ไหม: หลัง `</think>` model หาร 73388 (ตัวเศษ) 67 บรรทัด
  ข้อความ `12301 is prime` จึงไม่ได้ตอบคำถามที่ model ถามอยู่

**ต่อไป**
1. ชุดข้อที่ใช้ทดสอบ search-bound ใช้คำสั่ง single number ทั้งหมด รอบหน้าจะใช้ข้อเดิมแต่เปลี่ยนเป็นคำสั่งกลางแบบ frozen10
2. ให้ผู้พัฒนาตัดสิน: ข้อความที่ใส่ตอนจบการค้นหาควรตอบคำถามของ model (ห.ร.ม. ของเศษกับส่วน หรือเศษส่วนอย่างต่ำ) แทนการแยกตัวประกอบ N
   ไหม, การตอบ `X or Y` ยังนับเป็นไม่มีคำตอบไหม, และจำนวนคละที่ค่าถูกนับถูกไหม (1 คำตอบ)
