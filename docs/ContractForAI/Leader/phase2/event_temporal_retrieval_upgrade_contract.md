# 📜 CONTRACT — NÂNG CẤP V-MARS: EVENT / TEMPORAL / ACTION RETRIEVAL

> **Loại contract:** Planning / Architecture Upgrade (cross-role, multi-phase)
> **Role khởi tạo:** Leader / System Architect (reviewer cross-role)
> **Phase mục tiêu:** Tier 0 = overlay Phase 1 (W3–W4); Tier 1 = Phase 2, **bắt đầu W5**, commit đầy đủ gated theo đề BTC 25/6
> **Trạng thái:** ✅ **Tier 0 APPROVED** (overlay Phase 1, no-code-in-this-contract) · ⏸️ **Tier 1 GATED** (bắt đầu W5, chờ đề 25/6)
> **Ngày tạo:** 2026-05-29 · **Cập nhật:** 2026-05-30 (chốt tiering)
> **Nhánh dự kiến:** Tier 0 theo nhánh tuần tương ứng (W3/W4); Tier 1 `feature/W5-leader-event-temporal-retrieval-spike`

---

## 🧭 QUYẾT ĐỊNH ĐÃ CHỐT (2026-05-30)

Bối cảnh đề dự kiến: ~**15 câu tĩnh : 5 câu động / 20**, thi **truyền thống (human-in-the-loop)** là chính.

| | Nội dung | Khi nào | Trạng thái |
|---|---|---|---|
| **Tier 0** | Clip-level VLM rerank (M11), temporal browse UI (M12), dense motion sampling (M01) | **Phase 1, W3–W4** (overlay, không tạo module mới) | ✅ Chốt làm |
| **Tier 1** | M14 tracking, M15 event detection, M16 sequence search + nâng cấp M08/M10/M13 | **Phase 2, bắt đầu W5**; commit đầy đủ chỉ khi đề 25/6 thỏa tiêu chí kích hoạt | ⏸️ Gated |

**Hệ quả:** **W1, W2 KHÔNG bị ảnh hưởng.** W1–W4 giữ nguyên khung roadmap, W3/W4 chỉ đầy hơn chút vì Tier 0. Tier 1 không đụng Phase 1.
Single source of truth cho tiering: `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal".

---

## 0. TÓM TẮT ĐIỀU HÀNH (TL;DR)

V-MARS tới W4 là **search engine KIS frame-tĩnh**: CLIP/SigLIP + OCR + ASR + object presence/count + RRF + VLM rerank trên *ảnh đơn*. Lớp truy vấn mục tiêu (NL-based Traffic/Soccer **Event** Recognition — xem `docs/notes` / ảnh đề xuất) là **động**: chuỗi sự kiện theo thời gian + hành động + quan hệ liên-vật + nhân quả/luật. Pipeline hiện tại **không có** nhận diện chuyển động, tracking, và temporal grounding → precision trên đúng *sự kiện* sẽ thấp.

Contract này lên kế hoạch bổ sung **3 module mới** + **5 nâng cấp module cũ** + **2 index/schema mới**, theo kiến trúc **offline-heavy / online-light** để đạt đồng thời **chính xác** và **nhanh**.

**Insight kỹ thuật cốt lõi (quyết định cả accuracy lẫn speed):**
> Phần lớn "hành động giao thông" (dừng, vượt, chuyển làn, quay đầu, rẽ) có thể suy ra **bằng hình học từ quỹ đạo tracking** — RẺ, NHANH, KHÔNG cần train model. Chỉ phần *nhân quả/ngữ nghĩa* khó (nhường người đi bộ, trái phép, gây ùn tắc) mới cần **VLM chấm trên clip**. Bóng đá khó hơn → cần action model hoặc VLM clip, đánh dấu rủi ro cao hơn.

---

## 1. PHẠM VI & PHI PHẠM VI

### 1.1. Trong phạm vi (IN SCOPE)
- Thiết kế **kiến trúc + data schema + index + API** cho event/temporal/action retrieval.
- Đề xuất pipeline offline mới: **tracking → motion primitives → event detection → event index**.
- Đề xuất pipeline online mới: **decompose query thành chuỗi sự kiện có thứ tự → retrieve theo từng sub-event → verify thứ tự/instance → rerank clip-level**.
- Nâng cấp M01/M08/M10/M11/M13 để bám luồng mới.
- Kế hoạch benchmark, gate approve model ngoài stack, phân bổ theo tuần và theo role.

### 1.2. NGOÀI phạm vi (OUT OF SCOPE — contract này KHÔNG làm)
- ❌ **Không sinh code** trong contract này (Bước 2 VibeCode).
- ❌ **Không train/fine-tune** model mới (giữ nguyên tắc TechStack "không train").
- ❌ Không đụng `data/raw/`, không overwrite embeddings/FAISS/OCR đã có.
- ❌ Không đổi API envelope `success/data/message/meta` hiện hữu (chỉ *thêm* field/endpoint).
- ❌ Không thay thế luồng KIS hiện tại — luồng event là **nhánh song song**, KIS vẫn là fallback.
- ❌ Không hard-code format BTC; mọi adapter event phải versioned + scope-aware.

---

## 2. PHÂN TÍCH YÊU CẦU TRUY VẤN → NĂNG LỰC CẦN CÓ

Bảng ánh xạ từng *bản chất* truy vấn trong đề xuất → năng lực kỹ thuật → module phụ trách.

| Mã | Bản chất truy vấn (ví dụ) | Năng lực cần | Module bù |
|---|---|---|---|
| R1 | Object + màu (xe trắng, xe tải, xe máy, người đi bộ) | Detection + color (đã có) | M05 (giữ) |
| R2 | Cảnh/bối cảnh (ngã tư, đường đông, vạch qua đường) | Scene semantic (đã có) | M02 (giữ) |
| R3 | **Hành động chuyển động** (dừng, vượt, chuyển làn, quay đầu, rẽ, giảm tốc, va chạm) | Tracking + motion primitives | **M14, M15 (mới)** |
| R4 | **Thứ tự sự kiện** (A *rồi* B *rồi* C) | Temporal grounding + sequence verify | **M16 (mới)**, M08↑, M10↑ |
| R5 | **Quan hệ liên-vật** (xe trắng vượt xe đen; xe nhường cứu thương) | Multi-track relation | **M14, M15 (mới)** |
| R6 | **Nhân quả / luật** (để nhường người đi bộ; trái phép; gây ùn tắc) | VLM reasoning trên clip | M11↑ (clip-level) |
| R7 | Trả về **segment** đúng sự kiện | Event → start/end time | **M16 (mới)** |
| R8 | Khoảnh khắc nhanh (va chạm) không rơi giữa keyframe | Sampling dày vùng động | M01↑ |
| R9 | **Soccer event** (bàn thắng, phạm lỗi, phạt góc) | Fine-grained sports action | M15 (mới, rủi ro cao) |

---

## 3. KIẾN TRÚC BỔ SUNG (TARGET)

```text
            ┌────────────── OFFLINE (precompute nặng — đảm bảo ONLINE nhanh) ──────────────┐
 video ──►  M01↑ Keyframe + DENSE sampling vùng chuyển động
            M05  Object Detection (giữ)
                  │
                  ▼
            M14  Object Tracking  ── ByteTrack ──► tracklets (track_id, bbox theo thời gian, vận tốc)
                  │
                  ▼
            M15  Event/Action Detection
                 ├─ (A) Motion-primitive engine (HÌNH HỌC, rẻ, không train):
                 │      stop / move / accelerate / decelerate / turn_left / turn_right
                 │      / lane_change / u_turn / overtake(rel 2 track) / yield(rel)
                 └─ (B) Semantic verifier (VLM clip / action model — chỉ cho event khó)
                  │
                  ▼
            M07↑ Indexing  ──►  EVENT INDEX (event_type, actor, patient, t_start, t_end, video_id, track_ids, score)
                                  + TRACK STORE
            └───────────────────────────────────────────────────────────────────────────┘
                                  │
            ┌──────────────────── ONLINE (light: filter → verify → rerank) ───────────────┐
 query ──►  M08↑ Event-aware Query Understanding
                 → EventQueryPlan: [sub_event_1 < sub_event_2 < ...] + actor/patient + scope
                  │
                  ▼
            M16  Temporal Event Grounding & Sequence Search (MỚI)
                 1) Coarse filter: scene(CLIP)+object(M05) → candidate videos/segments
                 2) Per-sub-event lookup trên EVENT INDEX
                 3) Sequence verify: cùng video, đúng thứ tự thời gian, (tuỳ chọn) cùng track_id
                 4) Aggregate → candidate clips + segment time
                  │
                  ▼
            M10↑ Sequence-aware Fusion (cộng điểm thứ tự + độ khít temporal)
                  │
                  ▼
            M11↑ Clip-level VLM Rerank (3–5 frame/clip thay vì 1 ảnh) — chỉ top-K
                  │
                  ▼
            M12 UI (segment player) / M13↑ Agent (sequence tools)
            └───────────────────────────────────────────────────────────────────────────┘
```

---

## 4. MODULE MỚI & NÂNG CẤP — CHI TIẾT

### 4.1. [NEW] M14 — Object Tracking & Tracklets (offline)
- **Mục đích:** Nối object detection per-frame thành **tracklet** có ID xuyên thời gian → nền tảng cho mọi suy luận chuyển động/quan hệ.
- **Công nghệ đề xuất:** **ByteTrack** (chạy trên output YOLOv8 đã có) — ⚠️ *NGOÀI stack đã duyệt → cần approve (mục 8)*. Fallback rẻ hơn: IoU-tracker tự viết (no extra dep).
- **Input:** `data/objects/*.json` (M05) + frame metadata + timestamp.
- **Output (mới):** `data/tracks/<video_id>.json`
  ```json
  {
    "video_id": "v001",
    "tracks": [
      {"track_id": 12, "label": "car", "color": "white",
       "frames": [{"frame_id":"v001_f0100","t":4.0,"bbox":[x,y,w,h]}, ...],
       "velocity_series":[...], "heading_series":[...]}
    ]
  }
  ```
- **Script:** `pipelines/run_tracking.py` (1 script = 1 job).
- **Đặc điểm tốc độ:** offline batch, không ảnh hưởng latency online.

### 4.2. [NEW] M15 — Event / Action Detection (offline)
- **Mục đích:** Sinh **danh sách sự kiện** (đã định thời) cho mỗi video từ tracklets.
- **2 tầng (ưu tiên rẻ trước):**
  - **(A) Motion-primitive engine — KHÔNG train, hình học thuần:**
    | Event | Cách suy ra từ tracklet |
    |---|---|
    | `stop` | vận tốc ~0 trong ≥N frame |
    | `decelerate`/`accelerate` | đạo hàm vận tốc |
    | `turn_left/right`, `u_turn` | thay đổi heading tích luỹ |
    | `lane_change` | dịch chuyển ngang vượt ngưỡng + về lại làn |
    | `overtake` | 2 track cùng label: thứ tự dọc đảo chiều + áp sát |
    | `yield` | track giảm tốc/nhường khi track khác cắt qua |
    | `near_collision` | khoảng cách 2 bbox < ngưỡng + vận tốc cao |
  - **(B) Semantic verifier — chỉ cho event khó/nhân quả (R6, R9):** đưa clip (3–5 frame quanh event) vào **VLM (Qwen2.5-VL — đã trong stack)** hỏi "đây có phải <event> không?". Tuỳ chọn nâng cao: action model (VideoMAEv2/InternVideo2) — ⚠️ *cần approve, rủi ro cao, để sau*.
- **Output (mới):** `data/events/<video_id>.json` (schema mục 5).
- **Script:** `pipelines/run_events.py`.

### 4.3. [NEW] M16 — Temporal Event Grounding & Sequence Search (online)
- **Mục đích:** Biến **EventQueryPlan có thứ tự** thành kết quả segment, có verify thứ tự + instance.
- **Thuật toán (4 bước, mục 3):** coarse filter → per-sub-event lookup → sequence verify → aggregate.
- **Sequence verify rule:** các sub-event phải cùng `video_id`, thời gian tăng dần theo thứ tự query, khoảng cách thời gian ≤ `max_gap`; nếu query ràng buộc cùng chủ thể → cùng `track_id`/cùng `color+label`.
- **Code:** `backend/search/event_search.py`, `backend/search/sequence_verify.py`.
- **Đặc điểm tốc độ:** chỉ truy vấn index + so khớp thứ tự (rẻ); KHÔNG chạy model nặng ở bước này.

### 4.4. [MODIFY] Nâng cấp module cũ
| Module | File | Thay đổi | Ràng buộc |
|---|---|---|---|
| M01↑ | `pipelines/extract_frames.py` | Thêm chế độ **dense sampling** (uniform N fps) trong shot có chuyển động cao, song song scene-cut hiện có | KHÔNG đổi output cũ; chỉ thêm frame mới versioned, không `--force` lên artifact cũ |
| M08↑ | `backend/search/query_parser.py` (mới ở W3) | Thêm output `event_sequence: [{event_type, actor, patient, order}]` + `temporal_constraints` | Giữ nguyên schema KIS cũ; thêm field, không phá |
| M10↑ | `backend/search/fusion.py` | Thêm **sequence-aware scoring**: cộng điểm khít thứ tự + độ sát temporal | Giữ RRF/weighted cũ làm fallback khi `query_type != temporal` |
| M11↑ | `backend/search/rerank.py` | Cho VLM ăn **clip 3–5 frame** thay vì 1 ảnh; prompt hỏi sự kiện/nhân quả | Toggle qua param; mặc định off cho query KIS để không tăng latency |
| M13↑ | `backend/agent/tools.py` | Thêm tool `sequence_search`, `track_query`, `action_filter` | Mọi tool nhận `scope_id`/`video_ids` (rule kiến trúc) |

---

## 5. DATA SCHEMA & INDEX MỚI (đề xuất — cần Leader chốt trước khi code)

### 5.1. Event record (`data/events/<video_id>.json`)
```json
{
  "event_id": "v001_e0007",
  "video_id": "v001",
  "event_type": "overtake",
  "actor":  {"track_id": 12, "label": "car", "color": "white"},
  "patient":{"track_id": 19, "label": "car", "color": "black"},
  "t_start": 12.4, "t_end": 14.1,
  "frame_start": "v001_f0310", "frame_end": "v001_f0352",
  "source": "motion_primitive",   // hoặc "vlm_verified"
  "confidence": 0.82,
  "scope_id": "all"
}
```

### 5.2. Index mới
- **EVENT INDEX:** bảng SQL (`events`) + (tuỳ chọn) FTS trên `event_type/actor/patient` để filter nhanh; có version + `len==count` validation như FAISS hiện tại.
- **TRACK STORE:** `data/tracks/*.json` + bảng `tracks` (track_id, video_id, label, color, t_start, t_end).
- **Quy tắc:** versioned, scope-aware, KHÔNG overwrite; rebuild tạo version mới (giống guard `build_index.py`).

### 5.3. API (thêm, không phá cũ)
| Endpoint | Mục đích |
|---|---|
| `POST /api/search/event` | Nhận query → event sequence search → segment results |
| `GET /api/video/{id}/events?from=&to=` | Liệt kê event trong khoảng (UI segment) |
| (mở rộng) `/api/agent/search` | Agent gọi tool `sequence_search` |

Response vẫn dùng envelope cũ; thêm `data.segments[]` với `t_start/t_end/event_chain[]/evidence`.

---

## 6. CHIẾN LƯỢC "CHÍNH XÁC + NHANH" (NON-NEGOTIABLE)

| Nguyên tắc | Cách thực thi | Lợi ích |
|---|---|---|
| **Offline-heavy** | Tracking + event detection precompute toàn bộ, lưu index | Online không chạy model nặng |
| **Staged retrieval** | Coarse (CLIP+object, ~ms) → event lookup (SQL, ~ms) → sequence verify (~ms) → VLM rerank chỉ top-K | Cắt 99% ứng viên trước khi đụng VLM |
| **Motion-primitive trước VLM** | Hình học rẻ giải quyết phần lớn event giao thông; VLM chỉ cho event nhân quả/khó | Giảm chi phí VLM, tăng tốc |
| **VLM clip chỉ top-K (≤30)** | Reuse M11 budget; batch frames | Giữ latency rerank trong ngân sách W4 (<30s, mục tiêu <10s) |
| **Cache plan & event** | Cache EventQueryPlan + kết quả coarse cho pattern lặp | Thi live nhanh hơn |
| **Fallback KIS** | Nếu không match chuỗi → trả KIS frame tốt nhất + cảnh báo | Không bao giờ trả rỗng khi thi |

**Ngân sách latency mục tiêu (event query, sau warm-up):**
| Giai đoạn | Target |
|---|---|
| Query understanding (M08↑) | < 1s (API) / < 3s (local) |
| Coarse + event lookup + sequence verify (M16) | < 300ms |
| Clip VLM rerank top-K (M11↑) | < 8s (≤30 clip) |
| **Tổng** | **< 10s** (W6) → tune **< 5s** (W8) |

---

## 7. RISK ASSESSMENT (Bước 1 VibeCode)

| # | Rủi ro | Mức | Ảnh hưởng | Phòng tránh |
|---|---|---|---|---|
| K1 | Đề BTC 25/6 **không** theo hướng event (vẫn KIS) → đầu tư phí | Cao | Lãng phí công | **Gate quyết định:** chỉ W5 spike nhỏ; commit đầy đủ SAU 25/6 |
| K2 | Model mới (ByteTrack/VideoMAE) ngoài stack đã duyệt | Cao | Vi phạm Strict Ecosystem | Mục 8: xin approve + ablation; có fallback IoU-tracker no-dep |
| K3 | Tracking sai ID khi đông đúc/che khuất → event sai | Cao | Precision giảm | Dùng motion-primitive + VLM verify 2 tầng; confidence threshold |
| K4 | Motion-primitive heuristic giòn (ngưỡng phụ thuộc góc camera) | TB | False event | Tune theo sample; VLM verify cho event quan trọng; log để hiệu chỉnh |
| K5 | VLM clip rerank làm latency vượt ngân sách thi | Cao | Chậm khi thi | Chỉ top-K, batch, toggle off cho KIS, đo p95 |
| K6 | Dense sampling tăng số frame → phình embedding/index/GPU | TB | Tốn storage/giờ | Chỉ dense ở shot động; versioned; đo trước khi full-run |
| K7 | Soccer event khó hơn nhiều traffic | Cao | Accuracy thấp | Tách phase riêng; ưu tiên traffic trước; soccer = stretch goal |
| K8 | Schema event drift giữa các role | TB | DB/API/UI mismatch | Leader chốt schema mục 5 TRƯỚC khi bất kỳ role code |
| K9 | Phá baseline KIS/FAISS/OCR đang chạy | Cao | Regression | Nhánh song song; KHÔNG sửa luồng KIS; benchmark so sánh trước/sau |

---

## 8. GATE APPROVE MODEL/PACKAGE NGOÀI STACK

Theo VibeCode Bước 4.1 ("cấm import lậu"). Các thành phần sau **cần User approve riêng** kèm benchmark/ablation:

| Thành phần | Trạng thái | Lý do | Fallback nếu KHÔNG approve |
|---|---|---|---|
| `ByteTrack` (hoặc `supervision`/`boxmot`) | ⏳ Chờ approve | Tracking chất lượng | IoU-tracker tự viết (chỉ numpy, no dep) |
| `VideoMAEv2` / `InternVideo2` action model | ⏳ Chờ approve (P2, có thể bỏ) | Soccer/action khó | VLM clip-level (Qwen2.5-VL — đã duyệt) làm proxy |
| Bổ sung `requirements.txt` | ⏳ Chờ approve | — | Giữ tối thiểu; ưu tiên reuse stack đã có |

> Mọi event semantic ưu tiên dùng **Qwen2.5-VL (đã trong TechStack)** → giảm số dependency mới cần approve. Đường base hoàn toàn không-cần-approve: **YOLOv8(có) + IoU-tracker(tự viết) + motion-primitive(tự viết) + Qwen2.5-VL(có)**.

---

## 9. KẾ HOẠCH THEO TUẦN & ROLE (đề xuất, gắn vào Phase 2)

| Tuần | Mục tiêu | Role chính | Output / DoD |
|---|---|---|---|
| **W5 (spike)** | Chứng minh khả thi trên *1 video traffic mẫu* | Multimedia + Leader | IoU-tracker + 3 motion-primitive (stop/turn/lane_change) chạy được; demo event JSON; quyết định go/no-go |
| **W6** | Pipeline event offline + index + event_search online (traffic) | Multimedia, Retrieval, Leader | `run_tracking.py`, `run_events.py`, EVENT INDEX, `/api/search/event` trả segment cho 4 query mẫu traffic |
| **W7** | Sequence verify + M08 event decompose + sequence-aware fusion | LLM, Retrieval | Query "dừng đèn đỏ→vượt→rẽ trái" trả đúng segment có thứ tự; benchmark event-set |
| **W8** | Clip VLM rerank + UI segment player + agent tools + tune latency | LLM, UI, Leader | p@5 event ≥ target; latency < 10s; experiment_log có số liệu |
| **(sau)** | Soccer event (stretch) | All | Đánh giá riêng, model approve nếu cần |

> ⚠️ Tất cả phụ thuộc **gate 25/6**: nếu đề không phải event → dừng ở W5 spike, giữ làm "suggest mode".

---

## 10. DEPENDENCIES (Bước 1 VibeCode)

- **Cần có trước:** W3 done (M05 object output `data/objects/*.json`, M08 query_parser, M04 timestamp), M01 metadata timestamp float (đã có), Qwen2.5-VL khả dụng (W4 M11).
- **Chờ từ người khác:**
  - Multimedia → `data/tracks`, `data/events` (M14/M15).
  - Retrieval → `event_search.py`, EVENT INDEX build.
  - LLM → event decomposition trong query_parser, clip rerank prompt.
  - UI → segment player + event timeline.
  - Leader → chốt schema (mục 5), benchmark event-set, gate approve (mục 8).
- **Chặn người khác nếu trễ:** schema event (mục 5) chặn toàn bộ → Leader phải chốt đầu tiên.

---

## 11. BENCHMARK & DoD (Bước 6 VibeCode)

- **Tạo event query-set mới:** tối thiểu 20 query traffic theo đúng dạng ảnh (chuỗi + phức hợp), có ground-truth segment, lưu `data/eval/event_queries.jsonl` (KHÔNG trộn với `queries.jsonl` KIS).
- **Metric:** segment-level p@5, **tIoU** (temporal IoU giữa segment trả về và ground truth), sequence-order accuracy, latency p50/p95.
- **Gate merge:** không merge nếu p@5 event < baseline coarse-only mà không có lý do; ghi `experiment_log.md`.

| DoD cuối Phase 2 (event) | Target |
|---|---|
| Event query-set 20+ có ground truth | ✅ bắt buộc |
| `/api/search/event` trả segment + event_chain + evidence | ✅ |
| Sequence verify đúng thứ tự ≥ 70% | 🎯 |
| Segment p@5 ≥ 0.4 (traffic) | 🎯 |
| Latency event query < 10s (p95) | 🎯 |
| Không regression baseline KIS (p@10 W4 giữ nguyên) | ✅ bắt buộc |
| Soccer | ⚪ stretch, đánh giá riêng |

---

## 12. CODE SKELETON MÔ PHỎNG (Bước 2 VibeCode — pseudo, CHƯA implement)

```python
# pipelines/run_tracking.py  (M14)
def track_video(objects_json, frame_meta) -> dict:
    # IoU/ByteTrack: nối detection theo frame → tracklets + velocity/heading series
    ...

# pipelines/run_events.py  (M15)
def detect_events(tracks) -> list[Event]:
    events = motion_primitive_events(tracks)        # (A) hình học, rẻ
    for e in events:
        if e.type in HARD_EVENTS:                   # (B) chỉ event khó
            e = vlm_clip_verify(e, clip_frames(e))  # Qwen2.5-VL
    return [e for e in events if e.confidence >= TH]

# backend/search/event_search.py  (M16)
async def event_sequence_search(plan: EventQueryPlan, scope) -> list[Segment]:
    cand = await coarse_filter(plan, scope)                 # CLIP+object, ms
    per = [lookup_event_index(se, cand, scope) for se in plan.event_sequence]
    seqs = verify_sequence(per, plan.temporal_constraints)  # cùng video, đúng thứ tự
    return aggregate_segments(seqs)

# backend/search/rerank.py  (M11↑)
def vlm_rerank_clip(segments, query, k=30):
    # đưa 3-5 frame/clip vào VLM, hỏi sự kiện/nhân quả; chỉ top-K
    ...
```

---

## 13. CHECKLIST PLAN — FILE TÁC ĐỘNG

**[NEW]**
- `pipelines/run_tracking.py` (M14)
- `pipelines/run_events.py` (M15)
- `backend/search/event_search.py`, `backend/search/sequence_verify.py` (M16)
- `data/tracks/*`, `data/events/*` (artifact, gitignored)
- `data/eval/event_queries.jsonl` (benchmark)
- `docs/Modules/2.OnlineLayer/M16_EventTemporalSearch.md`, `docs/Modules/1.OfflineLayer/M14_Tracking.md`, `M15_EventDetection.md` (doc module mới)

**[MODIFY]**
- `pipelines/extract_frames.py` (dense sampling, additive)
- `backend/search/query_parser.py` (event decomposition, additive field)
- `backend/search/fusion.py` (sequence-aware scoring, fallback giữ)
- `backend/search/rerank.py` (clip-level, toggle)
- `backend/agent/tools.py` (3 tool mới)
- `backend/api/routes.py` + `backend/api/models.py` (endpoint + field mới, không phá envelope)
- `backend/database/schema.sql` (bảng `tracks`, `events` — cần contract schema approve)
- `docs/Architecture/api_contract.md`, `architecture_overview.md`, `ModuleOverview.md`, `MasterRoadMap.md` (đồng bộ docs)

---

## 14. TRẠNG THÁI APPROVE & BƯỚC TIẾP THEO

### ✅ Đã chốt (2026-05-30)
1. **Tier 0 = APPROVED**, làm overlay Phase 1 (W3–W4). Vẫn theo VibeCode: mỗi hạng mục Tier 0 khi code phải có contract con theo role (M11 LLM, M12 UI, M01 Multimedia) + benchmark, **không sinh code từ contract planning này**.
2. **Tier 1 = bắt đầu W5** (spike đường base no-dep: IoU-tracker + motion-primitive + Qwen2.5-VL — KHÔNG cần approve dep mới). Commit đầy đủ **gated** theo đề 25/6.
3. **Ưu tiên: traffic trước, soccer = stretch** (đánh giá riêng).

### ⏸️ Còn chờ (quyết SAU đề BTC 25/6)
1. **Bấm nút Tier 1 đầy đủ?** theo tiêu chí kích hoạt (mục 9 / MasterRoadMap): câu động > 25%, hoặc thi auto, hoặc không cho human-browse, hoặc partial-credit lớn.
2. **Approve model ngoài stack** (mục 8): ByteTrack / action model — chỉ khi đường base no-dep không đủ; kèm ablation.
3. **Chốt schema event (mục 5)** — Leader xác nhận trước khi bất kỳ role code Tier 1.

> Khi triển khai: tách contract con theo role (Tier 0 ở W3/W4; Tier 1 Multimedia M14/M15, Retrieval M16, LLM M08↑, UI segment ở W5+) — mỗi contract ≤ một nhóm micro-task, đúng luật 200 dòng khi code.
