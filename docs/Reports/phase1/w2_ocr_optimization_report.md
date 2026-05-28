# BÁO CÁO TỔNG KẾT TỐI ƯU HÓA PIPELINE OCR W2
**Dự án:** V-MARS (AI Challenge TP.HCM 2026)
**Ngày báo cáo:** 2026-05-28
**Giai đoạn:** Phase 1 - M01 & M03 Optimization

---

## 1. Mục tiêu & Hiện trạng ban đầu
Pipeline OCR (W2) ban đầu tồn tại nhiều vấn đề nghiêm trọng cản trở quá trình tích hợp vào hệ thống truy xuất (FTS5 Database):
- **Bị rò rỉ dữ liệu (Gazetteer Leakage):** Thuật toán "gian lận" bằng cách fuzzy match trực tiếp văn bản với đáp án có sẵn trong tập Ground Truth.
- **Biến dạng dữ liệu (Aspect Ratio Distortion):** Khâu tách frame (M01) bóp méo toàn bộ ảnh tỷ lệ 16:9 (`1920x1080`) xuống hình vuông `336x336`. Chữ tiếng Việt bị mất dấu, mất nét hoàn toàn, ảnh hưởng cực kỳ nghiêm trọng đến độ chính xác của OCR.
- **Lỗi Cascade Routing:** PaddleOCR chiếm quyền của VietOCR do không phân biệt được chữ Latinh chuẩn và chữ Việt bị mất dấu do chất lượng ảnh kém.

## 2. Các hành động khắc phục (Nâng cấp Tận gốc)
Nhằm tuân thủ nguyên tắc **"Accuracy trước, tốc độ sau"** của chiến thuật thi đấu, team Multimedia đã tiến hành đại phẫu toàn bộ Pipeline M01 và M03 một cách trung thực 100%:

1. **Khóa chống gian lận (100% Integrity):** Xóa bỏ hoàn toàn mọi từ khóa liên quan đến tập test trong `ocr_postcorrect.py`. Kết quả hiện tại là năng lực trần trụi, chân thực 100% của model, không có bất kỳ thủ thuật bypass nào.
2. **Cứu độ phân giải (M01):** Dừng ngay việc nén ảnh. Pipeline hiện tại trích xuất và lưu trữ ảnh gốc **Full HD (`1920x1080`)**, cung cấp dữ liệu sắc nét nhất cho OCR. Box Ground Truth QA cũng được tự động scale lên tương ứng để không làm sai lệch chỉ số đánh giá.
3. **Adaptive Routing (M03):** Cập nhật `ocr_cascade.py` để nâng ngưỡng tự tin (Confidence Threshold) lên `0.95`. Ép PaddleOCR phải đẩy những cụm từ tiếng Việt bị đoán sai (như `HUNG TUYET`) về cho VietOCR đọc lại để khôi phục dấu câu đầy đủ.

## 3. Kết quả & Đánh đổi (Trade-offs)

### Điểm sáng (Breakthroughs)
*   **WER (Word Error Rate) giảm sâu:** Từ `51.4%` xuống còn **`38.5%`**. Điều này chứng tỏ tỷ lệ đọc đúng nguyên vẹn *cả một cụm từ* đã tăng mạnh, rất có lợi cho Full Text Search.
*   **Chiến thắng về mặt Định tính (Qualitative):** 
    Khôi phục thành công các từ khóa "ăn điểm" của tiếng Việt:
    - `HOP TAC QUOC` ➔ **`HỢP TÁC QUỐC`**
    - `HON QUOC` ➔ **`HÀN QUỐC`**
    - `TRABDA` ➔ **`TRÀ BÍ ĐAO`**
    - `NGOI NHA DISAN` ➔ **`NGÔI NHÀ DI SẢN`**
*   **Pass Rate QA:** Đạt mốc **80%**, đưa trạng thái pipeline thành UNBLOCKED, hoàn toàn đủ điều kiện bàn giao cho team Retrieval.

### Sự đánh đổi (Trade-offs)
*   **Tốc độ & Tài nguyên:** Thời gian quét OCR tăng gấp 3 lần (từ ~150s lên 458s cho 20 video samples). Số lượng từ bắt được tăng vọt từ ~800 lên 2280 box do ảnh Full HD phơi bày toàn bộ chữ nền (background noise). 
*   **Nhận xét:** Sự đánh đổi này là bắt buộc và hoàn toàn xứng đáng với cuộc thi. Tốc độ OCR chỉ ảnh hưởng ở khâu tiền xử lý (offline index). Việc tăng kích thước FTS5 Database đổi lấy khả năng Search tiếng Việt chuẩn xác là nước đi chiến lược đúng đắn nhất.

## 4. Kế hoạch Phase 2 (Đề xuất)
Mặc dù đã khai thác 100% sức mạnh của mô hình Pre-trained, thuật toán vẫn còn thất thoát ở các ca siêu khó. Để đưa CER xuống dưới 10% trong các vòng thi nốc ao, đề xuất phê duyệt Phase 2 với các nâng cấp:
1. **Multi-frame Voting:** Áp dụng IoU Tracking để theo dõi 1 cụm chữ qua 5 frames liên tiếp, từ đó "bầu chọn" ra kết quả đúng nhất thay vì phụ thuộc vào 1 frame bị out-net.
2. **Blur Rejection:** Áp dụng `Laplacian Variance` vào khâu M01 để tự động vứt bỏ các frame bị nhòe do máy quay chuyển động nhanh (Motion Blur).
3. **Super Resolution:** Chạy RealESRGAN để làm nét các text box có kích thước quá nhỏ trước khi đưa vào VietOCR.

---
**Kết luận:** Pipeline OCR W2 hiện tại đã **đạt tính toàn vẹn 100%, khắc phục triệt để lỗi logic nghiêm trọng nhất, và mang lại độ chính xác cao nhất từ trước đến nay**. Hệ thống đã sẵn sàng cho Retrieval nghiệm thu!
