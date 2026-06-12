# CONTRACT - Leader W3: `/api/frame` Temporal Neighbors + Dependency Registry Sync

> **Role:** Leader
> **Phase:** 1 - Foundation | **Tuần:** W3 (2/6 -> 8/6/2026)
> **Nhánh:** `feature/W3-leader-frame-neighbors` (từ `origin/develop`)
> **Trạng thái:** APPROVED - 2026-06-08 - Leader
> **Nguồn:** review `docs/ContractForAI/UIEngineer/phase1/W3/ui_w3_video_preview_temporal_code_review_findings.md` (P1-2, P2-1); UI contract M1 §4 (G1 proposal)

---

## 1. Bối cảnh & nguyên nhân gốc

Re-review nhánh UI `feature/W3-ui-video-preview-temporal` (HEAD `9c1688a`) đạt **CONDITIONAL APPROVE**: mọi P0 đóng, P1-1/P1-3 fix đúng. Hai điều kiện còn lại **thuộc Leader**, đang chặn việc claim real temporal/playback E2E:

- **P1-2:** UI tiêu thụ `response.data.neighbors` (temporal strip) nhưng `api_contract.md §5 /api/frame` **chưa có** field này → UI đang mock-first, real API-mode bị gate (UI contract M1.G1).
- **P2-1:** `react-player` được UI dùng (đúng TaskBrief Task 3.7) nhưng **chưa có trong `TechStack.md`** (registry dependency).

UI contract M1 §4 đã đề xuất đúng hướng: **mở rộng response của endpoint hiện có `GET /api/frame/{frame_id}`** bằng field optional `neighbors`, không tạo endpoint mới, tính toán ở backend (DB đã có `frames(video_id, timestamp, shot_id)` + index). Leader chốt theo đề xuất này.

---

## 2. Ownership & phạm vi

Leader sở hữu: `api_contract.md`, `backend/api/routes.py`, `backend/database/schema.sql`, `TechStack.md`, `tests/test_w3_integration.py`. UI không chạm các file này.

| File | Action | Ghi chú |
|---|---|---|
| `backend/api/routes.py` | MODIFY | Thêm `_query_neighbor_context` + `_neighbor_dict`; gắn `neighbors` vào data của `get_frame` |
| `docs/Architecture/api_contract.md` | MODIFY | §5 thêm shape `neighbors` + warning `neighbors_query_failed`; cập nhật bảng tổng hợp |
| `docs/Modules/TechStack.md` | MODIFY | Thêm mục **Frontend (Approved Packages)** gồm `react-player@^3.4` |
| `tests/test_w3_integration.py` | MODIFY | Thêm `NeighborContextTest` (6 case) |

Không đổi `schema.sql` (đã đủ `shot_id` + `idx_frames_timestamp`).

---

## 3. Hợp đồng dữ liệu `neighbors` (canonical)

Gắn vào `data` của `GET /api/frame/{frame_id}`:

```jsonc
"neighbors": {
  "before": [ /* ≤5 NeighborFrame, timestamp tăng dần, < anchor */ ],
  "current": { /* NeighborFrame; current.frame_id === frame_id */ },
  "after":  [ /* ≤5 NeighborFrame, timestamp tăng dần, > anchor */ ]
}
```

`NeighborFrame = { frame_id, video_id, timestamp, thumbnail_url, shot_id?, is_shot_boundary_before? }`

**Invariants (backend đảm bảo):**
- `before`/`after` ≤ 5, lấy theo `idx_frames_timestamp (video_id, timestamp)`; `before` sắp tăng dần (phần tử cuối gần anchor nhất); `after` tăng dần.
- Tất cả item cùng `video_id`; `current.frame_id === frame_id`.
- Đầu/cuối video được phép < 5 item — **không fabricate frame**, không warning.
- `is_shot_boundary_before = true` khi `shot_id` item khác item liền trước trong strip (cả hai known).
- `neighbors = null` khi query lỗi (`neighbors_query_failed`) hoặc anchor không tồn tại → UI empty state, không crash.

**SQL (đã implement):**
```sql
-- before
SELECT frame_id, video_id, timestamp, thumbnail_path, shot_id
FROM frames WHERE video_id = ? AND timestamp < ? ORDER BY timestamp DESC LIMIT 5; -- rồi reverse
-- after
SELECT ... FROM frames WHERE video_id = ? AND timestamp > ? ORDER BY timestamp ASC LIMIT 5;
```

---

## 4. Đồng bộ với UI

Shape trên **khớp 1:1** type UI đã định nghĩa (`frontend/src/types/index.ts`: `NeighborFrame`, `TemporalNeighborContext`, `FrameDetail.neighbors`) và mock (`w3MockData.ts`). Sau khi nhánh này merge develop:
- UI gỡ gate M1.G1: `VITE_USE_MOCK=false` sẽ nhận `neighbors` thật.
- Không cần UI đổi code tiêu thụ (đã đọc `frameDetail.neighbors` defensively + empty state khi null).

---

## 5. Acceptance Criteria

- [x] `GET /api/frame` trả `neighbors` đúng shape; anchor không tồn tại → `success=false` (giữ nguyên), không vỡ.
- [x] `before`/`after` cap 5, ascending; đầu/cuối video < 5 không warning.
- [x] `is_shot_boundary_before` đúng tại ranh giới `shot_id`.
- [x] Query lỗi → `neighbors=null` + warning `neighbors_query_failed`; các kênh khác không bị ảnh hưởng.
- [x] `api_contract.md §5` mô tả đầy đủ shape + warning + invariants.
- [x] `TechStack.md` có `react-player@^3.4` (Frontend Approved Packages).
- [x] `tests/test_w3_integration.py::NeighborContextTest` pass; toàn bộ suite W3 pass.
- [ ] Merge develop trước khi UI claim real temporal/playback E2E PASS.

---

## 6. Tests Run

| Lệnh | Kết quả |
|---|---|
| `python -m pytest tests/test_w3_integration.py -q` | 21 passed |

---

## 7. Risk Assessment

| Risk | Mức | Xử lý |
|---|---|---|
| Neighbor query lỗi làm hỏng cả /api/frame | P0 | try/except → `neighbors=null` + warning, không ảnh hưởng ocr/asr/object |
| Shot boundary sai do `shot_id` null | P1 | Chỉ đánh boundary khi cả hai `shot_id` known |
| Frame trùng timestamp (cùng video) | P2 | LIMIT 5 theo index; thứ tự ổn định theo timestamp, chấp nhận tie-break của SQLite |
| UI mock drift khỏi shape thật | P1 | Shape canonical = §3, khớp type UI hiện có |

---

## 8. Push Protocol

1. Commit trên `feature/W3-leader-frame-neighbors`: `feat(api): add temporal neighbors to /api/frame; sync deps registry`.
2. Chạy `pytest tests/test_w3_integration.py`.
3. Mở PR vào `develop`; sau merge, UI gỡ gate M1.G1/G2.
4. Không sửa file UI-owned trong nhánh này.
