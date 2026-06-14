import type { QueryItem } from "../types";

interface QueryListProps {
  queries: QueryItem[];
  activeQueryId: string | null;
  handleSelect: (query: QueryItem) => void;
}

const TYPE_CHIP_STYLES: Record<string, React.CSSProperties> = {
  kis: { background: "#F1F3F5", color: "#4A5568", border: "1px solid #E2E8F0" },
  qa: { background: "#EBF5FF", color: "#2C5EF5", border: "1px solid #BFD4FE" },
  temporal: {
    background: "#F1F3F5",
    color: "#4A5568",
    border: "1px solid #E2E8F0",
  },
  unknown: {
    background: "#F1F3F5",
    color: "#718096",
    border: "1px solid #E2E8F0",
  },
};

const STATUS_CHIP_STYLES: Record<string, React.CSSProperties> = {
  todo: {
    background: "#F1F3F5",
    color: "#718096",
    border: "1px solid #E2E8F0",
  },
  searching: {
    background: "#EBF5FF",
    color: "#2C5EF5",
    border: "1px solid #BFD4FE",
  },
  selected: {
    background: "#F0FFF4",
    color: "#16A34A",
    border: "1px solid #BBF7D0",
  },
  validated: {
    background: "#F0FFF4",
    color: "#16A34A",
    border: "1px solid #BBF7D0",
  },
  exported: {
    background: "#F1F3F5",
    color: "#4A5568",
    border: "1px solid #E2E8F0",
  },
  submitted: {
    background: "#F1F3F5",
    color: "#4A5568",
    border: "1px solid #E2E8F0",
  },
};

export default function QueryList({
  queries,
  activeQueryId,
  handleSelect,
}: QueryListProps) {
  return (
    <div className="space-y-2">
      {queries.map((q) => (
        <button
          key={q.query_id}
          onClick={() => handleSelect(q)}
          className="w-full text-left px-3 py-3 text-sm transition-all duration-200 flex items-center gap-2 group cursor-pointer focus-visible:ring-2 focus-visible:outline-none"
          style={{
            background:
              q.query_id === activeQueryId ? "#F0FFF4" : "var(--color-neutral)",
            borderRadius: "var(--rounded-md)",
            border: "1px solid var(--border-subtle)",
          }}
        >
          <span
            className="font-label text-[10px] shrink-0"
            style={{ color: "var(--text-muted)" }}
          >
            {q.query_id}
          </span>
          <span
            className="text-[10px] uppercase font-label px-2 py-0.5 shrink-0"
            style={{
              borderRadius: "var(--rounded-sm)",
              ...TYPE_CHIP_STYLES[q.query_type],
            }}
          >
            {q.query_type}
          </span>
          <span
            className="text-xs truncate flex-1 transition-colors"
            style={{ color: "var(--color-secondary)" }}
          >
            {q.query_text}
          </span>
          <span
            className="text-[10px] px-2 py-0.5 shrink-0 font-label"
            style={{
              borderRadius: "var(--rounded-sm)",
              ...STATUS_CHIP_STYLES[q.status],
            }}
          >
            {q.status}
          </span>
        </button>
      ))}
    </div>
  );
}
