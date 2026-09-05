# Search V2 — Phase 2

Phase 2 gồm **Phase 2A** (per-clue retrieval theo authority đã human-lock) và
**Phase 2B** (runtime, promotion gates, remediation, semantic replay và đo hiệu
năng). Đây là phase dài nhất và nhiều vòng sửa nhất của Search V2.

Trạng thái ghi trong bảng là **kết luận mà chính báo cáo đó tuyên bố**, không
phải đánh giá lại. Không có dòng nào ở đây được nâng lên thành "đã xong" nếu báo
cáo gốc không nói vậy.

## Thứ tự đọc

Đọc theo đúng thứ tự bảng dưới. Mạch chính là: triển khai → review độc lập →
remediation → review lại, lặp cho tới khi gate đóng.

| # | Ngày | Loại | Báo cáo | Trạng thái báo cáo tự tuyên bố |
|---:|---|---|---|---|
| 1 | 2026-08-25 | Review | [Phase 2A Independent Implementation Review](Review/AIC_SearchV2_Phase2A_Independent_Review_2026-08-25.md) | `PASS` — triển khai đúng authority Phase 2A đã human-lock |
| 2 | 2026-08-25 | Implement | [Phase 2B Runtime Implementation](Implement/AIC_SearchV2_Phase2B_Runtime_Implementation_2026-08-25.md) | `IMPLEMENTED_PENDING_INDEPENDENT_REVIEW_AND_PROMOTION_GATES`; runtime chỉ chạy khi `experimental_search_v2=true`, mặc định `false` |
| 3 | 2026-08-25 | Review | [Phase 2B Runtime Independent Review](Review/AIC_SearchV2_Phase2B_Runtime_Independent_Review_2026-08-25.md) | **FAIL** — ba finding P1 |
| 4 | 2026-08-25 | Fix | [Phase 2B Runtime Remediation](Fix/AIC_SearchV2_Phase2B_Runtime_Remediation_2026-08-25.md) | `REMEDIATED_PENDING_INDEPENDENT_REVIEW` — chưa phải runtime GO |
| 5 | 2026-08-25 | Review | [Phase 2B Runtime Remediation Independent Review](Review/AIC_SearchV2_Phase2B_Runtime_Remediation_Independent_Review_2026-08-25.md) | **FAIL** — P1-002/P1-003 đã đóng, vẫn còn tồn đọng |
| 6 | 2026-08-25 | Fix | [Phase 2B Final P1 Remediation](Fix/AIC_SearchV2_Phase2B_Final_P1_Remediation_2026-08-25.md) | Fix cuối cho hai nhánh P1 còn lại |
| 7 | 2026-08-25 | Review | [Phase 2B Final P1 Independent Review](Review/AIC_SearchV2_Phase2B_Final_P1_Independent_Review_2026-08-25.md) | **FAIL** — phát sinh `P2B-IR-P1-001` (lease-setup gap) |
| 8 | 2026-08-25 | Fix | [Phase 2B Lease-Setup Gap Remediation](Fix/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Remediation_2026-08-25.md) | `LEASE_SETUP_GAP_REMEDIATED_PENDING_INDEPENDENT_REVIEW` |
| 9 | 2026-08-25 | Review | [Phase 2B Lease-Setup Gap Independent Review](Review/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Independent_Review_2026-08-25.md) | **PASS** — `P2B-IR-P1-001` đã đóng |
| 10 | 2026-08-25 | Review | [Phase 2B Semantic Replay / Performance Promotion](Review/AIC_SearchV2_Phase2B_Semantic_Replay_Performance_Promotion_2026-08-25.md) | `PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED` — fail-closed ở semantic gate |
| 11 | 2026-08-25 | Fix | [Phase 2B Source Identity Remediation](Fix/AIC_SearchV2_Phase2B_Source_Identity_Remediation_2026-08-25.md) | Semantic **PASS**, delivery safety **BLOCKED** (fingerprint primary đầu/cuối không bằng nhau) |
| 12 | 2026-08-25 | Fix | [Primary Worktree Fingerprint Forensic](Fix/AIC_SearchV2_Primary_Worktree_Fingerprint_Forensic_2026-08-25.md) | `STATUS=RECONCILED` — mismatch do khác serializer, **không** phải content drift |
| 13 | 2026-08-26 | Review | [Phase 2B Source Identity Independent Review](Review/AIC_SearchV2_Phase2B_Source_Identity_Independent_Review_2026-08-26.md) | `REVIEW_VERDICT=PASS` |
| 14 | 2026-08-26 | Fix | [Primary V2 Fingerprint Reconciliation](Fix/AIC_Primary_V2_Fingerprint_Reconciliation_2026-08-26.md) | `CASE_A` — thiếu visibility Git/filesystem, không có content drift; equality gate lịch sử vẫn `FAILED` |
| 15 | 2026-08-26 | Review | [Phase 2B Promotion Rerun](Review/AIC_SearchV2_Phase2B_Promotion_Rerun_2026-08-26.md) | `PROMOTION_STATUS=FAILED` — semantic/correctness PASS, nhưng ON P95 latency và ON peak RSS vượt trần Phase 0B |
| 16 | 2026-08-26 | Fix | [Phase 2B Bounded Performance Remediation](Fix/AIC_SearchV2_Phase2B_Bounded_Performance_Remediation_2026-08-26.md) | Hai fix hẹp (native worker slot bền, tái dùng embedding trong request); **không** claim promotion pass; finding ON P95 vẫn mở |
| 17 | 2026-08-27 | Review | [Phase 2B Bounded Performance Independent Review](Review/AIC_SearchV2_Phase2B_Bounded_Performance_Independent_Review_2026-08-27.md) | `REVIEW_VERDICT=PASS` |
| 18 | 2026-08-27 | Implement | [Phase 2B Latency Governance Remeasurement](Implement/AIC_SearchV2_Phase2B_Latency_Governance_Remeasurement_2026-08-27.md) | **FAILED CLOSED AT SEMANTIC REPLAY; PERFORMANCE NOT RUN** |
| 19 | 2026-08-27 | Fix | [Phase 2B Semantic Replay Failure Diagnosis](Fix/AIC_SearchV2_Phase2B_Semantic_Replay_Failure_Diagnosis_2026-08-27.md) | **ROOT CAUSE ESTABLISHED** |
| 20 | 2026-08-27 | Fix | [Phase 2B Canonical Harness Remediation Implementation](Fix/AIC_SearchV2_Phase2B_Canonical_Harness_Remediation_Implementation_2026-08-27.md) | **IMPLEMENTED — PENDING INDEPENDENT REVIEW**; harness-only, chưa chạy Search |
| 21 | 2026-08-27 | Review | [Phase 2B Canonical Harness Remediation Independent Review](Review/AIC_SearchV2_Phase2B_Canonical_Harness_Remediation_Independent_Review_2026-08-27.md) | **APPROVE** |
| 22 | 2026-08-27 | Implement | [Phase 2B Post-Remediation Semantic Replay](Implement/AIC_SearchV2_Phase2B_PostRemediation_Semantic_Replay_2026-08-27.md) | **PASS PENDING INDEPENDENT REVIEW** — chỉ ghi execution/evidence |
| 23 | 2026-08-27 | Review | [Phase 2B Post-Remediation Semantic PASS Independent Review](Review/AIC_SearchV2_Phase2B_PostRemediation_Semantic_PASS_Independent_Review_2026-08-27.md) | **APPROVE** |
| 24 | 2026-08-27 | Implement | [Phase 2B Post-Remediation Performance Remeasurement](Implement/AIC_SearchV2_Phase2B_PostRemediation_Performance_Remeasurement_2026-08-27.md) | Thực thi đo OFF/ON cùng môi trường và thu evidence; **không** phải review, **không** cấp Runtime GO |
| 25 | 2026-08-27 | Review | [Phase 2B Post-Remediation Performance Evidence Independent Review](Review/AIC_SearchV2_Phase2B_PostRemediation_Performance_Evidence_Independent_Review_2026-08-27.md) | `REVIEW_VERDICT=APPROVE_EVIDENCE_ONLY_MORE_CONTEXT_REQUIRED` |
| 26 | 2026-08-27 | Fix | [Phase 2B Recovery-File Disappearance — Filesystem Safety Forensics](Fix/AIC_SearchV2_Phase2B_Recovery_File_Disappearance_Forensics_2026-08-27.md) | Forensics thuần đọc; không khôi phục/xoá/di chuyển bất cứ thứ gì |
| 27 | 2026-08-27 | Fix | [Phase 2B Durable Authority Preservation và Recovery Restore](Fix/AIC_SearchV2_Phase2B_Durable_Authority_Preservation_and_Recovery_2026-08-27.md) | **DURABLE ARCHIVE VERIFIED — RECOVERY RESTORED TO EXACT 881/881**; model 21/21; source giữ nguyên |
| 28 | 2026-08-27 | Fix | [Phase 2B Pre-GO Consolidation](Fix/AIC_SearchV2_Phase2B_PreGO_Consolidation_2026-08-27.md) | Tạo nhánh `phase2-plus`, kiểm kê 12 report untracked, audit commit orphan `33a49c5d` (`INTEGRATION_REQUIRED=false`), ban hành chính sách Accuracy-First. **Không** cấp Runtime GO |
| 29 | 2026-08-28 | Review | [Phase 2B Final Functional Review — Accuracy-First](Review/AIC_SearchV2_Phase2B_Final_Functional_Review_Accuracy_First_2026-08-28.md) | **PASS — PHASE2B_RUNTIME_GO=true** tại runtime/code SHA `5090a74...`; Phase 2B.5/Phase 3 chưa được cấp phép, 24 GB chưa release |
| 30 | 2026-08-28 | Implement | [Phase 2B.5 Interface Lock Implementation](Implement/AIC_SearchV2_Phase2B5_Interface_Lock_Implementation_2026-08-28.md) | `PHASE2B_5_INTERFACE_LOCK=PASS`; additive và behavior-neutral, 59 test C01–C18; `BLOCKING_INTERFACE_FINDING_COUNT=0`, 3 nợ không chặn chuyển sang Phase 3+ |
| 31 | 2026-08-28 | Implement | [Phase 3+ Detailed Planning và chia làn 32 GB / 24 GB](Implement/AIC_SearchV2_Phase3Plus_Detailed_Planning_and_Lane_Division_2026-08-28.md) | `PHASE3_PLUS_DETAILED_PLAN=COMPLETE` — 54 task, 6 checkpoint bàn giao; `PHASE6_DECISION=ABSORBED_INTO_PHASE5`; planning-only, `PRODUCTION_CODE_CHANGED=false`. **Không** cấp phép bắt đầu Phase 3 |

## Đọc nhanh nếu chỉ có 10 phút

1. Mục **10** và **15** để hiểu vì sao promotion trượt hai lần.
2. Mục **19** cho root cause của lần fail-closed ở semantic replay.
3. Mục **23** và **25** cho trạng thái review mới nhất.
4. Mục **26** cho rủi ro filesystem đang treo quanh evidence authority, rồi mục
   **27** cho cách nó được xử lý: bảy file bị Storage Sense xóa đã được khôi phục
   exact và có thêm một bản durable ngoài Recycle Bin.
5. Mục **29** là final functional verdict hiện hành theo policy Accuracy-First.
6. Mục **30** cho contract cross-phase đã đóng băng, và mục **31** cho kế hoạch
   Phase 3+ cùng cách chia việc giữa hai máy.

## Lưu ý

- Runtime GO đã được cấp ở mục **29** tại exact reviewed runtime/code SHA
  `5090a74...`. Kết quả đó không cấp quyền bắt đầu Phase 3.
- Mục **31** là báo cáo **planning-only**: không sửa production code, không sửa
  test, và `PHASE3_AUTHORIZED` vẫn `false`. Nó nằm ở `Phase2/` vì Phase 3 chưa
  bắt đầu — `docs/Reports/Phase3/` sẽ do task `T3.8` tạo.
- **Mục 15 và 16 đọc theo chính sách mới.** Hai lần `PROMOTION_STATUS=FAILED` ở
  mục 15 là do ON P95 latency và ON peak RSS vượt trần Phase 0B. Từ 2026-08-27,
  hai trần đó đã `RETIRED` theo
  [`docs/Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](../../Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md).
  Thân bài các báo cáo cũ **không bị sửa** — chúng vẫn ghi đúng điều đo được lúc
  đó. Nhưng con số vượt trần **không còn là lý do chặn promotion**.
- Mục **12** và **14** là điều tra về chính primary checkout chứ không phải về
  chất lượng retrieval; xếp vào `Fix/` vì chúng là điều tra sự cố.
