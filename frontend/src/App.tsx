import { useState, useCallback } from 'react';
import { FiSearch, FiAlertCircle, FiRefreshCw } from 'react-icons/fi';
import SearchBox from './components/SearchBox';
import ResultGrid from './components/ResultGrid';
import FramePreview from './components/FramePreview';
import QueryBatchPanel from './components/QueryBatchPanel';
import useSearch from './hooks/useSearch';
import type { SearchResult } from './types';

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
  onSelect: (r: SearchResult) => void;
  onRetry: () => void;
}) {
  // Determine which panel header label to show
  let panelTitle = 'RESULTS';
  if (error) panelTitle = 'ERROR';
  else if (loading) panelTitle = 'SEARCHING';

  return (
    <div
      className="flex flex-col"
      style={{
        background: 'var(--color-surface)',
        border: '1px solid var(--border-subtle)',
        borderRadius: 'var(--rounded-lg)',
        minHeight: '380px',
        padding: '28px',
      }}
    >
      {/* Panel header */}
      <div
        className="flex items-center justify-between mb-5 pb-3"
        style={{ borderBottom: '1px solid var(--border-subtle)' }}
      >
        <h2
          className="text-xs font-bold uppercase font-label"
          style={{ color: 'var(--color-primary)', letterSpacing: '0.06em' }}
        >
          {panelTitle}
        </h2>

        {/* Stats bar — only when successful */}
        {hasSearched && !loading && !error && results.length > 0 && (
          <div
            className="flex items-center gap-3 text-[10px] font-label"
            style={{ color: 'var(--color-secondary)' }}
          >
            <span className="flex items-center gap-1.5">
              <span
                className="w-1.5 h-1.5 rounded-full"
                style={{ background: '#4ade80' }}
              ></span>
              <span style={{ fontWeight: 600, color: '#4ade80' }}>OK</span>
            </span>
            <span style={{ color: 'var(--text-muted)' }}>|</span>
            <span>
              Tìm thấy: <span style={{ color: 'var(--color-primary)', fontWeight: 600 }}>{total}</span>
            </span>
            <span style={{ color: 'var(--text-muted)' }}>|</span>
            <span>
              <span style={{ color: 'var(--color-tertiary)', fontWeight: 600 }}>{queryTime}ms</span>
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
              color: '#fbbf24',
              background: 'rgba(180, 130, 0, 0.1)',
              border: '1px solid rgba(180, 130, 0, 0.2)',
              borderRadius: 'var(--rounded-md)',
            }}
          >
            Hệ thống phản hồi: {warnings.join('; ')}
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
      <div className="flex-1 flex flex-col items-center justify-center text-center py-8" role="alert">
        <div
          className="w-14 h-14 rounded-full flex items-center justify-center mb-4"
          style={{ background: 'var(--danger-bg)' }}
        >
          <FiAlertCircle size={28} style={{ color: 'var(--danger-text)' }} />
        </div>
        <h3 className="text-lg font-semibold mb-2" style={{ color: 'var(--danger-text)' }}>
          Không thể kết nối server
        </h3>
        <p className="text-sm mb-6 max-w-md" style={{ color: 'var(--color-secondary)' }}>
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
              background: 'var(--danger-bg)',
              border: '1px solid var(--danger-border)',
              borderRadius: 'var(--rounded-md)',
              color: 'var(--danger-text)',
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
          style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))' }}
        >
          {Array.from({ length: 12 }).map((_, index) => (
            <div
              key={`skeleton-${index}`}
              className="relative overflow-hidden animate-pulse-shimmer"
              style={{
                borderRadius: 'var(--rounded-lg)',
                background: 'var(--color-neutral)',
                border: '1px solid var(--border-subtle)',
                height: '160px',
              }}
            >
              <div
                className="absolute top-2 left-2 h-5 w-8 animate-pulse"
                style={{ background: 'var(--surface-elevated)', borderRadius: 'var(--rounded-sm)' }}
              />
              <div
                className="absolute top-2 right-2 h-5 w-12 animate-pulse"
                style={{ background: 'var(--surface-elevated)', borderRadius: 'var(--rounded-sm)' }}
              />
              <div className="absolute bottom-2 left-2 right-2 space-y-1.5">
                <div
                  className="h-3.5 w-3/4 animate-pulse"
                  style={{ background: 'var(--surface-elevated)', borderRadius: 'var(--rounded-sm)' }}
                />
                <div
                  className="h-3 w-1/2 animate-pulse"
                  style={{ background: 'var(--surface-elevated)', borderRadius: 'var(--rounded-sm)' }}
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
          style={{ background: 'rgba(139, 122, 165, 0.1)' }}
        >
          <FiSearch size={28} style={{ color: 'var(--color-secondary)' }} />
        </div>
        <h3 className="text-lg font-semibold" style={{ color: 'var(--color-primary)' }}>
          Không tìm thấy kết quả
        </h3>
        <p className="text-sm mt-2 max-w-md" style={{ color: 'var(--color-secondary)' }}>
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
        style={{ background: 'rgba(255, 61, 202, 0.08)' }}
      >
        <FiSearch size={28} className="animate-pulse" style={{ color: 'var(--color-tertiary)' }} />
      </div>
      <h3 className="text-lg font-semibold" style={{ color: 'var(--color-primary)' }}>
        Định vị khung hình thông minh
      </h3>
      <p className="text-sm mt-2 max-w-md" style={{ color: 'var(--color-secondary)' }}>
        Nhập từ khóa truy vấn vào thanh tìm kiếm để hệ thống V-MARS tự động định vị các khung hình từ cơ sở dữ liệu video.
      </p>
      <div className="mt-6 flex flex-wrap gap-2 justify-center items-center">
        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>Mẫu từ khóa:</span>
        {['UBND', 'xe máy', 'áo trắng', 'cổng trường'].map((suggestion) => (
          <kbd
            key={suggestion}
            className="px-2 py-1 text-xs font-label"
            style={{
              background: 'var(--color-neutral)',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--rounded-sm)',
              color: 'var(--color-secondary)',
            }}
          >
            {suggestion}
          </kbd>
        ))}
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────────
   TopNav — minimal navigation bar
   ───────────────────────────────────────────── */

function TopNav() {
  return (
    <nav
      className="flex items-center justify-between px-6 sm:px-10"
      style={{
        height: '64px',
        background: 'var(--color-neutral)',
        borderBottom: '1px solid var(--border-subtle)',
      }}
    >
      <div className="flex items-center gap-3">
        <span
          className="w-6 h-6 flex items-center justify-center"
          style={{
            background: 'var(--color-tertiary)',
            borderRadius: 'var(--rounded-sm)',
          }}
        >
          <span className="text-[10px] font-bold" style={{ color: 'var(--color-on-primary)' }}>■</span>
        </span>
        <span className="text-sm font-semibold" style={{ color: 'var(--color-primary)' }}>
          V-MARS
        </span>
        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>/</span>
        <span className="text-xs font-label" style={{ color: 'var(--color-secondary)' }}>
          UI
        </span>
      </div>
      <div className="flex items-center gap-6">
        {['Search', 'Dataset', 'Docs'].map((item) => (
          <span
            key={item}
            className="text-xs font-label cursor-pointer transition-colors duration-200"
            style={{ color: 'var(--color-secondary)', letterSpacing: '0.06em' }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.color = 'var(--color-primary)';
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.color = 'var(--color-secondary)';
            }}
          >
            {item}
          </span>
        ))}
      </div>
    </nav>
  );
}

/* ─────────────────────────────────────────────
   App — Root layout
   ───────────────────────────────────────────── */

export default function App() {
  const { results, loading, queryTime, total, error, warnings, hasSearched, search } =
    useSearch();
  const [selected, setSelected] = useState<SearchResult | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  const handleSearch = useCallback(
    (query: string) => {
      const trimmed = query.trim();
      if (!trimmed) return;
      setSearchQuery(trimmed);
      search(trimmed);
    },
    [search]
  );

  const handleQuerySelect = useCallback(
    (queryText: string) => {
      const trimmed = queryText.trim();
      if (!trimmed) return;
      setSearchQuery(trimmed);
      search(trimmed);
    },
    [search]
  );

  const handleRetry = useCallback(() => {
    if (searchQuery.trim()) {
      search(searchQuery.trim());
    }
  }, [search, searchQuery]);

  return (
    <div
      className="min-h-screen flex flex-col"
      style={{
        background: 'var(--color-neutral)',
        color: 'var(--color-primary)',
      }}
    >
      {/* TopNav */}
      <TopNav />

      {/* Main content */}
      <main
        className="flex-1 w-full mx-auto pb-16 flex flex-col"
        style={{
          maxWidth: '1240px',
          paddingLeft: '48px',
          paddingRight: '48px',
        }}
      >
        {/* SearchCommandBar */}
        <section className="w-full">
          <SearchBox
            value={searchQuery}
            onChange={setSearchQuery}
            onSearch={handleSearch}
            loading={loading}
          />
        </section>

        {/* RetrievalWorkbench — 2-col grid on desktop */}
        <div
          className="flex-1 mt-8"
          style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(0, 1fr) 340px',
            gap: '32px',
          }}
          id="retrieval-workbench"
        >
          {/* MainStatePanel */}
          <MainStatePanel
            error={error}
            loading={loading}
            results={results}
            hasSearched={hasSearched}
            queryTime={queryTime}
            total={total}
            searchQuery={searchQuery}
            warnings={warnings}
            onSelect={setSelected}
            onRetry={handleRetry}
          />

          {/* QueryPanel */}
          <div>
            <QueryBatchPanel onSelectQuery={handleQuerySelect} />
          </div>
        </div>
      </main>

      {/* Frame Preview Modal */}
      {selected && (
        <FramePreview result={selected} onClose={() => setSelected(null)} />
      )}

      {/* Responsive overrides */}
      <style>{`
        @media (max-width: 768px) {
          #retrieval-workbench {
            grid-template-columns: 1fr !important;
          }
          main {
            padding-left: 16px !important;
            padding-right: 16px !important;
          }
        }
      `}</style>
    </div>
  );
}
