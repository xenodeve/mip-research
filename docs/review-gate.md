# The OpenCode review gate

**Status (2026-11-28): written, not running.** The workflow is committed on a local branch and is not on `main`; GitHub
Actions on the `xenodeve` account are locked by a billing problem (every job fails at provisioning: "The job was not started
because your account is locked due to a billing issue", seen on `xenodeve/paper-shoot` run 45935982580, 2026-11-27). No run
of this workflow has happened, so nothing below is observed on this repository yet.

The rule is in `AGENTS.md` ("A merge into `main` waits for the OpenCode review", developer 2026-11-28) and `CLAUDE.md` rule 11b.

## What runs

[`.github/workflows/opencode-review.yml`](../.github/workflows/opencode-review.yml), on every pull request into `main`
(opened, new commits, reopened, marked ready):

- **Action:** `dceoy/opencode-action` v1.1.0, pinned to commit `cda16d4`. It is a third-party wrapper around OpenCode (the
  one the developer chose from the GitHub Marketplace), not the OpenCode team's own `anomalyco/opencode/github`.
- **Mode:** `review-only`. The pinned upstream `pr-review` skill (`dceoy/pr-loop`, the action's default pin) reads the pull
  request through frozen git blobs and publishes **one `COMMENT` review bound to the head commit**. It cannot approve,
  request changes, merge, run a shell, or edit the repository (OpenCode tool permissions, not an operating-system sandbox).
- **Model:** `opencode/deepseek-v4.1-flash-free` (free on OpenCode Zen for a limited time, no key needed; its provider keeps no
  data, per the Zen docs read on 2026-11-28). A paid model needs only `model:` changed and the provider's secret set by the
  developer (`gh secret set <NAME> --repo xenodeve/mip-research`); no agent handles a key.
- **Credentials:** the workflow's own `GITHUB_TOKEN` (`use-github-token: true`), so no GitHub App is installed. The review is
  posted as `github-actions[bot]`. Installing the OpenCode GitHub App (`github.com/apps/opencode-agent`) instead would post as
  that App and needs `id-token: write`; the action prefers the App's token when one is available.
- **Focus:** review-only disables project config and external skill discovery, so xeno-skills cannot be loaded as skills. Their
  review lenses (karpathy-guidelines: surgical, simple, verified; the T4 gates: intent and a simpler alternative, an end-to-end
  trace) and this repository's own checks are written into the focus prompt, which needs runtime `v1` (v2 accepts no free-form
  focus).
- **Who it runs for:** a pull request from a branch of this repository by an owner, member or collaborator. A fork, another
  author or a bot makes the job **fail** on purpose (a skipped required check counts as passed); a maintainer reviews those by
  hand. A draft is not reviewed until it is marked ready.

## What "passed" means

The job turning green says only that the review was published. The gate is passed when all three hold:

1. the `opencode-review` check succeeded **on the pull request's current head commit** (a new push runs it again);
2. every finding in that review was read and checked against the code (a bot's finding is a claim until checked);
3. each finding is either fixed in the pull request or answered on it with the reason it does not hold.

A failed or cancelled run (fork, untrusted author, model unavailable, time-out) is not a pass: run it again, or the developer
waives it for that one merge.

## While Actions are locked

Nothing runs the review, so the gate cannot be met. A merge into `main` then needs the developer's word for that merge, and the
merge commit message says `opencode-review: not-run (Actions locked)`. Agents never merge or push on their own in this repository
anyway. Restoring the gate is tracked in [mip-research#28](https://github.com/xenodeve/mip-research/issues/28).

## Making it required (the developer's step, after Actions run again)

1. Fix the account's billing; push the branch with this workflow and merge it to `main`.
2. Open a test pull request and read the check's name off a real run (`gh pr checks <n> --repo xenodeve/mip-research`); it
   should be `opencode-review`.
3. Add the ruleset (public repositories can enforce rulesets on the free plan):

```sh
gh api --method POST repos/xenodeve/mip-research/rulesets --input - <<'JSON'
{
  "name": "main: OpenCode review gate",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    { "type": "pull_request",
      "parameters": { "required_approving_review_count": 0, "dismiss_stale_reviews_on_push": true,
                      "require_code_owner_review": false, "require_last_push_approval": false,
                      "required_review_thread_resolution": true } },
    { "type": "required_status_checks",
      "parameters": { "strict_required_status_checks_policy": true,
                      "required_status_checks": [ { "context": "opencode-review" } ] } }
  ]
}
JSON
```

This also stops direct pushes to `main` (every change then goes through a pull request), which changes how `main` is updated
today; that is the developer's decision. Adding the required check while Actions are still locked would block every merge.

---

# ภาษาไทย: ด่าน review ของ OpenCode

**สถานะ (2026-11-28): เขียนแล้ว แต่ยังไม่ได้รัน** workflow ถูก commit ไว้บน branch ในเครื่อง ยังไม่ได้ขึ้น `main` และ GitHub Actions
ของบัญชี `xenodeve` ยังถูกล็อกเพราะปัญหา billing ทุก job ล้มตั้งแต่ขั้นจัดสรรเครื่อง ("The job was not started because your account is
locked due to a billing issue" เห็นใน run 45935982580 ของ `xenodeve/paper-shoot` วันที่ 2026-11-27) workflow นี้ยังไม่เคยรันเลย
ทุกอย่างด้านล่างจึงยังไม่ได้เห็นจริงบน repo นี้

กฎอยู่ใน `AGENTS.md` ("A merge into `main` waits for the OpenCode review" ผู้พัฒนา 2026-11-28) และ `CLAUDE.md` ข้อ 11b

## สิ่งที่รัน

[`.github/workflows/opencode-review.yml`](../.github/workflows/opencode-review.yml) รันกับทุก pull request ที่เข้า `main`
(เปิดใหม่ มี commit ใหม่ เปิดซ้ำ หรือเปลี่ยนจาก draft เป็นพร้อม)

- **Action:** `dceoy/opencode-action` v1.1.0 pin ที่ commit `cda16d4` เป็นตัวครอบ OpenCode ของบุคคลที่สาม (ตัวที่ผู้พัฒนาเลือกจาก
  GitHub Marketplace) ไม่ใช่ `anomalyco/opencode/github` ของทีม OpenCode เอง
- **โหมด:** `review-only` skill `pr-review` ที่ pin ไว้ (`dceoy/pr-loop` ค่า pin ของ action) อ่าน PR ผ่าน git blob ที่แช่แข็งไว้
  แล้วโพสต์ **review แบบ `COMMENT` หนึ่งครั้ง ผูกกับ commit หัว** approve, request changes, merge, รัน shell หรือแก้ repo ไม่ได้
  (เป็นสิทธิ์ของ tool ใน OpenCode ไม่ใช่ sandbox ระดับระบบปฏิบัติการ)
- **โมเดล:** `opencode/deepseek-v4.1-flash-free` (ฟรีบน OpenCode Zen ช่วงเวลาจำกัด ไม่ต้องใช้ key และ provider ไม่เก็บข้อมูล
  ตามเอกสาร Zen ที่อ่านเมื่อ 2026-11-28) ถ้าจะใช้โมเดลแบบเสียเงิน แก้แค่ `model:` แล้วผู้พัฒนาตั้ง secret เอง
  (`gh secret set <NAME> --repo xenodeve/mip-research`) agent ไม่แตะ key
- **สิทธิ์:** ใช้ `GITHUB_TOKEN` ของ workflow เอง (`use-github-token: true`) จึงไม่ต้องติดตั้ง GitHub App review จะโพสต์ในชื่อ
  `github-actions[bot]` ถ้าติดตั้ง OpenCode GitHub App (`github.com/apps/opencode-agent`) แทน จะโพสต์ในชื่อ App นั้นและต้องเพิ่ม
  `id-token: write` ถ้ามี token ของ App action จะใช้ token นั้นก่อน
- **จุดเน้น:** โหมด review-only ปิด config ของโปรเจกต์และการค้นหา skill ภายนอก จึงโหลด xeno-skills เป็น skill ไม่ได้ แนวทาง review
  ของ xeno-skills (karpathy-guidelines: แก้เฉพาะจุด เรียบง่าย ตรวจได้ และด่านของ T4: ถามเจตนาและทางที่ง่ายกว่า ไล่ code path ตั้งแต่ต้นจนจบ)
  กับข้อตรวจของ repo นี้จึงเขียนไว้ใน prompt จุดเน้นแทน ซึ่งต้องใช้ runtime `v1` (v2 ไม่รับ prompt อิสระ)
- **รันให้ใคร:** PR จาก branch ใน repo นี้ โดย owner, member หรือ collaborator ถ้าเป็น fork, ผู้เขียนอื่น หรือ bot job จะ **ล้ม** โดยตั้งใจ
  (check ที่ถูก skip นับว่าผ่าน) ให้ผู้ดูแลตรวจเอง draft จะยังไม่ถูก review จนกว่าจะเปลี่ยนเป็นพร้อม

## "ผ่าน" หมายถึงอะไร

job เป็นสีเขียวบอกแค่ว่า review ถูกโพสต์แล้ว ด่านนี้ถือว่าผ่านเมื่อครบทั้งสามข้อ

1. check `opencode-review` สำเร็จ **บน commit หัวปัจจุบันของ PR** (push ใหม่จะรันซ้ำ)
2. ทุก finding ใน review นั้นถูกอ่านและตรวจกับโค้ดจริงแล้ว (finding ของ bot เป็นแค่ข้ออ้างจนกว่าจะตรวจ)
3. ทุก finding ถูกแก้ใน PR หรือตอบใน PR พร้อมเหตุผลว่าทำไมไม่จริง

run ที่ล้มหรือถูกยกเลิก (fork, ผู้เขียนที่ไม่ได้รับความไว้ใจ, โมเดลใช้ไม่ได้, หมดเวลา) ไม่นับว่าผ่าน ให้รันใหม่ หรือผู้พัฒนายกเว้นให้เฉพาะการ merge ครั้งนั้น

## ระหว่างที่ Actions ถูกล็อก

ไม่มีอะไรรัน review ได้ ด่านนี้จึงผ่านไม่ได้ การ merge เข้า `main` ต้องได้คำอนุญาตจากผู้พัฒนาสำหรับการ merge ครั้งนั้น และข้อความ merge commit
ต้องเขียนว่า `opencode-review: not-run (Actions locked)` ใน repo นี้ agent ไม่ merge หรือ push เองอยู่แล้ว งานเปิดด่านกลับมาถูกติดตามใน [mip-research#28](https://github.com/xenodeve/mip-research/issues/28)

## ทำให้เป็นด่านบังคับ (ขั้นของผู้พัฒนา หลัง Actions กลับมารันได้)

1. แก้ billing ของบัญชี push branch ที่มี workflow นี้ แล้ว merge เข้า `main`
2. เปิด PR ทดสอบ แล้วอ่านชื่อ check จาก run จริง (`gh pr checks <n> --repo xenodeve/mip-research`) ควรเป็น `opencode-review`
3. เพิ่ม ruleset ตามคำสั่งในส่วนภาษาอังกฤษด้านบน (repo สาธารณะบังคับ ruleset ได้ใน plan ฟรี)

ruleset นี้ยังห้าม push ตรงเข้า `main` ด้วย (ทุกการเปลี่ยนต้องผ่าน PR) ซึ่งเปลี่ยนวิธีอัปเดต `main` ที่ใช้อยู่ตอนนี้ เป็นการตัดสินใจของผู้พัฒนา
ถ้าเพิ่ม required check ตอนที่ Actions ยังถูกล็อก การ merge ทุกครั้งจะติดค้าง
