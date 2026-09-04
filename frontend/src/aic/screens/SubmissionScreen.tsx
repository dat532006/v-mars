import { useState } from "react";
import { Banner, BlockedButton } from "../components/ConsoleBits";
import {
  freezeBlockedReason,
  packageBlockedReason,
  testZipWarning,
} from "../packageEligibility";
import type { WorkspaceController } from "../useWorkspace";

export default function SubmissionScreen({
  ctrl,
}: {
  ctrl: WorkspaceController;
}) {
  const [note, setNote] = useState("");
  const [needsReviewOnly, setNeedsReviewOnly] = useState(false);
  const { view } = ctrl;
  if (!view) return null;
  const picked = view.queries.filter((query) => query.in_pack);
  const unreviewed = picked.filter((query) => !query.human_review_confirmed);
  const reviewed = view.queries.filter(
    (query) => query.human_review_confirmed,
  ).length;
  const locked = view.queries.filter((query) => query.locked).length;
  const eligible = view.queries.filter(
    (query) => query.locked && !query.in_pack && !query.blockers.length,
  );
  const frozen = view.freeze;
  const submission = view.submission;
  const connectionBlock = ctrl.offline
    ? "Backend mất kết nối"
    : ctrl.busy
      ? "Đang xử lý thao tác trước"
      : "";
  const testBlock = connectionBlock || packageBlockedReason(view, "test");
  const finalBlock =
    connectionBlock ||
    packageBlockedReason(view, "final") ||
    freezeBlockedReason(view, ctrl.mappedOnly, false);
  const rehearsal = Boolean(
    frozen?.rehearsal || frozen?.incomplete || frozen?.unreviewed?.length,
  );

  return (
    <div className="aic-export-flow">
      <section className="aic-card">
        <div className="aic-stage-heading">
          <h2 className="aic-card-title">1 · Coverage &amp; review</h2>
          <span className="mono aic-muted">{view.name}</span>
        </div>
        <div className="aic-export-summary">
          <span>
            REVIEWED{" "}
            <strong>
              {reviewed}/{view.queries.length}
            </strong>
          </span>
          <span>
            LOCKED{" "}
            <strong>
              {locked}/{view.queries.length}
            </strong>
          </span>
          <span>
            Trong pack{" "}
            <strong>
              {picked.length}/
              {view.config_snapshot.expected_queries ?? view.queries.length}
            </strong>
          </span>
        </div>
        <div className="aic-action-row">
          <BlockedButton
            small
            blockedReason={
              connectionBlock ||
              (!eligible.some((query) => query.human_review_confirmed)
                ? "Không có query REVIEWED mới để thêm"
                : "")
            }
            onClick={() => void ctrl.packEveryLockedQuery(false)}
          >
            Thêm query REVIEWED
          </BlockedButton>
          <BlockedButton
            small
            blockedReason={
              connectionBlock ||
              (!eligible.length
                ? "Không có query LOCKED hợp lệ mới để thêm"
                : "")
            }
            onClick={() => void ctrl.packEveryLockedQuery(true)}
          >
            Chuẩn bị Test pack · thêm {eligible.length} query hợp lệ
          </BlockedButton>
          <span className="aic-muted">
            Không tự đánh dấu REVIEWED; Q&amp;A/TRAKE và identity vẫn phải hợp
            lệ.
          </span>
        </div>
        {unreviewed.length > 0 && (
          <Banner>
            {unreviewed.length}/{picked.length} query trong pack chưa REVIEWED —
            chỉ được xuất Test ZIP.
          </Banner>
        )}
        <details>
          <summary>Danh sách query &amp; blocker</summary>
          <label className="aic-action-row">
            <input
              type="checkbox"
              checked={needsReviewOnly}
              onChange={(event) => setNeedsReviewOnly(event.target.checked)}
            />
            Chỉ hiện query cần review
          </label>
          <table className="aic-table">
            <thead>
              <tr>
                <th>Query</th>
                <th>Trạng thái</th>
                <th>Pack</th>
                <th>Blocker</th>
              </tr>
            </thead>
            <tbody>
              {view.queries
                .filter(
                  (query) => !needsReviewOnly || !query.human_review_confirmed,
                )
                .map((query) => (
                  <tr key={query.query_id}>
                    <td className="mono">{query.query_id}</td>
                    <td>
                      {query.human_review_confirmed
                        ? "REVIEWED"
                        : query.locked
                          ? "NEEDS_REVIEW"
                          : "Chưa LOCK"}
                    </td>
                    <td>{query.in_pack ? "✓" : "—"}</td>
                    <td>
                      {query.blockers
                        .map((blocker) => blocker.code)
                        .join(", ") || "—"}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </details>
      </section>
      <section className="aic-card">
        <h2 className="aic-card-title">2 · Freeze</h2>
        <div className="aic-field">
          <label htmlFor="aic-freeze-note">Ghi chú (lưu vào ledger)</label>
          <input
            id="aic-freeze-note"
            className="aic-input"
            value={note}
            onChange={(event) => setNote(event.target.value)}
            placeholder="Ghi chú cho lần freeze này"
          />
        </div>
        <div className="aic-action-row">
          <BlockedButton
            blockedReason={
              connectionBlock ||
              freezeBlockedReason(view, ctrl.mappedOnly, true)
            }
            onClick={() => void ctrl.freeze(note, true)}
          >
            Rehearsal freeze · cho phép chưa review / thiếu coverage
          </BlockedButton>
          <BlockedButton
            variant="primary"
            blockedReason={
              connectionBlock ||
              freezeBlockedReason(view, ctrl.mappedOnly, false)
            }
            onClick={() => void ctrl.freeze(note, false)}
          >
            Final freeze
          </BlockedButton>
        </div>
        <span className="aic-muted">
          Rehearsal chỉ miễn REVIEWED và coverage. Mapped-only, provenance, đáp
          án và tuple vẫn giữ nguyên.
        </span>
        {frozen && (
          <div className="aic-action-row">
            <span
              className={rehearsal ? "aic-chip aic-chip-blocked" : "aic-chip"}
            >
              {rehearsal ? "REHEARSAL · KHÔNG NỘP" : "FINAL FREEZE"}
            </span>
            <span className="mono aic-muted">
              {frozen.queries.length} query · {frozen.rows} dòng · rev{" "}
              {frozen.revision}
            </span>
            {frozen.revision !== view.revision && (
              <span className="aic-gate-error">
                Workspace đã đổi; Freeze lại trước lần xuất tiếp theo.
              </span>
            )}
          </div>
        )}
      </section>
      <section className="aic-card">
        <h2 className="aic-card-title">3 · Package</h2>
        <div className="aic-action-row">
          <BlockedButton
            blockedReason={testBlock}
            onClick={() => {
              if (
                window.confirm(testZipWarning(unreviewed.length, picked.length))
              )
                void ctrl.pack("test");
            }}
          >
            Xuất Test ZIP · KHÔNG NỘP
          </BlockedButton>
          <BlockedButton
            variant="primary"
            blockedReason={finalBlock}
            onClick={() => void ctrl.pack("final")}
          >
            Final Pack + Validate
          </BlockedButton>
        </div>
        <span className="aic-muted">
          Test ZIP luôn mang tên TEST_DO_NOT_UPLOAD. Chỉ Final vượt toàn bộ
          validator mới được UPLOAD-READY.
        </span>
        {submission && (
          <div className="aic-package-result">
            <span
              className={
                submission.upload_ready
                  ? "aic-tag aic-tag-ready"
                  : "aic-chip aic-chip-blocked"
              }
            >
              {submission.package_mode === "test"
                ? "TEST ZIP · KHÔNG NỘP"
                : submission.upload_ready
                  ? "FINAL · UPLOAD-READY"
                  : "FINAL CHƯA HỢP LỆ · KHÔNG NỘP"}
            </span>
            <div className="mono aic-output-path">{submission.zip_path}</div>
            <div className="aic-muted">
              {submission.files} file ·{" "}
              {frozen?.reviewed_sha256 === submission.reviewed_sha256
                ? frozen.rows
                : submission.total_rows}{" "}
              dòng đóng gói · SHA256{" "}
              <span className="mono aic-output-path">
                {submission.zip_sha256}
              </span>
            </div>
            <div className="aic-muted">
              ZIP nằm trên máy backend. Không có thao tác upload tự động.
            </div>
          </div>
        )}
      </section>
      <details className="aic-card">
        <summary>Chi tiết kỹ thuật · manifest / hash / validator</summary>
        <div className="mono aic-muted aic-output-path">
          Manifest: {view.config_snapshot.official_manifest || "UNKNOWN"}
          <br />
          Expected: {view.config_snapshot.expected_queries ?? "?"} ·
          mapped-only:{" "}
          {ctrl.mappedOnly === null ? "UNKNOWN" : String(ctrl.mappedOnly)}
          <br />
          BTC files: {view.round_policy.btc_query_files || "không cấu hình"}
          <br />
          Frozen rows: {frozen?.ranked_csv || "—"}
          <br />
          Frozen SHA256: {frozen?.reviewed_sha256 || "—"}
        </div>
        {submission && (
          <>
            <div className="aic-muted">
              Validator official nhận diện {submission.total_rows} dòng theo
              manifest hiện tại; Test ZIP có thể dùng bộ query chưa thuộc
              authority này.
            </div>
            <div className="aic-export-summary">
              <span>
                Manifest:{" "}
                {submission.manifest_is_official ? "official" : "diagnostic"}
              </span>
              <span>Coverage: {submission.coverage_ok ? "PASS" : "FAIL"}</span>
              <span>CSV: {submission.ranked_valid ? "PASS" : "FAIL"}</span>
              <span>ZIP: {submission.validator_valid ? "PASS" : "FAIL"}</span>
              <span>
                Provenance:{" "}
                {submission.provenance_valid === true
                  ? "PASS"
                  : "FAIL / UNKNOWN"}
              </span>
            </div>
            {submission.missing_queries.length > 0 && (
              <div>Thiếu: {submission.missing_queries.join(", ")}</div>
            )}
            {[...submission.validator_errors, ...submission.ranked_errors].map(
              (error, index) => (
                <div key={index} className="aic-gate-error">
                  dòng {error.row} · {error.field}: {error.message}
                </div>
              ),
            )}
            {submission.provenance_errors?.map((error, index) => (
              <div key={index} className="aic-gate-error">
                {typeof error === "string" ? error : JSON.stringify(error)}
              </div>
            ))}
            {submission.validator_warnings.map((warning, index) => (
              <div key={index} className="aic-muted">
                {warning}
              </div>
            ))}
          </>
        )}
      </details>
    </div>
  );
}
