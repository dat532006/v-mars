import { useState } from "react";
import type { WorkspaceController } from "../useWorkspace";

export default function ManifestBindingPanel({ ctrl }: { ctrl: WorkspaceController }) {
  const view = ctrl.view!;
  const status = view.manifest_status;
  const binding = status?.binding;
  const [round, setRound] = useState(binding?.round_id ?? view.name);
  const [path, setPath] = useState(binding?.manifest_path ?? view.config_snapshot.official_manifest ?? "");
  const [hash, setHash] = useState(binding?.manifest_sha256 ?? view.config_snapshot.official_manifest_sha256_pin ?? "");
  const [count, setCount] = useState(binding?.expected_query_count ?? view.config_snapshot.expected_queries ?? 0);
  const [confirmed, setConfirmed] = useState(false);
  return <section className="aic-card">
    <h2 className="aic-card-title">Manifest của workspace</h2>
    <p role="status">{status?.coverage_ok ? "Coverage PASS" : "Final BLOCKED"} · Đã nhập {status?.actual_imported_query_count ?? view.queries.length}/{status?.expected_query_count ?? 0} câu</p>
    {status?.errors.map((error) => <p key={error} className="aic-muted">{error}</p>)}
    <details><summary>{binding ? `${binding.round_id} · ${binding.manifest_sha256.slice(0, 12)}…` : "Chưa có manifest được xác nhận"} · Xem / gắn manifest</summary>
      <div className="aic-field"><label htmlFor="manifest-round">Vòng / bộ đề</label><input id="manifest-round" className="aic-input" value={round} onChange={(e) => setRound(e.target.value)} /></div>
      <div className="aic-field"><label htmlFor="manifest-path">Manifest JSONL trong repo</label><input id="manifest-path" className="aic-input" value={path} onChange={(e) => setPath(e.target.value)} /></div>
      <div className="aic-field"><label htmlFor="manifest-hash">SHA-256 đã kiểm tra từ bộ đề</label><input id="manifest-hash" className="aic-input mono" value={hash} onChange={(e) => setHash(e.target.value)} /></div>
      <div className="aic-field"><label htmlFor="manifest-count">Số câu BTC phát hành</label><input id="manifest-count" className="aic-input" type="number" min={1} max={300} value={count} onChange={(e) => setCount(Number(e.target.value))} /></div>
      <label><input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} /> Tôi đã đối chiếu manifest, hash và số câu với bộ đề đúng vòng.</label>
      <div><button className="aic-btn" disabled={!confirmed || !round.trim() || !path.trim() || !/^[a-fA-F0-9]{64}$/.test(hash) || count < 1 || count > 300 || Boolean(ctrl.busy) || ctrl.offline}
        onClick={() => void ctrl.bindManifest({ round_id: round, manifest_path: path, manifest_sha256: hash, expected_query_count: count, confirmed: true })}>Gắn manifest đã xác nhận</button></div>
    </details>
  </section>;
}
