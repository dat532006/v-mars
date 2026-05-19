import type { SearchResult } from '../types';
import FrameCard from './FrameCard';

interface ResultGridProps {
  results: SearchResult[];
  onSelect: (result: SearchResult) => void;
  hasSearched: boolean;
}

export default function ResultGrid({ results, onSelect, hasSearched }: ResultGridProps) {
  // Chưa search lần nào
  if (!hasSearched) {
    return (
      <div className="text-center py-20 text-slate-500">
        <p className="text-lg">🔍 Nhập query để bắt đầu tìm kiếm</p>
      </div>
    );
  }

  // Đã search nhưng không có kết quả
  if (results.length === 0) {
    return (
      <div className="text-center py-20 text-slate-500">
        <p className="text-lg">😕 Không tìm thấy kết quả</p>
        <p className="text-sm mt-2">Thử thay đổi từ khóa tìm kiếm</p>
      </div>
    );
  }

  return (
    <div
      className="grid gap-3"
      style={{
        gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))',
      }}
    >
      {results.map((result) => (
        <FrameCard key={result.frame_id} result={result} onClick={onSelect} />
      ))}
    </div>
  );
}
