# Contract Review Thuật Toán — M01 Keyframe Extraction

> Ngày tạo: 2026-05-25
> Phạm vi: review thuật toán tách frame trong `pipelines/extract_frames.py` sau W1.
> Module: M01 — Keyframe Extraction.
> Trạng thái: review/khuyến nghị, chưa phải yêu cầu hotfix source code.
> Nguyên tắc: mọi thay đổi policy M01 phải version hóa output và rebuild downstream theo batch, không sửa silent trên artifact W1/W2 hiện tại.

## 1. Kết luận ngắn

Code hiện tại đã có pipeline M01 usable cho W1: extract audio, detect scene bằng PySceneDetect `ContentDetector`, lấy middle frame mỗi scene, thêm sampling 1fps cho scene dài hơn 10 giây, resize frame/thumbnail, dedup bằng SSIM local và ghi metadata JSON.

Tuy nhiên, các vấn đề thuật toán dưới đây là đúng khi đối chiếu với code hiện tại. Chúng chủ yếu là rủi ro khi scale sang dataset thi đấu, W4/competition mode, hoặc khi đổi model embedding; không nên hiểu là lỗi bắt buộc phải sửa ngay trên artifact W1/W2 đã dùng để annotate ground truth.

## 2. Artifact đã đối chiếu

- `pipelines/extract_frames.py`
- `docs/Modules/1.OfflineLayer/M01_KeyframeExtraction.md`
- `docs/TaskBrief/MultimediaEngineer/phase1/w1.md`
- `docs/Evaluation/experiment_log.md`
- `data/metadata/video_*_frames.json`
- `data/embeddings/openclip/frame_metadata.json`
- `data/eval/ground_truth_w2_verified.jsonl`

## 3. Vấn đề 1 — `min_scene_len=15` là frame count, không phải thời gian

### Trạng thái đối chiếu

- File: `pipelines/extract_frames.py:28-29`, `pipelines/extract_frames.py:151`, `pipelines/extract_frames.py:154-157`
- Code hiện tại khai báo `--min-scene-len` là integer với default `15`.
- Code truyền trực tiếp `args.min_scene_len` vào `ContentDetector(threshold=args.threshold, min_scene_len=args.min_scene_len)`.
- FPS của video chỉ được đọc sau khi scene detection đã chạy, nên ngưỡng scene length chưa được chuẩn hóa theo thời gian thật.

### Vì sao đây là vấn đề

`min_scene_len=15` được PySceneDetect hiểu là 15 frame, không phải 0.5 giây cố định.

- Video 30fps: 15 frame tương đương khoảng 0.5 giây. Đây là mức tương đối hợp lý để tránh tách scene quá nhỏ.
- Video 60fps: 15 frame chỉ khoảng 0.25 giây. Ngưỡng quá ngắn có thể tạo nhiều micro-shot do motion blur, noise hoặc camera motion; mỗi shot lại có thể sinh một frame đại diện, làm phình số lượng frame.
- Video 15fps: 15 frame là khoảng 1 giây. Ngưỡng quá dài có thể merge hai shot thật sự riêng biệt.

Sample hiện tại chủ yếu ở khoảng 23.976/25/29.97/30fps, nên chưa có bằng chứng trực tiếp rằng dataset W1 đang bị lỗi bởi clip 15fps hoặc 60fps. Nhưng khi mở rộng sang dữ liệu thi đấu, camera hành trình, GoPro, video cũ hoặc webcam, caveat này là đúng.

### Fix đề xuất

```python
def compute_min_scene_len(fps, min_duration_sec=0.5):
    """Convert time-based threshold to frame count."""
    return max(1, int(fps * min_duration_sec))
```

Hướng triển khai nên làm:

1. Đọc FPS bằng `cv2.VideoCapture` trước khi gọi PySceneDetect.
2. Thêm CLI mới như `--min-scene-duration-sec`, default `0.5`.
3. Tính `min_scene_len=compute_min_scene_len(video_fps, args.min_scene_duration_sec)`.
4. Giữ `--min-scene-len` legacy nếu cần backward compatibility, nhưng document rõ đơn vị.

### Blast radius

Không nên ghi đây là "zero risk". Code change có thể nhỏ, nhưng nếu chạy lại M01 thì scene boundaries có thể đổi, số frame có thể đổi và thứ tự `frame_id` có thể đổi. Khi đó phải rebuild:

- M02 embeddings.
- M07 FAISS index.
- SQLite frame table.
- Backend search artifact.
- Benchmark report.
- Ground truth trong `data/eval/ground_truth_w2_verified.jsonl`.

### Ưu tiên

- P1 nếu chuẩn bị re-extract dataset mới hoặc competition dataset.
- P2/backlog nếu đang giữ ổn định artifact W1/W2.

## 4. Vấn đề 2 — `ContentDetector` có thể bỏ sót gradual transitions

### Trạng thái đối chiếu

- File: `pipelines/extract_frames.py:16`, `pipelines/extract_frames.py:151`
- Code hiện tại chỉ import và dùng `ContentDetector`.
- Chưa có `AdaptiveDetector`, TransNetV2 hoặc cascade detector.

### Vì sao đây là vấn đề

`ContentDetector` phù hợp với hard cuts vì dựa trên khác biệt nội dung giữa các frame lân cận. Với dissolve, fade hoặc wipe, thay đổi được trải đều qua nhiều frame nên từng bước thay đổi có thể không vượt threshold `27.0`. Hệ quả là nhiều shot thật có thể bị gộp thành một scene dài.

Trong dữ liệu truyền hình, phóng sự, gameshow, tin tức và video biên tập, gradual transitions xuất hiện khá thường xuyên. Nếu scene boundary bị miss, một scene 30-60 giây có thể chứa nhiều shot. Code hiện tại có sampling 1fps cho scene dài hơn 10 giây, nên vẫn lấy một số frame, nhưng metadata `shot_id` sẽ kém chính xác và frame đại diện tốt nhất cho OCR/object/visual retrieval có thể không được chọn.

Lưu ý: chưa có benchmark định lượng gradual-transition recall trong repo. Không nên ghi con số như "miss 30%" thành kết luận chắc chắn nếu chưa test.

### Hướng sửa A — TransNetV2/shot-boundary model

Ví dụ ý tưởng:

```python
from transnetv2_pytorch import TransNetV2

model = TransNetV2()
predictions = model.predict_video(video_path)
scenes = model.predictions_to_scenes(predictions)
```

Ưu điểm:

- Có khả năng bắt gradual transitions tốt hơn detector heuristic.
- Phù hợp hơn cho competition hardening nếu có thời gian benchmark.

Rủi ro:

- Thêm dependency/model mới.
- Cần kiểm chứng license, package maintenance, CPU/GPU latency và output format.
- Có thể làm thay đổi toàn bộ frame set.
- Không nên đưa vào W1/W2 hotfix nếu chưa có PoC.

Khuyến nghị: chỉ dùng trong W4/competition mode hoặc một mode mới như `--scene-detector transnetv2`.

### Hướng sửa B — PySceneDetect `AdaptiveDetector`

Ví dụ:

```python
from scenedetect import AdaptiveDetector

scenes = detect(
    str(video_path),
    AdaptiveDetector(adaptive_threshold=3.0, min_scene_len=min_scene_len),
)
```

Ưu điểm:

- Ít thay đổi.
- Không thêm dependency ngoài PySceneDetect.
- Có thể bắt gradual transitions tốt hơn `ContentDetector` trong một số case.

Rủi ro:

- Vẫn thay đổi scene boundaries và số frame.
- Cần chạy lại QA frame count, spot-check visual và benchmark.

### Hướng sửa C — Cascade detector

Ý tưởng:

1. Chạy `ContentDetector` trước để bắt hard cuts nhanh.
2. Với các scene dài hơn 10 giây, chạy thêm `AdaptiveDetector` bên trong để tìm gradual transitions.
3. Merge scene boundaries và giữ nguyên sampling/SSIM/resize phía sau.

Đây là hướng cân bằng hơn nếu muốn tăng recall mà chưa thêm model mới. Tuy nhiên vẫn phải version hóa output vì frame set có thể đổi.

### Ưu tiên

- P1 cho W4/competition hardening.
- Không nên sửa silent trên artifact W1/W2 đã có ground truth.

## 5. Vấn đề 3 — Output size `336x336` bị hardcode trong M01

### Trạng thái đối chiếu

- File: `pipelines/extract_frames.py:210-217`
- Code hiện tại resize frame full bằng `cv2.resize(frame, (336, 336))`.
- Thumbnail resize cứng `150x150`.
- M02/OpenCLIP vẫn dùng preprocess riêng của model khi encode image.

### Vì sao đây là vấn đề

Pipeline hiện có double-resize path:

```text
video frame gốc -> M01 resize 336x336 -> M02 model preprocess resize/crop
```

Điều này ổn cho W1 sample nhỏ, nhưng kém linh hoạt khi đổi model:

- OpenCLIP ViT-L/14 có preprocess/input size riêng.
- SigLIP hoặc model khác có thể cần 256 hoặc 384.
- Nếu M01 chỉ lưu ảnh `336x336`, đổi model ở W4 có thể phải re-run M01 để có frame chất lượng/độ phân giải phù hợp hơn.

Với sample hiện tại 1,185 frames, storage chưa phải vấn đề lớn. Đây chưa phải bug phá W1 vì W1 contract đang chấp nhận full frame `336x336`. Đây là rủi ro scale/model-flexibility.

### Fix đề xuất

1. Thêm CLI `--full-frame-size`, default giữ `336` để backward compatibility.
2. Cho phép `--full-frame-size 0` để giữ gần original.
3. Thêm `--max-frame-dim 720` để cap cạnh dài khi giữ original, tránh tăng storage quá mạnh.
4. Ghi metadata bổ sung cho từng frame:
   - `width`
   - `height`
   - `source_frame_index`
   - `extraction_resize_policy`
5. Để M02/M03/M05 tự resize theo model/pipeline config.

### Blast radius

- Thấp nếu chỉ thêm config và giữ default `336`.
- Cao nếu đổi default hoặc re-run artifact hiện có, vì content ảnh và embedding có thể thay đổi.

### Ưu tiên

- P2 nếu chỉ thêm config.
- P1 nếu chuẩn bị rebuild dataset competition với nhiều model.

## 6. Concern nhỏ — SSIM dedup chỉ so với frame liền trước

### Trạng thái đối chiếu

- File: `pipelines/extract_frames.py:162-164`, `pipelines/extract_frames.py:213-218`
- Code dùng `last_saved_img` và `is_duplicate(last_saved_img, frame_resized, threshold=0.95)`.

### Đánh giá

Đây là local dedup, không phải global dedup. Nếu camera pan từ cảnh A sang B rồi quay lại A, frame A lần sau vẫn được giữ vì nó khác frame B liền trước.

Hành vi này phù hợp cho video retrieval. Cùng một cảnh quay lại ở timestamp khác vẫn có thể là đáp án khác, nhất là với query temporal, OCR thay đổi theo thời gian, hoặc object/person xuất hiện khác.

### Khuyến nghị

Không sửa thành global dedup trong W1/W2. Nếu sau này cần global dedup để giảm storage, phải làm như một bước phụ có policy rõ ràng, không xóa frame theo mặc định.

## 7. Ảnh hưởng dây chuyền nếu đổi policy M01 và re-run dữ liệu

Nếu đổi detector, đổi `min_scene_len`, đổi output size hoặc chạy lại M01 với policy mới, các module sau bị ảnh hưởng:

| Thành phần | Ảnh hưởng |
|---|---|
| M02 `pipelines/run_openclip.py` | Đọc `data/metadata/*_frames.json` và ảnh trong `data/frames/`; số frame hoặc `frame_id` đổi thì phải encode lại. |
| M07 `pipelines/build_index.py` | Yêu cầu `len(frame_metadata) == embeddings.shape[0]`; FAISS index phải build lại. |
| Backend search | Load FAISS + `frame_metadata.json`; metadata/index lệch sẽ lỗi hoặc trả sai frame. |
| SQLite DB | `frames` table và `/api/frame/{frame_id}` phụ thuộc `frame_id`, `timestamp`, `frame_path`, `thumbnail_path`; cần import lại DB. |
| Benchmark | `scripts/benchmark.py` dùng `frame_id` để tính p@5/p@10/MRR; frame id đổi làm metric không còn hợp lệ. |
| Ground truth | `data/eval/ground_truth_w2_verified.jsonl` đang dùng frame ids cố định; cần re-map hoặc re-annotate. |
| UI/static assets | Thumbnail/frame path có thể đổi, cần verify lại render grid/preview. |

## 8. Khuyến nghị triển khai

Không sửa silent vào pipeline đang phục vụ W1/W2 artifacts. Nếu quyết định cải tiến thuật toán, nên làm theo batch:

1. Tạo policy/version mới, ví dụ `m01_policy_v002`.
2. Thêm CLI/preset rõ ràng:
   - `--min-scene-duration-sec`
   - `--scene-detector content|adaptive|cascade|transnetv2`
   - `--full-frame-size`
   - `--max-frame-dim`
3. Re-run M01 vào output versioned hoặc folder tạm, không overwrite artifact cũ.
4. So sánh frame count theo video, scene count, timestamp coverage và disk usage.
5. Tạo contact sheet/spot-check visual cho các video có frame count thay đổi mạnh.
6. Rebuild M02 embeddings và M07 FAISS index.
7. Import lại SQLite DB tương ứng với artifact mới.
8. Chạy smoke API và benchmark.
9. Re-map hoặc re-annotate ground truth trước khi claim quality.
10. Ghi kết quả vào `docs/Evaluation/experiment_log.md` trước khi chuyển default.

## 9. Verdict

- `min_scene_len` frame-count caveat: đúng với code hiện tại, nên đưa vào backlog policy.
- `ContentDetector` gradual-transition risk: đúng về mặt thuật toán, cần benchmark/PoC trước khi chọn TransNetV2 hoặc cascade.
- Hardcode `336x336`: đúng với code hiện tại, chưa phá W1 nhưng nên cấu hình hóa trước competition rebuild.
- SSIM local dedup: đúng với code hiện tại, không cần sửa trong W1/W2.

Kết luận cuối: các đề xuất này nên được xử lý như một nhánh cải tiến thuật toán/version hóa M01, không phải hotfix nhỏ trên artifact W1/W2 hiện có.
