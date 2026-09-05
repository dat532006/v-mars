# AIC Search V2 — Chính sách runtime "Accuracy-First"

**Ngày ban hành:** 2026-08-27
**Người quyết định:** người dùng (Leader). Đây là **quyết định của người**, không
phải kết luận suy ra từ một report nào.
**Phạm vi:** mọi quyết định promotion của Search V2 từ Phase 2B trở đi.
**Trạng thái:** `ACTIVE`.

Đây là **chủ sở hữu duy nhất** của câu trả lời cho câu hỏi "latency/RAM có chặn
promotion không". Nếu một tài liệu khác trong repo nói khác, tài liệu đó là
**lịch sử**, và file này thắng.

---

## 1. Quyết định gốc

```text
SEARCH_V2_PRIMARY_PRIORITY=ACCURACY_FIRST
```

Nghĩa là:

> **độ chính xác / khả năng tìm đúng video-frame  >  tối ưu vài giây latency**

### Vì sao

Vòng sơ tuyển kéo dài **khoảng 3 tiếng** và có **3 đợt nộp** (submission
window). Trong 3 tiếng đó, thứ giết chết điểm số không phải là một câu tìm chậm
hơn vài giây, mà là một câu **tìm không ra** hoặc **xếp hạng đúng ở hạng 87**.

Bằng chứng lịch sử: đêm thi Round 1 (xem
[`docs/Reports/Round1/AIC_BTC_Round1_Postmortem_2026-08-21.md`](../../Reports/Round1/AIC_BTC_Round1_Postmortem_2026-08-21.md))
latency trung vị là **961 ms** — máy chạy rất nhanh — nhưng người vận hành phải
kéo ứng viên từ hạng 91, 87, 80, 47, 36 lên đầu, và machine top-1 bị thay ở
**13/25 câu**. Nút thắt là **chất lượng ranking**, không phải tốc độ. Cũng đêm
đó, máy chạy hết 25 câu trong ~2 phút còn người soi 15 câu mất ~82 phút.

Vậy nên: **thêm vài giây mỗi truy vấn là chấp nhận được**, nếu vài giây đó làm
tăng xác suất tìm đúng video/frame.

---

## 2. Các cổng chặn hiệu năng cũ — đã NGHỈ HƯU

```text
P95_2812MS_HARD_GATE=RETIRED
RSS_4891MIB_HARD_GATE=RETIRED
HUMAN_LATENCY_GOVERNANCE_REQUIRED=false
PERFORMANCE_REMEASUREMENT_REQUIRED_FOR_RUNTIME_GO=false
```

Giải thích từng thuật ngữ:

| Thuật ngữ tiếng Anh | Nghĩa |
|---|---|
| **P95 latency** | thời gian phản hồi ở phân vị 95 — tức 95% truy vấn nhanh hơn con số này |
| **hard gate** | cổng chặn cứng: không đạt là **không được** cho lên production, không có ngoại lệ |
| **RSS** (Resident Set Size) | lượng RAM thật mà tiến trình đang chiếm |
| **Human Latency Governance** | quy trình bắt buộc phải có một Human Decision Sheet do người ký, chỉ để phê duyệt con số latency |
| **Runtime GO** | quyết định cho phép bật Search V2 chạy thật (không còn là thí nghiệm) |

**Từ nay:** một con số đo hiệu năng **tự nó không còn quyền chặn promotion**.

### Không được dựng trần mới

Không thay `2812 ms` bằng `4000 ms`, `5000 ms` hay bất kỳ con số nào khác. Việc
retire ở đây **không phải** là nới trần — mà là **bỏ cơ chế trần số học** làm
điều kiện promotion. Dựng một trần mới là quay lại đúng vấn đề vừa gỡ bỏ.

### Số đo cũ vẫn là bằng chứng lịch sử

`2812 ms` và `4891 MiB` **vẫn giữ nguyên** trong các báo cáo Phase 0B/Phase 2B.
Không sửa thân bài báo cáo cũ để khớp chính sách mới — đính chính được **thêm
vào**, không viết đè. Đọc chúng như "số đo tại thời điểm đó", không phải như
"điều kiện phải đạt hôm nay".

Bối cảnh quan trọng: `2812 ms` vốn được chọn là **Phase 0B OFF P95 × 1,10** —
một khoản dung sai hồi quy (regression allowance) trên **một máy tham chiếu duy
nhất**. Nó **chưa bao giờ** là cam kết chất lượng dịch vụ (SLA) với người dùng.

---

## 3. Hiệu năng vẫn được theo dõi

Bỏ cổng chặn **không** có nghĩa là bỏ đo.

- Latency và RAM vẫn là **thông tin chẩn đoán** hữu ích: chúng cho biết một thay
  đổi có làm hệ thống xấu đi bất thường không.
- Vẫn ghi số đo vào report khi có.
- Nhưng: **một con số vượt ngưỡng lịch sử, tự nó, không còn là lý do BLOCKED.**

Khác biệt cần nhớ: *"chậm hơn trước"* là **thông tin**. *"chậm tới mức không
dùng được"* là **blocker** — và blocker đó nằm ở §4, mô tả bằng hành vi chứ
không bằng con số.

---

## 4. Blocker thật về tài nguyên

Runtime **VẪN BỊ CHẶN** nếu gặp bất kỳ điều nào sau đây:

| Mã | Nghĩa tiếng Việt |
|---|---|
| `CRASH` | chương trình chết giữa chừng |
| `OUT_OF_MEMORY` | hết RAM đến mức tiến trình chết hoặc không chạy được |
| `UNBOUNDED_MEMORY_GROWTH` | RAM cứ tăng mãi, không có dấu hiệu ổn định (rò rỉ bộ nhớ) |
| `DEADLOCK_OR_HANG` | chương trình treo, không trả kết quả |
| `UNBOUNDED_QUERY_WORK` | một truy vấn có thể chạy khối lượng công việc không giới hạn (không có trần vòng lặp/fan-out) |
| `SYSTEM_BECOMES_UNUSABLE` | máy không còn dùng được để vận hành vòng thi |

Đây là các blocker về **hành vi**, không phải về **ngưỡng số**. Chúng không bị
retire và không được nới.

---

## 5. Blocker về tính đúng đắn / độ chính xác

`BLOCKED` nếu:

- mất query hoặc mất clue (một phần câu hỏi bị bỏ rơi trên đường xử lý);
- hiểu sai nội dung query;
- `official frame identity` sai — tức ánh xạ về đúng frame chính thức bị sai;
- provenance / nguồn gốc kết quả sai (không truy được kết quả đến từ đâu);
- `raw fallback` bị phá — đường truy hồi bằng nguyên văn query không còn chạy
  song song được nữa;
- production ordering thay đổi ngoài dự kiến (thứ tự kết quả đổi mà không ai
  chủ ý);
- candidate/evidence contract sai;
- `authority mismatch` — file authority đã khoá không khớp byte/hash đã pin;
- `bounded execution contract` bị phá — mất trần chi phí thực thi;
- accuracy regression rõ ràng (tìm kém đi thấy được);
- `semantic verification` fail.

Nhóm này **nghiêm ngặt hơn** nhóm hiệu năng. Accuracy-First nghĩa là siết ở đây,
nới ở kia — không phải nới cả hai.

---

## 6. Thứ tự ưu tiên

Khi hai mục tiêu xung đột, đi từ trên xuống:

1. retrieval accuracy / recall
2. định vị đúng video và đúng frame
3. semantic correctness (hiểu đúng ý câu hỏi)
4. provenance / khả năng tái lập
5. ổn định vận hành
6. tối ưu latency / RAM

**Quy tắc chốt:** tối ưu hiệu năng **không được cố ý đánh đổi độ chính xác**, trừ
khi người (Leader) phê duyệt rõ ràng cho từng trường hợp cụ thể.

---

## 7. Ảnh hưởng tới Phase 2B

Trước chính sách này, Phase 2B trượt promotion hai lần vì ON P95 latency và ON
peak RSS vượt trần Phase 0B, trong khi phần semantic/correctness đã `PASS`
(xem [`docs/Reports/Phase2/README.md`](../../Reports/Phase2/README.md) mục 15 và
mục 23–25).

Theo chính sách này:

- hai lý do trượt đó **không còn là lý do chặn**;
- nhưng Phase 2B **vẫn chưa có Runtime GO** — vì GO cần một vòng review chức
  năng cuối theo đúng tiêu chí Accuracy-First, chưa ai làm.

```text
PHASE2B_RUNTIME_GO=NOT_YET
NEXT_ACTION=PHASE_2B_FINAL_FUNCTIONAL_REVIEW_ACCURACY_FIRST
```

Chính sách này **không** tự cấp GO. Nó chỉ bỏ đúng những cổng chặn mà người đã
quyết định cho nghỉ hưu.

---

## 8. Cấm suy diễn quá tay

Chính sách này **không** cho phép:

- bắt đầu Phase 2B.5 hay Phase 3;
- đổi K, top-K, arms, model, corpus hay retrieval policy;
- đổi default `experimental_search_v2` (vẫn `false` cho tới khi có GO);
- nới bất kỳ authority lock nào;
- coi "chậm hơn" là "được phép chậm vô hạn".
