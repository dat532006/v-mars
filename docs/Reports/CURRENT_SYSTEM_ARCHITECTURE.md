# CURRENT SYSTEM ARCHITECTURE — V-MARS / AIC 2026

> Snapshot: **2026-08-14** · branch `Cuong/aic-prelim-r1` · HEAD `6805bc7d72a876f72bac5d3293e47746853c1b54` (PR #63, OPEN, base `develop`).
> Bản trước của file này chụp ngày 2026-08-09 tại `759f81b`; **85 commit** đã nằm giữa hai mốc (`git log --oneline 759f81b..HEAD | wc -l`) và phần lớn kiến trúc mô tả ở đó đã sai. Xem §15 để biết claim nào đã bị bác bỏ.

## 1. Scope and Source of Truth

Tài liệu này mô tả **hệ thống đang tồn tại ở HEAD**, không mô tả kế hoạch, không kể lịch sử, không xác nhận sẵn sàng thi.

Thứ tự bằng chứng đã dùng: (1) code/config tại HEAD → (2) artifact và runtime state thật trên máy → (3) test đang chạy được → (4) report. Khi report và code mâu thuẫn, **code thắng**; các chỗ lệch được ghi ở §15.

Nhãn dùng xuyên suốt:

| Nhãn | Nghĩa |
|---|---|
| `IMPLEMENTED` | có trong code và nằm trên đường chạy |
| `VERIFIED` | có test/runtime evidence trong checkout này |
| `EXPERIMENTAL` | có code nhưng **không phải default**, phải bật bằng cờ |
| `EVAL-ONLY` | tooling đo đạc/annotate, không nằm trong query-time path |
| `LEGACY` | code còn sống nhưng không nằm trên đường thi |
| `EXTERNAL-UNKNOWN` | phụ thuộc luật/dữ liệu BTC, chưa xác nhận |

**Quy tắc con số:** file này cố tình **không** là chủ sở hữu của bất kỳ điểm số nào. Mọi con số điểm phải tra phả hệ GT tại [`BTC_Real_88_Eval_Final_Report.md`](BTC_Real_88_Eval_Final_Report.md) §10 và [`Plan32GB_5Tasks_Working_State.md`](Plan32GB_5Tasks_Working_State.md). Ở đây chỉ nêu số khi nó **giải thích một quyết định kiến trúc** (ví dụ vì sao arm3 bật chunking), và luôn kèm bộ GT.

Gate đã chạy thật trên checkout này để viết tài liệu:

```text
.venv/Scripts/python.exe -m pytest -q
859 passed, 1 skipped, 1 warning, 339 subtests passed in 133.51s   exit 0
```

---

## 2. High-Level Architecture

Điểm thay đổi lớn nhất so với bản 2026-08-09: **hai stack song song đã hết song song ở phía AIC**. Trước đây pipeline KIS nằm trong `scripts/aic_search.py` nên chỉ CLI gọi được; nay lõi retrieval nằm ở `backend/aic/service.py`, còn CLI và HTTP API đều là lớp mỏng bọc ngoài **cùng một implementation**.

```mermaid
flowchart TB
  subgraph OFF["OFFLINE PREPARATION (không chạy lúc thi)"]
    BTC["BTC cấp: videos · keyframes · map-keyframes · media-info · objects · CLIP features"]
    VID["videos 873 (ngoài git) — chỉ dùng cho decode/parity/GT, KHÔNG để trích keyframe"]
    KFI["keyframes 873 thư mục (ngoài git)"]
    MAP["map-keyframes + media-info + objects JSON"]
    BTC --> VID
    BTC --> KFI
    BTC --> MAP
    KFI --> EMB["embed_aic_keyframes.py (GPU)"]
    MAP --> BUILD["build_aic_corpus.py / build_aic_objects.py"]
    EMB --> BUILD
    BUILD --> COR["CLIP corpus 512d · so400m reshot corpus 1152d · objects.jsonl+meta"]
    NMT["aic_translate_queries.py (VinAI vi2en)"] --> TRF["query_en_vinai JSONL"]
    PRE["aic_precompute_queries.py"] --> QE["data/query_embeddings/* (schema v2, hashed)"]
  end

  subgraph RT["QUERY-TIME"]
    Q["Query VI (+ EN nếu có)"]
    Q --> RES{"nguồn EN"}
    RES -->|"typed"| ARMS
    RES -->|"cache / precompute"| ARMS
    RES -->|"live NMT (opt-in)"| ARMS
    COR --> ARMS
    TRF --> RES
    ARMS["3 retrieval arms<br/>arm1 CLIP+objects · arm2 so400m EN · arm3 so400m VI (chunk mean)"]
    ARMS --> RRF["late RRF k=3 trên (video_id, frame_id)"]
    RRF --> RANK["ranked candidates ≤100"]
  end

  subgraph OP["OPERATOR"]
    RANK --> UI["AIC Operator UI /aic  ⇄  /api/aic/*"]
    UI --> KIS["KIS: rerank + pick frame"]
    UI --> QA["Q&A: rerank + gõ answer"]
    UI --> TRK["TRAKE: tuple sự kiện (1 arm, không fusion)"]
    UI --> FILM["filmstrip: decode frame thật từ video"]
    FILM --> LEDGER["DECODE_LEDGER (server tự chứng thực)"]
  end

  subgraph SUB["SUBMISSION"]
    KIS --> EXP["/api/aic/export  hoặc  aic_pack_submission.py"]
    QA --> EXP
    TRK --> EXP
    LEDGER --> EXP
    EXP --> PROV["frame provenance gate: mapped / decoded / synthetic"]
    PROV --> PACK["submission/query-N-type.csv → ZIP"]
    PACK --> VAL["official validator + ranked validator + coverage + manifest identity"]
    VAL --> RDY{"upload_ready?"}
    RDY -->|"có"| OK["submission.zip"]
    RDY -->|"không"| NO["submission_NOT_READY_DO_NOT_UPLOAD.zip + DO_NOT_UPLOAD.txt"]
  end

  subgraph LEG["LEGACY — generic V-MARS W1–W4"]
    UI2["React App.tsx tại /"] --> API2["backend/app.py · /api/search"]
    API2 --> DB2["FAISS + SQLite FTS (OCR/ASR/object)"]
  end
```

`LEG` **không có call path** vào phần AIC và ngược lại. Điểm giao duy nhất còn lại là `backend/utils/translation` (chỉ khi bật cờ `aic_search --translate`, không phải đường production) và việc `scripts/validate_submission.py` phục vụ cả hai format.

---

## 3. Offline Data Preparation

Không bước nào ở đây chạy lúc thi.

### 3.1 Từ media tới corpus

```text
BTC keyframes (n = 1..N mỗi video, BTC ship sẵn)
                    │
map-keyframes CSV ──┼──► build_aic_corpus.py ──► features.npy + rows.jsonl + meta.json (SHA-256)
                    │        ▲
                    │        └── BTC CLIP features  HOẶC  embed_aic_keyframes.py (SigLIP2 so400m, GPU)
media-info JSON ────┴──► MediaInfoStore (BM25 title/description/watch_url)
objects JSON ───────────► build_aic_objects.py ──► objects.jsonl + objects.meta.json (SHA-256)
```

**Repo không có CLI trích keyframe riêng cho AIC.** Corpus luôn dựng trên lưới keyframe BTC ship; video nguồn chỉ được mở ở query-time cho filmstrip/frame-exact (§8) và ở tooling GT/parity, không phải để sinh corpus. Hệ quả trực tiếp: độ phân giải thời gian của retrieval bị chặn bởi lưới keyframe BTC (khoảng cách trung vị 2,16 s), và đó là lý do lớp frame-exact ở §8 tồn tại.

`backend/aic/corpus.py` định nghĩa schema v2 và **fail-closed mặc định**: verify SHA-256 của `features.npy` và `rows.jsonl`, verify shape/row-count/video-count, và `concat_corpora` từ chối trộn hai embedding space hoặc trùng `video_id`.

`backend/aic/keyframe_map.py` là cầu `n ↔ frame_idx`. Luật cứng trong module: **không bao giờ tính lại `frame_idx` từ `pts_time × fps`** — batch 1 trộn 25.0 / 26.44 / 29.97 / 30.0 fps.

### 3.2 Corpus có thật trong checkout này

| Corpus | dim | rows | videos | shots | embed_space |
|---|---:|---:|---:|---:|---|
| `data/aic_corpus` | 512 | 177 321 | 873 | 80 760 | *(trống → loader gán legacy `openai-clip-vit-b32`)* |
| `data/aic_corpus_siglip2_so400m` | 1152 | 177 321 | 873 | 51 642 | `siglip2-so400m-patch14-384` |
| `data/aic_corpus_so400m_reshot` | 1152 | 177 321 | 873 | 80 776 | `siglip2-so400m-patch14-384` |

`aic_reshot_corpus.py` chỉ đổi `shot_id` (threshold cosine 0.80 → 0.883), không đổi `features.npy` — hai file so400m có cùng `features_sha256` `34c698e0…`, khác `rows_sha256`. **Ngưỡng shot gắn với embedding space**, không mang từ space này sang space khác.

`data/aic_corpus/objects.{jsonl,meta.json}` đều có mặt (168 470 rows / 873 videos, `objects_sha256 = 67d17af8…`), nên arm 1 nạp được ở chế độ hash mặc định.

### 3.3 Precompute ngôn ngữ và vector

| Artifact | Producer | Consumer | Trạng thái |
|---|---|---|---|
| `queries_*_vinai*.jsonl` (`query_en_vinai`) | `aic_translate_queries.py` (`backend/aic/translate.VinaiTranslator`) | `aic_search --query-en-field`, seed cache của service | `VERIFIED` |
| `data/query_embeddings/so400m_en_off`, `so400m_vi_mean` | `aic_precompute_queries.py` | `aic_search --query-embedding-file` | `VERIFIED` (CLI only — xem §12.3) |

`backend/aic/query_embeddings.py` schema **v2**: `features_sha256` bảo vệ ma trận, `bundle_sha256` bảo vệ metadata (đặc biệt là `query_ids`, tức ánh xạ hàng↔query), cộng gate `embed_space`, `require_covers`, `require_source` (SHA-256 của file query nguồn).

---

## 4. Query Processing

`backend/aic/query_lang.py::query_texts` tách **hai kênh** cho mỗi query:

- **vector text** (đưa vào text tower): `--query-en-field` tuỳ chọn → `query_en`/`query` → `query_vi` đã resolve → `query_vi` thô;
- **lexical text** (đưa vào BM25 metadata): `query_vi` → `query` → English.

Provenance ngôn ngữ được ghi lại (`en` / `generic` / `vi` / `vi2en` / `none`) và in ra cuối mỗi batch.

### 4.1 Ba nguồn tiếng Anh ở runtime — thứ tự rẻ trước

`AicSearchService.translate` (`backend/aic/service.py`):

```text
1. typed EN      → operator gõ tay; trở thành ground truth và được seed vào cache
2. cache         → memo VI→EN, seed từ cột precompute; miễn phí
3. live NMT      → CHỈ khi request đặt allow_nmt=true; ~11,5 s/query trên CPU
```

Nếu không có 1 và 2 mà `allow_nmt=false`, service **ném `TranslationUnavailable`** rồi arm cần EN bị `skipped` với lý do rõ ràng — nó không im lặng dùng tiếng Việt thay thế. **Live NMT là opt-in, không phải mặc định** — đây là đảo ngược so với bản tài liệu cũ.

UI có thêm một luật: nếu tiếng Anh trong ô là máy dịch mà tiếng Việt đã bị sửa, ô EN bị **bỏ đi** thay vì gửi kèm (`frontend/src/aic/exportGate.ts::englishToSend`), để không cache một cặp VI/EN lệch nhau như thể người khẳng định.

### 4.2 Query chunking

`QUERY_CHUNKING_MODES = ("off", "mean", "max")`, `DEFAULT_QUERY_CHUNKING = "off"`. Module default vẫn `off` để CLI không đổi hành vi; nhưng **cấu hình arm mặc định bật `mean` riêng cho arm3** (§5.1). `long_query_warning` lấy token budget từ **encoder đang dùng** chứ không hard-code 77.

---

## 5. KIS Retrieval

Lõi: `backend/aic/service.py`. `scripts/aic_search.py` là CLI mỏng (re-export nguyên các hàm), `backend/api/aic_routes.py` là lớp HTTP mỏng. **Chỉ có một implementation của đường retrieval.**

### 5.1 Ba arm — `DEFAULT_ARMS` (`backend/aic/service.py`)

| Arm | Corpus | Encoder | Vector text | Lexical text | Objects | Chunking |
|---|---|---|---|---|---|---|
| `arm1` | `data/aic_corpus` (CLIP 512d) | `clip` (OpenAI ViT-B/32) | `en` | `vector` | **có** | `off` |
| `arm2` | `data/aic_corpus_so400m_reshot` | `auto` → SigLIP2-so400m | `en` | `vector` | không | `off` |
| `arm3` | `data/aic_corpus_so400m_reshot` | `auto` → SigLIP2-so400m | `vi` (thô) | `vi` | không | **`mean`** |

`arm3.query_chunking = "mean"` là khác biệt kiến trúc so với bản tài liệu cũ: cấu hình mặc định hiện tại **không còn là** cấu hình đã tạo ra 0,5040 trên dev set 100 câu, mà là biến thể chunked (docstring `DEFAULT_ARMS` ghi 0,5240 trên cùng bộ GT derived). Xem §11 về việc bộ GT đó là gì.

`ArmSpec` là `frozen=True` — service cache corpus/encoder theo chính các trường này, spec mutable sẽ khiến một tower đã cache trôi khỏi corpus nó được kiểm.

### 5.2 Một arm chạy gì

```text
vector_text ─► encode_chunked_query ─► retrieve_candidates
                                          │  cosine brute-force toàn corpus (NumPy, không FAISS)
                                          │  + BM25 metadata × 0.05        (METADATA_BOOST_WEIGHT)
                                          │  + object token match × 0.03   (OBJECT_BOOST_WEIGHT, chỉ arm1)
                                          ▼
                                 CANDIDATE_POOL_SIZE = 3000
                                          ▼
                      fill_slots_dense(density_plan = (1,1,1,1,1))
                                          ▼
                    100 slot, tier (1,4,15,30,50), ưu tiên khác shot/video
```

Hai boost là **soft boost, không bao giờ là filter** — nguyên tắc ghi rõ trong docstring `retrieval.py`: dưới mô hình R@k, recall đắt hơn precision nên chỉ được nới, không được cắt.

Tier size `(1,4,15,30,50)` được **suy ra** từ `scoring.RANK_THRESHOLDS = (1,5,20,50,100)` nên hai module không thể trôi khỏi nhau.

`density_plan` mặc định `(1,1,1,1,1)` = **mapped-only**: chỉ nộp `frame_id` là keyframe BTC thật. `backend/aic/densify.py` có khả năng nội suy `frame_id` giữa hai keyframe nhưng đó là `EXPERIMENTAL`, và CLI in cảnh báo khi bật.

### 5.3 Fusion

`backend/aic/fusion.py` (`scripts/aic_fuse.py` là wrapper mỏng):

```text
score(item) = Σ_arm 1 / (k + rank0)      k = DEFAULT_RRF_K = 3, top = 100
tie-break   = rank tốt nhất item đạt được ở bất kỳ arm nào
identity    = so khớp chuỗi chính xác (video_id, frame_id)
```

`frame_id` được mang dưới dạng **text** suốt fusion vì một hàng TRAKE gói nhiều frame vào một ô nối bằng dấu phẩy; ép `int` ở đây sẽ phá hình dạng đó.

`rrf_detailed` trả thêm **arm nào đóng góp item ở rank nào** — đây là provenance mà UI hiển thị để người phân biệt được đồng thuận ba arm với ngoại lai một arm. `fuse()` ghi file **atomic** (temp + replace).

### 5.4 Guard trên đường KIS

| Guard | Ở đâu | Hành vi |
|---|---|---|
| corpus ↔ tower cùng embed space | `service.build_encoder` | `SystemExit` |
| raw VI vào tower English-only | `service.require_vietnamese_capable` | `SystemExit` (đây là guard chặn lỗi 0.0000) |
| corpus/objects hash | `corpus.load_corpus`, `ObjectIndex.load` | fail-closed, có cờ `--skip-*-hash-check` chỉ để inspect |
| object index phủ < 90% corpus | `aic_search.py` | WARNING (boost thành no-op im lặng nếu không cảnh báo) |
| batch có entry hỏng | `aic_search.py` | gom hết rồi `exit 1`, không bỏ qua im lặng |

---

## 6. Q&A Pipeline

Trạng thái: `IMPLEMENTED`, **human-in-the-loop**, chưa có production path được đo trên GT thật ở quy mô.

Không có bước sinh câu trả lời tự động ở bất kỳ đâu — không VLM, không LLM. `build_answers` cố ý tạo `QAAnswer(video_id, frame_id, "")`, tức **answer rỗng theo thiết kế**, và con người điền.

Hai đường, cùng format cuối:

```text
[UI]   /api/aic/search query_type=qa ─► ranked slots ─► operator gõ answer cho ĐÚNG query id
                                                     ─► /api/aic/export (từ chối answer rỗng)

[CLI]  aic_search --type qa --review-out sheet.csv ─► người điền cột answer
                                                   ─► aic_apply_answers.py (mặc định fail nếu còn rỗng)
                                                   ─► validate_submission --prequal ─► pack
```

Ràng buộc kiến trúc:

- `snapshot_id` buộc danh sách đã review vào đúng `(query_id, query_type)` — không thể export ranking của q104 dưới tên q105 (`backend/aic/snapshot.py`).
- UI lưu answer **theo query id**, không phải một ô dùng chung cả phiên; `exportGate` chặn export khi answer của **owner** rỗng.
- `aic_fuse.py` **xoá `answer_text`** → không được fuse sau khi đã điền answer.
- Matcher: `exact_answer_matches` (normalize rồi so bằng) là mặc định; `provisional_answer_matches` (bỏ dấu, canonical token) là **nội bộ, không chính thức**. Matcher chính thức của BTC là `EXTERNAL-UNKNOWN`.

Đo đạc: bộ 50 câu Q&A/TRAKE tự viết đã bị **cách ly** sau `synthetic_` (§11.4). Điểm Q&A duy nhất trên đề thật đến từ đúng **1 hàng** GT mù (`r1q19`) trong `runs/blind_r1/blind_gt.jsonl`.

---

## 7. TRAKE Pipeline

Trạng thái: `IMPLEMENTED`, **không có GT thật** để chấm (blocker B1/B2). Đây là phần đổi nhiều nhất kể từ bản tài liệu cũ.

```text
events (N mô tả, đúng thứ tự)
   │
   ├─► encode toàn bộ N event ─► scores_all = corpus.features @ event_vecs.T   (rows × N)
   │
   ├─ STAGE 1a  prefilter: xếp video theo Σ_j max_i score(i,j)  ─► giữ --stage1-videos (50)
   ├─ STAGE 1b  DP: đường index tăng NGHIÊM NGẶT qua keyframe   ─► (video, dp_score, path)
   │              tuỳ chọn: metadata prior BM25 (additive)  HOẶC  RRF các ORDERING
   │
   ├─ chọn video: hedge_videos = 2 (winner + hedge), slot_budget có reserve
   │
   └─ STAGE 2   mỗi event lấy ứng viên trong cửa sổ (path[j-1], path[j+1]) mở hai đầu
                ─► depth_plan ─► tuple Cartesian ─► xếp theo Hamming ─► ≤100 tuple
```

### 7.1 Default vs opt-in — phải đọc kỹ, hai đường có default khác nhau

| Thành phần | CLI `scripts/aic_trake.py` | Service/API (`trake_search`) |
|---|---|---|
| Tower | `--encoder` mặc định **`clip`** trên corpus CLIP | `DEFAULT_TRAKE_ARM = "arm2"` → **so400m** |
| Fusion stage 1 | `--stage1-fusion` mặc định **`additive`** | không expose (dùng mặc định của `run_trake_query`) |
| Metadata prior | `--stage1-metadata-weight` mặc định **`0.0` = TẮT** | tắt |
| `context_vi` | **chỉ đọc khi `--stage1-fusion rrf`** | không đọc |
| RRF k / vision weight | `20` / `3.0` | n/a |
| Hedge | `--hedge-second-video` bật, `--hedge-videos 2`, `--min-slots-per-video 0` | `hedge_second_video=True`, `stage1_videos=50` |
| Density | `--density 1` (mapped-only) | 1 |

Nói thẳng: **RRF ở stage 1 tồn tại nhưng KHÔNG phải production default.** `--stage1-metadata-weight` cũng vậy. Ở cấu hình mặc định, stage 1 của TRAKE là **thuần thị giác**; `context_vi` — câu mô tả cấp video do BTC cấp, được hai importer ghi vào file — **không nơi nào đọc** trừ khi bật RRF.

Cả hai cờ đều tự khai `UNVALIDATED` trong help vì được đo trên **n = 2** query có video đã biết (`r1q04`, `r1q18`), và không cấu hình nào đưa `r1q18` vào top-2 (tốt nhất hạng 6 từ 129).

### 7.2 Guard và cảnh báo do đo thật sinh ra

- `require_vietnamese_capable` nay **raise** ở đường batch (trước chỉ warning — một warning trôi qua trong batch 25 câu vẫn ghi ra submission).
- `build_encoder` chặn lệch embed space; trước đây script hard-code `ClipTextEncoder()` nên trỏ vào corpus so400m là tìm không gian 1152 chiều bằng vector 512 chiều.
- `--density >1` cộng với hedge mặc định thì ứng viên của video đầu chiếm hết 100 slot và **xoá hedge** — CLI in cảnh báo và gợi ý `--min-slots-per-video 15`.
- Mỗi lần chạy in `distinct videos per query`; `1` nghĩa là không còn hedge.
- Đường `--event` ad-hoc **từ chối** `--stage1-metadata-weight`/`--stage1-fusion rrf` khi thiếu `--lexical-text`, vì khi đó prior/RRF sẽ im lặng thành no-op.

`TrakeOutcome` cố tình **không** phải `SearchOutcome`: TRAKE là pipeline hai giai đoạn trên một video, không phải fusion nhiều danh sách, nên cờ `degraded` ở đó không mang nghĩa gì.

---

## 8. Frame Model and Provenance

### 8.1 Ba loại số nguyên có thể xuất hiện trong ô `frame_id`

`backend/aic/provenance.py::classify_frame` — **một luật, hai call site** (CLI validator và API export):

| Loại | Định nghĩa | Chấp nhận? |
|---|---|---|
| `mapped` | một trong 177 321 keyframe index BTC ship | luôn luôn |
| `decoded` | frame **server tự decode** từ video nguồn và đưa cho operator xem | chỉ khi có bằng chứng server |
| `synthetic` | số nội suy giữa hai keyframe (`densify`) — chưa ai nhìn thấy | **không** (mặc định) |

Bản thân con số **không** phân biệt được `decoded` với `synthetic`: cả hai đều là "số nguyên nằm trong span keyframe của video đó". Kiểm tra span không đủ.

### 8.2 Provenance là điều server tự chứng thực, không phải điều client khai

```text
backend/aic/frames.filmstrip / frame_jpeg
        │  ngay tại dòng biến bytes video thành pixel
        ▼
  DECODE_LEDGER.attest(video_id, frame_idx)      ← không request nào, không file nào ghi được vào đây
        │
        ▼
/api/aic/export:  attested = claimed ∩ ledger
        │  claimed = picked_frame_ids  (TỪNG FRAME, không phải cờ boolean cho cả tuple)
        │  refused = claimed \ ledger  → báo lại cho operator, không im lặng bỏ
        ▼
  sidecar <ranked>.decoded_frames.json  — schema v2, KÝ HMAC-SHA256
        │  key: $AIC_PROVENANCE_KEY, nếu không có thì runs/.aic_provenance_key (tự sinh 32 byte)
        ▼
  validate_submission --allow-decoded-frames --decoded-frames-log  /  aic_pack_submission --allow-decoded-frames
```

Ba tính chất kiến trúc cần giữ:

1. **Ledger là cổng thật, chữ ký chỉ chống sửa file.** Chữ ký ngăn người cầm text editor viết log, không ngăn người đã có key file.
2. **Per-frame, không per-answer.** Chọn một khoảnh khắc của tuple TRAKE 4 event chỉ khai đúng frame đó; model từ chối `picked_frame=true` trên hàng nhiều frame mà không nêu `picked_frame_ids`.
3. **`load_signed_log` mọi đường từ chối đều là từ chối**, không bao giờ trả set rỗng — nếu không, "xoá chữ ký" sẽ đọc thành "không có gì được decode" và lọt cổng.

Sidecar v1 (không ký) **bị từ chối khi đọc**, không được nâng cấp.

### 8.3 Keyframe parity gate — trạng thái hiện tại là FAIL, không phải BLOCKED

`backend/aic/frames.keyframe_parity` so ảnh keyframe BTC với frame ta decode ở đúng `frame_idx` đó, quét offset `±5`, dùng **so sánh tương đối** (offset nào gần nhất) chứ không dùng ngưỡng khoảng cách tuyệt đối — vì ta không biết BTC dùng JPEG quality/resize nào.

Input root do env quyết định: `AIC_KEYFRAME_DIR` (`backend/aic/keyframes.keyframes_root`) và `AIC_VIDEO_DIR` (`backend/aic/frames.video_root`), cả hai **resolve mỗi lần gọi**, không bind lúc import. Trước R10 `KEYFRAMES_ROOT` bị hard-code nên cổng chỉ có thể trả BLOCKED trên mọi máy thật — **nó đo một hằng số, không đo parity**.

Kết quả đo thật (25 video / 4 mức fps, log `runs/b4_parity.txt`): `72/122 matched, FAIL: 50`, offset phân bố `0×72, +1×47, +2×2, +3×1` — **toàn dương, không đối xứng**. Nguyên nhân nằm ở **dữ liệu BTC ship**: `frame_idx` trong `map-keyframes` là `floor(pts_time × fps)`, nên ở 29,97 fps tích rơi vào `x,99…` và bị cắt mất một frame. Toàn kho: **29 845/177 321 dòng (16,8%)** có `frame_idx ≠ pts_time × fps` (29,97 fps: 99,8%; 30,0: 63,0%; 25,0: 4,9%).

**Quy ước `frame_id` KHÔNG đổi.** Có mất điểm hay không phụ thuộc BTC chấm theo cột `frame_idx` hay theo thời gian → `EXTERNAL-UNKNOWN`, cần Leader hỏi BTC. Xem §16.

---

## 9. Operator UI and API

### 9.1 Hai FastAPI app, tách hẳn

| App | Lệnh chạy | Khởi tạo | Route |
|---|---|---|---|
| `backend/aic_app.py` | `uvicorn backend.aic_app:app --port 8010` | **chỉ** warm corpus + tower AIC (`AIC_WARMUP`, mặc định bật) | `/api/aic/*` |
| `backend/app.py` | app generic W1–W4 | SQLite + FAISS + OpenCLIP ViT-L/14, fallback mock | `/api/search`, `/api/frame/*`, `/api/submit`, … |

`aic_app` cố tình **không** gọi `init_database()`/`init_search_engine()`: máy thi chỉ nên giữ hai tower AIC. Và nó **không có fallback mock** — corpus/tower thiếu thì `/status` nói ra và `/search` trả kết quả `degraded` nêu đích danh arm hỏng.

### 9.2 `/api/aic/*` — bề mặt hiện có

| Route | Loại | Ghi chú kiến trúc |
|---|---|---|
| `GET /health` | async | không chạm model, trả lời được trong lúc đang nạp |
| `GET /status` | async | arm nào hot; `encoder_loaded` nghĩa là **weights đã ở RAM**, không phải "đã tạo wrapper" |
| `GET /config` | async | manifest identity server đang gate (để UI không giữ bản sao compile-in) |
| `POST /warmup` | **sync** (threadpool) | nếu async sẽ giữ event loop suốt ~30 s nạp so400m |
| `POST /search` | **sync** | KIS/Q&A → fusion 3 arm; `query_type=trake` rẽ sang `trake_search` một arm |
| `GET /frame/{video_id}/{frame_idx}` | sync | frame + hàng xóm thời gian + media-info; `corpus_dir` allow-list theo arm |
| `GET /keyframe/{video_id}/{n}` | async | JPEG keyframe BTC; `VIDEO_ID_RE` + kiểm path nằm dưới root |
| `GET /filmstrip/{video_id}` | **sync** | decode frame thật quanh `center`; **ghi DECODE_LEDGER** |
| `GET /videoframe/{video_id}/{frame_idx}` | sync | JPEG một frame decode; **ghi DECODE_LEDGER** |
| `POST /export` | sync | ranked CSV + official ZIP + chuỗi cổng ở §10.2 + verdict `upload_ready` |

Các route nặng là `def` thuần chứ không `async def` — retrieval là vài giây NumPy/torch đồng bộ, đặt trên event loop sẽ chặn mọi route khác suốt thời gian đó.

### 9.3 Operator UI

`frontend/src/main.tsx` là một **switch**, không phải rewrite: `/` → `App.tsx` (generic W1–W4, không đổi), `/aic` hoặc `#aic` → `AicOperatorApp.tsx`. UI AIC gọi base URL riêng (`VITE_AIC_API_BASE_URL`, mặc định `http://localhost:8010`).

Bề mặt UI hiện có (`frontend/src/aic/`):

| Tính năng | Có | File |
|---|---|---|
| KIS ranked results, ảnh keyframe, arm badge | có | `AicOperatorApp.tsx`, `SlotRow.tsx` |
| Reorder / exclude slot | có | `useOperatorRanking.ts` |
| Q&A: ô answer **theo query id** | có | `AicOperatorApp.tsx`, `reviewedStore.ts` |
| TRAKE: nhập event mỗi dòng, tuple nhiều frame | có | `AicOperatorApp.tsx`, `framePick.ts` |
| Filmstrip decode frame thật + chọn frame | có | `FrameReviewPanel.tsx`, `framePick.ts` |
| Hiển thị "frame-exact (decoded)" per slot | có | `FrameReviewPanel.tsx` |
| Export + hiển thị verdict/`upload_ready` | có | `AicOperatorApp.tsx`, `api.ts` |
| Chặn export sai (stale/drift/manifest/answer rỗng) | có | `exportGate.ts` |
| Chuyển pack giữa operator (import/export file) | có | `packFile.ts` |
| Trạng thái degraded / lỗi arm | có | `AicOperatorApp.tsx` |

Bốn luật export ở phía UI (`exportGate.ts`), tất cả là hàm thuần nên test được không cần DOM:

1. danh sách phải có `owner` (snapshot của một lần Search thật);
2. `stale` — danh sách thuộc query id/type khác form hiện tại → chặn;
3. `searchDrift` — text/arm/k đổi sau lần search → chặn;
4. `manifestBlockedReason` — đòi coverage mà không có manifest, hoặc manifest không phải file chính thức → chặn (trừ khi tick `debug export`, và pack đó **vĩnh viễn không upload-ready**).

---

## 10. Submission Pipeline

### 10.1 Ba format cùng tồn tại

| Format | Hình dạng | Ai dùng | Trạng thái |
|---|---|---|---|
| `generic_csv` | một đáp án đã chọn / query | `backend/services/submission_service.py`, UI generic | `LEGACY` |
| `aic_ranked_csv` | header + `query_id,rank,video_id,frame_id,answer_text` | search / fuse / eval / prequal / pack | **format làm việc nội bộ** |
| `official_zip` | `submission/query-N-type.csv`, không header, ≤100 dòng | adapter + validator + upload | layout suy từ AIC 2025 · `EXTERNAL-UNKNOWN` cho 2026 |

### 10.2 Đường đi và các cổng

```text
ranked CSV (aic_search / aic_fuse / aic_trake / UI reviewed order)
      │
      ├─ [1] manifest identity   official.is_official_manifest(path, count, [sha256 pin])
      ├─ [2] type khớp manifest  · TRAKE cardinality khớp n_events  · không trùng query_id
      ├─ [3] snapshot identity   (chỉ đường API) ranking phải do search của CHÍNH query này sinh
      ▼
export_answers_aic_official ──► submission/*.csv ──► ZIP (deterministic timestamp, atomic write)
      │
      ├─ [4] official validator   validate_official_submission
      ├─ [5] ranked validator     validate_aic_ranked_csv (rank liên tục, trần 100, per-type)
      ├─ [6] provenance gate      mapped/decoded/synthetic trên CHÍNH các hàng sắp pack
      ├─ [7] coverage             manifest_specs không rỗng ∧ không thiếu ∧ manifest chính thức
      ▼
upload_ready = [4] ∧ [5] ∧ [6] ∧ [7] ∧ manifest_is_official ∧ ¬debug_export
      ▼
đổi tên file theo VERDICT (không theo cờ request):
   submission.zip                              ← chỉ khi upload_ready
   submission_NOT_READY_DO_NOT_UPLOAD.zip      ← mọi cách fail khác
   submission_DEBUG_DO_NOT_UPLOAD.zip          ← operator chủ động khai debug
   + DO_NOT_UPLOAD.txt nêu đích danh cổng nào trượt
```

Ba điểm kiến trúc quan trọng:

- **`format-valid` ≠ `provenance-ready`.** Toàn bộ kiểm frame của official validator là "parse được thành số nguyên không âm". Cổng [6] là thứ hỏi con số đó *nghĩa là gì*, và nó chạy trên **chính các hàng typed sắp được ghi**, không đọc lại CSV.
- **Tên file là verdict, không phải cờ đầu vào.** Trước đây tên lấy từ `debug_export`, nên mọi cách trượt khác vẫn sinh ra file tên `submission.zip`.
- **CLI packer và API export dùng chung luật.** `backend/aic/official.py` là nơi duy nhất định nghĩa "manifest chính thức" và tên zip, vì runbook bảo operator fallback sang CLI khi UI chết — cổng không được biến mất trên đường đó. Packer còn hash file ranked **trước** khi đọc và kiểm lại sau khi validate, để chắc chắn thứ được kiểm và thứ được pack là cùng bytes.

Mỗi export ghi vào **thư mục mới** (`runs/ui_export_<UTC>_<label>`, chống trùng bằng uuid) kèm `export_manifest.json` chứa `zip_sha256`, `manifest_sha256`, verdict từng cổng, `decoded_frames_count`, `decoded_frames_refused`.

---

## 11. Evaluation and GT

Bốn bộ dữ liệu tách bạch. **Không được trộn điểm giữa chúng.**

| Bộ | File | n | Loại | Cách sinh | Dùng để |
|---|---|---:|---|---|---|
| Dev derived | `data/eval/aic_ground_truth_btc.jsonl` + `query_manifest_btc.jsonl` | 100 | KIS | tự sinh kiểu BTC, GT mở rộng từ một keyframe đã xác minh | regression nội bộ, sweep tham số |
| BTC-real | `queries_btc_real_2025.jsonl` / `gt_btc_real_kis.jsonl` | 88 / **12** | KIS | đề thi thật 2025; GT annotate từ decode frame thật | đo trên đề thật, coverage còn thiếu |
| Blind (B7) | `runs/blind_r1/` | 25 sample → **6** GT | 5 KIS + 1 Q&A | mẫu rút theo seed **trước** khi nhìn candidate; pool trộn, giấu arm/rank | metric ít thiên lệch nhất hiện có |
| Synthetic | `data/eval/synthetic_*` | 50 | 25 Q&A + 25 TRAKE | **đội tự viết** | **CÁCH LY** — chỉ smoke pipeline |

### 11.1 Evaluator

`scripts/aic_eval.py` chấm theo công thức chính thức trong `backend/aic/scoring.py`:

```text
KIS    : đúng video ∧ frame ∈ [s,e] (bao gồm hai đầu) → 1, ngược lại 0
Q&A    : điều kiện KIS × answer matcher
TRAKE  : sai video → 0; đúng video → (số event frame rơi đúng range) / N
R@k    = max(r_1..r_k), k ∈ {1,5,20,50,100};  Final = mean của năm R@k
```

Mẫu số là **toàn bộ GT**: query thiếu ăn 0, query lạ → `exit 1`, thiếu coverage → `exit 2` mặc định.

### 11.2 Anti-bias variants và luật chấp nhận

`scripts/aic_gt_variants.py` sinh biến thể theo tâm (`keyframe`/`midpoint`/`random`) và độ rộng cửa sổ; `data/eval/variants/` hiện có 6 file (`gt_{keyframe,midpoint,random}_w{0.4,2.0}.jsonl`).

`scripts/aic_eval_matrix.py` áp **luật báo cáo**: một thay đổi chỉ được chấp nhận vô điều kiện khi nó **cũng thắng ở biến thể cửa sổ hẹp `w0.4`**. Thắng chỉ trên GT canonical (tâm keyframe) là đặt cược vào độ rộng `[s,e]` mà BTC chưa công bố, không phải cải thiện hệ thống. Công cụ in **cả hàng hoặc không gì cả** — chính là để không giấu được phân biệt đó.

### 11.3 Blind GT (B7) — `EVAL-ONLY`, không nằm trong query-time path

`scripts/aic_gt_blind.py`, hai subcommand:

```text
pool   ─► rút mẫu query theo seed TRƯỚC khi nhìn candidate
       ─► gộp candidate từ mọi arm + một arm metadata (BM25 trên media-info)
       ─► xoá arm name + rank, xáo thứ tự  ─► worksheet.jsonl
       ─► key.jsonl (item → arm nào, rank nào) niêm phong riêng, sha256 ghi vào manifest.json
       ─► probe_commands.txt (lệnh render contact sheet để người xem)

[người] worksheet.jsonl ─► judgements.jsonl

score  ─► hard gate (đủ verdict, đủ candidate point, seal khớp) ─► MỚI reveal key ─► chấm
```

Hai thiên lệch được xử lý khác nhau: **selection bias** (query nào có GT) xử bằng rút mẫu trước và giữ mọi query đã rút trong mẫu số mãi mãi — query không ai giải được ăn 0 chứ không lặng lẽ rời mẫu; **anchoring bias** (t rơi đâu trong video) xử bằng pool trộn giấu arm/rank. Module tự khai thứ không xử được: **pool bias** — khoảnh khắc mà không arm nào truy xuất thì không bao giờ được phán xét.

Seal là **thủ tục, không phải mật mã**: không gì ngăn người annotate mở `key.jsonl`. Thứ tool bảo đảm là worksheet không mang rank/arm/thứ tự mã hoá chúng, và manifest ghim sha256 của key.

Vòng r1 đã đóng: 25 query, 321 điểm vào, 321/321 đã xem, 25/25 có verdict, **3 query bị đánh dấu contaminated và không được giấu**. Số cụ thể ở [`Plan32GB_5Tasks_Working_State.md`](Plan32GB_5Tasks_Working_State.md) §4.

### 11.4 Vì sao bộ synthetic bị cách ly

`data/eval/SYNTHETIC_QUARANTINE.md`: 137/148 khoảnh khắc rơi đúng bội số 5 giây, và **ba video khác nhau dùng chung một vector timestamp**. Tức timestamp phần lớn **không đo từ video**. Bộ này giữ lại để smoke pipeline, không dùng làm bằng chứng đo lường — nghĩa là **mọi điểm Q&A/TRAKE gắn với bộ này không so sánh được** với bất kỳ số nào khác.

**TRAKE hiện không có GT thật nào.** Không phải "GT còn ít" — là **không có dòng nào**.

---

## 12. Runtime Modes

### 12.1 Hot service (đường operator, ưu tiên)

`AicSearchService` giữ thường trú: 2 corpus (CLIP 363 MB + so400m 817 MB), 2 text tower, object index, media-info store, cache dịch. Nạp nguội so400m tốn ~29,7 s nên `aic_app` warm lúc khởi động (`AIC_WARMUP=1`).

Thread-safety: mọi lần nạp đi qua `_load_lock` (hai request đầu tiên đồng thời không dựng hai bản corpus 817 MB); mỗi encoder có lock riêng quanh `encode` (tower materialize torch module lazily, không re-entrant); bản thân `corpus.search` là matmul read-only nên không cần lock.

Service còn dựng **hai index tra cứu mỗi corpus** (`by_video`, `by_frame`) một lần, nếu không mỗi hàng kết quả sẽ quét tuyến tính 177 321 dòng.

**Degraded là trạng thái hạng nhất:** `run_arm` không bao giờ raise — arm hỏng trả `ok=False` kèm lý do; `SearchOutcome.degraded` bật khi thiếu bất kỳ arm nào và warning nói thẳng "đây không phải cấu hình 0,5240". Một lần nạp model chết lúc 2 giờ sáng không được phép trông giống một lần chạy tốt.

### 12.2 CLI cold-run (đường fallback, được hỗ trợ)

`aic_search.py` / `aic_trake.py` / `aic_fuse.py` / `aic_eval.py` / `aic_pack_submission.py` / `validate_submission.py`. Nạp lại corpus và tower mỗi lần chạy. Runbook chỉ định đây là fallback khi UI chết — nên **các cổng an toàn phải tồn tại đủ cả hai bên** (§10.2).

### 12.3 Precomputed-vector mode (máy yếu)

`aic_search.py --query-embedding-file <dir>` → `run_query_from_vector`: chạy trọn một arm **không nạp text tower nào**. Ràng buộc do code áp:

- batch only (bắt buộc `--queries-file`);
- `require_space` khớp corpus, `require_covers` đủ query id, `require_source` khớp sha256 file query;
- `--query-chunking` bị bỏ qua kèm NOTE (producer đã pool sẵn); `--translate` bị **từ chối thẳng** vì nó sẽ nạp NMT — đúng chi phí mà mode này sinh ra để tránh.

Giới hạn cần biết: **hot service KHÔNG tiêu thụ query embeddings** — `load_query_embeddings` chỉ có consumer là `scripts/aic_search.py`. Đường precompute là CLI-only.

---

## 13. External Data and Configuration

### 13.1 Thứ nằm trong git vs ngoài git

`.gitignore:9` bỏ nguyên `data/*`; những gì nằm dưới `data/` mà vẫn có trong git đều là **force-add có chủ đích**.

| Loại | Ví dụ | Trong git? |
|---|---|---|
| Code, test, config | `backend/`, `scripts/`, `frontend/`, `pipelines/` | có |
| Query set / GT / manifest | `data/eval/*.jsonl` (35 file tracked) | có (force-add) |
| Artifact B7 blind | `runs/blind_r1/*` (8 file) | có (force-add, 4 file là seal) |
| Evidence hash | `runs/EVIDENCE_SHA256.txt` (540 dòng, 20 dòng chú thích → 520 file được hash) | có |
| Corpus + object index | `data/aic_corpus*/`, `objects.jsonl` | **không** (0 file tracked; hash nằm trong `meta.json` cạnh chúng) |
| Query embeddings | `data/query_embeddings/*` (4 file) | có (force-add), và **nằm trong `EVIDENCE_SHA256.txt`** |
| Keyframe JPEG (~200 GB) | `AIC_KEYFRAME_DIR` | **không** — máy này: `D:/aic_keyframes/keyframes` (873/873 thư mục) |
| Video nguồn (77,3 GB) | `AIC_VIDEO_DIR` | **không** — máy này: `D:/aic_videos/videos/video` (873/873 mp4) |
| HuggingFace model cache | `HF_HOME` | **không** — máy này: `D:/hf-cache` |
| Contact sheet B7 | — | **không** — máy này: `D:/aic_sheets` (321 file) |

`data/keyframes` và `data/videos` (mặc định trong repo) **không tồn tại** ở checkout này — đó là lý do mọi entry point liên quan phải degrade có nói ra: `filmstrip` trả `available: false` kèm `reason`, `keyframe_url` trả chuỗi rỗng, `keyframe_parity` raise `FrameProbeError` **nêu đúng chỗ vừa tìm**. "Degrade trung thực" khác "degrade vĩnh viễn" — bài học B4 ở §8.3.

`video_file()` thử 5 layout thư mục đã thấy trong archive BTC rồi mới `rglob` một lần; `index_videos()` là bản một-lần-quét cho caller hỏi hàng chục id.

### 13.2 Biến môi trường ảnh hưởng kiến trúc

| Biến | Đọc ở | Tác dụng |
|---|---|---|
| `AIC_VIDEO_DIR` | `backend/aic/frames.py` | gốc video nguồn cho filmstrip / parity / GT verify |
| `AIC_KEYFRAME_DIR` | `backend/aic/keyframes.py` | gốc kho keyframe JPEG |
| `AIC_PROVENANCE_KEY` | `backend/aic/provenance.py` | khoá HMAC ký sidecar; không set → `runs/.aic_provenance_key` tự sinh |
| `AIC_OFFICIAL_MANIFEST` | `backend/aic/official.py` | file manifest duy nhất được coi là chính thức |
| `AIC_EXPECTED_QUERIES` | `backend/aic/official.py` | số query manifest phải có (**mặc định 100 = bộ dev nội bộ**, vòng thi thật 25–35) |
| `AIC_OFFICIAL_MANIFEST_SHA256` | `backend/aic/official.py` | ghim nội dung manifest (tuỳ chọn, mặc định tắt) |
| `AIC_OFFICIAL_CORPUS` | `aic_routes.py`, `aic_pack_submission.py` | corpus quyết định "frame nào là mapped" |
| `AIC_WARMUP` | `backend/aic_app.py` | `0` = nạp lười |
| `AIC_CORS_ORIGINS` | `backend/aic_app.py` | mặc định `localhost:5173` |
| `AIC_OFFLINE` | `backend/utils/translation_rules.py` | chặn resolver dịch external (legacy path) |
| `HF_HOME`, `HF_HUB_OFFLINE`, `TRANSFORMERS_OFFLINE` | transformers | nguồn weights offline |
| `VITE_AIC_API_BASE_URL` | `frontend/src/aic/api.ts` | base URL API AIC (mặc định `:8010`) |

`load_official_config` xử lý biến rỗng như "chưa cấu hình" chứ không phải "cấu hình thành rỗng", và ném `RuntimeError` nêu tên biến + ví dụ hợp lệ thay vì traceback từ `int()` — vì lỗi này xảy ra lúc process khởi động, đúng lúc nó lẽ ra phải trả lời `/health`.

`scripts/aic_env_check.py` là cổng buổi sáng thi: hỏi máy thay vì bắt người đọc prose, đối chiếu **số dòng manifest đếm được** với `AIC_EXPECTED_QUERIES`, kiểm dung lượng đĩa, video root, map-keyframes, cache HF. Nó **không** tự kiểm offline model — việc đó là `aic_warm_cache.py --check`, thứ thực sự nạp từng tower với `HF_HUB_OFFLINE=1`.

---

## 14. Validation and Safety Gates

Chỉ liệt kê cổng có tính **kiến trúc** (ranh giới an toàn), không liệt kê test case.

| Cổng | Ở đâu | Hành vi khi trượt |
|---|---|---|
| Corpus schema + SHA-256 | `corpus.load_corpus` | fail-closed |
| Object index SHA-256 | `objects.ObjectIndex.load` | fail-closed |
| Query-embedding: schema v2 + features hash + bundle hash + space + coverage + source hash | `query_embeddings.load_query_embeddings` | `QueryEmbeddingError` |
| Encoder ↔ corpus embed space | `service.build_encoder` | `SystemExit` (cả KIS lẫn TRAKE) |
| Raw VI vào tower English-only | `service.require_vietnamese_capable` | `SystemExit` |
| Mapped-only mặc định | `densify.MAPPED_ONLY_DENSITY_PLAN` | cần cờ + in cảnh báo mới nội suy |
| Frame provenance (mapped/decoded/synthetic) | `provenance.classify_frame` | là AND-term của `upload_ready` ở **cả** API và CLI packer |
| Sidecar ký HMAC | `provenance.load_signed_log` | `ProvenanceError`; v1 không ký bị từ chối |
| Snapshot identity | `snapshot.matches_identity` | HTTP 422 |
| Manifest identity (path + count + [sha]) | `official.is_official_manifest` | 422 / exit 2 |
| Coverage đầy đủ | `/export`, `aic_pack_submission --allow-partial` | `upload_ready=false` / exit 2 |
| TRAKE cardinality khớp `n_events` | `aic_models`, `/export` | 422 |
| Q&A answer rỗng | `aic_apply_answers`, `exportGate`, official adapter | fail / chặn export |
| Atomic write | `atomic_io`, `fusion.fuse`, `query_embeddings.save` | không để lại file ghi dở |
| Console UTF-8 | `console.ensure_utf8_console` | gọi trước mọi `print()` — nhưng **chỉ 13/30 CLI** gọi; `aic_trake.py`, `aic_fuse.py`, `aic_apply_answers.py` **không** (xem §16.12) |

**CI** (`.github/workflows/ci.yml`, 5 job):

1. `Lint & Type Check` — `ruff check` **và** `ruff format --check` trên `backend/ scripts/ pipelines/ tests/`;
2. `AIC Unit Tests` — `pytest tests/test_aic_*.py tests/test_submission_path_guard.py`;
3. `AIC Operator UI` — `tsc -b`, eslint, vitest;
4. `AIC Evidence Tree Integrity` — `sha256sum -c runs/EVIDENCE_SHA256.txt` (520 file được hash); **mọi file đã hash mà bị sửa phải cập nhật hash trong cùng commit**, và chạy `sha256sum -c` tại chỗ trước khi push chứ không đợi CI;
5. `Smoke Test` — `compileall`, `init_db --demo`, API smoke (đường generic).

---

## 15. Current vs Legacy / Experimental Paths

### 15.1 Phân loại

| Phân loại | Thành phần |
|---|---|
| **CURRENT PRODUCTION** | `backend/aic/service.py`, `retrieval/slots/densify/fusion/corpus/encoder/query_lang/translate`, `backend/api/aic_routes.py` + `aic_app.py`, `frontend/src/aic/*`, `backend/aic/{provenance,frames,keyframes,official,submission,snapshot}.py`, `scripts/{aic_search,aic_trake,aic_fuse,aic_eval,aic_apply_answers,aic_pack_submission,validate_submission,aic_env_check,aic_warm_cache}.py` |
| **SUPPORTED ALTERNATIVE** | CLI cold-run (thay hot service); precomputed-vector mode; `aic_precompute_queries.py`/`aic_verify_precompute.py`; `packFile.ts` (chuyển pack giữa operator) |
| **EXPERIMENTAL / OPT-IN** | TRAKE `--stage1-fusion rrf`, `--stage1-metadata-weight`, `--hedge-videos >2` + `--min-slots-per-video`, `--ranking expected_gain`; `--density >1` / `--density-plan` khác `1,1,1,1,1`; `--query-chunking` ở arm1/arm2; `aic_shorten_queries.py`; `--matcher provisional` |
| **EVAL / ANNOTATION TOOLING** | `aic_gt_blind.py`, `aic_gt_verify.py`, `aic_gt_variants.py`, `aic_eval_matrix.py`, `aic_make_gt.py`, `aic_import_btc_real.py`, `aic_btc_real_triage.py`, `aic_triage_sheet.py`, `aic_contact_sheet.py`, `aic_frame_probe.py`, `aic_provenance_probe.py`, `aic_service_bench.py`, `aic_corpus_report.py` |
| **OFFLINE PREP** | `pipelines/build_aic_corpus.py`, `build_aic_objects.py`, `embed_aic_keyframes.py`, `aic_reshot_corpus.py`, `aic_translate_queries.py`, `aic_translate_btc_real.py`, `aic_download_videos.py` |
| **LEGACY** | `backend/app.py` + `backend/api/routes.py` + `backend/search/*` + `backend/services/*` + `backend/database/*`; `frontend/src/App.tsx` và components generic; `pipelines/` OCR/ASR/object + `build_text_index*`; `configs/fusion_weights.w4.json` |

### 15.2 Claim của bản 2026-08-09 nay đã SAI — đã gỡ khỏi tài liệu này

| Claim cũ | Thực tế tại HEAD |
|---|---|
| "Frontend/FastAPI không gọi `backend/aic`" | `backend/api/aic_routes.py` + `backend/aic_app.py` + `frontend/src/aic/` tồn tại; UI operator AIC ở `/aic` |
| "Không có operator UI cho AIC ranked top-100" | có, kèm frame picking, Q&A, TRAKE, export, verdict |
| "Q&A/TRAKE chủ yếu `CODE-ONLY`" | cả hai có đường operator end-to-end; thiếu là **GT**, không phải đường chạy |
| "TRAKE hard-code `ClipTextEncoder`, bypass embed-space guard" | dùng `build_encoder`, có `--encoder`, guard bật; service default là **arm2 so400m** |
| "TRAKE raw VI chỉ cảnh báo rồi vẫn encode" | `require_vietnamese_capable` nay **raise** |
| "Không có loader/CLI cho precomputed query embedding `.npy`" | có schema v2 + producer + consumer + 2 artifact đã ship |
| "so400m corpus và reshot corpus missing" | cả hai có mặt, hash trong `meta.json` |
| "`objects.meta.json` missing → arm1 fail-closed" | có mặt (168 470 rows, sha `67d17af8…`) |
| "Fusion chỉ `aic_fuse.py`, ghi file không atomic" | lõi ở `backend/aic/fusion.py`, ghi atomic, có `rrf_detailed` trả provenance per-arm |
| "Cấu hình mặc định = 0,5040 ba arm không chunking" | mặc định nay bật `mean` ở arm3 |
| "Packer chỉ warning khi thiếu query → subset ZIP có thể VALID/exit 0" | thiếu query → `exit 2` trừ khi `--allow-partial`; và `upload_ready` còn cần coverage + manifest identity + provenance |
| "`official_zip` exit 0 là đủ để xác nhận" | không; `upload_ready` là AND của toàn bộ cổng ở §10.2, và tên file đi theo verdict |
| "decoded provenance quyết bằng span / bằng cờ client" | quyết bằng `DECODE_LEDGER` server tự chứng thực, per-frame, sidecar ký HMAC |
| "B4 keyframe parity BLOCKED_EXTERNAL vì không có ảnh" | ảnh có trên máy; cổng đã sửa để đo thật và kết quả là **FAIL** (§8.3) |
| "Translation live `--translate` là đường mặc định/lẫn lộn" | service ưu tiên typed → cache → NMT opt-in; VinAI có module riêng `backend/aic/translate.py` |
| "474 passed" | 859 passed, 1 skipped, 339 subtests (chạy lại tại HEAD này) |

### 15.3 Claim của bản cũ vẫn ĐÚNG tại HEAD

- Generic W1–W4 và AIC **không có call path** vào nhau; `/api/search` là legacy đối với đường thi.
- AIC retrieval **không dùng FAISS** — brute-force cosine NumPy trên `features.npy`.
- AIC retrieval **không tiêu thụ OCR/ASR/caption/VLM/query-parser**. "OCR query" trong bộ dev chỉ là nhãn nội dung.
- `pipelines/build_aic_corpus.py --manifest` **vẫn không truyền** `--embed-space`/`--model-name` vào `build_corpus_from_manifest` → build multi-batch so400m qua manifest mode sẽ bị gán nhãn legacy CLIP. Batch 2 chưa an toàn trên đường đó.
- Layout `submission/query-<N>-<type>.csv` suy từ AIC 2025; 2026 chưa xác nhận.
- Corpus CLIP `meta.json` thiếu `embed_space`/`model_name`/batch provenance → loader gán legacy `openai-clip-vit-b32`.

---

## 16. Known Architectural Limitations

Chỉ những giới hạn **ảnh hưởng cách hiểu kiến trúc**. Sổ blocker đầy đủ: [`Problem.md`](Problem.md); trạng thái theo phiên: [`Plan32GB_5Tasks_Working_State.md`](Plan32GB_5Tasks_Working_State.md).

1. **TRAKE không có GT thật (B1/B2).** Mọi tham số stage 1 — `stage1_videos`, prior weight, RRF k/vision weight, hedge, slot budget — đều `UNVALIDATED`. Các con số so sánh tồn tại chỉ trên **n = 2** query có video đã biết. Đây là lý do RRF và metadata prior mặc định **TẮT**: bật mặc định là tuning trên n=2.
2. **TRAKE stage 1 vẫn PARTIAL (B3).** Ở cấu hình mặc định stage 1 thuần thị giác; `context_vi` — tín hiệu mạnh nhất đo được cho `r1q18` — chỉ được đọc khi bật RRF, tức **mặc định bị vứt đi**. Không cấu hình nào đưa `r1q18` vào top-2.
3. **Keyframe parity FAIL (B4)** với nguyên nhân ở dữ liệu BTC (`floor(pts_time × fps)`, 16,8% dòng lệch). **Quy ước `frame_id` không đổi.** Có mất điểm hay không phụ thuộc BTC chấm theo cột `frame_idx` hay theo thời gian → cần Leader hỏi BTC.
4. **BTC scorer frame convention chưa xác nhận** → hệ quả kép: `frame_id` hợp lệ là gì (Q-05, quyết định mapped-only), và độ rộng `[s,e]` thật là bao nhiêu (Q-01, quyết định vì sao `aic_eval_matrix` bắt buộc thắng ở `w0.4`).
5. **Coverage GT BTC-real còn mỏng (B6).** 12 hàng KIS, và chúng được tìm bằng cách xuất phát từ chính rank-1 của engine → thiên lệch neo. GT mù có đúng 6 hàng. **18 `negative_verified` của B7 không được biến thành GT giả.**
6. **Q&A chưa có matcher parity.** `exact` là mặc định, `provisional` là nội bộ; matcher chính thức chưa biết.
7. **Định dạng nộp 2026 chưa xác nhận** — adapter dựa AIC 2025 Bảng A. `AIC_EXPECTED_QUERIES` mặc định 100 là bộ dev nội bộ, **không phải** cỡ vòng thi thật (2025 đo được 25/30/35 tăng dần theo đợt).
8. **Batch 2 chưa có**, và manifest mode của corpus builder còn lỗ provenance embed-space (§15.3).
9. **Phụ thuộc dữ liệu ngoài git.** Không có video → không filmstrip, không frame-exact, không parity, không GT verify. Không có keyframe → review chạy trên YouTube deep link (`media-info.watch_url` + `pts_time`) thay vì ảnh.
10. **Hot service không dùng precomputed query embeddings** — mode máy yếu chỉ có ở CLI.
11. **Chi phí NMT ~11,5 s/query trên CPU** khiến live translation không thể là mặc định tương tác; kiến trúc buộc precompute hoặc gõ tay.
12. **Lớp console UTF-8 không phủ hết CLI.** `scripts/aic_trake.py` — CLI của một trong ba task chính thức, và là đường fallback khi UI chết — **không** gọi `ensure_utf8_console()`, trong khi help text của nó chứa tiếng Việt. Trên console Windows mặc định (cp1252) `py scripts\aic_trake.py --help` chết bằng `UnicodeEncodeError`, và cùng cơ chế đó đe doạ dòng `skipping malformed entry` khi in lại một entry query tiếng Việt. `aic_fuse.py` và `aic_apply_answers.py` cũng không gọi. Cách chạy an toàn hiện nay: đặt `$env:PYTHONUTF8="1"` trước mọi lệnh AIC. Đây là **lỗi code đã phát hiện, chưa sửa** trong phạm vi tài liệu này.

---

## 17. Key File Map

| Thành phần | File chính | Trách nhiệm |
|---|---|---|
| **Lõi retrieval (dùng chung CLI+API)** | `backend/aic/service.py` | `ArmSpec`/`DEFAULT_ARMS`, `AicSearchService` (hot corpora/tower/cache), `run_query`, `build_encoder`, guard ngôn ngữ, `search()`, `trake_search()` |
| Vector search + boost | `backend/aic/retrieval.py` | cosine toàn corpus, BM25 metadata 0.05, object 0.03, chunk max-pool |
| Slot 100 ô | `backend/aic/slots.py`, `densify.py` | tier (1,4,15,30,50) suy từ `RANK_THRESHOLDS`, đa dạng shot, mapped-only mặc định |
| Fusion | `backend/aic/fusion.py` (CLI: `scripts/aic_fuse.py`) | RRF k=3, `FusedItem` mang provenance per-arm, ghi atomic |
| Corpus | `backend/aic/corpus.py`, `keyframe_map.py`, `media_info.py`, `objects.py`, `lexical.py` | schema v2 + hash gate, cầu `n↔frame_idx`, BM25 store, object index |
| Encoder / ngôn ngữ | `backend/aic/encoder.py`, `query_lang.py`, `query_chunk.py`, `translate.py` | CLIP/multilingual/SigLIP2 tower, tách kênh vector/lexical, chunking, VinAI vi2en |
| Query embeddings | `backend/aic/query_embeddings.py`; `scripts/aic_precompute_queries.py`, `aic_verify_precompute.py` | schema v2 + bundle hash; producer; QA đối chiếu encoder thật |
| **TRAKE** | `scripts/aic_trake.py`, `backend/aic/trake.py` | DP hai giai đoạn, prior/RRF stage 1 (opt-in), hedge + slot budget, `depth_plan`, ranking Hamming |
| **Frame thật + parity** | `backend/aic/frames.py`, `keyframes.py`; `scripts/aic_frame_probe.py`, `aic_contact_sheet.py` | decode theo `frame_idx` (fps từ map-keyframes), filmstrip + cache, `keyframe_parity`, env root |
| **Provenance** | `backend/aic/provenance.py`; `scripts/aic_provenance_probe.py` | `classify_frame`, `DECODE_LEDGER`, sidecar ký HMAC v2 |
| **Submission** | `backend/aic/submission.py`, `official.py`; `scripts/aic_pack_submission.py` | adapter ranked/official, tên zip theo verdict, manifest identity |
| **Validator** | `scripts/validate_submission.py` | 3 format; `--prequal`, `--mapped-only`, `--allow-decoded-frames`, `--query-manifest` |
| **API** | `backend/api/aic_routes.py`, `aic_models.py`, `backend/aic_app.py` | `/api/aic/*`, pydantic contract + cardinality/pick guard, app tách riêng |
| Ràng buộc ranking↔query | `backend/aic/snapshot.py` | `snapshot_id` hai nửa identity/context |
| **Operator UI** | `frontend/src/aic/AicOperatorApp.tsx`, `api.ts`, `types.ts`, `exportGate.ts`, `framePick.ts`, `packFile.ts`, `reviewedStore.ts`, `useOperatorRanking.ts`, `components/{FrameReviewPanel,SlotRow}.tsx` | màn hình operator, cổng export thuần hàm, chọn frame decode, pack liên operator |
| **Scoring** | `backend/aic/scoring.py`; `scripts/aic_eval.py`, `aic_eval_matrix.py` | công thức KIS/Q&A/TRAKE + R@k/Final; evaluator; ma trận biến thể + luật `w0.4` |
| **GT tooling** | `scripts/aic_gt_blind.py`, `aic_gt_verify.py`, `aic_gt_variants.py`, `aic_make_gt.py`, `aic_import_btc_real.py`, `aic_btc_real_triage.py` | pool mù + seal + score, tái dựng timestamp từ video, biến thể anti-bias, nhập đề thật |
| Cổng môi trường | `scripts/aic_env_check.py`, `aic_warm_cache.py` | kiểm buổi sáng thi; nạp/kiểm cache HF offline |
| **LEGACY generic** | `backend/app.py`, `backend/api/routes.py`, `backend/search/*`, `backend/services/*`, `backend/database/*`, `frontend/src/App.tsx`, `pipelines/` OCR/ASR/object | demo W1–W4, không nằm trên đường thi |

---

## Phụ lục — cách kiểm lại tài liệu này

```powershell
$py = ".\.venv\Scripts\python.exe"
$env:PYTHONUTF8 = "1"   # bắt buộc: aic_trake.py --help chết trên cp1252 (§16.12)

# arm mặc định thật sự là gì
& $py -c "from backend.aic.service import DEFAULT_ARMS, DEFAULT_TRAKE_ARM; [print(a) for a in DEFAULT_ARMS]; print('trake arm:', DEFAULT_TRAKE_ARM)"

# hằng số fusion
& $py -c "from backend.aic.fusion import DEFAULT_RRF_K, DEFAULT_TOP; print(DEFAULT_RRF_K, DEFAULT_TOP)"

# mapped-only mặc định
& $py -c "from backend.aic.densify import MAPPED_ONLY_DENSITY_PLAN; print(MAPPED_ONLY_DENSITY_PLAN)"

# default TRAKE stage-1 fusion là additive, không phải rrf
& $py scripts\aic_trake.py --help | Select-String "stage1-fusion" -Context 0,3

# corpus thật + hash
& $py -c "from backend.aic.corpus import load_corpus; c=load_corpus('data/aic_corpus_so400m_reshot'); print(len(c.rows), c.dim, c.embed_space)"

# toàn bộ cổng
& $py -m pytest -q
```
