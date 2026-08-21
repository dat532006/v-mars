# DATA-MAPPING — UI ↔ current code

Repo: `frontend/src/aic/`.

## Dùng lại nguyên trạng

| UI | Code |
| --- | --- |
| Search một query, arm status, degraded, snapshot | `api.aicSearch` → `AicSearchResponse` (`arms[]`, `degraded`, `elapsed_ms`, `snapshot_id`, `warnings`) |
| Bỏ English máy dịch đã cũ | `exportGate.englishToSend`, `isStaleAutoEnglish` |
| Response đến muộn không ghi đè | `searchSeq` trong `AicOperatorApp` |
| Danh sách slot, sắp lại, loại bỏ | `useOperatorRanking`: `load`, `move`, `promoteToTop`, `nudge`, `toggleRemoved`, `reset`, `exportable`, `reorderedCount` |
| Owner / stale / persist | `rankingStorage`: `RankingOwner`, `ownerMatches`, `readSavedRanking`, `writeSavedRanking` (v2, key theo query id **trong payload**) |
| Ba giá trị frame + 4 nguồn approval | `reviewFrame`: `MachineFrame`, `exportFrameId`, `approveOriginal`, `approveSuggested`, `approveGroupFrame`, `approveDecodedFrame`, `unapprove`, `approvalCounts`, `APPROVAL_SOURCES` |
| Suggestion là metadata, đếm mismatched | `reviewFrame.applyCenterSuggestions`, `centerMovesFor`, `ranking.loadSuggestions` |
| Nhóm va chạm, slot phí, chặn | `collision`: `assignCollisionGroups` (đã chạy trong `commit()`), `collisionGroups`, `duplicateSlotCount`, `unresolvedCollisionCount`, `collisionBlockedReason`, `canFreeze` |
| Thứ tự gate + manifest | `exportGate`: `exportBlockedReason`, `manifestBlockedReason`, `normalisePath`, `OFFICIAL_MANIFEST` (fallback) |
| Manifest identity của server | `api.aicConfig` → `AicConfig` (`official_manifest`, `expected_queries`, `official_manifest_sha256_pin`) |
| Frame picking + provenance theo từng frame | `framePick.pickFrame`, `pickedFrameCount`, `slotsToAnswers`; `OperatorSlot.pickedFrameIds` |
| Ảnh, frame lân cận, filmstrip | `api.aicFrame`, `api.aicFilmstrip` (`available:false` + `reason`), `aicAssetUrl`, `FrameReviewPanel` |
| Pack, chia sẻ, nhập, merge | `reviewedStore` (`putReviewed`, `readReviewed`, `toExportQueries`), `packFile` (`buildPack`, `mergePack`, `parsePack`, `packFilename`) |
| Kết quả submission | `api.aicExport` → `AicExportResponse` (mọi field ở màn 3h) |
| Đáp án theo query id (chỉ như cache) | `answers: Record<string, string>` trong `AicOperatorApp` — authority chuyển về workspace |

## Phải viết mới

| UI | Việc cần làm |
| --- | --- |
| **Round Workspace — server authority** (3a, 3g) | Model `RoundQuery { queryId, type, btcSourceText (immutable sau khi lưu), btcSourceSha?, searchTextVi, searchTextEn, events?, badges, … }`. **Authority là workspace phía server/on-disk**; localStorage chỉ là cache/preferences/recovery. Workspace phải persist được: queries · machine locks · approvals · Q&A (+ confirmation) · TRAKE · collision state · review state · decision ledger · freeze/submission metadata. Cơ chế **đã chốt** (U5): JSON on-disk dưới `runs/workspaces/<id>/workspace.json`, ghi atomic qua `backend/aic/atomic_io.py`, có `schema_version`, version lạ ⇒ fail closed, ledger là JSONL append-only cạnh đó. `AicExportQuery.source`/`source_sha256` (report §9.2) là ô lineage sẵn có cho BTC source. |
| **Nhập query bằng Copy/Paste** (3a) | Primary: paste BTC source + chọn type + query id → Search. Import `.txt` là **tiện ích tuỳ chọn** (parse tên file `query-p1-2-kis.txt` → id/type), không phải điều kiện để Search. Tách rõ `btcSourceText` (immutable) và `searchText*` (sửa được tới trước LOCK). |
| **Retrieval profile** (3a, 3b) | Model `RetrievalProfile { name, arms, k, top, allowNmt }` do round cấp; read-only ở normal mode; `Advanced/Debug` explicit; ranking từ profile khác ⇒ badge `NON-STANDARD` + ghi ledger. Không đổi giá trị retrieval thật (xem UNRESOLVED U4). |
| **Degraded policy** (3b) | `degraded === true` ⇒ state `MACHINE_RESULT_DEGRADED`; LOCK bị chặn ở normal mode; `Debug LOCK` gắn badge `NON-STANDARD` + `DEGRADED`. `SEARCH_FAILED` chỉ khi lỗi request / không arm nào `ok` / `results.length === 0`. |
| **round.mappedOnly** (3c, 3e) | **Backend authority** (U2 đã chốt): `GET /api/aic/config` trả `round_policy.mapped_only`. Khi bật: disable action decoded (`aicFilmstrip` không gọi, `approveDecodedFrame` không gọi được) kèm lý do; slot đang giữ `approvalSource === "decoded_manual"` hiện **blocking** ngay. Khi config **không đọc được**: fail closed cả hai phía — decoded disabled **và** official Freeze/Pack blocked. Không hard-code hằng ở frontend. |
| **HUMAN_REVIEW_CONFIRMED** (3c, 3g) | Tách khỏi `HUMAN_TOUCHED` (chốt 21/8). `HUMAN_TOUCHED` = có mutation thật; `HUMAN_REVIEW_CONFIRMED` = người duyệt bấm "Đánh dấu REVIEWED". Chỉ cái sau là điều kiện của `REVIEWED`. Cả hai lưu trong workspace; mutation làm đỏ gate ⇒ xoá `HUMAN_REVIEW_CONFIRMED` và query về `NEEDS_REVIEW`. |
| **Machine LOCK** (3b) | Gọi `loadMachineSlots(response.results)` rồi `setSlots`/`setOwner` (owner từ **response**). Ghi cờ `locked` cho query + một dòng ledger. Đây là **caller production đầu tiên** của seam đó — không hồi sinh `/review/pin`. |
| **Search lock sau LOCK** (3b, 3c) | Disable Search cho query đã LOCK; **Discard lock** = xoá `machine`/approvals/suggestions/group id + ledger. |
| **STAYER / MOVER** (3c, 3f) | Không có trong `collision.ts`. Derive **theo identity, không theo rank**: với `id(x) = (x.video_id, x.frameId)`, member là **STAYER** khi `id(current) === id(machine)` của **chính nó** (`exportFrameId(slot) === slot.machine.frameId` và cùng `video_id`), là **MOVER** khi suggestion/approval đã đưa nó sang identity khác. Reorder rank **không** đổi nhãn. Bình thường mỗi group có đúng một STAYER; nếu 0 hoặc >1 thì **hiển thị đúng như vậy** (không ép chọn một). Trả về trong `CollisionGroup` để bảng và panel dùng chung một định nghĩa. |
| **Q&A confirmation** (3d) | `answerConfirmations: Record<queryId, { answer, videoId, frameId, snapshotId, confirmedAt }>` **trong workspace**. `Q&A_STALE` khi **bất kỳ** điều sau đổi: `videoId`, `frameId` của rank 1, `answer`, hoặc `snapshotId`. Identity là **cặp** — hai video khác nhau có thể cùng `frame_id` 3010, và chỉ so `frameId` sẽ coi đó là hợp lệ. Thêm vào gate. |
| **Center suggestion là tác vụ backend** (3c) | Bỏ nút upload `center_report.json`. Suggestion đến cùng/sau Search+LOCK dưới dạng metadata của query; UI chỉ hiển thị `S`, đếm `suggested`/`mismatched`, và cho approve. Giữ `applyCenterSuggestions` làm chỗ nhận dữ liệu. |
| **TRAKE tuple validity** (3e) | Kiểm `frame_ids.length === n_events` và `pts_time` tăng dần cho **mọi** slot; hiện per-slot + tổng hợp. |
| **Collision domain theo type** (3e, 3f) | `collision.ts` hiện lọc bằng `frame_ids.length <= 1` — đó là shortcut. Đổi sang `query.type !== "trake"` để đúng cả khi `n_events === 1`. KIS/Q&A identity = `(video_id, frame_id)`; TRAKE identity = cả tuple. |
| **queryState + badges** (mọi màn) | Một hàm suy ra state (8) + badges (`LOCKED`, `HUMAN_TOUCHED`, `NON-STANDARD`, `DEGRADED`). `LOCKED` là **badge**, không phải state: một KIS sạch vừa LOCK vẫn là `NEEDS_REVIEW` tới khi có người xem. Overview đếm riêng "locked, chưa ai xem". |
| **Chuyển tới rank bất kỳ** (3c) | `moveToRank(index, targetRank)` cạnh `promoteToTop`/`nudge`; drag dùng cùng hàm. |
| **Decision Ledger** (3h) | Store append-only: `{ at, queryId, rank?, kind: 'lock'|'approval'|'group'|'rank'|'exclude'|'answer'|'trake_event'|'freeze'|'pack', from, to, source: 'machine'|'centring'|'group'|'human', operator, reason }`. Ghi ở mọi mutation; xuất CSV. |
| **Undo toàn cục** (3c) | Undo stack cho ranking + approval + answer (⌘Z / ⇧⌘Z). |
| **Dirty indicator** (3c) | So state với bản đã lưu → "chưa lưu N thay đổi"; `persistFailed` vẫn là banner riêng. |
| **Coverage là gate trước khi pack** (3h) | So pack với `config.expected_queries` trước khi cho Freeze, không chỉ đọc `coverage_ok` sau khi export. |
| **Manifest authority unknown** (3h) | `aicConfig()` fail ⇒ trạng thái `MANIFEST AUTHORITY UNKNOWN`: Freeze/Pack **BLOCKED**, đèn official **không** xanh, `OFFICIAL_MANIFEST` compiled-in chỉ hiện làm diagnostic. Hiện tại code fallback im lặng + banner — đây là điểm phải đổi. |
| **reviewed/freeze sha** (3h) | Cần server trả sha của bản đã duyệt để đưa vào `--expect-ranked-sha256`. **Không** tính sha trong browser. |
| **Ảnh 16:9 + 3 mức** (F8) | Thumbnail `aspect-ratio: 16/9`, `object-fit: cover`; slider đổi kích thước, không đổi số cột; drawer là chỗ xem lớn. |

## Ràng buộc giữ nguyên

- Không tính sha, không đọc manifest, không chạy validator ở frontend.
- `/api/aic/export` là phán quyết cuối; `upload_ready` là field duy nhất được hành động.
- Đáp án Q&A luôn theo `owner.queryId`; frame nộp luôn là `approved ?? machine`.
- Slot đã loại vẫn hiện trên màn (để đảo được), chỉ bị bỏ khỏi bài nộp.
- `machine` **chỉ** được ghi bởi `loadMachineSlots` — không có writer thứ hai.
- Suggestion không bao giờ tự đổi frame nộp; `mismatched` phải hiển thị.
- `picked_frame_ids` theo **từng frame**, không phải một boolean cho cả tuple.
- localStorage **không** phải authority cho bất cứ thứ gì trong danh sách workspace ở trên.
- Không hard-code số query (`expected_queries` từ config). Con số 30 trong prototype là ví dụ.
- Không resurrect `/review/pin`, `pinned.py`, PinnedBar, pinnedStorage v3, pinnedSource,
  CLI ranked CSV → UI, hay global Search block. `loadMachineSlots` là seam của Machine LOCK.
