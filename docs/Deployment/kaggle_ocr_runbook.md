# 🚀 V-MARS — KAGGLE GPU OCR RUNBOOK (W2)

> **Mục đích:** Chạy `pipelines/run_ocr.py` trên Kaggle T4 GPU (free tier) để đạt artifact W2 OCR trong < 60s, scale BTC ~2-3 giờ thay vì 42 giờ CPU.
> **Owner setup template:** Leader · **Owner thực thi:** Multimedia Engineer
> **Liên kết:** [contract chính](../ContractForAI/Leader/phase1/W2/w2_ocr_consolidated_review_and_speed_pivot_contract.md) · [explained](../ContractForAI/Leader/phase1/W2/w2_ocr_speed_pivot_explained.md)

---

## 0. Vì sao Kaggle?

| Metric | CPU local hiện tại | Kaggle T4 GPU (free) |
|---|---|---|
| 1190 frames / 15 video | 458s | **~30-50s** |
| 400K frames (BTC scale) | ~42 giờ | **~2-3 giờ** |
| Quota | unlimited (máy bạn) | 30h GPU/tuần |
| Cost | điện | **Free** |
| Reproducibility | env-dependent | Notebook + dataset versioning |

→ GPU **nhanh hơn 5-8×** so với CPU đã optimize hết Q1-Q5. Đây là giải pháp đúng cho scale BTC.

## 1. Pre-requisites

- Tài khoản Kaggle đã verify (cần verify SĐT để mở GPU).
- Đã `git push` nhánh OCR mới nhất (Multimedia commit chứa code GPU-aware sau Q1-Q4).
- Đã có sẵn local: `data/frames/`, `data/metadata/`, `data/eval/ocr_ground_truth.jsonl`.

---

## 2. Code change tối thiểu để bật GPU

Một thay đổi duy nhất ở [`pipelines/ocr_engine.py`](../../pipelines/ocr_engine.py) `setup_ocr_models`:

```python
def setup_ocr_models(
    det_db_box_thresh: float = 0.4,
    det_db_unclip_ratio: float = 1.8,
    det_limit_side_len: int = 960,            # Q1
    use_gpu: bool | None = None,              # MỚI — GPU support
) -> tuple:
    """Khởi tạo PaddleOCR (detect) và VietOCR (recognize).

    GPU bật theo env var VMARS_OCR_GPU=1 (mặc định tắt — fallback CPU).
    """
    if not HAS_OCR:
        return None, None

    if use_gpu is None:
        use_gpu = os.environ.get("VMARS_OCR_GPU", "0") == "1"

    paddle_det = PaddleOCR(
        use_angle_cls=False,                  # Q2
        lang="en",
        use_gpu=use_gpu,                      # ← GPU
        enable_mkldnn=False,                  # giữ tắt — MKLDNN chỉ cho CPU
        det_db_box_thresh=det_db_box_thresh,
        det_db_unclip_ratio=det_db_unclip_ratio,
        det_limit_side_len=det_limit_side_len,
    )

    config = Cfg.load_config_from_name("vgg_seq2seq")
    config["device"] = "cuda:0" if use_gpu else "cpu"   # ← GPU
    viet_rec = Predictor(config)

    return paddle_det, viet_rec
```

Cách chạy:

```bash
# Local CPU (default — không đổi behavior cũ)
python pipelines/run_ocr.py

# Kaggle / GPU available
VMARS_OCR_GPU=1 python pipelines/run_ocr.py --overwrite
```

---

## 3. Kaggle Dataset Structure

Cần upload 2 dataset (1 lần, version bump khi update):

### Dataset 1: `vmars-w2-frames` (data input)

```
vmars-w2-frames/
├── frames/                            # 1185 ảnh từ data/frames/
│   ├── video_001/
│   │   ├── frame_0000_0.000s.jpg
│   │   └── ...
│   └── video_015/
├── metadata/                          # data/metadata/*.json
│   ├── video_001_frames.json
│   └── ...
└── ocr_ground_truth.jsonl             # data/eval/ocr_ground_truth.jsonl
```

Size: ~2-3 GB. Upload qua Kaggle web UI hoặc CLI:

```bash
pip install kaggle
kaggle datasets create -p ./kaggle_upload/vmars-w2-frames
```

`./kaggle_upload/vmars-w2-frames/dataset-metadata.json`:

```json
{
  "title": "VMARS W2 Frames",
  "id": "<your-username>/vmars-w2-frames",
  "licenses": [{"name": "CC0-1.0"}]
}
```

### Dataset 2: `vmars-w2-code` (snapshot code)

Hoặc clone qua git trong notebook. Nếu Kaggle internet bật → khuyên dùng git clone để luôn đồng bộ:

```python
!git clone -b feature/W2-multimedia-vietnamese-ocr https://github.com/dat532006/v-mars.git /kaggle/working/v-mars
```

Lợi: không cần upload lại code mỗi commit. Khuyết: cần GitHub PAT nếu private.

---

## 4. Notebook Template

Tạo Kaggle Notebook tên `vmars-w2-ocr-gpu-run`. Settings:

- **Accelerator:** GPU T4 ×2 (hoặc P100)
- **Internet:** ON
- **Dataset attached:** `vmars-w2-frames`

### Cell 1 — Install deps

```python
!pip install -q paddlepaddle-gpu==2.6.2 paddleocr==2.7.0.3 vietocr==0.3.13
!pip install -q opencv-python-headless tqdm
```

### Cell 2 — Clone code

```python
!rm -rf /kaggle/working/v-mars
!git clone -b feature/W2-multimedia-vietnamese-ocr \
    https://github.com/dat532006/v-mars.git /kaggle/working/v-mars
%cd /kaggle/working/v-mars
!git log -1 --format="%h | %s"
```

### Cell 3 — Verify GPU + symlink data

```python
import torch
assert torch.cuda.is_available(), "No GPU!"
print("GPU:", torch.cuda.get_device_name(0))

import os
os.makedirs("data", exist_ok=True)
!ln -sf /kaggle/input/vmars-w2-frames/frames    data/frames
!ln -sf /kaggle/input/vmars-w2-frames/metadata  data/metadata
!mkdir -p data/eval data/ocr
!cp /kaggle/input/vmars-w2-frames/ocr_ground_truth.jsonl data/eval/
!ls data/frames/ | head -5
```

### Cell 3B — Preflight checks bắt buộc

Chạy trước khi OCR. Nếu cell này fail thì **không chạy full batch**; sửa dataset/code/env trước.

```python
from pathlib import Path
import glob
import json
import os

required_files = [
    "pipelines/run_ocr.py",
    "pipelines/ocr_engine.py",
    "pipelines/ocr_utils.py",
    "pipelines/eval_ocr_cer.py",
]
for path in required_files:
    assert Path(path).exists(), f"Missing required file: {path}"

engine_src = Path("pipelines/ocr_engine.py").read_text(encoding="utf-8")
assert "VMARS_OCR_GPU" in engine_src and "use_gpu" in engine_src, (
    "GPU flag chưa có trong ocr_engine.py. "
    "Patch GPU support trước, hoặc chạy CPU mode và không claim Kaggle GPU speed."
)

frame_files = sorted(glob.glob("data/frames/*/*.jpg"))
metadata_files = sorted(glob.glob("data/metadata/*_frames.json"))
assert frame_files, "Không tìm thấy frame: data/frames/*/*.jpg"
assert metadata_files, "Không tìm thấy metadata: data/metadata/*_frames.json"
assert Path("data/eval/ocr_ground_truth.jsonl").exists(), "Missing OCR ground truth"

sample_metadata = json.loads(Path(metadata_files[0]).read_text(encoding="utf-8-sig"))
assert "frames" in sample_metadata, f"Metadata thiếu frames[]: {metadata_files[0]}"
print("frames:", len(frame_files))
print("metadata files:", len(metadata_files))
print("sample metadata:", metadata_files[0], "frames=", len(sample_metadata["frames"]))
```

```python
import paddle
import torch
from paddleocr import PaddleOCR
from vietocr.tool.config import Cfg
from vietocr.tool.predictor import Predictor

print("torch cuda:", torch.cuda.is_available())
print("torch device:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU")
print("paddle cuda compiled:", paddle.device.is_compiled_with_cuda())
assert torch.cuda.is_available(), "Torch không thấy CUDA"
assert paddle.device.is_compiled_with_cuda(), "Paddle không được build CUDA; kiểm tra paddlepaddle-gpu install"
print("OCR imports OK")
```

```python
!python pipelines/run_ocr.py --help
```

### Cell 4 — Run OCR with GPU

```python
%%time
import os
os.environ["VMARS_OCR_GPU"] = "1"

!VMARS_OCR_GPU=1 python pipelines/run_ocr.py \
    --frames-dir data/frames \
    --metadata-dir data/metadata \
    --output-dir data/ocr \
    --overwrite \
    --recognizer cascade \
    --batch-size 32
```

Expected: command không crash, `data/ocr/ocr_run_manifest.json` được tạo, `total_input_frames > 0`.

### Cell 4B — Runtime output checks

```python
from pathlib import Path
import json
import glob

manifest_path = Path("data/ocr/ocr_run_manifest.json")
assert manifest_path.exists(), "Missing ocr_run_manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

assert manifest.get("total_input_frames", 0) > 0, "Không scan frame nào"
assert manifest.get("videos_processed", 0) > 0, "Không process video nào"
assert manifest.get("total_ocr_records", 0) >= 0, "Manifest thiếu total_ocr_records"

ocr_files = [
    path for path in glob.glob("data/ocr/*.json")
    if not path.endswith("ocr_run_manifest.json")
]
assert ocr_files, "Không có OCR JSON output"

errors = Path("data/ocr/ocr_errors.jsonl")
error_count = 0
if errors.exists():
    error_count = sum(1 for line in errors.read_text(encoding="utf-8").splitlines() if line.strip())

print("manifest:", manifest)
print("ocr files:", len(ocr_files))
print("error_count:", error_count)
```

### Cell 5 — Eval CER ngay

```python
!python pipelines/eval_ocr_cer.py data/eval/ocr_ground_truth.jsonl data/ocr/
```

Expected (giữ accuracy như CPU sau Q1-Q4):

```
Average CER (raw):       ~28-29%
Average CER (corrected): ~28-29%
Average WER (corrected): ~38-40%
```

### Cell 6 — Smoke test FTS (optional)

```python
!python pipelines/_smoke_test_fts.py
```

### Cell 7 — Đóng gói artifact tải về

```python
import shutil
shutil.make_archive('/kaggle/working/OCRV5', 'zip', 'data', 'ocr')
shutil.copy('data/eval/ocr_ground_truth.jsonl', '/kaggle/working/')
print("Artifact:", os.path.getsize('/kaggle/working/OCRV5.zip') / 1e6, "MB")
```

Kiểm zip trước khi download:

```python
from pathlib import Path
import zipfile

zip_path = Path("/kaggle/working/OCRV5.zip")
assert zip_path.exists() and zip_path.stat().st_size > 0, "OCRV5.zip missing/empty"
with zipfile.ZipFile(zip_path) as zf:
    names = zf.namelist()
    assert any(name.endswith("ocr_run_manifest.json") for name in names), "Zip thiếu ocr_run_manifest.json"
    assert any(name.endswith("_ocr.json") or name.endswith("sample_v001_ocr_sample.json") for name in names), "Zip thiếu OCR JSON"
print("zip entries:", len(names))
print("zip size MB:", round(zip_path.stat().st_size / 1e6, 2))
```

Right-click `OCRV5.zip` ở panel Output → Download.

### Cell 8 — Commit notebook để giữ version

Notebook → Save Version → Commit & Run. Notebook + output sẽ giữ ~30 ngày miễn phí.

---

## 5. Workflow tổng thể

```
                    LOCAL                              KAGGLE
                    ─────                              ──────
[1] Multimedia code Q1-Q4 + GPU flag                       │
    pipelines/ocr_*.py                                     │
                    │                                      │
[2] Push branch ────┼──────► git remote ────►──── git clone trong notebook
                    │                                      │
[3] Test CPU local nhỏ                                     │
    (smoke 50 frames)                                      │
                    │                                      │
[4] Upload data/frames + metadata + GT một lần ─────►──── Kaggle dataset vmars-w2-frames
                    │                                      │
                    │                              [5] Run notebook GPU
                    │                                  ~30-60s wall time
                    │                                  CER ~28%, WER ~38%
                    │                                      │
[6] Download OCRV5.zip  ◄─────────────────────────  Notebook output
                    │
[7] Unzip vào data/ocr/
    Commit data/ocr/sample_v001_ocr_sample.json
    + ocr_run_manifest.json (P1-D contract)
                    │
[8] Run eval local để verify reproducible
    Update experiment_log
                    │
[9] PR review → merge develop
```

---

## 5B. Local verification sau khi tải artifact về

Chạy phần này trên local/repo sau khi download `OCRV5.zip`.

> Lưu ý: nếu zip được tạo bằng `shutil.make_archive('/kaggle/working/OCRV5', 'zip', 'data', 'ocr')`, hãy giải nén vào `data/` để ra đúng `data/ocr/`.

### 5B.1. Unzip + kiểm artifact

```powershell
Expand-Archive .\OCRV5.zip -DestinationPath .\data -Force
Get-ChildItem .\data\ocr
Get-Content -Encoding UTF8 .\data\ocr\ocr_run_manifest.json
```

```powershell
@'
import json
from pathlib import Path

ocr_dir = Path("data/ocr")
manifest = json.loads((ocr_dir / "ocr_run_manifest.json").read_text(encoding="utf-8"))
ocr_files = [
    p for p in ocr_dir.glob("*.json")
    if p.name != "ocr_run_manifest.json" and not p.name.endswith("_errors.json")
]
assert manifest["total_input_frames"] > 0
assert manifest["videos_processed"] > 0
assert ocr_files, "No OCR JSON files"
print("OK artifact")
print("videos_processed:", manifest["videos_processed"])
print("total_input_frames:", manifest["total_input_frames"])
print("total_ocr_records:", manifest["total_ocr_records"])
print("ocr_files:", len(ocr_files))
'@ | python -
```

### 5B.2. Eval lại CER local

```powershell
python pipelines/eval_ocr_cer.py data/eval/ocr_ground_truth.jsonl data/ocr/
```

Pass condition W2:

- `Average CER (raw)` và `Average CER (corrected)` được in ra.
- Nếu `Gazetteer CER gap > 5%`, phải ghi risk vào PR/review.
- Không claim quality pass nếu ground truth không đúng dataset artifact.

### 5B.3. Build OCR text index

Chạy trên branch đã có Retrieval W2 hoặc branch integration đã merge `pipelines/build_text_index.py`.

```powershell
python scripts/init_db.py --metadata-dir data/metadata --db-path data/vmars.db
python pipelines/build_text_index.py --ocr-dir data/ocr --metadata-dir data/metadata --db-path data/vmars.db --overwrite
```

Kiểm DB:

```powershell
@'
import sqlite3

conn = sqlite3.connect("data/vmars.db")
ocr_rows = conn.execute("SELECT COUNT(*) FROM ocr_results").fetchone()[0]
fts_rows = conn.execute("SELECT COUNT(*) FROM ocr_fts").fetchone()[0]
frames = conn.execute("SELECT COUNT(*) FROM frames").fetchone()[0]
conn.close()

assert frames > 0, "frames table empty"
assert ocr_rows > 0, "ocr_results empty"
assert fts_rows > 0, "ocr_fts empty"
print("frames:", frames)
print("ocr_results:", ocr_rows)
print("ocr_fts:", fts_rows)
'@ | python -
```

### 5B.4. Backend/API smoke với OCR

Terminal 1:

```powershell
python -m uvicorn backend.app:app --reload --port 8000
```

Terminal 2:

```powershell
Invoke-RestMethod http://localhost:8000/api/health | ConvertTo-Json -Depth 5
python scripts/benchmark.py --queries data/eval/sample_queries.jsonl --api-url http://localhost:8000 --top-k 20 --use-ocr true
```

Pass condition:

- `/api/health` trả success.
- Benchmark tạo report trong `data/eval/reports/`.
- `ocr_status` không được toàn bộ là `fallback_vector_only` hoặc `unknown_no_ocr_evidence` nếu đang claim OCR/hybrid đã chạy.
- Nếu API trả warning `ocr_engine_not_available`, `ocr_engine_failed`, `ocr_data_not_available`, phải ghi rõ blocker/follow-up.

### 5B.5. UI sanity check

Chạy UI trên branch UI/integration:

```powershell
cd frontend
npm install
npm run build
npm run dev
```

Checklist:

- OCR OFF: không hiện OCR chip/snippet/detail.
- OCR ON: có result chứa OCR evidence nếu API trả `evidence.ocr_matches`.
- Frame detail hiển thị OCR text, confidence, bbox.
- Không có modal overflow ở 1280×720 và 1024×600.
- Console không có error.

---

## 6. Khi nào KHÔNG dùng Kaggle

| Tình huống | Local thay vào |
|---|---|
| Dev iteration (sửa Q3 threshold, đổi routing logic) | Local — cycle upload/download mất 5-10 phút mỗi lần |
| Smoke test 50 frames | Local — không đáng spin Kaggle |
| Demo live ở cuộc thi | Local hoặc deployment riêng — Kaggle không có endpoint |
| Privacy data BTC nếu cấm upload | Local + GPU mượn / Colab Pro |

→ Kaggle dành cho **batch runs** (artifact W2, BTC full scan), KHÔNG cho dev loop.

---

## 7. Gotchas

| Issue | Giải pháp |
|---|---|
| Kaggle session 9 giờ → BTC full batch có thể vượt | Chia theo `--video-range` (cần thêm flag); save checkpoint vào dataset mới |
| `pip install paddlepaddle-gpu` chậm (~3 phút) | Bật Internet, pin version trong cell 1 |
| Model weights download lần đầu (~500MB) | Lần 2 dùng `/tmp` cache; hoặc upload models thành Kaggle dataset riêng |
| `cv2.imread` lỗi unicode path | Thường OK trên Linux Kaggle; chỉ là vấn đề Windows local |
| GPU memory OOM với batch 32 | Hạ `--batch-size 16` |
| Quota T4 hết (30h/tuần) | Đổi sang P100 (50h riêng), hoặc Colab T4, hoặc đợi reset thứ Bảy |
| Artifact OCRV5.zip > 100MB | Split theo video hoặc dùng Kaggle Output (không giới hạn 100MB) |

---

## 8. Reproducibility checklist

- [ ] Notebook commit-and-run version pinned (Kaggle giữ snapshot code + env).
- [ ] Dataset version pinned (`/kaggle/input/vmars-w2-frames` ở version cụ thể).
- [ ] Commit hash của repo được log ở Cell 2 (`git log -1`).
- [ ] `ocr_run_manifest.json` có `created_at`, `engine`, `elapsed_time_sec`.
- [ ] OCRV5.zip kèm `ocr_ground_truth.jsonl` (bundled GT để reviewer reproduce).
- [ ] Eval CER ghi vào `docs/Evaluation/experiment_log.md` với commit hash.

---

## 9. Acceptance khi Multimedia chạy xong

- [ ] OCRV5.zip download được + unzip thành công.
- [ ] Eval local trên artifact: CER ≤ 30%, WER ≤ 42%, gazetteer gap ≤ 1%.
- [ ] `data/ocr/sample_v001_ocr_sample.json` commit lên branch (đóng P1-D).
- [ ] `data/ocr/ocr_run_manifest.json` commit + ghi rõ `engine=paddleocr+vietocr (GPU=cuda:0)`.
- [ ] Notebook Kaggle public link đính kèm trong PR description (audit trail).
- [ ] `docs/Evaluation/experiment_log.md` có entry mới ghi rõ Kaggle T4, time, CER, WER.

---

## 10. Cost & Risk summary

| Risk | Mức | Mitigation |
|---|---|---|
| Kaggle quota hết giữa tuần | Med | Fallback Colab T4; hoặc CPU local sau Q1-Q4 (~245s, vẫn chạy được) |
| Frames dataset có license cấm upload | Med | Verify license sample_v001; BTC dataset có thể có NDA → check trước |
| Code change `use_gpu=None` mặc định không bật → quên export env | Low | Document rõ trong runbook; thêm health check ở Cell 4 |
| OneDNN crash (Q5 issue) trên GPU pathway | Low | GPU path không đi qua MKLDNN — không liên quan |
| Notebook bị Kaggle xoá sau 30 ngày inactive | Low | Save Version + download Notebook .ipynb lưu vào `docs/Deployment/notebooks/` |

---

*(Runbook tạo theo contract `w2_ocr_consolidated_review_and_speed_pivot_contract.md` §3.4 — phần GPU enablement giờ được kéo từ W3 vào W2 do Leader quyết định 2026-05-29.)*
