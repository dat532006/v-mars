# Review Plan/Docs AI Challenge 2026

## A. Executive Summary

Plan hiện tại **đúng hướng AI Challenge TP.HCM 2026**: hệ thống V-MARS đi theo bài toán multimedia retrieval, có pipeline offline/online/UI, bao phủ video/ảnh/audio/text, hybrid search, LLM/VLM, UI thi đấu và agent mode.

- **Điểm tổng Plan:** **91/100**
- **Điểm tổng Docs:** **75/100**
- **Mức sẵn sàng đi thi:** **High**, nhưng **chưa Competition-ready**
- **Verdict:** **Giữ plan hiện tại, sửa vừa**, không cần viết lại.
- Thiếu nghiêm trọng nhất không phải ý tưởng thuật toán, mà là **evaluation protocol, deployment/setup guide, phase 2-3 task brief, competition/submission strategy**, và quy trình thích ứng sau mốc **25/6/2026**.

## B. Evidence Từ Nguồn Chính Thức

### Thông Tin Chính Thức AI Challenge 2026

Nguồn chính thức: [AI Challenge TP.HCM](https://aichallenge.hochiminhcity.gov.vn/)

- Chủ đề 2026 là phát triển **trợ lý ảo thông minh hỗ trợ phân tích và truy xuất thông tin chuyên sâu trong dữ liệu lớn multimedia**, gồm **hình ảnh, âm thanh, văn bản**.
- BTC nói thể thức tương tự **Lifelog Search Challenge** và **Video Browser Showdown**.
- Có 2 hình thức: **truyền thống** do người dùng thao tác với công cụ, và **tự động** giữa các trợ lý ảo.
- BTC khuyến khích xử lý dữ liệu lớn, dữ liệu đặc thù Việt Nam: **ngôn ngữ, âm thanh, hình ảnh**, dùng **Large Vision Language Model**, AI tạo sinh và tương tác thông minh giữa module.
- Mốc chính thức: đăng ký đến **15/6/2026**, công bố yêu cầu sơ tuyển **25/6/2026**, sơ tuyển **tháng 8/2026**, chung kết **12/9-26/9/2026**.
- Đăng ký có 2 nhóm hình thức theo trang [Đăng ký](https://aichallenge.hochiminhcity.gov.vn/dang-ky).

### Suy Luận Từ Các Mùa Trước

Nguồn: [Hướng dẫn AI Challenge 2022](https://aichallenge.hochiminhcity.gov.vn/huong-dan)

- 2022 là **Event Retrieval from Visual Data**, theo hướng VBS/LSC.
- Có **Textual KIS** và **Video KIS**; chung kết có thể cung cấp mô tả dần dần.
- Dữ liệu 2022 từng có MP4, keyframe JPG, metadata keyframe, vector CLIP ViT-B/16, object/concept Faster R-CNN.
- Điểm phụ thuộc tốc độ và số lần nộp sai. Đây là cơ sở để plan ưu tiên UI nhanh, keyboard shortcut, logging, submit workflow.

Nguồn 2025: [Báo Tin Tức](https://baotintuc.vn/giao-duc/gan-4000-thi-sinh-tranh-tai-tai-vong-chung-ket-ai-challenge-tp-ho-chi-minh-2025-20251108175840121.htm), [Nhân Dân](https://nhandan.vn/trao-giai-hoi-thi-thu-thach-tri-tue-nhan-tao-thanh-pho-ho-chi-minh-post926302.html), [ĐHQG-HCM](https://research.vnuhcm.edu.vn/index.php/vi/2025/12/01/cac-doi-thi-thuoc-dai-hoc-quoc-gia-tphcm-doat-giai-cao-tai-ai-challenge-2025/)

- 2025 có chủ đề rất gần: “Trợ lý ảo hỗ trợ truy vấn thông tin từ kho dữ liệu lớn multimedia”.
- Có gần 4.000 thí sinh, 797 đội, 194 đơn vị; 80 đội vào chung kết.
- Báo Tin Tức nêu 2025 có 30 truy vấn, gồm Textual KIS, Video KIS, Q&A, TRAKE, 5 phút/truy vấn. Đây là **tham chiếu chiến thuật**, không phải thể lệ chính thức 2026.

Nguồn LSC/VBS: [VBS](https://videobrowsershowdown.org/), [VBS DRES](https://videobrowsershowdown.org/about-vbs/vbs-server/), [VBS data/tools](https://videobrowsershowdown.org/about-vbs/existing-data-and-tools/), [VBS 2026 CFP](https://videobrowsershowdown.org/call-for-papers/), [LSC 2023 ACM SIGMM](https://www.sigmm.org/opentoc/LSC2023-TOC)

- VBS dùng hệ thống DRES để trình chiếu task, nhận submission và đánh giá.
- VBS có KIS, AVS, VQA; dữ liệu lớn, có shot/keyframe/ASR/content analysis.
- LSC nhấn mạnh interactive retrieval, UI, multi-source search, CLIP/OpenCLIP, object/concept/OCR, visual similarity.

### Chưa Đủ Dữ Liệu Để Kết Luận

BTC 2026 chưa công bố chi tiết: format dữ liệu, metric, submit format, số câu hỏi, giới hạn submit, cấu hình máy thi, có được dùng API ngoài hay không, quy tắc auto mode.

## C. Plan Review

### Tóm Tắt Plan

Plan đề xuất hệ thống **V-MARS: Vietnamese Multimedia AI Retrieval System**.

Kiến trúc chính:

- **Offline:** ingest multimedia, keyframe extraction, OpenCLIP/SigLIP embedding, OCR, ASR, object detection, captioning, indexing.
- **Online:** LLM query understanding, hybrid retrieval, RRF/weighted fusion, VLM reranking, temporal expansion.
- **Interface:** UI thi đấu, result grid, preview video, filter, keyboard shortcut, submit, search similar, agent mode.

Team được chia 4-5 vai trò: Leader/System Architect, Retrieval Engineer, Multimedia Engineer, UI Engineer, LLM/Agent Engineer. Roadmap 18 tuần từ MVP1 đến chung kết.

### Chấm Điểm Bám Chủ Đề

Rubric người dùng đưa ra có tổng thô **110 điểm**, tôi quy đổi về **100**.

| Tiêu chí | Điểm thô |
|---|---:|
| Bám đúng multimedia retrieval 2026 | 15/15 |
| Bao phủ hình ảnh/video | 10/10 |
| Bao phủ âm thanh/ASR | 9/10 |
| Bao phủ văn bản/OCR/text search | 10/10 |
| LLM/VLM/GenAI đúng định hướng | 10/10 |
| Hybrid retrieval/rerank | 10/10 |
| UI thi đấu human-in-the-loop | 9/10 |
| Agent/auto mode | 8/10 |
| Timeline sát mốc cuộc thi | 9/10 |
| Rủi ro/fallback/khả thi 4-5 người | 11/15 |
| **Tổng thô** | **101/110** |
| **Quy đổi** | **91/100** |

Kết luận: plan **đáp ứng tốt chủ đề 2026**, đủ định hướng thi đấu. Chưa tối ưu hoàn toàn vì còn thiếu protocol benchmark, setup/deployment cụ thể, và plan agent/VLM hơi tham vọng với team sinh viên nếu GPU/API bị hạn chế.

### Đánh Giá Module Kỹ Thuật

| Module | Có/Không | Điểm /10 | Nhận xét | Ưu tiên sửa |
|---|---:|---:|---|---|
| Data ingestion | Có | 7 | Có raw/video/audio/text ý tưởng, nhưng còn thiên video | High |
| Keyframe extraction | Có | 9 | ffmpeg + PySceneDetect rõ, có metadata | Low |
| Visual retrieval | Có | 9 | OpenCLIP + SigLIP hợp lý | Medium |
| Vector DB | Có | 8 | FAISS/Qdrant tốt, cần runbook migration | Medium |
| OCR | Có | 9 | PaddleOCR + VietOCR đúng context VN | Medium |
| ASR | Có | 8 | faster-whisper tốt, cần audio quality/fallback rõ hơn | Medium |
| Object detection | Có | 8 | YOLOv8 thực dụng, Grounding DINO on-demand | Medium |
| Captioning | Có | 7 | P2 hợp lý nhưng thiếu acceptance mạnh | Low |
| Query decomposition | Có | 8 | JSON/query type tốt, cần test set chuẩn | High |
| Hybrid search | Có | 9 | 5-channel parallel đúng hướng | Medium |
| Score fusion/RRF | Có | 9 | RRF + dynamic weights tốt | Medium |
| VLM reranking | Có | 8 | Đúng hướng, nhưng latency 10-30s cần kiểm soát | High |
| Temporal expansion | Có | 7 | Có ±10s/shot, chưa đủ TRAKE/event alignment | High |
| Search similar | Có | 8 | Có image-to-image search | Medium |
| UI thi đấu | Có | 9 | Grid, preview, shortcut, submit rất đúng | High |
| Agent mode | Có | 7 | Kiến trúc rõ nhưng P2, time budget hơi lạc quan | High |
| Evaluation benchmark | Một phần | 6 | Có log/metric, thiếu protocol + ground truth | Critical |
| Deployment/fallback | Một phần | 7 | Docker/fallback có trong plan, thiếu guide riêng | Critical |

### Gap Analysis

| Khoảng trống | Mức độ | Ảnh hưởng khi đi thi | Đề xuất sửa | Deadline |
|---|---|---|---|---|
| Chưa có evaluation protocol + ground truth benchmark | Critical | Không tune được model/fusion/UI theo số liệu | Tạo `evaluation_protocol.md`, 50 query có ground truth, p@5/p@10/MRR/time | 7 ngày |
| Thiếu setup/deployment guide chạy 1 lệnh | Critical | Thành viên mới hoặc máy thi không reproduce được | Tạo `setup.md`, `deployment_guide.md`, Docker/CPU/GPU/API-offline mode | 7 ngày |
| Phase 2-3 chưa có task brief chi tiết | High | Sau 25/6 dễ mất nhịp triển khai | Tạo task brief W5-W8 và W9-W18 theo role | Trước 25/6 |
| Submit/competition strategy chưa thành tài liệu riêng | High | Nộp sai format, thi live phối hợp kém | Tạo `competition_strategy.md`, `submission_strategy.md` placeholder + adapter | Trước 25/6 |
| Agent mode tham vọng nhưng chưa có MVP nhỏ | High | Không kịp chuẩn bị hình thức tự động | Chốt agent MVP: parse → all-tools → RRF → top5, không retry phức tạp | 2-3 tuần |
| VLM rerank có nguy cơ quá chậm | High | Mất thời gian live, giảm điểm | Rerank top10/top30 toggle, async queue, skip fallback | 2-3 tuần |
| Data policy/sample dataset chưa rõ | Medium | Khó benchmark, rủi ro bản quyền video mẫu | Tạo `data_pipeline.md`, manifest nguồn data, license note | 7 ngày |
| Mâu thuẫn nhỏ 12 vs 13 modules | Low | Gây nhầm onboarding | Chuẩn hóa docs thành 13 modules, M13 tách khỏi M12 | 7 ngày |

### Kết Luận Plan

Nên **giữ plan hiện tại và sửa vừa**. 5 thay đổi quan trọng nhất:

1. Thêm evaluation benchmark chính thức nội bộ.
2. Viết setup/deployment/runbook để chạy được trên máy mới.
3. Chi tiết hóa W5-W18, đặc biệt sau mốc 25/6.
4. Biến agent mode thành MVP nhỏ, đo được, có fallback.
5. Tách tài liệu submit/competition strategy và UI live workflow.

Việc cần làm ngay 7 ngày: đăng ký/ownership, MVP1, 50 query benchmark, setup guide, data manifest, API contract, architecture overview.

## D. Docs Review

### Cấu Trúc Docs Tìm Thấy

- **Planning docs:** `docs/Plan/*.md`, `docs/Guideline.md`, `docs/VibeCode.md`
- **Architecture docs:** `docs/Modules/ModuleOverview.md`, `docs/Modules/DatabaseSchema.md`, `docs/Modules/TechStack.md`
- **Algorithm docs:** `M01_KeyframeExtraction` đến `M13_AgentMode`
- **Data docs:** M01, M03-M07, `DatabaseSchema.md`
- **API docs:** M12/M13 endpoint sections, `CodingStandard.md` response format
- **Frontend/UI docs:** `M12_SearchUI.md`, UI task brief, W4 roadmap
- **Evaluation docs:** `docs/experiment_log.md`, W2-W4 benchmark notes
- **Deployment docs:** Docker notes scattered in W1/Role/TechStack, **chưa có guide riêng**
- **Competition strategy docs:** `Role.md`, `RiskMatrix.md`, W4 mock competition, **chưa có strategy doc riêng**
- **Meeting/experiment logs:** `experiment_log.md`; chưa thấy meeting notes thực tế

### Traceability Matrix

| Yêu cầu/module trong plan | File docs liên quan | Bao phủ | Nhận xét | Cần bổ sung |
|---|---|---:|---|---|
| Keyframe extraction | M01, W1, Multimedia brief | 100% | Đủ input/output/test | Ít |
| Visual embedding | M02, TechStack, Retrieval brief | 75% | Đủ MVP, cần benchmark model | Model comparison |
| OCR | M03, W2 | 75% | Đúng hướng VN | OCR QA protocol |
| ASR | M04, W3 | 75% | Có model/fallback | Audio quality tests |
| Object detection | M05, W3 | 75% | Có YOLO/color | Spatial/object eval |
| Captioning | M06 | 50% | P2, còn mỏng | Khi nào caption, cost budget |
| Indexing/vector DB | M07, DatabaseSchema | 75% | Tốt, cần migration runbook | Qdrant/Postgres guide |
| Query understanding | M08, LLM brief | 75% | Có JSON/prompt | Query parser test suite |
| Hybrid retrieval | M09, W3 | 75% | Đúng 5 kênh | API contract cụ thể |
| Fusion/RRF | M10, W3/W4 | 75% | Tốt | Weight tuning protocol |
| VLM rerank | M11, W4 | 50% | Có rủi ro latency | TopK/toggle benchmark |
| Temporal/search similar | M12, W4 | 50% | Có UI/API ý tưởng | TRAKE/event alignment |
| UI thi đấu | M12, UI brief, W4 | 75% | Rất đúng live search | Usability test checklist |
| Agent mode | M13 | 75% | Kiến trúc rõ | MVP nhỏ + offline fallback |
| Evaluation | experiment_log, W2-W4 | 50% | Có format log | `evaluation_protocol.md` |
| Deployment | W1, Role, TechStack | 50% | Rải rác | `setup.md`, `deployment_guide.md` |
| Competition strategy | Role, W4, RiskMatrix | 50% | Có phân vai | `competition_strategy.md` |

### Chấm Điểm Docs

| Tiêu chí | Điểm /10 | Nhận xét |
|---|---:|---|
| Bám plan | 9 | Gần như mọi module plan đều có doc |
| Đủ chi tiết để triển khai | 7.5 | W1-W4 tốt, phase sau còn thiếu |
| Dễ hiểu cho thành viên mới | 8 | Guideline/VibeCode hữu ích |
| Có phân công/timeline | 8.5 | Role + roadmap rõ |
| Có tiêu chí hoàn thành | 8 | Có checklist nhiều file |
| Có test/evaluation | 6 | Có log, thiếu benchmark protocol |
| Có deployment/setup | 5.5 | Docker rải rác, thiếu guide |
| Có rủi ro/fallback | 8 | RiskMatrix tốt |
| Có chiến thuật thi | 6.5 | Có phân vai live, thiếu strategy riêng |
| Nhất quán giữa các file | 8 | Tốt, chỉ có 12/13 module và M12/M13 hơi lẫn |
| **Tổng docs** | **75/100** | Đủ onboarding cơ bản, chưa đủ Competition-ready |

### Docs Còn Thiếu/Cần Sửa

| File đề xuất | Mục đích | Nội dung cần có | Ưu tiên |
|---|---|---|---|
| `docs/architecture_overview.md` | Kiến trúc chuẩn | Diagram, data flow, API boundary | Critical |
| `docs/setup.md` | Onboarding | Python/Node/Docker/GPU/CPU/API env | Critical |
| `docs/deployment_guide.md` | Chạy ổn định | Docker, Qdrant/Postgres, offline mode | Critical |
| `docs/evaluation_protocol.md` | Benchmark | Query set, ground truth, metrics, report | Critical |
| `docs/data_pipeline.md` | Data | raw/processed/index lifecycle, license, backup | High |
| `docs/api_contract.md` | Tích hợp UI/backend | Request/response, error, filters | High |
| `docs/competition_strategy.md` | Thi live | Vai trò, keyboard flow, submit decision | High |
| `docs/submission_strategy.md` | Nộp bài | Multi-format adapter, placeholder 25/6 | High |
| `docs/ranking_fusion.md` | Tuning | RRF/weights/versioning/ablation | Medium |
| `docs/phase2_phase3_taskbriefs.md` | Triển khai sau W4 | W5-W18 theo role | High |

## E. Action Plan Chỉnh Sửa

### Must Fix Trong 7 Ngày

| Việc | Lý do | Người phù hợp | Output |
|---|---|---|---|
| Viết `evaluation_protocol.md` | Không có benchmark thì không biết tiến bộ | Leader + Retrieval | 50 queries, ground truth, p@5/p@10/MRR/time |
| Viết `setup.md` + `deployment_guide.md` | Chạy được trên máy mới/máy thi | Leader | Docker/local/GPU/CPU/API-offline guide |
| Tạo `architecture_overview.md` | Tránh mỗi người hiểu pipeline khác nhau | Leader | Diagram + module boundaries |
| Tạo `data_pipeline.md` | Quản lý raw/processed/index an toàn | Multimedia | Data manifest + backup/rebuild rules |
| Tạo `api_contract.md` | UI/backend/agent không lệch nhau | Leader + UI | `/search`, `/frame`, `/submit`, filters |
| Chuẩn hóa 12/13 module | Giảm nhầm docs | Leader | M12 manual UI, M13 agent riêng |
| Chốt đăng ký và owner theo dõi BTC | Mốc 15/6 bắt buộc | Leader | Checklist đăng ký + watch log |

### Should Fix Trong 2-3 Tuần

| Việc | Lý do | Người phù hợp | Output |
|---|---|---|---|
| Chi tiết hóa W5-W8 task briefs | Sau 25/6 cần thích ứng nhanh | Leader | Brief theo role |
| Agent MVP tối giản | Chuẩn bị auto mode nhưng không quá tải | LLM Engineer | `/api/agent/search` basic |
| VLM rerank benchmark top10/top30 | Tránh chậm khi thi live | LLM + Retrieval | Latency/precision report |
| UI usability drill | Điểm phụ thuộc tốc độ thao tác | UI + Team | Mock 50 queries + time logs |
| Submission strategy placeholder | Sẵn adapter khi BTC công bố | Leader + UI | CSV/JSON/API export layer |
| Data quality audit protocol | OCR/ASR/object dễ sai | Multimedia | QA checklist + sample reports |

### Nice To Have Trước Chung Kết

| Việc | Lý do | Người phù hợp | Output |
|---|---|---|---|
| DRES-style local simulator | Luyện submit kiểu VBS | Leader | Local judge/mock scoreboard |
| TRAKE/event alignment support | 2025 có TRAKE, có thể quay lại | Retrieval | Moment alignment module |
| Relevance feedback | Tăng tốc live search | UI + Retrieval | Mark relevant/re-rank |
| Grounding DINO/SAM2 on-demand | Query object hiếm | Multimedia | Optional detector tool |
| Captioning selective | Bổ sung text signal | LLM | Caption index cho shot reps |
| Query rewriting assistant | Tăng recall tiếng Việt | LLM | Query variants panel |

## F. Verdict Cuối Cùng

- **Plan có đáp ứng chủ đề 2026 không?** Có, đáp ứng rất tốt.
- **Có tối ưu để đi thi chưa?** Chưa hoàn toàn; thuật toán đúng, nhưng vận hành thi đấu/evaluation/deployment cần siết lại.
- **Docs đã bám plan chưa?** Có, bám khá sát, nhưng chưa đủ phase 2-3 và chưa có vài tài liệu vận hành cốt lõi.
- **3 việc cần sửa ngay:** `evaluation_protocol.md`, `setup/deployment_guide.md`, và `competition/submission_strategy.md`.

Kết luận ngắn: **giữ V-MARS, sửa vừa, bắt đầu triển khai MVP ngay; song song khóa benchmark và runbook trong 7 ngày đầu.**
