# V-MARS — Vietnamese Multimedia AI Retrieval System

Hệ thống truy xuất video đa phương thức cho **AI Challenge HCM City 2026**, hạng mục
Video Retrieval. Đầu vào là mô tả bằng tiếng Việt (hoặc tiếng Anh), đầu ra là danh
sách keyframe xếp hạng trong kho video của BTC, do **người vận hành duyệt lại** trước
khi đóng gói nộp bài.

---

## 1. Cuộc thi và phạm vi bài toán

Vòng sơ tuyển 2026 có **3 dạng bài, không có AVS**:

| Dạng | Yêu cầu | Đường xử lý trong repo |
|---|---|---|
| **KIS** (Known Item Search) | Tìm 1 khung hình cụ thể từ mô tả văn bản | fusion 3 arm → 100 slot |
| **Q&A** | Tìm sự kiện **và** trả lời câu hỏi trong đó | cùng đường KIS + ô answer do người điền |
| **TRAKE** | Xác định chuỗi khoảnh khắc đúng thứ tự thời gian | pipeline 2 giai đoạn riêng (DP), **không fusion** |

Luật, công thức chấm điểm, định dạng nộp, lịch 3 đợt — chủ sở hữu duy nhất:
[`docs/Competition/aic2026_official_rules_digest.md`](docs/Competition/aic2026_official_rules_digest.md).

Ba luật vận hành đứng trên mọi tối ưu (chi tiết ở runbook §0): **lượt nộp CUỐI được
tính chứ không phải lượt tốt nhất**; **nộp sai định dạng vẫn tiêu 1 trong 3 lượt**;
**cổng nào fail thì dừng ở đó**.

---

## 2. Hai stack trong một repo — đọc trước khi đụng code

Repo chứa **hai hệ thống tách rời, không có call path cho nhau**:

| | Đường **AIC** (thi đấu) | Đường **generic W1–W4** (`LEGACY`) |
|---|---|---|
| Backend | `backend/aic/` + `backend/aic_app.py` | `backend/search/` + `backend/app.py` |
| API | `/api/aic/*` — cổng **8010** | `/api/*` — cổng **8000** |
| UI | `/aic` (hoặc `#aic`) — operator console | `/` — demo search |
| Vector search | NumPy exhaustive, **không FAISS** | FAISS `IndexFlatIP` |
| Encoder | CLIP ViT-B/32 QuickGELU (512d) + SigLIP2-so400m (1152d) | OpenCLIP ViT-L/14 |
| Lưu trữ | corpus `.npy` + JSONL + workspace JSON | SQLite (WAL + FTS5) |
| Trạng thái | đường **đang thi** | còn chạy được, **không góp điểm** |

Hai app cố ý tách process: lifespan của `backend/app.py` gọi `init_database()` +
`init_search_engine()` (SQLite, FAISS, ViT-L/14) — thứ mà đường AIC không dùng một
dòng nào. Nạp chúng trên máy thi chỉ tốn RAM và thời gian khởi động.

Điểm giao duy nhất còn lại: `backend/utils/translation` (chỉ khi bật cờ dịch thủ công)
và `scripts/validate_submission.py` (phục vụ cả hai định dạng nộp).

```mermaid
flowchart TB
  subgraph OFF["OFFLINE — không chạy lúc thi"]
    BTC["BTC cấp: videos · keyframes · map-keyframes<br/>media-info · objects · CLIP features"]
    BTC --> EMB["embed_aic_keyframes.py (GPU)"]
    BTC --> BUILD["build_aic_corpus.py · build_aic_objects.py"]
    EMB --> BUILD
    BUILD --> COR["corpus CLIP 512d · corpus so400m 1152d<br/>objects.jsonl · ocr_keyframes.jsonl"]
    NMT["aic_translate_queries.py (VinAI vi2en)"] --> CACHE["query_en cache / precompute"]
  end

  subgraph RT["QUERY-TIME — backend/aic/service.py"]
    Q["Query VI (+EN nếu operator gõ)"] --> SRC{"nguồn EN:<br/>typed → cache → NMT (opt-in)"}
    CACHE --> SRC
    SRC --> ARMS
    COR --> ARMS
    ARMS["arm1 CLIP+objects · arm2 so400m EN · arm3 so400m VI (chunk mean)"]
    ARMS --> RRF["late RRF k=3 trên (video_id, frame_id)"]
    RRF --> SLOT["slot fill 5 tier (1,4,15,30,50) → ≤100 hàng"]
    V2["Search V2 — OPT_IN, mặc định OFF"] -.-> SLOT
  end

  subgraph OP["OPERATOR — /aic ⇄ /api/aic/*"]
    SLOT --> WS["Round Workspace<br/>runs/workspaces/&lt;id&gt;/workspace.json + ledger.jsonl"]
    WS --> KIS["KIS: rerank, chọn frame"]
    WS --> QA["Q&amp;A: rerank + gõ answer"]
    WS --> TRK["TRAKE: tuple sự kiện"]
    WS --> FILM["filmstrip: decode frame thật từ video"]
    FILM --> LED["DECODE_LEDGER (server tự chứng thực)"]
  end

  subgraph SUB["SUBMISSION"]
    KIS --> FRZ["Freeze: snapshot + digest"]
    QA --> FRZ
    TRK --> FRZ
    LED --> FRZ
    FRZ --> PACK["Pack → submission/query-N-type.csv → ZIP"]
    PACK --> VAL["validator + coverage + manifest identity + provenance"]
    VAL --> RDY{"upload_ready?"}
    RDY -->|có| OK["submission.zip"]
    RDY -->|không| NO["submission_NOT_READY_DO_NOT_UPLOAD.zip"]
  end

  subgraph LEG["LEGACY — generic V-MARS W1–W4 (không call path sang AIC)"]
    UI2["React App.tsx tại /"] --> API2["backend/app.py · /api/search"]
    API2 --> DB2["FAISS + SQLite FTS5 (OCR/ASR/object)"]
  end
```

---

## 3. Kiến trúc đường AIC

### 3.1 Chuẩn bị offline

Corpus **luôn dựng trên lưới keyframe BTC ship**, repo không có CLI trích keyframe
riêng cho AIC. Video gốc chỉ được mở ở query-time cho filmstrip/frame-exact và ở
tooling GT/parity. Hệ quả: độ phân giải thời gian của retrieval bị chặn bởi lưới
keyframe BTC — đó là lý do lớp frame-exact ở [§3.6](#36-frame-model-và-provenance)
tồn tại.

```text
keyframes BTC + map-keyframes CSV ─► build_aic_corpus.py
                                        ▲
        BTC CLIP features  HOẶC  embed_aic_keyframes.py (SigLIP2 so400m, GPU)
                                        │
                                        ▼
                   features.npy + rows.jsonl + meta.json (SHA-256)

media-info JSON ─► MediaInfoStore (BM25 title/description/watch_url)
objects JSON   ─► build_aic_objects.py ─► objects.jsonl + objects.meta.json
keyframes      ─► pipelines/run_ocr.py ─► runs/ocr/ocr_keyframes.jsonl + ocr_meta.json
```

`backend/aic/corpus.py` giữ schema v2 và **fail-closed mặc định**: verify SHA-256 của
`features.npy` / `rows.jsonl`, verify shape/row-count/video-count; `concat_corpora`
từ chối trộn hai embedding space hoặc trùng `video_id`.

`backend/aic/keyframe_map.py` là cầu `n ↔ frame_idx`, với một luật cứng: **không bao
giờ tính lại `frame_idx` từ `pts_time × fps`** — batch 1 trộn 25.0 / 26.44 / 29.97 /
30.0 fps và 16,8% số dòng có `frame_idx ≠ pts_time × fps`.

Quy mô theo `config/aic_deployment.json` của máy thi hiện tại: **873 video /
177 321 dòng keyframe**, hai không gian embedding (512d và 1152d), objects 168 470
dòng, OCR 177 321 dòng.

### 3.2 Nguồn tiếng Anh ở runtime

`AicSearchService.translate` đi theo thứ tự rẻ trước:

```text
1. typed EN  → operator gõ tay; trở thành ground truth và được seed vào cache
2. cache     → memo VI→EN, seed từ cột precompute; miễn phí
3. live NMT  → CHỈ khi request đặt allow_nmt=true (~11,5 s/query trên CPU)
```

Thiếu (1) và (2) mà `allow_nmt=false` thì service **ném `TranslationUnavailable`** và
arm cần EN bị `skipped` kèm lý do — nó **không** im lặng dùng tiếng Việt thay thế.
UI còn một luật riêng: nếu ô EN là máy dịch mà VI đã bị sửa, EN bị bỏ đi thay vì gửi
kèm (`frontend/src/aic/exportGate.ts::englishToSend`), để không cache một cặp VI/EN
lệch nhau như thể do người khẳng định.

### 3.3 Ba arm và fusion (đường KIS/Q&A mặc định)

`DEFAULT_ARMS` — `backend/aic/service.py:584`:

| Arm | Corpus | Encoder | Vector text | Lexical | Objects | Chunking |
|---|---|---|---|---|---|---|
| `arm1` | `data/aic_corpus` (512d) | OpenAI CLIP ViT-B/32 QuickGELU | `en` | `vector` | **có** | `off` |
| `arm2` | `data/aic_corpus_so400m_reshot` (1152d) | SigLIP2-so400m-patch14-384 | `en` | `vector` | không | `off` |
| `arm3` | `data/aic_corpus_so400m_reshot` (1152d) | SigLIP2-so400m-patch14-384 | `vi` thô | `vi` | không | **`mean`** |

Ba arm, **hai** embedding space — arm2 và arm3 dùng chung image space, khác nhau ở
ngôn ngữ query. `ArmSpec` là `frozen=True`: service cache corpus/encoder theo chính
các trường này, spec mutable sẽ khiến tower đã cache trôi khỏi corpus nó được kiểm.

Một arm chạy gì:

```text
vector_text ─► encode_chunked_query ─► retrieve_candidates
                                          │  cosine brute-force toàn corpus (NumPy + argpartition)
                                          │  + BM25 metadata  × 0.05   (METADATA_BOOST_WEIGHT)
                                          │  + object token   × 0.03   (OBJECT_BOOST_WEIGHT, chỉ arm1)
                                          ▼
                                 CANDIDATE_POOL_SIZE = 3000
                                          ▼
                     fill_slots_dense(density_plan = (1,1,1,1,1))
                                          ▼
              100 slot · tier (1,4,15,30,50) · ưu tiên khác shot/video
```

Hai boost là **soft boost, không bao giờ là filter**: dưới mô hình R@k, recall đắt hơn
precision nên chỉ được nới, không được cắt. Tier size `(1,4,15,30,50)` được **suy ra**
từ `scoring.RANK_THRESHOLDS = (1,5,20,50,100)` nên hai module không thể trôi khỏi nhau.

Fusion (`backend/aic/fusion.py`):

```text
score(item) = Σ_arm 1 / (k + rank0)      k = DEFAULT_RRF_K = 3, top = 100
tie-break   = rank tốt nhất item đạt được ở bất kỳ arm nào
identity    = so khớp chuỗi chính xác (video_id, frame_id)
```

`density_plan = (1,1,1,1,1)` là **mapped-only**: chỉ nộp `frame_id` là keyframe BTC
thật. `backend/aic/densify.py` có nội suy giữa hai keyframe nhưng đó là `EXPERIMENTAL`.

### 3.4 Q&A và TRAKE

**Q&A** — `IMPLEMENTED`, human-in-the-loop. **Không có bước sinh câu trả lời tự động
ở bất kỳ đâu** (không VLM, không LLM): `build_answers` cố ý tạo `QAAnswer(video_id,
frame_id, "")` và con người điền. `snapshot_id` buộc danh sách đã review vào đúng
`(query_id, query_type)` nên không thể export ranking của q104 dưới tên q105;
`aic_fuse.py` **xoá `answer_text`** để không ai fuse sau khi đã điền answer. Matcher
mặc định là normalized-exact; parity với grader chính thức của BTC vẫn là **UNKNOWN**.

**TRAKE** — pipeline riêng, `DEFAULT_TRAKE_ARM = "arm2"`, không đi qua fusion:

```text
events (N mô tả, đúng thứ tự)
   ├─ encode N event ─► scores_all = corpus.features @ event_vecs.T
   ├─ STAGE 1a  prefilter: xếp video theo Σ_j max_i score(i,j) ─► giữ 50 video
   ├─ STAGE 1b  DP: đường index TĂNG NGHIÊM NGẶT qua keyframe
   ├─ chọn video: hedge 2 (winner + hedge)
   └─ STAGE 2   ứng viên trong cửa sổ (path[j-1], path[j+1]) ─► tuple ─► xếp theo Hamming ─► ≤100 tuple
```

Metadata prior BM25 và RRF ở stage 1 **tồn tại nhưng không phải production default**
(cả hai tự khai `UNVALIDATED` trong help vì mới đo trên n = 2 query).

### 3.5 Search V2 — `OPT_IN`, mặc định **OFF**

`backend/aic/search_v2/` là đường xử lý thế hệ hai, bật bằng
`experimental_search_v2: true` trên request. Khi ON:

- **semantic structurer** tất định tách query thành các *clue*;
- **per-clue English authority** (`english_authority.py`) — thiếu authority thì
  **fail-closed**, không lấy full EN thay clue và không normalize frozen bytes;
- **execution budget / capability intents** — 12 intent, luật bảo thủ; chỉ intent OCR
  thực sự cấp call plan, đây **chưa** phải confidence router đã calibrate;
- **aggregation** top-50 → **temporal** (beam 2, max 2/step, nonreuse, pruning) →
  **localization** (5 video × ≤3 clue × retain 1) → contest cut;
- fusion X3: production dùng `search-v2-x3-best-source-prefix-k10-v1` (A2); gọi trực
  tiếp `select_final_slots` vẫn default A0.

Legacy baseline vẫn chạy đúng một lần và vẫn là ranking của response — V2 gắn vào như
sidecar bổ sung, không thay thế.

### 3.6 Frame model và provenance

`backend/aic/provenance.py::classify_frame` — một luật, hai call site (CLI validator và
API export):

| Loại | Định nghĩa | Chấp nhận? |
|---|---|---|
| `mapped` | một trong các keyframe index BTC ship | luôn luôn |
| `decoded` | frame **server tự decode** từ video và đã đưa operator xem | chỉ khi có bằng chứng server |
| `synthetic` | số nội suy giữa hai keyframe (`densify`) — chưa ai nhìn thấy | **không** (mặc định) |

Bản thân con số không phân biệt được `decoded` với `synthetic`, nên provenance là thứ
**server tự chứng thực**:

```text
backend/aic/frames.filmstrip / frame_jpeg
        │  ngay tại dòng biến bytes video thành pixel
        ▼
  DECODE_LEDGER.attest(video_id, frame_idx)   ← không request nào ghi được vào đây
        ▼
/api/aic/export:  attested = claimed ∩ ledger        (per-frame, không per-answer)
        ▼
  sidecar <ranked>.decoded_frames.json — schema v2, KÝ HMAC-SHA256
```

Sidecar v1 (không ký) **bị từ chối khi đọc**, không được nâng cấp. `load_signed_log`
mọi đường từ chối đều là từ chối, không bao giờ trả set rỗng — nếu không, "xoá chữ ký"
sẽ đọc thành "không có gì được decode" và lọt cổng.

Mặc định frame policy là `SAFE_MAPPED_ONLY`; chọn frame trung gian video-backed cho
KIS/Q&A là `OPT_IN` với attestation fail-closed; TRAKE mapped-only.

### 3.7 Round Workspace — authority của trạng thái review

Mọi thứ operator làm giữa "BTC phát query" và "ZIP này là bài nộp" đều là **state**, và
state đó phải sống sót qua restart. Trước đây nó nằm trong dict module-level (mất khi
restart backend) và `localStorage` (mất khi xoá site data). Nay:

```text
runs/workspaces/<workspace_id>/workspace.json   # state, ghi atomic (temp + os.replace)
runs/workspaces/<workspace_id>/ledger.jsonl     # log quyết định, append-only
runs/workspaces/<workspace_id>/freeze/          # freeze + pack artifacts
```

Module từ chối ba thứ: **auto-migrate `schema_version` lạ**; **cho `machine` đổi sau
khi lock** (`save_review` so từng slot với bản đã đóng băng lúc lock và từ chối cả lượt
ghi nếu lệch); và **tự quyết định bài nộp** — coverage/provenance/validator/`upload_ready`
vẫn thuộc `POST /api/aic/export`.

Vòng đời một query trên UI: `Round` (nhập/import) → `Review` (search → LOCK → duyệt
frame) → `Va chạm` (hai rank trỏ cùng một frame) → `Tổng quan` → `Sổ` (ledger) →
`Nộp bài` (freeze → pack → validate).

### 3.8 Submission

Hai định dạng, giữ tách nhau có chủ đích:

- **`aic_ranked_csv`** — định dạng làm việc nội bộ. Một hàng/slot, có header và cột
  `rank` tường minh, tất cả query trong một file. `aic_search`/`aic_trake` sinh ra nó;
  `aic_fuse`/`aic_eval` tiêu thụ nó.
- **`aic_official`** — định dạng upload. Một CSV **không header** cho mỗi query, trong
  thư mục tên `submission`, rồi zip: `submission/query-<N>-<kis|qa|trake>.csv`.

Chấm điểm và fusion trên `aic_ranked_csv`; convert sang `aic_official` **chỉ ở bước
cuối**. Chính sách chọn hàng (`submission_selection.py`): `TOP_N` (mặc định 100,
có fallback) / `SELECTED_ONLY` / `HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL`, 1..100 hàng.

Cổng trước upload: validator chính thức + validator ranked + coverage + **manifest
identity** (đường dẫn + số câu, tuỳ chọn ghim SHA-256) + provenance. Fail thì gói ra là
`submission_NOT_READY_DO_NOT_UPLOAD.zip` kèm `DO_NOT_UPLOAD.txt`.

### 3.9 Deployment, preflight, offline

`config/aic_deployment.json` là **deployment manifest**: `deployment_id`, mọi đường dẫn
(video / keyframe / map / corpus từng arm / objects / OCR / workspace / cache), số đếm
kỳ vọng, `offline_mode`, identity SHA-256 của corpus & index, và **revision ghim** của
hai model (CLIP `a6f597a3…`, SigLIP2 `e8e48729…`).

- `bootstrap_deployment()` + `install_offline_network_guard()` chạy **trước** mọi import
  model trong `backend/aic_app.py`: cờ HF offline / `local_files_only` + guard socket
  Python (loopback vẫn cho phép).
- `contest_preflight()` kiểm metadata/presence/count/cache-revision lúc khởi động và
  qua `GET /api/aic/preflight`. **`READY` không rehash toàn bộ byte model/corpus** và
  không chứng nhận accuracy hay SLA.
- `official_corpus_health()` chạy ở lifespan; warmup nạp sẵn tower + OCR index
  (`AIC_WARMUP=0` để bỏ qua).

---

## 4. Bảng trạng thái năng lực

Nguồn: `docs/AIC_Current_Architecture_Authority_2026-09-06/01_AIC_CURRENT_ARCHITECTURE_AND_RESEARCH_AUTHORITY.md`
§1 (tài liệu nội bộ, chưa commit lên `develop`).
`ACTIVE` = có caller trên đường nêu rõ, **không** đảm bảo đã chạy trong mọi workspace.

| Năng lực | Trạng thái |
|---|---|
| 3 arm thị giác + late RRF k=3 | `ACTIVE` (mặc định) |
| Retrieval NumPy exhaustive (không FAISS trên đường AIC) | `ACTIVE` |
| Object index → soft boost arm1 | `ACTIVE` (chỉ nhãn unique, bỏ instance/bbox) |
| TRAKE (arm đơn, DP, hedge 2 video) | `ACTIVE`, nhánh riêng |
| Evaluator R@k / Final mean k=1/5/20/50/100 | `ACTIVE` |
| Submission selection + Preview/Freeze/Pack | `ACTIVE` / `OPERATOR_ASSISTED` |
| Reliability: write lock+CAS, manifest drift, restart attestation | `ACTIVE` (single-process RLock) |
| Contest preflight + offline guard | `ACTIVE` |
| **Search V2** | `OPT_IN`, mặc định **OFF** |
| Router / capability intents | `PARTIAL` — chỉ intent OCR thực sự cấp call plan |
| **OCR** | legacy `EXPERIMENTAL`/OFF; có `ocr_b` khi V2 ON + intent OCR |
| Frame trung gian video-backed (KIS/Q&A) | `OPT_IN`, attestation fail-closed |
| Q&A: answer + visual-bound confirmation | `OPERATOR_ASSISTED` (không auto-extract) |
| Raw detections (count/spatial) | `LIBRARY_ONLY` — chưa đủ chứng minh calibrated count |
| Structured verifiers / X2 | `LIBRARY_ONLY`/`PARTIAL` — production truyền kết quả rỗng |
| **ASR trên đường AIC** | `INACTIVE` — requested-unavailable, không có call |
| Neural reranking trên đường AIC | `INACTIVE` — rerank generic không mount vào AIC |
| Toàn bộ `backend/search`, SQLite, FAISS, ViT-L/14 | `LEGACY` — không nằm trên đường thi |

**Trạng thái chất lượng:** `QUALITY_STATUS=UNCALIBRATED`,
`BOTTLENECK_VERDICT=UNKNOWN_BY_TASK_ON_INDEPENDENT_GT`. Chưa có can thiệp chất lượng nào
được chọn; việc kế tiếp là đóng measurement contract + independent gold pilot
([§10](#10-đánh-giá-và-đo-đạc)).

---

## 5. Cấu trúc thư mục

```
AI Challenge/
├── backend/
│   ├── aic_app.py               # FastAPI app đường thi (:8010)
│   ├── app.py                   # FastAPI app generic W1–W4 (:8000, LEGACY)
│   ├── aic/                     # LÕI ĐƯỜNG THI
│   │   ├── service.py           # AicSearchService — CLI và HTTP dùng chung
│   │   ├── corpus.py            # schema v2, verify SHA-256, fail-closed
│   │   ├── encoder.py           # CLIP / SigLIP2 / multilingual text tower
│   │   ├── retrieval.py         # cosine NumPy + metadata/object boost
│   │   ├── slots.py densify.py  # tier fill, density plan, shot diversity
│   │   ├── fusion.py            # late RRF k=3
│   │   ├── trake.py             # DP 2 giai đoạn cho TRAKE
│   │   ├── scoring.py           # R@k / Final — evaluator kernel
│   │   ├── workspace.py         # Round Workspace (JSON + ledger)
│   │   ├── submission*.py       # aic_ranked_csv ↔ aic_official + selection
│   │   ├── provenance.py frames.py keyframes.py   # frame identity & decode ledger
│   │   ├── ocr_*.py objects.py detections.py      # kênh phụ
│   │   ├── deployment.py preflight.py offline.py  # manifest / cổng / offline guard
│   │   ├── search_v2/           # đường thế hệ hai (OPT_IN)
│   │   └── r2_*.py              # harness đo đạc Round 2 (không phải query-time)
│   ├── api/
│   │   ├── aic_routes.py        # /api/aic/* stateless
│   │   ├── aic_workspace_routes.py  # /api/aic/workspace*
│   │   └── routes.py models.py  # LEGACY
│   ├── search/ services/ database/ utils/          # LEGACY
├── frontend/src/
│   ├── aic/                     # operator console (/aic) — 6 màn + gate strip
│   └── components/ hooks/       # demo app generic (/) — LEGACY
├── pipelines/                   # xử lý offline: corpus, OCR, ASR, objects, index
├── scripts/                     # ~80 CLI: search, trake, eval, pack, preflight, diagnostics
├── config/aic_deployment.json   # deployment manifest của máy thi
├── data/                        # corpus, map-keyframes, media-info, objects (ngoài git)
├── runs/                        # workspace, evidence, benchmark artifact
├── submissions/                 # file nộp bài
├── tests/                       # ~138 file pytest
└── docs/                        # authority, plan, report, luật thi
```

---

## 6. Cài đặt và chạy

### Yêu cầu

- **Python ≥ 3.11** (`pyproject.toml`); máy thi hiện tại chạy **3.14.2**, CI chạy 3.11
- **FFmpeg / ffprobe** trên PATH (filmstrip, frame-exact, parity)
- **Node 22** cho operator UI
- Windows + PowerShell là môi trường chuẩn của đội; I/O tiếng Việt cần `$env:PYTHONUTF8="1"`

### Cài đặt

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

```powershell
cd frontend; npm ci
```

### Chạy đường AIC (đường thi)

```powershell
$env:PYTHONUTF8="1"; $env:HF_HOME="<cache của chính máy này>"
.\.venv\Scripts\python.exe -m uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010
```

Khởi động kèm warmup mất khoảng một phút rưỡi trên máy thi (nạp cả hai tower + corpus).
Cổng kiểm ngay sau đó: `GET /api/aic/status` phải báo `encoder_loaded: true` cho cả ba
arm và liệt kê **cả hai** không gian embedding; `GET /api/aic/preflight` phải
`contest_ready: true`. Có `load_error` nào thì **dừng và sửa trước khi query về** —
fusion thiếu nhánh không phải cấu hình đã được đo.

```powershell
cd frontend; npm run dev        # mở http://localhost:5173/aic
```

Muốn trỏ UI sang backend khác: đặt `VITE_AIC_API_BASE_URL` (mặc định
`http://localhost:8010`).

### Chạy đường generic W1–W4 (`LEGACY`)

```powershell
cp .env.example .env
.\.venv\Scripts\python.exe scripts\init_db.py --demo
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --reload --port 8000
```

Swagger: `http://localhost:8000/docs`. UI: `http://localhost:5173/`.
`docker-compose up --build` cũng chỉ dựng app này.

### Trình tự đêm thi

Đừng dựng lại từ README — làm theo
[`docs/Reports/Round1/AIC_Operator_Runbook.md`](docs/Reports/Round1/AIC_Operator_Runbook.md)
(quy trình máy: lệnh, cổng kiểm, thời gian đã đo) và
[`docs/Reports/Round1/AIC_SearchV2_Operator_UI_Runbook.md`](docs/Reports/Round1/AIC_SearchV2_Operator_UI_Runbook.md)
(quy trình UI). Ba cổng bắt buộc trước mọi thứ khác:

```powershell
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe scripts\aic_env_check.py
.\.venv\Scripts\python.exe scripts\aic_warm_cache.py --check     # rút mạng có chạy được không
.\.venv\Scripts\python.exe scripts\aic_preflight.py
```

---

## 7. Biến môi trường

Đường AIC đọc cấu hình từ `config/aic_deployment.json`, và cho phép **override tường
minh** bằng env (mọi override đều hiện ra ở `/api/aic/preflight`):

| Biến | Ý nghĩa |
|---|---|
| `AIC_DEPLOYMENT_MANIFEST` | đường dẫn manifest thay cho `config/aic_deployment.json` |
| `AIC_ARM1_CORPUS_ROOT` · `AIC_ARM2_CORPUS_ROOT` · `AIC_ARM3_CORPUS_ROOT` | corpus từng arm |
| `AIC_OFFICIAL_CORPUS` | corpus chính thức dùng cho corpus-health |
| `AIC_ARM1_OBJECTS_INDEX` · `AIC_MEDIA_INFO_ROOT` | object index và media-info |
| `AIC_OCR_ARTIFACT` · `AIC_OCR_META` | artifact OCR |
| `AIC_KEYFRAME_DIR` · `AIC_VIDEO_DIR` · `AIC_MAP_KEYFRAMES_DIR` | ảnh keyframe, video gốc, map-keyframes |
| `AIC_WORKSPACE_ROOT` · `AIC_EXPORT_ROOT` | nơi ghi workspace và bản nộp |
| **`AIC_OFFICIAL_MANIFEST`** · **`AIC_EXPECTED_QUERIES`** | 🔴 manifest BTC vừa phát + **đếm số dòng của chính file đó**. Mặc định trong code là bộ nội bộ 100 câu; không chỉnh thì cổng export **từ chối chính bài nộp thật** |
| `AIC_OFFICIAL_MANIFEST_SHA256` | ghim cả nội dung manifest, không chỉ đường dẫn + số dòng |
| `AIC_PROVENANCE_KEY` | khoá HMAC ký sidecar decoded-frames (thiếu thì tự sinh vào `runs/`) |
| `AIC_OFFLINE` · `AIC_WARMUP` · `AIC_CORS_ORIGINS` | offline guard, warmup lúc boot, CORS |
| `HF_HOME` · `HF_HUB_OFFLINE` · `TRANSFORMERS_OFFLINE` | cache model và chế độ offline |

Đường generic dùng `.env` riêng (`backend/config.py`, mẫu ở `.env.example`):
`FAISS_INDEX_PATH`, `DB_PATH`, `FRAME_DIR`, `OPENCLIP_MODEL`, `CORS_ORIGINS`, …

---

## 8. API

### `/api/aic/*` — stateless (`backend/api/aic_routes.py`)

| Method | Endpoint | Mô tả |
|---|---|---|
| `GET` | `/api/aic/health` | corpus health |
| `GET` | `/api/aic/preflight` | cổng contest preflight, `contest_ready` |
| `GET` | `/api/aic/status` | arm nào đã hot, `encoder_loaded`, `load_error` |
| `GET` | `/api/aic/config` | manifest chính thức + `expected_queries` + round policy + retrieval profile (nguồn duy nhất UI và server cùng đọc) |
| `POST` | `/api/aic/warmup` | nạp tower + OCR index |
| `POST` | `/api/aic/search` | KIS / Q&A / TRAKE; cờ `experimental_ocr`, `experimental_search_v2`, `allow_nmt` |
| `GET` | `/api/aic/frame/{video_id}/{frame_idx}` | ngữ cảnh một frame |
| `GET` | `/api/aic/keyframe/{video_id}/{n}` | ảnh keyframe BTC |
| `GET` | `/api/aic/mapped-preview/{video_id}` | preview các keyframe đã map |
| `GET` | `/api/aic/filmstrip/{video_id}` | decode dải frame thật → ghi DECODE_LEDGER |
| `GET` | `/api/aic/videoframe/{video_id}/{frame_idx}` | decode đúng một frame |
| `POST` | `/api/aic/export` | export + validate + `upload_ready` |

### `/api/aic/workspace*` — có state (`backend/api/aic_workspace_routes.py`)

Workspace (`GET|POST /workspaces`, `GET /workspace/{id}`), binding manifest, chính sách
frame/submission, CRUD query, import gói BTC, `…/query/{qid}/search`, `lock`, `review`,
`answer`, `pack`, `search-in-video`, `temporal-neighbors`, `keyframes`, `ledger`,
`freeze`, `pack`. Search trong workspace gọi **đúng hàm** mà route stateless gọi — cùng
process, cùng engine, không phải bản thứ hai.

### `/api/*` — generic W1–W4 (`LEGACY`)

`/api/health`, `/api/search`, `/api/search/similar`, `/api/frame/{id}`,
`/api/video/{id}/preview`, `/api/submit`, `/api/query-batch/*`,
`/api/query/{id}/selection`, `/api/submission/export`, `/api/submission/validate`.

---

## 9. CLI hay dùng

```powershell
# Tìm kiếm (thin CLI trên chính backend/aic/service.py)
.\.venv\Scripts\python.exe scripts\aic_search.py --queries-file data\eval\queries.jsonl -o runs\sub.csv
.\.venv\Scripts\python.exe scripts\aic_search.py --type qa --queries-file ... --review-out runs\qa_review.csv

# TRAKE (queries_file là tham số vị trí: JSONL {id, events: [...]})
.\.venv\Scripts\python.exe scripts\aic_trake.py data\eval\trake.jsonl -o runs\trake.csv

# Nhập gói query BTC 2026 (mỗi query một .txt: query-<id>-<type>.txt)
.\.venv\Scripts\python.exe scripts\aic_import_btc_package.py <thư mục hoặc .zip gói> `
    --out-queries data\eval\round.jsonl --out-manifest data\eval\round_manifest.jsonl

# Chấm nội bộ trên GT
.\.venv\Scripts\python.exe scripts\aic_eval.py runs\sub.csv --gt data\eval\aic_ground_truth.jsonl

# Đóng gói + kiểm trước upload
.\.venv\Scripts\python.exe scripts\aic_pack_submission.py runs\fused.csv --manifest <manifest BTC> --out-dir runs\pack_01 --zip runs\pack_01\submission.zip
.\.venv\Scripts\python.exe scripts\validate_submission.py runs\pack_01\submission.zip --format official_zip

# Cổng môi trường / offline / preflight
.\.venv\Scripts\python.exe scripts\aic_env_check.py
.\.venv\Scripts\python.exe scripts\aic_warm_cache.py --check
.\.venv\Scripts\python.exe scripts\aic_preflight.py
```

---

## 10. Đánh giá và đo đạc

**Evaluator** (`backend/aic/scoring.py`) là kernel dùng chung: KIS tính đúng video +
khoảng inclusive `[s,e]`; Q&A thêm answer matcher; TRAKE tính event-hit fraction và
wrong-video = 0. `R@k` là max prefix, Final = trung bình tại k = 1/5/20/50/100.

**Trạng thái đo đạc hiện tại — đọc trước khi trích bất kỳ kết luận nào:**

| Gate | Trạng thái |
|---|---|
| Phase 0 — Post-PR67 baseline freeze | `BASELINE_FREEZE_BLOCKED` |
| Phase 1 — Measurement Contract v1 | `PARTIAL` (candidate `1.0.0-candidate.2`, independent review PASS) |
| Phase 2 — Independent Gold Pilot v1 | `BLOCKED_BY_BASELINE_AND_PHASE1` |
| Phase 3–5 | conditional, phụ thuộc gate trên |

Những điều **không** được trình bày như fact đã đo: independent video/span recall;
gain của reranking trên fixed pool; gain thêm của MetaCLIP-2/PE hay encoder khác; CER
và marginal gain của OCR; giá trị ASR trên corpus AIC; tính hữu dụng của
count/spatial/repeated-action; lợi ích temporal so với true no-temporal; frontier của
TRAKE; parity ngữ nghĩa với grader chính thức của BTC. Chi tiết ở Authority §3
(`docs/AIC_Current_Architecture_Authority_2026-09-06/`).

R2 Silver là reference dẫn xuất từ submission, **không phải independent content gold** —
không dùng nó để kết luận nhân quả về chất lượng.

---

## 11. Kiểm thử và CI

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check backend\ scripts\ pipelines\ tests\
.\.venv\Scripts\ruff.exe format --check backend\ scripts\ pipelines\ tests\
cd frontend; npx tsc -b; npm run lint; npm run test
```

`ruff format --check` là cổng thật trong CI — chạy `ruff check` không thôi vẫn fail CI.

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) có 5 job: **lint** (ruff check +
format), **aic-tests** (pytest `tests/test_aic_*.py` với deps nhẹ, không torch/paddle),
**aic-frontend** (tsc + eslint + node test), **aic-evidence**
(`sha256sum -c runs/EVIDENCE_SHA256.txt` — cây bằng chứng trong `runs/` không được sửa
lén), và **test** (smoke đường generic: compileall + init DB + TestClient).

---

## 12. Quy ước làm việc

- Nhánh phát triển canonical là **`develop`**; không branch theo từng phase/fix.
- Không tự merge PR, không commit/push khi chưa được yêu cầu.
- **Không ghi attribution AI** vào commit message, PR body hay bất kỳ nội dung nào đẩy
  lên remote.
- Review mặc định verdict **BLOCKED** tới khi có bằng chứng runtime thật: paste output
  thật từ artifact, không tin report hay commit message.
- `data/`, `runs/` phần lớn nằm ngoài git (trừ `data/eval/`, `data/query_embeddings/` và
  cây evidence được ghim SHA-256); `data/raw/` là read-only.
- Chi tiết: [`docs/VibeCode.md`](docs/VibeCode.md).

---

## 13. Nhóm phát triển

**NgMienNuiChat** — Đại học Khoa học Tự nhiên TP.HCM (HCMUS)

| STT | Thành viên | Vai trò |
|-----|------------|---------|
| 1 | Nguyễn Đức Đạt | Leader / System Architect |
| 2 | Võ Văn Cường | Backend / Retrieval Engineer |
| 3 | Tô Lãng Nghị | Multimedia Processing Engineer |
| 4 | Ngô Gia Minh | UI Engineer |
| 5 | Đỗ Nguyên Tiến Phú | LLM / NLP Engineer |

## License

Dự án phục vụ mục đích học tập và thi đấu AI Challenge HCM City 2026.
