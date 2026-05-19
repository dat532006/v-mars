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

const STATUS_COLORS: Record<string, string> = {
  todo: 'text-slate-500',
  searching: 'text-yellow-400',
  selected: 'text-green-400',
  exported: 'text-blue-400',
};

const TYPE_BADGES: Record<string, string> = {
  kis: 'bg-purple-500/20 text-purple-300',
  qa: 'bg-emerald-500/20 text-emerald-300',
  temporal: 'bg-amber-500/20 text-amber-300',
  unknown: 'bg-slate-500/20 text-slate-300',
};

export default function QueryBatchPanel({ onSelectQuery }: QueryBatchPanelProps) {
  return (
    <div className="bg-slate-900/80 rounded-xl p-4 border border-slate-700/50">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-slate-300">
          📋 Query Batch (Mock)
        </h3>
        <span className="text-xs text-slate-500">
          Scope: <span className="text-slate-400">all</span>
        </span>
      </div>

      <div className="space-y-1.5">
        {MOCK_QUERIES.map((q) => (
          <button
            key={q.query_id}
            onClick={() => onSelectQuery(q.query_text)}
            className="w-full text-left px-3 py-2.5 rounded-lg bg-slate-800/50
                       hover:bg-slate-700/70 text-sm transition-colors
                       flex items-center gap-3 group"
          >
            <span className="text-slate-500 font-mono text-xs shrink-0">
              {q.query_id}
            </span>
            <span className={`text-xs px-1.5 py-0.5 rounded ${TYPE_BADGES[q.query_type]} shrink-0`}>
              {q.query_type}
            </span>
            <span className="text-slate-300 truncate flex-1 group-hover:text-white transition-colors">
              {q.query_text}
            </span>
            <span className={`text-xs shrink-0 ${STATUS_COLORS[q.status]}`}>
              {q.status}
            </span>
          </button>
        ))}
      </div>

      <p className="text-xs text-slate-600 mt-3 text-center">
        Click query để đưa vào ô tìm kiếm
      </p>
    </div>
  );
}
