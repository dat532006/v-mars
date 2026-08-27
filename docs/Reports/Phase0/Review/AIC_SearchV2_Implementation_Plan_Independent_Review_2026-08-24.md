# AIC Search V2 — Independent Pre-Implementation Review — 2026-08-24

**Loại phiên:** VERIFY CURRENT → REVIEW TARGET → REVIEW PLAN → REVISE IF NEEDED  
**Phạm vi:** review-only; không implementation, không đổi default, không đổi Git history  
**Repository:** `C:/Users/Admin/Code/AI Challenge`

## Executive verdict

## `PLAN NEEDS REVISION — DO NOT IMPLEMENT YET`

`v1.1+` vẫn là target phù hợp nhất, nhưng master plan gốc chưa đủ nhất quán để giao thẳng cho coding agent:

1. Phase 1 gộp Query Plan, structurer, capability intents, API/UI và benchmark, trong khi ticket cuối plan lại loại router và mọi wiring. Hai scope này không tương thích.
2. Source span chưa khóa đơn vị index giữa Python/JSON/JavaScript; không thể chỉ ghi `[start,end)` rồi để agent tự chọn byte, Unicode code point hay UTF-16 code unit.
3. Thứ tự fusion/group-by-video chưa đủ cụ thể để ngăn over-fusion hoặc double-count ba visual arm trên nhiều clue.
4. Temporal matcher được đặt trước automatic within-video nhưng plan không yêu cầu rematch sau khi timeline dày hơn, trái với chính kiến trúc research v1.1.
5. Fan-out `clue × arm × channel × video refinement` chưa có fail-closed cost-plan contract trước phase ảnh hưởng runtime.
6. Candidate dedupe theo final frame chưa tách đủ rõ khỏi evidence multiplicity theo source occurrence.

Vì thay đổi ảnh hưởng dependency graph, contract, Phase 1 và promotion evidence, đây là **material revision**, không phải review note nhỏ. Một reviewed master plan mới và một Phase 1 ticket nhỏ hơn được tạo kèm report này. Không implementation nào đã bắt đầu.

## Exact Git checkpoint

### GIT STATE CORRECTION / confirmation

| Thuộc tính | Evidence read-only ngày 2026-08-24 |
|---|---|
| Repository root | `C:/Users/Admin/Code/AI Challenge` |
| Current branch | `Cuong/aic-prelim-r1` |
| Current checkout HEAD | `0cf6576e2241d882acd00d087f3be88281dbbe75` |
| Upstream | `origin/Cuong/aic-prelim-r1` |
| Upstream/local remote-tracking SHA | `b23483bb8e545dc01e7e92c27f6013508465c308` |
| Divergence | local `0 ahead / 41 behind` |
| Working tree trước deliverables này | dirty: 2 modified tracked, 83 untracked status entries |
| Existing modified tracked files | `runs/d1/manifest.jsonl`, `runs/d1/queries.jsonl` |
| PR #65 | `OPEN`, non-draft, `MERGEABLE`, merge state `CLEAN` |
| PR head/base | `b23483b` → `develop@e9fb3d94c766691180479fe562c205ba6c641a34` |
| PR checks | 5/5 pass |
| PR merged | No; `mergedAt=null`, không có merge commit |
| `b23483b` pushed | Yes; `git ls-remote origin refs/heads/Cuong/aic-prelim-r1` trả đúng SHA |
| `b23483b` trong current HEAD | No |
| Quan hệ với current `develop` | `e9fb3d9` là ancestor của `b23483b`; PR head đi trước base 74 commit |

Không checkout, fetch, reset, rebase, merge, cherry-pick, commit hoặc push được thực hiện.

## Git/T3.2 state

Bốn trạng thái phải được giữ riêng:

| State | Kết luận |
|---|---|
| `CURRENT CHECKOUT STATE` | `0cf6576`: pre-T3.2 runtime; có `ocr_gate`, frame resolver, candidate-union và provenance seams, nhưng không có `ocr_index.py`, `ocr_channel.py`, request `experimental_ocr` hoặc service wiring. |
| `IMPLEMENTED T3.2 CHECKPOINT` | `b23483b`: chứa opt-in OCR implementation và evidence record; code benchmark thực thi ghi `git_commit=2bc0440`, sau đó `b23483b` bổ sung versioned run artifacts/report. |
| `SELECTED SEARCH V2 IMPLEMENTATION BASE` | Chưa tồn tại. Human chưa ghi `IMPLEMENTATION_BASE_SHA=<exact SHA>`. |
| `PRODUCTION DEFAULT` | OCR OFF; `experimental_ocr=false`; `DEFAULT_ARMS`, RRF và corpus default không đổi. |

Tại `b23483b`, code xác nhận:

- loader fail-closed và pin canonical artifact SHA;
- OCR source identity `(video_id,n)` được resolve qua authoritative corpus;
- 614 duplicate final-frame groups được aggregate deterministically;
- OCR-only candidate được tính visual score thật;
- OCR contribution chỉ attach arm2, không tạo RRF arm thứ tư;
- missing/corrupt/incomplete artifact tạo explicit degraded state;
- flag off không mở artifact và giữ legacy output/snapshot;
- workspace/lock đã có OCR evidence fingerprint seam, nhưng workspace UI không có control để bật experiment.

Artifact được kiểm trực tiếp: 177.321 rows, 164.625 non-empty, 873 videos, SHA-256 `afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24`. Corpus so400m: 177.321 rows, 80.776 shots, 873 videos, rows SHA-256 `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532`.

## Implementation base recommendation

| Option | Completeness / T3.2 | Risk | Verdict |
|---|---|---|---|
| A — `0cf6576` | Không có T3.2 loader/channel/runtime | Phải reconcile 41 commit; nguy cơ agent build OCR/candidate seam thứ hai; Phase 2 drift cao | **REJECT làm Search V2 base** |
| B — `b23483b` | T3.2 opt-in + provenance + runs đầy đủ nhất hiện có; CI xanh | PR chưa merge; review/merge commit tương lai có thể đổi base; branch mang toàn bộ PR scope | **ACCEPTABLE FALLBACK**, chỉ khi human chủ động pin trước merge |
| C — post-merge SHA chứa `b23483b` | T3.2 đã qua merge boundary, giảm reconciliation và duplicate risk | SHA chưa tồn tại; cần rerun delta/baseline lock sau merge | **PREFERRED** |

Recommendation:

```text
PREFERRED_BASE_POLICY=POST_MERGE_SHA_CONTAINING_B23483B
DO NOT CODE UNTIL:
IMPLEMENTATION_BASE_SHA=<human-pinned exact SHA>
```

Nếu PR #65 chưa thể merge nhưng Search V2 phải bắt đầu, human có thể chọn đúng `b23483bb8e545dc01e7e92c27f6013508465c308`; implementation session vẫn phải audit delta và path overlap trước khi sửa file. Không dùng `0cf6576` làm base chỉ vì checkout hiện đang đứng ở đó.

## Sources reviewed

Đã đọc đầy đủ ba nguồn chính:

1. `docs/Reports/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md`
2. `docs/Reports/AIC_SearchV2_Current_Target_Gap_2026-08-24.md`
3. `docs/Plans/AIC_SearchV2_Implementation_Plan_2026-08-24.md`

Đã đọc/cross-check T3.2, Lane A/B, research/history và query evidence được yêu cầu, gồm `AIC_T32_OCR_Experimental_Implementation_2026-08-24.md`, các report pre-T3.2/24GB/32GB, research architecture v1.1, Round 1 postmortem, `Dot1fix.md`, `PlanSauDot1.md`, `Plan32GB_5Tasks_Working_State.md`, CLI-pinned review plan, `CURRENT_SYSTEM_ARCHITECTURE.md`, và bốn file `R1_OLD/R2_OLD/R3_OLD/R1_NEW`.

Code authority được trace trực tiếp tại `0cf6576` và qua Git object/worktree sạch `b23483b`, tập trung vào `service.py`, retrieval/fusion, query intake/language/chunking, identity/candidate pool, OCR index/channel/gate/provenance, snapshot, API/workspace lock, TRAKE, within-video, freeze/pack.

## Corrections to previous architecture audit

Audit CURRENT trước đó nhìn chung **đúng tại checkpoint đã nêu**. Các correction/clarification cần giữ:

1. Không viết “OCR absent” không kèm checkpoint. OCR absent khỏi runtime `0cf6576`, nhưng implementation tồn tại và đã push tại `b23483b`.
2. `b23483b` là PR head/evidence checkpoint; các benchmark run khai code SHA `2bc0440`. Hai SHA có vai trò khác nhau, không được đổi chỗ.
3. PR #65 vẫn OPEN, chưa có post-merge SHA. Vì vậy Option C chỉ là policy ưu tiên, chưa phải exact base.
4. `b23483b` chứa 41 commit sau current checkout nhưng 74 commit sau current PR base `develop@e9fb3d9`; hai con số đo hai quan hệ khác nhau.
5. Current runtime manifest mặc định historical 100-query với SHA pin unset vẫn là deployment authority risk, nhưng không cần chặn **pure contract-only Phase 1A**; nó phải chặn mọi phase benchmark/ranking bắt đầu từ runtime wiring.
6. Research v1.1 mô tả temporal matcher chạy lại sau within-video; master plan đã làm mất yêu cầu rematch này.

## v1.1+ architecture verdict

**ACCEPT v1.1+ AS TARGET, WITH MATERIAL EXECUTION AMENDMENTS.**

Giữ các layer sau:

- immutable raw query và exact raw baseline safety path;
- lossless derived query representation;
- advisory capability intents;
- bounded per-clue retrieval;
- canonical candidate union và lightweight evidence;
- group-by-video trước multi-clue reasoning;
- typed temporal semantics;
- automatic mapped within-video;
- verifier/solver tách biệt;
- existing snapshot → Machine LOCK → review → freeze → pack → validate.

Không đưa vào mandatory core:

- full Evidence Graph;
- scene embedding/index mới;
- learned router;
- unbounded feedback loop;
- universal VLM solver;
- symbolic hard-tail module;
- automatic decoded-frame output trước attestation policy.

Layer cần bổ sung không phải model mới mà là ba control-plane contracts: **Execution Budget**, **Stage/Fusion Order**, và **Experimental Status/Failure Semantics**.

## T3.2 OCR reuse decision

## `OCR-B — REUSE T3.2 WITH THIN ADAPTER`

Quyết định chi tiết:

1. OCR là supplemental modality trong per-clue retrieval.
2. `experimental_search_v2` và `experimental_ocr` tiếp tục là hai flag độc lập.
3. Search V2 gọi OCR chỉ khi đồng thời: clue/intents yêu cầu OCR, `experimental_search_v2=true`, `experimental_ocr=true`, và T3.2 text-bearing gate cho phép.
4. `experimental_ocr=true` vẫn có thể chạy T3.2 legacy experiment không cần Search V2.
5. Search V2 ON + OCR OFF phải chạy visual-only, không mở OCR artifact, không tự thành legacy degraded.
6. OCR physically tiếp tục attach arm2 trong T3.2. Thin adapter chỉ chuyển `clue_id/text/source_span` sang existing channel và chuyển kết quả về common evidence schema.
7. Không build OCR BM25 thứ hai, OCR arm4, identity khác hoặc scoring khác.
8. Evidence Bundle giữ riêng `ocr_lexical_rank`, `ocr_score`, `ocr_score_contribution`, `visual_score`, `arm2_rank`, `source_identity` và final candidate identity.
9. Video aggregation consume rank/coverage evidence; không direct-sum OCR BM25 với CLIP/SigLIP score.
10. Snapshot fingerprint: OCR artifact/meta SHA, schema/detector/query-focus/gate version, top-K, weight, max candidates/video/shot, aggregation và target arm.
11. Machine LOCK bind canonical evidence-bundle digest; client không author OCR evidence.
12. Missing/corrupt OCR giữ explicit Search V2 modality status; raw baseline vẫn usable, experimental result incomplete/degraded theo contract.
13. T3.2 gate-off/no-hit parity giữ nguyên và có regression riêng.

## Architecture layer review

| Layer | Need / abstraction | Reuse | Finding / decision |
|---|---|---|---|
| Raw Baseline Safety | Bắt buộc | `AicSearchService.search`, raw RRF, API production order | Chạy đúng một lần/query. Flag OFF không thêm field/snapshot/config byte. Flag ON vẫn lưu raw output riêng, không để structurer prune. |
| Query Plan | Bắt buộc | immutable intake/source SHA, canonical JSON pattern | Phase đầu chỉ contract + exact raw clue fallback. Semantic segmentation cần ticket riêng và oracle. |
| Capability Intents | Có ích nhưng không cùng ticket đầu | OCR gate pattern, task type | Multi-label, advisory-only; false negative không được tắt raw hoặc required visual evidence. |
| Per-Clue Retrieval | Bắt buộc cho multi-shot | existing arms/towers/corpora/language route | Không mặc định mọi clue × 3 arm. Cần versioned execution plan và hard total budget. |
| OCR Adapter | Bắt buộc khi clue OCR và flag cho phép | T3.2 index/channel/gate/resolver | Thin adapter; giữ arm2 semantics. |
| Candidate Union | Bắt buộc | T3.2 union primitive | Dedupe candidate theo `(video_id,frame_idx)` nhưng giữ **nhiều evidence occurrence**; union row không phải evidence aggregation. |
| Evidence Bundle | Bắt buộc, dạng nhẹ | arm ranks/result provenance/snapshot seams | Dùng bounded canonical records + digest; không full graph. Source identity phải one-to-many với final candidate. |
| Video Aggregation | Bắt buộc | group by `video_id`, RRF utility | Benchmark rank-RRF/soft coverage/weighted missing; không direct-score sum. Group-by-video xảy ra sau per-clue evidence normalization, trước temporal reasoning. |
| Typed Temporal | Bắt buộc cho subset | PTS/shot, TRAKE strict order | Public semantics trả PASS/FAIL/UNCERTAIN/MISSING; sparse keyframe không được prove FIRST/LAST/contact/absence. |
| Automatic Within-Video | Đúng vị trí sau coarse video rank | `search_within_video` direct backend call | Phải có coarse temporal feasibility → bounded refinement → **temporal rematch**. Không HTTP self-call. |
| Hierarchy | Optimization, không core | video→shot→official row | Chỉ thử sau full-timeline baseline; shot không phải scene GT. |
| Verifiers | Cần, nhưng tách theo family | object/OCR/temporal evidence | Không một Phase 7 monolith. Negation/absence và symbolic đi hard-tail. |
| Task Solvers | Cần theo task | current TRAKE/QA confirmation | TRAKE adapter không cần đợi mọi verifier; QA solver cần answer-bearing evidence và abstain. |
| Review/submission | Bắt buộc giữ nguyên | snapshot/lock/review/freeze/pack | Extend digest/status; không cho experimental/degraded bypass official pack. |

## Exact fusion and grouping order

```text
Raw query
  -> CURRENT 3 arms exactly once
  -> raw per-arm lists -> legacy raw RRF
  -> legacy production-order copy (control/safety output)

Structured clue i (bounded selected modalities)
  -> visual arm lists and optional T3.2 OCR adapter
  -> canonical candidate rows + evidence occurrences
  -> per-clue rank evidence (no cross-space direct score sum)

All clues
  -> union candidates by final identity, preserve all evidence occurrences
  -> group evidence by (video_id, clue_id)
  -> video aggregation strategy
  -> coarse temporal feasibility on sparse evidence
  -> bounded mapped within-video for selected (video, clue)
  -> merge new evidence + temporal rematch
  -> task-specific moment/tuple proposal
  -> convert to final frame candidate list
  -> existing production shot-diversity/decorators
  -> snapshot/evidence digest -> Machine LOCK -> human review
```

Không RRF bốn tầng `arm × clue × raw × OCR` như các peer ngang nhau. Raw baseline là safety/control branch; OCR là evidence bên trong arm2 adapter; cross-clue combination xảy ra ở video aggregation.

## Final dependency graph

```text
H0 human pins base + approves Phase 1A contract
 ├─> P0A delta/overlap audit
 ├─> P1A pure Query Plan envelope + canonical digest + raw-only single-clue fallback
 └─> P0B manifest/corpus/query/GT/baseline authority lock

P1A + P0B
 -> P1B deterministic clue structurer (separate acceptance set)
 -> P1C advisory capability intents (separate label set)
 -> P2A execution-budget planner
 -> P2B per-clue visual adapter + OCR-B thin adapter
 -> P3 candidate/evidence bundle
 -> P4 video aggregation ablations + coarse temporal feasibility
 -> P5 bounded mapped within-video + temporal rematch
 -> P6 optional shot-window optimization / separately attested raw-frame experiment
 -> P7 verifier families, independently gated
 -> P8A TRAKE typed adapter / P8B QA solver, independently gated
 -> per-component promotion

Side branches after prerequisites, never critical path:
ASR discovery | negation/absence | feedback loop | VLM | scene index | symbolic solver
```

## Phase readiness table

| Phase | Readiness | Earliest GO condition |
|---|---|---|
| H0/base | **BLOCKED** | Human pins exact SHA; overlap preflight clean for allowed files. |
| P1A pure contract | **READY AFTER H0 + two schema decisions** | Approve code-point span unit and single raw clue behavior; no runtime wiring. |
| P0B baseline lock | **BLOCKED BY AUTHORITY** | Official manifest/query package/corpus hashes and benchmark roles pinned. |
| P1B structurer | **NOT READY** | Segmentation rules, fallback behavior and human-reviewed structure fixtures frozen. |
| P1C intents | **NOT READY** | Multi-label taxonomy and false-negative acceptance set frozen. |
| P2 per-clue/OCR | **NOT READY** | Budget planner, status matrix, OCR-B adapter and candidate/evidence contracts approved. |
| P3 evidence | **NOT READY** | Multiplicity/digest/storage/lock schema approved. |
| P4 aggregation/coarse temporal | **NOT READY** | Independent video/temporal GT denominator and strategies pinned. |
| P5 within-video/rematch | **NOT READY** | Top-video/clue/row/time budgets + correct-video/wrong-moment GT. |
| P6 hierarchy/raw frame | **DEFER** | P5 full-timeline baseline exists; attestation policy approved. |
| P7 verifiers | **SPLIT / NOT READY** | Per-verifier data, model and independent labels. |
| P8 solvers | **SPLIT / NOT READY** | TRAKE real GT or QA answer authority, separately. |
| hard tail | **OUT OF CRITICAL PATH** | One hypothesis + independent GT + cost cap each. |
| promotion | **NOT READY** | Per-component GO, both replays, resource and safety gates, human approval. |

## Contract review

| Contract | Status | Required correction |
|---|---|---|
| Immutable raw query | READY/EXTEND | Preserve current bytes SHA and stored decoded text; source change invalidates derived plan. |
| Structured Query Plan | **BLOCKER for original Phase 1** | Define span unit; make first ticket raw-only/single-clue; move semantic segmentation/intents out. |
| Capability intents | PARTIAL | Advisory-only is right; needs label authority and unknown/false-negative behavior. |
| Execution budget | **MISSING P0** | Versioned caps and refusal/degrade behavior before any fan-out. |
| Per-clue retrieval | PARTIAL | Exact arm policy, language provenance, cache key and total query deadline missing. |
| Candidate identity | READY with amendment | Final candidate `(video_id,frame_idx)`; evidence source `(channel,video_id,n,occurrence)` remains distinct. |
| Evidence Bundle | PARTIAL | One-to-many evidence, canonical order, content digest, storage/reference and size caps missing. |
| Video aggregation | PARTIAL | Strategies named but input rank organization and final frame emission not locked. |
| Typed temporal | PARTIAL | Add `WITHIN_WINDOW`, normalized timeline authority, sparse-proof limitations and rematch contract. |
| Automatic within-video | PARTIAL | Add selected `(video,clue)` plan, total rows scored, timeout/cancel and rematch. |
| Feedback | DEFERRED correctly | Activate only from verifier missing state; max one iteration initially. |
| Verifiers | PARTIAL | Split family contracts; negation does not share ordinary PASS semantics. |
| Solvers | PARTIAL | Split TRAKE adapter from QA/symbolic dependencies. |
| VLM | POLICY READY, IMPLEMENTATION DEFERRED | Bounded late verifier only, with model/prompt/input hashes. |

Source span v1 recommendation:

```text
span_unit = "unicode_codepoint_v1"
source_span = [start, end) on the exact stored decoded source_text
source_text[start:end] == clue_text
no normalization before indexing
excerpt_sha256 = SHA256(UTF8(clue_text))
```

Đây không phải UTF-8 byte offset và không phải JavaScript UTF-16 unit. Frontend không được dùng `String.slice` trực tiếp cho non-BMP text nếu chưa có conversion helper.

## Benchmark / GT review

- Query input: 113 raw entries, 111 normalized unique; R2 q3=q4 và R1_NEW q8=q14 là exact duplicates; R1_OLD thiếu q3/q21 và không được synthesize.
- R1_NEW: 25 raw files, 24 unique. Ingestion/E2E test cả 25; aggregate quality chỉ weight duplicate một lần.
- Taxonomy trong gap/plan là **analysis label**, không phải moment/video/answer GT.
- T3.2 có 7 text-bearing / 18 non-text controls. Control parity được verify trên raw-core và production-order cho cả ba weight; đây là no-regression evidence, không phải quality winner.
- `w=0.10` là low-perturbation hypothesis. q12 delta không chứng minh đúng; q3/q12/q17/q23 thiếu independent exact authority; q4/q15 cần giữ rõ circularity/authority status.
- Mỗi phase phải freeze denominator trước run và report đủ `independent|silver|owner_observation|machine_derived|unresolved`; không co mẫu số.
- Raw-core replay và exact production route là hai artifact bắt buộc khi ranking/output thay đổi.
- Phase 1A pure contract không cần quality GT; chỉ cần byte/span/digest fixtures. P1B/P1C mới cần structure/intent labels.
- Numeric quality, P95, RSS và critical-query regression thresholds vẫn `CHƯA XÁC MINH`; agent không được tự đặt để promote.

## Performance review

Cost upper bound phải được tính trước execution:

```text
raw_calls = 3 visual arms exactly once
clue_calls <= selected_clues × selected_visual_arms
ocr_calls <= selected_ocr_clues when OCR flag/gate permits
refinement_rows <= sum(rows(video) for selected (video, clue))
```

P0 execution plan phải bind: max structured clues, max arms/clue, max optional channels, per-channel top-K, global unique candidates, evidence bytes, top videos, refinement clues/video, rows scored, per-channel timeout, total deadline, cold/warm mode, P50/P95 và peak RSS. Vượt bound phải refuse/partial/degrade theo versioned status; không silently drop required clue.

Embedding cache key tối thiểu gồm tower/embed space, exact clue text/span/source SHA, language provenance, chunking mode/version, encoder config/device/dtype. Corpora, encoders, media and OCR index phải reuse hot service cache; raw baseline không chạy lại theo clue.

## Failure / fallback review

| Failure | Required behavior |
|---|---|
| Search V2 flag OFF | Exact legacy API shape/order/snapshot; không import-side artifact load. |
| Structurer fail/partial | Valid `raw_only=true`; raw baseline survives; no dropped query. |
| Intent unknown/low confidence | Conservative/advisory; không prune raw baseline. |
| OCR flag OFF | `skipped_disabled`, không mở artifact; visual Search V2 vẫn hoạt động. |
| OCR requested + artifact invalid | OCR modality `degraded`; raw baseline usable; experimental plan incomplete; no fake evidence. |
| Optional clue/channel fail | Preserve raw and other evidence; status explicit. |
| Required clue/channel fail | `search_v2_status=degraded|partial`; không silently claim complete. |
| Budget exceeded | Deterministic stop reason and counts; no unbounded retry. |
| Temporal evidence sparse | `UNCERTAIN|MISSING`; không fabricate FIRST/LAST/contact/negation PASS. |
| Within-video timeout | Keep coarse evidence + explicit partial; no post-lock mutation. |
| Evidence/snapshot mismatch | Reject Machine LOCK; require rerun/review. |
| Experimental/non-standard/degraded | Block official pack under existing policy. |

Không overload legacy `response.degraded` cho mọi Search V2 optional status. Cần một `search_v2_status` riêng; flag-off không được đổi legacy field.

## Production safety review

Các invariant hiện tại đủ mạnh và phải giữ nguyên:

- immutable source/query identity;
- sole final official identity `(video_id,frame_idx)`;
- exact server-stored machine result before lock;
- machine ranking/evidence fingerprint immutable;
- text/config/evidence change makes review stale;
- mapped/manual/decoded provenance gates;
- QA answer confirmation binding;
- collision/duplicate checks;
- frozen reviewed bytes + SHA;
- pack rechecks freeze, manifest, coverage, validators and provenance;
- `upload_ready=false` for incomplete/non-standard/degraded state.

Search V2 nên persist bounded evidence server-side hoặc content-addressed, đưa digest/reference vào result/snapshot/lock; không gửi full mutable evidence từ client về để làm authority.

## Findings

### BLOCKER

| ID | Finding | Exit condition |
|---|---|---|
| B-01 | Chưa có human-pinned `IMPLEMENTATION_BASE_SHA`; current checkout không chứa T3.2. | Pin Option C preferred hoặc exact `b23483b`; audit delta/overlap. |
| B-02 | Original Phase 1 tự mâu thuẫn và source-span index unit chưa định nghĩa; agent sẽ phải tự phát minh segmentation/router/API scope. | Approve split P1A/P1B/P1C và `unicode_codepoint_v1` contract. |

### P0

| ID | Finding | Must fix before |
|---|---|---|
| P0-01 | Raw/per-arm/per-clue/OCR/video fusion order chưa khóa; có over-fusion/double-count risk. | P2 retrieval wiring |
| P0-02 | Candidate dedupe có thể làm mất multiple source evidence. | Evidence Bundle |
| P0-03 | OCR/Search V2 flag truth table chưa ghi thành contract. | OCR-B adapter |
| P0-04 | Execution-budget planner và hard total bounds thiếu. | Per-clue runtime |
| P0-05 | Temporal rematch sau within-video bị thiếu trong master plan. | Temporal/refinement implementation |
| P0-06 | Search V2 status/degraded semantics chưa tách khỏi legacy response. | API/workspace wiring |
| P0-07 | Evidence persistence/digest/Machine LOCK binding chưa đủ cụ thể. | Evidence/API wiring |
| P0-08 | Manifest/GT/threshold authority chưa pin cho ranking phase. | Baseline and any quality claim |

### P1

- Split verifier families; negation/absence và symbolic không nằm cùng promotion bundle.
- Split TRAKE adapter khỏi QA/symbolic solver dependencies.
- Giữ hierarchy là optimization sau full-timeline baseline; scene index deferred.
- Định nghĩa schema migration/supersession và content-addressed evidence storage trước UI persistence.
- Parser/router fixtures phải chứa Unicode non-BMP, combining marks, punctuation và multiline source.

### P2

- Document frontend code-point conversion helper khi UI hiển thị span.
- Thêm operator diagnostics cho cache hit, budget stop, evidence bytes và refinement counts.
- Ghi cleanup recommendations nếu có; không xóa historical run/evidence.

## Required plan changes

1. Split Phase 1 thành P1A pure contract, P1B structurer, P1C intents.
2. Cho P1A chạy sau base pin mà không phụ thuộc full quality baseline; giữ baseline authority gate trước runtime/ranking phase.
3. Thêm execution-budget phase trước per-clue retrieval.
4. Ghi exact raw/per-clue/video/final fusion order.
5. Chọn OCR-B và truth table hai flag.
6. Sửa Evidence Bundle để candidate final identity có nhiều evidence occurrences.
7. Sửa temporal thành coarse feasibility → refinement → rematch.
8. Đưa hierarchy/scene/hard-tail ra khỏi critical path.
9. Split verifier và solver promotion gates.
10. Tách Search V2 status khỏi legacy degraded; bind content digest vào snapshot/lock.
11. Tách coverage/taxonomy benchmark khỏi independent quality denominator.
12. Giữ promotion per component, không promote một khối Search V2.

## Human decisions

### Required before Phase 1

1. Ghi exact `IMPLEMENTATION_BASE_SHA` (preferred: post-merge SHA chứa `b23483b`; fallback: exact `b23483b`).
2. Duyệt Phase 1A chỉ là pure Query Plan contract + canonical digest + single raw clue/raw-only fallback; không structurer semantics, router, API, frontend hoặc retrieval.
3. Duyệt span unit `unicode_codepoint_v1` và rule exact slice/excerpt hash.
4. Xác nhận allowed files/path overlap của ticket trên dirty worktree.

### Can wait until later

- official manifest path/count/SHA và full baseline lock: bắt buộc trước runtime/ranking, không cần cho P1A unit-only;
- structure/intents human labels: trước P1B/P1C;
- fan-out/P95/RSS/candidate/video/frame budgets: trước P2;
- OCR independent quality labels/threshold: trước OCR quality GO/promotion;
- temporal/video/moment GT: trước P4/P5;
- decoded raw-frame attestation: trước P6 raw mode;
- per-verifier data/model/threshold; QA official matcher; TRAKE real GT;
- ASR/VLM/scene/symbolic hypotheses.

## Recommended Phase 1 scope

Smallest safe task:

```text
Pure Query Plan Envelope v1
+ exact source binding
+ unicode_codepoint_v1 span validator
+ deterministic canonical serialization/digest
+ exactly one raw-source clue for non-empty input
+ explicit failed/raw-only plan for invalid/empty input
+ unit/property tests
- no semantic segmentation
- no capability router
- no API/frontend/snapshot/service wiring
- no retrieval or OCR
```

Detailed coding contract nằm tại `docs/Plans/AIC_SearchV2_Phase1_Implementation_Ticket_2026-08-24.md`.

## Answers to the 30 required review questions

1. v1.1+ vẫn là target tốt nhất: **Yes, materially amended**.
2. Bỏ khỏi core: full graph, scene index, unbounded feedback, universal VLM, symbolic hard tail.
3. Layer thiếu: execution budget, exact stage/fusion order, Search V2 status semantics.
4. Raw baseline được preserve nếu chạy một lần và flag-off không đổi API/snapshot; plan phải test byte parity.
5. Original Phase 1 chưa đủ nhỏ.
6. Capability intents không thuộc ticket đầu; chuyển P1C.
7. N×3 fan-out là high risk; không cho phép mặc định, phải có cost plan.
8. Raw-query retrieval chạy một lần song song/độc lập về logic, lưu riêng khỏi structured evidence.
9. OCR reuse: OCR-B thin adapter trên T3.2, không implementation thứ hai.
10. Hai flag độc lập; Search V2 per-clue OCR cần AND của cả hai + intent + gate.
11. Generalize candidate union bằng provenance wrapper, không đổi primitive/gate-off semantics.
12. Group-by-video sau per-clue evidence, trước temporal reasoning.
13. RRF: legacy per-arm raw RRF; optional per-clue rank fusion; cross-clue ở video aggregation, không flat RRF tất cả.
14. Over-fusion risk có thật và là P0.
15. Evidence Bundle minimal nếu bounded one-to-many records + digest, không graph.
16. Typed semantics sound nếu sparse limitations trả UNCERTAIN/MISSING.
17. Sparse mapped frame không prove exact FIRST/LAST/contact, absence/negation, exact raw-frame boundary.
18. Automatic within-video đúng sau video rank/coarse temporal và phải rematch.
19. Hierarchy không phải core; chỉ optimization after full-timeline baseline.
20. Verifiers phải split theo family.
21. Phase hard-tail phải ra khỏi critical path.
22. Denominator chỉ hợp lệ khi frozen independent GT; taxonomy/113 input không tự là quality denominator.
23. GT thiếu ở OCR unresolved, video/moment/temporal hard cases, verifier, QA answer và symbolic.
24. Raw-core/production replay concept đúng; authority phải pin trước runtime phase.
25. Snapshot/lock thêm plan, budget, adapter/channel, evidence, aggregation, temporal/refinement/verifier/solver digests và statuses.
26. Rollback usable nếu kill switch per component + legacy path retained + snapshot invalidation drill.
27. Latency/memory chưa đủ sớm; thêm P2A budget planner.
28. Trước Phase 1A cần base, scope, span unit và path authorization.
29. Manifest/GT/budgets/decoded policy/solver thresholds có thể đợi tới phase consumer tương ứng.
30. Exact smallest ticket là Pure Query Plan Envelope v1 như mục trên.

## Runtime / validation evidence

| Command/evidence | Exit/result | Classification / limitation |
|---|---|---|
| Git/refs/`gh pr view 65`/checks/`ls-remote` | 0; PR OPEN/CLEAN, head pushed, checks pass | Current remote evidence at review time |
| OCR artifact/corpus hash/count probes | 0; hashes/counts match metadata | Integrity/coverage only, not quality proof |
| `b23483b` targeted OCR tests | 0; `34 passed in 1.41s` | Contract proof; no model-heavy full search |
| T3.2 control verifier, 3 weights × raw/production | 0 for all six; `18/18 byte-identical`, text-bearing changed | No-regression scope proof, not winner proof |
| First control replay with relative corpus | 1; corpus absent in clean worktree | `ENVIRONMENT LIMITATION`; rerun with absolute authoritative corpus passed |
| Current `0cf6576` contract tests | 0; `42 passed in 0.67s` | Fusion/default/identity/TRAKE primitives only |
| First current test command named absent `test_aic_snapshot.py` | 1; no tests ran | `EVIDENCE MISSING`; corrected command passed |
| PR CI | 5/5 pass | Remote CI evidence; not local full-suite rerun |

Không chạy full OCR, corpus regeneration, embedding generation, GPU experiment hoặc destructive benchmark.

## Final readiness verdict

## `PLAN NEEDS REVISION — DO NOT IMPLEMENT YET`

Reviewed revision đã đóng các vấn đề kiến trúc có thể đóng bằng review. Coding vẫn bị chặn cho tới khi human pin base và duyệt exact Phase 1A contract. Original master plan được phân loại **MATERIAL REVISION**, không accepted as-is.
