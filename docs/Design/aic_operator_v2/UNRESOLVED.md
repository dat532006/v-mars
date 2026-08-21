# UNRESOLVED — chưa đủ evidence, chọn fail-closed

Không đoán. Mỗi mục ghi: câu hỏi · vì sao chưa trả lời được · design tạm thời (fail-closed) ·
cần gì để chốt.

> **Cập nhật 21/8/2026 (phiên implementation).** U1, U2, U5 đã được **chốt bằng product
> decision** và không còn là unresolved — xem phần "Đã chốt" ngay dưới. U3, U4, U6, U7 giữ
> nguyên trạng thái; U3 và U4 đã có implementation cụ thể, ghi kèm.

## Đã chốt

### U1 — Degraded ranking **không** vào được official flow ✅

Quyết định: giữ đúng fail-closed của design tạm.

- `MACHINE_RESULT_DEGRADED` ⇒ nút `Machine LOCK` bình thường **bị chặn**; hành động chính là
  **Search lại**.
- `Debug LOCK` là escape hatch có nhãn: query nhận badge `NON-STANDARD` **và** `DEGRADED`,
  và **không bao giờ** eligible cho official Freeze/Pack.
- Không silent degradation, không tự đổi retrieval profile để cứu một câu.

Implementation: cờ `degraded` + `non_standard` lưu trong workspace theo từng query;
`freeze` phía server từ chối cả round khi còn một query `non_standard` trong pack.

### U2 — `mapped_only` do **backend config** quyết định ✅

Quyết định: frontend **không** hard-code, backend là authority.

- `GET /api/aic/config` trả thêm `round_policy.mapped_only` (bool).
- UI đọc từ đó. Khi **không đọc được** config: `MANIFEST AUTHORITY UNKNOWN` ⇒ decoded action
  disabled **và** official Freeze/Pack blocked — fail closed, không giả định `true` rồi cho
  gate xanh.
- Không hard-code "mọi round mãi mãi mapped-only": đổi env/config là đổi hành vi.

### U5 — Workspace persistence: **JSON on-disk, atomic** ✅

Quyết định: file-based, không thêm database/framework mới.

- Một file JSON cho một workspace, dưới `runs/workspaces/<workspace_id>/workspace.json`.
- Ghi qua `backend/aic/atomic_io.py` (temp + replace) — không bao giờ để lại file nửa vời.
- `schema_version` trong file; version lạ ⇒ **fail closed**, không auto-migrate.
- Ledger là file JSONL append-only cạnh đó.
- Không dùng global Python dict làm authority (đó là bài học của `PIN_REGISTRY`).

## Còn mở

## U3 — Sha của bản đã duyệt (`--expect-ranked-sha256`)

- Không có endpoint nào trả sha của `reviewed` CSV trước khi export. Browser **không** được tự tính.
- **Đã implement:** `POST /api/aic/workspace/{id}/freeze` sinh `reviewed_ranked.csv` phía server,
  hash nó bằng `official.sha256_file`, và trả `reviewed_sha256`. `POST .../pack` nhận lại đúng
  sha đó (`expect_reviewed_sha256`) và từ chối nếu state đã đổi kể từ freeze.
- **Còn lại:** không có. Mục này khép.

## U4 — Retrieval profile baseline chính thức là gì?

- Code có `DEFAULT_ARMS = [arm1, arm2, arm3]`, `k` mặc định 3, `top: 100` cố định tại call site.
  Không có khái niệm "profile".
- **Đã implement:** `GET /api/aic/config` trả `retrieval_profile { name, arms, k, top, allow_nmt }`
  đọc từ chính các hằng đó (không đổi giá trị thật). UI read-only trong normal mode; `Advanced`
  gắn badge `NON-STANDARD`.
- **Còn lại:** nếu round sau đổi baseline, đổi ở env/config, không đổi ở UI.

## U6 — `n_events` có thể bằng 1?

- Format BTC hiện luôn ≥ 2 dòng E trong ví dụ đang có; code không chặn 1.
- **Design tạm:** phân loại collision theo `query.type`, nên `n_events = 1` vẫn đúng.
- **Cần:** xác nhận format nếu BTC vòng sau đổi.

## U7 — Số query của round

- `expected_queries` do server cấp. Con số **30** trong prototype là **ví dụ minh hoạ**, không phải
  official package.
- **Cần:** không hard-code ở bất kỳ đâu; đọc từ config.
