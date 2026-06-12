# 📋 CONTRACT — REVIEW TỔNG W3 (MILESTONE MVP3) + KẾ HOẠCH SỬA THEO ROLE

> **Loại:** System/Milestone review — toàn bộ `develop` cuối W3, cả 5 role + tích hợp cross-role
> **Phạm vi diff:** `61d83d4` (merge cuối W2, PR #31, 2026-06-03) → `f82eb5b` (PR #33, 2026-06-11) — 140 files, +120,066/−952
> **PR trong cửa sổ W3:** #32, #36, #34, #35, #37, #38, #39, #33
> **Reviewer:** System Reviewer / Integration Auditor (độc lập, READ-ONLY, default BLOCKED)
> **Ngày review:** 2026-06-11
> **Trạng thái:** 🟡 **LEADER FIXES EXECUTED (2026-06-11) — milestone đủ điều kiện CONDITIONAL; chờ các role còn lại (LLM/Retrieval/Multimedia/UI)**
> **Cập nhật 2026-06-11:** Leader (người, dat532006) ra lệnh thực thi kế hoạch sửa phần Leader-owned trong phiên 2026-06-11 → toàn bộ LD-* + RT-P2-1 (phần Leader) + MM-P0-1 đã DONE trên nhánh `feature/W4-leader-w3-review-fixes`, evidence tại **§9.5 EXECUTION LOG**. P0 duy nhất (MM-P0-1) đã đóng — gate contract 5/5 role APPROVED. Verdict gốc ở §0 giữ nguyên làm hồ sơ lịch sử thời điểm review.
> **Ghi chú quy trình:** Agent KHÔNG tự ký APPROVED. Mọi fix trong contract này do `fix-implementer` hoặc role chủ sở hữu thực hiện, verify bằng gate thật, cấm ngụy tạo.

---

## 0. VERDICT TỔNG: 🔴 BLOCKED *(tại thời điểm review 2026-06-11 sáng — xem cập nhật trạng thái ở header + §9.5; sau Leader fixes cùng ngày: P0 đóng, gate contract 5/5, milestone đủ điều kiện CONDITIONAL)*

Hai quy tắc CẤM APPROVE MILESTONE bị chạm:

1. **Contract W3 thiếu APPROVED có chữ ký người** — contract chính Multimedia bị xoá rỗng trên develop (FINDING MM-P0-1). Gate `Trạng thái:.*APPROVED` chỉ đạt **4/5 role**.
2. **KPI milestone "hybrid > single-channel +10%" FAIL thực đo** — reviewer tự ingest DB đầy đủ 3 kênh rồi benchmark: hybrid P@10=**0.0214** < vector_only P@10=**0.0714** (giảm 3.3×, 28 verified GT, run sạch 60/60, không mock). Không ai overclaim (honesty gate hoạt động đúng), nhưng tiêu chí milestone không đạt.

**Verdict con per-role:** Leader 🟡 CONDITIONAL · Multimedia 🔴 BLOCKED (quy trình; data PASS) · Retrieval ✅ APPROVE (nợ ghi danh) · LLM 🟡 CONDITIONAL · UI ✅ APPROVE.

**Đường mở sang CONDITIONAL/APPROVE:** đóng MM-P0-1 + ghi nhận chính thức LD-P1-1/LD-P1-2 với owner + deadline + fix LLM-P1-1 trước khi wire parser. Chi tiết từng gói việc bên dưới.

**Điểm sáng ghi nhận:** chuỗi review nội bộ W3 tự bắt được artifact ngụy tạo (review v2 Multimedia) và ép làm lại bằng data thật — artifact hiện tại qua mọi phép thử anti-fraud độc lập; benchmark 06-04 tái lập **chính xác đến 4 chữ số thập phân** ở 2 lần chạy độc lập.

---

## 1. BẰNG CHỨNG GATE ĐÃ CHẠY (phiên review 2026-06-11)

```
git diff --check 61d83d4..develop       → exit 0
ruff check backend pipelines            → All checks passed! (exit 0)
python -m compileall backend pipelines  → exit 0
pytest tests -q                         → 66 passed in 7.76s
frontend npm run build                  → exit 0 (warning chunk >500KB, non-blocking)
eval_ocr_cer.py                         → CER 25.7% / WER 46.4% (khớp claim)
PRAGMA asr_segments (DB ingest)         → KHÔNG có frame_id ✓ time-based đúng QĐ
PRAGMA objects                          → KHÔNG có cột count ✓ 1 row/instance đúng QĐ
ASR DB vs manifest per-video            → 15/15 EXACT (120 segments)
Objects per-file vs manifest            → sum 6051 = manifest 6051; ingest 6015 (36 filtered = minh bạch)
E2E hybrid (openclip_faiss THẬT)        → ocr=0.1759 / object=1.0 / asr=0.242 đóng góp vào fused results
Benchmark tái lập (2 run độc lập)       → P@5=0.0929 P@10=0.0714 MRR=0.2526 — khớp CHÍNH XÁC report 06-04
Benchmark hybrid (DB populated, 60/60)  → P@5=0.0143 P@10=0.0214 MRR=0.0521 — KÉM HƠN vector-only
git patch-id toàn cửa sổ W3             → không duplicate commit
Tier-1 grep (search/event, events)      → 0 hit (không lộ Tier 1)
```

Report benchmark review giữ tại: `data/eval/reports/benchmark_report_20260611_{050915,051331,051645}.json`.

---

## 2. FINDINGS + HƯỚNG SỬA CHI TIẾT — MULTIMEDIA ENGINEER

### 🔴 MM-P0-1 — Contract chính W3 bị xoá rỗng + break_task v1 còn self-signed

- **File:** `docs/ContractForAI/MultimediaEngineer/phase1/W3/multimedia_w3_asr_object_contract.md` (hiện 1 dòng trắng); `docs/ContractForAI/MultimediaEngineer/break_task/w3_review_fixes_contract.md:5`
- **Evidence:** commit `f8b0860` (PR #35) xoá 112 dòng nội dung contract (`git show f8b0860 --stat` → `multimedia_w3_asr_object_contract.md | 112 -`). Bản gốc tại `1f93bf9` ghi `Trạng thái: APPROVED` **không người ký/không ngày** (agent tự ký). Break_task v1 vẫn `**Trạng thái:** APPROVED` self-signed dù review v2 (NEW-P0-B) đã yêu cầu hạ xuống PENDING.
- **Doc vi phạm:** CLAUDE.md "Agent KHÔNG tự ký APPROVED lên contract"; TaskBrief Multimedia DoD:90 "W3 contract approve trước khi code".
- **Owner fix:** Multimedia (khôi phục nội dung) + **Leader (người) ký** — agent không được tự ký.
- **Nhánh đề xuất:** `feature/W4-multimedia-contract-restore`
- **HƯỚNG SỬA CHI TIẾT:**
  1. Khôi phục nội dung contract từ lịch sử:
     ```powershell
     git show 1f93bf9:docs/ContractForAI/MultimediaEngineer/phase1/W3/multimedia_w3_asr_object_contract.md `
       | Out-File -Encoding utf8 docs\ContractForAI\MultimediaEngineer\phase1\W3\multimedia_w3_asr_object_contract.md
     ```
  2. Sửa header thành `> **Trạng thái:** PENDING REVIEW` (xoá dòng APPROVED tự ký cũ).
  3. Cập nhật checklist trong contract cho khớp thực tế đã verify (artifact thật @ batch 2026-06-08, large-v3, 120 segments, 6051 objects) — chỉ tick `[x]` mục có bằng chứng.
  4. Sửa `break_task/w3_review_fixes_contract.md:5`: `**Trạng thái:** SUPERSEDED — thay bằng w3_review_v2_fixes_contract.md (Leader approved 2026-06-09)`.
  5. **Leader (người)** review rồi tự tay đổi header contract chính thành `APPROVED — <tên Leader> — <ngày>`, có thể tham chiếu verify 2026-06-09 đã làm cho v2.
- **Verify:**
  ```powershell
  Select-String -Path docs\ContractForAI\MultimediaEngineer\phase1\W3\multimedia_w3_asr_object_contract.md -Pattern "Trạng thái:.*APPROVED"
  # phải có hit + tên người + ngày
  Select-String -Path docs\ContractForAI\MultimediaEngineer\break_task\w3_review_fixes_contract.md -Pattern "APPROVED"
  # KHÔNG còn self-signed APPROVED đứng một mình
  ```
- **Ước lượng:** 0.25 ngày (không tính chờ Leader ký).

### 🟠 MM-P1-1 — ASR chạy trên raw CHƯA CLIP: transcript vượt phạm vi dataset

- **File:** `pipelines/run_asr.py:37` (glob `data/raw/**/*.mp4`)
- **Evidence (so max `end_time` ASR vs `videos.duration` manifest):** 10/15 video overrun — `video_001`: 149.98s vs 120s; `video_013`: 329.98s vs 300s; `video_006`: 59.98s vs 30s; `video_002`: 59.98s vs 39s; `video_009`: 59.98s vs 34s; `video_014`: 269.98s vs 240s… W1 đã chốt dùng bản clipped theo manifest (experiment_log 2026-05-22) cho frames/embeddings.
- **Tác hại:** segment ngoài dải frame → ASR search có thể trả evidence trỏ vào nội dung **không tồn tại trong index hình**; benchmark ASR query có thể match vào phần video ngoài scope thi.
- **Owner fix:** Multimedia. **Nhánh:** `feature/W4-multimedia-asr-rescope`
- **HƯỚNG SỬA CHI TIẾT (chọn 1 trong 2, ưu tiên A):**
  - **Phương án A — rerun trên clipped (đúng gốc):**
    1. Trỏ input vào bản clipped: `--raw-dir data/raw/sample_v001_clipped` (thêm arg nếu chưa có).
    2. Chạy lại batch thật:
       ```powershell
       $env:PYTHONUTF8="1"
       .\.venv\Scripts\python.exe pipelines\run_asr.py --raw-dir data\raw\sample_v001_clipped --device cpu --overwrite
       ```
    3. Manifest phải sinh tự động cùng batch (không sửa tay).
  - **Phương án B — trim tại pipeline (nếu rerun quá tốn):** đọc `duration` từ `data/metadata/<video_id>_frames.json`, cắt/clamp segment có `start_time >= duration`, clamp `end_time = min(end_time, duration)`; ghi số segment bị trim vào manifest (`segments_trimmed`).
- **Verify:**
  ```powershell
  # mọi end_time <= videos.duration + 2s
  .\.venv\Scripts\python.exe -c "import json,glob,sqlite3; con=sqlite3.connect('data/vmars.db'); dur=dict(con.execute('SELECT video_id,duration FROM videos')); bad=[(d['video_id'],max(s['end_time'] for s in d['segments']),dur.get(d['video_id'])) for f in glob.glob('data/asr/video_*_asr.json') for d in [json.load(open(f,encoding='utf-8'))] if d['segments'] and max(s['end_time'] for s in d['segments'])>dur.get(d['video_id'],1e9)+2]; print('OVERRUN:',bad)"
  # kỳ vọng: OVERRUN: []
  ```
- **Ước lượng:** A = 0.5 ngày (CPU ~30 phút batch); B = 0.25 ngày.

### 🟡 MM-P2-1 — `language='vi'` hardcode dù nội dung tiếng Anh

- **File:** `pipelines/run_asr.py:59` (`model.transcribe(video_path, language="vi", ...)`) và `:94` (`"language": "vi"` hardcode).
- **Evidence:** `video_010` transcript thuần tiếng Anh ("Good morning… Agent Orange… Vietnam Vets") nhưng mọi segment gắn `language: 'vi'`.
- **Tác hại:** filter/eval theo language sau này sai; forced `language="vi"` còn có nguy cơ giảm chất lượng transcribe video EN.
- **HƯỚNG SỬA:** bỏ force language (hoặc để `language=None` cho auto-detect); ghi `info.language` (faster-whisper trả về) vào từng record thay vì hardcode. Nếu giữ force VI làm default cho dataset thi, thêm flag `--language` và ghi nhận trong manifest.
- **Verify:** rerun 1 video EN (`video_010`) → record có `language: 'en'`.
- **Ước lượng:** 0.25 ngày (gộp vào batch rerun MM-P1-1 phương án A — chạy 1 lần đủ cả 2 fix).

### 🟡 MM-P2-2 — Pin version deps (carryover đã ghi)

- **Evidence:** `faster-whisper`/`ultralytics` chưa pin trong `requirements.txt` (nợ từ review v3, đã nằm trong rolling state).
- **HƯỚNG SỬA:** `pip freeze | Select-String "faster-whisper|ultralytics"` → pin đúng version đã chạy batch 06-08 vào `requirements.txt` + 3 dòng runbook env trong contract.
- **Verify:** `pip install -r requirements.txt --dry-run` không conflict.

---

## 3. FINDINGS + HƯỚNG SỬA CHI TIẾT — RETRIEVAL ENGINEER

> Verdict role: ✅ APPROVE — không lỗi mới chặn merge. Các mục dưới là **nợ chất lượng W4** (đã tự ghi trong contract trước khi reviewer đo — đúng kỷ luật), nay có số đo cụ thể.

### 🟠 RT-P1-1 — Hybrid RRF đều trọng số làm GIẢM chất lượng khi kênh text nhiễu (KPI milestone FAIL)

- **File:** `backend/search/hybrid_search.py:33-58` (`_pick_ocr_keywords`/`_pick_asr_keywords` fallback tokenize toàn bộ query) + `backend/search/fusion.py:40-83` (`rrf_fuse` đều trọng số mọi kênh).
- **Evidence (đo thật, DB ingest đủ 3 kênh, real OpenCLIP, 28 verified GT):**
  | Config | P@5 | P@10 | MRR |
  |---|---|---|---|
  | vector_only | 0.0929 | 0.0714 | 0.2526 |
  | hybrid (ocr+asr+objects) | 0.0143 | **0.0214** | 0.0521 |
  - Cơ chế: query GT là câu mô tả dài → fallback tokenize bơm hàng chục keyword nhiễu vào BM25 OCR/ASR → kênh text trả list nhiễu → RRF chia đều điểm → frame visual đúng bị pha loãng.
- **Doc vi phạm:** `W3_HybridSearch.md` KPI "Benchmark: hybrid > single-channel ít nhất 10%"; `ranking_fusion.md` (fusion phải cải thiện, có ablation).
- **Owner fix:** Retrieval (thuật toán) + Leader (wire strategy từ parser — xem LD-P1-1). **Nhánh:** `feature/W4-retrieval-weighted-fusion`
- **HƯỚNG SỬA CHI TIẾT (thứ tự ưu tiên):**
  1. **Weighted RRF:** thêm tham số `channel_weights: dict[str, float]` vào `rrf_fuse` (contribution = `weight / (k + rank)`), default 1.0 mọi kênh (giữ backward-compat + test cũ pass).
  2. **Nhận strategy từ ngoài:** `hybrid_search(..., search_strategy: dict | None = None)` — map `boost_visual/boost_ocr/boost_asr/boost_object` (schema parser đã có sẵn) vào `channel_weights`. Khi Leader wire parser (LD-P1-1), strategy chảy tự nhiên vào fusion.
  3. **Chặn keyword nhiễu:** trong `_pick_ocr_keywords`/`_pick_asr_keywords`, khi fallback tokenize: lọc stopword + chỉ giữ token ≥ 3 ký tự + cap số keyword (vd ≤ 6); giữ nguyên hành vi khi caller truyền keywords tường minh.
  4. **Ablation bắt buộc trước khi chốt default:** chạy 4 cấu hình `vector_only / ocr_only / hybrid / hybrid-weighted` trên 28 verified GT (lệnh đã có trong experiment_log entry 2026-06-09); ghi entry mới vào `experiment_log.md` **trên DB đã ingest** (khác 06-04 DB rỗng).
  5. Unit test mới: `test_fusion.py::test_weighted_rrf_deterministic` + test "hybrid-weighted không tệ hơn vector_only trên fixture".
- **Verify (gate đóng KPI):**
  ```powershell
  .\.venv\Scripts\python.exe scripts\benchmark.py --config hybrid --label w4_hybrid_weighted `
    --queries data/eval/queries.jsonl --ground-truth data/eval/ground_truth_w2_verified.jsonl --top-k 20
  # PASS khi: quality_claimable=true AND hybrid mean_p@10 >= vector_only mean_p@10
  ```
- **Ước lượng:** 1.5 ngày. **CẤM claim quality** tới khi gate trên xanh (giữ nguyên điều khoản trong contract Retrieval W3).

### 🟡 RT-P2-1 — Honesty gate misclassify "object channel rỗng" thành `channel_fallback`

- **Evidence:** run hybrid 60/60 `hybrid_used=60` nhưng report bị flag `channel_fallback=true` chỉ vì `object_data_missing=60` (query không có object criteria → kênh rỗng là HỢP LỆ, không phải fallback). Hướng conservative nên không nguy hiểm, nhưng khi RT-P1-1 xong sẽ chặn nhầm `quality_claimable`.
- **File:** `scripts/benchmark.py` (logic classifier) — **file Leader-owned** → Retrieval đề xuất, Leader merge.
- **HƯỚNG SỬA:** phân biệt `object_no_criteria` (query không yêu cầu object) vs `object_data_not_available` (bảng rỗng/lỗi); chỉ tính loại sau vào `channel_fallback`.
- **Verify:** rerun hybrid trên DB populated → `channel_fallback=false` khi 3 bảng có data.

### 🟡 RT-P2-2 — Hygiene: 2 report mock W2 untracked (nợ W2 §8.6 vẫn mở)

- **Evidence:** `git status` → `?? data/eval/reports/benchmark_report_20260530_210653.json`, `?? ..._210916.json` (mock-vector, vô hiệu cho quality).
- **HƯỚNG SỬA:** thêm pattern vào `.gitignore` (vd `data/eval/reports/*_mock*.json` hoặc liệt kê đích danh) HOẶC xoá local sau khi experiment_log đã trích số; quyết định ghi 1 dòng vào contract.

---

## 4. FINDINGS + HƯỚNG SỬA CHI TIẾT — LLM ENGINEER

> Verdict role: 🟡 CONDITIONAL — parser tốt, báo cáo trung thực, API gated đúng; nhưng có 1 lỗi tích hợp tiềm ẩn phải sửa TRƯỚC khi Leader wire.

### 🟠 LLM-P1-1 — Lexicon object lệch nhãn COCO: `motorbike` ≠ `motorcycle`

- **File:** `backend/search/query_parser_lexicon.py:27-29`
  ```python
  "xe máy": "motorbike",
  "motorbike": "motorbike",
  "motorcycle": "motorbike",   # ← chuẩn hoá NGƯỢC về nhãn không tồn tại trong DB
  ```
- **Evidence:** DB/YOLO dùng nhãn COCO `motorcycle` (1,110 rows trong artifact; `run_objects.py:72` filter `["person","car","motorcycle"]`). E2E reviewer: `parse_query("xe máy màu đỏ")["objects"]` → `["motorbike", "vehicle"]`. Hiện chưa nổ vì parser unwired, nhưng khi LD-P1-1 wire `payload["objects"]` vào `filter_by_objects` → **0 match có hệ thống** cho loại query xe máy — query trọng yếu của đề giao thông VN.
- **Doc vi phạm:** handoff field routing W2 (`retrieval_handoff_w2.md`) — field LLM giao phải khớp consumer; `database_schema.md` (nhãn objects theo detector).
- **Owner fix:** LLM. **Nhánh:** `feature/W4-llm-lexicon-coco-fix`
- **HƯỚNG SỬA CHI TIẾT:**
  1. Đổi mọi value `"motorbike"` → `"motorcycle"` trong `query_parser_lexicon.py` (giữ key tiếng Việt/alias không đổi).
  2. Rà toàn bộ lexicon đối chiếu tập nhãn thực tế: hợp lệ = nhãn COCO mà `run_objects.py` emit (`person`, `car`, `motorcycle`) + nhãn trừu tượng có chủ đích (`vehicle` — nếu giữ, PHẢI ghi rõ trong proposal để Retrieval expand `vehicle` → `('car','truck','bus','motorcycle')` ở tầng filter, như view `frame_object_summary` đã làm).
  3. Thêm test chống lệch vĩnh viễn:
     ```python
     # tests/test_query_parser.py
     COCO_EMITTED = {"person", "car", "motorcycle"}
     ABSTRACT_ALLOWED = {"vehicle"}
     def test_lexicon_labels_match_detector():
         from backend.search.query_parser_lexicon import OBJECT_LEXICON  # tên thật theo module
         assert set(OBJECT_LEXICON.values()) <= COCO_EMITTED | ABSTRACT_ALLOWED
     ```
  4. Cập nhật `query_parser_accuracy_report.md`: đổi expected objects trong 20-query set cho khớp nhãn mới.
- **Verify:**
  ```powershell
  $env:PYTHONUTF8="1"
  .\.venv\Scripts\python.exe -c "from backend.search.query_parser import parse_query; print(parse_query('xe máy màu đỏ')['objects'])"
  # kỳ vọng: ['motorcycle', ...] — KHÔNG còn 'motorbike'
  .\.venv\Scripts\python.exe -m pytest tests/test_query_parser.py -q
  ```
- **Ước lượng:** 0.25 ngày. **Phải merge TRƯỚC LD-P1-1.**

### 🟡 LLM-P2-1 — Parser không emit `asr_keywords` (drift với M08 spec)

- **File:** `backend/search/query_parser.py` (schema output) vs `docs/Modules/2.OnlineLayer/M08_QueryUnderstanding.md:55` (spec có `asr_keywords`).
- **Evidence:** `build_search_payload()` trả `ocr_keywords` nhưng không `asr_keywords` → khi wire, `hybrid_search` nhận `asr_keywords=None` → fallback tokenize cả câu (chính là nguồn nhiễu RT-P1-1).
- **HƯỚNG SỬA:** thêm `asr_keywords` vào output parser (heuristic: cụm sau động từ nghe/nói/đọc "nghe thấy/nói về/nhắc đến…", hoặc tái dùng extract keyword bỏ proper-noun-OCR); thêm vào `build_search_payload`. Nếu quyết định KHÔNG làm W4 → sửa M08 spec cho khớp thực tế (1 dòng changelog) để hết drift.
- **Verify:** `build_search_payload("nghe thấy nhắc đến chất độc da cam")["asr_keywords"]` non-empty.
- **Ước lượng:** 0.5 ngày.

### 🟡 LLM-P2-2 — Dịch regex degraded với từ ghép VI

- **Evidence (E2E reviewer):** "chất độc màu da cam cựu binh Việt Nam" → query_en `"da orange binh Vietnam"`; "sau khi đám đông tụ tập…" → query_en `"sau khi vehicle"` (giới từ VI lọt nguyên vào CLIP query).
- **Ghi nhận:** parser ĐÃ bắn warning `translation_degraded` đúng — không phải dịch im lặng. Đây là cải tiến chất lượng, không phải vi phạm.
- **HƯỚNG SỬA:** bổ sung dict cụm ghép ưu tiên match dài trước ngắn (`chất độc màu da cam` → `agent orange`, `cựu binh` → `veteran`, `sau khi` → bỏ/`after`); thêm 5 case này vào eval set parser.
- **Verify:** rerun 20-query set + 5 case mới, ghi lại accuracy thật (không ép 100%).
- **Ước lượng:** 0.5 ngày.

---

## 5. FINDINGS + HƯỚNG SỬA CHI TIẾT — UI ENGINEER

> Verdict role: ✅ APPROVE — mock env-gated sạch (`VITE_USE_MOCK=false` default, nhãn `source` rõ), types khớp `api_contract.md §5`, build/lint pass. 2 nợ P2.

### 🟡 UI-P2-1 — FilterPanel toggle ASR/Object vẫn disabled "(W3)"; useSearch không gửi filter đầy đủ

- **File:** `frontend/src/components/FilterPanel.tsx:68-91` (disabled + nhãn "(W3)"); `frontend/src/hooks/useSearch.ts:29-37` (`normalizeSearchFilters` chỉ gửi `use_ocr`/`scope_id`/`video_ids`).
- **Evidence:** Backend `SearchFilters` default `use_asr=True, use_objects=True` → kênh chạy "ngầm" nhờ default server, operator không tắt/bật được từ UI; khi cần debug per-channel (rất cần sau RT-P1-1) không thao tác được.
- **Owner fix:** UI. **Nhánh:** `feature/W4-ui-channel-toggles`
- **HƯỚNG SỬA CHI TIẾT:**
  1. Bỏ `disabled` + nhãn "(W3)" cho 2 toggle ASR/Object; default checked = true (khớp backend default).
  2. `normalizeSearchFilters` truyền đủ `use_asr`, `use_objects` (+ `colors`, `objects` khi FilterPanel có input — có thể để W5).
  3. Types đã có sẵn trong `SearchFilters` interface — không cần đổi contract.
- **Verify:** `npm run lint && npm run build` exit 0; DevTools network: body `/api/search` chứa `use_asr`/`use_objects` đúng theo toggle; tắt ASR → response không còn `asr_bm25` trong `models_used`.
- **Ước lượng:** 0.5 ngày.

### 🟡 UI-P2-2 — Mock `after` fabricate 5 frame không chặn end-of-video (N2 tồn từ re-review)

- **File:** `frontend/src/mocks/w3MockData.ts:262-270`.
- **Evidence:** mock-only (không lận production — đã verify env-gate), nhưng scenario `edge-of-video` bị ghi đè khi truyền frameId.
- **HƯỚNG SỬA:** trong `getMockFrameDetail`, khi scenario = `edge-of-video` giữ số `after` < 5 kể cả khi parse frameId; thêm 1 case test mock.
- **Verify:** chạy UI mock mode scenario `edge-of-video` → strip `after` ngắn, không crash.
- **Ước lượng:** 0.25 ngày (gộp chung nhánh UI-P2-1).

---

## 6. FINDINGS + HƯỚNG SỬA CHI TIẾT — LEADER / SYSTEM ARCHITECT

> Verdict role: 🟡 CONDITIONAL — integration/schema/honesty-gate chất lượng cao, benchmark tái lập hoàn hảo; nhưng để lọt contract rỗng qua PR #35, nợ wiring kéo 2 tuần, thiếu preview endpoint.

### 🟠 LD-P1-1 — Wire `query_parser` + auto-translate vào `/api/search` (carryover W2→W3→W4, nợ lớn nhất)

- **File:** `backend/api/routes.py:74-100` (`_get_translated_query`/`_get_vector_query`/`_build_query_plan` — không import parser); proposal sẵn tại `docs/ContractForAI/LLMEngineer/phase1/W3/auto_translate_wire_proposal.md`.
- **Evidence:**
  - `grep query_parser backend/api/` → 0 hit; `grep search_strategy|temporal_hint backend/` → chỉ trong `query_parser*.py` → **dead module ở runtime**.
  - `routes.py:83-85`: request thiếu `query_en` → raw VI vào OpenCLIP; warning `translation_not_available` CHỈ bắn khi `use_ocr=true` (`routes.py:145-146`) → đường vector-only im lặng.
  - UI production (`useSearch.ts:80-89`) chỉ gửi `query` thô → **mọi search thật từ UI hiện encode raw Vietnamese vào CLIP**.
- **Doc vi phạm:** TaskBrief LLM Task 3.R1 + TaskBrief Leader (dispatch hook); quy tắc CẤM "raw Vietnamese lọt OpenCLIP không warning" — chỉ được miễn khi ghi nhận carryover có owner + deadline → **contract này chính là văn bản ghi nhận đó: owner = Leader, deadline = trước gate 50-query 25/6/2026.**
- **Owner fix:** Leader (routes.py Leader-owned; LLM hỗ trợ theo proposal). **Nhánh:** `feature/W4-leader-query-parser-wiring`
- **HƯỚNG SỬA CHI TIẾT (theo proposal LLM, bổ sung 3 điểm):**
  1. **Điều kiện tiên quyết:** merge LLM-P1-1 (lexicon COCO) trước.
  2. Trong `routes.py`, khi `not (request.query_en or request.query_variants_en)`:
     ```python
     from backend.search.query_parser import build_search_payload
     payload = build_search_payload(request.query_vi or request.query,
                                    scope_id=request.filters.scope_id or settings.default_scope_id)
     ```
     dùng `payload["query_en"]`/`query_variants_en` cho vector, `ocr_keywords` cho OCR, trả `payload["query_plan"]` trong `data.query_plan`.
  3. **Sửa semantics warning:** bắn `translation_not_available` ở MỌI đường (kể cả vector-only) khi cuối cùng vẫn phải encode raw VI; thêm warning `translation_degraded` pass-through từ parser.
  4. **Truyền strategy xuống fusion:** đưa `payload["query_plan"]["search_strategy"]` vào `_call_hybrid_search` kwargs → Retrieval consume theo RT-P1-1 bước 2. (Đây là chỗ "field chết" sống lại — giải đồng thời B2.)
  5. Wrap import-guard như pattern `_dispatch_hybrid` hiện có (parser fail → fallback đường cũ + warning, không 500).
  6. Cập nhật `api_contract.md` §search: mô tả auto-parse behavior + warning mới (1 changelog line).
- **Verify:**
  ```powershell
  # request CHỈ có query_vi → query_plan.query_en non-null, không warning translation khi dịch OK
  curl -s -X POST http://localhost:8000/api/search -H "Content-Type: application/json" `
    -d '{"query":"xe máy màu đỏ trên đường","top_k":5}' | ConvertFrom-Json | % { $_.data.query_plan }
  # pytest guard: test mới test_routes_autoparse (query VI → vector_query là EN)
  ```
- **Ước lượng:** 1 ngày. **Deadline: trước 25/6 (gate 50-query).**

### 🟠 LD-P1-2 — Đóng KPI hybrid bằng benchmark trên DB đã ingest + ghi experiment_log

- **Evidence:** entry experiment_log 06-04 chạy lúc `OCR/ASR/object rows = 0`; entry 06-09 (Retrieval) defer sang máy Lead; **chưa có entry nào đo hybrid với data đầy đủ** — reviewer là người đầu tiên đo (kết quả FAIL, xem RT-P1-1).
- **Owner fix:** Leader (harness + log) phối hợp Retrieval (RT-P1-1). **Nhánh:** chung `feature/W4-retrieval-weighted-fusion` hoặc nhánh leader riêng cho log.
- **HƯỚNG SỬA CHI TIẾT:**
  1. Ingest chính thức trên máy Lead (đóng luôn LD-P2-2):
     ```powershell
     $env:PYTHONUTF8="1"
     .\.venv\Scripts\python.exe pipelines\build_text_index.py --db-path data\vmars.db `
       --ocr-dir data\ocr --asr-dir data\asr --objects-dir data\objects --metadata-dir data\metadata
     # kỳ vọng (theo số reviewer đã verify): ocr_records=1003, asr_segments=120, object_instances=6015
     ```
  2. Ghi entry experiment_log mới: 3 số liệu reviewer đo (vector 0.0714 / hybrid 0.0214 / tái lập exact) làm baseline "trước fix", kèm kết luận trung thực "hybrid hiện làm giảm chất lượng — chờ weighted fusion".
  3. Sau RT-P1-1: rerun 4 cấu hình, ghi bảng so sánh, chỉ claim khi `quality_claimable=true` + gate xanh.
  4. Sửa classifier benchmark theo RT-P2-1 (file Leader-owned).
- **Verify:** experiment_log có entry mới với report path + `quality_claimable` đúng; bảng "Tổng hợp so sánh" thêm dòng.
- **Ước lượng:** 0.5 ngày (chưa tính chạy benchmark ~10 phút/config CPU).

### 🟡 LD-P2-1 — `/api/video/{id}/preview` vẫn "Planned" từ W2

- **File:** `api_contract.md:23` + §6; `grep preview backend/` = 0 hit.
- **Evidence:** UI đã phòng thủ bằng `VITE_VIDEO_URL_TEMPLATE` fallback (hoạt động, có nhãn `source: configured-static`) — playback thật hiện phụ thuộc config deploy.
- **HƯỚNG SỬA (chọn 1, ghi quyết định vào api_contract):**
  - **A:** implement endpoint trả `{video_url, start, end}` từ static mount + `frames.timestamp` (≤80 dòng, khớp §6).
  - **B:** chốt "static-template là phương án chính thức W4, endpoint hoãn W5" — đổi status trong api_contract từ "Planned W2/W3" thành quyết định có ngày, hết treo.
- **Verify:** A → `curl /api/video/video_001/preview?t=10` trả 200 + video_url; B → api_contract.md có changelog line.
- **Ước lượng:** A = 0.5 ngày; B = 0.1 ngày.

### 🟡 LD-P2-2 — DB runtime mặc định rỗng cả 3 kênh text

- **Evidence:** cả 8 file `.db` trên disk: `ocr_results=0, asr_segments=0, objects=0` (chỉ 5 videos/50 frames demo). Hệ ghép không chạy đa kênh out-of-the-box; mọi smoke đa kênh đến nay đều trên DB tạm (.tmp_tests của Retrieval, _review của reviewer).
- **HƯỚNG SỬA:** gộp vào LD-P1-2 bước 1 + thêm mục "Build DB" vào `docs/Deployment/setup.md` (lệnh chuẩn + counts kỳ vọng để người sau self-verify).
- **Verify:** `SELECT COUNT(*)` 3 bảng trên `data/vmars.db` > 0; setup.md có section mới.

### 🟡 LD-P2-3 — Quy ước artifact benchmark: không sửa tay JSON đã commit

- **Evidence:** `289c805` sửa tay 16 dòng trong 2 report 06-04 (flip `quality_claimable` true→false — hướng TĂNG trung thực, không phải gian lận; metric không đổi). Nhưng tiền lệ sửa tay artifact là rủi ro với dự án có tiền sử overclaim.
- **HƯỚNG SỬA:** thêm 1 dòng vào `docs/Conventions/Rule.md` hoặc evaluation_protocol: "Report benchmark chỉ được sinh từ script; cần đổi nhãn → rerun hoặc ghi annotation ở experiment_log, không edit JSON."
- **Verify:** dòng quy ước tồn tại; review sau enforce.

### 🟡 LD-P2-4 — Hygiene tracking: `prompt_playbook.md` untracked

- **Evidence:** `?? docs/Conventions/prompt_playbook.md` — doc nội bộ hữu ích nhưng nằm ngoài git → mất khi đổi máy, không review được.
- **HƯỚNG SỬA:** commit có chủ đích vào nhánh docs của Leader (hoặc chuyển ra ngoài repo nếu coi là tài liệu cá nhân — quyết định 1 dòng).

---

## 7. FINDINGS CROSS-ROLE / INTEGRATION (tổng hợp tham chiếu)

| ID | Tóm tắt | Roles | Trỏ tới |
|---|---|---|---|
| X-1 | QueryPlan parser → engine đứt mạch (dead fields `search_strategy`/`temporal_hint`) | LLM + Leader + Retrieval | LD-P1-1 (wire) + RT-P1-1 bước 2 (consume) |
| X-2 | Raw VI vào CLIP không warning ở đường vector-only | Leader (owner), UI (gửi raw) | LD-P1-1 bước 3 |
| X-3 | Label contract `motorbike`↔`motorcycle` vỡ khi wire | LLM (fix) trước Leader (wire) | LLM-P1-1 → LD-P1-1 |
| X-4 | KPI hybrid FAIL — fusion đều trọng số + keyword nhiễu | Retrieval + Leader | RT-P1-1 + LD-P1-2 |
| X-5 | ASR transcript vượt scope dataset → evidence ngoài index hình | Multimedia (fix), Retrieval (hưởng lợi) | MM-P1-1 |

**Thứ tự thực hiện bắt buộc (dependency):**
```
MM-P0-1 (contract)  ────────────────────────────► Leader ký → gỡ BLOCKED milestone
LLM-P1-1 (lexicon) ─► LD-P1-1 (wire parser) ─► RT-P1-1 (weighted fusion) ─► LD-P1-2 (benchmark + log)
MM-P1-1/P2-1 (ASR rerun) ─► LD-P2-2 (ingest chính thức) ─┘ (rerun benchmark sau khi ASR sạch)
UI-P2-1, LD-P2-1, hygiene — song song, không chặn.
```

---

## 8. CARRYOVER LEDGER W3 → W4 (bản chốt)

| # | Nợ | Owner | Ưu tiên | Deadline đề xuất |
|---|---|---|---|---|
| 1 | MM-P0-1 contract restore + Leader ký | Multimedia + Leader | **P0** | Ngay đầu W4 |
| 2 | LLM-P1-1 lexicon COCO | LLM | **P1** | Trước LD-P1-1 |
| 3 | LD-P1-1 wire parser + auto-translate + warning semantics | Leader | **P1** | **Trước 25/6** |
| 4 | RT-P1-1 weighted fusion + ablation 4 cấu hình | Retrieval | **P1** | Trước 25/6 |
| 5 | LD-P1-2 benchmark DB populated + experiment_log | Leader | **P1** | Sau #4 |
| 6 | MM-P1-1 ASR rescope (clipped) + MM-P2-1 language | Multimedia | **P1** | Giữa W4 |
| 7 | 50 verified ground truth (hiện 28) | Leader + team | **P1** | **25/6** |
| 8 | LD-P2-2 ingest chính thức + setup.md | Leader | P2 | Cùng #5 |
| 9 | LD-P2-1 preview endpoint hoặc chốt static | Leader | P2 | W4 |
| 10 | UI-P2-1 toggles + filter đầy đủ; UI-P2-2 mock edge | UI | P2 | W4 |
| 11 | RT-P2-1 classifier benchmark; RT-P2-2 + LD-P2-4 hygiene; MM-P2-2 pin deps | các role | P2 | W4 |
| 12 | Hybrid parallelization + latency M09 (QĐ-7, đã chốt dời) | Retrieval | P2 | W4/W5 |

---

## 9. GATE RE-VERIFY KHI ĐÓNG CONTRACT NÀY

```powershell
# 1. Contract 5/5
Select-String -Path docs\ContractForAI\*\phase1\W3\*contract*.md -Pattern "Trạng thái:.*APPROVED"   # đủ 5 role, có tên người + ngày

# 2. Code gates
.\.venv\Scripts\ruff.exe check backend pipelines; .\.venv\Scripts\python.exe -m compileall backend pipelines
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest tests -q
cd frontend; npm run build

# 3. Wiring (sau LD-P1-1): request chỉ query_vi → query_plan.query_en non-null
# 4. KPI (sau RT-P1-1): report mới quality_claimable=true AND hybrid p@10 >= vector_only p@10
# 5. ASR scope (sau MM-P1-1): script OVERRUN check → []
```

---

## 9.5. 📊 EXECUTION LOG — LEADER FIXES (2026-06-11, nhánh `feature/W4-leader-w3-review-fixes`)

> Phạm vi: CHỈ finding Leader-owned. LLM-P1-1 / RT-P1-1 / MM-P1-1 / UI-P2-* vẫn thuộc role owner.

| Finding | Trạng thái | Bằng chứng verify (chạy thật) |
|---|---|---|
| **LD-P1-1** wire parser + auto-translate | ✅ DONE | Smoke live: `{"query":"xe máy màu đỏ trên đường"}` → `query_plan.query_en="red motorbike on road"`, `vector_query` = EN, `parse_method=regex_fallback`, không warning. Parser fail → fallback + `translation_not_available` (unit test mock). `search_strategy` vào hybrid kwargs (chờ RT-P1-1 consume). `objects` giữ `[]` chờ LLM-P1-1. |
| **LD-P1-2** benchmark DB populated + log | ✅ DONE | `experiment_log.md` entry 2026-06-11: vector_only 0.0929/0.0714/0.2713 (`quality_claimable=true`) vs hybrid 0.0214/0.0286/0.0898 (`channel_fallback=false`, `hybrid_used=60`) — gate hybrid≥vector **FAIL, không claim**, baseline giao RT-P1-1. Sanity: vector P@5/P@10 khớp chính xác baseline trước wiring → autoparse không phá vector path. |
| **LD-P2-1** preview endpoint | ✅ DONE (Option A) | `GET /api/video/{id}/preview` trả `{video_url,start,end}`; mount `/videos`; ưu tiên `<release>_clipped/`; file thiếu → `success=false` + `video_file_not_available`. 4 unit test `tests/test_w4_leader_fixes.py::VideoPreviewTest`. `api_contract.md §6` cập nhật. |
| **LD-P2-2** ingest chính thức + setup.md | ✅ DONE | `data/vmars.db`: ocr=1003, asr=120, objects=6015 (khớp kỳ vọng manifest). `setup.md §7.1` thêm lệnh + bảng counts self-verify. |
| **LD-P2-3** quy ước artifact report | ✅ DONE | `evaluation_protocol.md §5`: cấm sửa tay JSON report; rerun hoặc annotation experiment_log. |
| **LD-P2-4** prompt_playbook untracked | ✅ READY | Đưa vào commit docs của nhánh này (quyết định: giữ trong repo). |
| **RT-P2-1** (phần Leader-owned) | ✅ DONE | `routes._ensure_channel_warnings`: object warning chỉ khi có criteria (rerun: `object_data_missing` 60→0). `benchmark.missing_requested_channel()`: systemic (count==completed) vs per-query no-match (`asr_data_missing=1` không còn poison gate; run v2: `channel_fallback=false`, `quality_claimable=true`). 4 unit test mới. `api_contract.md` warning semantics cập nhật. |
| **MM-P0-1** | ✅ DONE (đã ký) | Contract chính khôi phục từ `1f93bf9` + ghi chú lịch sử; break_task v1 → **SUPERSEDED**. Leader (người, dat532006) ra lệnh approve trực tiếp 2026-06-11 → `Trạng thái: APPROVED — Leader (dat532006) — 2026-06-11`. Gate `Trạng thái:.*APPROVED` đếm đủ **5/5 role** (verify Select-String 2026-06-11). |
| **LD follow-up: wire `query_plan.objects` → object_filter** (mở khóa bởi LLM-P1-1/PR #41) | ✅ DONE | Nhánh `feature/W4-leader-wire-objects`. `_get_object_criteria`: caller `filters.objects` ưu tiên, fallback nhãn parser → criteria `{label, min_count?}` (`object_counts` map min_count). E2E thật DB populated: query VI "xe máy màu đỏ trên đường" → `plan.objects=motorcycle`, `models_used=[openclip_faiss, ocr_bm25, asr_bm25, object_filter]`, kết quả có frame `object=1.0`. Gates: ruff+format 0, pytest **88 passed**, diff-check 0. api_contract.md cập nhật. |

### Gates đã chạy (2026-06-11)

```
ruff check backend pipelines scripts tests   → All checks passed!
python -m compileall backend pipelines       → exit 0
pytest tests -q                              → 80 passed (66 cũ + 14 mới)
git diff --check                             → exit 0
ingest build_text_index → vmars.db           → ocr=1003 / asr=120 / objects=6015
benchmark vector_only postfix                → P@5=0.0929 P@10=0.0714 (khớp baseline)
benchmark hybrid postfix v2                  → quality_claimable=true, channel_fallback=false
```

### Nợ còn mở sau đợt fix này (không thuộc Leader)

| Finding | Owner | Trạng thái |
|---|---|---|
| LLM-P1-1 lexicon `motorbike`→`motorcycle` | LLM | OPEN — chặn việc wire `query_plan.objects` |
| RT-P1-1 weighted fusion (KPI hybrid ≥ vector) | Retrieval | OPEN — baseline sạch đã có |
| MM-P1-1 ASR rescope clipped + MM-P2-1 language | Multimedia | OPEN |
| UI-P2-1 toggles + UI-P2-2 mock edge | UI | OPEN |

---

## 10. PHÊ DUYỆT

| Vai trò | Tên | Quyết định | Ngày | Chữ ký/evidence |
|---|---|---|---|---|
| Leader / System Architect | dat532006 (người) | ☑ APPROVE kế hoạch sửa | 2026-06-11 | Lệnh trực tiếp trong phiên 2026-06-11: "Qua role leader, fix hết lỗi đối chiếu theo contract review" + lệnh ký contract Multimedia. Phần Leader-owned đã thực thi (§9.5); phần role khác giữ nguyên owner theo §7. |

> Sau khi Leader approve: tách micro-task theo nhánh đề xuất ở từng finding, giao `fix-implementer`/role owner. Mỗi PR fix phải paste output verify thật của finding tương ứng — không tick `[x]` khi chưa có bằng chứng runtime.
