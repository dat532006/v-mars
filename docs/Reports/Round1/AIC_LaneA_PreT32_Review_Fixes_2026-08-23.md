# AIC Làn A 32 GB — Review findings và hướng sửa trước T3.2

**Ngày review:** 2026-08-23  
**Base audit:** `Cuong/aic-prelim-r1` tại `8816f006d6402cd5c8056793a0c67a0b58d1b973`  
**Merge A+B:** `85c2d208fe1fb720af6ea803131a72c647625e7b`  
**Owner:** máy 32 GB / Làn A  
**Trạng thái:** local remediation report — không thuộc handoff Làn B

**Branch/worktree rule:** report này ở lại local. Trước khi sửa code, tạo một
local-only remediation branch/worktree từ cùng clean pinned base `8816f00`;
không checkout, stash hoặc commit trong current dirty worktree. Làn A chỉ sở hữu
code/contracts/tests; không tạo labels và không sửa OCR/source artifacts Làn B.

## 1. Kết luận

Code Làn A không có P0 regression chưa giải thích trong full test suite. Tuy nhiên,
T3.2 chưa được phép bắt đầu vì candidate-generation, OCR evidence/provenance,
gating và benchmark contracts chưa khóa. Các mục P0 dưới đây là **contract
blocker trước T3.2**, không phải lỗi của một OCR implementation đã tồn tại.

Hard stop:

- Không viết OCR index hoặc nối OCR vào `retrieve_candidates` trong remediation
  này.
- Không đổi `DEFAULT_ARMS`, `DEFAULT_SO400M_CORPUS_DIR`, RRF, density plan hoặc
  production defaults.
- Chỉ chuyển sang T3.2 sau khi **cả exit gate Làn A và exit gate Làn B** đều PASS.

```text
ACCEPTANCE GATE INCOMPLETE — BLOCKING DESIGN DECISION
```

## 2. Blocker summary

| ID | Severity | Finding | Trạng thái |
|---|---|---|---|
| LA-C01 | P0 | Seam hiện tại không thể sinh OCR-only candidate | OPEN |
| LA-C02 | P0 guard | OCR identity phải resolve từ `(video_id,n)` sang shipped `frame_idx` | UNDERSTOOD; cần test contract |
| LA-C03 | P0 | BM25 hiện không có ranked top-K contract cho 177.321 keyframe | OPEN |
| LA-C04 | P0 | OCR gating có hai định nghĩa: 7 và 8 query | OPEN |
| LA-C05 | P0 | Result/snapshot/review chưa bind OCR provenance | OPEN |
| LA-C06 | P0 | Dedupe/fallback/score contract chưa khóa | OPEN |
| LA-P101 | P1 | Frame-context negative test phụ thuộc filesystem máy | OPEN |
| LA-P102 | P1 | `keyframes_dir_present` không dùng dynamic keyframe root | OPEN |
| LA-P103 | P1 | Thiếu ba regression invariant T2.4 đúng nghĩa | OPEN |
| LA-P104 | P1 | Preflight smoke chưa chứng minh `upload_ready` | OPEN |
| LA-P105 | P1 | Importer có competing manifest semantics cho q16 | OPEN |
| LA-P201 | P2 | Manual/within-video display metadata còn do client mang lên | OPEN |
| LA-P202 | P2 | TRAKE/within-video mới có plumbing/fixture evidence | OPEN |

## 3. Detailed findings và hướng sửa

### LA-C01 — Seam hiện tại không thể sinh OCR-only candidate

**Evidence**

- `backend/aic/retrieval.py:159-204` tạo vector hits trước tại dòng 183.
- Metadata/object boosts chỉ rerank các vector hits tại dòng 188-201.
- `backend/aic/service.py:259-270` gọi seam này trước `fill_slots_dense`.

**Root cause**

Một patch “giống metadata_boost” theo nghĩa literal chỉ cộng điểm cho vector
top-3000. Keyframe chỉ được OCR tìm thấy sẽ không bao giờ trở thành candidate.

**Hướng sửa tối thiểu**

Trước khi code, chốt bằng design record một trong hai semantics:

1. OCR chỉ rerank visual pool; hoặc
2. OCR top-K được resolve thành `CorpusRow`, union vào pool trước slot filling.

Nếu mục tiêu là một retrieval channel có thể cứu OCR-only hit, lựa chọn 2 là
semantics phù hợp. OCR vẫn là additive enhancer trong existing arms, **không phải
arm thứ tư** và không đổi `DEFAULT_ARMS`.

**Tests/gate sau sửa**

- OCR-only keyframe đi được vào candidate output.
- Candidate trùng từ OCR + visual chỉ còn một final identity.
- Gate off/empty OCR trả đúng baseline ordering.
- Candidate pool có bound và deterministic tie-break.

### LA-C02 — Identity phải dùng shipped frame identity

**Evidence**

- `backend/aic/corpus.py:92-102` định nghĩa `CorpusRow`.
- `backend/aic/retrieval.py:69-84` dùng `frame_idx` làm candidate frame identity.
- `Plan32GB_5Tasks_Final_Report.md:1315-1388` chứng minh JPEG/PTS rounding không
  đồng nhất hoàn toàn với BTC shipped convention.
- OCR audit có 177.321 unique `(video_id,n)` nhưng 614 duplicate
  `(video_id,frame_idx)` groups.

**Required contract**

```text
OCR primary key: (video_id, n)
Resolve: authoritative corpus/map-keyframes lookup
Candidate/export frame: exact shipped frame_idx
pts_time: display/temporal locator only
JPEG filename: derived from n, never frame identity
```

Không suy `frame_idx` bằng FPS, `round()`, `pts_time` hoặc decoded JPEG order.

**Tests/gate sau sửa**

- Round-trip OCR record → `CorpusRow` → candidate → export giữ nguyên identity.
- Missing/ambiguous `(video_id,n)` fail closed.
- Fixture có hai `n` khác nhau cùng `frame_idx`.
- Probe 25/29,97/30 fps không làm đổi shipped frame.

### LA-C03 — BM25 chưa có ranked top-K contract

**Evidence**

- `backend/aic/lexical.py:60-122` chỉ expose `score(query_tokens, doc_id)`.
- Current index được thiết kế cho 873 media documents, không phải 177.321
  keyframe documents.

**Root cause**

Chưa có API retrieval, top-K/tie rule, candidate bound hoặc performance contract.
Production caller không nên đọc private postings để tự dựng một behavior ngầm.

**Hướng sửa tối thiểu**

- Định nghĩa public ranked-search API và stable tie-break.
- Chốt candidate limit và memory/performance budget.
- Dùng OCR-specific lowercase/Unicode/accent-fold normalization ở cả query và
  document; không thay global metadata tokenizer âm thầm.
- Giữ BM25 score normalization `[0,1]`, nhưng khóa weight bằng benchmark.

**Tests/gate sau sửa**

- Exact ranked fixture, stable ties, empty/OOV query.
- 177.321-row load/search smoke với time/memory report.
- Không index empty text như một searchable document.

### LA-C04 — OCR gating drift 7/8 query

**Evidence**

- `PlanSauDot1.md:461-466` dùng bare substring gồm `ghi`.
- `frontend/src/aic/riskOrder.ts:24-25` giữ cùng broad predicate.
- `scripts/aic_make_benchmark.py:53-66` refine `ghi` và cho đúng seven-ID set.
- Broad predicate match thêm q13 vì cụm “ghi hình”.

**Canonical contract cần khóa**

```text
Input authority: normalized query_vi
Enabled: q3,q4,q9,q12,q15,q17,q23
Disabled boundary case: q13
Benchmark group sizes: 7 enabled / 18 disabled
```

UI risk ordering không phải authority cho production retrieval gating. Nên dùng
một shared backend-neutral predicate hoặc một versioned contract fixture.

**Tests/gate sau sửa**

- Truth table đủ 25 current queries, exact 7/18.
- q13 false.
- False-positive tests cho `ghi hình`, `nghiêm trọng`, `giáo viên`.
- Backend, benchmark và UI đọc cùng version/fixture.

### LA-C05 — Search snapshot chưa bind OCR provenance

**Evidence**

- `backend/api/aic_models.py:162-205` không có OCR contribution fields.
- `backend/api/aic_workspace_routes.py:905-929` lưu visual search metadata nhưng
  không có artifact SHA/schema/completion/gate state.

**Root cause**

Nếu OCR artifact/config đổi mà snapshot identity không đổi, review cũ có thể được
hiểu nhầm là vẫn đại diện current retrieval behavior.

**Hướng sửa tối thiểu**

Contract result/snapshot phải giữ tối thiểu:

```text
ocr_enabled
ocr_gate_reason / detector_version
ocr_artifact_sha256
ocr_schema_version / complete
ocr_score or score contribution
ocr_text / conf / n_boxes for evidence
```

Artifact/config/gate identity đổi phải sinh snapshot khác và invalidate review
confirmation liên quan.

**Tests/gate sau sửa**

- Snapshot ID đổi khi OCR SHA/config/gate đổi.
- Machine LOCK từ chối tampered provenance.
- Stale QA/manual review bị yêu cầu reconfirm sau retrieval change.
- Gate-off snapshot không giả vờ có OCR evidence.

### LA-C06 — Score, dedupe và fallback chưa khóa

**Evidence**

- OCR BM25 dự kiến `[0,1]`; visual score scale và per-arm fusion khác.
- Có 614 trường hợp nhiều ordinal cùng `frame_idx`.
- Plan chưa nói rõ missing/corrupt OCR artifact là fatal hay degraded.

**Hướng sửa tối thiểu**

Design record phải chốt:

- OCR weight/normalization và whether applied per arm.
- Per-query OCR top-K, per-video/per-shot bound.
- Aggregation khi nhiều `n` map cùng `(video_id,frame_idx)`.
- Gate-off/no-hit phải giữ byte-identical visual order.
- Missing, malformed, incomplete hoặc SHA mismatch: explicit fail-closed hay
  warning-degraded; không silent fallback.

### LA-P101/LA-P102 — Frame-context không hermetic

**Evidence**

- `tests/test_aic_service_api.py:285-295` hardcode
  `keyframe_available is False`.
- `backend/aic/service.py:1406-1444` dùng dynamic helper cho URL nhưng
  `keyframes_dir_present` lại đọc constant `KEYFRAMES_ROOT`.
- Audit tái lập: absent root PASS; root có target JPEG FAIL.

**Hướng sửa tối thiểu**

- Negative test monkeypatch sang empty temp root.
- Positive test tạo đúng one-file fixture.
- `keyframes_dir_present` dùng cùng `keyframes_root()` như `keyframe_url`.

**Retest**

```powershell
.\.venv\Scripts\python.exe -m pytest -q `
  tests/test_aic_service_api.py::test_frame_context_returns_ordered_temporal_neighbours `
  tests/test_aic_keyframes_root.py -p no:cacheprovider `
  --basetemp <WRITABLE_EXTERNAL_SCRATCH>
```

### LA-P103 — Thiếu ba regression invariant T2.4

**Evidence**

Plan đặt tên `test_no_silent_truncation`, `test_manifest_matches_pack`,
`test_shot_granularity`; current tree chỉ có coverage gần, không có đủ exact
invariants.

**Hướng sửa tối thiểu**

- Thêm real pack/query-set replay cho manifest identity.
- Kiểm shot granularity trên mọi configured production corpus.
- Chốt lại scope truncation trước khi viết test: baseline cố ý để arm1/arm2
  chunking `off`, nên không được viết assertion mâu thuẫn production default.

### LA-P104 — Preflight smoke chưa chứng minh `upload_ready`

**Evidence**

`scripts/aic_preflight.py:167-196` chỉ chạy ranked validator, official writer và
ZIP member checks.

**Hướng sửa tối thiểu**

Tái sử dụng isolated official export/packer path, assert `upload_ready=true`,
manifest identity, provenance sidecars và frozen reviewed SHA.

Required RED fixtures: missing keyframe, unresolved q16, bad provenance,
manifest mismatch và stale review.

### LA-P105 — Competing q16 manifest semantics

**Evidence**

- Canonical generator giữ q16 unresolved tại `backend/aic/query_manifest.py`.
- `scripts/aic_import_btc_package.py:238-245` có thể dùng observed event count.

**Hướng sửa tối thiểu**

Importer phải gọi canonical generator hoặc đánh dấu output diagnostic/non-official.
Observed E1-E3 không được tự biến thành BTC policy `n_events=3`.

q16 vẫn chặn official preflight/release, nhưng không chặn OCR code hoặc gate-off
byte comparison.

### LA-P201/LA-P202 — Deferred hardening

- Rehydrate `n/pts_time/path/URL` từ authoritative `CorpusRow` thay vì tin client.
- Chạy real TRAKE gates và five-HIGH within-video gates; không suy feature
  correctness chỉ từ fixture tests.

## 4. Dependency order cho Làn A

1. Sửa hermetic frame-context/keyframe-root tests.
2. Khóa LA-C02 identity và LA-C04 exact gating contract.
3. Chờ Làn B khóa canonical corpus, labels, clean baseline và A2.
4. Khóa LA-C03 ranked BM25 API/performance.
5. Khóa LA-C01 candidate semantics và LA-C06 score/dedupe/fallback.
6. Khóa LA-C05 result/snapshot/review provenance.
7. Bổ sung T2.4/preflight regressions.
8. Tổ chức review gate mới; chỉ khi toàn bộ P0 PASS mới mở phiên T3.2 riêng.

Mọi commit Làn A phải nằm trên local-only remediation branch/worktree và chỉ
chứa scope Làn A. Không cherry-pick hoặc commit report/artifact Làn B vào branch
này. T3.2 implementation sau này phải dùng branch riêng, không tiếp tục trực
tiếp trên một trong hai remediation branch.

## 5. Files dự kiến ở remediation/T3.2 sau này

Có thể cần chạm sau khi GO:

```text
backend/aic/lexical.py hoặc module OCR index riêng
backend/aic/retrieval.py
backend/aic/service.py
backend/api/aic_models.py
backend/api/aic_routes.py
backend/api/aic_workspace_routes.py
backend/aic/snapshot.py / workspace.py
frontend/src/aic/* evidence/risk display
tests/test_aic_*.py và OCR-specific contract tests
```

Không được chạm để giải quyết các finding Làn A:

```text
runs/ocr/*
data/map-keyframes-aic25-b1/*
data/keyframes/*
historical benchmark/silver/raw/ranked artifacts
production corpus bytes
DEFAULT_ARMS / DEFAULT_SO400M_CORPUS_DIR
```

## 6. Required regression matrix sau sửa

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests `
  -p no:cacheprovider --basetemp <WRITABLE_EXTERNAL_SCRATCH>

.\.venv\Scripts\ruff.exe check backend scripts pipelines tests
.\.venv\Scripts\ruff.exe format --check backend scripts pipelines tests

Set-Location frontend
npm run test
npx tsc -b --force
npm run lint
```

Ngoài unit/integration tests, release report phải ghi:

- exact clean HEAD;
- canonical corpus hashes;
- OCR artifact hash/schema/completion;
- exact 7/18 detector result;
- baseline vs OCR metrics qua retrieval-core và production route;
- byte equality cho all gate-off queries;
- `DEFAULT_ARMS` và `DEFAULT_SO400M_CORPUS_DIR` vẫn không đổi.

## 7. Exit gate của Làn A

```text
[PASS] Frame-context tests hermetic trên root absent/present
[PASS] Canonical OCR identity contract + duplicate-frame fixture
[PASS] Exact 7/18 gating contract
[PASS] Ranked BM25/candidate-limit contract
[PASS] Candidate union/rerank decision documented
[PASS] Score/dedupe/fallback contract documented
[PASS] OCR provenance bound vào result/snapshot/review
[PASS] B handoff: corpus + clean baseline + independent labels + A2 resolved
[PASS] Full regression matrix green
[PASS] Production defaults unchanged
```

Nếu bất kỳ mục P0 nào còn OPEN: `NO-GO FOR T3.2 OCR INTEGRATION`.
