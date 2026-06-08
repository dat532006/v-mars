import type { SearchFilters } from "../types";

interface FilterPanelProps {
  filters: SearchFilters;
  onChange: (filters: SearchFilters) => void;
}

export default function FilterPanel({ filters, onChange }: FilterPanelProps) {
  const toggleOcr = () => {
    onChange({
      ...filters,
      use_ocr: !filters.use_ocr,
    });
  };

  return (
    <div
      className="flex items-center gap-3 py-1.5 overflow-x-auto scrollbar-none w-full"
      style={{
        height: "40px",
      }}
    >
      <div className="flex items-center gap-2 shrink-0">
        <span
          className="text-[10px] font-bold uppercase font-label tracking-wider"
          style={{ color: "var(--text-muted)" }}
        >
          Bộ lọc:
        </span>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        <button
          type="button"
          aria-pressed={filters.use_ocr}
          onClick={toggleOcr}
          className="px-3 py-1 text-xs font-semibold font-label cursor-pointer transition-all duration-200 border focus-visible:ring-2 focus-visible:outline-none"
          style={{
            borderRadius: "var(--rounded-sm)",
            borderColor: filters.use_ocr
              ? "var(--color-tertiary)"
              : "var(--border-subtle)",
            background: filters.use_ocr
              ? "var(--color-tertiary)"
              : "transparent",
            color: filters.use_ocr
              ? "var(--color-on-primary)"
              : "var(--color-secondary)",
          }}
        >
          OCR: {filters.use_ocr ? "BẬT" : "TẮT"}
        </button>

        <span
          className="text-xs font-label px-3 py-1 border shrink-0"
          style={{
            borderRadius: "var(--rounded-sm)",
            borderColor: "var(--border-subtle)",
            background: "var(--color-neutral)",
            color: "var(--text-muted)",
          }}
        >
          Phạm vi: {filters.scope_id ?? "all"}
        </span>

        <button
          type="button"
          disabled
          className="px-3 py-1 text-xs font-semibold font-label border opacity-50 cursor-not-allowed shrink-0"
          style={{
            borderRadius: "var(--rounded-sm)",
            borderColor: "var(--border-subtle)",
            background: "transparent",
            color: "var(--text-muted)",
          }}
        >
          ASR (W3)
        </button>

        <button
          type="button"
          disabled
          className="px-3 py-1 text-xs font-semibold font-label border opacity-50 cursor-not-allowed shrink-0"
          style={{
            borderRadius: "var(--rounded-sm)",
            borderColor: "var(--border-subtle)",
            background: "transparent",
            color: "var(--text-muted)",
          }}
        >
          Object (W3)
        </button>
      </div>
    </div>
  );
}
