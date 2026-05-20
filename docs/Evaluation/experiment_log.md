# 🧪 EXPERIMENT LOG — V-MARS

> **Mục đích:** Ghi lại mọi thay đổi ảnh hưởng đến chất lượng retrieval. Đây là **sổ nhật ký thí nghiệm** bắt buộc theo VibeCode Bước 6.
> **Quy tắc:** Không merge code nếu metric giảm mà không có lý do chính đáng.

---

## Cách ghi log

Mỗi entry theo format:

```
### [YYYY-MM-DD] <Mô tả thay đổi>
- **Người:** <tên>
- **Nhánh:** feature/WX-...
- **Module:** M0X
- **Thay đổi:** <mô tả chi tiết>
- **Config:** <model, params, threshold...>
- **Dataset:** <số video, số frame, số queries>
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5    |       |     |       |
  | p@10   |       |     |       |
  | recall@20 |    |     |       |
  | MRR    |       |     |       |
  | Avg query time (ms) | | | |
- **Kết luận:** <giữ/revert/cần thêm test>
- **Notes:** <ghi chú thêm>
```

---

## Baseline (trước khi bắt đầu)

> Chưa có baseline. Sẽ thiết lập sau khi MVP1 (W1) hoàn thành với `data/eval/queries.jsonl`.
> Tối thiểu W1 có thể dùng subjective baseline; trước 25/6/2026 phải có 50 query có ground truth theo `docs/Evaluation/evaluation_protocol.md`.

---

## Week 1

### [2026-05-18] W1 mock-mode API benchmark baseline
- **Người:** Leader / System Architect
- **Nhánh:** `feature/W1-leader-infra-setup`
- **Module:** M07/M09/M12 baseline integration
- **Thay đổi:** Chạy benchmark qua FastAPI local server ở mock search mode sau P0/P1/P2. Docker `up --build` đã thử nhưng bị chặn do Docker Desktop service stopped và không start được từ phiên hiện tại.
- **Config:** `DB_PATH=data/vmars_benchmark_mock.db`, `api_url=http://127.0.0.1:8010`, `top_k=20`, search mode `mock`.
- **Dataset:** 5 demo videos, 50 demo frames, 10 sample queries từ `data/eval/sample_queries.jsonl`.
- **Report:** `data/eval/reports/benchmark_report_20260518_194524.json`
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5 | - | N/A | N/A |
  | p@10 | - | N/A | N/A |
  | recall@20 | - | N/A | N/A |
  | MRR | - | N/A | N/A |
  | Avg query time (ms) | - | 23 | N/A |
- **Kết luận:** Giữ làm W1 mock baseline cho API/runtime. Không dùng để kết luận chất lượng retrieval vì chưa có ground truth và chưa có real FAISS/OpenCLIP artifact.
- **Notes:** Benchmark trả 20 results/query cho 10/10 sample queries. Docker runtime vẫn cần verify lại sau khi Docker Desktop engine chạy được.

### [2026-05-20] W1 MVP1 Keyframe Extraction Validation
- **Người:** Multimedia Engineer
- **Nhánh:** `feature/W1-multimedia-keyframe-extraction`
- **Module:** M01 (Keyframe Extraction)
- **Thay đổi:** Chạy thành công toàn bộ pipeline M01. Đã tự động thu thập data từ YouTube bằng yt-dlp, khử trùng frame bằng OpenCV `cv2.compareHist` (thay vì skimage), và xuất chuẩn Schema JSON.
- **Config:** PySceneDetect (threshold=27.0, min_scene_len=15). Audio trích xuất 16000Hz, mono.
- **Dataset:** 10 video THẬT đa thể loại (Tin tức, Giao thông, Sự kiện, Phong cảnh). Nguồn: YouTube CC.
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5 | - | N/A | N/A |
  | p@10 | - | N/A | N/A |
  | recall@20 | - | N/A | N/A |
  | MRR | - | N/A | N/A |
  | Avg query time (ms) | - | 9-27s/video | N/A |
- **Kết luận:** Giữ làm baseline. Dữ liệu `sample_v001` (10 video cùng metadata/frames) chốt đóng gói để chuyển sang M02 (Visual Embedding), M03 (OCR), M04 (ASR). Lưu ý: dataset chưa đạt 30-60 phút tổng duration theo contract — cần bổ sung video.
- **Notes:** Pipeline hoàn tất 10 video. Cần bổ sung thêm video 1-5 phút/clip để đạt mốc 30 phút tổng duration theo Task 1.4A.
 
---

## Week 2

---

## Week 3

---

## Week 4

---

## Tổng hợp so sánh

| Ngày | Thay đổi | p@5 | p@10 | recall@20 | MRR | Query time |
|------|---------|-----|------|-----------|-----|------------|
| 2026-05-18 | W1 mock-mode API benchmark baseline | N/A | N/A | N/A | N/A | 23ms |
