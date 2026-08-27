# AIC Search V2 — Phase 2B.5 Interface Lock V1

**Ngày:** 2026-08-28

**Loại:** authoritative current-plan document — cross-phase contract freeze

```text
INTERFACE_LOCK_VERSION=search-v2-interface-lock-v1
INTERFACE_SCHEMA_VERSION=1
MACHINE_CHECKABLE_CONTRACT=backend/aic/search_v2/interfaces.py
CONTRACT_TESTS=tests/test_aic_search_v2_interfaces.py
PHASE2B_RUNTIME_GO=true
PHASE2B_RUNTIME_GO_SHA=5090a74eddf46f80b7de601f13e314da4a6c22dd
PHASE2B_5_INTERFACE_LOCK=PASS
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
```

---

## 1. Scope và non-goals

Phase 2B.5 đóng băng **con đường giữa các phase**, không xây các phase đó.

**Trong scope — đã khoá:**

- ý nghĩa của dữ liệu đi qua mỗi ranh giới;
- cách identity/provenance được giữ nguyên;
- cái gì downstream được phép dựa vào;
- ý nghĩa của status/failure/fallback;
- quy tắc version và tương thích;
- ngữ nghĩa của bounded work.

**Ngoài scope — cố ý KHÔNG khoá:**

fusion formula · scoring weights · score normalization · temporal DP ·
within-video reranker · generic refinement · verifier model/architecture ·
counting algorithm · TRAKE solver · QA model/prompt · ASR retrieval.

Những thứ đó thuộc Phase 3+ detailed plan. Interface này để chúng **thay đổi
thuật toán mà không đổi nghĩa contract**.

## 2. Ranh giới nguồn Phase 2B hiện tại

Nguồn sự thật là code đang chạy, không phải tài liệu lịch sử.

| Thành phần | Path | Vai trò |
|---|---|---|
| Phase 1A plan | `backend/aic/search_v2/query_plan.py` | `QueryPlanEnvelopeV1` — raw source envelope |
| Phase 1B semantic | `backend/aic/search_v2/semantic_structurer.py` | `QueryPlanEnvelopeV2` + `SemanticClueV1` |
| Phase 1C intents | `backend/aic/search_v2/capability_intents.py` | `CapabilityIntentEnvelopeV1` |
| Phase 2A budget | `backend/aic/search_v2/execution_budget.py` | `ExecutionPlanEnvelopeV1`, `DownstreamCapsV1` |
| Phase 2B runtime | `backend/aic/search_v2/runtime.py` | `SearchV2RuntimeResult` |
| Frame identity | `backend/aic/frame_identity.py` | `AuthoritativeFrameResolver` |

Trạng thái contract **trước** phiên này:

| Ranh giới | Trạng thái trước |
|---|---|
| QueryPlan / Intents / ExecutionPlan | `EXPLICIT_AND_TESTED` |
| `SearchV2ChannelRequest` / `RetrievedRow` | `EXPLICIT_AND_TESTED` |
| **Phase 2B → Phase 3 (candidates/evidence)** | **`IMPLICIT_IN_CODE`** |
| Aggregation / Temporal / Localization | `MISSING` |
| VerifierRequest / VerifierResult | `MISSING` |

Lỗ hổng cốt lõi: `SearchV2RuntimeResult.candidates` và `.evidence` được khai báo
là `tuple[Mapping[str, Any], ...]` — dict không kiểu, hình dạng chỉ tồn tại
ngầm trong `_candidate_evidence()` và `_union_candidates()`. Phase 3 viết dựa
trên đó sẽ phụ thuộc vào internal state không có gì bảo vệ.

Phase 2B.5 lấp đúng lỗ hổng này, **không sửa runtime**.

## 3. Interface inventory

| ID | Contract | Type đã khoá |
|---|---|---|
| I01 | Query identity | `QueryIdentityV1` |
| I02 | Clue identity | `ClueIdentityV1` |
| I03 | Candidate | `CandidateRecordV1` |
| I04 | Evidence | `EvidenceRecordV1` |
| I05 | Official frame identity | `OfficialFrameRefV1` |
| I06 | Retrieval bundle (2B→3) | `RetrievalBundleV1` |
| I07 | Aggregation boundary (3→4) | `AggregationBundleV1`, `VideoAggregateV1`, `ClueContributionV1` |
| I08 | Temporal boundary (4→5) | `TemporalBundleV1`, `TemporalHypothesisV1`, `TemporalStepV1` |
| I09 | Localization boundary (5→6) | `LocalizationBundleV1`, `LocalizationRecordV1` |
| I10 | Verifier request | `VerifierRequestV1` |
| I11 | Verifier result | `VerifierResultV1` |
| I12 | Status / fallback | `INTERFACE_STATUS_ORDER` + hai tập phân hoạch |
| I13 | Provenance | `ProvenanceV1` |
| I14 | Bounds / resource | `ResourceBoundsV1` |
| I15 | Versioning / compatibility | `INTERFACE_SCHEMA_VERSION`, `INTERFACE_VERSION` |

Các type dùng chung được **lồng nhau**, không nhân bản: `QueryIdentityV1`,
`ProvenanceV1`, `ResourceBoundsV1` và `OfficialFrameRefV1` xuất hiện lại trong
mọi bundle downstream thay vì mỗi phase tự định nghĩa một biến thể.

## 4. Chính sách versioning

```text
INTERFACE_SCHEMA_VERSION = 1          # int, kiểm tra chặt
INTERFACE_VERSION = "search-v2-interface-lock-v1"
```

Mọi `from_record()` gọi `_require_schema_version()`; version khác `1` bị từ chối
ngay với thông điệp nêu rõ cần interface version mới. Không có "best effort
parse", không degrade âm thầm.

**Breaking change** (bắt buộc interface version mới + migration tường minh):

- xoá một field required;
- đổi ý nghĩa một field;
- đổi ngữ nghĩa identity;
- đổi ý nghĩa một enum/status.

**Non-breaking** (được phép trong V1):

- thêm metadata optional qua `extensions` / `payload`.

Cấm mutate ngữ nghĩa V1 tại chỗ. Nếu Phase 3+ cần hình dạng khác → `...V2`.

## 5. I01/I02 — Query và Clue identity

| Field | Type | Req | Ý nghĩa | Producer | Consumer | Invariant |
|---|---|---|---|---|---|---|
| `query_id` | `str` | ✔ | định danh truy vấn | Phase 1A | mọi phase | non-empty; không tái sinh |
| `query_type` | `str` | ✔ | `kis`/`qa`/`trake` | Phase 1A | mọi phase | non-empty |
| `source_sha256` | `str` | ✔ | sha256 của source text gốc | Phase 1A | mọi phase | 64 hex thường |
| `source_plan_digest` | `str` | ✔ | digest Phase 1B | Phase 1B | mọi phase | 64 hex |
| `execution_plan_digest` | `str` | ✔ | digest Phase 2A | Phase 2A | mọi phase | 64 hex |

| Field | Type | Req | Ý nghĩa | Invariant |
|---|---|---|---|---|
| `clue_id` | `str` | ✔ | định danh clue trong truy vấn | non-empty, duy nhất trong bundle |
| `clue_excerpt_sha256` | `str` | ✔ | sha256 của đúng đoạn source | 64 hex; khớp Phase 1B `excerpt_sha256` |
| `required` | `bool` | ✔ | clue bắt buộc hay optional | — |
| `temporal_role` | `str` | ✔ | vai trò thời gian do Phase 1B gán | non-empty |

**Ràng buộc query-bound (được test ép):**

- evidence có `query_id` khác bundle → `InterfaceLockError`;
- evidence mang `source_plan_digest`/`execution_plan_digest` lạ → lỗi;
- evidence trỏ `clue_id` không có trong `clues` → lỗi;
- cùng `clue_id` nhưng `clue_excerpt_sha256` khác → lỗi (không cho "clue cùng
  tên, chữ khác").

Không phase nào được: mượn clue của truy vấn khác, tái sinh clue với text khác
mà giữ ID, thay `source_sha256`, hoặc chế clue tổng hợp.

## 6. I05 — Official frame identity (hard blocker)

Đây là chỗ dễ sai nhất. Hai số nguyên **khác nhau**, không được đồng nhất:

| Khái niệm | Ý nghĩa thật trong code |
|---|---|
| `n` | **BTC keyframe ordinal**. `(video_id, n)` là *source identity* và là **input** của mapping authority `AuthoritativeFrameResolver`. |
| `frame_idx` | Giá trị **shipped** trong `CorpusRow` — chính là `frame_id` ghi ra official submission row. Đây là *submittable identity*. |

Mapping canonical xảy ra ở `backend/aic/frame_identity.py`:
`AuthoritativeFrameResolver.resolve(video_id, n) -> MappedFrameIdentity(video_id, n, frame_idx)`.
Resolver fail-closed khi trùng `(video_id, n)` hoặc thiếu row — không đoán.

**Giá trị authoritative cho official submission identity là `frame_idx`.**
`n` là ordinal nguồn dùng để tra ra nó. Nhiều `n` có thể hợp lệ cùng ra một
`frame_idx`; điều ngược lại thì không.

`OfficialFrameRefV1` mang **cả hai** và không suy ra cái này từ cái kia:

| Field | Type | Req | Ý nghĩa | Invariant |
|---|---|---|---|---|
| `video_id` | `str` | ✔ | video chứa frame | non-empty |
| `frame_idx` | `int` | ✔ | submittable identity | `>= 0` |
| `official_n` | `int \| None` | ✖ | BTC ordinal do arm khẳng định | `>= 1` hoặc `None` |
| `source_video_id` | `str \| None` | ✖ | video của occurrence nguồn | non-empty hoặc `None` |
| `source_n` | `int \| None` | ✖ | ordinal của occurrence nguồn | `>= 1` hoặc `None` |

`official_n = None` nghĩa là **"arm này không khẳng định ordinal nguồn"** — không
phải `0`, không phải "chưa biết nhưng đoán được". Visual arm đặt `official_n`
chỉ khi `slot.frame_id == anchor.frame_idx`; ngược lại để `None`. Đó là hành vi
Phase 2B đã được duyệt và interface giữ nguyên.

**Cấm tuyệt đối:** synthesize FPS · synthesize PTS · timestamp đoán · suy ra `n`
· remap lossy. Test `C09` quét toàn bộ payload và fail nếu chuỗi `fps`, `pts`,
`pts_time`, `timestamp_ms`, `seconds` xuất hiện ở bất kỳ đâu.

## 7. I03 — Candidate

| Field | Type | Req | Ý nghĩa | Invariant |
|---|---|---|---|---|
| `candidate_id` | `str` | ✔ | ID ổn định trong bundle | non-empty |
| `video_id` | `str` | ✔ | video | non-empty |
| `frame_idx` | `int` | ✔ | submittable identity | `>= 0` |
| `evidence_ids` | `tuple[str, ...]` | ✔ | evidence hỗ trợ | `>= 1`, unique, giữ thứ tự producer |

Candidate được dedupe theo `(video_id, frame_idx)` — đúng như `_union_candidates()`
hiện tại.

**Candidate identity KHÔNG hàm ý "một candidate = một evidence".** Một candidate
thường có nhiều evidence từ nhiều arm và nhiều modality. Validator ép:

- candidate rỗng evidence → lỗi;
- candidate trỏ evidence không tồn tại → lỗi;
- candidate trỏ evidence của `(video_id, frame_idx)` khác → lỗi;
- hai candidate cùng `(video_id, frame_idx)` → lỗi;
- evidence không được candidate nào tham chiếu → lỗi (không cho evidence mồ côi).

## 8. I04 — Evidence

Evidence là **first-class**, không phải phụ lục của candidate.

| Field | Type | Req | Ý nghĩa | Invariant |
|---|---|---|---|---|
| `evidence_id` | `str` | ✔ | ID duy nhất trong bundle | non-empty |
| `query_id` | `str` | ✔ | truy vấn nguồn | == bundle query |
| `source_plan_digest` | `str` | ✔ | Phase 1B digest | == bundle |
| `execution_plan_digest` | `str` | ✔ | Phase 2A digest | == bundle |
| `clue_id` | `str` | ✔ | clue nguồn | ∈ `clues` |
| `clue_excerpt_sha256` | `str` | ✔ | excerpt nguồn | khớp clue |
| `capability` | `str` | ✔ | `visual`/`ocr`/`asr` | ∈ `CAPABILITIES` |
| `channel_id` | `str` | ✔ | `arm1..3`/`ocr_b`/`asr` | ∈ `CHANNELS` |
| `frame` | `OfficialFrameRefV1` | ✔ | identity + provenance frame | xem §6 |
| `rank` | `int` | ✔ | hạng quan sát từ retrieval | `>= 1` |
| `score` | `float` | ✔ | điểm quan sát từ retrieval | hữu hạn |
| `query_text_sha256` | `str` | ✔ | sha256 text thực sự dùng | 64 hex |
| `query_en_sha256` | `str \| None` | ✖ | provenance bản dịch EN | 64 hex hoặc `None` |
| `binding_provenance` | `str` | ✔ | `ORIGINAL_VI` / `ORIGINAL_VI_OCR` / authority binding | non-empty |

### OCR one-to-many — phải sống sót

Adapter OCR trong `backend/aic/service.py` chạy:

```python
for hit in hits:
    for occurrence in hit.source_occurrences:
        rows.append(SearchV2RetrievedRow(..., official_n=hit.row.n,
                                         source_n=occurrence.record.n, ...))
```

Một OCR logical hit nở ra **nhiều occurrence nguồn**, tất cả trỏ về cùng một
official frame nhưng khác `source_n`. Ví dụ thật (q17, `ocr_b`):

```json
{"evidence_id": "ev-000007", "channel_id": "ocr_b",
 "frame": {"video_id": "L01_V001", "frame_idx": 100, "official_n": 7,
           "source_video_id": "L01_V001", "source_n": 7}, "rank": 1}
{"evidence_id": "ev-000008", "channel_id": "ocr_b",
 "frame": {"video_id": "L01_V001", "frame_idx": 100, "official_n": 7,
           "source_video_id": "L01_V001", "source_n": 8}, "rank": 2}
```

Cả hai treo dưới **một** candidate `cand-000001`. Downstream **không được** thu
gọn về một frame tuỳ ý.

Dedupe được định nghĩa chặt: hai evidence là *giống hệt* chỉ khi trùng cả
`(clue_id, channel_id, video_id, frame_idx, official_n, source_video_id, source_n, rank)`.
Khác `source_n` là **quan sát khác**, giữ nguyên. Trùng hoàn toàn thì fail-closed
(`C16`) — vì đó là dấu hiệu lỗi accounting, không phải dữ liệu thật.

## 9. I06 — RetrievalBundleV1 (Phase 2B → Phase 3, hard lock)

Đây là ranh giới quan trọng nhất. Phase 3 phải aggregate **chỉ từ object này**;
thò tay vào internal Phase 2B là vi phạm contract.

| Field | Type | Req | Ý nghĩa |
|---|---|---|---|
| `schema_version` | `int` | ✔ | `1`; version lạ fail-closed |
| `interface_version` | `str` | ✔ | `search-v2-interface-lock-v1` |
| `query` | `QueryIdentityV1` | ✔ | I01 |
| `clues` | `tuple[ClueIdentityV1, ...]` | ✔ | I02, `clue_id` duy nhất |
| `status` | `str` | ✔ | I12 |
| `stop_reasons` | `tuple[str, ...]` | ✔ | lý do partial/fallback |
| `candidates` | `tuple[CandidateRecordV1, ...]` | ✔ | I03 |
| `evidence` | `tuple[EvidenceRecordV1, ...]` | ✔ | I04 |
| `bounds` | `ResourceBoundsV1` | ✔ | I14 |
| `provenance` | `ProvenanceV1` | ✔ | I13 |
| `usage` | `Mapping[str, Any]` | ✔ | usage record của Phase 2B |
| `extensions` | `Mapping[str, Any]` | ✔ | §23; mặc định `{}` |
| `canonical_digest` | `str` | ✔ | sha256 của mọi field trừ chính nó |

Producer: `build_retrieval_bundle_v1(pipeline=..., result=...)` — adapter
**read-only**, không gọi retrieval, không sắp lại thứ tự, không mutate input.

### Union modality, không intersect sớm

Visual và OCR evidence **cùng tồn tại** trong `evidence`. Một clue thiếu hit ở
modality này vẫn giữ nguyên evidence ở modality khác. Ví dụ thật q17:

```text
sem-001 -> {visual, ocr}
sem-002 -> {visual}          # không OCR authorization, visual KHÔNG bị xoá
```

`EARLY_MODALITY_INTERSECTION_ALLOWED=false`. OCR là **supplemental**.

## 10. I07 — Aggregation boundary (Phase 3 → Phase 4)

Phase 3 tương lai phải group được theo `(video_id, clue_id)` **mà không mất**
candidate identity, evidence ID, channel, score/rank, official frame, clue
provenance.

`ClueContributionV1`: `clue_id` · `candidate_ids` · `evidence_ids` (`>= 1`) ·
`channel_ids` (∈ `CHANNELS`) · `score`.

`VideoAggregateV1`: `video_id` · `contributions` (clue_id duy nhất) ·
`missing_clue_ids` · `score` · `extensions`.

`AggregationBundleV1`: `schema_version` · `interface_version` · `query` ·
`status` · `stop_reasons` · `videos` · `bounds` · `provenance` ·
`source_bundle_digest` · `extensions`.

Invariant đáng chú ý: một clue **không thể** vừa `contributing` vừa `missing`.
`source_bundle_digest` ghim đúng `RetrievalBundleV1` sinh ra nó — provenance giữ
được mà không phải copy cả bundle.

`score` là **container mờ**. Interface không quy định fusion formula, weights hay
normalization. Thuật toán ghi tham số riêng vào `extensions`.

## 11. I08 — Temporal boundary (Phase 4 → Phase 5)

`TemporalStepV1`: `clue_id` · `order_index` · `candidate_ids` · `evidence_ids` ·
`frame` (`OfficialFrameRefV1 | None`) · `score`.

`TemporalHypothesisV1`: `hypothesis_id` · `video_id` · `steps` ·
`missing_clue_ids` · `score` · `extensions`.

`TemporalBundleV1`: như aggregation nhưng mang `hypotheses`, bị chặn bởi
`bounds.max_hypotheses`.

Thứ tự thời gian biểu diễn **chỉ bằng `order_index`**: dense từ `0`, không trùng.
Clue thiếu đi vào `missing_clue_ids` chứ không bị bịa step. Không có temporal DP
ở đây — chỉ hình dạng dữ liệu.

## 12. I09 — Localization boundary (Phase 5 → Phase 6 / verifier)

`LocalizationRecordV1`: `localization_id` · `video_id` · `clue_id` · `frame` ·
`evidence_ids` (`>= 1`) · `score` · `order_index` (`int | None`) · `extensions`.

Invariant: `frame.video_id` phải bằng `video_id` của record. Mỗi localization
giữ **exact official frame identity** và ít nhất một evidence chống lưng.

## 13. I10 — VerifierRequestV1 (interface làn 24 GB)

Một hình dạng input duy nhất cho **mọi** verifier chuyên biệt: count, relation,
negation, comparison, symbolic_sequence, trake, qa.

| Field | Type | Req | Ý nghĩa |
|---|---|---|---|
| `schema_version` / `interface_version` | `int` / `str` | ✔ | version gate |
| `request_id` | `str` | ✔ | định danh request |
| `verifier_type` | `str` | ✔ | ∈ `VERIFIER_TYPES` |
| `query` | `QueryIdentityV1` | ✔ | ràng buộc truy vấn |
| `clues` | `tuple[ClueIdentityV1, ...]` | ✔ | `>= 1` clue liên quan |
| `video_id` | `str` | ✔ | video đang xét |
| `frames` | `tuple[OfficialFrameRefV1, ...]` | ✔ | tập frame bounded |
| `evidence` | `tuple[EvidenceRecordV1, ...]` | ✔ | evidence kèm theo |
| `bounds` | `ResourceBoundsV1` | ✔ | ngân sách/bound |
| `provenance` | `ProvenanceV1` | ✔ | authority nguồn |
| `source_bundle_digest` | `str` | ✔ | bundle nguồn |
| `payload` | `Mapping[str, Any]` | ✔ | vùng mở rộng riêng verifier |

Ràng buộc: frame và evidence phải thuộc đúng `video_id`; evidence phải thuộc
đúng `query_id` và chỉ trỏ clue có trong `clues`; `frames`/`evidence` không vượt
bound đã khai báo.

Input riêng của từng task nằm ở `payload` — thêm verifier mới **không** ép
breaking change lên các verifier khác.

## 14. I11 — VerifierResultV1

| Field | Type | Req | Ý nghĩa |
|---|---|---|---|
| `verifier_type` / `verifier_version` | `str` | ✔ | định danh bộ kiểm |
| `query` / `video_id` / `clue_ids` | — | ✔ | ràng buộc query/video/clue |
| `verdict` | `str` | ✔ | `supported`/`contradicted`/`abstain`/`unavailable` |
| `status` | `str` | ✔ | I12 |
| `reason_code` | `str` | ✔ | mã máy đọc, không phải văn xuôi |
| `confidence` | `float` | ✔ | trong `[0, 1]` |
| `supporting_evidence_ids` | `tuple[str, ...]` | ✔ | evidence ủng hộ |
| `contradicting_evidence_ids` | `tuple[str, ...]` | ✔ | evidence phản bác |
| `frames` | `tuple[OfficialFrameRefV1, ...]` | ✔ | frame liên quan |
| `payload` | `Mapping[str, Any]` | ✔ | mở rộng riêng |

Invariant: một evidence không thể vừa ủng hộ vừa phản bác; verdict `supported`
phải trích ít nhất một evidence ủng hộ; verdict `unavailable` **không** được báo
`status=complete`.

`contradicting_evidence_ids` được giữ có chủ ý — accuracy-first giữ mâu thuẫn
lại cho fusion sau, không vứt đi.

## 15. I12 — Status / failure / fallback

Năm status, tái khai báo trong `interfaces.py` và có test ép trùng khớp với
runtime (`C12`), để một refactor Phase 2B sau này không lặng lẽ đổi nghĩa
cross-phase.

| Status | Nghĩa | Downstream được chạy? | Raw baseline |
|---|---|---|---|
| `complete` | mọi việc authorized đã xong | ✔ | bổ trợ |
| `partial` | thiếu capability optional / clue optional | ✔ | bổ trợ |
| `raw_only` | công việc bổ trợ không dùng được | ✖ | **authoritative** |
| `refused` | plan không hợp lệ / bị từ chối | ✖ | **authoritative** |
| `authority_failure` | binding authority bắt buộc hỏng | ✖ | **authoritative** |

Hai tập là **phân hoạch đầy đủ và rời nhau** (test ép):

```text
DOWNSTREAM_PERMITTED_STATUSES = {complete, partial}
RAW_AUTHORITATIVE_STATUSES    = {raw_only, refused, authority_failure}
```

Ở ba status raw-authoritative, bundle **bắt buộc rỗng** `candidates` và
`evidence`; mang nội dung bổ trợ là lỗi. Đó là cách "fallback" không thể giả vờ
thành công.

**Optional thiếu ≠ failure chí mạng:** capability optional vắng mặt cho
`partial` (vẫn chạy tiếp); required hỏng cho `raw_only` (dừng, raw thắng).

`stop_reasons` mang lý do máy đọc. q22 thật:

```text
status=partial
stop_reasons=('ASR_EXECUTION_UNAVAILABLE', 'ASR_REQUESTED_UNAVAILABLE')
evidence=3        # visual vẫn còn nguyên
```

ASR chưa có authority/runtime → biểu diễn được là partial/unavailable, **không**
được giả vờ complete.

## 16. I13 — Provenance

`ProvenanceV1`: `producer` · `producer_version` · `budget_profile_id` ·
`budget_profile_digest` · `authority_lock_sha` · `authority_fixture_sha256` ·
`authority_manifest_sha256` · `authority_manifest_digest` ·
`authority_freeze_digest`.

Nguyên tắc: mang **ID và digest ổn định**, không copy payload khổng lồ vào mọi
object. Từ một object downstream truy ngược được về: query → clue → source plan
→ execution plan → retrieval channel → evidence → official frame → translation
authority (`query_en_sha256`, `binding_provenance`).

## 17. I14 — Bounds / bounded work

| Field | Ý nghĩa |
|---|---|
| `max_unique_candidates` | trần candidate |
| `max_evidence_records` | trần evidence |
| `max_evidence_bytes` | trần byte evidence |
| `max_videos` | trần video xét ở downstream |
| `max_clues_per_video` | trần clue mỗi video |
| `max_hypotheses` | trần hypothesis temporal |
| `total_deadline_ms` | deadline tổng |
| `truncated` | `bool` — producer đã chạm bound và bỏ bớt việc |

Tại ranh giới Phase 2B, giá trị lấy từ authority Phase 2A đang có
(`ExecutionBudgetProfileV1` + `DownstreamCapsV1`) — **không đặt số mới**. Con số
cụ thể cho Phase 3+ thuộc Phase 3+ detailed plan; phiên này chỉ khoá *field và ý
nghĩa*.

`truncated=true` là tín hiệu partial, **không bao giờ** là thành công im lặng.

Không contract downstream nào có list vô hạn: mọi bundle đều bị validator so với
bound đã khai báo.

## 18. Ví dụ (dữ liệu thật, không phải toy)

q17 (`query-p1-17-qa`), 2 clue, `ocr_b` authorized trên `sem-001`:

```json
{
  "query": {
    "query_id": "query-p1-17-qa",
    "query_type": "qa",
    "source_sha256": "b579d882e731aefa8bbc94c852be30cfdfe48bb321cf145ca1f148538cf0f093",
    "source_plan_digest": "247bba33c851ea91cc9789bc5cb30e1a9fa93100349a5f498d94c92b5fe24325",
    "execution_plan_digest": "3fcde301f872d24b9f01828b78ad97d74f87aa45f7c68299032dd4e244461d86"
  },
  "status": "complete",
  "candidates": [
    {
      "candidate_id": "cand-000001",
      "video_id": "L01_V001",
      "frame_idx": 100,
      "evidence_ids": ["ev-000001", "ev-000002", "ev-000003", "ev-000004",
                       "ev-000005", "ev-000006", "ev-000007", "ev-000008"]
    }
  ]
}
```

Một candidate, tám evidence: 6 visual (2 clue × 3 arm) + 2 OCR occurrence.

| Query | Hình dạng | status | candidates | evidence |
|---|---|---|---|---|
| q16 `query-p1-16-trake` | 3 clue, visual-only | `complete` | 1 | 9 |
| q17 `query-p1-17-qa` | 2 clue, OCR-enabled | `complete` | 1 | 8 |
| q12 `query-p1-12-kis` | 1 clue, visual-only | `complete` | 1 | 3 |
| q22 `query-p1-22-kis` | 1 clue, ASR unavailable | `partial` | 1 | 3 |

## 19. Biến đổi bị CẤM

Với mọi phase downstream:

1. thu gọn OCR one-to-many về một frame tuỳ ý;
2. intersect modality sớm (visual ∩ OCR) trước aggregation;
3. suy `official_n` từ `frame_idx` hoặc ngược lại;
4. synthesize FPS / PTS / timestamp / `n`;
5. đổi `source_sha256`, `clue_excerpt_sha256` hay bất kỳ digest nào;
6. tái dùng `clue_id` cho text khác, hoặc mượn clue của truy vấn khác;
7. dedupe evidence khác `source_n` như thể trùng nhau;
8. phát `complete` khi capability required hỏng;
9. mang candidate/evidence trong status raw-authoritative;
10. giấu identity/provenance vào `extensions`/`payload`;
11. trả list không bound;
12. mutate ngữ nghĩa V1 tại chỗ thay vì mở version mới.

## 20. Yêu cầu chính xác cho Phase 3+

1. Đọc **chỉ** `RetrievalBundleV1`; không đọc internal Phase 2B.
2. Gọi `validate()` / `from_record()` trên mọi bundle nhận vào — fail-closed.
3. Kiểm `downstream_permitted()` trước khi dùng nội dung bổ trợ; nếu `False`,
   raw baseline giữ quyền authoritative.
4. Giữ nguyên `evidence_id` xuyên suốt; không tái đánh số.
5. Group theo `(video_id, clue_id)` nhưng giữ lineage candidate/evidence.
6. Đặt kết quả thuật toán vào `score` + `extensions`, không thêm field lõi.
7. Khai báo `bounds` hữu hạn ở mọi output; set `truncated` khi cắt việc.
8. Ghi `source_bundle_digest` để truy ngược provenance.
9. Không đổi hành vi Phase 2B để interface đẹp hơn.
10. Đổi ngữ nghĩa → interface version mới + migration, không sửa V1.

---

## Tham chiếu

- Machine-checkable contract: `backend/aic/search_v2/interfaces.py`
- Contract tests (C01–C18): `tests/test_aic_search_v2_interfaces.py`
- Implementation report:
  `docs/Reports/Phase2/Implement/AIC_SearchV2_Phase2B5_Interface_Lock_Implementation_2026-08-28.md`
- Accuracy-First policy:
  `docs/Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`
