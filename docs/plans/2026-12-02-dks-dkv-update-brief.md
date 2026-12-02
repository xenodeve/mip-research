> **The developer's update brief, added 2026-12-02** (copied verbatim below this note from `dks_dkv_plan_update_brief.md`, in Thai). It names the three layers (MIP Hub, DKS, DKV), adds a Procedural (playbook) plane to DKS, and proposes in-think steering as the main injection route. **Where it and the plan differ, the plan text governs**: [modules master plan, section DK](2026-12-02-modules-master-plan.md#dk-dynamic-knowledge-system-under-mip-search) (the update of 2026-12-02 is recorded there with its corrections). / **brief อัปเดตของผู้พัฒนา เพิ่มเมื่อ 2026-12-02** (คัดลอกตรงตัวด้านล่าง) ถ้าต่างจากแผน ให้ยึดข้อความในแผน (หัวข้อ DK)

---

# Project Plan Update Brief: Full-Stack Local AI OS (`MIP Hub` + `DKS` + `DKV`)

> **ผู้รับเอกสาร:** Planning / Coding Agent ประจำโปรเจกต์ (`mip-research` / `Strata-xeno`)  
> **วัตถุประสงค์:** สรุปรายการอัปเดตสถาปัตยกรรม 3 เรื่องหลัก เพื่อให้ Agent นำไปอัปเดตเอกสาร RFC และแผนงานใน `docs/plans/` ได้ทันทีโดยไม่ขัดกับกฎ `AGENTS.md`, `SE1`, `SE3`, `SE4` และ `SE5`

---

## 1. สรุปการเปลี่ยนแปลง 3 รายการ (Delta Summary)

1. **ล็อกชื่อระบบ 3 ชั้นให้เข้าชุดกัน (Naming Alignment):**
   - **`MIP Hub`:** Decoding-Time Co-Processor (MathBackend, Hesitation `SE1`, Anti-Loop, `trust_gate`, In-Voice Steering)
   - **`DKS` (Dynamic Knowledge System):** External Long-Term Memory บน SSD (`max_ssd_gb`, Extractive Fact Plane + Procedural Playbook Plane)
   - **`DKV` (Dynamic KVCache):** Dual-Axis Tiered Paging Architecture (เปลี่ยนชื่อจาก *Tiered Dual-Axis KV Cache* เป็น **`DKV`**)
2. **เพิ่ม `Procedural Memory Plane` (Dynamic Reasoning Playbooks) ใน `DKS`:**
   - แยกออกจาก `Declarative Fact Plane` อย่างเด็ดขาด เพื่อเก็บวิธีคิดและหลักการวิเคราะห์แบบสั้น (50–150 tokens) มาช่วยตัดช่วงลองผิดลองถูกใน `<think>` โดยไม่ต้อง fine-tune
3. **ยกระดับ `MIP Hub In-Voice Steering` ภายใน `<think>` เป็นเส้นทางฉีดหลัก (Zero Extra Re-Prefill Overhead):**
   - แทนที่จะใช้ Ephemeral Slot ท้าย `user_N` (Path B) แล้วต้อง re-prefill `reply_N` ย้อนหลัง ให้ใช้ MIP Hub steer ข้อความนำทางหรือ Extractive Atom สั้นๆ ในเสียงของโมเดลเข้าไป **ภายใน `<think>`** โดยตรง ลด Path B เป็น fallback เฉพาะกรณีรันบน engine ที่ไม่มี MIP

---

## 2. คำสั่งอัปเดตแยกตามแทร็กงาน (Exact Patch Spec)

### Track A: อัปเดต `DKS` (`dynamic_knowledge_system_rag_rfc.md` และแผน `docs/plans/` Phase 0)

#### A1. แยกหน่วยความจำใน DKS เป็น 2 Planes (ห้ามปนกัน)

| มิติ | Plane 1: Declarative (`Fact Atoms`) | Plane 2: Procedural (`Reasoning Playbooks`) |
| :--- | :--- | :--- |
| **เนื้อหาที่เก็บ** | ข้อเท็จจริงแบบ Extractive (1 ประโยค Subject-Relation หรือ 1 แถวข้อเท็จจริง, 15–40 tokens) | หลักการวิเคราะห์ / Decision Heuristic สั้นๆ (50–150 tokens, **ไม่ใช่เช็กลิสต์ยาว**) |
| **Trigger** | `SE1` Hesitation Detector + Hybrid 2-Stage Lookup (Trie + Polysemy Gate) | **Intent / Problem-Pattern Router** (Fail-Closed — ถ้าไม่มั่นใจให้ไม่โหลด) |
| **จังหวะฉีด** | **Mid-Decode (Path A)** ผ่าน MIP-Search tool reply กลาง `<think>` | **Strategy Seeding ที่ต้น `<think>\n`** ผ่าน MIP Hub In-Voice Steer (Max 1–2 Playbooks/เทิร์น) |
| **แหล่งเขียนข้อมูล** | Auto-ingest จาก MIP Search ได้ (ผ่าน `trust_gate` + `SE5` extractive) | **ห้าม Auto-Write จากเว็บเด็ดขาด** — รับเฉพาะ Human-Curated หรือ Verified Post-Mortem |
| **TTL & Eviction** | กฎ `V0`/`V1`/`V2` + `Logprob Delta` / Counterfactual Probe + Grace Period | **ไม่ใช้ TTL สั้นแบบข่าว (`V2`)** — คัดกรองด้วย Outcome Metric (Pass-Rate Delta + Thinking Token Reduction + Loop Reduction) |

#### A2. อัปเดตต้นทุน Causal KV Cache สำหรับ MIP Hub Steering
- **เส้นทางหลัก (MIP Hub In-Voice Steer ภายใน `<think>`):**
  - **ต้นทุนตอนฉีด:** รัน micro-forward เฉพาะ 15–40 tokens ที่เพิ่ง steer เข้าไปใหม่ (ระดับ ms) ไม่กระทบ KV ของ System Prompt, history เก่า หรือ `user_N`
  - **ต้นทุนข้ามเทิร์น:** **Zero Extra Re-Prefill Overhead** (หากเก็บ `<think>` ไว้ใน history ไม่ต้อง re-prefill เลย; หากตัด `<think>` ออกตาม chat template ปกติของ Qwen3.5 จะเสียแค่การ re-prefill ส่วนคำตอบหลัง `</think>` ตามพฤติกรรมเดิมของโมเดลอยู่แล้ว ไม่ได้เพิ่มต้นทุนจาก DKS/MIP)
- **Path B (Pre-Decode Ephemeral Slot ท้าย `user_N`):**
  - ปรับสถานะเป็น **Fallback สำหรับ Non-MIP Engine** เท่านั้น และยังคงข้อกำหนดวัด TTFT ของการ re-prefill `reply_N` ไว้ตามเดิม

#### A3. เพิ่มเกณฑ์วัดผลสำหรับ Procedural Plane (Phase 0-P)
- รันแบบ **Paired กับ Control (ไม่มี Playbook)** บนชุด `MATH-500` / `DeepMind` (ใช้ hash split เดียวกับ `first pass F`)
- **ตัวชี้วัดบังคับ 4 ตัว:**
  1. `wrong→right` vs `right→wrong` (one-sided sign test `p < 0.05` ผ่านทั้งสอง reader)
  2. **Mean Thinking Tokens** (ยืนยันว่าลดการคิดวนและทำงานเป็นเส้นตรงขึ้นจริง ไม่ใช่ยาวขึ้น)
  3. **Loop-Rate** (ลดการทริกเกอร์ antiloop)
  4. **In-Voice Drift / Re-Check Rate** (ตรวจว่าข้อความที่ steer หลัง `<think>\n` ไม่กระตุ้นให้โมเดล re-check เกินจำเป็น)

---

### Track B: อัปเดต `DKV` (`tiered_ngram_kv_cache_rfc.md` และ Engine Track)

1. **เปลี่ยนชื่อระบบทั่วทั้งเอกสาร:** จาก *Hybrid Dual-Axis Tiered KV Cache* เป็น **`Dynamic KVCache (DKV): Dual-Axis Tiered Paging Architecture`**
2. **คงขอบเขตและลำดับงานเดิม:**
   - เป็นงานฝั่ง **Inference Engine Track** (`llama.cpp` / `Strata-xeno`) แยกจาก MIP Protocol
   - เริ่มต้นที่ **Phase -1 (Offline Q/K Trace-Replay)** ด้วยการ dump `Q`/`K` จาก 8 ชั้น Full Attention ผ่าน HF `transformers` บน trajectory ของ `MATH-500` / `DeepMind` ที่ความยาว thinking `> 8K tokens` เพื่อวัด Temporal Page Reuse %, Speculative Prefetch Hit Rate %, Demand Fetch Count และเทียบ GQA cross-group aggregation (`sum` vs `max`) ก่อนลงมือเขียน CUDA kernel

---

## 3. เช็กลิสต์กฎเหล็กสำหรับ Agent ที่นำไปอัปเดต (Non-Negotiable Constraints)

- [ ] **ห้ามแตะ Hidden State (`AGENTS.md`):** ทั้ง DKS และ DKV ต้องไม่มีการอ่าน/เขียน hidden state ของโมเดล (DKV จัดการเฉพาะระดับ Engine KV Paging/DMA)
- [ ] **ห้ามใช้โมเดลตัวที่สองสรุป (`SE5`):** Declarative Atom ทุกตัวต้องสกัดแบบ deterministic extractive พร้อม `source_url` และ `char_span`
- [ ] **ห้าม Auto-Write กฎพฤติกรรมจากเว็บ:** Procedural Playbooks ต้องมาจากแหล่งที่คัดกรองแล้ว (Curated / Post-Mortem) เท่านั้น
- [ ] **ใช้ Hash Split เดียวกับ `first pass F`:** ป้องกัน leakage ของจุดทริกเกอร์ระหว่าง `arm` กับ `final` ในทุกการทดสอบที่มี Oracle Fork
- [ ] **คลัง Phase 0 ของ DKS (`SE4`):** ใช้ Plain-Text Wikipedia Dump (ห้ามใช้ Wikidata/RDF Triple) พร้อมรายงาน Pre-Model Gold Alias Retrieval Ceiling (%) ก่อนวัดผลผ่านโมเดล
- [ ] **กฎไม่ลดความสามารถเดิม (`never lower the model's ability`):** ทุกแขนของทั้ง Declarative และ Procedural ต้องรายงาน `right→wrong` แยกชัดเจน
