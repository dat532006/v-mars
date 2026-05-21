import { useState, useCallback } from 'react';
import SearchBox from './components/SearchBox';
import ResultGrid from './components/ResultGrid';
import FramePreview from './components/FramePreview';
import QueryBatchPanel from './components/QueryBatchPanel';
import useSearch from './hooks/useSearch';
import type { SearchResult } from './types';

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

  return (
    <div className="min-h-screen bg-slate-950 text-white">
      {/* Header */}
      <header className="py-8 text-center">
        <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
          🔍 V-MARS Search
        </h1>
        <p className="text-slate-500 text-sm mt-2">
          Vietnamese Multimedia AI Retrieval System
        </p>
      </header>

      {/* Main content */}
      <main className="px-4 max-w-7xl mx-auto pb-12">
        {/* Search Box — controlled by App state */}
        <SearchBox
          value={searchQuery}
          onChange={setSearchQuery}
          onSearch={handleSearch}
          loading={loading}
        />

        {/* Stats bar */}
        {hasSearched && !loading && !error && (
          <p className="text-sm text-slate-400 mt-3 text-center">
            Tìm thấy <span className="text-white font-medium">{total}</span> kết quả
            trong <span className="text-blue-400 font-medium">{queryTime}ms</span>
            {searchQuery && (
              <span className="text-slate-500">
                {' '}— "{searchQuery}"
              </span>
            )}
          </p>
        )}

        {/* Warnings */}
        {warnings.length > 0 && (
          <p className="text-xs text-yellow-400/80 mt-1 text-center">
            ⚠️ {warnings.join('; ')}
          </p>
        )}

        {/* Error */}
        {error && (
          <div className="mt-4 mx-auto max-w-xl text-center">
            <p className="text-sm text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-4 py-3">
              ❌ {error}
            </p>
          </div>
        )}

        {/* Content layout: Grid + QueryBatch sidebar */}
        <div className="mt-6 flex gap-6">
          {/* Result Grid */}
          <div className="flex-1 min-w-0">
            <ResultGrid
              results={results}
              onSelect={setSelected}
              hasSearched={hasSearched}
            />
          </div>

          {/* Query Batch Panel (sidebar) */}
          <div className="w-72 shrink-0 hidden lg:block">
            <QueryBatchPanel onSelectQuery={handleQuerySelect} />
          </div>
        </div>
      </main>

      {/* Frame Preview Modal */}
      {selected && (
        <FramePreview result={selected} onClose={() => setSelected(null)} />
      )}
    </div>
  );
}
