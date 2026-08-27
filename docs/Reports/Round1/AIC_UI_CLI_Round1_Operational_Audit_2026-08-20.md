# AIC — Audit vận hành UI ↔ CLI cho Round 1

> Ngày: **2026-08-20** · Nhánh `Cuong/aic-prelim-r1` · HEAD `dd2fa82`
> Loại phiên: **AUDIT + REPORT**. Không implementation, không sửa bug, không commit/push.
> Kiểm tra cuối phiên: `git status --porcelain` lọc bỏ `.claude/ .review/ runs/` ⇒ **rỗng**. `[Measured]`

---

## 0. Tóm tắt điều hành

**Hệ thống đang ở đâu.** Toàn tuyến máy (retrieval → fusion → centering → va chạm → freeze → pack → validator → ZIP) **đã chạy thật, trọn tuyến, tái lập được byte** và có cổng fail-closed ở mọi khớp nối. Lớp duyệt-bởi-người thì **hai bề mặt không cân nhau**: đường CLI đầy đủ và đã đi tới cuối; màn hình `/aic` đúng về logic nhưng thiếu hai thứ người duyệt cần để nhìn (đề bài, ảnh đủ lớn) và về cấu trúc **không thể tự mình sinh ra một bài nộp phủ hết manifest**.

**Đường chính.** `PRIMARY = CLI` — collision report → decision sheet → `aic_apply_collision_decisions.py` → `aic_apply_answers.py` → freeze → pack. Cơ sở là **cấu trúc, không phải tốc độ**: `upload_ready` đòi pack phủ mọi câu manifest `[Code: backend/api/aic_routes.py — biến upload_ready]`, trong khi `/aic` chỉ giữ đúng một query mỗi lần pin `[Code: frontend/src/aic/AicOperatorApp.tsx:335]`.

**Đường phụ.** `FALLBACK = UI /aic` ở chế độ **pinned**, dùng để soát lại một ranking CLI đã pin và cho quy mô 25–35 câu của BTC. Chặn Search là chặn cứng, đo được 0 request `/api/aic/search` suốt buổi diễn tập `[Artifact: runs/r1_rehearsal_final_19_8/uvicorn.log]`.

**Rủi ro lớn nhất — theo thứ tự:**

1. **`AIC_EXPECTED_QUERIES` mặc định = 100**, và 100 là **bộ dev nội bộ**, không phải cỡ vòng thi. Không chỉnh ba biến `AIC_OFFICIAL_*` khi BTC phát gói thì hoặc pack bị chặn oan, hoặc — nguy hiểm hơn — thước đo là file cũ. `[Code: backend/aic/official.py — load_official_config]`
2. **Trạng thái process-local**: `PIN_REGISTRY` và `DECODE_LEDGER` đều nằm trong RAM và **không persist**. Restart API giữa lúc duyệt ⇒ mọi pinned snapshot mất hiệu lực xuất bài, mọi provenance decoded bị rút. `[Code: backend/aic/pinned.py — PIN_REGISTRY · backend/aic/provenance.py:179]`
3. **F9** — ranking đã pin không hiện đề bài; đây là thứ loại UI khỏi vai trò đường chính, không phải một phiền toái giao diện.
4. **BTC chưa phát gói.** Mọi con số "official" hiện nay là thước đo diễn tập.

**Readiness — ba mức, không gộp:**

```
REHEARSAL-READY             = ĐẠT
ROUND-1 OPERATIONALLY READY = ĐẠT CÓ ĐIỀU KIỆN   (bốn điều kiện ở §13)
BTC-OFFICIAL READY          = CHƯA               (EXTERNAL-UNKNOWN)
```

**Khuyến nghị.** Giữ nguyên đường CLI làm chính, giữ UI làm soát lại; **không sửa F9 trước Round 1** trừ khi có một phiên code riêng đi qua cổng đầy đủ; đóng bốn việc nhóm MUST ở §15.

---

## 1. Phạm vi audit và nguồn evidence

Thứ tự nguồn đã áp dụng: code tại HEAD → artifact runtime → report mới nhất → `CURRENT_SYSTEM_ARCHITECTURE.md` → plan → report cũ. Chỗ mâu thuẫn ghi ở **Appendix D**, không hoà giải âm thầm.

**Code đã đọc** (không suy từ tên file): `backend/aic/{pinned,snapshot,official,provenance}.py`, `backend/api/aic_routes.py` (route `/config`, `/review/pin`, `/export`), `scripts/{aic_fuse,aic_freeze,aic_center_in_shot,aic_apply_collision_decisions,aic_env_check}.py`, và toàn bộ `frontend/src/aic/*.ts|tsx` (5008 dòng).

**Artifact đã kiểm**: `.review/r1_final_rehearsal/` (13 file), `runs/r1_rehearsal_final_19_8/` (gồm `PRE_REVIEW_SOURCE/` chmod 444, `freeze.json`, `pack/pack_verdict.json`, `zip_vs_approvals.json`, `collisions.json`, `collisions_after.json`, `drills/d1..d4`).

**Nhãn dùng trong report**: `[Code: path — symbol/line]` · `[Artifact: path]` · `[Report: path — §]` · `[Measured]` · `[Inference]` · `[External-unknown]`.

Ba nhãn trạng thái thông tin: `CURRENT REALITY` (code tại HEAD) · `REHEARSAL-ONLY` (đo trên thước đo nội bộ 81 câu) · `EXTERNAL-UNKNOWN` (phụ thuộc BTC).

---

## 2. Tổng quan kiến trúc hiện tại

```mermaid
flowchart TB
  subgraph OFF["Offline - da co san"]
    KF["BTC keyframes<br/>D:/aic_keyframes - 873 video"]
    C1["data/aic_corpus<br/>CLIP + objects"]
    C2["data/aic_corpus_so400m_reshot<br/>SigLIP2 so400m"]
  end

  subgraph CLIP["Duong CLI - AUTHORITY"]
    QP["queries_en_standalone.jsonl<br/>queries_vi_standalone.jsonl"]
    A1["arm1 - clip + use-objects + EN"]
    A2["arm2 - auto + EN"]
    A3["arm3 - auto + chunking mean + VI"]
    FU["aic_fuse --k 3 --top 100"]
    CS["aic_center_in_shot --suggest-only"]
    CO["aic_center_in_shot overwrite"]
    CR["aic_collision_report"]
    AD["aic_apply_collision_decisions"]
    AA["aic_apply_answers"]
    FZ["aic_freeze"]
    PK["aic_pack_submission"]
    VA["validate_submission --format official_zip"]
  end

  subgraph API["Backend 8010 - backend/aic_app.py"]
    PIN["POST /api/aic/review/pin<br/>khong chay retrieval"]
    EXP["POST /api/aic/export"]
    CFG["GET /api/aic/config"]
    KFR["GET /api/aic/keyframe"]
    FST["GET /api/aic/filmstrip"]
  end

  subgraph UI["Frontend 5173 - /aic - FALLBACK"]
    PB["PinnedBar - chan Search"]
    SR["SlotRow - anh 96x54"]
    CP["CollisionPanel - anh 96x64"]
    FR["FrameReviewPanel - anh lon, 1 khung"]
  end

  KF --> C1
  KF --> C2
  QP --> A1
  QP --> A2
  QP --> A3
  C1 --> A1
  C2 --> A2
  C2 --> A3
  A1 --> FU
  A2 --> FU
  A3 --> FU
  FU --> CS
  FU --> CO
  CO --> CR
  CS --> CR
  CR -->|"nguoi dien decision CSV"| AD
  AD --> AA
  AA --> FZ
  FZ --> PK
  PK --> VA

  FU -.->|"pin file, doc byte"| PIN
  CS -.->|"nap thu cong file JSON"| UI
  PIN --> UI
  UI --> EXP
  KFR --> SR
  KFR --> CP
  KFR --> FR
  FST --> FR
  CFG --> UI
```

Hai đường **không** nối vào nhau ở giữa: không có cầu nối được hỗ trợ từ trạng thái duyệt dở trên UI sang ranking CLI `[Report: .review/r1_final_rehearsal/comparison.md — "Switching surfaces mid-review"]`.

---

## 3. Kiến trúc UI hiện tại

### 3.1 Component

| File | Dòng | Vai trò |
|---|---:|---|
| `AicOperatorApp.tsx` | 1443 | màn hình `/aic`; giữ toàn bộ state cấp trang |
| `useOperatorRanking.ts` | 435 | hook sở hữu mảng slot + owner + pinnedSource |
| `reviewFrame.ts` | 302 | **mô hình 3 giá trị frame** — nơi duy nhất ghi `machine` |
| `collision.ts` | 235 | phát hiện nhóm, đếm slot phí, sinh lý do chặn |
| `exportGate.ts` | 151 | thứ tự từ chối export |
| `framePick.ts` | 131 | frame decoded → `slotsToAnswers` |
| `packFile.ts` | 253 | gói bàn giao nhiều người (C2) |
| `pinnedStorage.ts` / `rankingStorage.ts` | 158 / 133 | hai namespace localStorage tách biệt |
| `pinnedSource.ts` | 71 | cổng chặn Search |
| `components/SlotRow.tsx` | 324 | một dòng ranking + thumbnail |
| `components/CollisionPanel.tsx` | 242 | nhóm va chạm + ba action |
| `components/FrameReviewPanel.tsx` | 377 | ảnh lớn, filmstrip, neighbour |
| `components/PinnedBar.tsx` | 157 | banner nguồn pin |

Test: 9 file `__tests__/*.test.ts`, đều là pure-function test — repo **không có component test stack**, đó là lý do Phase 1-FE từng bị hoãn `[Report: CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md §N.8]`.

### 3.2 State và authority

| State | Authority | Sống qua reload trình duyệt? | Sống qua restart API? |
|---|---|---|---|
| `machine` (frame engine) | **Server**, đóng băng lúc pin `[Code: reviewFrame.ts — loadMachineSlots]` | có (trong blob v3) | có (đọc lại từ CSV khi pin lại) |
| `centerSuggestedFrameId` | file `center_report.json` do người nạp tay | có | có |
| `approvedFrameId` + `approvalSource` | **Người** — giá trị duy nhất một hành động của người được ghi | có | có |
| `frame_id` / `frame_ids` xuất | **dẫn xuất**: `approved ?? machine` `[Code: reviewFrame.ts — exportFrameId]` | — | — |
| `collisionGroupId` | client tính lại từ identity hiện tại | có | có |
| Q&A `answers[queryId]` | client, khoá theo query id `[Code: AicOperatorApp.tsx:113]` | có | có |
| `pinnedSource` (path + sha) | **Server** tính từ byte file | có | xem dưới |
| `snapshot_id` pinned | **Server** | có | ❌ `PIN_REGISTRY` mất ⇒ export bị từ chối |
| decoded provenance | **Server** (`DECODE_LEDGER`) | — | ❌ mất, provenance bị rút |
| pack đã gom | client `reviewedStore` | có | có |

Hai dòng ❌ là **process-local có chủ đích**, không phải bug: một pinned snapshot khẳng định điều gì đó về byte của một file trên đĩa, và câu trả lời trung thực sau restart là "server này không phát token đó, pin lại đi" `[Code: backend/aic/pinned.py — PinRegistry docstring]`. Pin lại tốn ~3 s và **không chạy retrieval** `[Measured: "pinned 8100 rows across 81 queries in 3145 ms"]`.

**Search có ghi đè được ranking đã pin không? KHÔNG.** `runSearch` gọi `searchBlockedReason(ranking.pinnedSource)` **trước** mọi thứ khác `[Code: AicOperatorApp.tsx:236]`; nút vẫn bấm được nhưng click bị từ chối kèm lý do — cố ý, để một nút disabled không bị đọc thành "hỏng" `[Code: AicOperatorApp.tsx:942-949]`. Lối ra duy nhất là **Discard pinned ranking** `[Code: AicOperatorApp.tsx:383 · pinnedSource.ts — discardPinned]`. Đo độc lập ở tầng server: **0 request `/api/aic/search`** suốt buổi `[Artifact: runs/r1_rehearsal_final_19_8/uvicorn.log]`.

**Export lấy frame nào?** `slotsToAnswers` → `exportFrameId(slot)` = `approvedFrameId ?? machine.frameId`, fallback `slot.frame_id` cho slot chưa từng pin `[Code: framePick.ts + reviewFrame.ts]`. Frame engine **không bao giờ** đi thẳng vào payload nếu người đã duyệt.

**Va chạm chưa giải bị chặn ở đâu? Hai lớp độc lập.**

- Client: `exportBlockedReason` đặt `collisionBlocked` **trước** cả kiểm Q&A và manifest `[Code: exportGate.ts]`; `canFreeze` = `collisionBlockedReason === ""` `[Code: collision.ts]`.
- Server: `/export` từ chối 422 khi hai rank cùng `(video_id, frame_id)` trong một query KIS/Q&A `[Code: aic_routes.py — "ranks … both answer with"]`.

Hai chi tiết đáng ghi. Client chặn **cả** trường hợp "giải bằng cách loại một dòng" — loại dòng làm số duplicate giảm nhưng vẫn phí slot, nên nó được báo là một loại chặn riêng `[Code: collision.ts — collisionBlockedReason]`. Và `duplicateSlotCount` đếm **slot phí**, không đếm nhóm: ba dòng cùng một frame phí **hai** slot.

### 3.3 Data/control flow

```mermaid
sequenceDiagram
  participant H as Nguoi
  participant U as /aic
  participant S as API 8010
  participant D as Dia

  H->>U: dan duong dan ranked CSV + query id
  U->>S: POST /api/aic/review/pin
  S->>D: doc CSV, sha256 tu byte
  S->>D: doc corpus rows lay keyframe meta
  Note over S: KHONG goi service.search
  S-->>U: queries + source_sha256 + snapshot pinned
  U->>U: runPin giu DUNG MOT query khop o query-id
  U->>U: loadMachineSlots - dong bang machine
  H->>U: nap center_report.json thu cong
  U->>U: applyCenterSuggestions - KHONG doi frame nao
  U->>U: assignCollisionGroups - dan G001 tro di
  H->>U: quyet dinh tung thanh vien nhom
  U->>U: approveOriginal / approveSuggested / approveGroupFrame
  U->>U: collisionBlockedReason phai rong
  H->>U: Add to pack roi Export
  U->>S: POST /api/aic/export
  S->>D: re-hash file nguon da pin
  Note over S: khac hash thi 422, khong ghi byte nao
  S->>D: viet ZIP ten tam, chay 2 validator + provenance
  S->>D: doi ten file theo verdict
  S-->>U: upload_ready + zip_sha256
```

**Đề bài đi từ đâu tới UI?** Chỉ từ **một** chỗ: response của `/search`, tại `setQueryEn(data.query_en)` `[Code: AicOperatorApp.tsx:291]`. `setQueryVi` chỉ được ghi khi người gõ `[Code: :857]`. `runPin` **không ghi cái nào** `[Code: :325-380]`. Đó là root cause F9 — xem §7.

### 3.4 Persistence và restart

Hai namespace **tách biệt có chủ đích** `[Code: pinnedStorage.ts docstring]`:

```
vmars.aic.ranking.<query_id>       version 2   duong search cu, khong dong toi
vmars.aic.pinned.v3.<query_id>     version 3   duong pinned
```

Blob v2 không bao giờ được phục vụ như review pinned — không phải vì version check bắt được, mà vì **nó không nằm dưới key được đọc**. Version check vẫn có, cộng thêm kiểm mọi slot phải mang `machine`; payload sửa tay bị **bỏ qua**, không migrate.

`rankingStorage` khoá theo `query_id` **nằm trong payload**, không theo ô query-id đang gõ — sửa lỗi R01 từng ghi slot của q104 dưới key q105 `[Code: rankingStorage.ts docstring]`.

**Restart API**: xem hai dòng ❌ ở §3.2.

### 3.5 Export path

Thứ tự từ chối phía client `[Code: exportGate.ts — exportBlockedReason]`:

1. `exportableCount === 0`
2. `owner === null`
3. `stale` (list thuộc query khác với form)
4. `searchDrift`
5. **`collisionBlocked`**
6. Q&A có đáp án rỗng
7. `manifestBlockedReason` — `require_complete` mà không manifest, hoặc manifest không phải official

Phía server, `/export` còn mười cửa từ chối nữa và **mọi cửa chạy trước `mkdir` đầu tiên** — một export 422 không để lại thư mục, CSV hay ZIP dở nào `[Code: aic_routes.py — comment "Everything that can reject the request runs before the first mkdir"]`.

### 3.6 Limitation hiện tại

Chi tiết ở §7. Tóm tắt: F9 (không đề bài), F8 (ảnh 96 px), một-query-một-lần, TRAKE chỉ sửa được qua filmstrip, Q&A không ràng buộc frame–đáp án, hai vùng state process-local.

---

## 4. Kiến trúc CLI hiện tại

### 4.1 Query preparation và lineage

**Đây là bất biến dễ phá nhất của cả hệ thống.**

| arm | corpus | encoder | file query | chunking |
|---|---|---|---|---|
| arm1 | `data/aic_corpus` | `clip --use-objects` | **EN standalone** | mặc định |
| arm2 | `data/aic_corpus_so400m_reshot` | `auto` | **EN standalone** | mặc định |
| arm3 | `data/aic_corpus_so400m_reshot` | `auto` | **VI standalone** | `mean` |

`[Artifact: runs/r1_rehearsal_final_19_8/run_machine.sh]` — xác minh trực tiếp từ lệnh đã chạy, không từ mô tả.

Đưa cùng ba arm một file **merged EN+VI** thì kênh lexical đổi sang tiếng Việt trên **mọi** arm: **6460/8100 dòng khác, 0/81 query giữ nguyên thứ tự** `[Code: backend/aic/pinned.py — build_pinned, thông điệp từ chối]`. Vì thế `/review/pin` **bắt buộc** `query_layout == "standalone"` và từ chối `"merged"` kèm đúng con số đó làm lý do.

### 4.2 Retrieval

| Bước | Lệnh | Vào | Ra | Mutate | Người | Cổng |
|---|---|---|---|---|---|---|
| arm1/2/3 | `aic_search.py` | `queries_*.jsonl` + corpus | `arm{1,2,3}.csv` | không | không | exit code |

`[Measured: .review/r1_final_rehearsal/timings.csv]` — 98,1 / 104,1 / 112,7 s, exit 0, RAM đỉnh 3327,5 MB.

Ba artifact tái lập **trùng byte** với baseline 18/8: `d52e6f32` / `13a1f121` / `6b6ffd4f` `[Report: Plan32GB_5Tasks_Working_State.md — checkpoint 19–20/8]`.

### 4.3 Fusion

`aic_fuse.py a.csv b.csv c.csv -o fused.csv --k 3 --top 100`. CLI mỏng trên `backend.aic.fusion` để API chạy **cùng code path**, không phải bản sao thứ hai `[Code: scripts/aic_fuse.py docstring — T1.1]`. RRF vì cosine của CLIP và cosine của SigLIP2 không cùng thang, không score-average được.

Ra: `fused.csv` = `98766f8f81dd…` `[Artifact: runs/r1_rehearsal_final_19_8/freeze.json]`, trùng byte baseline. 0,3 s.

### 4.4 Centering

**Hai chế độ, và sự khác nhau giữa chúng chính là finding F3.**

```
--suggest-only  ->  chi ghi --report, KHONG ghi ranking nao. Tu choi --out.
mac dinh        ->  ghi ranking moi (fused_centered.csv). Moi dong tu quyet dinh.
```

`[Code: scripts/aic_center_in_shot.py — add_argument("--suggest-only")]`

Chế độ ghi-đè quyết định frame cuối của một dòng **một mình nó**, trong khi tính duy nhất của `(video_id, frame_id)` là thuộc tính của **cả query** — đó là cách 44 slot trùng đi vào pack Round 1. Ba điều centering không bao giờ làm: không đụng dòng TRAKE; không đụng frame không phải keyframe mapped; không dịch quá `--max-shift` (mặc định 2 s) và không vượt biên shot.

Lưu ý bản chất: `shot_id` là **do ta suy ra** (cosine keyframe kề + khoảng thời gian), **không phải BTC phát** `[Code: aic_center_in_shot.py — .. note::]`. "Biên shot" là proxy tốt cho "chuyển cảnh", nhưng vẫn là proxy.

### 4.5 Collision review

```mermaid
flowchart LR
  F["fused.csv - machine"] --> CS["--suggest-only<br/>center_report.json"]
  F --> CO["overwrite<br/>fused_centered.csv"]
  CS --> CR["aic_collision_report"]
  CO --> CR
  CR --> SH["collision_sheet.csv<br/>collisions.json"]
  SH --> TPL["--template<br/>decisions.csv"]
  TPL -->|"NGUOI dien action + final_frame_id"| DEC["decisions_FULL.csv"]
  SH --> AD["aic_apply_collision_decisions"]
  DEC --> AD
  CO --> AD
  AD --> RF["reviewed_frames.csv"]
  AD --> LG["collision_ledger.json"]
  RF --> CHK["aic_collision_report --fail-on-collision"]
```

Đo được trên lượt 19/8 `[Artifact: runs/r1_rehearsal_final_19_8/collisions.json]`:

```
duplicate_slots       44        <- so DEM CONG, khong phai so nhom
collision_groups      43
group_size_histogram  {2: 42, 3: 1}
collision_member_rows 87
queries_affected      28
rows_with_both_images 87
```

Sau khi áp quyết định `[Artifact: .../collisions_after.json]`: `duplicate_slots 0 · collision_groups 0`.

**Ba action, không có action "auto"** `[Code: aic_apply_collision_decisions.py — ACTIONS]`:

| action | nghĩa |
|---|---|
| `keep_current` | rank này giữ frame nó đang nộp |
| `restore_group_identity` | rank này lấy lại một identity nhóm đã phủ — **thao tác duy nhất gỡ được slot phí** |
| `manual_mapped` | người chọn một keyframe mapped khác sau khi xem ảnh |

Không có "auto" là quyết định có chủ đích, không phải thiếu sót: có tồn tại phép gán đạt 0 duplicate mà vẫn giữ được move có lợi, và nó đã được đo — nhưng **ba trong sáu chiến lược đạt 0 lại vứt đi một move mà ground truth đã xác nhận là đúng**, và không cái nào có property test đủ để chọn hộ một frame chưa ai nhìn `[Code: ACTIONS docstring]`.

**Năm cổng từ chối**, tất cả trước khi ghi byte nào `[Code: aic_apply_collision_decisions.py docstring]`:

1. quyết định chỉ được đụng dòng là thành viên nhóm ⇒ `non_collision_rows_changed = 0` là số **đã chứng minh**, không phải hy vọng;
2. mọi thành viên của mọi nhóm phải được quyết — nhóm quyết dở là cách duplicate sống sót tới ZIP;
3. frame cuối phải là keyframe mapped của corpus nộp bài (**mapped-only**);
4. quyết định phải nêu frame nó **mong đợi** thấy — sheet dựng trước khi ranking đổi không áp được;
5. sau khi áp, duplicate phải **bằng 0**, nếu không **không ghi gì**.

Sự thật cấu trúc đo được lượt này: **43 nhóm / 43 STAYER — mỗi nhóm có đúng một rank chưa hề dời** `[Report: .review/r1_final_rehearsal/findings.md]`. Đây là lý do runtime khiến bản vá "used set" ngây thơ không hợp lệ: nó không thể đẩy được cái dòng **đang ngồi sẵn** trên frame chung, nên 44 chỉ xuống 24.

### 4.6 Q&A

`aic_apply_answers.py reviewed_frames.csv qa_answers.csv --query-manifest M -o reviewed_FINAL.csv`. Luật vận hành: **frame trước, đáp án sau**; frame rank 1 đổi sau khi gõ ⇒ phải xác nhận lại `[Report: AIC_Operator_Runbook.md §10.7]`.

Kiểm bằng máy chứ không bằng trí nhớ: so `(video_id, frame_id)` rank 1 của 10 câu Q&A **trước và sau** remediation ⇒ **0/10 đổi** `[Measured]`.

**Chưa có ràng buộc vĩnh viễn.** `answer_for_frame_id` là Phase 4 của plan `[Report: CLI_Pinned_..._Plan §D.1]` và chưa implement — xem L6 ở §7.

### 4.7 Freeze

```
aic_freeze.py --out freeze.json --ranked reviewed_FINAL.csv \
  --pin fused.csv --pin center_report.json --pin collision_sheet.csv \
  --pin decisions_FULL.csv --pin collision_ledger.json --pin qa_answers.csv \
  --live stages.jsonl
aic_freeze.py --verify freeze.json
```

`reviewed_final_sha256 = 72bbff1f1a77…` `[Artifact: runs/r1_rehearsal_final_19_8/freeze.json]` — 7 file pinned + 1 live, `--verify` PASS.

`--live` tồn tại vì finding F5: freeze lượt trước ghim hash của một log **append-only** mà pack và validator sau đó còn ghi thêm vào; sáng hôm sau `--verify` báo lệch trên một file không ai đụng — đúng kiểu báo động giả đắt nhất, trông y hệt bài nộp hỏng và xuất hiện vào giờ ít thời gian điều tra nhất `[Code: aic_freeze.py docstring]`. **Freeze chỉ được ghim thứ đã xong.**

### 4.8 Pack và validation

```
AIC_OFFICIAL_MANIFEST / AIC_EXPECTED_QUERIES / AIC_OFFICIAL_MANIFEST_SHA256  <- khai bao truoc
SHA=$(python -c "...json.load(freeze.json)['reviewed_final_sha256']")        <- DOC TU FREEZE
aic_pack_submission.py reviewed_FINAL.csv --manifest M --expect-ranked-sha256 "$SHA" ...
validate_submission.py pack/submission.zip --format official_zip --query-manifest M
aic_pack_submission.py ... --out-dir pack_repack ...                        <- determinism
```

`[Artifact: runs/r1_rehearsal_final_19_8/run_pack.sh]` — hash **đọc từ freeze, không gõ tay**.

Verdict `[Artifact: .../pack/pack_verdict.json]`:

```
zip_sha256        9555e089b273f0c5…
ranked_sha256     72bbff1f1a77…        (khop freeze)
manifest_queries  81   expected_queries 81   manifest_is_official true
validator_valid   true  provenance_valid true  coverage_ok true
upload_ready      true
```

Repack **trùng byte** `[Measured: stage pack_repack, 3,3 s, exit 0]`.

Kiểm cuối do phiên trước dựng: `zip_vs_approvals.py` mở chính ZIP sẽ upload và đối chiếu ledger `[Artifact: .../zip_vs_approvals.json]`:

```
files 81 · total_rows 8100 · collision_decisions_checked 87 · qa_answers_checked 10
duplicate_slots_in_zip 0 · mismatches 0
```

---

## 5. Bản đồ tích hợp và authority UI ↔ CLI

| Seam | CLI side | Backend/API | UI side | Authority | Persistence | Rủi ro |
|---|---|---|---|---|---|---|
| ranking → duyệt | `fused.csv` | `POST /review/pin` đọc byte | `loadMachineSlots` | **CLI (file)** | file trên đĩa | UI chỉ giữ 1 query/lần |
| source SHA | sha của chính file | server tự tính, **không nhận từ request** | chỉ hiển thị 12 ký tự đầu | **Server** | đĩa | file đổi sau pin ⇒ `/export` 422 |
| pinned snapshot | — | `pinned_snapshot_id`, marker `p` | mang theo tới export | **Server** | **RAM, process-local** | restart API ⇒ phải pin lại |
| đề bài | file query, người tự mở | **không truyền** | **trống** | không ai | — | **F9** |
| center suggestion | `center_report.json` | không đi qua API | người **nạp tay** từng lần | file | file | re-pin làm mất, phải chọn lại |
| nhóm va chạm | `aic_collision_report` | — | `assignCollisionGroups` | hai bên **cùng luật, cùng thứ tự G001…** | — | ID khớp nhau, đọc song song được |
| quyết định va chạm | 3 action trong CSV | `/export` chặn duplicate | 3 action trong panel | **Người** | CSV / localStorage | **không có cầu nối giữa hai bên** |
| approved frame | `final_frame_id` | — | `approvedFrameId` | **Người** | CSV / localStorage | — |
| Q&A | `qa_answers.csv` | `/export` chặn đáp án rỗng | `answers[queryId]` | **Người** | CSV / localStorage | cả hai đều thiếu ràng buộc frame–đáp án |
| TRAKE | `aic_trake.py` | `/export` chặn sai `n_events` | chỉ sửa được qua filmstrip | CLI | — | UI không có tuple editor |
| decoded frame | không có | `DECODE_LEDGER` attest lúc decode | `pickFrame` + `picked_frame_ids` | **Server** | **RAM, process-local** | restart ⇒ provenance bị rút |
| freeze | `aic_freeze.py` | không có | **không có** | **CLI** | `freeze.json` | UI không freeze được |
| export | — | `/export` | gọi API | **Server** | `runs/ui_export_*` | — |
| pack | `aic_pack_submission.py` | `/export` gọi cùng hàm submission | — | cả hai, cùng luật `official.py` | ZIP | — |
| validation | `validate_submission.py` | `/export` **import chính script đó** | hiển thị verdict | **cùng một code** | JSON | — |

**Tương đương có chủ đích**: nhóm va chạm (cùng thuật toán, cùng đánh số), ruler manifest (`backend/aic/official.py` là nơi **duy nhất** luật đó sống, để `/export` và packer CLI không drift lần nữa `[Code: official.py docstring — R5]`), và validator (route `/export` **import** `scripts/validate_submission`).

**Khác nhau có chủ đích**: đường CLI duyệt trên `fused_centered.csv` (đã nhận mọi gợi ý), đường UI duyệt trên `fused.csv` + gợi ý là metadata. Cả hai là hàm tất định của cùng hai file nên **cùng quyết định một tập identity** `[Report: comparison_design.md]`.

**UI-only, không truyền an toàn giữa máy**: blob localStorage, `reviewedStore` pack. Có `packFile.ts` để bàn giao — deterministic bytes, fail-closed khi import, không ghi đè im lặng — nhưng **chưa từng chạy thật với ba người**.

---

## 6. Tiến độ implementation hiện tại

| Capability | Planned | Implemented | Tested | Rehearsed | Default/Prod | R1 cần? | Status | Gap còn lại |
|---|:---:|:---:|:---:|:---:|:---:|:---:|---|---|
| Phase 0 hardening (packer/validator/env_check/freeze/collision report) | ✓ | ✓ | ✓ | ✓ | ✓ | có | `DONE` | — |
| `--suggest-only` (centering không ghi ranking) | ✓ | ✓ | ✓ | ✓ | cờ, mặc định tắt | có | `DONE` | mặc định vẫn là ghi-đè |
| CLI pinned ranking (`/review/pin`) | ✓ | ✓ | ✓ 81/81 exact | ✓ | ✓ | có | `DONE` | — |
| source SHA + re-check lúc export | ✓ | ✓ | ✓ | ✓ | ✓ | có | `DONE` | — |
| Mô hình 3 giá trị machine/suggested/approved | ✓ | ✓ | ✓ | ✓ | ✓ (chỉ đường pinned) | có | `DONE` | — |
| Phát hiện va chạm + nhóm hoá | ✓ | ✓ | ✓ (17 test, artifact thật) | ✓ | ✓ | có | `DONE` | — |
| Xử lý va chạm bởi người (Phase 3a) | ✓ | ✓ | ✓ | ✓ 44→0 | ✓ | có | `DONE` | — |
| Cổng cứng duplicate = 0 | ✓ | ✓ | ✓ | ✓ 4/4 drill | ✓ | có | `DONE` | — |
| Auto-resolver (Phase 3b) | ✓ | ✗ | — | — | — | **không** | `DEFERRED` | cố ý — lý do ở §4.5 |
| Q&A frame binding (`answer_for_frame_id`, Phase 4) | ✓ | ✗ | — | quy trình thủ công | — | không | `PARTIAL` | luật có trong runbook; **không có cổng máy** |
| Decoded provenance (attested per-frame) | ✓ | ✓ | ✓ | không dùng lượt này (0 dòng) | ✓ | không | `DONE_WITH_LIMITATION` | ledger process-local |
| Phân biệt mapped/decoded/synthetic | ✓ | ✓ | ✓ | ✓ (`provenance_valid`) | ✓ | có | `DONE` | — |
| Dense provenance | ✓ | một phần | — | ✗ | ✗ | không | `BLOCKED_EXTERNAL` | phụ thuộc dữ liệu ngoài |
| Multi-reviewer (C2 pack file) | ✓ | ✓ `packFile.ts` | ✓ unit | ✗ | ✓ | không | `NOT_RUN` | chưa chạy 3 người / 3 máy |
| Freeze + `--verify` + `--live` | ✓ | ✓ | ✓ (11 test) | ✓ | ✓ | có | `DONE` | — |
| Official ruler gate (3 tín hiệu) | ✓ | ✓ | ✓ | ✓ (drill d4) | ✓ | có | `DONE_WITH_LIMITATION` | mặc định 100 là bộ dev — xem L4 |
| Final pointer (`FINAL_SUBMISSION_POINTER.json`) | ✓ | ✗ trong lượt này | — | ✗ | — | nên có | `PARTIAL` | freeze nhắc tới nó, lượt 19/8 không ghi ra |
| UI redesign 1c | design direction | ✗ | — | — | — | không | design direction | 32 gap ở §11 |

---

## 7. Bug, finding, limitation và blocker còn mở

| ID | Sev | Loại | Component | Symptom | Root cause | Evidence | Ảnh hưởng lúc thi | Workaround | Fix status | Cần trước R1? |
|---|:---:|---|---|---|---|---|---|---|---|:---:|
| **F9** | **P1** | UX deficiency | UI pinned | Màn hình pin không hiện đề bài | `AicPinnedQuery` **không có trường chữ**; `setQueryEn` chỉ gọi trong nhánh search | `[Code: frontend/src/aic/types.ts — AicPinnedQuery]` `[Code: AicOperatorApp.tsx:291]` `[Artifact: _pin_probe.json]` | Nhóm va chạm: **thấp** (thành viên cách nhau <2 s cùng shot). Review tổng quát: **loại bỏ UI** | Mở file query bên cạnh — runbook §10.6 ghi là **bắt buộc** | **CHƯA SỬA** — cần đổi manifest contract + API model + UI | Không |
| **F8** | **P2** | UX deficiency | UI list + collision | Ảnh keyframe quá nhỏ để phán đoán | Kích thước compile-in | `[Code: SlotRow.tsx:169 — h-[54px] w-24]` = **96×54**; `[Code: CollisionPanel.tsx:74 — h-16 w-24]` = **96×64** | Chọn giữa hai frame cùng shot ở ~1/13 độ phân giải đĩa có (server trả 1280×720) | Contact sheet 640 px; zoom; mở ảnh tab mới | **CHƯA SỬA** | Không |
| **F8-b** | P2 | UX deficiency | CollisionPanel | Ảnh 96×64 dùng `object-cover` trên nguồn 16:9 ⇒ **bị cắt hai mép** | khung 3:2 ≠ 16:9 | `[Code: CollisionPanel.tsx:69-77]`; SlotRow 96×54 **đúng** 16:9, panel thì không | Đúng chỗ ra quyết định lại là chỗ ảnh vừa nhỏ vừa mất khung | contact sheet | CHƯA SỬA | Không |
| **F8-c** | P2 | UX deficiency | layout | Danh sách co còn ~1 dòng trên viewport thường | `flex-1` trong `h-screen`, mọi band phía trên ăn hết chiều cao | `[Code: AicOperatorApp.tsx:777,1086,1144]` `[Report: human_ui_timing.md]` | không với tới được nút `keep` / `sug` | zoom 50–67 % (runbook §10.6 đánh 🔴) | CHƯA SỬA | Không |
| **L1** | **P1** | operational limitation | UI | `/aic` **không sinh nổi** bài nộp phủ hết manifest | `runPin` giữ đúng 1 query; `upload_ready` đòi coverage đầy đủ | `[Code: AicOperatorApp.tsx:335]` `[Code: aic_routes.py — coverage_ok]` | 81 câu = 81 chu kỳ pin; riêng bộ va chạm = 28 | dùng CLI | không phải bug — kiến trúc | Không |
| **L2** | **P1** | operational limitation | API | `PIN_REGISTRY` process-local ⇒ restart API vô hiệu mọi pinned snapshot | cố ý, không persist | `[Code: pinned.py — PinRegistry docstring]` | mất review dở nếu đang duyệt trên UI | pin lại (~3 s, không chạy retrieval) | cố ý | Không, nhưng **phải có trong bảng cứu hộ** |
| **L3** | P1 | operational limitation | API | `DECODE_LEDGER` process-local ⇒ restart rút provenance decoded | `DECODE_LEDGER = DecodeLedger()` in-memory | `[Code: provenance.py:179]` | dòng decoded rớt provenance ⇒ pack không upload_ready | không dùng decoded frame; không restart giữa chừng | cố ý | Không (R1 mapped-only, 0 dòng decoded) |
| **L4** | **P1** | operational limitation | config | `AIC_EXPECTED_QUERIES` mặc định **100 = bộ dev nội bộ**, không phải cỡ vòng thi (2025 đo 25/30/35) | fallback trong `load_official_config` | `[Code: official.py]` `[Report: CURRENT_SYSTEM_ARCHITECTURE.md §16.7]` | quên chỉnh ⇒ pack bị chặn oan, hoặc đo bằng thước cũ | runbook §10.2 + `aic_env_check.py` cảnh báo | cố ý (an toàn hơn đoán) | **CÓ — MUST** |
| **L5** | P2 | operational limitation | UI | `center_report.json` **không sống sót qua lần pin mới** — phải chọn lại từ file dialog | nạp thủ công, không lưu | `[Report: comparison_design.md]` | mỗi chu kỳ pin cộng thêm một lần chọn file | — | CHƯA SỬA | Không |
| **L6** | P2 | operational limitation | UI + CLI | Q&A **không có ràng buộc máy** giữa đáp án và frame nó được viết cho | `answer_for_frame_id` là Phase 4, chưa làm | `[Code: framePick.ts — slotsToAnswers đặt cùng answerText lên mọi slot]` | đáp án cũ có thể đi cùng frame mới mà không ai bị cảnh báo | luật thủ công §10.7 + so rank-1 trước/sau **bằng máy** | `PARTIAL` | Không, nhưng **kiểm bằng máy là bắt buộc** |
| **L7** | P2 | operational limitation | UI | TRAKE: không có tuple editor. Moment 0 sửa được bằng approve; moment 2..n **chỉ sửa được qua filmstrip decoded** | `withApproval` giữ `[active, ...machine.frameIds.slice(1)]` | `[Code: reviewFrame.ts — withApproval]` `[Code: framePick.ts — pickFrame eventIndex]` | máy không có video ⇒ **không sửa được** moment sau của TRAKE trên UI | dùng `scripts/aic_trake.py` | CHƯA SỬA | Không |
| **M1** | — | **missing measurement** | — | `CLI HUMAN TIMING = NOT MEASURED` | người bàn lại cho agent điền | `[Report: human_cli_timing.md]` | so sánh UI/CLI không có nhánh CLI | không có | mở | Không — **không được ước lượng** |
| **M2** | — | missing measurement | UI | UI-5 (persistence/reload) **NOT CAPTURED** | không chụp màn hình xác nhận | `[Report: human_ui_timing.md]` | chưa chứng minh review sống qua reload **bằng runtime** (chỉ có unit test) | — | mở | Nên đóng |
| **E1** | — | **external blocker** | — | BTC chưa phát gói official | ngoài tầm | `[Report: preflight.txt]` `[External-unknown]` | mọi nhãn "official" hiện là thước đo diễn tập | — | — | — |
| **E2** | — | external blocker | dense | Dense workflow `BLOCKED_EXTERNAL` | dữ liệu ngoài | `[Report: Working_State]` | không | — | — | Không |
| **N1** | — | not run | multi-reviewer | Handoff 3 người / 3 máy `NOT_RUN` | chưa diễn tập | `packFile.ts` có code + unit test | dùng lần đầu vào đêm thi là rủi ro chưa đo | 1 người duyệt, 1 người nộp | `NOT_RUN` | Nên chạy thử 15 phút |

### Xác minh độc lập F8 và F9 từ code hiện tại

**F9 — xác nhận, root cause chính xác hơn báo cáo cũ.** Có **ba** chỗ đứt, không phải một:

1. `runs/a1_rehearsal/query_manifest.jsonl` chỉ có `{"query_id","type"}` — **manifest bản thân nó không mang chữ**;
2. `AicPinnedQuery` (cả `types.ts` lẫn `aic_models.py`) không có trường chữ — **API không có chỗ để chở**;
3. `runPin` không ghi `queryVi`/`queryEn` — **UI không có chỗ để nhận**.

Sửa được đòi đụng cả ba ⇒ **đúng là design change, không phải patch**. Kết luận cũ giữ nguyên.

**F8 — xác nhận, kèm một chi tiết bị bỏ sót.** Con số "96×64" trong báo cáo cũ là của **CollisionPanel**; **SlotRow là 96×54** `[Code: SlotRow.tsx:169]`. Quan trọng hơn: SlotRow 96×54 = **đúng 16:9**, còn CollisionPanel 96×64 = **3:2 với `object-cover`** ⇒ ảnh 16:9 bị **cắt hai mép**. Ghi thành **F8-b** ở trên. Cũng phải ghi cho công bằng: **ảnh lớn có tồn tại** — `FrameReviewPanel:152` render `w-full`, nhưng chỉ cho **một** slot đang focus và phải chờ một lượt `/api/aic/frame`, đúng cái mà người vận hành đã bác là quá chậm.

---

## 8. Luồng vận hành Round 1 thực tế

```mermaid
flowchart TB
  A["A. BTC phat goi<br/>EXTERNAL-UNKNOWN"] --> A1["chinh 3 bien AIC_OFFICIAL_*<br/>aic_env_check.py phai 0 FAIL"]
  A1 --> B["B. Retrieval - 3 arm standalone + RRF"]
  B --> B1["ghi lai sha cua fused.csv"]
  B1 --> C["C. Hau xu ly may<br/>suggest-only + overwrite + collision report"]
  C --> C1["build_collision_contact_sheet.py - BAT BUOC"]
  C1 --> D["D. Nguoi duyet va cham - CLI"]
  D --> D1{"duplicates_after = 0 VA<br/>non_collision_rows_changed = 0"}
  D1 -->|"khong"| D
  D1 -->|"co"| F["F. Q&A - frame truoc, dap an sau"]
  F --> F1["so rank-1 truoc/sau bang may"]
  F1 --> G["G. TRAKE - aic_trake.py"]
  G --> H["H. Freeze"]
  H --> H1["pack voi --expect-ranked-sha256 doc tu freeze"]
  H1 --> H2["validator official_zip"]
  H2 --> H3["repack - phai trung byte"]
  H3 --> H4["zip_vs_approvals.py"]
  H4 --> I{"I. 6 dieu kien upload_ready<br/>+ 4 kiem ngoai"}
  I -->|"thieu bat ky"| STOP["STOP - khong upload"]
  I -->|"du"| UP["Upload"]
  E["E. UI - soat lai mot ranking da pin<br/>KHONG dung de dung bai"] -.-> D
```

### A. Nhận gói official

`[External-unknown]` — BTC phát file gì, bao nhiêu câu, manifest hình dạng nào: **chưa biết**. Không suy, không bịa.

Cái **đã biết và phải làm**:

```powershell
$env:AIC_OFFICIAL_MANIFEST = "<manifest dung tu goi BTC>"
$env:AIC_EXPECTED_QUERIES  = "<so cau THAT, dem tu file>"
$env:AIC_OFFICIAL_MANIFEST_SHA256 = "<sha256 cua chinh file do>"
$env:AIC_KEYFRAME_DIR = "D:/aic_keyframes/keyframes"
$env:AIC_VIDEO_DIR    = "D:/aic_videos/videos/video"
$env:PYTHONUTF8 = "1"
.venv\Scripts\python.exe scripts\aic_env_check.py
```

Ngưỡng: **0 FAIL**. Lượt diễn tập đạt `9 ok · 4 warn · 0 fail`, trong đó **hai warn chính là hai biến official chưa đặt** `[Artifact: .review/r1_final_rehearsal/environment.txt]` — đúng hai cảnh báo phải biến mất sau bước này.

Đĩa: `runs/` còn **6,2 GB** trên C:, videos và model cache còn 242,9 GB trên D: `[Measured]`. 6,2 GB là con số cần để mắt — ZIP chỉ 50 KB, nhưng một `_pin_probe.json` đã 4,4 MB và contact sheet 8,8 MB.

### B. Retrieval

Ba arm **đúng lineage §4.1**, rồi `aic_fuse --k 3 --top 100`. Ghi lại sha của `fused.csv` ngay.

Suy giảm: nếu một arm chết, **không** tự đổi cấu hình — `DEFAULT_ARMS`, corpus, encoder, `frame_index_mode` là bất biến đã chốt. Xem §12.

### C. Hậu xử lý máy

```powershell
aic_center_in_shot.py fused.csv --manifest $M --corpus-dir $C --suggest-only --report center_report.json
aic_center_in_shot.py fused.csv --manifest $M --corpus-dir $C --out fused_centered.csv --report center_report_overwrite.json
aic_collision_report.py fused_centered.csv --machine fused.csv --center-report center_report.json --corpus-dir $C --manifest $M --json collisions.json --csv collision_sheet.csv
build_collision_contact_sheet.py --sheet collision_sheet.csv --out collision_contact_sheet.html
```

**Chưa được phép freeze ở đây.** Freeze chỉ ghim thứ đã xong; `reviewed_FINAL.csv` chưa tồn tại.

### D. Duyệt người — đường chính CLI

- **Người xem**: contact sheet — mọi nhóm, đề bài VI+EN, hai ảnh 640 px mỗi thành viên, nhãn ghi sẵn action tương ứng.
- **Người sửa**: **hai cột** `action` + `final_frame_id` trong `decisions.csv`, mở bằng Notepad — **không Excel** (Excel đổi định dạng số).
- **Artifact bị sửa**: chỉ `decisions.csv`. `fused_centered.csv` không bị đụng.

**Làm sao không bỏ sót nhóm?** Không dựa vào mắt. Cổng 2 từ chối khi còn thành viên chưa quyết, cổng 5 từ chối khi duplicate sau khi áp ≠ 0. Drill d1 chứng minh: sheet thiếu **một** dòng ⇒ `REJECTED … 1 collision row(s) left undecided` + `REJECTED … 1 duplicate slot(s) remain` ⇒ `nothing written` `[Artifact: drills/d1.log]`.

Rồi kiểm **độc lập trên chính file kết quả**:

```powershell
aic_collision_report.py reviewed_frames.csv --corpus-dir $C --manifest $M --json collisions_after.json --fail-on-collision
```

### E. Duyệt người — UI pinned / fallback

- **Pin**: dán đường dẫn ranked CSV → **Pin**. Retrieval **không** chạy.
- **Search bị chặn**: banner nêu file + hash + lối thoát; nút bấm được nhưng click bị từ chối.
- **Đề bài**: **không hiện** (F9) ⇒ **bắt buộc mở file query bên cạnh**.
- **Ảnh**: 96 px (F8) ⇒ **bắt buộc zoom 50–67 %** để với tới nút, và mở contact sheet ở tab khác.
- **Collision UX**: panel **đúng** — membership, resolved/unresolved, ba action đều chạy như thiết kế; phàn nàn là về **nhìn**, không phải về **quyết** `[Report: comparison.md]`.

Khi nào UI có ích: soát lại một ranking đã pin; xác nhận frame machine; quy mô 25–35 câu.
Khi nào không phù hợp: dựng bài nộp phủ manifest; review tổng quát 100 slot khi chưa sửa F9.

### F. Q&A

Chốt frame trước, gõ đáp án sau. Đáp án gắn theo **query id** trong UI `[Code: AicOperatorApp.tsx:113]` và theo dòng trong `qa_answers.csv` ở CLI. **Chưa có bảo vệ vĩnh viễn** (L6): phải so rank-1 trước/sau bằng máy. Đo 19/8: 0/10 đổi.

### G. TRAKE

Workflow thật: `scripts/aic_trake.py`. Tuple = `n_events` frame, **cardinality do manifest quyết**, sai số lượng ⇒ **cả query bị 0 điểm** — và `/export` chặn đúng điều đó `[Code: aic_routes.py — "TRAKE rows have … frame(s)"]`. TRAKE **được loại khỏi cổng va chạm** ở cả hai phía, vì identity của nó là cả tuple và centering không bao giờ đụng dòng TRAKE `[Code: collision.ts — holdsOneIdentity]`.

Tầm quan trọng R1: chưa có GT thật cho TRAKE `[Report: CURRENT_SYSTEM_ARCHITECTURE.md §16.1]`, mọi tham số stage-1 `UNVALIDATED`.

### H. Freeze / pack / validate

Xem §4.7–4.8. Hai luật không được phá:

- hash cho `--expect-ranked-sha256` **đọc từ `freeze.json`**, không gõ tay;
- ba biến `AIC_OFFICIAL_*` khai báo **tường minh** trước khi pack.

### I. Upload — điều kiện chính xác

**Sáu điều kiện phải đồng thời đúng** `[Code: backend/api/aic_routes.py — biến upload_ready]`:

```python
upload_ready = (
    validator_valid          # validator official cua BTC chap nhan ZIP
    and ranked_valid         # profile noi bo chat hon, tren cung nhung dong
    and provenance_ok        # moi frame la keyframe mapped, hoac server tu chung thuc da decode
    and coverage_ok          # pack phu MOI cau manifest VA manifest la official
    and manifest_is_official # path == official VA so cau == expected VA (neu co pin) sha khop
    and not debug_export
)
```

Với đường CLI, `aic_pack_submission.py` áp **cùng bộ luật** qua `backend/aic/official.py`, và verdict ghi ra `pack_verdict.json` `[Artifact: .../pack/pack_verdict.json]`.

**Cộng thêm bốn kiểm ngoài `upload_ready`** mà runbook §10.11 bắt buộc:

7. `aic_freeze.py --verify freeze.json` exit 0;
8. repack ⇒ ZIP **trùng byte**;
9. `zip_vs_approvals.py` ⇒ `mismatches = 0` và `duplicate_slots_in_zip = 0`;
10. tên file là `submission.zip` — không phải `submission_NOT_READY_DO_NOT_UPLOAD.zip` / `submission_DEBUG_DO_NOT_UPLOAD.zip` — và **không** có `DO_NOT_UPLOAD.txt` bên cạnh `[Code: official.py — submission_zip_name]`.

---

## 9. So sánh UI và CLI

**Luật timing áp cho toàn mục này.** Con số ~330 s của UI là **ước lượng tự báo của một người trên n = 3 nhóm**, trong đó hai nhóm người đó **đã giải hôm trước**, và **không tính** thời gian bị kẹt vì F8/F9 trong lúc agent điều tra. Chính tài liệu đo ghi: *"the number flatters the UI"* `[Report: human_ui_timing.md — Honest limits]`. Nhánh CLI **chưa từng được bấm giờ**. Do đó:

```
TIMING VERDICT = INSUFFICIENT TO DISTINGUISH
```

và không có dòng nào dưới đây kết luận bề mặt nào nhanh hơn.

| Tiêu chí | UI `/aic` | CLI | Bằng chứng |
|---|---|---|---|
| correctness (logic quyết định) | **tương đương** — cùng nhóm hoá, cùng 3 action, cùng cổng | **tương đương** | `[Code: collision.ts ↔ aic_collision_report.py]` |
| lineage integrity | **mạnh** — layout bắt buộc standalone, sha kiểm lại lúc export | **mạnh** — chạy chính lineage | `[Code: pinned.py]` |
| determinism | không áp dụng (không sinh ZIP một mình) | **đã chứng minh** — repack trùng byte | `[Measured]` |
| reproducibility | phụ thuộc localStorage của một máy | **đã chứng minh** — 4 artifact trùng byte baseline | `[Measured]` |
| full-manifest coverage | **KHÔNG ĐẠT** — 1 query mỗi lần pin | **ĐẠT** — 8100 dòng từ một sheet, 1,0 s | `[Code: AicOperatorApp.tsx:335]` `[Measured]` |
| tải nhận thức | ảnh 96 px, không đề bài, danh sách co 1 dòng | CSV + contact sheet 640 px có đề bài | §7, §10 |
| collision visibility | panel hiện đủ membership + resolved/unresolved | sheet hiện đủ, cộng `keyframe_image_*` | cả hai |
| collision completeness | cổng client + cổng server | 5 cổng script + kiểm độc lập | cả hai |
| auditability | `export_manifest.json` | **mạnh hơn** — `collision_ledger.json` ghi từng quyết định kèm cột `evidence` | `[Artifact: collision_ledger.json]` |
| provenance | như nhau (cùng module) | như nhau | `[Code: provenance.py]` |
| Q&A | có ô nhập, chặn rỗng | CSV, chặn rỗng | **cả hai thiếu ràng buộc frame–đáp án (L6)** |
| TRAKE | **yếu** — không tuple editor, moment 2..n cần video | `aic_trake.py` | L7 |
| decoded frame | **chỉ UI làm được** (filmstrip) | không có | `[Code: FrameReviewPanel]` |
| failure recovery | pin lại (~3 s) | chạy lại một bước | cả hai |
| restart behaviour | **yếu** — mất `PIN_REGISTRY`, mất decoded provenance | **mạnh** — mọi thứ là file | L2, L3 |
| multi-reviewer | có `packFile.ts` (chưa chạy thật) | không có cơ chế riêng | `NOT_RUN` |
| setup complexity | 2 process (uvicorn + vite) + trình duyệt | 1 venv | — |
| operational fragility | localStorage + state process-local | file trên đĩa | `[Inference]` từ §3.2 |
| error discoverability | banner + `exportBlockedReason` có thứ tự | exit code + thông điệp nêu cách sửa | cả hai tốt |
| dưới áp lực thời gian | **INSUFFICIENT EVIDENCE** | **INSUFFICIENT EVIDENCE** | M1 |
| lúc 2 giờ sáng | `[Inference]` bất lợi: F8+F9 buộc nhìn ba nguồn cùng lúc | `[Inference]` có lợi: một sheet, contact sheet có sẵn đề bài, mọi từ chối đều là exit code | **không phải** `[Measured]` |

**Kết luận.** `PRIMARY = CLI`, dựa trên **coverage** (một hàng `KHÔNG ĐẠT` cứng), **restart behaviour**, **auditability**, và hai finding UI đang mở. Không dựa trên tốc độ.

---

## 10. Human review và cognitive load

Cái buổi diễn tập thực sự đo được, không suy diễn:

- Người vận hành gặp **hai vấn đề chặn tầm nhìn trong 10 phút đầu** (F8 rồi F9), trước khi giải xong nhóm nào `[Report: human_ui_timing.md]`.
- Phản đối cách chữa từng-ảnh-một là **đúng về vận hành**: 87 dòng × một lần chuột phải không phải review, đó là nhập liệu.
- Số nguồn phải mở song song để duyệt trên UI: **ba** — trình duyệt, file query (vì F9), viewer ảnh (vì F8). Trên CLI: **hai** — sheet và contact sheet.
- Số chu kỳ pin cho bộ va chạm: **28**; cho bài 81 câu: **81**. Mỗi chu kỳ = gõ lại query id + Pin + **chọn lại `center_report.json`** (L5).

Điều cần nói cho công bằng với UI: **panel va chạm quyết định đúng**. Ba action, trạng thái `resolved` tính lại từ identity hiện tại chứ không từ "đã bấm nút chưa", và approve hai thành viên vào cùng một frame **không** được tính là đã giải `[Code: collision.ts — collisionGroups]`. Vấn đề là nhìn, không phải quyết.

---

## 11. Gap audit mockup 1c

**Vì sao 1c được chọn.** Nó là bản duy nhất trong ba mockup **đánh dấu cả hai thành viên** của một nhóm va chạm ngay trong bảng (`a3010 G001` ở dòng 1 và `m3010 G001` ở dòng 2). Đó chính xác là kiểu lỗi của 18/8: người vận hành sửa nhóm thứ nhất của q8, **bỏ sót nhóm thứ hai**, và 44 slot phí đã đi vào bài nộp. 1a và 1b chỉ chip một thành viên.

1c là **design direction**, không phải spec. Dưới đây là gap so với hành vi hệ thống **hiện tại** — đánh giá requirement, không phải implementation plan.

### 11.1 P0 — có thể sinh bài nộp sai hoặc tạo tín hiệu an toàn giả

| # | Gap | Vì sao P0 |
|---|---|---|
| 1 | **Không có ô đáp án Q&A** | Q&A ≤100 ký tự là bắt buộc; `/export` từ chối đáp án rỗng. Không nhập được thì không nộp được Q&A. |
| 2 | **Không có ràng buộc frame-trước-đáp-án-sau**, không cảnh báo khi frame rank 1 đổi sau khi gõ | L6: hệ thống hiện **không có** cổng máy cho việc này. Nếu UI mới cũng không có, luật chỉ tồn tại trong đầu người. |
| 3 | **Không có tuple editor TRAKE / không kiểm `n_events`** | Sai cardinality ⇒ **cả query 0 điểm** `[Code: aic_routes.py]`. |
| 4 | **Nút `Nộp q8` vẫn sáng khi còn `Trùng frame: 1 nhóm`** | Cổng hiện tại là **chặn cứng** ở cả client lẫn server. Nút sáng là tín hiệu an toàn giả. |
| 5 | **Thiếu đèn coverage** | `upload_ready` đòi phủ **mọi** câu manifest. `pack 4/81` đang là thông tin, không phải cổng. |
| 6 | **`Manifest chính thức ✓` là tick trần** | Ruler có **ba** tín hiệu (path, số câu, sha pin). Dự án từng dính overclaim; một tick xanh sai chỗ là cách nhanh nhất tái phạm. Phải hiện path + số câu + pin bật/tắt. |
| 7 | **Không có đèn `source_sha256` còn khớp** | `/export` re-hash file nguồn và từ chối nếu đổi. `PINNED · 98766f8f` đang là nhãn, không phải cổng. |
| 8 | **Không hiện trạng thái `debug_export`** | Debug pack **không bao giờ** upload-ready; bật mà không nổi bật thì người nộp tưởng gói hợp lệ. |
| 9 | **`Giải mã ±2s` mở đường tới frame không mapped** | R1 chạy **mapped-only**. Frame decoded chỉ hợp lệ khi `DECODE_LEDGER` chứng thực, và ledger **mất khi restart** (L3). Phải chặn hoặc đánh dấu `decoded_manual` rõ ràng. |

### 11.2 P1 — dễ gây lỗi vận hành đáng kể

| # | Gap |
|---|---|
| 10 | **Không có panel nhóm.** Chip `G001` rải rác khắp bảng; nhóm 3 thành viên nằm ở ba rank cách xa nhau (lượt này có đúng một nhóm như vậy). Nút `Xử lý` phải mở được cả nhóm cùng lúc. |
| 11 | **Thiếu action `restore_group_identity`.** Inline chỉ có `Giữ frame engine`. Đây là thao tác **duy nhất** gỡ được slot phí — thiếu nó thì nhóm không giải được. |
| 12 | **Không hiện STAYER.** Mỗi nhóm có đúng một rank chưa dời; biết nó là biết ngay ai phải nhường. |
| 13 | **Không tách số slot phí khỏi số nhóm.** Cổng đếm **slot** (44), không đếm nhóm (43). |
| 14 | **Không có "nhảy tới nhóm chưa giải tiếp theo".** 28 câu dính. |
| 15 | **`pack 4/81` không nói câu nào còn thiếu.** |
| 16 | **Không có màn tổng toàn bộ câu**: câu nào va chạm, câu nào chưa duyệt, câu nào thiếu đáp án. |
| 17 | **Mất Chia sẻ / Nhập pack.** `packFile.ts` đã tồn tại và là con đường duy nhất cho kịch bản nhiều người duyệt một người nộp. |
| 18 | **Footer có sha nguồn nhưng không có sha `reviewed_FINAL` / freeze** — đúng cái đi vào `--expect-ranked-sha256`. |
| 19 | **Không hiện `snapshot_id`.** Server từ chối export nếu snapshot phát cho query id/type khác. |
| 20 | **Không có sổ quyết định xem được.** Đường CLI có `collision_ledger.json` với cột `evidence`; không có tương đương thì hậu kiểm mù. |
| 21 | **Không có Discard pinned ranking.** Nó **đang tồn tại** trong UI hiện tại `[Code: pinnedSource.ts — discardPinned]` và là lối thoát duy nhất để bật lại Search. Bỏ nó là đi lùi. |
| 22 | **Không hiện Search đang bị chặn**; ô truy vấn trên header nếu gõ được thì phải chặn cứng khi pinned. |
| 23 | **Không có chỉ báo đã lưu / chưa lưu (dirty).** |
| 24 | **`⇧` chỉ đưa lên rank 1** — nhưng chính bảng ghi `12 do người sắp lại`, tức là cần sắp tự do. |
| 25 | **Mất phím tắt.** Với 25–35 câu × 100 slot, đây là thứ tiết kiệm nhiều nhất. |

### 11.3 P2 — usability / productivity

26. Không có slider cỡ ảnh ⇒ F8 vẫn còn ở chế độ bảng.
27. Không so được hai ảnh cạnh nhau cùng cỡ lớn.
28. `ảnh keyframe 100/100` là chỉ số tốt — nhưng cần cảnh báo to khi = 0 (lúc đó đang review mù).
29. Không có hạn nộp / đồng hồ đếm.
30. Không có ô ghi lý do cho quyết định (tương đương cột `evidence`/`reason` của ledger).
31. Mở dòng inline làm trôi vị trí cuộn.
32. Không có undo toàn cục (mới có `↺` cho dòng đã loại).

---

## 12. Failure-mode và recovery matrix

| Failure | Phát hiện thế nào | Hành vi hiện tại | Fail | Mất dữ liệu/review? | Operator cứu ra sao | Fallback |
|---|---|---|:---:|---|---|---|
| Một arm chết | exit code ≠ 0 của `aic_search.py` | dừng ngay, không sinh CSV | **closed** | không | chạy lại đúng arm đó | **không** đổi corpus/encoder — dùng baseline đã đo |
| Model chưa warm | arm chậm bất thường | vẫn chạy | open (chỉ là chậm) | không | `aic_warm_cache.py --check` trước | chạy ở bước tiền kiểm |
| Translation cache miss | NMT ~11,5 s/query trên CPU | vẫn chạy | open | không | precompute hoặc gõ EN tay | `[Report: CURRENT_SYSTEM_ARCHITECTURE.md §16.11]` |
| Query layout sai (merged) | `/review/pin` từ chối 422 nêu 6460/8100 dòng khác | không pin | **closed** | không | dựng lại file standalone | `[Code: pinned.py]` |
| Source hash sai lúc pack | `--expect-ranked-sha256` lệch | exit ≠ 0, **không ghi byte nào** | **closed** | không | đối chiếu file được pack với freeze | drill d3 `[Artifact: drills/d3.log]` |
| Fused artifact drift | so sha với baseline | không tự phát hiện | open | không | so với `PRE_REVIEW_SOURCE.json` | ghi sha ngay sau fusion |
| Center chạy sai thứ tự | — | `--suggest-only` từ chối `--out`; overwrite từ chối thiếu `--out` | **closed** một phần | không | theo runbook §10.4 | `[Code: aic_center_in_shot.py]` |
| Va chạm chưa xử hết | script từ chối | hai lý do + `nothing written` | **closed** | không | điền nốt dòng thiếu | drill d1 |
| Bỏ sót nguyên một nhóm | cổng 2 + cổng 5 | như trên | **closed** | không | như trên | bảo vệ mạnh nhất của hệ thống |
| Frame không mapped | kiểm corpus | `REJECTED … is not a mapped keyframe` | **closed** | không | chọn keyframe có thật | drill d2 `[Artifact: drills/d2.log]` |
| Đề bài không hiện (F9) | mắt người | không có tín hiệu | **open** | không | mở file query bên cạnh (runbook bắt buộc) | dùng CLI |
| Ảnh quá nhỏ (F8) | mắt người | không có tín hiệu | **open** | không | contact sheet + zoom | dùng CLI |
| Q&A stale (đáp án cũ, frame mới) | **không có cổng máy** | im lặng | **open** ⚠️ | có thể sai điểm | so rank-1 trước/sau **bằng máy** | L6 — kiểm bắt buộc |
| Decoded frame không attest | `/export` giao ledger ∩ claim | provenance bị rút, log WARN, `upload_ready` false | **closed** | không | không dùng decoded, hoặc không restart | `[Code: aic_routes.py]` |
| Synthetic frame lọt tới submission | `classify_frame` | `provenance_valid` false ⇒ không upload_ready | **closed** | không | thay bằng keyframe mapped | `[Code: provenance.py]` |
| Sai đường dẫn manifest official | so path | 422 / exit 2, nêu path + số câu | **closed** | không | trỏ đúng manifest | drill d4 |
| Sai số câu | so `expected_queries` | như trên | **closed** | không | đếm lại từ file | drill d4 (81 vs 100) |
| **Sai sha manifest** | chỉ khi đặt `AIC_OFFICIAL_MANIFEST_SHA256` | không đặt thì **không kiểm** | **open nếu không đặt** ⚠️ | có thể đo bằng thước sai | **đặt biến thứ ba** | `[Code: official.py — is_official_manifest]` |
| Media root sai | `aic_env_check.py` | WARN/FAIL trước khi chạy | **closed** | không | sửa `AIC_KEYFRAME_DIR` / `AIC_VIDEO_DIR` | — |
| Reload trình duyệt | — | review pinned khôi phục từ `vmars.aic.pinned.v3.*` | closed | **không** (unit test); **runtime chưa chụp** (M2) | Restore saved | — |
| **Restart API** | `/export` trả 422 "this server did not issue pinned snapshot" | từ chối export | **closed** | **mất review dở trên UI nếu chưa lưu** | **pin lại (~3 s)** rồi duyệt lại | L2 |
| File nguồn pinned bị thay đổi | `/export` re-hash | 422 nêu hash cũ và mới | **closed** | không | pin file hiện tại, hoặc khôi phục file cũ | L2 |
| Đĩa gần đầy | `aic_env_check.py` disk check | cảnh báo trước | closed | có thể | dọn `runs/` cũ | còn 6,2 GB trên C: |
| Packer fail | exit ≠ 0 | không ghi ZIP hợp lệ | **closed** | không | đọc `pack_verdict.json` | — |
| Validator fail | `validator_valid` false | ZIP đổi tên thành `submission_NOT_READY_DO_NOT_UPLOAD.zip` + `DO_NOT_UPLOAD.txt` | **closed** | không | đọc sentinel — nó **nêu tên cổng đã trượt** | `[Code: official.py]` |
| **Gói BTC khác giả định diễn tập** | so với runbook §10.2 | `[External-unknown]` | — | — | chỉnh 3 biến rồi chạy `aic_env_check.py`; **không sửa code** | E1 |

---

## 13. Operational readiness

Ba mức, **không gộp**.

### `REHEARSAL-READY` — **ĐẠT**

Trọn tuyến chạy thật trên thước đo nội bộ 81 câu; bốn artifact retrieval trùng byte baseline; 44 → 0 va chạm; ZIP `9555e089b273`; repack trùng byte; 4/4 drill fail-closed; `zip_vs_approvals` 0 mismatch; regression sạch (fe 158 pass · tsc/eslint/build 0 · py 1017 pass + 389 subtests · ruff check và ruff format đều sạch). `[Measured]`

### `ROUND-1 OPERATIONALLY READY` — **ĐẠT CÓ ĐIỀU KIỆN**

Đạt, với **bốn điều kiện phải đúng vào đêm thi**:

1. Ba biến `AIC_OFFICIAL_*` được đặt từ gói BTC, và `aic_env_check.py` báo **0 FAIL** với **hai warn official biến mất**;
2. Duyệt va chạm đi **đường CLI**; nếu dùng UI thì **bắt buộc** mở file query bên cạnh (F9) và zoom 50–67 % (F8-c);
3. Q&A kiểm **bằng máy** (so rank-1 trước/sau), vì không có cổng tự động (L6);
4. **Không restart API** giữa lúc duyệt trên UI; nếu lỡ thì pin lại chứ đừng cố export (L2/L3).

Bốn điều kiện này **đã nằm trong runbook §10**; audit này không thêm yêu cầu mới.

### `BTC-OFFICIAL READY` — **CHƯA**

`[External-unknown]` — BTC chưa phát manifest, chưa có số câu chính thức, chưa có sha chính thức. **Không con số nào trong tài liệu này là số official.** Mọi nhãn "official" đang trỏ tới thước đo diễn tập `runs/a1_rehearsal/query_manifest.jsonl` (81 câu, sha `5b20dda086df`).

---

## 14. Operating model đề xuất cho Round 1

### 14.1 Primary path

| Vai trò | Ai giữ |
|---|---|
| **Retrieval authority** | CLI — ba arm standalone + `aic_fuse --k 3 --top 100`. Bất biến. |
| **Primary human review** | **CLI** — collision sheet + contact sheet 640 px → `decisions.csv` → `aic_apply_collision_decisions.py` |
| **Collision review path** | CLI: ba action, năm cổng, rồi kiểm độc lập bằng `--fail-on-collision` |
| **Q&A workflow** | frame trước → `qa_answers.csv` → `aic_apply_answers.py` → **so rank-1 trước/sau bằng máy** |
| **TRAKE workflow** | `scripts/aic_trake.py`; `n_events` do manifest quyết |
| **Freeze authority** | **CLI** — `aic_freeze.py` (UI không freeze được) |
| **Pack authority** | **CLI** — `aic_pack_submission.py --expect-ranked-sha256 <đọc từ freeze>` |
| **Upload authority** | **Một người duy nhất**, sau khi sáu điều kiện `upload_ready` + bốn kiểm ngoài (§8-I) đều đúng |

### 14.2 Fallback

UI `/aic` ở chế độ pinned — soát lại một ranking CLI đã pin, xác nhận frame machine, kiểm bằng mắt một câu nghi ngờ. **Không** dùng để dựng bài nộp phủ manifest. **Không** trộn tay quyết định UI vào ranking CLI — không có cầu nối được hỗ trợ.

### 14.3 Emergency fallback

Bỏ dở review giữa chừng trên bất kỳ bề mặt nào: quay về **`PRE_REVIEW_SOURCE/`** (bản chép bất biến, chmod 444, kèm `PRE_REVIEW_SOURCE.json` ghi sha từng file) và duyệt lại bằng CLI.

Nếu cả review lẫn thời gian đều cạn: baseline fallback là `fused_centered.csv` = `ddd885e10cd1…` — **nhưng nó chứa 44 slot phí**, nên chỉ dùng khi lựa chọn còn lại là không nộp gì.

### 14.4 Upload authority

Một người. `Force_Last` — lần upload cuối là lần được chấm, nên người thứ hai bấm upload **thay thế** công của người thứ nhất `[Code: packFile.ts docstring]`. Trước khi bấm: kiểm tên file là `submission.zip` và **không** có `DO_NOT_UPLOAD.txt` bên cạnh.

---

## 15. Must Address / Can Defer / External Dependency / Missing Measurement

### MUST ADDRESS BEFORE ROUND 1

| # | Việc | Vì sao | Chi phí |
|---|---|---|---|
| M-1 | **Đặt cả ba** biến `AIC_OFFICIAL_*`, gồm cả `AIC_OFFICIAL_MANIFEST_SHA256` | Không đặt biến thứ ba thì cổng ruler **không kiểm nội dung** — file bị ghi đè tại chỗ với cùng số câu vẫn qua (§12) | 1 lệnh |
| M-2 | Chạy `aic_env_check.py` sau khi đặt; ngưỡng **0 FAIL** và **hai warn official phải biến mất** | Hai cảnh báo hiện tại đúng là hai biến chưa đặt | 30 giây |
| M-3 | Ghi **L2/L3** (restart API vô hiệu pinned snapshot + decoded provenance) vào bảng cứu hộ runbook §10.13 nếu chưa có | Đây là failure mode duy nhất **mất được review dở của người** | edit doc |
| M-4 | Giữ nguyên **kiểm Q&A bằng máy** (so rank-1 trước/sau) như một bước bắt buộc | L6: không có cổng tự động; luật chỉ sống nếu có lệnh chạy | đã có ở §10.7 |

**Không** mục nào ở đây là sửa code.

### CAN DEFER UNTIL AFTER ROUND 1

- **F9** (P1) — cần đổi manifest contract + API model + UI. Đã có workaround bắt buộc trong runbook.
- **F8 / F8-b / F8-c** (P2) — đã có contact sheet + zoom.
- **Phase 3b auto-resolver** — cố ý hoãn, lý do ở §4.5.
- **Phase 4 Q&A binding vĩnh viễn** (`answer_for_frame_id`).
- **TRAKE tuple editor trên UI** (L7).
- **Toàn bộ mockup 1c** — 32 gap ở §11 là requirement gap, không phải plan.
- **L5** — `center_report.json` không sống sót qua re-pin.

### EXTERNAL DEPENDENCY

- **E1** — BTC chưa phát gói official. Chặn `BTC-OFFICIAL READY`.
- **E2** — Dense workflow `BLOCKED_EXTERNAL`.
- Quy ước frame của scorer BTC chưa xác nhận (Q-05) `[Report: CURRENT_SYSTEM_ARCHITECTURE.md §16.4]`.
- Matcher Q&A chính thức chưa biết `[§16.6]`.
- Định dạng nộp 2026 chưa xác nhận — adapter dựa AIC 2025 Bảng A `[§16.7]`.

### MISSING MEASUREMENT

| # | Thiếu gì | Cần gì để đóng |
|---|---|---|
| M1 | **CLI human timing** | 1 người, 1 đồng hồ, `decisions_CLI_BENCH.csv` (6 dòng đã dựng sẵn), contact sheet đã có. **~5 phút.** |
| M2 | UI-5 persistence/reload **runtime** | pin → duyệt 1 nhóm → F5 → chụp màn hình. **~2 phút.** |
| M3 | Handoff 3 người / 3 máy (`packFile.ts`) | 2 máy, một lần export + import pack. **~15 phút.** |
| M4 | Thời gian setup UI (mở → `PINNED`) | chưa ghi tách riêng |

Không mục nào trong bảng này được phép biến thành ước lượng.

---

## 16. Measurement còn thiếu

Xem bảng ngay trên. Nguyên tắc giữ nguyên: **`NOT MEASURED` phải ở nguyên trạng `NOT MEASURED`.** Verdict timing tổng thể vẫn là `INSUFFICIENT TO DISTINGUISH`, và audit này không tìm thấy primary evidence nào mới để lật.

---

## 17. Kết luận cuối

Phần **máy** của hệ thống đã tới mức có thể tin: nó tất định, nó ghim hash ở mọi khớp nối, và bốn drill phá hoại đều bị chặn kín trước khi ghi byte nào.

Phần **người** thì lệch hẳn về một bên: đường CLI đầy đủ và đã đi tới ZIP cuối; màn hình `/aic` đúng về logic quyết định nhưng thiếu hai thứ để nhìn và về cấu trúc không tự sinh nổi một bài nộp.

Vì thế `PRIMARY = CLI`, và lý do là **coverage + restart behaviour + auditability**, không phải tốc độ — tốc độ chưa đo được và audit này không giả vờ ngược lại.

Rủi ro lớn nhất đêm thi **không nằm trong code**. Nó nằm ở ba biến môi trường và một cú restart nhầm lúc. Cả hai đều đã có lệnh và có dòng trong runbook; việc còn lại là làm đúng thứ tự.

Trạng thái cuối cùng, giữ nguyên nhãn:

```
REHEARSAL — NOT BTC-OFFICIAL READY
```

---

## Appendix A — Command và Artifact Map

| Bước | Lệnh | Artifact ra | Hash đã đo (diễn tập) |
|---|---|---|---|
| arm1 | `aic_search.py --queries-file queries_en_standalone.jsonl --corpus-dir data/aic_corpus --encoder clip --use-objects --top 100` | `arm1.csv` | `d52e6f32…` |
| arm2 | `… queries_en_standalone.jsonl --corpus-dir data/aic_corpus_so400m_reshot --encoder auto` | `arm2.csv` | `13a1f121…` |
| arm3 | `… queries_vi_standalone.jsonl --corpus-dir …so400m_reshot --encoder auto --query-chunking mean` | `arm3.csv` | `6b6ffd4f…` |
| fusion | `aic_fuse.py arm1 arm2 arm3 --k 3 --top 100 -o fused.csv` | `fused.csv` | `98766f8f81dd…` |
| center suggest | `aic_center_in_shot.py fused.csv --suggest-only --report center_report.json` | `center_report.json` | `266c162b1e52…` |
| center overwrite | `aic_center_in_shot.py fused.csv --out fused_centered.csv --report …` | `fused_centered.csv` | `ddd885e10cd1…` |
| collision report | `aic_collision_report.py fused_centered.csv --machine fused.csv --center-report … --json --csv` | `collisions.json` · `collision_sheet.csv` | sheet `8ca2b9a5ee42…` |
| contact sheet | `build_collision_contact_sheet.py --sheet collision_sheet.csv` | `collision_contact_sheet.html` (8,8 MB) | — |
| template | `aic_apply_collision_decisions.py --template decisions.csv` | `decisions.csv` (87 dòng) | — |
| apply | `aic_apply_collision_decisions.py --decisions … --out reviewed_frames.csv --ledger …` | `reviewed_frames.csv` · `collision_ledger.json` | ledger `d4d0ce806d7c…` |
| kiểm lại | `aic_collision_report.py reviewed_frames.csv --fail-on-collision` | `collisions_after.json` | `duplicate_slots 0` |
| Q&A | `aic_apply_answers.py reviewed_frames.csv qa_answers.csv -o reviewed_FINAL.csv` | `reviewed_FINAL.csv` | `72bbff1f1a77…` |
| prequal | `validate_submission.py reviewed_FINAL.csv --format aic_ranked_csv --prequal --strict-slots` | — | exit 0 |
| freeze | `aic_freeze.py --out freeze.json --ranked … --pin ×6 --live stages.jsonl` | `freeze.json` | `reviewed_final_sha256 = 72bbff1f1a77…` |
| verify | `aic_freeze.py --verify freeze.json` | — | exit 0 |
| pack | `aic_pack_submission.py reviewed_FINAL.csv --expect-ranked-sha256 <từ freeze>` | `pack/submission.zip` · `pack_verdict.json` | `9555e089b273…` |
| validator | `validate_submission.py pack/submission.zip --format official_zip` | — | 0 error, 0 warning |
| repack | như pack, `--out-dir pack_repack` | `pack_repack/submission.zip` | **trùng byte** |
| kiểm cuối | `zip_vs_approvals.py pack/submission.zip` | `zip_vs_approvals.json` | 0 mismatch |

**UI:**

```
uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010
npm run dev --prefix frontend            # http://localhost:5173/aic
POST /api/aic/review/pin   GET /api/aic/config   POST /api/aic/export
```

---

## Appendix B — Critical Invariants

| # | Bất biến | Được giữ bởi | Trạng thái |
|---|---|---|---|
| 1 | Lineage retrieval Round 1 không âm thầm đổi | `run_machine.sh` + `DEFAULT_ARMS` bất biến | **giữ** |
| 2 | arm1/arm2 dùng EN standalone, arm3 dùng VI standalone | `/review/pin` bắt buộc `query_layout == "standalone"` `[Code: pinned.py]` | **giữ** |
| 3 | Frame người đã duyệt không bị centering ghi đè sau review | centering là **bước riêng trước pack**, không phải cờ trong packer `[Code: aic_center_in_shot.py docstring]` | **giữ** |
| 4 | Trong permanent review model, centering là **suggestion**, không phải authority | `--suggest-only` + `applyCenterSuggestions` không đổi frame nào | **giữ** (là cờ; mặc định vẫn ghi-đè) |
| 5 | Va chạm giải ở **mức nhóm**; `used set` per-row không hợp lệ | 43 nhóm / 43 STAYER `[Measured]`; không có action "auto" | **giữ** |
| 6 | `(video_id, frame_id)` cuối không còn duplicate chưa giải | cổng 5 của script + `/export` 422 + `collisionBlockedReason` | **giữ** |
| 7 | Người là authority cuối của reviewed frame | `exportFrameId = approved ?? machine` | **giữ** |
| 8 | `approval_source` **không** cấp provenance | provenance = `DECODE_LEDGER` ∩ claim, server tự chứng thực `[Code: provenance.py]` | **giữ** |
| 9 | Phân biệt mapped / decoded / synthetic | `classify_frame`, một luật cho cả CLI lẫn API | **giữ** |
| 10 | Official ruler + manifest gate fail-closed | `is_official_manifest` ba tín hiệu; drill d4 | **giữ** — tín hiệu thứ ba chỉ bật khi đặt biến (M-1) |
| 11 | Freeze chỉ bảo vệ artifact **bất biến** | `--live` tách log còn đang ghi (F5) | **giữ** |
| 12 | Packer pack đúng artifact đã freeze | `--expect-ranked-sha256` đọc từ `freeze.json`; drill d3 | **giữ** |
| 13 | Rehearsal-ready ≠ BTC-official-ready | §13; nhãn trên mọi artifact | **giữ** |

---

## Appendix C — Evidence Index

**Code (đọc tại HEAD `dd2fa82`)**
`backend/aic/pinned.py` · `backend/aic/snapshot.py` · `backend/aic/official.py` · `backend/aic/provenance.py` · `backend/api/aic_routes.py` (`/config` :109, `/review/pin` :703, `/export` :764) · `scripts/aic_fuse.py` · `scripts/aic_freeze.py` · `scripts/aic_center_in_shot.py` · `scripts/aic_apply_collision_decisions.py` · `scripts/aic_env_check.py` · `frontend/src/aic/{types,api,reviewFrame,collision,exportGate,framePick,packFile,pinnedSource,pinnedStorage,rankingStorage}.ts` · `frontend/src/aic/AicOperatorApp.tsx` · `frontend/src/aic/components/{SlotRow,CollisionPanel,FrameReviewPanel,PinnedBar}.tsx`

**Artifact**
`.review/r1_final_rehearsal/{preflight.txt, environment.txt, automated_gates.md, comparison_design.md, findings.md, human_ui_timing.md, human_cli_timing.md, comparison.md, timings.csv}` · `runs/r1_rehearsal_final_19_8/{freeze.json, collisions.json, collisions_after.json, zip_vs_approvals.json, pack/pack_verdict.json, PRE_REVIEW_SOURCE.json, uvicorn.log, run_machine.sh, run_review_prep.sh, run_submission.sh, run_pack.sh, drills/d1..d4}`

**Report**
`docs/Reports/AIC_Operator_Runbook.md` §10 · `docs/Reports/Plan32GB_5Tasks_Working_State.md` (checkpoint 19–20/8) · `docs/Reports/CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md` §N/§O · `docs/Reports/CURRENT_SYSTEM_ARCHITECTURE.md` §15–§16

**Lệnh đã chạy trong phiên audit này (chỉ đọc):** `git log/status/rev-parse/show --stat`, `ls`, `cat`, `sed -n`, `grep`, `wc -l`. Không có lệnh ghi nào lên source.

---

## Appendix D — Danh sách tài liệu stale / conflict

| # | Nguồn | Claim | Thực tế tại HEAD | Phân loại | Xử lý |
|---|---|---|---|---|---|
| D-1 | `CURRENT_SYSTEM_ARCHITECTURE.md` header | Snapshot `2026-08-14`, HEAD `6805bc7d` | HEAD hiện là `dd2fa82`; **21 commit** ở giữa `[Measured]` | `HISTORICAL / STALE` | Cần snapshot lại sau R1 |
| D-2 | `CURRENT_SYSTEM_ARCHITECTURE.md` toàn văn | — | `grep -in "review/pin\|pinned\|collision"` ⇒ **0 kết quả** `[Measured]` | `HISTORICAL / STALE` | Bảy commit tính năng (`4cf74c1`, `0c29bf7`, `efb4efd`, `9c03a8b`, `910a1af`, `41a4b2e`, `2dc2d6c`) không được phản ánh. **Không dùng file này để hiểu đường duyệt hiện tại.** |
| D-3 | `CURRENT_SYSTEM_ARCHITECTURE.md` §16.12 | `aic_trake.py`, `aic_fuse.py`, `aic_apply_answers.py` **không** gọi `ensure_utf8_console()` | Kiểm 11/11 script AIC: **tất cả đều gọi** `[Measured]` | `HISTORICAL / STALE` | Đã sửa bởi `237982a` / `730f3b1` / `373d46b`. Claim **sai tại HEAD**. |
| D-4 | `CLI_Pinned_..._Plan §F` | Dự kiến bump `RANKING_STORAGE_VERSION` 2→3 | **Không làm** — dùng namespace `vmars.aic.pinned.v3.*` riêng | `PLANNED TARGET` bị thay | Plan §O.2 đã ghi lý do. Không phải conflict. |
| D-5 | `CLI_Pinned_..._Plan §D` | Phase 4 (`answer_for_frame_id`) và Phase 5 nằm trong target architecture | Chưa implement | `PLANNED TARGET` | Không được đọc như current behaviour. Đã ghi thành L6. |
| D-6 | `human_ui_timing.md` | `~330 s / 3 nhóm` | Đúng như ghi, **kèm** mục "Honest limits" nói con số **thiên vị UI** | `REHEARSAL-ONLY` | Không được trích khỏi ngữ cảnh. Luật ở §9. |
| D-7 | `preflight.txt` | HEAD `e4421b3` | HEAD hiện `dd2fa82` (thêm một commit docs-only) `[Measured]` | đúng tại thời điểm ghi | Không phải conflict — là ảnh chụp lúc bắt đầu phiên trước |
| D-8 | `collisions_after.json` | `keyframe_root_exists: false` | Lệnh kiểm chạy **không** export `AIC_KEYFRAME_DIR`; lượt chính thì `true` `[Artifact: collisions.json]` | adjacent issue, P2 | Không ảnh hưởng `duplicate_slots: 0`. Ghi lại để không ai đọc nhầm là thiếu keyframe. |
| D-9 | `backend/aic/official.py` fallback | `AIC_EXPECTED_QUERIES` mặc định 100 | 100 = bộ dev nội bộ; cỡ vòng thi 2025 đo được 25/30/35 | `EXTERNAL-UNKNOWN` + rủi ro | Nâng thành **L4 / M-1** ở §7 và §15 |
