import { useState, useCallback } from "react";
import FramePreview from "./components/FramePreview";
import QueryBatchPanel from "./components/QueryBatchPanel";
import SubmitPanel from "./components/SubmitPanel";
import useSearch from "./hooks/useSearch";
import useSearchSimilar from "./hooks/useSearchSimilar";
import useSubmit from "./hooks/useSubmit";
import useAppKeyboard from "./hooks/useAppKeyboard";
import type {
  QueryBatch,
  QueryItem,
  SearchResult,
  SearchFilters,
} from "./types";
import AppHeader from "./components/AppHeader";
import MainStatePanel from "./components/MainStatePanel";
import KeyboardHints from "./components/KeyboardHints";

export default function App() {
  const {
    results,
    loading,
    queryTime,
    total,
    error,
    warnings,
    modelsUsed,
    hasSearched,
    search,
  } = useSearch();
  const {
    similarResults,
    similarLoading,
    similarError,
    isSimilarMode,
    searchSimilar,
    clearSimilar,
  } = useSearchSimilar();
  const {
    submit,
    undoLast,
    history,
    submitting,
    submitError,
    notice,
    versions,
  } = useSubmit();

  const [selected, setSelected] = useState<SearchResult | null>(null);
  const [focusedIndex, setFocusedIndex] = useState(-1);
  const [currentQuery, setCurrentQuery] = useState<QueryItem | null>(null);
  const [currentBatch, setCurrentBatch] = useState<QueryBatch | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchFilters, setSearchFilters] = useState<SearchFilters>({
    // W5 §3.1 Option A: default openclip-only cho tới khi gate RT-P1-1 đạt; user bật kênh thủ công qua FilterPanel.
    use_ocr: false,
    use_asr: false,
    use_objects: false,
    scope_id: "all",
    video_ids: [],
  });
  const [appliedFilters, setAppliedFilters] =
    useState<SearchFilters>(searchFilters);

  const displayResults = isSimilarMode ? similarResults : results;
  const displayLoading = isSimilarMode ? similarLoading : loading;
  const displayError = isSimilarMode ? similarError : error;
  const displayTotal = isSimilarMode ? similarResults.length : total;
  const displayQueryTime = isSimilarMode ? 0 : queryTime;

  const handleSearch = useCallback(
    (query: string) => {
      const trimmed = query.trim();
      if (!trimmed) return;
      setSearchQuery(trimmed);
      setSelected(null);
      setFocusedIndex(-1);
      clearSimilar();
      setAppliedFilters(searchFilters);
      search(trimmed, searchFilters);
    },
    [clearSimilar, search, searchFilters],
  );

  const handleFilterChange = useCallback(
    (newFilters: SearchFilters) => {
      setSearchFilters(newFilters);
      if (searchQuery.trim()) {
        setSelected(null);
        setFocusedIndex(-1);
        clearSimilar();
        setAppliedFilters(newFilters);
        search(searchQuery.trim(), newFilters);
      }
    },
    [clearSimilar, search, searchQuery],
  );

  const handleQuerySelect = useCallback(
    (queryText: string, queryId?: string, scopeId?: string) => {
      const trimmed = queryText.trim();
      if (!trimmed) return;
      const nextFilters = {
        ...searchFilters,
        scope_id: scopeId ?? searchFilters.scope_id,
      };
      setSearchQuery(trimmed);
      setSearchFilters(nextFilters);
      setSelected(null);
      setFocusedIndex(-1);
      clearSimilar();
      setAppliedFilters(nextFilters);
      search(trimmed, nextFilters);
      if (queryId) {
        setCurrentQuery((current) =>
          current?.query_id === queryId
            ? current
            : {
                query_id: queryId,
                query_text: trimmed,
                query_type: "kis",
                status: "searching",
                scope_id: scopeId,
              },
        );
      }
    },
    [clearSimilar, search, searchFilters],
  );

  const handleRetry = useCallback(() => {
    if (searchQuery.trim()) {
      setAppliedFilters(searchFilters);
      clearSimilar();
      search(searchQuery.trim(), searchFilters);
    }
  }, [clearSimilar, search, searchQuery, searchFilters]);

  const handleSelectResult = useCallback(
    (result: SearchResult) => {
      setSelected(result);
      const index = displayResults.findIndex(
        (item) => item.frame_id === result.frame_id,
      );
      if (index >= 0) setFocusedIndex(index);
    },
    [displayResults],
  );

  const handleSearchSimilar = useCallback(
    (result?: SearchResult) => {
      const target =
        result ?? displayResults[focusedIndex] ?? selected ?? displayResults[0];
      if (!target) return;
      setFocusedIndex(-1);
      searchSimilar(target.frame_id);
    },
    [displayResults, focusedIndex, searchSimilar, selected],
  );

  const handleQueryContextChange = useCallback(
    (query: QueryItem | null, batch: QueryBatch | null) => {
      setCurrentQuery(query);
      setCurrentBatch(batch);
    },
    [],
  );

  const handleClosePreview = useCallback(() => {
    setSelected(null);
  }, []);

  const handlePreviewFrameChange = useCallback((frame: SearchResult) => {
    setSelected((current) => {
      if (
        current?.frame_id === frame.frame_id &&
        current.video_id === frame.video_id &&
        current.timestamp === frame.timestamp
      ) {
        return current;
      }
      return frame;
    });
  }, []);

  useAppKeyboard({
    searchQuery,
    selected,
    currentQuery,
    currentBatch,
    searchFilters,
    submit,
    displayResults,
    focusedIndex,
    setFocusedIndex,
    setSelected,
    handleSearchSimilar,
    undoLast,
  });

  return (
    <div
      className="min-h-screen flex flex-col text-left"
      style={{
        background: "var(--color-neutral)",
        color: "var(--color-primary)",
      }}
    >
      <AppHeader
        searchQuery={searchQuery}
        setSearchQuery={setSearchQuery}
        handleSearch={handleSearch}
        loading={loading}
        searchFilters={searchFilters}
        handleFilterChange={handleFilterChange}
      />
      <main
        className="flex-1 w-full mx-auto flex flex-col text-left"
        style={{ maxWidth: "1280px", padding: "32px" }}
      >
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
          <div id="query-batch-column" className="flex flex-col text-left">
            <h2
              className="text-xs font-bold uppercase font-label mb-3 px-1 lg:hidden"
              style={{ color: "var(--text-muted)" }}
            >
              Danh sách truy vấn (Query Batch)
            </h2>
            <QueryBatchPanel
              onSelectQuery={handleQuerySelect}
              selectedFrame={selected}
              currentQueryId={currentQuery?.query_id}
              onQueryContextChange={handleQueryContextChange}
              configVersion={versions.config_version}
              indexVersion={versions.index_version}
            />
          </div>
          <div id="result-panel-column">
            <MainStatePanel
              error={displayError}
              loading={displayLoading}
              results={displayResults}
              hasSearched={hasSearched || isSimilarMode}
              queryTime={displayQueryTime}
              total={displayTotal}
              searchQuery={searchQuery}
              warnings={warnings}
              modelsUsed={modelsUsed}
              appliedFilters={appliedFilters}
              onSelect={handleSelectResult}
              onSearchSimilar={handleSearchSimilar}
              onRetry={handleRetry}
              onBackFromSimilar={clearSimilar}
              isSimilarMode={isSimilarMode}
              focusedIndex={focusedIndex}
            />
            <KeyboardHints />
          </div>
        </div>
      </main>
      {selected && (
        <FramePreview
          initialResult={selected}
          onClose={handleClosePreview}
          onCurrentFrameChange={handlePreviewFrameChange}
        >
          <SubmitPanel
            selectedFrame={selected}
            currentQuery={currentQuery}
            batchId={currentBatch?.batch_id ?? null}
            currentScope={searchFilters.scope_id ?? "all"}
            queryText={searchQuery}
            submitting={submitting}
            submitError={submitError}
            notice={notice}
            history={history}
            onSubmit={submit}
            onUndo={undoLast}
          />
        </FramePreview>
      )}
      <style>{`
        @media (max-width: 1023px) {
          #retrieval-workbench { grid-template-columns: 1fr !important; min-height: auto !important; }
          #query-batch-column { order: 2; }
          #result-panel-column { order: 1; }
          main { padding: 16px !important; }
        }
      `}</style>
    </div>
  );
}
