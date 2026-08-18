# CLI-Pinned Human Review — Complete Implementation Plan

**Máy 32 GB · lập 18/8/2026 · cập nhật sau Verification pass #2 · quyết định 19/8**

```
Status: IMPLEMENT_ATTEMPT_19_8   (cắt + nghiệm thu tối 19/8; trượt thì fallback về §A)
```

> **Đổi so với bản 18/8.** Bản trước ghi `READY_FOR_IMPLEMENTATION_AFTER_ROUND1` — hoãn
> mọi thay đổi code tới sau ngày thi. Quyết định 19/8: **thử implement trong hôm nay**,
> theo đúng thứ tự rủi ro tăng dần ở §M, **cắt tối 19/8**, phần nào cổng §H chưa xanh thì
> tắt hoặc revert phần đó. Điều làm việc này an toàn là §A — quy trình baseline đã GO —
> **không bị đụng ở bất kỳ pha nào**, nên chi phí của một lần thử thất bại là thời gian
> của ngày 19/8, không phải rủi ro cho bài nộp. Hai việc vẫn **không** làm trước ngày thi:
> Phase 3b (auto-resolver) và đổi hành vi ghi-đè mặc định của `center_rows`.

File này là **bản kế hoạch hoàn chỉnh**. Một session Opus 5 khác phải implement
và test được theo từng pha mà **không** phải điều tra lại kiến trúc hay tự suy ra
quyết định. Mọi khẳng định quan trọng đều có link tới đúng mục của evidence đo được.

**Primary evidence**

| Nguồn | Dùng cho |
|---|---|
| [Investigation 18/8](CLI_Pinned_Human_Review_Investigation_2026-08-18.md) | bản đồ kiến trúc hiện tại, 4 đường nối, thí nghiệm E1–E6 |
| [Round1 rehearsal §F–§Q](Round1_Baseline_Final_Rehearsal_2026-08-18.md#f-actual-execution-summary) | diễn tập production-like toàn tuyến, 9/9 P0 |
| [Round1 rehearsal §R](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r-verification-pass-2--1882026-1905-utc) | kiểm chứng lần 2: F3 bị bác bỏ, F1 bị đính chính, tail remediation |
| [Plan32GB Working State](Plan32GB_5Tasks_Working_State.md) | trạng thái tuần, artifact 873/873, dense/multi-reviewer |

**Không** phần nào của plan này được implement. Production source hiện: 0 file bị sửa.

---

## A. Current Round 1 operational baseline

Đây là đường **đã diễn tập thật và đã GO**. Nó là fallback của mọi pha bên dưới,
và nó không phải kiến trúc đích.

```
arm1 standalone EN  ─┐
arm2 standalone EN  ─┼─→ RRF k=3, top=100
arm3 standalone VI  ─┘
      → scripts/aic_center_in_shot.py            (TRƯỚC review, không phải sau)
      → LIỆT KÊ MỌI NHÓM TRÙNG                   ← bước thêm sau pass #2
      → người duyệt xử tới duplicate_count == 0
      → reviewed_frames.csv  (frame chốt)
      → Q&A: gõ đáp án SAU khi frame đã chốt
      → scripts/aic_apply_answers.py → reviewed_FINAL.csv
      → freeze: sha256(reviewed_FINAL.csv) → freeze.json
      → prequal → scripts/aic_pack_submission.py → official validator
      → FINAL_SUBMISSION_POINTER.json
```

Số đo của đường này, không phải ước lượng:

| | |
|---|---|
| toàn tuyến 81 câu | **263,8 s**, đỉnh RAM **3,3 GB** ([§F](Round1_Baseline_Final_Rehearsal_2026-08-18.md#f-actual-execution-summary)) |
| đuôi remediation → pack → validate | **7,7 s**, đỉnh RAM 1,3 GB ([§R.4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r4-tail-rehearsal--remediation-toàn-bộ-nhóm-trùng)) |
| ZIP so với quyết định người | **0 mismatch** trên 8100 dòng + 85 quyết định + 10 Q&A |
| slot trùng trong ZIP | **0** (trước remediation: 43) |
| `upload_ready` | **true**, official validator 0 error 0 warning |
| repack từ tiến trình mới | ZIP **trùng byte** |

**Bốn biến môi trường bắt buộc trước khi chạy** — thiếu là hỏng, không phải giảm chất lượng:

```powershell
$env:AIC_OFFICIAL_MANIFEST       = "<manifest BTC phát>"     # thiếu ⇒ packer exit 2
$env:AIC_EXPECTED_QUERIES        = "<số câu BTC phát>"
$env:AIC_OFFICIAL_MANIFEST_SHA256= "<sha256 của chính file đó>"
$env:AIC_KEYFRAME_DIR            = "D:/aic_keyframes/keyframes"    # thiếu ⇒ duyệt mù 36% cú dịch
$env:AIC_VIDEO_DIR               = "D:/aic_videos/videos/video"
```

---

## B. Why permanent implementation is still needed

Baseline ở §A **chạy được**, và mọi thứ giữ nó đứng vững đều là con người:

| Thứ đang giữ | Ai giữ | Hỏng thế nào |
|---|---|---|
| ranking đem duyệt đúng lineage đã chấm | người vận hành nhớ dùng file standalone | file merged EN+VI ⇒ lệch **6460/8100** dòng, **0/81** câu trùng thứ tự ([§G](Round1_Baseline_Final_Rehearsal_2026-08-18.md#g-retrieval-lineage-evidence)) |
| frame người duyệt không bị ghi đè | người nhớ chạy center **trước** | chạy sau ⇒ **634/8100** frame bị ghi đè (Investigation E5) |
| không còn slot trùng | người xử hết **42 nhóm** bằng tay | bỏ sót một thành viên ⇒ duplicate sống tới ZIP; validator **không** báo |
| đáp án Q&A khớp frame | kỷ luật "frame trước, đáp án sau" | đổi frame sau khi gõ ⇒ `aic_apply_answers.py` exit **0**, không cảnh báo ([F4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal)) |
| gói của người duyệt phụ không lẫn frame decoded | quy ước miệng | `canonicalQuery` bỏ trường im lặng; `DECODE_LEDGER` là RAM-local (Investigation §6) |
| freeze thật sự bảo vệ artifact | người đọc đúng trường hash | `freeze.json` từng ghim hash của một file còn lớn lên ([F5](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal)) |

Sáu dòng đó là sáu chỗ **một người mệt lúc 2 giờ sáng** làm hỏng bài nộp, và không
dòng nào có phần mềm chặn. Đó là lý do tồn tại của plan này — không phải vì baseline
sai, mà vì baseline **không tự bảo vệ**.

Bằng chứng cụ thể nhất là chính q8: người duyệt xử nhóm trùng ở đầu bảng và
**bỏ sót nhóm thứ hai của cùng câu đó** (rank 10/90, `L30_V017:3695`), phát hiện
ra ở pass #2 chỉ vì lần này có bảng liệt kê ([§R.4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r4-tail-rehearsal--remediation-toàn-bộ-nhóm-trùng)).

---

## C. Findings incorporated into implementation

| Finding | Evidence | Root cause | R1 mitigation | Permanent fix | Tests |
|---|---|---|---|---|---|
| **F1** media/visual | [§R.3](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r3-f1--máy-có-media-f1-là-lỗi-cấu-hình-diễn-tập-không-phải-thiếu-kho) — 873/873 ảnh + 873/873 mp4; 212/212 cú dịch cùng-giây phân biệt được | rehearsal không đặt `AIC_KEYFRAME_DIR`/`AIC_VIDEO_DIR`, rơi về mặc định repo | khai 2 biến trong runbook | status surface in ra media root đang dùng; viewer đúng frame + contact sheet | U11, F7 |
| **F2** thứ tự luật audit | [§I ACTUAL FINDING](Round1_Baseline_Final_Rehearsal_2026-08-18.md#i-center-semantic-audit) — WORSE 14 → 2 sau khi đảo luật | luật "chiếm >60% shot" đặt trước luật "dịch <0,5 s" | đã sửa trong script diễn tập | luật audit phải có thứ tự tường minh, tuyệt đối trước tương đối | U13 |
| **F3** center làm trùng slot | [§R.2](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r2-f3--bản-vá-used-set-trong-n-là-sai-không-được-implement-nguyên-văn) — 0 → 44 trùng; `used set` chỉ hạ được 44→24 | `center_rows` ánh xạ **từng dòng độc lập**; không tầng nào giữ invariant ở mức câu | liệt kê nhóm + người xử tới 0, cổng cứng trước freeze | tách 2 tầng: center **gợi ý**, resolver/approval quyết identity cuối | U4, U5, U6, E2E C/D |
| **F4** Q&A không gắn frame | [F4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal) — drill: exit 0, không cảnh báo | `answers` là `Record<queryId, string>`; CLI khớp `(query_id, video_id, frame_id)` rồi **rơi về đáp án phổ biến nhất** khi trượt | `qa_review_log.csv` + kiểm rank 1 sau mọi lần đổi frame | `answer_for_frame_id` + invalidation + export gate | U8, F6, E2E F |
| **F5** freeze ghim file sống | [F5](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal); [§R.5](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r5-freeze--pointer-của-tail-rehearsal) | `run_manifest.json` là nhật ký chỉ-thêm, vẫn lớn lên sau freeze | `freeze_v2.json` để trường đó `null`, pointer ghim | freeze chỉ bảo vệ artifact bất biến; pointer chốt lineage cuối | U9 |
| **F6** ruler chính thức | [§L](Round1_Baseline_Final_Rehearsal_2026-08-18.md#l-submission-package) — exit 2, không ghi byte nào | thiết kế đúng, nhưng chưa nằm trong runbook và không được ghi lại vào artifact | 3 biến env, đọc lại dòng `official ruler: …` | 3 giá trị vào run manifest + pointer; fail-closed có thông điệp chỉ đúng cách sửa | U10, I8 |

### C.3 F3 — thiết kế lâu dài (đây là phần dễ làm sai nhất)

> **ĐÍNH CHÍNH BẮT BUỘC.** Bản vá từng đề xuất ở
> [Round1 §N/F3](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal)
> — "giữ tập `(video_id, frame_id)` đã dùng; đích bị chiếm thì bỏ cú dịch" —
> **KHÔNG ĐƯỢC IMPLEMENT NGUYÊN VĂN.** Đo trên chính corpus 81 câu: nó hạ 44 → **24**
> slot trùng, không về 0. Lý do có tính cấu trúc, không phải cài đặt: tập `used`
> chỉ ràng buộc được dòng **có dịch**, mà **cả 43 nhóm va chạm đều chứa ít nhất
> một dòng đứng yên** (42 nhóm "1 dịch + 1 đứng yên", 1 nhóm "2 dịch + 1 đứng yên",
> **0 nhóm toàn dòng dịch**).

**Invariant phải bắt được** — viết ra thành test, không viết thành comment:

```
với mọi query:
    identity (video_id, frame_id) ở input là duy nhất
⇒   identity ở output/approved/exported cũng phải duy nhất
```

**Kiến trúc bắt buộc: hai tầng.** Không prescribe một cài đặt cụ thể chưa được chứng minh.

```
tầng 1  centering  → sinh GỢI Ý cho từng dòng, KHÔNG gán identity cuối
tầng 2  resolver/approval → nhìn ở mức NHÓM, quyết identity cuối, đảm bảo duy nhất
```

Bảng đo 6 chiến lược trên 81 câu ([§R.2](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r2-f3--bản-vá-used-set-trong-n-là-sai-không-được-implement-nguyên-văn)),
để không ai phải đo lại:

| Chiến lược | Trùng | q8 best rank | Kết luận cho implementation |
|---|---:|---:|---|
| S0 production hiện tại | 44 | 1 | vi phạm invariant |
| S1 `used set` (đề xuất cũ) | **24** | 1 | **INVALID DESIGN — không implement** |
| S2 không dịch vào frame gốc dòng khác | 0 | **2** | đúng invariant nhưng **giết cú dịch có lợi** |
| S2b S2 + theo dõi output | 0 | **2** | như trên |
| S3 gán lại, ứng viên **theo dòng** | 0 | **2** | không diễn đạt nổi hoán vị người đã làm |
| **S3b** gán lại, ứng viên **theo nhóm** | **0** | **1** | tái tạo đúng quyết định người |

**q8 là regression bắt buộc của bất kỳ bản vá nào:**

```
input   q8 r1  L30_V017:2986   center gợi ý → 3010
        q8 r2  L30_V017:3010   center gợi ý → 3010  (tức là KHÔNG dịch)

phải đạt:  không còn trùng
           2986 → 3010 ở r1 SỐNG (GT: [2989,3089], 2986 là MISS, 3010 là HIT)
           không slot nào bị bỏ trắng
chấp nhận: r1=3010, r2=2986   (chính là điều người duyệt đã làm ở §J)
```

Chi tiết dễ trượt: ưu tiên theo rank trong resolver phải là **từ điển**, không phải
cộng dồn. Bản cộng dồn phẳng cho hai assignment của q8 **bằng điểm nhau**, và thứ tự
duyệt quyết định — đúng kiểu vứt mất cú dịch có lợi một cách tình cờ.

**Nếu làm auto-resolver** thì phải có property test ngẫu nhiên (§H.2), không chỉ
fixture. **Nếu chưa đủ tự tin** thì làm human-only resolution trước (Phase 3a) và
auto-resolver sau (Phase 3b) — rủi ro thấp hơn hẳn, và Round 1 đã chứng minh
human-only là đủ.

### C.1 F1 — thiết kế lâu dài

Root cause **không** phải "thiếu media". Là *review runtime không nói cho người
vận hành biết nó đang nhìn vào đâu*. Việc cần làm:

- màn hình duyệt (và `scripts/aic_env_check.py`) hiện **media root đang active**,
  kèm số video có ảnh — không phải im lặng degrade;
- viewer đúng frame: `(video_id, frame_idx) → n → JPEG` (ảnh đánh số theo **thứ tự
  keyframe `n`**, không phải `frame_idx` — tra qua `rows.jsonl`);
- contact sheet cho nhóm va chạm: các ứng viên cạnh nhau, không phải hai tab;
- fallback deep link giữ nguyên, nhưng phải **ghi rõ** là độ phân giải 1 giây.

### C.4 F4 — thiết kế lâu dài

```
answer = { text, answer_for_frame_id, answered_at }
approved_frame_id(rank 1) !== answer_for_frame_id  ⇒  exportGate CHẶN
xác nhận lại = một cú bấm, KHÔNG xoá chữ người đã gõ
```

Thêm một điều pass #2 mới làm rõ: `aic_apply_answers.py` **phát đáp án cho cả 100
dòng** của câu Q&A. Nên phải tách hai mức nghiêm trọng và **không gộp**:

- **rank 1 đổi frame** ⇒ đáp án stale ⇒ HARD BLOCK;
- **rank khác đổi frame** ⇒ đáp án không stale, nhưng một slot sắp nộp giờ mang
  ảnh khác ⇒ SOFT, vẫn phải log.

### C.5 F5 — thiết kế lâu dài

```
freeze.json  ghim: reviewed_FINAL.csv, approval_ledger, decisions sheet, collision sheet
             KHÔNG ghim: bất kỳ file nào còn được ghi tiếp sau freeze
FINAL_SUBMISSION_POINTER.json  ghim: run manifest + ZIP + freeze, viết CUỐI CÙNG
```

Hoặc: sinh `run_manifest_at_freeze.json` bất biến rồi ghim bản chụp đó.
Đã dùng phương án thứ nhất ở pass #2 và nó sạch hơn.

### C.6 F6 — thiết kế lâu dài

- ba giá trị `AIC_OFFICIAL_*` phải được **ghi vào** `run_manifest.json` và pointer,
  không chỉ in ra stdout;
- fail-closed giữ nguyên (đúng rồi), nhưng thông điệp phải nêu **cách sửa**, không
  chỉ nêu lỗi;
- `--debug-pack` phải tiếp tục ép `upload_ready:false` — không được dùng nó để lách F6.

---

## D. Target architecture

```
CLI retrieval, lineage identity tường minh (standalone layout, sha256 nguồn)
  → pin thành review snapshot                     [Phase 1]
  → machine ranking BẤT BIẾN                      [Phase 2]
  → center chạy ở chế độ GỢI Ý (metadata)         [Phase 2]
  → phát hiện va chạm, nhóm hoá                   [Phase 3]
  → người phê duyệt → approved_frame_id            [Phase 2/3]
  → Q&A binding: answer_for_frame_id               [Phase 4]
  → CỔNG: duplicate_count == 0                     [Phase 3]
  → freeze artifact (hash artifact bất biến)       [Phase 0]
  → pack đúng hash đã freeze                       [Phase 0]
  → provenance mapped/decoded/synthetic            [Phase 5]
  → validators
  → FINAL_SUBMISSION_POINTER (ghim lineage cuối)   [Phase 0]
```

### D.1 Data model (hợp nhất)

| Trường | Tầng | Ý nghĩa | Trạng thái |
|---|---|---|---|
| `machine_frame_id` / `machine_frame_ids` | FE slot, ledger | frame retrieval chọn — **bất biến sau khi nạp** | mới |
| `center_suggested_frame_id` | FE slot, ledger | gợi ý centring — **không bao giờ là giá trị hoạt động** | mới |
| `approved_frame_id` | FE slot, ledger | frame người chốt; `null` = chưa duyệt | mới |
| `approval_source` | FE slot, ledger | `original` \| `center_suggestion` \| `group_reassignment` \| `decoded_manual` | mới |
| `collision_group_id` | FE slot, ledger | `null` nếu không va chạm | mới (Phase 3) |
| `answer_for_frame_id` | FE answer state | frame mà đáp án được gõ cho | mới (Phase 4) |
| `source_sha256` | snapshot context | hash file ranking nguồn | mới |
| `query_layout` | pin request | `standalone` \| `merged` — `merged` bị **từ chối** | mới |
| `snapshot_id` | backend | context pinned phải khác context `/search` | có, cần mở rộng |
| provenance state | backend | mapped / decoded / synthetic | có sẵn, giữ nguyên |
| `frame_id` / `frame_ids` | FE slot | Phase 2 trở đi là **dẫn xuất**: `approved_frame_id ?? machine_frame_id` | có sẵn |

`ApprovalLedgerEntry` (JSONL) — schema tối thiểu, đã dựng thử 8100 dòng:

```json
{ "query_id": "q8", "query_type": "kis", "rank": 2, "video_id": "L30_V017",
  "machine_frame_id": 3010, "center_suggested_frame_id": 3010,
  "approved_frame_id": 2986, "approval_source": "group_reassignment",
  "collision_group_id": "G007",
  "snapshot_id": "…", "machine_ranking_sha256": "…",
  "approved_at": "2026-08-21T19:04:11Z" }
```

Không bắt buộc đúng từng tên trường. Bắt buộc là **đủ để trả lời "ai đổi frame này,
từ giá trị nào, vì sao"** mà không cần mở lại trình duyệt.

---

## E. Staged implementation

Mỗi pha rollback được **độc lập**. Không pha nào đụng `DEFAULT_ARMS`,
`frame_index_mode`, `data/aic_corpus*`, hay seal `runs/blind_r1/*`.

### Phase 0 — tooling / runbook hardening · rủi ro **THẤP** · không đụng retrieval

| Việc | File | Ghi chú |
|---|---|---|
| ghi 3 giá trị `AIC_OFFICIAL_*` vào run manifest + pointer | `scripts/aic_pack_submission.py` | F6; chỉ thêm output, không đổi cổng |
| `--expect-ranked-sha256` | `scripts/aic_pack_submission.py` | **chưa tồn tại**; lệch ⇒ exit ≠ 0, **không** ghi ZIP |
| detector nhóm trùng + báo cáo | script mới `scripts/aic_collision_report.py` | đọc `aic_ranked_csv`, xuất nhóm + ứng viên; **chỉ đọc** |
| freeze không ghim file sống | công cụ freeze | F5 |
| in media root đang active | `scripts/aic_env_check.py` | F1 |
| thứ tự luật audit tường minh | công cụ audit | F2 |

**Bật/tắt:** `--expect-ranked-sha256` là opt-in, mặc định giữ nguyên hành vi.
**Rollback:** không truyền flag mới; mọi thứ khác chỉ là output thêm.

### Phase 1 — CLI-pinned ranking source · rủi ro **TRUNG BÌNH**

- `backend/aic/pinned.py` (mới), `POST /api/aic/review/pin`, `source_sha256`,
  ép `query_layout == "standalone"`, badge pinned, Search **chặn cứng** khi đang pinned.
- **Không** gộp redesign frame-state vào pha này.

**Invariant:** pin **không** gọi retrieval; parity CLI→UI **81/81 exact**.
**Rollback:** tắt endpoint; UI không có `pinnedSource` ⇒ chạy y như hôm nay.

### Phase 2 — review frame model · rủi ro **TRUNG BÌNH-CAO**

- `machine_frame_id` / `center_suggested_frame_id` / `approved_frame_id` / `approval_source`;
- center report nạp làm **gợi ý**, không ghi vào `frame_id`;
- phê duyệt tường minh; `RANKING_STORAGE_VERSION` 2 → **3** (blob v2 bị **từ chối**, không migrate);
- reload trình duyệt giữ nguyên phê duyệt.

**Invariant:** nạp center report ⇒ `active_frame_changed = 0` trên 8100 dòng.
**Rollback:** cờ tắt pinned mode ⇒ quay về mô hình 1-giá-trị; storage v3 chỉ đọc ở pinned mode.

### Phase 3 — collision-safe approval · rủi ro **TRUNG BÌNH**

Chia đôi có chủ đích:

- **3a human-only** — nhóm va chạm hiện lên UI, người chọn identity duy nhất, cổng
  `duplicate_count == 0` chặn freeze. **Không auto-resolve.** Đây là đúng thứ đã
  diễn tập thật ở [§R.4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r4-tail-rehearsal--remediation-toàn-bộ-nhóm-trùng).
- **3b auto-resolver (tuỳ chọn)** — gợi ý theo nhóm-pool, người vẫn phải xác nhận.
  **Chỉ bật sau khi property test §H.2 xanh.** Không bao giờ dùng `used set` ngây thơ.

**Invariant:** unique-in ⇒ unique-out; q8 regression PASS.
**Rollback:** tắt 3b, giữ 3a; tắt cả hai ⇒ quay về quy trình bảng CSV của Round 1.

### Phase 4 — Q&A coupling · rủi ro **THẤP-TRUNG BÌNH**

`answer_for_frame_id`, invalidation, export gate HARD/SOFT như §C.4.

**Invariant:** rank-1 đổi frame ⇒ export bị chặn cho tới khi xác nhận lại.
**Rollback:** gate thành cảnh báo (giữ log), không thành im lặng.

### Phase 5 — multi-reviewer / decoded / dense · rủi ro **TRUNG BÌNH**

- pack v2 mang `machine_frame_id` / `approval_source` / cờ `decoded_picks_present`;
- máy nộp **từ chối** gói có frame decoded từ người duyệt phụ (thay vì bỏ trường im lặng);
- sidecar ký HMAC cho frame decoded; dense re-attest **gom theo video**, gọi
  `decode_frames` một lần mỗi video.

**Invariant:** `approval_source` **không** cấp provenance — frame gõ tay không attest
vẫn ra `synthetic`, `upload_ready false`.
**Rollback:** người duyệt phụ mapped-only (đúng chế độ Round 1 đã chạy).

---

## F. File-by-file change plan

Chỉ liệt kê file **thực sự cần**. File nào code hiện tại chứng minh không cần thì đã bỏ khỏi danh sách.

### Backend

**`backend/aic/pinned.py` — MỚI · Phase 1 · rủi ro THẤP**
Current: không tồn tại.
Required: `build_pinned(service, ranked_csv, manifest, corpus_dir, layout) -> list[PinnedQuery]`;
kiểm rank liên tục `1..N`, `N ≤ 100`, đối chiếu `query_id`/`type` với manifest, dựng
`AicResultItem` bằng `_result_item`, phát `snapshot_id` gắn `source_sha256`.
Why: tách khỏi route để test không cần HTTP.
Evidence: Investigation §7 E1 — prototype 81/81 exact, 13,56 s.
Tests: U1, U2.

**`backend/api/aic_routes.py` — Phase 1 · rủi ro TRUNG BÌNH**
Current: ranking chỉ ra đời từ `/search` (`:252`) và `_trake_search` (`:190`).
Required: `POST /api/aic/review/pin`; `source` phải dưới repo root và `.csv`;
`query_layout != "standalone"` ⇒ **422**; route **không** gọi `service.search`;
giữ `source_sha256` process-local để `/export` đối chiếu, mất khi restart ⇒
fail-closed thành "pin lại", **không** bỏ qua kiểm tra.
Why: snapshot stateless nên `/export` **đã** chấp nhận ranking pinned hôm nay (E3).
Evidence: Investigation §4, §7 E3.
Tests: I1, I2, I3, I4, I5, I6.

**`backend/api/aic_models.py` — Phase 1 · rủi ro THẤP**
Required: `AicPinRequest`, `AicPinnedResponse`; `source: str = "search"`,
`source_sha256: str = ""` (có default ⇒ không phá client cũ).

**`backend/aic/snapshot.py` — Phase 1 · rủi ro THẤP**
Required: `pinned_snapshot_id(query_id, query_type, source_sha256, top)`.
**KHÔNG đổi `identity_digest`** — đổi là làm hỏng mọi danh sách đang duyệt dở.
Tests: U3.

**`backend/aic/provenance.py` — Phase 5 · rủi ro TRUNG BÌNH**
Current: `DECODE_LEDGER` là ledger RAM của tiến trình đã decode (`:179`).
Required: sidecar ký cho frame decoded, để máy nộp verify được frame do máy khác decode.
Evidence: Investigation §6 (B7).
Tests: I7, E2E D/H.

**`backend/aic/submission.py` — Phase 5 · rủi ro THẤP**
Required: nhận cờ `decoded_picks_present` và từ chối tường minh.

### CLI

**`scripts/aic_pack_submission.py` — Phase 0 · rủi ro THẤP**
Current: ghi `ranked_sha256` (`:488`) nhưng **không đối chiếu**; ruler chính thức chỉ in ra stdout.
Required: `--expect-ranked-sha256 <hex>` (lệch ⇒ exit ≠ 0, không ghi ZIP);
ghi 3 giá trị `AIC_OFFICIAL_*` vào verdict/manifest.
Evidence: [§L](Round1_Baseline_Final_Rehearsal_2026-08-18.md#l-submission-package),
[F6](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal).
Tests: U4, U10, I8.

**`scripts/aic_center_in_shot.py` — Phase 2 + Phase 3 · rủi ro TRUNG BÌNH**
Current: `--report` ghi `query_id, rank, video_id, from, to`; `center_rows` ánh xạ
từng dòng độc lập ⇒ **tạo 44 slot trùng**.
Required:
1. **Phase 2** — `--report` thêm `from_pts_time`, `to_pts_time`, `delta_s`,
   `shot_id`, `shot_span_s` (để lọc thẳng `delta > 0.6 × span`);
2. **Phase 3** — chế độ **suggest-only**: xuất gợi ý, **không** ghi ranking mới.
   Chế độ ghi-đè hiện tại giữ được nhưng phải **cảnh báo số slot trùng nó vừa tạo**.
**KHÔNG làm:** không nhúng thành thư viện trong route; không cho ghi frame sau khi
đã có phê duyệt; **không** implement `used set` ngây thơ (đã bị bác bỏ, §C.3).
Evidence: [§R.2](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r2-f3--bản-vá-used-set-trong-n-là-sai-không-được-implement-nguyên-văn).
Tests: U4, U5, U6, U13.

**`scripts/aic_collision_report.py` — MỚI · Phase 0 · rủi ro THẤP**
Required: đọc `aic_ranked_csv` + center report + corpus, xuất nhóm va chạm kèm
`machine` / `suggested` / `current` / `pts_time` / đường dẫn JPEG / deep link.
Chỉ đọc, không ghi ranking. Nguyên mẫu chạy được:
`runs/r1_duplicate_remediation/build_collision_sheet.py`.
Tests: U4.

**`scripts/validate_submission.py` — Phase 0 · rủi ro THẤP**
Current: prequal **đã** in `WARN … duplicate (video_id, frame_id)` — 43 dòng đúng.
Required: thêm `--fail-on-duplicate-slots` để WARN thành cổng cứng khi runbook cần.
Không đổi mặc định.

### Frontend

| File | Phase | Current | Required | Rủi ro | Tests |
|---|---|---|---|---|---|
| `api.ts` | 1 | `aicSearch`, `aicExport`, `aicConfig` | `aicPin(source, layout)` | THẤP | I1 |
| `types.ts` | 1–3 | — | `AicPinnedResponse`; các trường §D.1 trên `OperatorSlot`; `source`/`source_sha256` optional | THẤP | — |
| `AicOperatorApp.tsx` | 1 | `runSearch` gọi `ranking.load(...)` **vô điều kiện** (`:242`) — bấm Search khi đang pinned là mất sạch | `pinnedSource` state; nút Pin; badge + 12 ký tự hash; Search **chặn cứng** khi pinned, đòi Discard trước | **CAO NHẤT** (file 1 211 dòng) | F1, F2, F3 |
| `useOperatorRanking.ts` | 2 | `load(results, owner)`; `setSlotFrame` gọi `pickFrame` | `loadPinned(results, owner, suggestions)`; `approve(index, source, frameId?)`; `exportable` chỉ nhận slot đã approve ở pinned mode | TRUNG BÌNH | F4, F5 |
| `framePick.ts` | 2 | `pickFrame` **ghi đè** `frame_id`, xoá `n`/`pts_time`/`keyframe_url` — frame máy mất vĩnh viễn | giữ `machine_frame_id`; ghi `approved_frame_id` + `approval_source="decoded_manual"`; `slotsToAnswers` xuất `approved_frame_id` | TRUNG BÌNH | U6, U7 |
| `rankingStorage.ts` | 2 | `RANKING_STORAGE_VERSION = 2` | **v3**; blob v2 bị **từ chối** ở pinned mode, không migrate | THẤP | U12, F5 |
| `exportGate.ts` | 3–4 | — | hai lý do chặn mới: `"N slot chưa phê duyệt"`, `"N nhóm va chạm chưa giải"`; và (Phase 4) `"đáp án gõ cho frame X, frame hiện tại là Y"` | THẤP | U8, F6 |
| `packFile.ts` | 5 | `canonicalQuery` (`:114`) giữ đúng 4 trường | pack **v2**: `machine_frame_id`, `approval_source`, cờ `decoded_picks_present` | TRUNG BÌNH | E2E H |
| component nhóm va chạm | 3 | — | hiện cả nhóm cạnh nhau + ảnh keyframe thật; **không cho freeze khi còn nhóm chưa giải** | TRUNG BÌNH | F8 |
| component media status | 1 | — | hiện media root đang active + số video có ảnh (F1) | THẤP | F7 |

---

## G. Test plan

Đủ để session implement chỉ việc chạy. Fixture q8 là **bắt buộc** ở U5, U6, E2E C.

### G.1 Unit

| # | Nội dung | File | Phase |
|---|---|---|---|
| U1 | ranked CSV: rank không liên tục / >100 dòng / query lạ manifest ⇒ từ chối | `tests/test_aic_pinned_ranking.py` (mới) | 1 |
| U2 | `build_pinned` giữ nguyên `(rank, video_id, frame_id)` | ⟂ | 1 |
| U3 | `pinned_snapshot_id` khác `snapshot_id` cùng query; đổi `source_sha256` ⇒ đổi token | `tests/test_aic_snapshot.py` | 1 |
| U4 | **phát hiện va chạm**: corpus có 44 trùng ⇒ báo đúng 43 nhóm, histogram `{2:42, 3:1}` | `tests/test_aic_collision_report.py` (mới) | 0 |
| U5 | **q8 regression**: r1 2986→3010, r2 3010 không dịch ⇒ sau resolver không còn trùng **và** r1 vẫn là 3010 | `tests/test_aic_center_in_shot.py` | 3 |
| U6 | **unique-in ⇒ unique-out** trên corpus rehearsal 81 câu | ⟂ | 3 |
| U7 | `slotsToAnswers` xuất `approved_frame_id`, **không** xuất `machine_frame_id` | `frontend/src/aic/__tests__/framePick.test.ts` | 2 |
| U8 | Q&A: `answer_for_frame_id` lệch rank-1 ⇒ `exportBlockedReason` khác rỗng | `__tests__/exportGate.test.ts` | 4 |
| U9 | freeze **không** ghim hash của file được ghi tiếp sau freeze | `tests/test_aic_freeze.py` (mới) | 0 |
| U10 | thiếu `AIC_OFFICIAL_*` ⇒ exit 2, **không ghi byte nào**; có đủ ⇒ 3 giá trị vào verdict | `tests/test_aic_pack_submission.py` | 0 |
| U11 | `keyframes_root()`/`video_root()`: tham số > env > mặc định, resolve **mỗi lần gọi** | `tests/test_aic_keyframes_root.py` | 1 |
| U12 | storage v2 blob bị **từ chối** ở pinned mode | `__tests__/rankingStorage.test.ts` | 2 |
| U13 | luật audit: dịch <0,5 s trong shot 0,08 s ⇒ **EQUIVALENT**, không phải WORSE (F2) | `tests/test_aic_center_audit.py` (mới) | 0 |
| U14 | `--expect-ranked-sha256` lệch ⇒ exit ≠ 0 **và không ghi ZIP** | `tests/test_aic_pack_submission.py` | 0 |
| U15 | `pickFrame` giữ `machine_frame_id`, đặt `approved_frame_id` + `approval_source` | `__tests__/framePick.test.ts` | 2 |
| U16 | TRAKE: gợi ý bị bỏ qua; cardinality `n_events` giữ nguyên | `tests/test_aic_center_in_shot.py` | 2 |

### G.2 Property / invariant tests — quan trọng nhất cho F3

```python
# Với MỌI query, MỌI chiến lược resolver:
#     input identities duy nhất  ⇒  approved/exported identities duy nhất
```

| # | Nội dung |
|---|---|
| P1 | sinh ngẫu nhiên câu 100 slot, gán shot/keyframe ngẫu nhiên, chạy resolver ⇒ **0 trùng**, mọi lần |
| P2 | trường hợp ác ý: mọi dòng cùng một shot; nhóm 3+; dòng đứng yên bị chiếm chỗ (**đúng dạng q8**) |
| P3 | resolver không được **bỏ trắng** slot: số dòng ra == số dòng vào |
| P4 | mọi identity ra phải là mapped keyframe của corpus nộp bài |
| P5 | idempotent: chạy resolver lần hai trên output của nó ⇒ **0 thay đổi** |
| P6 | ưu tiên rank là **từ điển**: rank sớm hơn luôn được chọn trước, kể cả khi ép rank sau xuống lựa chọn hai |

`P2` phải chứa fixture q8 nguyên văn. `P6` tồn tại vì bản cộng dồn phẳng làm hai
assignment của q8 **bằng điểm nhau** và thứ tự duyệt quyết định.

### G.3 Backend integration

| # | Nội dung |
|---|---|
| I1 | `POST /review/pin` trả 81 câu và **không** gọi retrieval (mock `service.search` để raise nếu bị gọi) |
| I2 | `query_layout="merged"` ⇒ 422 nêu đúng lý do lineage |
| I3 | `source` ngoài repo root / không `.csv` ⇒ 422 |
| I4 | `/export` với snapshot pinned + `source_sha256` khớp ⇒ đi qua |
| I5 | `/export` với snapshot pinned sau khi file nguồn bị sửa ⇒ **chặn** |
| I6 | restart tiến trình ⇒ snapshot pinned bị từ chối kèm "pin lại", **không** bỏ qua kiểm tra |
| I7 | frame gõ tay không attest ⇒ `synthetic`, `upload_ready false` (đã có evidence thật) |
| I8 | ruler chính thức: 3 giá trị có mặt trong `pack_verdict.json` và pointer |
| I9 | `/export` khi còn nhóm va chạm chưa giải ⇒ **chặn** |

### G.4 Frontend

| # | Nội dung |
|---|---|
| F1 | pinned mode hiện badge + 12 ký tự hash |
| F2 | bấm Search khi đang pinned ⇒ **bị chặn**, danh sách không đổi |
| F3 | Discard pinned ⇒ Search chạy lại bình thường |
| F4 | ba nguồn phê duyệt ghi đúng `approval_source` |
| F5 | reload trình duyệt ⇒ `approved_frame_id` sống nguyên |
| F6 | đổi frame rank 1 sau khi gõ đáp án Q&A ⇒ export bị chặn tới khi xác nhận lại |
| F7 | màn hình hiện media root đang active; không có ảnh ⇒ nói rõ, không im lặng |
| F8 | nhóm va chạm hiện đủ thành viên + ảnh; **không freeze được** khi còn nhóm chưa giải |
| F9 | slot hiện cả `machine` / `suggested` / `approved`, không chỉ một số |

### G.5 E2E — bar nghiệm thu

| # | Tên | Bar |
|---|---|---|
| A | CLI → UI parity | **81/81 exact top-100**, `diff_rows = 0` |
| B | nạp center report | `ranking_changed = 0` **và** `active_frame_changed = 0` trên 8100 dòng |
| C | **q8 collision resolve** | 0 trùng; r1 = 3010 (GT HIT); không slot nào bị bỏ trắng |
| D | **toàn corpus centered** | `duplicate_count` cuối = **0** trên 81 câu |
| E | original / center / decoded_manual xuyên tới ZIP | `approved_to_zip_mutations = 0` |
| F | Q&A đổi frame → xác nhận lại | rank-1 đổi ⇒ chặn; rank khác đổi ⇒ log, không chặn |
| G | restart / freeze | 0 mutation sau freeze; repack cùng `zip_sha256` |
| H | người duyệt phụ mapped-only | gói có frame decoded bị **từ chối**, không bị bỏ trường im lặng |
| I | dense provenance | frame dense re-attest trên máy nộp ⇒ `decoded` PASS; không attest ⇒ `synthetic` FAIL |
| J | toàn tuyến | `upload_ready: true` |
| K | so ZIP từng dòng với quyết định người | **0 mismatch** trên 8100 dòng + mọi entry ledger + mọi Q&A |

A, B, E, G, K đã đạt bằng prototype/rehearsal
([Investigation §7](CLI_Pinned_Human_Review_Investigation_2026-08-18.md),
[Round1 §R.4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r4-tail-rehearsal--remediation-toàn-bộ-nhóm-trùng)).
C và D đã đạt **bằng người + prototype**; bar của Phase 3 là đạt lại chúng **bằng phần mềm**.

---

## H. Acceptance gates per phase

Trượt ⇒ **feature ở trạng thái tắt**, không phải "ghi nợ rồi bật".

| Phase | Cổng cứng |
|---|---|
| **0** | U4, U9, U10, U13, U14 xanh · thiếu `AIC_OFFICIAL_*` ⇒ exit 2, 0 byte · `--expect-ranked-sha256` lệch ⇒ không ghi ZIP · detector báo đúng 43 nhóm trên corpus rehearsal · **không đổi** hành vi mặc định của bất kỳ script nào |
| **1** | I1–I3, I6, F1–F3 xanh · E2E **A: 81/81 exact** · pin **không** gọi retrieval (chứng minh bằng mock raise) · `identity_digest` **không đổi** |
| **2** | U7, U12, U15, U16, F4, F5, F9 xanh · E2E **B: `active_frame_changed = 0`** · reload giữ nguyên phê duyệt · storage v2 bị từ chối chứ không migrate nhầm |
| **3a** | U4, F8, I9 xanh · E2E **D: duplicate cuối = 0** · `non_collision_rows_changed = 0` · mọi thay đổi vào ledger · **không freeze được** khi còn nhóm chưa giải |
| **3b** | P1–P6 xanh · E2E **C: q8 PASS** (0 trùng **và** r1 = 3010) · so với 3a trên corpus rehearsal: không câu GT nào thụt hạng · **nếu trượt bất kỳ điểm nào ⇒ auto-resolver ở trạng thái tắt, giữ 3a** |
| **4** | U8, F6 xanh · E2E **F** · rank-1 đổi frame ⇒ HARD BLOCK; rank khác ⇒ log |
| **5** | I7, E2E **H, I** · `approval_source` **không** cấp provenance · gói decoded của người duyệt phụ bị **từ chối tường minh** |
| **mọi pha** | E2E **J** `upload_ready: true` · E2E **K** 0 mismatch · `approved → ZIP mutation = 0` |

---

## I. Risk table

| Risk | Severity | Likelihood | Detection | Mitigation | Rollback |
|---|---|---|---|---|---|
| **`used set` ngây thơ tạo cảm giác đã fix F3** | **P0** | **cao** — nó từng nằm trong chính report này | U6/P1 phải FAIL với `used set`; corpus rehearsal còn **24** trùng | §C.3 ghi rõ INVALID DESIGN; invariant unique-in⇒unique-out là test, không phải comment | giữ 3a human-only |
| Resolver đổi ngữ nghĩa rank | P1 | trung bình | E2E C/D + so bảng best-correct-rank trên 12 câu GT | ưu tiên **từ điển** theo rank; rank sớm giữ frame centred | tắt 3b |
| Auto-resolve giết cú dịch có lợi | **P1** | **cao nếu chọn S2/S3** | q8 best rank 1 → 2 | chỉ dùng ứng viên **theo nhóm** (S3b); q8 là regression bắt buộc | tắt 3b |
| Pin nhầm ranking chưa được chấm (file 2 cột) | **P0** | **cao** — đúng lỗi đã xảy ra ở A1 | so `source_sha256`; endpoint đòi `query_layout` | bắt buộc standalone, 422 nếu không | file standalone của lineage 0.5240 |
| Frame người duyệt bị script ghi đè | **P0** | đã xảy ra: 634/8100 | so ledger với ranked cuối | center **trước** review; `--expect-ranked-sha256` | thứ tự CLI của Round 1 vốn đúng |
| Search âm thầm thay list pinned | **P0** | cao lúc 2 giờ sáng | badge + F2 | chặn cứng, đòi Discard | không bật pinned mode |
| **Media root sai ⇒ duyệt mù** | P1 | **cao nếu không có runbook** | F7 hiện root đang active | khai `AIC_KEYFRAME_DIR`/`AIC_VIDEO_DIR`; status surface | deep link (biết rõ là tròn giây) |
| Đáp án Q&A stale | P1 | trung bình | F6/E2E F | `answer_for_frame_id` + HARD BLOCK | chốt frame trước, gõ đáp án sau + `qa_review_log` |
| Hash manifest sống ⇒ báo động freeze giả | P2 | trung bình | U9 | freeze chỉ ghim artifact bất biến | pointer ghim lineage cuối |
| Ruler chính thức sai | **P0** | trung bình | I8 + đọc dòng `official ruler:` trong log | fail-closed, 3 giá trị vào manifest/pointer | không pack cho tới khi khai đúng |
| Snapshot identity hỏng ⇒ mọi export 422 | P0 | thấp | I4–I6 | **không** đổi `identity_digest` | revert endpoint, dùng `/search` |
| `source_sha256` mất khi restart | P1 | trung bình | I6 | fail-closed "pin lại" | pin lại (13,6 s) |
| Sidecar decoded mất khi truyền pack | P1 | **chắc chắn** nếu người duyệt phụ dùng filmstrip | `decoded_frames_refused` khác rỗng | cấm filmstrip cho người duyệt phụ + cờ `decoded_picks_present` | người nộp tự chọn frame decoded |
| Frame dense không provenance | P1 | cao khi dense tới | `provenance_counts.synthetic > 0` | re-attest theo video trên máy nộp | không bật candidate dense |
| **Scope creep trước Round 1** | **P0** | **cao** | mốc kiểm trước ngày thi | **không pha nào bật trước Round 1** | §A — baseline đã GO |

---

## J. Rollback

```
bất kỳ pha nào trượt cổng ở §H  ⇒  tắt/revert pha đó  ⇒  quay về §A
```

- §A là fallback của **mọi** pha, và nó đã diễn tập thật với 9/9 P0 + tail remediation.
- Rollback **không bao giờ** là đổi `DEFAULT_ARMS`. `DEFAULT_ARMS` đang **đúng** lineage
  0.5240 khi query file là standalone layout (Investigation §3) — đụng vào là tạo ra
  đúng lỗi mà plan này tồn tại để chặn.
- Không pha nào chạm: `DEFAULT_ARMS`, `frame_index_mode`, `data/aic_corpus*`,
  seal `runs/blind_r1/*`.
- `/search` giữ nguyên; không có `pinnedSource` thì màn hình duyệt chạy y như hôm nay.
- `RANKING_STORAGE_VERSION` 2 → 3: blob cũ bị **từ chối**, không cố migrate — đúng
  tinh thần v1→v2 đã làm.

---

## K. Evidence map

| Quyết định | Evidence |
|---|---|
| chỉ pin lineage standalone | [Round1 §G](Round1_Baseline_Final_Rehearsal_2026-08-18.md#g-retrieval-lineage-evidence) — merged lệch 6460/8100 dòng, 0/81 câu trùng thứ tự |
| center **trước** phê duyệt | [Investigation §7 E5](CLI_Pinned_Human_Review_Investigation_2026-08-18.md) — chạy sau ghi đè 634/8100 · [Round1 §H P0-3](Round1_Baseline_Final_Rehearsal_2026-08-18.md#h-final-gate-results) — idempotent, trùng byte |
| center chỉ được là **gợi ý** | [Round1 §R.2](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r2-f3--bản-vá-used-set-trong-n-là-sai-không-được-implement-nguyên-văn) — gán identity ở mức dòng là nguồn gốc của F3 |
| **`used set` bị loại** | [Round1 §R.2](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r2-f3--bản-vá-used-set-trong-n-là-sai-không-được-implement-nguyên-văn) — 44 → 24, không về 0; 0/43 nhóm chỉ gồm dòng dịch |
| resolver phải nhìn ở mức **nhóm** | [Round1 §R.2](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r2-f3--bản-vá-used-set-trong-n-là-sai-không-được-implement-nguyên-văn) — S3 (theo dòng) không diễn đạt nổi hoán vị q8; S3b (theo nhóm) tái tạo đúng |
| q8 là regression bắt buộc | [Round1 §J](Round1_Baseline_Final_Rehearsal_2026-08-18.md#j-human-review--qa) + [§R.2](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r2-f3--bản-vá-used-set-trong-n-là-sai-không-được-implement-nguyên-văn) |
| cổng `duplicate_count == 0` | [Round1 §R.4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r4-tail-rehearsal--remediation-toàn-bộ-nhóm-trùng) — 44 → 0, ZIP 0 trùng, 0 mismatch |
| người vẫn là quyền cuối cùng | [Round1 §J](Round1_Baseline_Final_Rehearsal_2026-08-18.md#j-human-review--qa) — 6 quyết định · [§R.4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r4-tail-rehearsal--remediation-toàn-bộ-nhóm-trùng) — 85 quyết định, 4/4 drill bị chặn |
| Q&A binding | [Round1 F4](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal) — drill exit 0, không cảnh báo |
| freeze không ghim file sống | [Round1 F5](Round1_Baseline_Final_Rehearsal_2026-08-18.md#n-findings-discovered-during-rehearsal) + [§R.5](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r5-freeze--pointer-của-tail-rehearsal) |
| ruler chính thức fail-closed | [Round1 §L](Round1_Baseline_Final_Rehearsal_2026-08-18.md#l-submission-package) — exit 2, 0 byte |
| media có thật, chỉ thiếu cấu hình | [Round1 §R.3](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r3-f1--máy-có-media-f1-là-lỗi-cấu-hình-diễn-tập-không-phải-thiếu-kho) — 873/873 + 212/212 phân biệt được |
| người duyệt phụ mapped-only | [Investigation §6](CLI_Pinned_Human_Review_Investigation_2026-08-18.md) — `canonicalQuery` bỏ trường, `DECODE_LEDGER` process-local |
| CLI packer ≡ `/export` bytes | [Investigation §7 E4](CLI_Pinned_Human_Review_Investigation_2026-08-18.md) |
| TRAKE không được centring | `aic_center_in_shot` `trake_rows_untouched` + [Round1 §H P0-3](Round1_Baseline_Final_Rehearsal_2026-08-18.md#h-final-gate-results) — 0 dòng TRAKE bị đụng |

---

## L. Implementation readiness

```
Investigation                 : COMPLETE
Round1 baseline rehearsal     : GO  (9/9 P0)      <- fallback, không bị đụng
Verification pass #2          : PASS
Round1 F3 mitigation          : CLOSED_OPERATIONALLY_FOR_R1
F3 production bug             : OPEN
Permanent implementation      : ATTEMPT 19/8, cắt tối 19/8
Plan completeness             : READY_FOR_IMPLEMENTATION
```

### L.1 Quy tắc cắt ngày 19/8

```
19/8 sáng->chiều  implement theo §M, thứ tự rủi ro TĂNG DẦN
19/8 tối          CẮT. Chạy cổng §H của từng phần.
                  ├─ cổng XANH -> giữ, dùng cho ngày thi
                  └─ cổng ĐỎ / chưa xong -> TẮT hoặc revert phần đó
20/8              chỉ diễn tập lại toàn tuyến + chốt runbook. KHÔNG thêm code.
21/8              ngày thi.
```

Bất kể dừng ở bước nào: E2E **J** (`upload_ready: true`) và **K** (ZIP so quyết định
người = 0 mismatch) phải xanh trước khi đóng ngày 19/8. Không xanh thì revert tới mốc
xanh gần nhất.

⚠️ Phần frontend (Phase 1-FE / Phase 2) là phần **duy nhất không tắt được bằng cách
không truyền cờ** — `RANKING_STORAGE_VERSION` v3 từ chối blob v2. Chưa xanh lúc cắt thì
phải **revert commit riêng của frontend**, không để nửa vời.

### L.2 Ba câu hỏi Leader ở bản plan trước — trạng thái sau quyết định 19/8

1. *Đợt 1 chốt fallback (center trước review)?* — **Rồi.** Đã diễn tập, 9/9 P0 GO.
   Fallback này giữ nguyên và là lưới an toàn cho mọi thứ làm ngày 19/8.
2. *`--expect-ranked-sha256` có làm cho đợt 1?* — **Có, làm 19/8** (đổi so với bản 18/8).
   Là flag **opt-in**: không truyền thì packer chạy y hệt hôm nay, nên rủi ro thấp nhất
   trong cả bốn quyết định. Cổng thay thế
   `freeze.reviewed_final_sha256 == pack_verdict.ranked_sha256` vẫn là fallback.
3. *Phase 1 có kịp trước ngày thi?* — **Thử trong 19/8: backend trước, frontend chỉ nếu
   kịp** (đổi so với bản 18/8). Backend là endpoint read-only, không ai gọi thì không ảnh
   hưởng gì; frontend phải sẵn sàng revert.

Câu hỏi Leader **còn lại đúng một**:

> **Phase 3 làm 3a human-only rồi dừng, hay làm tiếp 3b auto-resolver?**
> Khuyến nghị: **19/8 làm 3a, KHÔNG làm 3b.** 3a đã có evidence thật (44 -> 0).
> 3b phải qua P1–P6 + E2E C/D trước khi được bật, và viết cho xanh trong một ngày là
> chỗ dễ tự lừa mình nhất — sai là giết cú dịch có lợi (§C.3).

---

## M. Exact implementation order

### Trong ngày 19/8 — rủi ro tăng dần, dừng ở đâu cũng dùng được

| # | Phần | Rủi ro | Fallback nếu cổng đỏ | Cổng nghiệm thu |
|---|---|---|---|---|
| 1 | **Phase 0** — `--expect-ranked-sha256`; ghi ruler vào verdict/manifest; `scripts/aic_collision_report.py`; `--fail-on-duplicate-slots`; freeze bỏ hash file sống; media root vào `aic_env_check`; thứ tự luật audit | THẤP | không truyền flag, hành vi y hệt hôm nay | U4, U9, U10, U13, U14 · ZIP trùng byte `cee5bb1f…` |
| 2 | **`--suggest-only`** cho `aic_center_in_shot.py` + `--report` giàu hơn (`from/to_pts_time`, `delta_s`, `shot_id`, `shot_span_s`) | THẤP | không truyền cờ | chạy không cờ thì `fused_centered.csv` trùng byte `ddd885e1…` · q8 regression |
| 3 | **Phase 1 backend** — `backend/aic/pinned.py` + `POST /review/pin` + `source_sha256` + ép layout standalone | TRUNG BÌNH | không gọi endpoint | U1–U3, U11, I1–I3, I6 · parity 81/81 exact · `identity_digest` không đổi |
| 4 | **Phase 3a** — nhóm va chạm + cổng `duplicate_count == 0`, **human-only** | TRUNG BÌNH | bảng CSV + `apply_remediation.py` như đã diễn tập | U4, F8, I9, E2E D · non-collision mutation 0 |
| 5 | **Phase 1-FE + Phase 2** — `aicPin`, badge, Search chặn cứng, media status, mô hình 3 giá trị, center report làm gợi ý, storage v3 | **CAO** | **revert commit riêng của FE** | F1–F5, F7, F9 · U7, U12, U15, U16 · E2E B `active_frame_changed = 0` |

### Sau ngày thi

6. **Phase 4** — `answer_for_frame_id` + invalidation + export gate. *(U8, F6, E2E F)*
7. **Phase 3b** *(tuỳ chọn, chỉ sau khi Leader chốt)* — auto-resolver theo nhóm-pool,
   và chỉ khi đó mới đổi hành vi ghi-đè mặc định của `center_rows`. *(P1–P6, E2E C)*
8. **Phase 5** — pack v2 + `decoded_picks_present` + sidecar + dense re-attest theo video.
   *(I7, E2E H, I)*

Sau mỗi bước: E2E **J** (`upload_ready: true`) và **K** (0 mismatch) phải xanh, nếu
không thì bước đó ở trạng thái tắt và quy trình quay về §A.
