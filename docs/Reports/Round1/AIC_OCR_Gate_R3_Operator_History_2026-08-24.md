# AIC OCR gate r3 — operator-only history và release runbook (2026-08-24)

> **OPERATOR ONLY — KHÔNG đưa file này vào reviewer packet.**
>
> Tài liệu này cố ý giữ lịch sử remediation để người vận hành hiểu vì sao r3
> tồn tại. Reviewer mới phải chỉ nhận allowlist ở mục 6 và không được đọc file
> này, protocol/template r2, silver cũ, PR comments hay `runs/ocr/*`.

## 1. Trạng thái tại thời điểm tạo remediation

- PR #65 head dùng làm base: `aa8cf3c6f35bf6c5f1a3b6290bbbda87f23bffc3`.
- Production corpus authority đã được Làn B chốt ở packet r2:
  `80776 shots / rows_sha256=0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532 / data/aic_corpus_so400m_reshot`.
- Production ordering input:
  `runs/pre_t32_baseline_lock_20260824_80776_v2/ranked_production.csv`,
  SHA-256 `ba14ce0b0b4609590034e0822fbf63b873cceeb32f8e3903decab2cffe4a217c`.
- Benchmark SHA-256:
  `615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563`.
- Human adjudication vẫn là **0/7**. Không có nhãn nào được suy diễn hoặc điền
  thay reviewer trong remediation này.

## 2. Lịch sử đã loại khỏi reviewer packet

Hai ghi chú sau từng nằm trong `ocr_gate_protocol_r2.json`; từ r3 chúng chỉ còn
ở tài liệu operator-only này:

1. q4 từng liên quan tín hiệu OCR `LONDON ZOO / ZSL` và cần được re-ground hoàn
   toàn bằng bằng chứng non-OCR.
2. q3 từng có cửa sổ 866,9–868,6 giây không chứa mapped keyframe nhưng vẫn mang
   nhãn LOW trong lịch sử cũ.

Reviewer r3 không được biết hai kết quả trên trước khi hoàn tất review. Protocol
r3 chỉ được chứa hướng dẫn trung tính về nguồn được phép và nguồn bị loại trừ.

## 3. Contract r3 đã bổ sung

`scripts/aic_ocr_gate_labels.py` dùng `schema_version=3` và
`packet_version="r3"`, với default output versioned:

- `data/eval/ocr_gate_protocol_r3.json`;
- `data/eval/ocr_gate_adjudication_r3.jsonl`;
- `data/eval/silver_ocr_gate_r3.jsonl`;
- `runs/ocr_gate_r3/` (có thể đổi thành tên release chi tiết hơn qua `--out`).

Contract fail-closed mới:

- protocol r3 bắt buộc seal một authority dành **đúng một query q3**
  (`query-p1-3-qa`);
- authority chỉ cho phép basis `no_query_signal`; không cho phép `no_artifact`,
  token hit, hay window bằng/nằm trong OCR-derived window;
- authority pin exact benchmark SHA và ranked SHA;
- authority cấm mọi key có thể rò đáp án/nhãn;
- `approved_by` phải là danh tính thật, `approved_utc` phải là UTC và không được
  sau `protocol.sealed_utc`;
- authority phải khai báo approver khác adjudicator, và validator kiểm tra lại
  điều này trên từng row;
- trước production seal, authority phải đã tracked, không đổi so với `HEAD`;
- check/build chủ động rehash authority, toàn bộ sheet/index, benchmark, ranked
  và excluded OCR artifact;
- sheet set phải bằng chính xác query set;
- history marker trong bất kỳ phần nào của reviewer-facing protocol làm packet
  bị BLOCKED.

## 4. Authority q3 phải được phê duyệt trước khi seal

Tạo file versioned:

`data/eval/ocr_gate_q3_manual_authority_r3.json`

Nội dung bắt buộc (điền danh tính và thời điểm thật, không dùng placeholder):

```json
{
  "schema_version": 1,
  "authority_id": "q3_manual_non_ocr_fallback_r3",
  "decision": "ALLOW_MANUAL_NON_OCR_FALLBACK",
  "scope": {
    "query_ids": ["query-p1-3-qa"],
    "allowed_bases": ["no_query_signal"],
    "forbidden_bases": [
      "no_artifact",
      "quoted",
      "tokens",
      "ocr_window_equal",
      "ocr_window_subset"
    ]
  },
  "benchmark_sha256": "615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563",
  "ranked_sha256": "ba14ce0b0b4609590034e0822fbf63b873cceeb32f8e3903decab2cffe4a217c",
  "requirements": [
    "new named reviewer",
    "exact sealed q3 sheet cited",
    "official keyframes/map/full context reviewed",
    "no runs/ocr input",
    "no old silver/history/expected answer"
  ],
  "independence": {
    "approver_must_differ_from_adjudicator": true,
    "approval_precedes_protocol_seal": true
  },
  "approved_by": "DANH_TINH_THAT_CUA_APPROVER",
  "approved_utc": "YYYY-MM-DDTHH:MM:SSZ",
  "rationale": "Authorise a manual non-OCR circularity path only for real q3 because its query shape yields no usable OCR comparison signal."
}
```

Approver chỉ phê duyệt **thủ tục fallback**, không chấm q3 và không ghi bất kỳ
expected video, frame/window, answer text, confidence hay label nào vào authority.
Commit file authority trước khi chạy `plan`. Người có tên trong `approved_by`
không được là người sau đó điền `adjudicator` trong row q3.

## 5. Lệnh phát hành r3

Chạy từ checkout sạch ở commit đã chứa code/test r3 và authority đã phê duyệt:

```powershell
$env:PYTHONUTF8 = '1'
python scripts/aic_ocr_gate_labels.py plan `
  --ranked runs/pre_t32_baseline_lock_20260824_80776_v2/ranked_production.csv `
  --benchmark data/eval/benchmark_r1.jsonl `
  --seed 80776 `
  --top 30 `
  --reuse-sheets-protocol data/eval/ocr_gate_protocol_r2.json `
  --out runs/ocr_gate_20260824_80776_r3 `
  --protocol data/eval/ocr_gate_protocol_r3.json `
  --template data/eval/ocr_gate_adjudication_r3.jsonl `
  --corpus-authority '80776 shots / rows_sha256=0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532 / data/aic_corpus_so400m_reshot' `
  --ranked-authority production_order `
  --override-authority q3_manual_non_ocr_fallback_r3=data/eval/ocr_gate_q3_manual_authority_r3.json
```

`--reuse-sheets-protocol` là fallback có kiểm chứng cho máy không có archive
keyframe ~200 GB. Tool rehash toàn bộ r2 seal, yêu cầu cùng benchmark/ranked/
corpus/order/query set, kiểm tra đủ 30 ảnh mỗi query, `answer_text` rỗng và không
có history marker; sau đó chỉ copy JPG byte-identical và tái ghi index với path
r3. Protocol/template r2 và ghi chú lịch sử của chúng không đi vào reviewer
packet.

Không dùng `--allow-dirty` cho production packet. Không dùng `--overwrite` sau
khi reviewer đã bắt đầu chấm. Sau khi sinh packet, verify toàn bộ SHA từ fresh
checkout rồi commit protocol/template/sheets/index r3 bằng explicit paths.

## 6. Reviewer packet allowlist

Chỉ giao các artifact sau cho một reviewer mới chưa xem OCR/history/expected
answers:

1. `data/eval/benchmark_r1.jsonl`;
2. `data/eval/ocr_gate_protocol_r3.json`;
3. `data/eval/ocr_gate_q3_manual_authority_r3.json`;
4. `data/eval/ocr_gate_adjudication_r3.jsonl`;
5. `runs/ocr_gate_20260824_80776_r3/sheets/*.jpg`;
6. `runs/ocr_gate_20260824_80776_r3/sheets/*.json`;
7. official keyframe/map/full-context media cần thiết để tự ground bằng non-OCR
   evidence.

Không giao `docs/Reports/*`, protocol/template r1-r2, silver cũ,
`scripts/aic_make_silver.py`, PR comments hay `runs/ocr/*`.

Reviewer điền đủ 7 row. Riêng q3, nếu verdict là GROUNDED qua manual non-OCR
route, row phải ghi:

```json
"circularity_override": {
  "reason": "independently grounded from sealed non-OCR evidence",
  "authority": "q3_manual_non_ocr_fallback_r3"
}
```

Các field còn lại vẫn phải dựa trên review thật; authority không cấp sẵn đáp án.

## 7. Check, build và handoff sau human review

```powershell
python scripts/aic_ocr_gate_labels.py check `
  --protocol data/eval/ocr_gate_protocol_r3.json `
  --adjudication data/eval/ocr_gate_adjudication_r3.jsonl

python scripts/aic_ocr_gate_labels.py build `
  --protocol data/eval/ocr_gate_protocol_r3.json `
  --adjudication data/eval/ocr_gate_adjudication_r3.jsonl `
  --out data/eval/silver_ocr_gate_r3.jsonl
```

Chỉ khi `check` GREEN đúng 7/7, `build` thành công, fresh-checkout replay pass và
cross-lane reviewer trả GO thì mới tiếp tục acceptance/T3.2. Trước các điều kiện
đó, trạng thái vẫn là **NO-GO / T3.2 BLOCKED**.

## 8. Release evidence sau approval

- Authority: `github:TienPhus`, approved UTC `2026-08-24T03:35:52Z`, profile
  `https://github.com/TienPhus`.
- Authority commit: `9fc86fb`; generation implementation commit: `0d03f3c`.
- Protocol sealed UTC: `2026-08-24T03:43:57+00:00`;
  `git_dirty=false`, `sheet_generation=validated_copy_of_previously_sealed_sheets`.
- Protocol SHA-256:
  `863c905d3d125290db0ffb1e8c78de4d8c26c20f654e0da6093a5aa8c4a5072a`.
- Empty adjudication-template SHA-256:
  `140568ca1c186c1d2a8a460ebda711acee83e21959e2e2e546e40ac24ba910e7`.
- Authority SHA-256:
  `4889f59de7caf456bee627b273a5dfc74d1be755e47687a519d52071f2a85cfb`.
- 7/7 r3 JPG byte-identical với 7 sheet đã seal ở r2; r3 index được bind lại
  sang r3 path.
- 7 index, 210/210 rows, 0 missing image, 0 non-empty `answer_text`, 0 history
  marker.
- `check` trên template nguyên trạng: exit 1, `GROUNDED 0/7`, `GATE RED`; không
  có lỗi seal/BLOCKED. Đây là kết quả đúng trước human adjudication.
- Regression sau route reuse: 56 targeted pass; full suite 1.358 pass, 7 skip,
  407 subtests pass; một warning `faster-whisper` optional.

## 9. Lane A operator observation sau khi mở q3 sheet

Ghi nhận UTC `2026-08-24T03:56:08Z`: Lane A operator báo đã xem đủ top-30
trong `runs/ocr_gate_20260824_80776_r3/sheets/query-p1-3-qa_rank.jpg`
(SHA-256 `5fc6d52468f716c3b33d27ee7719f904cf998afe7c9c844435d6047fbdb55219`)
và không thấy candidate nào khớp đầy đủ sự kiện cá đặt lên cân rồi cá cùng loại
được cầm đuôi.

Phân loại operator-only: **preliminary `UNRESOLVABLE` / retrieval miss trong
top-30**. Không phân loại `NOT_IN_CORPUS`, vì top-30 không chứng minh sự kiện
vắng khỏi toàn bộ corpus. Observation này không phải independent adjudication:
operator đã tiếp xúc history và không cung cấp named reviewer identity. Do đó
không chép nó vào `ocr_gate_adjudication_r3.jsonl`, không giao mục này cho
reviewer mới và không dùng nó để build silver. Packet r3 pristine vẫn ở commit
`ad5ee26`; kết quả này giữ gate RED và yêu cầu retrieval remediation versioned
tiếp theo thay vì ép q3 thành `GROUNDED`.

## 10. User-directed update vào adjudication chính thức

Theo yêu cầu trực tiếp sau observation ở mục 9, working adjudication r3 đã được
điền với attribution `Lane A operator (user-directed, non-independent)`; đây
không phải independent-human completion và không thay thế packet pristine ở
commit `ad5ee26`:

- q4: `GROUNDED`, rank 1 — `L22_V021`, n=110, frame=10871, 362,367 s;
- q9: `GROUNDED`, rank 1 — `L21_V003`, n=252, frame=26220, 1048,8 s;
- q15: `GROUNDED`, rank 1 — `L21_V006`, n=7, frame=561, 18,7 s;
- q3: `UNRESOLVABLE` — không có complete match trong top-30;
- q12: `UNRESOLVABLE` — không có correct keyframe trong top-30;
- q17: `UNRESOLVABLE` — rank 4 đúng video `L22_V008`, nhưng n=63 tại 243,6 s
  lệch correct moment nhiều giây;
- q23: `UNRESOLVABLE` theo AI visual review do user chỉ định — không candidate
  nào trong top-30 khớp đầy đủ sơ đồ ba tầng cam/xanh dương/xanh lá.

`check` sau khi điền sáu observation ban đầu: exit 1, 3/7 `GROUNDED`, 3
`UNRESOLVABLE`, q23 trống.
q4 và q15 còn RED vì selected window nằm trong naive-OCR window mà không có
authority tương ứng; q9 không trùng naive window nhưng numeric `answer_text`
chưa được cung cấp. Không build silver và không diễn giải snapshot này thành
independent gate pass.

## 11. Owner accept và AI visual review q23

UTC `2026-08-24T04:07:49Z`, theo chỉ thị trực tiếp “Accept không blocked nữa”,
machine-side remediation r3 được ghi nhận là owner-accepted và q23 được Codex
xem trên sheet đã seal. Không có candidate nào trong 30 rank khớp đầy đủ mô tả
giáo viên cùng sơ đồ ba tầng gồm nhóm cam, khối xanh dương giữa và nhóm xanh lá.
Row q23 vì vậy được ghi `UNRESOLVABLE`, attribution
`Codex AI visual reviewer (user-directed, non-independent)`.

“Accept” ở đây đóng acceptance của remediation/packet và xác nhận không còn lỗi
seal dạng `BLOCKED`; nó không biến AI observation hay operator observation thành
independent-human evidence, không đổi exact quorum 7/7, và không cấp ground truth
đang thiếu. Validator vẫn là authority cho bước tiếp theo; nếu `check` RED thì
`build` và T3.2 production promotion vẫn phải dừng theo plan.

Kết quả verify sau cập nhật:

- adjudication SHA-256:
  `f546b9f58926db7f8a33f31fbb131c610d89a2bfe2cda56a2cbec8b59251cc83`;
- `check`: exit 1, không có dòng `BLOCKED`, `GROUNDED 3/7`,
  `UNRESOLVABLE 4`, `GATE RED`;
- q4 và q15 vẫn trượt circularity check; q3, q12, q17 và q23 không có ground
  truth hợp lệ trong observation hiện tại;
- `build` từ chối và không tạo output;
- regression `tests/test_aic_ocr_gate_labels.py`: 56 pass với `PYTHONUTF8=1`.
