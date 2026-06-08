import { useState, useCallback } from "react";
import { FiSearch, FiAlertCircle, FiRefreshCw } from "react-icons/fi";
import SearchBox from "./components/SearchBox";
import ResultGrid from "./components/ResultGrid";
import FramePreview from "./components/FramePreview";
import QueryBatchPanel from "./components/QueryBatchPanel";
import FilterPanel from "./components/FilterPanel";
import useSearch from "./hooks/useSearch";
import type { SearchResult, SearchFilters } from "./types";
import { AppLogo } from "./components/brand/AppLogo";

/* ─────────────────────────────────────────────
   State rendering helpers (contract §4)
   Error > Loading > Success+results > Empty
   Never render multiple states simultaneously.
   ───────────────────────────────────────────── */

function MainStatePanel({
  error,
  loading,
  results,
  hasSearched,
  queryTime,
  total,
  searchQuery,
  warnings,
  appliedFilters,
  onSelect,
  onRetry,
}: {
  error: string | null;
  loading: boolean;
  results: SearchResult[];
  hasSearched: boolean;
  queryTime: number;
  total: number;
  searchQuery: string;
  warnings: string[];
  appliedFilters: SearchFilters;
  onSelect: (r: SearchResult) => void;
  onRetry: () => void;
}) {
  // Determine which panel header label to show
  let panelTitle = "RESULTS";
  if (error) panelTitle = "ERROR";
  else if (loading) panelTitle = "SEARCHING";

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
      {/* Panel header */}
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

        {/* Stats bar — only when successful */}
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
              Bộ lọc:{" "}
              <span
                style={{
                  fontWeight: 600,
                  color: appliedFilters.use_ocr
                    ? "#16A34A"
                    : "var(--text-muted)",
                }}
              >
                OCR {appliedFilters.use_ocr ? "ON" : "OFF"}
              </span>
            </span>
          </div>
        )}
      </div>

      {/* Warnings (non-blocking, shown above content when no error) */}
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

      {/* Single state content area */}
      <div className="flex-1 flex flex-col">
        {renderState({
          error,
          loading,
          results,
          hasSearched,
          searchQuery,
          onSelect,
          onRetry,
        })}
      </div>
    </div>
  );
}

function renderState({
  error,
  loading,
  results,
  hasSearched,
  searchQuery,
  onSelect,
  onRetry,
}: {
  error: string | null;
  loading: boolean;
  results: SearchResult[];
  hasSearched: boolean;
  searchQuery: string;
  onSelect: (r: SearchResult) => void;
  onRetry: () => void;
}) {
  // Priority 1: Error
  if (error) {
    return (
      <div
        className="flex-1 flex flex-col items-center justify-center text-center py-8"
        role="alert"
      >
        <div
          className="w-14 h-14 rounded-full flex items-center justify-center mb-4"
          style={{ background: "var(--danger-bg)" }}
        >
          <FiAlertCircle size={28} style={{ color: "var(--danger-text)" }} />
        </div>
        <h3
          className="text-lg font-semibold mb-2"
          style={{ color: "var(--danger-text)" }}
        >
          Không thể kết nối server
        </h3>
        <p
          className="text-sm mb-6 max-w-md"
          style={{ color: "var(--color-secondary)" }}
        >
          {error}. Vui lòng kiểm tra backend hoặc thử lại.
        </p>
        {searchQuery && (
          <button
            onClick={onRetry}
            className="flex items-center gap-2 px-5 py-2.5 text-sm font-semibold
                       transition-all duration-200 cursor-pointer
                       focus-visible:ring-2 focus-visible:outline-none
                       hover:opacity-85 active:scale-95"
            style={{
              background: "var(--danger-bg)",
              border: "1px solid var(--danger-border)",
              borderRadius: "var(--rounded-md)",
              color: "var(--danger-text)",
            }}
          >
            <FiRefreshCw size={16} />
            Thử lại
          </button>
        )}
      </div>
    );
  }

  // Priority 2: Loading
  if (loading) {
    return (
      <div className="flex-1">
        <div
          className="grid gap-4"
          style={{
            gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))",
          }}
        >
          {Array.from({ length: 12 }).map((_, index) => (
            <div
              key={`skeleton-${index}`}
              className="relative overflow-hidden animate-pulse-shimmer"
              style={{
                borderRadius: "var(--rounded-lg)",
                background: "var(--color-neutral)",
                border: "1px solid var(--border-subtle)",
                height: "160px",
              }}
            >
              <div
                className="absolute top-2 left-2 h-5 w-8 animate-pulse"
                style={{
                  background: "var(--surface-elevated)",
                  borderRadius: "var(--rounded-sm)",
                }}
              />
              <div
                className="absolute top-2 right-2 h-5 w-12 animate-pulse"
                style={{
                  background: "var(--surface-elevated)",
                  borderRadius: "var(--rounded-sm)",
                }}
              />
              <div className="absolute bottom-2 left-2 right-2 space-y-1.5">
                <div
                  className="h-3.5 w-3/4 animate-pulse"
                  style={{
                    background: "var(--surface-elevated)",
                    borderRadius: "var(--rounded-sm)",
                  }}
                />
                <div
                  className="h-3 w-1/2 animate-pulse"
                  style={{
                    background: "var(--surface-elevated)",
                    borderRadius: "var(--rounded-sm)",
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Priority 3: Success with results
  if (results.length > 0) {
    return <ResultGrid results={results} onSelect={onSelect} />;
  }

  // Priority 4: Empty / Idle
  if (hasSearched) {
    // Searched but no results
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-center py-8">
        <div
          className="w-14 h-14 rounded-full flex items-center justify-center mb-4"
          style={{ background: "rgba(139, 122, 165, 0.1)" }}
        >
          <FiSearch size={28} style={{ color: "var(--color-secondary)" }} />
        </div>
        <h3
          className="text-lg font-semibold"
          style={{ color: "var(--color-primary)" }}
        >
          Không tìm thấy kết quả
        </h3>
        <p
          className="text-sm mt-2 max-w-md"
          style={{ color: "var(--color-secondary)" }}
        >
          Hãy thử thay đổi từ khóa hoặc sử dụng từ khóa chung hơn.
        </p>
      </div>
    );
  }

  // Idle state — never searched
  return (
    <div className="flex-1 flex flex-col items-center justify-center text-center py-8">
      <div
        className="w-14 h-14 rounded-full flex items-center justify-center mb-4"
        style={{
          background: "var(--color-neutral)",
          border: "1px solid var(--border-subtle)",
        }}
      >
        <FiSearch
          size={28}
          className="animate-pulse"
          style={{ color: "var(--color-tertiary)" }}
        />
      </div>
      <h3
        className="text-lg font-semibold"
        style={{ color: "var(--color-primary)" }}
      >
        Định vị khung hình thông minh
      </h3>
      <p
        className="text-sm mt-2 max-w-md"
        style={{ color: "var(--color-secondary)" }}
      >
        Nhập từ khóa truy vấn vào thanh tìm kiếm để hệ thống V-MARS tự động định
        vị các khung hình từ cơ sở dữ liệu video.
      </p>
      <div className="mt-6 flex flex-wrap gap-2 justify-center items-center">
        <span className="text-xs" style={{ color: "var(--text-muted)" }}>
          Mẫu từ khóa:
        </span>
        {["UBND", "xe máy", "áo trắng", "cổng trường"].map((suggestion) => (
          <kbd
            key={suggestion}
            className="px-2 py-1 text-xs font-label"
            style={{
              background: "var(--color-neutral)",
              border: "1px solid var(--border-subtle)",
              borderRadius: "var(--rounded-sm)",
              color: "var(--color-secondary)",
            }}
          >
            {suggestion}
          </kbd>
        ))}
      </div>
    </div>
  );
}

/* TopNav removed — search moved into header (contract G2) */

/* ─────────────────────────────────────────────
   App — Root layout
   ───────────────────────────────────────────── */

export default function App() {
  const {
    results,
    loading,
    queryTime,
    total,
    error,
    warnings,
    hasSearched,
    search,
  } = useSearch();
  const [selected, setSelected] = useState<SearchResult | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchFilters, setSearchFilters] = useState<SearchFilters>({
    use_ocr: false,
    scope_id: "all",
    video_ids: [],
  });
  const [appliedFilters, setAppliedFilters] = useState<SearchFilters>({
    use_ocr: false,
    scope_id: "all",
    video_ids: [],
  });

  const handleSearch = useCallback(
    (query: string) => {
      const trimmed = query.trim();
      if (!trimmed) return;
      setSearchQuery(trimmed);
      setSelected(null); // Reset detail/modal cũ khi có search mới
      setAppliedFilters(searchFilters); // snapshot
      search(trimmed, searchFilters);
    },
    [search, searchFilters],
  );

  // Auto re-search khi filter thay đổi
  const handleFilterChange = useCallback(
    (newFilters: SearchFilters) => {
      setSearchFilters(newFilters);
      if (searchQuery.trim()) {
        setSelected(null); // Reset detail/modal cũ khi auto re-search
        setAppliedFilters(newFilters);
        search(searchQuery.trim(), newFilters);
      }
    },
    [search, searchQuery],
  );

  const handleQuerySelect = useCallback(
    (queryText: string) => {
      const trimmed = queryText.trim();
      if (!trimmed) return;
      setSearchQuery(trimmed);
      setSelected(null); // Reset detail/modal cũ
      setAppliedFilters(searchFilters); // snapshot using current draft filters
      search(trimmed, searchFilters);
    },
    [search, searchFilters],
  );

  const handleRetry = useCallback(() => {
    if (searchQuery.trim()) {
      setAppliedFilters(searchFilters);
      search(searchQuery.trim(), searchFilters);
    }
  }, [search, searchQuery, searchFilters]);

  return (
    <div
      className="min-h-screen flex flex-col text-left"
      style={{
        background: "var(--color-neutral)",
        color: "var(--color-primary)",
      }}
    >
      {/* AppHeader — logo + search + filter 2 rows */}
      <header
        className="w-full text-left"
        style={{
          background: "var(--color-surface)",
          borderBottom: "1px solid var(--border-subtle)",
        }}
      >
        <div
          className="mx-auto flex flex-col justify-center w-full"
          style={{ maxWidth: "1280px", padding: "12px 32px 8px 32px" }}
        >
          {/* Row 1: Logo + SearchBox */}
          <div className="flex items-center gap-4 w-full">
            <div className="flex items-center shrink-0">
              <AppLogo variant="header" className="hidden sm:flex" />
              <AppLogo variant="mark" className="flex sm:hidden" />
            </div>

            <SearchBox
              value={searchQuery}
              onChange={setSearchQuery}
              onSearch={handleSearch}
              loading={loading}
            />
          </div>

          {/* Row 2: FilterPanel (outside of form) */}
          <div className="mt-2 w-full border-t border-dotted border-[var(--border-subtle)] pt-1">
            <FilterPanel
              filters={searchFilters}
              onChange={handleFilterChange}
            />
          </div>
        </div>
      </header>

      {/* Main content */}
      <main
        className="flex-1 w-full mx-auto flex flex-col text-left"
        style={{
          maxWidth: "1280px",
          padding: "32px",
        }}
      >
        {/* RetrievalWorkbench — Workbench đảo từ 7fr-3fr sang QueryBatch-trái, ResultGrid-phải */}
        <div
          className="flex-1"
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(240px, 3fr) minmax(0, 7fr)",
            gap: "32px",
            alignItems: "stretch",
            minHeight: "60vh",
          }}
          id="retrieval-workbench"
        >
          {/* Cột 1: QueryBatchPanel (left on desktop, bottom on mobile) */}
          <div id="query-batch-column" className="flex flex-col text-left">
            <h2
              className="text-xs font-bold uppercase font-label mb-3 px-1 lg:hidden"
              style={{ color: "var(--text-muted)" }}
            >
              Danh sách truy vấn (Query Batch)
            </h2>
            <QueryBatchPanel onSelectQuery={handleQuerySelect} />
          </div>

          {/* Cột 2: MainStatePanel (right on desktop, top on mobile) */}
          <div id="result-panel-column">
            <MainStatePanel
              error={error}
              loading={loading}
              results={results}
              hasSearched={hasSearched}
              queryTime={queryTime}
              total={total}
              searchQuery={searchQuery}
              warnings={warnings}
              appliedFilters={appliedFilters}
              onSelect={setSelected}
              onRetry={handleRetry}
            />
          </div>
        </div>
      </main>

      {/* Frame Preview Modal */}
      {selected && (
        <FramePreview
          initialResult={selected}
          onClose={() => setSelected(null)}
        />
      )}

      {/* Responsive overrides */}
      <style>{`
        @media (max-width: 1023px) {
          #retrieval-workbench {
            grid-template-columns: 1fr !important;
            min-height: auto !important;
          }
          #query-batch-column {
            order: 2;
          }
          #result-panel-column {
            order: 1;
          }
          main {
            padding: 16px !important;
          }
        }
      `}</style>
    </div>
  );
}
