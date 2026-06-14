import { useCallback, useEffect, useState } from "react";
import api from "../utils/api";
import type {
  ApiEnvelope,
  SubmissionRecord,
  SubmitRequest,
  SubmitResponse,
} from "../types";

interface HealthVersions {
  config_version: string;
  index_version: string;
}

export default function useSubmit() {
  const [history, setHistory] = useState<SubmissionRecord[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [versions, setVersions] = useState<HealthVersions>({
    config_version: "unknown",
    index_version: "unknown",
  });

  useEffect(() => {
    let cancelled = false;
    api
      .get<ApiEnvelope<Record<string, unknown>>>("/api/health")
      .then((response) => {
        if (cancelled) return;
        const data = response.data.data;
        setVersions({
          config_version: String(data?.config_version ?? "unknown"),
          index_version: String(data?.index_version ?? "unknown"),
        });
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, []);

  const submit = useCallback(
    async (request: SubmitRequest) => {
      setSubmitting(true);
      setSubmitError(null);
      setNotice(null);
      const payload = { ...versions, ...request };
      try {
        const response = await api.post<ApiEnvelope<SubmitResponse>>(
          "/api/submit",
          payload,
        );
        if (!response.data.success || !response.data.data) {
          throw new Error(response.data.message || "Submit failed");
        }
        const record: SubmissionRecord = {
          id: response.data.data.submission_id,
          frame_id: payload.frame_id,
          video_id: payload.video_id,
          timestamp: payload.timestamp,
          query_id: payload.query_id,
          batch_id: payload.batch_id,
          created_at: new Date().toISOString(),
        };
        setHistory((current) => [record, ...current].slice(0, 10));
        setNotice(`Đã submit frame ${payload.frame_id}`);
      } catch (err) {
        setSubmitError(err instanceof Error ? err.message : "Submit failed");
      } finally {
        setSubmitting(false);
      }
    },
    [versions],
  );

  // Note (W4 Review): undo is client-side only. It does not call an API rollback.
  // This is acceptable per UI contract, but beware of backend `submission_log` mismatch during mock.
  const undoLast = useCallback(() => {
    setHistory((current) => {
      if (current.length === 0) return current;
      setNotice(`Đã undo submit #${current[0].id} (local only)`);
      return current.slice(1);
    });
  }, []);

  return {
    submit,
    undoLast,
    history,
    submitting,
    submitError,
    notice,
    lastSubmission: history[0] ?? null,
    versions,
  };
}
