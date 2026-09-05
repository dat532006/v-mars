import type { WorkspaceView } from "./workspaceTypes";

/** Rehearsal waives review/coverage only. Every identity and answer gate stays. */
export function freezeBlockedReason(view: WorkspaceView, mappedOnly: boolean | null, rehearsal: boolean): string {
  const picked = view.queries.filter((query) => query.in_pack);
  if (!picked.length) return "Chưa có query trong pack — thêm các query hợp lệ ở bước 1.";
  if (mappedOnly === null) return "Chưa đọc được round policy; hãy kết nối lại backend.";
  const blocked = picked.filter((query) => !query.locked || query.blockers.length > 0);
  if (blocked.length) return `Còn blocker: ${blocked.map((query) => query.query_id).join(", ")}`;
  if (rehearsal) return "";
  const unreviewed = picked.filter((query) => !query.human_review_confirmed);
  if (unreviewed.length) return `${unreviewed.length}/${picked.length} query trong pack chưa REVIEWED.`;
  if (view.manifest_status && !view.manifest_status.coverage_ok) return `Manifest: ${view.manifest_status.errors.join("; ")}`;
  const expected = view.manifest_status?.expected_query_count ?? view.config_snapshot.expected_queries ?? view.queries.length;
  if (picked.length < expected || picked.length < view.queries.length) return `Coverage ${picked.length}/${expected}; mọi query phải được đưa vào Final pack.`;
  return "";
}

export function packageBlockedReason(view: WorkspaceView, mode: "test" | "final"): string {
  const freeze = view.freeze;
  if (!freeze) return "Freeze ở bước 2 trước khi xuất ZIP.";
  if (freeze.revision !== view.revision) return "Workspace đã đổi sau Freeze; hãy Freeze lại.";
  if (mode === "final" && (freeze.rehearsal || freeze.incomplete || freeze.unreviewed?.length)) return "Final ZIP cần một Final freeze mới: đủ coverage và tất cả query REVIEWED.";
  return "";
}

export function testZipWarning(unreviewed: number, total: number): string {
  return `Xuất Test ZIP với ${unreviewed}/${total} query chưa REVIEWED?\n\n` +
    "Đây là bản diễn tập, không phải Final. Tệp mang nhãn TEST_DO_NOT_UPLOAD và không bao giờ UPLOAD-READY. Không upload lên BTC.";
}
