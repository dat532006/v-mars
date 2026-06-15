import { useCallback, useState } from "react";
import api from "../utils/api";
import type {
  ApiEnvelope,
  QueryBatch,
  QueryItem,
  SelectedAnswer,
} from "../types";

const normalizeBatch = (
  data: Partial<QueryBatch> | null,
): QueryBatch | null => {
  if (!data) return null;
  const queries = data.queries ?? [];
  return {
    batch_id: data.batch_id ?? "default",
    scope_id: data.scope_id ?? "all",
    total: data.total ?? queries.length,
    status_counts: data.status_counts ?? countStatuses(queries),
    queries,
  };
};

const countStatuses = (queries: QueryItem[]) =>
  queries.reduce<Record<string, number>>((counts, query) => {
    counts[query.status] = (counts[query.status] ?? 0) + 1;
    return counts;
  }, {});

export default function useQueryBatch() {
  const [batch, setBatch] = useState<QueryBatch | null>(null);
  const [batchLoading, setBatchLoading] = useState(false);
  const [batchError, setBatchError] = useState<string | null>(null);

  const loadBatch = useCallback(async (batchId: string) => {
    if (!batchId.trim()) return;
    setBatchLoading(true);
    setBatchError(null);
    try {
      const response = await api.get<ApiEnvelope<QueryBatch>>(
        `/api/query-batch/${encodeURIComponent(batchId.trim())}`,
      );
      if (!response.data.success) {
        throw new Error(response.data.message || "Load batch failed");
      }
      setBatch(normalizeBatch(response.data.data));
    } catch (err) {
      setBatchError(err instanceof Error ? err.message : "Load batch failed");
    } finally {
      setBatchLoading(false);
    }
  }, []);

  const importBatch = useCallback(
    async (
      sourceType: string,
      sourcePath: string,
      batchId: string,
      scopeId = "all",
    ) => {
      setBatchLoading(true);
      setBatchError(null);
      try {
        const response = await api.post<
          ApiEnvelope<{ batch_id: string; queries: QueryItem[] }>
        >("/api/query-batch/import", {
          source_type: sourceType,
          source_path: sourcePath,
          batch_id: batchId,
          default_scope_id: scopeId,
        });
        if (!response.data.success || !response.data.data) {
          throw new Error(response.data.message || "Import batch failed");
        }
        localStorage.setItem("v-mars-current-batch", batchId);
        const queries = response.data.data.queries;
        setBatch({
          batch_id: batchId,
          scope_id: scopeId,
          total: queries.length,
          status_counts: countStatuses(queries),
          queries,
        });
        await loadBatch(batchId);
      } catch (err) {
        setBatchError(
          err instanceof Error ? err.message : "Import batch failed",
        );
      } finally {
        setBatchLoading(false);
      }
    },
    [loadBatch],
  );

  const saveSelection = useCallback(
    async (
      queryId: string,
      batchId: string,
      answer: SelectedAnswer,
      confidence = 0,
      notes = "",
    ) => {
      setBatchError(null);
      try {
        const response = await api.patch<ApiEnvelope<unknown>>(
          `/api/query/${encodeURIComponent(queryId)}/selection`,
          { batch_id: batchId, selected_answer: answer, confidence, notes },
        );
        if (!response.data.success) {
          throw new Error(response.data.message || "Save selection failed");
        }
        setBatch((current) => {
          if (!current) return current;
          const queries = current.queries.map((query) =>
            query.query_id === queryId
              ? {
                  ...query,
                  status: "selected" as const,
                  selected_answer: answer,
                  confidence,
                  notes,
                }
              : query,
          );
          return {
            ...current,
            status_counts: countStatuses(queries),
            queries,
          };
        });
      } catch (err) {
        setBatchError(
          err instanceof Error ? err.message : "Save selection failed",
        );
      }
    },
    [],
  );

  return {
    batch,
    batchLoading,
    batchError,
    importBatch,
    loadBatch,
    saveSelection,
  };
}
