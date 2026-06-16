import { useEffect, useState } from "react";
import { FiCheckCircle, FiRotateCcw, FiSend } from "react-icons/fi";
import type {
  QueryItem,
  SearchResult,
  SubmissionRecord,
  SubmitRequest,
} from "../types";

const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

interface SubmitPanelProps {
  selectedFrame: SearchResult;
  currentQuery: QueryItem | null;
  batchId: string | null;
  currentScope: string;
  queryText: string;
  submitting: boolean;
  submitError: string | null;
  notice: string | null;
  history: SubmissionRecord[];
  onSubmit: (request: SubmitRequest) => Promise<void>;
  onUndo: () => void;
}

export default function SubmitPanel({
  selectedFrame,
  currentQuery,
  batchId,
  currentScope,
  queryText,
  submitting,
  submitError,
  notice,
  history,
  onSubmit,
  onUndo,
}: SubmitPanelProps) {
  const [skipConfirm, setSkipConfirm] = useState(
    () => localStorage.getItem("v-mars-skip-submit-confirm") === "true",
  );
  const [showHistory, setShowHistory] = useState(false);

  useEffect(() => {
    localStorage.setItem("v-mars-skip-submit-confirm", String(skipConfirm));
  }, [skipConfirm]);

  const handleSubmit = async () => {
    // F-8: block submission in mock mode — mock frame_ids must not reach the real API
    if (USE_MOCK) return;

    if (!skipConfirm) {
      const confirmed = window.confirm(
        `Submit ${selectedFrame.frame_id} cho query ${currentQuery?.query_id ?? "manual"}?`,
      );
      if (!confirmed) return;
    }

    const queryType = currentQuery?.query_type ?? "kis";

    // F-12: branch payload by query_type per api_contract §12
    // For "qa" queries: send answer_text + evidence_frame_id, no raw coordinates as answer.
    // confidence comes from the user (QueryItem), not from retrieval score.
    const qaFields: Partial<SubmitRequest> =
      queryType === "qa"
        ? {
            answer_text: currentQuery?.selected_answer?.answer_text ?? null,
            evidence_frame_id:
              currentQuery?.selected_answer?.evidence_frame_id ??
              selectedFrame.frame_id,
          }
        : {
            answer_text: null,
          };

    // F-12: do NOT send selectedFrame.score as confidence — it is a retrieval similarity,
    // not a user-supplied confidence. Use QueryItem.confidence if the user provided it.
    const userConfidence = currentQuery?.confidence ?? null;

    await onSubmit({
      batch_id: batchId ?? "default",
      query_id: currentQuery?.query_id ?? "manual",
      query_type: queryType,
      query_text: currentQuery?.query_text ?? queryText,
      dataset_scope: currentQuery?.scope_id ?? currentScope ?? "all",
      frame_id: selectedFrame.frame_id,
      video_id: selectedFrame.video_id,
      timestamp: selectedFrame.timestamp,
      method: "manual",
      confidence: userConfidence,
      adapter: "generic_csv",
      ...qaFields,
    });
  };

  return (
    <section
      className="mt-4 pt-4 text-left"
      style={{ borderTop: "1px solid var(--border-subtle)" }}
    >
      {USE_MOCK && (
        <p className="mb-2 text-xs font-semibold" style={{ color: "#b45309" }}>
          Submit bi chan trong MOCK MODE. Tat VITE_USE_MOCK de submit that.
        </p>
      )}
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={handleSubmit}
          disabled={submitting || USE_MOCK}
          title={USE_MOCK ? "Submit bi chan trong MOCK MODE" : undefined}
          className="flex items-center gap-2 px-3 py-2 text-xs font-semibold cursor-pointer disabled:opacity-50"
          style={{
            borderRadius: "var(--rounded-md)",
            background: "var(--color-tertiary)",
            color: "var(--color-on-primary)",
          }}
        >
          <FiSend size={14} />
          {submitting ? "Đang submit" : "Submit"}
        </button>
        <button
          type="button"
          onClick={onUndo}
          disabled={history.length === 0}
          className="flex items-center gap-2 px-3 py-2 text-xs font-semibold cursor-pointer disabled:opacity-40"
          style={{
            borderRadius: "var(--rounded-md)",
            border: "1px solid var(--border-subtle)",
            color: "var(--color-secondary)",
          }}
        >
          <FiRotateCcw size={14} />
          Undo
        </button>
        <label className="ml-auto flex items-center gap-2 text-[10px]">
          <input
            type="checkbox"
            checked={skipConfirm}
            onChange={(event) => setSkipConfirm(event.target.checked)}
          />
          Bỏ qua xác nhận
        </label>
      </div>
      {notice && (
        <p className="mt-2 flex items-center gap-1 text-xs text-green-700">
          <FiCheckCircle size={13} />
          {notice}
        </p>
      )}
      {submitError && (
        <p className="mt-2 text-xs text-red-600">{submitError}</p>
      )}
      <button
        type="button"
        onClick={() => setShowHistory((value) => !value)}
        className="mt-3 text-[10px] font-semibold uppercase cursor-pointer"
        style={{ color: "var(--color-secondary)" }}
      >
        Lịch sử submit ({history.length})
      </button>
      {showHistory && (
        <div className="mt-2 space-y-1">
          {history.length === 0 ? (
            <p className="text-xs" style={{ color: "var(--text-muted)" }}>
              Chưa có submit local.
            </p>
          ) : (
            history.map((item) => (
              <div
                key={item.id}
                className="text-[10px] font-label flex justify-between gap-2"
                style={{ color: "var(--color-secondary)" }}
              >
                <span>#{item.id}</span>
                <span>{item.query_id}</span>
                <span>{item.frame_id}</span>
                <span>{new Date(item.created_at).toLocaleTimeString()}</span>
              </div>
            ))
          )}
        </div>
      )}
    </section>
  );
}
