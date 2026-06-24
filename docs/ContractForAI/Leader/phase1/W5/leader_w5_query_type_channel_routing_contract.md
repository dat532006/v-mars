# 📜 CONTRACT: W5 — Per-Query-Type Channel Routing (thay van an toàn "all-off")

> **Role:** Leader / System Architect (đề xuất kiến trúc — cross-role wire)
> **Phase/Week:** Phase 1 → **W5**
> **Base:** `develop` (sau khi PR #54 merge) · **Branch (đề xuất):** `feature/W5-channel-routing`
> **Nguồn:** Phát sinh từ quyết định **§3.1** trong `leader_w5_system_review_fix_contract.md` — default đã đặt `use_ocr/use_asr/use_objects=False` (OpenCLIP-only) như **van an toàn tạm thời**. Contract này thay van đó bằng **chọn kênh theo `query_type`**.
> **Trạng thái:** ⏳ **CHỜ APPROVE** — Leader (người) ký §7. Chưa code tới khi duyệt **và** đủ tiền đề §6.

---

## 0. Vấn đề
PR #54 (§3.1) tắt OCR/ASR/Object mặc định vì hybrid all-on hiện hoà/kém vector-only trên GT (thiên visual). Nhưng:
- Để **all-off khi thi** thì query **OCR / QA / temporal** mất đúng kênh giúp chúng → tụt điểm.
- `query_type` (parser đã emit: `visual/ocr/asr/object/mixed/kis/qa/temporal`) hiện **chỉ điều khiển TRỌNG SỐ fusion**, KHÔNG điều khiển **kênh nào chạy**. Việc bật kênh vẫn lấy từ `filters.use_*` (giờ all-off).

→ Cần: khi caller không chỉ định thủ công, **suy ra kênh bật theo `query_type`** — visual→openclip, ocr→+ocr, qa→+asr+ocr, v.v.

## 1. Mục tiêu
Chọn kênh **động theo loại query** thay vì all-on (giảm điểm) hoặc all-off (mất kênh). Không thêm bảng/cột DB, không phá envelope API, additive.

## 2. Hiện trạng (đã có, không phải làm lại)
- Parser emit `query_type` + `search_strategy` (boost) — `query_parser.py` (LLM).
- Fusion presets keyed theo `query_type` — `configs/fusion_weights.w4.json` (Leader).
- Kênh thiếu data tự tắt an toàn: SigLIP (không index) → `siglip_data_not_available`; caption (0 row) → bỏ; OCR/ASR/Object có `*_data_not_available`. ⇒ Bật nhầm kênh rỗng **không sinh kết quả sai**, chỉ warning.

## 3. Thiết kế đề xuất (quyết định Leader chốt ở §7)

**3.A — Nguồn sự thật chọn kênh.** Tận dụng chính `fusion_weights.w4.json`: **bật kênh `c` cho `query_type t` nếu `weight[t][c] ≥ θ`**, OpenCLIP **luôn bật**. Một SSOT cho cả trọng số lẫn enable.
- Bảng suy ra (θ = 0.12, kênh thiếu data tự bỏ):

  | query_type | Kênh bật (ngoài openclip luôn-on) |
  |---|---|
  | visual / kis | object *(siglip/caption khi có)* |
  | ocr | ocr |
  | asr | asr |
  | object | object *(siglip)* |
  | qa | ocr + asr |
  | temporal | asr + ocr |
  | mixed | ocr + object *(siglip/caption)* |
  | unknown | (chỉ openclip) |
  - ☐ A1 (khuyến nghị): luật ngưỡng θ từ config (tự đồng bộ khi đổi preset).
  - ☐ A2: bảng map kênh tường minh riêng trong config (rõ nhưng phải maintain 2 nơi).

**3.B — Quan hệ với filter thủ công.** Cần phân biệt "caller không set" vs "caller set False" (pydantic giờ default False → không phân biệt được). Thêm vào `SearchFilters`:
```python
channel_mode: Literal["auto", "manual"] = "auto"
```
  - `auto` (default): bỏ qua `use_ocr/asr/object`, suy ra kênh từ `query_type` (3.A). Thay thế van §3.1.
  - `manual`: tôn trọng đúng `use_*` của caller (UI toggle thủ công vẫn full quyền).
  - ☐ B1 (khuyến nghị): thêm `channel_mode`, default `auto`.
  - ☐ B2: dùng `Optional[bool] = None` cho `use_*` (None=auto, True/False=manual) — không thêm field nhưng đổi kiểu (rủi ro contract hơn).

**3.C — Nơi đặt logic.**
  - ☐ C1 (khuyến nghị): helper mới `backend/search/channel_policy.py` (Retrieval/Leader), gọi trong `routes.py` trước `_dispatch_hybrid`; trả `enabled_channels` ghi vào `query_plan` (minh bạch).
  - ☐ C2: nhúng thẳng trong `routes.py` (ít file hơn, kém tái dùng).

**3.D — Minh bạch.** `query_plan` thêm `channel_policy: {mode, query_type, enabled:[...]}` để UI/benchmark thấy chính xác kênh nào auto-bật (khớp `meta.models_used` sau khi chạy).

## 4. Micro-task (sau approve)
| # | Task | File | Owner | ~LOC |
|---|---|---|---|---|
| R1 | `channel_policy.py`: suy `enabled_channels(query_type, weights, θ)` | `backend/search/channel_policy.py` `[NEW]` | Retrieval/Leader | ~60 |
| R2 | `SearchFilters.channel_mode` + default auto | `backend/api/models.py` | Leader | ~5 |
| R3 | Wire trong `routes.py`: auto→policy, manual→`use_*`; ghi `query_plan.channel_policy` | `backend/api/routes.py` | Leader | ~30 |
| R4 | Benchmark per-type: auto vs openclip-only vs all-on | `scripts/benchmark.py` (thêm config `auto`) | Leader/Retrieval | ~30 |
| R5 | UI: chế độ Auto/Manual + hiển thị `channel_policy.enabled` | `frontend/src/*` | UI | ~40 |
| R6 | Unit test routing map cho 8 query_type | `tests/test_channel_policy.py` `[NEW]` | Retrieval | ~50 |

> ≤200 dòng/file; additive; không đụng schema/W1; không ngụy tạo số.

## 5. Acceptance (mỗi điểm có verify)
| # | Tiêu chí | Verify |
|---|---|---|
| A1 | 8 query_type map đúng bảng 3.A | `pytest tests/test_channel_policy.py -q` |
| A2 | `manual` tôn trọng `use_*`; `auto` bỏ qua chúng | smoke `/api/search` 2 chế độ, so `query_plan.channel_policy.enabled` |
| A3 | `auto` ≥ openclip-only trên **toàn bộ** GT, và ≥ trên **subset OCR/QA/temporal** | benchmark ≥50 GT, paste p@10/MRR/hit@10 từng nhóm |
| A4 | `meta.models_used` khớp `channel_policy.enabled` (trừ kênh thiếu data) | smoke + diff |

## 6. Tiền đề CỨNG (không đủ thì KHÔNG bật auto làm default)
1. **PR #54 merged** (van §3.1 + fix fusion đã vào develop).
2. **≥50 GT** gồm query OCR/QA/temporal (hiện 28, thiên visual) — nếu không, không chứng minh được A3.
3. **Rerun ASR thật** (C-1) — auto bật ASR cho qa/temporal/asr trên data ngụy tạo = bơm rác. Phải có ASR sạch trước.
4. (Nên) **C-2 reconcile** OCR/objects để count nhất quán.

→ Trước khi đủ #2/#3: giữ **van §3.1 (openclip-only)** làm default; có thể merge code routing nhưng để default `manual`/openclip-only tới khi A3 đạt.

## 7. Phê duyệt (Leader — người ký)
| Vai trò | Tên | Quyết định | Ngày | Lựa chọn §3 |
|---|---|---|---|---|
| Leader / approver | | ☐ APPROVE ☐ CHANGES ☐ REJECT | | 3.A ☐A1☐A2 · 3.B ☐B1☐B2 · 3.C ☐C1☐C2 |

> Sau khi ký + đủ §6, giao `fix-implementer` áp R1–R6, benchmark A3, rồi mới đổi default sang `auto`. **Chưa duyệt / chưa đủ tiền đề = giữ openclip-only.**
