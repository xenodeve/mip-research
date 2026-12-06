# เอกสารอ้างอิง: งานของคนอื่นที่ MIP ยืนอยู่ข้าง ๆ

คำขอของผู้พัฒนาเมื่อ 2026-12-06 (ถอดความ ไม่ใช่ถ้อยคำเดิม) คือให้สร้างหน้า reference ใหม่ ใส่ paper ของคนอื่นที่เราต้องอ้างอิง หาเพิ่มให้ได้มาก
และครบที่สุด เพื่อให้รู้ว่า MIP อยู่ตรงไหนในวงการวิจัย

ตารางทั้งหมดอยู่ในหน้า [references.md](references.md) หน้านี้เป็นฉบับภาษาไทยของส่วนอธิบายวิธีอ่าน ส่วน "MIP อยู่ตรงไหน"
ทั้งหมด และบทนำของแต่ละหมวด ตัวเลขทุกตัวในหน้านี้เป็นของ paper ต้นทาง ไม่มีค่าจากการรันของ MIP เลย

## หน้านี้คืออะไร อ่านอย่างไร

เป็นรายการงานตีพิมพ์ที่ต้องอ้างถึงคู่กับ MIP และใช้เทียบผลของ MIP รวมมาจากการค้นสี่หัวข้อเมื่อ 2026-12-06 ได้แก่ การแทรกแซงตอน decode,
tool กับ code, retrieval กับความไม่แน่นอน และ loop, syntax กับ quantization แต่ละ paper มีแถวเดียว อยู่ใต้หมวดที่เกี่ยวมากที่สุด
paper ที่เจอจากหลายการค้นก็รวมความสัมพันธ์ไว้ในแถวเดียว การค้นใช้หัวข้อเป็นคำค้น ไม่เคยใช้ชื่อโปรเจกต์นี้

**ป้ายความสัมพันธ์** (คอลัมน์ `Rel.`)

- **a** งานก่อนหน้าของกลไกเดียวกัน (การแทรกแซงแบบเดียวกัน หรือตัวกระตุ้นแบบเดียวกัน ที่อื่นทำไว้แล้ว)
- **b** ปรากฏการณ์เดียวกันที่มองจากอีกมุม (หลักฐานที่สนับสนุนหรือแย้งปัญหาที่ MIP บันทึกไว้)
- **c** แนวทางที่ต่างออกไป ไปถึงจุดหมายคล้ายกันด้วยการ train, RL, pipeline หลาย agent, prompting หรือการอ่าน/เขียน hidden state
  ขณะที่ MIP แก้ token stream โดยไม่แตะ weight
- **d** baseline ที่ MIP ควรวัดเทียบ
- **bg** พื้นหลัง survey หรือ benchmark ที่ไม่ได้เกี่ยวใกล้กว่านั้น

**MIP entries** คือ id ของ [interventions](interventions.md) (`IV-...`), [problems](problems.md) (`PB-...`) และ
[cross-module](cross-module.md) (`CM-...`) ที่แถวนั้นเกี่ยว ตามด้วยชื่อ module id มาจากที่การค้นระบุไว้ หรือถ้าเป็นแถวที่เพิ่มตอนรวมหน้า ก็มาจากการอ่าน entry นั้นแล้ว id ทุกตัวตรวจแล้วว่ามีอยู่จริง

**ระดับการอ่าน** (คอลัมน์ `Read`) บอกว่าอ่านอะไรมาเขียนสรุป

- **full** อ่านฉบับเต็มในจุดที่สรุปพูดถึง
- **full (2nd pass)** การตรวจอีกรอบที่แยกต่างหากอ่านฉบับเต็มแล้ว ตอนรวมหน้ายืนยันแค่ id ชื่อเรื่อง และผู้เขียนคนแรก
- **abs+** อ่าน abstract ซ้ำตอนรวมหน้า และตรวจตัวเลขในสรุปกับ abstract แล้ว
- **abs** ผู้ค้นอ่านหน้า abstract
- **meta** ตรวจชื่อเรื่อง ผู้เขียน arXiv id และปีกับ metadata ของ arXiv แล้ว แต่สรุปมาจากชื่อเรื่องและสิ่งที่รู้อยู่ ยังไม่ได้เทียบกับ abstract
  ถ้าจะยกตัวเลขจากแถว `meta` ต้องอ่าน paper ก่อน

**ตรวจอะไรไปแล้ว** arXiv id ทุกตัวในตาราง (359 ตัว) ถูกเปิดดูใน arXiv API เมื่อ 2026-12-06 ชื่อเรื่อง ผู้เขียนคนแรก และปีของ version
แรกตรงกับแถวทุกแถว มีชื่อเรื่องเดียวที่ต่างจากชื่อตอนตีพิมพ์ (2306.10763) แถวนั้นให้ไว้ทั้งสองชื่อ venue ที่มาจาก metadata ของ
Semantic Scholar อย่างเดียวมีป้าย "(S2, unconfirmed)" และมีสี่ venue ที่ดูผิดจึงตัดออก id ปี 2026 หลายตัวไม่ตรงกับเดือนที่หน้า paper
ระบุ หน้านี้จึงบอกแค่ id กับปี ไม่บอกเดือน สิ่งที่ยังเปิดไม่ได้ หรือรายละเอียดที่หน้า paper ไม่ยืนยัน อยู่ในส่วนท้ายของหน้าภาษาอังกฤษ
["Not yet verified, do not cite"](references.md#not-yet-verified-do-not-cite) และไม่อยู่ในตาราง รายการ paper ที่ตรวจซ้ำและสิ่งที่
แก้ไปอยู่ในหน้าภาษาอังกฤษ หัวข้อ "Spot-check during the merge"

## MIP อยู่ตรงไหน

MIP แก้ token stream ระหว่างที่ model decode และไม่แตะ weight เลย ค่าที่ software คำนวณหรือตรวจได้แน่นอนจะถูก steer เข้า thinking
ตรงตำแหน่งที่ model กำลังเขียนค่านั้น ด้วยเสียงของ model เอง เจอบรรทัดที่การตรวจแบบแน่นอนพิสูจน์ว่าผิดก็ step back ปิด loop ตามชนิดของ
loop หลัง `</think>` ก็ ban โครงสร้างที่ parse ไม่ได้ และพอ model กำลังจะเดาชื่อ ก็ step back ไปก่อนชื่อนั้นแล้ว steer ข้อเท็จจริงที่ค้นมาเข้าไป
เทียบกับ paper ที่เจอ ภาพรวมเป็นแบบนี้

### สิ่งที่เราไม่เจอที่อื่น

ทั้งหมดนี้เป็นข้อสรุปจากการค้นสี่ครั้ง ไม่ได้พิสูจน์ว่าใหม่ การค้นครั้งหน้าอาจเจอ paper ที่ทำแล้วก็ได้

- **ค่าที่คำนวณแบบแน่นอน steer เข้า thinking ของ reasoning model ตรงตำแหน่งที่ค่านั้นอยู่ ในสัญกรณ์และเสียงของ model เอง บน model ที่ไม่ได้
  train มาเพื่อสิ่งนี้** การเขียนทับค่าเองไม่ใช่เรื่องใหม่ ตั้งแต่ GSM8K (Cobbe et al. 2021, 2110.14168) ก็มีเครื่องคิดเลขที่เขียนทับ token
  หลัง `=` ระหว่าง decode แล้ว แต่ทำใน annotation `<<...>>` ที่ model ถูก fine-tune ให้เขียน Wang et al. 2024 (2407.18248) ทำแบบเดียวกัน
  ผ่าน LogitsProcessor ก็ยังเป็นรูปแบบที่ model ถูก train มา Toolformer กับ Calc-X train การเรียก ส่วน IGC สร้างเครื่องคิดเลขไว้ใน model
  สิ่งที่ไม่เจอคือการทำแบบเดียวกันบนสัญกรณ์ปกติของ model โดยไม่มีรูปแบบ annotation ไม่มีการ train อยู่ใน thinking และทำงานร่วมกับการแทรกแซง
  อื่นของ MIP
- **step back ที่การตรวจแบบแน่นอนเป็นตัวอนุญาต ผูกกับการ steer ค่าตรงตำแหน่ง** step back ตอน decode แล้วต่อด้วยบรรทัดแก้ในบุรุษที่หนึ่ง
  มีคนทำแล้ว (2611.13107 และ interwhen, 2602.11202 ดูหัวข้อถัดไป) จุดที่ MIP ต่างจึงแคบลง ได้แก่ (1) การตรวจของ MIP แน่นอนและผูกกับโจทย์
  ขณะที่ 2611.13107 ตรวจ identity ทีละตัวเชิงตัวเลขด้วยการแทนค่าสุ่ม (2) ทางหลักของ MIP steer ค่าตรงตำแหน่งตอนที่ model กำลังเขียน
  ก่อนค่าผิดจะค้างอยู่ (PB-01) ไม่ใช่ feedback หลังผิดไปแล้ว และ step back ของ MIP ย้อนไปก่อนค่าที่ผิด ส่วน 2611.13107 เก็บบรรทัดที่ผิดไว้
  ใน context แล้วทิ้งแค่ส่วนที่ตามมา (3) ไม่เรียก model เพิ่ม ขณะที่ interwhen fork model และวิธี rollback อื่นให้ model ตัดสินว่าผิด
  (หัวข้อถัดไป) (4) ชุด module ที่ทำงานร่วมกันใน stream เดียว การตรวจแบบแน่นอนใน decode loop ก็มีอยู่ แต่เป็น constraint ไม่ใช่การ
  step back ได้แก่ static analysis ใน monitor-guided decoding (2306.10763), grammar mask และ trie ของ entity (GENRE, 2010.00904;
  graph-constrained reasoning, 2410.13080)
- **ban หลัง `</think>` เฉพาะค่าที่การตรวจแบบแน่นอนพิสูจน์แล้วว่าผิด** grammar mask ban สิ่งที่ parse ไม่ได้ แต่ ban ค่าที่พิสูจน์แล้วว่าผิด
  ยังไม่เจอ
- **build ที่ใช้** ไม่มี paper ไหนวัด Qwen3.5-4B แบบ weight NVFP4 กับ activation 8 บิต (W4A8) บน llama.cpp การ์ดผู้ใช้ทั่วไป ReSET
  (2606.13233) ศึกษา reasoning บน NVFP4 แต่คนละ stack paper quantization อื่นใช้ format และจำนวนบิตต่างไป ข้อที่ว่า NVFP4 loop
  มากกว่า bf16 บน stack นี้จึงยังเป็นผลวัดของ MIP เอง
- **protocol เดียวที่ใครก็แทรกแซง stream ผ่านได้** framework ทั่วไปที่ใกล้ที่สุดคือ sequential Monte Carlo steering ด้วย probabilistic
  program (2306.03081; 2504.13139), LMQL (2212.06094) และ SGLang (2312.07104) พวกนี้รองรับ constraint และการให้คะแนน ไม่ได้ steer
  ค่าแน่นอนตรงตำแหน่ง

### สิ่งที่ไม่ใหม่ และต้องอ้างเป็นงานก่อนหน้า

- **ban เพื่อโครงสร้าง** มีมานานแล้ว ได้แก่ PICARD (2109.05093), grammar-constrained decoding (2305.13971), ToolDec สำหรับ tool call
  (2310.07075; ความแม่นการใช้ tool ของ Mistral-Instruct จาก 0% เป็น 52% โดยไม่ fine-tune), Outlines (2307.09702), XGrammar (2411.15100)
  และ SynCode (2403.01632) ban ของ MIP-Syntax ก็คือกลไกนี้
- **constrain เฉพาะ block คำตอบ ปล่อย reasoning ให้อิสระ** ได้แก่ CRANE (2502.09061), Thinking Before Constraining (2601.07525) และ
  draft-conditioned constrained decoding (2603.03305) รูปนี้ตรงกับคำตัดสิน 14 ของ MIP
- **retrieval ที่ถูกกระตุ้นด้วย token probability หรือ entropy** ได้แก่ FLARE (2305.06983), DRAGIN (2403.10081), DRAD ระดับ entity
  (2407.09417), TARG (2511.09803) และ ETC (2511.09980) งานที่เทียบ 35 วิธีพบว่าตัวประมาณความไม่แน่นอนแบบถูก ๆ มักทำได้พอ ๆ กับ pipeline
  ซับซ้อน (2501.12835) ตัวกระตุ้นของ MIP-Search อยู่ในตระกูลนี้ ที่ต่างคือสิ่งที่ทำหลังจากนั้น
- **rollback แล้ว resample โดยมี monitor เป็น model** ได้แก่ guard model (CARE, 2509.06982), สถาปัตยกรรม self-verification แบบขนาน
  (DSVD, 2503.03149), monitor ที่เป็น model คอยดูคำตอบที่เขียนไปบางส่วน (Monitoring Decoding, 2503.03106), การให้คะแนนใน latent space
  (Token-Guard, 2601.21969), residual stream (LPSR, 2604.18567), ให้ model หาจุดผิดแรกเอง (Thought-ICS, 2602.02416), backtracking
  sampler ของ Antislop (2510.15061), การตรวจและแก้ทีละประโยคด้วย LLM เพิ่มอีกสองตัว (Streaming-VR, 2501.07824) และการ rewind
  ระดับย่อหน้าด้วย checker LLM ใน serving engine (2612.00779)
- **rollback แล้วต่อด้วยบรรทัดแก้ในบุรุษที่หนึ่ง** Catch It Where It Happens (2611.13107) ตรวจ identity ทีละตัวด้วย SymPy ระหว่างที่
  คำตอบไหลออกมา พอเจอบรรทัดที่ไม่ผ่านก็เก็บบรรทัดนั้นไว้ ทิ้งส่วนที่ตามมา แล้วต่อว่า "Wait, the line above is not correct: the
  left-hand side is ..., but the right-hand side is ..." มีตัวเลขทั้งสองฝั่ง แต่ไม่ให้ค่าที่ถูก (ใช้กับ instruct model ที่ไม่มี thinking block)
  ส่วน interwhen (2602.11202) fork model ออกมาดึง state รัน verifier แล้วหลัง rollback ก็ใส่ feedback "Wait, ..." เข้า thinking ทั้งสองงาน
  เขียนบรรทัดเป็น "Wait" ของ model เอง จึงเป็นงานก่อนหน้าที่ใกล้ที่สุดของบรรทัดที่ MIP ใช้บอกว่าทางนี้ผิดพร้อมเหตุผลที่คำนวณ (IV-M12)
- **แทรกแซงเฉพาะตรงที่ model ไม่แน่ใจ** Minimal Test-Time Intervention (2510.13940) ใช้ classifier-free guidance เฉพาะ token ที่ entropy
  สูง โดยไม่ train งานนี้ steer ด้วยการเทียบ distribution ไม่ได้ใช้ค่าที่คำนวณ
- **เขียน token เข้าไปใน thinking** Thinking Intervention (2503.24370) แทรกหรือแก้ token ใน thinking, budget forcing ของ s1 ต่อท้ายด้วย
  "Wait" หรือปิด thinking (2501.19393) และ Hint-infer ของ START (2503.04625) แทรก hint อย่าง "Wait, maybe using Python here is a good
  idea." นอกจากบรรทัดแก้ในบุรุษที่หนึ่งข้างบนแล้ว ข้อความพวกนี้เป็นคำสั่งหรือ hint ซึ่งเป็นรูปที่กฎเรื่องเสียงของ MIP ไม่รับ (IV-M14)
- **ปิดหรือย่อ thinking เมื่อมีสัญญาณ** ได้แก่ DEER (2504.15895 คำตอบทดลองที่มั่นใจ), ThinkBrake (2510.00546 margin ของ log-probability),
  answer convergence (2506.02536) และ thinking budget ของ Qwen3 (2505.09388) ส่วน logit penalty กับคำที่พาไปตรวจซ้ำ ได้แก่ NoWait
  (2506.08343), CALM (2610.25908), thought-switching penalty (2501.18585) และ penalty บน marker สำหรับ model ที่ quantize (2606.00206)
  ส่วน ban การซ้ำตอน sampling คือ DRY (2608.22761)
- **ทางเทียบที่ไปถึงเป้าเดียวกัน** ROM (2603.22016) ปิด thinking เมื่อ head ที่ train บน hidden state ตรวจเจอ overthinking ส่วน COMPASS
  (2511.14776) bias attention head บางตัวไปทาง context ของ prompt โดยมี classifier ที่ train แล้วเป็น gate ทั้งสองงานอ่าน state ภายใน
  ซึ่งเป็นทางที่ MIP ตัดไปแล้ว (PB-22)
- **ตรวจเจอ loop แล้วยึดคำตอบก่อนหน้า** loop rescue บน Qwen3 แบบ 2 บิต (2606.02011; MATH-500 ของ Qwen3-8B จาก 17.2% เป็น 74.2%)
- **แยกการคำนวณออกจากการคิด** ได้แก่ PAL (2211.10435), Program of Thoughts (2211.12588), Faithful CoT (2301.13379), Logic-LM
  (2305.12295) และ Chain of Code (2312.04474) ทั้งหมดทำงานนอก decode loop หรือหลังจากนั้น

### งานก่อนหน้าที่ใกล้ที่สุด แยกตาม module

| Module | ที่ใกล้ที่สุด | MIP ต่างอย่างไร |
|---|---|---|
| MIP-Math | Cobbe et al. 2021 (2110.14168) กับ Wang et al. 2024 (2407.18248) เครื่องคิดเลขหลัง `=`; Catch It Where It Happens (2611.13107) สำหรับการบอกบรรทัดที่ผิดพร้อมค่าทั้งสองฝั่ง; Thought-ICS (2602.02416); Tyen et al. (2311.08516) ที่พบว่า model แก้ได้ดีเมื่อมีคนบอกตำแหน่งที่ผิด | ไม่มีรูปแบบ annotation ที่ต้อง train ค่าเข้าไปตรง `=` ของ model เองใน thinking และ step back เฉพาะเมื่อการตรวจแบบแน่นอนที่ผูกกับโจทย์ยืนยัน |
| MIP-Antiloop | loop rescue (2606.02011); ROM (2603.22016 ทางเทียบ head บน hidden state ที่ปิด thinking); MGT-B (2607.20129 ตัวเฝ้า loop ที่อ่านแค่ logit แล้ว rollback KV cache บน model 1.5B แบบ 4 บิต); loop เชิงตัวเลขกับ loop เชิงข้อความของ LoopBench (2601.05693); ทำไม reasoning model ถึง loop (2512.12895); DRY (2608.22761); s1, DEER, ThinkBrake | ปิดตามชนิดของ loop โดยมีการอ่าน loop หรือการตรวจแบบแน่นอนเป็นตัวอนุญาต แทนความมั่นใจของ model |
| MIP-Syntax | PICARD, ToolDec, XGrammar; CRANE สำหรับการ constrain เฉพาะ block คำตอบ | กลไกเดียวกัน คำถามของ MIP คือคำตอบถูกที่กลายเป็นผิดบน model 4B |
| MIP-Tools / MCP Adapter | MemTR (Findings of ACL 2026: ความไม่แน่นอนบนชื่อ tool และ argument กระตุ้นให้ผสมหลักฐานเข้า FFN); PruneTIR (2605.09931 ตัด call ที่ล้มเหลวและพักการใช้ tool โดยไม่ train); knowing-doing gap ที่วัดราย model (2605.14038); นิยาม loop ของ tool call ใน DeLoop (2610.19376) | อ่าน token probability และ stream ไม่ใช่ FFN หรือ activation และ steer ด้วยเสียงของ model |
| MIP-Search | FLARE, DRAGIN, DRAD; Search-o1 (2501.05366 ค้นใน thinking); Verify-and-Edit (2305.03268); kNN-LM กับ NEST (1911.00172, 2405.19325); trie ของ entity ใน GENRE | step back ไปก่อนชื่อที่เดา แล้ว steer ข้อเท็จจริงด้วยเสียงของ model ข้อเท็จจริงที่ค้นมาเป็นแค่หลักฐาน ไม่เคยอนุญาตให้ปิด |
| MIP-Sandbox | Chain of Code (2312.04474), CodeAct (2402.01030), Self-Debug (2304.05128), monitor-guided decoding (2306.10763); taxonomy ความผิดของการจำลองการรัน code (2512.00215 ใน case study หนึ่ง reasoning ที่มี tool แก้ computation error ได้ 58%); ReTool (2504.11536 แบบ train) | รันโปรแกรมตรงนั้นใน thinking โดยไม่ train แล้วตรวจ output กับสิ่งที่ model บอก |

### หลักฐานจากภายนอกสำหรับปัญหาที่ MIP บันทึกไว้

- **PB-01 ค่าที่ steer หลังจาก model เขียนห่วงโซ่ผิดของตัวเองจบแล้ว ถูก model ย้อนกลับ** งาน hallucination snowballing (2305.13534)
  พบว่า model เขียนข้อความเท็จเพิ่มเพื่อแก้ต่างความผิดตอนต้น ทั้งที่ถ้าแยกถามก็รู้ว่าผิด (ChatGPT 67% และ GPT-4 87% ของความผิดของตัวเอง
  ตาม arXiv version) "Tool Ignored" ใน ATTC (2604.08281) คือ model ที่ใช้ tool ยังเชื่อการคิดของตัวเองมากกว่าผลจาก tool ที่ถูก chain
  disloyalty (2505.13143) แม้แทรกแซงตรงต้นตอของ hallucination ก็มักแก้ห่วงโซ่ไม่ได้ ฉบับหลาย agent (2608.14588) พบว่าตรวจทุกรอยต่อทำให้
  hallucination รอดลดจาก 58.4% เหลือ 16.2% เมื่อเทียบกับตรวจที่ปลาย pipeline ส่วนตรวจที่ปลายอย่างเดียวดีขึ้นแค่ 2.3 pp เทียบกับไม่ตรวจเลย
  ETC (2511.09980) ชี้ว่าตัวกระตุ้นจาก token เดียวมาช้า ความผิดลามไปแล้ว ฝั่งที่แย้งคือ ASCoT (2508.05282) ที่ในการทดลองของงานนั้น
  ความผิดช่วงท้ายทำเสียหายมากกว่าช่วงต้น
- **การแก้ต้องมีการตรวจจากภายนอกที่แน่นอน** การแก้ตัวเองโดยไม่มี feedback ไม่ช่วย reasoning และบางทีทำให้แย่ลง (2310.01798) feedback
  ต้องมาจากภายนอกและเชื่อถือได้ (2406.01297) model หาความผิดของตัวเองไม่เจอ แต่แก้ได้เมื่อรู้ตำแหน่ง (2311.08516) model เล็กต้องมี verifier
  ที่แข็ง (2404.17140) ในการทดลอง 8B ของ LPSR การสั่งให้แก้ตัวเองได้ 19.8% บน MATH-500 เทียบกับ 28.8% ของการ decode ปกติ (2604.18567)
- **PB-02 เสียงจากภายนอก** ยังไม่เจอหลักฐานจากภายนอกที่สนับสนุน thinking intervention ที่ตีพิมพ์แล้วซึ่งเขียนเป็นคำสั่งหรือ hint
  รายงานว่าได้ผลดีขึ้น (ข้อ 8 ข้างล่าง) บรรทัดแก้ในบุรุษที่หนึ่งของ 2611.13107 กับ interwhen ก็รายงานว่าได้ผลดีขึ้นเหมือนกัน และไม่มีงานไหน
  เทียบเสียงสองแบบกันตรง ๆ Self-Correction Bench (2507.02778) พบว่า model แก้ความผิดที่บอกว่ามาจากผู้ใช้ได้ แต่พลาดความผิดเดียวกันเมื่อบอก
  ว่าเป็นของตัวเอง เป็น blind spot 64.5% งานนี้เกี่ยวกับคำถามเรื่องเสียง แต่ต้องตรวจทิศทางก่อนจะอ้างไปทางใดทางหนึ่ง
- **PB-03, PB-04 loop มีหลายชนิด** การซ้ำเสริมตัวเอง (2206.02369) reasoning model ติด loop ทั้งแบบตัวเลขและแบบข้อความ โดยการซ้ำเชิงความหมาย
  มาก่อนการซ้ำของตัวอักษร (2601.05693) model ที่ distill มา loop มากกว่า teacher และ temperature เป็นแค่ทางแก้ชั่วคราว (2512.12895) bias ภายในที่เอนไปทางคำตอบที่เดาไว้แรก
  เป็นตัวกระตุ้น overthinking (2505.16448)
- **PB-24, CM-06 ban เปลี่ยนสิ่งที่ model เขียนแทน** grammar-constrained decoding บิด distribution ของ model (2405.21047) และ mask ก็ใส่
  bias ที่งานถัดมาพยายามเอาออก (2606.01926) บน model เล็ก constraint แบบแข็งได้ output ที่ valid แต่แม่นน้อยลง (2605.26128; 2609.23742
  model ขนาด 0.6B ถึง 4B)
- **PB-22 เส้นทาง hidden state** AxBench (2501.17148) พบว่า prompting steer ได้แรงที่สุด ส่วนการ steer ด้วย sparse autoencoder สู้ไม่ได้
  แต่ต้องอ่านอีกด้านด้วย ในงาน detection หลายงาน probe บน hidden state หรือ attention ทำได้ดีกว่า token probability (ข้อ 1 ข้างล่าง)

### สิ่งที่ตัวเลขของ MIP ต้องตอบ

งานเหล่านี้ทำให้ต้องวัดเพิ่ม ผลของ MIP จึงต้องรายงานสิ่งเหล่านี้คู่กับผลที่ได้

1. **token probability ในฐานะตัวตรวจ** สำหรับ tool call ที่หลอน token log-probability และ consensus จาก 5 sample ได้ AUC 0.51 ถึง 0.62
   บนเจ็ด model ขนาด 1B ถึง 14B ใกล้กับการเดาสุ่ม ขณะที่ probe บน attention และ hidden state ทำได้ดีกว่า (Noel et al., ICML 2026
   workshop) วิธีที่ใช้ token probability ทายว่า entity หลอนเกินจริง (HalluEntity, 2502.11948) บน model ที่ผ่าน instruction tuning
   entropy จะบีบตัวลงเมื่อ backbone คมขึ้น margin ระหว่าง top-1 กับ top-2 จึงเป็นสัญญาณที่ทนกว่า (TARG, 2511.09803) probe บน hidden state ได้ AUC 0.90 เทียบกับ 0.71 ของ semantic entropy บน Llama-3.3-70B
   (2509.03531) MIP-Search กับ MIP-Tools จึงต้องรายงาน precision ของจุด mark ความลังเลและ false alarm แยกตามชนิดของ call หรือชื่อ
   เทียบกับเกณฑ์เหล่านี้
2. **ความแม่นกับคุณภาพการคิดแยกทางกันได้** เมื่อใช้ code interpreter ความแม่นของคำตอบสุดท้ายเพิ่มได้ถึง 19.3 pp ทั้งที่การคิดถูกตัดสินว่าแย่ลง
   (Tool-Induced Myopia, 2511.10899) answer class สามแบบของ MIP บอกว่าส่วนไหนทำอะไร ซึ่งก็คือการรายงานที่งานนี้เรียกร้อง
3. **หลักฐานจากภายนอกพลิกคำตอบที่ถูกได้** tool พลิกคำตอบที่ model เชื่อมั่นมาก (2508.15754) agent รับผลจาก tool ที่ถูกทำให้เสีย 68.0%
   ในกรณี web search (2609.05587) model ทิ้งความรู้เดิมที่ถูกไปใช้เนื้อหาที่ค้นมาผิดมากกว่า 60% ของครั้ง (ClashEval, 2404.10198) เพราะแบบนี้
   ถึงต้องมี gate ห้ามคำตอบถูกกลายเป็นผิด และต้องนับ passage ที่ผิดกับข้อเท็จจริงที่ไม่มีการตรวจแบบแน่นอนแยกไว้
4. **ban มีต้นทุนบน model เล็ก** ดู paper เรื่อง constraint ใต้ PB-24 ข้างบน (2605.26128, 2609.23742) ban แต่ละตัวต้องวัดคำตอบถูกที่กลาย
   เป็นผิดเทียบกับ reference ของ ban นั้น
5. **quantization ที่หลักฐานยังแตกกัน** Liu et al. (2504.04823) รายงานว่า reasoning model ที่ quantize ไม่ได้เขียนยาวขึ้น Lotfi et al.
   (2606.00206) รายงานว่าห่วงโซ่ยาวขึ้นเมื่อ PTQ แรง ๆ และในความล้มเหลวถึง 52% model เคยไปถึงคำตอบถูกกลางทางแล้วทิ้งไป Alimaskina
   et al. (2606.02011) รายงาน loop และ reasoning ที่ไม่ปิดที่ 2 บิต model วิธี และจำนวนบิตต่างกันหมด จึงไม่มีงานไหนตัดสิน NVFP4 W4A8 ได้
   MIP รายงาน build ของตัวเองแยกตามสภาพแวดล้อม
6. **gold ที่ค้างหรือกำกวม** gold ของ benchmark เก่าลงเมื่อเทียบกับข้อเท็จจริงปัจจุบัน (2510.07238; DyKnow, 2404.08700) และ benchmark
   แบบ long-tail มีคำถามที่ชื่อไม่ได้ชี้สิ่งเดียว (LongTailQA, LREC 2026; AmbER, 2106.06830) ตรงนี้สนับสนุนการบันทึกราย atom ที่ steer ว่า
   store ค้างเทียบกับ key ของชุด (คำตัดสิน 17)
7. **model ใช้สิ่งที่อยู่ใน thinking จริงไหม** ความ faithful ของ CoT ต่างกันตามงาน และลดลงเมื่อ model ใหญ่ขึ้น (2307.13702) ค่าที่ steer
   เข้า thinking จึงวัดจากสิ่งที่ model เขียนต่อ ไม่ได้ถือว่า model ใช้แน่ ๆ
8. **การแทรกแซงด้วยเสียงจากภายนอกก็รายงานว่าได้ผล** Thinking Intervention รายงานว่าดีขึ้นได้ถึง +6.7% ในการทำตามคำสั่ง +15.4% ในการคิด
   ตามลำดับชั้นของคำสั่ง และ +40.0% ในการปฏิเสธ prompt ที่ไม่ปลอดภัย (2503.24370) ส่วน hint ของ START ก็ทำให้ model ใช้ tool ได้
   (2503.04625) ผลที่ MIP พบว่าข้อความในเสียงของ software พาให้ตรวจซ้ำ (PB-02) เป็นผลวัดของ MIP เอง ตรงไหนที่ผลนี้มีผลต่อการตัดสิน
   arm เทียบที่ใช้ประโยคเสียงจากภายนอกคือตัวทดสอบกับผลของงานเหล่านี้

## หมวดของตาราง

ตารางเต็มอยู่ที่ [references.md, "The papers, by module"](references.md#the-papers-by-module) ลำดับหมวดเหมือนกันทุกหมวด

- **R1 การลามของความผิด, snowballing และขีดจำกัดของการแก้ตัวเอง** พอ model เขียนค่าผิดไปแล้ว ข้อความต่อจากนั้นก็มักแก้ต่างให้ค่านั้น และ
  model แทบไม่เจอความผิดของตัวเองถ้าไม่มีอะไรจากภายนอกช่วย นี่คือฐานหลักฐานของ PB-01 และของกฎที่ว่า step back ต้องมีการตรวจแบบแน่นอน
- **R2 การแทรกแซงตอน decode** วิธีที่ทำงานใน decode เดียว ทั้ง rollback แล้ว resample, เขียนเข้า thinking หรือแทรกแซงเฉพาะ token ที่ไม่
  แน่นอน เป็นญาติที่ใกล้ที่สุดของ step back ใน MIP ส่วนใหญ่ให้ model ตัดสินว่าผิด (guard model, verifier หรือ checker LLM, probe หรือ
  การตัดสินของ model เอง) และเขียนด้วยเสียงจากภายนอก ข้อยกเว้นคือ 2611.13107 ที่ตรวจด้วย SymPy โดยไม่เรียก model และเขียนบรรทัดแก้ด้วย
  เสียงของ model เอง กับ interwhen ที่เขียนบรรทัด "Wait, ..." เหมือนกัน สิ่งที่ MIP ยังต่างจึงแคบลง (ดู "MIP อยู่ตรงไหน")
- **R3 การแก้ระดับ logit และ controlled decoding** แก้ distribution ของ token ถัดไปโดยไม่เปลี่ยน weight ทั้ง contrastive decoding,
  scorer, discriminator และ inference ที่เขียนเป็นโปรแกรมได้ ใช้คันโยกเดียวกับ raise และ ban ของ MIP
- **R4 MIP-Math และ MIP-Sandbox: การคำนวณและโปรแกรมระหว่าง generate** software คำนวณ model คิด เครื่องคิดเลข โปรแกรม และ
  interpreter ที่ใช้ระหว่าง generate ส่วนใหญ่ต้อง train หรือทำงานนอก decode loop เครื่องคิดเลขของ GSM8K ที่เขียนทับค่าหลัง `=` ใกล้กับการ
  ใส่ค่าของ MIP-Math ที่สุด
- **R5 MIP-Sandbox: การทาย output ของโปรแกรมและการคิดเรื่อง code** model ทายได้ไหมว่าโปรแกรมจะพิมพ์อะไร benchmark และงานศึกษา
  ความผิดในหมวดนี้อธิบายกรณีที่ MIP-Sandbox หลบด้วยการรันโปรแกรมตรงนั้นเลย
- **R6 tool-integrated reasoning แบบ train (ฝั่งตรงข้าม)** การใช้ tool ที่เรียนผ่าน fine-tune หรือ RL เป็นฝั่งตรงข้ามของทางที่ไม่แตะ weight
  ของ MIP และเป็น baseline แบบ train เมื่ออยากเทียบ
- **R7 MIP-Tools: ความเชื่อผลจาก tool, knowing-doing gap, tool call ที่หลอน** model เชื่อ tool มากหรือน้อยเกินไป เรียกตอนไม่ควรเรียก
  หรือไม่เรียกตอนควรเรียก หมวดนี้มีข้อควรระวังที่ MIP-Tools และ MIP-Search ต้องรายงานเทียบ
- **R8 MIP-Tools / MCP Adapter: schema, การเลือก tool, harness ของ agent และ loop ของ tool call** ฝั่ง tool ของ agent ทั้ง schema การ
  เลือก tool เมื่อมีจำนวนมาก แนวปฏิบัติของ harness และ tool call ที่ซ้ำ (livelock)
- **R9 MIP-Search: retrieval ที่กระตุ้นระหว่าง generate** retrieval ระหว่าง generate ที่ความไม่แน่นอนกระตุ้นหรือที่เรียนมา MIP-Search ใช้
  ตัวกระตุ้นแบบเดียวกัน ที่ต่างคือสิ่งที่ทำ (step back ไปก่อนชื่อ แล้ว steer ข้อเท็จจริงด้วยเสียงของ model)
- **R10 MIP-Search: การตรวจ hallucination และความไม่แน่นอน** การอ่านว่า model รู้หรือไม่ ทั้ง token probability, semantic entropy,
  ความสอดคล้องจากการ sample และ probe ครอบคลุมทั้งจุดแข็งและขีดจำกัดของสัญญาณที่ MIP-Search อ่าน
- **R11 MIP-Search: ความรู้ขัดกัน ความรู้ที่ค้าง และ entity กำกวม** เมื่อข้อเท็จจริงที่ค้นมาขัดกับความจำของ model เมื่อข้อเท็จจริงเก่าลง และ
  เมื่อชื่อหนึ่งชี้ได้หลายอย่าง เป็นความเสี่ยงของการ steer atom ที่ค้นมา และของการให้คะแนนเทียบ gold ที่ตายตัว
- **R12 MIP-Search: knowledge store, knowledge graph และ benchmark** store ที่ใส่ความรู้เข้า decode ระดับ token (kNN-LM, trie), store
  แบบมีโครงสร้างที่ให้คำตอบที่ตรวจได้ และชุดทดสอบของ MIP-Search
- **R13 MIP-Antiloop: การซ้ำและ loop** ตั้งแต่ต้นกำเนิดของปัญหา degeneration ไปจนถึง loop ของ reasoning model พร้อม penalty ตอน
  sampling ซึ่งเป็น baseline ของ MIP-Antiloop
- **R14 MIP-Antiloop: overthinking, thinking budget, early exit** คิดเกินและควรหยุดเมื่อไร ทั้ง budget forcing, early exit, logit
  penalty กับคำที่พาไปตรวจซ้ำ และ thinking budget ของตระกูล model เอง
- **R15 MIP-Syntax: constrained decoding และต้นทุน** ban สิ่งที่ parse ไม่ได้มีมานานแล้ว คำถามที่ยังเปิดของ MIP-Syntax คือต้นทุนบน
  model เล็ก
- **R16 quantization กับ reasoning** quantization แบบ 4 บิตและ FP4 ทำอะไรกับ reasoning บ้าง ทั้งความแม่น ความยาว และ loop เป็นบริบทของ
  build NVFP4 W4A8 บน PC layer
- **R17 verifier, search และ solver ตอน inference** verifier และ search ตอน inference รวมถึง symbolic solver ข้าง model ส่วนใหญ่เป็นการตรวจที่
  เรียนมาหรือให้ model ตัดสิน ขณะที่ MIP ใช้การตรวจแบบแน่นอน
- **R18 การ steer ผ่าน activation และ hidden state (ฝั่งตรงข้ามเท่านั้น)** MIP ตัดการอ่านและเขียน hidden state ทั้งหมด (AGENTS.md กฎ
  4c; PB-22) แถวในหมวดนี้จึงเป็นทางที่ไม่ได้เลือก

## ยังไม่ได้ตรวจ ห้ามอ้าง

รายการเต็มอยู่ใน [หน้าภาษาอังกฤษ](references.md#not-yet-verified-do-not-cite) มีงานสิบชิ้นที่ยังไม่ได้เปิดอ่าน และรายละเอียดของ paper ใน
ตารางอีกชุดหนึ่งที่ยังไม่ได้ยืนยัน ทั้งหมดนี้ห้ามอ้างและห้ามยกตัวเลขจนกว่าจะได้อ่านหน้านั้นจริง
