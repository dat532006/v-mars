import { useCallback, useState } from "react";
import api from "../utils/api";
import type { ApiEnvelope, ExportRequest, ValidateResponse } from "../types";

export default function useSubmissionExport() {
  const [exporting, setExporting] = useState(false);
  const [validating, setValidating] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [exportPath, setExportPath] = useState<string | null>(null);
  const [validateResult, setValidateResult] = useState<ValidateResponse | null>(
    null,
  );

  const exportSubmission = useCallback(async (request: ExportRequest) => {
    setExporting(true);
    setExportError(null);
    try {
      const response = await api.post<ApiEnvelope<Record<string, unknown>>>(
        "/api/submission/export",
        request,
      );
      if (!response.data.success) {
        throw new Error(response.data.message || "Export failed");
      }
      // F-14: export response returns `file` (contract primary key); fall back to
      // `output_path` (legacy) then to the request value as last resort.
      const returnedPath =
        response.data.data?.file ??
        response.data.data?.output_path ??
        request.output_path;
      setExportPath(String(returnedPath));
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Export failed");
    } finally {
      setExporting(false);
    }
  }, []);

  const validateSubmission = useCallback(
    async (adapter: string, file: string, batchId: string) => {
      setValidating(true);
      setExportError(null);
      try {
        const response = await api.post<ApiEnvelope<ValidateResponse>>(
          "/api/submission/validate",
          { adapter, file, batch_id: batchId },
        );
        setValidateResult(
          response.data.data ?? { valid: false, errors: [], warnings: [] },
        );
      } catch (err) {
        setExportError(err instanceof Error ? err.message : "Validate failed");
      } finally {
        setValidating(false);
      }
    },
    [],
  );

  return {
    exportSubmission,
    validateSubmission,
    exporting,
    validating,
    exportError,
    exportPath,
    validateResult,
  };
}
