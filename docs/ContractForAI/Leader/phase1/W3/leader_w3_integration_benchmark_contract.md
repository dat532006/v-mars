# 📜 CONTRACT — Leader W3: Integration đa kênh + Schema gate + Benchmark real OpenCLIP

> **Role:** Leader / System Architect
> **Phase / Tuần:** Phase 1 — Foundation · W3 (2/6 → 8/6/2026) · Milestone MVP3
> **Nhánh:** `feature/W3-leader-integration-benchmark`
> **Review Buddy:** cross-role (self + đồng đội)
> **Nguồn taskbrief:** `docs/TaskBrief/Leader/phase1/w3.md`, `docs/RoadMap/phase1_foundation/W3_HybridSearch.md`, `docs/Architecture/api_contract.md`, `docs/Architecture/database_schema.md`
> **Trạng thái:** ✅ **APPROVED (2026-06-04)** — Schema §4 (a)(b)(c) = YES + đồng bộ `ocr_fts`; R1 = **Option A** (Retrieval mở rộng `build_text_index.py`, Leader chốt schema + verify)
> **Ref W2 (APPROVED):** `leader_w2_ocr_api_benchmark_contract.md`, `retrieval_w2_ocr_bm25_hybrid_contract.md`, `phase1_w2_dependency_map.md`

---

## 1. 🎯 MỤC TIÊU (bám DoD `w3.md`)

1. Chốt **schema canonical** `asr_segments` / `objects` / FTS phụ trong `schema.sql` ≡ `database_schema.md` (1 nguồn sự thật) — **gate chặn Multimedia/Retrieval**.
2. `/api/search`: dispatch full filter set (`use_asr`, `use_objects`, `objects[]`, `colors[]`, `time_range`, `scope_id`/`video_ids`) qua import-guard như W2, không phá envelope.
3. `GET /api/frame/{frame_id}`: trả thêm `asr[]` + `objects[]` từ DB (graceful khi thiếu data).
4. `benchmark.py`: hỗ trợ chạy 30 query + nhãn config; ghi `experiment_log.md` trung thực (smoke vs quality).
5. Tổ chức chạy **real OpenCLIP** (Kaggle/Colab GPU) đóng gate W2 `hybrid p@10 ≥ vector_only p@10` trên 28 verified GT.
6. Review chéo W3 cho 4 role; verdict rõ ràng từng PR.

---

## 2. 📂 PHẠM VI LEADER SỞ HỮU (chính xác — không lấn role khác)

| File | Loại | Ghi chú |
|---|---|---|
| `backend/database/schema.sql` | [MODIFY] | Chốt canonical `asr_segments`/`objects`/`asr_fts` (additive, không drop `ocr_fts`/`ocr_results`) |
| `docs/Architecture/database_schema.md` | [MODIFY] | Đồng bộ 1:1 với `schema.sql` (xoá drift) |
| `backend/api/routes.py` | [MODIFY] | Trigger dispatch đa kênh + `/api/frame` asr/object detail |
| `backend/api/models.py` | [MODIFY] | Chỉ thêm field response nếu cần (SearchFilters đã đủ) |
| `docs/Architecture/api_contract.md` | [MODIFY] | Doc delta `/api/search`, `/api/frame`, warning codes mới |
| `backend/services/*` | [MODIFY] | `search_log_service` log channel ASR/object nếu cần |
| `scripts/benchmark.py` | [MODIFY] | 30-query run + nhãn config (smoke/quality) |
| `docs/Evaluation/experiment_log.md` | [MODIFY] | Entry W3 trung thực |

**KHÔNG đụng (role khác sở hữu):**
- `backend/search/{asr_search,object_filter,fusion,hybrid_search}.py` → **Retrieval**
- `backend/search/query_parser.py`, `backend/utils/translation*.py` → **LLM**
- `pipelines/{run_asr,run_objects}.py` → **Multimedia**
- `pipelines/build_text_index.py` → **Retrieval** (xem Risk R1 — mâu thuẫn taskbrief)
- `frontend/*` → **UI**

---

## 3. 🔗 TÍCH HỢP ĐƯỢC APPROVE (điểm chạm file role khác — chỉ qua import-guard)

| Điểm chạm | Cơ chế | Owner thật |
|---|---|---|
| `routes.py` gọi `hybrid_search()` | `importlib.util.find_spec` guard + `inspect.signature` filter kwargs (đã có W2) | Retrieval viết `hybrid_search.py` |
| `routes.py` gọi auto-translate (carryover LLM) | LLM **đề xuất** patch → Leader merge vào dispatch | LLM viết `query_parser.py` |
| `/api/frame` đọc `asr_segments`/`objects` | SQL read-only trong `routes.py` (Leader-owned) | — |

> Leader chỉ viết **hook/dispatch + SQL read** trong file Leader-owned. Mọi logic search nằm ở file Retrieval. Lặp đúng pattern W2 (`_dispatch_hybrid` + `_call_hybrid_search`).

---

## 4. 🗄️ SCHEMA CANONICAL CHỐT (SQL skeleton — đặc tả, CHƯA code)

> Nguyên tắc: **additive + versioned**, KHÔNG drop bảng đang chạy. Mục tiêu: xoá drift W2 (runtime `ocr_fts` của `build_text_index.py` có `text_unaccent`+tokenizer nhưng `schema.sql` thì không). ASR/object phải khớp từ đầu để không lặp lại.

### 4.1 `asr_segments` (THÊM cột `text_unaccent` cho đồng bộ với OCR)
```sql
-- asr_segments ĐÃ tồn tại schema.sql:68-83. Delta đề xuất:
ALTER TABLE asr_segments ADD COLUMN transcript_unaccent TEXT;  -- additive, khớp text_unaccent OCR
-- (Mọi cột khác giữ nguyên: video_id, start_time, end_time, transcript,
--  transcript_normalized, language, confidence, speaker_id, asr_model, created_at)
```

### 4.2 `asr_fts` canonical (khớp pattern OCR runtime — xoá drift)
```sql
-- HIỆN schema.sql:239-244 chỉ có (video_id, transcript_normalized) không tokenizer.
-- Canonical đề xuất (đồng bộ với ocr_fts runtime):
CREATE VIRTUAL TABLE IF NOT EXISTS asr_fts USING fts5(
    video_id UNINDEXED,
    transcript_normalized,
    transcript_unaccent,
    content='asr_segments',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);
```

### 4.3 `objects` (giữ nguyên — chốt HỢP ĐỒNG INGEST)
```sql
-- objects ĐÃ tồn tại schema.sql:85-104, KHÔNG đổi cột.
-- CHỐT semantics: KHÔNG có cột `count`. Mỗi instance phát hiện = 1 row.
--   → count theo label = COUNT(*) GROUP BY label (view frame_object_summary đã có).
--   → Multimedia run_objects.py PHẢI emit 1 record/instance, KHÔNG pre-aggregate.
```

### 4.4 ĐỒNG BỘ `ocr_fts` (hygiene — xoá drift W2)
```sql
-- HIỆN schema.sql:232-237 ocr_fts KHÔNG có text_unaccent + tokenizer,
-- nhưng build_text_index.recreate_fts_table tạo runtime CÓ → drift.
-- Sửa schema.sql cho khớp runtime (an toàn: CREATE … IF NOT EXISTS → DB cũ không đổi):
CREATE VIRTUAL TABLE IF NOT EXISTS ocr_fts USING fts5(
    frame_id UNINDEXED,
    text_normalized,
    text_unaccent,
    content='ocr_results',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);
-- + thêm cột text_unaccent vào CREATE TABLE ocr_results (hiện chỉ ALTER runtime).
```

> **✅ ĐÃ CHỐT (2026-06-04):** (a) thêm `transcript_unaccent` vào `asr_segments` = **YES** (khớp handoff Multimedia); (b) `asr_fts` có tokenizer + unaccent trong `schema.sql` = **YES**; (c) hợp đồng `objects` = **1 row/instance**, count = `COUNT(*)` = **YES**; (d) **đồng bộ luôn `ocr_fts` schema.sql cho hết drift** = **YES** (§4.4).

---

## 5. 🌐 API MỞ RỘNG (đặc tả delta — CHƯA code)

### 5.1 `POST /api/search` — trigger dispatch đa kênh
- **Hiện tại:** chỉ gọi `_dispatch_hybrid` khi `filters.use_ocr=true`.
- **Delta:** gọi hybrid khi `use_ocr OR use_asr OR use_objects` = true. Filters đầy đủ (`objects`, `colors`, `time_range`, `video_ids`) đã có trong `SearchFilters` → truyền nguyên `filters.model_dump()` vào `hybrid_search` (đã làm W2). `models_used` chỉ thêm `asr_bm25`/`object_filter` khi kênh chạy thật (không warning fallback) — không overclaim.
- Envelope `success/data/message/meta` **giữ nguyên**.

### 5.2 `GET /api/frame/{frame_id}` — thêm asr/object
- Thêm 2 helper read-only `_query_asr_evidence()` + `_query_object_evidence()` (pattern `_query_ocr_evidence` W2).
- `asr[]`: `{transcript, normalized, start_time, end_time, confidence, language}` từ `asr_segments` JOIN theo `video_id` + lọc segment phủ timestamp frame.
- `objects[]`: `{label, bbox:[x,y,w,h], confidence, color_primary, area_ratio, position}` từ `objects WHERE frame_id=?`.

### 5.3 Warning codes mới (tài liệu hoá đúng nghĩa — tránh che data-missing thành engine-failed)
| Code | Nghĩa |
|---|---|
| `asr_data_not_available` | Bảng `asr_segments` chưa có row cho video → trả `asr: []`, KHÔNG phải lỗi engine |
| `asr_table_query_failed` | Query `asr_segments` raise exception |
| `object_data_not_available` | Bảng `objects` chưa có row cho frame → trả `objects: []` |
| `objects_table_query_failed` | Query `objects` raise exception |

> `/api/video/{video_id}/preview` vẫn **Planned** — UI fallback static (đã thống nhất w3.md UI). Không mở trong contract này trừ khi xin riêng.

---

## 6. ✅ ACCEPTANCE CRITERIA (có command verify)

| # | Tiêu chí | Verify |
|---|---|---|
| A1 | `schema.sql` ≡ `database_schema.md` cho asr/object/FTS | `PRAGMA table_info(asr_segments)` + diff doc; grep cột khớp |
| A2 | `asr_fts` rebuild được, MATCH chạy | smoke `INSERT … asr_fts; SELECT … MATCH 'xin chao'` |
| A3 | Không drop `ocr_fts`/`ocr_results` | rerun init_db → `SELECT COUNT(*) FROM ocr_results` giữ nguyên |
| A4 | `/api/search` dispatch hybrid khi `use_asr`/`use_objects`=true | `curl` body `filters.use_asr=true,use_ocr=false` → models_used hoặc warning đúng |
| A5 | `/api/frame` trả `asr[]`+`objects[]` hoặc `[]`+warning đúng nghĩa | `GET /api/frame/<id>` 2 case: có data / chưa data |
| A6 | Envelope không vỡ | response giữ `success/data/message/meta` |
| A7 | Benchmark 30 query ghi log, nhãn smoke/quality rõ | `py scripts/benchmark.py --queries data/eval/queries.jsonl --top-k 30`; report path |
| A8 | Lint + compile | `ruff check backend/api scripts/benchmark.py` + `python -m compileall …` |
| A9 | Real OpenCLIP report (nếu chạy được) | report có `models_used=["openclip",…]` (KHÔNG "mock") + ≥20 verified GT |
| A10 | Mỗi file ≤200 dòng thay đổi/lần | `git diff --stat` từng commit |

---

## 7. ⚠️ RISK ASSESSMENT

| # | Rủi ro | Mức | Phòng tránh |
|---|---|---|---|
| **R1** | **OWNERSHIP `build_text_index.py`** — ✅ **GIẢI: Option A** | **Đã chốt** | **Retrieval mở rộng** `build_text_index.py` cho ASR/object (đúng W2 ownership). Leader **chỉ chốt schema canonical (§4) + verify integration**, KHÔNG sửa file này, KHÔNG commit chéo ownership. Retrieval bám §4.1–§4.4: ingest `transcript_unaccent`, recreate `asr_fts` đúng tokenizer, giữ guard `--overwrite` additive không phá `ocr_*`. |
| R2 | Schema ASR/object drift 3 nguồn (schema.sql / doc / runtime FTS) | Cao | Leader chốt canonical TRƯỚC khi ai code; ghi rõ runtime FTS phải khớp §4.2; verify A1 |
| R3 | Index rebuild phá `ocr_fts`/`ocr_results` W2 | Cao | Additive ALTER + `CREATE … IF NOT EXISTS`; A3 rerun no-op; không `DROP` ngoài guard `--overwrite` |
| R4 | Real benchmark vẫn OOM (lặp W2 `real_openclip_oom`) | Cao | Kaggle/Colab GPU; nếu fail → log **smoke + blocker rõ**, KHÔNG claim quality (mục 11) |
| R5 | `models_used` overclaim ASR/object khi chỉ fallback | TB | Chỉ thêm channel vào `models_used` khi không có warning `*_data_not_available`/`*_failed` |
| R6 | Hợp đồng `objects` count nhập nhằng (JSON `count?` vs DB không cột count) | TB | Chốt 1 row/instance §4.3; verify với Multimedia trước batch |
| R7 | Kéo sớm Tier 0 T0.1/T0.3 hoặc Tier 1 vào W3 | TB | W3 chỉ T0.2 (UI, role UI); **KHÔNG** mở `/api/search/event`, bảng `tracks`/`events`, clip-rerank, dense sampling |
| R8 | Role khác sửa `routes.py`/`schema.sql` lấn quyền | TB | Review chặn; tích hợp LLM auto-translate qua patch đề xuất Leader merge |
| R9 | Carryover auto-translate wiring đụng `routes.py` cùng lúc LLM | TB | Leader sở hữu merge điểm chạm; LLM đề xuất, không tự sửa |

---

## 8. 🚧 DEPENDENCIES

| Leader chờ | Từ ai | Blocking? |
|---|---|---|
| `data/asr/*.json`, `data/objects/*.json` đúng schema | Multimedia (3.1/3.2) | Cho benchmark đa kênh — KHÔNG block schema chốt |
| `asr_search.py`/`object_filter.py` | Retrieval (3.3) | Cho dispatch chạy thật — import-guard fallback nếu chưa có |
| `query_parser` output | LLM (3.5) | Cho auto-translate wiring — không block API skeleton |
| GPU/Kaggle | team | Cho real OpenCLIP — fallback smoke + blocker |

| Ai chờ Leader | Cần gì | Khi nào |
|---|---|---|
| Retrieval | Schema asr/object canonical + `/api/frame` shape | TRƯỚC khi index/search ASR/object |
| Multimedia | Hợp đồng objects (1 row/instance) + asr field | TRƯỚC khi batch |
| UI | `/api/frame` trả `asr[]`/`objects[]` shape | Cho detail panel |
| LLM | Dispatch hook `/api/search` | Cho wiring auto-translate |

---

## 9. ✅ QUYẾT ĐỊNH ĐÃ CHỐT (2026-06-04)

1. **R1 = Option A:** Retrieval mở rộng `build_text_index.py`; Leader chốt schema + verify, không sửa file Retrieval.
2. **Schema §4 = YES toàn bộ:** (a) `transcript_unaccent`; (b) `asr_fts` tokenizer+unaccent trong `schema.sql`; (c) `objects` 1 row/instance; (d) đồng bộ `ocr_fts` schema.sql.

> Gate đã mở. Thứ tự code: **schema gate (§4) TRƯỚC** (unblock Multimedia/Retrieval) → API `/api/frame`+dispatch → benchmark.

---

## 10. 🧾 APPROVED EXCEPTION (luật 200 dòng)

- **Chưa xin exception.** Dự kiến mỗi file ≤200 dòng/lần:
  - `schema.sql`/`database_schema.md`: ~30–50 dòng additive.
  - `routes.py`: `/api/frame` 2 helper + trigger ~ tách 2 commit (≤120 + ≤80).
  - `benchmark.py`: ~30 dòng.
- Nếu `/api/frame` + dispatch vượt 200 dòng/commit → tách commit, KHÔNG xin vượt.

---

## 11. 🧪 PLAN BENCHMARK REAL OPENCLIP (đóng gate W2)

| Mục | Chi tiết |
|---|---|
| **Môi trường** | Kaggle Notebook GPU (T4/P100) hoặc Colab — do `ViT-L-14` OOM CPU local (W2 `real_openclip_oom`) |
| **Dataset** | `data/eval/ground_truth_w2_verified.jsonl` (28 query verified ≥ ngưỡng 20); `sample_v001` 1185 frames |
| **Cấu hình** | 3 run: `vector_only` (`--use-ocr false`), `ocr_only`, `hybrid` (`--use-ocr true`) |
| **Lệnh** | `py -m uvicorn backend.app:app --port 8000` (real mode) → `py scripts/benchmark.py --queries data/eval/queries.jsonl --ground-truth data/eval/ground_truth_w2_verified.jsonl --top-k 20 --use-ocr <true/false>` |
| **Gate** | `hybrid p@10 ≥ vector_only p@10` → mới ghi "quality pass" |
| **Report path** | `data/eval/reports/benchmark_report_<ts>.json` — **chỉ commit report real** (`models_used` có `openclip`, KHÔNG `mock`). 2 file `2106*.json` mock giữ gitignore. |
| **Nếu OOM lại** | Log smoke + blocker `real_openclip_oom` trong `experiment_log.md`, **KHÔNG claim quality** |

---

## 12. ⛔ NON-GOALS W3 (chống scope creep / Tier guard)

- ❌ KHÔNG mở Tier 1: `tracks`/`events` schema, `/api/search/event`, `run_tracking.py`, `run_events.py`, `event_search.py` (W5+ GATED).
- ❌ KHÔNG kéo T0.1 (M11 clip-rerank) / T0.3 (M01 dense sampling) — đó là W4.
- ❌ KHÔNG sửa `VectorSearchEngine` interface (`engine.py`) — giữ `(query, top_k, video_ids)`.
- ❌ KHÔNG viết logic search/fusion/index (Retrieval) hay pipeline (Multimedia).
- ❌ KHÔNG đổi envelope API; chỉ THÊM field/warning.

---

## 📊 EXECUTION LOG

| Thời điểm | Action | Kết quả |
|-----------|--------|--------|
| 2026-06-04 | Contract APPROVED (§4 YES toàn bộ + R1=A) | ✅ |
| 2026-06-04 | Nhánh `feature/W3-leader-integration-benchmark` | ✅ từ develop `61d83d4` |
| 2026-06-04 | Schema gate: schema.sql + database_schema.md canonical | ✅ `ff92c8b` — FTS tokenizer/unaccent, objects 1-row/instance, đồng bộ ocr_fts |
| 2026-06-04 | API: dispatch đa kênh + /api/frame asr/object | ✅ `a25dc9e` — no-overclaim channel report (positive evidence) |
| 2026-06-04 | api_contract.md doc delta | ✅ `4504a29` |
| 2026-06-04 | benchmark.py label + honesty gate | ✅ `bff4246` |
| 2026-06-04 | **Bug fix**: startup vỡ trên DB cũ (CREATE INDEX cột chưa migrate) | ✅ `64e5fad` — bỏ unaccent btree index khỏi startup (runtime builder tạo); + UTF-8 stdout, classifier `fallback_data_missing` |
| 2026-06-04 | Verify: schema executescript trên copy DB cũ | ✅ frames/ocr preserved (A3) |
| 2026-06-04 | Verify: helper asr/object + _report_channels probe | ✅ no overclaim, ASR per-video overlap đúng |
| 2026-06-04 | Verify: regression `tests.test_ocr_retrieval` | ✅ 4 passed |
| 2026-06-04 | **Real benchmark** vector_only + hybrid (28 verified GT) | ✅ `0f2f5e1` — openclip_faiss (KHÔNG mock); vector_only p@10=0.0714 |
| — | Gate W2 đóng đầy đủ (ocr_only/hybrid có OCR data) | ⏳ Chờ handoff Multimedia/Retrieval W3 (OCR/ASR/object rows=0) |
| — | Review chéo 4 role W3 | ⏳ Chờ PR các role |
| — | build_text_index ASR/object (R1=A) | ⏳ Retrieval thực hiện, Leader verify |

### Lint/compile/verify gates đã chạy
- `ruff check backend/api/routes.py scripts/benchmark.py` → All checks passed
- `python -m compileall` / `py_compile` routes.py, benchmark.py → OK
- schema.sql executescript trên fresh DB + copy DB cũ → OK (migration-safe)
- FTS smoke: `asr_fts`/`ocr_fts` MATCH khử dấu (`chào`/`chao`) → OK
- `tests.test_ocr_retrieval` → 4 passed (không regression)

> Trạng thái: ✅ APPROVED + Leader-codeable W3 **DONE**. Còn lại phụ thuộc handoff cross-role (OCR/ASR/object data) và PR các role để review.

## 🔁 PHẢN HỒI REVIEW W3 (2026-06-04)

Review chéo trả verdict BLOCKED. Phân định theo phạm vi:

| Finding | Phán định | Hành động |
|---|---|---|
| **P1** `/api/search` ASR/object warning im lặng | ✅ ĐÚNG (Leader) | Đã sửa `c6e0d6c`: `_ensure_channel_warnings` emit `asr/object_data_not_available`. Verify: `use_ocr=false+use_asr=true` → warnings có, models=`[mock]` (no overclaim). |
| **P1** benchmark `quality_claimable=true` cho hybrid fallback / vector-only legacy bật nhầm ASR-object default | ✅ ĐÚNG (Leader) | Đã sửa: `channel_fallback` → fallback report `quality_claimable=false`; `benchmark.py --config vector_only|ocr_only|hybrid` gửi full filters, `--use-ocr false` giờ tắt cả ASR/object; report legacy được đánh dấu not-claimable. |
| **P1** thiếu test W3 | ✅ ĐÚNG (Leader) | Đã thêm `tests/test_w3_integration.py` (15 test sau review follow-up); suite 29 pass. |
| **P2** schema.sql header v1.1 | ✅ ĐÚNG | Đã bump v1.2. |
| **P0** `build_text_index` chưa ingest ASR/object | ⚠️ ĐÚNG hiện trạng, **SAI attribution** | File này **Retrieval-owned theo R1=A (User đã duyệt)** — KHÔNG phải Leader sửa. Verdict BLOCKED cho PR *Leader* trên cơ sở thiếu code *Retrieval* là sai phạm vi. Leader chốt schema + verify; Retrieval implement ingest + no-overwrite guard ASR/object. KHÔNG tự commit chéo (tránh lặp lỗi W2). |
| **P1** thiếu config `ocr_only` / gate W2 chưa đóng | ⚠️ ĐÚNG, **data-gated** | OCR/ASR/object rows = 0 → `ocr_only`/`hybrid` thật chưa chạy được; benchmark.py đã hỗ trợ 3 config qua flag. Đóng gate chờ handoff Multimedia/Retrieval (hoặc Kaggle §11). KHÔNG claim — log đã ghi `quality_claimable=false`. |
| **P2** untracked mock W2 reports + `prompt_playbook.md` | Ngoài phạm vi Leader W3 | Mock report W2 = backlog hygiene #6 (Retrieval); `prompt_playbook.md` không do contract này tạo. |

**Kết luận:** Mọi finding thuộc phạm vi Leader đã đóng (`c6e0d6c`). Phần còn khiến W3 chưa merge-able toàn cục là **cross-role** (Retrieval ingest + data handoff), không phải lỗi code Leader. PR Leader nên review theo Leader-scope.
