# AIC Làn B 24 GB — Remediation và handoff trước T3.2

**Ngày review:** 2026-08-23  
**Base audit:** `Cuong/aic-prelim-r1` tại `8816f006d6402cd5c8056793a0c67a0b58d1b973`  
**Merge A+B:** `85c2d208fe1fb720af6ea803131a72c647625e7b`  
**Owner:** máy 24 GB/GPU — Làn B  
**Handoff branch:** `codex/lane-b-t32-review-handoff`  
**Phạm vi:** artifact, corpus provenance, evaluation labels, baseline và handoff  
**Không thuộc phạm vi:** triển khai OCR retrieval trong `backend/aic`

**Branch/worktree rule:** máy 24 GB phải checkout handoff branch trong clean
clone/worktree riêng. Không checkout/stash trong current dirty worktree và không
commit chéo scope Làn A. Làn B sở hữu artifacts/provenance/labels/baselines;
không sửa `backend/aic`. T3.2 implementation phải dùng branch riêng sau khi cả
hai exit gate PASS.

## 1. Kết luận

OCR payload có integrity nội bộ tốt: 873 video, 177.321 record, 0 malformed,
0 duplicate `(video_id,n)`, 0 map mismatch, 0 errors. Làn B chưa sẵn sàng bàn
giao cho T3.2 vì canonical corpus/baseline, 7/18 evaluation coverage, A2 và
producer/run provenance chưa khóa.

Tuyệt đối không:

- overwrite/normalize `runs/ocr/*`, source map, keyframes hoặc historical runs;
- đổi `DEFAULT_ARMS` hoặc `DEFAULT_SO400M_CORPUS_DIR`;
- implement OCR index, retrieval arm hoặc production routing;
- dùng OCR-derived label để tự chứng minh chính OCR đó thắng.

## 2. Blocker summary

| ID | Severity | Finding | Trạng thái |
|---|---|---|---|
| LB-01 | P0 | Default corpus path có cross-checkout content drift; production bytes chưa pin | OPEN |
| LB-02 | P0 | Historical baseline không reproducible | OPEN |
| LB-03 | P0 | Benchmark chưa đại diện exact production ordering | OPEN |
| LB-04 | P0 | Gate 7 text-bearing/18 non-text-bearing chưa đo được | OPEN |
| LB-05 | P0 | Query-gating contract cho 7 hoặc 8 query tùy module | OPEN |
| LB-06 | P0 | OCR A2 bị giảm từ hai phrase xuống một mà chưa amend | OPEN |
| LB-07 | P0 | Producer code/config/input provenance chưa đủ | OPEN |
| LB-08 | P0 guard | OCR source key và integration identity phải tách rõ | VERIFIED source; aggregation OPEN |
| LB-P101 | P1 | q4 label circular/chưa independent human review | OPEN |
| LB-P102 | P1 | Harness co denominator khi thiếu ranked query | OPEN |
| LB-P103 | P1 | T1.3 q12 chưa đạt original three-shot gate | OPEN |
| LB-P104 | P1 | q3 LOW moment semantics không usable cho OCR Moment gate | OPEN |
| LB-P201 | P2 | GPU model/VRAM inventory chưa nhất quán | OPEN |
| LB-P202 | P2 | `query_en` thiếu model/config sidecar và human review | OPEN |

## 3. Sealed source facts — không cần OCR lại

```text
runs/ocr/ocr_keyframes.jsonl
  rows       177321
  videos     873
  nonempty   164625
  empty      12696
  malformed  0
  errors     0
  SHA256     afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24

runs/ocr/ocr_manifest.jsonl
  videos     873
  expected   177321
  got        177321
  SHA256     1a17c56a52d2a9ddb0def717aeb4eff7dbaaec2685f1d77d03b2978e751f93e8

Identity
  unique (video_id,n)              177321
  duplicate (video_id,n)           0
  unique (video_id,frame_idx)       176707
  duplicate frame groups           614
  OCR ↔ map frame_idx mismatch      0
```

Do đó contract có hai tầng identity:

```text
OCR source/index key: (video_id,n)
Candidate/export identity: (video_id,frame_idx)
```

`frame_idx` không được dùng làm OCR index key nhưng vẫn là authoritative
candidate/submission identity. Chính sách gộp 614 duplicate-frame groups phải
được khóa trước integration.

## 4. Detailed findings và hướng sửa

### LB-01 — Production corpus path-content drift

**Evidence**

- `backend/aic/service.py:423` mặc định dùng
  `data/aic_corpus_so400m_reshot`.
- Lane B log ghi cùng path có 51.642 shots trước khi sinh parity 80.776.
- Current `data/aic_corpus_so400m_reshot/meta.json` có 80.776 shots:

```text
rows_sha256     0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532
features_sha256 34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f
```

**Root cause**

Mutable/ignored path được dùng như corpus identity; Git chỉ khóa string constant,
không khóa bytes phía sau path.

**Hướng sửa tối thiểu**

1. Không overwrite current corpus.
2. Baseline GO phải pin đúng current production-target bytes: current reviewed
   workspace đang có corpus 80.776 shots tại default path.
3. Corpus 51.642 shots chỉ là historical comparator. Nếu muốn chuyển production
   sang bytes/path khác, đó là promotion task/branch/review riêng và phải hoàn
   tất trước khi khóa baseline.
4. Nếu cần materialize current target, dùng versioned path mới.
5. Ghi `n_rows`, `n_shots`, `rows_sha256`, `features_sha256`, `embed_space` và
   source parent hashes.

Required new artifact:

```text
runs/pre_t32_baseline_lock_<timestamp>/
  INPUTS.json
  corpus_meta_snapshot.json
  HASHES.txt
  git_status.txt
```

### LB-02 — Historical baseline không reproducible

**Evidence**

- `fused_reshot_baseline/RUN.json` ghi `git_commit=85c2d20`,
  `git_dirty=true`.
- RUN dùng `--chunking-profile`; option này chỉ được commit ở `a336a73` sau run.
- Không có dirty patch hoặc input/script/corpus hashes.
- Replay HEAD với current default corpus cho ranked SHA
  `8c17b7a06b0a2aab6cca4886d93edfdcb0d16428016d783359470578d09b46c1`,
  byte-identical parity; historical reshot SHA là
  `9b4925e44468b93103fc3b0f30d2964343985783fba47e392532a4b14a73dfb7`.

**Hướng sửa tối thiểu**

- Chỉ rerun từ clean commit; `git_dirty=false`.
- Runner phải ghi SHA256 của script, benchmark, silver, query_en, từng corpus,
  raw arms, ranked output và effective env/config.
- Nếu tree dirty, fail closed hoặc lưu exact patch artifact.
- Mọi output vào run directory mới; không sửa historical run.

### LB-03 — Benchmark chưa đại diện production ordering

**Evidence**

- `scripts/aic_arm_raw.py:180-214` ghi trực tiếp `AicSearchService.search().fused`.
- `/api/aic/search` tại `backend/api/aic_routes.py:388-409` mặc định áp
  `diversify_by_shot` sau fusion.
- Audit: 23/25 query đổi order và 1.607/2.500 positions đổi.

**Hướng sửa tối thiểu**

Handoff phải cung cấp cả hai views:

1. retrieval-core raw RRF; và
2. exact production-route ordering với pinned `AIC_DIVERSIFY`, official corpus
   hash và route profile.

Nếu primary metric dùng raw core, production-route no-regression vẫn là gate
riêng. Không tuyên bố production parity từ raw-only output.

Executable production-order replay phải dùng một trong hai đường được audit:

- gọi local `/api/aic/search` qua `scripts/aic_service_bench.py`; hoặc
- validation-only transform gọi chính `backend.aic.fusion.diversify_by_shot`
  trên raw fused rows.

Run phải pin và ghi effective values của:

```text
AIC_DIVERSIFY
AIC_OFFICIAL_CORPUS
AIC_CENTER_MAX_RANK
official corpus rows/features hashes
route/profile version
```

`aic_arm_raw.py` một mình không thể tạo `ranked_production.csv` và không đủ để
đánh dấu production baseline đã khóa.

### LB-04 — Gate 7/18 chưa executable

**Evidence**

- Intended OCR IDs: q3,q4,q9,q12,q15,q17,q23.
- Current silver chỉ score q3,q4,q12 trong nhóm này.
- q9/q15/q17/q23 chưa có expected video/moment.
- Non-text controls cũng chỉ được score một phần.
- q4 được suy từ chính OCR artifact; q3 không có usable accepted mapped moment.

**Hướng sửa tối thiểu**

- Không sửa `silver_r1.jsonl`; tạo version mới, ví dụ
  `data/eval/silver_ocr_gate_r1.jsonl`.
- Independent human verification cho đủ 7/7 text-bearing.
- Nếu giữ wording “18 câu còn lại không giảm”, cần 18/18 independent controls
  hoặc formal amendment định nghĩa byte-equality gate-off thay cho labels.
- `NEEDS_MANUAL_LABEL` trong scored gate: 0.
- OCR-derived labels dùng để score OCR: 0.
- Chốt LOW inclusion, duplicate weighting và aggregate rule trước run.

Cho tới khi các quyết định trên được ký:

```text
ACCEPTANCE GATE INCOMPLETE — BLOCKING DESIGN DECISION
```

### LB-05 — Query-gating contract drift

**Evidence**

Bare plan regex match 8 query, thêm q13 do “ghi hình”. Refined benchmark tagger
cho đúng 7.

**Required handoff contract**

```text
Input: normalized query_vi
Enabled IDs: q3,q4,q9,q12,q15,q17,q23
Disabled boundary: q13
Detector/golden-set version: explicit
```

Làn B không implement production detector; chỉ giao exact contract fixture và
evaluation groups cho Làn A.

### LB-06 — Original OCR A2 bị silently weakened

**Evidence**

- `21-8-24GB_OCR_Rerank_Density.md:258-266` yêu cầu cả `CAPE SHARK` và
  `Trao kinh phí hỗ trợ`.
- `runs/ocr/README.md:123-131` thừa nhận phrase thứ hai không có và bỏ khỏi
  default probe.
- Direct full artifact scan: `CAPE SHARK` found; second phrase 0 exact hit.

**Hướng sửa tối thiểu**

Chọn một trong hai:

1. Cung cấp đúng source/batch chứa phrase thứ hai và chạy vào artifact path mới;
   hoặc
2. Tạo immutable amendment có provenance, giải thích dataset mismatch và định
   nghĩa replacement probe.

Không rewrite plan/report/history để làm mất discrepancy.

### LB-07 — Producer provenance là acceptance blocker

**Evidence**

- `ocr_meta.json` được tạo bởi `--finalize-only` tại commit `156e938`.
- Long-running producer kết thúc trước commit đó.
- Không có exact long-run dirty patch, model/config/input hashes hoặc distinction
  đầy đủ giữa producer run và finalizer run.

**Hướng sửa tối thiểu**

Tạo provenance addendum mới ngoài `runs/ocr/*`, pin hoặc ghi `UNKNOWN` cho:

- exact producer code/working-tree state;
- OCR model revisions/weight hashes;
- input keyframe/map hashes;
- recognizer thresholds/config;
- long run versus `--finalize-only` timestamps và responsibilities.

Không regenerate hoặc backfill bằng suy luận. GPU model/VRAM chi tiết có thể P2,
nhưng code/config/input provenance là P0 cho handoff reproducibility.

### LB-08 — Identity guard và aggregation contract

Không có payload defect ở đây. Required contract:

```text
OCR source/index key: (video_id,n)
Candidate/export identity: (video_id,frame_idx)
frame_idx: authoritative payload field, not an OCR index key
pts_time: lấy từ map/corpus, không recompute
```

Handoff validator phải fail nếu key duplicate, map missing hoặc `frame_idx`
mismatch. Làn B phải giao danh sách 614 duplicate-frame groups; Làn A phải khóa
aggregation/dedupe semantics trước integration.

### LB-P101 — q4 circular label

`scripts/aic_make_silver.py:118-135` nói rõ q4 được tạo bởi OCR và vẫn cần human
review. q4 phải được adjudicate trên official keyframes với provenance độc lập;
nếu chưa xong, để `NEEDS_MANUAL_LABEL` trong silver version mới.

### LB-P102 — Harness co denominator

`scripts/aic_bench.py:203-206` warning rồi skip query không có ranked rows.
Acceptance mode phải fail-closed khi thiếu query, thiếu top-N, duplicate rank hoặc
unexpected truncated output. Diagnostic mode có thể giữ behavior cũ nếu explicit.

### LB-P103/LB-P104 — T1.3 q12 và q3 moment

- T1.3 q12 chỉ đạt hai shot thay vì original three-shot wording. Giữ `FAIL` hoặc
  tạo formal amendment; không promote bằng cách sửa report.
- q3 LOW có frame/window semantics không cho usable Moment hit. Human adjudicate
  lại trước khi dùng trong OCR Moment gate.

### LB-P201/LB-P202 — Hardware/translation addenda

Không OCR/dịch lại chỉ để backfill metadata. Tạo addendum mới, ghi `UNKNOWN` nếu
không recover được:

- actual GPU model/VRAM; README/report hiện mâu thuẫn;
- translator model revision/config, input hashes và human review notes.

## 5. Dependency order cho máy 24 GB

1. Re-hash current source artifacts và ghi seal manifest ở **handoff path mới**;
   không thêm/chỉnh seal metadata trong `runs/ocr/*`.
2. Khóa canonical corpus identity/version.
3. Hoàn thiện producer code/config/input provenance addendum.
4. Resolve A2 bằng amendment hoặc correct dataset.
5. Tạo independent OCR-gate labels/controls version mới.
6. Giao exact 7/18 detector fixture cho Làn A.
7. Harden acceptance coverage/provenance trong scripts nếu cần.
8. Rerun clean baseline vào path mới, cả raw core và production ordering.
9. Viết final handoff report với hashes và explicit PASS/FAIL.
10. Dừng; không bắt đầu T3.2 backend.

## 6. Required new handoff outputs

```text
data/eval/silver_ocr_gate_r1.jsonl                 # version mới, nếu được duyệt
data/eval/ocr_gate_groups_r1.json                  # exact 7/18 contract fixture
docs/Reports/AIC_OCR_A2_Amendment_2026-08-xx.md   # nếu dùng amendment
runs/pre_t32_baseline_lock_<timestamp>/INPUTS.json
runs/pre_t32_baseline_lock_<timestamp>/RUN.json
runs/pre_t32_baseline_lock_<timestamp>/arm1_raw.jsonl
runs/pre_t32_baseline_lock_<timestamp>/arm2_raw.jsonl
runs/pre_t32_baseline_lock_<timestamp>/arm3_raw.jsonl
runs/pre_t32_baseline_lock_<timestamp>/ranked_raw.csv
runs/pre_t32_baseline_lock_<timestamp>/ranked_production.csv
runs/pre_t32_baseline_lock_<timestamp>/per_query.jsonl
runs/pre_t32_baseline_lock_<timestamp>/HASHES.txt
runs/pre_t32_baseline_lock_<timestamp>/REPORT.md
```

Mỗi file mới phải ghi parent/source hashes. Không “fix” bằng overwrite artifact cũ.

## 7. Validation commands

Git safety trước/sau:

```powershell
git status --short
git status
git branch --show-current
git log -1 --oneline
git diff
git diff --cached
```

OCR source integrity:

```powershell
Get-FileHash -Algorithm SHA256 `
  runs/ocr/ocr_keyframes.jsonl, `
  runs/ocr/ocr_manifest.jsonl, `
  data/eval/benchmark_r1.jsonl, `
  data/eval/silver_r1.jsonl, `
  data/eval/queries_p1_vi2en_vinai.jsonl

.\.venv\Scripts\python.exe scripts\aic_ocr_probe.py `
  --out-dir runs/ocr --video L22_V029 --range 51-55
```

Clean baseline, chỉ sau khi canonical corpus đã khóa:

```powershell
.\.venv\Scripts\python.exe scripts\aic_arm_raw.py `
  --arms arm1,arm2,arm3 `
  --chunking-profile baseline `
  --english data/eval/queries_p1_vi2en_vinai.jsonl `
  --corpus-so400m <PINNED_CANONICAL_CORPUS_PATH> `
  --out runs/pre_t32_baseline_lock_<timestamp> `
  --label "pre-T3.2 locked baseline"
```

Lệnh trên chỉ sinh raw RRF. Production-order replay phải chạy local AIC API hoặc
canonical `diversify_by_shot` transform, ghi `ranked_production.csv` và toàn bộ
effective env/profile fields đã liệt kê ở LB-03.

Tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_ocr.py `
  -p no:cacheprovider --basetemp <WRITABLE_EXTERNAL_SCRATCH>

.\.venv\Scripts\ruff.exe check scripts pipelines tests
.\.venv\Scripts\ruff.exe format --check scripts pipelines tests
```

## 8. Immutable artifact protection

Tuyệt đối không overwrite, rename, normalize in-place hoặc “clean up”:

```text
runs/ocr/ocr_keyframes.jsonl
runs/ocr/ocr_manifest.jsonl
runs/ocr/ocr_meta.json
runs/ocr/HANDOFF_SUMMARY.txt
runs/ocr/run_*.log.gz
data/eval/benchmark_r1.jsonl
data/eval/silver_r1.jsonl
data/eval/queries_p1_vi2en_vinai.jsonl
data/map-keyframes-aic25-b1/
data/keyframes/
current production corpora
historical parity/arm-sweep/baseline runs
```

## 9. Exit gate của Làn B

```text
[PASS] Sealed OCR source hashes vẫn khớp
[PASS] 177321 unique (video_id,n), zero map mismatch
[PASS] Canonical corpus identity + hashes locked
[PASS] Producer code/config/input provenance locked or explicitly UNKNOWN+blocked
[PASS] Clean baseline SHA và mọi input/output hashes recorded
[PASS] Raw-core và production-order baselines đều có
[PASS] 7/7 text-bearing independently evaluable
[PASS] 18/18 non-text hoặc formal byte-equality amendment
[PASS] Exact 7/18 gate fixture handed off
[PASS] A2 resolved bằng formal amendment hoặc correct source
[PASS] Missing query/rank coverage fails closed
[PASS] DEFAULT_ARMS unchanged
[PASS] DEFAULT_SO400M_CORPUS_DIR unchanged in this remediation branch
[PASS] No immutable source artifact overwritten
[PASS] Lane A exit gate also PASS before opening a separate T3.2 branch
```

Nếu còn bất kỳ P0 OPEN, final handoff phải ghi:

```text
NO-GO FOR T3.2 OCR INTEGRATION
```

---

## Đính chính 2026-08-23 (thêm vào, không sửa phần trên)

Làn B đã xác minh lại từng finding trên artifact thật rồi vá. **13/14 finding đúng**; một số
bị *nói nhẹ* so với thực tế. Sáu chỗ cần đính chính, và một defect thứ 15 lộ ra trong lúc vá.
Chi tiết, số đo và lệnh tái lập nằm ở
[`AIC_LaneB_PreT32_Remediation_2026-08-23.md`](AIC_LaneB_PreT32_Remediation_2026-08-23.md) §4 —
file đó là chủ sở hữu của trạng thái vá, mục này chỉ trỏ sang.

| Finding | Đính chính |
|---|---|
| **LB-01** | Evidence gán nhầm thư mục: bytes 80.776 shots nằm ở `…_parity`, default path không drift. Hạ **P0→P1**. Root cause (`data/*` gitignored) vẫn đúng. Hướng sửa #2 nếu làm theo chữ sẽ ghi đè production — phạm chính §8 của chính tài liệu này. |
| **LB-02** | Cùng gốc nhầm lẫn: SHA được gọi là "replay với current default corpus" thực ra là output đã lưu của `fused_parity_baseline`. Finding chính **vẫn đúng**, và đã vá. |
| **LB-03** | Con số trích là của corpus parity; trên default corpus thật thì **nặng hơn**. |
| **LB-04** | Nhóm control còn tệ hơn chữ "một phần". |
| **LB-05** | Tagger tinh chỉnh **đã tồn tại** trong code và đã đóng dấu vào benchmark; chỉ thiếu fixture xuất ra. |
| **LB-07** | Ngưỡng/config recognizer **đã có sẵn** trong `ocr_meta.json`; thiếu thật là hash trọng số + working-tree state của producer. |
| **LB-P103** | Không có chuyện làm mờ discrepancy: báo cáo triển khai **đã** ghi q12 "ĐỎ theo chữ" và "chưa promote". |
| **LB-P105** *(mới)* | Nhãn có check `FAIL` ở tier ngoài `GRADED` vẫn xuất và **vẫn được chấm** — q3 đúng hình dạng đó. Đã vá bằng `aic_bench.py --acceptance`. |

Kết luận cổng ra Làn B: **`NO-GO FOR T3.2 OCR INTEGRATION`** — đúng một cổng đỏ (7 câu
text-bearing chờ người chấm), 13 cổng còn lại xanh.
