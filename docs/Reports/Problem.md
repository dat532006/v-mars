# Problem.md — Những vấn đề chưa thể sửa bằng kỹ thuật hiện tại

Ngày: 2026-08-04. Nhánh: `Cuong/fix-review-findings` (tách từ `Cuong/EnhanceSystem`, HEAD gốc `6cf358d`).

Tài liệu này ghi lại các finding **không thể đóng bằng code ngay lúc này** — hoặc vì chờ Ban Tổ Chức (BTC) trả lời, hoặc vì cần dữ liệu/model/artifact thật, hoặc vì là quyết định kiến trúc cần con người quyết. Các finding sửa được đã được xử lý trong 8 batch (xem `git log`).

Nguồn: external review trong `E:\Downloads\{FINDINGS,COMPLIANCE_MATRIX,EVIDENCE,FIX_PLAN,FINAL_REPORT}.md` (đã verify độc lập, 7/7 runtime reproduction đúng) + 6 finding mới (NEW-1..6) phát hiện khi review toàn hệ thống.

Mỗi mục ghi: **Chặn bởi gì · Ai gỡ được · Acceptance khi gỡ xong**.

---

## Nhóm A — Chờ BTC trả lời (không thể tự quyết)

### P0-03 — Schema file nộp chính thức + upload dry-run
- **Hiện trạng:** `backend/aic/submission.py` dùng adapter `aic_ranked_csv` tự định nghĩa (cột `query_id,rank,video_id,frame_id,answer_text`). Đã có sẵn seam `export_answers_*` để thay adapter mà không sửa caller.
- **Chặn bởi:** BTC chưa công bố định dạng file Codabench/upload chính thức (câu hỏi Q-03).
- **Ai gỡ được:** BTC cung cấp spec + sample file; hoặc team truy cập được platform để thử.
- **Acceptance:** byte/schema parity với sample BTC; upload dry-run thành công; thêm versioned official adapter.

### P0-02 (phần còn lại) — Q&A matcher parity với BTC
- **Đã làm:** đổi tên `default_answer_matches` → `exact_answer_matches` (bỏ nhãn "semantic" sai); thêm `provisional_answer_matches` (số↔chữ EN/VI, bỏ dấu) sau cờ `--matcher provisional`, luôn in nhãn `UNOFFICIAL`.
- **Chặn bởi:** thuật toán so khớp ngữ nghĩa chính thức của BTC chưa biết (Q-06).
- **Ai gỡ được:** BTC công bố scorer/golden set Q&A.
- **Acceptance:** provisional matcher đạt parity với official scorer trên số/synonym/EN-VI; hoặc thay bằng adapter official.

### P0-06 — Tính hợp lệ của frame ID nội suy (densify)
- **Đã làm:** `aic_search` mặc định `MAPPED_ONLY_DENSITY_PLAN (1,1,1,1,1)` — chỉ nộp frame_id keyframe thật. Bật density > 1 sẽ in cảnh báo Q-05. Validator có `--mapped-only` để chặn ID không thuộc map.
- **Chặn bởi:** BTC chưa xác nhận có chấp nhận integer frame_id giữa hai keyframe hay chỉ nhận mapped frame (Q-05).
- **Ai gỡ được:** BTC trả lời Q-05; hoặc có source video metadata để tự kiểm.
- **Acceptance:** official validator chấp nhận sample nội suy → có thể bật lại density > 1 an toàn.

### P1-10 (phần còn lại) — BTC chấm TRAKE tuple sai cardinality thế nào
- **Đã làm:** validator (`--query-manifest`) hard-error khi số frame != `n_events`. **Không** đụng `rscore_trake` (giữ hành vi index-aligned) vì cách BTC xử lý chưa rõ.
- **Chặn bởi:** BTC chưa nói tuple thiếu/thừa event bị 0 hay chấm partial (Q-08).
- **Ai gỡ được:** BTC trả lời Q-08.
- **Acceptance:** scorer khớp hành vi official; nếu BTC = "0 khi sai N" thì thêm strict mode vào `rscore_trake`.

### Các câu hỏi BTC còn treo (từ FINAL_REPORT.md)
Q-01 range width mỗi task · Q-02 duplicate answer policy · Q-04 duplicate frame policy · Q-07 batch 2 schema/order/release · Q-09 runtime/memory/file/deadline. Tất cả cần BTC; không có tác động code cho tới khi có câu trả lời.

---

## Nhóm B — Chờ dữ liệu / model / artifact thật

Năm artifact path mặc định đều **không tồn tại** trên máy hiện tại (đã verify): `map-keyframes`, `clip-features-32`, `media-info`, `aic_corpus/features.npy`, `eval/aic_ground_truth.jsonl`. Mọi thứ dưới đây chặn bởi việc thiếu chúng.

### P1-01 — TRAKE full-rate decode (Tier-3)
- **Chặn bởi:** không có video gốc để decode frame dày hơn keyframe.
- **Ai gỡ được:** có Tier-3 video + GT event thật.
- **Acceptance:** so sánh recall event sparse vs full-rate trên GT thật.

### P1-05 — KPI contract + ≥50 GT định dạng AIC
- **Hiện trạng:** `benchmark.py` dùng proxy discrete + ngưỡng tự đặt 0.50; `groundtruth.py` thừa nhận là proxy.
- **Chặn bởi:** chưa có GT range thật định dạng AIC, chưa có contract KPI được duyệt.
- **Acceptance:** ≥50 GT AIC-format, contract được leader duyệt, report R@all cliffs + per-type.

### P1-11 — E2E dữ liệu thật cả ba task
- **Chặn bởi:** thiếu data/weights/GT/platform (live CLIP encoder cần ~354MB, đang skip trong test).
- **Acceptance:** clean-machine load→search→100 slots→validate→score với logs/hashes cho KIS/Q&A/TRAKE.

### P1-03 (validate) — thuật toán `expected_gain` chưa chứng minh trên GT thật
- **Đã làm:** implement greedy tối ưu expected Final Score, sau cờ `--ranking expected_gain`, **default OFF**. Oracle test cho thấy **net win** so Hamming (110 thắng / 17 thua / 73 hòa trên 200 phân phối synthetic, tổng +0.47) nhưng **KHÔNG** thắng từng-case (greedy là xấp xỉ, không tối ưu).
- **Chặn bởi:** không có GT TRAKE thật để xác nhận lợi ích thực tế.
- **Acceptance:** trên blinded TRAKE GT, `expected_gain` ≥ `hamming` về Final Score → có thể cân nhắc đặt default.

### P2-05 · P2-07 · P2-09
- **P2-05** trọng số shot/boost (cosine .80, time 8s, boost .05/.03) chưa ablation trên GT thật.
- **P2-07** "Tier-0 163 MB" là kích thước nén, chưa đo peak RSS thật (ma trận đơn ~346 MiB, chưa kể rows/torch).
- **P2-09** TRAKE fixed top-50 prefilter + hedge chưa đo video-recall@K.
- **Chặn bởi:** cần data/weights thật để đo. **Acceptance:** report ablation/RSS/recall trên artifact thật.

### P3-02 · P3-05 — Evidence bundle
- Report corpus (873 video / 177,321 keyframe / gap) và object ("3 video thật") không tái lập được vì thiếu source data + hash/log.
- **Acceptance:** clean rerun cho ra byte/metric parity, kèm manifest hash/env.

---

## Nhóm C — Quyết định kiến trúc (cần con người quyết, không phải bug)

### API không có authentication (phát hiện khi fix NEW-1/NEW-2)
- **Hiện trạng:** toàn bộ `backend/api/` không có một lớp auth nào (`grep Depends|HTTPBearer|Authorization` ra rỗng). Path traversal ở `/api/submission/*` đã được vá (Batch 1), nhưng endpoint vẫn mở.
- **Chặn bởi:** cần quyết định phạm vi triển khai (local-only demo? deploy public?) trước khi chọn cơ chế auth.
- **Ai gỡ được:** chủ dự án quyết mô hình triển khai.
- **Acceptance:** nếu deploy ngoài localhost → thêm auth (API key/session) cho các endpoint ghi (`/submit`, `/submission/export`, `/query/*/selection`).

### P1-07 — E2E batch 2
- **Đã làm (Batch 7):** builder đọc đủ 5 cột manifest, `batch_id` vào `CorpusRow`, `aic_search --manifest` load media đa batch, collision → error.
- **Chặn bởi:** chưa có artifact batch 2 thật để chạy E2E.
- **Acceptance:** hai batch thật load→search→export→validate với per-batch counts nhất quán.

---

## Đã sửa trong đợt này (tham chiếu nhanh)

| Finding | Batch | Ghi chú |
|---|---|---|
| NEW-1, NEW-2 | 1 | Path traversal ở submission API |
| P0-01, P0-02(phần), P2-02 | 2 | GT-denominator + matcher trung thực |
| P0-05, P2-01, NEW-5 | 3 | Corpus/map fail-closed |
| P0-04, P0-06, P1-04, P1-09, P1-10(validator) | 4 | Validator schema-aware + mapped-only default |
| P1-06, NEW-3 | 5 | Tách ngôn ngữ CLIP/lexical |
| P1-02, P1-03 | 6 | TRAKE monotonic + ranking sau cờ |
| NEW-4, P2-03, P2-04 | 7 | Multi-batch provenance + collision |
| P1-08 | 8 | Coverage gate cho batch search |
| P2-06, P3-06, P2-08 | 9 | CI/deps/branch (hạ tầng) |
| P3-01, P3-03, P3-04 | — | Docs provenance (nằm ngoài phạm vi code đợt này; xem ghi chú dưới) |

**Ghi chú P3-01/P3-03/P3-04:** các finding docs (nhãn FACT/INFERENCE, thống nhất đơn vị số liệu, runbook prequal) là chỉnh sửa tài liệu thuần, không phải code. Để lại cho một đợt cập nhật docs riêng vì chúng phụ thuộc câu trả lời BTC (Q-03/Q-04) để không lại "overclaim" lần nữa — đúng tinh thần chính finding.

**NEW-6 (rác repo):** 11 file `probe_*.db` + `ffmpeg.exe` ở root — đã kiểm tra `.gitignore` (dòng `ffmpeg.exe`, `*.db`) và `git ls-files`: chúng **không** được track, nên không ảnh hưởng PR. Không cần hành động.
