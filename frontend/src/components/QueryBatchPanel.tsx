import { FiList } from "react-icons/fi";

interface QueryItem {
  query_id: string;
  query_text: string;
  query_type: "kis" | "qa" | "temporal" | "unknown";
  status: "todo" | "searching" | "selected" | "exported";
}

interface QueryBatchPanelProps {
  onSelectQuery: (queryText: string) => void;
}

const MOCK_QUERIES: QueryItem[] = [
  {
    query_id: "q001",
    query_text: "người đi xe máy trên cầu",
    query_type: "kis",
    status: "todo",
  },
  {
    query_id: "q002",
    query_text: "biển hiệu có chữ UBND",
    query_type: "kis",
    status: "todo",
  },
  {
    query_id: "q003",
    query_text: "ba người mặc áo trắng",
    query_type: "kis",
    status: "todo",
  },
  {
    query_id: "q004",
    query_text: "xe ô tô đỗ trước cổng trường",
    query_type: "kis",
    status: "todo",
  },
  {
    query_id: "q005",
    query_text: "người nói về giáo dục",
    query_type: "qa",
    status: "todo",
  },
];

/** Chip colors: Glassline-compliant neutral tones */
const TYPE_CHIP_STYLES: Record<string, React.CSSProperties> = {
  kis: {
    background: "#F1F3F5",
    color: "#4A5568",
    border: "1px solid #E2E8F0",
  },
  qa: {
    background: "#EBF5FF",
    color: "#2C5EF5",
    border: "1px solid #BFD4FE",
  },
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
  exported: {
    background: "#F1F3F5",
    color: "#4A5568",
    border: "1px solid #E2E8F0",
  },
};

export default function QueryBatchPanel({
  onSelectQuery,
}: QueryBatchPanelProps) {
  return (
    <div
      className="p-5"
      style={{
        background: "var(--color-surface)",
        borderRadius: "var(--rounded-lg)",
        border: "1px solid var(--border-subtle)",
      }}
    >
      <div
        className="flex items-center justify-between mb-4 pb-3"
        style={{ borderBottom: "1px solid var(--border-subtle)" }}
      >
        <h3
          className="text-xs font-bold uppercase tracking-wider flex items-center gap-2"
          style={{ color: "var(--color-primary)", letterSpacing: "0.06em" }}
        >
          <FiList size={14} style={{ color: "var(--color-secondary)" }} />
          Danh sách Truy vấn
        </h3>
        <span
          className="text-[10px] px-2 py-0.5 font-label"
          style={{
            background: "var(--color-neutral)",
            borderRadius: "var(--rounded-sm)",
            border: "1px solid var(--border-subtle)",
            color: "var(--color-secondary)",
          }}
        >
          Scope:{" "}
          <span style={{ color: "var(--color-tertiary)", fontWeight: 600 }}>
            all
          </span>
        </span>
      </div>

      <div className="space-y-2">
        {MOCK_QUERIES.map((q) => (
          <button
            key={q.query_id}
            onClick={() => onSelectQuery(q.query_text)}
            className="w-full text-left px-3 py-3 text-sm transition-all duration-200
                       flex items-center gap-2 group cursor-pointer
                       focus-visible:ring-2 focus-visible:outline-none"
            style={{
              background: "var(--color-neutral)",
              borderRadius: "var(--rounded-md)",
              border: "1px solid var(--border-subtle)",
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.borderColor =
                "var(--color-tertiary)";
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.borderColor =
                "var(--border-subtle)";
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

      <p
        className="text-[10px] mt-4 text-center leading-relaxed font-label"
        style={{ color: "var(--text-muted)" }}
      >
        Click một dòng để nhập tự động và thực hiện truy xuất
      </p>
    </div>
  );
}
