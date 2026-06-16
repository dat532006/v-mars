import { useEffect, useMemo, useState } from "react";
import { FiList } from "react-icons/fi";
import useQueryBatch from "../hooks/useQueryBatch";
import type { QueryBatch, QueryItem, SearchResult } from "../types";
import ExportPanel from "./ExportPanel";
import QueryBatchImportForm from "./QueryBatchImportForm";
import QueryList from "./QueryList";
import SaveSelectionControls from "./SaveSelectionControls";

const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

interface QueryBatchPanelProps {
  onSelectQuery: (queryText: string, queryId: string, scopeId?: string) => void;
  selectedFrame?: SearchResult | null;
  currentQueryId?: string | null;
  onQueryContextChange?: (
    query: QueryItem | null,
    batch: QueryBatch | null,
  ) => void;
  configVersion?: string;
  indexVersion?: string;
}

const MOCK_QUERIES: QueryItem[] = [
  {
    query_id: "q001",
    query_text: "người đi xe máy trên cầu",
    query_type: "kis",
    status: "todo",
    scope_id: "all",
  },
  {
    query_id: "q002",
    query_text: "biển hiệu có chữ UBND",
    query_type: "kis",
    status: "todo",
    scope_id: "all",
  },
  {
    query_id: "q003",
    query_text: "ba người mặc áo trắng",
    query_type: "kis",
    status: "todo",
    scope_id: "all",
  },
  {
    query_id: "q004",
    query_text: "xe ô tô đỗ trước cổng trường",
    query_type: "kis",
    status: "todo",
    scope_id: "all",
  },
  {
    query_id: "q005",
    query_text: "người nói về giáo dục",
    query_type: "qa",
    status: "todo",
    scope_id: "all",
  },
];

const MOCK_BATCH: QueryBatch = {
  batch_id: "w4_mock",
  scope_id: "all",
  total: MOCK_QUERIES.length,
  status_counts: { todo: MOCK_QUERIES.length },
  queries: MOCK_QUERIES,
};

/** Empty batch shown when no real batch is loaded and VITE_USE_MOCK is off */
const EMPTY_BATCH: QueryBatch = {
  batch_id: "",
  scope_id: "all",
  total: 0,
  status_counts: {},
  queries: [],
};

export default function QueryBatchPanel({
  onSelectQuery,
  selectedFrame,
  currentQueryId,
  onQueryContextChange,
  configVersion = "unknown",
  indexVersion = "unknown",
}: QueryBatchPanelProps) {
  const {
    batch,
    batchLoading,
    batchError,
    importBatch,
    loadBatch,
    saveSelection,
  } = useQueryBatch();
  const [batchId, setBatchId] = useState(
    () => localStorage.getItem("v-mars-current-batch") ?? "",
  );
  const [localQueryId, setLocalQueryId] = useState<string | null>(null);

  useEffect(() => {
    if (batchId) loadBatch(batchId);
  }, [batchId, loadBatch]);

  // When USE_MOCK is on: use the hardcoded mock batch as fallback.
  // When USE_MOCK is off: show empty state when no real batch is loaded (no silent fake data).
  const fallbackBatch = useMemo<QueryBatch>(
    () => (USE_MOCK ? MOCK_BATCH : EMPTY_BATCH),
    [],
  );
  const displayBatch = batch ?? fallbackBatch;
  const activeQueryId = currentQueryId ?? localQueryId;
  const activeQuery =
    displayBatch.queries.find((query) => query.query_id === activeQueryId) ??
    null;

  useEffect(() => {
    onQueryContextChange?.(activeQuery, displayBatch);
  }, [activeQuery, displayBatch, onQueryContextChange]);

  const handleSelect = (query: QueryItem) => {
    setLocalQueryId(query.query_id);
    onSelectQuery(query.query_text, query.query_id, query.scope_id);
  };

  return (
    <>
      <div
        className="p-5"
        style={{
          background: "var(--color-surface)",
          borderRadius: "var(--rounded-lg)",
          border: "1px solid var(--border-subtle)",
        }}
      >
        <div
          className="flex items-center justify-between mb-4 pb-3"
          style={{ borderBottom: "1px solid var(--border-subtle)" }}
        >
          <h3
            className="text-xs font-bold uppercase tracking-wider flex items-center gap-2"
            style={{ color: "var(--color-primary)", letterSpacing: "0.06em" }}
          >
            <FiList size={14} style={{ color: "var(--color-secondary)" }} />
            Danh sách Truy vấn
          </h3>
          <span
            className="text-[10px] px-2 py-0.5 font-label"
            style={{
              background: "var(--color-neutral)",
              borderRadius: "var(--rounded-sm)",
              border: "1px solid var(--border-subtle)",
              color: "var(--color-secondary)",
            }}
          >
            Scope:{" "}
            <span style={{ color: "var(--color-tertiary)", fontWeight: 600 }}>
              {displayBatch.scope_id ?? "all"}
            </span>
          </span>
        </div>

        <QueryBatchImportForm
          batchId={batchId}
          setBatchId={setBatchId}
          displayBatch={displayBatch}
          batchLoading={batchLoading}
          batchError={batchError}
          importBatch={importBatch}
        />

        {!USE_MOCK && displayBatch.queries.length === 0 && !batchLoading && (
          <div
            className="text-xs py-3 px-2 text-center"
            style={{ color: "var(--text-muted)", fontStyle: "italic" }}
          >
            {batchError
              ? `Loi tai batch: ${batchError}`
              : "Chua tai batch. Nhap Batch ID de tai danh sach truy van."}
          </div>
        )}
        <QueryList
          queries={displayBatch.queries}
          activeQueryId={activeQueryId}
          handleSelect={handleSelect}
        />

        <SaveSelectionControls
          activeQuery={activeQuery}
          selectedFrame={selectedFrame}
          displayBatch={displayBatch}
          saveSelection={saveSelection}
        />
      </div>
      <ExportPanel
        batch={displayBatch}
        configVersion={configVersion}
        indexVersion={indexVersion}
      />
    </>
  );
}
