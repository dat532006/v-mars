import SearchBox from "./SearchBox";
import FilterPanel from "./FilterPanel";
import { AppLogo } from "./brand/AppLogo";
import type { SearchFilters } from "../types";

const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

interface AppHeaderProps {
  searchQuery: string;
  setSearchQuery: (query: string) => void;
  handleSearch: (query: string) => void;
  loading: boolean;
  searchFilters: SearchFilters;
  handleFilterChange: (filters: SearchFilters) => void;
}

export default function AppHeader({
  searchQuery,
  setSearchQuery,
  handleSearch,
  loading,
  searchFilters,
  handleFilterChange,
}: AppHeaderProps) {
  return (
    <header
      className="w-full text-left"
      style={{
        background: "var(--color-surface)",
        borderBottom: "1px solid var(--border-subtle)",
      }}
    >
      {USE_MOCK && (
        <div
          role="status"
          aria-live="polite"
          className="w-full text-center text-xs font-bold py-1 tracking-widest uppercase"
          style={{
            background: "#92400e",
            color: "#fef3c7",
            letterSpacing: "0.12em",
          }}
        >
          MOCK MODE — ket qua giao dien la du lieu gia, submit bi chan
        </div>
      )}
      <div
        className="mx-auto flex flex-col justify-center w-full"
        style={{ maxWidth: "1280px", padding: "12px 32px 8px 32px" }}
      >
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
        <div className="mt-2 w-full border-t border-dotted border-[var(--border-subtle)] pt-1">
          <FilterPanel filters={searchFilters} onChange={handleFilterChange} />
        </div>
      </div>
    </header>
  );
}
