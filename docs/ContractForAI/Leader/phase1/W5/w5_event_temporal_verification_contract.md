# 📜 CONTRACT: W5 — Event/Temporal Retrieval — Independent Verification & W5 Decision (Umbrella)

> **Loại contract:** Verification + Planning / Architecture (cross-role, umbrella — bản này (C1) + **5 contract con** C2–C6)
> **Role:** Leader / System Architect (reviewer cross-role, READ-ONLY khi verify)
> **Phase/Week:** Phase 1 → **W5**
> **Base:** `develop` @ `17927c5` (snapshot review) · **Branch (đề xuất):** `feature/W5-leader-event-temporal-retrieval-spike` (base `develop`)
> **Nguồn:** Independent full-system verification (READ-ONLY) ngày **2026-06-24** — kiểm chứng code tree + `database_schema.md` + data tree + contract Tier 0/Tier 1, KHÔNG đọc summary rồi đồng ý.
> **Trạng thái:** ⏳ **CHỜ APPROVE** — Leader (người) ký §10 + chọn quyết định §7. Agent KHÔNG tự ký APPROVED. **Chưa duyệt = chưa sinh code.**
> **Liên quan:** `event_temporal_retrieval_upgrade_contract.md` (phase2, gốc Tier 1), `leader_w5_system_review_fix_contract.md` (APPROVED), `leader_w5_query_type_channel_routing_contract.md` (PENDING), `leader_w5_aic_dataset_ingestion_contract.md` (PENDING), `MasterRoadMap.md` §"Nâng cấp Event/Temporal".

---

## 0. Tóm tắt điều hành (verdict)

**Nhận định "V-MARS tới W5 vẫn là search engine KIS frame-tĩnh, chưa có motion/event/sequence" = MOSTLY TRUE** (xác minh bằng artifact thật, không phải summary).

- ✅ **Đúng ở phần thiếu năng lực động:** không tracking, không event/action detection có timestamp, không sequence verify A→B→C, không temporal grounding.
- ⚠️ **Underclaim:** "Tier 1 chưa code **đầy đủ**" → thực tế **0% code** (chưa một dòng M14/M15/M16, không bảng `tracks`/`events`). Đồng thời nhận định **bỏ sót** rằng clip-level VLM rerank + dense motion sampling **đã có code** (Tier 0 merged) dù chưa verify/chạy.
- ⚠️ **Overclaim (của hệ thống):** liệt kê "SigLIP + VLM rerank" như đã vận hành — thực tế **SigLIP chưa build index**, **VLM rerank chưa verify GPU**, **fusion hybrid hiện vẫn thua vector-only** (đang để default openclip-only như van an toàn).
- 🔴 **Bối cảnh cấp bách bị thiếu (quyết định W5):** (a) chất lượng static đang đỏ (RT-P1-1 chưa đóng), (b) **đề BTC ra 25/6 — gần như NGAY**, (c) dataset thi thật **AIC 2025 chưa ingest**. → Trọng tâm no-regret W5 là **static**, không phải tracking.

**QUYẾT ĐỊNH ĐỀ XUẤT:** **Option B "gated + sequenced"** — W5 ≈ 70% no-regret static (đóng regression + ≥50 GT + ASR rerun sạch + AIC ingest) + 30% spike Tier 1 tối thiểu (IoU no-dep + 3 primitive), **spike chỉ chạy code SAU khi đọc đề 25/6**; hôm nay chỉ dựng contract (giấy). **KHÔNG Option C trước 25/6.**

---

## 1. Phạm vi & phi phạm vi

### 1.1 IN SCOPE
- Ghi nhận kết quả **verification độc lập** (bảng evidence §3) làm bằng chứng chốt.
- **Quyết định hướng W5** cho event/temporal (Option A/B/C) + tiêu chí kích hoạt Tier 1 theo đề 25/6.
- Định nghĩa **khung 5 contract con (C2–C6)** (§8) + gate nghiệm thu (§9) + anti-scope (§6) để các role triển khai sau approve.

### 1.2 OUT OF SCOPE (contract này KHÔNG làm)
- ❌ **Không sinh code** (Bước 2 VibeCode) — đây là contract verification + planning.
- ❌ **Không tự ký APPROVED** — chỉ Leader (người) ký §10.
- ❌ Không đổi `schema.sql` (`tracks`/`events`), không đổi default search, không overwrite artifact (W1/OCR/ASR/objects/index).
- ❌ Không thêm dependency ngoài stack (ByteTrack/DeepSORT/VideoMAE) — chỉ IoU no-dep + Qwen2.5-VL (đã có).
- ❌ Không build full Tier 1 (Option C) trước đề 25/6 / chưa go/no-go.

---

## 2. Tài liệu & artifact đã kiểm chứng (READ-ONLY)
- `docs/RoadMap/MasterRoadMap.md` §Tier 0/Tier 1; `event_temporal_retrieval_upgrade_contract.md` (phase2).
- `docs/Architecture/database_schema.md` (v1.2) — 13 bảng (kiến trúc **frame-centric**: `frames` là trục chính; OCR/objects/captions keyed theo `frame_id`, ASR theo `video_id`+timespan), **không** `tracks`/`events`/`track_id`.
- `leader_w5_system_review_fix_contract.md` (APPROVED 2026-06-16), `..._query_type_channel_routing_contract.md` (PENDING), `..._aic_dataset_ingestion_contract.md` (PENDING).
- Code tree: không có **engine tracking/event** — symbol đặc thù `track_id`, `velocity`, `heading`, `tracklet`, `run_tracking`, `run_events`, `event_search`, `sequence_verify` đều **0 hit** ngoài `.venv`. ⚠️ *Phân biệt:* token chung `motion`/`event`/`sequence` CÓ xuất hiện nhưng thuộc **dense-motion sampler** (`extract_frames.py`), **prompt VLM** (`rerank_model.score_clip`) và **phân loại keyword** (`query_parser_rules.TEMPORAL_RE`) — KHÔNG phải engine động (xem §3.1, không mâu thuẫn).
- Data tree: `data/embeddings/openclip` (15 video) + `data/indexes/openclip_sample_v001_v001.faiss`; `data/ocr|asr|objects` (15 video); **không** `data/frames_dense`, `data/tracks`, `data/events`, **không** SigLIP index.

---

## 3. Evidence summary (claim → verdict)

| Claim | Verdict | Evidence (file/artifact) |
|---|---|---|
| 1. Chủ yếu KIS frame-static | **TRUE** | `database_schema.md` kiến trúc **frame-centric** (frames là trục chính); mọi `backend/search/*` chấm frame-level |
| 2. Có CLIP/SigLIP/OCR/ASR/object count/fusion/VLM rerank | **MOSTLY TRUE** | OpenCLIP+FAISS thật; OCR/ASR/objects 15 video; `fusion.py`,`object_filter.py`,`rerank_clip.py`. **Nhưng** SigLIP chưa có index; rerank chưa verify GPU; hybrid thua vector-only |
| 3. Chưa có tracking/velocity/heading | **TRUE** | grep `track_id`/`velocity` = 0 ngoài `.venv`; không `data/tracks` |
| 4. Chưa có event detection có timestamp | **TRUE** | không `run_events.py`/bảng `events`/`data/events` |
| 5. Chưa có sequence verify A→B→C | **TRUE** | không `event_search.py`/`sequence_verify.py`; `query_parser_rules.TEMPORAL_RE` (≈`:30`) chỉ phân loại keyword temporal → fusion weight |
| 6. Clip-VLM rerank chỉ rerank top-K | **TRUE** | `rerank_clip.py:13 fetch_clip_frames(n=5)` đứng sau engine; không tạo candidate |
| 7. Dense sampling chỉ tăng mật độ frame | **TRUE** | `extract_frames.py --dense-motion`/`shot_motion_score()` → `data/frames_dense` riêng; **chưa chạy** (dir không tồn tại) |
| 8. Tier 1 gated/chưa code đầy đủ | **TRUE (mạnh hơn: 0%)** | Roadmap §Tier 1 GATED; phase2 contract = planning no-code |
| 9. Human-in-the-loop khả thi nhất cho câu động | **MOSTLY TRUE** | không module thay thế; T0.2 temporal browse + fallback KIS |
| 10. Câu traffic dynamic phức tạp chưa đáp ứng tốt | **TRUE** | suy từ claim 3–5 |

### 3.1 Trạng thái module động
| Module | Trạng thái | Evidence |
|---|---|---|
| M14 Tracking | **0%** | không `run_tracking.py`/`data/tracks`/`track_id` |
| M15 Event detection | **0%** | không `run_events.py`/primitive |
| M16 Sequence search | **0%** | không `event_search.py`/`/api/search/event` |
| M01↑ Dense sampling (T0.3) | **Code DONE, chưa chạy** | `extract_frames.py --dense-motion`; không `data/frames_dense` |
| M11↑ Clip-VLM rerank (T0.1) | **Code DONE, UNVERIFIED GPU** | `rerank_clip.py:13 fetch_clip_frames(n=5)`, `rerank_model.score_clip()` (prompt ≈`:157`) |
| M12 Temporal browse (T0.2) | **Có** | W3–W4 merged; `VideoPreview` |

---

## 4. Đánh giá năng lực theo câu ví dụ

| Câu | Mức | Bản chất | Workflow cứu tạm | Module cần thêm |
|---|---|---|---|---|
| 1. Nhiều phương tiện dừng do tắc đường | 🟡 Một phần | Nghiêng **tĩnh** (nhiều xe sát nhau) | CLIP + object count → browse → VLM verify | (tốt hơn) M15 `stop` |
| 2. Xe hơi quay đầu trái phép tại ngã tư | 🔴 Yếu | Động (u_turn) + luật | search "ô tô+ngã tư" → browse → VLM verify | M14 heading + M15 `u_turn` + zone + VLM luật |
| 3. Xe máy qua làn ô tô rồi quay lại | ❌ Gần như chưa | Động + chuỗi + lane | browse thủ công 100% | M14 + M15 `lane_change` + lane + M16 sequence |
| 4. Xe cứu thương len giữa dòng, xe nhường đường | ❌ (cảnh ambulance 🔴) | Động + quan hệ + **class ambulance không có ở COCO/YOLOv8** + luật | CLIP bắt cảnh ambulance → browse → người xác nhận | M14 multi-track + M15 `yield` + detector mở rộng/VLM |

> Insight: câu 1 nghiêng tĩnh (cứu khá tốt). Câu 3 khó nhất (thuần quỹ đạo). Câu 4 chặn thêm ở **detector thiếu class ambulance**.

---

## 5. Gap analysis (rút gọn — chi tiết ở contract con)

| Gap | Fix rẻ nhất (no-dep) | Fix đầy đủ (gated) |
|---|---|---|
| track_id xuyên frame | IoU greedy numpy trên `data/objects/*.json` | ByteTrack/boxmot (approve §8 phase2) |
| velocity/heading | đạo hàm center bbox theo time | Kalman smoothing |
| lane/zone | region heuristic + heading (experimental) | lane detection model (approve) |
| event primitive | stop/turn/lane_change hình học | +u_turn/overtake/yield + tune |
| sequence verify | so thứ tự time cùng video | M16 + track_id + max_gap |
| event index | JSON `data/events/*.json` | bảng SQL `events` + FTS (cần schema contract) |
| query parser chuỗi | template regex VN (sau khi/rồi/trước khi) | M08↑ EventQueryPlan actor/patient/order |
| detector thiếu class (ambulance) | CLIP scene + VLM clip | detector mở rộng/open-vocab (approve) |

---

## 6. Quyết định & lý do (Option B gated)

| Option | Khi chọn | Verdict |
|---|---|---|
| A. Polish static + human workflow | đề KIS-dominant / thiếu người | An toàn, không tiến năng lực động |
| **B. Spike no-regret Tier 1 tối thiểu** | **Khuyến nghị** — khớp roadmap W5 | No-dep, không phá static, có baseline go/no-go |
| C. Full Tier 1 ngay | chỉ sau 25/6 nếu đề thoả tiêu chí | Quá sức W5, cần schema chưa chốt, đề chưa ra |

**Vì sao B là no-regret:** chạy trên `data/objects/*.json` đã có; **0 dependency mới** (IoU + hình học + Qwen2.5-VL đã có); output `data/tracks`/`data/events` **versioned, additive**; **không đổi default search**, **không sửa schema** (JSON artifact). Đề KIS → giữ "suggest mode" không mất gì; đề động → có baseline cho W6.
**Vì sao gated/sequenced:** đề 25/6 sát ngày + nền static đang đỏ + AIC chưa ingest → **hôm nay dựng contract (giấy), chạy code spike ở nửa sau W5 SAU khi đọc đề.**
**Fallback nếu đề 25/6 trễ/hoãn:** mặc định **Option A (static-only)** và TIẾP TỤC làm — toàn bộ P0 static (§11 bước 4–6: GT≥50, rerun ASR, AIC ingest, RT-P1-1) **độc lập với đề, KHÔNG bị block bởi nó**; spike Tier 1 chờ tới khi đề thực sự công bố. Không có đề ≠ dừng tuần.

**Tiêu chí kích hoạt Tier 1 đầy đủ (quyết sau 25/6):** câu động >25% **hoặc** thi auto (agent) **hoặc** câu động không cho human-browse **hoặc** partial-credit lớn. Không thoả → giữ Tier 1 ở "suggest mode", ưu tiên static.

### Anti-scope W5 (cấm nếu chưa có evidence)
- ❌ Không claim hệ thống "hiểu event động" (spike = experimental).
- ❌ Không claim detect `ambulance` (COCO/YOLOv8 không có class) — dùng CLIP+VLM, ghi rõ giới hạn.
- ❌ Không thêm ByteTrack/DeepSORT/VideoMAE chưa approve.
- ❌ Không đổi default search sang event; không để spike chạy trong đường default.
- ❌ Không overwrite artifact cũ; event/track **versioned**.
- ❌ Không sửa `schema.sql` trong spike (dùng JSON).
- ❌ Không build full Tier 1 trước đề/go-no-go.
- ❌ Không dùng VLM rerank để che candidate không vào top-K.
- ❌ Không tính mock/smoke là benchmark pass.

---

## 7. Quyết định Leader phải chốt KHI DUYỆT (đánh dấu ở §10)

**7.1 — Hướng W5 cho event/temporal.**
- ☐ **(Khuyến nghị) Option B gated** — no-regret static là xương sống; spike Tier 1 tối thiểu chỉ chạy code sau đề 25/6.
- ☐ Option A — chỉ static + human workflow, hoãn spike.
- ☐ Option C — full Tier 1 (chỉ chọn nếu đề 25/6 đã ra & thoả tiêu chí).

**7.2 — Lưu trữ event/track trong spike.**
- ☐ **(Khuyến nghị) JSON artifact** `data/tracks|events/*.json` versioned — KHÔNG đụng `schema.sql`.
- ☐ Bảng SQL `tracks`/`events` — chỉ khi đề động thoả tiêu chí + chốt schema riêng.

**7.3 — Thời điểm chạy code spike.**
- ☐ **(Khuyến nghị) Sau đọc đề 25/6** (hôm nay chỉ dựng contract giấy).
- ☐ Chạy ngay (chấp nhận rủi ro throwaway nếu đề KIS / format AIC khác sample).

**7.4 — Tạo 5 contract con (C2–C6, §8) ngay bây giờ ở trạng thái CHỜ APPROVE?**
- ☐ **(Khuyến nghị) Có** — paper-only, sẵn sàng code khi go.
- ☐ Chờ tới sau 25/6 mới tạo.

---

## 8. Khung contract: umbrella (C1, file này) + 5 contract con (C2–C6) — tạo sau khi §7 chốt

| # | Contract | Owner | Scope chính | DoD | Blocking gate |
|---|---|---|---|---|---|
| C1 | (này) `w5_event_temporal_verification_contract.md` | Leader | Verification + quyết định umbrella | §10 ký + §7 chốt | Đọc đề 25/6 (cho go/no-go) |
| C2 | `MultimediaEngineer/phase1/W5/w5_minimal_iou_tracking_contract.md` | Multimedia | M14 IoU greedy no-dep; in=objects JSON; out=tracklets JSON versioned (`track_id/center/speed_px_s/heading_deg`) | tracklets không rỗng + test synthetic | Leader chốt schema JSON (7.2) |
| C3 | `MultimediaEngineer/phase1/W5/w5_motion_primitive_event_contract.md` | Multimedia | M15 hình học: stop/turn/lane_change (u_turn/overtake/yield = experimental) | events JSON + confidence; report FP/FN ≥5 case | Sau C2 |
| C4 | `RetrievalEngineer/phase1/W5/w5_event_index_search_spike_contract.md` | Retrieval | Đọc events JSON, filter event_type+class+interval; KHÔNG phá hybrid/default | smoke trả segment 1–2 query | Sau C3 |
| C5 | `LLMEngineer/phase1/W5/w5_event_query_decomposition_contract.md` | LLM | Decompose chuỗi (sau khi/rồi/trước khi) → `event_sequence[]` additive + lexicon giao thông | 5 query động parse đúng order; 60 query in-sample không regress | — |
| C6 | `UIEngineer/phase1/W5/w5_temporal_event_operator_workflow_contract.md` | UI | Runbook operator câu động + (nếu kịp) panel experimental có cảnh báo | operator chạy 5 query, log time/fail | M12 (có) |

> Mỗi contract con: ≤200 dòng/lần khi code; additive; đúng ownership; no-mock; gate xanh sau mỗi task. Mỗi role tự DỪNG chờ approve trước khi sinh code.

---

## 9. Gate nghiệm thu W5

| Gate | Method | Pass condition | Blocking |
|---|---|---|---|
| Static no-regression | `benchmark.py` 3-config ≥50 GT | `weighted/auto p@10 ≥ vector_only`; default không chậm thêm | **YES** |
| AIC ingest đúng | `faiss.read_index` + `validate_submission --format aic25` | ntotal=#keyframe, d=512; export exit 0; frame_idx round-trip khớp | **YES** |
| ASR sạch | SQL `COUNT(*) WHERE end_time>duration+0.01` | overrun=0 sau rerun thật (no-mock) | **YES** |
| Spike tracklets | chạy `run_tracking.py` 1–2 video traffic | không rỗng, không crash, artifact versioned (không overwrite) | NO (spike) |
| Spike events | chạy `run_events.py` | primitive không crash; ≥3–5 case verify thủ công + report FP/FN; có latency log | NO (spike) |
| Human workflow | operator chạy 5 query động mock | có checklist; ghi thời gian tìm + fail reason | NO (training) |
| Anti-mock | mọi report | `models_used` ≠ "mock"; số từ artifact thật | **YES** |

**Gate kỹ thuật chung (chạy thật sau mỗi nhóm):**
```powershell
git branch --show-current
git diff --check origin/develop...HEAD            # exit 0
.\.venv\Scripts\ruff.exe check backend pipelines scripts tests
.\.venv\Scripts\ruff.exe format --check backend scripts
.\.venv\Scripts\python.exe -m compileall backend pipelines scripts
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest tests -q
```

---

## 10. Phê duyệt (Leader — người ký)

| Vai trò | Tên | Quyết định | Ngày | Ghi chú |
|---|---|---|---|---|
| Leader / approver | | ☐ APPROVE ☐ CHANGES ☐ REJECT | | |

**Lựa chọn §7 (Leader đánh dấu khi duyệt):** 7.1 ☐B ☐A ☐C · 7.2 ☐JSON ☐SQL · 7.3 ☐sau-25/6 ☐ngay · 7.4 ☐tạo-con ☐chờ

> **DỪNG — CHỜ APPROVE.** Sau khi tạo contract này, Leader-agent KHÔNG sửa source, KHÔNG sinh code, KHÔNG chạy benchmark. Chờ "Approve" + lựa chọn §7 → mới tạo/triển khai 5 contract con (C2–C6) theo thứ tự §8.

---

## 11. Final next actions (sau approve, theo ưu tiên)
1. (Hôm nay) Tạo C2–C6 dạng paper-only CHỜ APPROVE (nếu §7.4 = Có).
2. (Hôm nay) Đóng `feature/W5-fix-system-review` + ký/merge channel-routing + AIC ingest (no-regret static).
3. (25/6) Đọc đề → go/no-go Tier 1 theo tiêu chí §6.
4. (P0) GT 28→≥50 (gồm OCR/QA/temporal) + rerun ASR sạch.
5. (P0) Ingest AIC 2025 B/32 + benchmark scope `aic25_b2` (no-mock).
6. (P0) Benchmark per-query-type → đóng RT-P1-1.
7. (Sau go) Spike M14+M15 trên 1–2 video traffic → report FP/FN + latency.
8. (Song song) LLM decompose chuỗi + UI runbook + luyện 5 query động.
9. (Cuối W5) Tổng hợp spike + benchmark vào `experiment_log.md` (số thật) → quyết W6.
10. (Liên tục) Giữ kỷ luật anti-scope §6.
