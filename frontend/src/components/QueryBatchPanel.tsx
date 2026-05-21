import { FiList } from 'react-icons/fi';

interface QueryItem {
  query_id: string;
  query_text: string;
  query_type: 'kis' | 'qa' | 'temporal' | 'unknown';
  status: 'todo' | 'searching' | 'selected' | 'exported';
}

interface QueryBatchPanelProps {
  onSelectQuery: (queryText: string) => void;
}

const MOCK_QUERIES: QueryItem[] = [
  { query_id: 'q001', query_text: 'người đi xe máy trên cầu', query_type: 'kis', status: 'todo' },
  { query_id: 'q002', query_text: 'biển hiệu có chữ UBND', query_type: 'kis', status: 'todo' },
  { query_id: 'q003', query_text: 'ba người mặc áo trắng', query_type: 'kis', status: 'todo' },
  { query_id: 'q004', query_text: 'xe ô tô đỗ trước cổng trường', query_type: 'kis', status: 'todo' },
  { query_id: 'q005', query_text: 'người nói về giáo dục', query_type: 'qa', status: 'todo' },
];

/** Chip colors: secondary-tinted for both types (single-accent rule) */
const TYPE_CHIP_STYLES: Record<string, React.CSSProperties> = {
  kis: {
    background: 'rgba(139, 122, 165, 0.15)',
    color: 'var(--color-secondary)',
    border: '1px solid rgba(139, 122, 165, 0.25)',
  },
  qa: {
    background: 'rgba(246, 238, 255, 0.08)',
    color: 'var(--color-primary)',
    border: '1px solid rgba(246, 238, 255, 0.15)',
  },
  temporal: {
    background: 'rgba(139, 122, 165, 0.1)',
    color: 'var(--color-secondary)',
    border: '1px solid rgba(139, 122, 165, 0.2)',
  },
  unknown: {
    background: 'rgba(111, 95, 136, 0.1)',
    color: 'var(--text-muted)',
    border: '1px solid rgba(111, 95, 136, 0.2)',
  },
};

const STATUS_CHIP_STYLES: Record<string, React.CSSProperties> = {
  todo: {
    background: 'rgba(111, 95, 136, 0.1)',
    color: 'var(--text-muted)',
    border: '1px solid rgba(111, 95, 136, 0.2)',
  },
  searching: {
    background: 'rgba(255, 61, 202, 0.1)',
    color: 'var(--color-tertiary)',
    border: '1px solid rgba(255, 61, 202, 0.25)',
  },
  selected: {
    background: 'rgba(246, 238, 255, 0.08)',
    color: 'var(--color-primary)',
    border: '1px solid rgba(246, 238, 255, 0.15)',
  },
  exported: {
    background: 'rgba(139, 122, 165, 0.12)',
    color: 'var(--color-secondary)',
    border: '1px solid rgba(139, 122, 165, 0.2)',
  },
};

export default function QueryBatchPanel({ onSelectQuery }: QueryBatchPanelProps) {
  return (
    <div
      className="p-5"
      style={{
        background: 'var(--color-surface)',
        borderRadius: 'var(--rounded-lg)',
        border: '1px solid var(--border-subtle)',
      }}
    >
      <div
        className="flex items-center justify-between mb-4 pb-3"
        style={{ borderBottom: '1px solid var(--border-subtle)' }}
      >
        <h3
          className="text-xs font-bold uppercase tracking-wider flex items-center gap-2"
          style={{ color: 'var(--color-primary)', letterSpacing: '0.06em' }}
        >
          <FiList size={14} style={{ color: 'var(--color-secondary)' }} />
          Danh sách Truy vấn
        </h3>
        <span
          className="text-[10px] px-2 py-0.5 font-label"
          style={{
            background: 'var(--color-neutral)',
            borderRadius: 'var(--rounded-sm)',
            border: '1px solid var(--border-subtle)',
            color: 'var(--color-secondary)',
          }}
        >
          Scope: <span style={{ color: 'var(--color-tertiary)', fontWeight: 600 }}>all</span>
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
              background: 'var(--color-neutral)',
              borderRadius: 'var(--rounded-md)',
              border: '1px solid var(--border-subtle)',
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.borderColor = 'var(--color-tertiary)';
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.borderColor = 'var(--border-subtle)';
            }}
          >
            <span className="font-label text-[10px] shrink-0" style={{ color: 'var(--text-muted)' }}>
              {q.query_id}
            </span>
            <span
              className="text-[10px] uppercase font-label px-2 py-0.5 shrink-0"
              style={{
                borderRadius: 'var(--rounded-sm)',
                ...TYPE_CHIP_STYLES[q.query_type],
              }}
            >
              {q.query_type}
            </span>
            <span
              className="text-xs truncate flex-1 transition-colors"
              style={{ color: 'var(--color-secondary)' }}
            >
              {q.query_text}
            </span>
            <span
              className="text-[10px] px-2 py-0.5 shrink-0 font-label"
              style={{
                borderRadius: 'var(--rounded-sm)',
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
        style={{ color: 'var(--text-muted)' }}
      >
        Click một dòng để nhập tự động và thực hiện truy xuất
      </p>
    </div>
  );
}
