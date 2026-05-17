# V-MARS Data Pipeline

> **Mục đích:** Chuẩn hóa cách nhận dữ liệu BTC, lưu raw data, sinh feature, build index và bảo vệ dữ liệu precompute.

---

## 1. Nguyên tắc dữ liệu

- `data/raw/` là read-only.
- Không commit raw video, frame, audio, embedding, FAISS/Qdrant snapshots.
- Mọi output phải có thể rebuild từ manifest.
- Không overwrite OCR/ASR/embedding/index cũ nếu chưa backup/version.
- Khi BTC công bố format thật, viết adapter thay vì sửa từng pipeline.

---

## 2. Data layout chuẩn

```text
data/
├── raw/
│   └── <release_id>/
├── manifests/
│   ├── btc_release_manifest.json
│   └── sample_manifest.csv
├── frames/
├── thumbnails/
├── audio/
├── metadata/
├── ocr/
├── asr/
├── objects/
├── captions/
├── embeddings/
│   ├── openclip/
│   └── siglip/
├── indexes/
└── eval/
```

`release_id` ví dụ:

- `sample_v001`
- `btc_prequal_2026_v001`
- `btc_final_2026_v001`

---

## 3. BTC dataset import

Script đề xuất: `scripts/import_btc_dataset.py`.

Nhiệm vụ:

1. Nhận đường dẫn release BTC.
2. Không sửa file gốc.
3. Sinh manifest chuẩn nội bộ.
4. Xác định BTC đã cung cấp sẵn gì: video, keyframe, vector, OCR, transcript, metadata.
5. Map định danh BTC sang `video_id`, `frame_id`, timestamp.

Manifest chuẩn:

```json
{
  "release_id": "btc_prequal_2026_v001",
  "source": "btc",
  "created_at": "2026-06-25",
  "items": [
    {
      "video_id": "L01_V001",
      "raw_path": "data/raw/btc_prequal_2026_v001/L01_V001.mp4",
      "duration": 120.5,
      "has_audio": true,
      "provided_assets": {
        "keyframes": false,
        "clip_vectors": false,
        "metadata": true,
        "ocr": false,
        "asr": false
      }
    }
  ]
}
```

---

## 4. Processing strategy

| BTC cung cấp | Hành động |
|---|---|
| Raw video only | Chạy M01-M07 full |
| Video + keyframes | Import keyframes, verify timestamp, bỏ hoặc giảm M01 |
| Video + CLIP vectors | Dùng làm baseline, vẫn có thể build OpenCLIP/SigLIP riêng nếu kịp |
| OCR/ASR có sẵn | Import vào DB, QA sample, chỉ rerun nếu chất lượng kém |
| Metadata/object có sẵn | Import vào metadata DB, map label chuẩn |

Không quyết định rebuild model/index theo cảm tính. Phải dựa trên QA sample và benchmark.

---

## 5. Dataset scope filter

Kinh nghiệm 2025 cho thấy vòng sơ tuyển có thể giới hạn trong một batch video cụ thể. V-MARS phải hỗ trợ scope bằng config, không hard-code batch 2025.

Scope manifest:

```json
{
  "scope_id": "batch_1_l21_l30",
  "release_id": "btc_prequal_2026_v001",
  "description": "Reference scope based on 2025 style batch restriction",
  "video_ids": ["L21", "L22", "L23", "L24", "L25", "L26", "L27", "L28", "L29", "L30"]
}
```

Quy tắc:

- Search API nhận `scope_id` hoặc `video_ids`.
- Nếu không có scope, mặc định là `all`.
- Fusion/rerank chỉ nhận candidates nằm trong scope.
- UI phải hiển thị scope hiện tại để tránh nộp nhầm ngoài batch.
- Khi BTC đổi batch/range, chỉ cập nhật scope manifest.

Ví dụ search request:

```json
{
  "query": "người phụ nữ đứng trước biển UBND",
  "filters": {
    "scope_id": "batch_1_l21_l30",
    "video_ids": ["L21", "L22", "L23", "L24", "L25", "L26", "L27", "L28", "L29", "L30"]
  }
}
```

---

## 6. Output contracts

### M01 output

- `data/frames/<video_id>/*.jpg`
- `data/thumbnails/<video_id>/*.jpg`
- `data/audio/<video_id>.wav`
- `data/metadata/<video_id>_frames.json`

### M02 output

- `data/embeddings/openclip/<video_id>.npy`
- `data/embeddings/openclip/all_embeddings.npy`
- `data/embeddings/openclip/frame_metadata.json`

### M03-M06 output

- `data/ocr/<video_id>_ocr.json`
- `data/asr/<video_id>_transcript.json`
- `data/objects/<video_id>_objects.json`
- `data/captions/<video_id>_captions.json`

### M07 output

- `data/indexes/openclip_vNNN.faiss`
- `data/indexes/siglip_vNNN.faiss`
- `data/indexes/v_mars_vNNN.db`
- Qdrant/PostgreSQL snapshots nếu dùng production mode.

---

## 7. Data QA

Sau mỗi batch:

| Check | Target |
|---|---|
| Video count | Match manifest |
| Frame count | Không bằng 0, không tăng bất thường |
| Timestamp | Monotonic, nằm trong duration |
| Thumbnail | Load được trong UI |
| OCR | 20 frame có chữ, đọc đúng >80% sample |
| ASR | Transcript đọc được, timestamp hợp lý |
| Object | person/car/motorcycle không rỗng bất thường |
| Embedding | Shape đúng, norm xấp xỉ 1 |
| Index | `ntotal == len(frame_metadata)` |
| Scope | Query trong scope không trả video ngoài scope |

Kết quả QA ghi vào `docs/Evaluation/experiment_log.md`.

---

## 8. Backup và versioning

Tên version:

```text
<component>_<dataset_release>_<model>_vNNN
```

Ví dụ:

- `openclip_btc_prequal_2026_vitl14_v001.faiss`
- `vmars_btc_prequal_2026_v001.db`
- `ocr_btc_prequal_2026_paddle_vietocr_v001.json`

Không xóa version cũ trước khi:

- Version mới smoke test pass.
- Benchmark không giảm nghiêm trọng.
- Leader approve switch.

---

## 9. Acceptance criteria

- [ ] Có manifest cho mọi data release.
- [ ] Có scope manifest nếu BTC giới hạn batch/video.
- [ ] Raw data không bị pipeline sửa.
- [ ] Có QA report sau import BTC.
- [ ] Có version cho DB/index.
- [ ] Rebuild được index từ manifest và feature files.
- [ ] Search scoped không trả kết quả ngoài scope.
