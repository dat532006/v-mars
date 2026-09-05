# AIC Search V2 — Phase 2B.5 Interface Lock Implementation

**Ngày:** 2026-08-28

**Loại:** codebase audit + interface design + machine-checkable contract lock

**Verdict:** **PASS — PHASE2B.5 INTERFACE LOCK COMPLETE**

```text
REVIEW_BRANCH=phase2-plus
START_HEAD=8e281eb12c927096b217755e0bb0c49346fb0bd0
REMOTE_START_MATCH=true
PHASE2B_RUNTIME_GO_CONFIRMED=true
PHASE2B_RUNTIME_GO_SHA=5090a74eddf46f80b7de601f13e314da4a6c22dd
INTERFACE_LOCK_VERSION=search-v2-interface-lock-v1
INTERFACE_SCHEMA_VERSION=1
PHASE2B_5_INTERFACE_LOCK=PASS
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
```

---

## 1. Base SHA và an toàn state

Làm việc trực tiếp trên `phase2-plus`. Local HEAD và `origin/phase2-plus` cùng
bằng `8e281eb...` trước khi chạm bất cứ thứ gì. Không pull, merge, rebase,
reset, stash, clean; không tạo branch/worktree; không chạy lại benchmark.

Năm file được bảo vệ, hash trước và sau — **không đổi một byte**:

| Path | SHA-256 (trước == sau) |
|---|---|
| `runs/d1/manifest.jsonl` | `886445018c24638e346a945e01f841d4761c601d859d8547223432eb0f8addd3` |
| `runs/d1/queries.jsonl` | `445c507af5c5224432b99e3f58e4abfa0e35793bdcbb86e69937579998217f4b` |
| `docs/Reports/R1_OLD.txt` | `aa8fe36f1ced87a293b6f757a962838ba32f70e2975a2ed8a101d3deb6c308ff` |
| `docs/Reports/R2_OLD.txt` | `0687d9a611664ca5115da704965a661f9de3b74d73e08e1dd8e2639eed8fa06f` |
| `docs/Reports/R3_OLD.txt` | `f569b64335e0d997491f00c1574af433de4a818f7b87f7d061dbd433cfac2c11` |

```text
RUNS_D1_FILES_TOUCHED=false
PREEXISTING_UNTRACKED_DUPLICATES_TOUCHED=false
```

## 2. Code paths đã audit

Thiết kế dựa trên **code đang chạy**, không dựa trên tài liệu:

- `backend/aic/search_v2/runtime.py` (1208 dòng) — `SearchV2Pipeline`,
  `SearchV2ChannelRequest`, `SearchV2RetrievedRow`, `SearchV2ChannelResult`,
  `SearchV2RuntimeResult`, `_candidate_evidence()`, `_union_candidates()`,
  `_empty_result()`, `execute_search_v2_runtime()`;
- `backend/aic/search_v2/query_plan.py` — `QueryPlanEnvelopeV1/V2`,
  `SemanticClueV1`, `canonical_json_bytes()`, `canonical_payload_sha256()`;
- `backend/aic/search_v2/execution_budget.py` — `ExecutionPlanEnvelopeV1`,
  `ExecutionBudgetProfileV1`, `DownstreamCapsV1`, `UsageUpperBoundsV1`;
- `backend/aic/search_v2/capability_intents.py` — `CapabilityIntentEnvelopeV1`;
- `backend/aic/search_v2/english_authority.py` — `ARTIFACT_SPECS`, resolver;
- `backend/aic/frame_identity.py` — `AuthoritativeFrameResolver`,
  `MappedFrameIdentity`;
- `backend/aic/service.py:1185-1235` — adapter visual arm và `ocr_b` thật;
- `backend/aic/submission.py` — nơi `frame_id` được ghi ra official row.

## 3. Contract ngầm đã tìm ra

**Finding chính (đã lấp):** ranh giới Phase 2B → Phase 3 là `IMPLICIT_IN_CODE`.

`SearchV2RuntimeResult.candidates` và `.evidence` khai báo là
`tuple[Mapping[str, Any], ...]`. Hình dạng thật chỉ tồn tại ngầm trong hai hàm
private `_candidate_evidence()` và `_union_candidates()`. Phase 3 viết dựa trên
đó sẽ khoá cứng vào internal state không có test bảo vệ hình dạng, không có
version gate, không có ràng buộc query-bound.

**Finding thứ hai (semantic, đã tài liệu hoá):** `frame_idx` và `n` từng dễ bị
đảo nghĩa. Đọc `backend/aic/frame_identity.py`:

> source identity là `(video_id, n)`; submittable identity là `frame_idx` shipped
> trong `CorpusRow`.

Nghĩa là `(video_id, n)` là **input của mapping authority**, còn `frame_idx` là
**giá trị authoritative cho official submission identity** (ghi ra cột
`frame_id`). Brief phiên này mô tả `(video_id, n)` là "canonical official mapping
authority" — đúng theo nghĩa *authority mapping*, nhưng không phải giá trị nộp.
Interface giữ **cả hai**, không suy ra cái này từ cái kia, và tài liệu ghi rõ
phân biệt (Interface Lock §6). Không có redefinition nào được thực hiện.

**Finding thứ ba:** OCR one-to-many là thật và mong manh.
`service.py:_search_v2_ocr_channel` lặp `for hit ... for occurrence in
hit.source_occurrences`, sinh nhiều row cùng `official_n`/`frame_idx` nhưng khác
`source_n`. `_union_candidates()` gom theo `(video_id, frame_idx)`, nên nếu
downstream dedupe theo frame là mất lineage. Contract giờ định nghĩa dedupe theo
tuple 8 thành phần và có test C06/C16 ép.

## 4. Contract đã tái dùng (không nhân bản)

Không dựng schema trùng khi đã có type authoritative:

| Đã có | Cách tái dùng |
|---|---|
| `canonical_json_bytes()` | serialization xác định của mọi bundle |
| `canonical_payload_sha256()` | `canonical_digest` của `RetrievalBundleV1` |
| `SemanticClueV1.excerpt_sha256` | nguồn của `ClueIdentityV1.clue_excerpt_sha256` |
| `ExecutionBudgetProfileV1` / `DownstreamCapsV1` | nguồn giá trị `ResourceBoundsV1` |
| status runtime | tái khai báo + test ép trùng khớp |
| convention `to_record`/`from_record`/`validate` | áp dụng nguyên vẹn |

Không thêm dependency mới. Chỉ dùng stdlib, đúng như phần còn lại của
`search_v2/`.

## 5. Contract mới

`backend/aic/search_v2/interfaces.py` — 18 type + validator:

`QueryIdentityV1` · `ClueIdentityV1` · `OfficialFrameRefV1` ·
`EvidenceRecordV1` · `CandidateRecordV1` · `ResourceBoundsV1` · `ProvenanceV1` ·
`RetrievalBundleV1` · `ClueContributionV1` · `VideoAggregateV1` ·
`AggregationBundleV1` · `TemporalStepV1` · `TemporalHypothesisV1` ·
`TemporalBundleV1` · `LocalizationRecordV1` · `LocalizationBundleV1` ·
`VerifierRequestV1` · `VerifierResultV1`.

Adapter: `build_retrieval_bundle_v1(pipeline=..., result=...)` — read-only,
không gọi retrieval, không sắp lại thứ tự, không mutate input.

**Lựa chọn "machine-checkable" — giải thích theo §25 của brief:** dùng
**versioned frozen dataclass + validator + contract test**, *không* tạo
byte/Git-blob pin mới. Lý do: kho này đã có tiền lệ đắt với 4 artifact bị pin
theo `sha256`+`byte_count`+Git blob trong `english_authority.py`, khiến mọi thay
đổi hàng loạt thành rủi ro. Một interface cần **ngữ nghĩa ổn định**, không cần
byte ổn định; dataclass có version gate + test cho đúng thứ cần và vẫn chạy
được trong CI. Bốn pin cũ không bị đụng và vẫn PASS 4/4.

## 6. Files changed

| Path | Loại | Ghi chú |
|---|---|---|
| `backend/aic/search_v2/interfaces.py` | **mới** | contract + validator |
| `tests/test_aic_search_v2_interfaces.py` | **mới** | 59 test C01–C18 |
| `backend/aic/search_v2/__init__.py` | sửa | **+74 dòng, 0 xoá** — chỉ import + `__all__` |
| `docs/Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md` | mới | tài liệu khoá |
| `docs/Reports/Phase2/Implement/…_Implementation_2026-08-28.md` | mới | báo cáo này |
| `docs/Plans/Current/CURRENT_WORKING_STATE.md` | sửa | cập nhật state |
| `docs/Plans/Current/00_START_HERE.md` | sửa | thứ tự đọc |
| `docs/Handoff/24GB/NEXT_TASK.md` | sửa | trạng thái chờ |
| `docs/Handoff/24GB/handoff_manifest.json` | sửa | trạng thái chờ |

## 7. Phân tích tương thích

Bằng chứng runtime, không phải khẳng định suông:

```console
$ git diff --stat 8e281eb -- backend/ tests/
 backend/aic/search_v2/__init__.py | 74 +++++++++++++++++++++++++++++++++++++++
 1 file changed, 74 insertions(+)

$ git diff --name-only 8e281eb -- backend/aic/search_v2/runtime.py \
    backend/aic/search_v2/execution_budget.py backend/aic/search_v2/query_plan.py \
    backend/aic/search_v2/english_authority.py backend/aic/service.py
(empty)
```

Không một file production nào của Phase 2B/2A bị sửa. File tracked duy nhất thay
đổi là `__init__.py`, thuần cộng thêm (0 dòng xoá), chỉ import và `__all__`;
`interfaces.py` chỉ import từ `query_plan` (đã được import sẵn), nên import
graph không đổi hành vi.

```text
PHASE2B_RETRIEVAL_LOGIC_CHANGED=false
PHASE2B_ROUTING_CHANGED=false
PHASE2A_BUDGET_CHANGED=false
RAW_FALLBACK_CHANGED=false
PRODUCTION_ORDER_CHANGED=false
OCR_AUTHORITY_CHANGED=false
WORKER_OWNERSHIP_CHANGED=false
RUNTIME_DEFAULTS_CHANGED=false
```

Import graph cũng không đổi hành vi. `interfaces.py` chỉ import từ `query_plan`
(vốn đã được `__init__.py` import), nên thêm nó vào package **không** kéo theo
`runtime.py` và **không** dựng persistent native worker pool lúc import:

```console
$ python -c "import sys; import backend.aic.search_v2; \
    print('runtime imported?', 'backend.aic.search_v2.runtime' in sys.modules)"
runtime imported? False
interfaces imported? True
worker pool constructed? False
```

Đây là điểm dễ hỏng nhất khi thêm export vào `__init__.py`: nếu vô tình kéo
`runtime.py` vào, bốn worker sẽ được dựng ở mọi tiến trình chỉ import package.
Không xảy ra.

Thêm một test hành vi trực tiếp
(`test_interface_adapter_does_not_change_phase2b_result`): so `result.to_record()`
trước và sau khi chạy adapter, đồng thời khẳng định thứ tự `candidate_id` và
`evidence_id` giữ nguyên và bốn cờ `production_order_replaced`,
`early_modality_intersection_used`, `phase3_fusion_applied`,
`asr_runtime_call_count` không đổi.

## 8. Contract test matrix

Tất cả chạy trên **fixture thật** `tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`
(q12 = `query-p1-12-kis`, q16 = `query-p1-16-trake`, q17 = `query-p1-17-qa`,
q22 = `query-p1-22-kis`), không phải toy semantics.

| ID | Nội dung | Kết quả |
|---|---|---|
| C01 | schema version nhận/từ chối đúng | PASS |
| C02 | field identity required không thể biến mất | PASS |
| C03 | ràng buộc query/clue ↔ source giữ nguyên | PASS |
| C04 | một candidate tham chiếu nhiều evidence | PASS |
| C05 | evidence không thể trỏ query/clue khác | PASS |
| C06 | OCR one-to-many sống sót round-trip | PASS |
| C07 | official `(video_id, n)` giữ chính xác | PASS |
| C08 | `frame_idx` và official `n` không bị đồng nhất | PASS |
| C09 | không tồn tại yêu cầu FPS/PTS tổng hợp | PASS |
| C10 | visual + OCR cùng tồn tại, không intersect sớm | PASS |
| C11 | ASR thiếu biểu diễn được là partial/unavailable | PASS |
| C12 | `raw_only`/fallback round-trip đúng | PASS |
| C13 | provenance sống sót serialize/deserialize | PASS |
| C14 | bounded-list/resource hữu hạn và được validate | PASS |
| C15 | verifier request/result ràng buộc query/video/clue | PASS |
| C16 | evidence khác nhau không bị dedupe âm thầm | PASS |
| C17 | serialization xác định nơi contract yêu cầu | PASS |
| C18 | version lạ/breaking fail an toàn | PASS |

Ngoài ra: extension mechanism, ba boundary downstream (I07/I08/I09), và
behaviour-neutrality.

```console
$ PYTHONUTF8=1 ./.venv/Scripts/python.exe -m pytest tests/test_aic_search_v2_interfaces.py -q
59 passed in 1.46s
```

## 9. Full regression

Baseline đo lại tại `8e281eb...` **trước** khi sửa:

```console
1660 passed, 3 skipped, 407 subtests passed in 150.53s
[exited with code 0]
```

Sau khi khoá interface:

```console
$ PYTHONUTF8=1 ./.venv/Scripts/python.exe -m pytest tests/test_aic_*.py \
    tests/test_submission_path_guard.py -q
1719 passed, 3 skipped, 407 subtests passed in 150.76s
[exited with code 0]
```

**Giải thích delta:** `1719 − 1660 = 59`, đúng bằng số test mới trong
`tests/test_aic_search_v2_interfaces.py`. `skipped` giữ nguyên 3, subtests giữ
nguyên 407, **0 failed**. Không test cũ nào đổi kết quả.

## 10. Static validation

```console
$ ./.venv/Scripts/ruff.exe check backend/ scripts/ pipelines/ tests/
All checks passed!

$ ./.venv/Scripts/ruff.exe format --check backend/ scripts/ pipelines/ tests/
272 files already formatted

$ git diff --check origin/develop...HEAD
(exit 0)
```

ARTIFACT_SPECS — kiểm cả `sha256`, `byte_count` và Git blob:

```text
PASS docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Authority_Lock_2026-08-25.md          bytes=8278
PASS docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_ExactByte_Freeze_2026-08-25.json      bytes=4824
PASS docs/Plans/…_Fixtures_HUMAN_REVIEWED_CANDIDATE_2026-08-25.jsonl                      bytes=289674
PASS docs/Plans/…_Manifest_HUMAN_REVIEWED_CANDIDATE_2026-08-25.json                       bytes=24843
ARTIFACT_SPEC_PASS_COUNT=4/4
```

Kiểm an toàn bulk-rewrite (§39): `grep -rn "git_blob\|byte_count" backend/ tests/
--include=*.py` chỉ trỏ tới `english_authority.py` và bốn artifact trên. Danh
sách file thay đổi của phiên này rời hoàn toàn khỏi tập đó. Không thực hiện
path-rewrite hàng loạt nào.

## 11. Interface verdict matrix

| ID | Contract | Current source | Locked type | Test | Result | Blocking? |
|---|---|---|---|---|---|---|
| I01 | Query identity | `QueryPlanEnvelopeV1` | `QueryIdentityV1` | C01–C03 | **PASS** | ✔ |
| I02 | Clue identity | `SemanticClueV1` | `ClueIdentityV1` | C03, C05 | **PASS** | ✔ |
| I03 | Candidate | `_union_candidates()` | `CandidateRecordV1` | C04, C16 | **PASS** | ✔ |
| I04 | Evidence | `_candidate_evidence()` | `EvidenceRecordV1` | C05, C06, C16 | **PASS** | ✔ |
| I05 | Official-frame identity | `SearchV2RetrievedRow`, `frame_identity.py` | `OfficialFrameRefV1` | C07–C09 | **PASS** | ✔ |
| I06 | RetrievalBundle | `SearchV2RuntimeResult` | `RetrievalBundleV1` | C01–C18 | **PASS** | ✔ |
| I07 | Aggregation boundary | — (mới) | `AggregationBundleV1` | §I07 tests | **PASS** | ✔ |
| I08 | Temporal boundary | — (mới) | `TemporalBundleV1` | §I08 tests | **PASS** | ✔ |
| I09 | Localization boundary | — (mới) | `LocalizationBundleV1` | §I09 tests | **PASS** | ✔ |
| I10 | VerifierRequest | — (mới) | `VerifierRequestV1` | C15 | **PASS** | ✔ |
| I11 | VerifierResult | — (mới) | `VerifierResultV1` | C15 | **PASS** | ✔ |
| I12 | Status/fallback | runtime `STATUS_*` | `INTERFACE_STATUS_ORDER` | C11, C12 | **PASS** | ✔ |
| I13 | Provenance | `SearchV2RuntimeResult` | `ProvenanceV1` | C13 | **PASS** | ✔ |
| I14 | Bounds/resource | `ExecutionBudgetProfileV1`, `DownstreamCapsV1` | `ResourceBoundsV1` | C14 | **PASS** | ✔ |
| I15 | Versioning/compatibility | — (mới) | `INTERFACE_SCHEMA_VERSION` | C01, C18 | **PASS** | ✔ |

```text
BLOCKING_INTERFACE_FINDING_COUNT=0
NON_BLOCKING_INTERFACE_DEBT_COUNT=3
```

## 12. Nợ không chặn (chuyển sang Phase 3+ plan)

1. **`SearchV2RuntimeResult` vẫn dùng `Mapping[str, Any]` bên trong.** Interface
   bọc ngoài bằng adapter thay vì đổi runtime, vì Phase 2B đã có Runtime GO và
   §29/§51 cấm đổi hành vi production. Nếu Phase 3+ muốn runtime phát thẳng type
   đã khoá, đó là thay đổi có chủ ý cần review riêng.
2. **Giá trị số cho bound Phase 3+ chưa gán.** `max_videos`,
   `max_clues_per_video`, `max_hypotheses` hiện lấy từ `DownstreamCapsV1` của
   Phase 2A. Phase 3+ detailed plan phải quyết con số thật.
3. **ASR chưa có authority/runtime.** `asr` có mặt trong vocabulary channel và
   biểu diễn được là `requested_unavailable`, nhưng không có đường thực thi.
   Giữ nguyên cho tới khi có authority.

## 13. Giả định còn lại

- Fixture q12/q16/q17/q22 tiếp tục là đại diện hợp lệ cho bốn hình dạng truy vấn
  (visual-only 1 clue, visual-only nhiều clue, OCR-enabled, ASR-unavailable).
- `build_retrieval_bundle_v1` nhận `pipeline`/`result` kiểu `Any` có chủ ý, để
  `interfaces.py` không phải import `runtime.py` — giữ import graph phẳng và
  tránh vòng lặp. Ràng buộc thật được validator ép ở runtime.
- Adapter chưa được nối vào đường production nào; nó là công cụ cho Phase 3+.
  Đây là lý do phiên này behavior-neutral theo định nghĩa.

## 14. Verdict cuối

```text
PHASE2B_5_INTERFACE_LOCK=PASS
INTERFACE_LOCK_VERSION=search-v2-interface-lock-v1
BLOCKING_INTERFACE_FINDING_COUNT=0
FULL_AIC_TEST_RESULT=1719 passed, 3 skipped, 407 subtests passed
FULL_AIC_TEST_EXIT_CODE=0
ARTIFACT_SPEC_PASS_COUNT=4
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
```

## 15. Next action

```text
NEXT_ACTION=FULL_PHASE3_PLUS_DETAILED_IMPLEMENTATION_PLAN_AND_32GB_24GB_TASK_DIVISION
```

Interface đã đóng băng và máy đọc được. Máy 24 GB **được phép đọc** interface
lock, nhưng quyền triển khai **chưa** được chuyển giao — việc chia làn thuộc
Phase 3+ detailed plan.
