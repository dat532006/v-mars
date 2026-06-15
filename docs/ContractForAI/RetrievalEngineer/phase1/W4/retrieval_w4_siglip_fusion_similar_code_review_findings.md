# CODE REVIEW FINDINGS — Retrieval W4: SigLIP + Fusion V2 + Search-Similar

> **Nhánh:** `feature/W4-retrieval-siglip-fusion-similar` · **Base:** `origin/develop` (`a310972`)
> **Reviewer:** Independent Retrieval reviewer (READ-ONLY) · **Ngày:** 2026-06-16
> **Author branch:** Cường / Retrieval Engineer (commit `38e6b06`, `6cde567`)
> **Scope:** Task 4.1 (SigLIP) · 4.2 (weighted fusion = carryover RT-P1-1) · 4.3 (search-similar)
> **VERDICT cuối:** ✅ **APPROVE FOR MERGE** (2026-06-16) — P0-1 (Leader ký) + P0-2 (Leader adopt option A) đã giải; logic Retrieval-owned đúng; P2/robustness fixed (§7). ⚠️ Quality gate RT-P1-1 vẫn OPEN — KHÔNG claim KPI/MVP4 tới benchmark thật; merge→develop hiện là fast-forward sạch (xem §6).

---

## 0. Gate evidence (chạy thật, KHÔNG tin report)

```
git diff --check origin/develop...HEAD        → EXIT 2  (trailing WS contract md:3-6)
ruff check backend pipelines scripts tests    → All checks passed!  (EXIT 0)
ruff format --check backend scripts            → clean
ruff format --check tests                      → Would reformat tests/test_w4_retrieval_fusion.py
python -m compileall backend pipelines scripts → EXIT 0
python -m pytest tests -q                      → 129 passed in 7.36s  (EXIT 0, không regress)
grep hit@10/MRR/kpi_claimable scripts/benchmark.py → CÓ (Leader đã thêm trên develop)
wc -l data/eval/ground_truth_w2_verified.jsonl    → 28  (< GT_TARGET=50 → kpi_claimable=false)
Select-String "APPROVED" retrieval_w4_*_contract.md → 0 match (Status: PENDING LEADER APPROVAL)
git diff --stat origin/develop...HEAD -- data/      → rỗng (KHÔNG commit artifact, KHÔNG overwrite v001)
```

---

## 1. Findings

| ID | Sev | File:line | Mô tả | Hướng xử lý |
|----|-----|-----------|-------|-------------|
| **P0-1** | ✅ RESOLVED | `retrieval_w4_siglip_fusion_similar_contract.md:6` | Contract từng `PENDING`. → **APPROVED (2026-06-16, dat532006 Leader)**. | Đã ký (người). |
| **P0-2** | ✅ RESOLVED | `routes.py`/`models.py`/`benchmark.py`/`api_contract.md` | Nhánh sửa 4 file Leader-owned (additive, đúng kỹ thuật). | **Leader ADOPT diff (option A, 2026-06-16)** — nhận làm điểm chạm Leader-merge. PR Leader sau (nếu re-touch 4 file) phải **giữ bản `search_similar` dispatch của retrieval**. Ghi ở Leader contract EXECUTION LOG. |
| **P2-1** | gate | `retrieval_w4_siglip_fusion_similar_contract.md:3-6` | Trailing whitespace (markdown hard-break) → `git diff --check` EXIT 2. | Thay 2-space cuối dòng bằng `\` (giữ line-break, qua gate). ✅ fix §7. |
| **P2-2** | gate | `tests/test_w4_retrieval_fusion.py:68` | Dòng >100 ký tự → `ruff format --check` fail (commit `6cde567` "format" sót file test). CI gate fail. | `ruff format tests/test_w4_retrieval_fusion.py`. ✅ fix §7. |
| **L-1** | P2/robust | `backend/search/fusion.py:11,270` | `DEFAULT_WEIGHT_CONFIG` path **tương đối CWD**; chạy sai CWD → load fail → **âm thầm fallback RRF đều** (tái phát RT-P1-1) không warning. | Anchor path theo repo-root (`__file__`); log warning khi load config fail. ✅ fix §7. |
| **L-2** | P2/robust | `backend/search/similar_search.py:51-61` | `model="siglip"` + anchor KHÔNG có trong index SigLIP → trả `[]` **im lặng**, không warning/fallback (lệch nhánh "data_not_available"). | Anchor không indexed → warn `siglip_anchor_not_indexed` + fallback OpenCLIP. ✅ fix §7. |
| **L-3** | P2/model | `configs/fusion_weights.w4.json`, `fusion.py:191` | `caption` (chưa implement) + `siglip` (khi thiếu data) vẫn chiếm trọng số preset → ~khối lượng "phí"; không sai ranking (scaling đơn điệu) nhưng trọng số thực ≠ tổng 1. | **DEFER** — đổi weight/renormalize cần benchmark thật để xác nhận, KHÔNG đổi mù. Ghi nhận, xử lý cùng Leader 4.8. |
| **L-4** | note | `backend/search/hybrid_search.py:106` | `tokenize_query(min_len=3)` loại từ Việt 2 ký tự (xe/bò/gà) ở đường fallback. | **ĐÚNG SPEC** brief ("token ≥3"); chỉ ảnh hưởng fallback. Không fix. |

**Không có lỗi LOGIC chặn merge** trong phần Retrieval-owned (`backend/search/*`, `run_siglip.py`). 2 blocker đều thuộc **ownership/quy trình** → cần Leader-người.

---

## 2. Carryover closure — RT-P1-1: ⏳ **OPEN (code-ready, chờ Leader 4.8)**

| Điều kiện đóng gate (brief w4.md:50,101) | Trạng thái | Bằng chứng |
|---|---|---|
| Weighted fusion theo query_type | ✅ code | `fusion.py:181-230` `weighted_fuse`; preset `configs/fusion_weights.w4.json` |
| Weights trong config, không hard-code | ✅ | `DEFAULT_WEIGHT_CONFIG`; grep không thấy số magic preset trong code |
| `search_strategy`/`query_type` được CONSUME | ✅ | `hybrid_search.py:220-227` → `resolve_fusion_weights` áp boost; test `test_w4_retrieval_fusion.py:71-99` chứng minh đổi ranking |
| RRF giữ làm fallback | ✅ | `fusion.py:262-278` |
| Lọc keyword nhiễu (stopword, cap 6, ≥3 ký tự) | ✅ | `hybrid_search.py:91-114`; explicit giữ nguyên + dedupe |
| `hybrid p@10 ≥ vector_only p@10` trên DB populated | ❌ chưa chứng minh | chỉ "mock API smoke" (experiment_log 2026-06-15, metrics N/A) |
| `quality_claimable` + `kpi_claimable=true` | ❌ cấu trúc = false | GT = 28 < 50 → `gt_sufficient=false` → `kpi_claimable=false` |

**Kết luận:** Code đã giải đúng bài (weighted + consume + lọc keyword), nhưng **hiệu quả retrieval CHƯA chứng minh** — unit test không thay benchmark thật. Cần ≥50 GT (mục tiêu 25/6, Leader+LLM) → re-ingest → benchmark `vector_only` vs `hybrid_weighted`. **Thiếu tiền đề → chờ Leader 4.8, KHÔNG đổ Retrieval.** Retrieval KHÔNG overclaim (đúng convention).

---

## 3. DoD vs TaskBrief 4.1/4.2/4.3

| Task | DoD | Trạng thái |
|------|-----|-----------|
| 4.1 SigLIP multi-model | index versioned, multi-model search, additive | 🟡 code DONE — index riêng `siglip_sample_v001_v001.faiss` ≠ openclip v001 (`config.py:17`); guard sync `ntotal==len(metadata)` (`engine.py:182`); degrade an toàn; build qua `pipelines/build_index.py` (parametrized). **Chưa run GPU thật** (đúng scope). |
| 4.2 Weighted fusion | config + RRF fallback + đóng RT-P1-1 | 🟡 code DONE; gate quality OPEN (§2) |
| 4.3 Search similar | top-K đúng scope | 🟡 service DONE (`similar_search.py` đúng quyền); **dispatch wire trong routes.py = lấn quyền Leader** (P0-2) |
| SigLIP trong stack duyệt | không import lậu | ✅ TechStack.md/W4 roadmap/brief; nạp qua `open_clip` |

---

## 4. Ownership audit

| File | Owner | Sửa? | Verdict |
|---|---|---|---|
| `pipelines/run_siglip.py`, `backend/search/{fusion,hybrid_search,engine,provider,similar_search}.py`, `configs/fusion_weights.w4.json` | Retrieval | ✅ | OK (đúng quyền) |
| `backend/config.py` (+3 siglip paths) | shared settings | ✅ | OK — additive |
| `backend/api/routes.py`, `backend/api/models.py`, `scripts/benchmark.py`, `docs/Architecture/api_contract.md` | **Leader** (`leader_w4_mock_benchmark_audit_contract.md` §2 APPROVED, R8) | ✅ | 🟥 **P0-2** |
| `backend/database/schema.sql` | Leader | ❌ | ✅ không đụng |
| `data/embeddings|indexes` v001 | W1 | ❌ | ✅ không overwrite/không commit |

---

## 5. Hướng xử lý chi tiết (chia theo actor)

### 5.1 Việc của LEADER (người) — KHÔNG agent nào tự làm
1. **P0-1:** verify runtime + ký APPROVED contract Retrieval W4 (điền tên/handle vào ô phê duyệt). Đây là gate đầu vào.
2. **P0-2 — chọn 1 hướng cho 4 file Leader-owned (nội dung đã đúng, additive):**
   - **(A) Adopt (khuyến nghị):** Leader nhận diff `models.py`/`routes.py`/`benchmark.py`/`api_contract.md` như "điểm chạm Leader-merge", gộp với phần `rerank_mode`/hit@10 Leader đang làm (nhánh `feature/W4-leader-mock-benchmark`) để tránh conflict. Ký nhận trong contract Leader W4.
   - **(B) Tách:** revert 4 hunk khỏi nhánh Retrieval (→ chỉ còn Retrieval-owned), Leader tự áp lại API sau. Sạch ownership tuyệt đối nhưng tốn công + feature chưa expose qua API trên nhánh này.
   - ⚠️ Dù chọn A hay B, thao tác trên 4 file Leader **do Leader/Leader-agent làm**, KHÔNG để `fix-implementer` (Retrieval) đụng — vì revert cũng là sửa file Leader (R8).
3. **RT-P1-1 (4.8):** đẩy GT 28→≥50 (phối LLM) → re-ingest → chạy benchmark thật 4 config; chỉ claim khi `kpi_claimable=true`.

### 5.2 Việc của fix-implementer (Retrieval-owned, áp ngay) — §7
- P2-1, P2-2 (gate), L-1, L-2 (robustness). Verify bằng gate, KHÔNG đụng file Leader, KHÔNG ngụy tạo, KHÔNG ký APPROVED.

### 5.3 Lệnh verify (sau fix)
```
.\.venv\Scripts\ruff.exe check backend pipelines scripts tests
.\.venv\Scripts\ruff.exe format --check backend pipelines scripts tests
.\.venv\Scripts\python.exe -m compileall backend pipelines scripts
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest tests -q
git diff --check origin/develop...HEAD            # mục tiêu EXIT 0
git diff --stat origin/develop...HEAD -- backend/api/ scripts/benchmark.py docs/Architecture/  # KHÔNG đổi thêm sau fix
```

---

## 6. Verdict

✅ **APPROVE FOR MERGE** (2026-06-16) — cả 2 blocker đã giải: **P0-1** contract APPROVED (dat532006 Leader ký), **P0-2** Leader adopt diff (option A). Logic Retrieval-owned đúng (không bug chặn); P2/robustness (P2-1/P2-2/L-1/L-2) fixed + gate xanh + 130 test (§7).

**Điều kiện merge:**
1. **Merge sớm khi còn fast-forward sạch** — develop chưa nhích khỏi base (`git merge-base --is-ancestor origin/develop HEAD` EXIT 0); nhánh Leader `feature/W4-leader-mock-benchmark` đã merge hết (0 commit chưa-merge). retrieval additive, `rerank_mode`/`hit@10` còn nguyên ⇒ merge→develop **0 conflict**. Để lâu develop nhích thì mới phát sinh reconcile.
2. **Giữ bản `search_similar` của retrieval** — PR Leader sau nếu re-touch `routes.py`/`models.py`/`benchmark.py`/`api_contract.md` (mock 16/6, perf audit, §8.8) phải build TRÊN bản đã adopt (A), đừng quay lại `engine.search_by_frame` cũ.
3. **KHÔNG claim KPI/MVP4** — RT-P1-1 quality gate vẫn OPEN tới benchmark thật ≥50 GT (Leader 4.8). experiment_log giữ nhãn smoke/N/A.

> Chữ ký approve/merge cuối thuộc người (user) — đã xác nhận 2026-06-16.

---

## 7. Fix round 1 — fix-implementer áp P2/robustness (2026-06-16)

`fix-implementer` áp 4 fix Retrieval-owned. Reviewer verify **độc lập** (KHÔNG tin report agent), bằng `git diff HEAD` + gate thật:

| Mục | Trạng thái | Bằng chứng verify (reviewer chạy) |
|-----|-----------|-----------------------------------|
| **L-1** config path + warning | ✅ FIXED | `fusion.py:11-13` `_REPO_ROOT = Path(__file__).resolve().parents[2]` → path tuyệt đối repo-root (CWD-independent); `fusion.py:6,15` logger; `fusion.py:275-279` `logger.warning(...)` trong `except` config-fail (KHÔNG warn ở path no-preset bình thường). |
| **L-2** siglip anchor not indexed | ✅ FIXED | `similar_search.py:54-60` raw rỗng → `siglip_anchor_not_indexed` + fall-through OpenCLIP; nhánh not-available giữ `siglip_data_not_available`. Test mới `tests/test_similar_search.py::test_siglip_anchor_not_indexed_warns_and_falls_back_to_openclip` (stub `siglip_available=True`, `search_siglip_by_frame→[]`) assert warning + fallback `v1_f0002`. |
| **P2-1** trailing WS contract | ✅ FIXED | `contract.md:3-6` thay 2-space cuối dòng → `\` (GFM hard-break), giữ nguyên "PENDING LEADER APPROVAL". |
| **P2-2** ruff format test | ✅ FIXED | `tests/test_w4_retrieval_fusion.py` reformatted. |
| **L-3** weight renormalize | ⏸️ DEFER | Cần benchmark thật, không đổi mù — xử lý cùng Leader 4.8. |

### Gate round 1 (reviewer tự chạy)

```
ruff check backend pipelines scripts tests                          → All checks passed! (EXIT 0)
ruff format --check fusion.py similar_search.py test_similar_search.py test_w4_retrieval_fusion.py → 4 files already formatted (EXIT 0)
python -m compileall backend pipelines scripts                      → EXIT 0
python -m pytest tests -q                                           → 130 passed (129+1, không regress)
git diff --cached --check                                           → EXIT 0
git diff --cached --stat -- backend/api/ scripts/benchmark.py docs/Architecture/ → RỖNG (fix KHÔNG đụng file Leader)
```

> ⚠️ `git diff --check origin/develop...HEAD` vẫn EXIT 2 vì WS nằm trong **commit cũ** + fix **chưa commit** (CLAUDE.md: commit chỉ khi được yêu cầu). Đây là location DUY NHẤT bị flag → **sẽ EXIT 0 ngay sau khi commit fix** (đã xác nhận qua `git diff --cached --check` EXIT 0).

### Trạng thái sau fix round 1
- Phần Retrieval-owned: **sạch gate + 130 test pass**, sẵn sàng.
- **VẪN BLOCKED** vì P0-1 (Leader-người ký contract) + P0-2 (Leader xử lý 4 file điểm chạm theo §5.1). 2 blocker này **ngoài quyền agent** — chờ Leader. Sau đó → CONDITIONAL/APPROVE.
