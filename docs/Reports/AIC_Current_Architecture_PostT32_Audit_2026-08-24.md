# AIC Current Architecture Post-T3.2 Audit — 2026-08-24

**Loại tài liệu:** READ / AUDIT / PLAN, không phải phê duyệt triển khai hoặc promotion  
**Phạm vi authority:** working tree tại `C:\Users\Admin\Code\AI Challenge`  
**Exact HEAD được audit:** `0cf6576e2241d882acd00d087f3be88281dbbe75`  
**Nhánh:** `Cuong/aic-prelim-r1`

## Executive verdict

**Verdict: CURRENT tại checkout này là kiến trúc AIC pre-T3.2 có các seam chuẩn bị OCR, không phải runtime post-T3.2.**

Tên file giữ chữ “PostT32” theo deliverable được yêu cầu, nhưng audit không gán trạng thái remote cho code local:

- `HEAD` local là `0cf6576`; merge-base với `origin/Cuong/aic-prelim-r1` cũng là `0cf6576`.
- Nhánh remote/PR #65 ở `b23483bb8e545dc01e7e92c27f6013508465c308`, đi trước local **41 commit**, PR vẫn `OPEN`.
- Các module chạy T3.2 (`backend/aic/ocr_index.py`, `backend/aic/ocr_channel.py`, request `experimental_ocr`) chỉ tồn tại trong lịch sử phía remote, **không tồn tại tại HEAD được audit**.
- Tại HEAD, OCR mới có detector/contract/provenance/candidate-union primitive chưa nối vào `AicSearchService`.
- Production KIS/Q&A hiện là ba retrieval arm → raw RRF → API `diversify_by_shot` → gợi ý center cho top-5 → review/lock. TRAKE đi một nhánh riêng; within-video là thao tác human-triggered sau khi đã chọn video.
- Safety path từ snapshot → Machine LOCK → review → freeze SHA → pack → validator/provenance gate đã được triển khai và có test mạnh.

Mức stale của tài liệu:

| Tài liệu | Mức dùng được | Kết luận audit |
|---|---|---|
| `CURRENT_SYSTEM_ARCHITECTURE.md` | Historical snapshot tương đối gần cho backbone trước T3.2 | Không phải CURRENT tuyệt đối; thiếu workspace flow mới hơn, `search-in-video` hoàn chỉnh, q16 policy và trạng thái remote T3.2; một số claim môi trường đã drift. |
| `AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md` | Research baseline / proposed target | Không phải runtime description và không tự động là target cuối. Claim “service chưa đọc OCR” đúng với HEAD local, nhưng không mô tả code remote `b23483b`. |
| `AIC_T32_OCR_Experimental_Implementation_2026-08-24.md` | Báo cáo của code ở chuỗi commit mới hơn | Nội dung tự nhất quán với remote diff/artifact, nhưng không chứng minh feature có trong HEAD local. |
| Các report Lane A/Lane B | Evidence/provenance và lịch sử quyết định | Dùng để giải thích vì sao primitive tồn tại; không được ưu tiên hơn code/artifact hiện tại. |

## Git/repository checkpoint

### Checkpoint đã xác minh

| Thuộc tính | Giá trị |
|---|---|
| Repository root | `C:/Users/Admin/Code/AI Challenge` |
| Branch | `Cuong/aic-prelim-r1` |
| HEAD | `0cf6576e2241d882acd00d087f3be88281dbbe75` |
| HEAD subject | merge `origin/Cuong/aic-prelim-r1` vào `local/lane-a-pre-t32-remediation` |
| Remote head | `b23483bb8e545dc01e7e92c27f6013508465c308` |
| Divergence local...remote | `0 ahead / 41 behind` |
| Merge-base | `0cf6576e2241d882acd00d087f3be88281dbbe75` |
| PR #65 | `OPEN`, non-draft, merge state `CLEAN`, base `develop` |
| PR checks | 5/5 `SUCCESS`: lint/type, AIC unit, frontend, evidence integrity, smoke |

### Working tree trước khi tạo deliverable

- 82 status entries: 2 modified tracked, 80 untracked.
- Modified tracked đã có sẵn: `runs/d1/manifest.jsonl`, `runs/d1/queries.jsonl`.
- Tracked diff đã có sẵn: 32 insertions, 30 deletions.
- Các report/query mới nhất và nhiều `runs/*` là untracked user evidence.
- Audit không reset, clean, stash, checkout, rebase, commit, push, merge hoặc sửa hai file tracked trên.
- Không tìm thấy `AGENTS.md` trong repository.

### Ý nghĩa kiến trúc của divergence

Chuỗi commit từ local HEAD tới remote chứa các primitive/gate, baseline lock và bốn commit T3.2 chính (`3563d08`, `30c315e`, `ffc63f4`, `2bc0440`), sau đó là record benchmark ở `b23483b`. Vì yêu cầu cấm đổi checkout, tài liệu này dùng:

1. code tại `0cf6576` làm **CURRENT runtime authority**;
2. artifact local làm **runtime/data evidence** nhưng không tự trở thành code-bound production authority;
3. `git diff`/`git show` phía remote và T3.2 report làm **reported/future comparison**, không làm CURRENT.

## Source hierarchy

Thứ tự ưu tiên khi có mâu thuẫn:

1. exact Git checkpoint và working-tree bytes đang đọc;
2. code path thật được router/service gọi;
3. artifact có schema/count/hash và test/runtime probe tái lập được;
4. test contract gắn với code hiện tại;
5. report mới, nếu commit/artifact được pin;
6. historical report;
7. proposal/research hypothesis.

Các nguồn nội bộ bắt buộc đã được đọc đầy đủ: bảy report mới nhất, sáu report historical/forensic và bốn bộ query tại `docs/Reports/R1_OLD.txt`, `R2_OLD.txt`, `R3_OLD.txt`, `R1_NEW.txt`.

## Actual execution graph

```text
BTC .txt / paste
  -> query_intake.parse_query_file / workspace import
  -> immutable btc_source_text + source_sha256
  -> editable search_text_vi/search_text_en
  -> POST /api/aic/workspace/{ws}/query/{qid}/search
  -> AicSearchRequest
       KIS / QA
         -> AicSearchService.search
         -> arm1 EN -> CLIP + object + metadata BM25
         -> arm2 EN -> SigLIP2-so400m + metadata BM25
         -> arm3 VI -> SigLIP2-so400m mean-chunk + metadata BM25
         -> mỗi arm: cosine top-3000 -> soft boost -> fill_slots_dense
         -> raw RRF(k=3, top=100)
         -> API production order: diversify_by_shot (default ON)
         -> optional center suggestion for rank <= 5 (human-only)
       TRAKE
         -> AicSearchService.trake_search (default arm2)
         -> stage-1 video selection
         -> per-event candidates trong video
         -> monotonic tuple / Hamming hedge
  -> response + snapshot_id + arm provenance
  -> workspace stores machine result
  -> Machine LOCK verifies each machine slot against server copy
  -> human review / mapped manual or within-video rescue / QA answer confirmation
  -> REVIEWED -> in_pack
  -> Freeze: reviewed_ranked.csv + SHA256 + freeze.json
  -> Pack: recheck SHA/state -> /export
  -> manifest identity + coverage + format + official validator + frame provenance
  -> upload_ready only if every gate passes
```

Nhánh **không có tại CURRENT HEAD**:

```text
experimental_ocr=true
  -> OCR index load/search
  -> OCR-only supplemental candidate union into arm2
```

Nhánh này chỉ xuất hiện trong code remote/report T3.2.

## Query flow

### Intake và nguồn bất biến

`backend/aic/query_intake.py` là parser authoritative cho file BTC:

- filename phải theo `query-<id>-<kis|qa|trake>.txt` (`NAME_RE`, dòng 47–56);
- UTF-8 lỗi thì fail-closed, không replacement decode (dòng 142–154);
- lưu `btc_source_text` nguyên văn và SHA256 trên bytes nguồn (dòng 69–88, 199–230);
- KIS/Q&A collapse thành một `search_text_vi`; TRAKE tách context và event;
- TRAKE import yêu cầu label `E1..En` liên tục, không tự renumber (dòng 157–196);
- policy `context_is_event` chỉ áp dụng khi manifest/source SHA khớp (dòng 233–261).

Workspace tách rõ:

- `btc_source_text`: đề gốc, không sửa;
- `search_text_vi`, `search_text_en`, `events`, `events_en`: đầu vào retrieval có thể chỉnh trước lock;
- đổi search text làm ranking/review cũ stale và buộc search lại;
- UI trình bày hai vùng riêng tại `frontend/src/aic/screens/ReviewScreen.tsx:264-445`.

### Language resolution

`backend/aic/query_lang.py::query_texts` chọn vector text theo EN → generic → translated VI → raw VI; lexical text ưu tiên VI. Trong service:

- typed English → cache → NMT opt-in;
- NMT mặc định tắt;
- thiếu EN làm arm1/arm2 skip có lý do, nên response DEGRADED thay vì giả lập kết quả đầy đủ;
- raw VI không được đưa vào English-only tower; `require_vietnamese_capable` fail loudly.

### Long-query behavior

- Module default chunking là `off`.
- `DEFAULT_ARMS` bật `mean` riêng cho arm3.
- `split_for_context` là lossless ở mức word/chunk, nhưng đây chưa phải query structurer: không có clue identity, source span, required/optional hoặc temporal relation.

## Retrieval flow

### Ba arm production

`backend/aic/service.py:488-550` khóa cấu hình:

| Arm | Vector source / tower | Corpus | Lexical/object | Chunking |
|---|---|---|---|---|
| arm1 | EN / OpenAI CLIP | `data/aic_corpus` | BM25 metadata + object boost | off |
| arm2 | EN / SigLIP2-so400m | `data/aic_corpus_so400m_reshot` | BM25 metadata | off |
| arm3 | raw VI / SigLIP2-so400m | cùng corpus so400m | BM25 VI metadata | mean |

Defaults runtime đã probe: `k=3`, `top=100`, `AIC_DIVERSIFY` mặc định true, center max-rank 5, official corpus fallback là so400m reshot.

### Mỗi arm

`service.run_query` (`service.py:238-278`) thực hiện:

1. encode nguyên câu hoặc chunks;
2. `retrieve_candidates` lấy cosine top-3000;
3. cộng soft metadata BM25 (`0.05`) và, với arm1, object boost (`0.03`);
4. sort lại trong pool đã lấy; boost không mở rộng pool;
5. `fill_slots_dense`/slot builder chọn theo các tier `(1,4,15,30,50)` và ưu tiên shot khác nhau.

Khoảng trống quan trọng:

- global retrieval vẫn **frame-first, full-query-first**;
- metadata/object chỉ rerank visual survivors;
- chưa có per-clue retrieval;
- chưa có video-level multi-clue coverage;
- chưa có ASR/caption signal trên AIC path;
- chưa có count/relation/negation/attribute verifier.

## OCR experimental flow

### CURRENT tại exact HEAD

Trạng thái: **PRIMITIVE_EXISTS_NOT_CONNECTED**.

Đã có:

- `backend/aic/ocr_gate.py`: versioned deterministic text-bearing detector trên normalized Vietnamese;
- `backend/aic/frame_identity.py`: resolve `(video_id,n)` qua authoritative corpus thành `(video_id,frame_idx)`;
- `backend/aic/candidate_pool.py`: union visual/supplemental và dedupe theo final identity, gate-off giữ visual list bytes/order;
- `backend/aic/ocr_provenance.py`: canonical run/evidence contract;
- `backend/aic/snapshot.py`: có thể bind OCR provenance nếu caller cung cấp;
- Pydantic response/result có field OCR reserved, workspace lock fingerprint được OCR evidence.

Chưa có:

- `backend/aic/ocr_index.py`;
- `backend/aic/ocr_channel.py`;
- `experimental_ocr` trong `AicSearchRequest`;
- `enable_ocr` trong `AicSearchService.search`;
- OCR artifact load, BM25 search hoặc candidate merge tại call path;
- UI/workspace control để bật thí nghiệm.

Vì vậy các claim “T3.2 hiện explicit opt-in” và “OCR supplemental tác động arm2” được đánh dấu **CORRECTED cho HEAD local**: đó là behavior của code remote/report, không phải CURRENT.

### Reported T3.2 ở remote `b23483b`

Read-only diff xác nhận remote thêm:

- `ocr_index.py`: validated accent-folded BM25, source identity `(video_id,n)`, final-frame max aggregation và bound per video/shot;
- `ocr_channel.py`: Option-B union vào arm2, visual-score cho OCR-only candidate, OCR contribution sau đó;
- `experimental_ocr: bool = False` trong request;
- service chỉ activate khi flag + text-bearing gate, failure thành explicit supplemental degraded;
- response/snapshot/evidence provenance;
- benchmark runner raw và production-order.

Đây là migration input tốt, nhưng không được coi là merged/current trước human decision về checkpoint.

### Artifact OCR đã xác minh trực tiếp

| Thuộc tính | Giá trị |
|---|---|
| Path | `runs/ocr/ocr_keyframes.jsonl` |
| Rows | 177.321 |
| Non-empty | 164.625 |
| Videos | 873 |
| SHA256 | `afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24` |
| Metadata | `runs/ocr/ocr_meta.json`, `complete=true`, `total_errors=0` |
| Producer commit ghi trong meta | `156e938d88224f61ee27c99f99bffe546cb728bd` |

Artifact đủ bytes/schema để thử nghiệm. Nó không tự chứng minh retrieval quality, independent GT hoặc production promotion.

## Fusion / raw-core / production-order

### RAW CORE

`AicSearchService.search` (`service.py:1053-1151`) chạy các arm thành công rồi gọi `rrf_detailed`:

```text
raw_score(identity) = sum_arm 1 / (k + rank0)
tie-break = best first-seen rank
identity = (video_id, frame_id string)
```

Raw core không biết shot diversity ở bước fusion. `scripts/aic_arm_raw.py` tại HEAD ghi `ranked.csv` từ `outcome.fused`, nên đó là raw RRF core.

### PRODUCTION ORDER

`backend/api/aic_routes.py:388-453` lấy raw fused list và, mặc định, gọi:

```text
diversify_by_shot(fused, service.shot_map(official_corpus_dir()))
```

Sau đó mới decorate result, kèm center suggestion cho rank ≤ 5. `diversify_by_shot` là permutation của input: giữ đủ slot, re-fill theo tier, đưa repeated-shot xuống dưới. Vì vậy raw `ranked.csv` có thể khác exact API/workspace order.

Hệ quả kiểm định:

- mọi phase làm đổi ranking phải replay cả raw core lẫn route `aic_search`/workspace;
- không dùng raw RRF-only benchmark để claim production win;
- gate-off phải so exact bytes/order/snapshot tại cả hai điểm.

## Identity model

Không được tạo hệ identity mới cho Search V2.

| Layer | Identity hiện tại | Ghi chú |
|---|---|---|
| BTC keyframe source | `(video_id, n)` | `n` là ordinal/filename keyframe. |
| Corpus row | `row` + `(video_id,n)` | `row` index thẳng vào feature matrix; `(video_id,n)` phải unique. |
| Candidate/submission | `(video_id, frame_idx)` | Authority là `CorpusRow.frame_idx`; không suy từ FPS/PTS. |
| Shot | `(video_id, shot_id)` | Dùng diversity/centering; không phải output identity. |
| Video | `video_id` | Grouping key cho future aggregation. |
| TRAKE answer | `(video_id, tuple(frame_ids))` | Tuple width phải bằng `n_events`. |
| Image review | `(video_id,n)` | `image_identity` của within-video; output vẫn `frame_idx`. |
| Search snapshot | digest `(query_id,query_type)` + digest context | Context gồm text, arms, k, top, chunking; OCR chỉ vào khi caller truyền provenance. |

Corpus loader fail-closed về shape/count/contiguous row/schema/SHA và duplicate `(video_id,n)`. Corpus so400m runtime:

- 177.321 rows, 873 videos, 80.776 shots, dim 1152;
- `rows_sha256=0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532`;
- `features_sha256=34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f`.

Có 614 duplicate final-frame groups/cặp theo evidence code/report; `load_shot_map` ghi rõ 614 repeated `(video_id,frame_idx)` và 125 nằm ở khác shot. Dedupe phải xảy ra theo final identity tại boundary thích hợp, không sửa source ordinal.

## Workspace / Machine LOCK / review

State machine chính:

```text
NOT_SEARCHED
 -> MACHINE_RESULT | MACHINE_RESULT_DEGRADED | SEARCH_FAILED
 -> Machine LOCK
 -> human review / QA confirmation / collision resolution
 -> REVIEWED
 -> IN_PACK
 -> FREEZE
 -> PACK + VALIDATE
```

Invariants đã trace:

- workspace search luôn dùng profile do server công bố; advanced departure ghi `non_standard` (`aic_workspace_routes.py:798-957`);
- response/ranking được lưu server-side trước lock;
- lock nhận slot từ client nhưng so từng machine fingerprint với stored result; mismatch hoặc OCR tamper bị từ chối (`1014-1090`);
- degraded run không được lock official; debug lock làm state NON-STANDARD sticky;
- sau lock không search hoặc đổi text; muốn làm lại phải discard lock;
- human choice giữ machine record immutable và ghi source/reason/provenance;
- review confirmation bị invalidate khi answer/evidence/slot thay đổi;
- non-standard/degraded/collision/unmapped/QA-unconfirmed đều chặn pack official.

Frontend `ReviewScreen` biểu diễn đúng phân tách before/after lock, trạng thái degraded, advanced NON-STANDARD, review và pack blockers. UI không có query planner/evidence graph/router của Search V2.

## Within-video

`AicSearchService.search_within_video` (`service.py:1286-1386`) là primitive reusable mạnh:

- input là selected `video_id` + một query string + một arm;
- candidate universe là **toàn bộ official mapped corpus rows của video**, không phụ thuộc global top-100;
- score semantic trực tiếp trên toàn timeline mapped;
- không global RRF, metadata boost, density, decoded-only frame, per-video cap hoặc VLM;
- deterministic sort: score giảm dần, rồi `n`, `frame_idx`.

Route workspace (`aic_workspace_routes.py:714-795`) bind query text từ server workspace, không tin arbitrary client text. Human chọn candidate qua review source `within_video_search`, rồi chịu cùng provenance/review gates.

Giới hạn CURRENT:

- trigger thủ công sau khi human chọn video;
- KIS/Q&A only, không nhận event sequence TRAKE;
- một arm, một text;
- chưa có top-N automatic trigger, latency budget, evidence-clue binding hoặc snapshot của refinement.

## TRAKE / temporal

### Phần đang chạy

Service TRAKE (`service.py:1153-1284`) chọn một arm, mặc định `arm2`, validate event count, resolve language rồi gọi `scripts/aic_trake.run_trake_query`:

1. stage 1 chọn video;
2. lấy candidate per event trong video/window;
3. `backend/aic/trake.py` tạo Cartesian hedge có bound ≤100;
4. enforce temporal monotonicity bằng `_time_key=(frame_id,n)`;
5. xếp Hamming mặc định hoặc `expected_gain` opt-in;
6. fill thêm tuple theo cách append-only khi monotonic filter làm hụt slot.

### Reusable cho Search V2

| Primitive | Reuse | Giới hạn |
|---|---|---|
| event candidate lists | Có | Cần adapter từ structured clue/evidence. |
| `_time_key` và monotonic order | Có | Chỉ biểu diễn strict `BEFORE`, không phải semantic public contract. |
| `build_trake_answers`/depth plan | Có cho TRAKE solver | Không dùng làm generic KIS solver. |
| stage-1 video retrieval | Có thể benchmark | Hiện logic/query context còn đặc thù TRAKE. |
| Hamming/expected-gain tuple ordering | Có cho TRAKE | Không giải `FIRST`, `LAST`, start/end, approx gap, same-shot, negation. |

Kết luận: reuse execution primitives và scoring shape, **không nâng “DP/monotonic tuple” thành toàn bộ temporal architecture**. Search V2 cần typed temporal layer ở trên.

## Submission

Đường submission có nhiều defense-in-depth:

1. `snapshot_id` phải bind đúng `(query_id, query_type)`;
2. query type phải khớp manifest; TRAKE width phải khớp `n_events`;
3. KIS/Q&A cấm duplicate `(video_id,frame_id)`;
4. frame phải mapped hoặc decoded có attestation; synthetic fail;
5. manifest path/count/SHA policy quyết định official authority;
6. coverage đầy đủ;
7. internal ranked validator và official ZIP validator cùng pass;
8. freeze ghi bytes + SHA server-side;
9. pack kiểm tra SHA frozen và workspace state lần nữa;
10. incomplete/unreviewed rehearsal không bao giờ `upload_ready=true`.

Rủi ro cấu hình đã xác minh: process hiện không có `AIC_*` override; runtime default trỏ `data/eval/query_manifest_btc.jsonl` với `expected_queries=100` và không pin manifest SHA, trong khi `data/eval/manifest_r1.jsonl` có 25 rows. Đây không phải bug được sửa trong audit, nhưng là **blocking deployment configuration decision** trước vòng 2026.

## Production / Experimental / Eval-only / Legacy matrix

| Thành phần | Phân loại tại HEAD | Evidence / ghi chú |
|---|---|---|
| 3-arm KIS/Q&A + RRF | PRODUCTION | `DEFAULT_ARMS`, service/search route. |
| arm3 mean chunking | PRODUCTION | arm spec default. |
| API shot diversity | PRODUCTION, env off-switch | `AIC_DIVERSIFY` default true. |
| top-5 center suggestion | PRODUCTION human-advisory | Không tự đổi output. |
| workspace/lock/review/freeze/pack | PRODUCTION safety path | Test/API/frontend hiện hữu. |
| mapped-only frame policy | PRODUCTION default | Density plan `(1,1,1,1,1)`. |
| manual mapped rescue / within-video human rescue | PRODUCTION human-in-loop | Official identity and review gates. |
| TRAKE service default arm2, monotonic/Hamming | PRODUCTION path, quality evidence hạn chế | Runtime có; independent real GT còn thiếu. |
| advanced chunking, video cap, TRAKE prior/RRF/expected_gain | EXPERIMENTAL / NON-STANDARD | Không được vào official pack. |
| `ocr_gate`, `frame_identity`, `candidate_pool`, `ocr_provenance` | PRIMITIVE_EXISTS_NOT_CONNECTED | Pre-T3.2 seams. |
| OCR index/channel/`experimental_ocr` | ABSENT tại HEAD; EXPERIMENTAL ở remote | Không gọi được ở local runtime. |
| OCR artifact | EVAL/EXPERIMENT DATA | Complete/hash verified, quality promotion chưa đủ. |
| `scripts/aic_arm_raw.py` | EVAL-ONLY | Tại HEAD chỉ raw core, chưa exact production replay. |
| synthetic QA/TRAKE GT | EVAL-ONLY / QUARANTINED | Không dùng làm quality authority. |
| generic W1–W4 FastAPI/FAISS/SQLite OCR-ASR stack | LEGACY đối với AIC path | Không có call path vào service AIC. |
| Query Structurer/router/evidence bundle/video aggregation/general temporal/verifiers | ABSENT | Thuộc target, không phải CURRENT. |

## Reusable primitive inventory

| Primitive | Exact code | Reuse target | Quyết định |
|---|---|---|---|
| immutable intake + source SHA | `query_intake.ParsedQuery`, `parse_query_file` | Raw Query contract | REUSE/EXTEND metadata, không thay parser. |
| language selection | `query_lang.query_texts`, `event_texts`; `service.translate` | Per-clue language | REUSE. |
| lossless token chunking | `query_chunk.split_for_context`; `encode_chunked_query` | Raw safety path | REUSE, không gọi là structurer. |
| arm configuration | `ArmSpec`, `DEFAULT_ARMS` | Per-clue retrieval adapter | REUSE, không copy ba arm. |
| wide visual retrieval | `run_query`, `retrieve_candidates` | raw/per-clue channel | REUSE/EXTRACT interface nếu cần. |
| rank fusion | `rrf_detailed` | raw baseline, clue/video ablation | REUSE. |
| shot tier diversity | `fill_slots`, `diversify_by_shot` | exact production order | REUSE nguyên semantics. |
| authoritative corpus | `load_corpus`, `CorpusRow` | all candidate/evidence identity | REUSE. |
| identity resolver | `AuthoritativeFrameResolver` | OCR/ASR/external channel | REUSE. |
| candidate union | `union_ranked_candidate_rows` | multi-channel pool | REUSE/GENERALIZE có provenance. |
| OCR contract/provenance | `ocr_gate`, `ocr_provenance` | OCR capability | REUSE; loader/channel từ remote cần human base decision. |
| snapshot | `snapshot.snapshot_id` | plan/evidence config binding | EXTEND versioned context. |
| full mapped within-video scoring | `search_within_video` | automatic refinement | REUSE backend trực tiếp, không self-call HTTP. |
| TRAKE monotonic tuple engine | `trake.py` | TRAKE solver / BEFORE engine | REUSE BOUNDED. |
| workspace machine lock | `_machine_key`, `lock_query` | evidence freeze | EXTEND fingerprint, giữ machine immutability. |
| freeze/pack gates | `freeze_workspace`, `pack_workspace`, `/export` | promotion safety | REUSE, không bypass. |

## Stale or incorrect historical architecture claims

| Claim | Trạng thái | Correction |
|---|---|---|
| “CURRENT là post-T3.2, có `experimental_ocr=true`” | SAI tại local HEAD | Feature ở remote 41 commit ahead; local chỉ có seams. |
| “Production service đọc OCR artifact” | SAI tại local HEAD | Không có loader/channel/import/call path. |
| “T3.2 OCR là production” | SAI ở cả report remote | Remote flag mặc định false và report nói chưa promote. |
| “Raw fused ranking là production ranking” | SAI | API mặc định reorders bằng `diversify_by_shot`. |
| “Within-video bị giới hạn global survivor” | SAI | Search toàn mapped timeline của selected video. |
| “AIC không có operator API/UI” | STALE | `backend/aic_app.py`, routes/workspace/frontend đã có. |
| “TRAKE không có runtime path” | STALE | Service/API/workspace đã có, nhưng quality authority còn yếu. |
| “Hệ thống current đã có video-level aggregation” | SAI | Chỉ có video cap experiment, TRAKE stage1 và manual within-video; không có shared multi-clue aggregator. |
| “Shot hierarchy là ground-truth scene hierarchy” | SAI | Shot được suy từ cosine/time threshold, calibrated nhưng không phải semantic scene GT. |
| “Default official manifest là vòng 2026 25 câu” | SAI trong môi trường audit | Default process là manifest 100-query historical; cần deployment override/pin. |
| “Artifact complete chứng minh OCR win” | SAI | Chỉ chứng minh coverage/integrity; independent GT còn thiếu. |

## Runtime/test evidence used

### Probe artifact/config

- `data/aic_corpus_so400m_reshot/meta.json`: schema v2, 177.321 rows, 1.152 dim, 873 videos, 80.776 shots, hashes khớp metadata đã đọc.
- `runs/ocr/ocr_keyframes.jsonl`: đếm trực tiếp 177.321 rows, 164.625 non-empty, 873 videos; SHA khớp `runs/ocr/ocr_meta.json`.
- Runtime defaults import trực tiếp: ba arm như bảng trên, diversity true, center max-rank 5, official corpus so400m reshot, manifest 100-query, SHA pin unset.
- Query parser độc lập trong audit: 113 raw entries, 111 normalized-unique, hai duplicate groups; R1_OLD thiếu số 3 và 21.

### Test command

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp <external-temp> `
  tests/test_aic_candidate_pool.py tests/test_aic_frame_identity.py `
  tests/test_aic_ocr_gate.py tests/test_aic_ocr_provenance.py `
  tests/test_aic_fuse_diversify.py tests/test_aic_search_defaults.py `
  tests/test_aic_trake.py tests/test_aic_trake_pipeline.py `
  tests/test_aic_trake_ranking.py tests/test_aic_service_api.py `
  tests/test_aic_workspace.py
```

Kết quả: **293 passed in 108.44s**, exit 0.

Giới hạn diễn giải:

- pass chứng minh contract hiện tại tự nhất quán;
- không chứng minh score production trên 111 query;
- không chạy model-heavy live search hoặc exact 25-query production replay trong audit;
- không có test T3.2 index/channel tại HEAD vì file không tồn tại;
- CI xanh thuộc remote `b23483b`, không thay thế local runtime proof.

## Unresolved questions

1. **Base implementation nào được human chọn?** Giữ `0cf6576`, fast-forward tới `b23483b`, hay bắt đầu sau khi PR #65 merge vào `develop`.
2. **Deployment manifest authority:** cần pin path/count/SHA nào cho vòng 2026; default 100-query hiện không phù hợp bộ R1_NEW 25 file.
3. **T3.2 promotion:** 7 text-bearing query chưa có independent GT đầy đủ; q3/q12/q17/q23 và chính sách q12 vẫn unresolved theo report.
4. **TRAKE GT:** chưa có independent real GT đủ để promote temporal parameter mới.
5. **Official 2026 submission/matcher semantics:** format/matcher authority bên ngoài chưa được xác minh trong phiên này.
6. **Latency budget:** chưa có budget P50/P95, top-N video, max frame/video và memory ceiling được owner duyệt cho Search V2.
7. **Shot quality ngoài corpus hiện tại:** 80.776-shot calibration có bằng chứng granularity, chưa phải scene-semantic quality.
8. **ASR artifact:** CHƯA XÁC MINH có artifact AIC production-shape/provenance tương đương OCR.
9. **Raw-frame refinement authority:** mapped-only là default; policy cho decoded frame có attestation cần được khóa trước automation.
10. **Independent labels cho 111-query taxonomy:** bảng query chỉ là phân loại phân tích; không phải ground truth đáp án/moment.

Không câu hỏi nào ở trên được lấp bằng suy đoán trong target hoặc plan.
