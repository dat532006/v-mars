# AIC Search V2 — CURRENT → TARGET Gap — 2026-08-24

**Exact CURRENT authority:** `0cf6576e2241d882acd00d087f3be88281dbbe75`  
**Architecture decision:** **v1.1+**  
**Minimum deployable baseline:** v1.1 backbone  
**Trạng thái:** target/gap decision cho human review; không phải implementation hoặc promotion approval

## CURRENT summary

CURRENT là hệ AIC ba-arm frame-first, có operator safety path mạnh nhưng chưa evidence-aware:

- KIS/Q&A: full query → ba arm visual/metadata/object → slot fill → raw RRF → production shot diversity.
- TRAKE: nhánh một-arm/two-stage riêng, có per-event candidate và strict temporal order.
- Within-video: full official mapped timeline, nhưng chỉ chạy sau human-selected video.
- OCR tại local HEAD: detector, identity, union và provenance contracts chưa nối runtime.
- OCR T3.2 loader/channel/flag tồn tại ở remote `b23483b`, không ở exact HEAD.
- Không có lossless semantic structurer, capability intents, per-clue retrieval, shared video-level evidence aggregation, typed temporal public layer, structured verifier hoặc task solver ngoài TRAKE hiện hữu.
- Snapshot/lock/freeze/pack/provenance là tài sản kiến trúc phải giữ nguyên semantics fail-closed.

## v1.1 architecture assessment

**Verdict v1.1: ACCEPT AS BACKBONE, MODIFY BEFORE FINAL TARGET.**

Những phần v1.1 đúng và giữ lại:

1. raw query bất biến và raw full-query retrieval luôn tồn tại làm safety path;
2. lossless structuring thành clue/constraint có provenance;
3. per-clue multimodal retrieval thay vì ép mọi clue vào một embedding;
4. candidate identity canonical và channel-neutral;
5. video-level evidence aggregation là họ giả thuyết cần ablation, không hard-code cộng score khác scale;
6. typed temporal constraints ở trên execution engine;
7. automatic within-video và coarse-to-fine raw-frame refinement;
8. verifier tách solver, VLM chỉ late/bounded/opt-in;
9. production promotion qua raw-core và exact production-order replay.

Những phần cần sửa/bổ sung:

- v1.1 chưa khóa router failure semantics rõ bằng một **multi-label capability-intent layer không có quyền tắt raw baseline**;
- evidence model cần chốt ở **lightweight Evidence Bundle**, không để mở tới generic graph ngay P0;
- hierarchy cần bắt đầu từ topology đã có `video → shot → official frame`, không build scene index trước video aggregation;
- feedback loop không vào mandatory core; chỉ bounded experiment sau verifier;
- target phải phân biệt local HEAD với remote T3.2 và đặt một human base-checkpoint gate trước coding;
- target phải ghi rõ default manifest 100-query hiện tại là deployment blocker cho vòng 25-query, không phải retrieval feature.

## Architecture Challenge

### A. Capability / Query Router

Query evidence justify một layer capability intent:

- 111 unique query có mixture rất rộng: static visual, multi-shot, exact boundary, OCR/QA, count, relation, negation và symbolic.
- R1_NEW đã có OCR numeric QA, exact count/legend exclusion, TRAKE và “ngay sau” temporal; pipeline đắt không thể mặc định chạy cho mọi câu.
- Detector OCR hiện tại chứng minh codebase đã chấp nhận versioned deterministic gating.

Thiết kế được chọn:

- multi-label intents, không single-class;
- rules/versioned schema trước model classifier;
- output là lời khuyên capability, không trực tiếp loại bỏ pipeline;
- `visual=true` và raw baseline chạy mặc định trong experimental Search V2;
- unknown/low-confidence/parse failure → intents conservative + raw-only fallback;
- mọi intent/version/confidence đi vào snapshot/provenance.

**Decision: `ADOPT_NOW`, P0.** Lợi ích chính ban đầu là isolation/replay/provenance; latency saving chỉ được claim sau benchmark.

### B. Hierarchical Video Representation / Index

CURRENT đã có topology vật lý:

```text
video_id -> shot_id -> CorpusRow(n, frame_idx, pts_time)
```

Nhưng `shot_id` là phân đoạn suy từ adjacent cosine + time gap; 80.776 shots là calibration về granularity, không phải semantic scene GT. Tạo `scene` mới đòi artifact, schema, hash, memory, producer provenance và independent measurement chưa có.

Thiết kế được chọn:

- dùng hierarchy hiện có để group evidence và chọn shot-window;
- không đổi official identity;
- không build embedding mới cho P0/P1;
- scene index chỉ là experiment nếu video aggregation chứng minh bottleneck candidate/latency.

**Decision:** minimal `video → shot → frame` = `ADOPT_LATER` sau video aggregation; full scene index = `DEFER/NEEDS_MORE_EVIDENCE`.

### C. Evidence Bundle / Evidence Graph

CURRENT result có score, arm ranks, row metadata, optional OCR evidence; snapshot và Machine LOCK đã có chỗ bind config/evidence. Đủ để mở rộng thành bundle phẳng, versioned.

Full graph chưa có consumer bắt buộc:

- temporal layer chỉ cần clue evidence + typed relation states;
- UI review cần audit trail, không cần graph traversal/editor;
- graph tăng serialization, migration, memory và deterministic-order cost.

**Decision:** lightweight Evidence Bundle = `ADOPT_NOW`, P0; full graph = `REJECT` cho target này. Có thể tái xét khi xuất hiện consumer cụ thể.

### D. Missing-Evidence Feedback Loop

`search_within_video` là backend primitive tốt, nhưng CURRENT không có verifier nào phát hiện thiếu bằng structured state. Loop trước verifier sẽ chỉ là heuristic/agentic retry.

Thiết kế được phép về sau:

- chỉ HIGH-risk query;
- tối đa 1 refinement iteration ban đầu;
- top-N video, candidate/frame/time budgets cố định;
- request tạo từ `MISSING|UNCERTAIN` evidence state;
- deterministic plan và stop reason vào provenance;
- không self-call HTTP; gọi service primitive.

**Decision: `ADOPT_LATER`, P2, sau verifier.** Unbounded agent loop bị `REJECT`.

### E. Hierarchical Temporal Grounding

TRAKE cho phép reuse monotonic tuple ordering; within-video cho phép scan timeline mapped. Tuy nhiên exact `FIRST/LAST/START/END/NEAR/APPROX_GAP/SAME_SHOT` không thể đồng nhất với một strict-increasing DP.

Thiết kế được chọn:

1. typed temporal semantics trước;
2. baseline matcher trên official keyframes;
3. sau khi video-level aggregation ổn, dùng shot windows để giảm candidate;
4. optional raw-frame localization chỉ trong bounded window và giữ decoded attestation;
5. first/last/contact cần verifier boundary riêng.

**Decision: `ADOPT_LATER`, P1.** Không training grounding model mới trong target hiện tại.

## Architecture Decision

**Chọn Decision B — v1.1+.**

v1.1 vẫn là minimum deployable baseline. v1.1+ thêm ba quyết định cụ thể:

1. deterministic, multi-label Capability Intents, advisory-only;
2. versioned Lightweight Evidence Bundle bind vào snapshot/Machine LOCK;
3. coarse-to-fine temporal refinement trên hierarchy sẵn có `video → shot → official frame`, không scene index mới.

Feedback loop bounded nằm trong target roadmap nhưng không thuộc minimum core và không được promotion cùng P0. Full evidence graph, universal VLM solver và unbounded agent loop không thuộc target.

## Decision rationale

Không chọn giữ nguyên v1.1 vì router failure semantics, evidence representation và hierarchy boundary cần cụ thể hơn để coding session không tự diễn giải khác nhau.

Không chọn v1.2 vì:

- CURRENT thiếu độc lập GT cho phần lớn hard tail;
- local checkout còn lệch remote T3.2 41 commit;
- chưa có scene artifact hoặc evidence-graph consumer;
- latency/memory budgets chưa được owner khóa;
- full hierarchy + feedback loop + solver cùng lúc sẽ biến thành big-bang rewrite và làm khó attribution.

v1.1+ giữ migration path add-only, feature-flagged và đo từng phase.

## Selected TARGET execution graph

```text
                         MANDATORY CORE

Immutable Raw Query + bytes SHA + source identity
        |
        +--------------------------> Raw Baseline Search
        |                              (CURRENT 3 arms, always available)
        |
        v
Lossless Query Structurer --fail/partial--> raw-only fallback
        |
        +--> Capability Intents (multi-label, advisory, versioned)
        |
        v
Structured Clues + typed constraints + exact source spans
        |
        v
Per-clue Retrieval Adapter
  visual -> CURRENT arms
  OCR    -> T3.2 experimental channel when available/allowed
  ASR    -> absent until artifact/contract exists
        |
        v
Canonical Candidate Union: source key -> CorpusRow -> (video_id, frame_idx)
        |
        v
Lightweight Evidence Bundle
        |
        v
Video-level Evidence Aggregation (ablation family, not shared-score sum)
        |
        v
Typed Temporal Matcher
        |
        v
Automatic bounded Within-Video Refinement
        |
        v
Structured Verifiers -> task-specific QA / TRAKE / event solver
        |
        v
CURRENT production ordering -> snapshot -> Machine LOCK -> review -> submission

                    OPTIONAL / LATER CAPABILITIES

shot-window coarse-to-fine -> optional attested raw-frame localization
bounded missing-evidence iteration (after verifiers)
ASR channel after artifact/provenance authority

                    EXPERIMENTAL HARD TAIL

scene index | learned router | late VLM verifier | symbolic sequence solver
```

Gate-off graph luôn đi từ raw query qua CURRENT production path và phải giữ exact output/snapshot bytes.

## Extension decision table

| Extension | Query evidence | Current-code fit | Expected benefit | Cost | Risk | Priority | Decision |
|---|---|---|---|---|---|---|---|
| Capability Intents | Hầu hết 111 query multi-label; R1_NEW đã trộn OCR/count/temporal | Tốt: versioned OCR gate, query types, snapshot | Chỉ bật capability cần thiết; attribution; về sau giảm latency | Thấp–vừa | False negative làm mất recall nếu router có quyền prune | P0 | `ADOPT_NOW`, advisory-only |
| Minimal video→shot→frame hierarchy | Multi-shot nổi bật R2/R3/R1_NEW | Tốt: `video_id`, `shot_id`, PTS, within-video | Group evidence, temporal window, giảm candidate | Vừa | Shot không phải semantic scene | P1 | `ADOPT_LATER` |
| Full scene index | Chưa có query/GT chứng minh cần hơn shot-window | Yếu: không artifact/schema/producer | Có thể giảm scan dài | Cao | Drift, storage, identity confusion | P2 | `NEEDS_MORE_EVIDENCE` / `DEFER` |
| Lightweight Evidence Bundle | Mọi compositional query cần clue/evidence/constraint status | Tốt: result/provenance/snapshot/lock seams | Debug, temporal, verifier, human review | Vừa | Payload/migration nếu schema phình | P0 | `ADOPT_NOW` |
| Full Evidence Graph | Không có consumer bắt buộc | Yếu | Flexible traversal | Rất cao | Over-engineering, nondeterminism | — | `REJECT` |
| Bounded missing-evidence loop | Count/negation/attribute uncertainty | Tốt về within-video, yếu vì chưa verifier | Targeted refinement | Vừa–cao | Latency explosion, self-confirmation | P2 | `ADOPT_LATER` sau verifier |
| Unbounded/agentic feedback | Không query evidence nào cần | Không phù hợp safety/replay | Không đo được | Rất cao | Không deterministic | — | `REJECT` |
| Hierarchical temporal grounding | Exact boundary/sequence xuất hiện nhiều vòng | Tốt: TRAKE + shot + within-video | Better moment localization, lower candidate cost | Vừa–cao | Over-prune boundary | P1 | `ADOPT_LATER` |
| Train grounding model mới | Không dataset/GT/training path | Yếu | Có thể tăng quality | Rất cao | Không attributable, no data authority | P2+ | `DEFER` |

## Capability gap matrix

| Capability | CURRENT | Evidence | Reusable primitive | Gap | Required change | Risk |
|---|---|---|---|---|---|---|
| Immutable raw query | `ALREADY_PRODUCTION` | intake source text/SHA | `ParsedQuery`, workspace source fields | Snapshot chưa bind full source/structurer lineage | Giữ bytes/hash, thêm plan id/version | Low |
| Raw safety retrieval | `ALREADY_PRODUCTION` | 3-arm service/API | `AicSearchService.search` | Search V2 có thể vô tình thay default | Nhánh raw luôn chạy/available, exact gate-off tests | High if broken |
| Query Structurer | `ABSENT` | chỉ token chunk/event parser | intake/chunking | Không clue/span/required/constraint | Pure lossless versioned structurer | Medium |
| Source-span provenance | `ABSENT` | source hash có, span không | immutable text | Không map clue về raw bytes/text | validated `[start,end)` Unicode indices + excerpt hash | Medium |
| Capability intents/router | `PARTIAL` | OCR gate + query type | `ocr_gate`, manifest types | Không multi-label/general fallback | deterministic intent contract | Medium |
| Per-clue retrieval | `ABSENT` | only full-query arms | arm specs/run helpers | Không adapter/bounded clue calls | reuse service/channel adapter | High latency |
| Multimodal routing | `PARTIAL` | object/metadata; remote OCR | retrieval + T3.2 seams | ASR absent, no common contract | modality result protocol | High calibration |
| Candidate union | `PRIMITIVE_EXISTS_NOT_CONNECTED` | pre-T3.2 union | `union_ranked_candidate_rows` | Không generic provenance/multi-clue bound | extend evidence map, keep identity | Medium |
| Video-level aggregation | `ABSENT` | TRAKE stage1 không shared | RRF, group by video | Không clue coverage/missing clue | three ablation strategies | High quality |
| Evidence representation | `PARTIAL` | arm ranks/OCR evidence | result/snapshot/lock | Không clue/relation/status | Evidence Bundle v1 | Medium payload |
| Temporal constraints | `PARTIAL` | TRAKE strict order | `_time_key`, PTS/shot | Không typed public semantics | constraint enum + hard/soft/tolerance | High semantics |
| Temporal solver | `PARTIAL` | TRAKE tuple engine | `build_trake_answers` | KIS/general constraints absent | adapter + matcher, preserve TRAKE solver | High |
| Hierarchy | `PARTIAL` | video/shot/frame topology | CorpusRow/shot map | no window artifact/policy | in-memory grouping first | Medium |
| Automatic within-video | `PARTIAL` | manual full-timeline route | `search_within_video` | no trigger/top-N/budget/snapshot | backend orchestrator | High latency |
| Feedback loop | `DEFERRED` | no structured missing state | within-video later | no requester/stop/budget | only after verifier | High |
| Raw-frame localization | `PARTIAL` | decoded attestation/manual frame tools | frame context/provenance | no automatic bounded localizer | opt-in window + attestation | High safety |
| OCR | `PRIMITIVE_EXISTS_NOT_CONNECTED` local; `EXPERIMENTAL` remote | artifact complete; quality unresolved | gate/identity/provenance; remote loader/channel | base mismatch + independent GT | integrate only after base choice; keep flag off | High promotion |
| ASR | `UNKNOWN/ABSENT` on AIC path | no verified AIC artifact in audit | generic legacy not callable | no schema/index/provenance | separate discovery phase | High evidence |
| Count verifier | `ABSENT` | many exact count queries | evidence bundle future | no detector/consensus | bounded verifier | High quality |
| Relation/comparison verifier | `ABSENT` | R3 hard tail | evidence bundle future | no structured status | task-specific verifier | High |
| Negation verifier | `ABSENT` | R3/R1_NEW | none | embedding cannot prove absence | bounded observation policy | Very high |
| Attribute verifier | `ABSENT` | color/clothing/position common | object evidence partial | detector labels insufficient | structured verifier | High |
| First/last/contact verifier | `PARTIAL` | TRAKE monotonic only | timeline/within-video | boundary semantics absent | boundary scan + tolerance | High |
| QA solver | `PARTIAL` | human answer field only | OCR evidence/answer confirm | no evidence-to-answer solver | separate QA solver | High |
| TRAKE solver | `ALREADY_PRODUCTION` path | runtime/tests | current TRAKE modules | quality GT limited | preserve, add typed adapter only | Medium |
| Symbolic/event solver | `ABSENT` | R3 q30 etc. | TRAKE pieces | no symbolic representation | defer hard-tail module | Very high |
| Result provenance | `PARTIAL` | arm/OCR fields | Pydantic result | no clue/plan/verifier lineage | Evidence Bundle + plan digest | Medium |
| Snapshots | `ALREADY_PRODUCTION`, extensible | context digest/OCR seam | `snapshot_id` | not bind Search V2 plan/evidence | versioned plan/evidence digest | High review |
| Benchmark | `PARTIAL` | raw runner/reports/tests | eval scripts, production route | 111-query independent GT incomplete | frozen manifest + labels by authority | High evidence |
| Production promotion | `ALREADY_PRODUCTION` safety gate, capability-specific evidence absent | freeze/pack/validators | exact production route | no Search V2 gate matrix | phase GO/MODIFY/DROP + two replays | High |

## Reuse/extend/refactor decisions

### Reuse unchanged

- corpus schema/loading/hash and `CorpusRow` official identity;
- existing three `ArmSpec` defaults;
- raw `AicSearchService.search` behavior;
- `rrf_detailed`, tier sizes and `diversify_by_shot` production order;
- mapped/decoded/synthetic provenance classification;
- query intake UTF-8/source SHA rules;
- workspace state machine, review confirmation, freeze/pack validators;
- TRAKE answer/cardinality and existing tuple solver for TRAKE.

### Extend behind versioned contracts

- snapshot context: plan/structurer/router/evidence/refinement config digest;
- result item: Evidence Bundle reference/summary;
- Machine LOCK fingerprint: exact evidence/plan fingerprint;
- candidate union: channel/clue provenance and global bound;
- within-video: automatic orchestrator over existing service method;
- TRAKE: adapter from typed events, not rewrite.

### Refactor only if tests prove parity

- extract a per-clue retrieval adapter around existing arm execution;
- separate raw fused outcome from production-order decorator as explicit named stages;
- expose pure video aggregation and temporal matcher modules.

Không refactor retrieval tower/corpus loading, submission gates hoặc frontend state machine chỉ để “clean architecture”.

## Dependency graph

```text
Human base-checkpoint + manifest authority
  -> Phase 0 baseline locks
  -> Query Plan contracts
       -> Structurer + capability intents
       -> Per-clue retrieval
            -> Candidate/Evidence Bundle
                 -> Video aggregation
                      -> Typed temporal matcher
                           -> Automatic within-video
                                -> Structured verifiers
                                     -> QA/TRAKE/event solvers
                                          -> optional bounded feedback
  -> phase-by-phase raw + production replay
  -> final promotion gate
```

OCR dependency riêng:

```text
human chooses/merges T3.2 base
  -> pin artifact/meta/corpus identities
  -> independent OCR labels
  -> opt-in per-clue OCR experiment
  -> never promote merely because loader/tests pass
```

## Data/API/provenance contracts needed

### D1. Immutable Raw Query Contract

- authority: source bytes + UTF-8 decoded text + source SHA256 + filename/query identity;
- structured output không được overwrite `btc_source_text` hoặc raw search text;
- raw full-query search luôn callable;
- structurer absent/fail/invalid/partial → raw-only, explicit warning/status;
- source change invalidates plan/ranking/review.

### D2. Structured Query Contract — minimal v1

```json
{
  "schema_version": 1,
  "query_id": "...",
  "source_sha256": "...",
  "structurer_version": "...",
  "status": "complete|partial|failed",
  "clues": [{
    "clue_id": "c1",
    "clue_text": "...",
    "source_span": [0, 42],
    "required": true,
    "modality_intents": ["visual"],
    "temporal_role": "event|context|none",
    "constraints": [],
    "confidence": 1.0
  }],
  "warnings": [],
  "provenance": {}
}
```

Chỉ các field trên có consumer đã định nghĩa. Invalid span, empty clue, overlapping exact duplicate hoặc source hash mismatch fail contract. Duplicate semantic clue không tự merge; ghi warning để không mất source evidence. Single-scene/no-temporal query hợp lệ với một clue và constraints rỗng.

### D3. Capability Intent / Router Contract

- multi-label: `visual`, `multi_shot`, `temporal`, `ocr`, `asr`, `count`, `relation`, `comparison`, `negation`, `qa`, `trake`, `symbolic`;
- mỗi intent có `enabled`, `reason`, `confidence`, `detector_version`;
- rules chỉ bật capability; không tắt raw baseline;
- unknown/low confidence → conservative intents, không prune;
- plan digest gồm normalized intents/version;
- intent change làm snapshot khác và review stale.

### D4. Per-Clue Retrieval Contract

- input bind `query_id`, `source_sha256`, `clue_id`, text/span, modalities, language provenance;
- visual route reuse named existing arms/config; OCR/ASR là supplemental channel, không giả cùng score scale;
- mỗi channel có top-K, overall candidate bound, timeout, status `ok|skipped|degraded|failed`;
- failure của optional channel không xóa raw path; required channel failure đánh degraded;
- output dùng canonical row/identity và score/rank provenance.

### D5. Candidate Identity Contract

```text
external source key (OCR: video_id,n)
  -> AuthoritativeFrameResolver
  -> CorpusRow(row, video_id, n, frame_idx, pts_time, shot_id)
  -> candidate/evidence identity (video_id, frame_idx)
  -> video identity video_id
  -> official output same (video_id, frame_idx)
```

Không suy frame từ PTS/FPS; hierarchy chỉ attach grouping metadata.

### D6. Video-Level Evidence Aggregation Contract

Interface phải ablate ít nhất:

1. rank/RRF clue fusion;
2. normalized soft coverage;
3. weighted coverage + missing-required-clue penalty.

Output: video rank, per-clue coverage, best evidence identities, missing/uncertain clues, temporal-ready ordered evidence, strategy/version. Không cộng trực tiếp raw CLIP/SigLIP/OCR/ASR/object scores.

### D7. Evidence Bundle Contract

Minimal persistent item:

```text
evidence_id, clue_id, modality, channel, source_identity,
candidate_identity, video_id, n, frame_idx, pts_time, shot_id,
rank, raw_score, normalized_score(optional), relation_states,
constraint_states, provenance, status
```

Danh sách canonical sort; schema/version/config digest; `MISSING`/`UNCERTAIN` là state thật. Bundle fingerprint đi cùng snapshot và machine lock. Full graph không thuộc contract.

### D8. Typed Temporal Contract

Public enum v1: `BEFORE`, `AFTER`, `START_OF_VIDEO`, `END_OF_VIDEO`, `FIRST`, `LAST`, `NEAR`, `APPROX_GAP`, `SAME_SHOT`.

Mỗi constraint bind clue ids, `hard|soft`, tolerance/unit, weight, missing behavior, source span và parser confidence. Matcher trả `PASS|FAIL|UNCERTAIN|MISSING`, score contribution, chosen evidence và tie-break. DP chỉ là implementation detail.

### D9. Automatic Within-Video Contract

- trigger: video aggregation đủ confidence nhưng moment/clue còn thiếu;
- v1 mặc định experiment: top-N=khóa bởi benchmark, không hard-code trong architecture;
- query từng clue, không luôn full raw text;
- universe: official mapped rows của video; raw frame chỉ opt-in khác;
- global cap/time budget, deterministic sort;
- plan/refinement provenance vào snapshot;
- result chỉ thành machine answer trước lock; sau lock không tự mutation.

### D10. Feedback Loop Contract

Không activate trước verifier. Nếu experiment: một requester thuần deterministic từ missing states; max iteration/video/frame/time; exact stop reason; no-evidence trả unchanged base + status, không fabricate evidence.

### D11. Verifier Contract

Verifier riêng cho count, attribute, relation, comparison, negation, action state, OCR/ASR evidence và temporal boundary. Input chỉ bounded evidence; output structured status/confidence/observations/provenance. Không trực tiếp ghi submission answer.

### D12. Task-Specific Solver Contract

- QA solver: evidence-to-answer + answer provenance + abstain;
- TRAKE solver: giữ exact event cardinality/current tuple engine;
- symbolic/event solver: module riêng, deferred;
- không dùng một generic VLM call làm universal solver.

### D13. VLM Policy

Chỉ late verifier/reasoner trên bounded evidence, opt-in, deterministic params nếu có, full model/prompt/input hash, không bypass structured evidence, không làm temporal-boundary oracle và không promotion nếu không independent benchmark.

## Technical risks

| Risk | Severity | Mitigation/gate |
|---|---|---|
| Implement trên sai base (`0cf6576` vs `b23483b`) | Critical | Human chọn exact base trước Phase 0; plan/test lock ghi SHA. |
| Router false negative làm mất recall | Critical | Advisory-only; raw path luôn chạy; intent không có quyền prune ở P0. |
| Source-span drift do Unicode/normalization | High | Span trên exact decoded source, excerpt/hash validation, NFC chỉ ở detector view. |
| Candidate identity split | Critical | Sole resolver/corpus authority; final identity `(video_id,frame_idx)`. |
| Score mixing khác scale | High | Rank/normalized ablations, không direct sum mặc định. |
| Evidence payload làm workspace phình | Medium | Bundle bound, summary in poll view, immutable artifact/reference nếu cần. |
| Snapshot không bind đủ config | Critical | Canonical plan/evidence/refinement digest; mutation tests. |
| Automatic within-video overrun | High | top-N/frame/time budgets + cancellation + benchmark. |
| Shot hierarchy over-prune exact boundary | High | raw mapped timeline fallback; compare against non-hierarchical matcher. |
| OCR self-evaluation | Critical | independent labels only; unresolved denominator giữ nguyên. |
| Negation “absence” bị coi là proof | High | `UNCERTAIN` default; observation coverage required. |
| Submission gates bị bypass | Critical | existing workspace/export E2E mandatory every phase affecting result. |

## Latency/complexity risks

CURRENT có thể chạy ba model arm và load matrix 817 MB. Per-clue fan-out nhân chi phí theo clue; automatic within-video lại nhân theo video. Vì chưa có owner budget, mọi con số top-N/max clue chỉ là benchmark parameter.

Nguyên tắc:

- cache query/clue embeddings theo source+plan digest;
- reuse hot corpora/towers và encoder locks;
- bound số clue được retrieve riêng;
- raw baseline không chạy lại cho mỗi clue;
- router chỉ giúp giảm latency sau khi false-negative gate và parity chứng minh được;
- report P50/P95, peak RSS, candidate/evidence count, cold/warm riêng;
- không promotion nếu P95/bộ nhớ vượt budget human duyệt.

## P0 / P1 / P2

### P0 before R2

1. human chọn base checkpoint và official manifest authority;
2. freeze raw + exact production baseline;
3. immutable Query Plan/structurer contract + advisory capability intents;
4. per-clue visual retrieval adapter với raw safety path;
5. canonical candidate/evidence bundle;
6. video-level aggregation ablation;
7. typed temporal semantics tối thiểu;
8. automatic mapped within-video experiment;
9. OCR chỉ tiếp tục opt-in sau khi reconcile remote T3.2 và independent labels.

### P1 high value

- shot-window hierarchical temporal;
- count/attribute/relation/comparison/boundary verifiers;
- QA solver có abstain;
- TRAKE typed adapter và real-GT evaluation;
- ASR artifact/provenance discovery nếu có evidence.

### P2 hard tail / defer

- bounded missing-evidence loop;
- negation verifier với coverage semantics;
- late VLM verifier;
- symbolic/event solver;
- scene index experiment.

## Explicitly deferred modules

- full Evidence Graph;
- learned router/classifier;
- scene embedding/index production;
- unbounded agent loop;
- universal VLM solver;
- model training mới cho temporal grounding;
- automatic decoded/raw-frame submission trước attestation contract;
- symbolic R3-q30 solver trước khi P0/P1 foundation pass.

## Human decisions still required

1. Chọn exact implementation base: local HEAD, remote PR head hay post-merge `develop`.
2. Xác nhận official manifest path/count/SHA cho vòng tiếp theo.
3. Duyệt v1.1+ và extension decisions A–E.
4. Duyệt Query Plan/Evidence Bundle/typed temporal schema v1.
5. Duyệt latency P50/P95, peak RSS, max clue/video/frame budgets.
6. Cung cấp/duyệt independent GT policy cho OCR, temporal, QA/count/relation.
7. Quyết định T3.2 remote được merge/rebase/cherry-pick thế nào; audit này không làm việc đó.
8. Xác nhận policy decoded raw-frame và official 2026 matcher/format.
9. Chọn promotion threshold theo từng capability; không dùng một mean score che regression.

## Query corpus audit and capability taxonomy

### Parse/count/duplicate evidence

Normalization dùng cho duplicate audit: Unicode NFC + lowercase + collapse whitespace; không sửa chính tả hoặc paraphrase.

| Set | Raw entries | Unique trong set | Anomaly |
|---|---:|---:|---|
| R1_OLD | 23 | 23 | Thiếu số 3 và 21; không tạo câu giả. |
| R2_OLD | 30 | 29 | q3 và q4 normalized-exact duplicate. |
| R3_OLD | 35 | 35 | Không thấy numbering gap/duplicate exact. |
| R1_NEW | 25 | 24 | q8 và q14 normalized-exact duplicate. |
| **Tổng** | **113** | **111** | **2 duplicate groups**. |

Nhãn OLD dưới đây là **phân loại phân tích**, không phải official BTC task label. `D1..D4`: simple visual → multi-attribute → multi-scene/QA → compositional/exact-boundary. Tags: `V` visual, `MS` multi-shot, `SE` start/end, `T` temporal sequence, `B` first/last/contact boundary, `O` OCR/scene text, `A` ASR/spoken, `Q` QA, `C` counting, `R` spatial/relation, `P` comparison, `N` negation/exclusion, `At` attributes, `S` symbolic, `W` world/domain knowledge.

### R1_OLD — 23 entries

| Query | Analytic type | Tags | D | Capability pressure |
|---|---|---|---:|---|
| 1 | KIS-like | MS,At,W | D3 | video fingerprint hai cảnh, domain spaceflight |
| 2 | KIS-like | V,C,At | D2 | count range + rare species |
| 4 | TRAKE-like | T,B | D4 | four exact first/last/contact moments |
| 5 | KIS-like | V,At,R | D2 | two-person attributes + farm layout |
| 6 | KIS-like | SE,V,At | D2 | opening composition |
| 7 | KIS-like | V,At,W | D2 | fine-grained bird attributes |
| 8 | KIS-like | V,At | D2 | distinctive child/object scene |
| 9 | KIS-like | V,At,R | D2 | dense attribute bundle |
| 10 | KIS-like | V,C,R,At | D2 | three people, clothing, instrument |
| 11 | KIS-like | MS,R | D3 | cause/appearance across setup and shadow |
| 12 | KIS-like | MS,T,C,At | D3 | ordered food decoration |
| 13 | KIS-like | T,B | D3 | ordered disassembly/cleaning endpoint |
| 14 | KIS-like | MS,SE,O | D3 | start sculpture, later smoke/text |
| 15 | QA-like | Q,O,A,W | D3 | place name from program evidence |
| 16 | TRAKE-like | T,B | D4 | first rotation/contact/bow/movement |
| 17 | KIS-like | V,O,At | D3 | event banner + people identities |
| 18 | TRAKE-like | T,B | D4 | exact preparation actions; duplicate E2 label anomaly |
| 19 | QA-like | Q,O,A,W | D4 | extract two lines of poetry |
| 20 | KIS-like | V,C,At | D2 | exact object count/composition |
| 22 | QA-like | Q,O | D3 | recipe title from document |
| 23 | KIS-like | V,W | D2 | dangerous animal + film clue |
| 24 | KIS-like | V,C,R,At | D3 | ordered cyclists from overhead |
| 25 | KIS-like | T,B,P | D4 | overtake then remains leader to finish |

### R2_OLD — 30 entries, 29 unique

| Query | Analytic type | Tags | D | Capability pressure |
|---|---|---|---:|---|
| 1 | KIS-like | V,C,At | D2 | group clothing/object attributes |
| 2 | KIS-like | MS,T,At | D3 | parade sequence + giant lantern |
| 3 | QA-like | Q,O,MS | D3 | location text under map |
| 4 | Duplicate of q3 | Q,O,MS | — | exact duplicate, must not double-weight |
| 5 | KIS-like | MS,O,At | D3 | robot exhibit + ending book text |
| 6 | KIS-like | MS,T,At | D2 | fountain/candles then woman |
| 7 | KIS-like | MS,SE,At | D3 | snowman opening, vase ending |
| 8 | KIS-like | SE,T | D3 | bridge opening, ~30 s later boat wake |
| 9 | KIS/QA-like | V,O,W | D3 | rare 211 kg fact + crane scene |
| 10 | TRAKE-like | T,B | D4 | three exact action boundaries |
| 11 | KIS-like | MS,O,At | D3 | reader then book cover |
| 12 | KIS-like | MS,SE,T | D3 | fashion sequence from opening to finale |
| 13 | KIS-like | O,C,T | D4 | two prices + 12-per-tier production |
| 14 | QA-like | O,C,N,S | D4 | 5×10 layout, exclusion, mortality percent |
| 15 | KIS-like | MS,T | D3 | skateboard → Deadpool → sword action |
| 16 | KIS-like | MS,O,R | D3 | numbered pillar then bridge |
| 17 | KIS-like | V,O,At | D2 | text on glasses |
| 18 | KIS-like | SE,O,At | D2 | ending cat name tag |
| 19 | KIS-like | SE,V,At | D2 | stream opening and ending child |
| 20 | KIS-like | MS,T,O | D4 | salt field → sign → exact house text |
| 21 | QA-like | Q,O,S | D4 | derive digit from exercise/answer clue |
| 22 | TRAKE-like | T,B | D4 | three exact security actions; duplicate E2 label anomaly |
| 23 | KIS-like | V,At | D2 | sensor-equipped toy |
| 24 | KIS-like | MS,C,W | D3 | three endangered fish instances |
| 25 | KIS-like | MS,SE,W | D3 | robot/cows then predicted interview ending |
| 26 | KIS-like | MS,T,W | D3 | interview → coastal movement → sacks |
| 27 | KIS-like | MS,O | D3 | meeting + LED text |
| 28 | KIS-like | MS,At | D2 | multiple fish species |
| 29 | KIS-like | MS,At | D2 | port opening + interview |
| 30 | KIS-like | V,T | D2 | horse race crowd/action |

### R3_OLD — 35 entries

| Query | Analytic type | Tags | D | Capability pressure |
|---|---|---|---:|---|
| 1 | TRAKE-like | T,B | D4 | two exact cooking boundaries |
| 2 | KIS-like | MS,R,W | D3 | punched metal then inferred use |
| 3 | QA/KIS-like | O,C,S | D4 | map/airport infographic, four points |
| 4 | KIS-like | C,R,T | D3 | size/order relation then bird |
| 5 | KIS-like | MS,R,N,At | D3 | left/right lights on/off |
| 6 | KIS-like | P,At,T | D3 | closer view, U lights, no plate |
| 7 | KIS-like | MS,W,At | D3 | fire sequence + location clue |
| 8 | KIS-like | MS,T,W | D3 | spacecraft scan and orbit |
| 9 | KIS-like | V,At,W | D2 | themed balloons |
| 10 | QA-like | Q,A,W | D3 | dog competition interview context |
| 11 | KIS-like | V,O | D2 | 120 km/h sign |
| 12 | KIS-like | V,R | D2 | dragon performers in football kit |
| 13 | QA-like | Q,O | D3 | event location from video text |
| 14 | KIS-like | MS,O,W | D3 | fruit art entities/390 tank |
| 15 | KIS-like | B,C | D3 | last shrimp, five already peeled |
| 16 | KIS-like | V | D1 | small turtles eating |
| 17 | KIS-like | MS,C,R | D3 | two then four women/location |
| 18 | KIS-like | B,R,P | D3 | opposite cart directions at ending |
| 19 | KIS-like | MS,O,C | D3 | phone operation selecting 50 ml |
| 20 | QA-like | Q,O,A,W | D4 | identify artist from CD/news |
| 21 | KIS-like | B,P,At | D3 | podium order and clothing |
| 22 | KIS-like | MS,R | D2 | inside-package perspective then plate |
| 23 | KIS-like | MS,R,T | D3 | superhero approaches/interacts with baby |
| 24 | TRAKE-like | T,B | D4 | first appearance of four landmarks |
| 25 | KIS-like | MS,C,R | D3 | three workers and middle action |
| 26 | KIS-like | O,W | D3 | QL60/KM00/Tân An marker |
| 27 | KIS-like | V,At,W | D2 | Trump + apparent officer/airport |
| 28 | KIS-like | MS,C | D3 | robot + 3D model + three fingers |
| 29 | KIS-like | MS,A,W | D3 | contestant then sign-language interview |
| 30 | Symbolic-like | T,C,R,S | D4 | ingredient-position symbolic layer sequence |
| 31 | KIS-like | MS,R,P,N | D4 | compare three-panel layouts/hair/text positions |
| 32 | QA/KIS-like | C,N,T,O | D4 | count grill pieces despite oven/gas distractor |
| 33 | QA-like | Q,O,S | D4 | GDP growth/structure infographic |
| 34 | KIS-like | MS,R,T | D3 | EV chassis battery-swap operations |
| 35 | QA-like | Q,O,A,W | D4 | virus identity from 88% fatality fact |

### R1_NEW — 25 files, 24 unique

| Query | Official type | Tags | D | Capability pressure |
|---|---|---|---:|---|
| p1-1 | KIS | V,C,R,At | D4 | >5 people, 1 glasses, exactly 3 red hats |
| p1-2 | KIS | MS,SE,C | D3 | four map occurrences then dam/rain close-up |
| p1-3 | QA | Q,O,C | D3 | final numeric scale reading |
| p1-4 | KIS | MS,O,At | D3 | lions/London Zoo board then staff weighing |
| p1-5 | KIS | SE,T | D3 | first ingredient action to slow-motion ending |
| p1-6 | KIS | MS,At,W | D3 | gem inspection then aerial mine |
| p1-7 | KIS | SE,T,At | D3 | boiling opening to plated ending |
| p1-8 | KIS | T,R,At | D3 | ordered placement around/center |
| p1-9 | QA | Q,O,C | D3 | bridge sign number |
| p1-10 | KIS | B,R,At | D2 | exact cutting action + blue tie |
| p1-11 | KIS | B,P,At | D3 | finish order and clothing |
| p1-12 | KIS | O,C,MS,R | D4 | four drivers + preceding action + mazut price |
| p1-13 | KIS | MS,SE,T | D3 | light/net/dawn/camera sequence |
| p1-14 | Duplicate of p1-8 | T,R,At | — | exact duplicate, must not double-weight |
| p1-15 | QA | Q,O,C,N | D4 | count level-4 points excluding legend |
| p1-16 | TRAKE | T,B | D4 | first full dragons, completed rotation, contact |
| p1-17 | QA | Q,O,W,SE | D4 | pass name from road marker/event evidence |
| p1-18 | KIS | T,SE,C | D3 | long plating order + ending composition |
| p1-19 | KIS | T,B,R | D4 | rotation, pause, jump, bite, continue |
| p1-20 | KIS | MS,C,At | D3 | three people, two umbrellas, raincoat + destination |
| p1-21 | KIS | MS,C,R,T | D3 | cooked shrimp/bread then cut/grill |
| p1-22 | KIS | O,A,W | D2 | grammar lesson and keyword `remember` |
| p1-23 | KIS | O,C,R,S | D4 | teacher + exact three-tier diagram structure |
| p1-24 | KIS | T,B,C,R | D4 | ordered pan then immediate next action |
| p1-25 | KIS | V,C,At | D2 | two students + stage instruments |

Taxonomy này dùng để chọn benchmark subset/capability, không phải label đáp án hoặc moment GT.
