import { useEffect, useState } from "react";
import { FiCheckCircle, FiRotateCcw, FiSend } from "react-icons/fi";
import type {
  QueryItem,
  SearchResult,
  SubmissionRecord,
  SubmitRequest,
} from "../types";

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
    if (!skipConfirm) {
      const confirmed = window.confirm(
        `Submit ${selectedFrame.frame_id} cho query ${currentQuery?.query_id ?? "manual"}?`,
      );
      if (!confirmed) return;
    }
    await onSubmit({
      batch_id: batchId ?? "default",
      query_id: currentQuery?.query_id ?? "manual",
      query_type: currentQuery?.query_type ?? "kis",
      query_text: currentQuery?.query_text ?? queryText,
      dataset_scope: currentQuery?.scope_id ?? currentScope ?? "all",
      frame_id: selectedFrame.frame_id,
      video_id: selectedFrame.video_id,
      timestamp: selectedFrame.timestamp,
      answer_text: null,
      method: "manual",
      confidence: selectedFrame.score,
      adapter: "generic_csv",
    });
  };

  return (
    <section
      className="mt-4 pt-4 text-left"
      style={{ borderTop: "1px solid var(--border-subtle)" }}
    >
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={handleSubmit}
          disabled={submitting}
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
