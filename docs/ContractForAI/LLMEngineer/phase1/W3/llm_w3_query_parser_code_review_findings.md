# LLM W3 Query Parser — Code Review Findings (Consolidated)

> Reviewer: Independent reviewer (cross-role, strict mode)
> Role under review: LLM/Agent Engineer
> Phase 1 — W3 (2/6 → 8/6/2026) — Milestone MVP3: M08 LLM Query Decomposition
> Branch: `feature/W3-llm-query-parser`
> Base diff: `origin/develop...HEAD`
> Date: 2026-06-08 (bản hợp nhất 2 review độc lập + đã reproduce thực thi)
> Đối chiếu: `docs/TaskBrief/LLMEngineer/phase1/w3.md` · `docs/ContractForAI/LLMEngineer/phase1/W3/llm_w3_query_parser_contract.md` · `docs/Architecture/api_contract.md` · `docs/Modules/2.OnlineLayer/M08_QueryUnderstanding.md` · `docs/Conventions/{Rule.md,CodingStandard.md,WorkFlow.md}` · `docs/RoadMap/phase1_foundation/W3_HybridSearch.md`

---

## 0. VERDICT: 🔴 BLOCKED — không merge vào `develop`

**Tóm tắt:** Parser regex-fallback chạy được offline đúng kỳ vọng (API gated tắt mặc định, không import lậu, reuse W2 không fork, không đụng file Leader-owned). Tuy nhiên branch **BLOCKED** vì: (P0) contract chưa APPROVED mà đã implement + `git diff --check` fail; (P1) schema output thiếu field bắt buộc của brief (`query_variants_en`, `temporal_hint`), fallback sinh pseudo-English im lặng không cảnh báo, accuracy report thổi 100% trong khi thực đo 90%, và `use_vlm_rerank`/temporal-boost lệch chính contract §6.

**Đã verify bằng thực thi**, không chỉ đọc code: chạy `parse_query()` offline (chặn `urllib.request.urlopen`, `ENABLE_EXTERNAL_API=false`) trên 20 query của report + sample bắt buộc; đối chiếu `git diff --numstat`, `git diff --check`, `Select-String` contract status. Các khẳng định dưới đây dựa trên reproduce.

---

## 1. Phạm vi review (attribution)

6 file là sản phẩm LLM trong diff `origin/develop...HEAD` (+960 dòng):

| File | Loại | Dòng (git --numstat) |
|---|---|---|
| `backend/search/query_parser.py` | [NEW] code chính | 191 |
| `backend/search/query_parser_rules.py` | [NEW] rule helpers | 250 |
| `tests/test_query_parser.py` | [NEW] test | 79 |
| `docs/ContractForAI/LLMEngineer/phase1/W3/llm_w3_query_parser_contract.md` | contract | 270 |
| `docs/ContractForAI/LLMEngineer/phase1/W3/query_parser_accuracy_report.md` | accuracy report (evidence) | 97 |
| `docs/ContractForAI/LLMEngineer/phase1/W3/auto_translate_wire_proposal.md` | proposal (cross-role) | 73 |

**KHÔNG tính lỗi cho LLM:** `backend/api/routes.py`, `backend/database/schema.sql` (Leader-owned, không đụng — verified `git diff --stat` rỗng); `backend/utils/translation*.py` (W2 đã merge, reuse qua re-export, không sửa).

---

## 2. Bảng đối chiếu DoD (`w3.md` §DEFINITION OF DONE)

| # | DoD item | Trạng thái | Bằng chứng |
|---|---|:---:|---|
| 1 | W3 contract approve **trước khi** code | 🔴 FAIL | contract:6 `CONTRACT ONLY`; §13 stop-condition — xem P0-1 |
| 2 | Parse 20 query → JSON đúng >80%, có fallback offline | 🟡 PARTIAL | thực đo 90% (>80% ✓) nhưng report ghi sai 100% — xem P1-3 |
| 3 | Output có `query_en`/`variants`/`ocr_keywords`/`query_type`/`answer_mode` | 🟡 PARTIAL | thiếu `query_variants_en` + `temporal_hint` của brief — xem P1-1 |
| 4 | Auto-translate wiring vào `/api/search` (qua Leader) hoạt động, không raw VI vào CLIP | 🟠 CHƯA ĐÓNG | proposal đúng ownership; runtime chưa đóng — cross-role, xem P1-5 |
| 5 | Accuracy report ghi log; API ngoài tắt mặc định | 🟡 PARTIAL | report có; API off default ✓; số liệu sai — P1-3 |
| 6 | Code trên nhánh `feature/W3-llm-query-parser` | ✅ PASS | đúng nhánh |

---

## 3. P0 — BLOCKER (chặn cứng)

### 🔴 P0-1 — Contract W3 chưa APPROVED nhưng đã implement đầy đủ

- **Vị trí:** `docs/ContractForAI/LLMEngineer/phase1/W3/llm_w3_query_parser_contract.md:6` và §13 (dòng 261–270).
- **Evidence:** `Status: CONTRACT ONLY — stop after this file; do not implement until approved.` §13 yêu cầu chỉ code khi nhận `Approve`/`Bắt đầu code`/`Bắt đầu implement`. `Select-String -Pattern "Trạng thái:.*APPROVED"` trên cả thư mục W3 → **0 match**. Trong khi đó parser/tests/report đã commit đầy đủ.
- **Doc vi phạm:** `w3.md:80` (DoD #1) + WorkFlow contract-first.
- **Hướng xử lý (Leader/User thực hiện, không phải LLM tự sửa nội dung approve):**
  1. Leader review contract, nếu chấp nhận → sửa dòng 6 thành `> Trạng thái: APPROVED — <tên Leader>, 2026-06-0X` và thêm 1 dòng evidence (link tin nhắn/PR comment Approve).
  2. Nếu chưa duyệt được trong tuần → đánh dấu implement là **pending**, không merge; carry sang đầu W4.
- **Verify:** `Select-String -Path docs\ContractForAI\LLMEngineer\phase1\W3\*.md -Pattern "Trạng thái:.*APPROVED"` phải có hit.

### 🔴 P0-2 — `git diff --check` FAIL

- **Vị trí:** 3 docs W3 (`auto_translate_wire_proposal.md:3-4`, `llm_w3_query_parser_contract.md:3-5,270`, `query_parser_accuracy_report.md:3-4`).
- **Evidence:** gate `git diff --check origin/develop...HEAD` → exit 2: 7 `trailing whitespace` + 1 `new blank line at EOF`. (Là markdown hard-break `  `, nhưng vẫn vi phạm hard gate.)
- **Hướng xử lý:**
  - Trim trailing space ở các dòng blockquote header; bỏ blank-line cuối contract. PowerShell gợi ý:
    ```powershell
    Get-ChildItem docs\ContractForAI\LLMEngineer\phase1\W3\*.md | ForEach-Object {
      (Get-Content $_ -Raw) -replace "[ \t]+(\r?\n)", '$1' -replace "(\r?\n)+\z", "`n" |
        Set-Content -NoNewline $_ -Encoding utf8
    }
    ```
  - Nếu cần giữ markdown line-break: thay 2 space cuối dòng bằng cú pháp `\` hoặc gộp về 1 dòng/blockquote.
- **Verify:** `git diff --check origin/develop...HEAD` → exit 0.

---

## 4. P1 — MAJOR

### 🟠 P1-1 — Schema output thiếu field bắt buộc của brief (`query_variants_en`, `temporal_hint`)

- **Vị trí:** `backend/search/query_parser.py:79-96` (`_parse_with_regex` return dict); test khóa cứng schema tại `tests/test_query_parser.py:33-50`.
- **Evidence (reproduce):** `set(parse_query(...).keys())` → thiếu `temporal_hint` (không có ở đâu) và `query_variants_en` (chỉ có `query_variants`). `build_search_payload()` có `query_variants_en` nhưng **vẫn không có** `temporal_hint`.
- **Doc vi phạm:** `w3.md:37` liệt kê rõ `{… query_variants_en … temporal_hint}`. Contract §3 (chưa-approved) tự đổi `query_variants_en`→`query_variants` và bỏ `temporal_hint` → **không dùng được để miễn trừ** (contract chưa hiệu lực). `temporal_hint` thiếu trùng đúng gap event/temporal đã ghi nhận của V-MARS.
- **Hướng xử lý chi tiết:**
  1. **Bổ sung `temporal_hint`** — suy ra nhẹ từ rule temporal sẵn có. Thêm vào `query_parser_rules.py`:
     ```python
     TEMPORAL_REL = [
         ("sau khi", "after"), ("trước khi", "before"),
         ("trong khi", "during"), ("khi", "during"),
         ("lúc", "at"), ("chuỗi", "sequence"), ("đoạn", "sequence"),
     ]

     def infer_temporal_hint(query: str) -> dict[str, str] | None:
         """Return {relation, anchor} when a temporal cue is present, else None."""
         lower = query.lower()
         for cue, rel in TEMPORAL_REL:
             idx = lower.find(cue)
             if idx != -1:
                 anchor = query[idx + len(cue):].strip(" ,.")
                 return {"relation": rel, "anchor": anchor}
         return None
     ```
     Rồi trong `_parse_with_regex` thêm key `"temporal_hint": infer_temporal_hint(query)`.
  2. **Phơi `query_variants_en` trong QueryPlan** — giữ `query_variants` cho M08 nội bộ nhưng thêm alias chuẩn API:
     ```python
     "query_variants": variants,
     "query_variants_en": variants,   # alias khớp brief w3.md:37 + W2 handoff field
     "temporal_hint": infer_temporal_hint(query),
     ```
     (Khi API path bật, nhớ map đồng bộ ở `_normalize_plan`.)
  3. **Cập nhật test** `tests/test_query_parser.py:33` — thêm `"query_variants_en"`, `"temporal_hint"` vào set kỳ vọng + 1 assert: với `"sau khi xe buýt đi qua"` thì `plan["temporal_hint"]["relation"] == "after"`.
  4. Nếu muốn giữ schema gọn theo contract → **phải approve contract đổi field-list trước**, không tự quyết.
- **Verify:** `assert {"query_variants_en","temporal_hint"} <= set(parse_query("sau khi xe buýt đi qua").keys())`.

### 🟠 P1-2 — Fallback sinh pseudo-English im lặng, không cảnh báo (raw VI lọt CLIP)

- **Vị trí:** `backend/search/query_parser.py:69-76` (`_parse_with_regex`, `warnings` chỉ gồm `empty_query`/`multi_signal_query`).
- **Evidence (reproduce):** `parse_query("xe máy chạy qua ngã tư ban đêm")["query_en"] == "motorbike riding qua news"` — "qua" lọt nguyên, "ngã tư" bị rớt, "ban đêm"→"news"; `parse_warnings == []`. Output non-empty nên qua assert `query_en` truthy nhưng là English rác đưa thẳng vào OpenCLIP.
- **Doc vi phạm:** `w3.md` rủi ro "Raw Vietnamese lọt vào OpenCLIP → warning khi fallback"; M08 yêu cầu VI→EN chính xác (`M08_QueryUnderstanding.md`). Bài học W2 P1-3: warning phải đúng nghĩa engine-degraded, không im lặng.
- **Hướng xử lý chi tiết:** thêm **residual-token guard** sau khi dịch. Tận dụng `_has_vietnamese` (đã re-export từ `translation.py`) + tập VI function-word không dấu hay lọt:
  ```python
  from backend.utils.translation import _has_vietnamese

  _RESIDUAL_VI = {"qua", "nga", "tu", "ban", "dem", "khi", "luc", "truoc", "sau"}

  def _translation_degraded(query_en: str) -> bool:
      if _has_vietnamese(query_en):          # còn dấu tiếng Việt
          return True
      tokens = {t.lower() for t in re.findall(r"\w+", query_en)}
      return bool(tokens & _RESIDUAL_VI)     # còn token VI không dấu
  ```
  Trong `_parse_with_regex`:
  ```python
  query_en = translate_vi_to_en(query)
  ...
  if query and _translation_degraded(query_en):
      warnings.append("translation_degraded")
  ```
  - Tài liệu hóa: `translation_degraded` (dịch sót, vẫn search được nhưng giảm tin cậy) khác `translation_not_available` (route-level, khi `query_en` rỗng hẳn). Giữ phân biệt 2 warning.
  - **Add test sample bắt buộc:** `"xe máy chạy qua ngã tư ban đêm"` → assert `"translation_degraded" in plan["parse_warnings"]`.
- **Verify:** reproduce offline + assert warning xuất hiện.

### 🟠 P1-3 — Accuracy report overclaim 100% (thực đo 90%)

- **Vị trí:** `docs/ContractForAI/LLMEngineer/phase1/W3/query_parser_accuracy_report.md:50-73`.
- **Evidence (reproduce):** chạy lại đúng 20 query của bảng (offline, network blocked) → **18/20 = 90%** trên `query_type`; `answer_mode` 20/20. Hai dòng SAI report đánh PASS:
  - #3 `khung hình có chữ Vietnam hoặc Vietnamese trong bản tin`: report `mixed`, thực ra **`ocr`**.
  - #19 `VinFast VF9 màu trắng được trưng bày`: report `mixed`, thực ra **`ocr`**.
  - Test chỉ enforce `correct/len >= 0.8` (`test_query_parser.py:60`) nên "tests pass" KHÔNG chứng minh 100%.
- **Doc vi phạm:** P2-c (nhãn report đúng số) + nguyên tắc không claim accuracy cao hơn thực tế. (Lưu ý công bằng: đây là regex_fallback offline, KHÔNG phải personal-key smoke giả-official.)
- **Hướng xử lý:**
  1. Sửa dòng 73: `query_type 18/20 = 90%`, `answer_mode 20/20 = 100%`, `both 18/20 = 90%`.
  2. Đổi cột Result của #3, #19 từ `PASS` → `FAIL (got ocr, expected mixed)`.
  3. Thêm 1 dòng phân tích: tại sao 2 query này rơi về `ocr` (token title-case `Vietnam`/`Vietnamese`/`VinFast`/`VF9` kích hoạt nhánh OCR trước khi gộp `mixed`) → nếu muốn đúng `mixed` thì điều chỉnh priority detect (xem ghi chú P1-4).
  4. Gắn nhãn rõ "evidence: offline regex_fallback, không phải official 50-query gate (mục tiêu 25/6)".
- **Verify:** re-run script 20 query, so expected↔actual → khớp số mới.

### 🟠 P1-4 — `use_vlm_rerank` + temporal boosts lệch chính contract §6

- **Vị trí:** `backend/search/query_parser_rules.py:147,152`.
- **Evidence:**
  - Dòng 152: `strategy["use_vlm_rerank"] = query_type in {"visual","object","mixed","kis","temporal"}` → `True` cho nhiều type, nhưng contract §6 dòng 149 ghi rõ **`use_vlm_rerank=false` mặc định** (W3 chưa yêu cầu rerank thật). Report schema (dòng 41) cũng in `"use_vlm_rerank": true`.
  - Dòng 147: `temporal: _boosts(1.0, 1.0, 1.0, 1.0)` nhưng contract §6 dòng 145 = `(visual 1.0, ocr 0.5, asr 0.5, object 0.5)`.
- **Doc vi phạm:** contract §6 (self-spec) — implement lệch spec im lặng, bật một feature tốn kém chưa được duyệt.
- **Hướng xử lý (chọn 1, không để lệch ngầm):**
  - **(A) Khớp code về contract** (khuyến nghị cho W3):
    ```python
    "temporal": _boosts(1.0, 0.5, 0.5, 0.5),
    ...
    strategy["use_vlm_rerank"] = False   # W3: rerank chưa bật; gate qua config/Leader sau
    ```
    Thêm test: `assert build_search_strategy("visual")["use_vlm_rerank"] is False`.
  - **(B) Nếu thực sự muốn bật rerank/đổi boost** → cập nhật contract §6 tường minh + lý do, và **đo lại accuracy** sau khi đổi (vì boost đổi có thể đổi routing).
- **Verify:** `assert build_search_strategy("temporal") == {"boost_visual":1.0,"boost_ocr":0.5,"boost_asr":0.5,"boost_object":0.5,"use_vlm_rerank":False}`.

### 🟠 P1-5 — Cross-role: runtime carryover auto-translate chưa đóng (KHÔNG phải LLM bug)

- **Bản chất:** đây là **cross-role DoD/carryover blocker**, không phải lỗi code LLM-owned.
- **Evidence:** `auto_translate_wire_proposal.md:5` "proposal only, routes.py not modified" — LLM đã đề xuất **đúng ownership**. Runtime chưa đóng: `backend/api/routes.py:83-85` `_get_vector_query` vẫn `_get_translated_query(request) or request.query` → còn raw-query fallback, parser chưa được gọi trong route. `routes.py` là **Leader-owned**, LLM branch không được tự sửa.
- **Hướng xử lý:** LLM giữ nguyên proposal; **Leader merge** wiring theo `auto_translate_wire_proposal.md` (gọi `build_search_payload` khi request thiếu `query_en`/`query_variants_en`), set `translation_not_available` đúng nghĩa. Không yêu cầu LLM branch đụng `routes.py`. Ghi nhận carryover này vào weekly report như mục chờ Leader.
- **Verify (sau khi Leader merge):** request chỉ có `query_vi` → response `data.query_plan` có `query_en` sinh tự động, không encode raw VI vào CLIP.

---

## 5. P2 — MINOR

### 🟡 P2-1 — `query_parser_rules.py` 250 dòng > luật 200 dòng/lần
- **Vị trí:** `backend/search/query_parser_rules.py` (`git diff --numstat` = 250).
- **Doc vi phạm:** WorkFlow/VibeCode "200 dòng/lần".
- **Hướng xử lý:** tách phần dữ liệu thuần (`COLOR_MAP`, `OBJECT_MAP`, `NUMBER_WORDS`) sang `query_parser_lexicon.py`; rules còn lại logic < 200 dòng. (Lưu ý khi thêm `infer_temporal_hint`/`_translation_degraded` ở P1 thì càng nên tách trước.)
- **Verify:** `git diff --numstat origin/develop...HEAD` mỗi file ≤ 200.

### 🟡 P2-2 — Report ghi "ruff not available" nhưng ruff chạy PASS được
- **Vị trí:** `query_parser_accuracy_report.md:85-90`.
- **Hướng xử lý:** chạy `.\.venv\Scripts\ruff.exe check backend\search backend\utils` (đã PASS trong review) và cập nhật bằng chứng thật thay cho "No module named ruff".

---

## 6. Ownership audit

| Path | Owner | Đụng? | Verdict |
|---|---|:---:|---|
| `backend/search/query_parser.py` (NEW) | LLM | ✅ | OK |
| `backend/search/query_parser_rules.py` (NEW) | LLM | ✅ | OK (250 dòng — P2-1) |
| `backend/utils/translation*.py` | LLM | ❌ không sửa | OK — reuse qua re-export, không fork |
| `backend/api/routes.py` | **Leader** | ❌ KHÔNG đụng | ✅ PASS |
| `backend/database/schema.sql` | **Leader** | ❌ KHÔNG đụng | ✅ PASS |

Không import lậu: chỉ `urllib` stdlib cho Gemini path (không `google-generativeai`); `ENABLE_EXTERNAL_API` default `false` (`query_parser.py:187`); không hardcode key (env-only). P2-d Tier-1 gated: không lộ `/api/search/event`, `query_type=temporal` không kéo schema events sớm — PASS.

---

## 7. Accuracy (REAL vs SMOKE)

| Evidence | Loại | Kết quả |
|---|---|---|
| 20 query report (self-labeled) | offline `regex_fallback`, REAL | **18/20 = 90%** type · 20/20 answer_mode (report ghi sai 100%) |
| Personal-key smoke | — | **Không dùng** (network blocked, `parse_method=regex_fallback`) — không có smoke giả-official |
| 50 verified query (mục tiêu 25/6) | official | Chưa chạy, không claim |

---

## 8. Tests Run / Notes

- `ruff check backend\search backend\utils` → ✅ All checks passed.
- `python -m compileall backend\search backend\utils` → ✅ exit 0.
- `pytest tests\test_query_parser.py tests\test_translation.py -q` → ✅ 10 passed (W2 không regress).
- Offline no-network gate (`ENABLE_EXTERNAL_API=false`, chặn `urlopen`) → ✅ `regex_fallback`, không gọi mạng.
- `git diff --check` → ❌ FAIL (P0-2). Contract APPROVED grep → ❌ no match (P0-1).
- `pytest backend -q` → **0 test collect**: test nằm ở `tests/`, không phải `backend/` → **vấn đề path của lệnh gate, KHÔNG phải thiếu test**.
- **Local workspace noise (không phải finding của branch):** `git status` có 3 untracked unrelated (`data/eval/reports/benchmark_report_20260530_*.json`, `docs/Conventions/prompt_playbook.md`) + tồn tại `.pytest_cache` local. Ghi lại để reviewer sau không hiểu nhầm là sản phẩm branch này.

---

## 9. Điều kiện gỡ BLOCKED → re-review

1. [P0-1] Contract → `Trạng thái: APPROVED` (chữ ký + ngày + evidence).
2. [P0-2] `git diff --check` xanh.
3. [P1-1] Thêm `query_variants_en` + `temporal_hint` vào QueryPlan; cập nhật `set(plan)` trong test + assert temporal_hint. (Hoặc contract approved đổi field-list.)
4. [P1-2] Residual-VI guard → `parse_warnings=["translation_degraded"]`; add test sample `"xe máy chạy qua ngã tư ban đêm"`.
5. [P1-3] Sửa report 100% → 90%, đánh dấu #3/#19 FAIL + giải thích.
6. [P1-4] Khớp `use_vlm_rerank=false` + temporal boosts với contract §6 (hoặc cập nhật §6 + đo lại).
7. [P1-5] *(cross-role, không chặn riêng LLM)* Leader merge runtime wiring theo proposal.
8. [P2-1, P2-2] Tách lexicon < 200 dòng; cập nhật bằng chứng ruff.

> Sau khi (1)–(6) xong + tách P2, branch đủ điều kiện re-review để chuyển APPROVE / CONDITIONAL.
