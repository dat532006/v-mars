# 🖥️ M12 — INTERACTIVE SEARCH UI (MANUAL MODE)

> **Layer:** Interface | **Priority:** P0-P1 | **Tuần:** 2-4 (iterative) | **Owner:** UI Engineer

---

## 📌 MỤC ĐÍCH

Giao diện thi đấu manual — nơi user nhập query, xem kết quả, duyệt frame, và submit đáp án. **Tốc độ thao tác trên UI quyết định thắng thua** khi thi live.

Agent/auto-search là module riêng **M13** trong `docs/Modules/2.OnlineLayer/M13_AgentMode.md`. M12 chỉ hiển thị kết quả agent hoặc cho phép user bật/tắt agent, không chứa planner/evaluator logic.

---

## 🔧 TECH STACK

| Component | Công nghệ | Lý do |
|-----------|-----------|-------|
| Framework | React 18 + Vite | Nhanh, HMR, ecosystem lớn |
| Styling | Tailwind CSS | Prototype nhanh, responsive |
| State | Zustand | Đơn giản hơn Redux |
| Video player | ReactPlayer | Đa nguồn, customizable |
| Grid virtualization | react-window | Performance với 100+ items |
| Keyboard | Mousetrap.js | Keyboard shortcuts nhẹ |
| HTTP | Axios / fetch | API calls |

---

## 🖼️ UI LAYOUT

```
┌─────────────────────────────────────────────────────────┐
│  🔍 Search Box [____________________________] [Search]  │
│  Filters: [☑ OCR] [☑ ASR] [☑ Object] [☑ Rerank]       │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐     │
│  │ f01 │ │ f02 │ │ f03 │ │ f04 │ │ f05 │ │ f06 │     │
│  │     │ │     │ │ [★] │ │     │ │     │ │     │     │
│  └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘     │
│  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐     │
│  │ f07 │ │ f08 │ │ f09 │ │ f10 │ │ f11 │ │ f12 │     │
│  └─────┘ └─────┘ └─────┘ └─────┘ └─────┘ └─────┘     │
│                                                         │
├─────────────────────────────────────────────────────────┤
│  Video Preview: [▶ ▌▌ ◄10s ►10s]  Score: 0.92         │
│  Timeline: [■■■■■█■■■■■■■■■■]  Neighbors: [←] [→]      │
│  OCR: "ủy ban nhân dân"  Objects: 2 person, 1 car      │
├─────────────────────────────────────────────────────────┤
│  [Submit Selected] [Search Similar] [Agent Mode]         │
└─────────────────────────────────────────────────────────┘
```

---

## ⌨️ KEYBOARD SHORTCUTS (CRITICAL)

| Phím | Hành động |
|------|----------|
| `Ctrl+Enter` hoặc `/` | Focus search box |
| `Enter` | Submit search |
| `←` `→` `↑` `↓` | Navigate grid |
| `Space` | Select/deselect frame |
| `Enter` (khi chọn frame) | Submit answer |
| `S` | Search similar frame |
| `P` | Toggle video preview |
| `[` `]` | Previous/next temporal neighbor |
| `Esc` | Clear selection |
| `1-9` | Quick-select result #1-9 |
| `Ctrl+Z` | Undo last submit |

> ⚠️ **Keyboard shortcuts là MUST-HAVE, không phải nice-to-have.** Chuột quá chậm khi thi live.

---

## 📦 FEATURES CHI TIẾT

### 1. Search Box
- Text input, auto-focus on load
- Search history dropdown (recent 10 queries)
- Query suggestion/autocomplete (optional)

### 2. Result Grid
- Virtualized grid (react-window) — smooth scroll 100+ items
- Thumbnail 150×150, hover → show larger preview
- Score badge trên mỗi thumbnail
- Highlight selected frame (border color)
- Lazy loading images

### 3. Video Preview Panel
- Click frame → play video ±10s quanh timestamp
- Play/pause, skip ±5s/10s
- Show OCR text overlay
- Show object bounding boxes (toggle on/off)
- Show ASR transcript synchronized

### 4. Temporal Navigation
- Show 5 neighboring frames (before/after)
- Click neighbor → navigate to that frame
- Shot boundary indicators
- **(Tier 0 – T0.2)** Browse mượt để người vận hành **tự xử câu động** (chuỗi sự kiện/tình huống giao thông) bằng tay: scrub timeline nhanh, phím `[` `]` nhảy neighbor, xem liên tiếp các frame trong shot. Đây là cách lấy ~80% giá trị câu động ở Phase 1 mà KHÔNG cần automation event (Tier 1: M14–M16, bắt đầu W5). Xem `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal".

### 5. Filter Panel
- Toggle: OCR search on/off
- Toggle: ASR search on/off
- Toggle: Object filter on/off
- Toggle: VLM rerank on/off
- Object count filter: min/max people, vehicles
- Color filter: checkboxes
- Video filter: dropdown chọn video cụ thể
- Dataset scope selector: `all` hoặc scope batch/range từ `data_scopes`
- Cảnh báo nếu result/selection nằm ngoài scope hiện tại

### 6. Submit Workflow
- Select frame → click "Submit" hoặc `Enter`
- Confirmation dialog (optional, tắt được)
- Submit format theo yêu cầu BTC (video_id, frame_number, timestamp)
- Submission history log
- Undo last submit

### 6.1. Query Batch Panel
- Import query batch từ CSV/XLSX/JSON hoặc file nền tảng thi.
- Click query để đưa nội dung vào search box và tự gắn `scope_id`/`video_ids`.
- Lưu selected answer theo query: KIS frame/time, Q&A answer text, hoặc temporal segment.
- Validate completeness trước khi export.
- Hiển thị public/private score log sau khi có kết quả nền tảng thi.

### 7. Search Similar
- Click frame → "Search Similar" → image-to-image search
- Dùng embedding của frame đó query lại vector index

### 8. Agent Mode Hook (P2)
- Toggle "Agent Mode" on
- Gọi M13 để LLM tự phân tích query → chạy pipeline → đề xuất top 5
- Show reasoning: "Tôi tìm theo OCR vì query có keyword cụ thể..."
- User confirm hoặc override

---

## 🔌 API INTEGRATION

### Endpoints cần

| Endpoint | Method | Body | Response |
|----------|--------|------|----------|
| `/api/search` | POST | `{query, filters, top_k}` | `{results: [{frame_id, score, thumbnail_url, ...}]}` |
| `/api/search/similar` | POST | `{frame_id, top_k}` | Same as above |
| `/api/frame/{frame_id}` | GET | — | `{frame_id, video_id, timestamp, ocr, objects, ...}` |
| `/api/video/{video_id}/preview` | GET | `?t=10.5&range=10` | Video stream/URL |
| `/api/submit` | POST | `{batch_id?, query_id, query_type?, query_text, dataset_scope?, frame_id, video_id, timestamp, answer_text?, method, confidence, adapter?, config_version?, index_version?}` | `{success, submission_id}` |
| `/api/query-batch/import` | POST | `{source_type, source_path, batch_id, default_scope_id}` | `{batch_id, total_queries, queries}` |
| `/api/query-batch/{batch_id}` | GET | — | `{status_counts, queries}` |
| `/api/query/{query_id}/selection` | PATCH | `{selected_answer, confidence}` | `{query_id, status}` |
| `/api/submission/export` | POST | `{batch_id, adapter, output_path}` | `{submission_id, file, status}` |
| `/api/submission/validate` | POST | `{adapter, file, batch_id}` | `{valid, errors, warnings}` |

---

## ⏱️ PERFORMANCE

| Metric | Target |
|--------|--------|
| Search → results displayed | < 500ms |
| Grid scroll (100 items) | 60fps smooth |
| Frame click → video preview | < 1s |
| Image lazy load | Progressive |
| Time-to-interactive | < 2s |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

### Tuần 2 (MVP):
- [ ] Search box + result grid hoạt động
- [ ] Click frame → xem ảnh lớn
- [ ] API integration cơ bản

### Tuần 3:
- [ ] Video preview player
- [ ] Filter panel
- [ ] Keyboard shortcuts cơ bản (Enter, arrows)

### Tuần 4:
- [ ] Full keyboard shortcuts
- [ ] Submit workflow
- [ ] Search similar
- [ ] Temporal navigation
- [ ] Query batch panel dùng được ở mức mock/import local
- [ ] Submission validate/export flow chạy được với adapter generic
- [ ] Performance: 100 items smooth scroll

### Tuần 6+:
- [ ] Agent mode
- [ ] Search history
- [ ] Submission undo
