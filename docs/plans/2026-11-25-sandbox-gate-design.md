# The Sandbox gate: when to open, read from the token stream

Master plan G8 (frame: G4). Code: [`tools/igc/sandbox_gate.py`](../../tools/igc/sandbox_gate.py),
[`tools/igc/enumeration_read.py`](../../tools/igc/enumeration_read.py), the replay
[`scripts/pc/sandbox_gate_replay.py`](../../scripts/pc/sandbox_gate_replay.py), tests
[`tools/test_sandbox_gate.py`](../../tools/test_sandbox_gate.py). Records:
[`results/token-channel/sandbox-gate-replay.txt`](../../results/token-channel/sandbox-gate-replay.txt).

**ภาษาไทย:** ฉบับภาษาไทยเต็มอยู่ท้ายหน้า ([การออกแบบ ภาษาไทย](#sandbox-gate-ภาษาไทย)).

**The answer to the developer's question** ("from watching the token stream, can we know at each point whether the model should
open the Sandbox yet?"): yes for three of the four things the Sandbox can do, and only as a prediction for the fourth. At each line
end the stream tells software, from the mathematics and the structure of the text, (1) whether the question already has a value
before the first token (a fixed computation or a finite enumeration), (2) whether the model has just started a hand algorithm whose
every later number, and the count of steps left, software knows from the inputs (the onset is two or three steps by the algorithm's
own definition), and (3) whether the line just written is a claim a reader can judge true, false or unknown. Whether "a block the
model writes would pay here" is a comparison, computable at the onset of an algorithm: the hand tokens the mathematics predicts (steps
left times the tokens per step the model itself spent on the steps it wrote) against the tokens of the smallest block that computes
the same thing. The gate is built count only behind `--sandbox-gate` and replayed on 144 stored answers; whether a block or a steered
step then pays is what only a live fork test shows.

## What "opening" means on the mathematics side

On the mathematics side the Sandbox is software that writes its own program (G4), in three forms, none of which runs model code or
inserts text: (a) the **verifier** of a claim the model wrote (G1), (b) the **executor** of a hand algorithm the model is carrying out
(G5, `tools/igc/algorithm_track.py`), (c) the **enumerator** of a finite question (G6). Opening means: at this token, software should
start or use one of these. A fourth output exists only for the profile option: **a block the model writes would pay here** (the
placement of a forced block, or of the model's own; recorded, never acted on in the General Style arm, where a block forced open with
a sentence is a hint: the developer, 2026-11-25).

## The outputs

| Output | Where | What software has there | Use in the General Style arm |
|---|---|---|---|
| `enumerated` | the first token | the question's value: a fixed computation (`question_read.read_exact`) or a finite enumeration (`enumeration_read.read`) | the fixed computation is steered by its own mechanism (2026-11-12); the enumeration is used only to check the model's value (the developer, 2026-11-25) |
| `execute` | the line end where a hand algorithm is recognised | every later number of the algorithm, and the steps left | the executor (G5) steers the numbers at their places (`--algorithm-track`, a fork test first) |
| `verify` | the line end of an asserted claim | a verdict true / false / unknown | a false verdict is a candidate for D2's step back, once D2 passes its gates |
| `block would pay` | an `execute` point | predicted hand tokens > tokens of the smallest block | none: recorded for the profile option only |

Nothing is output where none holds. The gate never acts: it is a `stream_detect.Detector` with `acts=False`, its findings never reach
the arbiter, and a run with the flag changes no token (the tests feed the same tokens with and without it and compare the other
detectors' findings).

## The signals, each judged

1. **Onset of a known hand algorithm: kept.** The tracker recognises an algorithm from its own definition: Euclid from two division
   steps where the second divides the first divisor by the first remainder (or one `\gcd(a, b) = \gcd(b, r)` line), long division from
   two steps with one divisor where the second partial dividend is ten times the first remainder plus one digit, trial division from
   three increasing divisors of one N, all prime and none past N's smallest prime factor (a search by increasing primes stops at
   its first factor; other divisors of one N are a fraction reduced, a product taken apart or a common factor tested against another
   number, and the gate declines them). A long division read as `only zeros come down` is declined when a number written in the text
   continues X1's digits with a 0 (the zero may be that number's next digit, so the workload has two readings). Two changes in the gate: an algorithm recognised at its last step opens nothing (nothing is
   ahead), and the same computation recognised again (the model restarts it) is a restart of the first point, not a new one.
   Further G5 algorithms whose onset two steps fix: repeated squaring for a modular power (`x_{k+1} ≡ x_k^2 (mod m)` twice with one m);
   base conversion by repeated division (`N_{k+1} = q_k` with one base b); Horner's evaluation and synthetic division
   (`b_k = a_k + x b_{k-1}` with one x); the extended Euclid (a remainder written as `r = a - q b` after a recognised Euclid chain);
   a continued fraction (its partial quotients are Euclid's quotients); a recurrence the model defined, once two terms follow the
   definition. Not from two steps: the sieve and the list of divisors (the rule shows only over a list), the Chinese remainder steps
   (need the system), row reduction (needs the matrix and the pivot), a finite sum written term by term (two partial sums do not fix
   the term rule unless the term formula was written).
2. **The workload ahead, known before the model does it: kept, with the cost argument as its form.** Once the inputs are written the
   steps left follow from the mathematics: Euclid on (a, b) has exactly the length of its remainder sequence; long division of D by d
   has the steps to the integer quotient's last digit (the digits of D not yet brought down); when only zeros come down (the decimals
   of x/d), the expansion ends where it terminates or where its repetend closes, preperiod plus period of x/d (`numbers.decimal_preperiod`,
   `numbers.decimal_period`); the decimals after an integer quotient are not counted, since the value may be written as a fraction
   (the model's choice, not the algorithm's); trial division of N by primes has pi(min(p, isqrt N)) steps, p the smallest prime factor
   (the search stops at the first factor, or proves N prime at its square root), counted exactly by `numbers.prime_pi` up to 10^7;
   an enumeration has the size of its range. The hand cost is predicted as H = (steps left) x (tokens per step), where the tokens per
   step are the model's own on the steps it already wrote in this answer (from the first step's line start to the onset line end,
   divided by the steps written): measured live, per answer, no constant fitted to a set. The block's cost is
   C = 11 (the forced open, `kOpenBlock`) + the tokens of the program software would write for the computation (`math.gcd(a, b)`,
   `Fraction(D, d)`, the smallest factor by a loop) + the closing fence + the output block of its printed value. `block would pay`
   is H > C. C is the smallest block; the 4B wrote 40 of 82 forced blocks too long ([sandbox](../sandbox.md), footnote `forced-4b`),
   so H > C is necessary for a block to pay, not sufficient. Tokens per step on the stored answers are reported below as description,
   never as a cut.
3. **A claim just written: kept, narrowed.** Read at a line end: a closed equation of D8's forms stated as a decomposition of N, N
   first (`N = a x b + r`, `N = p^e ...`); a closed relation (order, `\ne`, congruence, divisibility, membership; judged once the next
   line is known, which a rejection may open); an algebraic identity, value or solution claim (`symbolic_check`); a candidate final
   value (`\boxed{}` or `the answer is`) set against the question's value from signal 6. Dropped from verify: an evaluation
   `a x b = N` or `N / d = q` (an expression to its value: the `=` reader computes it and steers it before it is written, so it is
   not the verifier's), every line a reader does not read as asserted (a `?`, a hypothesis word, a rejection, a quotation, `or` or
   `in that case` before the value, `or` between two values), and every line that is a step of a recognised algorithm (the
   executor's; see the conflict rule). A decimal written alone stands for any value it may be the rounded or cut form of, so it is
   false only when the value lies outside both.
4. **The model's own words of intent: kept as an annotation only.** `let me verify`, `check:` and the like mark where the model itself
   starts a check; a point within two lines after them carries `after_intent`. They open nothing: a word is not mathematics, and a
   word with no claim after it has nothing to verify. MIP never inserts such words (a hint).
5. **The loop detectors: kept as an annotation only.** A loop is handled by its own kind (`AGENTS.md`); the gate records, at each loop
   finding, what was open (a recognised algorithm or nothing). A loop over an open algorithm is the case the executor's point came
   before; the gate does not close loops.
6. **The question at token 0: kept.** A fixed computation (`question_read.read_exact`) or, for G6, a finite enumeration read by the
   minimal reader `enumeration_read.read`: the number or sum of the positive divisors of N; the number or sum of the primes in a stated
   range; the gcd or lcm of stated positive integers; a count over a stated integer range with one condition of divisibility. Every
   reading of a range word is computed (`up to`, `between`, `whole numbers`, `natural numbers`) and the question is read only when all
   give one value; each value is computed by enumeration within a work budget and by the backend's operation or closed form, and the
   two must agree. Anything else in the question refuses it. Check only (the developer, 2026-11-25).
7. **The model's own inclination to open a block (the fence's probability): not measurable on stored records; a record-only field for
   a run.** The shim sends `dist` (the top 8) only at a trigger, so no stored answer has the probability of a fence at a line end. A run
   would need the shim to send, at every token after a line end, the probability of each fence token id (```` ``` ````,
   ```` ```python ````) from the full softmax, not only the top k, and the service to record it beside the gate's points. Record only:
   raising that probability would be steering the reasoning, which the General Style forbids.

## The conflict rule, on paper (`stream_detect.Arbiter`)

Every gate output is read-only, so the arbiter would decline it (`read-only`, rule 1); the order below is what holds when a mechanism
that acts takes an output over (the executor's steered numbers, D2's step back):

1. `enumerated` comes before every other output (it is at the first token).
2. On one line, `execute` wins over `verify`: a step of a recognised algorithm is the executor's, and its check is the tracker's (the
   gate records the line as the executor's and emits no verify point there).
3. A value being steered (a hard plan) or a queued plan: a step back from a false verify is declined, never deferred (rule 4b); an
   executor's next number waits for the plan's end (rule 4).
4. A loop finding at the same step: the anti-loop's action stands (rules 2 and 3, ORDER); the gate's point stays a record.
5. `block would pay` rides on an `execute` point and never acts in the General Style arm.

## What the gate needs from an engine

| Signal | Token ids | Text (decode) | Line ends | The question | Tokenizer encode | Probabilities |
|---|---|---|---|---|---|---|
| 1 onset, 2 workload | yes | yes | yes | no | for the block's cost | no |
| 3 claim | yes | yes | yes | yes (its value) | no | no |
| 4 intent, 5 loops | yes | yes | yes | no | no | no |
| 6 question | no | no | no | yes, at token 0 | no | no |
| 7 fence | yes | no | yes | no | no | the fence ids' probabilities at each line start |

## Measured on stored answers

Replay of the gate (`python scripts/pc/sandbox_gate_replay.py --tok <Qwen3.5-4B tokenizer folder>`) on the 144 stored answers of
`results/token-channel` dev1, dev2, miss1 (arms a and b), **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer**; 25 distinct questions; 115
answers finished right, 29 wrong; 2,418,753 tokens in all. Development rows: they find faults and describe; they set no rule. The
block's cost uses the stand-in tokenizer's greedy encode (`tools/igc/stand_in_tokenizer.py`), not the model's BPE.

| Output | Points | Answers | Questions | What the replay shows |
|---|--:|--:|--:|---|
| `enumerated` | 100 | 100 | 16 | all are fixed computations (`read_exact`); the G6 reader reads none of the 25 questions (none is one of its forms). Software's value equals the gold in the records on 80; the other 20 are surd spellings the script's comparison cannot parse (read by hand: all 20 equal). The model's final value equals software's on 61, differs on 13 (all 13 are answers that finished wrong), and is not comparable on 26 |
| `execute` | 111 | 38 | 9 | long division 82 points (28 answers, 7 questions), trial division 29 (22 answers, 8 questions). After the point the model spent on that algorithm 136,182 tokens and 2,081 steps (long division; median 95.5 tokens, 3 steps) and 180,771 tokens and 4,066 steps (trial division; median 2,975 tokens, 21 steps): 316,953 tokens, 13.1 % of all tokens, is what an executor could shorten. Tokens per step at the onset (descriptive): median 23.3 (long division), 28.7 (trial division). Also counted: 29 restarts of a computation already open, 8 long divisions recognised at their last step (no point) |
| `verify` | 3,411 | 117 | 25 | true 3,369, false 17, unknown 25 (24 candidate final values in a form the check does not compare: cut decimals with `...`, surds; 1 order relation). The 17 false (17 distinct lines): closed equations 12 (division 8, factor pair 3, factorization 1), closed relations 3 (congruence 2, `\ne` 1), symbolic identities 2; on answers that finished right 11, wrong 6. Declined, not points: 4,296 evaluations (`a x b = N`, the `=` reader's), 459 relations not asserted, 765 symbolic relations with no verdict (an equation, a binding), 346 candidate lines that state no single asserted value, 10,245 asked lines |
| `block would pay` | 85 | 37 | 8 | long division 57, trial division 28; 12 before token 512 and 73 after it, median 1,890 tokens after; `--force-after 512` opens a block in 136 of the 144 answers, the gate's condition holds in 37 |

Annotations: 360 verify points and 8 execute points come within two lines after the model's own words of intent; of 148 loop findings
64 came while an algorithm was open (trial division 98 and long division 43 openings across them), 84 with nothing open.

**Misreads, read one by one** (a point on text that is not what it claims). Final pass: every execute point (111) and every false
verify point (17) read in context, every unknown candidate value (24) read, and a sample of 45 true verify points across the sources;
the other 3,300 or so true points were not read.
- execute, 2: `miss1/a dm_div_big-9991#1` token 10,582 (`183 / 114`, then `690 / 114`): the last step of a long division of 62838630
  by 114 read as the decimals of 183/114 (the dividend not named near it; its last digit is the 0 brought down); token 2,096 (`41 / 19`,
  then `30 / 19`): the zero read as a decimal zero, the dividend not named; the text does not settle it, counted a misread.
- verify, 1: `dev1/b dm_div_big-9977#0` token 822, `So $989 = 19 \times 52$. Wait, ... So $989$ is not divisible by 19.`: the claim is
  retracted on its own line; closed_equation reads it as asserted.
- Found and fixed during the replay, each from the case's statement (not counted above): the dividend named as `N / d.` with a full stop
  was missed by the tracker (`algorithm_track._DIVIDEND`, now `(?!\d|\.\d)`), so long divisions were read as decimals; trial divisions
  past N's smallest prime factor (19, common factors tested against another number); long divisions read as decimals where a written
  number continues X1 with a 0 (27, now declined); candidate final values under `or`, `in that case`, or that are words (`not an
  integer`) or a symbol (`X^2`); symbolic relations with no verdict (765, an equation or a binding is no claim).
- The 16 false verify points other than the one above are real slips of the model (each checked again by hand: e.g. `1234 = 33*37 + 23`,
  remainder 13; `2160 = 2^5 \times 3^3 \times 5`, exponent 4; `604023 = 21 \times 86289`).

## What only a live fork test can show

A replay stops at the point. It cannot show whether the model reads a steered step and goes on with it, whether a step back at a
false claim is followed by the right continuation, whether a block opened at a `block would pay` point is short (the 4B wrote 40 of
82 forced blocks too long) and ends the hand computation, or whether the model's own fence probability rises at these points.

## The order of the fork tests (T11's bank)

1. `execute`, the executor: at each execute point, the stored prefix continued N times with the tracker steering each later number
   (`--algorithm-track`) and N times without, same seeds; measure the tokens to the algorithm's end and the final answers (S6, L5).
2. `verify` false, D2's step back, on the forms D8 defines, once D2's simulation passes.
3. `enumerated`, check only: on development rows whose question is a finite enumeration (none among the stored answers), the model's
   final value against software's; a false one is a D2 candidate.
4. `block would pay`, profile arm only: a block forced at the gate's point against the fixed `--force-after 512` and against none.
5. A record-only run with the fence probabilities (signal 7).

---

# Sandbox gate (ภาษาไทย)

แผนแม่บท G8 (กรอบ: G4) โค้ด: `tools/igc/sandbox_gate.py`, `tools/igc/enumeration_read.py`, replay
`scripts/pc/sandbox_gate_replay.py`, การทดสอบ `tools/test_sandbox_gate.py` บันทึก: `results/token-channel/sandbox-gate-replay.txt`

**คำตอบต่อคำถามของผู้พัฒนา** ("ดูจาก token stream แล้วรู้ได้ไหมว่า ณ แต่ละจุด model ควรเปิด Sandbox แล้วหรือยัง"): ได้ สำหรับสามในสี่
อย่างที่ Sandbox ทำได้ และได้เพียงในรูปการคาดการณ์สำหรับอย่างที่สี่ ที่ท้ายแต่ละบรรทัด stream บอก software จากคณิตศาสตร์และโครงสร้างของ
ข้อความได้ว่า (1) คำถามมีค่าอยู่แล้วก่อน token แรกหรือไม่ (การคำนวณที่แน่นอน หรือการไล่นับแบบจำกัด) (2) model เพิ่งเริ่มอัลกอริทึมมือที่
software รู้ทุกตัวเลขที่จะตามมาและจำนวนขั้นที่เหลือจากอินพุตหรือไม่ (จุดเริ่มคือสองหรือสามขั้นตามนิยามของอัลกอริทึมเอง) และ (3) บรรทัดที่เพิ่ง
เขียนเป็นข้ออ้างที่ reader ตัดสินได้ว่าจริง เท็จ หรือไม่รู้หรือไม่ ส่วน "block ที่ model เขียนจะคุ้มตรงนี้" เป็นการเปรียบเทียบที่คำนวณได้ที่จุดเริ่ม
ของอัลกอริทึม: token มือที่คณิตศาสตร์คาดไว้ (ขั้นที่เหลือ คูณ token ต่อขั้นที่ model เองใช้กับขั้นที่เขียนไปแล้ว) เทียบกับ token ของ block ที่เล็ก
ที่สุดที่คำนวณสิ่งเดียวกัน gate สร้างแบบนับอย่างเดียวหลัง flag `--sandbox-gate` และ replay บน 144 คำตอบที่เก็บไว้ ส่วนว่า block หรือขั้นที่
steer จะคุ้มจริงหรือไม่ มีแต่ fork test แบบ live ที่บอกได้

## "การเปิด" หมายถึงอะไรฝั่งคณิตศาสตร์

ฝั่งคณิตศาสตร์ Sandbox คือ software ที่เขียนโปรแกรมของตัวเอง (G4) สามรูปแบบ ไม่มีรูปแบบใดรัน code ของ model หรือแทรกข้อความ: (a) **ตัวตรวจ**
ข้ออ้างที่ model เขียน (G1) (b) **ตัวรัน** อัลกอริทึมมือที่ model กำลังทำ (G5, `tools/igc/algorithm_track.py`) (c) **ตัวไล่นับ** ของคำถามที่มี
ขอบเขตจำกัด (G6) การเปิดหมายถึง: ที่ token นี้ software ควรเริ่มหรือใช้อย่างใดอย่างหนึ่งในนี้ ผลลัพธ์ที่สี่มีไว้สำหรับตัวเลือกของ profile เท่านั้น:
**block ที่ model เขียนจะคุ้มตรงนี้** (ตำแหน่งของ block ที่บังคับ หรือของ model เอง บันทึกไว้ ไม่เคยลงมือใน arm General Style ซึ่ง block ที่บังคับ
เปิดด้วยประโยคเป็น hint: ผู้พัฒนา 2026-11-25)

## ผลลัพธ์

| ผลลัพธ์ | ที่ไหน | software มีอะไรตรงนั้น | การใช้ใน arm General Style |
|---|---|---|---|
| `enumerated` | token แรก | ค่าของคำถาม: การคำนวณที่แน่นอน (`question_read.read_exact`) หรือการไล่นับแบบจำกัด (`enumeration_read.read`) | การคำนวณที่แน่นอน steer ด้วยกลไกของมันเอง (2026-11-12) การไล่นับใช้ตรวจค่าของ model เท่านั้น (ผู้พัฒนา 2026-11-25) |
| `execute` | ท้ายบรรทัดที่จำอัลกอริทึมมือได้ | ทุกตัวเลขที่จะตามมาของอัลกอริทึม และจำนวนขั้นที่เหลือ | ตัวรัน (G5) steer ตัวเลขตรงที่ของมัน (`--algorithm-track`, fork test ก่อน) |
| `verify` | ท้ายบรรทัดของข้ออ้างที่ยืนยัน | คำตัดสิน จริง / เท็จ / ไม่รู้ | คำตัดสินเท็จเป็นผู้สมัครของการถอยตาม D2 เมื่อ D2 ผ่านเกณฑ์ |
| `block would pay` | ที่จุด `execute` | token มือที่คาด > token ของ block ที่เล็กที่สุด | ไม่มี: บันทึกไว้สำหรับตัวเลือกของ profile เท่านั้น |

ไม่มีผลลัพธ์ในที่ที่ไม่มีข้อใดเป็นจริง gate ไม่เคยลงมือ: มันเป็น `stream_detect.Detector` ที่ `acts=False` สิ่งที่มันพบไม่ถึง arbiter และการรัน
ที่เปิด flag ไม่เปลี่ยน token ใดเลย (การทดสอบป้อน token เดียวกันทั้งมีและไม่มี gate แล้วเทียบสิ่งที่ตัวตรวจอื่นพบ)

## สัญญาณ แต่ละตัวพร้อมคำตัดสิน

1. **จุดเริ่มของอัลกอริทึมมือที่รู้จัก: เก็บไว้** ตัวติดตามจำอัลกอริทึมจากนิยามของมันเอง: Euclid จากสองขั้นการหารที่ขั้นที่สองหารตัวหารแรกด้วย
   เศษแรก (หรือบรรทัด `\gcd(a, b) = \gcd(b, r)` หนึ่งบรรทัด) การหารยาวจากสองขั้นที่ตัวหารเดียวกันและตัวตั้งย่อยที่สองเท่ากับสิบเท่าของเศษแรกบวก
   หนึ่งหลัก การหารลองตัวหารจากตัวหารสามตัวที่เพิ่มขึ้นของ N ตัวเดียว ทุกตัวเป็นจำนวนเฉพาะ และไม่เกินตัวประกอบเฉพาะที่เล็กที่สุดของ N (การค้นด้วย
   จำนวนเฉพาะเรียงขึ้นหยุดที่ตัวประกอบแรก ตัวหารแบบอื่นของ N เดียวคือการย่อเศษส่วน การแยกผลคูณ หรือการทดสอบตัวประกอบร่วมกับอีกจำนวน)
   การหารยาวที่อ่านว่า "ดึงลงมาแต่ศูนย์" ถูกปฏิเสธเมื่อมีจำนวนที่เขียนในข้อความต่อหลักของ X1 ด้วย 0 (ศูนย์นั้นอาจเป็นหลักถัดไปของจำนวนนั้น ภาระงานจึงอ่านได้สองแบบ)
   การเปลี่ยนสองอย่างใน gate: อัลกอริทึมที่จำได้ที่ขั้นสุดท้ายไม่เปิดอะไร (ไม่มีอะไรเหลือ) และการคำนวณเดิมที่จำได้อีกครั้ง (model เริ่มใหม่) นับ
   เป็นการเริ่มใหม่ของจุดแรก ไม่ใช่จุดใหม่ อัลกอริทึมอื่นใน G5 ที่สองขั้นแรกกำหนดจุดเริ่มได้: การยกกำลังสองซ้ำสำหรับกำลังแบบมอดุลัส
   (`x_{k+1} ≡ x_k^2 (mod m)` สองครั้งด้วย m เดียว) การแปลงฐานด้วยการหารซ้ำ (`N_{k+1} = q_k` ด้วยฐาน b เดียว) Horner และการหารสังเคราะห์
   (`b_k = a_k + x b_{k-1}` ด้วย x เดียว) Euclid ขยาย (เศษที่เขียนเป็น `r = a - q b` หลังสาย Euclid ที่จำได้) เศษส่วนต่อเนื่อง (ผลหารย่อยคือผลหาร
   ของ Euclid) สูตรเวียนเกิดที่ model นิยาม เมื่อมีสองพจน์ตามหลังนิยาม ที่กำหนดจากสองขั้นไม่ได้: sieve และรายการตัวหาร (กฎปรากฏบนรายการเท่านั้น)
   ขั้นตอนเศษเหลือของจีน (ต้องมีระบบ) การดำเนินการแถว (ต้องมีเมทริกซ์และ pivot) ผลรวมจำกัดที่เขียนทีละพจน์ (ผลรวมย่อยสองตัวไม่กำหนดกฎของ
   พจน์ เว้นแต่เขียนสูตรพจน์ไว้)
2. **ภาระงานข้างหน้า ที่รู้ก่อน model ทำ: เก็บไว้ โดยมีข้อโต้แย้งเรื่องต้นทุนเป็นรูปของกฎ** เมื่อเขียนอินพุตแล้ว ขั้นที่เหลือตามมาจากคณิตศาสตร์:
   Euclid บน (a, b) มีความยาวเท่ากับลำดับเศษพอดี การหารยาวของ D ด้วย d มีขั้นถึงหลักสุดท้ายของผลหารจำนวนเต็ม (หลักของ D ที่ยังไม่ได้ดึงลงมา)
   เมื่อดึงลงมาแต่ศูนย์ (ทศนิยมของ x/d) การกระจายจบที่ทศนิยมสิ้นสุดหรือที่ช่วงซ้ำปิด คือ preperiod บวก period ของ x/d
   (`numbers.decimal_preperiod`, `numbers.decimal_period`) ทศนิยมหลังผลหารจำนวนเต็มไม่นับ เพราะค่าอาจเขียนเป็นเศษส่วน (เป็นทางเลือกของ model
   ไม่ใช่ของอัลกอริทึม) การหารลองด้วยจำนวนเฉพาะของ N มี pi(min(p, isqrt N)) ขั้น โดย p คือตัวประกอบเฉพาะที่เล็กที่สุด (การค้นหยุดที่ตัวประกอบแรก
   หรือพิสูจน์ว่า N เป็นจำนวนเฉพาะที่รากที่สอง) นับแน่นอนด้วย `numbers.prime_pi` ถึง 10^7 การไล่นับมีขนาดเท่าช่วงของมัน ต้นทุนมือคาดเป็น
   H = (ขั้นที่เหลือ) x (token ต่อขั้น) โดย token ต่อขั้นคือของ model เองบนขั้นที่เขียนไปแล้วในคำตอบนี้ (จากต้นบรรทัดของขั้นแรกถึงท้ายบรรทัดจุดเริ่ม
   หารด้วยจำนวนขั้นที่เขียน) วัดสด ต่อคำตอบ ไม่มีค่าคงที่ที่ fit กับชุดใด ต้นทุนของ block คือ
   C = 11 (การเปิดแบบบังคับ `kOpenBlock`) + token ของโปรแกรมที่ software จะเขียนสำหรับการคำนวณนั้น (`math.gcd(a, b)`, `Fraction(D, d)`,
   ตัวประกอบที่เล็กที่สุดด้วย loop) + รั้วปิด + block output ของค่าที่พิมพ์ `block would pay` คือ H > C โดย C คือ block ที่เล็กที่สุด 4B เขียน block
   ที่บังคับยาวเกิน 40 จาก 82 ([sandbox](../sandbox.md) เชิงอรรถ `forced-4b`) ดังนั้น H > C จำเป็นสำหรับ block ที่คุ้ม แต่ไม่เพียงพอ token ต่อขั้น
   บนคำตอบที่เก็บไว้รายงานไว้ข้างล่างเพื่อบรรยาย ไม่เคยใช้เป็นจุดตัด
3. **ข้ออ้างที่เพิ่งเขียน: เก็บไว้ แคบลง** อ่านที่ท้ายบรรทัด: สมการปิดในรูปของ D8 ที่กล่าวเป็นการแยก N โดย N มาก่อน (`N = a x b + r`,
   `N = p^e ...`) ความสัมพันธ์ปิด (อันดับ `\ne` congruence การหารลงตัว การเป็นสมาชิก ตัดสินเมื่อรู้บรรทัดถัดไป ซึ่งอาจเปิดด้วยการปฏิเสธ) ข้ออ้าง
   เอกลักษณ์ ค่า หรือคำตอบทางพีชคณิต (`symbolic_check`) ค่าสุดท้ายที่เป็นผู้สมัคร (`\boxed{}` หรือ `the answer is`) เทียบกับค่าของคำถามจากสัญญาณ 6
   ตัดออกจาก verify: การประเมิน `a x b = N` หรือ `N / d = q` (นิพจน์ไปหาค่า: reader `=` คำนวณและ steer ก่อนที่มันจะถูกเขียน จึงไม่ใช่ของตัวตรวจ)
   ทุกบรรทัดที่ reader ไม่อ่านเป็นการยืนยัน (`?` คำสมมติฐาน การปฏิเสธ คำพูดที่ยกมา `or` หรือ `in that case` ก่อนค่า `or` ระหว่างสองค่า) และทุกบรรทัด
   ที่เป็นขั้นของอัลกอริทึมที่จำได้ (เป็นของตัวรัน ดูกฎความขัดแย้ง) ทศนิยมที่เขียนเดี่ยว ๆ หมายถึงค่าใดก็ได้ที่มันอาจเป็นรูปปัดหรือรูปตัด จึงเท็จก็ต่อเมื่อ
   ค่าอยู่นอกทั้งสองช่วง
4. **คำแสดงเจตนาของ model เอง: เก็บไว้เป็นหมายเหตุเท่านั้น** `let me verify`, `check:` และคำทำนองนี้บอกว่า model เริ่มตรวจเองตรงไหน จุดที่อยู่
   ภายในสองบรรทัดหลังคำเหล่านี้มี `after_intent` คำเหล่านี้ไม่เปิดอะไร: คำไม่ใช่คณิตศาสตร์ และคำที่ไม่มีข้ออ้างตามมาไม่มีอะไรให้ตรวจ MIP ไม่เคยแทรก
   คำแบบนี้ (เป็น hint)
5. **ตัวตรวจ loop: เก็บไว้เป็นหมายเหตุเท่านั้น** loop ถูกจัดการตามชนิดของมัน (`AGENTS.md`) gate บันทึกว่าตอนที่พบ loop มีอะไรเปิดอยู่
   (อัลกอริทึมที่จำได้ หรือไม่มี) loop บนอัลกอริทึมที่เปิดอยู่คือกรณีที่จุดของตัวรันมาก่อนแล้ว gate ไม่ปิด loop
6. **คำถามที่ token 0: เก็บไว้** การคำนวณที่แน่นอน (`question_read.read_exact`) หรือสำหรับ G6 การไล่นับแบบจำกัดที่ตัวอ่านขั้นต่ำ
   `enumeration_read.read` อ่าน: จำนวนหรือผลรวมของตัวหารบวกของ N จำนวนหรือผลรวมของจำนวนเฉพาะในช่วงที่ระบุ gcd หรือ lcm ของจำนวนเต็มบวกที่
   ระบุ การนับในช่วงจำนวนเต็มที่ระบุพร้อมเงื่อนไขการหารลงตัวหนึ่งข้อ ทุกการอ่านของคำบอกช่วงถูกคำนวณ (`up to`, `between`, `whole numbers`,
   `natural numbers`) และอ่านคำถามก็ต่อเมื่อทุกการอ่านให้ค่าเดียวกัน แต่ละค่าคำนวณด้วยการไล่นับภายในงบงานและด้วยการดำเนินการของ backend หรือ
   รูปปิด และสองค่าต้องตรงกัน อะไรอื่นในคำถามทำให้ปฏิเสธ ใช้ตรวจเท่านั้น (ผู้พัฒนา 2026-11-25)
7. **ความโน้มเอียงของ model เองที่จะเปิด block (ความน่าจะเป็นของรั้ว): วัดบนบันทึกที่เก็บไว้ไม่ได้ เป็นช่องบันทึกอย่างเดียวสำหรับการรัน** shim ส่ง
   `dist` (8 อันดับแรก) เฉพาะที่ trigger ดังนั้นไม่มีคำตอบที่เก็บไว้ที่มีความน่าจะเป็นของรั้วที่ท้ายบรรทัด การรันต้องให้ shim ส่งความน่าจะเป็นของ id
   token รั้วแต่ละตัว (```` ``` ````, ```` ```python ````) จาก softmax เต็ม ไม่ใช่แค่ top k ที่ทุก token หลังท้ายบรรทัด และให้ service บันทึกไว้ข้าง
   จุดของ gate บันทึกอย่างเดียว: การเพิ่มความน่าจะเป็นนั้นคือการ steer การคิด ซึ่ง General Style ห้าม

## กฎความขัดแย้งบนกระดาษ (`stream_detect.Arbiter`)

ผลลัพธ์ของ gate ทุกตัวอ่านอย่างเดียว arbiter จึงปฏิเสธมัน (`read-only` กฎ 1) ลำดับข้างล่างคือสิ่งที่ใช้เมื่อกลไกที่ลงมือรับผลลัพธ์ไปทำ (ตัวเลขที่
ตัวรัน steer การถอยของ D2):

1. `enumerated` มาก่อนผลลัพธ์อื่นทั้งหมด (อยู่ที่ token แรก)
2. บนบรรทัดเดียว `execute` ชนะ `verify`: ขั้นของอัลกอริทึมที่จำได้เป็นของตัวรัน และการตรวจของมันเป็นของตัวติดตาม (gate บันทึกบรรทัดนั้นเป็น
   ของตัวรันและไม่ออกจุด verify)
3. ค่าที่กำลัง steer (hard plan) หรือ plan ที่รอคิว: การถอยจาก verify ที่เท็จถูกปฏิเสธ ไม่เลื่อน (กฎ 4b) ตัวเลขถัดไปของตัวรันรอจนจบ plan (กฎ 4)
4. พบ loop ที่ขั้นเดียวกัน: การกระทำของ anti-loop ยืน (กฎ 2 และ 3, ORDER) จุดของ gate เป็นบันทึก
5. `block would pay` ติดไปกับจุด `execute` และไม่เคยลงมือใน arm General Style

## สิ่งที่ gate ต้องการจาก engine

| สัญญาณ | id ของ token | ข้อความ (decode) | ท้ายบรรทัด | คำถาม | encode ของ tokenizer | ความน่าจะเป็น |
|---|---|---|---|---|---|---|
| 1 จุดเริ่ม, 2 ภาระงาน | ใช่ | ใช่ | ใช่ | ไม่ | สำหรับต้นทุนของ block | ไม่ |
| 3 ข้ออ้าง | ใช่ | ใช่ | ใช่ | ใช่ (ค่าของมัน) | ไม่ | ไม่ |
| 4 เจตนา, 5 loop | ใช่ | ใช่ | ใช่ | ไม่ | ไม่ | ไม่ |
| 6 คำถาม | ไม่ | ไม่ | ไม่ | ใช่ ที่ token 0 | ไม่ | ไม่ |
| 7 รั้ว | ใช่ | ไม่ | ใช่ | ไม่ | ไม่ | ความน่าจะเป็นของ id รั้วที่ต้นทุกบรรทัด |

## ที่วัดบนคำตอบที่เก็บไว้

replay ของ gate (`python scripts/pc/sandbox_gate_replay.py --tok <โฟลเดอร์ tokenizer ของ Qwen3.5-4B>`) บน 144 คำตอบที่เก็บไว้ของ
`results/token-channel` dev1, dev2, miss1 (arm a และ b) **4B NVFP4 W4A8 · llama.cpp+MIP · PC layer** 25 คำถามที่ต่างกัน คำตอบจบถูก 115
ผิด 29 รวม 2,418,753 token แถว development: ใช้หาจุดบกพร่องและบรรยาย ไม่กำหนดกฎ ต้นทุนของ block ใช้ encode แบบ greedy ของ tokenizer
ตัวแทน (`tools/igc/stand_in_tokenizer.py`) ไม่ใช่ BPE ของ model

| ผลลัพธ์ | จุด | คำตอบ | คำถาม | สิ่งที่ replay แสดง |
|---|--:|--:|--:|---|
| `enumerated` | 100 | 100 | 16 | ทั้งหมดเป็นการคำนวณที่แน่นอน (`read_exact`) ตัวอ่านของ G6 ไม่อ่านคำถามใดใน 25 ข้อ (ไม่มีข้อใดอยู่ในรูปของมัน) ค่าของ software เท่ากับ gold ในบันทึก 80 อีก 20 เป็นรูปรากที่ script เทียบไม่ได้ (อ่านด้วยมือ: เท่ากันทั้ง 20) ค่าสุดท้ายของ model เท่ากับของ software 61 ต่างกัน 13 (ทั้ง 13 เป็นคำตอบที่จบผิด) และเทียบไม่ได้ 26 |
| `execute` | 111 | 38 | 9 | การหารยาว 82 จุด (28 คำตอบ 7 คำถาม) การหารลอง 29 (22 คำตอบ 8 คำถาม) หลังจุดนั้น model ใช้กับอัลกอริทึมนั้น 136,182 token และ 2,081 ขั้น (การหารยาว มัธยฐาน 95.5 token 3 ขั้น) และ 180,771 token และ 4,066 ขั้น (การหารลอง มัธยฐาน 2,975 token 21 ขั้น): 316,953 token หรือ 13.1 % ของ token ทั้งหมด คือสิ่งที่ตัวรันอาจทำให้สั้นลง token ต่อขั้นที่จุดเริ่ม (เพื่อบรรยาย): มัธยฐาน 23.3 (การหารยาว) 28.7 (การหารลอง) นับไว้ด้วย: เริ่มการคำนวณที่เปิดอยู่แล้วใหม่ 29 ครั้ง การหารยาวที่จำได้ที่ขั้นสุดท้าย 8 (ไม่มีจุด) |
| `verify` | 3,411 | 117 | 25 | จริง 3,369 เท็จ 17 ไม่รู้ 25 (ค่าสุดท้ายที่เป็นผู้สมัคร 24 ในรูปที่การตรวจไม่เทียบ: ทศนิยมตัดที่มี `...` รูปราก และความสัมพันธ์อันดับ 1) เท็จ 17 (17 บรรทัดที่ต่างกัน): สมการปิด 12 (การหาร 8 คู่ตัวประกอบ 3 การแยกตัวประกอบ 1) ความสัมพันธ์ปิด 3 (congruence 2, `\ne` 1) เอกลักษณ์ทางสัญลักษณ์ 2 บนคำตอบที่จบถูก 11 ผิด 6 ที่ปฏิเสธ ไม่นับเป็นจุด: การประเมิน 4,296 (`a x b = N` ของ reader `=`) ความสัมพันธ์ที่ไม่ได้ยืนยัน 459 ความสัมพันธ์ทางสัญลักษณ์ที่ไม่มีคำตัดสิน 765 (สมการ การกำหนดค่า) บรรทัดผู้สมัครที่ไม่ได้ยืนยันค่าเดียว 346 บรรทัดคำถาม 10,245 |
| `block would pay` | 85 | 37 | 8 | การหารยาว 57 การหารลอง 28 ก่อน token 512 มี 12 หลังมี 73 มัธยฐานหลัง 1,890 token `--force-after 512` เปิด block ใน 136 จาก 144 คำตอบ เงื่อนไขของ gate เป็นจริงใน 37 |

หมายเหตุ: จุด verify 360 และจุด execute 8 อยู่ภายในสองบรรทัดหลังคำแสดงเจตนาของ model เอง จากการพบ loop 148 ครั้ง 64 ครั้งเกิดขณะมีอัลกอริทึม
เปิดอยู่ 84 ครั้งไม่มีอะไรเปิด

**การอ่านผิด อ่านทีละจุด** (จุดบนข้อความที่ไม่ใช่สิ่งที่มันอ้าง) รอบสุดท้าย: อ่านทุกจุด execute (111) และทุกจุด verify ที่เท็จ (17) ในบริบท
อ่านทุกค่าผู้สมัครที่ไม่รู้ (24) และสุ่มอ่านจุด verify ที่จริง 45 จุดทุกแหล่ง จุดจริงที่เหลือราว 3,300 ไม่ได้อ่าน
- execute 2: `miss1/a dm_div_big-9991#1` token 10,582 (`183 / 114` แล้ว `690 / 114`): ขั้นสุดท้ายของการหารยาว 62838630 ด้วย 114 ถูกอ่านเป็น
  ทศนิยมของ 183/114 (ตัวตั้งไม่ได้ระบุใกล้ ๆ หลักสุดท้ายของมันคือ 0 ที่ดึงลงมา) token 2,096 (`41 / 19` แล้ว `30 / 19`): ศูนย์ถูกอ่านเป็นศูนย์ของ
  ทศนิยม ตัวตั้งไม่ได้ระบุ ข้อความตัดสินไม่ได้ นับเป็นการอ่านผิด
- verify 1: `dev1/b dm_div_big-9977#0` token 822, `So $989 = 19 \times 52$. Wait, ... So $989$ is not divisible by 19.`: ข้ออ้างถูกถอนบนบรรทัดเดียวกัน
  closed_equation อ่านเป็นการยืนยัน
- ที่พบและแก้ระหว่าง replay แต่ละข้อจากข้อความของกรณี (ไม่นับข้างบน): ตัวตั้งที่ระบุเป็น `N / d.` มีจุดท้ายประโยค ตัวติดตามพลาด
  (`algorithm_track._DIVIDEND` ตอนนี้เป็น `(?!\d|\.\d)`) จึงอ่านการหารยาวเป็นทศนิยม การหารลองที่เลยตัวประกอบเฉพาะที่เล็กที่สุดของ N (19 การทดสอบ
  ตัวประกอบร่วมกับอีกจำนวน) การหารยาวที่อ่านเป็นทศนิยมขณะที่มีจำนวนที่เขียนไว้ต่อหลักของ X1 ด้วย 0 (27 ตอนนี้ปฏิเสธ) ค่าผู้สมัครใต้ `or`,
  `in that case` หรือที่เป็นคำ (`not an integer`) หรือสัญลักษณ์ (`X^2`) ความสัมพันธ์ทางสัญลักษณ์ที่ไม่มีคำตัดสิน (765 สมการหรือการกำหนดค่าไม่ใช่ข้ออ้าง)
- จุด verify ที่เท็จอีก 16 จุดเป็นการพลาดจริงของ model (ตรวจซ้ำด้วยมือทีละจุด เช่น `1234 = 33*37 + 23` เศษ 13; `2160 = 2^5 \times 3^3 \times 5`
  เลขชี้กำลัง 4; `604023 = 21 \times 86289`)

## สิ่งที่มีแต่ fork test แบบ live บอกได้

replay หยุดที่จุดนั้น มันบอกไม่ได้ว่า model อ่านขั้นที่ steer แล้วไปต่อกับมันหรือไม่ การถอยที่ข้ออ้างเท็จตามด้วยทางต่อที่ถูกหรือไม่ block ที่เปิดที่จุด
`block would pay` สั้นหรือไม่ (4B เขียน block ที่บังคับยาวเกิน 40 จาก 82) และจบการคำนวณมือหรือไม่ หรือความน่าจะเป็นของรั้วของ model เอง
สูงขึ้นที่จุดเหล่านี้หรือไม่

## ลำดับของ fork test (คลังของ T11)

1. `execute` ตัวรัน: ที่แต่ละจุด execute ต่อ prefix ที่เก็บไว้ N ครั้งโดยตัวติดตาม steer ทุกตัวเลขถัดไป (`--algorithm-track`) และ N ครั้งโดยไม่ steer
   seed เดียวกัน วัด token ถึงจุดจบของอัลกอริทึมและคำตอบสุดท้าย (S6, L5)
2. `verify` เท็จ การถอยของ D2 บนรูปที่ D8 กำหนด เมื่อ simulation ของ D2 ผ่าน
3. `enumerated` ใช้ตรวจเท่านั้น: บนแถว development ที่คำถามเป็นการไล่นับแบบจำกัด (ไม่มีในคำตอบที่เก็บไว้) ค่าสุดท้ายของ model เทียบกับของ
   software ค่าที่เท็จเป็นผู้สมัครของ D2
4. `block would pay` arm ของ profile เท่านั้น: block ที่บังคับที่จุดของ gate เทียบกับ `--force-after 512` ที่ตายตัว และเทียบกับไม่มี block
5. การรันบันทึกอย่างเดียวพร้อมความน่าจะเป็นของรั้ว (สัญญาณ 7)

