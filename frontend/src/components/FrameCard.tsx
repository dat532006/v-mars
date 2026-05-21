import type { SearchResult } from '../types';
import { getImageUrl } from '../utils/api';
import ImageWithFallback from './ImageWithFallback';

interface FrameCardProps {
  result: SearchResult;
  onClick: (result: SearchResult) => void;
}

export default function FrameCard({ result, onClick }: FrameCardProps) {
  return (
    <div
      onClick={() => onClick(result)}
      className="relative group cursor-pointer rounded-lg overflow-hidden
                 border-2 border-transparent hover:border-blue-500
                 transition-all duration-200 hover:scale-105 bg-slate-800"
    >
      {/* Rank badge top-left */}
      <span
        className="absolute top-1.5 left-1.5 bg-black/70 text-white text-xs
                   px-1.5 py-0.5 rounded font-mono z-10"
      >
        #{result.rank}
      </span>

      {/* Score badge top-right */}
      <span
        className="absolute top-1.5 right-1.5 bg-blue-600/80 text-white text-xs
                   px-1.5 py-0.5 rounded font-mono z-10"
      >
        {result.score.toFixed(2)}
      </span>

      {/* Thumbnail */}
      <ImageWithFallback
        key={getImageUrl(result.thumbnail_url)}
        src={getImageUrl(result.thumbnail_url)}
        alt={`Frame ${result.frame_id}`}
        className="w-full h-[150px] object-cover"
        loading="lazy"
      />

      {/* Hover overlay with frame info */}
      <div
        className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100
                   transition-opacity duration-200 flex items-end p-2"
      >
        <div className="text-xs text-slate-300 truncate">
          <p className="truncate">{result.video_id}</p>
          <p>{result.timestamp.toFixed(1)}s</p>
        </div>
      </div>
    </div>
  );
}
