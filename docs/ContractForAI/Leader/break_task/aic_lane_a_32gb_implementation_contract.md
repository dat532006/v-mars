# Contract — AIC Làn A 32 GB sau Round 1

**Ngày bắt đầu:** 2026-08-22
**Task brief đã duyệt:** prompt `AIC — CODEX IMPLEMENTATION PROMPT — LÀN A — MÁY 32 GB` do user cung cấp
**Starting HEAD:** `e9fb3d94c766691180479fe562c205ba6c641a34`
**Rollback branch:** `backup/pre-lane-a-2026-08-22`

## 1. Phạm vi

Triển khai incremental các phần việc Làn A trong `docs/Reports/Round1/PlanSauDot1.md`,
theo authority: current code > PlanSauDot1 > Dot1fix > evidence Round 1.

### Nhóm A — Submission fail-closed

- `[NEW] scripts/aic_make_manifest.py`
- `[NEW] data/eval/manifest_r1.jsonl` (derived artifact; q16 unresolved)
- `[MODIFY] scripts/validate_submission.py`
- `[MODIFY/NEW]` tests manifest/validator liên quan

### Nhóm B — Human rescue

- `[MODIFY] backend/api/aic_routes.py` hoặc primitive tương đương nếu current code cần
- `[MODIFY] frontend/src/aic/**` cho preview, mapped snap, confirmation và source ledger
- `[MODIFY/NEW]` backend/frontend tests liên quan

### Nhóm C — Query/retrieval wiring

- `[MODIFY] backend/aic/service.py` và config/test tương đương
- Tokenizer-aware warning
- Chunking experiment profiles, không đổi production default
- TRAKE language/metadata wiring

### Nhóm D — Operator intake/review/preflight

- `[MODIFY] scripts/aic_import_btc_package.py` và current import/UI primitive
- Auto `query_en`, duplicate group, risk ordering
- `[NEW] scripts/aic_preflight.py`
- Tests fail-closed

### Nhóm E — OCR/timeline integration

- Chỉ nối OCR production khi có artifact Làn B hợp lệ; nếu thiếu ghi `WAITING_FOR_LANE_B`
- Search trong video phải duyệt toàn bộ official mapped keyframes, không lọc global top-100
- Không bật default/tuning không có benchmark

### Nhóm F — Release

- Full regression, E2E, independent release review
- `[NEW] docs/Reports/Round1/AIC_LaneA_32GB_Implementation_2026-08-22.md`
- Local commits theo semantic diff; không push

## 2. Safety invariants

- `docs/De_Thi/SOTUYEN1-bo-de-thi` và evidence/corpus/index lịch sử là read-only.
- Không destructive command, stash, rebase, force operation, push hoặc upload.
- Không ghi ngoài repo; không cài dependency.
- Không stage các dirty file có sẵn ngoài explicit task whitelist.
- Machine ranking immutable; human rescue dùng source riêng và vẫn qua provenance,
  collision, Q&A stale, freeze, pack, validator.
- q16 `n_events` không được tự quyết; unresolved phải fail closed.
- Không promote `DEFAULT_ARMS`, corpus default, OCR/fusion/dedupe default khi thiếu
  benchmark Làn B có identity/SHA/config đầy đủ.

## 3. Dependency gates

- `WAITING_FOR_HUMAN`: official q16 `n_events`.
- `WAITING_FOR_LANE_B`: benchmark, silver labels, raw-arm output, report, parity
  corpus và OCR production artifact.
- Task độc lập tiếp tục khi một dependency bị thiếu.

## 4. Test strategy

1. Baseline trước code: frontend tests/type/lint/build, backend AIC suite,
   ruff/format, validator known-good.
2. Targeted test sau mỗi micro-task.
3. Major regression sau mỗi nhóm.
4. Bảy E2E bắt buộc trong task brief.
5. Independent review; mọi BLOCKER/P0 phải được sửa trước handoff.

## 5. Approval state

User đã chỉ thị rõ `Start execution now`, `Không trả lời chỉ bằng plan` và không
hỏi lại routine engineering choice. Contract này ghi lại phạm vi đã được duyệt;
không tạo thêm approval gate trái với task brief hiện tại.
