# Cleanup trước redesign UI — gỡ đường `CLI → /review/pin → UI pinned`

> Phiên: 2026-08-21 · nhánh `Cuong/aic-prelim-r1` · HEAD sau cleanup `feb42a9`
> Phạm vi: **chỉ dọn kiến trúc**. Không thiết kế UI mới, không dựng Round Workspace,
> không mockup 1c. Mọi con số dưới đây là output thật của lệnh đã chạy trong phiên này.

---

## 1. Baseline trước cleanup

| | |
|---|---|
| Nhánh | `Cuong/aic-prelim-r1` |
| HEAD | `4b3d929` — merge `origin/Cuong/aic-prelim-r1` (4 commit mới) vào 11 commit local |
| Upstream | `origin/Cuong/aic-prelim-r1`, **12 ahead / 0 behind** |
| Working tree | 1 file tracked dirty (`Plan32GB_5Tasks_Working_State.md`), 13 mục untracked (`.claude/`, `.review/`, 2 report, 9 thư mục `runs/`) |
| Tag off-switch đã tạo | `backup/pre-cleanup-2026-08-21` → `4b3d929` |
| Tag cũ giữ nguyên | `backup/pre-revert-2026-08-20` → `dd2fa82` |

**Phát hiện đầu tiên, quan trọng cho chiến lược git:** cả 6 commit trong danh sách
hypothesis đều nằm trong nhóm **12 commit chưa push**. Không commit nào đã publish, nên
`git revert` là an toàn về mặt lịch sử — nhưng vẫn không dùng được, vì lý do ở §2.

**Gate baseline (chạy trước khi sửa một dòng nào):**

```text
pytest                1074 passed, 1 skipped, 1 warning, 392 subtests   142.01s
frontend node --test  158 tests, 158 pass, 0 fail
tsc -b                exit 0
eslint .              exit 0
vite build            exit 0
```

---

## 2. Commit audit

Không quyết định từ hash hay từ commit message — mỗi commit đọc bằng `git show --stat`
và `git show <c> -- <path>`.

| Commit | Nội dung thực tế | Phân loại | Recommendation | Lý do |
|---|---|---|---|---|
| `4cf74c1` | Phase 0 hardening: `aic_center_audit`, `aic_collision_report`, `aic_freeze`, `--expect-ranked-sha256`, ruler vào verdict, `aic_env_check` — 11 file, **toàn bộ là `scripts/` + `tests/`** | Shared/Core | **KEEP** | Không chạm backend/frontend, không có một ký tự nào dính pin |
| `0c29bf7` | `aic_center_in_shot --suggest-only` + report giàu hơn — 2 file | Shared/Core | **KEEP** | UI-only vẫn cần `machine ≠ suggestion ≠ approval` |
| `9c03a8b` | Cổng nhóm va chạm: `aic_apply_collision_decisions` (352 dòng), `aic_freeze` từ chối duplicate, `/export` từ chối hai rank cùng frame | Shared/Core | **KEEP** | Cổng `/export` là generic, không tra registry pin |
| `efb4efd` | `backend/aic/pinned.py`, `POST /review/pin`, +36 dòng pin vào `snapshot.py`, 3 model, 2 file test | **Mixed** | **SELECTIVE_REMOVE** | `snapshot.py` đã tồn tại từ trước — `identity_digest`/`snapshot_id`/`matches_identity` là R01 binding của **mọi** ranking `/search`. Chỉ gỡ 36 dòng đuôi |
| `910a1af` | Frontend pinned — 18 file | **Mixed** | **SELECTIVE_REMOVE** | Hypothesis ghi "candidate mạnh cho SAFE_TO_REVERT nếu isolated" — **đã bác bỏ bằng `git show --stat`**: cùng commit này tạo ra `reviewFrame.ts` (302), `collision.ts` (235), `exportGate.ts`, `CollisionPanel.tsx` (242), sửa `framePick.ts`. Revert nó là xoá mô hình 3 giá trị và cổng va chạm phía UI |
| `41a4b2e` | Re-detect collision sau mỗi approval + `SlotRow.tsx` (115 dòng) + wiring | **Mixed** | **SELECTIVE_REMOVE** | Phần collision correctness và `SlotRow` giữ nguyên; chỉ bỏ điều kiện `isPinned` |
| `d4cceb7`, `b86e032`, `e4421b3`, `dd2fa82` | Docs | — | **KEEP** | Hồ sơ có ngày, không viết lại |

**Kết luận chiến lược git:** không dùng `git reset --hard`, không dùng `git revert` cho
commit nào. Ba commit là mixed và ba commit kia không cần đụng. Cleanup được thực hiện
**ở mức code**, kết quả là 3 commit mới cộng thêm.

---

## 3. Những gì đã giữ

### Retrieval — không đổi một byte

`backend/aic/service.py`, `DEFAULT_ARMS`, corpus, encoder, translation, RRF, top-100,
lineage. Không file nào trong đường retrieval nằm trong diff cleanup.

### Centering

`--suggest-only` còn nguyên (`--help` xác nhận), cùng `--max-rank` vừa merge về từ
remote. Phân biệt `machine / centerSuggested / approved` giữ nguyên trong
`reviewFrame.ts`; `exportFrameId = approved ?? machine` không đổi.

### Collision

Group-based semantics · `duplicateSlotCount` đếm **slot phí** không đếm nhóm ·
`assignCollisionGroups` · `collisionBlockedReason` · `restore_group_identity` ·
mapped-keyframe check · 5 cửa từ chối của `aic_apply_collision_decisions` · `aic_freeze`
từ chối duplicate · `/export` 422 khi hai rank cùng `(video_id, frame_id)`. **Không quay
lại naïve `used set`.**

### Official / submission

`AIC_OFFICIAL_MANIFEST` + `AIC_EXPECTED_QUERIES` + `AIC_OFFICIAL_MANIFEST_SHA256` ·
`--expect-ranked-sha256` · `aic_freeze` · provenance · validator · `upload_ready` 6 điều
kiện AND · `--debug-pack` sentinel.

### CLI — 13/13 chạy được

```text
aic_search  aic_fuse  aic_center_in_shot  aic_collision_report
aic_apply_collision_decisions  aic_apply_answers  aic_freeze
aic_pack_submission  validate_submission  aic_env_check
aic_center_audit  aic_slot_diagnostics  aic_entity_probe      -> tất cả --help OK
```

### Frontend giữ nguyên

`reviewFrame.ts` · `collision.ts` · `exportGate.ts` · `framePick.ts` · `packFile.ts` ·
`rankingStorage.ts` (v2, **không đổi schema**) · `reviewedStore.ts` ·
`components/{SlotRow,CollisionPanel,FrameReviewPanel}.tsx`.

---

## 4. Những gì đã bỏ

| Lớp | Symbol / file |
|---|---|
| API | `POST /api/aic/review/pin` |
| Backend | `backend/aic/pinned.py` — toàn bộ 284 dòng: `build_pinned`, `PinRegistry`, `PIN_REGISTRY`, `resolve_source`, `PinnedSourceError`, `PinnedQuery` |
| Backend | `snapshot.py`: `PINNED_MARKER`, `pinned_snapshot_id`, `is_pinned_snapshot` — đúng 36 dòng `efb4efd` đã thêm |
| Backend | `/export`: nhánh tra `PIN_REGISTRY` + re-hash file nguồn |
| Model | `AicPinRequest`, `AicPinnedQuery`, `AicPinnedResponse` |
| FE module | `pinnedSource.ts`, `pinnedStorage.ts`, `components/PinnedBar.tsx` |
| FE api/type | `aicPin()`, `PinArgs`, `AicPinnedResponse`, `AicPinnedQuery` |
| FE hook | state `pinnedSource`, `loadPinned`, `discardPin`, `restorePinned`, nhánh pin trong `persist`/`commit`/`reset`/`load`/`restore` |
| FE app | `runPin`, `discardPin`, `loadCenterReport`, `searchAllowed`, nhãn `Search (pinned)` |
| Storage | namespace `vmars.aic.pinned.v3.*` — **chỉ bỏ code đọc/ghi**; không viết migration, không xoá key trên trình duyệt người dùng, key cũ bị bỏ qua |
| Test | `tests/test_aic_pinned_ranking.py` (25) · khối I1–I6 trong `test_aic_service_api.py` (10) · `pinnedSource.test.ts` (6) · `pinnedStorage.test.ts` (15) |

**Một thay đổi hành vi có chủ đích.** `commit()` trong `useOperatorRanking` giờ **luôn**
gọi `assignCollisionGroups`, trước kia chỉ gọi khi đang pin. Trạng thái cũ là trạng thái
không ai xử lý được: `collisionBlockedReason` được tính cho *mọi* danh sách và sẽ chặn
export, trong khi panel giải va chạm không có group id để render. Retrieval không sinh
slot trùng nên trên đường Search đây là một vòng lặp qua mảng và không đổi gì.

---

## 5. Kiến trúc sau cleanup

```mermaid
flowchart TB
  subgraph MAIN["ĐƯỜNG CHÍNH — UI-only"]
    UI["UI /aic<br/>AicOperatorApp"]
    API["POST /api/aic/search"]
    RET["backend/aic/service.py<br/>3 arm + RRF"]
    RANK["ranking top-100<br/>useOperatorRanking"]
    REV["review layer<br/>reviewFrame · collision · exportGate"]
    EXP["POST /api/aic/export<br/>ranked CSV → ZIP → validator"]
    UI --> API --> RET --> RANK --> REV --> EXP
  end

  subgraph CLI["CLI — tool phụ, KHÔNG nằm trên đường chính"]
    C1["aic_search x3 → aic_fuse"]
    C2["aic_center_in_shot --suggest-only"]
    C3["aic_collision_report<br/>aic_apply_collision_decisions"]
    C4["aic_freeze → aic_pack_submission<br/>validate_submission"]
    C1 --> C2 --> C3 --> C4
  end

  CLI -. "diagnostic · rehearsal · recovery · cross-check" .-> MAIN

  subgraph GONE["ĐÃ GỠ 21/8"]
    G1["ranked CSV → /review/pin → pinnedStorage v3 → UI pinned"]
  end
```

Giải thích đường chính bằng đúng ba bước, **không nhắc tới CLI pin**:

```text
UI Search  →  POST /api/aic/search  →  backend retrieval  →  results
```

CLI vẫn là một chuỗi hoàn chỉnh song song, dùng để chẩn đoán, diễn tập, cứu hộ và
đối chiếu — nhưng không còn cầu nối nào bơm output của nó vào UI.

---

## 6. Files changed

```text
 backend/aic/pinned.py                            | 284 -----
 backend/aic/snapshot.py                          |  36 ---
 backend/api/aic_models.py                        |  66 ++----
 backend/api/aic_routes.py                        | 113 +------
 docs/Reports/AIC_Operator_Runbook.md             |   8 +
 docs/Reports/Plan32GB_5Tasks_Working_State.md    | 238 +++++++-
 frontend/src/aic/AicOperatorApp.tsx              | 216 ++-----
 frontend/src/aic/__tests__/pinnedSource.test.ts  |  73 -----
 frontend/src/aic/__tests__/pinnedStorage.test.ts | 263 ------
 frontend/src/aic/api.ts                          |  33 ---
 frontend/src/aic/components/PinnedBar.tsx        | 157 -----
 frontend/src/aic/pinnedSource.ts                 |  71 ----
 frontend/src/aic/pinnedStorage.ts                | 158 -----
 frontend/src/aic/reviewFrame.ts                  |  14 +-
 frontend/src/aic/types.ts                        |  32 ---
 frontend/src/aic/useOperatorRanking.ts           | 139 ++---
 tests/test_aic_pinned_ranking.py                 | 280 -----
 tests/test_aic_service_api.py                    | 278 -----
 18 files changed, 298 insertions(+), 2161 deletions(-)
```

Ba commit mới, `4b3d929..feb42a9`:

| Hash | Subject |
|---|---|
| `2696cc9` | `refactor(aic): retire the /review/pin API surface` |
| `49ce4e7` | `refactor(aic): remove the CLI-pinned review screen` |
| `feb42a9` | `docs(aic): ghi mốc cleanup và đánh dấu đường pin đã gỡ` |

**Chưa push, chưa merge.** Nhánh hiện 15 ahead / 0 behind.

Một khoản không thuộc cleanup đã bị commit kèm: `Plan32GB_5Tasks_Working_State.md` đang
dirty từ phiên trước (ghi chép vòng thử nghiệm 20–21/8). Git không tách được một phần
của cùng một file, nên nó vào commit docs và đã được nói rõ trong commit message.

---

## 7. Tests — kết quả chính xác

### Python

```text
TRƯỚC   1074 passed, 1 skipped, 1 warning, 392 subtests passed in 142.01s
SAU     1039 passed, 1 skipped, 1 warning, 392 subtests passed in 110.59s
```

Chênh **đúng 35**. Kiểm chứng số học: `test_aic_pinned_ranking.py` có 25 `def test_`,
khối I1–I6 trong `test_aic_service_api.py` có 10 → 25 + 10 = 35. **Không test nào khác
bị mất.** `subtests` và `skipped` không đổi.

Nhóm cổng an toàn chạy riêng:

```text
pytest tests/test_aic_service_api.py tests/test_aic_collision_report.py
       tests/test_aic_apply_collision_decisions.py tests/test_aic_freeze.py
       tests/test_aic_center_in_shot.py tests/test_aic_center_audit.py
       tests/test_aic_pack_submission.py tests/test_aic_validate_prequal.py
-> 226 passed in 11.73s
```

### Frontend

```text
TRƯỚC   tests 158 · suites 34 · pass 158 · fail 0
SAU     tests 137 · suites 30 · pass 137 · fail 0
```

Chênh **đúng 21** = `pinnedSource.test.ts` 6 + `pinnedStorage.test.ts` 15.

```text
tsc -b --force   exit 0
eslint .         exit 0
vite build       ✓ built
```

### Lint / format Python

```text
ruff check backend scripts tests   All checks passed!
ruff format --check backend/ scripts/   109 files already formatted
python -m compileall backend scripts    exit 0
git diff --check 4b3d929..HEAD          exit 0
```

---

## 8. Regression check

### Standalone Search — chạy thật trong trình duyệt

`preview_start` → `http://localhost:5173/#aic`, đọc accessibility tree:

```text
textbox "Mô tả cảnh cần tìm… (Ctrl+Enter để chạy)"
textbox "Type your own English here to skip translation entirely"
textbox "q101"                  combobox "kis" (kis/qa/trake)
textbox "3"  (RRF k)            button "Search"        <- KHÔNG phải "Search (pinned)"
checkbox x4  (arms)             button "Restore the saved review for this query id"
textbox "official: data/eval/query_manifest_btc.jsonl"
button "nothing to export — run Search first"          <- exportGate còn nguyên
```

**Không có** PinnedBar, không có ô đường dẫn ranked CSV, không có badge `PINNED`, không
có nút Discard. Console chỉ có `ERR_CONNECTION_REFUSED` (API 8010 không chạy trong lần
kiểm này) và một cảnh báo React có sẵn từ trước — xem §9.

### Route table thật

```text
GET  /api/aic/config      POST /api/aic/export     GET  /api/aic/filmstrip/{video_id}
GET  /api/aic/frame/...   GET  /api/aic/health     GET  /api/aic/keyframe/{video_id}/{n}
POST /api/aic/search      GET  /api/aic/status     GET  /api/aic/videoframe/...
POST /api/aic/warmup
```

Đúng 10 route — trùng khớp bảng §9.2 của `CURRENT_SYSTEM_ARCHITECTURE.md`, và
`/review/pin` đã biến mất. **Không còn dead API.**

### Retrieval

Không file nào trên đường retrieval nằm trong diff. 226 test cổng an toàn PASS, trong
đó có toàn bộ `test_aic_service_api.py` (search + export + manifest + provenance).

### Collision

`collision.test.ts` (hình dạng q8: hai biên shot cùng trỏ vào giữa) PASS ·
`test_aic_collision_report.py` PASS · `test_aic_apply_collision_decisions.py` PASS ·
mutation → recompute PASS · duplicate gate PASS.

### Freeze / pack / validator — chạy trên artifact thật

```text
aic_freeze.py --verify runs/thunghiem_e2e_20_8/freeze_v4.json
-> OK: 6 pinned artifact(s) unchanged since freeze          exit 0

validate_submission.py --format official_zip runs/thunghiem_e2e_20_8/submission_v4.zip
-> valid, warnings [], profile official, files 24, missing_queries []   exit 0

aic_collision_report.py runs/thunghiem_e2e_20_8/reviewed_FINAL_answered.csv
                        --fail-on-collision
-> 2400 row(s): 0 duplicate slot(s) in 0 group(s) across 0 query(ies)   exit 0
```

Gói nộp của vòng thử nghiệm vẫn verify được nguyên vẹn sau cleanup.

---

## 9. Dead code còn lại — cố ý, có tên

1. **`loadMachineSlots` trong `reviewFrame.ts` không còn call site production.** Đây là
   nơi duy nhất ghi `machine`, và producer duy nhất của nó (`loadPinned`) vừa bị gỡ. Giữ
   lại, có test phủ, docstring đã ghi rõ lý do: nó là **mối nối** cho bước
   `Search → machine ranking → LOCK` của phiên sau. Xoá rồi dựng lại là cách đánh mất
   phân biệt "máy nói gì" với "người chọn gì" — chính thứ toàn bộ mô hình 3 giá trị tồn
   tại để bảo vệ.

   Hệ quả trực tiếp, nói thẳng: **lớp review (`machine`/`suggested`/`approved`, panel va
   chạm, `SlotRow` approval strip) hiện đang ngủ** — `CollisionPanel` tự `return null`
   khi không có group, `SlotRow` tự `return null` khi slot không có `machine`. Không có
   UI nào chết hiển thị ra màn hình; nhưng cũng không có gì đánh thức chúng cho tới khi
   LOCK được nối vào.

2. **`AicExportQuery.source` / `source_sha256`** còn trong request model, **không code
   nào đọc**. Giữ làm ô lineage cho workspace — `scripts/aic_import_btc_package.py` đã
   ghi đúng hai tên này cho file đề BTC. Docstring đã sửa để không còn mô tả đường pin
   đã chết. Không đổi wire contract của `/export`.

3. **`ranking.loadSuggestions`** trong hook không còn caller (UI nạp `center_report.json`
   nằm trong PinnedBar đã gỡ). Giữ vì nó là wrapper mỏng của `applyCenterSuggestions` —
   phần Task 2 yêu cầu giữ.

4. **`runs/r1_impl_gate_19_8/pin_parity_gate.py`** còn tham chiếu `/review/pin`. Là
   artifact diễn tập **untracked**, không phải code repo. Giữ làm hồ sơ.

### Vấn đề có sẵn từ trước — không sửa trong phiên này

- **Prettier lệch style trên 60 file** (20 trong `src/aic/`), trong đó có file tôi không
  chạm (`exportGate.ts`, `packFile.ts`). CI chỉ chạy `eslint`, và `eslint` exit 0.
- **Cảnh báo React dev "value prop without onChange"**. Đã quét tĩnh toàn bộ
  `frontend/src/**/*.tsx`: không element `<input>`/`<select>`/`<textarea>` nào có `value=`
  mà thiếu `onChange`/`readOnly`. Nguồn là prop spread hoặc thư viện bên thứ ba. Diff
  cleanup chỉ *xoá* một component (component đó **có** `onChange`) và thêm một `<span>`.
- **Line ending trong working tree lệch** trên 4 file (`git` báo "LF will be replaced by
  CRLF"). Blob đã commit là LF ở cả hai phía nên **diff không bị ảnh hưởng**
  (`git diff --stat` chỉ hiện thay đổi thật, không rewrite cả file); `.gitattributes`
  không phủ `backend/`, `frontend/`, `tests/`, `docs/`. Tự lành ở lần checkout sau.

---

## 10. Readiness

```text
CLEANUP COMPLETE
READY FOR UI-ONLY REDESIGN = YES
```

Tự kiểm 12 câu:

| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Có vô tình revert shared hardening không? | Không. `4cf74c1`, `0c29bf7`, `9c03a8b` không nằm trong diff |
| 2 | Có vô tình xoá collision correctness không? | Không. `collision.ts`, `aic_collision_report.py`, `aic_apply_collision_decisions.py`, cổng `/export` và `aic_freeze` đều còn; 226 test cổng PASS |
| 3 | `--suggest-only` còn không? | Còn, `--help` xác nhận |
| 4 | Standalone Search còn chạy không? | Còn — đọc tree trong trình duyệt thật, §8 |
| 5 | CLI scripts còn hoạt động không? | 13/13 `--help` OK |
| 6 | official/provenance/freeze/validator còn cùng semantics? | Còn — `freeze --verify` 6/6, validator `valid` trên ZIP thật |
| 7 | Có dead pinned imports không? | Không. Grep toàn `frontend/src` và `backend/**/*.py` chỉ còn **một** dòng comment lịch sử trong `reviewFrame.ts` |
| 8 | Còn state model pinned trên main UI path? | Không. Chỉ còn `vmars.aic.ranking.*` v2 |
| 9 | Có đổi retrieval baseline không? | Không một file nào |
| 10 | Có redesign UI ngoài scope không? | Không. Thay đổi UI duy nhất: bỏ PinnedBar, bỏ nhãn "(pinned)", và **giữ lại** tín hiệu `images:n/m` (F1/F7) bằng một `<span>` trong dải status có sẵn — vì renderer cũ của nó nằm trong PinnedBar |
| 11 | Tests có PASS không? | Có. 1039 py + 137 fe, 0 fail, chênh đúng bằng số test pin bị xoá |
| 12 | Git diff có unrelated changes không? | Có **một**: `Plan32GB_5Tasks_Working_State.md` mang theo phần dirty từ phiên trước. Đã nói rõ trong commit message, không giấu |

Repo giờ chỉ còn **hai** state model chứ không phải ba: `vmars.aic.ranking.*` v2 phía
client, và authority phía server. Phiên sau thêm workspace là thêm vào một nền đã sạch,
không phải chồng lên hai nền cũ.

---

## 11. Ranh giới phiên sau — **không** implement trong phiên này

- Round Workspace (persistent, server authority)
- Import gói đề BTC `.txt` → danh sách câu trong UI
- Per-query Search từ trong workspace
- **Machine LOCK** — nối `loadMachineSlots` vào response của `/search`; đây là mối nối
  đã chừa sẵn ở §9.1
- UI 1c (rail, overview)
- Q&A frame binding
- TRAKE editor
- Overview / ledger
- Freeze / pack / validate trên UI

Hai thứ phiên sau **phải đọc trước khi code**: `frontend/src/aic/reviewFrame.ts`
(docstring `loadMachineSlots` ghi rõ mối nối) và mục "Cleanup 21/8/2026" trong
`Plan32GB_5Tasks_Working_State.md` (mốc rollback + bảng đã-gỡ).
