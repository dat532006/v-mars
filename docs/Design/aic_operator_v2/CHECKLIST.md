# CHECKLIST — thứ tự implementation

Mỗi mục có tiêu chí "xong" kiểm được bằng tay. Sau P0 là đã có luồng chạy được đầu-cuối cho một query.

## P0 — nối luồng mới

0. **Workspace authority** — sửa một approval, xoá localStorage của trình duyệt, mở lại: trạng thái vẫn đúng vì đọc từ workspace. localStorage chỉ làm nhanh hơn, không phải nơi giữ sự thật.
1. **Paste query** — dán đề bài + chọn type + query id → Search chạy được **không cần import file nào**. Sau khi lưu, BTC source khoá lại; search text vẫn sửa được tới trước LOCK.

1b. **Import `.txt`** — *(nâng lên **P0** ngày 21/8/2026 theo product decision của phiên implementation; bản design gốc xếp mục này là tiện ích)*. Chọn một hoặc nhiều `.txt`; tên file `query-p<phase>-<n>-<type>.txt` quyết định id + type; TRAKE parse `E1:`…`En:` ra đúng `n_events`. File hỏng **không** bị bỏ im lặng: `INVALID_FILENAME` / `UNKNOWN_QUERY_TYPE` / `EMPTY_QUERY` / `MALFORMED_TRAKE` / `ENCODING_ERROR` / `DUPLICATE_QUERY` hiện trong bảng preview trước khi commit. Import không tự Search, không tự LOCK. Cả hai đường intake dùng **chung một** pipeline Search/review/submission — không có implementation retrieval thứ hai.
2. **Query text luôn hiển thị** — mở Review một query: đề bài/câu hỏi/chuỗi event hiện trên màn, không phải mở lại file.
3. **Search một query** — bấm Search: state `SEARCHING` chỉ ở query đó, arm status và `degraded` hiện đúng theo response.
4. **SEARCH_FAILED vs DEGRADED** — ngắt API ⇒ `SEARCH_FAILED`; tắt **một** arm mà vẫn có kết quả ⇒ `MACHINE_RESULT_DEGRADED`, arm fail hiện rõ, **nút LOCK bị chặn**, nút chính là "Search lại". `Debug LOCK` gắn badge `NON-STANDARD` và query đó không vào được pack official.
5. **Machine LOCK** — bấm LOCK: mọi slot có `machine`, cột M/S/A xuất hiện, nút approve xuất hiện, ledger có dòng `MACHINE_LOCKED`.
6. **Không rerun âm thầm** — sau LOCK: Search disabled, `title` nói phải Discard lock; đổi tham số không tự search; search text không sửa được nữa.
6b. **Retrieval profile khoá** — normal mode: arms/k/top/NMT read-only theo profile của round; đổi được chỉ qua `Advanced / Debug`, và ranking sinh ra mang badge `NON-STANDARD` ở mọi màn + ledger.
7. **Discard lock** — xác nhận rồi bấm: về `NOT_SEARCHED`, approvals biến mất, ledger ghi lại.
8. **Bốn nguồn approval** — thử đủ 4: `original`, `center_suggestion`, `group_reassignment`, `decoded_manual`; `approvalCounts` trong meta strip khớp; "Rút approval" trả về machine frame **kèm metadata của nó** (ảnh và `n` không lệch).
9. **Suggestion không đổi frame** — nạp suggestion: không slot nào đổi frame nộp; `suggested` và `mismatched` hiện đúng.
10. **Gate order** — dựng từng lỗi một, chữ hiện ra đúng thứ tự của `exportBlockedReason`.
11. **Nút chặn thật** — còn đèn đỏ: "+ Thêm vào pack" / "Freeze" mờ, không bấm được, `title` nói còn mấy đèn.
12. **Q&A bind (video_id, frame_id)** — đáp án rỗng ⇒ chặn; >100 ký tự ⇒ không gõ thêm; sau khi xác nhận: đổi **frame** của rank 1 ⇒ STALE; đổi **video** của rank 1 mà frame_id giữ nguyên ⇒ **vẫn STALE**; sửa answer ⇒ STALE; Discard lock ⇒ confirmation mất hiệu lực (snapshot khác).
13. **TRAKE tuple** — sửa được từng event; slot thiếu frame ⇒ "n-1/n — thiếu Ek" + chặn; chip "không áp dụng" cho collision hiện, **không** tính vào bộ đếm, và lý do ghi là `type === "trake"`. Đặt `n_events = 1` cho một query TRAKE thử: vẫn **không** vào domain collision của KIS/Q&A.
14. **mapped-only** — với `config.round_policy.mapped_only = true`: nút giải mã disabled kèm lý do; nạp một ranking cũ có slot `decoded_manual` ⇒ dòng đó và gate strip hiện **blocking ngay**, không đợi tới lúc export. Đổi cờ ở **backend config** ⇒ action mở lại (không hard-code hằng ở frontend). Config fail ⇒ decoded disabled **và** official pack blocked. `picked_frame_ids` chỉ chứa frame thật được chọn.
14b. **Lifecycle** — LOCK một KIS sạch, chưa chạm gì: state là `NEEDS_REVIEW` với badge `LOCKED`, và Overview đếm nó vào "locked, chưa ai xem". Đánh dấu `REVIEWED` cần `HUMAN_REVIEW_CONFIRMED` (bấm nút) — **không** cần `HUMAN_TOUCHED`: một KIS máy trả đúng sẵn được duyệt thẳng, không phải tạo mutation giả. Approval mới tạo va chạm ⇒ query `READY` quay lại `NEEDS_REVIEW` và mất `HUMAN_REVIEW_CONFIRMED`.

## P1 — collision, round, submission

15. **Panel nhóm** — mở được cả nhóm 3 rank ở rank 1/2/12 cùng lúc, không cuộn bảng.
16. **STAYER theo identity** — nhãn dựa trên `id(current) === id(machine)` của chính member; kéo member đó xuống rank khác ⇒ **vẫn** STAYER; member bị centring đưa sang identity khác ⇒ MOVER. Nhóm có 0 hoặc >1 STAYER thì hiện đúng như vậy, không ép chọn một.
17. **Lấy identity** — `approveGroupFrame` lấy frame mà member khác đã rời; nhóm chuyển `resolved`; ledger ghi.
18. **Slot phí ≠ nhóm** — header hiện hai số; gate dùng số **slot**.
19. **Loại member không phải cách giải** — loại một member: vẫn bị chặn, chữ đúng của `collisionBlockedReason`.
20. **Không Auto Fix All** — không có nút nào giải nhiều nhóm một lần.
21. **queryState()** — Overview và rail đọc cùng một hàm; đổi một approval làm số ở cả hai chỗ đổi theo.
22. **Overview động** — đổi `expected_queries` ở server: Total và bản đồ đổi theo; không chỗ nào hard-code số query (30 trong prototype chỉ là ví dụ).
23. **12 chỉ số** — đủ Total / Not searched / Searching / Search failed / Machine locked / Needs review / Reviewed / Ready / Unresolved collisions / Q&A missing-stale / TRAKE invalid / Coverage.
24. **Pack** — thêm/bỏ, chia sẻ `.json`, nhập của người khác, xung đột hiện ra và không ghi đè im lặng.
25. **Coverage là gate** — pack thiếu câu ⇒ Freeze bị chặn trước khi gọi server.
26. **Submission đọc từ response** — 6 thẻ hiện đúng `manifest_sha256`, `manifest_is_official`, `expected_queries`, `coverage_ok`, `missing_queries`, `validator_*`, `ranked_*`, `zip_sha256`, `debug_export`, `upload_ready`.
27. **Debug export** — bật ⇒ chip nổi bật + kết quả luôn NOT UPLOAD-READY; **không** được nhớ sang lần sau.
28. **config fail ⇒ BLOCKED** — chặn `/api/aic/config`: trạng thái `MANIFEST AUTHORITY UNKNOWN`, Freeze/Pack **không bấm được**, đèn official **không** xanh; giá trị compiled-in chỉ hiện làm diagnostic.
28b. **NON-STANDARD không vào pack official** — query LOCK bằng Debug LOCK hoặc chạy profile khác: bị chặn khỏi pack official, và badge hiện ở Overview + ledger.
29. **Ledger** — mỗi loại thay đổi (lock, 4 approval, collision, rank, exclude, answer, trake event, freeze, pack) sinh đúng một dòng có nguồn + lý do; xuất CSV mở được.
30. **Lưu / khôi phục / dirty / undo** — reload giữa phiên: ranking và approvals còn; "chưa lưu N thay đổi" đúng; ⌘Z hoàn tác được reorder, approval và answer.
31. **Chuyển rank bất kỳ** — gõ số + Enter và kéo thả cùng cho một kết quả.

## P2 — tiện, không chặn

- Slider cỡ ảnh 3 mức (không đổi số cột); drawer là chỗ xem ảnh lớn.
- So sánh hai ảnh cùng cỡ lớn khi hai slot trông giống nhau.
- Cảnh báo "review mù" khi `keyframe_available` = 0 trên toàn bộ slot, kèm cách sửa (`AIC_KEYFRAME_DIR`).
- Đồng hồ hạn nộp.
- Bảng phím tắt (`?`): j/k, Shift+↑↓, số+Enter, t, x, n, g/G, o, a, ⌘Z, `[`/`]`.
- Drawer mở inline **không làm trôi vị trí cuộn**: giữ chiều cao drawer cố định và bù `scrollTop`,
  hoặc chuyển thành panel bên phải. Không dùng `scrollIntoView`.
