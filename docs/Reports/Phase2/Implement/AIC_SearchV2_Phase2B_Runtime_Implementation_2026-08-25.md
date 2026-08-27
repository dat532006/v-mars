# AIC Search V2 — Phase 2B Runtime Implementation

Ngày: `2026-08-25`

## Kết luận

Phase 2B runtime đã được triển khai và tự kiểm thử trong worktree cô lập, sau
Human Lock `096f7fa45db919e9c4953ae30c1758c5c7bb0339`. Runtime chỉ chạy khi request
đặt `experimental_search_v2=true`; mặc định vẫn là `false`. Kết quả legacy vẫn
là output/ranking chính, còn Search V2 chỉ xuất hiện trong sidecar tùy chọn.

Trạng thái chính xác:

```text
PHASE_2B_IMPLEMENTATION_STATUS=IMPLEMENTED_PENDING_INDEPENDENT_REVIEW_AND_PROMOTION_GATES
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
SEARCH_V2_DEFAULT_ENABLED=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
```

Khuyến nghị: `READY_FOR_INDEPENDENT_PHASE2B_IMPLEMENTATION_REVIEW`.

## 1. Preflight authority và lineage

```text
START_SHA=096f7fa45db919e9c4953ae30c1758c5c7bb0339
DIRECT_TAIL=397e89a40721c70bc9f0d31cc74b543579028afb->36ce46648e19506116f9a4fc3cb2ccd826969de4->8b0c6392862f3f4368bc70e201b93791bd94f3f3->096f7fa45db919e9c4953ae30c1758c5c7bb0339
PER_CLUE_ENGLISH_LOCK_EXACT=true
Q16_AUTHORITY_EXACT=true
PHASE2A_AUTHORITY_EXACT=true
PHASE2A_PROFILE_ID=P2A-PROFILE-SAFE-CANDIDATE-V1
PHASE2A_PROFILE_DIGEST=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
```

Các byte authority tiếng Anh được khóa bằng Git-object identity, SHA-256, byte
count và canonical digest. Loader chỉ chấp nhận working-copy byte khớp hoàn toàn
hoặc exact Git blob đã pin; không chuẩn hóa CRLF/LF để làm artifact sai trở
thành đúng.

## 2. Runtime seams đã dùng

```text
SEARCH_ROUTE_SYMBOL=backend.api.aic_routes.aic_search
SEARCH_SERVICE_SYMBOL=backend.aic.service.AicSearchService.search
RAW_BASELINE_SYMBOL=backend.aic.service.AicSearchService.search
ARM_RUNTIME_SYMBOL=backend.aic.service.AicSearchService.run_arm
PHASE1B_SYMBOL=backend.aic.search_v2.semantic_structurer.structure_query_plan_v1
PHASE1C_SYMBOL=backend.aic.search_v2.capability_intents.detect_capability_intents_v1
PHASE2A_VALIDATOR_SYMBOL=backend.aic.search_v2.execution_budget.validate_execution_plan_envelope_v1
OCR_GATE_SYMBOL=backend.aic.ocr_gate.is_text_bearing_query
OCR_INDEX_SYMBOL=backend.aic.service.AicSearchService.ocr_index
OCR_SEARCH_SYMBOL=backend.aic.ocr_index.OcrIndex.search
OCR_MERGE_SYMBOL=backend.aic.ocr_channel.merge_ocr_candidates
REQUEST_SCHEMA_SYMBOL=backend.api.aic_models.AicSearchRequest
RESPONSE_SCHEMA_SYMBOL=backend.api.aic_models.AicSearchResponse
```

Không thay model/index/ranking internals và không refactor kiến trúc legacy.

## 3. Các thay đổi

- `backend/aic/search_v2/english_authority.py`: exact-byte loader, validator,
  resolver ba-part key và local-only pinned VinAI fallback.
- `backend/aic/search_v2/runtime.py`: Phase 1A → 1B → 1C → 2A pipeline,
  validation trước retrieval, atomic visual set, cap/deadline accounting và
  canonical candidate/evidence union.
- `backend/aic/service.py`: adapter mỏng cho ba arm hiện hữu và OCR T3.2; gọi
  sidecar sau đúng một legacy baseline.
- `backend/aic/translate.py`: cho phép pinned local model path mà không đổi
  semantic/default của legacy translator.
- `backend/api/aic_models.py`, `backend/api/aic_routes.py`: cờ opt-in và sidecar
  backward-compatible; `experimental_ocr` và `experimental_search_v2` không
  được bật đồng thời.
- Hai test module mới và các regression test API/service có mục tiêu.

## 4. English authority và binding

Binding key duy nhất là:

```text
(source_plan_digest, clue_id, clue_excerpt_sha256)
```

Không có fuzzy lookup, clue-text-only cache, query-id-only lookup, heuristic
alignment hay full-query English reuse. Kết quả current-year:

```text
CURRENT_YEAR_FROZEN_BINDING_RESOLUTION=41/41 PASS
CURRENT_YEAR_HUMAN_APPROVED_MODEL_BINDING_COUNT=19
CURRENT_YEAR_EXACT_OVERRIDE_BINDING_COUNT=22
CURRENT_YEAR_FALLBACK_TRANSLATOR_CALLS=0
FUZZY_CACHE_IMPLEMENTED=false
FULL_QUERY_ENGLISH_REUSED_PER_CLUE=false
```

Unseen binding chỉ được đi qua `PinnedLocalVinaiFallback`, dùng model/revision
đã khóa, xác minh snapshot/package identity và gọi `snapshot_download` với
`local_files_only=true`. Output đó mang provenance
`PINNED_TRANSLATOR_FALLBACK`, không ghi ngược vào Human authority.

## 5. Visual/OCR/ASR execution

Mỗi visual clue đã authorize dùng đúng:

```text
arm1=authoritative_en
arm2=authoritative_en
arm3=exact_vi
```

Plan phải có đúng atomic set `arm1, arm2, arm3`, đúng `top_k=100` mỗi arm. Tất
cả required English binding được resolve trước retrieval đầu tiên; một required
binding lỗi làm toàn envelope có `0` supplemental call. Output của một clue chỉ
được commit khi cả ba arm hoàn tất; partial attempt do timeout/failure không
được đưa vào candidate/evidence.

OCR-B gọi thẳng gate và `OcrIndex.search` T3.2 với `top_k=300` từ work item. Mỗi
`OcrSourceOccurrence(video_id,n)` được giữ thành evidence riêng dù nhiều
occurrence trỏ về cùng `(video_id,frame_idx)`. Candidate là union representation,
không intersection và không Phase 3 fusion.

ASR giữ nguyên `requested_unavailable`, runtime call count bằng `0`; không thêm
model, transcript index hay web API.

## 6. Caps, timeout và accounting

Executor xác minh lại `ExecutionPlanEnvelopeV1` với source plan, capability
intents và locked profile trước call đầu tiên. Runtime lấy mọi cap/top-k/deadline
từ plan/profile, không tạo authority thứ hai. Sidecar ghi:

- raw baseline invocation count;
- supplemental và per-channel call count;
- returned rows, unique candidates, evidence records/bytes;
- timeout, unavailable channel và stop reason.

Mỗi synchronous adapter chạy qua một bounded worker future với per-channel
timeout và remaining total deadline, không retry. Required timeout dừng envelope
và trả `raw_only`; OCR/optional failure trả `partial` theo plan.

## 7. OFF path và production-order safety

Test so sánh cùng request khi flag vắng và khi `false`, đồng thời bọc
`run_arm` để kiểm tra input. Hai response tương đương sau khi bỏ timing
không-deterministic; sidecar loader bị thay bằng hàm ném lỗi nhưng không được
gọi. Arm inputs, translation, OCR legacy, result order và ranking đều giữ
nguyên.

Khi flag `true`, legacy results vẫn hiện diện và giữ đúng thứ tự; sidecar có
plan/authority/usage identity. Runtime record luôn khai:

```text
production_order_replaced=false
early_modality_intersection_used=false
phase3_fusion_applied=false
asr_runtime_call_count=0
```

## 8. Test evidence

Kiểm thử chạy tại exact-LF detached checkout của commit
`6cc3b74c1251c4c90dc0d3b771ac7bc6b92c4846`:

```text
TARGETED_TESTS=PASS — 327 passed
FULL_BACKEND_TESTS=PASS — 1731 passed, 7 skipped, 407 subtests passed
FULL_BACKEND_WARNING_COUNT=1 — pre-existing faster-whisper not installed warning
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — ruff format --check backend scripts pipelines tests; 266 files
DIFF_CHECK=PASS
FRONTEND_CHANGED=false
FRONTEND_TESTS=NOT_REQUIRED
```

Targeted matrix bao gồm exact authority/tamper, 41 bindings, fallback local-only,
atomic input, 3/6/9 visual calls, required/optional binding failure, Phase 2A
properties, OCR one-to-many, ASR unavailable, wall-clock timeout/no retry,
OFF/ON API, toàn bộ Phase 1A/1B/1C/2A và q16.

q16 regression xác nhận:

```text
Q16_N_EVENTS=3
Q16_SEMANTIC_CLUE_COUNT=3
Q16_PER_CLUE_ENGLISH_BINDING_COUNT=3
Q16_SUBMISSION_WIDTH=3
```

## 9. Immutability và primary-worktree safety

Frozen Phase 1B, Phase 1C, Phase 2A, Phase 0B, q16 và Per-Clue English authority
paths không nằm trong implementation diff và giữ nguyên Git blobs.

Primary worktree được quét bằng
`PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2` trước và sau:

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_SESSION=false
```

Không push, merge, reset, clean, stash, rebase, xóa hay ghi đè file người dùng.

## 10. Rủi ro còn lại và hard stop

```text
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=2
```

- `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`: Windows `core.autocrlf=true` vẫn có
  thể materialize một số frozen JSONL thành CRLF; loader authority mới dùng
  exact Git blob fallback và full validation, còn verification dùng LF checkout.
- `IN_FLIGHT_SYNC_ADAPTER_CANCELLATION_LIMITATION`: timeout trả quyền điều khiển,
  không retry và không commit partial evidence, nhưng Python không thể cưỡng bức
  kết thúc native retrieval đang chạy trong worker thread. Independent review
  cần đánh giá risk này trước promotion.

Không có performance promotion run trong phiên này. Các ceiling `2812 ms` và
`4891 MiB` vẫn giữ nguyên authority; chúng chưa được đánh giá cho runtime mới.

Hard stop sau implementation: không push, không merge, không bật default, không
chạy/triển khai ASR, không Phase 3 fusion, không temporal DP và không tuyên bố
runtime GO.
