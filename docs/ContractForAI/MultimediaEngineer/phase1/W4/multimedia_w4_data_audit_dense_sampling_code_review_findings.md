# 📜 CONTRACT REVIEW — W4 Multimedia: Data Audit & Dense Sampling (PR #46)

> **Reviewer:** Multimedia-reviewer (độc lập, READ-ONLY — không sửa source, không commit)
> **Ngày review:** 2026-06-13
> **Branch:** `feature/W4-multimedia-data-audit-dense-sampling`
> **Base diff:** `origin/develop` @ 5294013
> **Verdict:** 🚫 **BLOCKED**
> **Trạng thái contract gốc:** ❌ CHƯA APPROVED (xem P0-1)

---

## 0. Tóm tắt điều hành

PR giao **code** đúng hướng (trim duration, language-detect, dense additive, pin `==`) nhưng **không giao data**: ASR chưa rerun nên toàn bộ carryover W3 chưa đóng ở mức artifact. Vi phạm **4 rule cấm approve độc lập** → BLOCKED.

| Gate | Kết quả |
|---|---|
| `git diff --check origin/develop...HEAD` | ❌ exit 2 (3 trailing whitespace) |
| `ruff check pipelines` | ❌ exit 1 (3× W293) |
| `python -m compileall pipelines` | ✅ exit 0 |
| `pytest tests -q` | ✅ 88 passed |
| Reproduction OVERRUN (gate #7) | ❌ 9 video overrun |
| Anti-mock hash | ✅ 15 hash khác nhau (artifact W3 thật) |
| Contract APPROVED grep | ❌ no output |

---

## 1. Findings P0 (chặn merge)

### P0-1 — Contract W4 chưa APPROVED, không chữ ký người
- **File:** `docs/ContractForAI/MultimediaEngineer/phase1/W4/w4_data_audit_dense_sampling_contract.md:1`
- **Evidence:** `Select-String -Pattern "Trạng thái:.*APPROVED"` → **no output**; toàn bộ checklist còn `[ ]`; chỉ có "thông báo Leader / cần báo Leader", không có header trạng thái duyệt.
- **Doc vi phạm:** `docs/VibeCode.md` contract gate; CLAUDE.md §"Tài liệu nạp khi review"; bài học W3 §3.11 (agent tự ký = P0).
- **Owner fix:** **Leader (người)** — không phải fix-implementer.
- **Fix:** thêm dòng `> **Trạng thái:** ✅ APPROVED — <Tên Leader> — 2026-06-1x` SAU khi verify các fix bên dưới. Agent KHÔNG được tự ký.
- **Verify:** `Select-String docs\...\W4\*.md -Pattern "Trạng thái:.*APPROVED"` → có match.

### P0-2 — MM-P1-1 chưa đóng: ASR vẫn vượt duration (chưa rerun)
- **File:** `data/asr/video_001_asr.json` (end_time=149.98 vs DB duration 120.0) + 8 video khác.
- **Evidence (gate #7):**
  ```
  OVERRUN: [('video_001',149.98,120.0),('video_004',149.98,120.0),('video_005',149.98,120.0),
            ('video_006',59.98,30.0),('video_007',179.98,169.0),('video_009',59.98,34.0),
            ('video_013',329.98,300.0),('video_014',269.98,240.0),('video_015',119.98,114.0)]
  ```
  Artifact KHÔNG đổi: `git diff --stat ... -- data/` rỗng; `video_010_asr.json` `created_at=2026-06-08T16:51:21`; mtime tất cả file 6/11. Code sửa nhưng pipeline **chưa chạy lại**.
- **Doc vi phạm:** TaskBrief 4.10.2; rule cấm approve khi `OVERRUN != []`.
- **Owner fix:** fix-implementer (rerun) + Leader (re-ingest).
- **Fix (process, sau khi áp ADD-1):**
  ```powershell
  .\.venv\Scripts\python.exe -m pip install faster-whisper==1.0.3 ultralytics==8.2.28
  $env:PYTHONUTF8="1"
  .\.venv\Scripts\python.exe pipelines\run_asr.py --raw-dir data\raw\sample_v001_clipped --overwrite
  ```
  ⚠️ Bắt buộc `--overwrite`, nếu không `run_asr.py:154` sẽ `Skipping ... already exists` → data không đổi.
- **Verify:** gate #7 → `OVERRUN: []`; báo Leader re-ingest `build_text_index.py`.

### P0-3 — Format/lint gate fail
- **File:** `pipelines/extract_frames.py:233`, `:270`; `pipelines/run_asr.py:71`.
- **Evidence:** `git diff --check` → 3 trailing whitespace; `ruff check pipelines` → 3× W293 đúng 3 dòng đó.
- **Doc vi phạm:** CLAUDE.md §"Gate commands" (`git diff --check` & `ruff` phải exit 0).
- **Owner fix:** fix-implementer.
- **Fix:** `.\.venv\Scripts\ruff.exe check pipelines --fix`.
- **Verify:** cả hai lệnh exit 0.

---

## 2. Findings P1 (major)

### P1-1 — MM-P2-1 chưa đóng ở artifact: video_010 vẫn `language=vi`
- **Code:** đã bỏ hardcode tại `pipelines/run_asr.py:76` (dùng `info.language`).
- **Artifact:** `data/asr/video_010_asr.json` vẫn `language: vi` (video_010 là tiếng Anh theo W3 report); `created_at=2026-06-08` → chưa rerun.
- **Fix:** đi kèm rerun ở P0-2. **Verify:** sau rerun, video_010 language ≠ `vi`.

### P1-2 — MM-P2-2 pin deps mới ở mức file, chưa verify runtime
- **File:** `requirements.txt:37` `faster-whisper==1.0.3`, `:38` `ultralytics==8.2.28` (✅ dùng `==` cố định).
- **Evidence:** `pip show faster-whisper ultralytics` → **Package(s) not found** → không thể đã rerun batch; không verify được "pin khớp version đã chạy".
- **Fix:** cài đúng pinned deps; ghi version vào manifest:
  ```python
  # run_asr.py main(), trong manifest dict
  import importlib.metadata as _md
  manifest = {"model": model_name,
              "faster_whisper_version": _md.version("faster-whisper"), ...}
  ```
- **Verify:** `pip show` pass; manifest có `faster_whisper_version`.

### P1-3 — Dense sampling KHÔNG motion-scoring (DoD 4.10b chưa đạt chức năng)
- **File:** `pipelines/extract_frames.py:234-239` — comment tự thú *"just apply dense sampling across the board for now"*; dense áp **mọi** scene, không chấm điểm motion. Contract dòng 19 chỉ là kế hoạch "Đo cost", không có số đo.
- **Doc vi phạm:** RoadMap W4 T0.3 *"dense ở shot chuyển động cao"*; DoD 4.10.3 (đo cost frame/giờ GPU).
- **Fix — chấm điểm motion qua mean abs frame-diff, chỉ dense shot vượt ngưỡng:**
  ```python
  # argparse
  parser.add_argument("--motion-threshold", type=float, default=8.0,
                      help="Ngưỡng mean abs frame-diff coi là shot động")

  def shot_motion_score(cap, start_frame, end_frame, sample_every=5):
      prev, diffs = None, []
      for f in range(start_frame, end_frame, max(1, sample_every)):
          cap.set(cv2.CAP_PROP_POS_FRAMES, f)
          ok, fr = cap.read()
          if not ok:
              break
          g = cv2.cvtColor(cv2.resize(fr, (160, 90)), cv2.COLOR_BGR2GRAY)
          if prev is not None:
              diffs.append(float(cv2.absdiff(g, prev).mean()))
          prev = g
      return sum(diffs) / len(diffs) if diffs else 0.0

  if args.dense_motion:
      score = shot_motion_score(cap, start_frame, end_frame)
      if score >= args.motion_threshold:
          step = max(1, int(round(fps / args.dense_fps)))
          frames_to_extract.extend(range(start_frame, end_frame, step))
      else:
          frames_to_extract.append(middle_frame)   # shot tĩnh → keyframe
  ```
  Đồng thời sửa comment dòng 234-235 cho khớp.
- **Verify:** smoke 1 sample, log số shot dense vs tĩnh + report `frame/giờ` + ước lượng cost GPU.

### P1-4 (ADD-1) — Silent trim-disable: gốc rễ khiến MM-P1-1 dễ tái phát
- **File:** `pipelines/run_asr.py:73` — `max_duration = ... if video_duration > 0 else 99999.0`.
- **Vấn đề:** nếu `get_video_duration` trả `0.0` (cv2 mở fail / codec lạ / path sai) → trim **bị tắt im lặng**, overrun quay lại **không cảnh báo**. Thêm: duration đã có authoritative trong `data/metadata/*_frames.json` & DB → dùng cv2 tính lại vừa thừa vừa fragile.
- **Fix — ưu tiên duration manifest, fail-loud nếu thiếu:**
  ```python
  from pathlib import Path
  def get_video_duration(video_path, video_id, metadata_dir="data/metadata"):
      meta = Path(metadata_dir) / f"{video_id}_frames.json"
      if meta.exists():
          try:
              d = float(json.load(open(meta, encoding="utf-8")).get("duration", 0) or 0)
              if d > 0:
                  return d
          except Exception:
              pass
      cap = cv2.VideoCapture(video_path)
      if not cap.isOpened():
          cap.release(); return 0.0
      fps = cap.get(cv2.CAP_PROP_FPS)
      frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
      cap.release()
      return frame_count / fps if fps > 0 else 0.0

  # process_video()
  video_duration = get_video_duration(video_path, video_id)
  if video_duration <= 0:
      raise RuntimeError(f"[{video_id}] Không xác định duration — TỪ CHỐI bỏ trim (tránh tái phát MM-P1-1).")
  max_duration = video_duration + 2.0
  ```
- **Verify:** path sai → phải raise, không tạo file overrun.

---

## 3. Findings P2 (minor)

### P2-1 (ADD-2) — SSIM dedup vẫn chạy trong dense mode
- **File:** `pipelines/extract_frames.py:261-264` — dedup (0.95) nằm ngoài nhánh dense → frame gần giống bị drop, "dense N fps" không deterministic.
- **Fix:** `if (not args.dense_motion) and last_saved_img is not None and is_duplicate(...): continue`

### P2-2 (ADD-3) — Dense KHÔNG tạo version mới (versioning chưa sạch)
- **File:** `pipelines/extract_frames.py:304` (`release_id` default `sample_v001`) + `:164` (frames_dir chung `data/frames/<video_id>`).
- **Vấn đề:** metadata `_dense.json` nhưng `release_id` bên trong vẫn `sample_v001`; frame `_dense.jpg` ghi chung thư mục v001 → downstream lọc theo `release_id` không phân biệt dense vs base. Đây là bằng chứng cụ thể cho lo ngại versioning (cụ thể hơn lập luận `--force`).
- **Fix:** tách output root + release_id riêng:
  ```python
  parser.add_argument("--output-frames-dense", default="data/frames_dense")
  parser.add_argument("--output-thumbs-dense", default="data/thumbnails_dense")
  base_frames = args.output_frames_dense if args.dense_motion else args.output_frames
  frames_dir = Path(base_frames) / video_id
  release_id = manifest_info.get("release_id", "sample_v001")
  if args.dense_motion:
      release_id = f"{release_id}_dense"
  metadata["release_id"] = release_id
  ```
  **Leader cần chốt** path/release_id chuẩn trước khi áp. Giải quyết trọn P2-2 + lo ngại overwrite-guard.

### P2-3 (ADD-4) — `import cv2` top-level vô điều kiện
- **File:** `pipelines/run_asr.py:14` — trong khi `faster_whisper` được guard `try/except`. Thiếu opencv → module fail cả khi `--help`.
- **Fix:** bọc `try/except ImportError`, `get_video_duration` trả 0.0 khi `cv2 is None` (sẽ trigger fail-loud ở P1-4).

### P2-4 (ADD-5) — `import math` trong vòng lặp
- **File:** `pipelines/run_asr.py:95` — đưa `import math` lên top module.

### P2-5 (ADD-6) — Không có storage guard cho dense (risk "Cao")
- **File:** `pipelines/extract_frames.py:236` — `--dense-fps` không chặn trên, áp mọi scene.
- **Fix:** estimate & cap:
  ```python
  parser.add_argument("--max-frames", type=int, default=0)
  if args.dense_motion and args.max_frames:
      est = int(total_video_sec * args.dense_fps)
      print(f"[DENSE] Ước lượng ~{est} frame @ {args.dense_fps}fps")
      if est > args.max_frames:
          raise SystemExit(f"[DENSE] Vượt --max-frames={args.max_frames}; dừng tránh phình storage.")
  ```

### P2-6 (ADD-7) — Tàn dư overclaim "Full HD"
- **File:** `pipelines/extract_frames.py:283` — comment `# LƯU ẢNH GỐC (FULL HD)`. Pre-existing (không do PR này), nhưng nên xóa claim (vết W2 P0-B).

---

## 4. Carryover closure W3

| Item | Trạng thái | Bằng chứng |
|---|---|---|
| MM-P1-1 (ASR overrun) | **CHƯA** | OVERRUN=9 (P0-2); chưa rerun |
| MM-P2-1 (hardcode vi) | **CHƯA** ở artifact | code OK; video_010 vẫn `vi` (P1-1) |
| MM-P2-2 (pin deps) | **PARTIAL** | `==` OK; deps chưa cài, batch chưa chạy (P1-2) |

## 5. DoD đối chiếu TaskBrief 4.10 / 4.10b

| DoD | Kết quả |
|---|---|
| Contract approve trước code | ❌ FAIL (P0-1) |
| Carryover đóng + verify + báo Leader re-ingest | ❌ FAIL (P0-2, PR body rỗng) |
| QA data consistent (ASR không overrun) | ❌ FAIL (OVERRUN=9) |
| Dense versioned/additive + đo cost | ⚠️ PARTIAL (suffix có, nhưng không motion-scoring/cost/version riêng) |
| Không overwrite frames/embeddings/FAISS/OCR cũ | ✅ diff không chạm data cấm (guard code: xem P2-2) |
| Bỏ hardcode language | ✅ code; ❌ artifact |
| Pin deps `==` | ✅ file-level |
| Đúng branch PR | ✅ |

## 6. Ownership audit

| File đụng | Quyền | Kết luận |
|---|---|---|
| `pipelines/run_asr.py` | Multimedia OWN | ✅ scope; artifact chưa rerun |
| `pipelines/extract_frames.py` | Multimedia OWN | ✅ scope; dense logic cần fix |
| `requirements.txt` | shared (pin deps) | ✅ |
| contract W4 `.md` | Multimedia docs | ⚠️ thiếu APPROVAL |
| `backend/database/schema.sql`, `backend/api/routes.py` | Leader | ✅ không đụng |
| `data/raw`, `data/embeddings`, `data/indexes` | cấm/no-overwrite | ✅ `git diff` không đụng |
| `data/asr` | artifact cần rerun | ❌ không đổi trong PR |

→ **Ownership SẠCH** (không cross-ownership, không force-overwrite v001 trong diff).

## 7. Tests Run

| Command | Result | Output |
|---|---|---|
| `git branch --show-current` | PASS | feature/W4-multimedia-data-audit-dense-sampling |
| `git diff --stat origin/develop...HEAD` | PASS | 4 files, +129 −22 |
| `git diff --check origin/develop...HEAD` | **FAIL** | 3 trailing whitespace |
| `ruff check pipelines` | **FAIL** | 3× W293 |
| `python -m compileall pipelines` | PASS | exit 0 |
| `pytest tests -q` | PASS | 88 passed |
| Reproduction OVERRUN (#7) | **FAIL** | 9 video overrun |
| Anti-mock hash (#8) | PASS | 15 hash khác nhau |
| Contract APPROVED grep (#9) | **FAIL** | no output |

## 8. Thứ tự xử lý (bàn giao fix-implementer + Leader)

1. **P0-3** ruff `--fix` (rẻ nhất).
2. **P1-4 (ADD-1)** sửa silent trim-disable (gốc rễ) → **P0-2** rerun ASR `--overwrite` → đóng **P1-1**.
3. **P1-2** cài deps + ghi version manifest.
4. **P1-3** motion-scoring + đo cost (đóng DoD 4.10b/4.10.3).
5. **P2-1..P2-6** dedup dense, version/dir riêng, import hygiene, storage guard, xóa "Full HD".
6. **Leader** re-ingest `build_text_index.py` + ký **P0-1** APPROVED.

## 9. Definition of Done re-review (gate phải xanh hết)

```powershell
git diff --check origin/develop...HEAD            # exit 0
.\.venv\Scripts\ruff.exe check pipelines          # exit 0
.\.venv\Scripts\python.exe -m compileall pipelines
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest tests -q   # >=88 passed
# gate #7 -> OVERRUN: []
# video_010 language != 'vi'
# anti-mock sau rerun: 15 hash khác nhau + created_at ~2026-06-13 + model in {large-v3, medium}
Select-String docs\...\W4\*.md -Pattern "Trạng thái:.*APPROVED"   # có match
```

**Khi và chỉ khi** toàn bộ xanh + Leader ký + báo re-ingest → `CONDITIONAL → APPROVE`.

---

> **VERDICT: 🚫 BLOCKED** — 4 rule cấm approve độc lập (contract chưa APPROVED · OVERRUN≠[] · diff-check/ruff fail · chưa rerun để chứng minh closure). Reviewer KHÔNG tự ký APPROVED; chờ Leader verify + ký.
