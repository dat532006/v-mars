import { coverageState, effectiveSubmissionPolicy, SCORE_CUTOFFS } from "../submissionSelection";
import type { WorkspaceController } from "../useWorkspace";
import type { QueryView } from "../workspaceTypes";
import { Banner } from "./ConsoleBits";
import SubmissionPolicyControls from "./SubmissionPolicyControls";

function coverageGlyph(finalRows: number, cutoff: number): string {
  const state = coverageState(finalRows, cutoff);
  return state === "covered" ? "✓" : state === "partial" ? "partial" : "—";
}

export default function QuerySubmissionPanel({
  ctrl,
  query,
}: {
  ctrl: WorkspaceController;
  query: QueryView;
}) {
  const view = ctrl.view!;
  const policy = effectiveSubmissionPolicy(query, view.submission_policy);
  const preview = query.submission_preview;
  const disabled = Boolean(ctrl.busy || ctrl.offline);

  return (
    <section className="aic-card aic-submission-panel" aria-label="Submission selection">
      <div className="aic-stage-heading">
        <div>
          <span className="aic-card-title">Submission</span>{" "}
          <span className="aic-tag aic-tag-outline">
            {query.submission_policy_source === "query_override"
              ? "PER-QUERY OVERRIDE"
              : "GLOBAL DEFAULT"}
          </span>
        </div>
        <span className="mono aic-muted">
          Machine pool {query.slots.length} · Selected {query.selected_for_submission.length} · Final {preview.final_rows}
        </span>
      </div>
      <SubmissionPolicyControls
        policy={policy}
        disabled={disabled}
        onChange={(next) => void ctrl.setQuerySubmissionPolicy(query.query_id, next)}
      />
      <div className="aic-action-row">
        {query.submission_policy_override ? (
          <button
            type="button"
            className="aic-btn aic-btn-sm"
            disabled={disabled}
            onClick={() => void ctrl.setQuerySubmissionPolicy(query.query_id, null)}
          >
            Dùng global default
          </button>
        ) : (
          <span className="aic-muted">
            Thay đổi control ở đây sẽ tạo per-query override rõ ràng.
          </span>
        )}
        <button
          type="button"
          className="aic-btn aic-btn-sm"
          disabled={disabled || query.selected_for_submission.length < 2}
          onClick={() =>
            void ctrl.mutateSubmissionSelection(query.query_id, "restore_machine")
          }
        >
          Restore machine order
        </button>
        <span className="aic-muted">
          Coverage:{" "}
          {SCORE_CUTOFFS.map((cutoff) => (
            <span key={cutoff} className="mono aic-coverage-cutoff">
              R@{cutoff} {coverageGlyph(preview.final_rows, cutoff)}
            </span>
          ))}
        </span>
      </div>
      {query.selected_for_submission.length > 0 && (
        <ol className="aic-submission-order">
          {query.selected_for_submission.map((machineRank, index) => {
            const finalRow = preview.final_order.find(
              (row) => row.machine_rank === machineRank && row.selection_source === "human",
            );
            return (
              <li key={machineRank}>
                <span className="mono">
                  #{index + 1} · M{machineRank} · {finalRow?.identity ?? "candidate unavailable"}
                </span>
                {finalRow?.frame_kind === "VIDEO_BACKED_INTERMEDIATE" && (
                  <span className="aic-tag aic-tag-outline">VIDEO FRAME</span>
                )}
                <span className="aic-action-row">
                  <button
                    type="button"
                    className="aic-btn aic-btn-sm"
                    disabled={disabled || index === 0}
                    onClick={() =>
                      void ctrl.mutateSubmissionSelection(query.query_id, "move_first", machineRank)
                    }
                  >
                    First
                  </button>
                  <button
                    type="button"
                    className="aic-btn aic-btn-sm"
                    disabled={disabled || index === 0}
                    onClick={() =>
                      void ctrl.mutateSubmissionSelection(query.query_id, "move_up", machineRank)
                    }
                  >
                    ↑
                  </button>
                  <button
                    type="button"
                    className="aic-btn aic-btn-sm"
                    disabled={
                      disabled || index === query.selected_for_submission.length - 1
                    }
                    onClick={() =>
                      void ctrl.mutateSubmissionSelection(query.query_id, "move_down", machineRank)
                    }
                  >
                    ↓
                  </button>
                  <button
                    type="button"
                    className="aic-btn aic-btn-sm"
                    disabled={disabled}
                    onClick={() =>
                      void ctrl.mutateSubmissionSelection(query.query_id, "remove", machineRank)
                    }
                  >
                    Remove
                  </button>
                </span>
              </li>
            );
          })}
        </ol>
      )}
      <div className="aic-export-summary">
        <span>Human <strong>{preview.human_selected_rows}</strong></span>
        <span>Machine tail <strong>{preview.machine_fallback_rows}</strong></span>
        <span>Map <strong>{preview.mapped_rows}</strong></span>
        <span>Intermediate <strong>{preview.intermediate_rows}</strong></span>
        <span>Status <strong>{preview.ready ? "READY" : "BLOCKED"}</strong></span>
      </div>
      {[...preview.errors, ...preview.warnings].map((issue) => (
        <Banner key={`${issue.code}-${issue.identity}-${issue.affected_ranks.join("-")}`}>
          <strong>{issue.code}</strong> — {issue.message}
        </Banner>
      ))}
      {preview.final_order.length > 0 && (
        <details>
          <summary>Preview exact final order · {preview.final_rows} rows</summary>
          <ol className="mono aic-preview-order">
            {preview.final_order.map((row) => (
              <li key={`${row.submission_rank}-${row.identity}`}>
                S{row.submission_rank} ← M{row.machine_rank} · {row.identity} · {row.selection_source}
              </li>
            ))}
          </ol>
        </details>
      )}
      <span className="aic-muted">
        SELECTED_FOR_SUBMISSION là membership của ZIP; REVIEWED vẫn là gate xác nhận
        độc lập.
      </span>
    </section>
  );
}
