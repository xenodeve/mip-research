# The candidate check, and the three acts that stand on it (the developer's rulings of 2026-11-26)

Master plan G1, G8, D2 (and G7 for the run's value). Code: [`tools/igc/candidate_check.py`](../../tools/igc/candidate_check.py),
`tools/igc/stream_readers.py` (`CandidateReader`, the closed-equation reader's C form), `tools/igc/sandbox_gate.py` (`SandboxOpen`),
`tools/igc/mip_planner.py` (the one-step bias plans), `tools/igc/tir4b.py` (the flags and the driver's acts). Tests:
`tools/test_candidate_check.py`, `tools/test_candidate_wiring.py`. Reach (stated before the wiring): `scripts/pc/candidate_reach.py`,
[`results/token-channel/candidate-reach.txt`](../../results/token-channel/candidate-reach.txt).

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([ภาษาไทย](#ตัวตรวจคำตอบที่เสนอ-ภาษาไทย)).

## What the developer ruled (2026-11-26)

- **A. Detection opens the Sandbox.** Where the Sandbox gate (G8) reads from the token stream that a block the model writes would pay,
  MIP may open the block: by a bias on the tokens that open a code fence at a line start (the model still decides), or by forcing the
  fence alone, with no sentence. Software chooses the moment; the model writes the program; the run's value comes back through the
  channel (G7); the answer is "guided by software" when its value came from the run.
- **B. A verified candidate closes the thinking.** When an exact check says the value the model reached satisfies the question's
  conditions, MIP closes the thinking so the model answers with its own value. Class: the model's own, the touch counted.
- **C. A path proved wrong gets an intervention with its reason.** When a candidate or a line is proved false by an exact check, MIP
  steps back to before it and puts, in the thinking only, a line saying the path is wrong and why: a fact software computed and can
  check again (the condition that fails with both sides' values at the candidate, or the false line with its two values). Never a
  method, never the right value, never on "unknown", never where the notation has two readings. Three variants behind one flag,
  for a fork test: `silent`, `fact`, `reason`.

## The candidate check

`check(question, value) -> true / false / unknown`, exact, with the fact that shows it, built from the statement of the case:

| The question | The check | True when | False, with the fact |
|---|---|---|---|
| one fixed computation (`question_read.read_exact`) | equality with software's value under the question's reading | equal | `expr \neq v` |
| conditions in symbols on named unknowns (`If $2x+3=7$, what is $x$?`, `Solve ...`, `Find all solutions to ...`, `the roots of p(x)`) | substitution into every stated condition (equations, `<`, `>`, `\le`, `\ge`, `\ne`, chains), exact in symbolic_check's class | every condition holds | the first condition that fails, with both sides' values at the candidate (`At $x = 3$: $2x + 3 = 9$ and $7$, and $9 \neq 7$.`) |
| one expression to rewrite (`Simplify`, `Expand`, `Factor`) | candidate minus the expression identically zero | zero | not zero |

Unknown, and never acting: a word around the symbols that may change what is asked (`sum`, `how many`, `nearest`, a story; the
allowed words are the grammar of asking and of answer-format sentences, listed in the code); a symbol that is not one letter, a
function, a transcendental operation; a notation with two readings (`ambiguity.ambiguous`, the parsers' own refusals: `a/bc`,
`2 x 3`, `1,000`, a mixed number `30436 \frac{1042}{1159}`); a decimal that may be the value rounded or cut (a decimal written alone
stands for both, `sandbox_gate._same_value`'s reading); an integer that is the floor or the truncation of a division's value (the
same division read as an integer division: the stored answers' `So the answer is 0.` for -8/-9378403).

**The whole answer, certified, never solved** (`unique`, what B needs): a fixed computation or an identity when true; for conditions,
a condition of degree 1 in the one unknown, or a `find all` question whose distinct values given are as many as the degree of a
condition's squarefree numerator. A restricting word (`positive`, `integer`, `smallest`, `real`, ...) keeps true and false (a value
that fails a stated condition fails the restricted question too) and turns `unique` off.

**The reader of a stated candidate** (`stated(line, qr, before)`), strict: a `\boxed{}`, `the (final) answer is v`, or, for a
question with one named unknown, `x = v` on a line that is only the binding or opens with a conclusion word. Refused, counted by
reason: a `?`, a quotation (`"`, a backtick), an approximation, a hypothesis or rejection word before the value, `or`, and a line
that opens with `then` when one of the two lines before holds a hypothesis or a question (the stored answers: `Let's assume the
question meant 1.` / `Then the answer is $-4$.`).

## The acts, behind which flags

All off by default; each needs `--channel --stream-detect` (they are readers on the token stream in the channel's service, acting
through the driver as `--closed-equation` does: a cut still needs a request).

| Flag | Act | Class of the answer | Events (`records.json`) |
|---|---|---|---|
| `--verified-candidate-close` (B) | at the line end of the first candidate checked true and the whole answer: the text after the line is dropped and `</think>` written; once an answer | the model's own (the close carries no value); the act is counted | `stream action` (by `candidate_check`, info: value, route, line), `verified candidate close` |
| `--wrong-path silent` (C) | back to the false value's place (the last clean token boundary before it); the tokens that can begin any spelling of it are lowered by 10^4 nats for one step (a ban stated as the protocol's finite bias) | the model's own | `stream action` (info: `wrong_path`, fact), `steered value` (what `wrong path (silent)`, a bias alone) |
| `--wrong-path fact` (C) | back to the start of the line; the fact line steered | the model's own | as above, what `wrong path (fact)`; `applied` true / false (I6's mark) |
| `--wrong-path reason` (C) | the fact line and the one fixed sentence `So this value is not the answer, and this path is wrong; another path is to be tried.` (fixed before any data was read, `candidate_check.WRONG_PATH_SENTENCE`) | the model's own | what `wrong path (reason)` |
| `--sandbox-open bias` (A) | at a `block would pay` point (predicted hand tokens H over the smallest block's cost C): the fence-opening tokens get +ln(H / C) for the one step at the next line start; at most 3 opens an answer (`LOOP_HINTS`); needs `--execute` | guided by software when the final value is a value the run printed (G7) | `stream action` (by `sandbox_open`, info: H, C, bias), `steered value` (`fence bias`), `output` (`via: channel`), `steered value` (`block output`) |
| `--sandbox-open force` (A) | the fence alone (` ```python `) steered at that line start | as above | `fence open` |

With `--closed-equation`, `--wrong-path` also takes D8's acting lines (asserted, false, the slip changes what follows): in place of
D8's steered number, `silent` lowers the wrong number's first tokens, `fact` / `reason` step back to the line's start and steer
`$230104$ and $16 \times 28763 = 460208$, and $230104 \neq 460208$.` (never the number that makes the line true). A line whose sides
do not evaluate (`q rem r`) is declined, counted.

**How B differs from what exists.** `--candidate-close` (CandidateAnswerTracker) closes on a reflection starter (`Wait`, `Let me
double-check`) once the same final value was reached by independent methods: a heuristic about the model's methods, with no check of
the value against the question. `--verified-close` acts only at the answer close (a loop in the answer), when the question is one fixed
computation, and writes the box itself with the model's own spelling: class written by software. B closes the thinking at the first
line where a stated candidate is checked true against the question and certified the whole answer, in the thinking, and writes no
value: the model's own class. Reused: `--closing-line`'s close text, `question_read.read_exact`, the closed-equation reader's step back
and established numbers, the arbiter (a close is placed by its own position, as a step back: declined across a value being steered).

**What A cannot do today, and why it stops there.** The gate's precision is the bound: H > C is necessary for a block to pay, not
sufficient (the 4B wrote 40 of 82 forced blocks too long); the gate's execute points were misread 2 of 111 on the stored answers. The
shim applies a one-step `bias` and a DAG (both in the patch's `caps`), so no patch change is needed; the act lands only after the
request returns (no `back` in the shim: the text after the line end is generated and dropped). The fence's own probability at a line
start (signal 7) is not in any record, so whether `bias` moves the model at all is unknown until a run records it. A block runs only
with `--execute` on a throwaway VM, or in the box (`--box`) on this PC with the developer's approval: the PC integration gate does not
run A (as `--loop-block`); its tests use a fake kernel.

## Reach, stated before the wiring (development rows; a replay shows where an act lands, never a gain)

See `results/token-channel/candidate-reach.txt` for every number with its build label; the counts below are distinct questions.

- **The census (100 MATH-500 questions, levels 1-4):** the question reader reads 6 (1 fixed computation, 4 conditions, 1 identity).
  The gold passes on 5 (certified the whole answer 4); 0 golds called false. Of the census's 200 plausible wrong candidates, 9 false
  (7 facts confirmed by sympy, 2 not read by the converter), 190 unknown, 1 true without the certificate (`{3, 7}` for the roots
  3, 5, 7: a partial list satisfies the conditions; B never acts on it); 0 certified wrongly. **Against the census's V = 26:** 4 read
  (`1c084e43` identity, `5b1d584c` roots, `a4a92af3` linear, `bdd43ed0` inequality chain). The gap of 22 by kind: conditions stated in
  words or by a named object (a sequence, divisors, digits, consecutive integers, a sphere, a circle, a modular inverse) 11; a function
  or an operation outside the reader's class (f(x), log, an exponent or a root holding the unknown) 5; vectors and matrices 3; symbols
  that are not letters, or subscripts 2; the quantity asked is an expression of the unknown 1. None of the 7 "V after modelling" is read
  (the modelling step is the model's, M8).
- **Stored answers** (sources never pooled): candidates stated in the thinking and judged, with **0 wrong verdicts against the gold**
  (sympy) and every fact of a false verdict confirmed by sympy. The questions read are the fixed computations (DeepMind); none of the 9
  MATH or letter questions of token-channel is read.
- **B's reach on wrong answers** (a candidate checked true and whole in the thinking, then the answer went wrong): token-channel 5
  answers / 3 questions (`dm_div_big` 2783, 5070, 4138; all after a loop close), frozen10 3 / 2 (565, 9520), the first L4 look 1 / 1
  (535); stage3 forks 8 / 2. On right answers B would act on token-channel 21 / 9, frozen10 42 / 30: the act lands on most answers of a
  fixed computation, so the trade-off sample of right answers is as large as the misses.
- **C's reach:** on a stated candidate proved false, token-channel 1 answer / 1 question (`miss1/b dm_div_big-9991#0`, `The answer is
  -551216.315789...` for -551216.0526...); on D8's lines, token-channel 1 right + 1 wrong (1 question each), frozen10 1 right, stage3 4
  + 4 (one prefix). C reaches almost nothing on these rows: the false values the model writes are mostly under a hypothesis (refused,
  counted) or decimals that may be rounded.

## Fork-test plan (T11), not run

Built from development rows only; every act's value and fact checked again by sympy before the run (done in the reach replay).

1. **B.** Prefixes: each stored answer where B would act, cut after the verified line. All the wrong answers B reaches (token-channel
   5, frozen10 3, L4 1: 9 answers, 6 questions, all `dm_div_big`) and a stratified sample of right answers of the same families for the
   trade-off (12 answers over 9 questions, the first verified line early, middle and late in the thinking). Per prefix 4
   continuations with the close and 4 without (the thinking goes on), the same seeds; the smoke stack plus `--closing-line` in both arms.
   Compared: rule, exact scorer (T14's four) and API reader; the form of the final value (fraction, decimal, mixed number, hedge); the
   class of the answer; tokens to the end; whether a loop close still comes. 21 prefixes x 8 = 168 continuations; the closed arm's
   continuations are answers only (a few hundred tokens), the open arm's are the thinking's rest (the stored answers: 4k-40k tokens).
2. **C.** Prefixes: the false candidate of `miss1/b dm_div_big-9991#0` and D8's acting lines (`230104 = 16 \times 28763` in
   `miss1/a dm_mixed_longer-9951#1`, the right answers' `2160 = 2^5 \times 3^3 \times 5`), cut at the act's place. Four arms from each
   prefix: nothing, `silent`, `fact`, `reason` (and D8's steered number where D8 acts), 6 continuations each, the same seeds. Compared:
   whether the false value comes back within the next 20 lines, the final answer (three scorers), tokens to the end, the class. 3 to 4
   prefixes x 5 arms x 6 = 90 to 120 continuations; the answer says whether the act works on these cases, never a rate.
3. **A.** No fork test until a run records the fence's probability at line starts (signal 7) and blocks run on a VM: the stored
   answers hold no block of the model's own after a `block would pay` point to continue from. The first live look: the 37 answers
   where the gate's condition held (sandbox gate replay), both modes, on a throwaway VM, the run's output steered back.

## ตัวตรวจคำตอบที่เสนอ (ภาษาไทย)

แผนแม่บท G1, G8, D2 (และ G7 สำหรับค่าจากการรันโปรแกรม). โค้ด: `tools/igc/candidate_check.py`, `tools/igc/stream_readers.py`
(`CandidateReader` และรูปแบบ C ของตัวอ่านสมการปิด), `tools/igc/sandbox_gate.py` (`SandboxOpen`), `tools/igc/mip_planner.py`
(แผน bias ขั้นเดียว), `tools/igc/tir4b.py` (flag และการกระทำของ driver). เทสต์: `tools/test_candidate_check.py`,
`tools/test_candidate_wiring.py`. ขอบเขตการเข้าถึง (ระบุก่อนต่อสาย): `scripts/pc/candidate_reach.py`,
`results/token-channel/candidate-reach.txt`.

### สิ่งที่ผู้พัฒนาตัดสิน (2026-11-26)

- **A. การตรวจจับเปิด Sandbox** ที่ Sandbox gate (G8) อ่านจาก token stream ว่าบล็อกที่ model เขียนจะคุ้ม MIP เปิดบล็อกได้: ด้วย bias
  บน token ที่เปิด code fence ที่ต้นบรรทัด (model ยังตัดสินเอง) หรือบังคับ fence อย่างเดียวโดยไม่มีประโยค software เลือกจังหวะ
  model เขียนโปรแกรม ค่าจากการรันกลับมาทาง channel (G7) คำตอบเป็น "guided by software" เมื่อค่ามาจากการรัน
- **B. คำตอบที่ตรวจแล้วปิดช่วงคิด** เมื่อการตรวจแบบแม่นตรงบอกว่าค่าที่ model ได้ตรงตามเงื่อนไขของคำถาม MIP ปิดช่วงคิดให้ model ตอบด้วย
  ค่าของตัวเอง คลาส: ของ model เอง นับการแตะไว้
- **C. ทางที่พิสูจน์ว่าผิดได้รับการแทรกแซงพร้อมเหตุผล** เมื่อค่าที่เสนอหรือบรรทัดหนึ่งถูกพิสูจน์ว่าเท็จด้วยการตรวจแบบแม่นตรง MIP ถอยไปก่อน
  หน้านั้นและใส่บรรทัดในช่วงคิดเท่านั้นว่าทางนี้ผิดเพราะอะไร: ข้อเท็จจริงที่ software คำนวณและตรวจซ้ำได้ (เงื่อนไขที่ไม่เป็นจริงพร้อมค่าทั้งสอง
  ข้างที่ค่าที่เสนอ หรือบรรทัดเท็จพร้อมค่าทั้งสองข้าง) ไม่บอกวิธี ไม่บอกค่าที่ถูก ไม่ทำเมื่อ "unknown" ไม่ทำเมื่อสัญกรณ์อ่านได้สองแบบ
  สามแบบหลัง flag เดียวสำหรับ fork test: `silent`, `fact`, `reason`

### ตัวตรวจ

`check(question, value) -> true / false / unknown` แบบแม่นตรง พร้อมข้อเท็จจริงที่แสดง สร้างจากข้อความของกรณี:
คำถามที่เป็นการคำนวณตายตัวหนึ่งครั้ง ตรวจด้วยความเท่ากับค่าของ software (เท็จ: `expr \neq v`); คำถามที่ระบุเงื่อนไขเป็นสัญลักษณ์บนตัวไม่รู้ค่า
ที่ตั้งชื่อไว้ ตรวจด้วยการแทนค่าลงทุกเงื่อนไข (เท็จ: เงื่อนไขแรกที่ไม่จริงพร้อมค่าทั้งสองข้าง); คำถามให้จัดรูปนิพจน์ (Simplify, Expand,
Factor) ตรวจว่าผลต่างเป็นศูนย์โดยเอกลักษณ์ อย่างอื่นเป็น unknown และไม่ทำอะไร: คำที่อาจเปลี่ยนสิ่งที่ถาม, สัญลักษณ์ที่ไม่ใช่ตัวอักษรเดียว,
ฟังก์ชัน, สัญกรณ์สองความหมาย, ทศนิยมที่อาจเป็นค่าปัดหรือค่าตัด, จำนวนเต็มที่เป็น floor หรือ truncation ของผลหาร (การหารอ่านเป็นการหารจำนวนเต็ม)

**คำตอบครบ รับรองโดยไม่แก้สมการ** (`unique` ที่ B ต้องใช้): การคำนวณตายตัวหรือเอกลักษณ์เมื่อจริง; เงื่อนไขดีกรี 1 ในตัวไม่รู้ค่าเดียว
หรือคำถาม "หาทั้งหมด" ที่ค่าต่างกันที่ให้มีจำนวนเท่าดีกรีของตัวเศษ squarefree คำที่จำกัด (positive, integer, smallest, real ...)
ยังคง true/false แต่ปิด `unique`

**ตัวอ่านค่าที่เสนอ** เข้มงวด: `\boxed{}`, `the (final) answer is v` หรือ `x = v` บนบรรทัดที่เป็นการผูกค่าล้วนหรือเปิดด้วยคำสรุป
ปฏิเสธและนับตามเหตุ: `?`, การอ้างคำพูด (`"`, backtick), การประมาณ, คำสมมุติหรือคำปฏิเสธก่อนค่า, `or`, บรรทัดที่ขึ้นต้นด้วย `then`
เมื่อสองบรรทัดก่อนหน้ามีสมมุติฐานหรือคำถาม

### การกระทำและ flag

ทั้งหมดปิดเป็นค่าเริ่มต้น ต้องใช้ `--channel --stream-detect`:
`--verified-candidate-close` (B) ปิดช่วงคิดที่ท้ายบรรทัดของค่าที่ตรวจแล้วจริงและครบ ครั้งเดียวต่อคำตอบ คลาสของ model เอง;
`--wrong-path silent` (C) ถอยไปที่ค่าเท็จ ลด token ที่เริ่มค่านั้นลง 10^4 nats หนึ่งขั้น; `fact` ถอยไปต้นบรรทัดแล้ว steer บรรทัดข้อเท็จจริง;
`reason` ข้อเท็จจริงและประโยคคงที่หนึ่งประโยค (`candidate_check.WRONG_PATH_SENTENCE` กำหนดก่อนอ่านข้อมูลใดๆ);
`--sandbox-open bias` (A) ที่จุด `block would pay` token ที่เปิด fence ได้ +ln(H/C) หนึ่งขั้น ไม่เกิน 3 ครั้งต่อคำตอบ ต้องใช้ `--execute`;
`--sandbox-open force` steer fence อย่างเดียว ผลการรันกลับมาทาง channel คำตอบที่ค่ามาจากการรันเป็น guided by software
เมื่อใช้คู่กับ `--closed-equation` แล้ว `--wrong-path` รับบรรทัดที่ D8 จะทำแทนการ steer ตัวเลขที่ถูก: `silent` ลด token ของตัวเลขที่ผิด
`fact`/`reason` ถอยไปต้นบรรทัดแล้ว steer ค่าทั้งสองข้างของบรรทัด (ไม่ใช่ตัวเลขที่ทำให้บรรทัดจริง)

**B ต่างจากของเดิมอย่างไร:** `--candidate-close` ปิดเมื่อเจอคำเริ่มทบทวนหลังได้ค่าเดียวกันจากหลายวิธี (ฮิวริสติกเรื่องวิธี ไม่ตรวจค่ากับคำถาม);
`--verified-close` ทำที่ answer close เท่านั้นและเขียน box เอง (written by software); B ปิดช่วงคิดที่บรรทัดแรกที่ค่าที่เสนอตรวจแล้วจริงและครบ
ไม่เขียนค่าใดเลย (คลาสของ model เอง)

**สิ่งที่ A ทำไม่ได้วันนี้:** ความแม่นของ gate คือขอบเขต (H > C จำเป็นแต่ไม่พอ: 4B เขียน 40 ใน 82 บล็อกที่บังคับยาวเกิน); shim รองรับ bias
และ DAG แล้วจึงไม่ต้องแก้ patch แต่การกระทำเกิดหลัง request จบ (shim ไม่มี `back`); ความน่าจะเป็นของ fence ที่ต้นบรรทัด (สัญญาณ 7)
ไม่มีในบันทึกใด จึงยังไม่รู้ว่า bias ขยับ model ได้หรือไม่; บล็อกรันได้เฉพาะ `--execute` บน VM ทิ้งได้ หรือใน box (`--box`) บน PC เมื่อผู้พัฒนาอนุมัติ
integration gate บน PC จึงไม่รัน A (เหมือน `--loop-block`) เทสต์ใช้ kernel ปลอม

### ขอบเขตการเข้าถึง (แถวพัฒนา; replay บอกที่ที่การกระทำตก ไม่ใช่ผลได้)

- **Census (MATH-500 100 ข้อ ระดับ 1-4):** อ่านคำถามได้ 6 ข้อ gold ผ่าน 5 (รับรองครบ 4) gold ถูกเรียกว่าเท็จ 0; ค่าผิดของ census 200 ค่า:
  false 9 (ยืนยันด้วย sympy 7, แปลงไม่ได้ 2), unknown 190, true แบบไม่รับรองครบ 1 (รายการไม่ครบ B ไม่ทำ) รับรองผิด 0
  **เทียบ V = 26 ของ census:** อ่านได้ 4; ช่องว่าง 22 ตามชนิด: เงื่อนไขเป็นคำหรือวัตถุที่ตั้งชื่อ 11, ฟังก์ชันหรือการดำเนินการนอกขอบเขต 5,
  เวกเตอร์และเมทริกซ์ 3, สัญลักษณ์ที่ไม่ใช่ตัวอักษรหรือ subscript 2, สิ่งที่ถามเป็นนิพจน์ของตัวไม่รู้ค่า 1; "V หลังการสร้างแบบจำลอง" 7 ข้ออ่านไม่ได้เลย (M8)
- **คำตอบที่เก็บไว้:** คำตัดสินผิดเทียบ gold 0 ทุกแหล่ง ข้อเท็จจริงของคำตัดสินเท็จยืนยันด้วย sympy ทั้งหมด คำถามที่อ่านได้คือการคำนวณตายตัว
  (DeepMind) คำถาม MATH และตัวอักษร 9 ข้อของ token-channel อ่านไม่ได้
- **ขอบเขตของ B บนคำตอบผิด:** token-channel 5 คำตอบ / 3 คำถาม (dm_div_big 2783, 5070, 4138 ทั้งหมดหลัง loop close), frozen10 3 / 2,
  L4 ครั้งแรก 1 / 1; บนคำตอบถูก token-channel 21 / 9, frozen10 42 / 30
- **ขอบเขตของ C:** ค่าที่เสนอซึ่งพิสูจน์ว่าเท็จ token-channel 1 คำตอบ / 1 คำถาม; บรรทัดของ D8 token-channel ถูก 1 ผิด 1, frozen10 ถูก 1
  C เข้าถึงแทบไม่มีบนแถวเหล่านี้: ค่าเท็จที่ model เขียนส่วนใหญ่อยู่ใต้สมมุติฐาน (ปฏิเสธและนับ) หรือเป็นทศนิยมที่อาจเป็นค่าปัด

### แผน fork test (T11) ยังไม่รัน

1. **B:** prefix คือคำตอบที่ B จะทำ ตัดหลังบรรทัดที่ตรวจแล้ว: คำตอบผิดทั้งหมดที่ B เข้าถึง (9 คำตอบ 6 คำถาม dm_div_big ทั้งหมด)
   และตัวอย่างคำตอบถูกตระกูลเดียวกัน 12 คำตอบ 9 คำถาม; ต่อ prefix ต่อ 4 ครั้งแบบปิดและ 4 ครั้งแบบไม่ปิด seed เดียวกัน stack ของ smoke
   บวก `--closing-line` ทั้งสองแขน; เทียบ rule, exact scorer, API reader, รูปของค่าสุดท้าย, คลาส, token ถึงจบ, loop close; 21 x 8 = 168 ครั้ง
2. **C:** prefix คือค่าเท็จของ `miss1/b dm_div_big-9991#0` และบรรทัดของ D8 ตัดที่ตำแหน่งการกระทำ สี่แขน: ไม่ทำอะไร, `silent`, `fact`,
   `reason` (และตัวเลขที่ D8 steer ที่ D8 ทำ) แขนละ 6 ครั้ง; เทียบว่าค่าเท็จกลับมาใน 20 บรรทัดหรือไม่ คำตอบสุดท้าย token และคลาส; 90-120 ครั้ง
   บอกว่าการกระทำใช้ได้กับกรณีเหล่านี้หรือไม่ ไม่ใช่อัตรา
3. **A:** ยังไม่มี fork test จนกว่า run จะบันทึกความน่าจะเป็นของ fence ที่ต้นบรรทัด (สัญญาณ 7) และบล็อกรันบน VM
