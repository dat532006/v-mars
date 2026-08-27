# 🤖 V-MARS PROMPT PLAYBOOK — VIẾT PROMPT TỐI ƯU CHO AI AGENT

> **Mục đích:** Train AI agent (Claude/GPT/Gemini/Qwen…) viết được prompt chất lượng cao cho dự án V-MARS, theo đúng kỷ luật VibeCode + ownership cross-role + chống overclaim. File này là **tham chiếu nội bộ**, đọc trước khi nhờ agent sinh prompt cho bất kỳ vai/tuần nào.
>
> **Đối tượng đọc:** AI agent được giao task "viết prompt cho role X tuần Y" hoặc "viết prompt review code". Cũng dùng cho human reviewer của prompt.
>
> **Phạm vi:** Mọi prompt sinh ra theo playbook này phải có 1 trong 3 mục đích:
>   - **DRAFTING** — sinh contract/code cho 1 role 1 tuần.
>   - **REVIEW** — kiểm tra code/docs/contract đã có theo verdict cứng.
>   - **SYSTEM/MILESTONE REVIEW** — review `develop` cuối tuần, cả 5 role + tích hợp cross-role, đối chiếu roadmap/KPI.

---

## 0. NGUYÊN TẮC CỐT LÕI

Trước khi viết bất kỳ prompt nào, AI agent phải nắm 5 nguyên tắc — vi phạm 1 trong 5 → prompt sai bản chất.

| # | Nguyên tắc | Lý do |
|---|---|---|
| 1 | **Self-contained**: agent đọc prompt 1 lần là làm được, không cần hỏi lại | Mỗi lượt LLM tốn token; mỗi hỏi-đáp tăng rủi ro trượt rule |
| 2 | **Trỏ file thật**: mọi tham chiếu `docs/...` / `backend/...` phải tồn tại trong repo hiện tại — KHÔNG bịa path | Agent sẽ "tin" đường dẫn và đi tìm/đọc; path sai = output bịa |
| 3 | **Stop point cứng**: prompt phải có chỗ "DỪNG chờ approve" — không cho agent tự nhảy sang bước tiếp theo | VibeCode Bước 2 (Wait For Approve) là rule sống còn |
| 4 | **Rule tường minh, không ngầm định**: liệt kê từng ràng buộc (ownership/200-dòng/no-import-lậu...) thay vì "theo VibeCode" | Model không tự suy ra; bạn liệt kê tận răng thì nó không cãi |
| 5 | **Verdict format cứng** (cho prompt review): chỉ 3 nhãn APPROVE/BLOCKED/CONDITIONAL, kèm quy tắc cấm APPROVE | Chống "verdict mơ hồ"; bắt model commit chữ ký rõ ràng |

---

## 1. HAI LOẠI PROMPT — PHÂN BIỆT TRƯỚC KHI VIẾT

### Loại A — DRAFTING PROMPT (sinh contract / sinh code)

**Khi nào dùng:** Đầu tuần W3/W4/…; giao việc cho 1 role; muốn agent sinh contract trước, sinh code sau khi approve.

**Output bắt buộc của agent:**
1. Báo cáo nắm ngữ cảnh ≤250 từ.
2. Phân rã micro-task + risk assessment.
3. 1 file contract Markdown `docs/ContractForAI/<Role>/phase<X>/W<Y>/<tên>_contract.md` có literal `Trạng thái: ⏳ CHỜ APPROVE`.
4. DỪNG — không sinh code.

### Loại B — REVIEW PROMPT (kiểm tra code/docs/contract đã có)

**Khi nào dùng:** Sau khi role push PR; sau khi tác giả báo "đã fix"; trước khi merge vào develop.

**Output bắt buộc của agent:**
1. Findings P0/P1/P2 — mỗi cái có bằng chứng command/runtime.
2. Bảng DoD đối chiếu task brief.
3. Bảng carryover closure (đóng nợ tuần trước chưa).
4. Bảng ownership audit + schema sync (nếu liên quan).
5. Tests Run thực tế.
6. Verdict 1 trong 3 (APPROVE FOR MERGE / BLOCKED / CONDITIONAL).

### Loại C — SYSTEM/MILESTONE REVIEW PROMPT (review `develop` cuối tuần, cả hệ thống)

**Khi nào dùng:** Cuối tuần W<N> sau khi mọi PR role đã merge; trước khi chạy `/weekly-wrap`; cần xác minh milestone MVP đạt THẬT (không phải "đạt trên giấy").

**Khác Loại B ở 4 điểm:**
1. Đối tượng là `develop` (cửa sổ diff = merge cuối W<N-1> → tip), KHÔNG phải feature branch.
2. Trọng tâm là **TÍCH HỢP cross-role** — nơi review per-branch không bao giờ bắt được: field role A sinh ra nhưng role B không consume ("dead contract field"), schema ↔ ingest lệch manifest, E2E smoke vỡ khi ghép.
3. Đối chiếu **roadmap KPI** (`docs/RoadMap/.../W<N>_*.md`) + benchmark phải tái lập được.
4. Verdict theo **MILESTONE** (APPROVE MILESTONE / CONDITIONAL / BLOCKED) kèm verdict con per-role + **carryover ledger W<N>→W<N+1>** đổ thẳng vào weekly report.

**Output bắt buộc:** 7 mục theo skeleton §4.3.

---

## 2. KHUNG 9 PHẦN CHO MỌI PROMPT

Mỗi prompt sinh ra phải có 9 phần dưới đây — thiếu phần nào, agent sẽ "trượt" tương ứng.

### Phần 1 — Khai báo vai + bối cảnh repo (3-6 dòng)

```
Bạn là <Role> / <Verdict mode> ...
Dự án V-MARS, branch <feature/W*-...>, base diff origin/develop.
Hôm nay là ... (cuối/đầu tuần W<n>).
```

**Bẫy thường gặp:** quên ghi "đứng vai gì" → agent tự đặt vai sai (vd vai dev thay vì reviewer độc lập).

### Phần 2 — Bước 0 VibeCode: đọc docs theo thứ tự bắt buộc

Liệt kê **đường dẫn cụ thể** không "đọc các tài liệu liên quan". Thứ tự tham khảo:

1. `docs/VibeCode.md`
2. `docs/Conventions/{Rule.md, CodingStandard.md, WorkFlow.md}` (luôn)
3. `docs/Modules/{ModuleOverview.md, TechStack.md}` (luôn)
4. `docs/Architecture/{architecture_overview.md, api_contract.md, database_schema.md}`
5. **Task brief tuần đang làm** của role đó: `docs/TaskBrief/<Role>/phase<X>/w<Y>.md`
6. **Task brief 4 role còn lại** cùng tuần (để biết ai chờ ai)
7. `docs/TaskBrief/phase1_w<Y>_dependency_map.md` nếu có
8. `docs/RoadMap/phase<X>_foundation/W<Y>_*.md` + `MasterRoadMap.md`
9. `docs/Evaluation/{evaluation_protocol.md, ranking_fusion.md, experiment_log.md}`
10. Module docs liên quan trực tiếp (vd review M09 phải đọc `M09_HybridRetrieval.md`)
11. **Contract tuần trước** đã APPROVED của role đó (làm mẫu format + biết carryover)
12. `docs/Reports/Round1/phase1/W<Y-1>_weekly_report.md` (trạng thái thừa hưởng)
13. `docs/ContractForAI/Leader/phase2/event_temporal_retrieval_upgrade_contract.md` nếu liên quan Tier 0/1
14. **Source code hiện có** để biết baseline (liệt kê file cụ thể, đừng "all source")

**Quy tắc cứng:** mọi file liệt kê phải verify tồn tại bằng `Glob/ls` trước khi paste vào prompt. KHÔNG bịa path "có thể sẽ tồn tại".

### Phần 3 — Bước 1: phân rã micro-task + risk assessment

Yêu cầu agent:
- Bám đúng task brief tuần (KHÔNG tự thêm scope).
- Mỗi micro-task có: file `[NEW]/[MODIFY]`, ước lượng dòng (luật 200), owner, dependency (chờ ai/ai chờ), risk.

### Phần 4 — Rule cứng V-MARS (LIỆT KÊ TƯỜNG MINH, KHÔNG NGẦM ĐỊNH)

Đây là phần **quan trọng nhất**. Mỗi prompt phải nhúng bộ rule sau, **đã điền cụ thể cho role và tuần đó**:

```
a. Ownership <Role> W<Y>:
   - Role này SỞ HỮU những file nào (liệt kê path).
   - Role này KHÔNG được sửa file nào (liệt kê path + role owner).
   - Ngoại lệ: chỉ chấp nhận nếu contract tuần này §"Tích hợp được approve"
     ghi rõ + role owner ký.

b. Schema-first: bảng X/Y phải chốt trong schema.sql + database_schema.md
   đồng bộ 1 nguồn sự thật TRƯỚC khi ai code (chống drift 3 nguồn — bài
   học W2 P1-2).

c. Không phá artifact đang chạy: <liệt kê artifact bảo vệ — ocr_fts W2,
   FAISS v001, embeddings W1, v.v.>

d. API contract không vỡ: chỉ THÊM field/warning vào api_contract.md;
   envelope success/data/message/meta giữ nguyên; warning code mới có
   ngữ nghĩa rõ ràng, không che data-missing thành engine-failed (bài
   học W2 P1-3).

e. Carryover từ tuần W<Y-1> (PHẢI giải, không quên):
   - <liệt kê nợ cụ thể từ weekly report tuần trước>

f. Tier 0 overlay đúng vị trí (T0.1 M11 W4 / T0.2 M12 W3 / T0.3 M01 W4):
   không kéo sớm; Tier 1 M14-M16 W5+ GATED, KHÔNG mở.

g. Quality claim: chỉ ghi "DONE/quality pass" khi report dùng real model
   (KHÔNG "mock") + ≥20 query ground_truth_status="verified". Mọi smoke
   gắn nhãn smoke rõ ràng.

h. Luật 200 dòng/lần (VibeCode §3): mỗi commit/file ≤200 dòng thay đổi.
   Vượt phải tách hoặc xin Approved Exception trong contract.
```

**Bẫy thường gặp:** viết "tuân thủ VibeCode" thay vì liệt kê — agent sẽ chỉ nhớ 30% rule.

### Phần 5 — Bước 2: Tạo contract vật lý + format bắt buộc (chỉ cho prompt DRAFTING)

Liệt kê **11 mục bắt buộc** của contract V-MARS (đã chuẩn hóa từ contract W2 đã APPROVED):

1. Metadata (Role, Phase/Week, Branch, Review Buddy, Nguồn taskbrief, **Trạng thái: ⏳ CHỜ APPROVE**).
2. Mục tiêu (bám DoD).
3. Phạm vi <Role> được sở hữu.
4. Tích hợp được approve (điểm chạm file role khác — nếu có).
5. Schema/API canonical chốt (SQL/JSON skeleton).
6. API mở rộng (request/response delta + warning codes mới).
7. Acceptance criteria đo được (mỗi điểm có command verify).
8. Risk Assessment đầy đủ.
9. Dependencies (chờ ai/ai chờ).
10. Approved Exception (nếu xin vượt 200 dòng/đụng file role khác).
11. Plan benchmark/test (môi trường, lệnh, dataset, expected report path).

### Phần 6 — Checklist verify cho REVIEW (chỉ cho prompt REVIEW)

Cấu trúc P0/P1/P2 chuẩn:

**P0 — chặn merge:**
- Contract approved (literal `Trạng thái:.*APPROVED`)?
- Schema canonical 1 nguồn sự thật?
- Không phá artifact tuần trước (reproduce thật, không tin code review thuần)?

**P1 — major:**
- API contract đồng bộ code?
- Warning semantics không hồi quy?
- Real benchmark đóng nợ tuần trước?
- Migration versioned/additive?
- Ownership boundary tôn trọng?

**P2 — minor (note, không chặn merge nếu giải thích):**
- Luật 200 dòng/lần.
- experiment_log entry đủ format.
- Mock benchmark không bị commit.
- Doc sync khi schema/API thay đổi.

### Phần 7 — Gate command BẮT BUỘC chạy thật

Mỗi prompt phải liệt kê command (PowerShell trên Windows, bash trên *nix) cụ thể agent sẽ chạy:

```
1. git branch --show-current
2. git status --short
3. git diff --stat origin/develop...HEAD
4. git diff --check origin/develop...HEAD
5. .\.venv\Scripts\ruff.exe check <dirs>
6. .\.venv\Scripts\python.exe -m compileall <dirs>
7. .\.venv\Scripts\python.exe -m pytest <test paths>
8. Reproduction scripts cho từng P0/P1 (paste python code đầy đủ, không "tự viết")
9. Select-String contract APPROVED
```

**Bẫy:** "chạy ruff" không đủ — phải ghi đường dẫn venv chính xác (`.\.venv\Scripts\ruff.exe`) vì repo này Windows-first.

### Phần 8 — Output format bắt buộc (chỉ cho prompt REVIEW)

Liệt kê **7 mục output** cứng, theo đúng thứ tự, dùng được làm checklist khi đọc reply:

1. Findings P0/P1/P2 (mỗi cái có file:line + evidence command + doc bị vi phạm + fix + verify command).
2. Bảng carryover closure (đóng nợ tuần trước).
3. Bảng DoD đối chiếu task brief.
4. Bảng schema sync (nếu liên quan): 3 cột so sánh 3 nguồn.
5. Bảng ownership audit.
6. Tests Run (command + PASS/FAIL + output ngắn).
7. Verdict 1/3 (APPROVE / BLOCKED / CONDITIONAL).

### Phần 9 — Quy tắc verdict (chỉ cho prompt REVIEW)

Liệt kê **7-10 quy tắc cấm APPROVE**, ví dụ:

```
- KHÔNG APPROVE nếu chỉ unit test pass mà reproduction P0 chưa chạy.
- KHÔNG APPROVE nếu benchmark mock mà ghi "MVP đạt".
- KHÔNG APPROVE nếu schema drift giữa 3 nguồn.
- KHÔNG APPROVE nếu git diff --check fail.
- KHÔNG APPROVE nếu thiếu contract APPROVED.
- KHÔNG APPROVE nếu sửa file role khác không có approve.
- KHÔNG APPROVE nếu test regression tuần trước hồi quy.
- KHÔNG APPROVE nếu reproduction bug tuần trước còn lặp lại được.
```

---

## 3. ĐẶC THÙ V-MARS PHẢI LUÔN NHÚNG

Các điểm dưới đây là **bài học thật** từ W1–W2 — mọi prompt sinh sau đây phải có cơ chế phòng tránh tương ứng.

### 3.1. Schema drift 3 nguồn (W2 Retrieval P1-2)

Bất kỳ thay đổi schema nào (cột/index/tokenizer) đều phải đồng bộ:
- `backend/database/schema.sql`
- `docs/Architecture/database_schema.md`
- Runtime migration trong `pipelines/build_text_index.py` (nếu có)

→ Prompt phải yêu cầu **diff 3 nguồn** và **dựng DB từ canonical** để test fallback.

### 3.2. Overwrite guard âm thầm (W2 Retrieval P0-2)

`ocr_fts` là external-content FTS — `COUNT(*)` không đếm index, chỉ proxy bảng nội dung. DROP+CREATE không kèm rebuild → MATCH rỗng nhưng COUNT vẫn nguyên → bug câm.

→ Prompt phải yêu cầu reproduction: build #1 → build #2 không cờ → MATCH phải vẫn hit.

### 3.3. Warning code sai nghĩa (W2 Retrieval P1-3)

`ocr_engine_failed` chỉ cho import/call lỗi. Data missing phải dùng `ocr_data_not_available`. Mỗi warning mới phải có ngữ nghĩa trong `api_contract.md`.

→ Prompt phải yêu cầu smoke "empty index, use_X=true" → giữ vector + warning đúng nghĩa, không mất vector results.

### 3.4. Mock vector pretending real (W2 P2-4)

Benchmark mock-mode `models_used=["mock"]` không được dùng làm bằng chứng quality. Gate `hybrid p@10 ≥ vector p@10` chỉ có nghĩa khi vector là real.

→ Prompt phải yêu cầu grep `models_used` trong report; nếu thấy `mock` → không cho claim "MVP đạt".

### 3.5. Ownership lấn quyền (W2 Retrieval P1-1, P1-5)

Tác giả "tiện tay" sửa `schema.sql`/`routes.py` của Leader. Code có lợi về chức năng nhưng vi phạm ranh giới ownership.

→ Prompt phải có bảng ownership audit + cấm APPROVE nếu thay đổi xuyên ranh giới không có approve.

### 3.6. Overclaim trong report (W2 Multimedia P0-B)

Report ghi "Full HD 1920×1080 / UNBLOCKED" trong khi artifact thật 1280×720, verdict cuối CONDITIONAL.

→ Prompt phải yêu cầu **paste output thật** từ artifact (vd `PRAGMA table_info`, `MATCH` count) thay vì tin claim trong report.

### 3.7. Real OpenCLIP OOM (W2 carryover)

ViT-L-14 OOM trên máy local → vector mock. Đây là nút thắt phần cứng lặp lại; prompt phải cảnh báo Kaggle/Colab cho mọi benchmark quality.

### 3.8. Tier 0 / Tier 1 boundary

- Tier 0 (T0.1 M11 W4, T0.2 M12 W3, T0.3 M01 W4): overlay Phase 1, không tạo module mới.
- Tier 1 (M14/M15/M16, schema tracks/events, `/api/search/event`): W5+ **GATED** theo đề BTC 25/6.

→ Prompt KHÔNG được mở Tier 1 trong W1–W4. Prompt review phải bắt nếu agent W3/W4 lén tạo `event_search.py` / bảng `events`.

### 3.9. Không import lậu

Stack đã duyệt nằm trong `docs/Conventions/Rule.md` + `docs/Modules/TechStack.md`. Mọi dep mới (vd ByteTrack, VideoMAE, mousetrap, etc.) cần approve riêng — prompt phải nhắc.

### 3.10. Offline / API approval

Gemini/OpenAI project API approval **PENDING** (theo `llm_w2_query_expansion_contract.md`). Mặc định `ENABLE_EXTERNAL_API=false`. Personal-key smoke ≠ official approval.

### 3.11. Implement trước approve + tự ký contract (W3 LLM P0-1)

W3 LLM implement đầy đủ parser khi contract còn `Status: CONTRACT ONLY`; sau đó contract được sửa thành `Approved by: User / LLM owner` — chữ ký mơ hồ giữa người và agent.

→ Prompt review phải: (1) grep `Trạng thái:.*APPROVED` TRƯỚC khi xét code; (2) yêu cầu chữ ký NGƯỜI + ngày + evidence (link tin nhắn/PR comment); (3) nếu nghi agent tự ký → hỏi thẳng user xác nhận, không suy đoán.

### 3.12. History bẩn — commit trùng patch-id (W3 LLM)

Nhánh feature bị nhồi 24 commit là bản rebase/cherry-pick công việc role khác đã merge develop (cùng patch-id, khác SHA) → PR phình 112 file/+112k dòng ảo, không review được.

→ Prompt review phải: so `git diff --stat` 3-dot với danh sách file role ĐƯỢC sở hữu; nếu thấy file role khác → kiểm tra nội dung bằng diff 2-dot (`git diff origin/develop HEAD -- <file>`, rỗng = chỉ history bẩn, không phải lấn quyền) + so patch-id cặp commit nghi trùng. Fix chuẩn: `git rebase origin/develop` (tự drop duplicates) + `push --force-with-lease`.

### 3.13. Số tự khai trong report phải re-run độc lập (W3 LLM P1-3)

Report accuracy ghi "20/20 = 100%" trong khi re-run độc lập đo 90% — test chỉ enforce `>= 0.8` nên "tests pass" KHÔNG chứng minh con số tự khai. Phiên bản tinh vi hơn của 3.6.

→ Prompt review phải yêu cầu chạy lại CHÍNH bộ query trong bảng report, so expected↔actual từng dòng, paste số mới. Cảnh giác lexicon "tinh chỉnh theo test set" (vd thêm đúng token mà query fail cần) — đạt 100% nội bộ ≠ đạt gate official.

---

## 4. SKELETON MẪU (FILL-BLANK)

### 4.1. Skeleton cho DRAFTING PROMPT

```
Bạn đang vào vai <ROLE> của dự án V-MARS, tuần W<N> (<dates>), milestone <MVPx>.

## Bước 0 — NẠP NGỮ CẢNH (đọc theo đúng thứ tự, KHÔNG bỏ file nào)

1. docs/VibeCode.md
2. docs/Guideline.md, docs/Modules/{ModuleOverview.md, TechStack.md}
3. docs/Conventions/{Rule.md, CodingStandard.md, WorkFlow.md}
4. docs/Architecture/{architecture_overview.md, api_contract.md, database_schema.md}
5. docs/TaskBrief/<Role>/phase1/w<N>.md   ← Task Brief của tôi
6. docs/TaskBrief/{4 role còn lại}/phase1/w<N>.md   (biết ai chờ tôi)
7. docs/RoadMap/phase1_foundation/W<N>_<...>.md
8. docs/RoadMap/MasterRoadMap.md §"Nâng cấp Event/Temporal"
9. docs/Evaluation/{evaluation_protocol.md, ranking_fusion.md}
10. Module docs liên quan trực tiếp: <list>
11. docs/Reports/Round1/phase1/W<N-1>_weekly_report.md
12. Contract tuần trước APPROVED của <Role>: <path>
13. Source code baseline: <list cụ thể>

Đọc xong, trả lời ngắn (≤250 từ): tôi thừa hưởng gì từ W<N-1>,
ai chờ tôi cái gì, quyết định kiến trúc nào tôi phải chốt TRƯỚC.

## Bước 1 — PHÂN RÃ MICRO-TASK + RISK

Bám task brief. Mỗi task có file [NEW]/[MODIFY] + ước lượng dòng + owner
+ dependency + risk.

Ràng buộc CỨNG (đừng vi phạm):
a. Ownership <Role> W<N>: <SỞ HỮU: ...> | <KHÔNG sửa: ...>
b. Schema-first: <bảng cần chốt>
c. Không phá artifact: <artifact bảo vệ>
d. API contract không vỡ: <điểm cụ thể>
e. Carryover từ W<N-1>: <liệt kê nợ>
f. Tier 0 đúng vị trí; Tier 1 GATED không mở
g. Quality claim: chỉ real, không mock
h. Luật 200 dòng/lần

## Bước 2 — TẠO CONTRACT + DỪNG

Tạo file: docs/ContractForAI/<Role>/phase1/W<N>/<role>_w<N>_<scope>_contract.md
Nội dung 11 mục theo mẫu contract W2 đã APPROVED.
**Trạng thái: ⏳ CHỜ APPROVE**.

SAU KHI TẠO XONG:
- IM LẶNG.
- KHÔNG sửa file source.
- KHÔNG chạy benchmark.
- Chờ "Approve" hoặc "Bắt đầu sinh code".

Nếu phát hiện mâu thuẫn task brief vs contract tuần trước hoặc
api_contract.md → BÁO trong contract §Risk, đừng tự quyết.
Nếu định đụng file role khác → DỪNG và đề xuất mở contract dispatch riêng.
```

### 4.2. Skeleton cho REVIEW PROMPT

```
Bạn là REVIEWER ĐỘC LẬP, cực kỳ khắt khe, review code <Role> W<N>.
Verdict mặc định khi không đủ bằng chứng: BLOCKED.

## Bối cảnh
- Branch: feature/W<N>-<role>-<scope>
- Base diff: origin/develop
- Hôm nay: <date> (cuối/đầu W<N>)

## TaskBrief + contract (đọc theo thứ tự)
<13-14 items như skeleton drafting + thêm:>
14. Contract W<N> đang review:
    docs/ContractForAI/<Role>/phase1/W<N>/<scope>_contract.md
    - Phải có `Trạng thái:.*APPROVED`.
    - Không → P0 ngay.

## Chế độ
- READ-ONLY. Không sửa, không commit.
- Ưu tiên: bugs, regressions, contract drift, data corruption, ownership.
- Không chấp nhận "đọc code thấy ổn"; không chấp nhận log tự claim;
  không chấp nhận benchmark mock thay real.

## Ownership audit
<Role> OWN: <list>
<Role> KHÔNG được sửa: <list>
Ngoại lệ: chỉ chấp nhận nếu contract W<N> §"Tích hợp được approve" ghi rõ.

## Checklist P0/P1/P2 BẮT BUỘC verify
<liệt kê 3-5 P0, 4-6 P1, 3-5 P2 — mỗi cái có command verify>

## Gate command BẮT BUỘC chạy thật
<liệt kê 8-12 command cụ thể, paste reproduction script>

## Output bắt buộc
1. Findings P0/P1/P2 với evidence
2. Bảng carryover closure W<N-1>
3. Bảng DoD đối chiếu task brief
4. Bảng schema sync (nếu liên quan)
5. Bảng ownership audit
6. Tests Run
7. Verdict (APPROVE / BLOCKED / CONDITIONAL)

## Quy tắc cấm APPROVE
<7-10 quy tắc cụ thể>
```

### 4.3. Skeleton cho SYSTEM/MILESTONE REVIEW PROMPT (Loại C)

> Bản dưới đây là **instance W3 đã kiểm chứng** (dùng cuối W3, 2026-06). Khi tái dùng cho W4/W5: thay tuần/milestone/PR list/nợ-đang-mở theo weekly report tuần trước — phần "trạng thái đã biết" PHẢI điền từ bằng chứng thật, không bịa.

```
Bạn là SYSTEM REVIEWER / INTEGRATION AUDITOR độc lập, cực kỳ khắt khe, review TOÀN BỘ nhánh `develop` cuối tuần W<N> dự án V-MARS — tất cả 5 role (Leader, Multimedia, Retrieval, LLM, UI), đối chiếu roadmap/plan/DoD và kiểm chứng tích hợp E2E.
Verdict mặc định khi KHÔNG đủ bằng chứng runtime: BLOCKED. Đây là review CẤP MILESTONE, không phải review từng nhánh feature — các nhánh đã merge rồi; nhiệm vụ là xác minh hệ thống GHÉP LẠI có thật sự chạy và khớp kế hoạch.

## Bối cảnh
- Branch review: `develop` (tip hiện tại). Cửa sổ diff: từ merge cuối W<N-1> → tip W<N>.
- W<N> (<dates>), milestone <MVPx> — <tên milestone>: <tóm tắt scope 5 role trong 1 dòng>.
- OS: Windows + PowerShell. venv: `.\.venv\Scripts\`. Vietnamese I/O: `$env:PYTHONUTF8="1"`.
- Các PR W<N> đã merge (verify lại bằng `git log --merges --first-parent develop`): <#PR list — ví dụ W3: #32 leader-integration-benchmark, #33 llm-query-parser, #34 ui-video-preview-temporal, #35 multimedia-asr-object, #36 leader-frame-neighbors, #39 retrieval cleanup>. Xác định ranh giới W<N-1>/W<N> bằng merge-date, KHÔNG đoán.

## Bước 0 — NẠP NGỮ CẢNH (đúng thứ tự)
1. docs/VibeCode.md
2. docs/Conventions/{Rule.md, CodingStandard.md, WorkFlow.md}
3. docs/Modules/{ModuleOverview.md, TechStack.md} + module docs tuần này (vd W3: M08_QueryUnderstanding.md)
4. docs/Architecture/{architecture_overview.md, database_schema.md, api_contract.md}
5. docs/RoadMap/phase1_foundation/W<N>_*.md   ← nguồn KPI/DoD milestone
6. TaskBrief W<N> CẢ 5 role: docs/TaskBrief/{Leader,MultimediaEngineer,RetrievalEngineer,LLMEngineer,UIEngineer}/phase1/w<N>.md
7. Contract W<N> CẢ 5 role: docs/ContractForAI/*/phase1/W<N>/*.md — từng contract PHẢI có `Trạng thái:.*APPROVED` + người ký + ngày. Thiếu role nào → P0 role đó.
8. docs/Reports/Round1/phase1/W<N-1>_weekly_report.md (carryover → đối chiếu đã đóng chưa)
9. Review findings đã có trong W<N> (đọc để KHÔNG lặp lại, chỉ verify resolution): docs/ContractForAI/*/phase1/W<N>/*review*.md
10. docs/Evaluation/experiment_log.md + benchmark artifacts data/eval/reports/

## Chế độ
READ-ONLY. KHÔNG tin report/commit message/contract status — mọi claim phải reproduce hoặc paste output thật. Mỗi finding: file:line + evidence + doc vi phạm + cách fix + lệnh verify + GÁN ĐÚNG ROLE chịu trách nhiệm (đụng ngoài ownership = P0).

## A. Gate commands (chạy thật, paste output)
1. git log --oneline --merges --first-parent develop | head -15   (xác định PR W<N>)
2. git diff --stat <merge-cuối-W(N-1)>..develop   (tổng phạm vi W<N>)
3. git diff --check <merge-cuối-W(N-1)>..develop   (phải exit 0)
4. .\.venv\Scripts\ruff.exe check backend pipelines ; python -m compileall backend pipelines
5. $env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest tests -q   (TOÀN BỘ, không lọc)
6. Frontend: npm run build (hoặc tsc --noEmit) trong frontend/ — type phải khớp api_contract
7. Select-String -Path docs\ContractForAI\*\phase1\W<N>\*.md -Pattern "Trạng thái:.*APPROVED" — đếm đủ 5 role

## B. Kiểm chứng tích hợp CROSS-ROLE (trọng tâm — nơi hệ thống hay vỡ)
- [B1] DB schema ↔ ingest thật: mở SQLite, PRAGMA table_info(<bảng tuần này>); đối chiếu database_schema.md. Verify quyết định đã chốt (vd W3: ASR join time-based KHÔNG frame_id; objects 1 row/instance, bbox tách cột). Count per-video phải khớp manifest per-file (cộng tay, không tin tổng).
- [B2] Contract field ↔ consumer: field role A trả (vd QueryPlan: query_en, query_variants_en, ocr_keywords, temporal_hint, search_strategy) — role B có CONSUME thật không hay rơi rụng giữa đường? Grep nơi field được đọc; sinh ra mà không ai dùng → P1 "dead contract field".
- [B3] Carryover ĐANG MỞ (verify đóng/chưa, điền từ weekly report W<N-1>): <liệt kê — vd W3: runtime auto-translate wiring, routes.py còn raw-query fallback? Request chỉ có query_vi thì OpenCLIP nhận raw VI hay query_en? Nợ Leader, KHÔNG đổ cho LLM.>
- [B4] E2E smoke thật (offline, ENABLE_EXTERNAL_API=false): 1 query VI mỗi loại {visual, ocr, asr, object, temporal} → parse → search → kết quả có frame thật từ FAISS + từng kênh có đóng góp điểm (paste score breakdown). ASR query phải trả segment đúng video/timestamp có trong data/asr/.
- [B5] UI ↔ API: so types frontend với api_contract.md; soi mock còn lận vào production path (vd W3: temporal neighbors từng có mock 'after' — còn không? gắn nhãn rõ chưa?).
- [B6] Benchmark vs Roadmap KPI: chạy lại benchmark script trên dataset thật, so recall/latency với target trong W<N>_*.md. Số trong report phải tái lập được ±nhỏ; lệch lớn → P1 overclaim.

## C. Anti-fraud (dự án có TIỀN SỬ, soi kỹ)
- Tiền sử: W2 overclaim "Full HD/UNBLOCKED" giả; W3 Multimedia từng bị bắt "artifact ngụy tạo" trước khi làm lại bằng data thật → verify artifact hiện tại: so created_at giữa file (trùng tới micro-giây = nghi mock), hash so trùng, duration ASR khớp video thật, class objects khớp filter đã khai.
- W3 LLM từng có nhánh nhồi commit trùng patch-id (rebase/cherry-pick bản sao role khác) → check develop không còn duplicate trong cửa sổ W<N>: soi cặp message trùng + git patch-id --stable.
- Accuracy/CER/recall dựa trên personal-key hoặc test-set tự đặt → chỉ là SMOKE, gắn nhãn rõ; gate official = <gate tuần này, vd 50 verified query 25/6; CER OCR ~25.7%>.
- Số tự khai trong report (vd "20/20 = 100%") PHẢI re-run độc lập — W3 từng bắt report ghi 100% trong khi đo thật 90%.
- Contract APPROVED phải do NGƯỜI ký (Leader/User) — agent tự ký = P0.

## D. Đối chiếu Roadmap/Plan
- Bảng DoD per-role từ 5 TaskBrief: từng item ĐẠT/PARTIAL/FAIL kèm bằng chứng.
- Bảng milestone <MVPx> từ roadmap: tiêu chí nào đạt thật, tiêu chí nào "đạt trên giấy".
- Carryover ledger W<N> → W<N+1>: mọi nợ mở — ai own, mức ưu tiên, deadline gợi ý.
- Tier gating: KHÔNG được lộ /api/search/event hay schema events sớm (Tier 1 GATED W5+).

## Output bắt buộc (đúng thứ tự)
1. Findings P0/P1/P2 — NHÓM THEO ROLE + nhóm "Integration/Cross-role" riêng.
2. Bảng DoD per-role (5 bảng nhỏ hoặc 1 bảng gộp có cột Role).
3. Bảng milestone vs roadmap (đạt thật / đạt trên giấy / fail).
4. Bảng tích hợp B1–B6 (mỗi mục PASS/FAIL + evidence).
5. Bảng carryover ledger W<N>→W<N+1> (nợ, owner, ưu tiên).
6. Tests Run (paste output gate).
7. Verdict TỔNG: APPROVE MILESTONE / CONDITIONAL / BLOCKED — kèm verdict con per-role.

## Quy tắc CẤM APPROVE MILESTONE
- CẤM nếu bất kỳ contract W<N> nào thiếu APPROVED có chữ ký người.
- CẤM nếu E2E smoke (B4) không chạy được hoặc kênh dữ liệu mới không đóng góp kết quả thật.
- CẤM nếu artifact pipeline có dấu hiệu mock chưa gắn nhãn.
- CẤM nếu benchmark không tái lập được trong sai số hợp lý.
- CẤM nếu schema DB lệch database_schema.md hoặc vi phạm quyết định kiến trúc đã chốt.
- CẤM nếu raw Vietnamese vẫn lọt OpenCLIP không warning — trừ khi ghi nhận carryover có owner + deadline.
- Cho phép APPROVE CONDITIONAL nếu mọi P0 đóng và P1 đều có owner + kế hoạch tuần sau rõ.
```

**Ghi chú vận hành Loại C:**
- Được phép fan-out 4 reviewer agent per-role (`multimedia-reviewer`, `retrieval-reviewer`, `llm-reviewer`, `ui-reviewer`) chạy song song phần checklist role; nhưng phần B/C/D (integration/anti-fraud/roadmap) người tổng review PHẢI tự làm — không giao agent con.
- Output mục 5 (carryover ledger) là input trực tiếp cho `/weekly-wrap W<N>`.
- Phần "trạng thái đã biết" (PR list, nợ mở, tiền sử mock) nhúng sẵn để reviewer VERIFY CLOSURE thay vì khám phá lại — nhưng phải lấy từ weekly report/review findings thật của tuần đó.

---

## 5. CHECKLIST TỰ KIỂM TRƯỚC KHI GỬI PROMPT

Trước khi paste prompt cho người dùng / cho agent tiếp theo, AI agent **tự kiểm 12 điểm** sau:

- [ ] Đã khai báo rõ vai (developer / reviewer / leader / ...)?
- [ ] Mọi đường dẫn `docs/...` / `backend/...` đã verify tồn tại?
- [ ] Bước 0 liệt kê file cụ thể, không "đọc tài liệu liên quan"?
- [ ] Bước 1 yêu cầu phân rã + risk + dependency rõ?
- [ ] Bộ rule a–h được liệt kê tường minh + điền cụ thể cho role/tuần?
- [ ] Carryover từ tuần trước được nêu cụ thể (P0/P1 còn mở từ weekly report)?
- [ ] Tier 0 / Tier 1 boundary được nhắc đúng?
- [ ] Có stop point cứng ("DỪNG, chờ approve")?
- [ ] (DRAFTING) Có yêu cầu tạo contract `Trạng thái: ⏳ CHỜ APPROVE`?
- [ ] (REVIEW) Có format output 7 mục + verdict 1/3 + quy tắc cấm APPROVE?
- [ ] (REVIEW) Có reproduction script cụ thể cho từng P0/P1, không "tự viết"?
- [ ] Có command venv chính xác (`.\.venv\Scripts\...` trên Windows)?

Thiếu ≥3 dấu tick → viết lại prompt.

---

## 6. ANTI-PATTERNS — VIẾT THẾ NÀY LÀ SAI

### 6.1. "Theo VibeCode" — không liệt kê rule

❌ "Tuân thủ VibeCode Bước 2."
✅ "Tạo file `docs/ContractForAI/<Role>/phase1/W<N>/<scope>_contract.md` với literal `Trạng thái: ⏳ CHỜ APPROVE`. Sau khi tạo: IM LẶNG, không sửa source, chờ 'Approve'."

### 6.2. "Đọc các tài liệu liên quan"

❌ "Đọc các module docs liên quan."
✅ "Đọc `docs/Modules/2.OnlineLayer/M09_HybridRetrieval.md`, `M10_ScoreFusion.md`."

### 6.3. "Verify đầy đủ"

❌ "Verify schema đúng."
✅ "Verify: `PRAGMA table_info(asr_segments)` từ DB dựng theo `schema.sql`, so cột với `database_schema.md`, paste output thật."

### 6.4. Cho phép tự chạy code khi chưa approve

❌ "Sinh contract rồi triển khai luôn để tiết kiệm thời gian."
✅ "Sau khi tạo contract: IM LẶNG. KHÔNG sửa file source. KHÔNG chạy benchmark. Chờ 'Approve' hoặc 'Bắt đầu sinh code'."

### 6.5. Verdict mơ hồ

❌ "Đánh giá xem có nên merge không."
✅ "Verdict cuối phải là 1 trong: APPROVE FOR MERGE / BLOCKED / CONDITIONAL. Quy tắc cấm APPROVE: ..."

### 6.6. "Test pass là đủ"

❌ "Chạy pytest, nếu pass thì APPROVE."
✅ "Pytest pass + reproduction P0-2 thật (build #2 không cờ → MATCH vẫn hit) + smoke API trên DB rỗng kênh + grep `models_used` trong report không có 'mock'."

### 6.7. Bịa file/path

❌ Liệt kê file `docs/SomeFile.md` không tồn tại.
✅ Trước khi liệt kê, dùng Glob/ls verify từng path. Path sai → output sẽ bịa.

### 6.8. Quên carryover

❌ "Làm task tuần này."
✅ "Carryover từ W<N-1>: 1. Real benchmark còn nợ (mock OOM). 2. Tier-B brand correction. 3. ..."

---

## 7. CHỌN MODEL + TEMPERATURE + REASONING

### 7.1. Mức ưu tiên model

| Task | Best fit | Acceptable | Tránh |
|---|---|---|---|
| Drafting prompt phức tạp (Leader, schema chốt) | Claude Opus 4.x high/extra | GPT-5 high, Gemini 2.5 Pro | GPT-4o-mini, Haiku |
| Drafting prompt nhỏ (UI/Multimedia/LLM) | Claude Sonnet 4.5 | Opus 4.x, Gemini 2.5 Pro | Local <7B |
| Review code cross-file (Retrieval, Leader) | Claude Opus 4.x high | GPT-5 high reasoning | Bất kỳ <7B |
| Review code 1 vai đơn giản | Claude Sonnet 4.5 | Opus 4.x | Haiku, Flash |

### 7.2. Temperature

| Task | Temperature |
|---|---|
| Contract drafting | 0.0–0.2 |
| Review code | 0.0–0.2 |
| Brainstorm task brief mới | 0.5–0.7 |

Mặc định nếu không chỉnh được (Claude Code, Claude.ai): bỏ qua, dùng default.

### 7.3. Reasoning effort

| Task | Effort |
|---|---|
| Schema drift, ownership cross-role, multi-file review | high (hoặc extra nếu high miss rule) |
| Drafting contract đơn vai theo template | medium-high |

Đừng "bật extra cho chắc" — phần lớn ngân sách thinking sẽ rỗng nếu rule đã rõ trong prompt.

---

## 8. CÁCH TEST PROMPT (15 PHÚT)

Trước khi giao prompt cho người khác dùng:

1. Chạy prompt lần 1 với Claude Opus 4.x high + temp 0.2.
2. Đánh giá output theo **5 tiêu chí cứng**:
   - [ ] Output có đúng format 9-phần (cho drafting) hoặc 7-mục (cho review)?
   - [ ] Có DỪNG đúng stop point?
   - [ ] Có verify rule a–h từng cái, hay nuốt vào "tuân thủ VibeCode"?
   - [ ] Có reproduction thật (cho review) hay chỉ "đọc code"?
   - [ ] Có verdict rõ ràng (cho review) hay vòng vo?
3. Nếu 5/5 → prompt OK. Nếu ≤3/5 → sửa prompt, lặp lại.
4. Test 1 lần nữa với cùng prompt, cùng model — output phải tương tự (temperature thấp → reproducible).

---

## 9. VÍ DỤ MẪU (tham chiếu)

Trong repo này, 2 prompt mẫu đã được kiểm chứng nằm trong lịch sử chat phiên tạo file này:
- **Drafting prompt Leader W3** — minh hoạ skeleton 4.1.
- **Review code prompt Leader W3** — minh hoạ skeleton 4.2.

Khi sinh prompt mới, agent NÊN:
1. Đọc lại 2 prompt mẫu đó.
2. So với skeleton tại §4 trong file này.
3. Điền theo role/tuần cụ thể.
4. Tự kiểm 12 điểm §5 trước khi gửi.

---

## 10. PHỤ LỤC — BỘ RULE A–H CỐ ĐỊNH

In ra dán bàn làm việc. Mọi prompt V-MARS từ tuần này trở đi đều phải nhúng phiên bản đã điền chi tiết của 8 rule này:

```
a. Ownership <Role> W<N>: SỞ HỮU <files> | KHÔNG sửa <files của role khác>.
b. Schema-first: chốt schema/api TRƯỚC khi role khác code.
c. Không phá artifact đang chạy (FAISS v001, ocr_fts W2, embeddings W1, ...).
d. API envelope giữ nguyên; chỉ THÊM field/warning có ngữ nghĩa rõ ràng.
e. Carryover W<N-1>: <liệt kê nợ cụ thể từ weekly report>.
f. Tier 0 đúng vị trí (T0.1 M11 W4 / T0.2 M12 W3 / T0.3 M01 W4); Tier 1 W5+ GATED.
g. Quality claim chỉ với real model + ≥20 verified GT; mock = smoke.
h. Luật 200 dòng/lần; vượt cần Approved Exception.
```

---

> **Cập nhật playbook khi:**
> - Có bài học mới từ review (vd tuần W3 phát hiện anti-pattern mới → thêm vào §6).
> - Có rule mới được team chốt (vd Tier 1 kích hoạt → cập nhật §3.8).
> - Có loại prompt mới ngoài Drafting/Review (vd Benchmark Coordination → thêm loại C ở §1).
>
> **Review buddy:** Leader. Mọi sửa đổi playbook phải qua contract như mọi thay đổi quy ước khác.
