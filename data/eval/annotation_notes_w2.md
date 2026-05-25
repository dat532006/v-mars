# W2 Ground Truth Annotation Notes

Ngày annotate: 2026-05-25

## Kết quả Group A

- Đã chuyển 28 query sang `ground_truth_status="verified"` trong `data/eval/queries.jsonl`.
- Đã tạo bridge benchmark `data/eval/ground_truth_w2_verified.jsonl` với 28 dòng `query_id -> relevant_frames`.
- Mỗi query verified có ít nhất một `ground_truth` gồm `video_id`, `frame_id`, `timestamp`.
- Chỉ annotate query có evidence nhìn thấy trực tiếp từ frame/keyframe hiện có; không dùng field `notes` cũ kiểu `likely` làm ground truth.

## Nguồn evidence

- Frame metadata: `data/metadata/video_*_frames.json`.
- Frame ảnh: `data/frames/video_*/*.jpg`.
- Contact sheet tạm chỉ dùng để review nhanh nội bộ, không phải artifact benchmark.

## Query verified

Visual/frame:

- `q001`, `q002`, `q004`, `q006`, `q007`, `q008`, `q009`, `q011`, `q012`, `q013`, `q014`, `q015`.

OCR-visible frame:

- `q016`, `q017`, `q021`, `q023`, `q025`.

Object/frame:

- `q031`, `q032`, `q034`, `q035`, `q036`, `q037`, `q038`, `q039`, `q040`.

Mixed nhưng vẫn verify được bằng frame:

- `q042`, `q044`.

## Query cố ý giữ pending

- `q003`, `q033`: contact sheet có cảnh trang trí/lễ hội nhưng chưa đủ chắc cho điều kiện "nhiều người tụ tập".
- `q005`, `q018`, `q019`: video_005 có text liên quan climate/adaptive capacity và logo VTV4/VNA, nhưng chưa thấy đúng text `climate change` hoặc `VTV World`.
- `q010`, `q020`, `q047`: video_010 hiện chỉ thấy người thuyết trình; chưa thấy text `Agent Orange` trong frame đã review.
- `q022`, `q024`: chưa thấy signage/text OCR đủ rõ cho chợ hoặc Hoi An/Hue/Da Nang.
- `q026`-`q030`: ASR query, chưa có transcript/timestamp audio.
- `q041`, `q043`, `q045`, `q046`, `q048`-`q050`: mixed/segment query còn thiếu ASR/OCR hoặc cần segment boundary chắc hơn.
- `q051`-`q060`: QA/temporal query cần `answer_text`, `evidence_frame_id`, hoặc `start_time`/`end_time`; chưa annotate trong Group A để tránh overclaim.

## Lưu ý benchmark

- File `human_review_top10_20260522.csv` không được dùng cho annotation này vì query text trong CSV không khớp `data/eval/queries.jsonl` hiện tại.
- Group A chưa chạy benchmark. Group B chỉ nên chạy quality benchmark khi dùng `data/eval/ground_truth_w2_verified.jsonl`.
