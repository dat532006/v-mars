import { useState } from "react";
import type { WorkspaceController } from "../useWorkspace";
import type { QueryView } from "../workspaceTypes";

export default function QueryReviewNotes({ query, ctrl }: { query: QueryView; ctrl: WorkspaceController }) {
  const [flag, setFlag] = useState(query.ambiguity_flag ?? false);
  const [source, setSource] = useState(query.source_note ?? "");
  const [interpretation, setInterpretation] = useState(query.interpretation_note ?? "");
  return <details className="aic-card">
    <summary>{query.ambiguity_flag ? "⚠ Source ambiguity" : "Ghi chú nguồn đề / cách diễn giải"}</summary>
    <p className="aic-muted">Ghi chú review riêng; nguyên văn BTC và nội dung tìm kiếm giữ nguyên.</p>
    <label><input type="checkbox" checked={flag} onChange={(e) => setFlag(e.target.checked)} /> Nguồn đề có điểm nhập nhằng</label>
    <div className="aic-field"><label htmlFor="source-note">Ghi chú nguồn đề</label>
      <textarea id="source-note" className="aic-input" value={source} maxLength={4000} onChange={(e) => setSource(e.target.value)} /></div>
    <div className="aic-field"><label htmlFor="interpretation-note">Cách diễn giải đang dùng cho EN</label>
      <textarea id="interpretation-note" className="aic-input" value={interpretation} maxLength={4000} onChange={(e) => setInterpretation(e.target.value)} /></div>
    <button className="aic-btn" disabled={Boolean(ctrl.busy) || ctrl.offline} onClick={() => void ctrl.updateReviewNotes(query.query_id, {
      ambiguity_flag: flag, source_note: source, interpretation_note: interpretation,
    })}>Lưu ghi chú nguồn đề</button>
  </details>;
}
