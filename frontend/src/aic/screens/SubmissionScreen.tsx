/**
 * 3h — Freeze, Pack, Validate: the last screen of the night.
 *
 * The order is the safety property. **Freeze** writes the reviewed rows to disk
 * and hashes them; **Pack** hands that hash back and refuses if the bytes moved;
 * **Validate** is not a separate button because `/api/aic/export` already runs
 * the official validator, the coverage check and the provenance check before it
 * answers — so what this screen shows is that server's verdict, not a second
 * opinion computed here.
 *
 * `upload_ready` is the only field an operator may act on, and it is the only
 * one drawn as a decision. Everything else on the six result cards is evidence
 * for it: a green validator with 97/100 coverage is not a submission, and the
 * card says which of the two failed rather than averaging them into a colour.
 */

import { useState } from "react";
import { Banner, BlockedButton, Icon, Num } from "../components/ConsoleBits";
import { ICONS } from "../components/icons";
import type { WorkspaceController } from "../useWorkspace";
import type { SubmissionRecord } from "../workspaceTypes";

function Card({
  title,
  ok,
  na,
  children,
}: {
  title: string;
  ok: boolean;
  na?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div
      className="aic-card"
      style={{
        flex: "1 1 260px",
        minWidth: 240,
        borderColor: na
          ? "var(--color-neutral-800)"
          : ok
            ? "var(--color-accent-700)"
            : "var(--color-accent-400)",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <span className={na ? "aic-chip aic-chip-na" : ok ? "aic-chip" : "aic-chip aic-chip-blocked"}>
          {na ? "n/a" : ok ? "pass" : "fail"}
        </span>
        <span className="aic-card-title" style={{ margin: 0 }}>
          {title}
        </span>
      </div>
      <div style={{ fontSize: 11, color: "var(--color-neutral-400)", lineHeight: 1.6 }}>
        {children}
      </div>
    </div>
  );
}

function Results({ submission }: { submission: SubmissionRecord }) {
  const coverage = `${submission.manifest_queries - submission.missing_queries.length}/${
    submission.expected_queries || submission.manifest_queries
  }`;
  return (
    <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
      <Card title="Manifest authority" ok={submission.manifest_is_official}>
        {submission.manifest_is_official
          ? "manifest official của BTC"
          : "KHÔNG phải manifest official — bản pack này chỉ dùng để diễn tập"}
        <div className="mono" style={{ marginTop: 4 }}>
          {submission.manifest_sha256.slice(0, 16)}… · {submission.manifest_queries} query
        </div>
      </Card>

      <Card title="Coverage" ok={submission.coverage_ok}>
        {coverage} query có đáp án
        {submission.missing_queries.length > 0 && (
          <div className="mono" style={{ marginTop: 4, color: "var(--color-accent-200)" }}>
            thiếu: {submission.missing_queries.slice(0, 8).join(", ")}
            {submission.missing_queries.length > 8 &&
              ` … +${submission.missing_queries.length - 8}`}
          </div>
        )}
      </Card>

      <Card title="Validator (submission)" ok={submission.validator_valid}>
        {submission.validator_valid
          ? `${submission.files} file · ${submission.total_rows} dòng, không lỗi`
          : `${submission.validator_errors.length} lỗi`}
        {submission.validator_errors.slice(0, 4).map((error, i) => (
          <div key={i} className="mono" style={{ color: "var(--color-accent-200)" }}>
            dòng {error.row} · {error.field}: {error.message}
          </div>
        ))}
        {submission.validator_warnings.slice(0, 3).map((warning, i) => (
          <div key={i} style={{ color: "var(--color-neutral-500)" }}>
            {warning}
          </div>
        ))}
      </Card>

      <Card title="Validator (ranked CSV)" ok={submission.ranked_valid}>
        {submission.ranked_valid
          ? "reviewed_ranked.csv hợp lệ"
          : `${submission.ranked_errors.length} lỗi trong ranked CSV`}
        {submission.ranked_errors.slice(0, 4).map((error, i) => (
          <div key={i} className="mono" style={{ color: "var(--color-accent-200)" }}>
            dòng {error.row} · {error.field}: {error.message}
          </div>
        ))}
      </Card>

      <Card
        title="Provenance"
        ok={submission.provenance_valid !== false}
        na={submission.provenance_valid === undefined}
      >
        {submission.provenance_valid === undefined
          ? "không có kiểm tra provenance cho lần pack này"
          : submission.provenance_valid
            ? "mọi frame nộp đi đều truy được về nguồn"
            : `${(submission.provenance_errors ?? []).length} lỗi provenance`}
        <div className="mono" style={{ marginTop: 4 }}>
          decoded {submission.decoded_frames_count ?? 0}
          {(submission.decoded_frames_refused ?? []).length > 0 &&
            ` · từ chối ${(submission.decoded_frames_refused ?? []).length}`}
        </div>
        {(submission.provenance_errors ?? []).slice(0, 3).map((error, i) => (
          <div key={i} style={{ color: "var(--color-accent-200)" }}>
            {error}
          </div>
        ))}
      </Card>

      <Card title="ZIP" ok={submission.upload_ready}>
        <div className="mono" style={{ wordBreak: "break-all" }}>
          {submission.zip_path}
        </div>
        <div className="mono" style={{ marginTop: 4 }}>
          sha256 {submission.zip_sha256.slice(0, 24)}…
        </div>
        <div className="mono">
          {submission.files} file · {submission.total_rows} dòng
        </div>
      </Card>
    </div>
  );
}

export default function SubmissionScreen({ ctrl }: { ctrl: WorkspaceController }) {
  const { view } = ctrl;
  const [note, setNote] = useState("");
  const [requireComplete, setRequireComplete] = useState(true);
  const [allowIncomplete, setAllowIncomplete] = useState(false);
  const [debugExport, setDebugExport] = useState(false);

  if (!view) return null;

  const picked = view.queries.filter((query) => query.in_pack);
  // Locked, so there is a ranking to pack; not packed, so the safety copy has
  // something to add. Zero of these means the button has no work and is hidden.
  const lockedUnpacked = view.queries.filter((query) => query.locked && !query.in_pack).length;
  const btcQueryFiles = view.round_policy.btc_query_files ?? "";
  const notReviewed = picked.filter((query) => !query.human_review_confirmed);
  const blocked = picked.filter((query) => query.blockers.length > 0);
  const freeze = view.freeze;
  const submission = view.submission;
  const staleFreeze = Boolean(freeze && freeze.revision !== view.revision);

  const freezeBlocked =
    picked.length === 0
      ? "nothing is in the pack — pick the queries this submission answers first"
      : notReviewed.length > 0
        ? `${notReviewed.length} picked query(ies) are not REVIEWED: ${notReviewed
            .map((q) => q.query_id)
            .join(", ")}`
        : blocked.length > 0
          ? `${blocked.length} picked query(ies) still have open blockers: ${blocked
              .map((q) => `${q.query_id} (${q.blockers.map((b) => b.code).join(", ")})`)
              .join("; ")}`
          : ctrl.mappedOnly === null
            ? "the round policy could not be read — nothing can be called official until it can"
            : "";

  const packBlocked = !freeze
    ? "freeze the reviewed rows first — a pack is built from a hash, not from the screen"
    : staleFreeze
      ? `the round moved after the freeze (revision ${freeze.revision} → ${view.revision}) — freeze again`
      : "";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div className="aic-card">
        <div className="aic-card-title">Manifest authority</div>
        <div style={{ fontSize: 12, color: "var(--color-neutral-400)", lineHeight: 1.7 }}>
          <div className="mono">
            {view.config_snapshot.official_manifest || "(server không đọc được manifest)"}
          </div>
          <div className="mono">
            expected {view.config_snapshot.expected_queries ?? "?"} query · pin{" "}
            {(view.config_snapshot.official_manifest_sha256_pin || "—").slice(0, 16)}…
          </div>
          <div>
            round policy:{" "}
            <span className="mono">
              mapped_only ={" "}
              {ctrl.mappedOnly === null ? "UNKNOWN" : ctrl.mappedOnly ? "true" : "false"}
            </span>{" "}
            — do backend quyết, frontend không có hằng số nào thay được.
          </div>
        </div>
        {!view.config_snapshot.official_manifest && (
          <Banner>
            <strong>MANIFEST AUTHORITY UNKNOWN</strong> — không có manifest official trên máy này.
            Vẫn pack được để diễn tập, nhưng kết quả là <strong>diagnostic</strong>, không phải bài
            nộp.
          </Banner>
        )}
      </div>

      <div className="aic-card" style={{ padding: 0 }}>
        <table className="aic-table">
          <thead>
            <tr>
              <th style={{ width: 168 }}>Query trong pack</th>
              <th style={{ width: 62 }}>Loại</th>
              <th style={{ width: 54 }}>Slot</th>
              <th style={{ width: 128 }}>Duyệt</th>
              <th>Chặn</th>
            </tr>
          </thead>
          <tbody>
            {picked.map((query) => (
              <tr key={query.query_id}>
                <td className="mono">{query.query_id}</td>
                <td className="mono">{query.query_type.toUpperCase()}</td>
                <td className="mono">{query.slots.filter((s) => !s.removed).length}</td>
                <td>
                  {query.human_review_confirmed ? (
                    <span className="aic-chip">REVIEWED</span>
                  ) : (
                    <span className="aic-chip aic-chip-blocked">
                      <span className="aic-dot" /> chưa duyệt
                    </span>
                  )}
                </td>
                <td style={{ color: "var(--color-accent-200)" }}>
                  {query.blockers.map((b) => b.code).join(", ") || "—"}
                </td>
              </tr>
            ))}
            {picked.length === 0 && (
              <tr>
                <td colSpan={5} style={{ color: "var(--color-neutral-500)" }}>
                  Chưa có query nào được đưa vào pack.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="aic-card">
        <div style={{ display: "flex", gap: 8, alignItems: "flex-end", flexWrap: "wrap" }}>
          <div className="aic-field" style={{ flex: 1, minWidth: 220 }}>
            <label htmlFor="aic-freeze-note">Ghi chú freeze (vào freeze.json và ledger)</label>
            <input
              id="aic-freeze-note"
              className="aic-input"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="vd: vòng 1, sau khi giải hết va chạm"
            />
          </div>
          <BlockedButton
            variant="primary"
            blockedReason={freezeBlocked}
            onClick={() => void ctrl.freeze(note, allowIncomplete)}
            title="write the reviewed rows to disk and hash them"
          >
            <Icon path={ICONS.lock} size={13} /> Freeze {picked.length} query
          </BlockedButton>
        </div>

        <label style={{ display: "flex", gap: 6, alignItems: "center", fontSize: 12 }}>
          <input
            type="checkbox"
            checked={allowIncomplete}
            onChange={(e) => setAllowIncomplete(e.target.checked)}
          />
          freeze khi chưa soi / chưa đủ coverage
          <span style={{ color: "var(--color-neutral-500)" }}>
            ({picked.length}/{view.config_snapshot.expected_queries ?? "?"} theo manifest) — waive
            coverage <em>và</em> dấu REVIEWED. Mọi cổng còn lại vẫn giữ nguyên (Q&amp;A vẫn phải có
            đáp án, TRAKE vẫn phải đủ n_events), và bản pack dựng từ freeze này
            <strong> không bao giờ </strong>
            được đánh dấu UPLOAD-READY
          </span>
        </label>

        {lockedUnpacked > 0 && (
          <div
            style={{
              display: "flex",
              gap: 10,
              alignItems: "center",
              padding: "8px 10px",
              border: "1px solid var(--color-neutral-700)",
              borderRadius: 6,
            }}
          >
            <button
              type="button"
              className="aic-btn"
              onClick={() => void ctrl.packEveryLockedQuery()}
              title="pack every locked query without a REVIEWED mark — the safety copy"
            >
              Gói an toàn · {lockedUnpacked} query chưa soi
            </button>
            <span style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
              Bản bảo hiểm đầu buổi: đóng gói câu trả lời của máy khi chưa ai soi. Tick ô trên rồi
              Freeze — kết quả mang dấu <strong>rehearsal</strong>, không thể UPLOAD-READY.
            </span>
          </div>
        )}
        {btcQueryFiles && (
          <div style={{ fontSize: 11, color: "var(--color-accent-200)" }}>
            Vòng này được cấu hình với thư mục file đề bài của BTC (
            <span className="mono">{btcQueryFiles}</span>). Khi đó bước Pack đối chiếu danh sách
            file BTC với các query đang được đóng gói và <strong>từ chối</strong> mọi file chưa có
            đáp án — nên freeze thiếu coverage sẽ dừng ở Pack. Đó là đúng cho đêm nộp bài; muốn
            diễn tập bước Pack thì trả lời đủ, hoặc chạy backend không đặt{" "}
            <span className="mono">AIC_BTC_QUERY_FILES</span>.
          </div>
        )}

        {freeze && (
          <div
            style={{
              fontSize: 11,
              color: "var(--color-neutral-400)",
              lineHeight: 1.7,
              borderTop: "1px solid var(--color-neutral-800)",
              paddingTop: 8,
            }}
          >
            <div className="mono">
              reviewed_sha256 {freeze.reviewed_sha256.slice(0, 32)}…
            </div>
            <div className="mono">
              {freeze.ranked_csv} · {freeze.rows} dòng · {freeze.queries.length} query · revision{" "}
              {freeze.revision} · {freeze.frozen_at.slice(0, 19).replace("T", " ")}
            </div>
            {freeze.incomplete && (
              <span className="aic-tag aic-tag-outline">
                FREEZE THIẾU COVERAGE — chỉ diễn tập
              </span>
            )}
            {staleFreeze && (
              <Banner>
                Vòng đã đổi sau khi freeze (revision {freeze.revision} → {view.revision}). Hash này
                không còn mô tả cái đang ở trên màn hình — freeze lại trước khi pack.
              </Banner>
            )}
          </div>
        )}
      </div>

      <div className="aic-card">
        <div style={{ display: "flex", gap: 14, alignItems: "center", flexWrap: "wrap" }}>
          <label style={{ display: "flex", gap: 6, alignItems: "center", fontSize: 12 }}>
            <input
              type="checkbox"
              checked={requireComplete}
              onChange={(e) => setRequireComplete(e.target.checked)}
            />
            require complete coverage
            <span style={{ color: "var(--color-neutral-500)" }}>
              (tắt = ZIP thiếu query, chỉ để diễn tập)
            </span>
          </label>
          <label style={{ display: "flex", gap: 6, alignItems: "center", fontSize: 12 }}>
            <input
              type="checkbox"
              checked={debugExport}
              onChange={(e) => setDebugExport(e.target.checked)}
            />
            debug export
            <span style={{ color: "var(--color-neutral-500)" }}>(gắn nhãn không phải bài nộp)</span>
          </label>
          <BlockedButton
            variant="primary"
            blockedReason={packBlocked}
            onClick={() => void ctrl.pack({ requireComplete, debugExport })}
            title="build the official ZIP from the frozen rows, then validate it"
          >
            <Icon path={ICONS.package} size={13} /> Pack + Validate
          </BlockedButton>
          {(!requireComplete || debugExport) && (
            <span style={{ fontSize: 11, color: "var(--color-accent-200)" }}>
              Bản pack này sẽ không được đánh dấu UPLOAD-READY.
            </span>
          )}
        </div>
      </div>

      {submission && (
        <>
          <div
            className="aic-card"
            style={{ flexDirection: "row", alignItems: "center", gap: 12 }}
          >
            {submission.upload_ready ? (
              <span className="aic-tag aic-tag-ready">UPLOAD-READY</span>
            ) : (
              <span className="aic-chip aic-chip-blocked">
                <span className="aic-dot" /> CHƯA NỘP ĐƯỢC
              </span>
            )}
            <span style={{ fontSize: 12, color: "var(--color-neutral-300)", flex: 1 }}>
              {submission.upload_ready
                ? "Server đã dựng ZIP, chạy validator official, kiểm tra coverage và provenance — tất cả đều pass."
                : submission.from_incomplete_freeze
                  ? "Bản pack này dựng từ một freeze chưa đủ coverage. ZIP có thật và validator có chạy thật, nhưng đây là bản diễn tập — không nộp."
                  : "Một trong các thẻ dưới đây fail. Không có đường vòng nào từ UI: sửa nguyên nhân rồi Freeze + Pack lại."}
            </span>
            <span className="mono" style={{ fontSize: 11, color: "var(--color-neutral-500)" }}>
              packed {submission.packed_at.slice(0, 19).replace("T", " ")}
              {submission.debug_export && " · DEBUG EXPORT"}
            </span>
          </div>
          <Results submission={submission} />
          <Banner tone="quiet">
            ZIP nằm ở <span className="mono">{submission.out_dir}</span> trên máy chạy backend. UI
            không tải file về — thao tác upload lên hệ thống BTC vẫn do người vận hành làm tay, và
            đó là chủ ý: <Num value={submission.total_rows} /> dòng đã được server ký bằng
            sha256 ở trên.
          </Banner>
        </>
      )}
    </div>
  );
}
