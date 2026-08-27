# AIC Push-Safe Worktree Cleanup — 2026-08-27

## Kết quả

Đợt dọn dẹp kết thúc ở trạng thái **PARTIAL**: toàn bộ 32 Git worktree đủ điều kiện đã được xóa bằng `git worktree remove`; 28 worktree còn lại được giữ vì primary, dirty/untracked, có evidence ngoài Git, có junction/reparse-point, hoặc có commit chưa được bảo toàn trên nhánh archive duy nhất. Một metadata worktree mồ côi (`wt_r5`) đã được dọn bằng `git worktree prune --verbose --expire=now`.

- Ổ C trước: 14.457634 GiB trống (4.822869%).
- Ổ C sau khi xóa worktree: 18.494415 GiB trống (6.169485%).
- Thu hồi thực tế: 4.036781 GiB; ước tính từ 32 worktree: 3.389594 GiB.
- Mục tiêu 20 GiB hoặc 15% chưa đạt; không mở rộng sang Temp, Recycle Bin hoặc folder thường.
- Primary fingerprint trước/sau: `c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea`; 9,216 records; 0 racy path; Git status stderr 0 byte.
- 10/10 vùng dữ liệu bảo vệ khớp tuyệt đối trước/sau; không có lỗi hoặc mục bị thiếu.

## Git remote và bảo toàn code

- Remote: `origin` — `https://github.com/dat532006/v-mars.git`.
- Số remote head lúc audit: 48.
- Nhánh archive duy nhất dùng để bảo toàn chuỗi code: `archive/worktree-cleanup-20260827/postrem-performance-evidence-review-c57db72`.
- Code anchor trước commit báo cáo: `c57db7209fad5a611257a1e75c6d13aac1871573`.
- 9/9 important SHA là tổ tiên của code anchor trên remote.
- 40 nhánh local từng được push riêng đã được xóa chính xác khỏi remote theo yêu cầu sửa scope; 40 nhánh local vẫn được giữ; không có remote ref ngoài allowlist bị xóa.
- Sau sửa scope, `git ls-remote --heads origin` xác nhận chỉ có 1 nhánh dưới `archive/worktree-cleanup-20260827/*`; 40/40 nhánh thừa không còn.
- Force-push, xóa local branch và xóa tag: không dùng.
- Báo cáo này được thêm bằng một commit docs-only trên chính nhánh archive, không tạo nhánh remote thứ hai và không merge.

## Inventory ban đầu và quyết định

Ban đầu có 61 registered worktree và 50 top-level AIC filesystem directory. `Clean` và `Untracked` là trạng thái tại pre-delete audit. `Size GiB` không đi theo junction target.

| Worktree | HEAD | Branch | Clean | Untracked | Phân loại pre-delete | Kết quả | Size GiB |
|---|---|---|---:|---:|---|---|---:|
| `C:\tmp\ai-challenge-w2-llm-review` | `35286750` | `detached` | False | 0 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.003 |
| `C:\tmp\aic-demo-local` | `9575399a` | `detached` | False | 24 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.040 |
| `C:\tmp\aic-demo-remote` | `9cb4f9df` | `detached` | False | 1 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.435 |
| `C:\tmp\vmars-multimedia-w2` | `f877666e` | `feature/W2-multimedia-vietnamese-ocr` | False | 0 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.003 |
| `C:\tmp\vmars-pr54-review` | `17927c58` | `detached` | False | 0 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.007 |
| `C:\Users\Admin\AppData\Local\Temp\aic_lane_a_pre_t32_20260823\baseline_8816` | `8816f006` | `detached` | False | 0 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.083 |
| `C:\Users\Admin\AppData\Local\Temp\aic_phase2b_source_identity_exact_lf_26ac2b5` | `26ac2b56` | `detached` | False | 12 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.106 |
| `C:\Users\Admin\AppData\Local\Temp\claude\C--Users-Admin-Code-AI-Challenge\0c17df09-5200-4089-8fae-00a0864085cd\scratchpad\wt_gov` | `33a49c5d` | `local/search-v2-phase2b-latency-governance` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | KEPT_UNVERIFIED_REMOTE | 0.106 |
| `C:\Users\Admin\AppData\Local\Temp\claude\C--Users-Admin-Code-AI-Challenge\297dbecb-2cfd-4f71-9e77-0d4312dc9994\scratchpad\wt_1d68109` | `1d681090` | `detached` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\AppData\Local\Temp\claude\C--Users-Admin-Code-AI-Challenge\297dbecb-2cfd-4f71-9e77-0d4312dc9994\scratchpad\wt_27c6484` | `27c64840` | `detached` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\AppData\Local\Temp\claude\C--Users-Admin-Code-AI-Challenge\297dbecb-2cfd-4f71-9e77-0d4312dc9994\scratchpad\wt_9e5031d` | `9e5031d5` | `detached` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\AppData\Local\Temp\claude\C--Users-Admin-Code-AI-Challenge\297dbecb-2cfd-4f71-9e77-0d4312dc9994\scratchpad\wt_diag` | `0d7247eb` | `local/search-v2-phase2b-semantic-failure-diagnosis` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\AppData\Local\Temp\claude\C--Users-Admin-Code-AI-Challenge\3cc9da02-2519-4296-9e67-1414ec5f54fd\scratchpad\wt_r5` | `3cba2a34` | `Cuong/pr59-acceptance-round6` | False | — | KEEP_UNKNOWN | PRUNED_STALE_METADATA | 0.000 |
| `C:\Users\Admin\AppData\Local\Temp\claude\C--Users-Admin-Code-AI-Challenge\6d0efcb5-6377-4711-b7bf-1278418cae88\scratchpad\wt_latency_arch` | `110d76c1` | `local/search-v2-phase2b-latency-architecture-decision` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.107 |
| `C:\Users\Admin\Code\AI Challenge` | `0cf6576e` | `Cuong/aic-prelim-r1` | False | 9214 | KEEP_PRIMARY | KEPT | 19.324 |
| `C:\Users\Admin\Code\AI Challenge-lane-a-pre-t32-remediation` | `0cf6576e` | `local/lane-a-pre-t32-remediation` | True | 0 | KEEP_JUNCTION_RISK | KEPT | 0.089 |
| `C:\Users\Admin\Code\AI Challenge-post-lanes` | `aa8cf3c6` | `local/aic-post-lanes-integration` | True | 0 | KEEP_NON_GIT_EVIDENCE | KEPT | 0.095 |
| `C:\Users\Admin\Code\AI Challenge-postrem-performance-evidence-review-20260827` | `c57db720` | `detached` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-postrem-semantic-pass-review-01a042ac` | `adfa34a7` | `codex/search-v2-phase2b-postrem-semantic-pass-independent-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-pr65-r2-audit` | `1171baa1` | `detached` | False | 12 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.099 |
| `C:\Users\Admin\Code\AI Challenge-pr65-r3` | `f093d026` | `codex/pr65-r3-remediation` | False | 1 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.108 |
| `C:\Users\Admin\Code\AI Challenge-primary-v2-fingerprint-reconciliation` | `0af23f9d` | `codex/primary-v2-fingerprint-reconciliation` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-bounded-performance-independent-review` | `22cc4309` | `codex/search-v2-bounded-performance-independent-review` | False | 24 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.112 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-canonical-harness-remediation` | `d840b9f0` | `codex/search-v2-phase2b-canonical-harness-remediation` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-canonical-harness-review` | `f5824d93` | `codex/search-v2-phase2b-canonical-harness-independent-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-perclue-en-authority` | `8798cb9b` | `codex/search-v2-perclue-en-authority` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-perclue-en-authority-lock` | `096f7fa4` | `codex/search-v2-perclue-en-authority-lock` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-perclue-en-human-review` | `36ce4664` | `codex/search-v2-perclue-en-human-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-perclue-en-remediation` | `397e89a4` | `codex/search-v2-perclue-en-remediation` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase0b-lock` | `c7a8838f` | `codex/search-v2-phase0b-lock` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase0b-measurement` | `d5d6859d` | `codex/search-v2-phase0b-measurement` | False | 15 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.114 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase1a` | `90455e5f` | `codex/search-v2-phase1a` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.104 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase1b` | `ef3b87df` | `codex/search-v2-phase1b` | True | 0 | KEEP_NON_GIT_EVIDENCE | KEPT | 0.104 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase1b-authority` | `71d72060` | `codex/search-v2-phase1b-authority` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.104 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase1b-review` | `0e481346` | `codex/search-v2-phase1b-review` | True | 0 | KEEP_NON_GIT_EVIDENCE | KEPT | 0.104 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase1c` | `4ddac4c6` | `codex/search-v2-phase1c` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase1c-authority` | `4224118c` | `codex/search-v2-phase1c-authority` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase1c-review` | `fec8c517` | `codex/search-v2-phase1c-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2a` | `7b7269b0` | `codex/search-v2-phase2a` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2a-authority` | `0847e57c` | `codex/search-v2-phase2a-authority` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2a-review` | `ec4bdb94` | `codex/search-v2-phase2a-review` | True | 0 | KEEP_NON_GIT_EVIDENCE | KEPT | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b` | `c7a8838f` | `codex/search-v2-phase2b` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.105 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-final-p1-independent-review` | `7077e556` | `codex/search-v2-phase2b-final-p1-independent-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-final-p1-remediation` | `da82966d` | `codex/search-v2-phase2b-final-p1-remediation` | True | 0 | KEEP_NON_GIT_EVIDENCE | KEPT | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-independent-review` | `b3feaa74` | `codex/search-v2-phase2b-independent-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.108 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-lease-gap-independent-review` | `2937b91e` | `codex/search-v2-phase2b-lease-gap-independent-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-lease-gap-remediation` | `caefa38c` | `codex/search-v2-phase2b-lease-gap-remediation` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-performance-remediation` | `1d681090` | `codex/search-v2-phase2b-performance-remediation` | False | 24 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.107 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-promotion` | `c33868fc` | `codex/search-v2-phase2b-promotion` | True | 0 | KEEP_JUNCTION_RISK | KEPT | 0.108 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-promotion-rerun` | `da0e7f1b` | `codex/search-v2-phase2b-promotion-rerun` | True | 0 | KEEP_JUNCTION_RISK | KEPT | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-remediation` | `10a7494d` | `codex/search-v2-phase2b-remediation` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.108 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-remediation-independent-review` | `a9e93592` | `codex/search-v2-phase2b-remediation-independent-review` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-runtime` | `f5a5f061` | `codex/search-v2-phase2b-runtime` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.108 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-source-identity-remediation` | `d6b09286` | `codex/search-v2-phase2b-source-identity-remediation` | True | 0 | KEEP_JUNCTION_RISK | KEPT | 0.108 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-postrem-performance-20260827T175632` | `9b651aaa` | `detached` | True | 0 | KEEP_JUNCTION_RISK | KEPT | 0.107 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-postrem-performance-docs-20260827T175825` | `6ffac18e` | `codex/search-v2-postrem-performance-20260827` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-postrem-semantic-01a042ac` | `9b651aaa` | `detached` | True | 0 | KEEP_JUNCTION_RISK | KEPT | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-postrem-semantic-docs-01a042ac` | `368e2e2c` | `codex/search-v2-phase2b-postrem-semantic-evidence-20260827` | True | 0 | SAFE_TO_REMOVE_PUSHED_NOW | REMOVED | 0.106 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-primary-fingerprint-forensic` | `b5d9250a` | `codex/search-v2-primary-fingerprint-forensic` | False | 14 | KEEP_DIRTY_OR_UNTRACKED | KEPT | 0.133 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-q16-trake-authority` | `66cb623d` | `codex/search-v2-q16-trake-authority` | True | 0 | KEEP_NON_GIT_EVIDENCE | KEPT | 0.107 |
| `C:\Users\Admin\Code\AI Challenge-search-v2-source-identity-independent-review` | `9e5031d5` | `codex/search-v2-source-identity-independent-review` | True | 0 | KEEP_JUNCTION_RISK | KEPT | 0.107 |

Sau khi xóa 32 worktree và prune 1 metadata mồ côi, còn 28 registered worktree: `KEEP_PRIMARY=1`, `KEEP_DIRTY_OR_UNTRACKED=13`, `KEEP_NON_GIT_EVIDENCE=6`, `KEEP_JUNCTION_RISK=7`, `KEEP_UNVERIFIED_REMOTE=1`. Worktree báo cáo tạm thời không thuộc inventory ban đầu và sẽ được xóa sau khi push/xác minh báo cáo.

## Protected artifacts, junction và process audit

Các vùng sau được snapshot trước/sau bằng entry count, byte count, SHA-256 tree digest và error list; cả 10 đều không đổi:

| Tên | Entries | Bytes | Tree digest |
|---|---:|---:|---|
| RECOVERY_ROOT | 874 | 1,953,123 | `fdc97dc0f151ee206ed3ce1d2211ea2e769c0c41e3619605954d630931579363` |
| RECYCLE_BIN_ARM1 | 4 | 399,784,638 | `f2a2af9396c4328390f8f33ed30787d142879b6c2db3b53963443881ec835ecb` |
| TMP_GAP12 | 3 | 838,309,600 | `7bf73f35f375c1d48c7406938f4b062fe175b44ff761051dab8799e15c098f3e` |
| CANONICAL_HARNESS | 1 | 47,467 | `ec82f36f8ec4b9ead810911890d1a76b116694e7ade1a54587696c9915a031bd` |
| PARENT_HARNESS | 1 | 45,621 | `76de22322d0dcce5bb280d8183eb6691d1b8be2bc9387ebcc2f621ab16a88e63` |
| SURVIVING_ORIGINAL_HARNESS | 1 | 45,621 | `8c3bc24d494b4cdf330f879ff56344d1111ab34c6526001a10f3c7408e7e8445` |
| LAST_KNOWN_PASS_HARNESS | 1 | 46,335 | `38fcbad2b9771baa98efa98fe74a01aaa575725b18c21cf36bda9c8c27291a8a` |
| FRESH_SEMANTIC_EVIDENCE | 18 | 33,046,462 | `d9f70774cfba1f58860e845ca5f4a4bfed490486d46cf23b55ee3fbca71b278f` |
| FRESH_PERFORMANCE_EVIDENCE | 33 | 45,733,939 | `7dd3f8c753aead31b0c5895d38898340fc2ae589598f1fbf326aba1f19aae6f5` |
| PHASE0B_MEASUREMENT | 15 | 9,030,190 | `ff57fda0c526bc3681f47e161fd8add01f8340bb9e74ad9ed969f390bbdd5afe` |

Các worktree có reparse point hoặc process reference không được xóa. Process reference duy nhất trong nhóm giữ là process của phiên kiểm tra trên primary.

## Storage Sense và giới hạn cleanup

- Storage Sense enabled: `true` (`01=1`).
- Temp cleanup enabled: `true` (`04=1`).
- Recycle Bin cleanup enabled: `true` (`08=1`).
- Recycle Bin retention: 30 ngày (`256=30`).
- Low-space cadence: `2048=0`.
- `P0_STORAGE_SENSE_AUTHORITY_RISK=true` vì evidence authority duy nhất vẫn nằm trong Recycle Bin trong khi Storage Sense đang bật.
- Không chạy Storage Sense; không dọn Temp; không dọn Recycle Bin; không chạm recovery root.

## Các thao tác bị cấm không được dùng

`git clean`, `reset --hard`, `stash`, `rebase`, `merge`, force-push, `worktree remove --force`, recursive filesystem delete, xóa folder thường, `git gc`, object prune, reflog expiry, xóa local branch và xóa tag đều không được dùng. Việc xóa 40 remote branch là thay đổi scope trực tiếp từ người vận hành sau khi yêu cầu chỉ giữ một nhánh archive.

## Next action

Không tiếp tục xóa tự động 28 worktree còn lại. Cần người vận hành quyết định cách bảo toàn/khôi phục durable recovery authority, sau đó audit lại từng worktree dirty, evidence, junction và commit `33a49c5d3d256631f0bb4508f116d5d6074c71a5` trước một đợt cleanup mới.

`NEXT_ACTION=HUMAN_AUTHORIZE_DURABLE_RECOVERY_AUTHORITY_PRESERVATION_AND_RESTORATION`

**AIC PUSH-SAFE WORKTREE CLEANUP PARTIAL — UNSAFE OR UNVERIFIED WORKTREES PRESERVED**
