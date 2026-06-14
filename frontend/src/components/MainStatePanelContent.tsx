import { FiSearch, FiAlertCircle, FiRefreshCw } from "react-icons/fi";
import ResultGrid from "./ResultGrid";
import type { SearchResult } from "../types";

interface MainStatePanelContentProps {
  error: string | null;
  loading: boolean;
  results: SearchResult[];
  hasSearched: boolean;
  searchQuery: string;
  onSelect: (r: SearchResult) => void;
  onSearchSimilar?: (r: SearchResult) => void;
  onRetry: () => void;
  focusedIndex?: number;
  isSimilarMode?: boolean;
}

export default function MainStatePanelContent({
  error,
  loading,
  results,
  hasSearched,
  searchQuery,
  onSelect,
  onSearchSimilar,
  onRetry,
  focusedIndex,
  isSimilarMode,
}: MainStatePanelContentProps) {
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
            className="flex items-center gap-2 px-5 py-2.5 text-sm font-semibold transition-all duration-200 cursor-pointer focus-visible:ring-2 focus-visible:outline-none hover:opacity-85 active:scale-95"
            style={{
              background: "var(--danger-bg)",
              border: "1px solid var(--danger-border)",
              borderRadius: "var(--rounded-md)",
              color: "var(--danger-text)",
            }}
          >
            <FiRefreshCw size={16} /> Thử lại
          </button>
        )}
      </div>
    );
  }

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

  if (results.length > 0) {
    return (
      <ResultGrid
        results={results}
        onSelect={onSelect}
        onSearchSimilar={onSearchSimilar}
        focusedIndex={focusedIndex}
      />
    );
  }

  if (hasSearched) {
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
          {isSimilarMode
            ? "Không tìm thấy kết quả tương tự"
            : "Không tìm thấy kết quả"}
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
