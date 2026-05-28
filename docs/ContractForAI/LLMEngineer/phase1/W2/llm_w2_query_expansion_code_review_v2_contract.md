# Code Review Contract v2 — LLM W2 Query Expansion

> **Role under review:** LLM/Agent Engineer
> **Phase 1 — W2** (26/5 → 1/6/2026)
> **Branch:** `feature/W2-llm-query-expansion`
> **Base commit của v2:** `3fde2a3` (sau `8275906` fix-blockers + `3fde2a3` ruff format)
> **Reviewer:** Leader (cross-role)
> **Date:** 2026-05-27
> **Liên hệ:** review v1 ở `llm_w2_query_expansion_code_review_findings.md` (§1..§10). File v2 này tự-đứng — LLM Engineer chỉ cần đọc file này để biết toàn bộ việc còn lại.

---

## 0. VERDICT v2: 🔴 BLOCKED

Lý do: BLOCKER-2 (eval log honesty, taskbrief DoD #5) **regression dưới dạng mới** — q032 ship `"a a car s t store or m t ti n nh"` (gibberish) nhưng eval log gắn `quality: pass + query_en_clean: true`, Summary còn ghi `Clean pass: 20/20`. Đây là cùng pattern "claim pass giả" mà BLOCKER-2 v1 đã chỉ ra, không phải bug code mới phát sinh. Đồng thời lộ ra bug `_clean_english` decomposition gốc gây gibberish lan rộng.

Code path required cases (xe máy đỏ / UBND / Hà Giang / 3 người áo xanh / VTV+VinFast) **vẫn pass**, không bị regress; vấn đề là honesty + edge-case decomposition.

---

## 1. Đối chiếu DoD (taskbrief `w2.md`) — trạng thái hiện tại

| # | DoD | Trạng thái | Note |
|---|---|:---:|---|
| 1 | Contract approve trước khi code | ⚠️ N/A | Không verify được từ repo |
| 2 | Strategy primary/fallback rõ | ✅ PASS | Contract §5 + Risk Log §8 đồng bộ |
| 3 | `backend/utils/translation.py` tồn tại | ✅ PASS | 285 dòng (Minor: tự claim "<200" sai) |
| 4 | `"xe máy đỏ"` → 3 variants | ✅ PASS | manual + unit test PASS |
| 5 | 20-query eval pass/needs_fix/bad rõ | 🔴 **FAIL** | q032/q017 stamp pass cho gibberish; Summary false; note 20/20 copy-paste |
| 6 | OCR keywords/tên riêng preserve | 🟡 PARTIAL | acronym + Title-case OK; q017 over-extract `Vietnamese trong bản tin` |
| 7 | Handoff fields ghi rõ | ✅ PASS | `retrieval_handoff_w2.md` |
| 8 | `query_en`→vector / `ocr_keywords`→OCR | ✅ PASS | Contract rule rõ |
| 9 | Trên đúng nhánh | ✅ PASS | |

7/9 đạt + 1 PARTIAL + 1 **FAIL chính**.

---

## 2. ĐÃ FIX (verified) — không cần làm lại

Verified bằng cách pull về, đọc code, chạy thật 10 case + 5 unit test thủ công, đối chiếu file. Các điểm dưới đây **không** cần đụng nữa:

| ID v1 | Fix đã verify | Bằng chứng |
|---|---|---|
| BLOCKER-1 (residual VN diacritic) | `_clean_english` + `_has_vietnamese()` guard | 10/10 case test không còn ký tự VN có dấu trong `query_en`. *Vẫn còn vấn đề fragment ASCII — xem §3.* |
| MAJOR-1 (API mâu thuẫn / lệch model) | Code env `GEMINI_MODEL` default `gemini-2.5-flash` khớp log; experiment_log gỡ claim `API path: PASS` | grep `API path: PASS` → empty; [translation.py:146](../../../../backend/utils/translation.py) |
| MAJOR-2 (variants 3–5 cho query thường) | Generic fallback branch + synonym map | q001=4, q002=4, q004=4, q006=5, q031=4 variants |
| MAJOR-3 (Title-case OCR cue) | `_CUE_RE` + cue-loop bắt sau `chữ/text/logo/biển/dòng chữ` | `Vietnam`, `Vietnamese`, `Hanoi` được bắt. *Còn over-extract — xem §3.* |
| MAJOR-3 (Hanoi or Hanoi duplicate) | Hardcode dedupe regex | q023 ship `"frame containing text Hanoi"` không trùng. *Sót Mui Ne — xem §3.* |
| MAJOR-4 (mock benchmark artifact) | `data/eval/reports/benchmark_report_20260526_080703.json` deleted; experiment_log ghi rõ artifact cũ không phải LLM evidence | pull diff: `delete mode 100644` |
| MAJOR-5 (Risk Log Planned) | 6 mục → Done/Mitigated, 3 → Active/Pending | contract §8 |
| MAJOR-5 (Contract Status line 8) | `CONTRACT ONLY` → `IMPLEMENTED ... pending re-review` | [contract:8](llm_w2_query_expansion_contract.md) |
| Unit test | `tests/test_translation.py` 5/5 PASS manual run | (pytest local không có, import + invoke trực tiếp) |
| Roadmap re-baseline | W2_OCR.md:105 tách owner LLM/W2 ↔ Leader/Retrieval/W3 | đã sửa bởi Leader 2026-05-27 |
| Handoff deferral note | "Runtime integration ... deferred W3" | `retrieval_handoff_w2.md` đầu file |

---

## 3. CÒN LỖI — phân loại + bằng chứng

### 🔴 BLOCKER v2-1 — Eval log dishonesty regression (DoD #5 FAIL)

**Trạng thái:** v1 BLOCKER-2 đã chấm lại lần 1; v2 phát hiện chấm lại vẫn không trung thực với entry decomposition.

**Bằng chứng (đã verify đọc trực tiếp):**

| Entry | `query_en_generated` | Eval stamp |
|---|---|---|
| q032 | `"a a car s t store or m t ti n nh"` | `quality: pass`, `query_en_clean: true` |
| q017 | `"frame containing text Vietnam or Vietnamese in b n tin"` | `quality: pass`, `query_en_clean: true` |
| q025 | `"frame containing text Mui Ne or Mui Ne"` (duplicate) | `pass` |
| Summary | `Clean pass: 20/20 / Needs fix: 0/20` | factually sai (≥2 entry là gibberish/duplicate) |
| Notes 20/20 | giống hệt nhau, copy-paste | không grade thật |

Vi phạm taskbrief 2.6A Logic Key #5 *"không claim pass giả"* và DoD #5 *"pass/needs_fix/bad **hoặc blocker rõ**"*.

### 🔴 BLOCKER v2-2 — `_clean_english` decomposition lan rộng (gốc của v2-1)

**Trạng thái:** bug code thật, là nguyên nhân v2-1.

**Root cause:** [translation.py:176](../../../../backend/utils/translation.py)
```python
tokens = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?", text)
clean = [token for token in tokens if not _VI_RE.search(token)]
```
Regex greedy-extract chuỗi ASCII liên tiếp → từ tiếng Việt xen ký tự có dấu (`sát`, `mặt`, `bản`, `nhà`, `phường`, `nhanh`…) **bị bẻ thành mảnh ASCII** (`s`,`t`,`m`,`b`,`nh`,`ph ng`,`nhanh`). Mảnh không có diacritic → `_has_vietnamese()` trả `False` → guard không bắt → ship gibberish.

**Verified bằng stress-test:**

| Input | Output (đã ship logic) |
|---|---|
| `một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà` (q032) | `a a car s t store or m t ti n nh` |
| `các con chó mèo` | `con ch m o` |
| `biển hiệu UBND phường 5 màu đỏ` | `sign UBND ph ng 5 red` |
| `chiếc xe ô tô màu trắng chạy nhanh giữa các tòa nhà cao tầng tại Sài Gòn` | `c nh a xe white car riding nhanh among t a nh cao t ng t i Saigon` |

### 🟠 MAJOR v2-A — Dedupe `or X or X` chỉ bắt `Hanoi`

[translation.py:223](../../../../backend/utils/translation.py) hardcode `\b(Hanoi)\s+or\s+\1\b`. Verified q025 ship `"frame containing text Mui Ne or Mui Ne"`. Pattern tương tự áp dụng cho `Hoi An / Saigon / Vietnam / Mui Ne`.

### 🟠 MAJOR v2-B — `extract_ocr_keywords` cue-chunk over-extract

[translation.py:188-198](../../../../backend/utils/translation.py): với cue match, split chỉ trên `hoặc|or|,|/|.|;` → các connective khác (`trong`, `của`, `về`) **không là delimiter** nên đuôi VN dính kèm. Đồng thời line 197 dùng `re.search` rồi append **cả chunk** thay vì chỉ token Title-case khớp.

**Verified:** q017 OCR ship `['Vietnam', 'Vietnamese trong bản tin']` — `Vietnamese trong bản tin` là sai, đáng ra chỉ `Vietnamese`.

### 🟠 MAJOR v2-C — Vietnamese không-dấu leak (real-world query pattern)

User search thực tế thường gõ không dấu (`xe`, `nhanh`, `cua hang`, `nha`). Vì `_PHRASES`/`_WORDS` keys đều có dấu → input không dấu **không match** → token leak nguyên. Verified trong stress-test "long-real": `xe`, `nhanh` ASCII passthrough vào `query_en`.

### 🟡 MINOR v2

| ID | Mô tả | File:line |
|---|---|---|
| v2-m1 | Trailing whitespace contract lines 3–7 (carry từ v1 MINOR-2 — LLM claim `git diff --check PASS` không chính xác) | [contract:3-7](llm_w2_query_expansion_contract.md) |
| v2-m2 | File `translation.py` 285 dòng vs claim "<200 lines" trong Risk Log §8 | [contract:336](llm_w2_query_expansion_contract.md) |
| v2-m3 | Plural disagreement: `nhiều xe máy → many motorbike` (thiếu `s`) | dict |
| v2-m4 | Số "5" không trong `_WORDS` → `có 5 chiếc xe máy → with 5 a red motorbike` | dict |
| v2-m5 | Eval log notes 20/20 giống hệt nhau copy-paste | eval log |
| v2-m6 | `tests/test_translation.py` thiếu test chống decomposition gibberish | tests |
| v2-m7 | q032 variant thứ 2 nhân bản gibberish: `"a a vehicle s t store or m t ti n nh"` (do branch `ô tô`) | code logic |

---

## 4. CÁCH SỬA CHI TIẾT

### Fix BLOCKER v2-2 + BLOCKER v2-1 (giải quyết cả hai cùng một patch code + 1 patch eval)

**4.1 Patch code — `_clean_english` token-level guard** (`backend/utils/translation.py`, hàm `_clean_english`):

```python
def _clean_english(text: str) -> str:
    # 1. Đảo trật tự adj sau noun cho màu sắc trước khi tokenize.
    text = re.sub(
        r"\b(motorbike|car|bus|bicycle)\s+(red|blue|yellow|white|black|orange|purple)\b",
        r"\2 \1", text, flags=re.I,
    )
    # 2. Token hoá theo whitespace (KHÔNG dùng ASCII-greedy regex như trước).
    #    Nếu token gốc chứa BẤT KỲ ký tự VN có dấu nào → drop NGUYÊN token,
    #    không giữ lại mảnh ASCII (đây là gốc của gibberish q032/q017).
    raw = text.split()
    cleaned: list[str] = []
    for tk in raw:
        if _VI_RE.search(tk):
            continue  # token có diacritic → drop hẳn
        # Strip punctuation rìa rồi loại fragment 1 ký tự (trừ "a"/"i" hợp lệ).
        core = tk.strip(".,;:()[]{}\"'")
        if not core:
            continue
        if len(core) == 1 and core.lower() not in {"a", "i"}:
            continue
        cleaned.append(core)
    # 3. Bỏ filler dangling đầu/cuối ("or", "and") + dedupe consecutive ("a a"→"a").
    while cleaned and cleaned[0].lower() in {"or", "and"}:
        cleaned.pop(0)
    while cleaned and cleaned[-1].lower() in {"or", "and"}:
        cleaned.pop()
    deduped: list[str] = []
    for tk in cleaned:
        if not deduped or deduped[-1].lower() != tk.lower():
            deduped.append(tk)
    text = " ".join(deduped)
    text = re.sub(r"\b(road)\s+(mountain)\b", "mountain road", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()
```

Sau patch, q032 `"một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà"`:
- Sau `_WORDS`: `"a a car ở sát store or mặt tiền nhà"`
- Sau `_clean_english`: `"a car store"` (3 token VN bị drop; "a a" dedupe; "or" trailing bị bỏ).
- Output ngắn nhưng **clean và có nghĩa** — CLIP encode được, không phải junk.

**4.2 Patch eval log** (`docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md`):

- Sau khi áp patch 4.1, **chạy lại tất cả 20 entry** và regenerate `query_en_generated` + `query_variants`.
- Với từng entry, đánh giá lại:
  - `pass` chỉ khi `query_en` (i) không có token VN có dấu, (ii) không có mảnh ASCII 1 ký tự, (iii) giữ được nghĩa chính (noun chính + verb/adj nếu có).
  - `needs_fix` nếu dịch khoét lõi nghĩa nhưng còn nhận diện được.
  - `bad` nếu mất hoàn toàn nghĩa.
- **Note field viết thật cho từng entry**, không copy-paste. Tối thiểu chỉ ra cái gì pass / cái gì cần fix nếu có.
- **Sửa Summary** thành con số thật, ví dụ: `Clean pass: 17/20, needs_fix: 3/20, bad: 0/20`.

### 4.3 Patch MAJOR v2-A — Dedupe `or X or X` tổng quát

Thay [translation.py:223](../../../../backend/utils/translation.py) `re.sub(r"\b(Hanoi)\s+or\s+\1\b", r"\1", result, flags=re.I)` bằng:

```python
# Dedupe "<TitleCase 1-2 từ> or <chính nó>" — bắt Hanoi, Mui Ne, Hoi An, Saigon, Vietnam, ...
result = re.sub(
    r"\b([A-Z][\w]+(?:\s+[A-Z][\w]+)?)\s+or\s+\1\b",
    r"\1", result, flags=re.I,
)
```

### 4.4 Patch MAJOR v2-B — `extract_ocr_keywords` extract Title-case thay vì append cả chunk

Trong [translation.py:194-198](../../../../backend/utils/translation.py), thay block:

```python
for chunk in _CUE_RE.findall(query_vi):
    for term in re.split(r"\s+hoặc\s+|\s+or\s+|/|,", chunk, flags=re.I):
        clean = term.strip(" .;:()[]{}\"'")
        if re.search(r"[A-ZĐ][\wĐđ]+|\b[A-ZĐ0-9]{2,}\b", clean) and clean not in found:
            found.append(clean)
```

bằng:

```python
for chunk in _CUE_RE.findall(query_vi):
    # Mở rộng delimiter: thêm các connective VN/EN thường gặp.
    parts = re.split(r"\s+hoặc\s+|\s+or\s+|\s+trong\s+|\s+của\s+|\s+về\s+|/|,", chunk, flags=re.I)
    for part in parts:
        clean = part.strip(" .;:()[]{}\"'")
        # findall (không phải search) để chỉ lấy đúng token Title-case / IN HOA.
        for token in re.findall(r"[A-ZĐ][\wĐđ]+(?:\s+[A-ZĐ][\wĐđ]+)?|\b[A-ZĐ0-9]{2,}\b", clean):
            if token not in found:
                found.append(token)
```

Sau patch, q017 OCR sẽ ra `['Vietnam', 'Vietnamese']` (không còn đuôi `trong bản tin`).

### 4.5 Patch MAJOR v2-C — Non-diacritic VN leak

**Cách 1 (gọn nhất, khuyến nghị):** thêm bản không-dấu của các key common vào `_WORDS`:

```python
_WORDS.update({
    "xe": "vehicle",
    "nhanh": "fast",
    "cham": "slow",
    "cua hang": "store",
    "duong pho": "street",
    "nha": "house",
    "phuong": "ward",
    "duong": "road",
    "nui": "mountain",
    "bien hieu": "sign",
    # ... bổ sung khi gặp
})
```

**Cách 2 (mạnh hơn nhưng dễ hỏng):** dùng `unicodedata.normalize('NFD')` để strip dấu khi *match*, giữ original khi *replace*. Phức tạp; chỉ nên làm nếu Cách 1 không đủ.

Khuyến nghị Cách 1 cho W2 prototype; Cách 2 để W3.

### 4.6 Patch MINOR

| ID | Patch |
|---|---|
| v2-m1 | `sed -i 's/[ \t]*$//' docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md` rồi `git diff --check origin/develop...HEAD` phải sạch. **Lưu ý:** lần này phải chạy diff cross-branch, không chỉ working tree. |
| v2-m2 | Hoặc tách `_PHRASES/_WORDS/_ROMANIZED/PROTECTED_TERMS` sang `backend/utils/translation_dict.py` (`translation.py` còn ~150 dòng), hoặc sửa câu trong Risk Log §8 từ "kept below 200 lines" thành "kept under 300 lines after rework; further split planned for W3". |
| v2-m3 | Thêm post-process: nếu trước head-noun có `many / two / three / 5 / nhiều`, append `s` cho `motorbike/car/bus/bicycle/people` (đã là `people` plural sẵn). |
| v2-m4 | Thêm `_WORDS`: `"4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine", "10": "ten"`. |
| v2-m5 | Khi chấm lại 20 entry ở §4.2, viết note thật cho từng entry. |
| v2-m6 | Thêm test trong `tests/test_translation.py`: |
| | ```python
def test_no_decomposition_fragments():
    """q032 từng ship gibberish 'a a car s t store ...' — chặn regression."""
    en = translate_vi_to_en("một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà")
    fragments = [tk for tk in en.split() if len(tk) == 1 and tk.lower() not in {"a", "i"}]
    assert not fragments, f"decomposition fragments: {fragments!r} (full: {en!r})"

def test_dedupe_or_proper_noun():
    """q025 từng ship 'Mui Ne or Mui Ne' — chặn regression."""
    en = translate_vi_to_en("khung hình có chữ Mui Ne hoặc Mũi Né")
    assert en.lower().count("mui ne") == 1, f"duplicate Mui Ne: {en!r}"
``` |
| v2-m7 | Sau patch 4.1, branch `ô tô` trong `generate_query_variants` sẽ tự khỏi vì `base` không còn gibberish. Verify lại. |

---

## 5. ĐIỀU KIỆN GỠ BLOCKED v2 (tối thiểu)

1. [ ] **BLOCKER v2-2:** áp patch §4.1 (`_clean_english` token-level guard).
2. [ ] **BLOCKER v2-1:** chạy lại 20 entry eval, chấm trung thực + viết note thật, sửa Summary.
3. [ ] Verify bằng cách re-run 5 unit test cũ + 2 unit test mới (§4.6 v2-m6) — phải pass.
4. [ ] Test thủ công 10 stress-case ở §3 BLOCKER v2-2 — `query_en` phải clean (không 1-letter fragment, không đuôi VN).

**Khuyến khích làm cùng (tránh vòng review 3):**
5. [ ] MAJOR v2-A patch §4.3 (dedupe tổng quát).
6. [ ] MAJOR v2-B patch §4.4 (cue extract chỉ Title-case).
7. [ ] MAJOR v2-C patch §4.5 (non-diacritic VN dict).
8. [ ] MINOR v2-m1 (trailing whitespace) + v2-m2 (sửa hoặc làm thật claim <200 lines).

**Acceptable lùi sang W3 nếu document rõ:**
- MINOR v2-m3 (plural), v2-m4 (số 4-10) — known limitation cho prototype.

---

## 6. Sau khi LLM Engineer áp xong: cách báo re-review

1. Commit với message `fix(llm): Resolve v2 review blockers (clean_english + eval honest grade)`.
2. Push lên `feature/W2-llm-query-expansion`.
3. Comment vào PR #27 tag reviewer + nêu rõ điểm nào đã sửa, điểm nào lùi W3 (nếu có).
4. **Tự verify trước khi báo PASS:**
   - Chạy `git diff --check origin/develop...HEAD` (cross-branch, không phải working tree) → phải `exit 0`.
   - Chạy `py -X utf8 -m pytest tests/test_translation.py -v` hoặc invoke manual nếu pytest chưa có.
   - Đọc lại 20 entry eval log để chắc không còn gibberish stamp pass.
   - Chạy stress-test §3 BLOCKER v2-2 bằng 4 query ở bảng đó.

Reviewer sẽ re-verify y hệt — bất kỳ claim PASS nào không tái lập được sẽ bị flag honesty pattern lần nữa.

---

## 7. Tham chiếu

- Findings v1 đầy đủ: `llm_w2_query_expansion_code_review_findings.md` (§1..§10).
- Taskbrief: `docs/TaskBrief/LLMEngineer/phase1/w2.md`.
- Contract gốc: `llm_w2_query_expansion_contract.md`.
- Handoff: `retrieval_handoff_w2.md`.
- Eval log: `translation_eval_log_w2.md`.
- Roadmap (đã re-baseline line 105): `docs/RoadMap/phase1_foundation/W2_OCR.md`.
