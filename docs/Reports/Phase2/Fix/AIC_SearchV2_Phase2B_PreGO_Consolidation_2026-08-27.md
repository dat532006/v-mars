# AIC Search V2 — Phase 2B Pre-GO Consolidation — 2026-08-27

**Loại phiên:** repository consolidation + document audit + policy update.
**Không** implementation, **không** đo hiệu năng, **không** cấp Runtime GO.

```text
STABLE_BRANCH=develop
ACTIVE_DEVELOPMENT_BRANCH=phase2-plus
DEVELOP_GREEN_SHA=303ef056a5aa8b1b74074a9ec059a238b8b4327a
PHASE2_PLUS_BASE_SHA=303ef056a5aa8b1b74074a9ec059a238b8b4327a
DEVELOP_CHANGED_BY_THIS_SESSION=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
```

---

## 1. Tạo nhánh `phase2-plus`

Nhánh phát triển dài hạn cho Phase 2 trở đi, tạo từ **đúng** commit xanh của
`develop`, không rebase, không force.

```text
git ls-remote origin refs/heads/develop  -> 303ef056a5aa8b1b74074a9ec059a238b8b4327a
local develop HEAD                       -> 303ef056a5aa8b1b74074a9ec059a238b8b4327a
DEVELOP_REMOTE_MATCH_BEFORE=true

git switch -c phase2-plus 303ef05...
git push -u origin phase2-plus            (no force)

git ls-remote origin refs/heads/phase2-plus -> 303ef056a5aa8b1b74074a9ec059a238b8b4327a
PHASE2_PLUS_INITIAL_REMOTE_MATCH=true
```

Từ thời điểm này: mọi công việc Phase 2B còn lại, 2B.5, 3, 4, 5, 6, 7, 8A, 8B
đều nằm trên `phase2-plus`. **Không** tạo nhánh riêng cho từng phase, **không**
tạo nhánh riêng cho từng máy. `develop` giữ vai trò nhánh ổn định để đối chiếu.

## 2. Base xanh

Base được chọn vì nó là điểm đầu tiên mà toàn bộ cổng đều xanh sau đợt sửa
locked-artifact:

```text
CI_AT_PHASE2_PLUS_BASE=GREEN
CI_JOBS=5/5      (Lint & Type Check · Smoke Test · AIC Evidence Tree Integrity ·
                  AIC Operator UI · AIC Unit Tests)
LOCAL_FULL_TEST_BASE=1660 passed, 3 skipped, exit 0
ARTIFACT_SPEC_COUNT=4
ARTIFACT_SPEC_PASS_COUNT=4     (sha256 + byte_count + Git blob, cả ba)
```

## 3. Kiểm kê 12 report untracked

12 file untracked ở gốc `docs/Reports/` tại thời điểm bắt đầu phiên. Mỗi file
đã được **đọc nội dung thật**, không phân loại theo tên.

| # | Đường dẫn gốc | Chủ đề | Ngày | Bytes | SHA-256 (12 ký tự đầu) |
|---:|---|---|---|---:|---|
| 1 | `docs/Reports/AIC_UI_CLI_Round1_Operational_Audit_2026-08-20.md` | Audit vận hành UI ↔ CLI trước vòng thi | 2026-08-20 | 76 546 | `ca9782b3a095` |
| 2 | `docs/Reports/AIC_BTC_Round1_Postmortem_2026-08-21.md` | Postmortem đêm thi Round 1 | 2026-08-21 | 53 548 | `de303921dd30` |
| 3 | `docs/Reports/AIC_BTC_Round1_Query_Forensics_2026-08-21.csv` | Phụ lục dữ liệu 25 câu của #2 | 2026-08-21 | 21 536 | `cfc739bfb9f8` |
| 4 | `docs/Reports/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json` | Bộ case hồi quy rút từ đêm thi | 2026-08-21 | 13 733 | `0295ac6d29d5` |
| 5 | `docs/Reports/AIC_CLI_E2E_Acceptance_2026-08-21.md` | Nghiệm thu tuyến CLI gói thử nghiệm 24 câu | 2026-08-21 | 22 201 | `86332e85583d` |
| 6 | `docs/Reports/AIC_LaneA_PreT32_Review_Fixes_2026-08-23.md` | Review findings Làn A trước T3.2 | 2026-08-23 | 14 358 | `7f2659c17192` |
| 7 | `docs/Reports/AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md` | Research & Architecture v1.1 | 2026-08-24 | 50 998 | `4754b091fbea` |
| 8 | `docs/Reports/AIC_SearchV2_Implementation_Plan_Independent_Review_2026-08-24.md` | Independent pre-implementation review | 2026-08-24 | 32 811 | `2b40c676ad6d` |
| 9 | `docs/Reports/R1_NEW.txt` | 25 query BTC Round 1 năm nay | — | 10 498 | `b2bf798167b4` |
| 10 | `docs/Reports/R1_OLD.txt` | 23 query R1 lịch sử | — | 9 096 | `aa8fe36f1ced` |
| 11 | `docs/Reports/R2_OLD.txt` | 29 query R2 lịch sử | — | 11 187 | `0687d9a61166` |
| 12 | `docs/Reports/R3_OLD.txt` | 35 query R3 lịch sử | — | 9 788 | `f569b64335e0` |

## 4. Phân loại

So khớp bằng **SHA-256 toàn repo** (`git ls-files` × `sha256sum`), không chỉ so
tên file.

| # | Phân loại | Category | Xử lý |
|---:|---|---|---|
| 1 | `UNIQUE_REQUIRED` | `ROUND1` | tracked vào `Round1/` |
| 2 | `UNIQUE_REQUIRED` | `ROUND1` | tracked vào `Round1/` |
| 3 | `UNIQUE_REQUIRED` | `ROUND1` | tracked vào `Round1/` |
| 4 | `UNIQUE_REQUIRED` | `ROUND1` | tracked vào `Round1/` |
| 5 | `UNIQUE_REQUIRED` | `ROUND1` | tracked vào `Round1/` |
| 6 | `UNIQUE_REQUIRED` | `ROUND1` | tracked vào `Round1/` |
| 7 | `UNIQUE_REQUIRED` | `PHASE0_REVIEW` | tracked vào `Phase0/Review/` |
| 8 | `UNIQUE_REQUIRED` | `PHASE0_REVIEW` | tracked vào `Phase0/Review/` |
| 9 | `SUPERSEDED_BUT_USEFUL_HISTORY` | `PROJECT_LEVEL` | tracked vào `docs/Competition/btc_queries_2026/` |
| 10 | `EXACT_DUPLICATE_OF_TRACKED` | `PROJECT_LEVEL` | **để nguyên, không xoá** |
| 11 | `EXACT_DUPLICATE_OF_TRACKED` | `PROJECT_LEVEL` | **để nguyên, không xoá** |
| 12 | `EXACT_DUPLICATE_OF_TRACKED` | `PROJECT_LEVEL` | **để nguyên, không xoá** |

```text
REPORT_UNIQUE_REQUIRED_COUNT=8
REPORT_SUPERSEDED_USEFUL_COUNT=1
REPORT_EXACT_DUPLICATE_COUNT=3
REPORT_INCOMPLETE_TEMP_COUNT=0
REPORT_UNKNOWN_COUNT=0
REPORTS_INTEGRATED_COUNT=9
REPORTS_LEFT_UNTOUCHED_COUNT=3
REPORTS_DELETED_COUNT=0
```

### 4.1 Ba file trùng byte tuyệt đối

`R1_OLD.txt`, `R2_OLD.txt`, `R3_OLD.txt` **trùng SHA-256 từng byte** với ba file
đã tracked:

| File untracked | SHA-256 | Trùng với file đã tracked |
|---|---|---|
| `docs/Reports/R1_OLD.txt` | `aa8fe36f1ced87a2…` | `docs/Competition/btc_queries_2025/R1.txt` |
| `docs/Reports/R2_OLD.txt` | `0687d9a611664ca5…` | `docs/Competition/btc_queries_2025/R2.txt` |
| `docs/Reports/R3_OLD.txt` | `f569b64335e0d997…` | `docs/Competition/btc_queries_2025/R3.txt` |

Theo yêu cầu: **không tự động xoá**. Ba file vẫn nằm nguyên tại `docs/Reports/`,
vẫn untracked. Việc xoá bản trùng là quyết định của người, không phải của phiên
này.

### 4.2 Vì sao `R1_NEW.txt` ra khỏi `docs/Reports/`

`R1_NEW.txt` **không** phải một báo cáo — nó là bộ 25 query BTC Round 1 năm nay,
tức **dữ liệu nguồn**. Ba file anh em của nó (`R1_OLD/R2_OLD/R3_OLD`) đã có nhà
chính thức trong repo là `docs/Competition/btc_queries_2025/`, nên `R1_NEW.txt`
được đặt vào `docs/Competition/btc_queries_2026/R1_NEW.txt` cho nhất quán.

Đây là chỗ **duy nhất** phiên này đặt file ra ngoài cấu trúc `docs/Reports/` đã
được yêu cầu, và lý do là để khớp quy ước sẵn có của repo thay vì tạo quy ước
thứ hai. Ghi rõ ở đây để người review bác được nếu không đồng ý.

Nội dung `R1_NEW.txt` không trùng byte với bất kỳ file tracked nào. Từng query
riêng lẻ có tồn tại trong `data/eval/benchmark_r1.jsonl` và các fixture
`docs/Plans/`, nhưng **dạng gộp nguyên văn** thì chỉ có ở file này — và bốn
authority packet của Phase 1B/1C gọi nó **đích danh** là nguồn Tier A
(`CURRENT-YEAR CORE`). Vì vậy nó cần được giữ lại và track.

### 4.3 Xác minh sau khi di chuyển

SHA-256 của cả 9 file sau khi `mv` **giống hệt** trước khi `mv`. `core.autocrlf`
= `false`, nên blob Git bằng đúng byte trên đĩa, không có chuyển đổi CRLF.

Chín đường dẫn đích được khai báo tường minh trong `.gitattributes` bằng
`-text -whitespace`. Đây là cùng quy ước repo đã dùng cho artifact cần giữ
nguyên byte: không đổi CRLF của bốn file nguồn, không xoá Markdown hard break
có chủ ý, và vẫn cho phép `git diff --check` kiểm các file còn lại. SHA-256 và
byte count của cả 9 file sau khai báo này vẫn đúng như bảng §3.

## 5. Báo cáo đã đưa vào chỉ mục

| Đích | File |
|---|---|
| `docs/Reports/Round1/` | `AIC_UI_CLI_Round1_Operational_Audit_2026-08-20.md` |
| `docs/Reports/Round1/` | `AIC_BTC_Round1_Postmortem_2026-08-21.md` |
| `docs/Reports/Round1/` | `AIC_BTC_Round1_Query_Forensics_2026-08-21.csv` |
| `docs/Reports/Round1/` | `AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json` |
| `docs/Reports/Round1/` | `AIC_CLI_E2E_Acceptance_2026-08-21.md` |
| `docs/Reports/Round1/` | `AIC_LaneA_PreT32_Review_Fixes_2026-08-23.md` |
| `docs/Reports/Phase0/Review/` | `AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md` |
| `docs/Reports/Phase0/Review/` | `AIC_SearchV2_Implementation_Plan_Independent_Review_2026-08-24.md` |
| `docs/Competition/btc_queries_2026/` | `R1_NEW.txt` |

Chỉ mục đã cập nhật: `docs/Reports/README.md`, `docs/Reports/Round1/README.md`,
`docs/Reports/Phase0/README.md`, `docs/Reports/Phase2/README.md`. Thân bài các
báo cáo lịch sử **không bị sửa** — đúng quy tắc 2 của `docs/Reports/README.md`.

Hai ghi chú khi xếp chỗ:

- **#6** là bản đối xứng Làn A của `AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md`
  vốn đã tracked. Thiếu nó thì cặp Làn A/Làn B khuyết một nửa.
- **#8** chính là nguồn gốc của
  `docs/Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md` đã tracked
  — nó giải thích vì sao master plan gốc bị xếp `MATERIAL REVISION`. Thiếu nó thì
  plan REVIEWED mất phần provenance.

## 6. Báo cáo cố ý để nguyên

`R1_OLD.txt`, `R2_OLD.txt`, `R3_OLD.txt` — trùng byte với file đã tracked (§4.1).
Không xoá, không di chuyển, không track. Vẫn untracked tại `docs/Reports/`.

Ngoài phạm vi phiên này và **không** bị đụng tới: hai file tracked cố ý dirty
`runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl`.

Đối chiếu với bằng chứng trước phiên trong
`docs/Reports/AIC_Canonical_Main_Consolidation_2026-08-27.md`:

```text
runs/d1/manifest.jsonl  SHA256_BEFORE=886445018c24638e346a945e01f841d4761c601d859d8547223432eb0f8addd3
runs/d1/manifest.jsonl  SHA256_AFTER =886445018c24638e346a945e01f841d4761c601d859d8547223432eb0f8addd3
runs/d1/queries.jsonl   SHA256_BEFORE=445c507af5c5224432b99e3f58e4abfa0e35793bdcbb86e69937579998217f4b
runs/d1/queries.jsonl   SHA256_AFTER =445c507af5c5224432b99e3f58e4abfa0e35793bdcbb86e69937579998217f4b
RUNS_D1_FILES_TO_TASK_INDEX_COUNT=0
RUNS_D1_FILES_TOUCHED=false
```

## 7. Audit commit orphan `33a49c5d`

```text
ORPHAN_COMMIT=33a49c5d3d256631f0bb4508f116d5d6074c71a5
ORPHAN_PARENT=e3ca9e76abf27fcffd54bb1ae11344c7b22924ad
MERGE_BASE_WITH_PHASE2_PLUS=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
IS_ANCESTOR_OF_PHASE2_PLUS=false
```

Nội dung: **docs-only**, đúng **một file**, **một hunk**, `+5 / -1`.

```text
M  docs/Reports/AIC_SearchV2_Phase2B_Latency_Governance_Remeasurement_2026-08-27.md
```

Patch:

```diff
-PRIMARY_V2_AFTER=<recorded at session end>
+PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
+PRIMARY_V2_BEFORE_EQUALS_AFTER=true
+PRIMARY_SCAN_STDERR_CLEAN_AFTER=true
+PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
+PRIMARY_SCAN_RECORD_COUNT_AFTER=9216
```

## 8. Phân loại nội dung `33a49c5d`

Đối chiếu từng dòng với `phase2-plus` hiện tại, §18 "Primary safety" của
`docs/Reports/Phase2/Implement/AIC_SearchV2_Phase2B_Latency_Governance_Remeasurement_2026-08-27.md`:

| Dòng trong orphan | Trạng thái trong `phase2-plus` | Phân loại |
|---|---|---|
| `PRIMARY_V2_AFTER=c4b2b760…` | có, **cùng giá trị** | `ALREADY_PRESENT` |
| `PRIMARY_V2_BEFORE_EQUALS_AFTER=true` | có, cùng giá trị | `ALREADY_PRESENT` |
| `PRIMARY_SCAN_STDERR_CLEAN_AFTER=true` | có dưới tên `PRIMARY_GIT_STDERR_AFTER_BYTES=0` | `ALREADY_PRESENT` |
| `PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0` | có dưới tên `PRIMARY_RACY_COUNT_AFTER=0` | `ALREADY_PRESENT` |
| `PRIMARY_SCAN_RECORD_COUNT_AFTER=9216` | có dưới tên `PRIMARY_RECORD_COUNT_AFTER=9216` | `ALREADY_PRESENT` |
| xoá `<recorded at session end>` | đã được thay bằng giá trị thật | `ALREADY_PRESENT` |

```text
ORPHAN_ALREADY_PRESENT_HUNK_COUNT=1
ORPHAN_OBSOLETE_HUNK_COUNT=0
ORPHAN_USEFUL_DOC_HUNK_COUNT=0
ORPHAN_USEFUL_CODE_HUNK_COUNT=0
ORPHAN_USEFUL_TEST_HUNK_COUNT=0
ORPHAN_UNKNOWN_HUNK_COUNT=0
ORPHAN_COMMIT_INTEGRATION_REQUIRED=false
ORPHAN_COMMIT_CHERRY_PICKED=false
```

Toàn bộ sự thật mà `33a49c5d` ghi lại **đã có sẵn** trong `phase2-plus`, cùng giá
trị, chỉ khác tên biến (bản hiện hành dùng bộ tên `PRIMARY_*_AFTER` ngắn hơn).
Không có gì để port. Không cherry-pick, không tạo nhánh.

### 8.1 Phát hiện kèm theo — CẦN NGƯỜI QUYẾT, KHÔNG XỬ LÝ Ở PHIÊN NÀY

Khi truy `ORPHAN_PARENT` để đối chiếu, phát hiện commit cha `e3ca9e7` chứa **hai
tài liệu chưa bao giờ vào lịch sử canonical**:

| File | Kích thước | Trạng thái |
|---|---:|---|
| `AIC_SearchV2_Phase2B_Latency_Governance_Remeasurement_2026-08-27.md` (bản của nhánh orphan) | 22 342 B | **khác hẳn** bản canonical 10 608 B — trùng tên file nhưng là tài liệu khác |
| `AIC_SearchV2_Phase2B_Locked_Runtime_Data_Recovery_2026-08-27.md` | 228 dòng | **không tồn tại** ở bất kỳ đâu trong `phase2-plus` |

Cộng thêm 105 dòng thay đổi trong `docs/Plans/AIC_SearchV2_Working_State.md`.

Hai nhánh cùng xuất phát từ `9b651aa` và cùng viết một file **trùng tên** cho hai
mục đích khác nhau: bản orphan là *audit trần latency + recover dữ liệu khoá*;
bản canonical là *remeasurement thất bại ở semantic replay*.

Nội dung đáng chú ý nhất của bản orphan là §5 "Provenance of the 2812 ms ceiling
— evidence, not inference" và §5.1 "No absolute operator SLA exists" — chứng minh
`2812 ms` vốn là **Phase 0B OFF P95 × 1,10**, một khoản dung sai hồi quy trên
**một máy tham chiếu**, chưa bao giờ là cam kết SLA. Kết luận đó được nhắc lại
trong chính sách Accuracy-First (§2 của policy).

**Không integrate ở phiên này.** Lý do: nó nằm **ngoài** commit được yêu cầu
audit, nó là hai tài liệu dài chứ không phải một hunk, và một phần lớn nội dung
của nó (§8 blocker harness, §10 decision packet, §11 governance question, §13 GO
conditions) thuộc đúng nhóm **`OBSOLETE`** theo chính sách mới — chúng tồn tại để
bắt buộc Human Latency Governance và để chặn Phase 2B bằng con số cũ.

Đề xuất cho người quyết: mở một phiên riêng, được cấp phép, để trích **chỉ phần
provenance §5/§5.1** và tài liệu `Locked_Runtime_Data_Recovery` vào
`docs/Reports/Phase2/`, và **bỏ** phần governance đã nghỉ hưu.

Không có bất kỳ production code hay test nào trong nhánh orphan — `e3ca9e7` và
`33a49c5` đều chỉ đụng `docs/`. Vì vậy không có rủi ro mất code.

Hai commit đó đang được giữ sống bởi nhánh local
`local/search-v2-phase2b-latency-governance` (trỏ đúng `33a49c5d`). Nhánh này
**không bị xoá** ở phiên này — xoá nó là mất luôn hai tài liệu trên. Đừng dọn nó
trước khi người quyết xong.

## 9. Chính sách Accuracy-First

Ban hành: `docs/Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`

```text
SEARCH_V2_PRIMARY_PRIORITY=ACCURACY_FIRST
P95_2812MS_HARD_GATE=RETIRED
RSS_4891MIB_HARD_GATE=RETIRED
HUMAN_LATENCY_GOVERNANCE_REQUIRED=false
PERFORMANCE_REMEASUREMENT_REQUIRED_FOR_RUNTIME_GO=false
```

Quyết định của người, không suy ra từ report. Cơ sở: vòng sơ tuyển ~3 tiếng, 3
đợt nộp — vài giây/truy vấn là chi phí chấp nhận được để đổi lấy xác suất tìm
đúng cao hơn.

Không dựng trần số học mới thay thế. Số đo cũ **giữ nguyên** trong báo cáo lịch
sử như bằng chứng thời điểm.

Vẫn chặn: `CRASH`, `OUT_OF_MEMORY`, `UNBOUNDED_MEMORY_GROWTH`,
`DEADLOCK_OR_HANG`, `UNBOUNDED_QUERY_WORK`, `SYSTEM_BECOMES_UNUSABLE`, và toàn bộ
nhóm blocker về tính đúng đắn (mất clue, sai official frame identity, sai
provenance, vỡ raw fallback, authority mismatch, semantic verification fail…).

## 10. Current Working State

Ban hành: `docs/Plans/Current/CURRENT_WORKING_STATE.md` và
`docs/Plans/Current/00_START_HERE.md`.

`docs/Plans/Current/` là thư mục **mới** — trước phiên này `docs/Plans/` phẳng,
không có nơi chứa tài liệu "hiện hành" tách khỏi authority packet lịch sử. File
chi tiết cũ `docs/Plans/AIC_SearchV2_Working_State.md` **không bị xoá và thân bài
lịch sử không bị viết lại**; phiên này chỉ thêm banner 11 dòng ở đầu để trỏ tới
hai file Current và chính sách mới. `CURRENT_WORKING_STATE.md` là bản ngắn trỏ
về nó.

## 11. Chuẩn bị bàn giao máy 24 GB

Ban hành: `docs/Handoff/24GB/{README.md, NEXT_TASK.md, handoff_manifest.json}`.

```text
SHARED_DEVELOPMENT_BRANCH=phase2-plus
PARALLEL_WRITERS_ALLOWED=false
CURRENT_OWNER_MACHINE=32GB
HANDOFF_STATUS=NOT_YET_RELEASED
NEXT_TASK=WAIT_FOR_PHASE2B_5_INTERFACE_LOCK
```

Máy 24 GB **chưa** được cấp phép bắt đầu Phase 7/8A/8B hay verifier framework;
các hạng mục đó chỉ ghi để định hướng. Trình tự bắt buộc: Phase 2B Final
Functional Review → Runtime GO → Phase 2B.5 Interface Lock → chia làn theo máy.

## 12. Quy tắc an toàn khi sửa đường dẫn hàng loạt

Ngày 2026-08-27, một pass cập nhật đường dẫn báo cáo đã sửa nhầm ba manifest
authority trong `docs/Plans/`, làm gãy 43 test. Quy tắc nay là bắt buộc:

Trước **mọi** lần sửa/rename đường dẫn hàng loạt, chạy:

```bash
grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py
```

rồi đối chiếu toàn bộ artifact bị pin với danh sách file sắp sửa, và **loại trừ**
chúng khỏi pass. Không đụng file nào có `byte_count`, `sha256` hoặc Git blob bị
ràng buộc theo hợp đồng, trừ khi chính authority đó đang được sửa đổi có chủ ý
theo một quy trình riêng.

Kết quả chạy quy tắc này ở phiên hiện tại: 4 artifact bị pin, **tất cả** nằm
trong `docs/Plans/` và **không** giao với bất kỳ file nào phiên này đụng tới.

## 13. Quy tắc test trước push

`ruff` một mình **không đủ** — đã có tiền lệ ruff xanh trong khi authority test
gãy. Trước push phải chạy đủ ba lệnh:

```bash
ruff check backend/ scripts/ pipelines/ tests/
```

```bash
ruff format --check backend/ scripts/ pipelines/ tests/
```

```bash
PYTHONUTF8=1 pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
```

Và kiểm cả bốn `ARTIFACT_SPECS` trên đủ ba chiều: SHA-256, `byte_count`, Git blob.

### 13.1 `PYTHONUTF8=1` là bắt buộc trên Windows

Phiên này chạy bộ test lần đầu **thiếu** `PYTHONUTF8=1` và nhận `2 failed`:

```text
FAILED tests/test_aic_ocr_gate_labels.py::GateLabelTests::test_q3_authority_cannot_be_used_by_another_query
FAILED tests/test_aic_ocr_gate_labels.py::GateLabelTests::test_scoped_authority_cannot_authorise_a_token_or_ocr_window_basis
UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d ... (encodings/cp1252.py)
```

Nguyên nhân: `Path.read_text()` không truyền `encoding`, nên Python lấy locale
mặc định của Windows là `cp1252` và vỡ khi gặp query tiếng Việt UTF-8. Chạy lại
đúng file đó với `PYTHONUTF8=1` cho **56 passed**.

Đây là **lỗi môi trường, không phải regression**: phiên này không sửa dòng nào
trong `tests/`, `backend/`, `scripts/`, `pipelines/`
(`git diff --cached --stat -- tests/ backend/ scripts/ pipelines/` rỗng), và
`git diff 303ef05 -- tests/test_aic_ocr_gate_labels.py` cũng rỗng — file test
giống hệt base. CI chạy Ubuntu + locale UTF-8 nên không gặp.

`CLAUDE.md` đã ghi "Vietnamese I/O cần `$env:PYTHONUTF8="1"`". Nay ghi thêm vào
đúng chỗ người ta thật sự đọc trước khi push: `docs/Handoff/24GB/README.md`,
`docs/Plans/Current/00_START_HERE.md` và `handoff_manifest.json`.

**Nợ kỹ thuật (không sửa ở phiên này, cần cấp phép):** hai lời gọi
`read_text()`/`write_text()` thiếu `encoding="utf-8"` trong
`tests/test_aic_ocr_gate_labels.py` nên bộ test phụ thuộc biến môi trường. Sửa
đúng là truyền `encoding` tường minh để test xanh không cần `PYTHONUTF8`. Phiên
này bị cấm sửa test nên chỉ ghi nhận.

## 14. Kết quả kiểm tra của phiên này

```text
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS
FULL_AIC_TEST_RESULT=1660 passed, 3 skipped
FULL_AIC_TEST_EXIT_CODE=0
FULL_AIC_TEST_SUBTEST_RESULT=407 subtests passed
FULL_AIC_TEST_DURATION_SECONDS=129.96
PYTHONUTF8_REQUIRED_ON_WINDOWS=true
GIT_DIFF_CHECK=PASS
GIT_CACHED_DIFF_CHECK=PASS
ARTIFACT_SPEC_COUNT=4
ARTIFACT_SPEC_PASS_COUNT=4
ARTIFACT_SPEC_VALIDATION_PASS=true
DOC_LINK_FILES_SCANNED=17
DOC_LOCAL_LINKS_CHECKED=145
DOC_LOCAL_LINKS_MISSING=0
RECOVERY_CURRENT_COUNT=881
RECOVERY_SANITY_PASS=true
DURABLE_ARCHIVE_EXISTS=true
RUNS_D1_FILES_TOUCHED=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
```

Số test **không đổi** so với baseline — đúng như mong đợi, vì phiên này chỉ thêm
tài liệu, không thêm test và không sửa code.

Output hoàn chỉnh của lượt chạy bị gián đoạn, `b5n535fq9.output`, kết thúc bằng
`1660 passed, 3 skipped, 407 subtests passed in 158.89s`, `PYTEST_EXIT=0` và
`[exited with code 0]`. Sau khi chốt staged state, bộ 83 file tương đương được
chạy lại trong PowerShell với `PYTHONUTF8=1`; kết quả cuối là cùng count, exit 0,
129.96 giây. PowerShell phải enumerate `tests/test_aic_*.py` trước khi truyền cho
pytest; một lần truyền wildcard dạng literal chọn 0 test và exit 4 nên không
được tính là test result.

Bốn `ARTIFACT_SPECS` sau đó được kiểm độc lập từng file trên đủ SHA-256, byte
count và `HEAD:<path>` Git blob; kết quả 4/4 PASS.

`git diff --check` ban đầu nhận CRLF nguyên bản của bốn report lịch sử và hai
file `runs/d1` được bảo vệ là trailing whitespace vì repo đặt
`core.autocrlf=false`. Không sửa byte nào; thay vào đó khai báo chín import
audited và đúng hai file run bằng quy ước `.gitattributes` `-text -whitespace`
(§4.3), rồi chạy lại cả working-tree và cached diff check.

Kiểm tra recovery ở mức tối thiểu theo yêu cầu (đếm file + xác nhận archive tồn
tại), **không** làm lại independent review.

## 15. Git delivery

```text
PHASE2_PLUS_HEAD_BEFORE=303ef056a5aa8b1b74074a9ec059a238b8b4327a
CONSOLIDATION_COMMIT=SELF
COMMIT_BRANCH=phase2-plus
PUSH_COMMAND=git push origin phase2-plus
PHASE2_PLUS_PUSHED=true
POST_PUSH_LOCAL_REMOTE_EQUAL=true
DEVELOP_CHANGED=false
DEVELOP_PUSHED=false
```

`SELF` nghĩa là commit chứa chính report này; exact SHA được lấy bằng
`git rev-parse HEAD` sau commit. `PHASE2_PLUS_PUSHED=true` và equality chỉ được
coi là hợp lệ sau khi `git ls-remote origin refs/heads/phase2-plus` trả về đúng
SHA local. Không merge, không PR, không force-push.

## 16. Bước tiếp theo chính xác

```text
PHASE2B_RUNTIME_GO=false
PHASE2B_5_AUTHORIZED=false
PHASE3_AUTHORIZED=false
NEXT_ACTION=PHASE_2B_FINAL_FUNCTIONAL_REVIEW_ACCURACY_FIRST
```

Vòng review chức năng cuối cho Phase 2B, chấm theo đúng thứ tự ưu tiên
Accuracy-First. Chỉ vòng đó mới được quyền cấp Runtime GO.

**Không** phiên nào được bắt đầu Phase 2B.5 hay Phase 3 trước khi có GO.

## 17. Việc còn treo (ghi nhận, không xử lý)

1. Hai tài liệu chỉ tồn tại ở nhánh orphan `e3ca9e7` (§8.1) — cần người quyết.
2. Ba file `R*_OLD.txt` trùng byte vẫn nằm ở `docs/Reports/` (§4.1) — cần người
   quyết có xoá bản trùng không.
3. Recovery root vẫn nằm dưới `%TEMP%`; bản bảo vệ bền là archive trên `D:`.
4. Các worktree còn lại chưa dọn — housekeeping tách riêng, không thuộc phiên này.
