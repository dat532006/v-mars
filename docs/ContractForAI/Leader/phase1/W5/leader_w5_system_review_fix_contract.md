# 📜 CONTRACT: W5 — System Review Fix (Full-System Strict Review @ `develop`)

> **Role:** Leader / System Architect (điều phối fix cross-role)
> **Phase/Week:** Phase 1 → **W5**
> **Base:** `develop` @ `17927c5` · **Branch fix (đề xuất):** `feature/W5-fix-system-review` (base `develop`)
> **Nguồn:** Independent full-system review (READ-ONLY) ngày **2026-06-16**, có bằng chứng runtime (benchmark live + repro + DB/index inspect).
> **Trạng thái:** ✅ **APPROVED** — Leader (người) duyệt 2026-06-16, chọn **Option A** cho §3.1–3.4. Giao `fix-implementer` áp Nhóm A; Nhóm C tách carryover.
> **Applier:** Chỉ `fix-implementer` áp code-fix (sau approve). Reviewer độc lập re-verify từng mục. Agent KHÔNG tự ký APPROVED.

---

## 0. Tóm tắt & verdict review

**BLOCKED** cho mục tiêu "build trên dữ liệu thi thật". **P0=5 · P1=8 · P2=8.** Gate kỹ thuật xanh (ruff/format/compile/pytest 137-pass/CER 25.7%) **nhưng chất lượng retrieval ở cấu hình mặc định đang GIẢM điểm** so với baseline đơn kênh.

**Bằng chứng cốt lõi (live phiên review, engine thật `openclip_faiss`, GT 28 verified):**

| Config (current `develop`) | P@5 | P@10 | hit@10 | MRR |
|---|---|---|---|---|
| **vector_only** | **0.0929** | **0.0714** | **0.6071** | **0.2713** |
| hybrid **weighted-v2** (=`auto`, đường mặc định UI) | 0.0786 | 0.0607 | 0.5357 | 0.1912 |
| hybrid RRF | 0.0286 | 0.0571 | 0.5357 | 0.1199 |

→ Đo GT **lần đầu** cho weighted-fusion-v2 (#52): tốt hơn RRF nhưng **vẫn thua vector_only mọi metric** ⇒ **gate RT-P1-1 (`hybrid p@10 ≥ vector_only`) FAIL**. `SearchFilters` mặc định bật cả 3 kênh → request mặc định đi đúng đường bị giảm điểm.

---

## 1. Phân nhóm fix

- **Nhóm A — Code-fix áp ngay (fix-implementer):** P0-2, P0-4, P0-5, P1-1, P1-2, P1-3, P1-8, P1-4/5/6, các P2.
- **Nhóm B — Leader chốt quyết định TRƯỚC khi code (config/api_contract/schema-first):** §3 (4 quyết định) — gắn vào P0-1/P1-1/P1-3.
- **Nhóm C — Data rerun / env-gated (KHÔNG phải code, carryover W5):** P0-3 (ASR rerun), P1-7 (reconcile ingest). Không áp trong nhánh fix code.

**P0-1 là finding "kết quả" tổng** — đóng khi Nhóm A+B xong **và** re-benchmark đạt `weighted p@10 ≥ vector_only` trên ≥50 GT. Không mục con nào được claim "đóng RT-P1-1" đơn lẻ.

---

## 2. Bảng micro-task fix (file · owner · applier · verify)

| # | Sev | File:line | Owner (review-buddy) | Applier | Verify gate |
|---|---|---|---|---|---|
| F-1 | P0-2 | `backend/search/fusion.py:173-182,197-206` | Retrieval | fix-implementer | benchmark 3-config |
| F-2 | P0-4 | `pipelines/ocr_cascade.py:64-94` | Multimedia | fix-implementer | repro + pytest |
| F-3 | P0-5 | `backend/utils/translation_rules.py:88-103`, `query_parser_lexicon.py:81-108` | LLM | fix-implementer | unit dịch OOV |
| F-4 | P1-1 | `backend/search/object_filter.py:226` | Retrieval (+Leader api_contract) | fix-implementer | inspect channel_scores |
| F-5 | P1-2 | `backend/search/query_parser_rules.py:62,163-168` | LLM | fix-implementer | parse 6 query visual |
| F-6 | P1-3 | `configs/fusion_weights.w4.json` + `backend/search/fusion.py:143` | **Leader** (config) | fix-implementer (sau §3.3) | resolve_fusion_weights |
| F-7 | P1-8 | `backend/search/asr_search.py` (span-join) | Retrieval | fix-implementer | SQL overrun=0 |
| F-8 | P1-4 | `frontend/src/hooks/useSearch.ts:5,65-77`, `components/QueryBatchPanel.tsx:22-95` | UI | fix-implementer | grep + build |
| F-9 | P1-5 | `frontend/src/hooks/useSearch.ts:42-53`, `components/MainStatePanel.tsx:98-129` | UI | fix-implementer | render từ models_used |
| F-10 | P1-6 | `frontend/src/hooks/useSearch.ts:29-40,80-92`, `types/index.ts:28-42` | UI | fix-implementer | payload đủ field |
| F-11 | P2-2 | `pipelines/run_objects.py:101,155,167` | Multimedia | fix-implementer | --model khác |
| F-12 | P2-3 | `frontend/src/components/SubmitPanel.tsx:53-66` | UI | fix-implementer | payload QA |
| F-13 | P2-4 | `backend/utils/translation_rules.py:145-181` | LLM | fix-implementer | extract_asr_keywords |
| F-14 | P2-7 | `frontend/src/hooks/useSubmissionExport.ts:25-29` | UI | fix-implementer | key `file` |
| F-15 | P2-8 | `frontend/src/components/AsrPanel.tsx:67-76`, `ObjectPanel.tsx:94-102` | UI | fix-implementer | conf>1 → N/A |
| C-1 | P0-3 | data/asr + `pipelines/run_asr.py` (VAD) | Multimedia | **deferred** (env Py3.12+VAD) | overrun=0 sau rerun |
| C-2 | P1-7 | ingest loader (OCR/objects) | Leader integration | **deferred** | manifest==file==DB |

> Luật: mỗi file ≤200 dòng thay đổi/lần; KHÔNG đụng W1 (`data/frames|embeddings|indexes`), `schema.sql`, `data/raw`; KHÔNG ngụy tạo số/artifact; gate phải xanh sau mỗi task.

---

## 3. Quyết định Leader phải chốt KHI DUYỆT (schema-first, đánh dấu chọn ở §8)

**3.1 — Hành vi mặc định multi-kênh (gắn P0-1).**
Hiện `SearchFilters` mặc định `use_ocr=use_asr=use_objects=True` → đường giảm điểm.
- ☐ **(Khuyến nghị)** Đổi default sang **chỉ openclip** (`use_ocr/asr/objects=False`) tới khi gate RT-P1-1 đạt; bật lại từng kênh sau khi benchmark chứng minh có lợi.
- ☐ Giữ default hiện tại, chỉ sửa fusion (F-1) rồi đo lại.

**3.2 — `channel_scores.object` (gắn F-4/P1-1).** `api_contract.md:83` ví dụ `object:1.0`.
- ☐ **(Khuyến nghị)** Cho phép `channel_scores.object` = score thật (matched_count chuẩn hoá) để fusion phân biệt nội kênh; giữ `1.0` (nếu cần) ở field hiển thị `evidence.objects`. Leader cập nhật `api_contract.md` ghi rõ phân biệt fusion-input vs display.
- ☐ Giữ `1.0` cứng (chấp nhận object không phân biệt trong fusion).

**3.3 — Preset fusion cho `unknown`/no-preset (gắn F-6/P1-3).** `configs/fusion_weights.w4.json` Leader-owned.
- ☐ **(Khuyến nghị)** Thêm preset `default` ≈ `visual` (openclip trội) để query `unknown`/caller-`query_en` không tụt RRF; đồng thời parser KHÔNG emit `unknown` xuống fusion (map → `visual` + warning).
- ☐ Giữ nguyên, chỉ thêm warning `fusion_no_preset` để hết "im lặng".

**3.4 — Phạm vi nhánh fix.**
- ☐ **(Khuyến nghị)** Một nhánh `feature/W5-fix-system-review` gom code-fix Nhóm A, chia commit theo role; Nhóm C tách contract/issue riêng (env-gated).
- ☐ Tách nhánh theo role (4 nhánh) — chậm hơn, sạch ownership hơn.

---

## 4. Đặc tả fix chi tiết (cho fix-implementer)

### F-1 · P0-2 — Bỏ min-max, dùng max-normalization (fusion)
**Gốc:** `_normalize_channel_scores` ép top→1.0/đáy→0.0, xoá độ tự tin tuyệt đối + triệt tiêu hit vector tốt (cos0.40→0.0).
**Fix (Option A — primary):** đổi chuẩn hoá per-channel sang chia cho max (giữ độ lớn tương đối, không zero-clamp):
```python
def _normalize_channel_scores(channel, results):
    raw = [_score_for_channel(channel, r) for r in results]
    if not raw: return []
    hi = max(raw)
    if hi <= 0: return [0.0 for _ in raw]
    return [max(0.0, s) / hi for s in raw]
```
**Option B (nếu A vẫn FAIL gate):** giữ cosine thô cho openclip/siglip; chỉ chia-max kênh BM25; thêm floor tuyệt đối để loại kênh nhiễu. Thêm flag chọn normalizer trong config để so sánh.
**Verify (BẮT BUỘC):** chạy live 3-config (vector/weighted/rrf) trên GT; **chỉ nhận khi `weighted p@10 ≥ vector_only p@10`**. Nếu cả A,B không đạt → escalate Leader (cân nhắc 3.1 tắt default).

### F-2 · P0-4 — Sửa lệch index cascade OCR
**Gốc:** `vt_indices.append(i)` (`:85`, index list GỐC) dùng để gán vào list ĐÃ LỌC (`:92`) → IndexError / ghép sai text↔bbox khi box <`MIN_BOX_AREA` đứng trước box VietOCR.
**Fix:** lưu vị trí trong list đã-lọc: `vt_indices.append(len(paddle_texts) - 1)` (ngay sau khi append vào `paddle_texts` cho box được giữ + định tuyến VietOCR). Bỏ phụ thuộc `i`.
**Verify:** repro (box5x5 trước 2 box lớn low-conf) chạy KHÔNG IndexError + text VietOCR đúng box; thêm unit test; `pytest tests -q` xanh.

### F-3 · P0-5 — Cờ coverage dịch, chặn pass-through VN không-dấu
**Gốc:** từ accent chưa map bị xoá; từ không-dấu trông-ASCII bị pass-through; `translation_degraded=False` → không tín hiệu.
**Fix:** tính `coverage = #token_dịch / #token_nội_dung`; nếu `coverage < ngưỡng` (đề xuất 0.6) → thêm `parse_warnings += ["translation_low_coverage"]`; KHÔNG pass-through token VN không-dấu chưa map (giữ nguyên hoặc loại có cờ). KHÔNG đổi `configs/*` của Retrieval.
**Verify:** `translate_vi_to_en('con voi đang tắm dưới sông')` phải sinh cờ low-coverage; in→out 5 query OOV kèm warning; không regress 60 query in-sample.

### F-4 · P1-1 — Score object thật vào fusion (chờ §3.2)
**Fix:** `object_filter` đặt `channel_scores["object"] = normalized(matched_count|avg_confidence)`; giữ field hiển thị theo quyết định §3.2.
**Verify:** `filter_by_objects([{label:'person'}],10)` → `channel_scores.object` biến thiên giữa hit.

### F-5 · P1-2 — Cần cue OCR rõ trước khi lật type=ocr
**Fix:** trong `detect_query_type`, chỉ cho PROTECTED_TERM/allcaps đặt `query_type=ocr` khi có cue OCR tường minh (regex "chữ/biển/logo/text/dòng chữ"); nếu không → `mixed` (giữ openclip ≥0.24) và chỉ dùng tên riêng làm OCR *keyword*.
**Verify:** `parse_query('phố cổ … Hà Nội …')['query_type']` ≠ `ocr` (kỳ vọng `visual`/`mixed`); 6/60 query visual không còn bị dìm openclip.

### F-6 · P1-3 — Preset default + hết im lặng RRF (chờ §3.3)
**Fix:** theo §3.3 (Leader sửa `fusion_weights.w4.json`; fix-implementer wire warning/route).
**Verify:** `resolve_fusion_weights('unknown', {...})` ≠ `{}` (nếu chọn thêm preset) hoặc có warning `fusion_no_preset`.

### F-7 · P1-8 — Clamp span-join ASR theo duration (band-aid cho C-1)
**Fix:** join phía query: `... AND fr.timestamp <= MIN(s.end_time, v.duration)` (join thêm `videos v`). KHÔNG sửa data (đó là C-1).
**Verify:** `SELECT COUNT(*) ... WHERE end_time>duration+0.01` còn nhưng frame gắn không vượt duration; `/api/frame` không trả ASR cho ts>duration.

### F-8 · P1-4 — Khoá mock sau `VITE_USE_MOCK` + banner + chặn submit
**Fix:** mọi nhánh mock (`useSearch`, `useFrameDetail`, `useVideoPreview`, `QueryBatchPanel`) chỉ chạy khi `VITE_USE_MOCK==='true'`; thay `batch ?? mockBatch` bằng empty/error state thật; hiện banner "MOCK MODE" cố định; chặn `/api/submit` khi mock.
**Verify:** `npm run build` xanh; grep mock import chỉ sau env-gate; lỗi API hiện error chứ không hiện query giả.

### F-9 · P1-5 — Badge kênh theo `models_used` (không theo filter yêu cầu)
**Fix:** `applySearchResponse` lưu `res.meta.models_used`; badge ON/"đã chạy" drive từ `models_used` + warnings, không từ `appliedFilters`.
**Verify:** bật ASR khi data thiếu → KHÔNG hiện "ASR ON" xanh; `grep models_used frontend/src` > 1 hit.

### F-10 · P1-6 — Forward đủ filter + top_k
**Fix:** `normalizeSearchFilters` gửi thêm `use_openclip/use_siglip/use_caption/use_rerank/fusion_method/rerank_mode/objects/colors/time_range`; `top_k` lấy từ `filters.top_k` (bỏ hard-code 50); thêm `rerank_mode`/`fusion_method` vào type `SearchFilters`.
**Verify:** DevTools/network payload mang đủ field; bật được rerank/siglip/weighted từ UI.

### F-11..F-15 (P2): xem bảng §2 — sửa lần lượt, mỗi cái 1 commit nhỏ, không phá gate.

### C-1 · P0-3 (DEFERRED) — Rerun ASR thật
Rerun env Py3.11/3.12 + faster-whisper + `vad_filter=True` (clamp đơn thuần KHÔNG xoá boilerplate trong-biên) → re-ingest; manifest `model` phản ánh model thật. **Không nằm trong nhánh code-fix; tách carryover W5 (env-gated).**

### C-2 · P1-7 (DEFERRED) — Reconcile ingest count
Leader/integration tìm vì sao OCR manifest 1910 / file 900 / DB 1003 và objects 6051→6015; regenerate + re-ingest cùng một run. **Deferred.**

---

## 5. Thứ tự thực thi đề xuất (sau approve)
1. Tạo nhánh `feature/W5-fix-system-review` (base `develop`).
2. **F-1 trước tiên** (quyết định chất lượng) → re-benchmark ngay; nếu không đạt → áp 3.1 (tắt default) trước khi đi tiếp.
3. F-4, F-5, F-6, F-7 (các nguồn nhiễu fusion) → re-benchmark sau mỗi cái, ghi `experiment_log.md`.
4. F-3 (dịch) → test OOV.
5. F-2 (OCR cascade) + F-11.
6. UI: F-8 → F-9 → F-10 → F-12/F-14/F-15.
7. Gate đầy đủ §6 + cập nhật `experiment_log.md` (số thật, KHÔNG overclaim).

---

## 6. Gate verify (chạy thật sau MỖI nhóm)
```powershell
git branch --show-current
git diff --check origin/develop...HEAD            # exit 0
.\.venv\Scripts\ruff.exe check backend pipelines scripts tests
.\.venv\Scripts\ruff.exe format --check backend scripts
.\.venv\Scripts\python.exe -m compileall backend pipelines scripts
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest tests -q
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe pipelines\eval_ocr_cer.py   # CER ~25.7%
# Frontend: npm run lint && npx tsc --noEmit && npm run build
# Quality gate (BẮT BUỘC cho F-1/F-4/F-5/F-6/F-7):
#   start uvicorn → benchmark vector_only vs hybrid vs rrf trên GT → weighted p@10 ≥ vector_only
```

---

## 7. Bằng chứng review (tham chiếu)
- Live benchmark §0 (probe đã dọn; engine `openclip_faiss`, no fallback).
- `weighted_fuse` thật: Z(bm25 0.02)→rank1, C(cos0.40)→0.0.
- Repro `ocr_cascade.py:92` IndexError (standalone).
- Dịch: `"con voi đang tắm dưới sông" → "voi"`, warnings=[].
- DB: asr overrun 13/15 (v006 30s→59.98s); captions=0; không có SigLIP index.
- DB/index: frames=1185 == FAISS ntotal=1185, d=768, IP/normalized.

---

## 8. Phê duyệt (Leader — người ký)

| Vai trò | Tên | Quyết định | Ngày | Ghi chú |
|---|---|---|---|---|
| Leader / approver | dat532006 (người) | ☑ **APPROVE** | 2026-06-16 | "Approve, fix hết tất cả + double check" |

**Lựa chọn §3 (đã chốt):** 3.1 ☑**A** (default openclip-only tới khi gate đạt) · 3.2 ☑**A** (object score thật vào fusion, giữ 1.0 ở display) · 3.3 ☑**A** (thêm preset `default` + parser không emit `unknown`) · 3.4 ☑**A** (một nhánh `feature/W5-fix-system-review`)

> Sau khi Leader ký + chọn §3, mới giao `fix-implementer` áp Nhóm A theo thứ tự §5. Nhóm C tạo carryover riêng. **Chưa duyệt = chưa sửa.**
