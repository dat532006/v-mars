# Fix Queue đã kiểm chứng — Plan32GB

> Chỉ chứa issue đã được xác nhận bằng code/runtime trong
> `Plan32GB_Codex_Findings_Verification.md`. Không chứa false positive, không chứa
> speculation, không chứa external blocker.
>
> **Quy tắc cho agent fix:** chỉ sửa những gì có trong file này. Mọi thứ nằm ở §6 là code
> **đang đúng** — đụng vào là gây hồi quy. Mỗi mục dưới đây đã có root cause, evidence và
> acceptance criteria testable; không cần review lại từ đầu.
>
> Mọi bản vá phải qua gate: `ruff check` + `ruff format --check backend/ scripts/` +
> `python -m compileall` + `pytest -q` (mốc hiện tại: **529 passed, 1 skipped, exit 0**).

---

# 1. Fix Queue Summary

| Fix Order | Finding ID | Sev | Component | Root Cause | Depends On |
|:--:|---|:--:|---|---|---|
| **FIX-1** | `P32-R01` | **P0** | AIC Operator UI + `/api/aic/export` | Không có liên kết nào giữa kết quả search và danh tính truy vấn ở cả 3 tầng | — |
| **FIX-2** | `P32-R04` + `NEW-01` + `NEW-02` | **P0** | `validate_submission.py`, `aic_pack_submission.py`, `/api/aic/export` | Đường nộp chính thức gọi validator yếu hơn validator nội bộ repo đã có | — |
| **FIX-3** | `P32-R02` | P1 | Frontend `src/aic/` | UI không có store tích luỹ reviewed ranking; API đã hỗ trợ batch | FIX-1, FIX-2 |
| **FIX-4** | `P32-R07` | P1 | `aic_models.py`, `submission.py`, `validate_submission.py` | `query_id` không được chuẩn hoá ở bất kỳ tầng nào | — |
| **FIX-5** | `P32-R03` (phần TRAKE) | P1 | `aic_models.py`, `aic_routes.py`, frontend | `QueryType` chỉ có `kis\|qa`; TRAKE chỉ tồn tại trên CLI | FIX-1 |
| **FIX-6** | `P32-R08` | P1 | `pipelines/embed_aic_keyframes.py` | Resume dựa trên existence; manifest dựng từ `pending` chứ không từ output thật | — |
| **FIX-7** | `P32-R09` | P1 | `AIC_Operator_Runbook.md` | Runbook mô tả một quy trình UI không tồn tại và chào một cổng không đạt được | FIX-1…FIX-5 |
| **FIX-8** | `P32-R05` | P2 | `backend/aic/query_embeddings.py` | Metadata (chứa ánh xạ row→query) không nằm trong phạm vi hash nào | — |
| **FIX-9** | `P32-R06` | P2 | `Plan32GB_Final_Report.md` | Câu kết §17 nâng một suy luận năng lực thành sự kiện đã chứng minh | — |
| **FIX-10** | `P32-R10` | P2 | `backend/api/aic_routes.py` | Mốc thời gian phân giải giây + `exist_ok=True` | — |
| **FIX-11** | `P32-R11` | P2 | `backend/api/aic_models.py` | Thiếu bound độ dài/số lượng trên các trường free-text và `arms` | FIX-4 |
| **FIX-12** | `P32-R12` | P2 | Data staging + runbook §8 | Không có ảnh keyframe local; review thị giác phụ thuộc mạng | — |
| **FIX-13** | `P32-R13` | P3 | `backend/aic/query_embeddings.py` | Publish 2 file rời, không atomic, không marker | FIX-8 |
| **FIX-14** | `P32-R14` | P3 | `pipelines/embed_aic_keyframes.py` | `mkdir` trước nhánh `plan_only`; ký tự `≈` không có `ensure_utf8_console()` | — |

**Tổng: 2 batch P0 · 5 P1 · 5 P2 · 2 P3** (phủ 14 finding Codex + 2 finding mới).

Đường tới nghiệm thu Plan32GB: **FIX-1 và FIX-2**. Các mục còn lại cần cho một đêm thi
vận hành trơn tru nhưng không chặn nghiệm thu.

---

# 2. P0

## FIX-1 — Khoá ranking vào một snapshot danh tính bất biến

**Finding ID:** `P32-R01` · **Verified severity:** P0 · **Status:** `CONFIRMED`

### Problem
Sau khi search `q104` và sắp lại danh sách, chỉ cần gõ `q105` vào ô query id — không
search lại — là export ra `submission/query-105-kis.csv` chứa đáp án của `q104`, và API
trả `upload_ready: true`.

### Root cause
Ba tầng đều thiếu liên kết search↔danh tính:

| File:line | Vấn đề |
|---|---|
| `frontend/src/aic/useOperatorRanking.ts:19` | nhận `queryId` nhưng chỉ dùng dựng `storageKey`; không effect nào reset `slots` khi `queryId` đổi |
| `frontend/src/aic/useOperatorRanking.ts:56-63` | effect persist có `storageKey` trong deps → đổi `queryId` khi `dirty` **ghi slots cũ vào key của query mới** |
| `frontend/src/aic/AicOperatorApp.tsx:92-122` | `runExport` ghép `queryId` hiện tại với `ranking.exportable` cũ; nút chỉ disable khi list rỗng (dòng 489) |
| `backend/api/aic_routes.py:264` | `/export` không có tham số nào biểu diễn "ranking thuộc lần search nào" |

### Evidence
```
[R01] status: 200
[R01] zip members: ['submission/query-105-kis.csv']
[R01] file body  : L23_V007,2348 | L23_V025,20375
[R01] validator_valid: True coverage_ok: True
```
(payload: ranking của q104 gửi dưới `query_id: "q105"`; qua `TestClient` trên
`backend.aic_app:app`)

### Fix scope
`frontend/src/aic/useOperatorRanking.ts` · `frontend/src/aic/AicOperatorApp.tsx` ·
`frontend/src/aic/types.ts` · `backend/api/aic_models.py` · `backend/api/aic_routes.py`

### Recommended approach
1. `/api/aic/search` trả thêm `snapshot_id`: hash của
   `query_id | query_type | query_vi | query_en | sorted(arms) | k | chunking` cộng hash
   artifact của các arm đã chạy.
2. `useOperatorRanking` lưu `snapshot_id` **cùng** `slots` (cả trong state lẫn trong
   localStorage payload). Nhận `snapshot_id` hiện tại làm tham số; khi lệch thì
   `slots` được đánh dấu `stale`.
3. Effect persist chỉ ghi khi `snapshot_id` của slots khớp `storageKey` đang dùng — chặn
   nhiễm bẩn chéo query.
4. `AicExportQuery` nhận `snapshot_id` bắt buộc. `/export` từ chối `422` khi
   `snapshot_id` không nhất quán với `query_id`/`type` trong payload.
5. UI: khi `stale`, disable nút export và hiện lý do rõ ("query id đã đổi — chạy lại
   Search"). Không tự động xoá slots (operator có thể chỉ gõ nhầm rồi sửa lại).

### Acceptance criteria
- [ ] Đổi `query_id`, `query_type` hoặc query text sau search → export **disabled**, UI
      nêu lý do.
- [ ] `POST /api/aic/export` với `snapshot_id` không khớp `query_id` → **HTTP 422**,
      không tạo thư mục/ZIP nào.
- [ ] Sắp lại q104 → gõ q105 → quay lại q104: q104 giữ đúng thứ tự đã sắp, và
      `localStorage['vmars.aic.ranking.q105']` **không tồn tại**.
- [ ] Reorder → reload → "restore saved" cùng một query: vẫn hoạt động như hiện tại.

### Regression tests
`tests/test_aic_service_api.py::test_export_preserves_the_reviewed_order`,
`::test_export_round_trip_is_upload_ready_when_complete`,
`::test_export_refuses_upload_ready_on_a_short_pack` · thêm test âm cho identity mismatch ·
`npm run lint` + `npx tsc -b` (đặc biệt `react-hooks/set-state-in-effect`, đã từng gãy ở
`FrameReviewPanel.tsx`).

---

## FIX-2 — Siết đường validator chính thức lên ngang validator nội bộ

**Finding ID:** `P32-R04` + `NEW-01` + `NEW-02` · **Verified severity:** P0 ·
**Status:** `CONFIRMED_WITH_CORRECTION` + 2 finding mới

### Problem
Ba lỗ hổng cùng một gốc: đường nộp bài chính thức chạy `validate_official_submission`,
một validator yếu hơn `validate_aic_ranked_csv` mà repo đã có sẵn.

| Sub | Triệu chứng |
|---|---|
| `R04` | Gói 90/100 query → `OK VALID`, exit **0** ở cả packer lẫn official validator |
| `NEW-01` | Đáp án Q&A **rỗng** → `upload_ready: true` qua `/api/aic/export` |
| `NEW-02` | Gói thiếu 10 query chỉ cảnh báo thiếu **1** — matcher dùng `endswith` |

### Root cause
| File:line | Vấn đề |
|---|---|
| `scripts/validate_submission.py:752-759` | missing coverage → `warnings`, không vào `errors`; nên `valid: True` |
| `scripts/validate_submission.py:754` | `q.endswith(s) or s.endswith(q)` → `"q91".endswith("1")` khớp file `query-1-kis.csv` |
| `scripts/validate_submission.py:680` | cùng heuristic cho kiểm type → sinh cả false error |
| `scripts/validate_submission.py:707-717` | Q&A chỉ kiểm số trường và độ dài ≤100, không kiểm rỗng |
| `scripts/aic_pack_submission.py:119-128` | `unanswered` → WARNING, `return 0` |
| `backend/aic/submission.py:186-190` | `_validate_official` không chặn `QAAnswer.answer` rỗng |
| `backend/api/aic_routes.py:315` | export chỉ gọi validator chính thức, bỏ qua bộ kiểm nội bộ mạnh hơn |

**Đối chiếu:** `validate_aic_ranked_csv:418-427` **đã** coi missing query là error, và
`:500-503` **đã** có `f"{qid}: empty qa answer"`. Logic cần có sẵn rồi — vấn đề là đường
official không dùng.

### Evidence
```
official_zip   valid=True  files=90  rows=9000  errors=0
official_zip   warnings=['1 manifest query id(s) have no file: q100']   ← thiếu thật 10
official_zip   -> CLI would sys.exit(0)
aic_ranked_csv valid=False errors=10 (missing-query=10) -> sys.exit(1)
```
```
q91: considered covered by stems ['1'] -> FALSE MATCH
…  q99: FALSE MATCH  ·  q100: correctly reported missing
```
```
[R03-qa] validator_valid: True | coverage_ok: True | UPLOAD_READY: True
[R03-qa] body: 'L01_V001,25,\r\nL01_V002,50,\r\n'
[R03-qa] same rows through validate_aic_ranked_csv -> valid: False
         errors: ['q201: empty qa answer', 'q201: empty qa answer']
```

### Fix scope
`scripts/validate_submission.py` · `scripts/aic_pack_submission.py` ·
`backend/aic/submission.py` · `backend/api/aic_routes.py` ·
`tests/test_aic_validate_submission.py` · `tests/test_aic_official_submission.py`

### Recommended approach
**Thứ tự bắt buộc: NEW-02 trước R04.** Nếu bật strict coverage trên matcher hỏng, gói
90/100 vẫn đi qua và bản vá P0 trở thành vô nghĩa.

1. **NEW-02** — thay heuristic bằng ánh xạ chính xác: dùng chính
   `backend.aic.submission.official_filename(qid, type)` để sinh tên kỳ vọng cho từng
   manifest entry, rồi so tập tên. File không thuộc manifest → error riêng
   ("file not in manifest"), không đem so type với entry ngẫu nhiên.
2. **R04** — thêm `--require-complete` (mặc định **bật** cho `official_zip` khi có
   `--query-manifest`) đưa missing coverage vào `errors`; giữ `--allow-partial` tường minh
   cho debug. `aic_pack_submission.py`: `unanswered` → `return 2` trừ khi có
   `--allow-partial`.
3. **NEW-01** — port check Q&A rỗng: thêm vào `validate_official_submission` (trường thứ 3
   rỗng/khoảng trắng → error) **và** vào `_validate_official` để nó fail trước khi ghi
   bytes. Frontend: disable export khi `queryType === "qa" && !answerText.trim()`.

### Acceptance criteria
- [ ] Gói 90/100 → `validate_submission.py --format official_zip --query-manifest …`
      liệt kê đủ **10** query thiếu, `valid: False`, **exit 1**.
- [ ] `aic_pack_submission.py` trên cùng đầu vào → **exit != 0** khi không có
      `--allow-partial`.
- [ ] `manifest={'q101': qa}` + file `query-1-kis.csv` → không sinh type error cho `q101`;
      sinh lỗi "file không thuộc manifest".
- [ ] `POST /api/aic/export` với bất kỳ dòng Q&A `answer_text` rỗng → **HTTP 422**, không
      tạo ZIP.
- [ ] Gói đủ 100 query hợp lệ vẫn `valid: True`, exit 0, và ZIP giữ hash
      `8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3` (byte-reproducible).

### Regression tests
`tests/test_aic_validate_submission.py`, `tests/test_aic_validate_prequal.py`,
`tests/test_aic_validate_manifest.py`, `tests/test_aic_official_submission.py`,
`tests/test_aic_submission_pipeline.py`, `tests/test_aic_qa_flow.py` · thêm fixture âm
90/100 và fixture Q&A rỗng · chạy lại cổng đếm file thủ công runbook §5 để xác nhận nó
vẫn khớp kết quả validator mới.

---

# 3. P1

## FIX-3 — Assembler gom reviewed ranking thành một gói

**Finding ID:** `P32-R02` · P1 · `CONFIRMED_WITH_CORRECTION` · **Depends on:** FIX-1, FIX-2

**Problem.** UI chỉ export query đang mở (`AicOperatorApp.tsx:97-108` gửi mảng một phần
tử). Không có đường nào từ review trong UI tới gói đủ 100 query.

**⚠️ Correction quan trọng.** Codex viết "UI/**API** export chỉ query hiện tại". **Vế API
sai** — `AicExportRequest.queries` là `list[AicExportQuery]` và server pack N query trong
một lời gọi (đo được: 3 query, 9 row, `upload_ready: True`). **Không sửa backend.** Toàn
bộ công việc ở frontend.

**Fix scope.** `frontend/src/aic/` (store mới + màn hình batch) ·
`frontend/src/aic/AicOperatorApp.tsx`

**Recommended approach.** Một store có version schema, khoá theo `snapshot_id` của FIX-1,
lưu mọi reviewed ranking. Màn hình batch liệt kê manifest query nào đã duyệt / chưa duyệt /
stale. Một nút "Assemble all" gửi **một** lời gọi `/export` với toàn bộ query và
`require_complete: true`.

**Acceptance criteria.**
- [ ] Duyệt N query rồi "Assemble all" → một ZIP chứa N file, `total_rows` khớp.
- [ ] Đủ 100/100 query → `upload_ready: true`; thiếu bất kỳ query nào → `false` và
      UI liệt kê query thiếu.
- [ ] Reviewed ranking sống sót qua reload trình duyệt.

**Regression tests.** Export một query vẫn hoạt động · `npm run lint` + `tsc -b`.

---

## FIX-4 — Chuẩn hoá `query_id` một lần, dùng ở mọi tầng

**Finding ID:** `P32-R07` · P1 · `CONFIRMED`

**Problem.** Hai hệ quả từ cùng một gốc:
* `query_id = "safe/../../../../outside"` → ghi file **ngoài** thư mục export (với
  `EXPORT_ROOT = runs` thì rơi vào repo root).
* `query_id = "q104 "` (thừa dấu cách) → `query-q104 -kis.csv`, **sai chuẩn official**, mà
  `OFFICIAL_NAME_RE` dùng `.+` nên validator vẫn nhận. Đây là kịch bản có xác suất cao hơn.

**Root cause.** `backend/aic/submission.py:152-154` — không trích được chữ số cuối thì
dùng nguyên văn `query_id` làm stem. `backend/api/aic_models.py:113` — `query_id: str`
trần. `submission.py:222` — `target` không containment-check.
`scripts/validate_submission.py:523` — regex quá lỏng.

**Evidence.**
```
official_filename('q104 ')  = 'query-q104 -kis.csv'      ← sai chuẩn, validator nhận
official_filename('q-104b') = 'query-q-104b-kis.csv'     ← sai chuẩn, validator nhận
[R07] ESCAPED EXPORT_ROOT; with shipped EXPORT_ROOT -> C:\…\AI Challenge\pwned-kis.csv
```

**Fix scope.** `backend/api/aic_models.py` · `backend/aic/submission.py` ·
`scripts/validate_submission.py`

**Recommended approach.** Một regex chuẩn tắc duy nhất (ví dụ `^[A-Za-z]?\d{1,4}$`) áp ở
Pydantic cho mọi `query_id`. `official_filename` **raise** thay vì fallback nguyên văn.
`export_answers_aic_official` resolve `target` và containment-check với `submission_dir`.
Siết `OFFICIAL_NAME_RE` thành `^query-(\d+)-(kis|qa|trake)\.csv$`.

**Acceptance criteria.**
- [ ] `query_id` chứa `/`, `\`, `..`, khoảng trắng, hoặc không có chữ số cuối → HTTP 422,
      **không file nào được ghi**.
- [ ] `official_filename('q104 ')` → raise.
- [ ] Validator từ chối `query-q104 -kis.csv`.
- [ ] `q101…q200` hiện hành vẫn sinh đúng `query-<N>-<type>.csv`.

**Regression tests.** `tests/test_aic_official_submission.py`,
`tests/test_aic_submission.py`, `tests/test_aic_validate_submission.py`.

---

## FIX-5 — Đưa TRAKE lên Operator UI/API

**Finding ID:** `P32-R03` (phần TRAKE) · P1 · `PARTIALLY_CONFIRMED` · **Depends on:** FIX-1

**Problem.** `grep -rn "trake" backend/api/ backend/aic_app.py frontend/src/` → **rỗng**.
`QueryType = Literal["kis", "qa"]` nên cả `/search` lẫn `/export` không biểu diễn được
TRAKE. Operator phải rời UI cho một trong ba loại task chính thức.

**⚠️ Correction quan trọng.** Codex viết "required production path không chạy". **Quá
mạnh.** Chuỗi TRAKE trên CLI tồn tại đầy đủ và có test: `scripts/aic_trake.py` →
`backend/aic/trake.py` → ranked CSV → `aic_pack_submission.py` (`rows_to_answers` xử lý
`trake`, dòng 73-77) → `export_answers_aic_official` (`TrakeAnswer` hỗ trợ) → validator
kiểm `n_events`. **19 test** trong `tests/test_aic_trake.py`, cộng
`test_aic_trake_pipeline.py` / `test_aic_trake_ranking.py`. **Không viết lại logic TRAKE** —
chỉ nối nó vào API/UI.

**Fix scope.** `backend/api/aic_models.py` (`QueryType` + `n_events`) ·
`backend/api/aic_routes.py` · `frontend/src/aic/` (màn hình duyệt tuple)

**Recommended approach.** Mở rộng `QueryType` thành `kis|qa|trake`; `/search` nhận
`n_events` và gọi đường tuple ranking sẵn có; UI hiện mỗi ứng viên là một tuple frame với
cardinality được kiểm tại chỗ; `/export` dựng `TrakeAnswer` và từ chối khi số frame khác
`n_events` trong manifest.

**Acceptance criteria.**
- [ ] E2E một query TRAKE: search → duyệt tuple → export → ZIP chứa
      `query-<N>-trake.csv` với đúng `n_events` frame mỗi dòng.
- [ ] Tuple sai cardinality → HTTP 422, không tạo ZIP.
- [ ] `AicResultItem.frame_id` không còn ép `int` mù (`aic_routes.py:135-141` hiện raise
      500 cho frame_id dạng tuple).

**Regression tests.** Toàn bộ test TRAKE hiện có phải giữ nguyên hành vi CLI · KIS/Q&A
qua API không đổi.

---

## FIX-6 — Resume T5: verify file cũ, manifest dựng từ output thật

**Finding ID:** `P32-R08` · P1 · `CONFIRMED`

**Problem.** Ba lỗi trên đường resume của phiên GPU trả tiền:
1. File `.npy` hỏng (sai shape/dtype) vẫn được coi là xong, không re-encode.
2. Manifest chỉ liệt kê `pending` của lần chạy này, bỏ qua file từ lần trước.
3. `pending` rỗng → `return` trước khi viết manifest (đúng lần chạy cần audit nhất).

**Root cause.** `pipelines/embed_aic_keyframes.py:167` (lọc bằng `.exists()`),
`:272-275` (early return), và `write_output_manifest` nhận `pending` chứ không quét
`out_dir`.

**Evidence.**
```
files on disk       : ['V0.npy', 'V1.npy']
manifest n_files    : 1  -> ['V1.npy']
manifest total_bytes: 4736  vs real 11776
after corrupting V0.npy (shape (1,7) float32): pending = []  -> corrupt file skipped
```

**Fix scope.** `pipelines/embed_aic_keyframes.py` · `tests/test_aic_embed_sharding.py`

**Recommended approach.** `_pending_videos` đọc header `.npy`
(`np.lib.format.read_magic` + `read_array_header`) và so `shape[0] == len(video)`,
`shape[1] == dim`, `dtype == float16`; lệch thì coi như pending.
`write_output_manifest` quét toàn bộ `out_dir/*.npy` thuộc shard. Viết manifest cả khi
`pending` rỗng.

**Acceptance criteria.**
- [ ] `V0.npy` hợp lệ + `V1.npy` mới → manifest liệt kê **cả hai**, `total_bytes` khớp
      tổng thật trên đĩa.
- [ ] `V0.npy` sai shape → `V0` xuất hiện lại trong `pending`.
- [ ] Zero pending → vẫn ghi manifest đầy đủ, exit 0.

**Regression tests.** 15 test trong `tests/test_aic_embed_sharding.py`. **Lưu ý:**
`test_manifest_skips_a_video_that_never_got_written` hiện đang khoá đúng hành vi thiếu sót
này — phải cập nhật ngữ nghĩa của nó cùng bản vá, không xoá.

---

## FIX-7 — Viết lại runbook theo quy trình thật

**Finding ID:** `P32-R09` · P1 · `PARTIALLY_CONFIRMED` · **Depends on:** FIX-1…FIX-5

**Problem — 4 thiếu sót đã xác nhận trong `AIC_Operator_Runbook.md`:**
1. §3–§4 chỉ mô tả duyệt/xuất **từng query**; không có bước gom thành gói.
2. **Checklist tự mâu thuẫn:** dòng 213 chấp nhận `upload_ready: true (UI)` làm cổng, nhưng
   UI chỉ export một query nên với manifest 100 query thì `coverage_ok` luôn `false` —
   cổng đó **không bao giờ đạt được**.
3. Không có workflow TRAKE dù checklist dòng 217 đòi kiểm `n_events`; Q&A chỉ có một ô text.
4. §8 chỉ đường CLI khi mất UI, mà đường đó sinh lại thứ tự máy — xoá sạch công người
   duyệt. Không hướng dẫn bảo toàn.

**⚠️ Correction quan trọng.** Codex viết runbook "thiếu playbook cho model/corpus load
fail, arm thiếu result". **Sai** — §8 "Các chế độ suy giảm" đã có 5 dòng: arm `load_error`,
so400m không nạp, objects integrity fail, mất bản dịch, mất UI, mỗi dòng kèm mốc điểm.
**Không viết lại §8**, chỉ bổ sung. Cũng đã đối chiếu argparse: **mọi lệnh trong runbook
đều đúng cú pháp** — không sửa lệnh.

**Fix scope.** `docs/Reports/AIC_Operator_Runbook.md`

**Recommended approach.** Thêm mục "gom gói" mô tả assembler của FIX-3. Sửa checklist dòng
213 cho khớp quy trình thật. Thêm playbook TRAKE và Q&A. Bổ sung §8 sáu dòng còn thiếu:
mất reviewed state, UI/export identity mismatch, Q&A rỗng, TRAKE sai cardinality, mất
mạng, máy chính chết. Sau đó **diễn tập bởi một người khác** và lưu transcript.

**Acceptance criteria.**
- [ ] Một người không viết code đi hết KIS + Q&A + TRAKE tới `upload_ready: true` mà không
      hỏi developer.
- [ ] Không mục nào trong checklist tham chiếu một cổng không đạt được.
- [ ] Transcript diễn tập được lưu làm evidence.

---

# 4. P2

## FIX-8 — Toàn vẹn ngữ nghĩa của artifact query embedding
`P32-R05` · **`Codex P1 → Verified P2`** · `CONFIRMED`

**Vì sao hạ P2:** chưa có consumer runtime. `scripts/aic_search.py` không có
`--query-embedding-file` (docstring `query_embeddings.py:30-32` ghi rõ đó là Plan4GB U6).
**Phải xong trước khi U6 lên**, không chặn nghiệm thu Plan32GB.

**Problem.** `features_sha256` chỉ băm `.npy`. Metadata — nơi chứa `query_ids`, tức toàn
bộ ánh xạ row→query — không được bảo vệ. `dtype` ghi ra nhưng không bao giờ đọc lại.

**Evidence.** Đổi chỗ `q101`/`q102` trong meta + đổi `dtype` thành `float16`, giữ nguyên
`.npy`: `load_query_embeddings` + `require_space` + `require_source` + `require_covers`
đều pass; `vector_for("q101")` trả về **row của query khác**.

**Fix scope.** `backend/aic/query_embeddings.py` · `tests/test_aic_query_embeddings.py`

**Approach.** Băm metadata chuẩn hoá (JSON canonical, loại trừ chính trường hash) thành
`bundle_sha256`. Khi load: đối chiếu `query_ids` với `source_file` theo đúng thứ tự,
kiểm uniqueness + exact coverage, so `meta["dtype"]` với `vectors.dtype` **trước** khi
`astype`.

**Acceptance.** Đổi chỗ 2 id → `QueryEmbeddingError`. Sửa `dtype` → `QueryEmbeddingError`.
Thêm/bớt id → `QueryEmbeddingError`. Hai pack thật vẫn qua
`aic_verify_precompute.py --skip-online`.

---

## FIX-9 — Sửa câu overclaim §17 của Final Report
`P32-R06` · **`Codex P1 → Verified P2`** · `CONFIRMED_WITH_CORRECTION`

**Problem.** `Plan32GB_Final_Report.md:870-871` liệt kê "một máy 4 GB tái lập được trọn vẹn
0.5240" vào mục **"Cái đã chứng minh được"**. Không có máy 4 GB nào chạy, và consumer path
cố ý chưa cài.

**⚠️ Correction.** Codex nói report "mâu thuẫn". Thực tế nó ghi đúng ở **ba chỗ**:
dòng 18 (`WAITING_EXTERNAL`), dòng 82 (`CLI phía tiêu thụ = Plan4GB U6`), và §5.6
(`T2 CROSS-MACHINE ACCEPTANCE: WAITING_EXTERNAL`). Chỉ **một câu ở §17** nâng suy luận
năng lực thành sự kiện. Sửa câu đó, không viết lại section.

**Fix scope.** `docs/Reports/Plan32GB_Final_Report.md` §17 (và làm rõ câu §5.3 dòng 277-278
là suy luận năng lực, không phải phép đo cross-machine).

**Acceptance.** Không câu nào trong report khẳng định một máy 4 GB **đã** tái lập 0.5240;
diễn đạt đúng là "vector cache đủ để tái lập 0.5240 mà không cần tower so400m — đã chứng
minh trên máy này; nghiệm thu trên máy 4 GB thật vẫn `WAITING_EXTERNAL`".

---

## FIX-10 — Thư mục export duy nhất, không ghi đè
`P32-R10` · P2 · `CONFIRMED`

**Problem.** `aic_routes.py:281-284` — mốc thời gian phân giải giây + `exist_ok=True` +
tên file cố định. Hai export cùng giây cùng label dùng chung thư mục.

**Evidence.** Hai lượt → cùng `out_dir`; `reviewed_ranked.csv` của A bị ghi đè bằng dữ
liệu của B; **`zip_sha256` trả về cho A (`39fa0e09…`) không còn khớp bytes tại `zip_path`
của A (`ee37a7ea…`)** — làm hỏng đúng quy trình "hash rồi upload đúng file đó" ở runbook §6.

**Fix scope.** `backend/api/aic_routes.py` · `tests/test_aic_service_api.py`

**Approach.** `mkdir(exist_ok=False)` với thành phần duy nhất (`uuid4().hex[:8]` hoặc
micro-giây); trùng thì thử lại. Ghi `export_manifest.json` cuối cùng như commit marker.

**Acceptance.** Hai export liên tiếp → hai `out_dir` khác nhau; không ghi đè file có sẵn;
`zip_sha256` luôn khớp `Get-FileHash` của `zip_path` sau đó.

---

## FIX-11 — Bound input và chi phí request
`P32-R11` · P2 · `PARTIALLY_CONFIRMED` · **Depends on:** FIX-4

**Problem (đo được).** `query_vi` 1 MB → 200. `k = 1_000_000_000` → 200. `query_id` 100k
ký tự → 200. **5000 tên arm trùng lặp → 200 và thực thi 5000 lần** — với corpus thật là
~50 phút chiếm trọn một worker, tức treo UI vận hành.

**⚠️ Correction.** Bỏ sub-claim "exception detail lộ local path". API bind `127.0.0.1`,
CORS `localhost:5173`, người đọc là chủ máy. Đường dẫn corpus trong thông báo lỗi là thứ
operator **cần** thấy. **Không normalize error message.**

**Fix scope.** `backend/api/aic_models.py`

**Approach.** `max_length` cho `query_vi`/`query_en` (ví dụ 4000), `query_id` theo regex
của FIX-4, `k` bound `1..60` (khớp UI), `arms` dedupe + giới hạn theo số arm đã cấu hình.

**Acceptance.** Query quá dài → 422. `k` ngoài `[1,60]` → 422. `arms` trùng lặp → dedupe,
không chạy lại. Đường hợp lệ hiện tại không đổi hành vi.

---

## FIX-12 — Fallback thị giác khi offline
`P32-R12` · P2 · `PARTIALLY_CONFIRMED`

**Problem.** `data/keyframes` không tồn tại → `keyframe_available` luôn `false` → review
thị giác phụ thuộc hoàn toàn ảnh thumbnail YouTube + deep link. Mất mạng là mất khả năng
nhìn khung hình. §8 runbook không có dòng nào cho mất mạng.

**⚠️ Correction.** Bỏ phần "UI hiện trạng thái degraded rõ" — **đã có**:
`FrameReviewPanel.tsx:104-111` hiện banner hổ phách kèm đường dẫn kỳ vọng, và code đã rẽ
nhánh theo `keyframe_available` để tự dùng ảnh local khi có. **Không sửa component đó.**

**Fix scope.** Staging dữ liệu (ngoài code) · `AIC_Operator_Runbook.md` §8 · tuỳ chọn:
route phục vụ ảnh local trong `aic_routes.py`.

**Approach.** Chuẩn bị bộ keyframe/thumbnail local kèm manifest toàn vẹn trước đêm thi;
thêm một dòng "mất mạng" vào §8. Bản chất là **thiếu dữ liệu** (cùng họ
`BLOCKED_BY_KEYFRAMES` của T6), không phải khiếm khuyết implementation.

**Acceptance.** Ngắt mạng → operator vẫn xem được khung hình ứng viên; hoặc, nếu chấp nhận
rủi ro, §8 ghi rõ đây là chế độ suy giảm đã biết và cách xử lý.

---

# 5. P3

## FIX-13 — Publish artifact query embedding theo bundle atomic
`P32-R13` · **`Codex P2 → Verified P3`** · `CONFIRMED_WITH_CORRECTION` · **Depends on:** FIX-8

**Phần đúng.** `save_query_embeddings:167-187` ghi `.npy` rồi `.meta.json` — hai thao tác
rời, không temp dir, không atomic rename, không marker, dù repo đã có
`backend/aic/atomic_io.py`.

**⚠️ Correction — vì sao hạ P3.** Tác động Codex nêu ("consumer thấy pack nửa hoàn tất")
**không xảy ra**. Cả ba điểm gián đoạn đều bị từ chối: thiếu meta → `QueryEmbeddingError`;
meta cũ → sha mismatch; meta cụt → bị chặn. Residual duy nhất: meta cụt ném
`json.JSONDecodeError` chứ không phải `QueryEmbeddingError`, nên caller bắt theo contract
để lọt exception.

**Fix scope.** `backend/aic/query_embeddings.py`

**Approach.** Ghi bundle vào temp dir rồi `os.replace` từng file, hoặc thêm `_COMPLETE`
marker ghi cuối cùng. Bọc `json.loads` để ném `QueryEmbeddingError`.

**Acceptance.** Mọi điểm gián đoạn → loader ném `QueryEmbeddingError` (đúng type của
contract), không bao giờ ném exception thô.

---

## FIX-14 — `--plan-only` không được ghi gì; console ASCII-safe
`P32-R14` · P3 · `CONFIRMED_WITH_CORRECTION`

**Phần đúng.** `embed_aic_keyframes.py:266` — `out_dir.mkdir(parents=True, exist_ok=True)`
chạy **trước** khi kiểm `args.plan_only` (dòng 283). Chạy xong in "nothing written" nhưng
vẫn để lại một thư mục rỗng.

**⚠️ Correction — root cause thật của phần console.** Codex nói chỉ cần thiếu
`PYTHONUTF8=1`. **Không đúng trên interpreter này** — bỏ `PYTHONUTF8` +
`PYTHONIOENCODING=cp1252` cho **exit 0**. Chỉ tắt hẳn UTF-8 mode mới tái lập:
```
$ python -X utf8=0 pipelines/embed_aic_keyframes.py --plan-only …
UnicodeEncodeError: 'charmap' codec can't encode character '\u2248' in position 38
EXIT=1
```
Nguyên nhân: dòng 287/289-291 dùng `≈` và module **không** gọi `ensure_utf8_console()` như
`scripts/validate_submission.py` vẫn làm.

**Fix scope.** `pipelines/embed_aic_keyframes.py`

**Approach.** Chuyển `mkdir` xuống sau nhánh `plan_only`. Gọi
`backend.aic.console.ensure_utf8_console()` hoặc thay `≈` bằng `~`.

**Acceptance.** `--plan-only` không tạo thư mục nào. Chạy được với `-X utf8=0`, exit 0.

---

# 6. Explicitly Excluded From Fix

**Agent fix KHÔNG được đụng vào những mục dưới đây.** Đây là code đang đúng hoặc việc nằm
ngoài phạm vi.

## 6.1 Sub-claim bị bác bỏ — code đang đúng

| # | Đừng sửa | Vì sao |
|---|---|---|
| 1 | `AicExportRequest` / route `/export` cho "chỉ hỗ trợ một query" | Đã hỗ trợ `list[AicExportQuery]`; đo được 3 query/1 lời gọi, `upload_ready: True`. FIX-3 chỉ động frontend |
| 2 | `validate_aic_ranked_csv` cho coverage | Đã fail-closed: `:418-427` append **error**, exit 1. FIX-2 chỉ động `validate_official_submission` + packer |
| 3 | Cơ chế "một answer Q&A cho mọi dòng" | Đúng format: một câu hỏi ⇒ một đáp án, 100 frame bằng chứng. Cái cần thêm là **cổng chặn rỗng** (FIX-2), không phải per-row answer |
| 4 | `backend/aic/trake.py`, `scripts/aic_trake.py`, packer/validator TRAKE | Chuỗi CLI đầy đủ, 19 test. FIX-5 chỉ **nối** vào API/UI, không viết lại |
| 5 | §8 "Các chế độ suy giảm" của runbook | Đã có 5 chế độ kèm mốc điểm. FIX-7 **bổ sung**, không viết lại |
| 6 | Thông báo lỗi / `load_errors` trong `service.py` | API localhost-only, người đọc là chủ máy; path trong lỗi là thứ operator cần |
| 7 | `FrameReviewPanel.tsx` banner "No local keyframe" | Đã hiện trạng thái degraded rõ và đã gating theo `keyframe_available` |
| 8 | Loader `query_embeddings` cho "pack nửa hoàn tất" | Đã fail-closed ở cả 3 điểm gián đoạn. Chỉ sửa **error type** (FIX-13) |
| 9 | Mọi lệnh trong `AIC_Operator_Runbook.md` | Đã đối chiếu argparse — tất cả đúng cú pháp |
| 10 | `backend/app.py`, `backend/api/routes.py`, `backend/api/models.py`, `schema.sql` | Không đổi so với HEAD; không gì import AIC vào generic app. Generic W1–W4 nằm ngoài phạm vi |

## 6.2 External blocker — không phải bug, không fix được ở đây

| Hạng mục | Chặn | Cần gì |
|---|---|---|
| Không có máy 4 GB | Đóng hoàn toàn T2 / FIX-9 | Máy 4 GB thật chạy fusion không nạp so400m/VinAI, sau Plan4GB U6 |
| Nguồn chính thức AIC 2026 chưa có | Xác nhận `query-<N>-<type>.csv`, layout ZIP, ánh xạ số query, portal | Tài liệu 2026 hoặc phase nộp thử. **Không nâng luật 2025 thành 2026** |
| Không có GPU / keyframes BTC | Nghiệm thu T5 (throughput, crash/restart) và T6 | Một phiên GPU có ảnh keyframe |
| Portal BTC chưa mở | Mọi rehearsal upload thật | Phase mở **và** uỷ quyền rõ ràng của người dùng |

## 6.3 Stale / duplicate

Không có finding stale (không file nào bị sửa sau vòng review Codex — chứng minh bằng
mtime ở `Plan32GB_Codex_Findings_Verification.md` §2.1).

Không có duplicate cần loại. `R04` + `NEW-01` + `NEW-02` chia chung root cause và đã được
gộp **có chủ đích** thành FIX-2 — không tách chúng ra sửa lẻ, vì bản vá coverage dựng trên
matcher hỏng của `NEW-02` sẽ vô hiệu.
