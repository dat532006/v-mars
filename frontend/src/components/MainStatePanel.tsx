import type { SearchResult, SearchFilters } from "../types";
import MainStatePanelContent from "./MainStatePanelContent";

export interface MainStatePanelProps {
  error: string | null;
  loading: boolean;
  results: SearchResult[];
  hasSearched: boolean;
  queryTime: number;
  total: number;
  searchQuery: string;
  warnings: string[];
  modelsUsed: string[];
  appliedFilters: SearchFilters;
  onSelect: (r: SearchResult) => void;
  onSearchSimilar?: (r: SearchResult) => void;
  onRetry: () => void;
  onBackFromSimilar?: () => void;
  isSimilarMode?: boolean;
  focusedIndex?: number;
}

export default function MainStatePanel({
  error,
  loading,
  results,
  hasSearched,
  queryTime,
  total,
  searchQuery,
  warnings,
  modelsUsed,
  appliedFilters,
  onSelect,
  onSearchSimilar,
  onRetry,
  onBackFromSimilar,
  isSimilarMode,
  focusedIndex,
}: MainStatePanelProps) {
  // F-9 fix: backend appends tokens like "ocr_bm25", "asr_bm25", "object_filter"
  // — never the bare words. Use substring match so badges light up correctly.
  const ocrRan = modelsUsed.some((m) => m.includes("ocr"));
  const asrRan = modelsUsed.some((m) => m.includes("asr"));
  const objectRan = modelsUsed.some((m) => m.includes("object"));

  let panelTitle = "RESULTS";
  if (error) panelTitle = "ERROR";
  else if (loading)
    panelTitle = isSimilarMode ? "SEARCHING SIMILAR" : "SEARCHING";
  else if (isSimilarMode) panelTitle = "SIMILAR RESULTS";

  return (
    <div
      className="flex flex-col text-left"
      style={{
        background: "var(--color-surface)",
        border: "1px solid var(--border-subtle)",
        borderRadius: "var(--rounded-lg)",
        minHeight: "380px",
        padding: "28px",
      }}
    >
      <div
        className="flex items-center justify-between mb-5 pb-3"
        style={{ borderBottom: "1px solid var(--border-subtle)" }}
      >
        <h2
          className="text-xs font-bold uppercase font-label text-left"
          style={{ color: "var(--color-primary)", letterSpacing: "0.06em" }}
        >
          {panelTitle}
        </h2>

        {hasSearched && !loading && !error && results.length > 0 && (
          <div
            className="flex items-center gap-3 text-[10px] font-label"
            style={{ color: "var(--color-secondary)" }}
          >
            <span className="flex items-center gap-1.5">
              <span
                className="w-1.5 h-1.5 rounded-full"
                style={{ background: "#4ade80" }}
              ></span>
              <span style={{ fontWeight: 600, color: "#4ade80" }}>OK</span>
            </span>
            <span style={{ color: "var(--text-muted)" }}>|</span>
            <span>
              Tìm thấy:{" "}
              <span style={{ color: "var(--color-primary)", fontWeight: 600 }}>
                {total}
              </span>
            </span>
            <span style={{ color: "var(--text-muted)" }}>|</span>
            <span>
              <span style={{ color: "var(--color-tertiary)", fontWeight: 600 }}>
                {queryTime}ms
              </span>
            </span>
            <span style={{ color: "var(--text-muted)" }}>|</span>
            <span className="flex items-center gap-1">
              Kenh ran:{" "}
              {/* F-9: badges driven by meta.models_used (what backend actually ran),
                  NOT by appliedFilters (what was requested). A channel that was
                  requested but absent from models_used is shown as inactive. */}
              <span
                style={{
                  fontWeight: 600,
                  color: ocrRan
                    ? "#16A34A"
                    : "var(--text-muted)",
                }}
                title={
                  appliedFilters.use_ocr && !ocrRan
                    ? "OCR duoc yeu cau nhung khong chay (data unavailable)"
                    : undefined
                }
              >
                OCR{" "}
                {ocrRan
                  ? "ran"
                  : appliedFilters.use_ocr
                    ? "req/no-data"
                    : "off"}
              </span>
              <span style={{ color: "var(--text-muted)", margin: "0 4px" }}>
                |
              </span>
              <span
                style={{
                  fontWeight: 600,
                  color: asrRan
                    ? "#16A34A"
                    : "var(--text-muted)",
                }}
                title={
                  appliedFilters.use_asr && !asrRan
                    ? "ASR duoc yeu cau nhung khong chay (data unavailable)"
                    : undefined
                }
              >
                ASR{" "}
                {asrRan
                  ? "ran"
                  : appliedFilters.use_asr
                    ? "req/no-data"
                    : "off"}
              </span>
              <span style={{ color: "var(--text-muted)", margin: "0 4px" }}>
                |
              </span>
              <span
                style={{
                  fontWeight: 600,
                  color: objectRan
                    ? "#16A34A"
                    : "var(--text-muted)",
                }}
                title={
                  appliedFilters.use_objects && !objectRan
                    ? "Object duoc yeu cau nhung khong chay (data unavailable)"
                    : undefined
                }
              >
                Object{" "}
                {objectRan
                  ? "ran"
                  : appliedFilters.use_objects
                    ? "req/no-data"
                    : "off"}
              </span>
            </span>
          </div>
        )}
        {isSimilarMode && onBackFromSimilar && (
          <button
            type="button"
            onClick={onBackFromSimilar}
            className="text-xs font-semibold cursor-pointer"
            style={{ color: "var(--color-tertiary)" }}
          >
            ← Quay lại kết quả search
          </button>
        )}
      </div>

      {!error && warnings.length > 0 && (
        <div className="mb-4" role="status">
          <p
            className="text-[10px] font-label py-1.5 px-3 inline-block"
            style={{
              color: "#fbbf24",
              background: "rgba(180, 130, 0, 0.1)",
              border: "1px solid rgba(180, 130, 0, 0.2)",
              borderRadius: "var(--rounded-md)",
            }}
          >
            Hệ thống phản hồi: {warnings.join("; ")}
          </p>
        </div>
      )}

      <div className="flex-1 flex flex-col">
        <MainStatePanelContent
          error={error}
          loading={loading}
          results={results}
          hasSearched={hasSearched}
          searchQuery={searchQuery}
          onSelect={onSelect}
          onSearchSimilar={onSearchSimilar}
          onRetry={onRetry}
          focusedIndex={focusedIndex}
          isSimilarMode={isSimilarMode}
        />
      </div>
    </div>
  );
}
