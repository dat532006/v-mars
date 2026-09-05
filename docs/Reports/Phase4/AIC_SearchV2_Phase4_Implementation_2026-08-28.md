# AIC Search V2 — Phase 4 Technical Implementation

**Ngày:** 2026-08-28

**Phạm vi:** `T4.1 → T4.2 → T4.3 → T4.4 → T4.5 → T4.6 → T4.7 → T4.8 → T4.9`.

```text
PHASE4_TECHNICAL_IMPLEMENTATION=COMPLETE
PHASE4_IMPLEMENTATION_STATUS=COMPLETE
T4_1_STATUS=DONE
T4_2_STATUS=DONE
T4_3_STATUS=DONE
T4_4_STATUS=DONE
T4_5_STATUS=DONE
T4_6_STATUS=DONE
T4_7_STATUS=DONE
T4_8_STATUS=DONE
T4_9_STATUS=PASS
PHASE4_PROMOTION_DECISION=APPROVED
PHASE4_STATUS=GO
HUMAN_DECISION_REQUIRED=true
HUMAN_DECISION_PRESENT=true
PHASE4_SELECTED_BEAM_WIDTH=2
PHASE4_SELECTED_MAX_FRAMES_PER_STEP=2
PHASE4_SELECTED_ORDER_WEIGHT=neutral
PARALLEL_BRANCH=parallel/t4-32gb
PARALLEL_BASE_SHA=1403d43ea9f2dae059fd9b649639a25c7741e484
PARALLEL_T4_INTEGRATED=false
PHASE5_STARTED=false
```

Technical completion **không phải** `PHASE4_STATUS=GO`. §1–§7 là bằng chứng kỹ
thuật của phần technical. Verdict `GO` chỉ có hiệu lực nhờ §9 — quyết định của
người ngày 2026-08-28 — chứ **không** do báo cáo tự ký.

## 1. Nơi Phase 4 sống

Toàn bộ công việc nằm trên nhánh cách ly `parallel/t4-32gb`, dựng từ đúng
`PARALLEL_BASE_SHA` mà amendment song song và Draft PR #66 ghi. `phase2-plus`
thuộc 24 GB trong batch H1 và **không bị máy 32 GB ghi một byte nào**.

```text
1403d43  (base, = origin/phase2-plus khi bắt đầu)
  2d872bb  feat(aic): forward Phase 1B clue identities to Phase 4
  7bb08af  feat(aic): add bounded source-order temporal reasoning for Phase 4
  991dddb  feat(aic): sweep the three Phase 4 budgets in the existing calibration script
  d0e41c9  test(aic): assert Phase 4 integration properties over all 25 queries
```

Toàn bộ file bị đụng, so với base:

```text
M  backend/aic/search_v2/aggregation.py                      (+11 −1)
A  backend/aic/search_v2/temporal.py                         (mới)
M  scripts/aic_searchv2_calibrate.py                         (+377 −3 cùng test)
M  tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl  (X6, phát lại từ code)
A  tests/test_aic_search_v2_temporal.py                      (mới)
M  tests/test_aic_searchv2_calibrate.py
```

`interfaces.py`, `execution_budget.py`, `runtime.py`, `service.py`,
`search_v2/__init__.py` và `trake.py` **không đổi một dòng nào** — xác nhận bằng
`git diff --quiet` trên từng file ở §7.

## 2. T4.1 — nguyên thuỷ thứ tự dùng chung (G-4.1)

```python
def frame_time_key(frame: OfficialFrameRefV1) -> tuple[int, int]:
    return (frame.frame_idx, frame.official_n if frame.official_n is not None else 0)
```

`frame_idx` dẫn vì nó là thứ được nộp; `official_n` chỉ phá hoà. Điều đó giữ
ngữ nghĩa **hệt** `trake._time_key`, được test parity trên 4 cặp
`(frame_idx, n)` thật.

`0` khi `official_n is None` là **sentinel sắp xếp**. Test khẳng định nó không
bao giờ được ghi ngược lại vào frame reference:

```text
test_g41_absent_official_n_sorts_without_inventing_an_ordinal
  frame_time_key(OfficialFrameRefV1(..., official_n=None)) == (100, 0)
  unasserted.official_n is None          # vẫn None, không bị suy ra
```

Một test quét chính source của `temporal.py` và chặn mọi chuỗi
`pts_time`, `pts`, `fps`, `frame_rate`, `timestamp`, `wall_clock`.

```text
G-4.1  TEMPORAL_KEY_PARITY_WITH_TRAKE=true   NO_PTS_OR_FPS=true      PASS
```

## 3. T4.2 — mô hình thứ tự clue (G-4.2)

`ordered` = clue có `temporal_role == "event"`, giữ nguyên thứ tự nguồn Phase 1B.
`unordered` = `{"none", "context"}`. Bốn hình dạng thật của fixture:

| query | clue roles | `ordered` | `unordered` |
|:---|:---|:---|:---|
| `query-p1-24-kis` | context, event, event | `(sem-002, sem-003)` | `(sem-001,)` |
| `query-p1-16-trake` | event, event, event | `(sem-001, sem-002, sem-003)` | `()` |
| `query-p1-12-kis` | event | `(sem-001,)` | `()` |
| `query-p1-1-kis` | none | `()` | `(sem-001,)` |

q24 là case chứng minh `context` phải bị loại khỏi ràng buộc thứ tự — nếu ép nó
vào chuỗi thì mọi hypothesis của q24 sai thứ tự.

### Seam bắt buộc ở Phase 3

`AggregationBundleV1` **không có** field `clues`. Master plan giao việc chuyển
tiếp cho **T3.7**, nhưng T3.7 đã không làm: bundle promote hiện tại phát
`extensions={}`. T4.2 là consumer nên đây là chỗ lỗ hổng lộ ra.

Thay đổi nhỏ nhất có thể, trong file Phase 3 sở hữu:

```python
extensions={CLUES_EXTENSION_KEY: [clue.to_record() for clue in prepared.bundle.clues]},
```

Giữ nguyên dạng list-of-record vì `clue_id` nằm trong `RESERVED_EXTENSION_KEYS`
và không được là tên extension top-level. **Không** đụng `interfaces.py`, không
thêm field nào vào interface.

Thiếu key → `TemporalError`, fail closed. Phase 4 không đoán thứ tự bao giờ.
`temporal_role` lạ (ví dụ `"before"`) cũng bị từ chối chứ không được diễn giải.

```text
G-4.2  CONTEXT_CLUE_EXCLUDED_FROM_ORDER=true  SOURCE_ORDER_PRESERVED=true
       NO_INVENTED_RELATIONS=true                                       PASS
```

## 4. T4.3 + T4.5 — beam có bound, thứ tự mềm (G-4.3, G-4.5)

`beam_width` và `max_frames_per_step` **không có default ngầm ở bất kỳ đâu**.
`generate_video_hypotheses` — beam thật sự — vẫn `TypeError` khi thiếu chúng, kể
cả sau promotion. Ở entrypoint, bỏ trống nghĩa là chọn cấu hình người đã duyệt ở
§9, không phải một con số tự nghĩ ra. Giá trị sai (`0`) → `TemporalError`.

*(Trước quyết định ở §9, entrypoint cũng bắt buộc ba tham số này. Việc đổi
assertion đó được ghi đầy đủ ở §9.)*

Công việc mỗi video ≤ `beam_width × max_frames_per_step × len(ordered)` với
`len(ordered) ≤ 3` trên toàn bộ fixture.

Thứ tự là **mềm**. Khi không ứng viên nào tiến lên theo `frame_time_key`, nhánh
**vẫn sống** với `order_violation=True`:

```text
test_g43_order_violating_branch_survives_instead_of_being_dropped
  video L01_V002 (frame chạy ngược):  3 step, order_term = 0.0, violation = True
```

Ràng buộc **cứng** duy nhất là T4.5: một `frame_idx` không phục vụ hai step
trong cùng một hypothesis — hai sự kiện khác nhau không thể là cùng một frame
nộp. Cùng một clue **được phép** nằm ở frame khác nhau giữa các hypothesis, đó
chính là cách biểu diễn sự kiện lặp.

`repeat_candidates` đếm theo `frame_time_key`, nên một lần mở rộng OCR
one-to-many của **cùng một khoảnh khắc** đếm là 1, còn clue lặp thật đếm đủ:

```text
L01_V003: repeat_candidates = {sem-001: 3, sem-002: 1, sem-003: 1}
khoảng cách step lớn nhất ≥ 20 000 frame_idx, vẫn hợp lệ, không vi phạm thứ tự
```

Không có trần khoảng cách thời gian nào được đặt — 18/25 query là `multi_shot`.

Clue không có evidence → vào `missing_clue_ids`, không sinh step giả;
`order_index` vẫn dense từ 0 trên các step thực có.

```text
G-4.3  BOUNDED_HYPOTHESES=true  NO_SILENT_DEFAULT_BUDGET=true
       SOFT_NOT_HARD_ORDER=true                                                   PASS
G-4.5  DISTINCT_FRAME_PER_STEP=true  NO_GAP_CEILING=true                          PASS
```

## 5. T4.4 — chấm điểm mềm (G-4.4)

```text
evidence_term   = Σ step.score            (điểm RRF chuẩn hoá của evidence được chọn)
order_term      = tỉ lệ cặp step liên tiếp tiến theo frame_time_key
coverage_term   = len(steps) / len(ordered),  = 1.0 khi ordered rỗng
unordered_term  = Σ điểm clue unordered có mặt ở video
score           = evidence_term × order_weight(order_term) + unordered_term
```

`order_weight` là **hàm tham số hoá**, ba tên = `order_term ** p` với
`p ∈ {0, 1, 2}`. `neutral` là phần tử đơn vị của **cùng một họ một tham số**,
không phải một công thức chỉnh tay riêng — nên "chưa hiệu chỉnh" thật sự trung
tính, không phải một lựa chọn ngầm:

```text
test_g44_neutral_weight_leaves_ranking_identical_to_evidence_only
  ∀ hypothesis:  order_weight_multiplier == 1.0
                 score == evidence_term + unordered_term
```

Hypothesis có `< 2` step **không khẳng định thứ tự nào**, nên `order_term` là
`1.0` theo nghĩa chân không và nó không bị phạt cho một thứ tự nó chưa hề tuyên
bố.

Cả bốn thành phần, cộng `order_weight`, `order_weight_multiplier`,
`order_violation`, `unordered_clue_ids`, `rrf_k`, `repeat_candidates`,
`beam_width`, `max_frames_per_step` và `temporal_version="phase4-temporal-v1"`
đều ghi vào `extensions`. Không hệ số nào bị giấu.

Partial vẫn hợp lệ: thiếu 2/3 clue vẫn cho hypothesis validate được với
`coverage_term = 1/3`.

```text
G-4.4  SOFT_CONSTRAINT=true  NO_INVENTED_WEIGHTS=true  PARTIAL_IS_VALID=true  PASS
```

## 6. T4.6 — phát `TemporalBundleV1` (G-4.6)

```text
sort key        = (-score, video_id, hypothesis_id)
hypothesis_id   = f"hyp-{index:06d}"  gán SAU khi sắp  → ổn định
max_hypotheses  = max_videos × beam_width = 50 × beam_width
extensions["max_hypotheses_derivation"] = "max_videos * beam_width"
provenance.producer         = "search-v2-phase4-temporal"
provenance.producer_version = "phase4-temporal-v1"
source_bundle_digest        = sha256(aggregation.canonical_bytes())
```

`AggregationBundleV1` **không có** field `canonical_digest` như
`RetrievalBundleV1` — đó là khác biệt thật, và test khẳng định cả hai chiều:
digest khớp `canonical_bytes()`, và `hasattr(aggregation, "canonical_digest")`
là `False`.

Bound **không** kế thừa `9480` (đó là `max_rows_scored` của Phase 2A, ngữ nghĩa
khác hẳn). Có test tường minh `bounds.max_hypotheses != 9480`.

Raw-authoritative (`raw_only`, `refused`, `authority_failure`) → `hypotheses=()`
do **producer tự ép**, vì `TemporalBundleV1.validate()` không ép điều này như
`AggregationBundleV1.validate()` làm. Test chạy trên cả ba status.

Determinism: hai lần chạy cho `canonical_bytes()` bằng nhau từng byte, và
`TemporalBundleV1.from_record(json.loads(...))` round-trip bằng chính object.

Nhánh cắt bound là **phòng thủ và không thể chạm tới** từ một
`AggregationBundleV1` hợp lệ: `len(videos) ≤ max_videos`, nên tổng hypothesis
≤ `max_videos × beam_width` = đúng bound. Thay vì giả vờ có test integration cho
nó, `_bound_hypotheses` được test trực tiếp ở mức unit với bound nhỏ. Điều này
được ghi ra ở đây thay vì che đi.

```text
G-4.6  BOUNDED=true  NO_INHERITED_9480=true  RAW_AUTHORITATIVE_EMPTY=true
       DETERMINISTIC=true                                                PASS
```

## 7. T4.7 + T4.8 — đo và integration (G-4.7, G-4.8)

Chi tiết đo đầy đủ: [`AIC_SearchV2_Phase4_Bound_Calibration_2026-08-28.md`](AIC_SearchV2_Phase4_Bound_Calibration_2026-08-28.md).

```text
36 cấu hình × 25 query = 900 lần chạy Phase 4
round1_submission_in_bound_count = 9/9 ở CẢ 36 cấu hình
phase4_bound_truncated = 0/900
runtime 7.5 – 16.6 ms trung bình mỗi query
```

Phát hiện quyết định: `linear` và `quadratic` nhân `evidence_term` với `0.0` khi
một hypothesis vi phạm thứ tự hoàn toàn. Với query **không có clue unordered**
(9/25 query), điểm cuối cùng đúng bằng `0.0` — soft về hình thức, **hard filter**
về hiệu quả. Đo được 11.7% → 18.8% hypothesis bị đưa về `0.0`.

```text
q7, cùng bundle, cùng evidence:
  neutral: video người nộp L26_V041 → hạng 1,  score 0.883908
  linear : video người nộp L26_V041 → hạng 44, score 0.000000
```

T4.8 chạy **cả 25 query** với property kiểm mỗi query:

```text
mọi evidence_id trong step tồn tại trong bundle nguồn
mọi candidate_id trong step tồn tại trong bundle nguồn
mọi frame và evidence của step thuộc đúng video và đúng clue của step đó
missing_clue_ids không bao giờ giao với clue đã sinh step
bound giữ ở 4 điểm của lưới T4.7, từ 1/1/neutral tới 8/4/quadratic
```

Suite dùng fixture Phase 1C + harness channel-runner có sẵn, **không** gọi
corpus thật.

```text
G-4.7  MEASURED_NOT_INVENTED=true   HUMAN_DECISION_PENDING=true   PASS
G-4.8  ALL_25_QUERIES_PASS=true     EVIDENCE_IDS_RESOLVABLE=true  PASS
```

## 8. Gate và non-regression

```text
$ PYTHONUTF8=1 python -m pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
1931 passed, 7 skipped, 408 subtests passed in 172.60s
PYTEST_EXIT=0

$ ruff check backend/ scripts/ pipelines/ tests/
All checks passed!                        RUFF_CHECK_EXIT=0

$ ruff format --check backend/ scripts/ pipelines/ tests/
278 files already formatted                RUFF_FORMAT_EXIT=0

$ git diff --check                         GIT_DIFF_CHECK_EXIT=0
```

### Đối chiếu baseline một cách trung thực

Baseline được nêu khi vào Phase 4 là `1790 passed, 3 skipped, 408 subtests` — đo
trên **worktree chính**. Worktree song song này là checkout sạch nên **không có
các thư mục untracked** `data/`, gói Round 1 và corpus cục bộ, nên 4 test đổi từ
`passed` sang `skipped` vì lý do **môi trường**, không phải vì code:

```text
tests/test_aic_eval_common.py       corpora not present on this machine   (2)
tests/test_aic_keyframe_map.py      map-keyframes not in this checkout    (1)
tests/test_aic_make_manifest.py     Round 1 package unavailable           (2)
tests/test_aic_tokenizer_round1.py  Round 1 package unavailable           (1)
tests/test_aic_encoder.py           downloads ~354MB CLIP weights         (1)
```

Tổng vẫn khớp: `1790 + 3 = 1793` (worktree chính) và `1786 + 7 = 1793` (worktree
này). Phase 4 thêm **145 test** (141 temporal + 4 calibration):
`1786 + 145 = 1931`. Không test nào bị mất, không test nào bị tắt.

### Non-regression

| Kiểm tra | Kết quả | Bằng chứng |
|:---|:---|:---|
| `INTERFACE_LOCK_V1_CHANGED` | `false` | `git diff --quiet` trên `interfaces.py` |
| `PHASE2A_LOCKED_PROFILE_CHANGED` | `false` | `git diff --quiet` trên `execution_budget.py` |
| `PHASE2B_RUNTIME_CHANGED` | `false` | `git diff --quiet` trên `runtime.py` |
| `PHASE2B_PRODUCTION_ROUTING_CHANGED` | `false` | `git diff --quiet` trên `service.py` |
| `PHASE3_MAX_VIDEOS_STILL` | `50` | `aggregation.py:78`, test `test_g48_phase3_promoted_configuration_is_untouched` |
| `PHASE3_FUSION_STILL` | `normalized_soft_coverage` | `aggregation.py:69`, cùng test |
| `RAW_FALLBACK_CHANGED` | `false` | `RAW_AUTHORITATIVE_STATUSES` dùng nguyên, test trên cả 3 status |
| `PRODUCTION_ORDER_CHANGED` | `false` | `search_v2/__init__.py` không đổi; Phase 4 chưa nối vào production |
| `PACKAGE_EXPORT_TOUCHED` | `false` | `__init__.py` do 24 GB sở hữu trong H1; Phase 4 import trực tiếp |

### X6 phát lại

Thay đổi `extensions` của aggregation làm đổi byte của X6, nên fixture được
**phát lại từ code**, không sửa tay:

```text
trước:  41144 byte  sha256 f76da431374682776bad5459c1288f8c75de6249fc794ec0b9280f14116e72a4
sau:    42234 byte  sha256 0566a9c12b4e925de088c1fba4cff219e7dd1624c5376fcccefddda1f1ee4e7b
deterministic: chạy lần hai cho byte y hệt
vẫn 12 record: 4 retrieval + 4 aggregation + 4 localization, tất cả validate
```

**Cảnh báo cho H2:** `TVF.1 DEPENDS_ON=X6`. Máy 24 GB đang viết TVF.1 dựa trên
X6 **cũ**. Thay đổi này lành tính về ngữ nghĩa — record aggregation có thêm
`extensions.clues`, và `source_bundle_digest` của record localization đổi giá
trị nhưng TVF.1 chỉ **sao chép** nó chứ không tính lại. Dù vậy đây là một giao
điểm file mà audit overlap của amendment song song **chưa liệt kê**, nên nó phải
được xử lý có ý thức ở H2 thay vì phát hiện lúc cherry-pick. Xem §10.

## 9. Quyết định của người và promotion

`T4.7` đề xuất `beam_width=2`, `max_frames_per_step=2`, `order_weight=neutral`,
confidence **MEDIUM** (`order_weight` HIGH, hai tham số bound LOW — xem §8 báo
cáo calibration). Người trả lời:

```text
HUMAN_DECISION=APPROVE_RECOMMENDATION
HUMAN_DECISION_DATE=2026-08-28
PHASE4_SELECTED_BEAM_WIDTH=2
PHASE4_SELECTED_MAX_FRAMES_PER_STEP=2
PHASE4_SELECTED_ORDER_WEIGHT=neutral
```

### Seam đã áp dụng

Ba giá trị được ghi vào **một chỗ duy nhất**, là seam do Phase 4 sở hữu trong
`backend/aic/search_v2/temporal.py`, theo đúng tiền lệ `DEFAULT_MAX_VIDEOS` của
Phase 3:

```python
PHASE4_SELECTED_BEAM_WIDTH = 2
PHASE4_SELECTED_MAX_FRAMES_PER_STEP = 2
PHASE4_SELECTED_ORDER_WEIGHT = "neutral"
PHASE4_CONFIG_VERSION = "phase4-config-v1"
```

`build_temporal_bundle` nhận ba tham số này là `None` → giải về hằng số trên.
Caller vẫn truyền được giá trị tường minh — đó là cách sweep T4.7 chạy cả lưới.
Bundle phát ra ghi `extensions["config_version"] = "phase4-config-v1"` nên cấu
hình đã dùng luôn đọc lại được từ artifact.

**Không** đụng Phase 2A profile, Phase 2B runtime, Interface Lock, và không giấu
giá trị nào vào code không liên quan.

### Một gate assertion đã đổi, và vì sao

`T4.3` yêu cầu `NO_DEFAULT_BUDGET=true`, và trước quyết định của người, test
`test_g43_budget_parameters_have_no_hidden_default` khẳng định gọi
`build_temporal_bundle` mà thiếu budget sẽ `TypeError`. Áp dụng seam làm
assertion đó sai. Nó được thay bằng
`test_g43_budget_parameters_have_no_silent_default`, giữ đúng bất biến mà điều
khoản gốc bảo vệ:

- `generate_video_hypotheses` — **beam thật sự** — vẫn `TypeError` khi thiếu
  budget, nên không code path bên trong nào có thể nhặt được default;
- entrypoint giải đúng về hằng số đã ghi, chứng minh bằng so sánh
  `canonical_bytes()` giữa lần gọi ngầm và lần gọi tường minh;
- giá trị sai (`beam_width=0`) vẫn `TemporalError`.

Thêm `test_g43_promoted_configuration_matches_the_human_decision` khẳng định ba
hằng số **đúng bằng** giá trị người chọn, và mỗi giá trị **nằm trong lưới T4.7
đã thật sự đo** — không giá trị nào chưa từng được sweep có thể lọt vào.

Ghi ra ở đây thay vì sửa test lặng lẽ: đây là thay đổi một assertion gate, có
chủ đích, sau khi điều kiện mà nó bảo vệ đã được thoả.

### Smoke cấu hình đã chọn

Chạy lại sweep chỉ với cấu hình đã chọn, trên đúng 25 bundle của T3.8:

```text
selected: beam_width=2  max_frames_per_step=2  order_weight=neutral
runs 25 / configs 1

hyp_total        1700   (khớp bảng §2 báo cáo calibration: 1700)
hyp_max            99   (khớp: 99)
r1_in_bound       9/9
vrank_worst        31   (khớp: 31)
vrank_mean     10.333   (khớp: 10.333)
top1 / top5     2 / 6   (khớp: 2 / 6)
bound truncated     0   (khớp: 0)
```

Mọi con số tái lập chính xác. Artifact: `runs/phase4_selected/` (untracked).

### Gate sau khi áp dụng

```text
$ PYTHONUTF8=1 python -m pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
1932 passed, 7 skipped, 408 subtests passed in 161.36s
PYTEST_EXIT=0

$ pytest tests/test_aic_search_v2_temporal.py -q       142 passed
$ ruff check backend/ scripts/ pipelines/ tests/       All checks passed!
$ ruff format --check ...                              278 files already formatted
$ git diff --check                                     exit 0
```

X6 **không đổi** sau khi áp dụng cấu hình (`sha256 0566a9c1…` giữ nguyên) — đúng
như mong đợi, vì X6 chỉ chứa record Phase 2B/3/5 chứ không chứa record Phase 4.

```text
HUMAN_APPROVED=true
PHASE4_PROMOTION_DECISION=APPROVED
PHASE4_STATUS=GO
T4_9_STATUS=PASS
```

SHA cuối cùng của nhánh được ghi ở comment `[PARALLEL-T4]` trên Draft PR #66 để
tránh commit tự tham chiếu chính nó.

## 10. Việc còn lại, không thuộc phiên này

```text
PARALLEL_T4_INTEGRATED=false
PHASE5_STARTED=false
INTEGRATION_CHECKPOINT=H2
INTEGRATION_METHOD=EXACT_ORDERED_CHERRY_PICK
```

Phase 4 **không** được tích hợp vào `phase2-plus` ở batch H1. 24 GB phải hoàn
thành `TVF.1 → TVF.6 + T7.0` và phát `H2_SHA` trước. Khi tích hợp, cherry-pick
4 commit **đúng thứ tự** `2d872bb → 7bb08af → 991dddb → d0e41c9` lên
`phase2-plus@H2_SHA`. Không merge, không rebase, không squash viết lại lịch sử.
Bất kỳ conflict nào → dừng, để người xử lý.

Điểm cần chú ý ở H2, theo thứ tự rủi ro:

1. **X6** (`tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl`) — commit
   `2d872bb` phát lại fixture này. Đây là overlap thứ ba, chưa có trong audit
   của amendment. Sau cherry-pick, chạy lại test TVF.* trên X6 mới trước khi
   tin rằng H1 vẫn xanh.
2. **`backend/aic/search_v2/__init__.py`** — Phase 4 cố tình **không** export
   `temporal`, đúng tiền lệ Phase 3 với `aggregation`. Nếu H2 muốn re-export,
   đó là việc của H2 sau khi TVF.1 đã chốt file này.
3. **`scripts/aic_searchv2_calibrate.py`** — không task TVF/T7.0 nào đụng, nên
   không phải overlap trong cửa sổ H1.

Phase 5 chưa bắt đầu và không được bắt đầu trong phiên này.
