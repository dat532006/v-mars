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

  const toggleAsr = () => {
    onChange({
      ...filters,
      use_asr: !filters.use_asr,
    });
  };

  const toggleObjects = () => {
    onChange({
      ...filters,
      use_objects: !filters.use_objects,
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
          aria-pressed={filters.use_asr}
          onClick={toggleAsr}
          className="px-3 py-1 text-xs font-semibold font-label cursor-pointer transition-all duration-200 border focus-visible:ring-2 focus-visible:outline-none"
          style={{
            borderRadius: "var(--rounded-sm)",
            borderColor: filters.use_asr
              ? "var(--color-tertiary)"
              : "var(--border-subtle)",
            background: filters.use_asr
              ? "var(--color-tertiary)"
              : "transparent",
            color: filters.use_asr
              ? "var(--color-on-primary)"
              : "var(--color-secondary)",
          }}
        >
          ASR: {filters.use_asr ? "BẬT" : "TẮT"}
        </button>

        <button
          type="button"
          aria-pressed={filters.use_objects}
          onClick={toggleObjects}
          className="px-3 py-1 text-xs font-semibold font-label cursor-pointer transition-all duration-200 border focus-visible:ring-2 focus-visible:outline-none"
          style={{
            borderRadius: "var(--rounded-sm)",
            borderColor: filters.use_objects
              ? "var(--color-tertiary)"
              : "var(--border-subtle)",
            background: filters.use_objects
              ? "var(--color-tertiary)"
              : "transparent",
            color: filters.use_objects
              ? "var(--color-on-primary)"
              : "var(--color-secondary)",
          }}
        >
          Object: {filters.use_objects ? "BẬT" : "TẮT"}
        </button>
      </div>
    </div>
  );
}
