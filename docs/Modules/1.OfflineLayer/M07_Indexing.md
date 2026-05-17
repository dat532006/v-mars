# 📦 M07 — INDEXING

> **Layer:** Offline | **Priority:** P0 | **Tuần:** 1-2 (iterative) | **Owner:** Leader + Retrieval Engineer

---

## 📌 MỤC ĐÍCH

Tổ hợp toàn bộ features đã extract (embeddings, OCR, ASR, objects, captions) vào các hệ thống index có thể search nhanh. Đây là **cầu nối** giữa Offline Layer và Online Layer.

---

## 🔧 INDEX TYPES

### 1. Vector Index (Semantic Search)

| Giai đoạn | Engine | Ưu điểm |
|-----------|--------|---------|
| **MVP** | FAISS `IndexFlatIP` | Đơn giản, không cần server, chính xác 100% |
| **Production** | Qdrant HNSW | Metadata filter, REST API, scale tốt, Docker |

**FAISS MVP config:**
```python
import faiss
import numpy as np

embeddings = np.load("data/embeddings/combined/all_openclip.npy")
index = faiss.IndexFlatIP(embeddings.shape[1])  # Inner Product (cosine after L2 norm)
index.add(embeddings)
faiss.write_index(index, "data/indexes/openclip_sample_v001_v001.faiss")
```

**Qdrant Production config:**
```python
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance

client = QdrantClient("localhost", port=6333)
client.create_collection(
    collection_name="v_mars_openclip",
    vectors_config=VectorParams(size=768, distance=Distance.COSINE),
)
# Upload với payload metadata
client.upload_points(
    collection_name="v_mars_openclip",
    points=[
        {"id": i, "vector": emb.tolist(), "payload": {
            "frame_id": frame_ids[i],
            "video_id": video_ids[i],
            "timestamp": timestamps[i],
            "release_id": release_ids[i],
            "scope_ids": scope_ids_by_frame[i],
            "has_ocr": has_ocr[i],
            "num_objects": num_objects[i],
        }}
        for i, emb in enumerate(embeddings)
    ]
)
```

### 2. Text Index (Keyword Search)

| Giai đoạn | Engine | Dùng cho |
|-----------|--------|---------|
| **MVP** | SQLite FTS5 | OCR text, ASR transcript, captions |
| **Production** | PostgreSQL Full-Text Search | + unaccent, + ranking |

**SQLite FTS5 MVP:**
```sql
CREATE VIRTUAL TABLE ocr_fts USING fts5(
    frame_id, text, normalized_text,
    tokenize='unicode61 remove_diacritics 2'
);
INSERT INTO ocr_fts SELECT frame_id, full_text, full_text_normalized FROM ocr_results;
```

### 3. Metadata DB (Filter)

PostgreSQL (hoặc SQLite MVP) cho structured queries:
- Object counts: `WHERE num_people >= 3`
- Time range: `WHERE timestamp BETWEEN 10 AND 30`
- Video filter: `WHERE video_id = 'video_001'`
- Scope filter: `WHERE video_id IN (...)` lấy từ `data_scopes.scope_id`

---

## 📁 INPUT / OUTPUT

### Input (từ M01-M06)
```
data/manifests/<release_id>_manifest.json
data/scopes/*.json
data/embeddings/combined/all_openclip.npy
data/embeddings/combined/all_siglip.npy
data/ocr/*.json
data/asr/*.json
data/objects/*.json
data/captions/*.json
data/metadata/*.json
```

### Output
```
data/indexes/
├── openclip_<release_id>_vNNN.faiss   # FAISS vector index
├── siglip_<release_id>_vNNN.faiss     # (optional)
├── frame_metadata.json                # index position → frame/video/timestamp/release
├── v_mars_<release_id>_vNNN.db        # SQLite: FTS + metadata (MVP)
└── qdrant/                    # Qdrant snapshot (production)
```

---

## 🔄 REBUILD STRATEGY

| Khi nào rebuild | Cách làm |
|----------------|---------|
| Thêm video mới | Append embeddings + rebuild index |
| Đổi model embedding | Full rebuild (backup index cũ trước!) |
| Thêm OCR/ASR data | Chỉ update text index |
| Fix bugs metadata | Update DB, không cần rebuild vector |
| Đổi scope/batch thi | Không rebuild vector; chỉ cập nhật scope manifest / `data_scopes` |

> ⚠️ **Luôn backup index cũ** trước khi rebuild: tạo file version mới, ví dụ `openclip_sample_v001_v002.faiss`, rồi switch config sau smoke test.

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Script `pipelines/build_index.py` tạo FAISS index
- [ ] Script `pipelines/build_text_index.py` tạo SQLite FTS
- [ ] Vector search: text → top-K frames < 100ms
- [ ] FTS search: keyword → frames < 50ms
- [ ] Metadata filter hoạt động
- [ ] Scope filter (`scope_id`/`video_ids`) không trả kết quả ngoài batch
- [ ] Index/DB có `release_id` và version trong tên file
- [ ] Index rebuild có backup mechanism
