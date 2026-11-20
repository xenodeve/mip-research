# `--search-bound` on the PC layer, under the neutral prompt line (2026-11-20)

**4B NVFP4 W4A8 · llama.cpp · PC layer** (`build-w4a8-mip`, no mip_id), development rows. Script `scripts/pc/pc_search.sh`, arms b
(round 10's B), b2 (b again: the noise floor), sb (b + `--search-bound`), 3 seeds, on round 9's and 10's 13 DeepMind rows with the
neutral line (`sbn-rows-5060.jsonl`, 7 rows on the RTX 5060 Ti; `sbn-rows-4070.jsonl`, 6 rows on the RTX 4070 SUPER; the question
line reads the same value on all 13). `scripts/pc/pc_qline.sh`: a, a2 = b without `--question-line`, on the 4070 rows. Output:
`sbn.txt`. Rule score by today's scorer; the API reader refuses every call (403 since 2026-11-14), so there is no reader score.

| | b | b2 | sb |
|---|---|---|---|
| 5060 Ti, 7 rows x 3 | 20 / 21 | 21 / 21 | 19 / 21 |
| 4070 SUPER, 6 rows x 3 | 18 / 18 | 18 / 18 | 17 / 18 |
| model's tokens, cut text included (5060 / 4070) | 320,270 / 150,001 | 368,778 / 112,519 | 275,502 / 113,671 |

- **Search-bound acted 6 times live (5 on the 5060 Ti, 1 on the 4070), every one on an answer that ended right**; each stated the
  factorization exact (`$12301$ is prime.`, `$73388 = 2^{2} \times 7 \times 2621$.`, `$1237763$ is prime.`, ...): **6 values right,
  0 wrong**, checked again with sympy's `factorint`. Its 3 wrong answers
  carry no search-bound event: `div_big-9991#0` and `#1` (a cut decimal and a two-box hedge after a forced ending; b and b2 got
  the same pairs right) and `mul_div_longer-9991#0` (a slip in the model's own algebra, the question line its only touch). b
  against b2 parts by one pair and b2 against sb by three (both halves), all untouched: the runs do not repeat by seed.
- **The searches go past the root without the single-number line too:** `div_big-1395`, 6 of 6 b and b2 answers (the replay: 71k and
  91k thinking tokens after the fire point); in sb, 769 thinking tokens ran after its fires. In all, sb's gap to b is the size of
  b2's gap to b (5060 Ti: sb 14 % below b, b2 15 % above it; 4070: sb 24 % below, b2 25 % below), and the final answers grew (answer
  phase, 5060 Ti: b 44,925, b2 70,199, sb 129,593; 4070: 29,503, 29,022, 30,449), so **no token gain is shown**, and no gain in right
  answers was expected. Not adopted; it stays off.
- **The question line on rows B already gets right:** without it (a, a2) 18 / 18 twice, with it (b, b2) 18 / 18 twice; no question
  line event in a or a2. It gains and loses nothing in right answers on these rows (tokens: a 203k, a2 212k, two runs against two).
- **The single-number line:** on the 5060 rows' three hard questions (`div_big-1395`, `-2783`, `-9991`) the stored arms with B's flags
  under the single-number line were right on 9 of 18 answers (qw, st, round 10 short run), under the neutral line b and b2 17 of 18.
  A comparison across runs, not pairs; it agrees with P1's known cause ([failures](../../docs/failures.md)). The form hedge is not
  gone: `div_big-9991` still ends in a cut decimal or two boxes after a forced ending (sb #0, #1).

หมายเหตุ: the b arm on the 5060 Ti died 2 hours after llama-server answered one request 500 (`does not match the expected
Content-only format`, a reply ending inside a UTF-8 character); tir4b now sends such a request again (commit dcdf195), and b was
finished with `--resume` (its 11 missing answers drew new text).

---

# `--search-bound` บน PC layer ด้วยคำสั่งกลาง (2026-11-20)

4B NVFP4 W4A8 · llama.cpp · PC layer, ข้อ DeepMind 13 ข้อเดิม (development rows) 3 seed, arm b (B รอบ 10), b2 (b ซ้ำ ใช้ดู noise),
sb (b + `--search-bound`) คะแนนตามกฎ (API reader ยังตอบ 403)

- ครึ่ง 5060: b 20/21, b2 21/21, sb 19/21 ครึ่ง 4070: 18/18, 18/18, 17/18
- search-bound ทำงานจริง 6 ครั้ง ทุกครั้งอยู่ในคำตอบที่ถูก ค่าที่ใส่ถูก 6 ผิด 0 (ตรวจซ้ำด้วย sympy) คำตอบผิดทั้ง 3 ของ sb ไม่มีการแตะของ search-bound
  เลย (`div_big-9991` สองคำตอบตอบเป็นทศนิยมที่ตัดหรือสองกล่องหลังถูกบังคับให้ตอบ, อีกคำตอบคิดพีชคณิตผิดเอง) b กับ b2 เองก็ต่างกัน 1 คู่
  เพราะ model เขียนไม่เหมือนเดิมแม้ seed เดิม
- ไม่มีคำสั่ง single number แล้วก็ยังหารเกินรากที่สอง (`div_big-1395` 6 จาก 6) sb ตัดส่วนนั้นได้ แต่ token รวมของ sb ห่างจาก b พอๆ กับที่ b2
  ห่างจาก b เอง และคำตอบสุดท้ายของ sb ยาวขึ้น (5060: 129,593 เทียบ b 44,925, b2 70,199) จึงยังไม่เห็นว่าประหยัด token จริง ไม่นำไปใช้
- ถอด question line ออกในข้อที่ B ถูกอยู่แล้ว ก็ยัง 18/18 ทั้งสองรอบ
- คำสั่ง single number: สามข้อที่ยาก (`1395`, `2783`, `9991`) ใน arm ที่ใช้ flag ของ B ที่เก็บไว้ ถูก 9 จาก 18 คำตอบ พอใช้คำสั่งกลาง b กับ b2 ถูก
  17 จาก 18 (เทียบข้ามรอบ ไม่ใช่คู่) แต่ `9991` ยังลังเลเรื่องรูปคำตอบอยู่

หมายเหตุ: arm b บน 5060 ตายเพราะ llama-server ตอบ 500 เมื่อคำตอบจบกลางตัวอักษร UTF-8 แก้ให้ tir4b ส่งใหม่แล้ว (dcdf195) และรัน b ต่อด้วย `--resume`
