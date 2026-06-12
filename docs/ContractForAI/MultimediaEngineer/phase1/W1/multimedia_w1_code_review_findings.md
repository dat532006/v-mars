# Review lỗi code W1 - Multimedia Engineer

> Phạm vi: `origin/feature/W1-multimedia-keyframe-extraction`
> Chế độ review: chỉ đọc code, không sửa source code
> Taskbrief: `docs/TaskBrief/MultimediaEngineer/phase1/w1.md`
> Contract module chính: `docs/Modules/1.OfflineLayer/M01_KeyframeExtraction.md`

## Tóm tắt

Nhánh hiện có khung M01 cơ bản: manifest CSV, `pipelines/extract_frames.py`, luồng xuất video/audio/frame/thumbnail/metadata, và một entry validation trong `docs/Evaluation/experiment_log.md`.

Tuy nhiên, một số phần đang được đánh dấu hoàn tất mạnh hơn bằng chứng implementation. Các rủi ro lớn nhất là audio extraction có thể fail âm thầm, timestamp bị mất độ chính xác, dataset mẫu chưa đạt yêu cầu 30-60 phút và 1-5 phút/video, quá trình thu thập video chưa reproducible, cùng các khoảng trống metadata/logging có thể ảnh hưởng downstream M02-M07 và UI.

## Danh sách lỗi

### [High] Audio extraction có thể fail âm thầm

- File: `pipelines/extract_frames.py:41-49`, `pipelines/extract_frames.py:85-90`
- Vị trí/chức năng: `extract_audio()`
- Mô tả lỗi: `subprocess.run()` không dùng `check=True`, nuốt stdout/stderr, và không kiểm tra file `.wav` có thật sự được tạo hay không.
- Vì sao đây là lỗi: Task W1 yêu cầu `data/audio/<video_id>.wav` để ASR dùng ở W3. Pipeline vẫn có thể chạy tiếp và báo thành công dù ffmpeg lỗi.
- Ảnh hưởng nếu không sửa: ASR/retrieval downstream tưởng audio đã sẵn sàng nhưng file audio có thể thiếu hoặc hỏng.
- Đề xuất sửa: Kiểm tra return code, xác nhận output tồn tại và size > 0, sau đó ghi trạng thái audio theo từng video vào metadata hoặc report lỗi extraction.
- Ưu tiên sửa: P0.

### [High] Timestamp mapping bị mất độ chính xác

- File: `pipelines/extract_frames.py:161-178`
- Vị trí/chức năng: tên file frame và metadata timestamp.
- Mô tả lỗi: `timestamp_sec = int(f / fps)` làm tròn xuống giây nguyên.
- Vì sao đây là lỗi: Metadata M01 là nguồn cho preview, ASR alignment, temporal navigation và submission. Timestamp nguyên giây là quá thô.
- Ảnh hưởng nếu không sửa: Nhiều frame có thể trùng timestamp; preview và alignment OCR/ASR/object có thể lệch.
- Đề xuất sửa: Lưu timestamp dạng float, ví dụ `round(f / fps, 3)`, và dùng định dạng filename ổn định như `frame_0001_00.500s.jpg`.
- Ưu tiên sửa: P0.

### [High] Dataset sample không đạt contract W1

- File: `data/manifests/sample_manifest.csv:2-11`, `docs/TaskBrief/MultimediaEngineer/phase1/w1.md:40-42`
- Vị trí/chức năng: sample manifest và acceptance của Task 1.4A.
- Mô tả lỗi: Manifest có 10 video nhưng tổng duration chỉ khoảng 14 phút. `video_010` chỉ 10 giây, `has_audio=false`, và không thuộc nguồn YouTube Creative Commons/Pexels/Pixabay như taskbrief yêu cầu.
- Vì sao đây là lỗi: Taskbrief yêu cầu mỗi video 1-5 phút và tổng sample khoảng 30-60 phút.
- Ảnh hưởng nếu không sửa: QA và downstream retrieval test dựa trên dataset quá nhỏ, chưa đủ đại diện cho MVP W1.
- Đề xuất sửa: Thay hoặc bổ sung video hợp lệ 1-5 phút cho tới khi tổng duration tối thiểu 30 phút; nếu giữ clip không audio/10 giây thì chỉ nên xem là negative test có ghi chú riêng, không tính vào baseline 10 video bắt buộc.
- Ưu tiên sửa: P0.

### [High] Metadata source/license chưa đủ rõ và chưa reproducible

- File: `scripts/download_sample_videos.py:26-37`, `scripts/download_sample_videos.py:53-80`, `data/manifests/sample_manifest.csv:2-10`
- Vị trí/chức năng: thu thập video mẫu và sinh manifest.
- Mô tả lỗi: Downloader dùng query YouTube kiểu `ytsearch3:...` và ghi license là `YouTube CC/Standard`. Script không đảm bảo video là Creative Commons và không pin danh sách input cố định trước khi tải.
- Vì sao đây là lỗi: Taskbrief yêu cầu source/license rõ ràng. Search result có thể thay đổi theo thời gian, còn `Standard` không phải license tái sử dụng rõ ràng.
- Ảnh hưởng nếu không sửa: Dataset không rebuild/audit ổn định; rủi ro license vẫn mơ hồ.
- Đề xuất sửa: Xem manifest là source of truth với URL cố định và license cụ thể. Downloader chỉ nên tải theo các dòng đã có trong manifest, không tự sinh manifest từ live search.
- Ưu tiên sửa: P0.

### [High] Deduplication không đúng yêu cầu SSIM

- File: `pipelines/extract_frames.py:52-67`, `pipelines/extract_frames.py:154-156`
- Vị trí/chức năng: bộ lọc duplicate frame.
- Mô tả lỗi: Taskbrief yêu cầu skip frame gần trùng bằng `SSIM > 0.95`, nhưng implementation dùng HSV histogram correlation.
- Vì sao đây là lỗi: Histogram similarity không tương đương structural similarity và có thể loại nhầm các frame khác nội dung nhưng giống màu.
- Ảnh hưởng nếu không sửa: Có thể mất frame quan trọng chứa text/object/action khác nhau, làm yếu OCR, object detection, embedding và UI coverage.
- Đề xuất sửa: Implement SSIM thật, hoặc cập nhật contract/taskbrief nếu chủ ý dùng histogram fallback, kèm threshold đã QA.
- Ưu tiên sửa: P1.

### [Medium] Resume logic có thể bỏ qua output hỏng hoặc thiếu

- File: `pipelines/extract_frames.py:70-76`
- Vị trí/chức năng: resume mechanism.
- Mô tả lỗi: Video bị skip chỉ vì `data/metadata/<video_id>_frames.json` đã tồn tại.
- Vì sao đây là lỗi: Metadata có thể tồn tại trong khi frames, thumbnails hoặc audio bị thiếu/ghi dở.
- Ảnh hưởng nếu không sửa: Các bước embedding/indexing sau đó có thể fail vì metadata trỏ tới file không tồn tại.
- Đề xuất sửa: Trước khi skip, validate metadata JSON và các file output được tham chiếu; thêm chế độ `--force` hoặc `--resume-strict`.
- Ưu tiên sửa: P1.

### [Medium] Error handling chưa có log bền vững

- File: `pipelines/extract_frames.py:239-248`
- Vị trí/chức năng: xử lý exception theo từng video.
- Mô tả lỗi: Lỗi chỉ được in ra console; không có error report được ghi ra file.
- Vì sao đây là lỗi: Taskbrief yêu cầu error handling và logging. Console output sẽ mất sau batch run.
- Ảnh hưởng nếu không sửa: Khó audit video lỗi, khó retry, khó bàn giao cho role khác.
- Đề xuất sửa: Ghi report như `data/metadata/extraction_errors.jsonl` gồm `video_id`, path, exception, traceback và status.
- Ưu tiên sửa: P1.

### [Medium] `--sample-rate` có thể làm crash pipeline

- File: `pipelines/extract_frames.py:27`, `pipelines/extract_frames.py:136-140`
- Vị trí/chức năng: CLI config và long-scene sampling.
- Mô tả lỗi: `sample_rate=0` gây chia cho 0. Nếu `sample_rate > fps`, `int(fps / sample_rate)` có thể thành `0`, làm `range(..., step=0)` crash.
- Vì sao đây là lỗi: CLI args là một phần contract public của M01 và phải an toàn khi thay đổi.
- Ảnh hưởng nếu không sửa: Một config sai hoặc hơi quá mức sẽ làm crash toàn bộ batch.
- Đề xuất sửa: Validate `sample_rate > 0`; tính `step = max(1, int(round(fps / sample_rate)))`.
- Ưu tiên sửa: P1.

### [Medium] Taskbrief và experiment log đang overclaim trạng thái hoàn tất

- File: `docs/TaskBrief/MultimediaEngineer/phase1/w1.md:111-154`, `docs/Evaluation/experiment_log.md:62-78`
- Vị trí/chức năng: trạng thái completion và validation notes.
- Mô tả lỗi: Branch tick done cho per-frame progress, error log, full output/audio QA, OCR setup và data readiness, nhưng implementation chưa có per-frame progress, persistent error log, artifact QA được commit, hoặc OCR setup notes.
- Vì sao đây là lỗi: Tài liệu phải tách rõ phần đã implement với phần mới claim/validate.
- Ảnh hưởng nếu không sửa: Retrieval Engineer và reviewer có thể hiểu nhầm data đã production-ready trong khi bằng chứng còn thiếu.
- Đề xuất sửa: Chuyển các DONE chưa có bằng chứng thành partial, hoặc bổ sung artifact QA cụ thể chứng minh output count, file existence, audio status và OCR setup findings.
- Ưu tiên sửa: P1.

### [Low] Downloader tự cài dependency lúc runtime

- File: `scripts/download_sample_videos.py:7-17`
- Vị trí/chức năng: `install_and_import()`.
- Mô tả lỗi: Script tự chạy `python -m pip install yt-dlp` nếu import fail.
- Vì sao đây là lỗi: VibeCode không khuyến khích tự cài package chưa approve; dependency cũng chưa có trong `requirements.txt`.
- Ảnh hưởng nếu không sửa: Môi trường không reproducible và dễ fail ở offline mode.
- Đề xuất sửa: Nếu được approve, thêm `yt-dlp` vào dependency; nếu không, fail rõ với hướng dẫn setup.
- Ưu tiên sửa: P2.

### [Low] Experiment log ghi sai branch/module handoff

- File: `docs/Evaluation/experiment_log.md:64`, `docs/Evaluation/experiment_log.md:77`
- Vị trí/chức năng: validation log.
- Mô tả lỗi: Log ghi branch là `feature/W1-multimedia-pipeline`, trong khi nhánh review là `feature/W1-multimedia-keyframe-extraction`. Kết luận ghi handoff sang `M02 (ASR)` và `M03 (Retrieval)`, nhưng M02 là Visual Embedding, M03 là OCR, ASR là M04.
- Vì sao đây là lỗi: Làm yếu traceability và dễ gây nhầm module/role handoff.
- Ảnh hưởng nếu không sửa: Review sau có thể lần theo sai branch hoặc sai lịch sử module.
- Đề xuất sửa: Sửa đúng branch name và wording next-step: M02 Visual Embedding, M03 OCR, M04 ASR.
- Ưu tiên sửa: P2.

## Thứ tự sửa đề xuất

1. Sửa P0 correctness: verify audio, timestamp precision, sample manifest duration/license/source.
2. Sửa P1 reliability: dedup đúng/được approve, resume validation chặt, persistent error report, validate CLI.
3. Sửa tài liệu cho đúng sự thật: chuyển DONE chưa có bằng chứng thành trạng thái có điều kiện và sửa branch/module wording.
4. Thêm runbook hoặc README command demo cho M01 sau khi behavior pipeline ổn định.
