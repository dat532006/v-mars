# Kiểm chứng độc lập findings của Codex — Plan32GB

> Vòng kiểm chứng thứ hai. Đối tượng: `docs/Reports/Plan32GB_Review_Report.md` (Codex).
> Đây là **verification-only**: không sửa một dòng source, test, config, report cũ hay
> artifact nào. Mọi kết luận dưới đây đến từ code hiện tại và probe runtime chạy trong
> phiên này, không từ việc đọc lại kết luận của Codex hay của
> `Plan32GB_Final_Report.md`.

---

# 1. Kết luận tổng quan

**Verdict: `CODEX_REVIEW_MOSTLY_VALID`.**

Codex không dựng ra finding giả. Cả 14 finding đều trỏ vào một khiếm khuyết có thật —
**không có finding nào bị bác bỏ hoàn toàn**. Baseline Codex khai báo (HEAD, Python,
số test) tái lập chính xác đến từng con số, nên các bằng chứng runtime nó đưa ra là
đáng tin về mặt môi trường.

Điểm yếu của review vòng 1 nằm ở **độ chính xác của phạm vi**, không ở việc có/không có lỗi:
tám sub-claim bị bác bỏ vì Codex quy lỗi cho nhầm module, phóng đại phạm vi, hoặc mô tả
một tác động mà code thật đã chặn. Nếu một agent fix cứ theo nguyên văn Codex mà sửa, nó
sẽ sửa nhầm chỗ ở R02 (API vốn đã hỗ trợ batch), R04 (`validate_aic_ranked_csv` vốn đã
fail-closed) và R09 (§8 runbook vốn đã có playbook suy giảm).

| Trạng thái | Số lượng | ID |
|---|---:|---|
| `CONFIRMED` | 5 | R01, R05, R07, R08, R10 |
| `CONFIRMED_WITH_CORRECTION` | 5 | R02, R04, R06, R13, R14 |
| `PARTIALLY_CONFIRMED` | 4 | R03, R09, R11, R12 |
| `REJECTED_FALSE_POSITIVE` | 0 (mức finding) · 8 sub-claim | xem §6 |
| `UNVERIFIED` | 0 | — |
| `STALE_ALREADY_FIXED` | 0 | — |
| `DUPLICATE` | 0 | — |

**Sai severity: 4/14.** R02 `P0 → P1`, R04 `P1 → P0`, R05 `P1 → P2`, R06 `P1 → P2`,
R13 `P2 → P3`. Đáng chú ý nhất là R04: Codex hạ nó xuống P1 vì runbook có cổng đếm file
thủ công, nhưng nó rơi đúng vào định nghĩa P0 ("thiếu query nhưng submission vẫn được coi
safe") và nằm trên đường CLI — hiện là đường **duy nhất** tạo được gói đủ 100 query.

**Hai lỗi mới, cả hai đều nghiêm trọng hơn finding gần nhất của Codex** (§10):

* `NEW-01` (P0): đáp án Q&A **rỗng** đi qua `/api/aic/export` và được đóng dấu
  `upload_ready: true`. Validator nội bộ bắt được lỗi này; validator mà đường export gọi
  thì không.
* `NEW-02` (P1): cổng coverage của `validate_official_submission` khớp
  manifest↔filename bằng heuristic `endswith`. Gói thiếu 10 query chỉ cảnh báo thiếu **1**.
  Bản vá coverage cho R04 nếu dựng trên matcher này sẽ vẫn cho gói 90/100 đi qua.

**Cần fix pass tiếp theo: CÓ, bắt buộc.** 3 hạng mục P0 (gộp thành 2 batch), 5 P1, 5 P2,
2 P3 — chi tiết tại `Plan32GB_Verified_Fix_Queue.md`.

---

# 2. Review Baseline

| Thuộc tính | Giá trị đo trong phiên này |
|---|---|
| Branch | `Cuong/vi-query-reembed-netcafe` |
| Current HEAD | `5d16efed16e26b01c9be0455e70c85011ea2f2d1` |
| HEAD Codex đã review | `5d16efed16e26b01c9be0455e70c85011ea2f2d1` |
| Code drift | **KHÔNG** — xem chứng minh bên dưới |
| Python | `C:\Users\Admin\Code\AI Challenge\.venv\Scripts\python.exe`, `3.14.2` |
| OS | Windows 11, `10.0.26200` |
| Working tree | 5 tracked file modified + implementation untracked (giống mô tả của Codex) |
| GPU / máy 4 GB / portal BTC | không có (như Codex) |

## 2.1 Chứng minh không có drift

Codex review một dirty working tree, nên so HEAD là chưa đủ. Đối chiếu mtime của toàn bộ
file implementation với mtime của chính report Codex:

```
docs/Reports/Plan32GB_Review_Report.md   2026-08-10 00:18:43
backend/api/aic_routes.py                2026-08-09 21:04:51   (muộn nhất trong nhóm backend)
tests/test_aic_embed_sharding.py         2026-08-09 21:14:11   (muộn nhất toàn bộ)
frontend/src/aic/components/*.tsx        2026-08-09 20:08:15
docs/Reports/Plan32GB_Final_Report.md    2026-08-09 22:47:22
```

Mọi file đều cũ hơn report Codex ít nhất **64 phút**. Không file nào bị sửa sau vòng
review 1, nên không có finding nào có thể bị bác bỏ bằng code sửa sau. Không có
`CODE_DRIFT_AFTER_CODEX_REVIEW`.

## 2.2 Kiểm chứng chéo môi trường Codex

Ba con số Codex khai báo được tái lập độc lập, khớp tuyệt đối: HEAD, Python `3.14.2`, và
full suite `529 passed / 1 skipped / 1 warning / 2 subtests / exit 0`. Điều này không
chứng minh finding nào đúng, nhưng loại bỏ giả thuyết "Codex đo trên môi trường khác".

## 2.3 Cách kiểm chứng

Năm nhóm probe runtime, đều chạy bằng project interpreter với `PYTHONUTF8=1`, ghi vào
thư mục tạm ngoài repo:

| Probe | Phủ finding | Cơ chế |
|---|---|---|
| A | R04, R05, R07, R08 | gọi trực tiếp `validate_*`, `export_answers_aic_official`, `load_query_embeddings`, `_pending_videos` |
| B | R01, R02, R07, R10, R11 | `TestClient(backend.aic_app.app)` + stub service của `tests/test_aic_service_api.py` (không nạp model thật) |
| C | R13, R14 | 3 điểm gián đoạn của writer artifact; `--plan-only` qua `subprocess` |
| D | `NEW-01` | export Q&A answer rỗng qua HTTP |
| E | `NEW-02` | tái dựng matcher manifest↔filename |

Không chạy lại full benchmark, full re-embed hay ma trận T3 — không finding nào cần chúng
để phân xử.

---

# 3. Ma trận kiểm chứng

| Codex ID | Codex sev | Verified status | Verified sev | Kết luận ngắn |
|---|:--:|---|:--:|---|
| `P32-R01` | P0 | `CONFIRMED` | **P0** | Đúng, và nặng hơn: backend đóng dấu `upload_ready: true` cho ranking lệch query_id |
| `P32-R02` | P0 | `CONFIRMED_WITH_CORRECTION` | **P1** | Khoảng trống chỉ ở UI. API đã pack N query, `upload_ready: true` |
| `P32-R03` | P0 | `PARTIALLY_CONFIRMED` | **P0** | TRAKE vắng ở UI: đúng (nhưng CLI đủ, 19 test). "Q&A lặp một answer" không phải lỗi. Lỗi thật là cổng answer rỗng → `NEW-01` |
| `P32-R04` | P1 | `CONFIRMED_WITH_CORRECTION` | **P0** | Fail-open chỉ ở `official_zip` + packer. `validate_aic_ranked_csv` fail-closed |
| `P32-R05` | P1 | `CONFIRMED` | **P2** | Đúng nguyên văn, có chứng minh row bị remap. Chưa có consumer runtime nên hạ P2 |
| `P32-R06` | P1 | `CONFIRMED_WITH_CORRECTION` | **P2** | Overclaim khu trú ở §17; §2/§5.6 của report ghi đúng `WAITING_EXTERNAL` |
| `P32-R07` | P1 | `CONFIRMED` | **P1** | Thoát thư mục: đúng. Rủi ro lớn hơn Codex nêu: query_id không có chữ số cuối sinh filename sai chuẩn mà validator vẫn nhận |
| `P32-R08` | P1 | `CONFIRMED` | **P1** | Đúng cả hai vế; thêm: file hỏng bị skip, zero-pending return trước manifest |
| `P32-R09` | P1 | `PARTIALLY_CONFIRMED` | **P1** | Thiếu batch assembly/TRAKE/recovery: đúng. "Thiếu playbook load fail": sai, §8 có |
| `P32-R10` | P2 | `CONFIRMED` | **P2** | Đúng; thêm: `zip_sha256` trả về cho lượt A không còn khớp bytes tại `zip_path` |
| `P32-R11` | P2 | `PARTIALLY_CONFIRMED` | **P2** | Thiếu bound: đúng (1 MB query, `k=1e9`, 5000 arm). "Lộ local path": bác bỏ |
| `P32-R12` | P2 | `PARTIALLY_CONFIRMED` | **P2** | Không có keyframe local: đúng. "UI không hiện trạng thái degraded": sai, có banner |
| `P32-R13` | P2 | `CONFIRMED_WITH_CORRECTION` | **P3** | Không atomic: đúng. "Consumer thấy pack nửa hoàn tất": sai, cả 3 điểm gián đoạn đều fail-closed |
| `P32-R14` | P3 | `CONFIRMED_WITH_CORRECTION` | **P3** | Tạo dir: đúng. Crash encoding cần `-X utf8=0`, không phải chỉ thiếu `PYTHONUTF8` |
| `NEW-01` | — | `NEW` | **P0** | Q&A answer rỗng → `upload_ready: true` |
| `NEW-02` | — | `NEW` | **P1** | Matcher coverage dùng `endswith` → báo thiếu 1/10 query |

---

# 4. Findings được xác nhận

## P32-R01 — Ranking không khóa với snapshot tìm kiếm

**Codex claim.** Đổi `query_id`/`query_type`/query text mà không search lại thì UI vẫn giữ
slots cũ và vẫn cho export, nên có thể gắn ranking của query A vào tên query B.

**Verified status:** `CONFIRMED` · **Verified severity:** P0 (giữ nguyên).

**Root cause.** Không tồn tại bất kỳ liên kết nào giữa *kết quả tìm kiếm* và *danh tính
truy vấn*, ở cả ba tầng:

1. `frontend/src/aic/useOperatorRanking.ts:19` — hook nhận `queryId` nhưng chỉ dùng nó để
   dựng `storageKey`. Không có effect nào reset `slots` khi `queryId` đổi. `slots` chỉ bị
   ghi đè bởi `load()`, mà `load()` chỉ được gọi từ `runSearch`.
2. `frontend/src/aic/AicOperatorApp.tsx:92-122` — `runExport` ghép `queryId` **hiện tại**
   với `ranking.exportable` **cũ**. Nút export chỉ disable khi `exportable.length === 0`
   (dòng 489).
3. `backend/api/aic_routes.py:264` — `/export` không có tham số nào biểu diễn "ranking này
   thuộc về lần search nào". Không có token, không có hash, không có snapshot id.

**Bằng chứng runtime (probe B).** Gửi ranking của q104 dưới `query_id: "q105"`:

```
[R01] status: 200
[R01] zip members: ['submission/query-105-kis.csv']
[R01] file body  : L23_V007,2348 | L23_V025,20375
[R01] validator_valid: True coverage_ok: True
```

**Điều Codex bỏ sót — nghiêm trọng hơn.** Hai điểm:

* Backend không chỉ *cho phép* mà còn **đóng dấu `upload_ready: true`**. Codex dừng ở
  "UI cho export". Thực tế cổng an toàn duy nhất mà runbook §4 bảo operator tin
  (`upload_ready`) báo xanh cho một gói sai danh tính.
* `useOperatorRanking.ts:56-63` — effect persist có `storageKey` trong dependency array
  và **không** kiểm tra `storageKey` có khớp với nguồn gốc của `slots` không:

  ```ts
  useEffect(() => {
    if (!dirty || slots.length === 0) return;
    window.localStorage.setItem(storageKey, JSON.stringify(slots));
  }, [dirty, slots, storageKey]);
  ```

  Sau khi operator sắp lại q104 (`dirty = true`), chỉ cần gõ `q105` vào ô ID là effect
  chạy lại với `storageKey` mới và **ghi slots của q104 vào key của q105**. Nhiễm bẩn
  này bền vững: lần sau bấm "restore saved" ở q105 sẽ lấy về danh sách của q104. Đây là
  static trace thuần (repo không có test runner frontend), nhưng ngữ nghĩa dependency
  array là tất định nên kết luận không phụ thuộc runtime.

**Impact.** Đêm thi, thao tác tự nhiên nhất — duyệt xong một query rồi gõ ID kế tiếp vào
ô — tạo ra một file submission mang tên query mới với đáp án của query cũ, và hệ thống
báo xanh. Với `Force_Last` thì đây là mất điểm trực tiếp trên hai query cùng lúc.

**Fix scope.** `frontend/src/aic/useOperatorRanking.ts`,
`frontend/src/aic/AicOperatorApp.tsx`, `backend/api/aic_models.py`,
`backend/api/aic_routes.py`.

**Recommended fix.** Cho `/search` trả về một `snapshot_id` bất biến (hash của
`query_id|query_type|query_vi|query_en|arms|k|chunking` + hash artifact của các arm).
Hook lưu `snapshot_id` cùng `slots` và tự vô hiệu hoá khi input hiện tại không sinh ra
cùng `snapshot_id`. Effect persist chỉ ghi khi `slots.snapshotId` khớp `storageKey`.
Export gửi kèm `snapshot_id`; server từ chối `422` nếu nó không khớp trường
`query_id`/`type` trong payload.

**Acceptance criteria.**
- Đổi `query_id`, `query_type`, hoặc query text sau khi search → nút export **disabled**
  và UI hiện lý do; slots hiện rõ trạng thái "stale".
- `POST /export` với `snapshot_id` không khớp `query_id` → HTTP 422, không tạo ZIP.
- Sắp lại q104, đổi ô ID sang q105, quay lại q104 → q104 giữ nguyên thứ tự đã sắp;
  `localStorage['vmars.aic.ranking.q105']` **không tồn tại**.

**Regression checks.** `test_export_preserves_the_reviewed_order` phải vẫn pass; thêm E2E
âm cho identity mismatch; kiểm tra reorder→reload→restore cùng query vẫn hoạt động.

---

## P32-R05 — Loader query-embedding không xác minh thứ tự `query_ids` và `dtype`

**Codex claim.** Loader tin thứ tự `query_ids` trong JSON và không đối chiếu `dtype` của
metadata với matrix; đổi chỗ `q101`/`q102` và sửa `dtype` vẫn load được.

**Verified status:** `CONFIRMED` · **Verified severity:** `Codex P1 → Verified P2`.

**Root cause.** `features_sha256` (`backend/aic/query_embeddings.py:182`) chỉ băm file
`.npy`. Metadata — nơi chứa `query_ids`, tức toàn bộ ánh xạ row→query — **không nằm trong
phạm vi bảo vệ của bất kỳ hash nào**. Loader (dòng 205-256) đọc `query_ids` thẳng từ
meta và chỉ kiểm tra *độ dài*, không kiểm tra *nội dung* so với `source_file`. `dtype`
được ghi ở dòng 175 nhưng không bao giờ được đọc lại khi load.

**Bằng chứng runtime (probe A).**

```
LOADER_ACCEPTED_REORDERED_META = ['q102', 'q101', 'q103', 'q104']
LOADER_ACCEPTED_FALSE_DTYPE    = float16 | actual matrix dtype = float32
require_space/require_source/require_covers all passed after tampering
q101 now resolves to the SAME row as before? False
```

Dòng cuối là phần Codex chỉ khẳng định mà chưa đo: sau khi đổi chỗ, `vector_for("q101")`
trả về vector của query khác, im lặng.

**Vì sao hạ xuống P2.** Chưa có đường runtime nào tiêu thụ artifact này:
`scripts/aic_search.py` không có cờ `--query-embedding-file`, và chính docstring của
module (dòng 30-32) ghi rõ việc đó là Plan4GB U6. Consumer duy nhất hiện tại là
`scripts/aic_verify_precompute.py`, một công cụ acceptance offline. Nên hôm nay lỗi này
không thể làm hỏng một lượt chạy nào. Nó phải được sửa **trước khi** U6 lên, không phải
trước khi nghiệm thu Plan32GB.

**Fix scope.** `backend/aic/query_embeddings.py`, `tests/test_aic_query_embeddings.py`.

**Recommended fix.** Băm metadata chuẩn hoá (JSON canonical, loại chính trường hash) và
lưu vào `.npy` sidecar hoặc một `bundle_sha256` bao cả hai file. Khi load: đối chiếu
`query_ids` với `source_file` theo đúng thứ tự và kiểm tra uniqueness + exact coverage;
so `meta["dtype"]` với `vectors.dtype` **trước** khi `astype`.

**Acceptance criteria.** Đổi chỗ hai phần tử `query_ids` → `QueryEmbeddingError`. Sửa
`dtype` trong meta → `QueryEmbeddingError`. Thêm/bớt một id → `QueryEmbeddingError`.

**Regression checks.** 13 test hiện có trong `tests/test_aic_query_embeddings.py`;
`scripts/aic_verify_precompute.py --skip-online` trên hai pack thật vẫn PASS.

---

## P32-R07 — `query_id` không được chuẩn hoá: thoát thư mục và filename sai chuẩn

**Codex claim.** `query_id` không giới hạn có thể tạo filename chứa path separator và
thoát khỏi `submission_dir`; probe `safe/../../../../outside` resolve ra
`<repo>/outside-kis.csv`.

**Verified status:** `CONFIRMED` · **Verified severity:** P1 (giữ nguyên).

**Root cause.** `query_id` không được kiểm tra ở **bất kỳ** tầng nào:
`AicExportQuery.query_id` là `str` trần (`backend/api/aic_models.py:113`);
`official_filename` (`backend/aic/submission.py:152-154`) dùng
`re.search(r"(\d+)$", query_id)` và **khi không khớp thì dùng nguyên văn `query_id` làm
stem**; `_validate_official` không kiểm tra tên; `target = submission_dir / name`
(dòng 222) không containment-check.

**Bằng chứng runtime.** Probe A (mức thư viện) và probe B (qua HTTP thật):

```
[R07] status: 200
[R07] pwned-kis.csv: ESCAPED EXPORT_ROOT -> …\test_probe_R07_traversal_query0\pwned-kis.csv
[R07] with the shipped EXPORT_ROOT the same id resolves to:
      C:\Users\Admin\Code\AI Challenge\pwned-kis.csv
```

Con đường Codex mô tả tái lập chính xác. Ghi chú: file vẫn được nạp vào ZIP dưới
`submission/pwned-kis.csv` (dùng `target.name`), nên gói không bị hụt — nhưng một file
lạ đã được ghi ra ngoài thư mục evidence.

**Điều Codex bỏ sót — rủi ro vận hành lớn hơn.** Cùng một dòng code, không cần ký tự
đường dẫn nào:

```
official_filename('q104')  = 'query-104-kis.csv'     ← đúng chuẩn
official_filename('q104 ') = 'query-q104 -kis.csv'   ← SAI chuẩn, có dấu cách
official_filename('q-104b')= 'query-q-104b-kis.csv'  ← SAI chuẩn
```

Và `OFFICIAL_NAME_RE = ^query-(.+)-(kis|qa|trake)\.csv$` (`validate_submission.py:523`)
dùng `.+`, nên **validator nhận cả ba**. Một khoảng trắng thừa khi operator gõ ID lúc 2
giờ sáng tạo ra một filename mà BTC nhiều khả năng không parse được, và mọi cổng kiểm
local đều báo xanh. Đây mới là kịch bản có xác suất xảy ra cao, chứ không phải path
traversal (API chỉ bind localhost, người gõ chính là chủ máy).

**Impact.** Rủi ro chính là **filename sai chuẩn lọt lưới** → BTC từ chối hoặc chấm nhầm,
tiêu một lượt trong ba. Rủi ro phụ là ghi file ngoài `runs/`.

**Fix scope.** `backend/api/aic_models.py`, `backend/aic/submission.py`,
`scripts/validate_submission.py`.

**Recommended fix.** Một regex chuẩn tắc duy nhất cho `query_id` (ví dụ
`^[A-Za-z]?\d{1,4}$`) validate ở Pydantic; `official_filename` raise thay vì fallback
nguyên văn khi không trích được số; `export_answers_aic_official` resolve + containment-
check `target` so với `submission_dir`; siết `OFFICIAL_NAME_RE` thành `(\d+)`.

**Acceptance criteria.** `query_id` chứa `/`, `\`, `..`, khoảng trắng hoặc không có chữ
số cuối → HTTP 422, không file nào được ghi. `official_filename('q104 ')` → raise.
Validator từ chối `query-q104 -kis.csv`.

**Regression checks.** `tests/test_aic_official_submission.py`,
`tests/test_aic_submission.py`, `tests/test_aic_validate_submission.py`; toàn bộ
`q101..q200` hiện hành vẫn sinh đúng `query-<N>-<type>.csv`.

---

## P32-R08 — Resume T5: manifest thiếu file cũ, file cũ không được verify

**Codex claim.** Manifest chỉ chứa `pending` mới; file cũ bị skip theo existence, không
verify; zero-pending return trước khi viết manifest.

**Verified status:** `CONFIRMED` · **Verified severity:** P1 (giữ nguyên).

**Root cause.** `pipelines/embed_aic_keyframes.py:167` — `_pending_videos` lọc bằng
`not (out_dir / f"{v.video_id}.npy").exists()`, chỉ existence. Dòng 272-275 —
`if not pending: print(...); return`, thoát trước mọi lời gọi manifest. Và
`write_output_manifest` được gọi với danh sách `pending`, không phải toàn bộ output có
trên đĩa.

**Bằng chứng runtime (probe A).**

```
resume: pending after V0.npy exists = ['V1']
files on disk       : ['V0.npy', 'V1.npy']
manifest n_files    : 1  -> ['V1.npy']
manifest total_bytes: 4736  vs real 11776
after corrupting V0.npy (shape (1,7) float32): pending = []  -> corrupt file skipped, not re-encoded
```

Dòng cuối là phần mạnh nhất và Codex chỉ nêu định tính: một file `.npy` sai cả shape lẫn
dtype vẫn được coi là "đã xong", không re-encode, và vì `pending` rỗng nên chạy lại thậm
chí không sinh nổi manifest để phát hiện.

**Impact.** Tiền thật. Một spot instance bị thu hồi giữa chừng, chạy lại, rồi tải artifact
về máy 32 GB với manifest chỉ mô tả một phần — không cách nào phân biệt truyền thiếu với
truyền đủ cho tới khi build corpus hỏng nhiều giờ sau.

**Fix scope.** `pipelines/embed_aic_keyframes.py`, `tests/test_aic_embed_sharding.py`.

**Recommended fix.** `_pending_videos` mở header `.npy` (`np.lib.format.read_magic` +
`read_array_header`) và so `shape[0] == len(video)`, `dtype == float16`, `shape[1] == dim`;
sai thì coi như pending. `write_output_manifest` quét toàn bộ `out_dir/*.npy` thuộc shard
này. Viết manifest **cả khi** `pending` rỗng (đó chính là lần chạy cần audit nhất).

**Acceptance criteria.** Với `V0.npy` hợp lệ + `V1.npy` mới → manifest liệt kê cả hai và
`total_bytes` khớp tổng thật. Với `V0.npy` hỏng shape → `V0` xuất hiện lại trong
`pending`. Với zero pending → vẫn ghi manifest đầy đủ, exit 0.

**Regression checks.** 15 test trong `tests/test_aic_embed_sharding.py`; đặc biệt
`test_manifest_skips_a_video_that_never_got_written` sẽ cần cập nhật ngữ nghĩa cùng
bản vá (hiện nó đang khoá đúng hành vi thiếu sót này).

---

## P32-R10 — Thư mục export phân giải tới giây + `exist_ok=True`

**Codex claim.** `ui_export_<timestamp-giây>_<label>` với `exist_ok=True`; hai request
trùng label trong cùng một giây dùng chung path và trộn evidence.

**Verified status:** `CONFIRMED` · **Verified severity:** P2 (giữ nguyên).

**Root cause.** `backend/api/aic_routes.py:281-284`: `strftime("%Y%m%d-%H%M%S")` +
`out_dir.mkdir(parents=True, exist_ok=True)`, sau đó mọi file dùng tên cố định
(`reviewed_ranked.csv`, `submission.zip`, `export_manifest.json`).

**Bằng chứng runtime (probe B).**

```
[R10] dir A: …\exports\ui_export_20260809-173256_same
[R10] dir B: …\exports\ui_export_20260809-173256_same
[R10] same directory? True
[R10] A's ranked_csv now contains: ['q101,1,L01_BBB,25,']
[R10] A's zip sha: 39fa0e0916dd5b26  B's: ee37a7ea325cc84f
```

**Điều Codex bỏ sót.** Response của lượt A trả về `zip_sha256 = 39fa0e09…` và
`zip_path` trỏ vào file mà lượt B vừa ghi đè bằng `ee37a7ea…`. Nghĩa là **hash trong
response A không còn mô tả bytes tại đường dẫn trong response A**. Runbook §6 bảo
operator "hash rồi upload đúng file đó" — quy trình đó im lặng gãy trong tình huống này.

**Impact.** Vi phạm quy tắc không-ghi-đè-evidence và làm hash mất giá trị làm bằng chứng.
Nút export bị disable khi đang chạy nên double-click không kích hoạt được; kịch bản thật
là hai tab, hoặc retry sau một response chậm.

**Fix scope.** `backend/api/aic_routes.py`, `tests/test_aic_service_api.py`.

**Recommended fix.** `mkdir(parents=True, exist_ok=False)` với thành phần duy nhất
(`uuid4().hex[:8]` hoặc mốc thời gian tới micro-giây); nếu tồn tại thì thử lại chứ không
dùng lại. Ghi `export_manifest.json` cuối cùng như commit marker.

**Acceptance criteria.** Hai export liên tiếp luôn cho hai `out_dir` khác nhau. Không
đường nào ghi đè file có sẵn. `zip_sha256` trả về luôn khớp `Get-FileHash` của `zip_path`
sau đó.

**Regression checks.** Bốn export test hiện có trong `tests/test_aic_service_api.py`.

---

# 5. Findings được xác nhận một phần

## P32-R02 — Không có assembler gom nhiều query

**Phần XÁC NHẬN.** UI chỉ export query đang mở. `AicOperatorApp.tsx:97-108` gửi mảng đúng
một phần tử; không có store nào tích luỹ ranking đã duyệt của các query khác; mỗi lần
export tạo một `runs/ui_export_*` mới chỉ chứa một CSV. Operator không có đường nào đi từ
review trong UI tới gói đủ 100 query.

**Phần BÁC BỎ.** Codex viết "UI/**API** export chỉ query hiện tại". Vế API sai.
`AicExportRequest.queries` là `list[AicExportQuery]` và server pack N query trong một lời
gọi (probe B):

```
[R02] files: 3 rows: 9 missing: [] upload_ready: True
```

**Hệ quả cho fix.** Không cần đụng schema hay route `/export`. Toàn bộ công việc nằm ở
frontend: một store các reviewed ranking + màn hình batch + một lời gọi `/export` duy
nhất. Nếu agent fix theo nguyên văn Codex, nó sẽ đi sửa backend một cách vô ích.

**Severity: `Codex P0 → Verified P1`.** Đây là **thiếu năng lực**, không phải **sinh dữ
liệu sai**: `require_complete` mặc định bật và `upload_ready` báo đỏ đúng khi thiếu query.
Đường CLI vẫn tạo được gói đủ. Nó chặn *quy trình UI*, không chặn *khả năng nộp bài*.

---

## P32-R03 — Q&A và TRAKE trên đường production

**Phần XÁC NHẬN — TRAKE vắng mặt ở UI/API.** `grep -rn "trake" backend/api/
backend/aic_app.py frontend/src/` trả về **rỗng**. `QueryType = Literal["kis", "qa"]`
(`aic_models.py:17`) nên cả `/search` lẫn `/export` đều không biểu diễn được TRAKE.

**Phần BÁC BỎ 1 — "required production path không chạy".** Quá mạnh. Đường TRAKE tồn tại
đầy đủ và có test trên CLI: `scripts/aic_trake.py` → `backend/aic/trake.py` → ranked CSV →
`aic_pack_submission.py` (`rows_to_answers` xử lý `trake` tại dòng 73-77) →
`export_answers_aic_official` (`TrakeAnswer` được hỗ trợ) → validator kiểm
`n_events`. 19 test trong `tests/test_aic_trake.py`, cộng
`test_aic_trake_pipeline.py`/`test_aic_trake_ranking.py`. Cái thiếu là **con người duyệt
tuple trong UI**, không phải khả năng nộp TRAKE.

**Phần BÁC BỎ 2 — "Q&A chỉ lặp một answer chung" như một khiếm khuyết.** Với một câu hỏi
duy nhất, 100 dòng cùng một chuỗi đáp án và 100 frame bằng chứng khác nhau là **đúng hình
dạng** của format Q&A, không phải lỗi. UI còn nói rõ điều đó (`AicOperatorApp.tsx:572`).
Cái đáng phàn nàn là không sửa được đáp án theo từng dòng — một hạn chế, không phải bug.

**Lỗi thật nằm ở chỗ khác và Codex không chỉ ra được: xem `NEW-01` (§10).**

**Verified severity: P0**, nhưng vì `NEW-01` chứ không vì TRAKE. Phần TRAKE-UI đứng riêng
ở mức **P1**.

---

## P32-R09 — Runbook không đủ cho một operator độc lập

**Phần XÁC NHẬN.** Bốn thiếu sót có thật trong `AIC_Operator_Runbook.md`:

1. §3–§4 chỉ mô tả duyệt/xuất **từng query**; không có bước nào gom các lượt export lẻ
   thành một gói.
2. **Checklist tự mâu thuẫn.** Dòng 212 đòi "Mọi query trong gói đều đã có thứ tự người
   duyệt và đã xuất", dòng 213 chấp nhận `upload_ready: true (UI)` làm cổng. Nhưng UI chỉ
   export một query, nên với manifest 100 query thì `coverage_ok` luôn `false` và
   `upload_ready` **không bao giờ** có thể `true` qua đường UI. Runbook chào một cổng không
   tồn tại.
3. Không có workflow TRAKE, dù checklist dòng 217 đòi kiểm `n_events`. Không có quy trình
   Q&A ngoài một ô nhập text.
4. §8 chỉ đường CLI khi mất UI (`tongketfinaltest.md` §8) — đường đó sinh lại thứ tự máy,
   xoá sạch công người duyệt. Runbook không nói cách bảo toàn.

**Phần BÁC BỎ.** Codex liệt kê "thiếu playbook cho model/corpus load fail, arm thiếu
result, mất network và máy chính chết". §8 "Các chế độ suy giảm" **có** 5 dòng bao đúng
những tình huống đầu: arm `load_error`, so400m không nạp được, object index fail
integrity, không có bản dịch, không vào được UI — mỗi dòng kèm mốc điểm tham chiếu. Thật
sự thiếu là: mất reviewed state, UI/export identity mismatch, Q&A rỗng, TRAKE sai
cardinality, mất mạng, máy chính chết.

**Về các lệnh trong runbook.** Đã đối chiếu argparse cho `aic_precompute_queries.py`,
`validate_submission.py`, `aic_pack_submission.py`, `embed_aic_keyframes.py` và
`uvicorn backend.aic_app:app`. **Mọi lệnh đều đúng cú pháp.** Codex không claim ngược lại;
ghi ở đây để agent fix không đi sửa lệnh.

**Verified severity: P1** (giữ nguyên).

---

## P32-R11 — Giới hạn input và bề mặt lỗi của API

**Phần XÁC NHẬN — thiếu bound (probe B).**

```
1MB query_vi            -> HTTP 200
k=1_000_000_000         -> HTTP 200 | k echoed: 1000000000
k=-5                    -> HTTP 422
5000 repeated arm names -> HTTP 200 | arms in response: 5000
100k-char query_id      -> HTTP 200
```

Đáng chú ý hơn Codex mô tả: 5000 tên arm trùng lặp được **thực thi 5000 lần**. Với stub
encoder thì rẻ; với corpus thật, mỗi arm là một phép nhân brute-force `177321 × 1152`
(~600 ms đo được), tức ~50 phút chiếm trọn một worker. Một request dị dạng làm treo UI
vận hành. `query_id` 100k ký tự lại chảy thẳng vào tên file (xem R07).

**Phần BÁC BỎ — "exception detail có thể lộ local path".** `load_errors` sinh từ
`str(exc)` (`backend/aic/service.py:616-618`) và có thể chứa đường dẫn corpus. Nhưng đây
là API bind `127.0.0.1`, CORS chỉ cho `localhost:5173`, và người đọc chính là chủ máy —
không có ranh giới tin cậy nào bị vượt qua. Đường dẫn corpus trong thông báo lỗi còn là
thứ operator **cần** thấy để sửa. Không phải finding.

**Verified severity: P2** (giữ nguyên).

---

## P32-R12 — Không có fallback thị giác khi offline

**Phần XÁC NHẬN.** `data/keyframes` không tồn tại (`ls` xác nhận). Nên
`keyframe_available` luôn `false`, và mọi review thị giác phụ thuộc `thumbnail_url`
(ảnh YouTube) + deep link. Mất mạng là mất hoàn toàn khả năng nhìn khung hình. §8 của
runbook không có dòng nào cho mất mạng.

**Phần BÁC BỎ.** Codex đề xuất "UI ưu tiên local và hiện trạng thái degraded rõ" như thể
chưa có. `FrameReviewPanel.tsx:104-111` **đã** hiện banner hổ phách "No local keyframe
image" kèm đường dẫn kỳ vọng, và code đã rẽ nhánh theo `keyframe_available` để khi ảnh
về thì tự dùng. Nửa "hiện trạng thái degraded" đã xong; chỉ còn nửa "có ảnh local".

**Verified severity: P2** (giữ nguyên). Bản chất là **thiếu dữ liệu**, cùng họ với
`BLOCKED_BY_KEYFRAMES` của T6, không phải khiếm khuyết implementation.

---

# 6. Findings bị bác bỏ

**Không có finding nào của Codex bị bác bỏ ở mức toàn bộ.** Cả 14 đều trỏ vào một khiếm
khuyết có thật. Dưới đây là **tám sub-claim** bị bác bỏ — liệt kê tập trung để agent fix
không sửa nhầm code đang đúng.

| # | Sub-claim của Codex | Vì sao nghe hợp lý | Bằng chứng bác bỏ | Kết luận |
|---|---|---|---|---|
| 1 | R02: "UI/**API** export chỉ query hiện tại" | UI đúng là chỉ gửi một query | `AicExportRequest.queries: list[...]`; probe B pack 3 query, `upload_ready: True` | `REJECTED` — vế API sai; đừng đụng backend |
| 2 | R04: "`validate_submission.py` không đưa missing coverage vào `valid`" | Đúng cho `official_zip` | `validate_aic_ranked_csv:418-427` append **error**; probe A: `valid=False, exit 1` | `REJECTED` — chỉ `validate_official_submission` + packer fail-open |
| 3 | R03: "Q&A chỉ lặp một answer chung" (như lỗi) | Nhìn giống copy-paste | Một câu hỏi ⇒ một đáp án, 100 frame bằng chứng: đúng format | `REJECTED` — là thiết kế, đã ghi chú ở UI |
| 4 | R03: "required production path không chạy" (TRAKE) | UI/API đúng là không có TRAKE | Chuỗi CLI đầy đủ + 19 test `test_aic_trake.py`; packer/validator đều hỗ trợ `trake` | `REJECTED` một phần — TRAKE nộp được, chỉ thiếu UI |
| 5 | R09: "thiếu playbook cho model/corpus load fail, arm thiếu result" | Runbook ngắn | §8 có 5 dòng: arm `load_error`, so400m fail, objects integrity, mất bản dịch, mất UI | `REJECTED` |
| 6 | R11: "exception detail có thể lộ local path" | Thông báo lỗi có chứa path | API bind `127.0.0.1`, CORS `localhost:5173`, người đọc là chủ máy | `REJECTED` — không có ranh giới tin cậy bị vượt |
| 7 | R12: "UI không có trạng thái degraded rõ" | Không có ảnh local là thật | `FrameReviewPanel.tsx:104-111` đã có banner + `keyframe_available` gating | `REJECTED` |
| 8 | R13: "Consumer có thể thấy pack nửa hoàn tất" | Writer đúng là ghi 2 file rời | Cả 3 điểm gián đoạn đều bị từ chối (probe C, xem dưới) | `REJECTED` |
| 9 | R14: "Dry-run không `PYTHONUTF8=1` gặp encode error" | Ký tự `≈` có trong output | Probe C: bỏ `PYTHONUTF8` + `PYTHONIOENCODING=cp1252` → **exit 0**. Chỉ crash khi `-X utf8=0` | `REJECTED` như phát biểu; xem R14 sửa lại |

---

## P32-R13 — Query precompute không atomic *(chi tiết phần bác bỏ)*

**Verified status:** `CONFIRMED_WITH_CORRECTION` · **`Codex P2 → Verified P3`**.

**Phần đúng.** `save_query_embeddings` (`query_embeddings.py:167-187`) ghi `.npy` bằng
`np.save` rồi `.meta.json` bằng `write_text` — hai thao tác rời, không temp dir, không
atomic rename, không completion marker, dù repo đã có `backend/aic/atomic_io.py`. Probe C
xác nhận thư mục output không chứa marker nào.

**Phần sai.** Tác động "consumer thấy pack nửa hoàn tất" không xảy ra. Ba điểm gián đoạn:

```
case1 (no meta)          : rejected, QueryEmbeddingError: missing …meta.json
case2 (stale meta hash)  : rejected, QueryEmbeddingError: sha256 mismatch
case3 (truncated meta)   : rejected, raw JSONDecodeError (không phải error type của contract)
```

Loader fail-closed ở **cả ba**. Residual thật chỉ còn: case3 ném `json.JSONDecodeError`
chứ không phải `QueryEmbeddingError`, nên caller bắt theo contract sẽ để lọt exception.
Đó là P3.

**Recommended fix.** Ghi cả bundle vào temp dir rồi `os.replace` từng file, hoặc thêm
`_COMPLETE` marker ghi cuối cùng; bọc `json.loads` để ném `QueryEmbeddingError`.

---

## P32-R14 — `--plan-only` và console encoding *(chi tiết phần sửa lại)*

**Verified status:** `CONFIRMED_WITH_CORRECTION` · P3 (giữ nguyên).

**Phần đúng (probe C).** `out_dir.mkdir(parents=True, exist_ok=True)` ở dòng 266 chạy
trước khi kiểm `args.plan_only` ở dòng 283:

```
out dir exists before run: False
… [embed] plan-only: no model loaded, nothing written
out dir exists after run : True   contents: []
```

In "nothing written" xong vẫn để lại một thư mục rỗng.

**Phần sửa lại.** Codex nói chỉ cần thiếu `PYTHONUTF8=1` là gặp encode error. Không đúng
trên interpreter này — probe C với `PYTHONIOENCODING=cp1252` cho **exit 0**. Chỉ khi tắt
hẳn UTF-8 mode mới tái lập được:

```
$ PYTHONUTF8= PYTHONIOENCODING=cp1252 python -X utf8=0 pipelines/embed_aic_keyframes.py --plan-only …
UnicodeEncodeError: 'charmap' codec can't encode character '\u2248' in position 38
EXIT=1
```

Nguyên nhân: dòng 287/289-291 dùng `≈` (U+2248) và module này **không** gọi
`ensure_utf8_console()` như `scripts/validate_submission.py` vẫn làm. Lỗi có thật nhưng
khó gặp hơn Codex mô tả.

**Recommended fix.** Chuyển `mkdir` xuống sau nhánh `plan_only`; gọi `ensure_utf8_console()`
hoặc thay `≈` bằng `~`.

---

# 7. Findings không thể xác minh

**Không có finding nào của Codex rơi vào `UNVERIFIED`** — cả 14 đều phân xử được bằng
code hoặc runtime trên máy này.

Bốn hạng mục **external** dưới đây không phải finding, nhưng chúng chặn việc *đóng* một
số finding. Ghi lại để không ai nhầm chúng thành lỗi implementation:

| Hạng mục | Chặn cái gì | Cần gì để verify |
|---|---|---|
| Không có máy 4 GB | Đóng hoàn toàn R06 và acceptance T2 | Một máy 4 GB thật chạy fusion không nạp so400m/VinAI, sau khi Plan4GB U6 xong |
| Không có nguồn chính thức AIC 2026 | Xác nhận `query-<N>-<type>.csv`, layout ZIP, ánh xạ số query, hành vi portal | Tài liệu evaluation 2026 hoặc phase nộp thử. **Không được nâng luật 2025 thành 2026** |
| Không có GPU/keyframes BTC | Nghiệm thu T5 (throughput thật, crash/restart) và T6 | Một phiên GPU có ảnh keyframe |
| Portal BTC chưa mở | Toàn bộ rehearsal upload | Phase mở + uỷ quyền rõ ràng của người dùng |

---

# 8. Findings đã stale / already fixed

Không có. Không file implementation nào bị sửa sau thời điểm Codex review (§2.1), nên
không finding nào có thể đã được vá.

---

# 9. Duplicate findings

Không có finding nào trùng root cause với finding khác **ở mức làm nó thừa**. Tuy nhiên
ba hạng mục chia chung một root cause và **phải sửa cùng nhau**:

> `R04` + `NEW-01` + `NEW-02` — đường nộp bài chính thức gọi
> `validate_official_submission`, một validator **yếu hơn** `validate_aic_ranked_csv` mà
> repo đã có. Nó thiếu cổng coverage cứng (R04), thiếu kiểm Q&A rỗng (`NEW-01`), và cổng
> coverage duy nhất nó có thì khớp sai (`NEW-02`).

Gộp thành một fix batch trong `Plan32GB_Verified_Fix_Queue.md` (FIX-2). Không gộp các
finding độc lập khác chỉ để giảm số lượng.

---

# 10. New Independent Findings

Hai lỗi phát hiện **trong lúc kiểm chứng** finding của Codex, không phải từ một vòng audit
mới. Cả hai đều có bằng chứng runtime và đều nặng hơn finding liền kề của Codex.

## NEW-01 — Đáp án Q&A rỗng được đóng dấu `upload_ready: true` (P0)

**Phát hiện khi.** Kiểm chứng R03, để phân xử xem "Q&A lặp một answer" có phải lỗi không.

**Root cause.** `/api/aic/export` chỉ chạy `validate_official_submission`
(`aic_routes.py:315`). Validator đó kiểm Q&A theo *số trường* (`len(row) != 3`), nên
`L01_V001,25,` có đủ 3 trường và đi qua. `validate_aic_ranked_csv:500-503` **đã có** đúng
check này (`f"{qid}: empty qa answer"`) nhưng đường export không gọi tới nó.
`_validate_official` trong `backend/aic/submission.py` cũng chỉ kiểm độ dài tối đa 100 ký
tự, không kiểm rỗng.

**Bằng chứng runtime (probe D).** Export một query Q&A với `answer_text: ""`:

```
[R03-qa] HTTP 200
[R03-qa] validator_valid: True | coverage_ok: True | UPLOAD_READY: True
[R03-qa] validator_errors: []
[R03-qa] zip member: ['submission/query-201-qa.csv'] body: 'L01_V001,25,\r\nL01_V002,50,\r\n'
[R03-qa] same rows through validate_aic_ranked_csv -> valid: False
         errors: ['q201: empty qa answer', 'q201: empty qa answer']
```

Cùng một dữ liệu: đường export nói xanh, validator nội bộ nói đỏ.

**Impact.** Chính UI cảnh báo "an empty answer scores 0" (`AicOperatorApp.tsx:572`) nhưng
không chặn, và `runExport` không kiểm `answerText`. Một query Q&A bị bỏ quên ô đáp án sẽ
được nộp, ăn 0 điểm, và cổng an toàn duy nhất operator được dạy phải tin báo
`UPLOAD-READY` màu xanh. Checklist runbook dòng 216 đòi "không có đáp án rỗng" — hoàn
toàn thủ công.

**Fix scope.** `backend/api/aic_routes.py`, `scripts/validate_submission.py`
(`validate_official_submission`), `backend/aic/submission.py` (`_validate_official`),
`frontend/src/aic/AicOperatorApp.tsx`.

**Acceptance criteria.** `POST /export` với bất kỳ dòng Q&A nào có `answer_text` rỗng/toàn
khoảng trắng → HTTP 422, không tạo ZIP. `validate_official_submission` báo **error** cho
dòng Q&A trường thứ 3 rỗng. Nút export bị disable khi `queryType === "qa"` và
`answerText.trim() === ""`.

## NEW-02 — Cổng coverage của validator chính thức khớp bằng `endswith` (P1)

**Phát hiện khi.** Chạy fixture âm 90/100 query cho R04 — validator chỉ cảnh báo thiếu
**1** query trong khi thực tế thiếu **10**.

**Root cause.** `scripts/validate_submission.py:754`:

```python
missing = [q for q in manifest if not any(q.endswith(s) or s.endswith(q) for s in covered)]
```

`covered` là các stem trích từ filename (`query-<stem>-kis.csv`). Với `q1..q90` thì
`covered = {"1".."90"}`, và `"q91".endswith("1")` là `True` → `q91` bị coi là đã có nhờ
file `query-1-kis.csv`. Dòng 680 dùng cùng heuristic cho kiểm type.

**Bằng chứng runtime (probe E).**

```
truly missing query ids : ['q91','q92','q93','q94','q95','q96','q97','q98','q99','q100']
validator warnings      : ['1 manifest query id(s) have no file: q100']
validator valid         : True

  q91: considered covered by stems ['1'] -> FALSE MATCH
  …
  q99: considered covered by stems ['9'] -> FALSE MATCH
  q100: considered covered by stems [] -> correctly reported missing
```

Heuristic còn sinh **false error** theo chiều ngược lại:

```
  manifest={'q101': qa}, pack contains query-1-kis.csv
  -> valid: False errors: ["manifest says type 'qa', filename says 'kis'"]
```

Một file hoàn toàn không liên quan bị đem so type với `q101`.

**Impact.** Nghiêm trọng hơn R04. R04 nói "cổng coverage chỉ là warning"; NEW-02 nói
"chính cái warning đó cũng sai". Với đánh số BTC dạng `q1..q100` hay `q101..q200`, tỉ lệ
false match rất cao. **Bản vá strict-coverage cho R04 nếu dựng trên matcher này sẽ vẫn
cho gói 90/100 đi qua** — đó là lý do hai finding phải sửa cùng nhau.

Cổng đếm file thủ công trong runbook §5 **không** bị ảnh hưởng: nó đếm entry ZIP so với
số dòng manifest, không dùng heuristic. Đó hiện là biện pháp bảo vệ thật sự duy nhất.

**Fix scope.** `scripts/validate_submission.py`, `tests/test_aic_validate_submission.py`.

**Acceptance criteria.** Ánh xạ `manifest query_id ↔ filename stem` là **chính xác một
chiều**, dùng đúng hàm `official_filename` chứ không phải so chuỗi. Gói thiếu 10 query →
liệt kê đủ 10. `manifest={'q101': qa}` + file `query-1-kis.csv` → không sinh type error
cho `q101`, mà sinh lỗi "file không thuộc manifest".

---

# 11. Full Test Result

Chạy đúng project interpreter, một lần, sau khi hoàn tất kiểm chứng:

```powershell
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest -q
```

| Chỉ số | Giá trị |
|---|---|
| Passed | **529** |
| Failed | **0** |
| Skipped | 1 |
| Warnings | 1 (`faster-whisper is not installed`, `pipelines/run_asr.py:25`) |
| Subtests passed | 2 |
| Duration | **74,71 s** |
| Exit code | **0** |

Khớp chính xác con số Codex báo ở §16.

**Suite xanh không bác bỏ finding nào.** Không test hiện có nào encode các contract âm
liên quan: không test nào gửi ranking dưới `query_id` khác, không test nào export Q&A
rỗng, không test nào kiểm coverage của `validate_official_submission`, không test nào
tamper `query_ids` trong meta, không test nào chạy resume rồi kiểm manifest đầy đủ. Đó
chính là lý do 529 test pass mà 16 khiếm khuyết vẫn tồn tại.

Frontend: không chạy lại `npm run lint` / `tsc -b` trong phiên này — không finding nào
phụ thuộc kết quả đó, và Codex đã báo cả hai exit 0 trên đúng HEAD này.

---

# 12. Final Verification Verdict

**`CODEX_REVIEW_MOSTLY_VALID`**

Cơ sở của phán quyết:

* **Không có finding bịa.** 14/14 trỏ vào khiếm khuyết có thật, xác minh được bằng code
  hoặc runtime độc lập.
* **Bằng chứng môi trường đáng tin.** HEAD, Python và full-suite của Codex tái lập chính
  xác từng con số.
* **Nhưng độ chính xác về phạm vi thì không đủ để fix mù.** Tám sub-claim sai; bốn
  severity sai theo cả hai chiều; hai lỗi P0/P1 nặng hơn thì bị bỏ sót ngay trong vùng
  Codex đã soi (`NEW-01` nằm giữa R03, `NEW-02` nằm giữa R04).
* **Không đạt `CODEX_REVIEW_VALID`** vì bốn finding cần sửa lại mô tả và hai finding cần
  đổi severity trước khi đưa vào fix queue.
* **Không rơi xuống `PARTIALLY_VALID`** vì không có finding nào phải loại bỏ hoàn toàn, và
  ba blocker P0 quan trọng nhất Codex nêu (identity, coverage, task coverage) đều đứng
  vững sau kiểm chứng độc lập.

---

# 13. Trả lời các câu hỏi nghiệm thu

**1. Có thể tin toàn bộ findings của Codex không?**
Tin *hướng*, không tin *nguyên văn*. Mọi finding đều trỏ đúng chỗ có lỗi, nhưng 8 sub-claim
sai phạm vi/nguyên nhân. Fix theo nguyên văn sẽ sửa nhầm backend ở R02, sửa nhầm module ở
R04, và sửa cái đã tồn tại ở R12.

**2. Finding nào được xác nhận hoàn toàn?**
`R01`, `R05`, `R07`, `R08`, `R10` — đúng nguyên văn, ba trong số đó (R01, R07, R08) còn
nặng hơn mô tả gốc.

**3. Finding nào Codex đúng issue nhưng sai severity/root cause?**
`R02` (P0→P1, chỉ UI), `R04` (P1→P0, chỉ `official_zip`+packer), `R05` (P1→P2, chưa có
consumer), `R06` (P1→P2, khu trú §17), `R13` (P2→P3, thực tế fail-closed),
`R14` (root cause là UTF-8 mode chứ không phải `PYTHONUTF8`).

**4. Finding nào là false positive?**
Không có ở mức finding. Tám sub-claim bị bác bỏ, bảng đầy đủ ở §6.

**5. Finding nào chưa đủ evidence?**
Không có. Bốn hạng mục external ở §7 chặn việc *đóng* R06/R08 chứ không chặn việc *phân
xử* chúng.

**6. Có finding nào đã được fix sau Codex review không?**
Không. Chứng minh bằng mtime ở §2.1.

**7. Những issue nào phải sửa trước khi coi Plan32GB được nghiệm thu?**
Ba hạng mục P0, gộp thành hai batch: **FIX-1** (khoá ranking với snapshot danh tính — R01)
và **FIX-2** (siết đường validator chính thức — R04 + NEW-01 + NEW-02). Không hạng mục nào
khác chặn nghiệm thu.

**8. Có P0 nào chặn máy 32 GB làm máy chủ lực không?**
Không, nếu hiểu "máy chủ lực" là *engine truy xuất*: backend KIS tái lập 0.5240, ba arm
nóng, service==CLI giống từng byte — không finding nào chạm vào phần đó. Có, nếu hiểu là
*trạm vận hành nộp bài*: FIX-1 và FIX-2 nằm đúng trên đường đó.

**9. Submission path hiện có blocker thực sự không?**
Có, hai cái. (a) Đường CLI — đường duy nhất tạo được gói đủ 100 query — fail-open về
coverage ở cả packer lẫn validator, và cổng cảnh báo còn khớp sai (NEW-02). (b) Đường UI
đóng dấu `upload_ready: true` cho hai loại gói hỏng: ranking lệch query_id (R01) và Q&A
rỗng (NEW-01). Biện pháp bảo vệ thật sự duy nhất hiện nay là cổng đếm file thủ công ở
runbook §5.

**10. UI/operator path hiện có blocker thực sự không?**
Có. R01 (P0) là blocker đúng nghĩa. R02 (P1) khiến UI không đi hết được tới gói đủ, và
checklist runbook lại chào một cổng `upload_ready (UI)` không thể đạt. R03/TRAKE (P1)
buộc phải rơi về CLI cho một trong ba loại task.

**11. Có cần fix pass tiếp theo không?**
Có, bắt buộc. Không rehearsal thật, không upload thật trước khi FIX-1 và FIX-2 xong và
được nghiệm thu lại bằng E2E âm.
