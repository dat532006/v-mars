# PR #65 post-remediation re-audit — 2026-08-24

Audited PR head: `c1443a31e98ce6ab4cbac8fcd20c56ee3cea54b1`

Previous audit/report commit: `a68daa0c341a9dff0036804aaaaadc3b13d25a3a`

## 1. Verdict

```text
IMPLEMENTATION BLOCKED — DO NOT FREEZE
NO-GO FOR T3.2 OCR INTEGRATION
```

Remediation mới đã đóng đúng phần **production corpus authority** và tái lập được hai control channel trên corpus 80.776-shot. Tuy nhiên cross-lane gate vẫn RED vì:

1. human adjudication vẫn là 0/7;
2. sealed human packet vẫn pin baseline 51.642-shot/q16 cũ, không phải baseline authority mới;
3. validator chưa bind evidence vào exact sheet/index đã seal và q3 circularity vẫn có đường không chạy nhưng không RED;
4. baseline mới không tái lập được raw input SHA từ commit đã pin do trạng thái EOL hỗn hợp;
5. historical `control_lock_r1.json` và dòng tương ứng trong `EVIDENCE_SHA256.txt` bị replace in-place, trái luật versioned/new-output của integration brief;
6. một số producer/model/translation provenance vẫn `UNKNOWN` như addenda tự ghi.

Theo stop conditions, T3.2 và các phase sau T3.2 không được bắt đầu.

## 2. Git integration

PR #65 đã được fetch và integration branch được fast-forward an toàn:

| Mốc | SHA |
| --- | --- |
| Previous integration head | `a68daa0c341a9dff0036804aaaaadc3b13d25a3a` |
| Tool/gate remediation | `02aa7d51eda1c09b2e0823d1ffa81e5ab79c6e80` |
| Keyframe digest | `36b6c5de930b593a5bd8eee78dc33efd7270c76c` |
| Merged remediation | `119df0f38d4c7e026021f80cc2e0f96d1425d291` |
| Production-order export | `80b051280476e0b1a1f72853b5c188caaf613e7c` |
| Merged-head baseline base | `0d51a442ffe5d8a535dfae55399b039f5a2ab67d` |
| Audited PR head | `c1443a31e98ce6ab4cbac8fcd20c56ee3cea54b1` |

Fast-forward only; không conflict, cherry-pick, force, rebase hoặc mutation original worktree.

## 3. Remediation gate table

| Gate | Evidence hiện tại | Verdict |
| --- | --- | --- |
| Leader xác nhận production authority | `80776`, rows SHA `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532`, path `data/aic_corpus_so400m_reshot` | **PASS** |
| External corpus tại máy audit | 177.321 rows, 80.776 shots, 873 videos; features SHA `34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f`; meta khớp bytes | **PASS** |
| New baseline output structure | 3 arm × 2.500 rows; 25 query × top-100; no rank gap/duplicate; RRF recompute 0 mismatch | **PASS** |
| `ranked_production.csv` | 2.500 rows, exact production transform; khác raw tại 1.607 vị trí/23 query | **PASS** |
| Baseline `HASHES.txt` | 5/5 checksum đúng | **PASS** |
| Raw control replay | 18/18 byte-identical; `d27e57f2c73ceb91a27f6a677006cc811c582858117075de59465bbd36270058` | **PASS** |
| Production-order control replay | 18/18 byte-identical; `60419772e92fa4a22b60e30aee2e09747f8dcafaffccbecf41265eaff5c5539d` | **PASS** |
| Evidence manifest | 537/537 checksum entries đúng, 0 missing/mismatch | **PASS; claim “538” lệch 1** |
| Keyframe input digest | 177.321 files, 30.778.097.423 bytes, combined SHA `78953f9c94784269a086eaadc86d16818051915ad80e80ee4d78c6146440930b` | **PASS cho bytes hiện có** |
| Exact 7/7 enforcement | `gate_quorum`, duplicate/n/evidence-SHA checks đã được thêm | **PARTIAL PASS** |
| Current adjudication | 7 rows đều null; 0 GROUNDED; silver absent; check exit 1 | **FAIL** |
| Human packet authority | Protocol vẫn pin old ranked SHA `9b4925e4…`, không phải new `8c17b7a0…`/production `ba14ce0b…` | **FAIL** |
| Sealed evidence binding | `_load_for_check` chỉ verify benchmark; không verify ranked/sheet/index/excluded digests và không bind cited sheet vào protocol entry | **FAIL** |
| Circularity fail-closed | q3 chỉ tạo 1 token trong khi threshold là 2, rơi vào `no_hits` không fatal; missing artifact cũng chỉ là note | **FAIL/PARTIAL** |
| Clean baseline reproducible from pinned commit | Raw input SHA trong RUN không khớp committed bytes do EOL hỗn hợp; production lock ghi dirty | **FAIL** |
| Historical artifact immutability | `control_lock_r1.json` và evidence hash line bị replace in-place | **FAIL** |

## 4. Production corpus and control replay

Authority đã được Leader Làn B xác nhận rõ:

```text
PRODUCTION_CORPUS_AUTHORITY=80776
ROWS_SHA256=0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532
CANONICAL_PATH=data/aic_corpus_so400m_reshot
PROMOTION_DECISION=existing authority
```

Runtime độc lập trên chính external corpus của máy audit:

```text
raw_core         18/18 byte-identical — GATE GREEN
production_order 18/18 byte-identical — GATE GREEN
```

Điểm blocker corpus 51.642-vs-80.776 của audit trước đã đóng. Không có evidence ranking code regress.

## 5. Human gate remains RED

Runtime:

```text
sealed queries 7
GROUNDED       0/7
GATE RED
exit           1
```

`data/eval/ocr_gate_adjudication.jsonl` vẫn là template 7 dòng trống; `data/eval/silver_ocr_gate_r1.jsonl` không tồn tại. Không nhãn nào được suy diễn hoặc tự điền trong re-audit này.

Code mới đã sửa các lỗi cũ sau:

- exact quorum 7/7;
- `NOT_IN_CORPUS`/`UNRESOLVABLE` không còn là pass;
- duplicate query và sai `n ↔ query_id` bị block;
- evidence thiếu/mismatch SHA bị block;
- override thiếu lý do bị RED.

Nhưng packet và enforcement vẫn chưa đủ để giao người chấm.

## 6. Human packet is stale

Protocol hiện pin:

```text
runs/pre_t32_baseline_lock_20260823/ranked.csv
sha256 9b4925e44468b93103fc3b0f30d2964343985783fba47e392532a4b14a73dfb7
```

Authority mới có:

```text
raw ranked sha256        8c17b7a06b0a2aab6cca4886d93edfdcb0d16428016d783359470578d09b46c1
production ranked sha256 ba14ce0b0b4609590034e0822fbf63b873cceeb32f8e3903decab2cffe4a217c
```

Top-30 old-vs-new đều đổi:

| Query | Vị trí top-30 đổi | Set overlap |
| --- | ---: | ---: |
| q3 | 21 | 26/30 |
| q4 | 18 | 28/30 |
| q9 | 18 | 29/30 |
| q12 | 25 | 24/30 |
| q15 | 11 | 29/30 |
| q17 | 23 | 26/30 |
| q23 | 17 | 26/30 |

Do đó không được dùng 7 sheet cũ để adjudicate production baseline mới. Cần quyết định rõ packet phải phản ánh `raw_core` hay `production_order`; với acceptance production, mặc định hợp lý là production ordering, nhưng authority này phải được ghi explicit trong protocol.

## 7. Remaining validator defects

`_load_for_check()` hiện chỉ rehash benchmark. Nó chưa:

- verify `ranked_path ↔ ranked_sha256`;
- verify JPG/index trong `protocol.sheets`;
- verify excluded OCR artifact digest;
- bind evidence của query vào exact path + SHA trong sealed protocol;
- chặn absolute path/path traversal.

Yêu cầu “filename chứa query id” cộng self-declared SHA chưa chứng minh reviewer nhìn đúng sheet đã seal.

Circularity còn partial:

- q3 chỉ có content token `loai`; `NAIVE_MIN_TOKENS=2`, nên detector không thể hit nhưng trả `no_hits` như một note không fatal;
- missing OCR artifact cũng không fail-closed;
- detector chỉ bắt window bằng đúng `[min_hit,max_hit]`, không bắt subset OCR-derived window;
- override có lý do là procedural escape hatch, không phải machine proof of independence.

## 8. Baseline provenance/EOL failure

`RUN.json` pin `git_commit=0d51a44`, `git_dirty=false`, nhưng raw SHA không phải property của commit đó:

| Input | RUN SHA | Git blob SHA tại `0d51a44` và `c1443a3` | Current worktree SHA |
| --- | --- | --- | --- |
| benchmark | `045b1ae25508…` | `615331ba50d3…` | `045b1ae25508…` |
| query-en | `20eee212d55d…` | `20eee212d55d…` | `efeb253e517a…` |
| `aic_arm_raw.py` | `06af09711fbe…` | `09e7995c6d1e…` | `06af09711fbe…` |

`git ls-files --eol` cho thấy index LF nhưng current worktree CRLF. `.gitattributes` được đổi mà input cũ không được rematerialize; Git stat/index vẫn báo clean. Vì vậy `git_dirty=false` không chứng minh run dùng đúng committed raw bytes, và fresh checkout từ pinned commit không tái lập được 2/3 SHA đã ghi chỉ từ commit/config hiện có.

Thêm nữa:

- `control_lock_r1.json.channels.production_order.git_dirty=true`;
- hai persisted verification report đều ghi `git_dirty=True`.

Output ranking/control hiện tự nhất quán, nhưng claim “clean reproducible baseline from merged commit” chưa đạt strict provenance gate.

## 9. Historical artifact overwrite

Remediation dùng `--replace` trên `data/eval/control_lock_r1.json`:

```text
old r1 evidence hash 19f499de2b2f79fd57f72007f6079a4692f1a5d8db6f40d5043dbd9a6cc6aee2
new r1 evidence hash a1f8817c27103d1047331d602d9f2ae1dd9bf4465cb7c64ea07c86da4a0659cd
```

`runs/EVIDENCE_SHA256.txt` cũng thay dòng hash cũ bằng hash mới rồi thêm block. Git history có thể recover bản cũ, nhưng điều đó không đáp ứng rule “historical/sealed artifact read-only” và “generated output phải dùng path mới”. Remediation tiếp theo phải dùng versioned lock/manifest mới và explicit supersession, không replace `r1` thêm lần nữa.

## 10. Remaining UNKNOWN provenance

Keyframe byte digest đã được ghi, nhưng addenda vẫn giữ đúng các UNKNOWN:

- producer long-run working-tree state;
- model-weight hash;
- VietOCR revision/version;
- actual GPU identity;
- translation model revision/config/human review.

Addenda tự ghi producer code/config là P0 UNKNOWN và bản dịch chặn tái lập hết đường. Các UNKNOWN này không được đổi thành PASS chỉ nhờ payload count/hash.

## 11. Validation run in this re-audit

| Check | Result |
| --- | --- |
| Evidence manifest | 537/537 PASS |
| Baseline `HASHES.txt` | 5/5 PASS |
| Raw control | 18/18 PASS |
| Production control | 18/18 PASS |
| Human gate | 0/7, exit 1, RED |
| Targeted remediation pytest | 55 passed, 2 skipped in 51.98s |
| Ruff check | PASS |
| Ruff format check | 7 files already formatted, PASS |
| PR #65 current CI | 5/5 checks SUCCESS |
| Integration worktree before report | clean |

Không chạy full local suite, E2E, restart/recovery, preflight, pack hoặc rehearsal vì mandatory pre-T3.2 gate đã RED. Không được dùng CI/unit PASS để supersede data/provenance/human failures.

## 12. Required remediation before another cross-lane audit

1. Tạo **new versioned** baseline/lock/evidence paths; không replace `r1` hoặc historical manifest thêm lần nữa.
2. Dùng clean fresh worktree sau EOL policy; rematerialize inputs, pin raw bytes/blob/config và rerun baseline/control atomically để mọi provenance record là clean.
3. Chốt packet authority là production ordering hoặc raw ordering, ghi explicit.
4. Regenerate protocol + 7 JPG/index từ exact new authority bytes vào path mới.
5. Validator phải rehash ranked, all protocol sheets/index, excluded artifact và bind mỗi evidence citation vào exact sealed path+SHA.
6. Fix q3 one-token/no-artifact/subset-window circularity paths và thêm tests tương ứng.
7. Sau đó mới giao packet cho reviewer người mới, không được xem OCR/history, adjudicate đủ 7/7.
8. Build silver mới vào path mới, chạy acceptance fail-closed, rồi re-audit từ đầu.

## 13. T3.2 and remaining plan

```text
T3.2              NOT STARTED — BLOCKED
OCR benchmark     NOT RUN
E2E               NOT RUN
restart/recovery  NOT RUN
live preflight    NOT RUN
pack dry-run      NOT RUN
25-query rehearsal NOT RUN
freeze            DO NOT FREEZE
```

## 14. Data/code protection

Phiên re-audit chỉ fetch và fast-forward integration worktree, chạy read-only checks/tests, rồi tạo report mới này. Không sửa production code/data/artifact. Test scratch nội bộ đã tự dọn; external basetemp không còn. Original dirty worktree không checkout/pull/merge/stash/reset/clean/commit.

## 15. Exact next action

Làn B cần phát hành remediation versioned cho baseline/protocol/validator theo §12; song song, chỉ sau khi packet mới đã seal, giao cho một reviewer người mới độc lập chấm đủ 7/7. Sau khi cả hai hoàn tất mới được yêu cầu cross-lane audit tiếp và cân nhắc T3.2.
