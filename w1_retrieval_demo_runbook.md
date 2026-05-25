# W1 Retrieval Demo Runbook - V-MARS

> Mục tiêu: chạy demo hệ thống từ kho video mẫu đến UI search dùng backend real mode OpenCLIP + FAISS.
> Môi trường tham chiếu: Windows PowerShell, repo `C:\Users\Admin\Code\AI Challenge`.
> Lưu ý: các lệnh chi tiết trong file này dùng để kiểm tra từng bước, debug và tìm lỗi. Khi thi/demo chính thức không nên gõ tay toàn bộ pipeline dài này; nên dùng script gom pipeline và artifact đã precompute.

---

## 0. Điều kiện đầu vào

Cần có:

- Python venv tại `.venv`.
- Node/npm cho frontend.
- `ffmpeg.exe` trong repo root hoặc `ffmpeg` trong `PATH`.
- File manifest: `data/manifests/sample_manifest.csv`.
- Internet nếu cần tải video mẫu hoặc tải OpenCLIP weights lần đầu.

Không commit các artifact nặng:

- `data/raw/`
- `data/frames/`
- `data/thumbnails/`
- `data/audio/`
- `data/metadata/`
- `data/embeddings/`
- `data/indexes/`
- `data/model_cache/`

---

## 1. Cài dependency

Chạy ở repo root:

```powershell
cd "C:\Users\Admin\Code\AI Challenge"

.\.venv\Scripts\python.exe -m pip install -r requirements.txt yt-dlp
cd frontend
npm install
cd ..
```

Kiểm tra nhanh:

```powershell
.\ffmpeg.exe -version
.\.venv\Scripts\yt-dlp.exe --version
.\.venv\Scripts\python.exe -c "import faiss, open_clip, torch, cv2; print('deps ok')"
```

Nếu `ffmpeg.exe` chưa có, tải bản Windows static/essentials và đặt `ffmpeg.exe` ở repo root.

---

## 2. Đưa kho video mẫu vào

### Cách A - Đã có video mẫu local

Đặt 15 video theo đúng filename trong manifest vào:

```text
data/raw/sample_v001/
```

Ví dụ:

```text
data/raw/sample_v001/video_001.mp4
data/raw/sample_v001/video_002.mp4
...
data/raw/sample_v001/video_015.mp4
```

Kiểm tra đủ file:

```powershell
$manifest = Import-Csv data\manifests\sample_manifest.csv
foreach ($row in $manifest) {
  $path = Join-Path "data\raw\sample_v001" $row.filename
  [PSCustomObject]@{
    video_id = $row.video_id
    filename = $row.filename
    exists = Test-Path $path
    size_mb = if (Test-Path $path) { [math]::Round((Get-Item $path).Length / 1MB, 2) } else { 0 }
  }
} | Format-Table -AutoSize
```

### Cách B - Tải từ manifest bằng yt-dlp

```powershell
$env:PATH = "$PWD\.venv\Scripts;$PWD;$env:PATH"
.\.venv\Scripts\python.exe scripts\download_samples.py
```

Lưu ý: YouTube có thể trả về video dài hơn `duration` trong manifest. Không chạy extract trực tiếp trên raw full-length nếu muốn giữ đúng scope `sample_v001`.

---

## 3. Tạo raw clipped theo duration manifest

Mục tiêu: tạo bản video đã cắt theo `duration` trong manifest, không sửa raw gốc.

```powershell
$ErrorActionPreference = "Stop"
$srcRoot = "data\raw\sample_v001"
$dstRoot = "data\raw\sample_v001_clipped"
New-Item -ItemType Directory -Force -Path $dstRoot | Out-Null

$manifest = Import-Csv data\manifests\sample_manifest.csv
foreach ($row in $manifest) {
  $src = Join-Path $srcRoot $row.filename
  $dst = Join-Path $dstRoot $row.filename
  $duration = [double]$row.duration

  if (-not (Test-Path $src)) {
    throw "Missing raw video: $src"
  }

  if (Test-Path $dst) {
    Write-Host "skip existing $($row.filename)"
    continue
  }

  Write-Host "clip $($row.video_id) duration=$duration"
  .\ffmpeg.exe -hide_banner -loglevel error -y -i $src -t $duration -c copy $dst
}
```

Kiểm tra duration clipped:

```powershell
@'
from pathlib import Path
import csv
import cv2

with open("data/manifests/sample_manifest.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

print("video_id manifest_s clipped_s fps frames size_mb")
for row in rows:
    path = Path("data/raw/sample_v001_clipped") / row["filename"]
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 0
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    duration = frames / fps if fps else 0
    cap.release()
    print(row["video_id"], row["duration"], round(duration, 2), round(fps, 2), int(frames), round(path.stat().st_size / 1024 / 1024, 2))
'@ | .\.venv\Scripts\python.exe -
```

---

## 4. Extract frames, thumbnails, audio, metadata

Chạy từ bản clipped:

```powershell
$env:PATH = "$PWD;$env:PATH"

.\.venv\Scripts\python.exe pipelines\extract_frames.py `
  --input data\raw\sample_v001_clipped `
  --manifest data\manifests\sample_manifest.csv `
  --output-frames data\frames `
  --output-thumbs data\thumbnails `
  --output-audio data\audio `
  --output-metadata data\metadata `
  --force
```

Kỳ vọng:

- `Processed: 15`
- `Errors: 0`
- Có metadata tại `data/metadata/video_XXX_frames.json`.
- Có frames tại `data/frames/video_XXX/*.jpg`.
- Có thumbnails tại `data/thumbnails/video_XXX/*.jpg`.
- Có audio tại `data/audio/video_XXX.wav`.

Validation:

```powershell
@'
from pathlib import Path
import csv
import json

manifest = list(csv.DictReader(open("data/manifests/sample_manifest.csv", encoding="utf-8")))
total = 0

print("video_id metadata_frames jpg_frames thumbs audio_status audio_exists")
for row in manifest:
    vid = row["video_id"]
    meta_path = Path("data/metadata") / f"{vid}_frames.json"
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    n_meta = len(data.get("frames", []))
    n_frames = len(list((Path("data/frames") / vid).glob("*.jpg")))
    n_thumbs = len(list((Path("data/thumbnails") / vid).glob("*.jpg")))
    audio = Path("data/audio") / f"{vid}.wav"
    print(vid, n_meta, n_frames, n_thumbs, data.get("audio_status"), audio.exists())
    total += n_meta

print("total_metadata_frames", total)
'@ | .\.venv\Scripts\python.exe -
```

Snapshot đã verify local ngày 2026-05-22:

- 15/15 video processed.
- Tổng frame: `1185`.
- 15/15 audio `ok`.

---

## 5. Encode OpenCLIP embeddings

Thiết lập model cache trong workspace:

```powershell
$env:HF_HOME="$PWD\data\model_cache\hf"
$env:TORCH_HOME="$PWD\data\model_cache\torch"
```

Chạy encode:

```powershell
.\.venv\Scripts\python.exe pipelines\run_openclip.py `
  --input data\frames `
  --metadata-dir data\metadata `
  --output data\embeddings\openclip `
  --batch-size 4 `
  --device cpu
```

Ghi chú:

- Lần đầu có thể cần tải OpenCLIP weights từ Hugging Face.
- CPU sẽ chậm. Snapshot local: khoảng 997 giây cho 1,185 frames với `ViT-L-14`.
- Nếu artifact đã tồn tại, script sẽ chặn overwrite. Dùng version mới hoặc `--overwrite` khi chủ động rebuild.

Ví dụ dùng version mới:

```powershell
.\.venv\Scripts\python.exe pipelines\run_openclip.py `
  --input data\frames `
  --metadata-dir data\metadata `
  --output data\embeddings\openclip `
  --batch-size 4 `
  --device cpu `
  --version v002
```

Artifact chính cho demo mặc định:

```text
data/embeddings/openclip/all_embeddings.npy
data/embeddings/openclip/frame_metadata.json
data/embeddings/openclip/run_manifest.json
```

---

## 6. Build FAISS index

Chạy:

```powershell
.\.venv\Scripts\python.exe pipelines\build_index.py `
  --embeddings data\embeddings\openclip\all_embeddings.npy `
  --metadata data\embeddings\openclip\frame_metadata.json `
  --version v001
```

Artifact mặc định backend dùng:

```text
data/indexes/openclip_sample_v001_v001.faiss
data/indexes/openclip_sample_v001_v001_manifest.json
```

Validation:

```powershell
@'
from pathlib import Path
import json
import numpy as np
import faiss

emb = np.load("data/embeddings/openclip/all_embeddings.npy")
meta = json.loads(Path("data/embeddings/openclip/frame_metadata.json").read_text(encoding="utf-8"))
index = faiss.read_index("data/indexes/openclip_sample_v001_v001.faiss")
norms = np.linalg.norm(emb, axis=1)

print("embedding_shape", emb.shape)
print("metadata_len", len(meta))
print("faiss_ntotal", index.ntotal)
print("faiss_dim", index.d)
print("unique_videos", len({r.get("video_id") for r in meta}))
print("norm_min_avg_max", round(float(norms.min()), 6), round(float(norms.mean()), 6), round(float(norms.max()), 6))
'@ | .\.venv\Scripts\python.exe -
```

Kỳ vọng snapshot hiện tại:

```text
embedding_shape (1185, 768)
metadata_len 1185
faiss_ntotal 1185
faiss_dim 768
unique_videos 15
norm_min_avg_max 1.0 1.0 1.0
```

---

## 7. Verify backend real mode

Smoke test:

```powershell
$env:HF_HOME="$PWD\data\model_cache\hf"
$env:TORCH_HOME="$PWD\data\model_cache\torch"

.\.venv\Scripts\python.exe scripts\smoke_api.py
```

Kỳ vọng:

```text
smoke_api: PASS
search_fallback_reason=none
[search] Mode: real (FAISS + OpenCLIP loaded)
```

---

## 8. Chạy backend demo

Mở Terminal 1:

```powershell
cd "C:\Users\Admin\Code\AI Challenge"

$env:HF_HOME="$PWD\data\model_cache\hf"
$env:TORCH_HOME="$PWD\data\model_cache\torch"

.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Giữ terminal này mở.

Backend sẵn sàng khi thấy:

```text
Index loaded: 1185 vectors, dim=768
Model loaded on cpu
[search] Mode: real (FAISS + OpenCLIP loaded)
Application startup complete.
Uvicorn running on http://127.0.0.1:8000
```

Test health ở terminal khác:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health | ConvertTo-Json -Depth 6
```

---

## 9. Chạy frontend demo

Mở Terminal 2:

```powershell
cd "C:\Users\Admin\Code\AI Challenge\frontend"
npm run dev -- --host localhost --port 5173
```

Mở trình duyệt:

```text
http://localhost:5173
```

Frontend sẽ gọi backend mặc định tại:

```text
http://localhost:8000
```

Nếu cần đổi backend URL:

```powershell
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm run dev -- --host localhost --port 5173
```

---

## 10. Query demo nên dùng

W1 hiện là OpenCLIP-only, nên query tiếng Anh/mô tả dài thường tốt hơn query tiếng Việt ngắn.

Query demo gợi ý:

```text
a street scene with many cars and motorbikes
a white car in the foreground
a person riding a motorbike
people sitting in an auditorium
a Vietnamese traditional market
a person speaking in front of a microphone
a scene with trees and a walking path
a person holding a smartphone
```

Tránh dùng query quá ngắn như:

```text
ô tô
xe
người
biển
```

Lý do: W1 chưa có translate/query understanding/object detection. Backend sẽ vẫn trả top-K gần nhất dù score thấp.

---

## 11. Benchmark 50 queries

Khi backend đang chạy ở port 8000:

```powershell
.\.venv\Scripts\python.exe scripts\benchmark.py `
  --queries data\eval\queries.jsonl `
  --api-url http://127.0.0.1:8000 `
  --top-k 20 `
  --output-dir data\eval\reports
```

Snapshot local đã verify:

- 50/50 queries returned results.
- 0 errors.
- Avg latency sau khi model loaded: khoảng 74ms/request trên local CPU.
- Chưa có p@5/p@10/MRR vì ground truth vẫn `pending_annotation`.

---

## 12. Troubleshooting

### Backend startup lâu

Nguyên nhân: `ViT-L-14` load trên CPU.

Chờ đến khi thấy:

```text
Application startup complete.
```

### Backend fallback mock

Kiểm tra thiếu artifact:

```powershell
Test-Path data\indexes\openclip_sample_v001_v001.faiss
Test-Path data\embeddings\openclip\frame_metadata.json
```

Nếu thiếu, chạy lại bước 5 và 6.

### Frontend build lỗi Tailwind oxide / EPERM

Trên Windows có thể do sandbox hoặc native binary bị chặn.

Thử:

```powershell
cd frontend
npm rebuild @tailwindcss/oxide-win32-x64-msvc
npm run build
```

Nếu vẫn lỗi trong sandbox nhưng chạy terminal thật pass, coi là lỗi môi trường Windows/sandbox.

### Search tiếng Việt ngắn ra kết quả không đúng

Đây là limitation của W1 OpenCLIP-only baseline.

Nên demo bằng query tiếng Anh hoặc mô tả cụ thể. W2/W3 cần thêm:

- translation/query normalization
- OCR
- ASR
- object detection
- hybrid fusion
- low-confidence warning

### Muốn dừng demo

Terminal backend:

```text
CTRL+C
```

Terminal frontend:

```text
CTRL+C
```

---

## 13. Khi thi/demo chính thức

Các mục 1-12 ở trên là runbook debug chi tiết. Chúng giúp biết lỗi nằm ở bước nào: raw video, clipping, frame extraction, OpenCLIP encode, FAISS build, backend real mode hay frontend.

Khi thi chính thức, nên có script gom pipeline lại, ví dụ:

```powershell
.\scripts\demo_prepare_sample_v001.ps1
```

Script này nên tự chạy tuần tự:

1. Kiểm tra raw videos.
2. Clip theo manifest nếu cần.
3. Extract frames/thumbnails/audio/metadata.
4. Encode OpenCLIP.
5. Build FAISS.
6. Validate count.
7. Báo pass/fail rõ ràng.

Sau khi artifacts đã sẵn sàng, lúc demo chỉ cần 2 terminal:

```powershell
# backend
.\scripts\run_backend_demo.ps1
```

```powershell
# frontend
.\scripts\run_frontend_demo.ps1
```

Quan trọng: nếu được chuẩn bị trước, không nên tách dữ liệu và encode ngay lúc demo. OpenCLIP encode trên CPU mất lâu. Nên precompute sẵn:

- frames
- thumbnails
- metadata
- embeddings
- FAISS index

Lúc thi chỉ load artifact và chạy search. Chỉ chạy lại tách/encode/build index khi có batch dữ liệu mới hoặc cần rebuild vì artifact lỗi.

---

## 14. Checklist demo nhanh

- [ ] 15 raw videos có trong `data/raw/sample_v001`.
- [ ] 15 clipped videos có trong `data/raw/sample_v001_clipped`.
- [ ] `data/metadata/*_frames.json` tồn tại.
- [ ] `data/frames/` và `data/thumbnails/` có ảnh.
- [ ] `data/embeddings/openclip/all_embeddings.npy` tồn tại.
- [ ] `data/embeddings/openclip/frame_metadata.json` tồn tại.
- [ ] `data/indexes/openclip_sample_v001_v001.faiss` tồn tại.
- [ ] `scripts/smoke_api.py` pass với `search_fallback_reason=none`.
- [ ] Backend chạy ở `http://127.0.0.1:8000`.
- [ ] Frontend chạy ở `http://localhost:5173`.
- [ ] Search query tiếng Anh trả kết quả có thumbnails.
