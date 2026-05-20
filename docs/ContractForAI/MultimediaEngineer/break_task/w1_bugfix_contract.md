# Contract For AI — W1 Multimedia Pipeline Bugfix

## 1. Checklist Plan
- [x] **[MODIFY]** `pipelines/extract_frames.py`
  - Thêm check returncode và file output cho âm thanh (`extract_audio`).
  - Đổi timestamp int sang dạng float precision 3 số thập phân.
  - Sửa HSV histogram fallback thành `compute_ssim_gray()` SSIM.
  - Sửa resume logic: validate file existence + JSON corrupt, thêm tham số `--force`.
  - Ghi error xuất log JSONL bền vững thay vì in mỗi console.
  - Safe-guard zero `sample_rate`.
  - Thêm logic dọn sạch thư mục `frames`/`thumbnails` nếu chạy lại.
- [x] **[MODIFY]** `data/manifests/sample_manifest.csv`
  - Loại bỏ video_010 cũ và thêm metadata của 6 video bổ sung để đạt điều kiện duration.
- [x] **[MODIFY]** `docs/TaskBrief/MultimediaEngineer/phase1/w1.md`
  - Giảm overclaim ở một số checkbox.
- [x] **[MODIFY]** `docs/Evaluation/experiment_log.md`
  - Chỉnh sửa branch handoff modules sang M02, M03, M04.

## 2. Risk Assessment
- Xử lý lại video cũ với timestamp cũ: đã ngăn rủi ro đụng độ (stale frames) bằng cách chèn cơ chế clean thư mục trước khi xử lý nếu có `--force`.

## 3. Mô phỏng Code
- Cập nhật trực tiếp trên các module tương ứng. Đã dùng standard lib và pure OpenCV không cần cài package lạ. 

## 4. Dependencies
- Code đã test hoạt động trực tiếp. Không phụ thuộc từ các AI khác, đây là hotfix cho M01.
