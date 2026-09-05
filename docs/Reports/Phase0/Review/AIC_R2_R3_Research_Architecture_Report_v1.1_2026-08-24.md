# AIC R2/R3 Research & Architecture Report — v1.1 Audited

**HCMC AI Challenge / Video Retrieval**  
**Ngày cập nhật:** 24/08/2026  
**Phiên bản:** Research & Architecture v1.1 — audited rewrite  
**Trạng thái:** Architecture proposal — **không phải implementation plan, không phải production promotion approval**

---

## Kết luận ngắn

Sau khi đọc lại bốn bộ truy vấn `R1_OLD.txt`, `R2_OLD.txt`, `R3_OLD.txt`, `R1_NEW.txt`, đối chiếu report v1.0 với trạng thái hệ thống 22–23/08/2026 và kiểm chứng lại các nguồn nghiên cứu bên ngoài, kết luận của phiên bản v1.1 là:

1. **Hướng kiến trúc của report v1.0 là đúng về xương sống.** Hệ thống cần dịch chuyển từ tư duy “tìm frame giống toàn bộ câu mô tả nhất” sang **evidence-centric video retrieval**: bảo toàn raw query → cấu trúc hóa clue → retrieve từng clue bằng modality phù hợp → hợp nhất candidate ở cấp video → kiểm tra quan hệ thời gian → tìm lại toàn timeline trong video đúng → verifier/solver theo dạng bài → map về official frame/answer có provenance.
2. **R1 cũ đã có các hard island về OCR/QA và exact temporal boundary.** R2 cũ mới là nơi multi-shot video fingerprint trở thành pattern chủ đạo; R3 cũ tạo một hard tail rõ rệt về relation, negation, counting và symbolic/compositional reasoning. Vì vậy lịch sử tiến hóa không nên mô tả đơn giản rằng “R2 mới bắt đầu temporal, R3 mới bắt đầu reasoning”.
3. **R1 năm nay đã hấp thụ đáng kể pattern của R2 cũ.** Multi-scene, beginning/end clue, count, OCR/numeric QA và fine-grained temporal semantics không còn là ngoại lệ. Do đó không thể chờ tới R2/R3 mới xây video-level aggregation và verifier.
4. **Điểm yếu được report v1.0 chỉ ra phần lớn là chính xác**, nhưng cần phân biệt rõ: (a) gap production thực sự; (b) primitive/contract đã được chuẩn bị nhưng chưa nối runtime; (c) blocker đo lường/provenance còn thuộc Làn B.
5. **Hai thay đổi kiến trúc quan trọng so với v1.0:**
   - Query Structurer **không được trở thành single point of failure**; raw full-query retrieval phải tồn tại song song như safety path.
   - `Temporal Sequence DP` được nâng lên thành **Typed Temporal Constraint Layer**; DP là một engine thực thi cho strict order, không phải toàn bộ abstraction thời gian.
6. `Coverage Fusion` trong v1.0 được hạ từ một công thức gần như mặc định xuống thành **một họ giả thuyết Video-level Evidence Aggregation phải benchmark**. Visual similarity, OCR BM25, ASR lexical và object signals không cùng thang đo; không được cộng score trực tiếp rồi gọi là tối ưu.
7. Với bốn file query hiện có, benchmark lịch sử khả dụng không còn là 88 unique như v1.0. Có thể xây tối đa **111 query unique từ dữ liệu đang có**: 24 R1_NEW + 29 R2_OLD + 35 R3_OLD + 23 query thực sự hiện diện trong `R1_OLD.txt`. File R1_OLD hiện không chứa q3 và q21; không được tự bịa hai câu thiếu.
8. **Không mở T3.2 OCR production integration chỉ dựa vào kiến trúc này.** Làn A đã khóa contract; Làn B vẫn còn blocker về canonical corpus/baseline, exact production ordering, independent labels, A2 và producer provenance. Production defaults phải giữ nguyên cho tới khi gate cross-lane PASS.

**Verdict:** `APPROVE WITH MATERIAL AMENDMENTS` đối với report v1.0. Kiến trúc v1.1 dưới đây nên được dùng làm basis cho implementation plan tiếp theo.

---

# 1. Mục tiêu và câu hỏi nghiên cứu

Báo cáo v1.1 trả lời sáu câu hỏi:

1. Độ khó và cách ra đề của R1/R2/R3 năm trước thay đổi như thế nào?
2. R1 năm nay đã dịch chuyển tới đâu so với R2/R3 cũ?
3. Những failure mode nào của hệ thống hiện tại là **đã được chứng minh**, không chỉ suy đoán?
4. Kiến trúc nào phù hợp với distribution truy vấn hiện có nhưng vẫn bảo toàn backbone/safety đã xây?
5. Paper và hệ thống thi VBS thực sự bảo vệ phần nào của kiến trúc; phần nào vẫn chỉ là engineering hypothesis?
6. Benchmark/promotion gate nào cần có trước khi một module được phép trở thành production default?

Mục tiêu không phải tìm một “SOTA architecture” trên giấy. Mục tiêu là một kiến trúc có thể **đo, ablate, fail closed và triển khai dần** trên corpus/luật thi thực tế.

---

# 2. Source of truth và policy bằng chứng

## 2.1. Thứ tự nguồn nội bộ

Khi các report mâu thuẫn, dùng thứ tự:

1. Code/config và artifact ở pinned HEAD hoặc run đã seal.
2. Runtime/test evidence có command/hash/provenance.
3. Report remediation/implementation mới hơn.
4. Report kiến trúc snapshot cũ hơn.
5. Suy luận kiến trúc.

`CURRENT_SYSTEM_ARCHITECTURE.md` là snapshot 14/08 và hữu ích cho backbone, nhưng trạng thái mới phải cross-check với các report 22–23/08, đặc biệt Làn A remediation và Làn B pre-T3.2 review.

## 2.2. Dữ liệu query

| Tập | Dữ liệu thực sự có | Unique khả dụng | Vai trò |
|---|---:|---:|---|
| R1_OLD | 23 mục hiện diện; thiếu số 3 và 21 trong file được cung cấp | 23 | baseline lịch sử, cho thấy temporal/OCR hard cases đã xuất hiện sớm |
| R2_OLD | 30 mục; q3=q4 trùng nội dung | 29 | multi-shot, start/end, OCR/count, event localization |
| R3_OLD | 35 mục | 35 | compositional hard tail: relation, negation, count, symbolic sequence |
| R1_NEW | 25 file; q8=q14 trùng nội dung | 24 | baseline hiện tại và tín hiệu xu hướng năm nay |
| **Tổng** | 113 entries hiển thị | **111 unique khả dụng** | historical capability benchmark mở rộng |

Không giả định KIS/QA/TRAKE chính thức cho các bộ OLD nếu wording không cho biết. Taxonomy trong báo cáo là **phân loại phân tích**, không phải nhãn BTC.

## 2.3. Policy nguồn ngoài

Nguồn ngoài chỉ được dùng để:

- bảo vệ **nguyên lý thiết kế**;
- gợi ý candidate module;
- cung cấp failure mode hoặc phương pháp evaluation.

Nguồn ngoài **không được dùng** để tuyên bố một implementation AIC cụ thể là tối ưu. Promotion chỉ dựa trên internal benchmark có ground/silver evidence độc lập và exact production-route replay.

---

# 3. Khung đánh giá độ khó

Mỗi query được nhìn qua các capability sau:

1. `STATIC_VISUAL`: một frame có đủ semantic chính.
2. `MULTI_SCENE`: clue phân tán qua nhiều shot/segment.
3. `TEMPORAL_ORDER`: cần A trước B, B sau C, v.v.
4. `TEMPORAL_ROLE`: beginning/end/middle/approximately N seconds later.
5. `BOUNDARY`: first/last/start/complete-contact/complete-emptying.
6. `OCR`: scene text, number, title, sign, infographic.
7. `ASR`: spoken entity/fact có khả năng không hiện trong hình.
8. `COUNT_ATTRIBUTE`: exact count, màu, state, category.
9. `RELATION`: trái/phải, giữa, cùng hàng, hơn/kém, relative comparison.
10. `NEGATION`: “không có biển số”, “không xuất hiện”, v.v.
11. `WORLD_KNOWLEDGE`: clue cần bridge từ hình/text sang entity ngoài hình.
12. `SYMBOLIC_COMPOSITION`: query tự định nghĩa symbol/ID/program rồi yêu cầu track qua thời gian.

### Thang độ khó phân tích

- **D1 — Static distinctive:** một frame/shot đủ đặc trưng.
- **D2 — Multi-attribute:** một scene nhưng cần nhiều attribute/count/OCR nhẹ.
- **D3 — Multi-scene / QA:** cần evidence phân tán hoặc OCR/QA rõ.
- **D4 — Temporal/constraint heavy:** cần order, first/last, relation/count đáng tin cậy.
- **D5 — Compositional/symbolic:** cần dựng state/program/graph rồi reasoning nhiều bước.

Đây là rubric phục vụ thiết kế, **không phải điểm chính thức của BTC**.

---

# 4. R1_OLD — hard cases đã xuất hiện từ vòng đầu cũ

R1_OLD không nên được mô tả như một vòng chỉ có static visual retrieval. Phần lớn query vẫn là KIS trực quan, nhưng đã có các hard island quan trọng.

## 4.1. Pattern chính

### Static/multi-attribute

Nhiều câu có scene rất đặc trưng: lễ hội, chim, nông thôn, món ăn, người biểu diễn, đua xe đạp. Đây là vùng mà visual embedding có thể hoạt động tốt nếu distinctive object/scene nằm trong keyframe.

### Temporal sequence

Các câu như q12, q13, q24, q25 chứa diễn tiến hoặc quan hệ trước/sau. q25 không chỉ cần khoảnh khắc vượt ba tay đua; wording còn yêu cầu người này tiếp tục dẫn đầu tới đích. Đây là “future consistency constraint”, không thể xác minh từ một frame độc lập.

### Exact boundary / TRAKE-like

q4 và q16 là ví dụ mạnh:

- first ingredient enters bowl;
- first contact with oil;
- first piece leaves pan;
- last piece fully leaves pan;
- starts rotating;
- first moment all feet touch ground;
- first bow / first dragon movement.

Các predicate này là **state transition**, không phải semantic similarity.

### OCR / QA

q15, q19, q22 yêu cầu địa danh, thơ hoặc recipe title. Chúng cho thấy OCR/ASR/entity extraction đã quan trọng từ R1 cũ.

## 4.2. Ý nghĩa kiến trúc

R1_OLD chứng minh ba điều:

1. Exact temporal boundary không phải vấn đề chỉ của R3.
2. OCR/QA không phải add-on hiếm.
3. Một kiến trúc future-proof phải giữ path cho state transition và evidence extraction ngay từ sớm.

---

# 5. R2_OLD — multi-shot video fingerprint trở thành pattern chủ đạo

Đây là phần pattern rõ nhất của bộ OLD.

## 5.1. Query không còn mô tả một frame

Ví dụ:

- q7: người tuyết khổng lồ ở đầu → bình gốm xanh-trắng ở cuối;
- q8: cầu vòm đỏ → khoảng 30 giây sau → ca-nô tạo vòng sóng;
- q20: cào muối → đoàn người vẫy tay → căn nhà có câu chữ;
- q26: Trump interview → đoàn người dọc bờ biển → người vác bao tải trắng.

Một frame ở đầu không thể chứa clue ở cuối. Vì vậy objective đúng là:

```text
clue A @ t1
clue B @ t2
clue C @ t3

video đúng = coverage(A,B,C) cao + temporal constraints hợp lý
```

không phải:

```text
frame đúng = embedding(frame) gần embedding(full_query)
```

## 5.2. Temporal role là signal có cấu trúc

Các từ “mở đầu”, “tiếp đó”, “kết thúc”, “khoảng 30 giây sau” là soft constraints. Chúng không nên bị bỏ như văn phong, nhưng cũng không nên trở thành hard filter tuyệt đối vì clip boundary và mô tả con người có sai số.

## 5.3. Fine-grained event vẫn tồn tại

q10 và q22 yêu cầu first contact, start rotating, first pointing, fully crouched. R2 vì vậy cần cả:

- video retrieval;
- moment localization;
- boundary verification.

## 5.4. OCR / count / infographic

q13, q14, q21 cho thấy text/number/count có thể là clue phân biệt hoặc answer evidence. Vision embedding không nên gánh toàn bộ các nhiệm vụ này.

## 5.5. Kết luận R2

R2 yêu cầu **video-first evidence composition**. Per-clue retrieval và group-by-video là P0; temporal alignment là P0 cho subset sequence-heavy.

---

# 6. R3_OLD — hard tail chuyển sang compositional constraints

R3 không phải 35/35 đều cực khó. Nhiều câu vẫn là visual retrieval. Nhưng phần đuôi khó đã thay đổi bản chất.

## 6.1. Negation + attribute

q6 yêu cầu đồng thời:

- xe đầu màu trắng;
- đèn U ngược nhấp nháy;
- **không có biển số**;
- họa tiết ở giữa đầu xe.

Embedding rất giỏi positive similarity nhưng negation thường cần verifier riêng.

## 6.2. Relative/comparison

q31 yêu cầu reasoning trên split-screen:

- panel phải có màu áo/vị trí chữ khác;
- ở cảnh sau, panel giữa có tóc ngắn hơn hai panel còn lại.

Đây là relative relation, không chỉ object presence.

## 6.3. Counting

q32 cần đếm số “miếng” trên vỉ nướng trong đúng process context. Count phải được xác minh trên đúng moment và có handling cho occlusion/duplicate region.

## 6.4. Symbolic program — q30

q30 định nghĩa một mapping spatial trước:

```text
vị trí các chén/dĩa quanh đĩa trung tâm
→ đánh số clockwise 1..N
```

sau đó yêu cầu track chuỗi:

```text
1 → 2 → 4 → 5 → 6 → 3 → 6 → ? → 2 → 1 → ?
```

Các số 1..6 **không có trong pixel**; chúng là symbol do query tạo ra. Bài toán gồm:

1. spatial enumeration;
2. identity persistence;
3. event tracking;
4. wildcard handling;
5. ordered sequence matching;
6. completion boundary.

Đây là một mini symbolic-video program. Nó không nên nằm trên critical path của mọi query; cần plugin solver riêng.

## 6.5. Kết luận R3

Cách mô tả chính xác là:

> **R3 giữ nhiều query retrieval thông thường nhưng phát triển một hard tail rõ rệt của compositional video reasoning.**

Không nên viết rằng toàn bộ R3 “chuyển từ retrieval sang reasoning”.

---

# 7. R1_NEW — difficulty floor đã tăng

R1_NEW có 25 file nhưng q8=q14, tức 24 nội dung unique.

## 7.1. Multi-constraint static scene

q1 yêu cầu đồng thời:

- hơn 5 người;
- xếp hàng;
- hai tay chạm mũi chân;
- đúng một người đeo kính;
- đúng ba người đội nón đỏ.

Đây là ví dụ điển hình của “high semantic similarity nhưng constraint satisfaction sai”.

## 7.2. Multi-shot narrative

q2, q5, q6, q7, q13, q18, q20, q21, q24 đều mô tả nhiều scene hoặc đầu→cuối. R2-style narrative đã xuất hiện dày ngay R1.

## 7.3. OCR/numeric QA

q3, q9, q12, q15, q17, q23 có text/number/count hoặc answer-bearing evidence. Đặc biệt q15 là map legend + count; q12 cần price/oil text; q23 cần layout của slide.

## 7.4. Boundary/event

q16 vẫn là TRAKE với first/complete semantics; q19 có sequence trên cột và object interaction.

## 7.5. Kết luận R1_NEW

R1_NEW chưa có symbolic monster kiểu R3 q30, nhưng **mặt bằng đã tiệm cận R2 cũ**. Vì vậy P0 trước R2 phải là:

- multi-clue video retrieval;
- temporal constraints;
- OCR evidence;
- within-video automatic localization;
- count/attribute verifier cho top-N.

---

# 8. Xu hướng tiến hóa và dự đoán R2/R3 năm nay

Đây là suy luận, không phải thông tin BTC.

| Capability | R1_OLD | R2_OLD | R3_OLD | R1_NEW | Dự đoán |
|---|---|---|---|---|---|
| Multi-shot | Có | **Rất cao** | Cao | **Rất cao** | R2 tiếp tục tăng |
| Temporal order | Có hard cases | **Rất cao** | Cao | Cao | R2/R3 tiếp tục |
| Beginning/end role | Có | Rất cao | Cao | Cao | Khả năng cao |
| Exact boundary | Cao ở TRAKE subset | Cao | Cao | Cao | Duy trì |
| OCR/number | Có | Cao | Cao | **Rất cao** | R2 cross-modal nhiều hơn |
| Count | Thấp–TB | TB | Cao | Cao | tăng |
| Relative comparison | Thấp | TB | **Rất cao tail** | TB | R3 risk cao |
| Negation | Thấp | Thấp–TB | Cao tail | Thấp | R3 risk |
| Symbolic sequence | Thấp | Thấp | **Rất cao tail** | Thấp | tail R3 |

Dự đoán ưu tiên cao:

1. Multi-shot dài hơn, clue đầu/giữa/cuối.
2. OCR/scene-text + visual clue trong cùng query.
3. A→B→C có soft role/gap.
4. Count/attribute/relation tăng.
5. Exact first/last/contact vẫn xuất hiện.
6. R3 có thể có symbolic/comparison hard tail.

---

# 9. Audit hệ thống hiện tại

## 9.1. Backbone mạnh đã có

### Official keyframe identity

Corpus nằm trên lưới official keyframe BTC. `keyframe_map` là authority cho `n ↔ frame_idx`; không recompute identity từ FPS/PTS. Đây là nền tảng đúng cho submission và temporal evaluation.

### Một retrieval core dùng chung

CLI và HTTP dùng cùng `backend/aic/service.py`, giảm divergence giữa benchmark và runtime core.

### 3-arm retrieval + RRF

Production baseline giữ ba arm và RRF. Đây là ensemble hữu ích, nhưng v1.1 không gọi nó “universal superior” nếu chưa có broad clean benchmark.

### Within-video search

Hệ thống đã có `/api/aic/search-in-video` trên **toàn bộ official mapped keyframes của selected video**, không bị giới hạn global top-100. E2E đã chứng minh target có thể vắng global top-100 nhưng vẫn được tìm trong video và đi tới valid pack.

### Human-review/submission safety

Machine ranking immutable, suggested/approved tách, duplicate/collision, Q&A stale, freeze/hash, manifest/preflight và upload-ready fail-closed là tài sản lớn. Kiến trúc mới phải giữ các invariant này.

## 9.2. Gap đã được chứng minh

| Gap | Severity | Evidence/status | Hệ quả |
|---|---|---|---|
| Global KIS vẫn frame-first | P0 | chưa có production video-level multi-clue aggregator chung | miss/rank thấp khi clue phân tán |
| Generalized temporal constraint cho KIS chưa có | P0 | TRAKE có DP riêng, KIS chưa có layer tổng quát | video đủ clue nhưng sai order vẫn lên cao |
| Query tower truncation | P0 input | 17/25 R1_NEW bị vượt text-tower budget | suffix/ending clue bị mất ở encoder |
| OCR chưa production-route | P0 capability | artifact đủ nhưng runtime integration chưa tồn tại | text/numeric QA không có channel đúng nghĩa |
| ASR chưa là AIC production signal được xác nhận | P1 | chưa có evidence path hiện tại | spoken entity/fact có thể miss |
| Count/relation/negation verifier | P1 | chưa có solver production chuyên biệt | hard constraint dựa vào embedding |
| Symbolic solver | P2 | chưa có | R3 q30-class gần như không giải có hệ thống |
| Correctness labels/provenance | P0 measurement | Làn B còn blockers | không được promote module mới đáng tin |

## 9.3. OCR trạng thái chính xác

Làn A đã chuẩn bị contract:

- OCR key `(video_id,n)`;
- resolve canonical `frame_idx`;
- supplemental candidate union Option B;
- dedupe final identity;
- bounded lexical search;
- provenance/snapshot semantics;
- gate off giữ baseline;
- gate on missing/corrupt phải explicit degraded.

Nhưng **production service chưa đọc OCR artifact**. Không có OCR arm/routing/fusion/default mới.

Làn B còn P0 về:

- canonical corpus bytes/version;
- clean reproducible baseline;
- exact production-route ordering;
- independent 7/18 labels;
- OCR A2 discrepancy;
- producer code/config/input provenance.

Do đó trạng thái toàn cục là:

```text
Lane A pre-T3.2 contracts/remediation = COMPLETE
Lane B evidence/handoff gates       = BLOCKED / OPEN
OCR production integration           = NOT OPEN
Production defaults                  = UNCHANGED
```

---

# 10. Nguyên tắc kiến trúc v1.1

## P1 — Raw query là immutable evidence

Không rewrite mất nội dung gốc. Structured representation chỉ là derived view.

## P2 — Structured path không được là single point of failure

Raw full-query retrieval và structured per-clue retrieval chạy song song, sau đó union evidence.

## P3 — Retrieve evidence trước, reason sau

Không đưa hàng nghìn frame vào một VLM rồi kỳ vọng model tự tìm bằng chứng.

## P4 — Group by video trước khi reasoning multi-scene

Nếu query mô tả A/B/C ở nhiều shot, đơn vị reasoning chính phải là video/timeline, không phải một frame độc lập.

## P5 — Temporal semantics là typed constraints

`BEFORE` chỉ là một relation. Cần model hóa START/END/FIRST/LAST/APPROX_GAP/NEAR/SAME_SHOT…

## P6 — Modality tách, provenance tách

Visual/OCR/ASR/object/metadata giữ index và score/provenance riêng. Không ép tất cả thành một vector duy nhất.

## P7 — Deterministic verifier ưu tiên trước generative oracle

Count, negation, first/last/contact cần evidence/state transition có thể audit. VLM là late verifier, không phải nguồn chân lý duy nhất.

## P8 — Optional solver cho hard tail

Symbolic q30-class không được làm complexity của mọi query.

## P9 — Official identity cuối đường không thay đổi

Dù raw-frame scan hay VLM tìm moment, output cuối vẫn map về official frame/answer theo luật thi.

## P10 — Measure before promote

Mọi module mới phải qua clean benchmark và exact production-route no-regression.

---

# 11. Kiến trúc đề xuất v1.1

```mermaid
flowchart TB
  Q["IMMUTABLE RAW QUERY"]

  Q --> RQ["Raw-query retrieval view"]
  Q --> QS["Lossless Query Structurer\nsource-span provenance"]

  QS --> CL["Typed clues + constraints\nscene / OCR / ASR / count / relation / temporal"]
  CL --> PCR["Per-clue multimodal retrieval"]
  RQ --> CU["Bounded candidate union"]
  PCR --> CU

  CU --> ID["Canonical identity resolve + dedupe"]
  ID --> VA["VIDEO-LEVEL EVIDENCE AGGREGATION\nrank/score strategy selected by benchmark"]
  VA --> TC["TYPED TEMPORAL CONSTRAINT LAYER\nDP / matcher / soft priors"]
  TC --> TV["Top-N videos"]

  TV --> WV["Automatic full within-video retrieval"]
  WV --> CF["Coarse-to-fine raw-frame zoom"]
  CF --> DV["Deterministic / structured verifiers"]
  DV --> VV["Optional VLM verification"]
  VV --> TS["Task-specific solver\nQA / TRAKE / symbolic"]
  TS --> OM["Official frame / answer mapping"]
  OM --> PR["Provenance + machine snapshot"]
  PR --> HR["Human review / freeze / pack / validate"]
```

---

# 12. Lớp 0 — Offline multimodal evidence store

Giữ official keyframe corpus làm backbone. Mỗi modality version/hash độc lập:

```text
(video_id, n)
 ├ visual CLIP/SigLIP embeddings
 ├ OCR text + conf + boxes
 ├ ASR spans/timestamps
 ├ object/attribute signals
 ├ media title/description
 └ canonical frame_idx / pts locator
```

Không cần concat thành một embedding. Lợi ích:

- modality-specific retrieval;
- dễ ablation;
- provenance rõ;
- lỗi một channel không phá identity channel khác;
- query router chỉ kích hoạt signal có ích.

OCR source key phải là `(video_id,n)`; candidate/export identity vẫn là `(video_id,frame_idx)` sau canonical resolve.

---

# 13. Lớp 1 — Immutable raw query + dual retrieval view

## 13.1. Raw path

Full query được đưa qua baseline retrieval view hiện tại, với handling token-budget rõ. Mục tiêu không phải tin raw embedding hoàn toàn mà giữ một safety net khi structurer parse sai.

## 13.2. Lossless Query Structurer

Structurer sinh derived representation:

```json
{
  "task": "KIS_MULTI_SCENE",
  "scenes": [
    {"id":"A", "text":"red steel arch bridge", "role":"START", "source_span":"..."},
    {"id":"B", "text":"speedboat creating circular wake", "role":"END", "source_span":"..."}
  ],
  "temporal": [
    {"type":"BEFORE", "a":"A", "b":"B"},
    {"type":"APPROX_GAP", "a":"A", "b":"B", "seconds":30, "tolerance":"soft"}
  ],
  "ocr_intents": [],
  "asr_intents": [],
  "constraints": [],
  "answer_intent": null
}
```

### Contract bắt buộc

- không thay raw query;
- mỗi clue trace về `source_span`;
- không tự thêm fact không có trong query;
- uncertainty được ghi lại;
- parse failure → raw path vẫn chạy;
- structured candidate không được xóa raw candidate trước late aggregation.

**Khác v1.0:** structurer không còn là cổng duy nhất tới downstream retrieval.

---

# 14. Lớp 2 — Per-clue multimodal retrieval

Mỗi clue chạy trên modality phù hợp:

- visual scene/action → current 3 visual arms;
- OCR/text/number → OCR BM25/ranked lexical;
- spoken/entity → ASR;
- object/attribute → object index;
- title/description → metadata lexical/vector.

Lấy bounded `TopK(clue, modality)` rồi **UNION**, không intersection sớm.

Mục tiêu Stage A là candidate recall:

> video đúng phải còn sống nếu chỉ một vài clue retrieve tốt.

OCR-only hit phải có thể trở thành supplemental candidate; không chỉ boost visual survivor.

---

# 15. Lớp 3 — Candidate union, canonical identity và dedupe

Trước video aggregation:

1. resolve `(video_id,n)` về canonical row;
2. giữ exact shipped `frame_idx`;
3. dedupe final `(video_id,frame_idx)`;
4. preserve per-modality evidence list;
5. enforce global/per-clue/per-video bounds;
6. deterministic tie-break.

Không suy `frame_idx` từ `pts_time × fps`.

---

# 16. Lớp 4 — Video-level Evidence Aggregation

Đây là thay đổi quan trọng so với report v1.0.

## 16.1. Không khóa sớm vào một CoverageScore

Công thức kiểu:

\[
C(v)=\sum_i w_i\max_t s_i(v,t)
\]

có trực giác tốt nhưng chưa đủ bằng chứng để làm default vì:

- một spurious max có thể thống trị;
- score các modality không calibrated;
- clue generic và clue distinctive không cùng reliability;
- missing evidence cần penalty khác false evidence;
- temporal consistency chưa nằm trong công thức.

## 16.2. Candidate strategies phải benchmark

Ít nhất so sánh:

### A. Rank-based clue RRF

Ít nhạy với scale giữa modality.

### B. Calibrated weighted coverage

Normalize/calibrate score theo modality rồi weighted aggregate.

### C. Soft-coverage / missing-clue penalty

Ưu tiên video có nhiều clue cùng đạt mức vừa phải hơn video có một clue cực mạnh.

### D. Learned lightweight fusion

Chỉ nếu có đủ label và tránh overfit.

## 16.3. Output cần giữ evidence matrix

```text
video V
  clue A: [best frame, modality, rank, score]
  clue B: [...]
  clue C: [...]
  coverage: ...
  missing: ...
```

Downstream temporal matcher cần matrix này, không chỉ một scalar score.

---

# 17. Lớp 5 — Typed Temporal Constraint Layer

V1.0 gọi lớp này là generalized temporal DP. V1.1 nâng abstraction:

```text
Temporal Constraint Graph
        ↓
matcher / DP / soft-prior scorer
```

## 17.1. Relation types

Tối thiểu:

- `BEFORE(A,B)`
- `AFTER(A,B)`
- `START_OF_VIDEO(A)`
- `END_OF_VIDEO(A)`
- `FIRST(A)`
- `LAST(A)`
- `NEAR(A,B)`
- `SAME_SHOT(A,B)`
- `APPROX_GAP(A,B,Δt)`
- `WITHIN_WINDOW(A,B,w)`
- `OPTIONAL(A)`
- `WILDCARD`

Strict increasing DP của TRAKE có thể tái sử dụng cho chuỗi `BEFORE`, nhưng không đủ để biểu diễn toàn bộ semantics.

## 17.2. Soft constraints

“Khoảng 30 giây sau” không được hard reject ở 29s hay 35s. Dùng penalty theo khoảng cách:

\[
P_{gap} = f(|(t_B-t_A)-\Delta|)
\]

với tolerance phải benchmark.

## 17.3. Beginning/end role

Dùng normalized timeline position:

\[
p=t/T
\]

rồi soft prior cho start/end; không hard-code first 5% nếu chưa đo.

---

# 18. Lớp 6 — Automatic full within-video retrieval

Current system đã có primitive đúng. V1.1 biến nó từ chủ yếu human rescue thành **automatic stage** sau video ranking.

Cho Top-N video:

1. search toàn official timeline cho từng clue;
2. giữ top temporal candidates/clue;
3. chạy temporal constraint matcher lần hai với candidate density cao hơn;
4. sinh top moments/video.

Human `Search this video` vẫn là fallback và inspection tool.

Lợi ích: sửa đúng failure class `correct video / wrong moment`, đã xuất hiện mạnh trong Round 1 postmortem.

---

# 19. Lớp 7 — Coarse-to-fine raw-frame localization

Official keyframe grid giới hạn temporal resolution. Với boundary query:

1. coarse official-keyframe evidence xác định vùng;
2. decode raw frames trong window nhỏ;
3. tăng density adaptive quanh action/state transition;
4. tìm boundary;
5. map kết quả về official frame hợp lệ theo submission rule.

Không dùng full-video dense decode mặc định cho mọi query.

---

# 20. Lớp 8 — Deterministic / structured verifiers

## 20.1. Count verifier

Input: top moment/window.  
Output: count + confidence + evidence regions/frame range.

Dùng cho R1_NEW q1/q15, R3 q32 và các câu exact count.

## 20.2. Attribute verifier

Màu áo, nón, object state, number of people, v.v.

## 20.3. Relation/comparison verifier

Left/right/middle, same team, relative hair length, split-screen difference.

## 20.4. Negation verifier

Không chỉ “search absence”. Cần:

- xác định vùng/object nơi attribute đáng lẽ xuất hiện;
- verify đủ visual evidence;
- tránh kết luận absence từ frame mờ/occluded.

## 20.5. Boundary/state-transition verifier

Ví dụ first contact:

```text
t-1: predicate = false
t  : predicate = true
```

last leaving:

```text
t  : object still intersects region
t+1: fully outside
```

Đây là lớp cần deterministic evidence hơn generic VLM judgement.

---

# 21. Lớp 9 — Optional VLM verification

VLM/MLLM hữu ích cho:

- complex semantic confirmation;
- relation khó viết rule;
- answer extraction từ small evidence set;
- ambiguous count/attribute arbitration.

Nhưng không được là oracle duy nhất cho:

- first/last;
- exact boundary;
- negation;
- exact count;
- symbolic sequence.

Lý do: nghiên cứu temporal consistency cho thấy Video-LLM có vấn đề robustness/consistency khi temporal grounding thay đổi theo query/content/task setting.

VLM chỉ nhận **bounded evidence** sau retrieval, không entire corpus/timeline.

---

# 22. Lớp 10 — Task-specific solvers

## 22.1. QA solver

Pipeline:

```text
video candidate
→ answer-bearing window
→ OCR/ASR/visual evidence
→ candidate answers
→ consensus / normalization
→ evidence-linked answer
```

Submission frame và answer evidence có thể khác vai trò; provenance phải ghi rõ.

## 22.2. TRAKE solver

Giữ explicit event list, typed boundary semantics và strict ordering. Có thể dùng current DP + boundary verifier.

## 22.3. Symbolic/event graph solver

Chỉ bật khi structurer detect symbolic mapping/program.

R3 q30 flow:

```text
spatial layout detection
→ assign query-defined IDs
→ track ingredient identities/events
→ sequence tokens
→ wildcard alignment
→ completion detector
```

Đây là P2/hard-tail plugin, không phải pre-R2 critical path.

---

# 23. Official output, provenance và human review

Mọi module mới phải trả evidence đủ để hệ thống hiện tại khóa snapshot:

```text
raw_query_sha
structurer_version + structured_query_sha
corpus/input hashes
modality/index versions
per-clue retrieval provenance
video aggregation strategy/version
constraint matcher version
within-video results
raw-frame scan parameters
verifier/solver versions
final canonical identity
```

Khi ranking/evidence config đổi, review cũ phải stale theo semantics hiện tại.

Không bypass:

```text
Machine LOCK
→ Human review/approval
→ Freeze
→ reviewed SHA
→ Pack
→ Official validator
→ upload_ready
```

---

# 24. Xử lý theo dạng query

## 24.1. Static distinctive

Raw + structured visual retrieval; verifier nhẹ. Không cần temporal graph nếu không có relation.

## 24.2. Multi-shot fingerprint

Per-clue retrieve → group video → evidence aggregation → typed temporal matcher → within-video.

## 24.3. Beginning/end

Soft normalized timeline prior + order relation.

## 24.4. Approximate time gap

`APPROX_GAP`, không hard threshold tuyệt đối.

## 24.5. OCR/number QA

Scene retrieval và answer retrieval tách. OCR-only candidate được phép vào union. Multi-frame OCR consensus khi text nhỏ/blur.

## 24.6. ASR/entity QA

Visual scene xác định video; ASR tìm answer-bearing span. Entity extraction phải link về timestamp evidence.

## 24.7. Counting

Retrieve đúng moment trước, count sau. Count không nên chạy trên hàng nghìn frame.

## 24.8. Relation/comparison

Top-N window → entity detection/tracking → explicit predicate evaluation.

## 24.9. Negation

Chỉ verify ở candidate context đủ chất lượng; không dùng embedding thấp làm bằng chứng “không có”.

## 24.10. First/last/contact

Coarse region → dense local scan → state transition → official mapping.

## 24.11. Symbolic sequence

Query-defined state machine/event graph; không convert thành một sentence embedding rồi kỳ vọng retrieval giải được.

---

# 25. Kiểm chứng nguồn nghiên cứu bên ngoài

Bảng dưới phân biệt **paper hỗ trợ nguyên lý gì** và **không chứng minh gì**.

| Nguồn | Claim được hỗ trợ | Không được suy quá mức |
|---|---|---|
| Multi-Query Video Retrieval, ECCV 2022 | nhiều mô tả/query representations có thể cải thiện retrieval/generalization | không chứng minh LLM structurer cụ thể của AIC là tối ưu |
| Toward Automation in Text-based Video Retrieval with LLM Assistance, CVPRW 2025 | query refinement, temporal-assisted retrieval, reranking, multimodal combination hữu ích cho KIS | không chứng minh raw query nên bị thay hoàn toàn bởi rewritten query |
| NII-UIT at VBS2025 | multimodal + dynamic temporal search có tính thực dụng trong VBS; hệ thống thắng Overall/Expert | thắng competition không phải causal ablation cho từng module |
| Towards Scalable and Context-Aware Multimodal IVR, Multimedia Systems 2026 | semantic embedding + scene text + speech + object cues + adaptive fusion + sequential retrieval | không chứng minh score fusion cụ thể nào đúng cho AIC |
| VRAG, CVPRW 2025 | retrieve relevant segments trước khi MLLM reasoning | không giải trực tiếp official-frame boundary |
| T*, CVPR 2025 | adaptive coarse-to-fine temporal search tăng long-video understanding dưới frame budget | không chứng minh cách mapping BTC exact first/last frame |
| DrVideo, CVPR 2025 | iterative retrieve-missing-evidence trước final reasoning | agent loop không cần bật cho mọi query |
| STEP, CVPR 2025 | structured spatio-temporal graph hỗ trợ compositional multi-step reasoning; report +21.3% trên tasks ≥3 steps | không chứng minh q30 solver cụ thể của AIC |
| Jung et al., CVPR 2025 | Video-LLM temporal grounding có consistency deficiency | không có nghĩa VLM vô dụng; chỉ biện minh late verification + deterministic evidence |

## 25.1. Kết luận từ literature

Các nguồn bảo vệ khá mạnh ba nguyên lý:

1. **multi-query / query refinement / multimodal retrieval**;
2. **retrieve/zoom evidence trước khi reasoning**;
3. **structured temporal/compositional representation** cho hard cases.

Các nguồn **không** bảo vệ trực tiếp:

- công thức `CoverageScore` cụ thể;
- weight OCR/ASR;
- Top-K cụ thể;
- exact typed relation set;
- q30 implementation;
- promotion của bất kỳ production default nào.

Những phần đó phải do benchmark AIC quyết định.

---

# 26. Historical benchmark v1.1

## 26.1. Quy mô

Từ file hiện có có thể tạo **111 unique query**:

```text
R1_OLD  : 23
R2_OLD  : 29 unique
R3_OLD  : 35
R1_NEW  : 24 unique
-------------------
TOTAL   : 111
```

Không gọi đây là official ground truth nếu chưa adjudicate đáp án/moment.

## 26.2. Capability labels

Mỗi query có thể có nhiều label:

```text
STATIC_VISUAL
MULTI_SCENE
TEMPORAL_ORDER
START_END
APPROX_GAP
BOUNDARY
OCR_TEXT
ASR_ENTITY
COUNT
ATTRIBUTE
RELATION
NEGATION
WORLD_KNOWLEDGE
TRAKE
SYMBOLIC_SEQUENCE
```

## 26.3. Ground/silver evidence policy

- independent human verification;
- không dùng output module đang test để sinh label của chính module đó;
- query duplicate không được double-weight mặc định;
- unknown/ambiguous giữ `NEEDS_MANUAL_LABEL`, không co denominator im lặng;
- acceptance mode fail closed nếu thiếu ranked query/label yêu cầu.

---

# 27. Metrics

## Retrieval

- `Video@1/5/20/50/100`
- `Moment@1/5/20`
- `MRR` hoặc normalized rank khi hữu ích
- candidate recall per clue

## Multi-clue

- `ClueCoverage@VideoK`
- `SequencePass@K`
- missing-clue false positive rate

## Temporal

- absolute temporal error
- boundary error
- first/last state transition accuracy
- approximate-gap error

## OCR/ASR QA

- OCR hit@k
- answer exact/normalized accuracy
- evidence correctness

## Constraint

- count accuracy
- attribute predicate accuracy
- relation accuracy
- negation precision/recall

## Symbolic

- sequence alignment accuracy
- wildcard handling accuracy
- completion boundary error

## Operational

- latency/query
- peak RAM/VRAM
- candidate count
- human review time
- stale-review/reconfirm rate

---

# 28. Ablation ladder v1.1

| ID | Hệ thống | Câu hỏi cần trả lời |
|---|---|---|
| B0 | current exact production baseline | baseline reproducible chưa? |
| B1 | + raw/structured dual view | structurer có tăng recall mà không làm mất raw wins không? |
| B2 | + per-clue multimodal retrieval | clue decomposition có tăng candidate recall? |
| B3 | + video evidence aggregation | video đúng có lên rank nhờ coverage thực sự không? |
| B4 | + typed temporal constraints | false positive sai order/gap/start-end có giảm? |
| B5 | + automatic within-video | correct-video/wrong-moment có giảm? |
| B6 | + OCR | text/numeric subset tăng mà controls không giảm? |
| B7 | + ASR | spoken/entity subset tăng? |
| B8 | + count/attribute/relation/negation verifier | rank1 constraint satisfaction tăng? |
| B9 | + coarse-to-fine boundary scan | temporal error giảm? |
| B10 | + symbolic solver | hard-tail R3 được cứu với cost hợp lý? |

Mỗi bước phải so cả:

1. retrieval-core view;
2. **exact production-route ordering**.

Không dùng raw RRF-only benchmark để tuyên bố production win.

---

# 29. Promotion gates

## Gate G0 — Baseline lock

- clean commit hoặc exact patch recorded;
- `git_dirty=false` preferred;
- corpus rows/features hashes pin;
- query set/translation hashes pin;
- exact effective env/config pin;
- raw + production ranked output hashes.

## Gate G1 — No silent regression

- capability subset mục tiêu phải thắng metric đã chốt;
- control groups không giảm ngoài threshold đã ký;
- exact production order no-regression riêng.

## Gate G2 — Provenance

Mọi result có module/config/artifact identity đủ để machine snapshot phân biệt run.

## Gate G3 — Fail-closed/degraded semantics

Missing/corrupt artifact không được fallback im lặng.

## Gate G4 — Latency/resource

Module mới phải nằm trong budget thi hoặc chỉ kích hoạt intent-gated/top-N.

## Gate G5 — Submission compatibility

Official mapping, collision, Q&A stale, freeze, pack, validator, `upload_ready` phải giữ xanh.

---

# 30. Blocker hiện tại trước OCR T3.2

Kiến trúc v1.1 **không thay exit gate hiện có**.

Làn B phải giải ít nhất:

1. canonical production corpus bytes/version;
2. clean reproducible baseline;
3. exact production ordering benchmark;
4. independent OCR 7/18 evaluation coverage hoặc formal alternative gate;
5. A2 discrepancy resolution/amendment;
6. producer code/config/input provenance;
7. duplicate final-frame aggregation evidence/handoff.

Sau đó mới mở branch T3.2 riêng.

---

# 31. Lộ trình ưu tiên

## P0 — trước R2

### P0.1. Measurement foundation

- khóa baseline/corpus/provenance Làn B;
- mở rộng historical benchmark;
- capability labels + independent evidence.

### P0.2. Query understanding

- lossless structurer;
- raw + structured dual path;
- source-span provenance.

### P0.3. Multi-clue video retrieval

- per-clue retrieval;
- candidate union;
- video evidence aggregation benchmark.

### P0.4. Temporal constraints

- typed relation schema;
- strict-order DP adapter;
- start/end/approx-gap soft priors.

### P0.5. Automatic within-video

Reuse primitive đã có thành second-stage automatic reranker.

### P0.6. OCR production route

Chỉ sau cross-lane gate.

## P1

- ASR retrieval;
- count/attribute/relation/negation verifier;
- coarse-to-fine boundary localization;
- optional VLM verifier trên bounded evidence.

## P2

- symbolic/event graph solver;
- learned fusion nếu label đủ;
- heavier agentic iterative reasoning.

---

# 32. Non-goals và anti-patterns

Không làm các việc sau chỉ vì “paper SOTA”:

1. Không thay 3-arm baseline bằng một model mới khi chưa benchmark.
2. Không đổi `DEFAULT_ARMS`, corpus default, RRF weight hoặc density từ anecdote.
3. Không tạo OCR “arm4” nếu contract đã chọn additive evidence trong architecture hiện tại.
4. Không AND clue sớm ở frame level.
5. Không hard-code exact 30s/start 5%/end 5% trước benchmark.
6. Không hỏi VLM toàn video/corpus như oracle.
7. Không lấy submission cũ làm GT nếu chưa verify.
8. Không dùng OCR-derived label để chứng minh OCR.
9. Không recompute official frame identity từ FPS/PTS.
10. Không bắt đầu symbolic q30 solver trước khi P0 multi-shot/OCR/temporal foundation ổn.

---

# 33. Các thay đổi chính so với report v1.0

| v1.0 | v1.1 | Lý do |
|---|---|---|
| Query Structurer là đầu vào chính cho per-clue retrieval | **Raw-query path chạy song song** | tránh parser/LLM trở thành single point of failure |
| Coverage Fusion gần như một layer cố định | **Video Evidence Aggregation với nhiều candidate strategy** | score cross-modality không calibrated; max-score dễ false positive |
| Temporal Sequence DP | **Typed Temporal Constraint Layer; DP là engine con** | query có start/end/first/last/approx-gap/near, không chỉ A<B<C |
| Verifier và hard solver nằm gần cùng tầng | **Verifier tách Task-specific Solver** | count/negation khác bản chất symbolic q30 |
| VLM có thể hiểu như verifier tổng quát | **VLM chỉ late verifier trên bounded evidence** | temporal consistency còn yếu; cần auditability |
| Benchmark 88 unique | **Tối đa 111 unique từ 4 file hiện có** | thêm R1_OLD 23 query khả dụng |
| R2→R3 evolution tương đối tuyến tính | **R1_OLD hard islands → R2 multi-shot dominant → R3 compositional hard tail → R1_NEW floor tăng** | phản ánh đúng bốn bộ query |
| OCR gap mô tả chủ yếu ở integration | **Tách code contract-ready và evidence/promotion-blocked** | đúng trạng thái Làn A/Làn B mới nhất |

---

# 34. Kết luận

Bốn bộ query cho thấy bài toán AIC đã thay đổi từ **frame similarity** sang **evidence composition trên timeline**.

- R1_OLD: temporal boundary và OCR/QA hard cases đã tồn tại.
- R2_OLD: multi-shot video fingerprint trở thành pattern chủ đạo.
- R3_OLD: xuất hiện hard tail relation/count/negation/symbolic reasoning.
- R1_NEW: difficulty floor tăng, nhiều pattern R2 cũ xuất hiện ngay vòng đầu.

Do đó kiến trúc mục tiêu nên là:

```text
IMMUTABLE RAW QUERY
  ├ raw retrieval safety path
  └ lossless structured clues
        ↓
PER-CLUE MULTIMODAL RETRIEVAL
        ↓
CANONICAL CANDIDATE UNION
        ↓
VIDEO-LEVEL EVIDENCE AGGREGATION
        ↓
TYPED TEMPORAL CONSTRAINT MATCHING
        ↓
AUTOMATIC FULL WITHIN-VIDEO SEARCH
        ↓
COARSE-TO-FINE RAW-FRAME LOCALIZATION
        ↓
STRUCTURED VERIFIERS
        ↓
OPTIONAL VLM VERIFICATION
        ↓
TASK-SPECIFIC SOLVER
        ↓
OFFICIAL FRAME / ANSWER / PROVENANCE
        ↓
EXISTING SAFE HUMAN REVIEW + SUBMISSION
```

Đây không phải kiến trúc thay thế hệ thống hiện tại từ đầu. Nó **giữ retrieval/safety backbone đã có và thêm các tầng evidence-aware theo nhu cầu query**.

Điểm quyết định cuối cùng vẫn là benchmark:

> **Paper chọn giả thuyết; internal clean ablation chọn production architecture.**

---

# Phụ lục A — Taxonomy ví dụ

| Query | Capability nổi bật | Difficulty class | Architecture cần |
|---|---|---:|---|
| R1_OLD q4 | first contact / last leaving | D4 | boundary verifier + temporal solver |
| R1_OLD q15 | QA địa danh/OCR | D3 | OCR/ASR evidence + QA |
| R1_OLD q25 | overtake + leads to finish | D4 | temporal/future consistency |
| R2 q7 | start/end two-scene | D3 | per-clue + video aggregation |
| R2 q8 | start/end + ~30s gap | D4 | typed temporal gap |
| R2 q10 | 3 exact events | D4 | TRAKE-like DP + boundary |
| R2 q13 | OCR prices + production | D3 | multimodal OCR + visual |
| R2 q14 | infographic/count/percentage | D4 | OCR + count verifier |
| R2 q20 | A→B→C + text | D4 | video aggregation + OCR + order |
| R3 q6 | attribute + negation | D4 | negation verifier |
| R3 q24 | four first appearances | D4 | event timeline matcher |
| R3 q30 | symbolic 11-step program | D5 | symbolic/event graph solver |
| R3 q31 | split-screen relative comparison | D5 | relation/attribute tracking |
| R3 q32 | count + process | D4 | count verifier |
| R3 q35 | QA entity + 88% fatality | D3–D4 | OCR/ASR/entity bridge |
| R1_NEW q1 | exact count + attributes | D4 | count/attribute verifier |
| R1_NEW q2 | multi-shot sequence | D3 | video aggregation + temporal |
| R1_NEW q12 | scene + oil price text | D4 | OCR + visual fusion |
| R1_NEW q15 | legend exclusion + count | D4 | structured count/OCR |
| R1_NEW q16 | TRAKE first/complete | D4 | boundary + DP |
| R1_NEW q24 | ordered pan + immediate next action | D4 | temporal relation + within-video |

---

# Phụ lục B — Nguồn nội bộ

- **[I1]** `R1_OLD.txt` — 23 query hiện diện trong file được cung cấp; q3/q21 không có trong nội dung file hiện tại.
- **[I2]** `R2_OLD.txt` — 30 mục; q3 và q4 trùng nội dung.
- **[I3]** `R3_OLD.txt` — 35 query.
- **[I4]** `R1_NEW.txt` — 25 file text; q8=q14.
- **[I5]** `AIC_R2_R3_Research_Architecture_Report_2026-08-23.docx` — report v1.0 được audit/rewrite.
- **[I6]** `CURRENT_SYSTEM_ARCHITECTURE.md` — backbone snapshot 14/08; không dùng đơn độc cho trạng thái mới.
- **[I7]** `AIC_BTC_Round1_Postmortem_2026-08-21.md` — contest-time retrieval/review evidence.
- **[I8]** `Dot1fix.md` — verification 63+11 claims, tokenizer truncation, asset alignment, manifest root cause.
- **[I9]** `AIC_LaneA_32GB_Implementation_2026-08-22.md` — manual rescue, within-video, token warnings, manifest/preflight, safety.
- **[I10]** `AIC_LaneA_PreT32_Review_Fixes_2026-08-23.md` — pre-T3.2 contract findings.
- **[I11]** `AIC_LaneA_PreT32_Remediation_2026-08-23.md` — Lane A contracts complete; production unchanged; waiting Lane B.
- **[I12]** `AIC_LaneB_24GB_Implementation_2026-08-23.md` — OCR full run, arm/corpus measurements.
- **[I13]** `AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md` — outstanding handoff/evaluation/provenance blockers.
- **[I14]** `PlanSauDot1.md` — post-R1 two-lane plan and evidence-backed task priority.
- **[I15]** `CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md` — review/freeze/pack invariants.

---

# Phụ lục C — Nguồn nghiên cứu bên ngoài đã kiểm chứng

**[E1] Multi-Query Video Retrieval — ECCV 2022**  
Zeyu Wang, Yu Wu, Karthik Narasimhan, Olga Russakovsky.  
https://arxiv.org/abs/2201.03639  
DOI: `10.1007/978-3-031-19781-9_14`

**[E2] Toward Automation in Text-based Video Retrieval with LLM Assistance — CVPRW 2025**  
Khanh-An C. Quan, Qui Ngoc Nguyen, Duc-Tuan Luu.  
https://openaccess.thecvf.com/content/CVPR2025W/IViSE/html/Quan_Toward_Automation_in_Text-based_Video_Retrieval_with_LLM_Assistance_CVPRW_2025_paper.html

**[E3] NII-UIT at VBS2025: Multimodal Video Retrieval with LLM Integration and Dynamic Temporal Search — MMM 2025**  
DOI: `10.1007/978-981-96-2074-6_38`  
Springer proceedings: https://link.springer.com/book/10.1007/978-981-96-2074-6?page=3  
MMM 2025 official awards page records Best Overall VBS System and Best Expert VBS System.

**[E4] Towards Scalable and Context-Aware Multimodal Interactive Video Retrieval — Multimedia Systems 2026**  
Bao Tran, Khiem Le, Thanh Duc Ngo.  
DOI: `10.1007/s00530-026-02459-8`  
https://core.uit.edu.vn/publications/scalable-context-aware-multimodal-interactive-video-retrieval

**[E5] VRAG: Retrieval-Augmented Video Question Answering for Long-Form Videos — CVPRW 2025**  
https://www.openaccess.thecvf.com/content/CVPR2025W/IViSE/papers/Gia_VRAG_Retrieval-Augmented_Video_Question_Answering_for_Long-Form_Videos_CVPRW_2025_paper.pdf

**[E6] Re-thinking Temporal Search for Long-Form Video Understanding (T*) — CVPR 2025**  
https://openaccess.thecvf.com/content/CVPR2025/papers/Ye_Re-thinking_Temporal_Search_for_Long-Form_Video_Understanding_CVPR_2025_paper.pdf

**[E7] DrVideo: Document Retrieval Based Long Video Understanding — CVPR 2025**  
https://openaccess.thecvf.com/content/CVPR2025/html/Ma_DrVideo_Document_Retrieval_Based_Long_Video_Understanding_CVPR_2025_paper.html  
DOI: `10.1109/CVPR52734.2025.01764`

**[E8] STEP: Enhancing Video-LLMs' Compositional Reasoning by Spatio-Temporal Graph-guided Self-Training — CVPR 2025**  
https://openaccess.thecvf.com/content/CVPR2025/papers/Qiu_STEP_Enhancing_Video-LLMs_Compositional_Reasoning_by_Spatio-Temporal_Graph-guided_Self-Training_CVPR_2025_paper.pdf

**[E9] On the Consistency of Video Large Language Models in Temporal Comprehension — CVPR 2025**  
https://openaccess.thecvf.com/content/CVPR2025/papers/Jung_On_the_Consistency_of_Video_Large_Language_Models_in_Temporal_CVPR_2025_paper.pdf

---

## Changelog v1.1

- Bổ sung `R1_OLD.txt` vào historical analysis.
- Sửa historical benchmark từ 88 lên tối đa 111 unique query khả dụng.
- Sửa framing evolution: R1 old hard islands → R2 multi-shot dominant → R3 compositional hard tail → R1 new difficulty floor cao.
- Thêm raw-query retrieval path song song Query Structurer.
- Thay `Coverage Fusion` bằng benchmark-driven `Video-level Evidence Aggregation`.
- Thay generalized `Temporal DP` bằng `Typed Temporal Constraint Layer` với DP là engine con.
- Tách structured verifier khỏi task-specific solver.
- Hạ VLM xuống late verifier trên bounded evidence.
- Cập nhật OCR status theo latest Lane A/Lane B pre-T3.2 evidence.
- Thêm exact production-route benchmark/no-regression vào promotion gate.
- Kiểm chứng lại external references và giới hạn claim mà từng nguồn thực sự hỗ trợ.
