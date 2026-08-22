/**
 * The Decision Ledger — append-only, server-side, one line per decision.
 *
 * It answers the question that gets asked after the round rather than during
 * it: *why is rank 3 that frame?* Every mutation the console makes writes a
 * line here with the rank, what it was, what it became, the source and the
 * operator's reason, so the answer is a record rather than a memory.
 *
 * The view is read-only by construction: the API has no endpoint that edits or
 * deletes a ledger line, and this screen has no control that would call one.
 */

import { useEffect, useState } from "react";
import { Banner, Icon, Num } from "../components/ConsoleBits";
import { ICONS } from "../components/icons";
import { apiErrorMessage, getLedger } from "../workspaceApi";
import type { LedgerEntry } from "../workspaceTypes";
import type { WorkspaceController } from "../useWorkspace";

/**
 * One label per `kind` the server writes. Kept in step with
 * `aic_workspace_routes.py` — an unknown kind falls through to its raw name
 * rather than being hidden, because a decision nobody labelled is still a
 * decision that was made.
 */
const KIND_LABEL: Record<string, string> = {
  workspace_created: "tạo workspace",
  query_created: "thêm query (dán)",
  query_imported: "thêm query (import .txt)",
  query_updated: "sửa text đem đi search",
  query_deleted: "xoá query",
  query_replaced: "ghi đè query",
  validation: "validate",
  search: "search",
  lock: "machine LOCK",
  debug_lock: "DEBUG LOCK",
  discard_lock: "discard lock",
  rank: "đổi rank",
  exclude: "loại / khôi phục",
  approval: "duyệt frame",
  group: "gán lại nhóm",
  trake_event: "sửa moment TRAKE",
  answer: "sửa đáp án",
  answer_confirmed: "xác nhận đáp án",
  review_confirmed: "đánh dấu REVIEWED",
  review_unconfirmed: "bỏ đánh dấu REVIEWED",
  review_reopened: "mở lại vì có thay đổi",
  pack: "pack / bỏ pack",
  freeze: "freeze",
  submission: "pack + validate",
};

export default function LedgerScreen({ ctrl }: { ctrl: WorkspaceController }) {
  const workspaceId = ctrl.view?.workspace_id ?? "";
  const revision = ctrl.view?.revision ?? 0;
  const [entries, setEntries] = useState<LedgerEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [onlyQuery, setOnlyQuery] = useState(false);

  /**
   * Reload whenever the workspace moves underneath: the revision changes on
   * every accepted mutation, which is exactly when a new line exists. `reload`
   * is a counter rather than a call so the button and the effect share one
   * path, and a response that arrives after the operator has switched
   * workspaces is dropped instead of painted.
   */
  const [reload, setReload] = useState(0);
  useEffect(() => {
    if (!workspaceId) return;
    let cancelled = false;
    getLedger(workspaceId, 500)
      .then((data) => {
        if (cancelled) return;
        setEntries(data.entries);
        setTotal(data.total);
        setError("");
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(apiErrorMessage(err));
      });
    return () => {
      cancelled = true;
    };
  }, [workspaceId, revision, reload]);

  const rows = onlyQuery
    ? entries.filter((entry) => entry.query_id === ctrl.selectedId)
    : entries;

  if (!ctrl.view) return null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div className="aic-card" style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
        <Icon path={ICONS.ledger} size={16} />
        <div style={{ flex: 1, fontSize: 12, color: "var(--color-neutral-400)" }}>
          Sổ quyết định — append-only, nằm ở{" "}
          <span className="mono">runs/workspaces/{ctrl.view.workspace_id}/ledger.jsonl</span>. Không
          có API nào sửa hay xoá một dòng đã ghi.
        </div>
        <label style={{ display: "flex", gap: 6, alignItems: "center", fontSize: 12 }}>
          <input
            type="checkbox"
            checked={onlyQuery}
            onChange={(e) => setOnlyQuery(e.target.checked)}
            disabled={!ctrl.selectedId}
          />
          chỉ <span className="mono">{ctrl.selectedId || "—"}</span>
        </label>
        <span className="mono" style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
          <Num value={rows.length} /> / {total} dòng
        </span>
        <button type="button" className="aic-btn aic-btn-sm" onClick={() => setReload((n) => n + 1)}>
          Tải lại
        </button>
      </div>

      {error && <Banner>{error}</Banner>}

      <div className="aic-card" style={{ padding: 0 }}>
        <table className="aic-table">
          <thead>
            <tr>
              <th style={{ width: 148 }}>Lúc</th>
              <th style={{ width: 160 }}>Hành động</th>
              <th style={{ width: 156 }}>Query</th>
              <th style={{ width: 46 }}>Rank</th>
              <th style={{ width: 190 }}>Từ → thành</th>
              <th style={{ width: 120 }}>Nguồn</th>
              <th>Lý do</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((entry, index) => (
              <tr key={`${entry.at}-${index}`}>
                <td className="mono" style={{ color: "var(--color-neutral-500)" }}>
                  {entry.at.slice(0, 19).replace("T", " ")}
                </td>
                <td>{KIND_LABEL[entry.kind] ?? entry.kind}</td>
                <td className="mono">{entry.query_id ?? "—"}</td>
                <td className="mono">{entry.rank ?? ""}</td>
                <td className="mono" style={{ fontSize: 10 }}>
                  {entry.from || entry.to ? `${entry.from ?? ""} → ${entry.to ?? ""}` : ""}
                </td>
                <td className="mono" style={{ fontSize: 10 }}>
                  {entry.source ?? ""}
                </td>
                <td style={{ color: "var(--color-neutral-400)" }}>{entry.reason ?? ""}</td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan={7} style={{ color: "var(--color-neutral-500)" }}>
                  Chưa có dòng nào.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
