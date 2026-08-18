# CLI-Pinned Human Review — khảo sát kiến trúc

**Máy 32 GB · 18/8/2026 · nhánh `Cuong/aic-prelim-r1` @ `4c24d3d`**
Trạng thái: **khảo sát + thí nghiệm**. Không có thay đổi production nào trong phiên này.
Plan triển khai: [`CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md`](CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md).

---

## 1. Executive conclusion

```
FEASIBLE_WITH_LIMITATIONS
```

Năm lý do, tất cả đều là số đo trên chính máy này hôm nay:

1. **Nạp ranking CLI vào tầng review mà không chạy Search: đã chạy được, chính xác tuyệt đối.**
   81/81 câu, 8 100/8 100 dòng trùng `(query_id, rank, video_id, frame_id)`, **0 dòng lệch**,
   dựng hết trong **13,56 s** — không nạp tower, không gọi retrieval.
2. **Backend hiện tại đã chấp nhận ranking pinned, không cần sửa gì.** Payload pinned +
   phê duyệt của người đi thẳng qua `/api/aic/export` thật và ra
   **`upload_ready: true`**, provenance **8 100 mapped / 0 synthetic**, và
   **0/8 100 dòng bị đổi** khi đọc ngược frame ra khỏi ZIP.
3. **Snapshot không có registry.** `backend/aic/snapshot.py` là hàm thuần; `/export` chỉ
   kiểm nửa identity. Nghĩa là "register CLI ranking thành snapshot" **không phải xây một
   kho trạng thái mới** — nó là tính một token. Seam này nhỏ hơn giả định trong brief rất nhiều.
4. **Cái đắt không nằm ở retrieval mà ở tầng phê duyệt.** `approved_frame_id`,
   approval ledger, freeze + hash, chặn Search ghi đè list pinned, và ràng buộc đáp án Q&A
   vào frame — **chưa cái nào tồn tại**.
5. **Rủi ro thời gian là thật.** Phần backend ~1 endpoint read-only; phần frontend chạm 6 file
   và đổi mô hình state của màn hình duyệt, trong tuần đóng băng, còn 3 ngày tới 21/8.

> **Khuyến nghị cho đợt 1 không phải là triển khai kiến trúc này.** Xem §8 và
> [plan §A](CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md#a-decision):
> có một sửa chữa **0 dòng code** đóng được đúng lỗ hổng nguy hiểm nhất ngay hôm nay.

---

## 2. Bản đồ kiến trúc hiện tại

### 2.1 Đường CLI (đường duy nhất có điểm số chống lưng)

```
queries file (jsonl)
  └─ scripts/aic_search.py
       └─ query_lang.query_texts(entry, en_field)      ← chọn vector_text / lexical_text
            └─ run_query(vector_text, encoder, corpus, …, lexical_text=…)
  ×3 arm  →  arm1.csv / arm2.csv / arm3.csv
  └─ scripts/aic_fuse.py --k 3 --top 100  →  fused.csv
       └─ scripts/aic_center_in_shot.py   →  fused_centered.csv  (+ center_report.json)
            └─ scripts/aic_apply_answers.py --query-manifest  →  final_ranked.csv
                 └─ scripts/aic_pack_submission.py  →  pack_verdict.json + submission.zip
```

### 2.2 Đường UI/service

```
POST /api/aic/search  (backend/api/aic_routes.py:252)
  └─ AicSearchService.search  (backend/aic/service.py:873)
       └─ run_arm  (service.py:798)  ← chọn vector_text/lexical_text từ ArmSpec, KHÔNG qua query_lang
  └─ snapshot_id(...)         (snapshot.py:56)   ← token 2 nửa, không registry
  └─ _result_item(...)        (aic_routes.py:141) ← gắn metadata review cho từng slot
       ↓ AicSearchResponse
useOperatorRanking.load()  →  slots + owner{queryId,queryType,snapshotId}
  └─ localStorage `vmars.aic.ranking.<qid>`      (rankingStorage.ts)
  └─ reviewedStore putReviewed → `vmars.aic.reviewed`
       └─ POST /api/aic/export (aic_routes.py:692)
            └─ matches_identity(snapshot_id, query_id, type)   ← cổng R01
            └─ export_answers_aic_official → submission.zip
            └─ validator + coverage + provenance → upload_ready
```

### 2.3 Đường filmstrip / provenance

```
GET /api/aic/filmstrip/{video_id}?center=…
  └─ backend/aic/frames.filmstrip → decode thật
       └─ provenance.DECODE_LEDGER.attest(video_id, frame_idx)   ← ledger trong RAM tiến trình
UI framePick.pickFrame() → slot.pickedFrame / slot.pickedFrameIds
  └─ /export: claimed ∩ DECODE_LEDGER = attested   (aic_routes.py:869)
       └─ provenance.build_signed_log → <ranked>.decoded_frames.json  (HMAC-SHA256)
            └─ _frame_provenance_verdict: mapped / decoded / synthetic
```

---

## 3. Root cause của drift CLI ↔ UI — **kết luận cũ đã bị bác bỏ một phần**

### 3.1 Cơ chế (xác nhận đúng)

| | vector channel | lexical channel |
|---|---|---|
| CLI | `query_lang.query_texts` — EN → generic → VI | **ưu tiên `query_vi`** (`query_lang.py:74`) |
| service | `ArmSpec.query_source` (`service.py:811`) | `ArmSpec.lexical_source`; mặc định `"vector"` ⇒ **dùng lại chính vector_text** (`service.py:826`) |

Thí nghiệm một biến (không đụng `DEFAULT_ARMS`, chỉ `dataclasses.replace`):

| cấu hình service | so với `runs/a1_rehearsal/fused.csv` (12 câu) |
|---|---|
| control = `DEFAULT_ARMS` (arm1/arm2 lexical = EN) | **0/12** trùng thứ tự · mean 93,2/100 item |
| treatment = arm1/arm2 `lexical_source="vi"` | **12/12 trùng thứ tự** · mean **100,0/100** |

⇒ **`lexical_source` là toàn bộ drift.** Không còn biến nào khác giữa hai đường.

### 3.2 Chỗ kết luận hôm 18/8 sai chiều

Working state ghi: *"mọi điểm số đã đo đều là số của đường CLI; chất lượng đường UI chưa
từng được chấm"*. Đo hôm nay cho thấy **ngược lại**.

Điểm 0,5040 / 0,5240 được sinh từ **file query standalone**
(`docs/Reports/_archive/tongketfinaltest.md:266-268`):

```
data/eval/queries_btc_vi2en_vinai.jsonl  →  keys: ['id','query_en','type']        (KHÔNG có query_vi)
data/eval/queries_btc_vi.jsonl           →  keys: ['id','query_vi','type']
```

Không có `query_vi` thì `query_texts` **bắt buộc** rơi về English cho kênh lexical. Nghĩa là
arm1/arm2 trong các lượt được chấm đã chạy **lexical = English** — đúng bằng
`lexical_source="vector"` của service.

Còn `runs/a1_rehearsal/queries_pack.jsonl` có **cả hai** cột (đúng như đề BTC thật sẽ có),
nên CLI tự động chuyển kênh lexical sang tiếng Việt.

Chạy lại CLI đúng layout standalone trên 12 câu và so với ranking UI đã lưu:

```
CLI (standalone EN/VI files)  ==  UI/service DEFAULT_ARMS
        exact order: 12/12        mean common: 100,0/100
CLI (standalone)  vs  CLI (file hai cột)
        exact order:  0/12        mean common:  93,2/100
```

**Kết luận đúng:**

- Đường **UI/service là đường tái lập đúng lineage 0,5040 / 0,5240**.
- `runs/a1_rehearsal/fused.csv` — artifact "baseline READY" của A1 — được sinh bằng một
  cấu hình lexical **chưa từng được chấm ở mức 3 arm**. Bằng chứng duy nhất về nó là ablation
  1 arm so400m trong `tongketfinaltest.md:196-197`: lexical-VI **0,4240** so với lexical-EN
  **0,4260**, tức là *hơi tệ hơn*.
- Vậy nên nếu pin ranking CLI vào màn hình duyệt thì **phải pin lượt CLI chạy đúng layout
  standalone**, nếu không là đóng băng một cấu hình chưa ai chấm.

> Đây là lý do §12 của brief bắt buộc parity là "exact", không phải "overlap cao". Sai lệch
> 6,8/100 item nghe nhỏ nhưng nó là **hai cấu hình retrieval khác nhau**, không phải nhiễu.

`DEFAULT_ARMS` **không bị sửa** trong phiên này, và không nên sửa trước đợt 1 — vì bây giờ
nó lại là cấu hình *đúng*.

---

## 4. Snapshot seam

`backend/aic/snapshot.py` cố ý **không có registry phía server**:

```
snapshot_id = <identity:12>-<context:20>
  identity = sha256(query_id, query_type)[:12]   ← /export tự tính lại được
  context  = sha256(query text, arms, k, top, chunking)[:20]  ← chỉ UI dùng để phát hiện drift
```

`/export` chỉ gọi `matches_identity` (`aic_routes.py:806`) — **kiểm nửa identity**. Hệ quả trực tiếp:

- Không phải xây kho snapshot, không phải lo TTL, không phải lo restart tiến trình.
- **Ranking pinned đã hợp lệ với `/export` ngay hôm nay** — đã chứng minh bằng một lượt
  export thật (§7, E3).
- Chỗ để nhét identity của nguồn CLI là **nửa context**: prototype đặt
  `query_vi = f"cli_pinned:{sha256(fused.csv)}"`, nên hai lần pin cùng một file cho cùng
  snapshot, pin một file khác cho snapshot khác.

Rủi ro của thiết kế này (phải ghi rõ trong plan): nửa context **không được server kiểm**, nên
nó là *nhãn tự khai*, không phải chứng minh. Muốn nó thành ràng buộc thật thì server phải giữ
`source_sha256` khi phát hành và đối chiếu lúc export — đó là phần *duy nhất* của seam
snapshot cần trạng thái mới.

---

## 5. Frame state model — hiện tại vs đề xuất

### Hiện tại (1 giá trị + 1 cờ)

```
OperatorSlot.frame_id / frame_ids     ← giá trị hoạt động, bị ghi đè tại chỗ bởi pickFrame()
OperatorSlot.pickedFrame              ← boolean, "người đã decode và chọn"
OperatorSlot.pickedFrameIds           ← per-frame, cho TRAKE
```

Không có chỗ nào lưu **frame máy đề xuất ban đầu**, không có **gợi ý centring**, và không có
**dấu vết ai quyết định gì**. `pickFrame` (`framePick.ts:33`) ghi đè `frame_id` và xoá
`n`/`pts_time`/`keyframe_url` — sau thao tác đó, frame gốc của máy **không còn tồn tại ở đâu**.

### Đề xuất (3 giá trị + nguồn quyết định)

```
machine_frame_id            bất biến, từ ranking đã được chấm
center_suggested_frame_id   khuyến nghị, KHÔNG BAO GIỜ là giá trị hoạt động
approved_frame_id           chỉ sinh sau một hành động người rõ ràng; sau đó bất biến
approval_source ∈ { original | center_suggestion | decoded_manual }
```

Đã dựng thử và đo (§7, E2/E3): nạp 635 gợi ý centring lên 8 100 slot làm **0 dòng đổi ranking,
0 dòng đổi frame hoạt động**.

---

## 6. Hệ quả provenance

| tình huống | kết quả | bằng chứng |
|---|---|---|
| 1. frame mapped của BTC | **PASS** | export pinned: `mapped 8100 / synthetic 0`, `upload_ready true` |
| 2. người duyệt nhận gợi ý centring | **PASS** | 635/635 đích centring đều là mapped keyframe (đo trên corpus); case B đi qua export thật |
| 3. frame decoded có sidecar ký | **PASS** | `tests/test_aic_frame_provenance.py` (16 test, pass) |
| 4. frame gõ tay, chưa decode/attest | **FAIL đúng** | export thật: `upload_ready false`, `synthetic 1`, báo đúng `q11 rank 1: L30_V095:2827 …` |
| 5. sidecar bị sửa | **FAIL đúng** | `test_an_edited_signed_sidecar_cannot_add_a_frame` |

**Hệ quả cho mô hình 3 giá trị:** `approval_source` **không** cấp provenance. Provenance vẫn
đến từ hai nguồn duy nhất — corpus membership và `DECODE_LEDGER`. `approval_source =
decoded_manual` mà ledger không xác nhận thì vẫn là `synthetic` và vẫn bị chặn. Đúng như phải thế.

**Hệ quả cho dense1s (tương lai):** frame dense không nằm trong corpus BTC mapped nên sẽ rơi
vào nhánh `decoded`. Đường duy nhất hợp lệ là
`candidate → decode/re-attest trên chính máy nộp → approve → sidecar ký`. Thiết kế 3 giá trị
không khoá mình vào mapped-only, nhưng ledger **vẫn** phải là ledger của tiến trình đang nộp.

**Hệ quả cho nhiều người duyệt:** `canonicalQuery` (`packFile.ts:114`) chỉ giữ
`video_id / frame_id / answer_text / frame_ids`. Mọi trường mới (`machine_frame_id`,
`approval_source`, `picked_frame*`) **bị rơi khi truyền pack**. Cộng với `DECODE_LEDGER` là
RAM-local (`provenance.py:179`), kết luận cũ giữ nguyên: **người duyệt phụ chỉ được duyệt
frame mapped**.

---

## 7. Kết quả thí nghiệm

Tất cả chạy trên máy 32 GB, API thật ở `127.0.0.1:8011`
(`AIC_OFFICIAL_MANIFEST=runs/a1_rehearsal/query_manifest.jsonl`, `AIC_EXPECTED_QUERIES=81`).
Artifact ở `runs/cli_pinned/`.

### E1 — CLI → tầng review, parity tuyệt đối

- **Giả thuyết:** ranking CLI nạp được vào contract `AicSearchResponse` mà không chạy retrieval, và không đổi một dòng nào.
- **Cách làm:** `runs/cli_pinned/register_cli_ranking.py` — đọc `fused.csv`, dựng `AicResultItem` bằng chính `_result_item`, snapshot bằng chính `snapshot_id`.
- **Kết quả:**

```
queries 81 · rows 8100 · errors []
build_seconds 13.56
parity: exact_queries 81/81 · diff_rows 0 · verdict PASS
```

- **PASS** (bar của brief: 81/81 exact top-100).

### E2 — gợi ý centring không được đụng gì

- **Cách làm:** nạp 635 move của `center_report.json` lên slot pinned theo `(query_id, rank)` **tại thời điểm nạp**, gắn vào chính object slot.
- **Kết quả:**

```
rows 8100 · suggestions_loaded 635 / center_report_moves 635
ranking_changed_rows 0 · active_frame_changed_rows 0 → PASS
```

- **PASS.**

### E3 — quyết định của người sống nguyên tới ZIP

Ba case rõ ràng:

| case | query | rank | machine | suggested | approved | source |
|---|---|---:|---:|---:|---:|---|
| A | q1 | 89 | 986 | 989 | **986** | `original` |
| B | q10 | 9 | 5734 | 5760 | **5760** | `center_suggestion` |
| C | q11 | 1 | 2820 | — | **2827** | `decoded_manual` (cố ý **không** attest) |

Đóng băng: `reviewed_FINAL.csv` sha256 `1d97b2e2…`, ledger 8 100 dòng
(`original 8098 · center_suggestion 1 · decoded_manual 1`).

Không kèm case C → `/export` thật:

```
upload_ready true · files 81 · total_rows 8100
provenance mapped 8100 / decoded 0 / synthetic 0
zip_rows_checked 8100 · approved_to_zip_mutations 0
zip_sha256 6cfcd2a4…
```

Kèm case C → bị chặn đúng chỗ:

```
upload_ready false · synthetic 1
"q11 rank 1: L30_V095:2827 is not a mapped keyframe frame_id and is not in the
 decoded-frames log (never passed through A4)"
approved_to_zip_mutations 0     ← bị TỪ CHỐI, không bị âm thầm sửa
```

- **PASS.**

### E4 — CLI packer và `/export` có ra cùng bytes không?

Không hỏi trong brief, nhưng nó quyết định plan có phải chọn một packer hay không.

```
scripts/aic_pack_submission.py runs/cli_pinned/reviewed_FINAL.csv   (chạy 2 lần)
  lần 1: zip_sha256 4e7de581…   ranked_sha256 1d97b2e2…
  lần 2: zip_sha256 4e7de581…   ranked_sha256 1d97b2e2…
POST /api/aic/export cùng bộ quyết định:
         zip_sha256 4e7de581…
```

**Hai đường đóng gói cho ZIP trùng byte**, và packer **đã** ghi `ranked_sha256` đúng bằng
hash freeze. Nghĩa là: (a) chọn packer nào là chuyện tiện tay chứ không phải chuyện đúng/sai;
(b) một nửa cơ chế freeze đã có sẵn.

### E5 — chạy centring **sau** phê duyệt: đo thiệt hại

- **Giả thuyết:** đường đang được khuyến nghị (`UI duyệt → export → center_in_shot → pack`) vi phạm quyền quyết định của người.
- **Kết quả trên chính file đã đóng băng:**

```
approved_frames_overwritten_by_centering       634
of_which_human_chose_original                  634
reviewed_FINAL.csv  1d97b2e2…  →  4d08cea3…
```

- **FAIL cho đường cũ.** 634 dòng người đã chủ động giữ frame máy bị ghi đè im lặng. Case C
  (`decoded_manual`) **không** bị đụng — script đã tôn trọng frame không phải keyframe.
- **Ghi chú quan trọng:** centring **idempotent** — chạy lại trên file đã center: `0 nudged`.
  Nên "center **trước** khi người duyệt" vừa đóng lỗ hổng vừa tự bảo vệ nếu ai lỡ chạy lại.

### E6 — root cause drift (§3)

```
control   (DEFAULT_ARMS)             0/12 exact · mean common 93,2
treatment (arm1/arm2 lexical=vi)    12/12 exact · mean common 100,0
CLI standalone EN/VI  vs  UI        12/12 exact · mean common 100,0
```

---

## 8. Khoảng cách giữa workflow đề xuất và kiến trúc thật

| hạng mục | phân loại | ghi chú |
|---|---|---|
| nạp ranking CLI vào contract review, không chạy Search | **khớp kiến trúc hiện tại** | E1: 81/81 exact, 13,56 s, dùng lại `_result_item` |
| `/export` chấp nhận ranking pinned | **khớp kiến trúc hiện tại** | E3: `upload_ready true`, snapshot stateless |
| snapshot cho ranking pinned | **mở rộng nhỏ** | 1 endpoint read-only; không cần registry |
| hiển thị `center_suggested_frame_id` | **mở rộng nhỏ** | report đã có `query_id/rank/video_id/from/to`; thiếu delta giây để hiển thị |
| `machine / suggested / approved` + `approval_source` | **mở rộng đáng kể** | đổi `OperatorSlot`, `framePick`, `slotsToAnswers`, storage v3 |
| approval ledger + freeze + hash | **mở rộng đáng kể** | packer đã có `ranked_sha256`; thiếu ràng buộc "chỉ pack đúng file đã đóng băng" |
| Search không được âm thầm thay list pinned | **mở rộng đáng kể** | `AicOperatorApp.tsx:242` gọi `ranking.load` vô điều kiện |
| đáp án Q&A gắn với frame đã duyệt | **mở rộng đáng kể** | `answers[queryId]` là `Record<string,string>`, không dính gì tới frame; đổi frame sau khi gõ đáp án **không** invalidate |
| TRAKE không auto-center | **khớp kiến trúc hiện tại** | `aic_center_in_shot` không bao giờ đụng TRAKE (đo: `trake_rows_untouched`) |
| truyền pack giữ được lựa chọn frame | **giả định không an toàn** | `canonicalQuery` bỏ trường; `DECODE_LEDGER` RAM-local. Không sửa được bằng cách thêm field |
| "ranking CLI là ranking đã được chấm" | **giả định không an toàn** | §3.2: chỉ đúng nếu CLI chạy đúng layout file standalone |

### Việc rẻ nhất và quan trọng nhất, làm được ngay hôm nay

Lỗ hổng nguy hiểm nhất mà khảo sát này tìm ra **không cần kiến trúc mới để vá**:

```
SAI :  fused.csv → người duyệt → export → center_in_shot → pack     (634 dòng bị ghi đè)
ĐÚNG:  fused.csv → center_in_shot → người duyệt → pack              (0 dòng bị ghi đè)
```

Đường CLI A1 vốn **đã** đúng thứ tự này. Chỉ có đường lai UI (`ui_reviewed_centered.csv`,
ghi trong working state hôm 18/8) là sai thứ tự. Sửa = đổi thứ tự hai bước, **0 dòng code**.

---

## 9. Artifact của phiên này

```
runs/cli_pinned/register_cli_ranking.py    prototype pin ranking (E1)
runs/cli_pinned/review_prototype.py        suggest / approve / export / afterward (E2,E3,E5)
runs/cli_pinned/lexical_drift_probe.py     control vs treatment (E6)
runs/cli_pinned/pinned_payload.json        81 câu × 100 slot, snapshot pinned
runs/cli_pinned/approval_ledger.jsonl      8 100 quyết định
runs/cli_pinned/reviewed_FINAL.csv         artifact đóng băng, sha 1d97b2e2…
runs/cli_pinned/freeze.json                hash + 3 case
runs/cli_pinned/export_*.json              verdict của 2 lượt /export thật
runs/cli_pinned/afterward_verdict.json     634 dòng bị centring ghi đè
runs/cli_pinned/lexical_drift.json         0/12 vs 12/12
runs/cli_pinned/std_*.csv, std_vs_*.json   lineage 0,5240 chạy lại
```

Không có file production nào bị sửa trong phiên khảo sát này.
